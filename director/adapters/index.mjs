// Adapter registry. To add a production engine, create adapters/<id>/index.mjs
// exporting `descriptor` and `createAdapter({store, config})` (see
// docs/ADAPTERS.md) and add one line here. The orchestrator never changes.
import * as hiddenWorld from './hidden-world/index.mjs';

export const ADAPTERS = { 'hidden-world': hiddenWorld };

// Engines found by the repository audit that are not connected yet.
export const PLANNED = {
  'copycat-whatif': { branch: 'ccr-3c48c771-jp052b', status: 'planned', note: 'Naruto/Black Clover What-If films. Visuals are harvested official anime stills: rights review required before automating.' },
  'reddit-anime': { branch: 'ccr-ead63442-mk1n11', status: 'planned', note: 'Engine exists, no finished episode yet.' },
  'true-crime-shorts': { branch: 'ccr-67645e21-nwgkaq', status: 'planned', note: 'Diverged pipeline fork with richer QA modules.' },
  'true-crime-documentary': { branch: 'claude/true-crime-documentary-vwz6m8', status: 'planned' },
  'psychology-shorts': { branch: 'claude/psychology-shorts-engine-3ltv9q', status: 'planned' },
  'quiet-game': { branch: 'claude/quiet-game-long-form-episode-x1sy0a / ccr-b0b9b5f2-0dry92', status: 'planned' },
  'history-whatif': { branch: 'claude/cinematic-historical-docs-ugi8ux', status: 'planned' },
  'purge-choice': { branch: 'ccr-21716fbe-03vmof', status: 'planned', note: 'Closest existing analogue to a simulation/choice format.' },
  breakpoint: { branch: null, status: 'unavailable', note: 'No BREAKPOINT engine found on any branch.' },
};

export function loadAdapter(id, ctx) {
  const m = ADAPTERS[id];
  if (!m) {
    const p = PLANNED[id];
    const e = new Error(p ? `adapter '${id}' is ${p.status} (${p.branch || 'no branch'}): ${p.note || ''}` : `unknown adapter '${id}'. Available: ${Object.keys(ADAPTERS).join(', ')}`);
    e.code = 'NO_ADAPTER'; throw e;
  }
  return m.createAdapter(ctx);
}
