"""Profile sections added in v1.4 (CODE_PLAN_v1.4 H4): rig, orientation_lock.

The profile_hash of every profile shipped before v1.4 is pinned by test_c0_char_server.py.
"""
import json

import pytest

from app.experiments import profiles as P


def test_shipped_profiles_have_the_default_sections():
    for path in sorted(P.PROFILE_DIR.glob("*.yaml")):
        prof = P.load_profile(path.stem)
        d = json.loads(json.dumps(prof.to_dict()))            # to_dict still reports them (logs)
        if prof.control.controller == "two_axis":             # K7a profile C-2A: servo disabled, X/Z only
            assert prof.rig.servo_enabled is False and prof.rig.active_axes == ("x_mm", "z_mm"), path.stem
            assert "rig" in prof.hash_dict()
        else:
            assert prof.rig == P.RigSection(), path.stem
            assert prof.rig.servo_enabled is True and prof.rig.active_axes == ("x_mm", "z_mm", "yaw_deg", "pitch_deg")
            assert "rig" not in prof.hash_dict()
            assert d["rig"] == {"servo_enabled": True, "active_axes": ["x_mm", "z_mm", "yaw_deg", "pitch_deg"],
                                "gt_odometry": None, "z_axis": "depth"}          # K7a fields, default values
        if prof.pose.method in P.LOCKED_METHODS:              # K2 profiles M4-T, M4-T-hard, M5-T
            assert prof.orientation_lock.mode in ("hard", "soft") and "orientation_lock" in prof.hash_dict()
        else:
            assert prof.orientation_lock == P.OrientationLockSection(), path.stem
            assert "orientation_lock" not in prof.hash_dict() and d["orientation_lock"]["mode"] == "none"


def test_explicit_default_sections_keep_the_hash(tmp_path):
    (tmp_path / "same.yaml").write_text(
        "extends: C-C\nrig: {servo_enabled: true, active_axes: [x_mm, z_mm, yaw_deg, pitch_deg]}\n"
        "orientation_lock: {mode: none}\n", encoding="utf-8")
    assert P.load_profile(tmp_path / "same.yaml").profile_hash == \
        P.load_profile("C-C", overrides={"name": "same"}).profile_hash


def test_two_axis_rig_section_changes_the_hash(tmp_path):
    (tmp_path / "two.yaml").write_text(
        "extends: C-C\nrig: {servo_enabled: false, active_axes: [x_mm, z_mm]}\n", encoding="utf-8")
    two = P.load_profile(tmp_path / "two.yaml")
    assert two.rig.servo_enabled is False and two.rig.active_axes == ("x_mm", "z_mm")
    assert two.hash_dict()["rig"] == {"servo_enabled": False, "active_axes": ["x_mm", "z_mm"], "gt_odometry": None,
                                      "z_axis": "depth"}
    assert two.profile_hash != P.load_profile("C-C", overrides={"name": "two"}).profile_hash


@pytest.mark.parametrize("rig,needle", [
    ({"active_axes": []}, "active_axes"),
    ({"active_axes": ["x_mm", "x_mm"]}, "active_axes"),
    ({"active_axes": ["x_mm", "roll_deg"]}, "active_axes"),
    ({"servo_enabled": False}, "servo_enabled is false"),
    ({"servo_enabled": False, "active_axes": ["x_mm", "pitch_deg"]}, "servo_enabled is false"),
    ({"servo": False}, "Unknown key"),
])
def test_rig_section_validation(rig, needle):
    with pytest.raises(P.ProfileError, match=needle):
        P.load_profile("pbl_legacy", overrides={"rig": rig})


def test_orientation_lock_default_and_unknown_key():
    assert P.load_profile("M4").orientation_lock.mode == "none"
    with pytest.raises(P.ProfileError, match="Unknown key"):
        P.load_profile("M4", overrides={"orientation_lock": {"sigma": 1.0}})


def test_pose_method_choices_constant():
    assert P.POSE_METHOD_CHOICES == ("legacy", "M1", "M2", "M3", "M4", "M5", "M4-T", "M5-T")
    with pytest.raises(P.ProfileError, match="pose.method"):
        P.load_profile("M4", overrides={"pose": {"method": "M9"}})
