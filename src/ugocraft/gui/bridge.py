from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from ugocraft import __version__
from ugocraft.application.jobs import JobManager
from ugocraft.application.service import ConversionService
from ugocraft.core.errors import ConversionError, ConversionErrorCode
from ugocraft.core.models import ConversionRequest, MediaInfo
from ugocraft.core.presets import PRESETS


def _ok(data: Any = None) -> dict[str, Any]:
    return {"ok": True, "data": data}


def _failure(error: ConversionError) -> dict[str, Any]:
    return {"ok": False, "error": error.to_dict()}


class GuiBridge:
    """Small, JSON-only API exposed to the local PyWebView page."""

    def __init__(
        self,
        service: ConversionService | None = None,
        jobs: JobManager | None = None,
        header_collapsed: bool = False,
    ) -> None:
        self._service = service or ConversionService()
        self._jobs = jobs or JobManager(self._service)
        self._window: Any = None
        self._active_job_id: str | None = None
        self._media: MediaInfo | None = None
        self._header_collapsed = header_collapsed
        self._header_state_callback: Callable[[bool], None] | None = None

    def _bind_window(self, window: Any) -> None:
        self._window = window

    def _bind_header_state(self, callback: Callable[[bool], None]) -> None:
        self._header_state_callback = callback

    @staticmethod
    def _dropped_paths(event: dict[str, Any]) -> list[str]:
        transfer = event.get("dataTransfer") or event.get("domTransfer") or {}
        files = transfer.get("files") or []
        paths: list[str] = []
        for file in files:
            if not isinstance(file, dict):
                continue
            path = file.get("pywebviewFullPath")
            if path:
                paths.append(str(path))
        return paths

    def _handle_drop_event(self, event: dict[str, Any]) -> None:
        paths = self._dropped_paths(event)
        script = f"window.ugocraftHandleDroppedFiles({json.dumps(paths)});"
        self._require_window().run_js(script)

    def _guard(self, action: Callable[[], Any]) -> dict[str, Any]:
        try:
            return _ok(action())
        except ConversionError as exc:
            return _failure(exc)
        except (TypeError, ValueError) as exc:
            return _failure(
                ConversionError(
                    ConversionErrorCode.INVALID_OPTION,
                    "入力内容を確認してください。",
                    str(exc),
                )
            )
        except Exception as exc:
            return _failure(
                ConversionError(
                    ConversionErrorCode.ENCODE_FAILED,
                    "予期しないエラーが発生しました。",
                    str(exc),
                )
            )

    def _require_window(self) -> Any:
        if self._window is None:
            raise ConversionError(
                ConversionErrorCode.INVALID_OPTION,
                "GUIウィンドウを初期化できませんでした。",
            )
        return self._window

    @staticmethod
    def _request_from_payload(payload: dict[str, Any]) -> ConversionRequest:
        if not isinstance(payload, dict):
            raise TypeError("request must be an object")

        input_value = str(payload.get("input_path") or "").strip()
        if not input_value:
            raise ConversionError(
                ConversionErrorCode.INPUT_NOT_FOUND,
                "入力動画を選択してください。",
            )
        output_value = str(payload.get("output_path") or "").strip()

        def optional_number(name: str, converter: Callable[[Any], Any]) -> Any:
            value = payload.get(name)
            if value is None or value == "":
                return None
            return converter(value)

        return ConversionRequest(
            input_path=Path(input_value),
            output_path=Path(output_value) if output_value else None,
            preset=str(payload.get("preset") or "small"),
            start_seconds=float(payload.get("start_seconds") or 0),
            duration_seconds=optional_number("duration_seconds", float),
            fps=optional_number("fps", float),
            scale_percent=optional_number("scale_percent", float),
            width=optional_number("width", int),
            colors=optional_number("colors", int),
            max_frames=optional_number("max_frames", int),
            loop_count=int(payload.get("loop_count") or 0),
            overwrite=bool(payload.get("overwrite", False)),
        )

    def get_app_info(self) -> dict[str, Any]:
        return _ok(
            {
                "version": __version__,
                "presets": [preset.to_dict() for preset in PRESETS.values()],
                "header_collapsed": self._header_collapsed,
            }
        )

    def set_header_collapsed(self, collapsed: bool) -> dict[str, Any]:
        def action() -> dict[str, bool]:
            self._header_collapsed = bool(collapsed)
            if self._header_state_callback is not None:
                self._header_state_callback(self._header_collapsed)
            return {"header_collapsed": self._header_collapsed}

        return self._guard(action)

    def select_input_file(self) -> dict[str, Any]:
        def action() -> dict[str, str] | None:
            import webview

            selected = self._require_window().create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=(
                    "動画ファイル (*.mp4;*.m4v;*.mov;*.mkv;*.webm;*.avi;*.wmv;*.mpeg;*.mpg;*.ts;*.m2ts;*.ogv;*.flv;*.3gp)",
                    "すべてのファイル (*.*)",
                ),
            )
            if not selected:
                return None
            input_path = Path(selected[0]).resolve()
            return {
                "input_path": str(input_path),
                "suggested_output": str(input_path.with_suffix(".gif")),
            }

        return self._guard(action)

    def select_output_file(self, suggested_path: str = "") -> dict[str, Any]:
        def action() -> str | None:
            import webview

            suggestion = Path(suggested_path) if suggested_path else Path("output.gif")
            selected = self._require_window().create_file_dialog(
                webview.FileDialog.SAVE,
                directory=str(suggestion.parent) if str(suggestion.parent) != "." else "",
                save_filename=suggestion.name,
                file_types=("GIF画像 (*.gif)",),
            )
            if not selected:
                return None
            output = Path(selected[0])
            if output.suffix.lower() != ".gif":
                output = output.with_suffix(".gif")
            return str(output.resolve())

        return self._guard(action)

    def probe_video(self, input_path: str) -> dict[str, Any]:
        def action() -> dict[str, Any]:
            request = ConversionRequest(input_path=Path(str(input_path).strip()))
            self._media = self._service.probe(request)
            return self._media.to_dict()

        return self._guard(action)

    def _media_for_request(self, request: ConversionRequest) -> MediaInfo:
        input_path = request.input_path.expanduser().resolve()
        if self._media is None or self._media.input_path != input_path:
            self._media = self._service.probe(request)
        return self._media

    def create_plan(self, payload: dict[str, Any]) -> dict[str, Any]:
        def action() -> dict[str, Any]:
            request = self._request_from_payload(payload)
            return self._service.create_plan(
                request,
                self._media_for_request(request),
            ).to_dict()

        return self._guard(action)

    def create_preview(self, input_path: str) -> dict[str, Any]:
        def action() -> dict[str, str | float]:
            request = ConversionRequest(input_path=Path(str(input_path).strip()))
            preview = self._service.create_preview(self._media_for_request(request))
            encoded = base64.b64encode(preview.image_bytes).decode("ascii")
            return {
                "data_url": f"data:{preview.mime_type};base64,{encoded}",
                "timestamp_seconds": preview.timestamp_seconds,
            }

        return self._guard(action)

    def start_conversion(self, payload: dict[str, Any]) -> dict[str, Any]:
        def action() -> dict[str, Any]:
            if self._active_job_id is not None:
                active = self._jobs.get_status(self._active_job_id)
                if active is not None and active["state"] in {"queued", "running"}:
                    raise ConversionError(
                        ConversionErrorCode.INVALID_OPTION,
                        "別の変換を実行中です。",
                    )

            request = self._request_from_payload(payload)
            plan = self._service.create_plan(request, self._media_for_request(request))
            job_id = self._jobs.start(request)
            self._active_job_id = job_id
            return {"job_id": job_id, "plan": plan.to_dict()}

        return self._guard(action)

    def get_job_status(self, job_id: str) -> dict[str, Any]:
        def action() -> dict[str, Any]:
            status = self._jobs.get_status(str(job_id))
            if status is None:
                raise ConversionError(
                    ConversionErrorCode.INVALID_OPTION,
                    "変換ジョブが見つかりません。",
                )
            return status

        return self._guard(action)

    def cancel_conversion(self, job_id: str) -> dict[str, Any]:
        def action() -> dict[str, bool]:
            cancelled = self._jobs.cancel(str(job_id))
            if not cancelled:
                raise ConversionError(
                    ConversionErrorCode.INVALID_OPTION,
                    "この変換はキャンセルできません。",
                )
            return {"cancelled": True}

        return self._guard(action)

    def open_output(self, job_id: str) -> dict[str, Any]:
        def action() -> dict[str, str]:
            status = self._jobs.get_status(str(job_id))
            if status is None or status["state"] != "completed" or not status["result"]:
                raise ConversionError(
                    ConversionErrorCode.INVALID_OPTION,
                    "完成したGIFが見つかりません。",
                )
            output = Path(status["result"]["output_path"]).resolve()
            if not output.is_file():
                raise ConversionError(
                    ConversionErrorCode.INPUT_NOT_FOUND,
                    "出力ファイルが見つかりません。",
                )
            if sys.platform == "win32":
                getattr(os, "startfile")(str(output))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(output)])
            else:
                subprocess.Popen(["xdg-open", str(output)])
            return {"output_path": str(output)}

        return self._guard(action)

    def _handle_closing(self) -> bool:
        if self._active_job_id is None:
            return True
        status = self._jobs.get_status(self._active_job_id)
        if status is None or status["state"] not in {"queued", "running"}:
            return True
        confirmed = self._require_window().create_confirmation_dialog(
            "変換を中止しますか？",
            "GIFの変換中です。中止してUgoCraftを終了しますか？",
        )
        if not confirmed:
            return False
        self._jobs.cancel(self._active_job_id)
        return True

    def _handle_closed(self) -> None:
        self._jobs.close()

