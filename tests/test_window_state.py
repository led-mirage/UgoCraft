from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ugocraft.gui.window_state import (
    ScreenBounds,
    WindowState,
    WindowStateTracker,
    fit_window_state,
    load_window_state,
    save_window_state,
)


class WindowStateTests(unittest.TestCase):
    def test_state_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "state.json"
            expected = WindowState(120, 80, 1100, 700, True, True)
            self.assertTrue(save_window_state(expected, path))
            self.assertEqual(load_window_state(path), expected)

    def test_corrupt_state_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "state.json"
            path.write_text("not json", encoding="utf-8")
            self.assertIsNone(load_window_state(path))

    def test_default_window_is_centered(self) -> None:
        screen = ScreenBounds(0, 0, 1920, 1080)
        state = fit_window_state(None, [screen])
        self.assertEqual((state.width, state.height), (1180, 720))
        self.assertEqual((state.x, state.y), (370, 180))

    def test_offscreen_window_returns_to_primary_screen(self) -> None:
        screen = ScreenBounds(0, 0, 1920, 1080)
        state = fit_window_state(WindowState(4000, 3000, 1180, 720), [screen])
        self.assertGreaterEqual(state.x, 16)
        self.assertGreaterEqual(state.y, 16)
        self.assertLessEqual(state.x + state.width, 1904)
        self.assertLessEqual(state.y + state.height, 1024)

    def test_window_is_kept_on_negative_coordinate_monitor(self) -> None:
        primary = ScreenBounds(0, 0, 1920, 1080)
        secondary = ScreenBounds(-1920, 0, 1920, 1080)
        state = fit_window_state(
            WindowState(-1700, 100, 1000, 700),
            [primary, secondary],
        )
        self.assertLess(state.x, 0)
        self.assertGreaterEqual(state.x, secondary.x + 16)

    def test_oversized_window_is_shrunk_to_fit(self) -> None:
        screen = ScreenBounds(0, 0, 1366, 768)
        state = fit_window_state(WindowState(0, 0, 3000, 2000), [screen])
        self.assertEqual(state.width, 1334)
        self.assertEqual(state.height, 696)
        self.assertEqual((state.x, state.y), (16, 16))

    def test_tracker_saves_last_normal_geometry_and_maximized_state(self) -> None:
        class EventHook:
            def __init__(self) -> None:
                self.handlers = []

            def __iadd__(self, handler):  # type: ignore[no-untyped-def]
                self.handlers.append(handler)
                return self

        class FakeWindow:
            def __init__(self) -> None:
                self.x = 100
                self.y = 80
                self.width = 1180
                self.height = 720
                self.events = type(
                    "Events",
                    (),
                    {
                        "moved": EventHook(),
                        "resized": EventHook(),
                        "maximized": EventHook(),
                        "restored": EventHook(),
                        "closing": EventHook(),
                    },
                )()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "state.json"
            window = FakeWindow()
            tracker = WindowStateTracker(
                window,
                WindowState(100, 80, 1180, 720),
                path,
            )
            tracker.bind()
            tracker._on_moved(220, 140)
            tracker._on_resized(1040, 680)
            tracker._on_maximized()
            tracker._on_closing()
            self.assertEqual(
                load_window_state(path),
                WindowState(220, 140, 1040, 680, True),
            )

    def test_tracker_saves_header_state_immediately(self) -> None:
        class Events:
            class Hook:
                def __iadd__(self, handler):  # type: ignore[no-untyped-def]
                    return self

            moved = Hook()
            resized = Hook()
            maximized = Hook()
            restored = Hook()
            closing = Hook()

        window = type("Window", (), {"events": Events()})()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "state.json"
            tracker = WindowStateTracker(
                window,
                WindowState(100, 80, 1180, 720),
                path,
            )
            tracker.set_header_collapsed(True)
            saved = load_window_state(path)
            self.assertIsNotNone(saved)
            self.assertTrue(saved.header_collapsed)


if __name__ == "__main__":
    unittest.main()
