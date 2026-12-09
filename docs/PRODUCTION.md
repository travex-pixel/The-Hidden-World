# PRODUCTION.md — operator runbook for one segment and for a film

Everything below is `python -m copycat.produce <command>` (code: `copycat/pipeline.py`; the older commands `setup`, `status`, `frames`,
`preview`, `selftest` and the bare `produce <project>` are unchanged, see `CLAUDE.md`).  The scheduler never renders, voices or
decodes anything by itself: each stage is the documented command run as a subprocess, its output goes to
`build/copycat/<p>/pipeline/logs/<stage>.log`, its state to `build/copycat/<p>/pipeline/state.json`.

## 1. The stage graph

```
audio ──► words ───────────────────────────────┐
  │         │                                  ▼
  │         └──► plan (only projects with    render ──► mux ──► qa
  │               plan/gen.py; waits for      ▲
  │               audio / words when the      │  map, words, setup feed render
  └──────────────► plan reads their files)    │
                    └──► map ──► setup ──► (storyboard)
```

| Stage | Command it runs | Reads (fingerprint) | Writes | Money | CPU-heavy |
|---|---|---|---|---|---|
| `audio` | `audio_drama <p> --engine fish` (plus `--fish-offline` without `--audio`) | `script.json`, the franchise cast config, `voicecast.json`, the `_config.timebase` switch (`shot_overrides.json` / `curation.json` / `mapper_config.json`), audio code (import closure) | `audio/timing.json`, `loudness.json`, `master.wav`, `projects/<p>/episode1_beats.json` | **Fish** | yes |
| `words` | `words <p>` | `audio/timing.json`, `episode1_beats.json`, `words.py` | `audio/words.json` | no | yes (~75 s cold) |
| `plan` | `python copycat/projects/<p>/plan/gen.py` | everything in `plan/`, `whitelist.json`, and `script.json` / `audio/timing.json` / `audio/words.json` for each of them that the `plan/*.py` files mention (the stage then waits for `audio` / `words`) | `shot_overrides.json` | no | no |
| `map` | `mapper <p>` | `script.json`, `timing.json`, `shot_overrides.json`, whitelist / curation / mapper_config / scenes, the franchise `vault.json`, `edit.json` of any `avoid_assets_from` project, mapper code | `edit.json`, `mapper_report.json` | no | no |
| `setup` | `produce setup <p>` | `edit.json`; done when no vault image is missing | vault images | no | no |
| `storyboard` (optional) | `storyboard <p>` | `edit.json` | `build/<p>/storyboard/` | no | no |
| `render` | `compositor <p> --crf 20 --workers N` | `edit.json`, `words.json`, the farm's own segment keys (images, fonts, captions, env knobs), renderer code | segments in `video/seg/`, `picture.mp4`, manifest, `captions.srt` | no | yes |
| `mux` | `compositor <p> --crf 20 --mux` (all segments cached: a concat) | render + audio fingerprints | `releases/copycat/<p>/master.mp4` (written to `master.tmp.mp4`, then renamed: a failed mux never touches an existing master; not run when the picture's frame count is wrong) | no | no |
| `qa` | `qa_verify <p>` | the master, `edit.json`, `timing.json`, `script.json`, `shot_overrides.json`, `whitelist.json`, the franchise `vault.json`, `voice_report.json`, `episode1_timeline_audio.json`, qa code | `qa_report.json` (must say `pass`) | no | yes |

A stage is **up to date** when its fingerprint (content hash of its inputs + the digests of the code modules that matter + its
config; `render_cache.file_digest`, never mtimes) equals the one recorded at its last successful run and its outputs are still there.
A stage that reruns and writes identical bytes does not invalidate its children (early cut-off).

Film level: `join` (`copycat.join`) -> `encode` (the delivery ffmpeg line, must stay under 400 MiB), same fingerprint rules.  Both write a temporary file next to the
deliverable and rename it only when they finished (the encode: only when it is also under the limit), so an existing `master.mp4` / `full_movie_1080p.mp4` is never replaced by a partial or oversized file.

## 2. Commands

| Goal | Command |
|---|---|
| What is stale and why, what it costs | `produce plan <p> [--why] [--json]` |
| Run exactly the stale stages | `produce run <p> [--audio] [--to STAGE] [--from STAGE] [--keep-going] [--force] [--storyboard] [--workers N] [--no-preflight] [--wait SECS] [--overwrite-plan] [--rebuild-released]` |
| Show what `run` would do | `produce run <p> --dry-run` (writes nothing, starts nothing: no state, no lock, no `video/seg/`) |
| A whole film | `produce film <prefix> plan [--why] [--json]` / `produce film <prefix> run [--join] [--encode] [--audio] [--keep-going] [--no-preflight] [--wait SECS] [--intro-title T] [--out DIR]` |
| Check the stored segments | `produce verify <p> [--deep]` |
| Free disk safely | `produce clean <p> --dry-run`, then `produce clean <p>`; `--all`; `--accepted` after acceptance |
| Disk overview | `produce disk` |
| Something is stuck / failed | `produce recover <p>` |
| A project finished before this scheduler existed (a release master that passed QA, no `pipeline/state.json`) | `produce adopt <p>` records the current state as accepted.  `produce run <p>` REFUSES such a project (exit 7) and `plan` says `next: produce adopt <p>`; `produce run <p> --rebuild-released` rebuilds it on purpose, over the master |

`plan` and `run` statuses: **up to date**, **stale** (will run), **blocked** (waits for an upstream stage, for `--audio`, or for an
unaccepted segment), **missing input**, **failed** (last run failed), **running** (another process).  Exit codes of `run`: 0 ok, 1 a stage
failed, 3 preflight errors or a crashed validator, 4 another heavy job / run is active, 5 audio needs `--audio`, 6 blocked (a segment is not accepted; or `shot_overrides.json` was hand-edited and the plan stage would overwrite it: `--overwrite-plan`), 7 refused to rebuild an accepted release (`adopt`, or `--rebuild-released`).

## 3. Preview (creative review, no master)
```
python -m copycat.produce setup <p>                   # fresh container: vault images
python -m copycat.produce plan <p>                    # what changed
python -m copycat.produce frames <p> --shots s012     # exact frames, seconds
python -m copycat.produce preview <p> --changed       # 960x540 + real audio of the changed shots
```
Previews live in `build/copycat/<p>/preview/` and never touch `releases/`.  They need the same upstream state (edit.json, audio): run
`produce run <p> --to map` first when the script or the plan changed (it includes `words` whenever the plan reads `audio/words.json`).

## 4. Full production of a segment
```
export FISH_API_KEY=proxy-injected                   # cloud sessions: the network proxy adds the real key. Never print or store a key.
python -m copycat.produce plan <p>                   # read the cost lines first
python -m copycat.produce run <p> --dry-run
python -m copycat.produce run <p> --audio            # without --audio the run STOPS at audio if any beat is uncached, and the audio child is cache-only
```
`run` calls `copycat.preflight.run(<p>, stage=...)` (when present; `script` before audio / words, `audio` before plan / map, `picture` from setup on) before the first stage; errors stop it (exit 3; each finding is printed with its code, location and `fix` line, waived ones are only counted) unless `--no-preflight`; a validator that crashes is not a pass either (exit 3, `--no-preflight` is the explicit way round).  One console line per stage plus
the stage's own progress lines.  Review the storyboard sheets and LOOK at frames from the master before accepting (`CLAUDE.md` policy 6);
`produce run <p> --storyboard` adds the sheets.

## 5. Incremental edits: what each one invalidates
| You change | Stages that go stale | What is really redone | Typical cost |
|---|---|---|---|
| **One narrator line** (text in `script.json`) | `audio`, `words`, `plan` (when the plan reads script / timing / words), `map`, `render`, `mux`, `qa` | 1 beat voiced by Fish (`plan` lists beat and characters; the run stops until you pass `--audio`); the timeline moves from that beat on, so `words` realigns every later beat, the mapper reruns, and the render redoes the shots **from the edit onward** (earlier shots are reused) | Fish: that line; words ~75 s x share of later beats; render: PERFORMANCE.md "dialogue line re-voiced" = ~4x faster than cold, ~560 s for a mid-segment line |
| **One dialogue beat** (speaker voice, whisper / shout) | same | whisper / shout / break beats are synthesised as **3 takes** (best of three): 3x the characters | as above |
| **One asset** (picture of one shot: edit `plan/plan_<sN>.py`, or `shot_overrides.json` for projects without `plan/`) | `plan` (if present) -> `map` -> `render` -> `mux` -> `qa` | the shot (+ the next one if it dissolves from it); audio and words untouched | ~25 s render + mux 10 s + QA ~3 min |
| **One camera / crop / grade / power** | same as one asset | the shot only | ~25 s render |
| A caption timing (kinetic page) | `words` -> `render` | shots where the caption is on screen | |
| `_config.timebase` (`shot` / `absolute`) | `audio` -> `words` -> `map` -> `render`... | the audio engine snaps its timeline to frames: everything downstream of the timing | no Fish calls, minutes |
| `whitelist.json` | `plan` (if present) -> `map` -> `render` -> `mux` -> `qa` | the shots whose asset changed; `qa` always | as one asset |
| Renderer code (`compositor.py`, `scene.py`, ...) | `render` -> `mux` -> `qa` | everything | cold render ~30 min |
| `audio_drama` or its helpers (music, sfx, mix) | `audio` -> `words` -> `map` -> `render`... | cached beats cost nothing; the mix reruns | minutes, no Fish calls |

`produce plan <p> --why` shows the reason per stage in editor terms, e.g.
`script.json changed: beats b041, b099 text; b120 speaker` (compared with the per-beat hash map recorded at the last successful audio run),
`shot_overrides.json changed: shots s031 crop, s077 asset`, `renderer code changed: compositor.py`, `previous run failed at mux: exit 1: ...`.

Caveats: if `plan/gen.py` exists, edit `plan/plan_<sN>.py` / `cfg_base.json`, **not** `shot_overrides.json`: `gen.py` overwrites it.  `plan` reports a
hand edit of `shot_overrides.json` as a conflict and `run` STOPS on it (exit 6, nothing is overwritten); `--overwrite-plan` lets `gen.py` replace the hand edit.  Timing edits are not shift-invariant (PERFORMANCE.md).

## 6. Money rules
* The audio stage never runs without `--audio` unless the Fish cache provably covers **every** beat.  The check (`produce plan`, `run`) walks the script with
  `audio_drama`'s own voice / text / speed / temperature logic and looks each request up in `assets/cache/fish-audio/` exactly as `FishClient.synth` does
  (`fish_audio.cache_path`; hit = file exists and is longer than 0.2 s).  It never calls the API.  If it cannot run, it counts as "may cost money".
* Without `--audio` the audio child process is cache-only (`audio_drama --fish-offline`, i.e. `COPYCAT_FISH_OFFLINE=1`): a clip missing from the cache raises instead of calling Fish.
  A cached clip that `ffprobe` cannot be run on (timeout on a busy machine) is probed again, then used as is with a warning: it is never re-synthesised because a checker tool failed (plan agrees).
* A speaker without a Fish voice makes `audio_drama` fall back to local Piper for the WHOLE script: the plan prints that (`voice: FALLS BACK to local Piper ...`), it costs nothing but changes the voices.
* A fresh container has an empty Fish cache: re-voicing an old segment there costs the whole script.  Do not run `--audio` on an old segment unless asked.
* Beats are billed by text: the plan line gives beats, characters and API calls (3 per best-of-three beat).

## 7. Resources
One CPU-heavy stage (`audio`, `words`, `render`, `qa`, `encode`) at a time per container.  `run` looks at `copycat.renders` (renders of other projects, or of this one,
started by any command) and at `build/copycat/.pipeline-heavy.lock` (other `produce run` processes).  Busy: it stops with exit 4 and says who; `--wait 3600` waits
instead.  Cheap stages (`plan`, `map`, `setup`, `mux`, preflight) run alongside a render.  The render gets `--workers` = CPU budget shared with the other renders.
Two `produce run` on the same project are refused (`pipeline/run.lock`: pid + process start time, published atomically; a dead or recycled pid is a stale lock and is taken over; an empty lock younger than 10 s belongs to a run that is starting).

### Released segments and engine updates
A released segment (QA-passed `master.mp4`) is never rebuilt as a side effect. `produce run` refuses it (exit 7) in two cases:
it has no recorded state (made before the scheduler), or its only stale reason is that engine code changed since it was
accepted. In both cases `produce adopt <p>` records the existing outputs as accepted under the current code, and
`produce run <p> --rebuild-released` rebuilds on purpose. Any real edit to the project (script, overrides, images, config)
is not held back: it rebuilds what depends on it as usual.

## 8. Failure and resume
A failing stage prints its name, the command, the last 20 log lines, the log path and the exact command to resume (it repeats the flags of the failed invocation: `--audio`, `--to`, `--no-preflight`, `--workers`, ...), and exits non-zero.  **Resume = the same command**:
finished stages are skipped, the farm keeps every verified segment.  A run killed mid-stage (container restart, Ctrl-C) is detected through its pid + start time and shown as
`interrupted`.  `--keep-going` continues with stages that do not depend on the failed one.  A `state.json` of another version (or an unreadable one) is not discarded silently: `run` renames it to `state.json.v<N>.bak` (`state.json.corrupt.bak`), says so, and starts from an empty state.  `produce recover <p>` diagnoses (lock, failed or interrupted stage, invalid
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
python -m copycat.produce clean <p> --accepted     # + video/ and audio/master.wav, only if releases/copycat/<p>/master.mp4 exists, qa_report.json passes AND render, mux and qa are recorded ok for the CURRENT inputs
python -m copycat.produce clean --all --accepted --dry-run
```
`<p>` must be exactly one directory of `copycat/projects/` (`.`, `..`, paths and the empty string are refused).  The segment gc needs the current `picture_manifest.json`: when it is missing or any manifest is unreadable (an interrupted first render) every segment is kept, only `.part` files go, and `verify` says so instead of recommending a clean.  A newer, not yet accepted revision keeps its cache under `--accepted`.  Only paths inside `build/copycat/<p>/` are ever touched; never `releases/`, `assets/cache/fish-audio`, per-beat clips or another project.  A project whose render is running is skipped.
After `--accepted` the project still reads as up to date; if you later edit it, the stages that need the removed files rerun (the plan says so, including the cost).

## 11. Film
```
python -m copycat.produce film naruto-1000y-p4 plan
python -m copycat.produce film naruto-1000y-p4 run --audio --join --encode
```
Segments `<prefix>-s1..sN` that exist, in order.  Pass 1 prepares every segment up to the mapper (`run --to map`: audio, words when the plan reads them, plan, map; audio and plan may run ahead); pass 2 renders one segment at a time.
`--join` runs `copycat.join` into `releases/copycat/<prefix with -pN -> -partN>` (override: `--out DIR`, `--intro-title`), `--encode` the delivery encode
(refused above 400 MiB).  Join and encode have fingerprints (the segment masters, captions, edit files): a finished join or encode is not repeated.  A segment
without a master and a passing `qa_report.json` blocks the join.

**Per-segment delivery encode and its benchmark.**
```
python -m copycat.encode_bench naruto-1000y-p4-s2 --full --alternatives --deliver segment2_1080p.mp4 --out benchmarks/delivery_encode_p4s2.json
```
Refuses a master without a passing `qa_report.json`.  Encodes the production delivery spec (x264 `-preset slow -tune animation`, ABR 900k,
VBV 5000k/10000k, zone `0,1200,b=3.0` for the cold open, AAC 128k, faststart) on three 40 s excerpts (start, middle, end), or the whole master
with `--full`; `--alternatives` adds preset medium, two-pass slow and preset veryslow on the same excerpts.  Each run reports wall time, child CPU
seconds, size, bitrate and PSNR/SSIM against the master.  `--deliver NAME` moves the full production encode into `releases/copycat/<p>/NAME`
(atomic rename of a finished file).  Work files and the ffmpeg log go to `build/copycat/<p>/encode_bench/`.  Run it when no render is active,
or the timings measure the contention, not the encoder.
