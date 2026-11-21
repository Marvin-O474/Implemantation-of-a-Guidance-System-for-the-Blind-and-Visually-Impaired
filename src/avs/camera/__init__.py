"""Frame sources. Use :func:`open_source` to pick one from a ``--source`` string."""

from __future__ import annotations

import logging
from pathlib import Path

from avs.camera.base import FrameSource
from avs.camera.file import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS, ImageSource, VideoFileSource
from avs.camera.usb import UsbCameraSource
from avs.config import CameraConfig

__all__ = ["FrameSource", "open_source"]

log = logging.getLogger(__name__)


def open_source(source: str, camera: CameraConfig) -> FrameSource:
    """Open a frame source.

    Accepted forms: ``usb<N>``, ``picamera``, a video file, an image file, or a
    folder of images.
    """
    path = Path(source)
    if path.is_dir():
        images = sorted(p for p in path.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS)
        if not images:
            raise ValueError(f"No images found in folder {source}")
        return ImageSource(images)
    if path.is_file():
        ext = path.suffix.lower()
        if ext in IMAGE_EXTENSIONS:
            return ImageSource([path])
        if ext in VIDEO_EXTENSIONS:
            return VideoFileSource(path)
        raise ValueError(f"Unsupported file extension '{ext}'")
    if source.startswith("usb"):
        return UsbCameraSource(int(source[3:] or 0), camera.width, camera.height)
    if source == "picamera":
        from avs.camera.picamera import PiCameraSource  # needs picamera2, Pi only

        return PiCameraSource(camera.width, camera.height)
    raise ValueError(f"Invalid source '{source}'")
