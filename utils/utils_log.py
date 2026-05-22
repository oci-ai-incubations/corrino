# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Logging utilities.

`DedupeFilter` suppresses repeated identical log records that arrive
within a configurable time window. Useful for background loops that
emit the same "X not found" / "still polling" line on every iteration.

The filter does not look at message format args — it dedupes on the
final rendered message string + logger name + level. That keeps memory
bounded (one entry per distinct line, not per call site) and matches
how a human reading the log perceives duplicates.

Wire-up: configured in `project.settings.LOGGING['filters']` and
referenced by each handler. Enable by setting
`LOGGING_DEDUPE_WINDOW_SECONDS` to a positive value; `0` disables it.
"""

import logging
import threading
import time


class DedupeFilter(logging.Filter):
    def __init__(self, window_seconds: float = 0.0):
        super().__init__()
        self.window = float(window_seconds)
        self._seen: dict[tuple[str, int, str], float] = {}
        self._lock = threading.Lock()

    def filter(self, record: logging.LogRecord) -> bool:
        if self.window <= 0:
            return True
        try:
            message = record.getMessage()
        except Exception:
            return True
        key = (record.name, record.levelno, message)
        now = time.monotonic()
        with self._lock:
            last = self._seen.get(key)
            if last is not None and (now - last) < self.window:
                return False
            self._seen[key] = now
            if len(self._seen) > 1024:
                cutoff = now - self.window
                self._seen = {k: t for k, t in self._seen.items() if t >= cutoff}
        return True
