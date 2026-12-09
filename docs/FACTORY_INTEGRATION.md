# Pre-production factory → engine: integration contract

The pre-production factory (branch `codex/preproduction-factory`, brief `handoff/CODEX_PREPRODUCTION_FACTORY_PROMPT.md`) writes
stories, scripts, picture plans and packaging. The engine (`copycat/`) voices, renders, runs QA and delivers. They meet at
**one directory, the production package**, and **two commands**:

```
python -m copycat.intake check   <package_dir>                 # validate only; writes nothing
python -m copycat.intake install <package_dir> --as <prefix>   # -> copycat/projects/<prefix>-s1..sN, preflight(script) each
python -m copycat.ship <prefix>-sN --audio                      # voice -> picture -> render -> QA (+auto repair) -> deliver -> package
```

Neither side reimplements the other: the factory never renders and never calls Fish; the engine never writes stories or chooses
creative direction.

## 1. Package layout (what `intake check` requires)

```
package.json                  {"files": {relpath: sha256}, "approvals": {"direction": <ts>, "package": <ts>}, "provider_usage": [...]}
segments/s1 .. sN/            each is a drop-in copycat project directory
  script.json                 CONTRACT.md section 1, exactly; domain/franchise = the engine's registry (config/franchises/<id>.json):
                              Naruto = "anime_naruto" / "naruto".  The "What If" format is a package field, never a domain.
  plan/cfg_base.json          _config: {"timebase": "shot", "camera_profile": "living", "scoreboard": {...}, ...}  (rule 13)
  whitelist.json              editor labels per asset (copycat/whitelist.py): scene / time / who / expression / scale / note
  shot_overrides.json         optional: explicit pins (asset_id, crop, layout, power, cam_amp) keyed "b012#0"
  picture_plan.json           optional: ranked candidates per beat with provenance (the factory's own format; the engine ignores it)
  preflight_waivers.json      optional: every waiver has a reason (rule 14)
  shorts.json                 optional: copycat.shorts spec
  brief.md                    the approved bible the segment was written from
assets/vault_additions.json   new stills: {id: {source_url, dhash, sha256, w, h, tags, provenance, domain, franchise}}
```

`intake check` refuses a package when any of these fail:
- a manifest file is missing or its sha256 differs;
- the `direction` or `package` approval is not recorded;
- the domain or franchise doesn't match the engine;
- segment numbers aren't 1..N, or beat ids are duplicated;
- the counter goes backwards, inside a segment or across segments;
- `timebase` isn't `shot`;
- an asset id is neither in the vault nor in `vault_additions` (or an addition has no `source_url` + `dhash`).

New vault additions are listed for review. They are never merged silently.

`intake install` refuses to overwrite an existing project. Tested in `tests/test_intake.py`, including a package built from the
released `naruto-1000y-p4-s3`.

## 2. What the engine guarantees after install (`copycat.ship`)

| Step | Automatic | Stops for a human when |
|---|---|---|
| preflight | runs `script` stage before voicing, `all` after | any error. The writer or editor fixes it, or waives it with a reason |
| voice | `audio_drama` + `words` through the content-addressed Fish cache; at most `--max-fish-calls` billed calls per run (default 2 × beats) | the cap is reached (clips made so far stay cached; re-run continues) |
| picture | `plan/gen.py` (if any) → mapper → vault restore → render (content-addressed, incremental) → mux | — |
| QA | `qa_verify` hard gates on the real master | a gate ship cannot repair (see below) |
| repair | freeze on a still → that shot's `cam_amp` steps 1.0 → 1.3 → 1.6 via `repairs.json` (the editor's `shot_overrides.json` is untouched); only those shots re-render | freeze on a non-still, or still frozen at 1.6: needs the editor (swap the asset or cut the hold) |
| deliver | `encode_bench --full --deliver segmentN_1080p.mp4` (x264 slow, 900k ABR, AAC 128k) | encode failure |
| package | `copycat.packaging` (never overwrites a curated `youtube_metadata.json`; writes `youtube_metadata.generated.json` beside it) + `handover build/check` | — |

Every run writes `releases/copycat/<p>/ship_report.json`. Running the same command again resumes; finished work is reused.

## 3. Asset sharing between sessions

- **Code and packages:** git branches. The factory pushes `codex/preproduction-factory`; the production session fetches it.
- **Existing stills:** by id. `python -m copycat.vault_fetch <project...>` (or `produce setup`) re-downloads them from `source_url` and checks dHash. It needs `static.wikia.nocookie.net`, and runs in an environment setup script.
- **Voice timing for released segments:** `handoff/codex/build_json.tgz`. Unpack it into `build/copycat/`. Never re-voice to regenerate it.
- **Derived pictures:** `sc_` scenes (`copycat.scene`), eye edits (`copycat.sharingan_edit`) and thumbnails (`copycat.thumbnail_*`) are rebuilt from specs, never committed as pixels.

## 4. Ownership

| Factory | Engine |
|---|---|
| premise, bible, four-segment scripts, counter maths, continuity state | voice casting (`voicecast`, `cast_director`), synthesis, mix, loudness |
| image search and labelling, candidate ranking, provenance, vault additions | mapper, scenes, crops at render time, living camera, VFX, captions, scoreboard |
| titles, description drafts, thumbnail concepts, Shorts specs | render farm, QA gates, automatic repairs, delivery encode, film join |
| owner approval gates (direction, package) | rules 1–15 of CLAUDE.md, release folders, `adopt` of released segments |
