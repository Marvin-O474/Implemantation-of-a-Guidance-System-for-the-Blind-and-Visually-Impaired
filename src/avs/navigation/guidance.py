"""Decide whether to vibrate. Pure logic, no hardware."""

from __future__ import annotations

from dataclasses import dataclass

from avs.navigation.centroid import FreeSpaceTarget


@dataclass(frozen=True)
class GuidanceDecision:
    aligned: bool
    obstacle_close: bool
    vibrate: bool


def decide(
    target: FreeSpaceTarget | None,
    frame_width: int,
    distance_cm: float | None,
    threshold_cm: float,
    alignment_tolerance: float,
) -> GuidanceDecision:
    """Vibrate when an obstacle is close and the user is not facing the free-space target.

    ``distance_cm`` is None when the ultrasonic sensor got no echo (nothing in
    range), which does not count as an obstacle. With no free-space target,
    the motor stays off.
    """
    obstacle_close = distance_cm is not None and distance_cm <= threshold_cm
    if target is None:
        return GuidanceDecision(aligned=False, obstacle_close=obstacle_close, vibrate=False)

    tolerance_px = int(alignment_tolerance * frame_width)
    aligned = abs(target.x - frame_width // 2) <= tolerance_px
    return GuidanceDecision(
        aligned=aligned,
        obstacle_close=obstacle_close,
        vibrate=obstacle_close and not aligned,
    )
