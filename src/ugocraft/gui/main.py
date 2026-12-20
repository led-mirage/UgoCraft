from __future__ import annotations

import argparse
import sys
from importlib import resources

from ugocraft.application.service import ConversionService
from ugocraft.gui.bridge import GuiBridge
from ugocraft.gui.window_state import (
    WindowStateTracker,
    fit_window_state,
    load_window_state,
    screen_bounds,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="UgoCraft GUIを起動します。")
    parser.add_argument("--debug", action="store_true", help="開発者ツールを有効化")
    parser.add_argument("--ffmpeg", default="ffmpeg", help=argparse.SUPPRESS)
    parser.add_argument("--ffprobe", default="ffprobe", help=argparse.SUPPRESS)
    return parser


def bind_file_drop(window, bridge: GuiBridge) -> None:  # type: ignore[no-untyped-def]
    from webview.dom import DOMEventHandler

    drop_zone = window.dom.get_element("#input-drop-zone")
    if drop_zone is None:
        return

    def ignore_drag(event) -> None:  # type: ignore[no-untyped-def]
        del event

    drop_zone.events.dragenter += DOMEventHandler(
        ignore_drag,
        prevent_default=True,
        stop_propagation=True,
    )
    drop_zone.events.dragover += DOMEventHandler(
        ignore_drag,
        prevent_default=True,
        stop_propagation=True,
        debounce=100,
    )
    drop_zone.events.drop += DOMEventHandler(
        bridge._handle_drop_event,
        prevent_default=True,
        stop_propagation=True,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        import webview
    except ImportError:
        print(
            'PyWebViewがインストールされていません。python -m pip install -e ".[gui]" を実行してください。',
            file=sys.stderr,
        )
        return 1

    service = ConversionService(args.ffmpeg, args.ffprobe)
    web_resource = resources.files("ugocraft.gui").joinpath("web")
    icon_name = "app-icon.ico" if sys.platform == "win32" else "app-icon.png"
    icon_resource = resources.files("ugocraft.gui").joinpath("assets", icon_name)
    placement = fit_window_state(
        load_window_state(),
        screen_bounds(webview.screens),
    )
    bridge = GuiBridge(
        service=service,
        header_collapsed=placement.header_collapsed,
    )

    with resources.as_file(web_resource) as web_path, resources.as_file(icon_resource) as icon_path:
        index_path = web_path / "index.html"
        window = webview.create_window(
            "UgoCraft",
            str(index_path),
            js_api=bridge,
            width=placement.width,
            height=placement.height,
            x=placement.x,
            y=placement.y,
            maximized=placement.maximized,
            min_size=(min(760, placement.width), min(620, placement.height)),
            background_color="#0b1118",
            text_select=True,
        )
        bridge._bind_window(window)
        state_tracker = WindowStateTracker(window, placement)
        state_tracker.bind()
        bridge._bind_header_state(state_tracker.set_header_collapsed)
        window.events.closing += bridge._handle_closing
        window.events.closed += bridge._handle_closed
        webview.start(
            bind_file_drop,
            (window, bridge),
            debug=args.debug,
            http_server=True,
            private_mode=True,
            icon=str(icon_path),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

