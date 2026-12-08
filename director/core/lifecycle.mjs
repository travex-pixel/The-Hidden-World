// The production lifecycle. Each stage declares its contract so the engine,
// the docs and a future UI all read the same definition.
export const STAGES = [
  { id: 'objective', title: 'Objective', inputs: ['objective text', 'adapter', 'target'], outputs: ['plan'],
    done: 'A validated production plan exists', fails: 'Reasoner unavailable or plan invalid', retries: 2 },
  { id: 'discovery', title: 'Discovery', inputs: ['target'], outputs: ['inspection report', 'source references'],
    done: 'Target exists, sources and assets inventoried', fails: 'Target or required assets missing', retries: 1 },
  { id: 'brief', title: 'Creative brief', inputs: ['inspection report'], outputs: ['brief.json'],
    done: 'Brief with hook, arc, payoff and risks', fails: 'Reasoner failure', retries: 2 },
  { id: 'script', title: 'Script', inputs: ['brief', 'source episode'], outputs: ['working episode copy'],
    done: 'Working copy of the episode exists in the job workspace (source never modified)', fails: 'Copy or authoring failed', retries: 1 },
  { id: 'validation', title: 'Validation', inputs: ['working episode'], outputs: ['validation report'],
    done: 'Adapter schema validation passes', fails: 'Schema errors (hard gate)', retries: 0 },
  { id: 'render', title: 'Render', inputs: ['validated episode'], outputs: ['mp4', 'render log'],
    done: 'MP4 produced within timeout', fails: 'Render error or timeout', retries: 1 },
  { id: 'qa', title: 'Quality assurance', inputs: ['mp4', 'episode'], outputs: ['technical report', 'editorial scorecard'],
    done: 'No critical technical defects and editorial score >= threshold', fails: 'Defects or low score -> correction', retries: 1 },
  { id: 'correction', title: 'Correction', inputs: ['QA findings'], outputs: ['correction plan', 'patched episode'],
    done: 'Targeted operations applied; affected stages invalidated', fails: 'No applicable operation or cycle limit reached -> escalate', retries: 0 },
  { id: 'package', title: 'Final package', inputs: ['passing render', 'scorecard'], outputs: ['package.json', 'description.md'],
    done: 'Title, description, tags, disclosures, thumbnail concept written', fails: 'Reasoner failure', retries: 2 },
  { id: 'approval', title: 'Human approval', inputs: ['package'], outputs: ['approval record'],
    done: 'A human approved with `director approve`', fails: 'Never auto-completes', retries: 0 },
];
export const STAGE_IDS = STAGES.map((s) => s.id);
export const stageDef = (id) => STAGES.find((s) => s.id === id);

/** Linear order used for normal progress; correction loops back to validation. */
export function nextStage(job) {
  for (const id of STAGE_IDS) {
    if (id === 'correction') continue; // only entered on QA failure
    const st = job.stages[id];
    if (!st || st.status !== 'done') return id;
  }
  return null;
}
