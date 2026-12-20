from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from ugocraft.cli.main import _program_name, _time_value, build_parser


class CliParserTests(unittest.TestCase):
    def test_time_accepts_seconds_and_clock_formats(self) -> None:
        self.assertEqual(_time_value("1.5"), 1.5)
        self.assertEqual(_time_value("01:30"), 90.0)
        self.assertEqual(_time_value("01:02:03.5"), 3723.5)

    def test_time_rejects_invalid_or_negative_values(self) -> None:
        for value in ("-1", "abc", "1:2:3:4"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                _time_value(value)

    def test_parser_maps_release_options(self) -> None:
        args = build_parser().parse_args(
            [
                "input.mp4",
                "--output",
                "output.gif",
                "--preset",
                "quality",
                "--start",
                "00:01.5",
                "--duration",
                "5",
                "--scale",
                "75",
                "--force",
            ]
        )

        self.assertEqual(args.input, Path("input.mp4"))
        self.assertEqual(args.output, Path("output.gif"))
        self.assertEqual(args.preset, "quality")
        self.assertEqual(args.start, 1.5)
        self.assertEqual(args.duration, 5.0)
        self.assertEqual(args.scale, 75.0)
        self.assertTrue(args.force)

    def test_source_command_name_is_ugocraft(self) -> None:
        self.assertEqual(_program_name(), "ugocraft")

    def test_frozen_command_name_uses_executable_name(self) -> None:
        with patch.object(sys, "frozen", True, create=True), patch.object(
            sys, "executable", r"C:\Apps\UgoCraftCLI.exe"
        ):
            self.assertEqual(_program_name(), "UgoCraftCLI")


if __name__ == "__main__":
    unittest.main()
