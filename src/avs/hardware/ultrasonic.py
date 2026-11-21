"""HC-SR04-style ultrasonic distance sensor."""

from __future__ import annotations

import logging
import time
from typing import Any

log = logging.getLogger(__name__)

SPEED_OF_SOUND_HALF_CM_S = 17150  # 34300 cm/s, halved for the round trip
ECHO_TIMEOUT_S = 0.04
MIN_RANGE_CM = 5


class Ultrasonic:
    def __init__(self, gpio: Any, trig_pin: int, echo_pin: int, settle_s: float = 2.0):
        self._gpio = gpio
        self._trig = trig_pin
        self._echo = echo_pin
        gpio.setup(trig_pin, gpio.OUT)
        gpio.setup(echo_pin, gpio.IN)
        gpio.output(trig_pin, gpio.LOW)
        time.sleep(settle_s)

    def _wait_for(self, level: int) -> float | None:
        """Busy-wait until ECHO reads ``level``; return the time, or None on timeout."""
        deadline = time.perf_counter() + ECHO_TIMEOUT_S
        while self._gpio.input(self._echo) != level:
            if time.perf_counter() > deadline:
                return None
        return time.perf_counter()

    def measure_cm(self) -> float | None:
        """Distance to the nearest obstacle in cm.

        Returns 0 for readings under ``MIN_RANGE_CM`` and None when no echo
        arrives (nothing in range or a wiring fault).
        """
        g = self._gpio
        g.output(self._trig, g.HIGH)
        time.sleep(0.00001)  # 10 us trigger pulse
        g.output(self._trig, g.LOW)

        start = self._wait_for(g.HIGH)
        end = self._wait_for(g.LOW) if start is not None else None
        if start is None or end is None:
            log.debug("Ultrasonic echo timeout")
            return None

        distance = round((end - start) * SPEED_OF_SOUND_HALF_CM_S, 2)
        return 0.0 if distance <= MIN_RANGE_CM else distance
