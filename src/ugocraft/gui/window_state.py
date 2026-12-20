from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class ScreenBounds:
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class WindowState:
    x: int
    y: int
    width: int
    height: int
    maximized: bool = False
    header_collapsed: bool = False

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> WindowState:
        state = cls(
            x=int(payload["x"]),
            y=int(payload["y"]),
            width=int(payload["width"]),
            height=int(payload["height"]),
            maximized=bool(payload.get("maximized", False)),
            header_collapsed=bool(payload.get("header_collapsed", False)),
        )
        if state.width <= 0 or state.height <= 0:
            raise ValueError("window dimensions must be positive")
        return state

    def to_dict(self) -> dict[str, int | bool]:
        return asdict(self)


def default_state_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / "UgoCraft" / "window-state.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "UgoCraft" / "window-state.json"
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "ugocraft" / "window-state.json"


def load_window_state(path: Path | None = None) -> WindowState | None:
    state_path = path or default_state_path()
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return None
        return WindowState.from_dict(payload)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None


def save_window_state(state: WindowState, path: Path | None = None) -> bool:
    state_path = path or default_state_path()
    temporary = state_path.with_name(f".{state_path.name}.{os.getpid()}.tmp")
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(
            json.dumps(state.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary, state_path)
        return True
    except OSError:
        temporary.unlink(missing_ok=True)
        return False


def screen_bounds(screens: Iterable[Any]) -> list[ScreenBounds]:
    return [
        ScreenBounds(
            x=int(screen.x),
            y=int(screen.y),
            width=int(screen.width),
            height=int(screen.height),
        )
        for screen in screens
        if int(screen.width) > 0 and int(screen.height) > 0
    ]


def _intersection_area(state: WindowState, screen: ScreenBounds) -> int:
    width = max(0, min(state.x + state.width, screen.x + screen.width) - max(state.x, screen.x))
    height = max(0, min(state.y + state.height, screen.y + screen.height) - max(state.y, screen.y))
    return width * height


def fit_window_state(
    state: WindowState | None,
    screens: Iterable[ScreenBounds],
    default_size: tuple[int, int] = (1180, 720),
    min_size: tuple[int, int] = (760, 620),
) -> WindowState:
    available_screens = list(screens)
    if not available_screens:
        width, height = default_size if state is None else (state.width, state.height)
        return WindowState(
            x=0 if state is None else state.x,
            y=0 if state is None else state.y,
            width=max(min_size[0], width),
            height=max(min_size[1], height),
            maximized=False if state is None else state.maximized,
            header_collapsed=False if state is None else state.header_collapsed,
        )

    primary = available_screens[0]
    if state is None:
        source = WindowState(0, 0, default_size[0], default_size[1])
        target = primary
    else:
        source = state
        target = max(available_screens, key=lambda screen: _intersection_area(source, screen))
        if _intersection_area(source, target) == 0:
            target = primary

    side_margin = 16
    top_margin = 16
    bottom_margin = 56
    max_width = max(320, target.width - side_margin * 2)
    max_height = max(240, target.height - top_margin - bottom_margin)
    width = min(max(source.width, min_size[0]), max_width)
    height = min(max(source.height, min_size[1]), max_height)

    if state is None:
        x = target.x + (target.width - width) // 2
        y = target.y + (target.height - height) // 2
    else:
        x = source.x
        y = source.y

    min_x = target.x + side_margin
    max_x = target.x + target.width - side_margin - width
    min_y = target.y + top_margin
    max_y = target.y + target.height - bottom_margin - height
    x = min(max(x, min_x), max_x)
    y = min(max(y, min_y), max_y)
    return WindowState(
        x,
        y,
        width,
        height,
        source.maximized,
        source.header_collapsed,
    )


class WindowStateTracker:
    def __init__(
        self,
        window: Any,
        initial_state: WindowState,
        path: Path | None = None,
    ) -> None:
        self._window = window
        self._path = path
        self._state = replace(initial_state, maximized=False)
        self._maximized = initial_state.maximized

    def bind(self) -> None:
        self._window.events.moved += self._on_moved
        self._window.events.resized += self._on_resized
        self._window.events.maximized += self._on_maximized
        self._window.events.restored += self._on_restored
        self._window.events.closing += self._on_closing

    def _on_moved(self, x: int, y: int) -> None:
        if not self._maximized:
            self._state = replace(self._state, x=int(x), y=int(y))

    def _on_resized(self, width: int, height: int) -> None:
        if not self._maximized and width > 0 and height > 0:
            self._state = replace(self._state, width=int(width), height=int(height))

    def _on_maximized(self) -> None:
        self._maximized = True

    def _on_restored(self) -> None:
        self._maximized = False
        self._capture_current_geometry()

    def _capture_current_geometry(self) -> None:
        try:
            self._state = WindowState(
                x=int(self._window.x),
                y=int(self._window.y),
                width=int(self._window.width),
                height=int(self._window.height),
                header_collapsed=self._state.header_collapsed,
            )
        except Exception:
            # Window backends may already be tearing down when closing fires.
            pass

    def _on_closing(self) -> None:
        if not self._maximized:
            self._capture_current_geometry()
        self._save()

    def set_header_collapsed(self, collapsed: bool) -> None:
        self._state = replace(self._state, header_collapsed=bool(collapsed))
        self._save()

    def _save(self) -> None:
        save_window_state(
            replace(self._state, maximized=self._maximized),
            self._path,
        )

