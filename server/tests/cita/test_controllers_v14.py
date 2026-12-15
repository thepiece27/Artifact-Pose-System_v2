"""active_axes from the profile rig section -> move payload (CODE_PLAN_v1.4 H5).

The default payloads are pinned by test_c0_char_server.py (H5).
"""
from types import SimpleNamespace

import numpy as np
import pytest

from app.experiments.profiles import load_profile
from app.modules.artifact_pose.alignment_loop import build_session
from app.modules.artifact_pose.control import (AXES, ActuatorCommand, ControlState, FixedMappingController,
                                               JacobianController, active_axes_of, make_controller)

TWO_AXES = ("x_mm", "z_mm")
SETTINGS = SimpleNamespace(steps_per_mm=800.0, sign_move_x=-1, sign_move_z=-1, sign_rotate_pan=-1,
                           sign_rotate_tilt=-1)


def two_axis(name):
    return load_profile(name, overrides={"rig": {"servo_enabled": False, "active_axes": list(TWO_AXES)}})


def test_active_axes_of_profiles():
    assert active_axes_of(load_profile("C-A")) is None              # default rig = all four axes
    assert active_axes_of(load_profile("C-A", overrides={"rig": {"active_axes": list(AXES)}})) is None
    assert active_axes_of(two_axis("C-A")) == TWO_AXES
    assert active_axes_of(SimpleNamespace()) is None                # objects without a rig section


def test_payload_keeps_only_active_axes():
    cmd = ActuatorCommand(dq=np.array([1.25, -0.5, 0.3, -0.2]), phase="translation", axes=TWO_AXES)
    assert cmd.to_move_payload(800.0) == {"x_steps": 1000, "x_dir": 1, "z_steps": 400, "z_dir": -1,
                                          "alignment_phase": "translation"}
    full = ActuatorCommand(dq=np.array([1.25, -0.5, 0.3, -0.2]), axes=AXES).to_move_payload(800.0)
    old = ActuatorCommand(dq=np.array([1.25, -0.5, 0.3, -0.2])).to_move_payload(800.0)
    assert full == old and list(full) == list(old)
    legacy = ActuatorCommand(dq=np.zeros(4), legacy_fields={"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": 1,
                                                            "yaw_delta": -1.5, "pitch_delta": 0.25,
                                                            "alignment_phase": "rotation"}, axes=TWO_AXES)
    assert legacy.to_move_payload(800.0) == {"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": 1,
                                             "alignment_phase": "rotation"}


def test_command_json_reports_axes_only_when_set():
    assert "axes" not in ActuatorCommand(dq=np.zeros(4)).to_json()
    assert ActuatorCommand(dq=np.zeros(4), axes=TWO_AXES).to_json()["axes"] == ["x_mm", "z_mm"]


def test_fixed_mapping_on_a_two_axis_rig_sends_no_rotation_field():
    ctl = make_controller(two_axis("C-A"), SETTINGS)
    assert isinstance(ctl, FixedMappingController) and ctl.active_axes == TWO_AXES
    dev = {"delta_x": 0.0125, "delta_z": -0.004, "delta_pan": 1.5, "delta_tilt": -0.25}
    for _ in range(2):                                              # translation then rotation phase
        p = ctl.step(ControlState(iteration=0, deviation=dev)).to_move_payload(800.0)
        assert "yaw_delta" not in p and "pitch_delta" not in p


def test_alignment_session_payload_on_a_two_axis_rig(tmp_path):
    sess = build_session(two_axis("C-A"), SETTINGS, server_root=tmp_path, reuse_jacobian=False)
    est = {"ok": True, "camera_center_in_golden_m": [0.02, 0.0, 0.005], "rotvec_deg": [0.0, 1.5, 0.0],
           "deviation": {"delta_x": -0.0125, "delta_z": 0.004, "delta_pan": 1.5, "delta_tilt": -0.25}}
    d = sess.on_observation(est)
    assert d.payload == {"x_steps": 10000, "x_dir": 1, "z_steps": 3200, "z_dir": -1,
                         "alignment_phase": "translation"}
    assert d.record["command"]["axes"] == ["x_mm", "z_mm"]


def test_jacobian_controller_refuses_a_reduced_rig(tmp_path):
    with pytest.raises(ValueError, match="four axes"):
        make_controller(two_axis("C-C"), SETTINGS, server_root=tmp_path)
    assert JacobianController(load_profile("C-C").control, active_axes=AXES).cfg is not None
