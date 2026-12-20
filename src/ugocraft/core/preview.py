from __future__ import annotations

import subprocess
import sys

from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import MediaInfo, PreviewFrame
from ugocraft.core.probe import resolve_executable


def create_preview_frame(
    media: MediaInfo,
    ffmpeg_path: str = "ffmpeg",
    max_width: int = 640,
) -> PreviewFrame:
    ffmpeg = resolve_executable(ffmpeg_path, "ffmpeg")
    timestamp = min(1.0, max(0.0, media.duration_seconds * 0.1))
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{timestamp:.6f}",
        "-i",
        str(media.input_path),
        "-frames:v",
        "1",
        "-vf",
        f"scale='min({max_width},iw)':-2",
        "-c:v",
        "mjpeg",
        "-q:v",
        "3",
        "-f",
        "image2pipe",
        "pipe:1",
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            timeout=20,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
    except subprocess.TimeoutExpired as exc:
        raise ConversionError(
            ConversionErrorCode.ENCODE_FAILED,
            "動画のプレビュー生成がタイムアウトしました。",
        ) from exc
    except OSError as exc:
        raise ConversionError(
            ConversionErrorCode.FFMPEG_NOT_FOUND,
            "プレビュー用のffmpegを実行できませんでした。",
            str(exc),
        ) from exc

    if completed.returncode != 0 or not completed.stdout:
        details = completed.stderr.decode("utf-8", errors="replace").strip()
        raise ConversionError(
            ConversionErrorCode.ENCODE_FAILED,
            "動画のプレビューを生成できませんでした。",
            details or None,
        )

    return PreviewFrame(
        image_bytes=completed.stdout,
        mime_type="image/jpeg",
        timestamp_seconds=timestamp,
    )
