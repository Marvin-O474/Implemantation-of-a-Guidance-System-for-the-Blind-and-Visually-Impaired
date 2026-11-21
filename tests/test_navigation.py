import numpy as np
import pytest

from avs.navigation.centroid import FreeSpaceTarget, find_free_space_target
from avs.navigation.guidance import decide
from avs.navigation.mask import build_obstacle_mask

# --- mask -------------------------------------------------------------------


def test_mask_empty_when_no_detections():
    mask = build_obstacle_mask(None, (48, 64, 3))
    assert mask.shape == (48, 64)
    assert mask.sum() == 0


def test_mask_combines_instances_and_resizes_to_frame():
    masks = np.zeros((2, 10, 10), dtype=bool)
    masks[0, :, :5] = True
    masks[1, :5, :] = True
    mask = build_obstacle_mask(masks, (20, 20, 3))
    assert mask.shape == (20, 20)
    assert set(np.unique(mask)) == {0, 1}
    assert mask[0, 0] == 1 and mask[0, 19] == 1 and mask[19, 0] == 1
    assert mask[19, 19] == 0


# --- free-space target --------------------------------------------------------


def test_target_none_when_everything_is_obstacle():
    assert find_free_space_target(np.ones((20, 20), dtype=np.uint8)) is None


def test_target_is_centre_of_fully_free_frame():
    target = find_free_space_target(np.zeros((21, 41), dtype=np.uint8))
    assert target == FreeSpaceTarget(x=20, y=10, region_count=1)


def test_target_picks_largest_region():
    mask = np.ones((20, 40), dtype=np.uint8)
    mask[:, 0:5] = 0    # small region on the left
    mask[:, 20:40] = 0  # large region on the right
    target = find_free_space_target(mask)
    assert target is not None
    assert target.region_count == 2
    assert 20 <= target.x < 40


def test_target_stays_inside_concave_region():
    # U-shaped free region: its centroid falls on the obstacle in the middle.
    mask = np.zeros((30, 30), dtype=np.uint8)
    mask[0:20, 8:22] = 1
    target = find_free_space_target(mask)
    assert target is not None
    assert mask[target.y, target.x] == 0


# --- guidance -----------------------------------------------------------------

WIDTH = 1000  # tolerance 0.08 -> 80 px either side of x=500


@pytest.mark.parametrize(
    ("target_x", "distance", "aligned", "close", "vibrate"),
    [
        (500, 50, True, True, False),     # facing free space, obstacle close
        (700, 50, False, True, True),     # off-centre and obstacle close
        (700, 150, False, False, False),  # off-centre but nothing close
        (580, 100, True, True, False),    # exactly at tolerance and threshold
        (700, None, False, False, False), # no echo is not an obstacle
        (700, 0.0, False, True, True),    # very close reading
    ],
)
def test_decide(target_x, distance, aligned, close, vibrate):
    target = FreeSpaceTarget(x=target_x, y=10, region_count=1)
    decision = decide(target, WIDTH, distance, threshold_cm=100, alignment_tolerance=0.08)
    assert (decision.aligned, decision.obstacle_close, decision.vibrate) == (aligned, close, vibrate)


def test_decide_without_target_never_vibrates():
    decision = decide(None, WIDTH, 10, threshold_cm=100, alignment_tolerance=0.08)
    assert decision.obstacle_close and not decision.vibrate
