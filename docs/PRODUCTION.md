# PRODUCTION.md — operator runbook for one segment and for a film

Everything below is `python -m copycat.produce <command>` (code: `copycat/pipeline.py`; the older commands `setup`, `status`, `frames`,
`preview`, `selftest` and the bare `produce <project>` are unchanged, see `CLAUDE.md`).  The scheduler never renders, voices or
decodes anything by itself: each stage is the documented command run as a subprocess, its output goes to
`build/copycat/<p>/pipeline/logs/<stage>.log`, its state to `build/copycat/<p>/pipeline/state.json`.

## 1. The stage graph

```
audio ──► words ───────────────────────────────┐
  │                                            ▼
  └──────► map ──► setup ──► (storyboard)    render ──► mux ──► qa
plan ──────┘                                   ▲
(only projects with plan/gen.py)   map, words, setup feed render
```

| Stage | Command it runs | Reads (fingerprint) | Writes | Money | CPU-heavy |
|---|---|---|---|---|---|
| `audio` | `audio_drama <p> --engine fish` | `script.json`, the franchise cast config, `voicecast.json`, audio code (import closure) | `audio/timing.json`, `loudness.json`, `master.wav`, `projects/<p>/episode1_beats.json` | **Fish** | yes |
| `words` | `words <p>` | `audio/timing.json`, `episode1_beats.json`, `words.py` | `audio/words.json` | no | yes (~75 s cold) |
| `plan` | `python copycat/projects/<p>/plan/gen.py` | everything in `plan/`, `whitelist.json` | `shot_overrides.json` | no | no |
| `map` | `mapper <p>` | `script.json`, `timing.json`, `shot_overrides.json`, whitelist / curation / mapper_config / scenes, the franchise `vault.json`, `edit.json` of any `avoid_assets_from` project, mapper code | `edit.json`, `mapper_report.json` | no | no |
| `setup` | `produce setup <p>` | `edit.json`; done when no vault image is missing | vault images | no | no |
| `storyboard` (optional) | `storyboard <p>` | `edit.json` | `build/<p>/storyboard/` | no | no |
| `render` | `compositor <p> --crf 20 --workers N` | `edit.json`, `words.json`, the farm's own segment keys (images, fonts, captions, env knobs), renderer code | segments in `video/seg/`, `picture.mp4`, manifest, `captions.srt` | no | yes |
| `mux` | `compositor <p> --crf 20 --mux` (all segments cached: a concat) | render + audio fingerprints | `releases/copycat/<p>/master.mp4` | no | no |
| `qa` | `qa_verify <p>` | the master, `edit.json`, `timing.json`, qa code | `qa_report.json` (must say `pass`) | no | yes |

A stage is **up to date** when its fingerprint (content hash of its inputs + the digests of the code modules that matter + its
config; `render_cache.file_digest`, never mtimes) equals the one recorded at its last successful run and its outputs are still there.
A stage that reruns and writes identical bytes does not invalidate its children (early cut-off).

Film level: `join` (`copycat.join`) -> `encode` (the delivery ffmpeg line, must stay under 400 MiB), same fingerprint rules.

## 2. Commands

| Goal | Command |
|---|---|
| What is stale and why, what it costs | `produce plan <p> [--why] [--json]` |
| Run exactly the stale stages | `produce run <p> [--audio] [--to STAGE] [--from STAGE] [--keep-going] [--force] [--no-preflight] [--wait SECS]` |
| Show what `run` would do | `produce run <p> --dry-run` (writes nothing, starts nothing) |
| A whole film | `produce film <prefix> plan` / `produce film <prefix> run [--join] [--encode] [--audio]` |
| Check the stored segments | `produce verify <p> [--deep]` |
| Free disk safely | `produce clean <p> --dry-run`, then `produce clean <p>`; `--all`; `--accepted` after acceptance |
| Disk overview | `produce disk` |
| Something is stuck / failed | `produce recover <p>` |
| A project finished before this scheduler existed | `produce adopt <p>` (records the current state as up to date) |

`plan` and `run` statuses: **up to date**, **stale** (will run), **blocked** (waits for an upstream stage, for `--audio`, or for an
unaccepted segment), **missing input**, **failed** (last run failed), **running** (another process).  Exit codes of `run`: 0 ok, 1 a stage
failed, 3 preflight errors, 4 another heavy job / run is active, 5 audio needs `--audio`, 6 blocked (film: a segment is not accepted).

## 3. Preview (creative review, no master)
```
python -m copycat.produce setup <p>                   # fresh container: vault images
python -m copycat.produce plan <p>                    # what changed
python -m copycat.produce frames <p> --shots s012     # exact frames, seconds
python -m copycat.produce preview <p> --changed       # 960x540 + real audio of the changed shots
```
Previews live in `build/copycat/<p>/preview/` and never touch `releases/`.  They need the same upstream state (edit.json, audio): run
`produce run <p> --to map` first when the script or the plan changed.

## 4. Full production of a segment
```
export FISH_API_KEY=proxy-injected                   # cloud sessions: the network proxy adds the real key. Never print or store a key.
python -m copycat.produce plan <p>                   # read the cost lines first
python -m copycat.produce run <p> --dry-run
python -m copycat.produce run <p> --audio            # without --audio the run STOPS at audio if any beat is uncached
```
`run` calls `copycat.preflight.run(<p>, stage=...)` (when present; `script` before audio / words, `audio` before plan / map, `picture` from setup on) before the first stage; errors stop it unless `--no-preflight`.  One console line per stage plus
the stage's own progress lines.  Review the storyboard sheets and LOOK at frames from the master before accepting (`CLAUDE.md` policy 6);
`produce run <p> --storyboard` adds the sheets.

## 5. Incremental edits: what each one invalidates
| You change | Stages that go stale | What is really redone | Typical cost |
|---|---|---|---|
| **One narrator line** (text in `script.json`) | `audio`, `words`, `map`, `render`, `mux`, `qa` | 1 beat voiced by Fish (`plan` lists beat and characters; the run stops until you pass `--audio`); the timeline moves from that beat on, so `words` realigns every later beat, the mapper reruns, and the render redoes the shots **from the edit onward** (earlier shots are reused) | Fish: that line; words ~75 s x share of later beats; render: PERFORMANCE.md "dialogue line re-voiced" = ~4x faster than cold, ~560 s for a mid-segment line |
| **One dialogue beat** (speaker voice, whisper / shout) | same | whisper / shout / break beats are synthesised as **3 takes** (best of three): 3x the characters | as above |
| **One asset** (picture of one shot: edit `plan/plan_<sN>.py`, or `shot_overrides.json` for projects without `plan/`) | `plan` (if present) -> `map` -> `render` -> `mux` -> `qa` | the shot (+ the next one if it dissolves from it); audio and words untouched | ~25 s render + mux 10 s + QA ~3 min |
| **One camera / crop / grade / power** | same as one asset | the shot only | ~25 s render |
| A caption timing (kinetic page) | `words` -> `render` | shots where the caption is on screen | |
| Renderer code (`compositor.py`, `scene.py`, ...) | `render` -> `mux` -> `qa` | everything | cold render ~30 min |
| `audio_drama` or its helpers (music, sfx, mix) | `audio` -> `words` -> `map` -> `render`... | cached beats cost nothing; the mix reruns | minutes, no Fish calls |

`produce plan <p> --why` shows the reason per stage in editor terms, e.g.
`script.json changed: beats b041, b099 text; b120 speaker` (compared with the per-beat hash map recorded at the last successful audio run),
`shot_overrides.json changed: shots s031 crop, s077 asset`, `renderer code changed: compositor.py`, `previous run failed at mux: exit 1: ...`.

Caveats: if `plan/gen.py` exists, edit `plan/plan_<sN>.py` / `cfg_base.json`, **not** `shot_overrides.json`: `gen.py` overwrites it.  `plan` reports a
hand edit of `shot_overrides.json` as a conflict instead of silently running `gen.py` over it.  Timing edits are not shift-invariant (PERFORMANCE.md).

## 6. Money rules
* The audio stage never runs without `--audio` unless the Fish cache provably covers **every** beat.  The check (`produce plan`, `run`) walks the script with
  `audio_drama`'s own voice / text / speed / temperature logic and looks each request up in `assets/cache/fish-audio/` exactly as `FishClient.synth` does
  (`fish_audio.cache_path`; hit = file exists and is longer than 0.2 s).  It never calls the API.  If it cannot run, it counts as "may cost money".
* A fresh container has an empty Fish cache: re-voicing an old segment there costs the whole script.  Do not run `--audio` on an old segment unless asked.
* Beats are billed by text: the plan line gives beats, characters and API calls (3 per best-of-three beat).

## 7. Resources
One CPU-heavy stage (`audio`, `words`, `render`, `qa`, `encode`) at a time per container.  `run` looks at `copycat.renders` (renders of other projects, or of this one,
started by any command) and at `build/copycat/.pipeline-heavy.lock` (other `produce run` processes).  Busy: it stops with exit 4 and says who; `--wait 3600` waits
instead.  Cheap stages (`plan`, `map`, `setup`, `mux`, preflight) run alongside a render.  The render gets `--workers` = CPU budget shared with the other renders.
Two `produce run` on the same project are refused (`pipeline/run.lock`: pid + process start time; a dead or recycled pid is a stale lock and is taken over).

## 8. Failure and resume
A failing stage prints its name, the command, the last 20 log lines, the log path and the exact command to resume, and exits non-zero.  **Resume = the same command**:
finished stages are skipped, the farm keeps every verified segment.  A run killed mid-stage (container restart, Ctrl-C) is detected through its pid + start time and shown as
`interrupted`.  `--keep-going` continues with stages that do not depend on the failed one.  `produce recover <p>` diagnoses (lock, failed or interrupted stage, invalid
segments, missing vault images -> `produce setup`, missing audio) and prints the single next command.

## 9. Verification
```
python -m copycat.produce verify <p>          # every segment of the current manifest: sidecar present, size and frame count match
python -m copycat.produce verify <p> --deep   # plus ffprobe packet counts (slow)
```
Exit 1 when the current manifest references a missing or invalid segment (an invalid segment is discarded and re-rendered by the next `run`).  Orphan, `.part` and `.tmp` files are listed.

## 10. Cleanup (safe by default)
```
python -m copycat.produce disk
python -m copycat.produce clean <p> --dry-run
python -m copycat.produce clean <p>                # orphan / stale-generation segments (gc_segments), .part/.tmp, preview/, superseded pipeline logs
python -m copycat.produce clean <p> --accepted     # + video/ and audio/master.wav, only if releases/copycat/<p>/master.mp4 exists and qa_report.json passes
python -m copycat.produce clean --all --accepted --dry-run
```
Only paths inside `build/copycat/<p>/` are ever touched; never `releases/`, `assets/cache/fish-audio`, per-beat clips or another project.  A project whose render is running is skipped.
After `--accepted` the project still reads as up to date; if you later edit it, the stages that need the removed files rerun (the plan says so, including the cost).

## 11. Film
```
python -m copycat.produce film naruto-1000y-p4 plan
python -m copycat.produce film naruto-1000y-p4 run --audio --join --encode
```
Segments `<prefix>-s1..sN` that exist, in order.  Pass 1 prepares every segment up to the mapper (audio and plan may run ahead); pass 2 renders one segment at a time.
`--join` runs `copycat.join` into `releases/copycat/<prefix with -pN -> -partN>` (override: `--out DIR`, `--intro-title`), `--encode` the delivery encode
(refused above 400 MiB).  Join and encode have fingerprints (the segment masters, captions, edit files): a finished join or encode is not repeated.  A segment
without a master and a passing `qa_report.json` blocks the join.
