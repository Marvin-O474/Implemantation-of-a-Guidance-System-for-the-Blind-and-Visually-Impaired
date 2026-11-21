from __future__ import annotations

import cv2
import numpy as np


def build_obstacle_mask(masks: np.ndarray | None, frame_shape: tuple[int, ...]) -> np.ndarray:
    """Combine instance masks into one frame-sized mask (1 = obstacle, 0 = free).

    ``masks`` is an (N, h, w) array at model resolution, or None. Nearest-neighbour
    resizing keeps the mask binary and is cheap on the Pi.
    """
    height, width = frame_shape[:2]
    if masks is None or len(masks) == 0:
        return np.zeros((height, width), dtype=np.uint8)
    combined = np.logical_or.reduce(masks, axis=0).astype(np.uint8)
    return cv2.resize(combined, (width, height), interpolation=cv2.INTER_NEAREST)
