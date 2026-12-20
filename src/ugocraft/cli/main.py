from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ugocraft import __version__
from ugocraft.application.service import ConversionService
from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import ConversionProgress, ConversionRequest
from ugocraft.core.presets import PRESETS


def _program_name() -> str:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).stem
    return "ugocraft"


def _time_value(value: str) -> float:
    try:
        if ":" not in value:
            result = float(value)
        else:
            parts = value.split(":")
            if len(parts) == 2:
                minutes, seconds = parts
                result = int(minutes) * 60 + float(seconds)
            elif len(parts) == 3:
                hours, minutes, seconds = parts
                result = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
            else:
                raise ValueError
        if result < 0:
            raise ValueError
        return result
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "秒数、MM:SS、またはHH:MM:SS形式で指定してください。"
        ) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=_program_name(),
        description="動画ファイルをアニメーションGIFへ変換します。",
    )
    parser.add_argument("input", type=Path, help="入力動画ファイル")
    parser.add_argument("-o", "--output", type=Path, help="出力GIFファイル")
    parser.add_argument(
        "--preset",
        choices=PRESETS,
        default="small",
        help="品質プリセット（既定: small）",
    )
    parser.add_argument(
        "--start",
        type=_time_value,
        default=0.0,
        help="開始位置（秒、MM:SS、HH:MM:SS。既定: 0秒）",
    )
    parser.add_argument(
        "--duration",
        type=_time_value,
        help="変換する長さ（秒、MM:SS、HH:MM:SS。既定: 動画の末尾まで）",
    )
    parser.add_argument("--fps", type=float, help="抽出FPS（1～20）")
    parser.add_argument("--scale", type=float, help="元動画に対する倍率（1～100%%）")
    parser.add_argument("--width", type=int, help="出力幅（64～1920）")
    parser.add_argument("--colors", type=int, help="色数（16～256）")
    parser.add_argument("--max-frames", type=int, help="最大フレーム数（1～500）")
    parser.add_argument("--loop", type=int, default=0, help="ループ回数（0は無限）")
    parser.add_argument("--force", action="store_true", help="既存ファイルを上書き")
    parser.add_argument("--quiet", action="store_true", help="進捗表示を抑制")
    parser.add_argument("--ffmpeg", default="ffmpeg", help=argparse.SUPPRESS)
    parser.add_argument("--ffprobe", default="ffprobe", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _size_text(size: int) -> str:
    return f"{size / (1024 * 1024):.2f} MiB"


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    request = ConversionRequest(
        input_path=args.input,
        output_path=args.output,
        preset=args.preset,
        start_seconds=args.start,
        duration_seconds=args.duration,
        fps=args.fps,
        scale_percent=args.scale,
        width=args.width,
        colors=args.colors,
        max_frames=args.max_frames,
        loop_count=args.loop,
        overwrite=args.force,
    )
    service = ConversionService(args.ffmpeg, args.ffprobe)

    last_phase = ""

    def show_progress(progress: ConversionProgress) -> None:
        nonlocal last_phase
        if args.quiet:
            return
        label = "パレット生成" if progress.phase == "generating_palette" else "GIF生成"
        prefix = "\n" if last_phase and last_phase != progress.phase else ""
        print(f"{prefix}\r{label}: {progress.percent:6.1f}%", end="", flush=True)
        last_phase = progress.phase

    try:
        plan = service.create_plan(request)
        if not args.quiet:
            print(
                f"{plan.media.width}x{plan.media.height} / {plan.media.duration_seconds:.2f}秒"
                f" -> {plan.width}x{plan.height} / {plan.frame_count}フレーム"
            )
            for warning in plan.warnings:
                print(f"警告: {warning}")
        result = service.execute_plan(plan, show_progress)
    except KeyboardInterrupt:
        if not args.quiet:
            print("\n変換を中止しました。", file=sys.stderr)
        return 130
    except ConversionError as exc:
        print(f"エラー: {exc.message}", file=sys.stderr)
        if exc.details:
            print(exc.details, file=sys.stderr)
        return 130 if exc.code == ConversionErrorCode.CANCELLED else 1

    if not args.quiet:
        if last_phase:
            print()
        print(f"作成しました: {result.output_path} ({_size_text(result.file_size_bytes)})")
        for warning in result.warnings:
            if warning not in plan.warnings:
                print(f"警告: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

