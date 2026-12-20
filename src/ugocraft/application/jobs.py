from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from ugocraft.application.service import ConversionService
from ugocraft.core.converter import CancellationToken
from ugocraft.core.errors import ConversionError
from ugocraft.core.models import ConversionProgress, ConversionRequest


@dataclass(slots=True)
class JobStatus:
    job_id: str
    state: str = "queued"
    phase: str = "queued"
    percent: float = 0.0
    current_seconds: float = 0.0
    total_seconds: float = 0.0
    result: dict[str, Any] | None = None
    error: dict[str, Any] | None = None
    _token: CancellationToken = field(default_factory=CancellationToken, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "state": self.state,
            "phase": self.phase,
            "percent": self.percent,
            "current_seconds": self.current_seconds,
            "total_seconds": self.total_seconds,
            "result": self.result,
            "error": self.error,
        }


class JobManager:
    """Single-worker job manager suitable for a future PyWebView bridge."""

    def __init__(self, service: ConversionService | None = None) -> None:
        self._service = service or ConversionService()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ugocraft")
        self._jobs: dict[str, JobStatus] = {}
        self._lock = threading.Lock()

    def start(self, request: ConversionRequest) -> str:
        job_id = uuid.uuid4().hex
        status = JobStatus(job_id=job_id)
        with self._lock:
            self._jobs[job_id] = status
        self._executor.submit(self._run, request, status)
        return job_id

    def _run(self, request: ConversionRequest, status: JobStatus) -> None:
        def on_progress(progress: ConversionProgress) -> None:
            with self._lock:
                status.phase = progress.phase
                status.percent = progress.percent
                status.current_seconds = progress.current_seconds
                status.total_seconds = progress.total_seconds

        with self._lock:
            status.state = "running"
            status.phase = "analyzing"
        try:
            result = self._service.convert(request, on_progress, status._token)
        except ConversionError as exc:
            with self._lock:
                status.state = "cancelled" if exc.code.value == "cancelled" else "failed"
                status.error = exc.to_dict()
        except Exception as exc:  # GUI must receive a structured failure.
            with self._lock:
                status.state = "failed"
                status.error = {
                    "code": "unexpected_error",
                    "message": "予期しないエラーが発生しました。",
                    "details": str(exc),
                }
        else:
            with self._lock:
                status.state = "completed"
                status.phase = "completed"
                status.percent = 100.0
                status.result = result.to_dict()

    def get_status(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            status = self._jobs.get(job_id)
            return status.to_dict() if status is not None else None

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            status = self._jobs.get(job_id)
            if status is None or status.state not in {"queued", "running"}:
                return False
            status._token.cancel()
            return True

    def close(self) -> None:
        with self._lock:
            for status in self._jobs.values():
                if status.state in {"queued", "running"}:
                    status._token.cancel()
        self._executor.shutdown(wait=True, cancel_futures=True)

