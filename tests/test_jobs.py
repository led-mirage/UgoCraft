from __future__ import annotations

import time
import unittest
from pathlib import Path

from ugocraft.application.jobs import JobManager
from ugocraft.core.models import (
    ConversionProgress,
    ConversionRequest,
    ConversionResult,
)


class FakeService:
    def convert(self, request, progress_callback, cancellation_token):  # type: ignore[no-untyped-def]
        progress_callback(ConversionProgress("encoding", 1.0, 2.0, 50.0))
        return ConversionResult(
            output_path=Path("output.gif"),
            file_size_bytes=1234,
            width=360,
            height=640,
            frame_count=12,
            duration_seconds=2.0,
            warnings=(),
        )


class JobManagerTests(unittest.TestCase):
    def test_completed_job_is_serializable(self) -> None:
        manager = JobManager(FakeService())  # type: ignore[arg-type]
        try:
            job_id = manager.start(ConversionRequest(Path("input.mp4")))
            deadline = time.monotonic() + 2
            status = manager.get_status(job_id)
            while status is not None and status["state"] not in {"completed", "failed"}:
                if time.monotonic() >= deadline:
                    self.fail("job did not finish")
                time.sleep(0.01)
                status = manager.get_status(job_id)
            self.assertIsNotNone(status)
            self.assertEqual(status["state"], "completed")
            self.assertEqual(status["result"]["file_size_bytes"], 1234)
        finally:
            manager.close()


if __name__ == "__main__":
    unittest.main()
