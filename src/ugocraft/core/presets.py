from __future__ import annotations

from dataclasses import asdict, dataclass

from ugocraft.core.errors import ConversionError, ConversionErrorCode


@dataclass(frozen=True, slots=True)
class Preset:
    id: str
    label: str
    scale_percent: float
    max_long_edge: int
    fps: float
    colors: int
    max_frames: int

    def to_dict(self) -> dict[str, str | int | float]:
        return asdict(self)


PRESETS: dict[str, Preset] = {
    "small": Preset("small", "軽量", 50.0, 960, 6.0, 64, 60),
    "balanced": Preset("balanced", "標準", 75.0, 1280, 8.0, 128, 120),
    "quality": Preset("quality", "高画質", 100.0, 1920, 12.0, 256, 180),
}


def get_preset(preset_id: str) -> Preset:
    try:
        return PRESETS[preset_id]
    except KeyError as exc:
        raise ConversionError(
            ConversionErrorCode.INVALID_OPTION,
            f"不明なプリセットです: {preset_id}",
        ) from exc

