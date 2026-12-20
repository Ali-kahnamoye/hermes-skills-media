---
name: ai-montage-editor
description: "Use when a recorded League of Legends stream or VOD must be turned into highlights or a montage: kill/multi-kill detection, streamer reactions, highlight ranking, edit planning, FFmpeg render."
version: 0.2.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [league-of-legends, lol, montage, highlights, video-analysis, ffmpeg, ocr, whisper, stream-vod]
    category: media
    related_skills: [lol-knowledge, streaming-media-download]
    project_path: C:\AI-Video-Editor
---

# AI Gaming Montage Editor (recorded LoL streams)

Turns a **full recorded stream file** into scored highlights, then (later) a montage.
The project lives at `C:\AI-Video-Editor`; this skill is the operating manual.

## Scope — do not drift

- Input is a recorded video file (MP4/MKV/FLV/TS). **No Replay API, no game client,
  no League Director, no camera-angle changes.** The camera stays as streamed.
- Detection uses only the real picture and audio: kill-feed ROI change, OCR of kill
  banners/feed, motion, loudness, optional Whisper transcript.
- Never invent a kill, a multi-kill tier, a champion name or a timestamp. If OCR did
  not read "PENTA KILL", do not call it a penta — report the lower-confidence evidence.
- The source file is read-only. Outputs go to `analysis/`, and later `clips/` + `output/`.

## Environment

- Python 3.11 venv: `C:\AI-Video-Editor\.venv\Scripts\python.exe`.
- FFmpeg: resolved automatically from `%LOCALAPPDATA%\hermes\tools\ffmpeg-*\bin`
  (bundled, includes `h264_nvenc`). Set `tools.ffmpeg` in `config/settings.json` to override.
- Tesseract OCR: optional; resolved from PATH or `C:\Program Files\Tesseract-OCR`.
  When it is missing the pipeline uses the OCR engine built into Windows
  (`Windows.Media.Ocr` via `scripts/win_ocr_worker.ps1`), so kill/multi-kill OCR works
  without installing anything. If no backend exists, kills are visual-only at low
  confidence and the report says so.
- Whisper: `faster-whisper`; only runs when the model is already cached
  (`audio.whisper.require_cached_model: true`), otherwise it warns and skips.
  **GPU on this host**: there is no CUDA toolkit, but Ollama ships cuBLAS/cuDNN.
  Before importing ctranslate2/faster_whisper, call `os.add_dll_directory` on
  `%LOCALAPPDATA%\Programs\Ollama\lib\ollama\cuda_v12` **and keep the returned handle in a
  module-level variable** — the directory is unregistered as soon as the handle is
  garbage-collected, and the CUDA attempt then fails with `cublas64_12.dll is not found`
  even though the DLL is right there. `scripts/audio_analyzer.py` already does this;
  with `audio.whisper.device: cuda` + `compute_type: float16` transcription runs ~7x realtime.
- Settings: `config/user.settings.json` (product schema) is auto-applied over
  `config/settings.json`; the exact merged values are in `analysis/effective_settings.json`.
  A one-off override file is passed with the **global** flag, before the subcommand:
  `montage --settings config/lol-settings.json run -i ...` (after `run` it is rejected).
- Input/output folders are user-configurable in `paths.input_dir` / `paths.output_dir`
  (this user: input `G:/lol video/game play`, edited output `G:/lol video`).
- GPU is only needed for the phase-3 NVENC render.

## Commands (run from the project root)

```powershell
.\.venv\Scripts\python.exe -m scripts.montage probe  -i input\game.mp4
.\.venv\Scripts\python.exe -m scripts.montage run    -i input\game.mp4
.\.venv\Scripts\python.exe -m scripts.montage run    -i input\game.mp4 --max-seconds 300
.\.venv\Scripts\python.exe -m scripts.montage analyze -i input\game.mp4
.\.venv\Scripts\python.exe -m scripts.montage detect  -i input\game.mp4
.\.venv\Scripts\python.exe -m scripts.montage audio   -i input\game.mp4
.\.venv\Scripts\python.exe -m scripts.montage rank
```

`run` = analyze + detect + audio + rank. Caches are reused; `--force` recomputes.
Never read the whole video into the model: read the JSON reports.

## Read these, in this order

**First check the cache is about the file you are editing.** `analysis/*` is keyed to whatever was
analysed last: `analysis/video_meta.json` still names the previous source (e.g. a 2 h VOD) after the
user drops a new clip into `input/`, and every later JSON silently describes the wrong video. Compare
`video_meta.json.path` + duration with the file in hand; when they differ, rerun `probe`/`analyze`
before reading or tuning anything.

1. `analysis/video_meta.json` — fps / size / duration / audio streams.
2. `analysis/hud.json` — which kill-feed + banner ROI was used and how confident.
   A low score with a custom overlay means the ROI must be set manually.
3. `analysis/kill_events.json` — each kill: `peak`, `label`, `kill_count`,
   `confidence`, `sources`, and the OCR text that justified it.
4. `analysis/audio_events.json` — reaction peaks (`z_peak`), energy curve, transcript.
5. `analysis/highlights.json` — selected clips with `clip.start/end`, `score`,
   `intensity`, effect hints later, `details`, `thumbnail`; also `duration_mode`.
6. `analysis/scores.json` — every candidate, the multipliers, and why the rejected ones lost
   (use this when the user asks "why was moment X not included?").
7. `analysis/effective_settings.json` — exact merged settings/thresholds for this run.
8. `analysis/report.md` - human summary with timestamps and thumbnails.
9. `analysis/edit_plan.json` - per-clip zoom/shake/flash/slow-mo, meme slots, beat snapping.
10. `analysis/render_report.json` - output files (path/res/fps/duration), music source.

## Stream layouts (auto-detected)

- `pov`: kill feed top-right + multi-kill banner top-centre. Kills use feed change + OCR;
  tiers come only from banner text.
- `spectator_broadcast`: full-screen spectator game, no kill feed. Kills are increments of
  the on-screen **team-score counter** (top-centre), accepted only while the score digits are
  present before/after the change and the panel is steady across the whole VOD. Desk,
  "starting soon" and webcam frames are excluded from highlights. A score tick proves one
  team kill - never infer a solo/double/penta tier from it. Standalone audio-only clips are
  off for this layout (mixed cast+game audio is supporting evidence only).
  Note: the validated STG vs Inks broadcast does draw a kill-feed line ("X has slain Y") on many
  frames even though layout detection picked the score counter with OCR off — OCR that strip to
  recover killer/victim names when the user wants named captions.

## How scoring works (single source of truth: config/settings.json)

| Evidence | Points |
|---|---|
| solo / double / triple / quadra / penta kill | 5 / 9 / 14 / 20 / 30 |
| team fight (motion + audio, or kill inside) | 12 |
| outplay candidate (solo kill + high motion + reaction) | 15 (replaces solo points) |
| streamer reaction | 8 |
| kill + reaction combo | +8 |

Capped bonuses: motion ≤4×visual_intensity, audio hype ≤4, OCR confidence ≤3, speech
context. The user's relative multipliers scale them: multi-kill ×1.5, reactions ×0.8,
motion ×0.7, speech ×0.5. Defaults from the user settings: 12 s merge gap, 5 s spacing,
6 s pre-roll, 5 s post-roll, 28 s max clip, 20 clips, duration `auto` aiming ~90 s inside
45–180 s. Motion alone never qualifies a moment.

## Review loop with the user

1. Ask for the VOD (or find it in `input/`) and, if available, 2–3 timestamps the user
   considers highlights.
2. Run the pipeline, then compare those timestamps with `kill_events.json` and
   `highlights.json` — report match/miss and the evidence, not impressions.
3. Tune only `config/settings.json` (thresholds/weights). Rerun affected stages.
4. After the user accepts detection quality, run `plan` then `render`; deliver the two
   files from `output_dir` and quote `render_report.json` (duration, resolution, music source).
5. When a render already exists and the user asks for a better edit, never overwrite it: ship a new
   versioned name (`montage_v2_1080p.mp4`, `montage_v2_shorts.mp4`, …) beside the old file, say which
   evidence each clip rests on, and leave the previous cut in place so the user can compare.

## Phase status

- **Implemented and tested:** analyzer, kill/multi-kill detector (Tesseract or Windows
  OCR), broadcast score-counter kills, audio reactions + optional transcript,
  ranking/selection, edit planning, music bed + beat snapping, montage render (NVENC
  1080p60, zoom/shake/flash, top-clip slow motion, ducked music, loudnorm, 16:9 + 9:16).
  Synthetic test (`tests/test_pipeline.py` - 4 kills incl. double + penta, 4 reactions,
  3 clips) runs in its own `tests/_run/` folder.
- **Real VOD validated:** 2-hour Persian broadcast -> 28 kills, 7 clips (96 s) ->
  `montage_youtube.mp4` (97.3 s, 1920x1080) and `montage_shorts.mp4` (1080x1920).
- **v2 re-cut of that VOD** (same 7 evidence-backed highlights, much punchier): `work/build_vod_montage.py`
  cuts every clip into 5 shots whose durations are rounded to whole 150 BPM beats (44 shots, 93.2 s)
  - kill slow-mo, punch/shake/flash, `#N` + `KILL` captions, recap block, cards; `work/make_vod_audio.py`
  builds the synth phonk bed + a whoosh per cut and ducks it under the normalised caster audio
  -> `G:/lol video/montage_v2_1080p.mp4` / `montage_v2_shorts.mp4` (-14 LUFS, verified).
  `work/build_victory.py` is the same recipe for a short non-gameplay clip (client/victory screens).
- **Assets:** music only from `assets/music` (an empty folder triggers a locally generated
  placeholder bed, flagged in `render_report.json`); memes/SFX only from local
  `assets/memes` / `assets/sfx`. Nothing is downloaded or faked.
- **Never promise a render** without checking `analysis/render_report.json` and probing both
  output files.

## Annotated cuts (kill-feed zoom, pause/tally panels)

Verified on the STG vs Inks broadcast (`work/build_v3.py`):

- **Find the kill line, don't guess it.** In this overlay it is one line at 1280x720 y≈151-167,
  centred on x=640, widest ink x=394-886, format `<icon> KILLER has slain VICTIM!`, visible 2.2-2.6 s.
  A 16:9 crop of 640x360 centred on y=155 is a 2x punch that keeps the line readable at 1080p and is
  still readable when letterboxed into a 1080x608 vertical panel.
- **OCR: Tesseract beats the Windows engine here.** `tesseract crop.jpg stdout --psm 6` on a 3x upscaled
  band reads "ForeXxers has slain MEHRAVAN"; the Windows worker returns empty or throws `Wait` errors on
  the same 22 px glyphs, and a single failed call can leave the worker dead for the rest of the session.
  Treat "has slain" as evidence of a kill line, and `is legendary!` / `is on a killing spree` as NOT a kill.
- **Per-player tallies need the kill line, not the score counter.** Score increments are team-level; the
  kill line gives killer and victim names, so a tally panel can be evidence-backed. Never bind a champion
  portrait to a name on this overlay: scoreboard names are unreadable (p90 luminance ~141) and matching the
  circular portraits in the kill line resolved 6 different kills to the same two champions (<0.08 margin).
  Name plates + tally sticks are the honest fallback.
- **Freezes/holds must be whole beats, and the timeline total is the concatenated file.** Insert pause
  segments as n*beat, then take `format=duration` of the concatenated base and regenerate the audio to that
  number - a 0.13 s concat drift is invisible in a preview but moves every later cut off the beat.

## Single-story vertical Short (v10 recipe, verified on this VOD)

A finished 48 s Short from this broadcast was first built in
`G:/lol video/shorts_final_fight_2026-12-17/`, and the same recipe was re-run on demand into
`G:/lol video/shorts_final_fight_2026-12-19/` (one dated folder per run, never overwrite the old cut).
Reuse the recipe instead of re-deriving it:

- **Evidence band.** The kill callout, `is legendary!`, `SHUTDOWN!` and the turret/inhibitor
  notices all render in the same top-centre band, y≈118–222 at 1280x720. Crop
  `crop=528:104:376:118` (scale 880x173) for a readable zoom inset; a crop ending at y=160
  cuts most of the banner text.
- **Score counter.** The two team kill counts sit at x≈600–690, y 12–38; OCR a `crop=170:34:560:8`
  at 6x, psm 7. "16 26" → "17 31" tracks every kill (one shared shutout kill shows up as a
  single increment on the other side). The game clock is a separate element.
- **Game end.** Score-tile presence drops to 0, `X has left the game` lines appear, and the
  post-game screen shows the final clock (27:48 here) — the last kills are 15–20 s earlier.
- **Layout that passed QC.** 1080x1920: blurred bg = source scaled to 270x480, gblur 10, upscaled;
  880x495 panel at (20,740); one 880x173 zoom inset at (20,430); captions at y 1290/1398 inside a
  safe box x 80–900, y < 1560. Panel-vs-source NCC 0.990–0.993.
- **Persian captions.** drawtext with the bundled ffmpeg (libfribidi + harfbuzz) shapes Vazirmatn
  Bold correctly — verify against a .NET GDI+ render of the same string (NCC 0.84–0.90 and matching
  bbox width). libass `fontsdir` silently fell back to a narrower font (363 px vs 629 px per string).
- **Cover.** drawtext `alpha` at t=0 is 0, so a single-frame still built with an alpha fade comes
  out textless; use plain drawtext for covers.
- **NVENC on this build.** `-rc cq` is rejected; use `-rc vbr -cq 19` (or `-qp 19`).
- **Loudness.** Two-pass loudnorm with `TP=-2.0` lands at −1.6 dBTP after AAC; `TP=-1.0`
  overshoots to −0.7. `I=-14` measured −13.9.
- **The recipe is a script, not prose.** `work/v2/build_short.py` (video/captions/insets/cover/deliverables/QC)
  + `work/v2/audio.py` (extract, numpy SFX, mix, loudnorm, mux) were copied from `work/build_story_short.py`
  / `work/story_audio.py` with the run folder swapped at the top. When you copy a builder into a new
  folder, set `BASE` to an absolute project path and fix the sibling import (`import audio as A`):
  a `BASE` computed from `__file__` silently nests outputs under `work/work/...`, and the old import
  name fails with ModuleNotFoundError. Then confirm the copy with `--test` before the full render.
- **QC without a working vision service.** When `vision_analyze` is unavailable, the deliverable can still
  be verified numerically: full decode (`ffmpeg -v error -i f.mp4 -f null -`), `blackdetect`,
  `ebur128=peak=true` loudness, panel-vs-source NCC on sampled frames (≥0.98 for a lossless panel),
  caption bbox from bright pixels in the caption band, and `ffprobe` for resolution/fps/profile/`yuv420p`/
  `avc1`/faststart (moov before mdat) and audio bitrate. Re-rendering an unchanged recipe reproduces
  byte-identical files (sha256 equal) - that is the strongest check that nothing drifted.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `FFmpeg not found` | set `tools.ffmpeg` to the bundled `ffmpeg.exe` |
| no kills at all | check `analysis/hud.json`; lower `detection.kill_feed.change_threshold` |
| multi-kills missed | inspect OCR text in `kill_events.json`; lower `detection.ocr.min_confidence` |
| too many reactions | raise `audio.reaction_z` |
| montage too long | lower `montage.preferred_seconds` or raise `ranking.min_score` |
| false kills at game start/end (broadcast) | raise `detection.score.presence_min_fraction`; check `score_stable_ratio` in `hud.json` |
| no broadcast kills | lower `detection.score.change_threshold`; confirm the `team_score` ROI in `hud.json` |
| render fails on NVENC | it retries on libx264 automatically; check the log |
| music missing | drop a licensed track in `assets/music` and rerun `render` |
| very slow first run | use `--max-seconds 300` for a first look; Whisper is the slow part |
| `cublas64_12.dll is not found` on cuda | keep the `add_dll_directory` handle alive (module-level) — see Environment |
| `input not found` for a path that exists | file names may be MSYS-mangled or the file moved; list the folder first (`search_files` target='files') and pass the exact name |
| a copied builder writes to `work/work/...` | `BASE` derived from `__file__` after the script moved one level deeper; hard-code the project root |
| `ModuleNotFoundError: story_audio` | the copied builder still imports the old sibling module name; rename to the `audio.py` next to it |

See `references/tuning.md` for the full settings map.

