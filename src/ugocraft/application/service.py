from __future__ import annotations

from collections.abc import Callable

from ugocraft.core.converter import CancellationToken, convert
from ugocraft.core.models import (
    ConversionPlan,
    ConversionProgress,
    ConversionRequest,
    ConversionResult,
    MediaInfo,
    PreviewFrame,
)
from ugocraft.core.planner import create_plan
from ugocraft.core.preview import create_preview_frame
from ugocraft.core.probe import probe_video


class ConversionService:
    def __init__(self, ffmpeg_path: str = "ffmpeg", ffprobe_path: str = "ffprobe") -> None:
        self.ffmpeg_path = ffmpeg_path
        self.ffprobe_path = ffprobe_path

    def probe(self, request: ConversionRequest) -> MediaInfo:
        return probe_video(request.input_path, self.ffprobe_path)

    def create_plan(
        self,
        request: ConversionRequest,
        media: MediaInfo | None = None,
    ) -> ConversionPlan:
        return create_plan(request, media or self.probe(request))

    def create_preview(self, media: MediaInfo) -> PreviewFrame:
        return create_preview_frame(media, self.ffmpeg_path)

    def convert(
        self,
        request: ConversionRequest,
        progress_callback: Callable[[ConversionProgress], None] | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> ConversionResult:
        plan = self.create_plan(request)
        return self.execute_plan(plan, progress_callback, cancellation_token)

    def execute_plan(
        self,
        plan: ConversionPlan,
        progress_callback: Callable[[ConversionProgress], None] | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> ConversionResult:
        return convert(
            plan,
            self.ffmpeg_path,
            progress_callback,
            cancellation_token,
        )

