"""C0 characterization tests, server side: hot spots H4 and H5 of CODE_PLAN_v1.4 §3.

Written at stage C0 on the UNMODIFIED code (branch ``cita/v1.4-dev`` from
``cita/research-v2`` 56456c9). NOT edited after gate G0.

* H4 ``profiles.py``: ``profile_hash`` of every profile shipped at C0 (trial
  logs and J files carry it; adding the ``rig`` / ``orientation_lock``
  sections must not change it for these profiles).
* H5 ``control.py``: keys, values and types of ``ActuatorCommand.to_move_payload``
  (the MQTT ``move`` fields the Pi receives), directly and through the C-A ... C-D
  controllers / alignment sessions.

H6 (solver / covariance) is in ``test_c0_char_solver.py``.
"""
import json

import numpy as np
import pytest

from app.experiments.profiles import active_profile, legacy_profile, load_profile
from app.modules.artifact_pose.alignment_loop import build_session
from app.modules.artifact_pose.control import (ActuatorCommand, ControlState, FixedMappingController,
                                               JacobianController)

# ===========================================================================
# H4 - profile_hash
# ===========================================================================

# Recorded at C0 (= values written by the v1.2 tools into trial logs).
PROFILE_HASH_C0 = {
    "C-A": "a08d57060543a46b303edbca470d07b69a106c54af59caca98c63ee488e1744e",
    "C-B": "7eed68c336546777c679a572c40f5c0b9ee90a4a52db151b8947426bc7ee86b6",
    "C-C": "e7e5a08fa07d8680ec818ac36079a062732083ef4cd79ebaa2f6b6b96fb6e05f",
    "C-D": "5010aca73f64db7f9cff38964dd999d033ddc44420384a20d560d7ff184cc251",
    "M1": "16bbfe230d74b6e8fdc71a278c35e2a8b79d2133f23b47c1092675cc1bff251f",
    "M2-full": "2e6f3527b3703affb62946b48ac4b60c1f3165d622fbdb5356007150ce6c516f",
    "M2": "9c45a3379778652465e498fd33895d913d6279d01936b49cff8e6ba757d5b923",
    "M3": "c51559fa1ec93d6fa3a75191085a8ab2cced10babca6b04a01477cb2cd5b2ef5",
    "M4-jitter": "8a749a87cdde1d02e6d0fbe55b625fb6960ddea3e12d9eeaa5fc7132eb41da61",
    "M4": "fe4f25517008fbeb48d550bb35384d628345946ccd6ef1597ac07975c777fa05",
    "M5": "416145fb655fafee9d1eebba3d14fa0a9fcfd3d143b360499888f5a2b5ac5af4",
    "P0": "74bf75a3f0bd3cff8b32a0ea874e8fc8f2b602ac0649db6204c639cfff7a671f",
    "P1": "15fcf6fc7d4ec42985dea7f238221a110355668595c3ef903978cfadadec7f2d",
    "P2": "a4b22854a6f215f55026ce8120c8f497cd9774aefc89e72166e70cdd4ff85d9b",
    "P3": "57c6898586e9c69bcf0f3a9bfba271334c057ce14ac03c5bba094365c1f7fa84",
    "P4": "36fb9f25281e7f8ba34adac819d51283146ecfc4d93f55e6deeb4c2ac8bda8d8",
    "pbl_legacy": "dc13f8c15fc342e38199c149c50403fe7e94a950f83f8d13008b8154f332f2d5",
    "proposed": "4c4260f87e36622ec691c47ef707547b867c05db425af77ab51db0f7d0f6606d",
}
LEGACY_BUILTIN_HASH_C0 = "a51d61ea5de2f85c6b310f254034eb834daa272f678ee917a769631333681fb8"


@pytest.mark.parametrize("name", sorted(PROFILE_HASH_C0))
def test_h4_profile_hash_unchanged(name):
    assert load_profile(name).profile_hash == PROFILE_HASH_C0[name]


def test_h4_builtin_and_default_profile_hash_unchanged():
    assert legacy_profile().profile_hash == LEGACY_BUILTIN_HASH_C0
    assert active_profile(env={}).profile_hash == PROFILE_HASH_C0["pbl_legacy"]


# ===========================================================================
# H5 - ActuatorCommand.to_move_payload
# ===========================================================================

MOVE_KEYS = ("x_steps", "x_dir", "z_steps", "z_dir", "yaw_delta", "pitch_delta")


def assert_payload(actual, expected):
    """Same keys, same values, same types (ints for steps/dirs, floats for angles)."""
    assert actual == expected
    assert set(actual) == set(expected)
    for key, value in expected.items():
        assert type(actual[key]) is type(value), (key, actual[key])
    assert json.loads(json.dumps(actual)) == actual


@pytest.mark.parametrize("dq,phase,spm,expected", [
    ([1.25, -0.5, 0.3, -0.2], None, 800.0,
     {"x_steps": 1000, "x_dir": 1, "z_steps": 400, "z_dir": -1, "yaw_delta": 0.3, "pitch_delta": -0.2}),
    ([0.0, 0.0, 0.0, 0.0], None, 800.0,
     {"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": 1, "yaw_delta": 0.0, "pitch_delta": 0.0}),
    # Python round(): half to even (2.5 -> 2, -1.5 -> -2); |raw| < 0.5 -> 0 steps, the sign keeps the direction.
    ([1.25, -0.75, 1.0, 2.0], None, 2.0,
     {"x_steps": 2, "x_dir": 1, "z_steps": 2, "z_dir": -1, "yaw_delta": 1.0, "pitch_delta": 2.0}),
    ([0.2, -0.2, -1.5, 0.25], None, 2.0,
     {"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": -1, "yaw_delta": -1.5, "pitch_delta": 0.25}),
    ([10.0, 20.0, -1.5, 0.25], "translation", 640.0,
     {"x_steps": 6400, "x_dir": 1, "z_steps": 12800, "z_dir": 1, "yaw_delta": -1.5, "pitch_delta": 0.25,
      "alignment_phase": "translation"}),
    ([0.0, 0.0, -1.5, 0.25], "rotation", 800.0,
     {"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": 1, "yaw_delta": -1.5, "pitch_delta": 0.25,
      "alignment_phase": "rotation"}),
])
def test_h5_payload_keys_values_types(dq, phase, spm, expected):
    cmd = ActuatorCommand(dq=np.array(dq, dtype=float), phase=phase)
    assert_payload(cmd.to_move_payload(spm), expected)


def test_h5_payload_from_integer_dq_still_has_float_angles():
    p = ActuatorCommand(dq=np.array([1, -2, 3, -4])).to_move_payload(800.0)
    assert_payload(p, {"x_steps": 800, "x_dir": 1, "z_steps": 1600, "z_dir": -1, "yaw_delta": 3.0,
                       "pitch_delta": -4.0})


def test_h5_legacy_fields_are_sent_verbatim_as_a_copy():
    fields = {"x_steps": 5, "x_dir": -1, "z_steps": 0, "z_dir": 1, "yaw_delta": 0.0, "pitch_delta": 0.0,
              "alignment_phase": "translation"}
    cmd = ActuatorCommand(dq=np.array([9.0, 9.0, 9.0, 9.0]), kind="legacy", phase="translation",
                          legacy_fields=fields)
    p = cmd.to_move_payload(800.0)                  # dq is ignored when legacy fields exist
    assert p == fields and p is not fields
    p["x_steps"] = 99
    assert fields["x_steps"] == 5


def test_h5_command_json_record():
    cmd = ActuatorCommand(dq=np.array([1.0, 2.0, 0.5, -0.5]), kind="probe", meta={"probe_step": 0})
    assert cmd.to_json() == {"dq": [1.0, 2.0, 0.5, -0.5], "kind": "probe", "phase": None,
                             "meta": {"probe_step": 0}, "legacy_fields": None}


def test_h5_fixed_mapping_payload_sequence():
    ctl = FixedMappingController(steps_per_mm=800.0, sign_x=-1, sign_z=-1, sign_pan=-1, sign_tilt=-1)
    dev = {"delta_x": 0.0125, "delta_z": -0.004, "delta_pan": 1.5, "delta_tilt": -0.25}
    translation = {"x_steps": 10000, "x_dir": -1, "z_steps": 3200, "z_dir": 1, "yaw_delta": 0.0,
                   "pitch_delta": 0.0, "alignment_phase": "translation"}
    rotation = {"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": 1, "yaw_delta": -1.5, "pitch_delta": 0.25,
                "alignment_phase": "rotation"}
    c1 = ctl.step(ControlState(iteration=0, deviation=dev))
    assert_payload(c1.to_move_payload(800.0), translation)
    assert (c1.kind, c1.phase) == ("legacy", "translation")
    np.testing.assert_array_equal(c1.dq, [-12.5, 4.0, 0.0, 0.0])
    c2 = ctl.step(ControlState(iteration=1, deviation=dev))
    assert_payload(c2.to_move_payload(800.0), rotation)
    # Smart skip: translation already within tolerance -> rotation is sent instead.
    c3 = ctl.step(ControlState(iteration=2, deviation=dev, within_trans=True))
    assert_payload(c3.to_move_payload(800.0), rotation)
    assert c3.meta["smart_skip"] == "translation_within_tolerance" and ctl.phase == 0


@pytest.mark.parametrize("scheme,dqs", [
    ("chained_forward", [[5, 0, 0, 0], [0, 5, 0, 0], [0, 0, 2, 0], [0, 0, 0, 2]]),
    ("central", [[5, 0, 0, 0], [-10, 0, 0, 0], [5, 5, 0, 0], [0, -10, 0, 0], [0, 5, 2, 0], [0, 0, -4, 0],
                 [0, 0, 2, 2], [0, 0, 0, -4]]),
])
def test_h5_jacobian_probe_payloads(scheme, dqs):
    prof = load_profile("C-C", overrides={"control": {"probe": {"scheme": scheme}}})
    ctl = JacobianController(prof.control, store_path=None)
    state = ControlState(iteration=0, c_mm=np.array([12.0, -3.0, 8.0]), theta_deg=np.array([0.2, 1.5, -0.1]))
    for dq in dqs:
        cmd = ctl.step(state)
        assert cmd.kind == "probe" and cmd.phase is None
        x, z, yaw, pitch = (float(v) for v in dq)
        assert_payload(cmd.to_move_payload(800.0), {
            "x_steps": abs(int(x * 800)), "x_dir": 1 if x >= 0 else -1, "z_steps": abs(int(z * 800)),
            "z_dir": 1 if z >= 0 else -1, "yaw_delta": yaw, "pitch_delta": pitch})


def test_h5_jacobian_control_payload():
    prof = load_profile("C-C")
    ctl = JacobianController(prof.control, store_path=None)
    J = np.vstack([np.diag([1.0, 1.0, 5.0, 5.0]), np.full((2, 4), 0.1)])
    ctl.J, ctl.J_probe, ctl.mode = J.copy(), J.copy(), "control"
    state = ControlState(iteration=0, c_mm=np.array([12.0, -3.0, 8.0]), theta_deg=np.array([0.2, 1.5, -0.1]))
    p = ctl.step(state).to_move_payload(800.0)
    # dq = -gain (J^T J + mu I)^-1 J^T e, e = [c / s_t ; theta / s_R], s_t = 1 mm, s_R = 0.2 deg,
    # mu = 1e-3 tr(J^T J) / 4 -> dq = [-9.8455, 2.0002, -1.2943, -0.1749] (x 800: -7876.42, 1600.20).
    assert set(p) == set(MOVE_KEYS)
    assert (p["x_steps"], p["x_dir"], p["z_steps"], p["z_dir"]) == (7876, -1, 1600, 1)
    assert p["yaw_delta"] == pytest.approx(-1.294274413962394, rel=1e-9)
    assert p["pitch_delta"] == pytest.approx(-0.1748574063399636, rel=1e-9)
    assert all(type(p[k]) is int for k in ("x_steps", "x_dir", "z_steps", "z_dir"))
    assert all(type(p[k]) is float for k in ("yaw_delta", "pitch_delta"))


@pytest.mark.parametrize("arm,expected", [
    ("C-A", {"x_steps": 10000, "x_dir": 1, "z_steps": 3200, "z_dir": -1, "yaw_delta": 0.0, "pitch_delta": 0.0,
             "alignment_phase": "translation"}),
    ("C-B", {"x_steps": 10000, "x_dir": 1, "z_steps": 3200, "z_dir": -1, "yaw_delta": 0.0, "pitch_delta": 0.0,
             "alignment_phase": "translation",
             "motion_profile": {"approach_sign": 1, "backlash_deg": 2.0, "backlash_steps": 0, "float_angles": True,
                                "servo_release_after_move": False, "settle_s": 1.0, "unidirectional": True}}),
    ("C-C", {"x_steps": 4000, "x_dir": 1, "z_steps": 0, "z_dir": 1, "yaw_delta": 0.0, "pitch_delta": 0.0}),
    ("C-D", {"x_steps": 4000, "x_dir": 1, "z_steps": 0, "z_dir": 1, "yaw_delta": 0.0, "pitch_delta": 0.0,
             "motion_profile": {"approach_sign": 1, "backlash_deg": 2.0, "backlash_steps": 0, "float_angles": True,
                                "servo_release_after_move": False, "settle_s": 1.0, "unidirectional": True}}),
])
def test_h5_first_move_payload_of_each_arm(arm, expected, tmp_path):
    """The MQTT ``move`` fields of the first decision of an alignment session."""
    from types import SimpleNamespace
    settings = SimpleNamespace(steps_per_mm=800.0, sign_move_x=-1, sign_move_z=-1, sign_rotate_pan=-1,
                               sign_rotate_tilt=-1, data_dir=tmp_path)
    sess = build_session(load_profile(arm), settings, server_root=tmp_path, reuse_jacobian=False)
    est = {"ok": True, "camera_center_in_golden_m": [0.02, 0.0, 0.005], "rotvec_deg": [0.0, 1.5, 0.0],
           "deviation": {"delta_x": -0.0125, "delta_z": 0.004, "delta_pan": 1.5, "delta_tilt": -0.25}}
    d = sess.on_observation(est)
    assert d.kind == "move"
    assert d.payload == expected
    assert {k: type(v) for k, v in d.payload.items()} == {k: type(v) for k, v in expected.items()}
