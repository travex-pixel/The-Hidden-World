# Creative review: `naruto-1000y-p4-s1` master (1920x1080, 1052 s)

Method: about 60 stills pulled from `master.mp4` plus data from `edit.json` (264 shots, mean 4.0 s, 124 with `power`, 157 narrator beats).
Contact sheets (scratch, not committed): `/tmp/claude-0/-home-user-The-Hidden-World/34309135-d8a6-5aa6-94f3-9e908abc2fc8/scratchpad/cr/` ->
`dlg.png` dialogue, `duo.png`, `pow.png`, `grid.png`, `scn.png` composites, `tick.png`, `night.png` (night + cards), `seq.png` 4-shot runs, `mot.png` motion, `soft.png`/`crop190.png` soft sources, `cmb.png` combat.

## 1. What works (keep)

| Keep | Evidence |
|---|---|
| Hero composites sell the premise | s001 (moon + Naruto + clone carpet), s023 (crowd field to the monument). Strongest frames in the film |
| Cutting rhythm in action runs | s106-s109 (4.2/2.1/1.9/2.0 s): face, brush, kunai insert, fight. Variety of scale does the work; `seq.png` |
| Ticks land on a cut | short 1.2 s `surge+impact` shot at each tick: s027, s060, s086, s091, s145, s171, s186, s217, s239, s250 |
| Kinetic captions | lit word reads on every sampled frame; label above line; badge never touches faces (`dlg.png`) |
| `speed_burst` / `impact` | s021, s078 read as energy: lines plus zoom, gone in under a second, then the plain frame rests |
| Night grade | s018 (tree), s133 (Hinata), s154: cohesive, readable, cool. The flash-forward grey (s006) is distinct |
| Duo `side` / `diag` | s055 (Kakashi / Naruto reply), s150 (Kurama bars): clear who speaks, reaction pop works |
| Clone grid as a texture wall | s238, s249: the count reads as mass; tile darkening makes the badge pop |
| Chapter cards | s019, s070: restrained, on-brand, short (2.1 s) |

## 2. Ranked improvements (impact / (render cost + effort))

Cost baseline: plain still ~12 ms/frame. "Opt-in" = new `_config` flag; absent flag = identical pixels and segment hashes.

**1. Living holds (ambient motion on environment and repeated stills)**
- Now: s031 (6.7 s hospital, 10 % push is barely visible), s037 (5.1 s), s190, and the red-moon composite `sc_0302` shown twice, s129 (6.0 s) + s252 (8.3 s): 14 s of near-identical frames (`scn.png`, `mot.png`).
- Change: mapper rule: NARRATOR shot, tag `establishing|wide`, >= 3.5 s, no `power` -> `vfx: ["dust"]` (already in `vfx.py`; the mapper only adds it from beat data). Add `ambient: "breath"` = +-2 % exposure at 0.2 Hz (embers on moon / fire scenes).
- Data: `_config.ambient: {"auto": true, "min_s": 3.5}`; per-shot `vfx` / `ambient`.
- Cost: dust ~3-6 ms (sprites); breath = one uint8 LUT or scalar multiply, ~2 ms. Risk: low (subtle). A/B: `produce preview --shots s031,s037,s129,s252`, with and without.

**2. Mouth-clear framing (face anchor)**
- Now: caption sits on the mouth/chin in about 6 of 9 dialogue close-ups: s004 (Sasuke), s041 (Naruto), s118, s197, s229 (Minato), s211 (`dlg.png`, `cmb.png`). The lip shape and expression carry the line.
- Change: one-time per-asset face box (anime cascade or the existing `isnet` matte bbox) cached into `vault.json tags.face {cx, eye_y, chin_y}`. Mapper picks `crop.y` / `focus` so eyes land at 0.30-0.42 and chin <= 0.70 when zoom has room; otherwise lowers zoom or flags the shot in the preflight report.
- Data: `tags.face`; mapper rule `mouth_clear: true`; `shot_overrides` still wins.
- Render cost: 0 (framing is data). Effort: medium (detector + cache). Risk: low; A/B: auto-metric (% of speaking close-ups with chin in band y > 0.72) plus 12 side-by-side frames.

**3. Camera profile "living" (duration-scaled, exit in motion)**
- Now: every move is `ease_io` and +-6-10 % regardless of length, so each shot starts and ends stationary and a 6.7 s shot moves at 45 % of the speed of a 3 s one (`compositor.camera_path`). Mechanical metronome; cuts land on dead frames.
- Change: `_config.camera_profile: "living"`: amp x clamp(0.7 + 0.1 x dur, 0.7, 1.5) and ease-out-only on pushes, ease-in-only on pulls (movement continues through the cut).
- Cost: 0 (per-shot constant path). Risk: medium; changes every hash, hence opt-in per project. A/B: 8-shot preview, two versions.
- **Status (2026-12): implemented, opt-in. Owner decision 2026-12-09 (after the p4-s1 / p4-s2 A/B): ON for new segments from Part 4 segment 3; released segments keep the current camera.** `_config.camera_profile: "living"` (+ `camera_profile_min_s`, default 6) makes the
  mapper write `cam_profile: "living"` on stills longer than the threshold (punch zoom, parallax and `sc_` composites are skipped); the compositor
  scales the amplitude and blends the easing `0.55 p + 0.45 c` (pulls ease in, everything else eases out).  Without the field every frame is
  bit-identical to before (golden 567/567).  A/B: `python -m copycat.living_ab <p> [--shots ...]` (default: every shot the profile
  would mark) -> `build/copycat/<p>/review/living_ab/living_ab_<p>.mp4` (A = current left, B = living right, 960x540 each, programme
  audio) + `ab_frames_<shot>.jpg`.  Made for p4-s1 on s031,s058,s097,s179,s184,s223,s255 (48.9 s; 15 of its 264 shots qualify).
  Enabling it is the owner's creative call.

**4. Emphasis kick (picture joins the caption pop)**
- Now: CAPS words pop in the caption, the picture does nothing (s041 "ME", s245 "AGAIN!").
- Change: from `words.json`, on the first CAPS or "!" word of a dialogue beat in shots >= 3 s: +2 % zoom step (60 ms ease) added to the camera. Max one per shot, never within 0.5 s of a cut or a `power` start.
- Data: `_config.kicks: {"on": "caps", "k": 0.02}`; emitted as shot `kicks: [t]`. Cost: 0. Risk: low-medium (seasick if overused). A/B: audio preview of two scenes.

**5. Soft-source normaliser**
- Now: 23 shots are upscaled >= 1.9x (s190 3.5x, s219 3.1x, s188 2.6x): mush with JPEG blocks (`crop190.png`); next to crisp 1400-px frames the cut looks like two films.
- Change: per-asset pre-pass cached with the asset (Lanczos + light line-darken + 1.5 % grain); mapper caps `crop.zoom` so net upscale <= 2.2x, else prefers another asset.
- Data: `_config.soft_source: {"max_up": 2.2, "grain": 0.015}`. Cost: ~0.3 s once per asset, 0 per frame. Risk: halos if over-sharpened. A/B: 100 % crops of s190/s188/s219.

**6. Light cast for `seal` / `surge`**
- Now: the gold seal on the hand (s112) is a vector sticker: the palm is not lit by it; `surge` motes are small and drift without lighting the face.
- Change: `power.light: 0..1`, an additive low-res (1/8) radial tint at `at`/`src_at`, upsampled. Default 0 (unchanged look); mapper sets 0.35 for `seal`/`surge`.
- Cost: ~2-4 ms per effect. Risk: low. A/B: `power_demo --only seal`.

**7. Duo panels from the face anchor**
- Now: inset reaction covers Naruto's head (s032), the reaction panel in s055 is a calm smile at an unrelated beat.
- Change: reuse #2's `tags.face`: inset goes to the corner opposite the big panel's face; the reaction crop centres on the eyes. Data: `duo.inset_at: "auto"`. Cost: 0. Risk: low.

**8. Cards with a picture bed**
- Now: four cards (s019, s070, s132, s200): 2.1 s of text on embers, no picture.
- Change: `card.bg: "next"`: first frame of the following shot, darkened and blurred once, slow push. Cost: one blur per card. Risk: medium (identity of the cards); keep the current look as default. A/B: 4 cards.

**9. Combat spot (`power: spot`)**
- Now: most combat reads (s245, s167); s109 (Limbo shadows) is a dark tangle where the eye finds no target.
- Change: `{"kind": "spot", "src_at": [x,y], "r": .3, "dim": .3}`, a precomputed soft mask multiply. Cost: ~3 ms uint8. Risk: looks like a filter if overused: cap at 1 shot per chapter.

**10. Parallax-lite on 2-3 emotional peaks per segment**
- `camera: "parallax"` exists (auto `isnet` matte + inpainted background). Use only on single-figure close-ups with a flat backdrop (Kushina, Minato scenes, s206, s258). Cost: not measured; assume 30-60 ms/frame. Select by hand through `shot_overrides`; do not automate.

## 3. Do NOT

1. **Full-frame film look / global bloom / LUT on every shot.** Float maths on 2 M pixels (50-100 ms vs 12 ms) and it softens the clean line art that is the identity; the sharp-vs-soft problem (#5) gets worse.
2. **More power effects or faster cuts.** 124 of 264 shots already carry `power`. The best run (s106-s109) works because the neighbours are plain. Raise density and the tick shots lose their contrast.
3. **Lip-flap, frame interpolation or "AI animate" on stills.** Uncanny, expensive, breaks the real-frames-only rule, and the audio drama does not need it: mouth-clear framing (#2) gives the face back at no render cost.
