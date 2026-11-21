"""Drawing helpers for the monitoring window. All colours are BGR."""

from __future__ import annotations

from collections.abc import Sequence

import cv2
import numpy as np

from avs.navigation.centroid import FreeSpaceTarget

Color = tuple[int, int, int]
RED: Color = (0, 0, 255)
GREEN: Color = (0, 255, 0)
BLUE: Color = (255, 0, 0)
MAGENTA: Color = (255, 0, 255)
CYAN: Color = (255, 255, 0)
YELLOW: Color = (0, 255, 255)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def draw_status(frame: np.ndarray, lines: Sequence[tuple[str, Color]],
                start_y: int = 30, line_height: int = 40) -> None:
    for i, (text, color) in enumerate(lines):
        cv2.putText(frame, text, (10, start_y + i * line_height), FONT, 0.7, color, 2)


def draw_guidance(frame: np.ndarray, target: FreeSpaceTarget | None) -> None:
    """Centre line, a line from centre to the target, and the target point."""
    if target is None:
        return
    height, width = frame.shape[:2]
    cx = width // 2
    cv2.line(frame, (cx, 0), (cx, height), CYAN, 2)
    cv2.line(frame, (cx, height // 2), (target.x, target.y), YELLOW, 3)
    cv2.circle(frame, (target.x, target.y), 8, RED, -1)


def render_mask(obstacle_mask: np.ndarray, target: FreeSpaceTarget | None) -> np.ndarray:
    """BGR image of the obstacle mask (obstacles white) with the target marked."""
    image = cv2.cvtColor((obstacle_mask * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    if target is None:
        cv2.putText(image, "No free space", (10, 30), FONT, 0.6, RED, 2)
        return image
    cv2.circle(image, (target.x, target.y), 5, RED, -1)
    cv2.putText(image, f"Centroid: ({target.x}, {target.y})",
                (target.x + 10, target.y - 10), FONT, 0.5, GREEN, 2)
    cv2.putText(image, f"Regions: {target.region_count}", (10, 30), FONT, 0.6, BLUE, 2)
    return image
