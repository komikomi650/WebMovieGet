"""Batch converter to make existing MP4 files compatible with TV media players."""

from __future__ import annotations

import argparse
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from tv_compat import (
    analyze_tv_compatibility,
    convert_mp4_for_tv,
    find_ffmpeg_tools,
    probe_mp4,
    sanitize_filename_for_tv,
    unique_output_path,
)


def main() -> int:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    default_target = os.path.join(base_dir, "参照不可")

    parser = argparse.ArgumentParser(
        description="Convert MP4 files to TV-compatible H.264/AAC MP4 with clean filenames."
    )
    parser.add_argument(
        "target_dir",
        nargs="?",
        default=default_target,
        help="Directory containing MP4 files to convert.",
    )
    parser.add_argument(
        "--out-dir",
        default=None,
        help="Output directory (default: <target_dir>/TV対応済み).",
    )
    parser.add_argument(
        "--max-len",
        type=int,
        default=40,
        help="Maximum filename length excluding extension (default: 40).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned conversions and filenames without running ffmpeg.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing files in the output directory.",
    )
    args = parser.parse_args()

    target_dir = os.path.abspath(args.target_dir)
    if not os.path.isdir(target_dir):
        print(f"[ERROR] Target directory not found: {target_dir}", file=sys.stderr)
        return 1

    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.join(target_dir, "TV対応済み")
    ffmpeg_path, ffprobe_path = find_ffmpeg_tools(base_dir)
    if not ffmpeg_path or not ffprobe_path:
        print("[ERROR] ffmpeg.exe / ffprobe.exe not found. Run setup.bat first.", file=sys.stderr)
        return 1

    mp4_files = sorted(
        f
        for f in os.listdir(target_dir)
        if f.lower().endswith(".mp4") and os.path.isfile(os.path.join(target_dir, f))
    )
    if not mp4_files:
        print(f"[INFO] No MP4 files found in: {target_dir}")
        return 0

    print(f"Target : {target_dir}")
    print(f"Output : {out_dir}")
    print(f"FFmpeg : {ffmpeg_path}")
    print(f"Files  : {len(mp4_files)}\n")

    used_names: set[str] = set()
    success = 0
    skipped = 0
    failed = 0

    for idx, fname in enumerate(mp4_files, 1):
        src_path = os.path.join(target_dir, fname)
        stem, _ = os.path.splitext(fname)
        clean_stem = sanitize_filename_for_tv(stem, max_len=args.max_len)

        # Prevent collisions within the same batch
        candidate_stem = clean_stem
        suffix = 1
        while candidate_stem.lower() in used_names:
            candidate_stem = f"{clean_stem}_{suffix}"
            suffix += 1
        used_names.add(candidate_stem.lower())

        dst_path = os.path.join(out_dir, f"{candidate_stem}.mp4")

        probe_info = probe_mp4(ffprobe_path, src_path)
        if not probe_info:
            print(f"[{idx}/{len(mp4_files)}] SKIP (ffprobe failed): {fname}")
            failed += 1
            continue

        analysis = analyze_tv_compatibility(probe_info)
        mode = "RE-ENCODE (H.264)" if analysis["need_video_encode"] else "REMUX (faststart)"
        reasons = ", ".join(analysis["reasons"]) if analysis["reasons"] else "already H.264/AAC"

        print(f"[{idx}/{len(mp4_files)}] {fname}")
        print(f"  -> {os.path.basename(dst_path)}")
        print(f"  -> Mode: {mode} ({reasons})")

        if args.dry_run:
            continue

        if os.path.exists(dst_path) and not args.overwrite:
            print("  -> Already exists, skipping (use --overwrite to reconvert).")
            skipped += 1
            continue

        try:
            convert_mp4_for_tv(ffmpeg_path, ffprobe_path, src_path, dst_path)
            print("  -> Done.")
            success += 1
        except Exception as exc:
            print(f"  -> [ERROR] {exc}", file=sys.stderr)
            failed += 1

    if not args.dry_run:
        print(f"\nFinished: {success} converted, {skipped} skipped, {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
