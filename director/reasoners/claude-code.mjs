// Reasoner backed by the official Claude Code CLI in non-interactive mode
// (`claude -p`). Authentication is whatever Claude Code itself is signed in
// with (a cloud session, `claude login`, or CLAUDE_CODE_OAUTH_TOKEN in the
// official GitHub Action). DIRECTOR never reads, stores or forwards tokens.
import { spawn } from 'node:child_process';
import { systemFor } from './index.mjs';

export function claudeCodeReasoner(config) {
  const bin = process.env.DIRECTOR_CLAUDE_BIN || 'claude';
  return {
    async ask({ role, task, input, schema, model, allowRead = [], cwd }) {
      const prompt = `${task}\n\n<data>\n${JSON.stringify(input, null, 2)}\n</data>`;
      const args = [
        '-p', '--model', model, '--output-format', 'json',
        '--json-schema', JSON.stringify(schema),
        '--append-system-prompt', systemFor(role),
        '--no-session-persistence', '--strict-mcp-config',
      ];
      if (allowRead.length) {
        // Reviewer may look at specific files (e.g. a frame contact sheet).
        args.push('--tools', 'Read', '--permission-mode', 'dontAsk', '--allowedTools', ...allowRead.map((p) => `Read(${p})`));
      } else {
        args.push('--tools', '');
      }
      const timeoutMs = (config.limits.reasonerTimeoutSec || 300) * 1000;
      const out = await run(bin, args, prompt, timeoutMs, cwd);
      if (out.spawnError) return { status: 'unavailable', errors: [`claude CLI not available: ${out.spawnError}`] };
      if (out.timedOut) return { status: 'timeout', errors: [`reasoner exceeded ${timeoutMs / 1000}s`] };
      let parsed;
      try { parsed = JSON.parse(out.stdout); } catch {
        const hint = /log ?in|auth|credential|401|403/i.test(out.stderr + out.stdout) ? 'auth' : 'provider_error';
        return { status: hint === 'auth' ? 'missing_credentials' : 'provider_error', errors: [(out.stderr || out.stdout).slice(0, 600)] };
      }
      const usage = {
        inputTokens: (parsed.usage?.input_tokens || 0) + (parsed.usage?.cache_read_input_tokens || 0) + (parsed.usage?.cache_creation_input_tokens || 0),
        outputTokens: parsed.usage?.output_tokens || 0,
        notionalUsd: parsed.total_cost_usd || 0, // list-price equivalent; subscription usage is not billed per call
        extraSpendUsd: 0,
      };
      if (parsed.is_error || parsed.subtype !== 'success') {
        const msg = String(parsed.result || parsed.api_error_status || parsed.subtype);
        const status = /log ?in|auth|credential|401/i.test(msg) ? 'missing_credentials' : 'provider_error';
        return { status, errors: [msg.slice(0, 600)], usage };
      }
      if (!parsed.structured_output) return { status: 'invalid_output', errors: ['no structured_output in reply'], usage };
      return { status: 'ok', output: parsed.structured_output, usage, sessionId: parsed.session_id };
    },
  };
}

function run(bin, args, stdin, timeoutMs, cwd) {
  return new Promise((resolve) => {
    let child;
    try { child = spawn(bin, args, { cwd, stdio: ['pipe', 'pipe', 'pipe'], env: process.env }); }
    catch (e) { resolve({ spawnError: e.message }); return; }
    let stdout = '', stderr = '', timedOut = false;
    const t = setTimeout(() => { timedOut = true; child.kill('SIGTERM'); setTimeout(() => child.kill('SIGKILL'), 5000); }, timeoutMs);
    child.on('error', (e) => { clearTimeout(t); resolve({ spawnError: e.message }); });
    child.stdout.on('data', (d) => { stdout += d; });
    child.stderr.on('data', (d) => { stderr += d; });
    child.on('close', (code) => { clearTimeout(t); resolve({ stdout, stderr, code, timedOut }); });
    child.stdin.end(stdin);
  });
}
