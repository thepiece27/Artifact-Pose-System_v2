"""K7a: 2-axis (slider X/Z) controller and the server side of the servo-disabled mode.

Acceptance (CODE_PLAN_v1.4 §5 K7a): base translated + yawed 10 deg, offset
(20, 0, 15) mm, pose noise 0.3 mm -> converges in <= 3 rounds to < 1 mm.
The axis model given to the controller is deliberately wrong (2 % scale,
1.5 deg direction) w.r.t. the simulated rig.
"""
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy.spatial.transform import Rotation

SERVER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVER))

from app.experiments import registry  # noqa: E402
from app.experiments.profiles import ProfileError, load_profile  # noqa: E402
from app.modules.artifact_pose.alignment_loop import AlignmentSession, build_session, run_alignment  # noqa: E402
from app.modules.artifact_pose.control import (ActuatorCommand, ControlState, FixedMappingController,  # noqa: E402
                                               TwoAxisController, axes_from_golden_stereo, make_controller,
                                               stop_check)

SPM = 800.0


def rot(axis, deg):
    return Rotation.from_rotvec(np.deg2rad(deg) * np.asarray(axis, float)).as_matrix()


D_TRUE = np.column_stack([1.02 * rot([0, 1, 0], 1.5) @ [1, 0, 0],
                          0.985 * rot([0, 1, 0], 1.5) @ rot([1, 0, 0], 0.5) @ [0, 0, 1]])


class BaseYawRig:
    """Rig base translated + rotated about the vertical; servo disabled, so the camera
    turns with the base and the slider axes are constant in the camera frame."""

    def __init__(self, *, yaw_deg=10.0, c0_mm=(20.0, 0.0, 15.0), D_true=D_TRUE, noise_mm=0.3, noise_deg=0.03,
                 seed=0):
        self.R_b = rot([0, -1, 0], yaw_deg)                  # camera -> golden
        self.c0, self.D_true = np.asarray(c0_mm, float), D_true
        self.noise_mm, self.noise_deg = noise_mm, noise_deg
        self.rng = np.random.default_rng(seed)
        self.s = np.zeros(2)
        self.payloads = []

    def C(self):                                             # camera centre in the golden frame (mm)
        return self.c0 + self.R_b @ (self.D_true @ self.s)

    def move(self, payload):
        self.payloads.append(payload)
        self.s += [payload.get("x_steps", 0) * payload.get("x_dir", 1) / SPM,
                   payload.get("z_steps", 0) * payload.get("z_dir", 1) / SPM]
        return {"status": "ok"}

    def observe(self):
        c = self.C() + self.rng.normal(0, self.noise_mm, 3)
        th = np.degrees(Rotation.from_matrix(self.R_b.T).as_rotvec()) + self.rng.normal(0, self.noise_deg, 3)
        return {"ok": True, "status": "accepted", "camera_center_in_golden_m": (c / 1000).tolist(),
                "rotvec_deg": th.tolist(), "sigma_center_mm": [0.3] * 3, "sigma_rot_deg": [0.03] * 3}


def gt_odometry(tmp_path, a_x=(1.0, 0.0, 0.0), a_z=(0.0, 0.0, 1.0)) -> Path:
    p = tmp_path / "gt_odometry.yaml"
    p.write_text(yaml.safe_dump({"schema": "cita.gt_odometry.v1", "a_x": list(a_x), "a_z": list(a_z)}),
                 encoding="utf-8")
    return p


def c2a(tmp_path, **control):
    prof = load_profile("C-2A")
    rig = dataclasses.replace(prof.rig, gt_odometry=str(gt_odometry(tmp_path)))
    return dataclasses.replace(prof, rig=rig, control=dataclasses.replace(prof.control, **control))


# ------------------------------------------------------------------ acceptance
@pytest.mark.parametrize("seed", range(20))
def test_converges_in_three_rounds_below_1mm(tmp_path, seed):
    prof = c2a(tmp_path, tol_translation_mm=0.01)           # run the 3 rounds, measure the TRUE error after each
    rig = BaseYawRig(seed=seed)
    session = build_session(prof, arm="C-2A")
    errors = []
    for _ in range(3):
        d = session.on_observation(rig.observe())
        assert d.kind == "move"
        rig.move(d.payload)
        errors.append(float(np.linalg.norm(rig.C())))
    assert min(errors) < 1.0 and errors[-1] < 1.0, errors
    assert errors[0] < 2.0                                   # one round already removes ~95 % of 25 mm
    for p in rig.payloads:
        assert set(p) <= {"x_steps", "x_dir", "z_steps", "z_dir", "alignment_phase", "motion_profile"}
        assert p["alignment_phase"] == "translation"


def test_loop_stops_on_translation_only_with_the_yaw_left(tmp_path):
    rig = BaseYawRig(seed=3)
    summary = run_alignment(rig, build_session(c2a(tmp_path), arm="C-2A"))
    assert summary["stop_reason"] == "converged" and summary["control_iterations"] <= 3
    assert summary["final_rot_deg"] == pytest.approx(10.0, abs=0.2)          # rotation not actuated
    assert float(np.linalg.norm(rig.C())) < 1.5


def test_one_exact_round_without_noise_and_formula():
    D = np.column_stack([1.02 * rot([0, 1, 0], 1.5) @ [1, 0, 0], 0.985 * rot([0, 1, 0], 1.5) @ [0, 0, 1]])
    ctrl = TwoAxisController({"a_x": D[:, 0], "a_z": D[:, 1], "source": "test"})     # exact model, plane x-z
    rig = BaseYawRig(noise_mm=0.0, noise_deg=0.0, D_true=D)
    est = rig.observe()
    cmd = ctrl.step(ControlState.from_estimate(0, est, 1.0, 1.0))
    c = np.asarray(est["camera_center_in_golden_m"]) * 1000
    dR = Rotation.from_rotvec(np.deg2rad(est["rotvec_deg"])).as_matrix()
    assert cmd.dq[:2] == pytest.approx(-np.linalg.solve(D.T @ D, D.T @ (dR @ c)))
    rig.move(cmd.to_move_payload(SPM))
    assert np.linalg.norm(rig.C()) < 1e-3                                     # step quantisation only
    assert cmd.meta["uncontrollable_residual_norm_mm"] < 1e-9


def test_offset_along_camera_y_is_reported_as_uncontrollable():
    ctrl = TwoAxisController({"a_x": np.array([1.0, 0, 0]), "a_z": np.array([0, 0, 1.0]), "source": "test"})
    rig = BaseYawRig(c0_mm=(20.0, 8.0, 15.0), D_true=np.column_stack([[1.0, 0, 0], [0, 0, 1.0]]), noise_mm=0.0,
                     noise_deg=0.0)
    cmd = ctrl.step(ControlState.from_estimate(0, rig.observe(), 1.0, 1.0))
    assert cmd.meta["uncontrollable_residual_mm"] == pytest.approx([0.0, -8.0, 0.0], abs=1e-9)
    rig.move(cmd.to_move_payload(SPM))
    assert rig.C() == pytest.approx([0.0, 8.0, 0.0], abs=2e-3)


def test_out_of_range_stops_the_loop(tmp_path):
    prof = c2a(tmp_path, travel=dataclasses.replace(load_profile("C-2A").control.travel, x_mm=10.0))
    session = build_session(prof, arm="C-2A")
    d = session.on_observation(BaseYawRig(seed=1).observe())
    assert (d.kind, d.reason) == ("fail", "out_of_range")
    assert session.controller.events[-1]["event"] == "out_of_range"


def test_missing_axis_model_and_golden_stereo_fallback():
    ctrl = make_controller(load_profile("C-2A"))                # configs/rig/gt_odometry.yaml not there yet
    assert isinstance(ctrl, TwoAxisController) and ctrl.model is None and "not found" in ctrl.model_error
    state = ControlState.from_estimate(0, BaseYawRig(seed=0).observe(), 1.0, 1.0)
    assert ctrl.step(state).reason == "no_axis_model"
    T = np.eye(4)
    T[:3, 3] = [-0.1, 0.0, 0.0]                                # right camera = left + 100 mm along x
    ctrl.reset({"golden_stereo": {"T_right_left": T.tolist(), "baseline_m": 0.1}})
    assert ctrl.model["source"] == "golden_stereo_fallback"
    assert ctrl.D == pytest.approx(np.column_stack([[1, 0, 0], [0, 0, 1]]))
    m = axes_from_golden_stereo(T, 0.1, "vertical")
    assert m["a_z"] == pytest.approx([0, -1, 0])
    assert isinstance(ctrl.step(state), ActuatorCommand)


def test_state_round_trip_for_the_event_driven_server(tmp_path):
    prof = c2a(tmp_path)
    session = build_session(prof, arm="C-2A")
    rig = BaseYawRig(seed=2)
    rig.move(session.on_observation(rig.observe()).payload)
    state = session.to_state()
    resumed = AlignmentSession.from_state(state, make_controller(prof))
    assert resumed.controller.q == pytest.approx(session.controller.q) and resumed.cfg.check_rotation is False
    assert resumed.controller.D == pytest.approx(session.controller.D)


# ------------------------------------------------------------------ servo-disabled mode
def test_commands_never_rotate_with_the_servo_disabled():
    with pytest.raises(ValueError, match="servo disabled"):
        ActuatorCommand(dq=np.array([1.0, 0.0, 0.5, 0.0]), servo_enabled=False)
    with pytest.raises(ValueError, match="servo disabled"):
        ActuatorCommand(dq=np.zeros(4), legacy_fields={"yaw_delta": 1.0}, servo_enabled=False)
    ok = ActuatorCommand(dq=np.array([1.0, 2.0, 0.0, 0.0]), servo_enabled=False)
    assert ok.to_json()["servo_enabled"] is False
    assert "servo_enabled" not in ActuatorCommand(dq=np.zeros(4)).to_json()          # old JSON unchanged


def test_fixed_mapping_has_no_rotation_phase_with_the_servo_disabled():
    kw = dict(steps_per_mm=SPM, sign_x=-1, sign_z=-1, sign_pan=-1, sign_tilt=-1)
    on = FixedMappingController(**kw)
    off = FixedMappingController(**kw, active_axes=("x_mm", "z_mm"), servo_enabled=False)
    dev = {"delta_x": 0.004, "delta_z": -0.002, "delta_pan": 3.0, "delta_tilt": -1.0}
    phases_on, phases_off = [], []
    for within_t in (False, True, False, True):
        st = ControlState(iteration=0, deviation=dict(dev), within_trans=within_t, within_rot=False)
        a, b = on.step(st), off.step(st)
        phases_on.append(a.phase)
        phases_off.append(b.phase)
        p = b.to_move_payload(SPM)
        assert "yaw_delta" not in p and "pitch_delta" not in p and b.dq[2] == b.dq[3] == 0.0
    assert "rotation" in phases_on and set(phases_off) == {"translation"}
    assert off.legacy_step(dev, 1) == on.legacy_step(dev, 1)                         # legacy_step unchanged


def test_stop_rule_ignores_rotation_only_when_asked():
    st = ControlState(iteration=1, c_mm=np.array([0.3, 0.0, 0.2]), theta_deg=np.array([0.0, 10.0, 0.0]))
    assert not stop_check(st, tol_t_mm=1.0, tol_R_deg=1.0)
    assert stop_check(st, tol_t_mm=1.0, tol_R_deg=1.0, check_rotation=False)


def test_profile_rules_registry_and_server_routing():
    prof = load_profile("C-2A")
    assert prof.rig.servo_enabled is False and prof.control.controller == "two_axis"
    assert "C-2A" in registry.CONTROL_ARMS and registry.get("C-2A").default_profile == "C-2A"
    with pytest.raises(ProfileError, match="two_axis"):
        dataclasses.replace(load_profile("C-D"), control=dataclasses.replace(load_profile("C-D").control,
                                                                            controller="two_axis"))
    with pytest.raises(ProfileError, match="rig.z_axis"):
        dataclasses.replace(prof.rig, z_axis="sideways")
    from app.experiments.profiles import Profile
    from app.services.inspection_service import InspectionService
    assert InspectionService._profile_needs_cita_loop(prof)
    plain = Profile()                                       # cita-baseline defaults: legacy path
    assert not InspectionService._profile_needs_cita_loop(plain)
    servo_off = dataclasses.replace(plain, rig=dataclasses.replace(plain.rig, servo_enabled=False,
                                                                   active_axes=("x_mm", "z_mm")))
    assert InspectionService._profile_needs_cita_loop(servo_off)
    ctrl = make_controller(servo_off)
    assert isinstance(ctrl, FixedMappingController) and ctrl.servo_enabled is False
