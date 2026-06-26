#!/usr/bin/env python3
"""
Slide detector — filters extracted video frames to keep only slide frames.

A frame is classified as a slide if:
  - It is mostly static (low diff from previous frame)
  - It has meaningful edge content (text, shapes, diagrams)
  - It has sufficient brightness (slides are usually light or clearly-lit dark)

Deduplication: consecutive frames that are nearly identical are collapsed to one.

Usage:
  python3 detect_slides.py <frames_dir> <output_dir>
  python3 detect_slides.py <frames_dir> <output_dir> --threshold-edge 8 --threshold-motion 15 --threshold-brightness 70 --dedup-threshold 5
"""

import sys
import os
import argparse
import shutil
from pathlib import Path
from PIL import Image, ImageFilter, ImageChops, ImageStat

def metrics(img_path, prev_path=None):
    img = Image.open(img_path).convert("L")
    w, h = img.size

    brightness = ImageStat.Stat(img).mean[0]

    edges = img.filter(ImageFilter.FIND_EDGES)
    edge_density = ImageStat.Stat(edges).mean[0]

    if prev_path is not None:
        prev = Image.open(prev_path).convert("L").resize((w, h), Image.LANCZOS)
        diff = ImageChops.difference(img, prev)
        frame_diff = ImageStat.Stat(diff).mean[0]
    else:
        frame_diff = 0.0

    return brightness, edge_density, frame_diff


def main():
    parser = argparse.ArgumentParser(description="Detect slide frames from extracted video frames")
    parser.add_argument("frames_dir", help="Directory with extracted PNG frames")
    parser.add_argument("output_dir", help="Directory to save slide frames")
    parser.add_argument("--threshold-edge", type=float, default=8.0,
                        help="Min edge density to count as a content frame (default: 8)")
    parser.add_argument("--threshold-motion", type=float, default=15.0,
                        help="Max frame diff to count as static/slide (default: 15)")
    parser.add_argument("--threshold-brightness", type=float, default=70.0,
                        help="Min mean brightness (0-255) for a slide (default: 70)")
    parser.add_argument("--dedup-threshold", type=float, default=5.0,
                        help="Max diff from last saved slide to skip as duplicate (default: 5)")
    args = parser.parse_args()

    frames_dir = Path(args.frames_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    frames = sorted(frames_dir.glob("*.png"))
    if not frames:
        frames = sorted(frames_dir.glob("*.jpg"))

    if not frames:
        print("ERROR: No frames found in", frames_dir, file=sys.stderr)
        sys.exit(1)

    print(f"Processing {len(frames)} frames...", file=sys.stderr)

    slides = []
    prev_frame = None
    last_saved_path = None
    slide_idx = 1

    for i, frame in enumerate(frames):
        try:
            brightness, edge_density, frame_diff = metrics(frame, prev_frame)
        except Exception as e:
            print(f"  SKIP {frame.name}: {e}", file=sys.stderr)
            prev_frame = frame
            continue

        is_candidate = (
            edge_density >= args.threshold_edge
            and frame_diff <= args.threshold_motion
            and brightness >= args.threshold_brightness
        )

        if is_candidate:
            if last_saved_path is not None:
                try:
                    _, _, diff_from_last = metrics(frame, last_saved_path)
                    if diff_from_last < args.dedup_threshold:
                        prev_frame = frame
                        continue
                except Exception:
                    pass

            dest_name = f"slide_{slide_idx:04d}__{frame.stem}.png"
            dest = output_dir / dest_name
            img = Image.open(frame).convert("RGB")
            img.save(dest, "PNG", optimize=True)
            slides.append(dest_name)
            last_saved_path = frame
            slide_idx += 1

            if i % 50 == 0 or slide_idx <= 3:
                print(f"  [{i+1}/{len(frames)}] Slide saved: {dest_name} "
                      f"(brightness={brightness:.1f}, edges={edge_density:.1f}, diff={frame_diff:.1f})",
                      file=sys.stderr)

        prev_frame = frame

    print(f"\nSLIDES_DETECTED={len(slides)}")
    for s in slides:
        print(f"SLIDE:{s}")


if __name__ == "__main__":
    main()
