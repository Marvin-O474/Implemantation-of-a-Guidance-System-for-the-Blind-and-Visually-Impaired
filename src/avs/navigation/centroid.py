"""Pick a walking target: a point inside the largest connected free-space region."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class FreeSpaceTarget:
    x: int
    y: int
    region_count: int


def find_free_space_target(obstacle_mask: np.ndarray) -> FreeSpaceTarget | None:
    """Return a point in the largest free region, or None if there is no free space.

    The region's centroid is used when it lies inside the region. For concave
    regions where it does not, fall back to the deepest interior point (the
    distance-transform maximum).
    """
    free = (obstacle_mask == 0).astype(np.uint8)
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(free, connectivity=8)
    if num_labels < 2:  # label 0 is the obstacle background
        return None

    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    cx, cy = (int(round(v)) for v in centroids[largest])

    if labels[cy, cx] != largest:
        region = (labels == largest).astype(np.uint8)
        dist = cv2.distanceTransform(region, cv2.DIST_L2, 5)
        _, _, _, (cx, cy) = cv2.minMaxLoc(dist)

    return FreeSpaceTarget(x=cx, y=cy, region_count=num_labels - 1)
