# Codex brief: the Pre-Production Factory for the "What If" audio dramas

> Paste everything below the line into Codex. It was written from the real Segment 2/3 productions, so it spells out
> the checks that cost us review rounds last time. Codex should treat it as the spec and the repo as the source of truth.

---

## 0. Your role and the outcome

You are the principal engineer and creative-production systems architect for this repository. Build a **working
pre-production factory**. It turns a one-line "What If" premise into an approved, validated **production package**.
The existing `copycat/` engine can voice, render and QA that package with no manual fixes.

"Done" means three things:
- a real premise went through the factory end to end;
- the package passes this repo's native validators;
- you measured how much manual work it removed.

A mock-up, a design doc or a pile of TODOs is not done.

You work on your own branch. A separate Claude Code session is producing the episodes on its own branch
(`ccr-3c48c771-jp052b`). The two of you share assets through the protocol in section 7. Keep to it exactly.

## 1. Hard boundaries (breaking any of these fails the task)

1. **Branch.** Create `codex/preproduction-factory` from the latest `ccr-3c48c771-jp052b`, and commit only there.
   - Never push to `main`, `ccr-*` or `claude/*` branches.
   - Never force-push.
   - Never open a PR unless the owner asks.
2. **Do not modify these:**
   - The renderer. That means any module the compositor, render farm or QA imports to make pixels or sound:
     `compositor`, `render_farm`, `render_cache`, `scene`, `vfx*`, `captions_kinetic`, `duo`, `cards`, `stamp`,
     `scoreboard`, `audio_drama`, `music`, `sfx`, `sound_design`, `qa_verify`, `frame_qa`, `mapper`, `timebase_switch`.
     CLAUDE.md rule 15 says renderer changes must be pixel-exact and owner-approved; you do not need any.
   - Anything under `releases/`.
   - Any existing `copycat/projects/*` directory. **Part 4 (`naruto-1000y-p4-*`) is in active production.** Read it, never write it.
   - `build/`, `assets/cache/**/vault.json` (see section 7 for how to add assets without editing it).
3. **Extend, don't fork.** New code goes in a new package, `factory/` (or `copycat/factory/`, but only if it is pure
   additions). Import the engine and call its CLIs; never copy them.
   - If an engine module truly needs a hook, add a small backwards-compatible function.
   - Prove it changes no output: `python -m copycat.bench verify <project> --golden <dir> --tol 0` plus
     `python -m copycat.produce selftest <project>`.
4. **Money.** No metered API calls unless a provider is explicitly enabled with a budget (section 6).
   - Default mode spends **$0**.
   - Never call Fish Audio (voice) from the factory, because voicing is the production session's job.
   - Never print, log, commit or ask for a secret. Read `.env` key **names** only.
   - Never send the owner's name or email to any outside service.
5. **Nothing leaves the repo.** No publishing, uploading or posting, no YouTube API calls, and no external messages.
6. **Validators report, never rewrite** (CLAUDE.md rule 14).
   - The factory may *propose* fixes and apply them to **its own drafts**.
   - It must never edit a script just to silence a check.
   - An explicit waiver goes in `preflight_waivers.json`, and every waiver needs a reason.
7. **Domain isolation.** This repo also holds a true-crime series (`series/five-messages/`, `episodes/`) and Black
   Clover projects (`bc-*`).
   - Everything the factory makes uses the engine's own domain and franchise values: `domain: "anime_naruto"`,
     `franchise: "naruto"` for Naruto (preflight and the mapper require them). The "What If" format is a separate
     package field, `format: "whatif"`. Do not invent a new domain value. (Decision 2026-12-09, see `handoff/codex/README.md`.)
   - Never mix assets or vocabulary across domains (see `copycat/domain_gate.py` and `copycat/franchise.py`).
   - Do not delete or move existing data.
8. **Read CLAUDE.md first.** All 15 rules apply to you as well as to the production session.

## 2. Inspect before you build (write the findings down first)

Read these and write `factory/docs/SURVEY.md` before you write any code. List what each one already does, so you reuse it instead of rebuilding it.

**Contracts and runbooks**
- `CLAUDE.md`, `copycat/CONTRACT.md`, especially:
  - section 1: the script contract;
  - section 34: shot timebase;
  - section 35: living camera.
- `docs/PRODUCTION.md`, `docs/PREFLIGHT.md`, `docs/ENGINE_DECISIONS.md`, `docs/ART.md`, `docs/ORIGINAL_IP.md`,
  `docs/PART3_STRATEGY.md`, `docs/CREATIVE_REVIEW.md`, `docs/THRILLER_STYLE.md`.
- `SPRINT.md`, `PERFORMANCE.md`, `handoff/CHECKPOINT.md`.

**Validators**
- `copycat/preflight.py`: one validator for narrative and technical checks, with `--stage script|audio|picture|all`,
  `--film`, `--json` and `--remediate`.
- `copycat/script_tools.py`.
- `copycat/handover.py`: `build|check <p>` and `film <prefix>`, using curated `story` continuity
  (alive / dead / dead_may_speak / changed_from_original / locations / promises / running_jokes / notes).
- `copycat/qa_verify.py`.
- `copycat/neardup.py`.
- `copycat/domain_gate.py`.

**Pictures**
- `copycat/mapper.py`: beat-to-image matching and its scoring.
- `copycat/whitelist.py`: hand-verified labels such as scene / time / who.
- `copycat/vault_fetch.py`: restores git-ignored images from `source_url` and checks them by dHash.
- `copycat/scene.py`: `sc_` composite scenes.
- `copycat/sharingan_edit.py`: eye edits.
- `copycat/inserts*.py`, `copycat/clone_grid.py`.
- Per-project `plan/` scripts, which show how the editor really pins shots: `pin()`, `duo()`, `cuts()`, crops, power FX.
  - `copycat/projects/naruto-1000y-p4-s3/plan/plan_s3.py`
  - `wl_s3.py`
  - `gen.py`
  - `cfg_base.json`

**Packaging**
- `copycat/packaging.py`: titles, description, chapters, tags, pinned comment.
- `copycat/thumbnail*.py`: eight working thumbnail builders. Generalise these; do not replace them.
- `copycat/shorts.py`: 9:16 Shorts driven by `shorts.json`.
- `copycat/delivery.py`, `copycat/encode_bench.py`.

**Voice and pronunciation**
- `copycat/voicecast.py`, `copycat/cast_director.py`, `copycat/registers.py`, `copycat/pronunciation*.py`.

**Released references**
- `copycat/projects/naruto-1000y-p4-s{1,2,3}/`: `script.json`, `brief.md`, `handover.json`, `whitelist.json`,
  `preflight_waivers.json`, `plan/`.
- `releases/copycat/naruto-1000y-p4-s3/`: `youtube_metadata.json`, `qa_report.json`, the thumbnails and `captions.srt`.

Then run the validators on a released segment, so you know the baseline is green before you start:
```
python -m copycat.preflight naruto-1000y-p4-s3 --json
python -m copycat.handover check naruto-1000y-p4-s3
python -m copycat.produce status naruto-1000y-p4-s3
```

## 3. What the factory produces: the production package

For each episode the factory produces one directory, `factory/packages/<series>/<episode-slug>/`, laid out like this:

```
package.json            # manifest: versions, hashes of every file, provider usage + cost, approvals, validator results
premise.md              # the owner's premise + the approved creative direction (frozen at approval)
bible_delta.json        # what this episode changes in the series bible (characters, eyes/powers, locations, promises)
packaging/
  titles.json           # 3-5 candidates, each <=100 chars, CTR rationale, the chosen one
  thumbnail_concepts.md # 2-3 concepts: subject still ids, <=3 words of text, layout, why it pops at 120 px
  hooks.md              # cold-open hook, chapter-end cliffhangers, retention beats with timestamps targets
segments/
  s1/ s2/ s3/ s4/       # each is a drop-in copycat project directory:
    script.json         #   EXACT existing contract (CONTRACT.md section 1); see section 4
    brief.md
    plan/cfg_base.json  #   _config: {"timebase": "shot", "camera_profile": "living", ...}  (rule 13; set BEFORE voicing)
    whitelist.json      #   candidate stills per beat, labelled (scene/time/who) for copycat.whitelist
    picture_plan.json   #   per beat: ranked still candidates + crop/zoom + composition notes + provenance ids
    preflight_waivers.json (only if needed, every waiver with a reason)
    shorts.json         #   2-3 Shorts specs in copycat.shorts format (whole beats, 40-58 s incl. end card)
handover/series_state.json  # continuity state after each segment (feeds the next segment and handover check)
assets/manifest.json    # every image the package needs: id, sha256, dHash, source_url, licence/provenance, crop specs
reports/                # validator output, counter proof, image-match report, manual-work metrics
```

Two commands work on the package:
- `factory install <package> --as naruto-<series>-pN` copies `segments/sK/` into `copycat/projects/<id>-sK/`. It
  **refuses to overwrite** an existing project.
- `factory export <package>` writes one `.zip` with a SHA-256 manifest.

After install, the existing commands must work unchanged:
`python -m copycat.preflight <id>`, then `produce run <id> --audio`, then `produce preview` and `produce <id>`.

## 4. The script contract (match it exactly; read a released `script.json` to confirm)

**Top level:** `id`, `domain`, `franchise`, `title`, `part`, `segment`, `registers`, `beast`, `target_wpm`, `targets`
(`words`, `beats`, `narr_share`, `stamps`, `dirs`, `sfx`, `narr_min`, `min_chars`, `reveals`, `punch`), `loops_carried`,
`revision`, `cast`, `chapters[]`.

**Each chapter:** `id`, `numeral`, `title`, `card_seconds`, `music`, `music_changes`, `beats[]`.

**Each beat:** `id`, `speaker`, `text`, `register`, `direction`, `emotion`, `pause_class`, `pause_after_ms`,
`visuals[]` with `subjects`, `location`, `mood`, `shot`, `query`.

Rules:
- Generate against a JSON Schema derived from the released scripts.
- Validate with `copycat.script_tools` and `copycat.preflight --stage script`.
- Chapter numerals continue across segments (S3 had IX–XII).

## 5. Lessons that cost us review rounds: encode every one as an automatic check

Each of these became a manual fix during Segments 2 and 3. Each must become a factory check that runs before the
owner sees the package. Put them in `factory/checks/`, and give each one a unit test built from the real case.

| # | Check | Real failure it prevents |
|---|---|---|
| C1 | **Power and eye state per character per era.** Bible facts: Sasuke has his own Mangekyo (Part 4 S1 b064) and the Rinnegan (S1 b077), but **never** the Eternal Mangekyo while Itachi lives. A still whose labelled eye state contradicts the bible is rejected. | The fix editor picked `nr_1245` (Eternal Mangekyo) in S3, which we caught by hand. |
| C2 | **Era and age match.** Baby or infant stills only on birth or infancy lines. Outfits and age must match the era of the line. | Baby-Naruto stills appeared on adult lines. |
| C3 | **Caption band.** Burned captions occupy y ≥ 780 of 1080. On a speaking shot, the speaker's mouth and chin must sit above that line after crop and zoom. Use the face boxes or mattes from `assets/cache/naruto/mattes` where present. | Captions covered faces. |
| C4 | **Freeze-safe motion.** QA runs `freezedetect n=-60dB d=0.7` on the **x264-encoded** master. A slow push on a soft image or an `sc_` composite reads as "frozen" after encoding, even when the PNG frames differ. Predict this from encoded test clips, not PNGs. Use a `cam_amp` floor of about 1.0 on soft or composite holds over about 0.7 s. | S3 shot s164 failed QA twice, at `cam_amp` 0.3 and then 0.5. It passed at 1.0. |
| C5 | **Reuse caps.** A single still is used at most 4 times per segment, and never twice within 45 s (the QA anti-repetition gate). Near-duplicates count as the same image (`copycat.neardup`, dHash). | Repetition flags at QA. |
| C6 | **Counter mathematics.** Spoken counters (years, clones, lives) must equal start + per-segment increments: S3 had 225,000 years per segment, reaching 775,000. The on-screen scoreboard ticks must match the spoken numbers. Generate a `counter_proof` table per segment and fail on any mismatch. | Counter accuracy was a named QA item for every segment. |
| C7 | **Continuity.** Nobody dead speaks unless listed in `dead_may_speak`. No retired characters: for example, no Kaguya in Part 4. Promises and running jokes carry forward. Use `handover check` and add factory-side checks for anything it does not cover. | Hand-checked each segment. |
| C8 | **Spoken copy rules.** Never say the word "canon". Naruto's voice and casting never change. Pronunciations come from `pronunciation_naruto.py`. | Owner rules. |
| C9 | **Timebase and camera set before voicing.** `plan/cfg_base.json` `_config` has `"timebase": "shot"` and `"camera_profile": "living"`. Living camera applies only to stills held more than 6 s, never to `sc_` composites. | CLAUDE.md rule 13. |
| C10 | **Packaging limits.** For each check below, verify it against a real file, not the spec. | Every segment needed these by hand. |

C10 covers these packaging limits:
- Titles ≤ 100 characters.
- Chapters taken from the real `build/copycat/<p>/audio/timing.json` card times once voiced. Before voicing, use estimated
  times and label them as estimates.
- The first chapter is at 0:00, and there are at least 3 chapters of at least 10 s each.
- A pinned comment that asks one specific question.
- Thumbnails at 1280×720, under 2 MB, JPG and PNG, built from real vault stills with no more than 3 words of text, and the text never over a face.

## 6. Deterministic vs model work: providers, costs, budgets

Split every step into one of two kinds, and label each step that way in the docs and in the UI.

**Deterministic** (free, reproducible, always on):
- schema generation and validation, all checks in section 5, counter maths, continuity state;
- the image index and search, dHash duplicate detection, crop and composition maths;
- thumbnail compositing using `copycat.thumbnail*`, Shorts specs, chapters, packaging, install and export.

**Model-assisted** (optional, pluggable):
- premise expansion, story beats and dialogue drafting;
- title and hook ideation;
- image tagging of untagged stills (vision);
- optional image generation.

Provider rules:
- One small interface, `factory/providers/` (`generate_text`, `tag_image`, `generate_image`). Each provider reports
  `cost_estimate()` before a call and `cost_actual` after it.
- Configure providers in `factory/providers.toml`: enabled flag, model, price per unit, **hard budget per run** and per month.
- Every call is logged to `package.json` → `provider_usage` with tokens or units and cost.
- When the budget is reached, the factory stops and reports. It never degrades silently.
- The default provider is `manual`. It writes a precise prompt file for a human or for the Claude session to answer,
  then ingests the answer, so the whole pipeline runs at $0 with no API keys.
- A `local` provider is fine if it needs no paid service.
- Paid providers ship **disabled**. Enabling one is the owner's decision.
- Image generation must be marked as generated in provenance, and it must never pass as an approved source still.
  Default: off.

## 7. Sharing assets with the Claude Code production session (exact protocol)

Git carries code and small data. Images do not live in git (`assets/cache/naruto/images` is about 870 MB and
git-ignored). Use this protocol so both sessions can reproduce each other's state:

1. **Code and packages: git.**
   - You push `codex/preproduction-factory`.
   - The Claude session runs `git fetch origin codex/preproduction-factory`, then reads or cherry-picks from it.
   - Never commit images, audio or video. Keep packages text-only; images go in by reference.
2. **Existing stills: by id.**
   - Refer to vault assets by their id (`nr_0925`, `sc_0341`, …).
   - Either session restores the files with `python -m copycat.vault_fetch <project>` (or `python -m copycat.produce
     setup <project>`). It downloads from `source_url` and checks dHash.
3. **New stills you find: a sidecar file, never `vault.json` itself.**
   - Write them to `factory/assets/vault_additions.json`, with the same entry shape as `assets/cache/naruto/vault.json`
     (`assets` dict): `source_url`, `dhash`, `sha256`, `w`, `h`, `tags`, `provenance` (page URL, retrieved date,
     licence note) and `domain` / `franchise`.
   - Provide `factory vault merge --dry-run` so the production session can review the additions and merge them.
4. **Derived assets: by recipe.**
   - Crops, `sc_` composites, eye edits, thumbnail layers and mattes are stored as specs (JSON plus a builder command),
     not as pixels.
   - Anything derived must rebuild bit-identically from its spec plus the source stills. Store the expected sha256 for each.
5. **Large binaries, when unavoidable.**
   - Put them in `assets/manifest.json` with a sha256 and a rebuild command or a fetch URL.
   - Never put them in git and never rely on a container's local disk; containers are ephemeral.
6. **Handoff note.**
   - Each time you finish a milestone, append to `factory/HANDOFF.md`: what changed, the commands to reproduce it,
     open issues, and which package is ready.
   - Do not edit `handoff/CHECKPOINT.md`; it belongs to the production session.

## 8. Image library and beat matching

- **Index.** Build `factory/index/` as a SQLite database (FTS5) over the vault plus `vault_additions.json`.
  - Fields: character(s), expression, outfit, era/arc, action, location, time of day, shot size, eye/power state,
    visual quality (resolution, blur, JPEG artefacts, letterboxing, watermark/subtitle burn-in), dHash, near-dup cluster,
    usage history (which released segments used it, and how often).
  - Seed it from existing labels: the `whitelist.json` files, `frame_inventory.json`, `scenes.json` and vault `tags`.
  - Only *add* labels with a vision provider when one is enabled. Otherwise produce a labelling queue.
- **Search.** `factory images search "sasuke rinnegan night close angry"` gives ranked results with the reasons for each rank.
- **Matcher.** For each beat's `visuals[]`, return the top-k candidates:
  - hard filters first (C1, C2, C5, C7 and domain);
  - then scoring (subject, mood, location, shot size, quality, freshness across the series);
  - then a crop and zoom proposal that satisfies C3, with a composition note.
  - Output `picture_plan.json` and a `whitelist.json` that the existing mapper accepts.
- **Contact sheet.** `factory images sheet <segment>` renders a contact sheet of the chosen still per beat, with beat id
  and line. A human (or the Claude session) must be able to review a segment's picture plan in one image.
- **Provenance** is recorded for every image used: source, retrieval date and any edits.

## 9. Interface and approval gates

Build a simple local interface. Provide a CLI, plus a single-file local web UI (stdlib `http.server` or similar; no
build step, no external CDN dependence required). The flow:

1. **Premise.** The owner types a premise and chooses an existing series or a new one.
   - Existing series are discovered from `copycat/projects/*` prefixes and their `handover.json`.
   - Choosing an existing series loads its continuity state.
2. **Direction (approval gate 1).** The factory shows logline, stakes, a four-segment arc, ending, the cast with eye/power
   states, the counter plan, 3–5 titles and 2–3 thumbnail concepts, plus a cost estimate for any model steps.
   The owner approves, edits or rejects. **Nothing else is generated before approval.**
   - The approval is written to `package.json` with a timestamp.
   - `premise.md` is frozen at approval.
3. **Generation.** Four segment scripts, picture plans, packaging and Shorts. Every check from section 5 and every
   native validator runs. Violations are corrected *in the draft* where a deterministic fix exists, for example:
   - a reuse cap: swap to the next candidate;
   - a caption-band crop: re-crop;
   - counter maths: recompute;
   - a freeze-risk shot: raise `cam_amp`.
   Story-level problems are reported, not auto-rewritten.
4. **Review (approval gate 2).** One page shows:
   - validator results (green/red, with findings);
   - counter proof;
   - contact sheets;
   - titles, description and pinned comment;
   - the thumbnail render;
   - Shorts plan;
   - cost spent.
   The owner approves, then the factory exports the package.

The CLI mirrors this: `factory new`, `factory direction --approve`, `factory generate`, `factory check`,
`factory review`, `factory export`, `factory install`.

## 10. Tests and acceptance evidence (all required)

1. **Round-trip a released segment.** Using `naruto-1000y-p4-s3`:
   - Import its `script.json` and the whitelist and plan into a package.
   - Run every factory check.
   - Show the factory raises **zero false errors** on shipped, QA-passed material. Explain any warnings.
   - Show it **would have caught** the real S3 problems: seed the `nr_1245` Eternal Mangekyo pick (C1), the s164
     `cam_amp=0.3` hold (C4) and a caption-over-chin crop (C3), and assert each one is flagged.
2. **A new, unpublished concept, end to end.** Use the `manual` provider, answering its prompt files yourself in-repo,
   so it costs $0. Produce a full four-segment package:
   - `factory install` it into a **scratch** project id (e.g. `naruto-factorytest-s1..s4`; delete it from your branch
     before finishing or keep it under `factory/examples/`);
   - pass `python -m copycat.preflight <id> --stage script` (and `--stage all` as far as is possible without audio)
     for all four segments;
   - pass `python -m copycat.handover check` where applicable;
   - produce rendered thumbnails and contact sheets.
   - Do **not** voice it (Fish costs money) or render it.
3. **Deterministic re-runs.** The same inputs plus the same provider answers must give a byte-identical package (hash
   the manifest).
4. **Unit tests** in `tests/factory/` for every check C1–C10, the schema, the counter maths, the matcher filters, the
   manifest and export. `pytest -q` must be green, including the existing `tests/`.
5. **Manual-work metrics** in `factory/reports/manual_work.md`. Compare against the S2/S3 history in
   `handoff/CHECKPOINT.md` and the git log:
   - number of owner touch-points;
   - review rounds;
   - hand-pinned shots;
   - packaging items written by hand;
   - minutes spent on each.
   Measured numbers only; label any estimate as an estimate.
6. **Evidence bundle** in `factory/reports/EVIDENCE.md`:
   - commands run with exit codes;
   - validator summaries (no multi-thousand-line dumps);
   - paths of contact sheets and thumbnails;
   - package hash;
   - cost spent ($0 expected);
   - a list of what is **not** verified and why.

## 11. Documentation

- `factory/README.md`: a quick start (five commands from premise to installed package), an architecture diagram in
  text, and which steps are deterministic and which are model-assisted.
- `factory/docs/OPERATIONS.md`: provider configuration, budgets, approval gates, the asset-sharing protocol (section 7),
  failure recovery, and how to add a new franchise.
- `factory/docs/CHECKS.md`: each check, the real incident behind it, and how to waive it with a reason.

## 12. Working method

- Make small commits with clear messages. Run `pytest -q` before each push.
- Iterate until the acceptance evidence in section 10 is real. If something cannot be finished, say exactly what is
  missing and what is needed to finish it.
- Review your own claims critically. Open the contact sheets and thumbnails and look at them; do not infer them from code.
- Keep console output short. Summarise validator results, and never paste whole files or long ffmpeg logs into reports.
- If a decision is irreversible, spends money, publishes anything, or touches production data, **stop and ask the owner**.
- For everything else, use your judgement and keep moving.
