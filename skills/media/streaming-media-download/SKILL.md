---
name: streaming-media-download
description: "Use when grabbing YouTube/streaming video: yt-dlp+ffmpeg."
version: 1.0.0
author: Hermes Agent (for the user)
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [youtube, yt-dlp, ffmpeg, video-download, proxy, blocked-network, idm-rs]
    category: media
---

# Streaming media downloads (yt-dlp + ffmpeg)

## When to Use

- Any request to download video/audio from YouTube, Vimeo or another yt-dlp-supported site, at a
  named quality (720p, 1080p, 4K) or "any length".
- Building, repairing or extending a downloader UI: the local *گرنده* app
  (`Desktop\YouTube-Downloader`) or the IDM-RS **YouTube** tab.
- A download that must be handed to another program (IDM-RS) instead of being saved by yt-dlp.

The engine is always `yt-dlp.exe` + `ffmpeg.exe`; the work is the plumbing around them.

## Rule 0 — never re-implement YouTube

Signed stream URLs, `n`-parameter throttling and PO tokens change every few weeks. Building
player-response parsing, deciphering or a custom API client is a permanent maintenance job that
breaks silently. Drive `yt-dlp` as a child process and keep the binary updatable
(`github.com/yt-dlp/yt-dlp/releases/latest` → replace `yt-dlp.exe`; it is standalone, no Python).

## Procedure

1. **Inventory first.** `yt-dlp --version`, `ffmpeg -version`. No yt-dlp → fetch the release exe.
   `ffmpeg` is mandatory: 720p and above arrive as separate video and audio streams.
2. **Prove reachability before promising anything.** `curl -s -o /dev/null -w "%{http_code}" --max-time 12 https://www.youtube.com`.
   A `000` plus DNS answering `10.10.34.35` means the network is filtered, not that yt-dlp is
   misconfigured — see *Blocked networks*. Never report a download test you could not run.
3. **Probe** with `yt-dlp -J --no-playlist --skip-download <url>`: read `title`, `duration` and the
   distinct `height` values of formats whose `vcodec != none`. Offer only qualities the video has;
   do not offer "4K" in a UI when the maximum is 720p.
4. **Format selector** — always end the chain with a bare `/b`, because filters silently drop
   formats whose height is unknown (direct MP4 sources, some generic extractors):
   `bv*[height<=N][ext=mp4]+ba[ext=m4a]/bv*[height<=N]+ba/b[height<=N]/b`, best =
   `bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b`, audio-only = `ba[ext=m4a]/ba/b`. Add
   `--merge-output-format mp4 --no-mtime --ffmpeg-location <dir>`.
5. **720p+ is DASH.** Video-only plus audio-only, muxed by ffmpeg. A "720p download" with no audio
   stream is not a finished result — check `codec_type` with ffprobe before calling it done.
6. **Progress**: `--progress-template "download:##P|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s|%(progress.downloaded_bytes)s|%(progress.total_bytes_estimate)s"`
   with `--newline`. `total_bytes_estimate` prints `NA` for progressive HTTP sources: treat any
   non-numeric field as empty, never format it.
7. **Pass a JS runtime when one exists** (`--js-runtimes node`). Without it several YouTube clients
   return no playable formats and the failure surfaces as "Requested format is not available".
8. **Cookies**: `--cookies-from-browser firefox` is the one that works on this machine; Chrome and
   Edge fail with `Failed to decrypt with DPAPI`. Cookies are also what lifts a bot-flagged IP from
   storyboard-only formats to the real ones.
9. **Verify with ffprobe**, not with file size:
   `ffprobe -v error -show_entries stream=codec_type,width,height -of csv=p=0 <file>` → expect
   `1280,720` and an audio line. Report path, resolution, audio, size.

## Blocked networks

A browser-extension VPN **cannot** be reused by yt-dlp, IDM-RS or any other process: it answers
`browser.proxy.onRequest` per request inside the browser and opens no local port. Verify with a
local-port sweep and move on instead of hunting.

What does work is any real HTTP/SOCKS endpoint: the Windscribe desktop client in *Proxy* mode
(`127.0.0.1:4433`), v2rayN/xray (`10808`), clash (`7890`). Detect them asynchronously (a blocking
scan of ~20 ports stalls a health endpoint for 20s), cache the answer ~60s, and verify with an HTTP
`CONNECT` or a SOCKS5 greeting before trusting the result. Diagnosis details:
`references/blocked-network-and-proxies.md`.

## Handing a URL to a download manager (IDM-RS)

- Extract with `yt-dlp -g -f <selector> <url>` (one URL = progressive with audio, two = video+audio),
  then `IDM-RS.exe --add <url>`; a running instance receives it over TCP 47823 and downloads with its
  own segmented engine.
- **Find the file by snapshotting the download tree before `--add`.** IDM-RS sorts downloads into
  category subfolders (`Downloads\Video`), so a flat look at the configured dir misses everything.
  Compare full paths recursively, ignore `*.idmrs`, `*.part`, `~$*`, and wait until the size stops
  growing *and* no sidecar for that stem exists.
- Download the audio URL the same way and mux with `ffmpeg -c copy -map 0:v:0 -map 1:a:0`, then
  ffprobe-verify.
- A ready-made, self-healing version of this chain lives at
  `Desktop\YouTube-Downloader\yt720-to-idmrs.py` (waits for a VPN, picks 720p, hands over, muxes,
  verifies, logs to `yt720-test.log`).

## Blocked on the user's VPN? Do not idle

Start the chain as a background watcher (`terminal(background=True, notify=True)`): poll
reachability every ~20s up to a stated deadline and let it finish the download the moment a proxy
appears. Write progress to a log file so the next turn quotes evidence instead of guessing.
- Without a tunnel, a long watcher only times out — two consecutive watchers (45 min, 2 h) burned
  turns and produced identical `BLOCKED` results. Arm one watcher per user promise, and when it
  expires, stop polling and ship a one-click launcher instead: a `.bat` that starts the VPN client,
  runs `windscribe-cli connect`, then calls the test script (`Connect-VPN-and-Test.bat` next to the
  Google app). The user's single double-click is worth more than a third silent poll.
- Check *which* adapter actually carries traffic (`Get-NetRoute -DestinationPrefix 0.0.0.0/0`) before
  diagnosing blocks: a phone-tethered RNDIS link explains operator-level filtering, and leftover
  `outline-tap0` / TAP-Windows adapters that sit `Disconnected` look like a VPN but are not one.

## Pitfalls

- **"The downloaded video has no sound" is almost always a file-picking bug, not a download bug.**
  yt-dlp writes `Title [id].f298.mp4` (video-only) before muxing; `glob()[0]`, "newest file" or
  `sorted()[0]` can hand that fragment to the user. Filter `\.f\d+\.` intermediates, prefer the
  merged `.mp4`, then `ffprobe` the audio track and mux (`-c copy -map 0:v:0 -map 1:a:0`) if missing.
- `.f298.mp4` is a double extension and bare-URL downloads have none — players refuse both.
  Strip the format id from the name, and derive a suffix from the response `Content-Type`
  (`video/mp4`→`.mp4`, `audio/mp4`→`.m4a`) when the URL has no extension.
- A YouTube probe that fails with **"Requested format is not available"** (rather than a network
  error) usually means no JS runtime or no cookies: add `--js-runtimes node`, then
  `--cookies-from-browser firefox`. Check that the *caller* forwards both — the Python app did, the
  Rust engine initially did not, and only the probe error revealed it.

- `-F` listing storyboards only (`sb0…sb3`) means the IP is bot-flagged: retry with cookies and a
  different `player_client` before blaming the command line.
- YouTube's `web` client without a PO token returns 360p only; "1080p unavailable" is usually a
  client/cookie problem, not a missing format.
- Long videos are not a special case: no duration flag is needed, but a 2h 1080p file is ~1.5-2 GB —
  state the estimate and check free space before starting.
- Delete test artifacts only with consent; leave them and say where they are.
