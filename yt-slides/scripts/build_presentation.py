#!/usr/bin/env python3
"""
Builds presentation.md — each slide paired with the text spoken during it.

Slide timestamps are derived from frame filenames (frame_00042 = 42 seconds at 1fps).
SRT entries are matched to each slide's time window.

Usage:
  python3 build_presentation.py <slides_dir> <srt_file> <output_md> \
    --title "Video Title" --channel "Channel" --date "2024-01-01" --video-url "https://..."
"""

import sys
import re
import argparse
from pathlib import Path


def parse_srt(srt_path):
    """Return list of (start_sec, end_sec, text) from an SRT file."""
    with open(srt_path, encoding="utf-8") as f:
        content = f.read()

    entries = []
    for block in re.split(r"\n\n+", content.strip()):
        lines = block.strip().split("\n")

        tc_line = next((l for l in lines if re.match(r"\d{2}:\d{2}:\d{2}", l)), None)
        if not tc_line:
            continue

        m = re.match(
            r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})",
            tc_line,
        )
        if not m:
            continue

        start = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000
        end   = int(m[5]) * 3600 + int(m[6]) * 60 + int(m[7]) + int(m[8]) / 1000

        text_lines = [
            l for l in lines
            if l.strip()
            and not re.match(r"^\d+$", l.strip())
            and not re.match(r"\d{2}:\d{2}:\d{2}", l)
        ]
        text = " ".join(text_lines)
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"\[.*?\]", "", text)
        text = re.sub(r">>", "", text).strip()
        if text:
            entries.append((start, end, text))

    return entries


def frame_seconds(filename):
    """Extract seconds from a filename like 'slide_0001__frame_00042.png'."""
    m = re.search(r"frame_(\d+)", filename)
    return int(m.group(1)) if m else None


def fmt_time(sec):
    h, r = divmod(int(sec), 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def text_for_range(entries, start, end):
    """Concatenate deduplicated SRT text that overlaps [start, end]."""
    seen, parts = set(), []
    for s, e, t in entries:
        if s < end and e > start and t not in seen:
            parts.append(t)
            seen.add(t)
    return " ".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slides_dir")
    ap.add_argument("srt_file")
    ap.add_argument("output_md")
    ap.add_argument("--title",     default="Video")
    ap.add_argument("--channel",   default="")
    ap.add_argument("--date",      default="")
    ap.add_argument("--video-url", default="")
    args = ap.parse_args()

    slides_dir  = Path(args.slides_dir)
    srt_path    = Path(args.srt_file)
    output_path = Path(args.output_md)

    slides = sorted(
        slides_dir.glob("slide_*.png"),
        key=lambda p: frame_seconds(p.name) or 0,
    )
    if not slides:
        print("ERROR: no slide PNGs found in", slides_dir, file=sys.stderr)
        sys.exit(1)

    srt_entries = parse_srt(srt_path) if srt_path.exists() else []
    last_srt_end = srt_entries[-1][1] if srt_entries else 0

    # Build (start, end) pairs for each slide
    slide_windows = []
    for i, slide in enumerate(slides):
        t_start = frame_seconds(slide.name) or 0
        if i + 1 < len(slides):
            t_end = frame_seconds(slides[i + 1].name) or (t_start + 30)
        else:
            t_end = max(last_srt_end, t_start + 30)
        slide_windows.append((t_start, t_end))

    # Compose markdown
    out = []
    out.append("---")
    out.append(f'title: "{args.title}"')
    if args.channel:
        out.append(f'channel: "{args.channel}"')
    if args.date:
        out.append(f"date: {args.date}")
    if args.video_url:
        out.append(f'source: "{args.video_url}"')
    out.append("---\n")

    out.append(f"# {args.title}\n")

    meta = []
    if args.channel:
        meta.append(f"**Channel:** {args.channel}")
    if args.date:
        meta.append(f"**Date:** {args.date}")
    if args.video_url:
        meta.append(f"[Watch on YouTube]({args.video_url})")
    if meta:
        out.append(" | ".join(meta) + "\n")

    out.append("---\n")

    for i, (slide, (t_start, t_end)) in enumerate(zip(slides, slide_windows)):
        time_label = f"{fmt_time(t_start)} – {fmt_time(t_end)}"
        out.append(f"## Slide {i + 1}  `{time_label}`\n")
        # Image path relative to where presentation.md lives (one level up from slides/)
        out.append(f"![Slide {i + 1}](slides/{slide.name})\n")

        if srt_entries:
            spoken = text_for_range(srt_entries, t_start, t_end)
            if spoken:
                out.append(f"{spoken}\n")
            else:
                out.append("*[brak mowy podczas tego slajdu]*\n")

        out.append("---\n")

    output_path.write_text("\n".join(out), encoding="utf-8")
    print(f"Saved: {output_path}")
    print(f"SLIDES_IN_DOC={len(slides)}")


if __name__ == "__main__":
    main()
