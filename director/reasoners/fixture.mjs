// TEST FIXTURE reasoner. Returns canned answers so the engine's control flow
// can be tested without a model. Every decision it produces is labelled
// backend:"fixture" in the job log. It is NOT evidence of model quality and is
// never selected by default.
export function fixtureReasoner() {
  return {
    async ask({ role, task, input, schema }) {
      if (process.env.DIRECTOR_FIXTURE_FAIL === 'unavailable') return { status: 'unavailable', errors: ['fixture: provider unavailable (simulated)'] };
      const handler = FIXTURES[input?.__fixture || guess(task)];
      const output = handler ? handler(input) : null;
      if (!output) return { status: 'provider_error', errors: [`fixture has no answer for: ${task.slice(0, 60)}`] };
      return { status: 'ok', output, usage: { inputTokens: 0, outputTokens: 0, notionalUsd: 0, extraSpendUsd: 0 } };
    },
  };
}
function guess(task) {
  if (/production plan/i.test(task)) return 'plan';
  if (/creative brief/i.test(task)) return 'brief';
  if (/correction plan/i.test(task)) return 'correction';
  if (/editorial scorecard/i.test(task)) return 'review';
  if (/publication package/i.test(task)) return 'package';
  return null;
}
const SCORE = () => Number(process.env.DIRECTOR_FIXTURE_SCORE || 90) / 100;
const FIXTURES = {
  plan: () => ({ summary: 'FIXTURE plan', steps: [{ stage: 'render', intent: 'FIXTURE' }], risks: ['FIXTURE'], qaFocus: ['FIXTURE'] }),
  brief: () => ({ logline: 'FIXTURE logline', hook: 'FIXTURE', arc: 'FIXTURE', payoff: 'FIXTURE', atRisk: [], keep: ['FIXTURE'] }),
  correction: (i) => ({ diagnosis: 'FIXTURE diagnosis', expectedEffect: 'FIXTURE',
    operations: (i.scenesDifferingFromSource || []).slice(0, 1).map((scene) => ({ op: 'restore_scene_from_source', args: { scene }, reason: 'FIXTURE' })) }),
  review: (i) => ({ summary: 'FIXTURE review', criteria: Object.fromEntries(i.scorecard.map((c) => [c.id, { score: Math.round(c.max * SCORE()), assessed: true, observations: 'FIXTURE', improvements: 'FIXTURE' }])) }),
  package: () => ({ title: 'FIXTURE title', altTitles: [], description: 'FIXTURE description', tags: ['fixture'], thumbnailAt: 2, thumbnailConcept: 'FIXTURE' }),
};
