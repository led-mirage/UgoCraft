from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class MediaInfo:
    input_path: Path
    duration_seconds: float
    width: int
    height: int
    source_fps: float
    frame_count: int | None
    video_codec: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["input_path"] = str(self.input_path)
        return data


@dataclass(frozen=True, slots=True)
class PreviewFrame:
    image_bytes: bytes
    mime_type: str
    timestamp_seconds: float


@dataclass(frozen=True, slots=True)
class ConversionRequest:
    input_path: Path
    output_path: Path | None = None
    preset: str = "small"
    start_seconds: float = 0.0
    duration_seconds: float | None = None
    fps: float | None = None
    scale_percent: float | None = None
    width: int | None = None
    colors: int | None = None
    max_frames: int | None = None
    loop_count: int = 0
    overwrite: bool = False


@dataclass(frozen=True, slots=True)
class ConversionPlan:
    request: ConversionRequest
    media: MediaInfo
    output_path: Path
    start_seconds: float
    duration_seconds: float
    width: int
    height: int
    scale_percent: float
    requested_fps: float
    effective_fps: float
    frame_count: int
    colors: int
    max_frames: int
    loop_count: int
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "input_path": str(self.media.input_path),
            "output_path": str(self.output_path),
            "start_seconds": self.start_seconds,
            "duration_seconds": self.duration_seconds,
            "width": self.width,
            "height": self.height,
            "scale_percent": self.scale_percent,
            "requested_fps": self.requested_fps,
            "effective_fps": self.effective_fps,
            "frame_count": self.frame_count,
            "colors": self.colors,
            "max_frames": self.max_frames,
            "loop_count": self.loop_count,
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class ConversionProgress:
    phase: str
    current_seconds: float
    total_seconds: float
    percent: float

    def to_dict(self) -> dict[str, float | str]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ConversionResult:
    output_path: Path
    file_size_bytes: int
    width: int
    height: int
    frame_count: int
    duration_seconds: float
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["output_path"] = str(self.output_path)
        data["warnings"] = list(self.warnings)
        return data

