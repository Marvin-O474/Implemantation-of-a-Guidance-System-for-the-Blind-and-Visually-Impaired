"""Raspberry Pi camera via Picamera2 (Pi only)."""

from __future__ import annotations

import cv2
import numpy as np
from picamera2 import Picamera2


class PiCameraSource:
    def __init__(self, width: int, height: int):
        self._cam = Picamera2()
        self._cam.configure(
            self._cam.create_video_configuration(
                main={"format": "XRGB8888", "size": (width, height)}
            )
        )
        self._cam.start()

    def read(self) -> np.ndarray | None:
        # XRGB8888 arrives as 4-channel BGRA; the rest of the pipeline expects BGR.
        frame = self._cam.capture_array()
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

    def close(self) -> None:
        self._cam.stop()
