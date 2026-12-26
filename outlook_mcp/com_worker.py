"""Run Outlook COM calls on one single-threaded apartment thread."""

from __future__ import annotations

import queue
import threading
from concurrent.futures import Future
from typing import Callable, TypeVar

T = TypeVar("T")


class ComWorker:
    def __init__(self, timeout_seconds: int = 90) -> None:
        self._timeout = timeout_seconds
        self._jobs: queue.Queue[tuple[Callable[[], object], Future] | None] = queue.Queue()
        self._thread = threading.Thread(target=self._run, name="outlook-com", daemon=True)
        self._started = threading.Event()
        self._start_error: BaseException | None = None
        self._thread.start()
        if not self._started.wait(timeout=15):
            raise RuntimeError("Outlook COM thread did not start.")
        if self._start_error is not None:
            raise RuntimeError(f"Outlook COM thread failed to start: {self._start_error}")

    def _run(self) -> None:
        try:
            import pythoncom

            pythoncom.CoInitialize()
        except BaseException as exc:  # pragma: no cover - depends on pywin32
            self._start_error = exc
            self._started.set()
            return
        self._started.set()
        try:
            while True:
                job = self._jobs.get()
                if job is None:
                    break
                fn, future = job
                if future.cancelled():
                    continue
                try:
                    future.set_result(fn())
                except BaseException as exc:
                    future.set_exception(exc)
        finally:
            pythoncom.CoUninitialize()

    def call(self, fn: Callable[[], T]) -> T:
        future: Future = Future()
        self._jobs.put((fn, future))
        return future.result(timeout=self._timeout)

    def close(self) -> None:
        self._jobs.put(None)
        self._thread.join(timeout=5)
