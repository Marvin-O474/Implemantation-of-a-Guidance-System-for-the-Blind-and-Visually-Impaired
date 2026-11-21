"""Non-blocking text-to-speech using espeak.

Each utterance runs ``espeak`` in a daemon thread so the frame loop never
waits on audio. A new utterance is dropped if one is already playing or the
last one finished less than ``min_interval_s`` ago.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import threading
import time

log = logging.getLogger(__name__)


class Speaker:
    def __init__(self, volume: int = 200, speed: int = 180, min_interval_s: float = 1.0):
        self._volume = str(volume)
        self._speed = str(speed)
        self._min_interval_s = min_interval_s
        self._lock = threading.Lock()
        self._speaking = False
        self._last_spoken = 0.0
        self._espeak = shutil.which("espeak")
        if self._espeak is None:
            log.warning("espeak not found; speech disabled")

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    def say(self, text: str | None) -> bool:
        """Start speaking ``text`` in the background. Returns False if skipped."""
        if not text or self._espeak is None:
            return False
        if time.monotonic() - self._last_spoken < self._min_interval_s:
            return False
        with self._lock:
            if self._speaking:
                return False
            self._speaking = True
        threading.Thread(target=self._run, args=(text,), daemon=True).start()
        return True

    def _run(self, text: str) -> None:
        try:
            subprocess.run(
                [self._espeak, "-s", self._speed, "-a", self._volume, text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        finally:
            self._last_spoken = time.monotonic()
            with self._lock:
                self._speaking = False
