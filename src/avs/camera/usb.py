from __future__ import annotations

import cv2
import numpy as np


class _CaptureSource:
    """Wraps ``cv2.VideoCapture`` (USB cameras and video files)."""

    def __init__(self, cap: cv2.VideoCapture, name: str):
        if not cap.isOpened():
            raise RuntimeError(f"Could not open {name}")
        self._cap = cap

    def read(self) -> np.ndarray | None:
        ok, frame = self._cap.read()
        return frame if ok else None

    def close(self) -> None:
        self._cap.release()


class UsbCameraSource(_CaptureSource):
    def __init__(self, index: int, width: int, height: int):
        cap = cv2.VideoCapture(index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        super().__init__(cap, f"USB camera {index}")
