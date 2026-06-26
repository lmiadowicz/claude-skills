---
name: yt-slides
description: Extract slides and transcript from a YouTube video. Downloads the video, detects slide frames using edge density and motion analysis, saves PNGs to ~/slides/{title}/, and saves the cleaned transcript to the same folder. With --presentation flag also generates presentation.md combining each slide with the spoken text during that slide. Use when user says "pobierz slajdy", "extract slides", "yt-slides", "slajdy z video", "slides from video", or provides a YouTube URL and asks for slides.
argument-hint: "<youtube-url> [--output <dir>] [--presentation] [--lang <code>]"
allowed-tools:
  - Bash
  - Write
  - Read
---

<objective>
Given a YouTube URL, extract all slide frames from the video and save them as PNGs alongside the video transcript. Output goes to `~/slides/<video-title>/`.

Optional `--presentation` flag: also generate `presentation.md` — a document that pairs each slide image with the text spoken during that slide's time window.
</objective>

<context>
User input: $ARGUMENTS

The SKILL_DIR for this skill is at: ~/.claude/skills/yt-slides/
Scripts:
- ~/.claude/skills/yt-slides/scripts/detect_slides.py      — frame filtering
- ~/.claude/skills/yt-slides/scripts/build_presentation.py — slide + text document
</context>

<process>

## Step 0: Parse Arguments

From `$ARGUMENTS` extract:
- **URL** — YouTube URL (required; ask if missing)
- **--output `<dir>`** — output directory (default: `~/slides/<video-title>/`)
- **--presentation** — flag: if present, generate combined presentation.md
- **--lang** — subtitle language code (default: `en`)

## Step 1: Check Prerequisites

```bash
missing=()
command -v yt-dlp  &>/dev/null || missing+=("yt-dlp")
command -v ffmpeg  &>/dev/null || missing+=("ffmpeg")
command -v python3 &>/dev/null || missing+=("python3")
python3 -c "from PIL import Image" 2>/dev/null || missing+=("Pillow (pip3 install Pillow)")

if [ ${#missing[@]} -gt 0 ]; then
  echo "Missing: ${missing[*]}"
  echo "Fix: brew install yt-dlp ffmpeg && pip3 install Pillow"
fi
```

Stop if anything is missing.

## Step 2: Fetch Video Metadata

```bash
yt-dlp --no-download \
  --print "%(title)s|%(channel)s|%(upload_date)s|%(duration_string)s|%(webpage_url)s|%(description)s" \
  "<URL>"
```

Parse fields:
- `TITLE` — sanitize (`/`, `:`, `?`, `*`, `\`, `|`, `"`, `<`, `>` → `-`; trim; max 80 chars)
- `CHANNEL` — sanitize same way
- `UPLOAD_DATE` — `YYYYMMDD` → `YYYY-MM-DD`
- `DURATION`, `VIDEO_URL`, `DESCRIPTION` (first 400 chars)

Resolve output directory (in order of precedence):
1. `--output <dir>` flag → use exactly as given (expanded with `~`)
2. Default → `~/slides/<SANITIZED_TITLE>`

```bash
if [[ -n "${OUTPUT_FLAG}" ]]; then
  OUTPUT_DIR="${OUTPUT_FLAG}"   # use as-is; expand ~ manually if needed
else
  OUTPUT_DIR=~/slides/<SANITIZED_TITLE>
fi
mkdir -p "$OUTPUT_DIR"
TMPDIR=$(mktemp -d)
```

## Step 3: Download Transcript (SRT with timestamps)

```bash
# Try manual subtitles first
yt-dlp --skip-download --write-sub --sub-lang <LANG> --convert-subs srt \
  --output "${TMPDIR}/transcript" "<URL>" 2>&1 || true

# Fallback to auto-generated
if ! find "${TMPDIR}" -name "*.srt" | grep -q .; then
  yt-dlp --skip-download --write-auto-sub --sub-lang <LANG> --convert-subs srt \
    --output "${TMPDIR}/transcript" "<URL>" 2>&1 || true
fi

SRT_FILE=$(find "${TMPDIR}" -name "*.srt" | head -1)
```

**Keep `SRT_FILE` path — it is needed later for `--presentation` mode. Do not delete it yet.**

If no SRT found, set `SRT_FILE=""` and note "no transcript available". Continue with slide extraction.

If SRT found, convert to clean prose text for `transcript.md`:

```bash
python3 << 'PYEOF'
import re

srt_path = "${SRT_FILE}"
with open(srt_path, encoding="utf-8") as f:
    content = f.read()

blocks = re.split(r'\n\n+', content.strip())
sentences = []
for block in blocks:
    lines = block.strip().split('\n')
    text_lines = [l for l in lines if l.strip()
                  and not re.match(r'^\d+$', l.strip())
                  and not re.match(r'\d{2}:\d{2}:\d{2}', l)]
    if text_lines:
        text = ' '.join(text_lines)
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\[.*?\]', '', text)
        text = re.sub(r'>>', '', text).strip()
        if text:
            sentences.append(text)

result, window = [], []
for sent in sentences:
    words = sent.split()
    new_start = 0
    for i in range(min(len(words), len(window))):
        if ' '.join(words[:i+1]) in ' '.join(window):
            new_start = i + 1
    new_words = words[new_start:]
    if new_words:
        result.append(' '.join(new_words))
    window.extend(words)
    if len(window) > 150:
        window = window[-150:]

text = re.sub(r' {2,}', ' ', ' '.join(result)).strip()
words = text.split()
paras, cur, cur_len = [], [], 0
for w in words:
    cur.append(w); cur_len += len(w) + 1
    if cur_len > 600 and w.endswith(('.', '!', '?')):
        paras.append(' '.join(cur)); cur = []; cur_len = 0
if cur:
    paras.append(' '.join(cur))

print('\n\n'.join(paras))
PYEOF
```

Capture output as `CLEAN_TEXT`. Use Write tool to save `<OUTPUT_DIR>/transcript.md`:

```markdown
---
title: "<TITLE>"
channel: "<CHANNEL>"
date: <YYYY-MM-DD>
duration: "<DURATION>"
source: "<VIDEO_URL>"
---

# <TITLE>

**Channel:** <CHANNEL> | **Date:** <YYYY-MM-DD> | **Duration:** <DURATION>
**Source:** [Watch on YouTube](<VIDEO_URL>)

---

## Description

<DESCRIPTION>...

---

## Transcript

<CLEAN_TEXT>

---
*Extracted by yt-slides skill*
```

## Step 4: Download Video

```bash
yt-dlp \
  --format "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best" \
  --merge-output-format mp4 \
  --output "${TMPDIR}/video.%(ext)s" \
  "<URL>"

DOWNLOADED_VIDEO=$(find "${TMPDIR}" -maxdepth 1 -name "video.*" | head -1)
```

Stop and report error verbatim if download fails.

## Step 5: Extract Frames at 1fps

```bash
FRAMES_DIR="${TMPDIR}/frames"
mkdir -p "$FRAMES_DIR"

ffmpeg -i "$DOWNLOADED_VIDEO" \
  -vf "fps=1,scale=1280:-2" \
  -q:v 2 \
  "${FRAMES_DIR}/frame_%05d.png" \
  -hide_banner -loglevel warning

FRAME_COUNT=$(ls "${FRAMES_DIR}"/*.png 2>/dev/null | wc -l)
echo "Extracted ${FRAME_COUNT} frames (1fps)"
```

Note: `frame_00042.png` = 42 seconds into the video. This timestamp is used later for slide–text matching.

## Step 6: Detect and Save Slides

```bash
SLIDES_DIR="${OUTPUT_DIR}/slides"
mkdir -p "$SLIDES_DIR"

python3 ~/.claude/skills/yt-slides/scripts/detect_slides.py \
  "${FRAMES_DIR}" \
  "${SLIDES_DIR}" \
  --threshold-edge 8 \
  --threshold-motion 15 \
  --threshold-brightness 70 \
  --dedup-threshold 5 \
  2>&1 | tee /tmp/slides_log.txt

SLIDE_COUNT=$(grep "^SLIDES_DETECTED=" /tmp/slides_log.txt | cut -d= -f2)
```

## Step 7: Build Presentation Document (only if --presentation flag was given)

If `--presentation` was NOT passed, skip this step.

If `--presentation` was passed and `SRT_FILE` is set:

```bash
python3 ~/.claude/skills/yt-slides/scripts/build_presentation.py \
  "${SLIDES_DIR}" \
  "${SRT_FILE}" \
  "${OUTPUT_DIR}/presentation.md" \
  --title "<TITLE>" \
  --channel "<CHANNEL>" \
  --date "<YYYY-MM-DD>" \
  --video-url "<VIDEO_URL>"
```

If `--presentation` was passed but `SRT_FILE` is empty, warn:
"--presentation requires a transcript. No SRT was available for this video — presentation.md was not generated."

## Step 8: Clean Up

```bash
rm -rf "${TMPDIR}"
```

## Step 9: Report to User

```
Done!

Video:      <TITLE>
Channel:    <CHANNEL>
Output:     ~/slides/<SANITIZED_TITLE>/

Slides:     <SLIDE_COUNT> PNGs → slides/
Transcript: transcript.md
```

If `--presentation` was used:
```
Presentation: presentation.md  (each slide paired with spoken text)
```

```
To open: open <OUTPUT_DIR>
```

If slide count is 0:
"No slides detected. The video may be primarily live footage or have a dark background.
Retry with: --threshold-brightness 40 --threshold-motion 25"

</process>

<error_handling>
- **Missing prerequisites:** Show exact install command, stop immediately.
- **No transcript:** Note it, skip transcript.md and presentation.md, still extract slides.
- **--presentation without SRT:** Warn and skip presentation.md — do not fail the whole run.
- **Video download fails:** May be geo-blocked, private, or age-restricted. Report yt-dlp error verbatim.
- **ffmpeg fails:** Check the downloaded file is valid (`file "$DOWNLOADED_VIDEO"`).
- **0 slides detected:** Suggest threshold tuning.
- **Very long video (>2h):** Warn — frame extraction may take several minutes.
</error_handling>

<principles>
1. Always ask for the URL if not provided.
2. Keep SRT_FILE accessible through Step 7 — delete only in Step 8 cleanup.
3. `--presentation` is opt-in: do not generate it unless the flag is present.
4. Clean up all temp files — only slides/, transcript.md, and optionally presentation.md remain.
</principles>
