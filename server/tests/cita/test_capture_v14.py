"""capture_session additions of CODE_PLAN_v1.4 (H2 travel ranges; K1/K15 later). Dry-run / fakes only."""
import pytest

from test_c0_char_pi import make_hw  # also puts embed/ on sys.path

import capture_session  # noqa: E402
from adapters.motion_profile import MotionProfile  # noqa: E402


def make(x_range=None, z_range=None):
    hw, log, _ = make_hw()
    rig = capture_session.Rig(hw, MotionProfile(), steps_per_mm=10.0, max_travel_mm=50.0,
                              max_servo_offset_deg=15.0, dry_run=True, x_range_mm=x_range, z_range_mm=z_range)
    log.clear()
    return rig, log


def test_default_range_is_symmetric_max_travel():
    rig, _ = make()
    assert rig.x_range_mm == (-50.0, 50.0) and rig.z_range_mm == (-50.0, 50.0)


def test_asymmetric_ranges_relative_to_the_start_mark():
    rig, log = make(x_range=(-6.0, 13.0), z_range=(-2.0, 2.0))
    rig.goto(x_mm=13.0, z_mm=-2.0)
    rig.goto(x_mm=-6.0, z_mm=2.0)
    rig.goto()
    log.clear()
    for bad in ({"x_mm": -6.5}, {"x_mm": 13.1}, {"z_mm": 2.5}, {"z_mm": -3.0}, {"x_mm": 20.0, "z_mm": 0.0}):
        with pytest.raises(ValueError, match="outside the safety range"):
            rig.goto(**bad)
    assert log == []                                # refused before any motion


@pytest.mark.parametrize("bad", [(1.0, 5.0), (-5.0, -1.0), (3.0, -3.0)])
def test_range_must_contain_the_start_mark(bad):
    with pytest.raises(ValueError):
        make(x_range=bad)
