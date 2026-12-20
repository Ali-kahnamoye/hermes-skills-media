# Tuning & evidence semantics

All knobs live in `C:\AI-Video-Editor\config\user.settings.json` (product schema:
`highlight_selection`, `analysis`, `editing`, `outputs`). It is auto-applied over
`config/settings.json` by `scripts/settings_adapter.py`; the merged result is written to
`analysis/effective_settings.json` on every run. Use a small override file for one-offs:
`config\my-profile.json` + `--settings`.

## Analysis

| Key | Meaning | When to change |
|---|---|---|
| `analysis.sample_fps` | visual sampling rate (default 4) | 2 for very long VODs, 6 for fast cuts |
| `analysis.frame_width` | downscale width for motion pass | keep 480; 320 if CPU-bound |
| `analysis.scene.threshold` | motion delta treated as a cut | lower if scenes are missed |
| `analysis.rois.kill_feed` | top-right feed ROI `[x0,y0,x1,y1]` | custom stream overlay |
| `analysis.rois.kill_banner` | top-centre multi-kill banner | banner drawn elsewhere |
| `analysis.auto_roi.min_score` | acceptance for auto ROI | raise if the ROI jumps around |

`analysis/hud.json` records the chosen ROI, whether it was auto-detected and the score.
Everything downstream uses that box, so fix it before tuning detection thresholds.

## Detection

| Key | Meaning | Effect |
|---|---|---|
| `detection.kill_feed.change_threshold` | ROI change needed to trigger OCR | ↑ fewer triggers, ↓ more |
| `detection.kill_feed.merge_gap_seconds` | merge triggers of the same feed burst | 2–4 typical |
| `detection.kill_feed.min_confidence` | floor for a no-OCR feed change to count as a kill | 0.5; raise to ignore more menu noise |
| `detection.ocr.engine` | `auto` / `tesseract` / `windows` | auto = Tesseract if installed, else Windows OCR |
| `detection.ocr.min_confidence` | Tesseract word confidence floor | ↓ if the banner is missed |
| `detection.ocr.max_triggers` | OCR budget (strongest triggers kept) | ↑ on long VODs |
| `detection.multikill_keywords` | phrase → kill count | add locale variants here |
| `detection.fight.motion_percentile` | action threshold | ↑ to demand real fights |
| `detection.fight.audio_z` | loudness z required for a fight | ↑ to ignore game noise |
| `detection.outplay.audio_z` | reaction needed to call an outplay candidate | ↑ to be conservative |
| `detection.outplay.min_confidence` | kill confidence needed before calling something an outplay | 0.55 |

Evidence labels you will see in `kill_events.json`:

- `feed_change` — the kill-feed ROI changed (a kill *or* an assist update; low confidence)
- `feed_ocr` — OCR read text in the feed at that moment
- `banner_change` + `banner_ocr` — a centre banner changed and OCR read it
- `multikill_ocr` — a DOUBLE/TRIPLE/QUADRA/PENTA phrase was actually read

`confidence` is a fusion of OCR mean confidence and which signals fired. A visual-only
event is ~0.40; an OCR-read multi-kill is ≥0.85. Never round a 0.4 up to "confirmed".

## Audio

| Key | Meaning |
|---|---|
| `audio.reaction_z` | z-score above rolling baseline for a reaction spike |
| `audio.reaction_min_db` | absolute floor so silence noise is ignored |
| `audio.reaction_merge_gap` | merge spikes into one reaction |
| `audio.whisper.enabled` | run Faster-Whisper (slow first time: downloads the model) |
| `audio.whisper.model` | `base` (fast) / `small` (balanced) / `medium` (better FA) |
| `audio.whisper.require_cached_model` | refuse to start a missing-model download mid-run |
| `audio.excitement_keywords` | EN/FA words that mark a hype line |

The stream audio is mixed. A spike is only a *candidate*; the ranker combines it with
picture evidence or a kill. If the streamer is quiet but the game is loud, tune
`reaction_z` ↑ and rely on kills/fights.

## Ranking & selection

| Key | Meaning |
|---|---|
| `ranking.weights` | the agreed points table (solo…penta, fight, outplay, reaction, combo, funny) |
| `ranking.multipliers` | relative scaling from `rank_weights`: multi-kill 1.5, reaction 0.8, motion 0.7, speech 0.5 |
| `ranking.bonuses` | capped motion/audio/confidence bonuses |
| `ranking.merge_gap_seconds` | evidence windows merged into one event (12 s from user settings) |
| `ranking.max_cluster_seconds` | hard cap on a merged event's span (12 s) |
| `ranking.min_gap_seconds` | minimum spacing between selected clips |
| `ranking.pre_roll_seconds` / `post_roll_seconds` | breathing room around the peak (6 s / 5 s) |
| `ranking.max_clip_seconds` | per-clip cap (28 s) |
| `ranking.min_score` | eligibility floor (`min_event_score`) |
| `ranking.min_confidence` | confidence floor for selection (0.5) |
| `ranking.review_threshold` | review gate recorded for uncertain candidates |
| `montage.duration_mode` | `auto` (aim preferred inside min/max) or `target` (fixed) |
| `montage.preferred_seconds` | auto-mode aim (90 s) |
| `montage.min_seconds` / `max_seconds` | guardrails (45–180 s) |
| `montage.max_clips` | `max_highlights` (20) |

`highlights.json` clips are trimmed so `peak` is always inside `clip.start..clip.end`.

## Phase 3 contract (not implemented yet)

- `meme_selector.build_edit_plan(highlights, settings) -> analysis/edit_plan.json`
- `music_sync.analyze_track(path, settings)` + `align_cuts(edit_plan, beat_grid, settings)`
- `montage_builder.render_montage(highlights, edit_plan, settings)` → NVENC 1080p60 MP4
  and a 9:16 crop variant.

Effect budget rules already in settings: `edit.max_meme_effects`,
`edit.min_seconds_between_memes`, gain/ducking values, allow_* flags.
