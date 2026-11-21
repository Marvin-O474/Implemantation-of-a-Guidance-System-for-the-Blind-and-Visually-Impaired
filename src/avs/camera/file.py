"""File-based sources, useful for testing the pipeline away from the Pi."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import cv2
import numpy as np

from avs.camera.usb import _CaptureSource

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
VIDEO_EXTENSIONS = {".avi", ".mov", ".mp4", ".mkv", ".wmv"}


class VideoFileSource(_CaptureSource):
    def __init__(self, path: Path):
        super().__init__(cv2.VideoCapture(str(path)), f"video {path}")


class ImageSource:
    """Yields each image once, in order."""

    def __init__(self, paths: Sequence[Path]):
        self._paths = list(paths)
        self._index = 0

    def read(self) -> np.ndarray | None:
        while self._index < len(self._paths):
            path = self._paths[self._index]
            self._index += 1
            frame = cv2.imread(str(path))
            if frame is not None:
                return frame
        return None

    def close(self) -> None:
        pass
