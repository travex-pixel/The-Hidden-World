# Tool contracts (hidden-world adapter)

Generated from `node director/bin/director.mjs tools --json`. Every call goes through
`core/tools.mjs`: inputs and outputs are validated, and the result is always an envelope:

```json
{ "ok": true, "tool": "hw.render", "status": "ok|invalid_arguments|invalid|error|timeout|invalid_output",
  "data": {}, "artifacts": [], "errors": [], "evidence": [], "durationMs": 0 }
```

Paths are repo-relative and confined (no absolute paths, `..` or symlinks). Call any tool manually:

```bash
node director/bin/director.mjs tool hidden-world hw.inspect_episode '{"episode":"ep004-compliment-deadline"}'
```

## `hw.inspect_episode`

Inventory a source episode: scenes, dialogue/narration, claims, sources, required assets.  
Side effects: none

Input:
```json
{
 "type": "object",
 "properties": {
  "episode": {
   "type": "string",
   "pattern": "^[a-z0-9][a-z0-9._-]{0,79}$"
  }
 },
 "required": [
  "episode"
 ],
 "additionalProperties": false
}
```
Output (`data`) must satisfy:
```json
{"type": "object", "required": ["episode", "scenes", "missing"]}
```

## `hw.validate`

Validate an episode directory with pipeline/schema.py.  
Side effects: none

Input:
```json
{
 "type": "object",
 "properties": {
  "dir": {
   "type": "string"
  }
 },
 "required": [
  "dir"
 ],
 "additionalProperties": false
}
```
Output (`data`) must satisfy:
```json
{"type": "object", "required": ["ok"]}
```

## `hw.render`

Render an episode directory with the unmodified pipeline. Returns MP4 path, checksum and verify report.  
Side effects: writes render output directory

Input:
```json
{
 "type": "object",
 "properties": {
  "dir": {
   "type": "string"
  },
  "out": {
   "type": "string"
  },
  "quality": {
   "enum": [
    "preview",
    "final"
   ]
  },
  "seed": {
   "type": "integer",
   "minimum": 1,
   "maximum": 999999
  },
  "reuseVideo": {
   "type": "boolean"
  },
  "timeoutSec": {
   "type": "integer",
   "minimum": 10,
   "maximum": 7200
  }
 },
 "required": [
  "dir",
  "out",
  "quality"
 ],
 "additionalProperties": false
}
```
Output (`data`) must satisfy:
```json
{"type": "object", "required": ["mp4", "sha256", "verify"]}
```

## `hw.technical_qa`

Deterministic technical QA on a render: stock verify.json plus black/frozen/caption checks.  
Side effects: none

Input:
```json
{
 "type": "object",
 "properties": {
  "dir": {
   "type": "string"
  },
  "out": {
   "type": "string"
  }
 },
 "required": [
  "dir",
  "out"
 ],
 "additionalProperties": false
}
```
Output (`data`) must satisfy:
```json
{"type": "object", "required": ["findings", "checks"]}
```

## `hw.apply_correction`

Apply one targeted correction operation to a job working copy.  
Side effects: edits the job working copy only

Input:
```json
{
 "type": "object",
 "properties": {
  "dir": {
   "type": "string"
  },
  "source": {
   "type": "string"
  },
  "op": {
   "enum": [
    "restore_scene_from_source",
    "set_line_text",
    "set_narration",
    "set_caption",
    "set_scene_timing",
    "set_music_gain",
    "remove_sfx"
   ]
  },
  "args": {
   "type": "object"
  }
 },
 "required": [
  "dir",
  "op",
  "args"
 ],
 "additionalProperties": false
}
```
Output (`data`) must satisfy:
```json
{"type": "object", "required": ["op", "changed", "scope"]}
```

## `hw.extract_frame`

Extract a single frame (e.g. a thumbnail candidate) from a render.  
Side effects: writes one PNG

Input:
```json
{
 "type": "object",
 "properties": {
  "mp4": {
   "type": "string"
  },
  "at": {
   "type": "number",
   "minimum": 0,
   "maximum": 600
  },
  "png": {
   "type": "string",
   "pattern": "\\.png$"
  }
 },
 "required": [
  "mp4",
  "at",
  "png"
 ],
 "additionalProperties": false
}
```
Output (`data`) must satisfy:
```json
{"type": "object", "required": ["png"]}
```

## Correction operations (`hw.apply_correction` → `op`)

See `adapters/hidden-world/operations.mjs`. Planner-visible: `restore_scene_from_source`, `set_line_text`, `set_narration`, `set_caption`, `set_scene_timing` (video scope); `set_music_gain`, `remove_sfx` (audio scope: the silent video is reused). Fixture-only (never offered to planners, used to seed labelled test defects): `seed_blank_scene`, `seed_broken_schema`, `seed_render_crash`.
