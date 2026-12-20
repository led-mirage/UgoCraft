from __future__ import annotations

import shutil
import sys
import tempfile
import time
import unittest
from importlib import resources
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

from ugocraft.application.service import ConversionService
from ugocraft.core.models import MediaInfo, PreviewFrame
from ugocraft.gui.bridge import GuiBridge
from ugocraft.gui.main import bind_file_drop


class FakeWindow:
    def __init__(self, result: tuple[str, ...] | None) -> None:
        self.result = result
        self.dialog_type = None
        self.scripts: list[str] = []

    def create_file_dialog(self, dialog_type, **kwargs):  # type: ignore[no-untyped-def]
        self.dialog_type = dialog_type
        return self.result

    def run_js(self, script: str) -> None:
        self.scripts.append(script)


class GuiBridgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bridge = GuiBridge(service=ConversionService())

    def tearDown(self) -> None:
        self.bridge._handle_closed()

    def test_app_info_is_json_compatible(self) -> None:
        response = self.bridge.get_app_info()
        self.assertTrue(response["ok"])
        self.assertEqual(response["data"]["presets"][0]["id"], "small")
        self.assertFalse(response["data"]["header_collapsed"])

    def test_header_state_is_forwarded_to_persistence_callback(self) -> None:
        saved: list[bool] = []
        self.bridge._bind_header_state(saved.append)
        response = self.bridge.set_header_collapsed(True)
        self.assertTrue(response["ok"])
        self.assertEqual(saved, [True])
        self.assertTrue(self.bridge.get_app_info()["data"]["header_collapsed"])

    def test_icon_assets_are_packaged(self) -> None:
        package = resources.files("ugocraft.gui")
        self.assertTrue(package.joinpath("assets", "app-icon.ico").is_file())
        self.assertTrue(package.joinpath("assets", "app-icon.png").is_file())
        self.assertTrue(package.joinpath("web", "app-icon.png").is_file())

    def test_wide_layout_assets_are_present(self) -> None:
        web = resources.files("ugocraft.gui").joinpath("web")
        html = web.joinpath("index.html").read_text(encoding="utf-8")
        css = web.joinpath("styles.css").read_text(encoding="utf-8")
        self.assertIn('class="workspace"', html)
        self.assertIn('class="result-column"', html)
        self.assertIn("@media (min-width: 1040px)", css)
        self.assertIn("scrollbar-gutter: stable", css)

    def test_plan_refresh_reuses_probed_media(self) -> None:
        input_path = Path("cached-input.mp4").resolve()
        media = MediaInfo(
            input_path=input_path,
            duration_seconds=5.0,
            width=1920,
            height=1080,
            source_fps=30.0,
            frame_count=150,
            video_codec="h264",
        )
        service = MagicMock(spec=ConversionService)
        service.probe.return_value = media
        service.create_plan.return_value = SimpleNamespace(to_dict=lambda: {"width": 960})
        bridge = GuiBridge(service=service)
        try:
            self.assertTrue(bridge.probe_video(str(input_path))["ok"])
            self.assertTrue(bridge.create_plan({"input_path": str(input_path)})["ok"])
            self.assertTrue(
                bridge.create_plan({"input_path": str(input_path), "fps": 12})["ok"]
            )
            self.assertEqual(service.probe.call_count, 1)
            self.assertEqual(service.create_plan.call_count, 2)
            for call in service.create_plan.call_args_list:
                self.assertIs(call.args[1], media)
        finally:
            bridge._handle_closed()

    def test_preview_is_returned_as_a_data_url(self) -> None:
        input_path = Path("preview-input.mov").resolve()
        media = MediaInfo(
            input_path=input_path,
            duration_seconds=8.0,
            width=1280,
            height=720,
            source_fps=24.0,
            frame_count=192,
            video_codec="h264",
        )
        service = MagicMock(spec=ConversionService)
        service.probe.return_value = media
        service.create_preview.return_value = PreviewFrame(
            image_bytes=b"jpeg-data",
            mime_type="image/jpeg",
            timestamp_seconds=0.8,
        )
        bridge = GuiBridge(service=service)
        try:
            self.assertTrue(bridge.probe_video(str(input_path))["ok"])
            response = bridge.create_preview(str(input_path))
            self.assertTrue(response["ok"], response)
            self.assertTrue(response["data"]["data_url"].startswith("data:image/jpeg;base64,"))
            self.assertEqual(response["data"]["timestamp_seconds"], 0.8)
            service.create_preview.assert_called_once_with(media)
            self.assertEqual(service.probe.call_count, 1)
        finally:
            bridge._handle_closed()

    def test_header_can_be_collapsed(self) -> None:
        web = resources.files("ugocraft.gui").joinpath("web")
        html = web.joinpath("index.html").read_text(encoding="utf-8")
        css = web.joinpath("styles.css").read_text(encoding="utf-8")
        javascript = web.joinpath("app.js").read_text(encoding="utf-8")
        self.assertIn('id="toggle-header"', html)
        self.assertIn(".hero.is-collapsed", css)
        self.assertIn("setHeaderCollapsed", javascript)

    def test_gui_accepts_video_formats_other_than_mp4(self) -> None:
        web = resources.files("ugocraft.gui").joinpath("web")
        html = web.joinpath("index.html").read_text(encoding="utf-8")
        css = web.joinpath("styles.css").read_text(encoding="utf-8")
        javascript = web.joinpath("app.js").read_text(encoding="utf-8")
        self.assertIn("VIDEO TO ANIMATED GIF", html)
        self.assertIn("動画ファイル", html)
        self.assertIn('id="video-preview"', html)
        self.assertIn("create_preview", javascript)
        self.assertIn("max-height: 100%", css)
        self.assertNotIn('endsWith(".mp4")', javascript)

    def test_missing_input_is_structured_error(self) -> None:
        response = self.bridge.create_plan({"input_path": ""})
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "input_not_found")

    def test_sample_plan_can_be_created(self) -> None:
        sample = Path(__file__).parents[1] / "sampledata" / "flash.mp4"
        if not sample.exists():
            self.skipTest("sample video is not available")
        response = self.bridge.create_plan(
            {
                "input_path": str(sample),
                "output_path": str(sample.with_name("bridge-test.gif")),
                "preset": "quality",
                "overwrite": True,
            }
        )
        self.assertTrue(response["ok"], response)
        self.assertEqual(response["data"]["width"], 720)
        self.assertEqual(response["data"]["frame_count"], 120)

    def test_input_dialog_uses_current_pywebview_enum(self) -> None:
        sample = Path(__file__).parents[1] / "sampledata" / "flash.mov"
        window = FakeWindow((str(sample),))
        self.bridge._bind_window(window)
        open_dialog = object()
        fake_webview = SimpleNamespace(FileDialog=SimpleNamespace(OPEN=open_dialog))
        with patch.dict(sys.modules, {"webview": fake_webview}):
            response = self.bridge.select_input_file()
        self.assertTrue(response["ok"], response)
        self.assertIs(window.dialog_type, open_dialog)
        self.assertTrue(response["data"]["suggested_output"].endswith("flash.gif"))

    def test_dropped_file_path_is_forwarded_to_javascript(self) -> None:
        window = FakeWindow(None)
        self.bridge._bind_window(window)
        self.bridge._handle_drop_event(
            {
                "dataTransfer": {
                    "files": [
                        {"pywebviewFullPath": r"C:\Videos\sample.mov"},
                    ]
                }
            }
        )
        self.assertEqual(len(window.scripts), 1)
        self.assertIn("ugocraftHandleDroppedFiles", window.scripts[0])
        self.assertIn("sample.mov", window.scripts[0])

    def test_drop_event_supports_legacy_transfer_name(self) -> None:
        paths = self.bridge._dropped_paths(
            {
                "domTransfer": {
                    "files": [{"pywebviewFullPath": "/videos/sample.mp4"}]
                }
            }
        )
        self.assertEqual(paths, ["/videos/sample.mp4"])

    def test_drop_handlers_are_bound_to_input_zone(self) -> None:
        class EventHook:
            def __init__(self) -> None:
                self.handlers = []

            def __iadd__(self, handler):  # type: ignore[no-untyped-def]
                self.handlers.append(handler)
                return self

        class FakeDOMEventHandler:
            def __init__(self, callback, **options):  # type: ignore[no-untyped-def]
                self.callback = callback
                self.options = options

        hooks = [EventHook(), EventHook(), EventHook()]
        zone = SimpleNamespace(
            events=SimpleNamespace(
                dragenter=hooks[0],
                dragover=hooks[1],
                drop=hooks[2],
            )
        )
        dom = SimpleNamespace(get_element=lambda selector: zone)
        window = SimpleNamespace(dom=dom)
        webview_module = ModuleType("webview")
        webview_module.__path__ = []  # type: ignore[attr-defined]
        dom_module = ModuleType("webview.dom")
        dom_module.DOMEventHandler = FakeDOMEventHandler  # type: ignore[attr-defined]
        with patch.dict(
            sys.modules,
            {"webview": webview_module, "webview.dom": dom_module},
        ):
            bind_file_drop(window, self.bridge)
        self.assertEqual([len(hook.handlers) for hook in hooks], [1, 1, 1])
        self.assertTrue(hooks[2].handlers[0].options["prevent_default"])

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"),
        "ffmpeg and ffprobe are not installed",
    )
    def test_short_conversion_through_bridge(self) -> None:
        sample = Path(__file__).parents[1] / "sampledata" / "flash.mp4"
        if not sample.exists():
            self.skipTest("sample video is not available")
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "bridge-output.gif"
            started = self.bridge.start_conversion(
                {
                    "input_path": str(sample),
                    "output_path": str(output),
                    "preset": "small",
                    "duration_seconds": 0.5,
                    "width": 64,
                    "fps": 1,
                    "colors": 16,
                    "max_frames": 1,
                }
            )
            self.assertTrue(started["ok"], started)
            job_id = started["data"]["job_id"]
            deadline = time.monotonic() + 15
            status = self.bridge.get_job_status(job_id)
            while status["ok"] and status["data"]["state"] in {"queued", "running"}:
                if time.monotonic() >= deadline:
                    self.fail("GUI conversion job did not finish")
                time.sleep(0.05)
                status = self.bridge.get_job_status(job_id)
            self.assertTrue(status["ok"], status)
            self.assertEqual(status["data"]["state"], "completed", status)
            self.assertTrue(output.is_file())


if __name__ == "__main__":
    unittest.main()
