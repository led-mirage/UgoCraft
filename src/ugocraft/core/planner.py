from __future__ import annotations

from pathlib import Path

from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import ConversionPlan, ConversionRequest, MediaInfo
from ugocraft.core.presets import get_preset


def _invalid(message: str) -> ConversionError:
    return ConversionError(ConversionErrorCode.INVALID_OPTION, message)


def _even_dimension(value: float) -> int:
    return max(2, round(value / 2) * 2)


def create_plan(request: ConversionRequest, media: MediaInfo) -> ConversionPlan:
    preset = get_preset(request.preset)
    start = request.start_seconds
    if start < 0 or start >= media.duration_seconds:
        raise ConversionError(
            ConversionErrorCode.INVALID_RANGE,
            "開始位置は0秒以上、動画の長さ未満で指定してください。",
        )

    available = media.duration_seconds - start
    duration = request.duration_seconds if request.duration_seconds is not None else available
    if duration <= 0:
        raise ConversionError(
            ConversionErrorCode.INVALID_RANGE,
            "変換する長さは0秒より大きい値を指定してください。",
        )
    if duration > available + 0.001:
        raise ConversionError(
            ConversionErrorCode.INVALID_RANGE,
            "指定範囲が動画の長さを超えています。",
        )
    duration = min(duration, available)

    fps = request.fps if request.fps is not None else preset.fps
    colors = request.colors if request.colors is not None else preset.colors
    max_frames = request.max_frames if request.max_frames is not None else preset.max_frames

    if request.width is not None and not 64 <= request.width <= 1920:
        raise _invalid("出力幅は64～1920ピクセルで指定してください。")
    if request.scale_percent is not None and not 1 <= request.scale_percent <= 100:
        raise _invalid("倍率は1～100%で指定してください。")
    if not 1 <= fps <= 20:
        raise _invalid("FPSは1～20で指定してください。")
    if not 16 <= colors <= 256:
        raise _invalid("色数は16～256で指定してください。")
    if not 1 <= max_frames <= 500:
        raise _invalid("最大フレーム数は1～500で指定してください。")
    if request.loop_count < 0:
        raise _invalid("ループ回数は0以上で指定してください。0は無限ループです。")

    size_capped = False
    if request.width is not None:
        width = request.width
        height = _even_dimension(media.height * width / media.width)
    else:
        requested_scale = (
            request.scale_percent
            if request.scale_percent is not None
            else preset.scale_percent
        )
        scale_factor = requested_scale / 100.0
        if request.scale_percent is None:
            capped_factor = min(
                scale_factor,
                preset.max_long_edge / max(media.width, media.height),
                1.0,
            )
            size_capped = capped_factor < scale_factor - 0.000001
            scale_factor = capped_factor
        width = _even_dimension(media.width * scale_factor)
        height = _even_dimension(media.height * scale_factor)

    output_scale_percent = min(
        width / media.width,
        height / media.height,
    ) * 100.0

    desired_frames = max(1, round(duration * fps))
    frame_count = min(desired_frames, max_frames)
    effective_fps = frame_count / duration

    output = request.output_path or media.input_path.with_suffix(".gif")
    output = Path(output).expanduser().resolve()
    if output.suffix.lower() != ".gif":
        raise _invalid("出力ファイルの拡張子は.gifを指定してください。")
    if output == media.input_path:
        raise _invalid("出力先には入力動画とは異なるファイルを指定してください。")
    if output.exists() and not request.overwrite:
        raise ConversionError(
            ConversionErrorCode.OUTPUT_EXISTS,
            f"出力ファイルは既に存在します: {output}",
        )
    if not output.parent.exists():
        raise _invalid(f"出力先のフォルダーが存在しません: {output.parent}")

    warnings: list[str] = []
    if size_capped:
        warnings.append(
            f"長辺をプリセット上限の{preset.max_long_edge}pxに収めます。"
        )
    if frame_count < desired_frames:
        warnings.append(
            f"最大{max_frames}フレームに収めるため、実効FPSを{effective_fps:.2f}に下げます。"
        )
    if effective_fps < 3:
        warnings.append("実効FPSが3未満のため、動きが大きく飛ぶ可能性があります。")
    if request.width is not None and width > media.width:
        warnings.append("元動画より大きな幅が指定されているため、拡大して出力します。")
    if width * height >= 1920 * 1080:
        warnings.append(
            "出力解像度が高いため、GIFのファイルサイズが非常に大きくなる可能性があります。"
        )

    return ConversionPlan(
        request=request,
        media=media,
        output_path=output,
        start_seconds=start,
        duration_seconds=duration,
        width=width,
        height=height,
        scale_percent=output_scale_percent,
        requested_fps=fps,
        effective_fps=effective_fps,
        frame_count=frame_count,
        colors=colors,
        max_frames=max_frames,
        loop_count=request.loop_count,
        warnings=tuple(warnings),
    )

