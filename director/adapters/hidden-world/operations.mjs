// Targeted correction operations on a job's working copy of episode.json.
// Each declares its argument schema and its scope:
//   audio -> only the soundtrack changes, the silent video can be reused
//   video -> frames must be re-rendered (the engine has no scene-range render)
// Operations never touch episodes/<id>/ (the approved source).
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { validate } from '../../core/validate.mjs';
import { atomicWriteJson } from '../../core/store.mjs';

const scene = { type: 'string', pattern: '^[a-z0-9_]{1,60}$' };

export const OPERATIONS = {
  restore_scene_from_source: {
    description: 'Replace one scene with its version from the approved source episode (undo a bad change).',
    scope: 'video', args: { type: 'object', required: ['scene'], additionalProperties: false, properties: { scene } },
    example: { scene: 's08_frozen' },
    apply(ep, a, src) {
      if (!src) throw new Error('no source episode available');
      const orig = src.scenes.find((s) => s.id === a.scene);
      if (!orig) throw new Error(`scene ${a.scene} not in source`);
      const i = idx(ep, a.scene); ep.scenes[i] = structuredClone(orig);
    },
  },
  set_line_text: {
    description: 'Rewrite one dialogue line (max 90 chars). Changes voice audio, captions and lip sync timing.',
    scope: 'video', args: { type: 'object', required: ['scene', 'line', 'text'], additionalProperties: false, properties: { scene, line: { type: 'integer', minimum: 0, maximum: 30 }, text: { type: 'string', minLength: 1, maxLength: 90 } } },
    example: { scene: 's01_hook', line: 0, text: 'You are the smartest person here.' },
    apply(ep, a) { const s = ep.scenes[idx(ep, a.scene)]; if (!s.lines?.[a.line]) throw new Error(`no line ${a.line} in ${a.scene}`); s.lines[a.line].text = a.text; },
  },
  set_narration: {
    description: 'Rewrite the narration of a narrated scene.',
    scope: 'video', args: { type: 'object', required: ['scene', 'text'], additionalProperties: false, properties: { scene, text: { type: 'string', minLength: 1, maxLength: 400 } } },
    example: { scene: 's01_hook', text: '...' },
    apply(ep, a) { const s = ep.scenes[idx(ep, a.scene)]; if (s.lines || s.silent) throw new Error(`${a.scene} has no narration`); s.narration = a.text; },
  },
  set_caption: {
    description: 'Rewrite an on-screen caption (max 90 chars).',
    scope: 'video', args: { type: 'object', required: ['scene', 'text'], additionalProperties: false, properties: { scene, text: { type: 'string', minLength: 1, maxLength: 90 } } },
    example: { scene: 's05_reveal', text: 'He had already typed her name.' },
    apply(ep, a) { ep.scenes[idx(ep, a.scene)].caption = a.text; },
  },
  set_scene_timing: {
    description: 'Change a scene minimum duration and/or pause after it (pacing).',
    scope: 'video', args: { type: 'object', required: ['scene'], additionalProperties: false, properties: { scene, min_duration: { type: 'number', minimum: 0.5, maximum: 20 }, pad_after: { type: 'number', minimum: 0, maximum: 3 } } },
    example: { scene: 's03_pattern', min_duration: 6.5 },
    apply(ep, a) { const s = ep.scenes[idx(ep, a.scene)]; if (a.min_duration != null) s.min_duration = a.min_duration; if (a.pad_after != null) s.pad_after = a.pad_after; },
  },
  set_music_gain: {
    description: 'Set the music level for one scene in dB (-30..+6). Audio-only: reuses the rendered video.',
    scope: 'audio', args: { type: 'object', required: ['scene', 'db'], additionalProperties: false, properties: { scene, db: { type: 'number', minimum: -30, maximum: 6 } } },
    example: { scene: 's01_hook', db: -6 },
    apply(ep, a) { ep.scenes[idx(ep, a.scene)].music_gain_db = a.db; },
  },
  remove_sfx: {
    description: 'Remove one sound effect cue from a scene. Audio-only.',
    scope: 'audio', args: { type: 'object', required: ['scene', 'index'], additionalProperties: false, properties: { scene, index: { type: 'integer', minimum: 0, maximum: 50 } } },
    example: { scene: 's05_reveal', index: 2 },
    apply(ep, a) { const s = ep.scenes[idx(ep, a.scene)]; if (!s.sfx?.[a.index]) throw new Error(`no sfx ${a.index}`); s.sfx.splice(a.index, 1); },
  },
  // TEST FIXTURE ONLY: used to seed a labelled defect. Not offered to planners.
  seed_blank_scene: {
    description: 'TEST FIXTURE: blank a stage scene (dark empty set, static camera).', fixtureOnly: true,
    scope: 'video', args: { type: 'object', required: ['scene'], additionalProperties: false, properties: { scene } },
    apply(ep, a) { const s = ep.scenes[idx(ep, a.scene)]; if (s.scene !== 'stage') throw new Error('seed_blank_scene needs a stage scene'); s.shot = { env: 'dark', camera: {}, actors: [] }; },
  },
  seed_broken_schema: {
    description: 'TEST FIXTURE: remove a required scene field to break schema validation.', fixtureOnly: true,
    scope: 'video', args: { type: 'object', required: ['scene'], additionalProperties: false, properties: { scene } },
    apply(ep, a) { delete ep.scenes[idx(ep, a.scene)].transition; },
  },
  seed_render_crash: {
    description: 'TEST FIXTURE: give a document scene a stage-style shot so the scene renderer throws.', fixtureOnly: true,
    scope: 'video', args: { type: 'object', required: ['scene'], additionalProperties: false, properties: { scene } },
    apply(ep, a) { const s = ep.scenes[idx(ep, a.scene)]; if (s.scene !== 'document') throw new Error('seed_render_crash needs a document scene'); s.shot = { env: 'dark', camera: {} }; },
  },
};

// Planners only see non-fixture operations.
for (const [k, v] of Object.entries(OPERATIONS)) if (v.fixtureOnly) Object.defineProperty(OPERATIONS, k, { enumerable: false, value: v });

function idx(ep, id) { const i = ep.scenes.findIndex((s) => s.id === id); if (i < 0) throw new Error(`no scene ${id}`); return i; }

/** Apply one operation. Returns a ToolResult-style object. */
export function applyOperation(dir, sourceDir, op, args) {
  const def = OPERATIONS[op];
  if (!def) return { status: 'invalid', errors: [`unknown operation ${op}`] };
  const v = validate(def.args, args);
  if (!v.ok) return { status: 'invalid', errors: v.errors };
  const file = join(dir, 'episode.json');
  const ep = JSON.parse(readFileSync(file, 'utf8'));
  const src = sourceDir && existsSync(join(sourceDir, 'episode.json')) ? JSON.parse(readFileSync(join(sourceDir, 'episode.json'), 'utf8')) : null;
  const before = JSON.stringify(ep);
  try { def.apply(ep, args, src); } catch (e) { return { status: 'invalid', errors: [e.message] }; }
  const changed = JSON.stringify(ep) !== before;
  atomicWriteJson(file, ep);
  return { data: { op, changed, scope: def.scope, fixture: !!def.fixtureOnly } };
}
