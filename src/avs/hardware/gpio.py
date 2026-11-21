"""Single place that touches RPi.GPIO, with an in-memory stand-in off the Pi."""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


class FakeGPIO:
    """Minimal RPi.GPIO stand-in so the app and tests run on a dev machine.

    Inputs read whatever is in ``input_values`` (default LOW); outputs are
    recorded in ``output_values``.
    """

    BCM = "BCM"
    IN = "IN"
    OUT = "OUT"
    LOW = 0
    HIGH = 1

    def __init__(self) -> None:
        self.mode: str | None = None
        self.directions: dict[int, str] = {}
        self.output_values: dict[int, int] = {}
        self.input_values: dict[int, int] = {}

    def setmode(self, mode: str) -> None:
        self.mode = mode

    def setwarnings(self, flag: bool) -> None:
        pass

    def setup(self, pin: int, direction: str) -> None:
        self.directions[pin] = direction

    def output(self, pin: int, value: int) -> None:
        self.output_values[pin] = value

    def input(self, pin: int) -> int:
        return self.input_values.get(pin, self.LOW)

    def cleanup(self) -> None:
        self.directions.clear()


def load_gpio() -> Any:
    """Return RPi.GPIO set to BCM mode, or a FakeGPIO when not on a Pi."""
    try:
        import RPi.GPIO as gpio
    except (ImportError, RuntimeError):
        log.warning("RPi.GPIO unavailable; using FakeGPIO (no sensor or motor I/O)")
        gpio = FakeGPIO()
    gpio.setmode(gpio.BCM)
    return gpio
