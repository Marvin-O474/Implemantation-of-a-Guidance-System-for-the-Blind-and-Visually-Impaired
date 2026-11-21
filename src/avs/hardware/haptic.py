"""Vibration motor on a single GPIO pin."""

from __future__ import annotations

from typing import Any


class VibrationMotor:
    def __init__(self, gpio: Any, pin: int):
        self._gpio = gpio
        self._pin = pin
        self._on = False
        gpio.setup(pin, gpio.OUT)
        gpio.output(pin, gpio.LOW)

    @property
    def is_on(self) -> bool:
        return self._on

    def set(self, on: bool) -> None:
        """Switch the motor; only writes to the pin when the state changes."""
        if on == self._on:
            return
        self._gpio.output(self._pin, self._gpio.HIGH if on else self._gpio.LOW)
        self._on = on

    def off(self) -> None:
        self.set(False)
