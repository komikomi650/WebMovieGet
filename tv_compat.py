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


# Safe limits for Japanese HDD recorders / TVs over USB
MAX_TV_WIDTH = 1920
MAX_TV_HEIGHT = 1080
MAX_TV_FILE_BYTES = int(1.95 * 1024 * 1024 * 1024)  # < 2 GiB (safe margin under 2 GB)
TARGET_TV_BYTES = int(1.85 * 1024 * 1024 * 1024)   # Target cap when rate-limiting long videos


def _round_even(val: float, multiple: int = 4) -> int:
    rounded = int(round(val / multiple) * multiple)
    return max(multiple, rounded)


def compute_tv_video_filter(width: int, height: int) -> tuple[str | None, tuple[int, int] | None]:
    """Return (ffmpeg -vf filter, target (w, h)) so output is <=1920x1080 landscape."""
    if width <= 0 or height <= 0:
        return None, None

    # Portrait video (width < height): fit inside 1920x1080 with black pillarbox bars
    if width < height:
        vf = (
            f"scale={MAX_TV_WIDTH}:{MAX_TV_HEIGHT}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"pad={MAX_TV_WIDTH}:{MAX_TV_HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=black,"
            "setsar=1"
        )
        return vf, (MAX_TV_WIDTH, MAX_TV_HEIGHT)

    # Landscape/square video exceeding 1920x1080
    if width > MAX_TV_WIDTH or height > MAX_TV_HEIGHT:
        scale = min(MAX_TV_WIDTH / width, MAX_TV_HEIGHT / height)
        tw = _round_even(width * scale, 4)
        th = _round_even(height * scale, 4)
        return f"scale={tw}:{th}:flags=lanczos,setsar=1", (tw, th)

    # Tiny or non-mod-4 landscape video
    if height < 360:
        scale = 360.0 / height
        tw = min(MAX_TV_WIDTH, _round_even(width * scale, 4))
        th = _round_even(height * scale, 4)
        return f"scale={tw}:{th}:flags=lanczos,setsar=1", (tw, th)

    if width % 4 != 0 or height % 4 != 0:
        tw = _round_even(width, 4)
        th = _round_even(height, 4)
        return f"scale={tw}:{th}:flags=lanczos,setsar=1", (tw, th)

    return None, None


def compute_video_maxrate_kbps(duration_sec: float, audio_kbps: int = 192) -> int:
    """Compute a capped video bitrate (kbps) so total MP4 stays under 2 GB."""
    if duration_sec <= 0:
        return 2000
    total_kbps = int((TARGET_TV_BYTES * 8) / (duration_sec * 1000))
    # Leave room for audio + container overhead (~5%)
    video_kbps = int(total_kbps * 0.95) - audio_kbps
    return max(350, min(2500, video_kbps))


def analyze_tv_compatibility(probe_info: dict[str, Any]) -> dict[str, Any]:
    """Inspect ffprobe metadata and determine required video/audio actions."""
    streams = probe_info.get("streams", [])
    fmt = probe_info.get("format", {})
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    reasons: list[str] = []
    need_video_encode = False
    need_audio_encode = False
    vf_filter: str | None = None
    target_res: tuple[int, int] | None = None

    try:
        file_size = int(fmt.get("size") or 0)
    except (TypeError, ValueError):
        file_size = 0
    try:
        duration_sec = float(fmt.get("duration") or 0.0)
    except (TypeError, ValueError):
        duration_sec = 0.0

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

        vf_filter, target_res = compute_tv_video_filter(width, height)
        if vf_filter is not None and target_res is not None:
            need_video_encode = True
            reasons.append(f"resolution:{width}x{height}->{target_res[0]}x{target_res[1]}")

        if file_size > MAX_TV_FILE_BYTES:
            need_video_encode = True
            reasons.append(f"size:{file_size / (1024**3):.2f}GB>2GB")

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
        "duration": duration_sec,
        "size": file_size,
        "need_video_encode": need_video_encode,
        "need_audio_encode": need_audio_encode,
        "vf_filter": vf_filter,
        "target_res": target_res,
        "reasons": reasons,
    }


def convert_mp4_for_tv(
    ffmpeg_path: str,
    ffprobe_path: str,
    src_path: str,
    dst_path: str,
) -> dict[str, Any]:
    """Convert or remux src_path into a TV/recorder-compatible H.264/AAC MP4 (<2GB, <=1080p)."""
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
        if analysis["vf_filter"]:
            cmd.extend(["-vf", analysis["vf_filter"]])
        audio_kbps = 192 if analysis["need_audio_encode"] else 135
        maxrate_kbps = compute_video_maxrate_kbps(analysis["duration"], audio_kbps=audio_kbps)
        bufsize_kbps = maxrate_kbps * 2
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "23",
                "-maxrate",
                f"{maxrate_kbps}k",
                "-bufsize",
                f"{bufsize_kbps}k",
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
