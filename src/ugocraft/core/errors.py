from __future__ import annotations

from enum import StrEnum


class ConversionErrorCode(StrEnum):
    INPUT_NOT_FOUND = "input_not_found"
    INVALID_VIDEO = "invalid_video"
    FFMPEG_NOT_FOUND = "ffmpeg_not_found"
    OUTPUT_EXISTS = "output_exists"
    INVALID_RANGE = "invalid_range"
    INVALID_OPTION = "invalid_option"
    ENCODE_FAILED = "encode_failed"
    CANCELLED = "cancelled"


class ConversionError(Exception):
    def __init__(
        self,
        code: ConversionErrorCode,
        message: str,
        details: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details

    def to_dict(self) -> dict[str, str | None]:
        return {
            "code": self.code.value,
            "message": self.message,
            "details": self.details,
        }

