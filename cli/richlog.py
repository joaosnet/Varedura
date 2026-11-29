"""Rich/Local daily log writer used by the Textual UI.

This module exposes a `DailyLogWriter` class that can be used as a file-like
writer with `rich.console.Console(file=writer)`. It writes messages to the UI
via the provided app (calling `call_from_thread`) and also persists them into
daily rotated files under `logs/YYYY-MM-DD.log`.

The file contains plain-text, timestamped messages. If the app is provided,
the messages are also written to Textual `Log`/`RichLog` using the same API.
"""

from __future__ import annotations

import asyncio
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional


class DailyLogWriter:
    """File-like writer that writes log messages to a rotating daily file
    and optionally to a UI callback.

    The `ui_write` callable should accept a single string argument and will
    be scheduled using `app.call_from_thread` by the caller if needed.
    """

    def __init__(
        self,
        logs_dir: Optional[Path | str] = None,
        ui_write: Optional[Callable[[str], None]] = None,
    ):
        self.logs_dir = Path(logs_dir or "logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.ui_write = ui_write
        self._last_date = None
        self._current_fp = None
        self._lock = threading.Lock()
        self._tasks_lock = threading.Lock()
        self._pending_tasks: set[asyncio.Task] = set()

    def _discard_task(self, task: asyncio.Task) -> None:
        with self._tasks_lock:
            self._pending_tasks.discard(task)

    def _open_today_file(self):
        today = datetime.now().date()
        if (
            self._last_date == today
            and self._current_fp is not None
            and not self._current_fp.closed
        ):
            return
        # Close previous
        if self._current_fp is not None:
            try:
                if not self._current_fp.closed:
                    self._current_fp.flush()
                    self._current_fp.close()
            except Exception:
                pass
            finally:
                self._current_fp = None
        self._last_date = today
        filename = self.logs_dir / f"{today.isoformat()}.log"
        # Open in append mode - text
        self._current_fp = open(filename, "a", encoding="utf-8")

    def write(self, text: str) -> int:
        # Normalize the message and split into lines
        if not text:
            return 0
        lines = text.splitlines()
        with self._lock:
            self._open_today_file()
            # Ensure trimmed trailing newlines when writing timestamped lines.
            for line in lines:
                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                out = f"[{ts}] {line}\n"
                try:
                    if self._current_fp is not None and not self._current_fp.closed:
                        self._current_fp.write(out)
                except Exception:
                    # Swallow errors to avoid crashing the writer
                    pass

        # Write to UI outside self._lock to avoid lock-ordering deadlocks
        if self.ui_write:
            for line in lines:
                res = None
                try:
                    res = self.ui_write(line)
                    # Only schedule/run true coroutines (not asyncio.Future)
                    if asyncio.iscoroutine(res):
                        loop = None
                        try:
                            loop = asyncio.get_running_loop()
                        except RuntimeError:
                            loop = None
                        if loop and loop.is_running():
                            task = loop.create_task(res)
                            with self._tasks_lock:
                                self._pending_tasks.add(task)
                            task.add_done_callback(self._discard_task)
                        else:
                            asyncio.run(res)
                except Exception:
                    if asyncio.iscoroutine(res):
                        res.close()
        return len(text)

    def flush(self) -> None:
        with self._lock:
            if self._current_fp is not None and not self._current_fp.closed:
                try:
                    self._current_fp.flush()
                except Exception:
                    pass

    def close(self) -> None:
        with self._lock:
            if self._current_fp is not None:
                try:
                    if not self._current_fp.closed:
                        self._current_fp.flush()
                        self._current_fp.close()
                except Exception:
                    pass
                finally:
                    self._current_fp = None
                    self._last_date = None
            else:
                self._last_date = None

    def __enter__(self) -> DailyLogWriter:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
