from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import ConversionRequest, MediaInfo
from ugocraft.core.planner import create_plan


class PlannerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.input = self.root / "input.mp4"
        self.input.touch()
        self.media = MediaInfo(
            input_path=self.input.resolve(),
            duration_seconds=10.0,
            width=720,
            height=1280,
            source_fps=24.0,
            frame_count=240,
            video_codec="h264",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_small_default_matches_sample_plan(self) -> None:
        plan = create_plan(ConversionRequest(self.input), self.media)
        self.assertEqual((plan.width, plan.height), (360, 640))
        self.assertEqual(plan.frame_count, 60)
        self.assertEqual(plan.effective_fps, 6.0)
        self.assertEqual(plan.colors, 64)

    def test_long_video_is_capped_and_warned(self) -> None:
        media = MediaInfo(
            input_path=self.media.input_path,
            duration_seconds=30.0,
            width=720,
            height=1280,
            source_fps=24.0,
            frame_count=720,
            video_codec="h264",
        )
        plan = create_plan(ConversionRequest(self.input), media)
        self.assertEqual(plan.frame_count, 60)
        self.assertEqual(plan.effective_fps, 2.0)
        self.assertEqual(len(plan.warnings), 2)

    def test_explicit_values_override_preset(self) -> None:
        plan = create_plan(
            ConversionRequest(
                self.input,
                start_seconds=2.0,
                duration_seconds=3.0,
                fps=8.0,
                width=480,
                colors=128,
                max_frames=100,
            ),
            self.media,
        )
        self.assertEqual(plan.frame_count, 24)
        self.assertEqual((plan.width, plan.height), (480, 854))

    def test_explicit_scale_uses_exact_percentage(self) -> None:
        plan = create_plan(
            ConversionRequest(self.input, scale_percent=75),
            self.media,
        )
        self.assertEqual((plan.width, plan.height), (540, 960))
        self.assertAlmostEqual(plan.scale_percent, 75.0)

    def test_width_takes_priority_over_scale(self) -> None:
        plan = create_plan(
            ConversionRequest(self.input, scale_percent=25, width=600),
            self.media,
        )
        self.assertEqual((plan.width, plan.height), (600, 1066))

    def test_landscape_presets_use_relative_size_and_long_edge_caps(self) -> None:
        landscape = MediaInfo(
            input_path=self.media.input_path,
            duration_seconds=10.0,
            width=1920,
            height=1080,
            source_fps=30.0,
            frame_count=300,
            video_codec="h264",
        )
        small = create_plan(ConversionRequest(self.input, preset="small"), landscape)
        balanced = create_plan(ConversionRequest(self.input, preset="balanced"), landscape)
        quality = create_plan(ConversionRequest(self.input, preset="quality"), landscape)
        self.assertEqual((small.width, small.height), (960, 540))
        self.assertEqual((balanced.width, balanced.height), (1280, 720))
        self.assertEqual((quality.width, quality.height), (1920, 1080))
        self.assertTrue(any("1280" in warning for warning in balanced.warnings))

    def test_quality_caps_4k_at_full_hd(self) -> None:
        media_4k = MediaInfo(
            input_path=self.media.input_path,
            duration_seconds=10.0,
            width=3840,
            height=2160,
            source_fps=30.0,
            frame_count=300,
            video_codec="h264",
        )
        plan = create_plan(ConversionRequest(self.input, preset="quality"), media_4k)
        self.assertEqual((plan.width, plan.height), (1920, 1080))

    def test_presets_do_not_upscale_small_sources(self) -> None:
        small_source = MediaInfo(
            input_path=self.media.input_path,
            duration_seconds=10.0,
            width=320,
            height=180,
            source_fps=24.0,
            frame_count=240,
            video_codec="h264",
        )
        plan = create_plan(ConversionRequest(self.input, preset="quality"), small_source)
        self.assertEqual((plan.width, plan.height), (320, 180))

    def test_range_past_end_is_rejected(self) -> None:
        with self.assertRaises(ConversionError) as raised:
            create_plan(
                ConversionRequest(self.input, start_seconds=9.0, duration_seconds=2.0),
                self.media,
            )
        self.assertEqual(raised.exception.code, ConversionErrorCode.INVALID_RANGE)

    def test_existing_output_requires_overwrite(self) -> None:
        output = self.root / "existing.gif"
        output.touch()
        with self.assertRaises(ConversionError) as raised:
            create_plan(ConversionRequest(self.input, output_path=output), self.media)
        self.assertEqual(raised.exception.code, ConversionErrorCode.OUTPUT_EXISTS)

    def test_output_extension_must_be_gif(self) -> None:
        with self.assertRaises(ConversionError) as raised:
            create_plan(
                ConversionRequest(self.input, output_path=self.root / "output.png"),
                self.media,
            )
        self.assertEqual(raised.exception.code, ConversionErrorCode.INVALID_OPTION)


if __name__ == "__main__":
    unittest.main()

