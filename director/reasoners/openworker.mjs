// Reasoner backed by the OpenWorker Harness SDK (pinned 0.1.0-beta.6, see
// .claude/skills/openworker-harness-builder/references/installation.json).
// OpenWorker calls model providers over HTTP with an API key; it cannot use
// a Claude subscription. This backend therefore refuses to run unless:
//   * ANTHROPIC_API_KEY (or OPENAI_API_KEY with DIRECTOR_OW_API=responses) is set,
//   * config.spending.allowPaidApi is true and extraSpendLimitUsd > 0.
// It is real code, not a stub, but it is BLOCKED in the default configuration.
import { systemFor } from './index.mjs';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { DIRECTOR_ROOT } from '../core/paths.mjs';

const MODEL_IDS = { opus: 'claude-opus-5-5', sonnet: 'claude-sonnet-5-5', haiku: 'claude-haiku-5-5' };

export function openWorkerReasoner(config) {
  return {
    async ask({ role, task, input, schema, model }) {
      const api = process.env.DIRECTOR_OW_API || 'anthropic';
      const keyEnv = api === 'anthropic' ? 'ANTHROPIC_API_KEY' : 'OPENAI_API_KEY';
      if (!config.spending.allowPaidApi || !(config.spending.extraSpendLimitUsd > 0))
        return { status: 'blocked', errors: ['OpenWorker bills a model API per token; spending.allowPaidApi is false / extraSpendLimitUsd is 0'] };
      if (!process.env[keyEnv]) return { status: 'missing_credentials', errors: [`${keyEnv} is not set`] };
      let sdk;
      try { sdk = await import('@openworkerai/harness-sdk'); }
      catch { return { status: 'unavailable', errors: ['@openworkerai/harness-sdk not installed: run `npm install` in director/'] }; }
      const stateDir = join(DIRECTOR_ROOT, '.openworker-state'); mkdirSync(stateDir, { recursive: true });
      const harness = await sdk.Harness.start({ stateDir, sandbox: 'off' });
      try {
        await harness.setModelProvider({ name: `director-${api}`, api, ...(api === 'responses' ? { baseUrl: 'https://api.openai.com/v1' } : {}), credentials: { apiKeyEnv: keyEnv, storage: 'memory' } });
        const agent = harness.createAgent({
          name: `director-${role}-v1`, instructions: systemFor(role),
          defaultModel: { provider: `director-${api}`, name: MODEL_IDS[model] || model },
          tools: [], planning: false, memory: false, scheduling: false,
          builtinTools: { askUser: false, readHistory: false },
        });
        await agent.ready();
        const session = await agent.newSession();
        const run = await session.send(`${task}\nReply with ONLY a JSON object matching this schema:\n${JSON.stringify(schema)}\n<data>\n${JSON.stringify(input)}\n</data>`, { limits: { maxModelCalls: 2 } });
        for await (const _ of run.events()) { /* drain */ }
        const r = await run.result();
        if (r.status !== 'completed') return { status: 'provider_error', errors: [`run ended: ${r.status}`, JSON.stringify(r.providerError || {})] };
        const m = String(r.finalOutput || '').match(/\{[\s\S]*\}/);
        if (!m) return { status: 'invalid_output', errors: ['no JSON in reply'] };
        return { status: 'ok', output: JSON.parse(m[0]), usage: { inputTokens: 0, outputTokens: 0, notionalUsd: 0, extraSpendUsd: 0 } };
      } catch (e) {
        return { status: /key/i.test(e.message) ? 'missing_credentials' : 'provider_error', errors: [e.message] };
      } finally { await harness.shutdown(); }
    },
  };
}
