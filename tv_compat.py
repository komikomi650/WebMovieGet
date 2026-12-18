"""Shared utilities for making MP4 files compatible with TV media players."""

from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
from typing import Any

# Emoji / non-BMP / variation selector / ZWJ / dingbats & misc symbols
_EMOJI_RE = re.compile(
    "["
    "\U00010000-\U0010FFFF"  # Supplementary planes (most emojis)
    "\u2600-\u27BF"          # Misc symbols & Dingbats
    "\uFE00-\uFE0F"          # Variation Selectors
    "\u200D"                 # Zero Width Joiner
    "\u20E3"                 # Combining Enclosing Keycap
    "]+",
    flags=re.UNICODE,
)
_WIN_FORBIDDEN_RE = re.compile(r'[\\/:*?"<>|]')
_WHITESPACE_RE = re.compile(r"\s+")


def sanitize_filename_for_tv(name: str, max_len: int = 50) -> str:
    """Remove emojis/forbidden chars and clamp length for TV USB/DLNA compatibility."""
    cleaned = _EMOJI_RE.sub("", name or "")
    cleaned = _WIN_FORBIDDEN_RE.sub(" ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip(" .")
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip(" ._-")
    return cleaned or "video"


def unique_output_path(directory: str, stem: str, ext: str = ".mp4") -> str:
    """Return a non-colliding file path in directory."""
    candidate = os.path.join(directory, f"{stem}{ext}")
    if not os.path.exists(candidate):
        return candidate
    idx = 1
    while True:
        candidate = os.path.join(directory, f"{stem}_{idx}{ext}")
        if not os.path.exists(candidate):
            return candidate
        idx += 1


def _subprocess_kwargs() -> dict[str, Any]:
    if os.name == "nt":
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    return {}


def find_ffmpeg_tools(base_dir: str | None = None) -> tuple[str | None, str | None]:
    """Locate ffmpeg and ffprobe executables."""
    def _find(exe_name: str) -> str | None:
        if base_dir:
            local = os.path.join(base_dir, exe_name)
            if os.path.isfile(local):
                return local
        in_path = shutil.which(exe_name)
        if in_path:
            return in_path
        if os.name == "nt":
            local_app = os.environ.get("LOCALAPPDATA", "")
            if local_app:
                winget_link = os.path.join(local_app, "Microsoft", "WinGet", "Links", exe_name)
                if os.path.isfile(winget_link):
                    return winget_link
                pattern = os.path.join(
                    local_app,
                    "Microsoft",
                    "WinGet",
                    "Packages",
                    "*FFmpeg*",
                    "**",
                    exe_name,
                )
                matches = glob.glob(pattern, recursive=True)
                if matches:
                    return matches[0]
        return None

    return _find("ffmpeg.exe" if os.name == "nt" else "ffmpeg"), _find(
        "ffprobe.exe" if os.name == "nt" else "ffprobe"
    )


def probe_mp4(ffprobe_path: str, file_path: str) -> dict[str, Any] | None:
    """Run ffprobe and return parsed JSON metadata."""
    cmd = [
        ffprobe_path,
        "-v",
        "error",
        "-show_entries",
        "format=format_name,duration,size,bit_rate:stream=index,codec_type,codec_name,codec_tag_string,profile,level,width,height,pix_fmt,sample_rate,channels",
        "-of",
        "json",
        file_path,
    ]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        **_subprocess_kwargs(),
    )
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return None


def _round_even(val: float, multiple: int = 4) -> int:
    rounded = int(round(val / multiple) * multiple)
    return max(multiple, rounded)


def compute_tv_target_resolution(width: int, height: int) -> tuple[int, int] | None:
    """Return target (width, height) if resizing is needed for TV compatibility, else None."""
    if width <= 0 or height <= 0:
        return None

    long_side = max(width, height)
    short_side = min(width, height)

    # 1) Downscale if exceeding 1080p (e.g. 1440x2560 -> 1080x1920)
    if long_side > 1920:
        scale = 1920.0 / long_side
        return _round_even(width * scale, 4), _round_even(height * scale, 4)

    # 2) Upscale tiny non-standard resolution (e.g. 202x360 -> 360x640)
    if short_side < 360:
        scale = 360.0 / short_side
        return _round_even(width * scale, 4), _round_even(height * scale, 4)

    # 3) Fix non-mod-4 dimensions
    if width % 4 != 0 or height % 4 != 0:
        return _round_even(width, 4), _round_even(height, 4)

    return None


def analyze_tv_compatibility(probe_info: dict[str, Any]) -> dict[str, Any]:
    """Inspect ffprobe metadata and determine required video/audio actions."""
    streams = probe_info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    reasons: list[str] = []
    need_video_encode = False
    need_audio_encode = False
    target_res: tuple[int, int] | None = None

    if video:
        vcodec = (video.get("codec_name") or "").lower()
        pix_fmt = (video.get("pix_fmt") or "").lower()
        width = int(video.get("width") or 0)
        height = int(video.get("height") or 0)

        if vcodec != "h264":
            need_video_encode = True
            reasons.append(f"video_codec:{vcodec}")
        if pix_fmt and pix_fmt not in ("yuv420p", "yuvj420p"):
            need_video_encode = True
            reasons.append(f"pix_fmt:{pix_fmt}")

        target_res = compute_tv_target_resolution(width, height)
        if target_res is not None:
            need_video_encode = True
            reasons.append(f"resolution:{width}x{height}->{target_res[0]}x{target_res[1]}")

    if audio:
        acodec = (audio.get("codec_name") or "").lower()
        if acodec != "aac":
            need_audio_encode = True
            reasons.append(f"audio_codec:{acodec}")

    return {
        "has_video": video is not None,
        "has_audio": audio is not None,
        "video_codec": (video or {}).get("codec_name"),
        "audio_codec": (audio or {}).get("codec_name"),
        "width": int((video or {}).get("width") or 0),
        "height": int((video or {}).get("height") or 0),
        "need_video_encode": need_video_encode,
        "need_audio_encode": need_audio_encode,
        "target_res": target_res,
        "reasons": reasons,
    }


def convert_mp4_for_tv(
    ffmpeg_path: str,
    ffprobe_path: str,
    src_path: str,
    dst_path: str,
) -> dict[str, Any]:
    """Convert or remux src_path into a TV-compatible H.264/AAC MP4 at dst_path."""
    probe_info = probe_mp4(ffprobe_path, src_path)
    if not probe_info:
        raise RuntimeError(f"ffprobe failed for: {src_path}")

    analysis = analyze_tv_compatibility(probe_info)
    if not analysis["has_video"]:
        raise RuntimeError(f"No video stream found in: {src_path}")

    os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
    stem, ext = os.path.splitext(dst_path)
    tmp_path = f"{stem}.tmp{ext}"
    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    cmd = [ffmpeg_path, "-y", "-i", src_path]

    if analysis["need_video_encode"]:
        if analysis["target_res"] is not None:
            tw, th = analysis["target_res"]
            cmd.extend(["-vf", f"scale={tw}:{th}:flags=lanczos"])
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "21",
                "-profile:v",
                "high",
                "-level",
                "4.1",
                "-pix_fmt",
                "yuv420p",
            ]
        )
    else:
        cmd.extend(["-c:v", "copy"])

    if analysis["has_audio"]:
        if analysis["need_audio_encode"]:
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "44100"])
        else:
            cmd.extend(["-c:a", "copy"])

    cmd.extend(["-movflags", "+faststart", tmp_path])

    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        **_subprocess_kwargs(),
    )
    if res.returncode != 0:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        tail = (res.stderr or "").strip().splitlines()[-5:]
        raise RuntimeError("ffmpeg failed: " + "\n".join(tail))

    os.replace(tmp_path, dst_path)
    return analysis
