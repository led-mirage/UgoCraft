from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ugocraft.core.probe import probe_video, resolve_executable


class ExecutableResolutionTests(unittest.TestCase):
    def test_bundled_executable_is_preferred(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            executable_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
            executable = Path(temp_dir) / executable_name
            executable.touch()
            with patch.object(sys, "_MEIPASS", temp_dir, create=True):
                self.assertEqual(resolve_executable("ffmpeg", "ffmpeg"), str(executable))


class ProbeProcessTests(unittest.TestCase):
    def test_ffprobe_is_started_without_a_console_window_on_windows(self) -> None:
        payload = {
            "streams": [
                {
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 320,
                    "height": 180,
                    "avg_frame_rate": "30/1",
                    "nb_frames": "30",
                    "duration": "1",
                }
            ],
            "format": {"duration": "1"},
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "input.mp4"
            video.touch()
            completed = subprocess.CompletedProcess([], 0, json.dumps(payload), "")
            with (
                patch("ugocraft.core.probe.resolve_executable", return_value="ffprobe"),
                patch("ugocraft.core.probe.subprocess.run", return_value=completed) as run,
            ):
                probe_video(video)

        expected = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self.assertEqual(run.call_args.kwargs["creationflags"], expected)


@unittest.skipUnless(shutil.which("ffprobe"), "ffprobe is not installed")
class ProbeIntegrationTests(unittest.TestCase):
    def test_sample_metadata(self) -> None:
        sample = Path(__file__).parents[1] / "sampledata" / "flash.mp4"
        if not sample.exists():
            self.skipTest("sample video is not available")
        media = probe_video(sample)
        self.assertEqual((media.width, media.height), (720, 1280))
        self.assertAlmostEqual(media.duration_seconds, 10.0, places=1)
        self.assertAlmostEqual(media.source_fps, 24.0, places=1)


if __name__ == "__main__":
    unittest.main()
