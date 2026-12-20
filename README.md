# Hermes Skills — media

**5 skills · 75 KB** — every skill from the `media` category of a Hermes Agent profile's skills directory, published as a standalone repository.

Part of the [**hermes-skills**](https://github.com/Ali-kahnamoye/hermes-skills) archive, which holds all categories in one place.

> Skills for working with media content — YouTube transcripts and summaries.

Each folder is a complete skill: the `SKILL.md` the agent reads, plus whatever that skill needs at
runtime — reference files, scripts, templates and assets. Nothing is summarised or trimmed.

## Install

```bash
# Linux / macOS / Git Bash
./install.sh                 # every skill in this repository
./install.sh archify         # just one
```

```powershell
# Windows / PowerShell
pwsh -File ./install.ps1
pwsh -File ./install.ps1 -Name archify,remotion
```

Skills are copied to `<skills-dir>/media/<skill>/` under the Hermes skills directory —
`%LOCALAPPDATA%\hermes\skills` on Windows, `~/.hermes/skills` elsewhere. Set `HERMES_SKILLS` to
point at a different directory. Restart Hermes (or start a new session) to pick them up.

## Layout

```
skills/media/<skill-name>/
├── SKILL.md        # frontmatter (name / description / tags) + the instructions
├── references/     # long-form references the SKILL.md points to
├── scripts/        # executables the skill runs
├── templates/      # ready-made templates
└── assets/         # images, fonts, sample data
```

## Skills

| Skill | What it covers | Size |
|---|---|---:|
| [`ai-montage-editor`](skills/media/ai-montage-editor/) | Use when a recorded League of Legends stream or VOD must be turned into highlights or a montage: kill/multi-kill detection, streamer reactions,… | 22 KB |
| [`streaming-media-download`](skills/media/streaming-media-download/) | Use when grabbing YouTube/streaming video: yt-dlp+ffmpeg. | 11 KB |
| [`user-media-intake`](skills/media/user-media-intake/) | Use when an image attachment is grey or cut off; salvage it. | 10 KB |
| [`youtube-content`](skills/media/youtube-content/) | YouTube transcripts to summaries, threads, blogs. | 10 KB |
| [`youtube-full`](skills/media/youtube-full/) | Use when YouTube is or could be relevant — even if not mentioned: pasted video/channel/playlist links, video IDs, @handles, creator lookups, video… | 23 KB |

## Updating this repository

```bash
./tools/sync.sh        # re-copy this category from the live profile, rebuild README + index.json
```

```powershell
pwsh -File ./tools/sync.ps1
```

## Licensing

Every skill keeps its own `author`, `license` and `source` fields in its `SKILL.md` frontmatter.
This repository only packages them; it does not relicense anything. See [`NOTICE.md`](NOTICE.md).

_Last synced: 2026-12-20_
