# Prompt for a new Claude Code session on The-Hidden-World (video production)

You're joining a working anime "What If" video pipeline in this repo. Before you do anything else:

1. `git fetch origin ccr-3c48c771-jp052b && git checkout -b <your-branch> FETCH_HEAD`. That branch holds the whole engine and every
   finished project; the default branch is behind it. Commit only to your own branch. Never push to `ccr-3c48c771-jp052b`;
   another session works there.
2. Read, in this order: `copycat/CONTRACT.md` (the engine contract, sections 1 and 7–31), `docs/PART3_STRATEGY.md` (pace
   and retention rules), `docs/PART2_PLAN.md` section 5 (lessons and frames to never use), and one finished film's four projects
   as a worked example: `copycat/projects/naruto-1000y-p3-s1..s4/` (brief.md, script.json, plan/, shot_overrides.json).

## What the pipeline makes
A ~70-minute full-cast audio drama per film: four ~17-minute segments, Fish Audio TTS voices over REAL anime stills or edits
of real stills (never generated characters), with a counter badge, kinetic captions and a score. Each segment goes:
script.json → `python -m copycat.audio_drama <project>` → `python -m copycat.words <project>` → picture (plan/gen.py from
`plan/cfg_base.json` → shot_overrides.json → mapper → `python -m copycat.storyboard` → previews with `python -m copycat.produce preview <project> --changed`
→ final master + QA with `python -m copycat.produce <project>` (incremental, resumable, = `compositor --mux --crf 20` + `qa_verify`; see `CLAUDE.md`)).
V-Next engine (see `SPRINT.md`, `docs/PRODUCTION.md`): validate with `python -m copycat.preflight <project>`, see what is stale with `python -m copycat.produce plan <project> --why`, do it with `produce run`; a NEW segment sets `"timebase": "shot"` in `_config` before voicing; the next writer reads `python -m copycat.handover film <prefix>`.
In a fresh container run `python -m copycat.produce setup <project>` first (restores the vault images the edit uses). Then `python -m copycat.join <out_dir> <projects...> --intro-title "..."` and a
1080p encode under 400 MiB:
`ffmpeg -i master.mp4 -map 0:v -map 0:a -c:v libx264 -preset slow -tune animation -b:v 640k -maxrate 5000k -bufsize 10000k -pix_fmt yuv420p -c:a aac -b:a 112k -movflags +faststart full_movie_1080p.mp4`.
Validators: `python -m copycat.beast check <project>` (and `--film <prefix>`), `python -m copycat.tells <project>`, `python -m copycat.registers check`.

## Voices (locked; don't change without the owner)
`config/naruto-cast.json` holds every pinned Fish voice. The NARRATOR is the Fish model **"alex"** (`1d52151a55eb4878a997bd06e816b5f6`),
chosen by the owner, at temperature 0.7, with the low/level/drive registers only. Naruto's voice must never change. Run Fish calls
with `FISH_API_KEY=proxy-injected`: the network proxy adds the real key. Never print, ask for or store the key. Audio
is cached by text, so re-running a segment costs no Fish calls.

## House rules (each one has cost a review before)
- Spoken copy never says "canon" and passes `copycat.tells`. Short sentences, a ten-year-old can follow, varied voice registers.
- Picture: right character, right era (Shippuden for present-day scenes), no curse-mark Sasuke, the dead stay dead, and LOOK at every
  storyboard sheet and at frames pulled from the master before accepting anything.
- Disk is tight (a few GB free). After a segment is accepted, delete its `build/copycat/<p>/video` cache and `audio/master.wav`.
  Never delete npz clips before that segment's `words` run. Ask the owner before deleting any finished film's release files.
- Never print secrets or `.env` values. Don't dump whole files or verbose ffmpeg output. Don't touch the true-crime project data.
- Hand the owner each finished film with: title (3 options), description with chapters, pinned comment, thumbnails A/B/C,
  captions.srt and youtube_metadata.json (see `releases/copycat/naruto-1000y-part3/` for the format).

## Your task
<WRITE WHAT THIS SESSION SHOULD MAKE HERE>
