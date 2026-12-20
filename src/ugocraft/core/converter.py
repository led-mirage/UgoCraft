from __future__ import annotations

import os
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path

from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import ConversionPlan, ConversionProgress, ConversionResult
from ugocraft.core.probe import resolve_executable

ProgressCallback = Callable[[ConversionProgress], None]


class CancellationToken:
    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def raise_if_cancelled(self) -> None:
        if self.is_cancelled:
            raise ConversionError(ConversionErrorCode.CANCELLED, "変換をキャンセルしました。")


def _format_number(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def _emit(
    callback: ProgressCallback | None,
    phase: str,
    current: float,
    total: float,
) -> None:
    if callback is None:
        return
    safe_total = max(total, 0.001)
    callback(
        ConversionProgress(
            phase=phase,
            current_seconds=min(max(current, 0.0), total),
            total_seconds=total,
            percent=min(max(current / safe_total * 100.0, 0.0), 100.0),
        )
    )


def _parse_time(value: str) -> float | None:
    try:
        hours, minutes, seconds = value.split(":")
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    except (ValueError, TypeError):
        return None


def _run_ffmpeg(
    command: list[str],
    phase: str,
    duration: float,
    callback: ProgressCallback | None,
    token: CancellationToken,
) -> None:
    token.raise_if_cancelled()
    _emit(callback, phase, 0.0, duration)
    process: subprocess.Popen[str] | None = None
    stderr_thread: threading.Thread | None = None
    stderr_chunks: list[str] = []

    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )

        def consume_stderr() -> None:
            assert process is not None and process.stderr is not None
            stderr_chunks.extend(process.stderr.readlines())

        stderr_thread = threading.Thread(target=consume_stderr, daemon=True)
        stderr_thread.start()

        assert process.stdout is not None
        for raw_line in process.stdout:
            if token.is_cancelled:
                process.terminate()
                break
            key, separator, value = raw_line.strip().partition("=")
            if not separator:
                continue
            if key == "out_time":
                seconds = _parse_time(value)
                if seconds is not None:
                    _emit(callback, phase, seconds, duration)

        return_code = process.wait()
        stderr_thread.join(timeout=2)
        token.raise_if_cancelled()
        if return_code != 0:
            raise ConversionError(
                ConversionErrorCode.ENCODE_FAILED,
                "GIFの変換に失敗しました。",
                "".join(stderr_chunks).strip() or None,
            )
        _emit(callback, phase, duration, duration)
    except OSError as exc:
        raise ConversionError(
            ConversionErrorCode.FFMPEG_NOT_FOUND,
            "ffmpegを実行できませんでした。",
            str(exc),
        ) from exc
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if stderr_thread is not None and stderr_thread.is_alive():
            stderr_thread.join(timeout=2)
        if process is not None:
            if process.stdout is not None:
                process.stdout.close()
            if process.stderr is not None:
                process.stderr.close()


def _replace_output(source: Path, destination: Path) -> None:
    retry_delays = (0.05, 0.1, 0.2, 0.4, 0.8, 1.0)
    for attempt in range(len(retry_delays) + 1):
        try:
            os.replace(source, destination)
            return
        except PermissionError as exc:
            if attempt == len(retry_delays):
                raise ConversionError(
                    ConversionErrorCode.ENCODE_FAILED,
                    "出力ファイルを保存できませんでした。",
                    str(exc),
                ) from exc
            time.sleep(retry_delays[attempt])


def convert(
    plan: ConversionPlan,
    ffmpeg_path: str = "ffmpeg",
    progress_callback: ProgressCallback | None = None,
    cancellation_token: CancellationToken | None = None,
) -> ConversionResult:
    ffmpeg = resolve_executable(ffmpeg_path, "ffmpeg")
    token = cancellation_token or CancellationToken()
    token.raise_if_cancelled()

    output = plan.output_path
    temp_output = output.with_name(f".{output.stem}.{uuid.uuid4().hex}.tmp.gif")
    fps = _format_number(plan.effective_fps)
    scale_filter = f"fps={fps},scale={plan.width}:{plan.height}:flags=lanczos"

    try:
        with tempfile.TemporaryDirectory(prefix="ugocraft-") as temp_dir:
            palette = Path(temp_dir) / "palette.png"
            common_input = [
                "-ss",
                _format_number(plan.start_seconds),
                "-t",
                _format_number(plan.duration_seconds),
                "-i",
                str(plan.media.input_path),
            ]
            palette_command = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostats",
                "-progress",
                "pipe:1",
                "-y",
                *common_input,
                "-vf",
                f"{scale_filter},palettegen=max_colors={plan.colors}:stats_mode=diff",
                str(palette),
            ]
            _run_ffmpeg(
                palette_command,
                "generating_palette",
                plan.duration_seconds,
                progress_callback,
                token,
            )

            encode_command = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostats",
                "-progress",
                "pipe:1",
                "-y",
                *common_input,
                "-i",
                str(palette),
                "-lavfi",
                f"[0:v]{scale_filter}[v];[v][1:v]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
                "-loop",
                str(plan.loop_count),
                str(temp_output),
            ]
            _run_ffmpeg(
                encode_command,
                "encoding",
                plan.duration_seconds,
                progress_callback,
                token,
            )

        token.raise_if_cancelled()
        if output.exists() and not plan.request.overwrite:
            raise ConversionError(
                ConversionErrorCode.OUTPUT_EXISTS,
                f"出力ファイルは既に存在します: {output}",
            )
        _replace_output(temp_output, output)
    except BaseException:
        temp_output.unlink(missing_ok=True)
        raise

    file_size = output.stat().st_size
    warnings = list(plan.warnings)
    if file_size > 10 * 1024 * 1024:
        warnings.append("出力ファイルが10 MiBを超えています。軽量プリセットや短い範囲を検討してください。")
    return ConversionResult(
        output_path=output,
        file_size_bytes=file_size,
        width=plan.width,
        height=plan.height,
        frame_count=plan.frame_count,
        duration_seconds=plan.duration_seconds,
        warnings=tuple(warnings),
    )

