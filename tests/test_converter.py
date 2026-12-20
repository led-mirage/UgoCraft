from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import call, patch

from ugocraft.core.converter import _replace_output
from ugocraft.core.errors import ConversionError, ConversionErrorCode


class OutputReplacementTests(unittest.TestCase):
    @patch("ugocraft.core.converter.time.sleep")
    @patch(
        "ugocraft.core.converter.os.replace",
        side_effect=[PermissionError("temporarily locked"), None],
    )
    def test_transient_file_lock_is_retried(self, replace_mock, sleep_mock) -> None:
        source = Path("temporary.gif")
        destination = Path("output.gif")

        _replace_output(source, destination)

        self.assertEqual(
            replace_mock.call_args_list,
            [call(source, destination), call(source, destination)],
        )
        sleep_mock.assert_called_once_with(0.05)

    @patch("ugocraft.core.converter.time.sleep")
    @patch(
        "ugocraft.core.converter.os.replace",
        side_effect=PermissionError("file remains locked"),
    )
    def test_persistent_file_lock_becomes_conversion_error(
        self, replace_mock, sleep_mock
    ) -> None:
        with self.assertRaises(ConversionError) as raised:
            _replace_output(Path("temporary.gif"), Path("output.gif"))

        self.assertEqual(raised.exception.code, ConversionErrorCode.ENCODE_FAILED)
        self.assertEqual(replace_mock.call_count, 7)
        self.assertEqual(sleep_mock.call_count, 6)


if __name__ == "__main__":
    unittest.main()
