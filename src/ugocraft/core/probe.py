from __future__ import annotations

import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import MediaInfo


def resolve_executable(name_or_path: str, display_name: str) -> str:
    if Path(name_or_path).name == name_or_path:
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root:
            bundled_name = name_or_path
            if sys.platform == "win32" and not bundled_name.lower().endswith(".exe"):
                bundled_name += ".exe"
            bundled = Path(bundle_root) / bundled_name
            if bundled.is_file():
                return str(bundled)
    executable = shutil.which(name_or_path)
    if executable is None:
        raise ConversionError(
            ConversionErrorCode.FFMPEG_NOT_FOUND,
            f"{display_name}が見つかりません。PATHまたは実行ファイルの場所を確認してください。",
        )
    return executable


def _parse_rate(value: str | None) -> float:
    if not value or value == "0/0":
        return 0.0
    try:
        return float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe_video(input_path: Path, ffprobe_path: str = "ffprobe") -> MediaInfo:
    path = input_path.expanduser().resolve()
    if not path.is_file():
        raise ConversionError(
            ConversionErrorCode.INPUT_NOT_FOUND,
            f"入力ファイルが見つかりません: {path}",
        )

    ffprobe = resolve_executable(ffprobe_path, "ffprobe")
    command = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,duration",
        "-of",
        "json",
        str(path),
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
    except OSError as exc:
        raise ConversionError(
            ConversionErrorCode.FFMPEG_NOT_FOUND,
            "ffprobeを実行できませんでした。",
            str(exc),
        ) from exc

    if completed.returncode != 0:
        raise ConversionError(
            ConversionErrorCode.INVALID_VIDEO,
            "動画を読み込めませんでした。",
            completed.stderr.strip() or None,
        )

    try:
        payload: dict[str, Any] = json.loads(completed.stdout)
        video = next(
            stream
            for stream in payload.get("streams", [])
            if stream.get("codec_type") == "video"
        )
        duration = float(video.get("duration") or payload["format"]["duration"])
        width = int(video["width"])
        height = int(video["height"])
    except (KeyError, StopIteration, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ConversionError(
            ConversionErrorCode.INVALID_VIDEO,
            "有効な映像ストリームが見つかりませんでした。",
            completed.stdout.strip() or None,
        ) from exc

    if duration <= 0 or width <= 0 or height <= 0:
        raise ConversionError(
            ConversionErrorCode.INVALID_VIDEO,
            "動画の長さまたは解像度が不正です。",
        )

    raw_count = video.get("nb_frames")
    try:
        frame_count = int(raw_count) if raw_count not in (None, "N/A") else None
    except (TypeError, ValueError):
        frame_count = None

    return MediaInfo(
        input_path=path,
        duration_seconds=duration,
        width=width,
        height=height,
        source_fps=_parse_rate(video.get("avg_frame_rate")),
        frame_count=frame_count,
        video_codec=str(video.get("codec_name") or "unknown"),
    )

