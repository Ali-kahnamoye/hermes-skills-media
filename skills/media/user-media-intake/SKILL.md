---
name: user-media-intake
description: Use when an image attachment is grey or cut off; salvage it.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [images, attachments, forensics, salvage, vision]
    related_skills: [resemble-detect, odl-pdf]
---

# User media intake — verify an attachment before analyzing it

A user-sent photo that renders as a grey block, a thin strip, or "corrupted file" is **missing bytes, not a model failure**. Analyzing what little decodes, or answering from the sliver, produces confident nonsense. Verify integrity first, salvage what is real, then either ask for a resend or proceed.

## When to Use

Use it before acting on any user-supplied image when:

- The image arrives described as a grey block, a flat rectangle, a thin strip, or "corrupted".
- `vision_analyze` reports it cannot read the file, or describes a mostly blank/solid-colour frame.
- The request depends on visible identity or body detail: hairstyle, beard, face shape, outfit, colour analysis, a "build me in this style" preview.
- Attachments land in a phone-sync or device-transfer folder rather than being dropped into chat.

Do NOT use it for images that already decode cleanly and show a full frame — probe only when something looks off, and skip the whole procedure for PDFs, audio, and video (use the matching extractor instead).

## Procedure

### 1. Probe every attachment path

```bash
python "$SKILL_DIR/scripts/probe_image.py" <file> [<file> ...]
```

It prints byte size, whether the size is a suspicious round number, JPEG trailer (`FFD9`) presence, decoded dimensions, the last row containing real detail, and the usable share of height — and writes `<stem>.usable.jpg` with the top band at native resolution.

Inline equivalent when the script is unavailable:

```python
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True
data = open(path, 'rb').read()
print(len(data), data.rfind(b'\xff\xd9'), Image.open(path).size)
```

**Round byte counts are the tell.** A file of exactly 100000 / 300000 / 500000 bytes with no `FFD9` trailer was cut by a byte cap in the transfer path, not by a bad camera. `ls -l` the containing folder: if only the fresh files are round-numbered and older files are 4–9 MB, the cap is on the sync/upload route (phone-sync folders such as `Downloads/Mobile Devices` are a common culprit) and resending through the same route will fail identically.

### 2. Salvage only the decodable band

With `LOAD_TRUNCATED_IMAGES = True` the top of the frame still decodes (observed yield on a 2304×5120 phone JPEG cut at 300 KB: 23–30 % of height). Crop that band and pass **the crop** to `vision_analyze` at native resolution. Never ask the model about the whole file — the grey field dominates and the answer collapses to "corrupted".

What the band buys you: hair texture, hairline, background geometry. What it does not buy you: eyes, nose, jaw, ears, chin — i.e. everything a face-shape, grooming, or identity judgement depends on. Any claim about face shape, beard line, age, or body from a band is invalid.

### 3. Hunt for the original before asking

```bash
cd "$HOME" && find Downloads Pictures Desktop -newermt "<yyyy-mm-dd> 00:00" \( -iname '*.jpg' -o -iname '*.heic' -o -iname '*.png' \) | head -20
find . -maxdepth 4 -iname "<prefix-of-attachment-name>*" | head
```

Check whether the source device is actually attached — no adb needed:

```bash
powershell.exe -NoProfile -Command "Get-PnpDevice -Class WPD | Select FriendlyName,Status | Format-Table"
```

`Status Unknown` means the phone is not present, so nothing can be pulled. If on-disk copies are also truncated, the transfer was the fault and asking for a resend is the only path.

### 4. Report once, then ask for exactly what the task needs

One line of evidence (byte count, missing trailer, decodable share), then the ask. Do not narrate the forensics — it is proof, not the deliverable.

Give **two concrete resend routes**: drag/drop directly into the chat or a screenshot, versus a USB/Telegram/cloud copy. A capped sync folder is guaranteed to reproduce the truncation.

Name the minimum shot list instead of "send photos":

- face / grooming: full front, three-quarter, and profile in even light, hair pushed back, no hat or glasses
- body / outfit: one full-length front, one side
- document: one flat, evenly lit full-frame shot per page

### 5. Do not substitute

Deliver the parts that do not depend on the missing pixels (framework, constraints, questions, the parts of the request that are text-only) and state plainly what is blocked. Never fabricate a personalized conclusion, and never generate "previews" of a person whose face you have not seen.

## Personal-appearance requests (hair, beard, outfit, colour)

Ask these four before shortlisting — they decide the answer more than the face shape does:

1. Workplace/school formality, and any real length limits on hair or beard.
2. Beard density: full, patchy, or neck-and-lip only.
3. Daily styling budget in minutes ("zero" means wash-and-go only).
4. Length preference: short and tidy, medium with a part, or long.

Text-to-image cannot hold a specific face. Identity-preserving previews need an image-conditioned model (locally InstantID / PuLID / IP-Adapter-FaceID over SDXL; or a paid image-edit API). Validate the pipeline on a throwaway test portrait **before** showing the user anything, and say up front that the model needs to be downloaded and roughly how much disk that costs — on the user's machine, prefer the local pipeline so their photos never leave the device.

## Pitfalls

- Answering from the sliver: the first 20 % of a portrait contains zero usable identity information, and vision models will still describe "hair, salt-and-pepper, coarse" with confidence. Say what is visible and what is not.
- Reporting a corrupted attachment as the model's fault. Name the mechanism (missing `FFD9`, round byte count) so the user can act on it.
- Treating a truncated decode as a full image: PIL reports the original dimensions (2304×5120) even though only a sixth of it has pixels. Dimensions are metadata, not content.
- Re-uploading through the path that truncated the file.
- Replying in a language other than the one the user wrote in. The forensic explanation is the one place users check whether you actually looked at their file, so keep it concrete and in their language.
