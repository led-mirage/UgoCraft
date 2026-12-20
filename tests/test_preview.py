from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from ugocraft.core.errors import ConversionError
from ugocraft.core.models import MediaInfo
from ugocraft.core.preview import create_preview_frame


class PreviewFrameTests(unittest.TestCase):
    def setUp(self) -> None:
        self.media = MediaInfo(
            input_path=Path("input.mov").resolve(),
            duration_seconds=8.0,
            width=1920,
            height=1080,
            source_fps=30.0,
            frame_count=240,
            video_codec="h264",
        )

    def test_ffmpeg_generates_a_bounded_jpeg_without_a_console_window(self) -> None:
        completed = subprocess.CompletedProcess([], 0, b"jpeg-data", b"")
        with (
            patch("ugocraft.core.preview.resolve_executable", return_value="ffmpeg"),
            patch("ugocraft.core.preview.subprocess.run", return_value=completed) as run,
        ):
            preview = create_preview_frame(self.media)

        self.assertEqual(preview.image_bytes, b"jpeg-data")
        self.assertEqual(preview.mime_type, "image/jpeg")
        self.assertEqual(preview.timestamp_seconds, 0.8)
        command = run.call_args.args[0]
        self.assertIn("mjpeg", command)
        self.assertIn("scale='min(640,iw)':-2", command)
        expected_flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self.assertEqual(run.call_args.kwargs["creationflags"], expected_flags)

    def test_empty_ffmpeg_output_is_reported(self) -> None:
        completed = subprocess.CompletedProcess([], 1, b"", b"decode failed")
        with (
            patch("ugocraft.core.preview.resolve_executable", return_value="ffmpeg"),
            patch("ugocraft.core.preview.subprocess.run", return_value=completed),
            self.assertRaises(ConversionError) as raised,
        ):
            create_preview_frame(self.media)

        self.assertIn("プレビュー", raised.exception.message)
        self.assertEqual(raised.exception.details, "decode failed")


if __name__ == "__main__":
    unittest.main()
