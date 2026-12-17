"""Alignment controllers (E2 arms C-A ... C-D).

Control variables q = [x_mm, z_mm, yaw_deg, pitch_deg]; conversion to stepper
steps / servo degrees happens only at the boundary (``ActuatorCommand.to_move_payload``).

* ``FixedMappingController`` (C-A, C-B): the cita-baseline logic of
  ``inspection_service`` verbatim: Diamond-frame translation correction x
  1000 x STEPS_PER_MM x SIGN, Euler pan/tilt x SIGN, alternating translation /
  rotation phases with smart-skip.
* ``JacobianController`` (C-C, C-D, improvement I3): measures J = de/dq by
  probing (chained forward or central differences), then
  dq = -lambda (J^T W J + mu I)^-1 J^T W e with e = [c / s_t ; theta / s_R],
  optional Broyden updates, per-axis step and travel clamps.
* ``TwoAxisController`` (C-2A, K7a, servo disabled): slider X/Z only from the
  slider axis model D = [a_x a_z] (camera frame, ``gt_odometry.yaml``).

With the servo disabled (profile ``rig.servo_enabled: false``) every command
has yaw = pitch = 0 (checked) and the fixed mapping never enters its rotation
phase; ``legacy_step`` is unchanged.

Controllers are pure logic and serialisable (``to_state``/``from_state``) so
the event-driven server can resume them between uploads.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

AXES = ("x_mm", "z_mm", "yaw_deg", "pitch_deg")
# MQTT move fields of each axis.
PAYLOAD_KEYS = {"x_mm": ("x_steps", "x_dir"), "z_mm": ("z_steps", "z_dir"), "yaw_deg": ("yaw_delta",),
                "pitch_deg": ("pitch_delta",)}


def active_axes_of(profile) -> tuple | None:
    """Actuated axes from the profile ``rig`` section; None = all four (old payload)."""
    rig = getattr(profile, "rig", None)
    axes = tuple(rig.active_axes) if rig is not None else AXES
    return None if axes == AXES else axes


@dataclass
class ActuatorCommand:
    dq: np.ndarray                      # [x_mm, z_mm, yaw_deg, pitch_deg]
    kind: str = "control"               # control | probe | legacy
    phase: str | None = None            # translation | rotation | None (all axes)
    meta: dict = field(default_factory=dict)
    legacy_fields: dict | None = None   # exact legacy move fields (fixed mapping)
    axes: tuple | None = None           # actuated axes (profile rig); None = all four
    servo_enabled: bool = True          # False (K7a): yaw = pitch = 0 is enforced

    def __post_init__(self) -> None:
        if not self.servo_enabled:
            rot = [float(self.dq[2]), float(self.dq[3])]
            if self.legacy_fields is not None:
                rot += [float(self.legacy_fields.get("yaw_delta", 0.0)),
                        float(self.legacy_fields.get("pitch_delta", 0.0))]
            if any(v != 0.0 for v in rot):
                raise ValueError(f"servo disabled: a command must not rotate (yaw/pitch {rot})")

    def to_move_payload(self, steps_per_mm: float) -> dict:
        """MQTT move fields. With ``axes`` set, only the fields of those axes are sent."""
        if self.legacy_fields is not None:
            return self._only_active(dict(self.legacy_fields))
        raw_x = float(self.dq[0]) * steps_per_mm
        raw_z = float(self.dq[1]) * steps_per_mm
        out = {"x_steps": abs(int(round(raw_x))), "x_dir": 1 if raw_x >= 0 else -1,
               "z_steps": abs(int(round(raw_z))), "z_dir": 1 if raw_z >= 0 else -1,
               "yaw_delta": float(self.dq[2]), "pitch_delta": float(self.dq[3])}
        out = self._only_active(out)
        if self.phase:
            out["alignment_phase"] = self.phase
        return out

    def _only_active(self, payload: dict) -> dict:
        if self.axes is None:
            return payload
        dropped = {k for axis in AXES if axis not in self.axes for k in PAYLOAD_KEYS[axis]}
        return {k: v for k, v in payload.items() if k not in dropped}

    def to_json(self) -> dict:
        out = {"dq": [float(v) for v in self.dq], "kind": self.kind, "phase": self.phase,
               "meta": self.meta, "legacy_fields": self.legacy_fields}
        if self.axes is not None:
            out["axes"] = list(self.axes)
        if not self.servo_enabled:
            out["servo_enabled"] = False
        return out


@dataclass
class Stop:
    success: bool
    reason: str


@dataclass
class ControlState:
    """What a controller sees at one iteration."""
    iteration: int
    c_mm: np.ndarray | None = None           # camera centre in golden camera frame
    theta_deg: np.ndarray | None = None      # rotvec(dR) in degrees
    sigma_c_mm: np.ndarray | None = None
    sigma_theta_deg: np.ndarray | None = None
    deviation: dict | None = None            # legacy deviation dict (fixed mapping)
    within_trans: bool = False
    within_rot: bool = False

    @classmethod
    def from_estimate(cls, iteration: int, est: Any, tol_t_mm: float, tol_R_deg: float) -> "ControlState":
        """From a PoseEstimate (or its JSON) or a legacy correction result."""
        get = (lambda k: getattr(est, k, None)) if not isinstance(est, dict) else est.get
        c = get("camera_center_in_golden_m")
        th = get("rotvec_deg")
        dev = get("deviation")
        if c is None and isinstance(dev, dict) and dev.get("T_current_camera_desired_camera") is not None:
            dT = np.asarray(dev["T_current_camera_desired_camera"], dtype=float)
            from .motion import camera_center_in_golden, rotvec
            c, th = camera_center_in_golden(dT), np.rad2deg(rotvec(dT[:3, :3]))
        c_mm = None if c is None else np.asarray(c, float) * 1000
        th = None if th is None else np.asarray(th, float)
        sc, st = get("sigma_center_mm"), get("sigma_rot_deg")
        return cls(iteration=iteration, c_mm=c_mm, theta_deg=th,
                   sigma_c_mm=None if sc is None else np.asarray(sc, float),
                   sigma_theta_deg=None if st is None else np.asarray(st, float), deviation=dev,
                   within_trans=c_mm is not None and float(np.linalg.norm(c_mm)) <= tol_t_mm,
                   within_rot=th is not None and float(np.linalg.norm(th)) <= tol_R_deg)


# ---------------------------------------------------------------------------
# C-A / C-B
# ---------------------------------------------------------------------------

class FixedMappingController:
    """Verbatim extraction of inspection_service (cita-baseline, lines 971-1070)."""

    name = "fixed_mapping"

    def __init__(self, *, steps_per_mm: float, sign_x: int, sign_z: int, sign_pan: int, sign_tilt: int,
                 active_axes: tuple | None = None, servo_enabled: bool = True) -> None:
        """``active_axes`` (profile rig): None = all four axes, the cita-baseline payload.
        ``servo_enabled=False`` (K7a): every step is a translation step."""
        self.steps_per_mm = steps_per_mm
        self.sign_x, self.sign_z, self.sign_pan, self.sign_tilt = sign_x, sign_z, sign_pan, sign_tilt
        self.active_axes = active_axes
        self.servo_enabled = servo_enabled
        self.phase = 0

    def reset(self, context: dict | None = None) -> None:
        self.phase = 0

    def legacy_step(self, deviation: dict, phase: int) -> dict:
        """Returns motor_cmd, the move fields, the phase used and the next phase."""
        raw_move_x = float(deviation.get("delta_x", 0.0)) * 1000.0 * self.steps_per_mm * self.sign_x
        raw_move_z = float(deviation.get("delta_z", 0.0)) * 1000.0 * self.steps_per_mm * self.sign_z
        raw_pan = float(deviation.get("delta_pan", 0.0)) * self.sign_pan
        raw_tilt = float(deviation.get("delta_tilt", 0.0)) * self.sign_tilt
        motor_cmd = {"enabled": True, "move_x": raw_move_x, "move_z": raw_move_z,
                     "rotate_pan": raw_pan, "rotate_tilt": raw_tilt}
        within_trans = bool(deviation.get("within_trans_tolerance", False))
        within_rot = bool(deviation.get("within_rot_tolerance", False))
        skipped = None
        if phase == 0 and within_trans and not within_rot:
            phase, skipped = 1, "translation_within_tolerance"
        elif phase == 1 and within_rot and not within_trans:
            phase, skipped = 0, "rotation_within_tolerance"
        if phase == 0:
            fields = {"x_steps": abs(int(round(raw_move_x))), "x_dir": 1 if raw_move_x >= 0 else -1,
                      "z_steps": abs(int(round(raw_move_z))), "z_dir": 1 if raw_move_z >= 0 else -1,
                      "yaw_delta": 0.0, "pitch_delta": 0.0, "alignment_phase": "translation"}
        else:
            fields = {"x_steps": 0, "x_dir": 1, "z_steps": 0, "z_dir": 1, "yaw_delta": raw_pan,
                      "pitch_delta": raw_tilt, "alignment_phase": "rotation"}
        return {"motor_cmd": motor_cmd, "fields": fields, "phase_used": phase, "next_phase": 1 - phase,
                "smart_skip": skipped, "raw": [raw_move_x, raw_move_z, raw_pan, raw_tilt]}

    def step(self, state: ControlState) -> ActuatorCommand | Stop:
        dev = dict(state.deviation or {})
        if not dev:
            return Stop(False, "no_deviation")
        dev["within_trans_tolerance"] = state.within_trans
        dev["within_rot_tolerance"] = state.within_rot
        if not self.servo_enabled:
            # No rotation phase (and no smart-skip into it): translation every iteration.
            dev["within_trans_tolerance"] = dev["within_rot_tolerance"] = False
            self.phase = 0
        out = self.legacy_step(dev, self.phase)
        self.phase = out["next_phase"] if self.servo_enabled else 0
        f = out["fields"]
        dq = np.array([f["x_steps"] * f["x_dir"] / self.steps_per_mm, f["z_steps"] * f["z_dir"] / self.steps_per_mm,
                       f["yaw_delta"], f["pitch_delta"]], dtype=float)
        return ActuatorCommand(dq=dq, kind="legacy", phase=f["alignment_phase"], legacy_fields=f,
                               meta={"motor_cmd": out["motor_cmd"], "smart_skip": out["smart_skip"]},
                               axes=self.active_axes, servo_enabled=self.servo_enabled)

    def to_state(self) -> dict:
        return {"type": self.name, "phase": self.phase}

    def load_state(self, data: dict) -> None:
        self.phase = int(data.get("phase", 0))


# ---------------------------------------------------------------------------
# C-C / C-D (I3)
# ---------------------------------------------------------------------------

class JacobianController:
    name = "jacobian"

    def __init__(self, cfg, *, store_path: str | Path | None = None, clock=time.time, meta: dict | None = None,
                 probe_reuse: str | None = None, active_axes: tuple | None = None) -> None:
        """``meta`` = {arm, pose_method, profile_hash} written into / checked against
        the J file; ``probe_reuse`` overrides ``cfg.probe.reuse`` (ttl | per_block | never).
        The Jacobian controller drives all four axes (a 2-axis Jacobian, K7b, was cut):
        ``active_axes`` must be None or all four."""
        if active_axes is not None and tuple(active_axes) != AXES:
            raise ValueError(f"JacobianController needs the four axes {AXES}, got {tuple(active_axes)}")
        self.cfg = cfg
        self.store_path = Path(store_path) if store_path else None
        self.clock = clock
        self.meta = dict(meta or {})
        self.probe_reuse = probe_reuse or getattr(cfg.probe, "reuse", "ttl")
        self.block_id = None
        self.delta = np.array([cfg.probe.delta.x_mm, cfg.probe.delta.z_mm,
                               cfg.probe.delta.yaw_deg, cfg.probe.delta.pitch_deg], dtype=float)
        self.max_step = np.array([cfg.max_step.x_mm, cfg.max_step.z_mm, cfg.max_step.yaw_deg,
                                  cfg.max_step.pitch_deg], dtype=float)
        self.travel = np.array([cfg.travel.x_mm, cfg.travel.z_mm, cfg.travel.yaw_deg,
                                cfg.travel.pitch_deg], dtype=float)
        self.scale = np.array([cfg.scale.s_t_mm] * 3 + [cfg.scale.s_R_deg] * 3, dtype=float)
        self.reset()

    # -- state -----------------------------------------------------------------
    def reset(self, context: dict | None = None) -> None:
        self.mode = "probe"
        self.probe_step = 0
        self.J = np.zeros((6, 4))
        self.J_probe = None
        self.e_prev = None
        self.e_base = None
        self.e_plus = None
        self.dq_prev = None
        self.q = np.zeros(4)               # commanded q relative to the loop start
        self.worse_count = 0
        self.err_prev = None
        self.J_source = None
        self.events: list[dict] = []
        if not context:
            return
        if context.get("probe_reuse"):
            self.probe_reuse = context["probe_reuse"]
        if context.get("reuse_jacobian", True) is False:
            self.probe_reuse = "never"
        self.block_id = context.get("block_id")
        if self.probe_reuse != "never":
            self._try_load()

    def to_state(self) -> dict:
        arr = lambda a: None if a is None else np.asarray(a).tolist()  # noqa: E731
        return {"type": self.name, "mode": self.mode, "probe_step": self.probe_step, "J": arr(self.J),
                "J_probe": arr(self.J_probe), "e_prev": arr(self.e_prev), "e_base": arr(self.e_base),
                "e_plus": arr(self.e_plus), "dq_prev": arr(self.dq_prev), "q": arr(self.q),
                "worse_count": self.worse_count, "err_prev": self.err_prev, "J_source": self.J_source,
                "block_id": self.block_id, "probe_reuse": self.probe_reuse}

    def load_state(self, data: dict) -> None:
        self.block_id = data.get("block_id")
        self.probe_reuse = data.get("probe_reuse") or self.probe_reuse
        arr = lambda k: None if data.get(k) is None else np.asarray(data[k], dtype=float)  # noqa: E731
        self.mode, self.probe_step = data["mode"], int(data["probe_step"])
        self.J = arr("J") if data.get("J") is not None else np.zeros((6, 4))
        self.J_probe, self.e_prev, self.e_base, self.e_plus = arr("J_probe"), arr("e_prev"), arr("e_base"), arr("e_plus")
        self.dq_prev = arr("dq_prev")
        self.q = arr("q") if data.get("q") is not None else np.zeros(4)
        self.worse_count, self.err_prev, self.J_source = int(data.get("worse_count", 0)), data.get("err_prev"), data.get("J_source")

    # -- persistence -------------------------------------------------------------
    def _try_load(self) -> None:
        """Re-use a stored J according to ``probe_reuse``:

        * ``ttl``: same arm, age <= probe.ttl_s (server default);
        * ``per_block``: same arm AND same ``block_id`` (E2: one probe per
          (painting, arm) block of a run_reloc_trials run), TTL ignored;
        * ``never``: not called.
        A J measured by another arm (other pose estimator) is always rejected.
        """
        if self.store_path is None or not self.store_path.exists():
            return
        try:
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            J = np.asarray(data["J"], dtype=float)
            if self.meta.get("arm") and data.get("arm") != self.meta["arm"]:
                self.events.append({"event": "jacobian_rejected_other_arm", "file_arm": data.get("arm"),
                                    "arm": self.meta["arm"]})
                return
            age = self.clock() - float(data["t_measured"])
            cond = self.condition(J)
            if J.shape != (6, 4) or cond > self.cfg.probe.max_condition:
                self.events.append({"event": "jacobian_rejected_condition", "condition": cond})
                return
            if self.probe_reuse == "per_block":
                ok = self.block_id is not None and data.get("block_id") == self.block_id
                reason = "jacobian_rejected_other_block"
            else:
                ok = age <= self.cfg.probe.ttl_s
                reason = "jacobian_rejected_expired"
            if not ok:
                self.events.append({"event": reason, "age_s": age, "file_block_id": data.get("block_id"),
                                    "block_id": self.block_id})
                return
            self.J, self.J_probe, self.mode, self.J_source = J, J.copy(), "control", "stored"
            self.events.append({"event": "jacobian_reused", "age_s": age, "condition": cond,
                                "probe_reuse": self.probe_reuse, "block_id": self.block_id})
        except (OSError, ValueError, KeyError) as exc:
            self.events.append({"event": "jacobian_load_failed", "error": str(exc)})

    def _save(self, extra: dict) -> None:
        if self.store_path is None:
            return
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema": "cita.jacobian.v2", "J": self.J.tolist(), "condition": self.condition(self.J),
                   "t_measured": self.clock(), "delta": self.delta.tolist(), "scheme": self.cfg.probe.scheme,
                   "scale": self.scale.tolist(), "axes_q": list(AXES),
                   "rows_e": ["cx/s_t", "cy/s_t", "cz/s_t", "thx/s_R", "thy/s_R", "thz/s_R"],
                   "arm": self.meta.get("arm"), "pose_method": self.meta.get("pose_method"),
                   "profile_hash": self.meta.get("profile_hash"), "block_id": self.block_id,
                   "probe_reuse": self.probe_reuse, **extra}
        tmp = self.store_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
        tmp.replace(self.store_path)

    @staticmethod
    def condition(J: np.ndarray) -> float:
        s = np.linalg.svd(np.asarray(J, float), compute_uv=False)
        return float(s[0] / max(s[-1], 1e-12)) if s[0] > 0 else float("inf")

    # -- error vector ------------------------------------------------------------
    def error(self, state: ControlState) -> np.ndarray:
        return np.r_[state.c_mm, state.theta_deg] / self.scale

    def weights(self, state: ControlState) -> np.ndarray:
        if state.sigma_c_mm is None or state.sigma_theta_deg is None:
            return np.ones(6)
        s = np.r_[state.sigma_c_mm, state.sigma_theta_deg] / self.scale
        w = 1.0 / np.maximum(s, 1e-6) ** 2
        return w / np.mean(w)

    # -- probing -----------------------------------------------------------------
    def _probe_command(self, dq: np.ndarray, note: str) -> ActuatorCommand:
        self.q = self.q + dq
        self.dq_prev = dq
        return ActuatorCommand(dq=dq, kind="probe", meta={"probe_step": self.probe_step, "note": note})

    def _probe(self, e: np.ndarray, state: ControlState) -> ActuatorCommand | None:
        k = self.probe_step
        if self.cfg.probe.scheme == "chained_forward":
            if k > 0:
                axis = k - 1
                self.J[:, axis] = (e - self.e_prev) / self.delta[axis]
            if k < 4:
                dq = np.zeros(4)
                dq[k] = self.delta[k]
                self.e_prev = e
                self.probe_step += 1
                return self._probe_command(dq, f"+delta axis {AXES[k]}")
        else:  # central: +d_k (measure e+), -2 d_k (measure e-), next axis folds the return
            axis, sub = divmod(k, 2)
            if sub == 1:                       # measured e+ of `axis`
                self.e_plus = e
                dq = np.zeros(4)
                dq[axis] = -2 * self.delta[axis]
                self.probe_step += 1
                return self._probe_command(dq, f"-2 delta axis {AXES[axis]}")
            if k > 0:                          # measured e- of previous axis
                prev = axis - 1
                self.J[:, prev] = (self.e_plus - e) / (2 * self.delta[prev])
            if axis < 4:
                dq = np.zeros(4)
                dq[axis] = self.delta[axis]
                if axis > 0:
                    dq[axis - 1] += self.delta[axis - 1]   # return previous axis to its start
                self.probe_step += 1
                return self._probe_command(dq, f"+delta axis {AXES[axis]}")
        # Probing finished.
        cond = self.condition(self.J)
        self.J_probe = self.J.copy()
        self.mode, self.J_source = "control", "probed"
        self.events.append({"event": "jacobian_probed", "condition": cond, "J": self.J.tolist()})
        self._save({"pose_at_probe": {"c_mm": state.c_mm.tolist(), "theta_deg": state.theta_deg.tolist()},
                    "probe_moves": int(self.probe_step)})
        return None

    # -- control -----------------------------------------------------------------
    def _broyden(self, e: np.ndarray, state: ControlState) -> None:
        b = self.cfg.broyden
        if not b.enabled or self.e_prev is None or self.dq_prev is None:
            return
        de, dq = e - self.e_prev, self.dq_prev
        noise = np.ones(6) if state.sigma_c_mm is None else np.r_[state.sigma_c_mm, state.sigma_theta_deg] / self.scale
        if np.linalg.norm(dq) <= b.min_step or np.linalg.norm(de) <= b.noise_k_sigma * np.linalg.norm(noise):
            return
        self.J = self.J + b.beta * np.outer(de - self.J @ dq, dq) / float(dq @ dq)
        if self.condition(self.J) > self.cfg.probe.max_condition:
            self.J = self.J_probe.copy()
            self.events.append({"event": "broyden_reset_condition"})

    def step(self, state: ControlState) -> ActuatorCommand | Stop:
        if state.c_mm is None or state.theta_deg is None:
            return Stop(False, "no_pose")
        e = self.error(state)
        if self.mode == "probe":
            cmd = self._probe(e, state)
            if cmd is not None:
                return cmd
        err = float(np.linalg.norm(e))
        if self.err_prev is not None and self.mode == "control" and self.dq_prev is not None:
            self._broyden(e, state)
            self.worse_count = self.worse_count + 1 if err > self.err_prev else 0
            if self.worse_count >= 2 and self.cfg.broyden.enabled and self.J_probe is not None:
                self.J = self.J_probe.copy()
                self.worse_count = 0
                self.events.append({"event": "broyden_reset_error_increase"})
        W = self.weights(state)
        JtW = self.J.T * W
        A = JtW @ self.J
        mu = self.cfg.damping_mu if self.cfg.damping_mu is not None else 1e-3 * float(np.trace(A)) / 4.0
        dq = -self.cfg.gain * np.linalg.solve(A + mu * np.eye(4), JtW @ e)
        raw = dq.copy()
        dq = np.clip(dq, -self.max_step, self.max_step)
        q_new = np.clip(self.q + dq, -self.travel, self.travel)
        dq = q_new - self.q
        # Part of the error the 4 actuators cannot reach (e.g. c_y, roll).
        pred = self.J @ np.linalg.lstsq(self.J, e, rcond=None)[0]
        uncontrollable = (e - pred) * self.scale
        self.q = q_new
        self.e_prev, self.dq_prev, self.err_prev = e, dq, err
        return ActuatorCommand(dq=dq, kind="control", meta={
            "e": e.tolist(), "err_norm": err, "dq_unclamped": raw.tolist(), "mu": mu, "W": W.tolist(),
            "J_condition": self.condition(self.J), "J_source": self.J_source,
            "uncontrollable_residual": {"c_mm": uncontrollable[:3].tolist(), "theta_deg": uncontrollable[3:].tolist()}})


# ---------------------------------------------------------------------------
# C-2A (K7a): slider X/Z only, servo disabled
# ---------------------------------------------------------------------------

GT_ODOMETRY_SCHEMA = "cita.gt_odometry.v1"
Z_AXIS_NOMINAL = {"depth": (0.0, 0.0, 1.0), "vertical": (0.0, -1.0, 0.0)}


def axes_from_gt_odometry(path: str | Path) -> dict:
    """a_x, a_z (camera-centre mm per commanded mm, camera frame) of ``fit_gt_odometry.py``."""
    import hashlib

    import yaml
    path = Path(path)
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if doc.get("schema") != GT_ODOMETRY_SCHEMA:
        raise ValueError(f"{path}: schema {doc.get('schema')!r} is not {GT_ODOMETRY_SCHEMA}")
    return {"a_x": np.asarray(doc["a_x"], float), "a_z": np.asarray(doc["a_z"], float),
            "source": "gt_odometry", "file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def axes_from_golden_stereo(T_right_left, baseline_m: float, z_axis: str = "depth") -> dict:
    """Fallback model: a_x = right-camera centre in the left camera frame per commanded mm
    (golden stereo pair = left, slider X +baseline, right; ``commanded_epipolar``);
    a_z = nominal ``z_axis`` direction made orthogonal to a_x, unit scale."""
    T = np.asarray(T_right_left, float)
    a_x = -T[:3, :3].T @ T[:3, 3] / float(baseline_m)          # (m / m) = mm per commanded mm
    u = a_x / np.linalg.norm(a_x)
    z = np.asarray(Z_AXIS_NOMINAL[z_axis], float)
    a_z = z - (z @ u) * u
    return {"a_x": a_x, "a_z": a_z / np.linalg.norm(a_z), "source": "golden_stereo_fallback",
            "file": None, "sha256": None}


class TwoAxisController:
    """K7a. Needed displacement d = dR (-c) in the CURRENT camera frame (the slider
    moves the camera without rotating it: its axes are constant in the camera
    frame); command u = (D^T D)^-1 D^T d [x_mm, z_mm] (x ``gain``), i.e.
    u = -(D^T D)^-1 D^T (dR c). The part of d outside span(D) (mostly camera Y)
    cannot be actuated: reported as ``uncontrollable_residual_mm``. No rotation
    phase. A command leaving the travel range (cumulative from the start mark;
    +-``control.travel``, or per-axis (min, max) from the mark measurements)
    stops the loop with ``out_of_range``."""

    name = "two_axis"
    AXES2 = ("x_mm", "z_mm")

    def __init__(self, model: dict | None, *, travel_mm=(200.0, 200.0), gain: float = 1.0,
                 z_axis: str = "depth", model_error: str | None = None) -> None:
        self.model = model
        t = np.asarray(travel_mm, float)
        # (x, z) = symmetric +-travel; ((x_min, x_max), (z_min, z_max)) = range from the mark
        self.lo, self.hi = (-np.abs(t), np.abs(t)) if t.ndim == 1 else (t[:, 0], t[:, 1])
        self.gain = float(gain)
        self.z_axis = z_axis
        self.model_error = model_error
        self.q = np.zeros(2)
        self.events: list[dict] = []

    @property
    def D(self) -> np.ndarray | None:
        return None if self.model is None else np.column_stack([self.model["a_x"], self.model["a_z"]])

    def reset(self, context: dict | None = None) -> None:
        """``context['golden_stereo']`` = {T_right_left, baseline_m}: fallback axis model when
        no ``gt_odometry.yaml`` was loaded."""
        self.q = np.zeros(2)
        stereo = (context or {}).get("golden_stereo")
        if self.model is None and stereo:
            self.model = axes_from_golden_stereo(stereo["T_right_left"], stereo["baseline_m"], self.z_axis)
            self.events.append({"event": "axis_model_fallback", "source": self.model["source"]})

    def command(self, c_mm, theta_deg) -> dict:
        """u, d and the uncontrollable residual for one measured state."""
        from scipy.spatial.transform import Rotation
        dR = Rotation.from_rotvec(np.deg2rad(np.asarray(theta_deg, float))).as_matrix()
        d = dR @ (-np.asarray(c_mm, float))
        D = self.D
        u = np.linalg.solve(D.T @ D, D.T @ d)
        resid = d - D @ u
        return {"u_mm": u, "d_mm": d, "residual_mm": resid}

    def step(self, state: ControlState) -> ActuatorCommand | Stop:
        if self.model is None:
            self.events.append({"event": "no_axis_model", "detail": self.model_error})
            return Stop(False, "no_axis_model")
        if state.c_mm is None or state.theta_deg is None:
            return Stop(False, "no_pose")
        cmd = self.command(state.c_mm, state.theta_deg)
        u = self.gain * cmd["u_mm"]
        q_new = self.q + u
        if np.any(q_new < self.lo) or np.any(q_new > self.hi):
            self.events.append({"event": "out_of_range", "q_mm": self.q.tolist(), "u_mm": u.tolist(),
                                "travel_mm": np.column_stack([self.lo, self.hi]).tolist()})
            return Stop(False, "out_of_range")
        self.q = q_new
        return ActuatorCommand(dq=np.array([u[0], u[1], 0.0, 0.0]), kind="control", phase="translation",
                               axes=self.AXES2, servo_enabled=False, meta={
                                   "d_mm": cmd["d_mm"].tolist(), "u_mm": u.tolist(), "q_mm": self.q.tolist(),
                                   "uncontrollable_residual_mm": cmd["residual_mm"].tolist(),
                                   "uncontrollable_residual_norm_mm": float(np.linalg.norm(cmd["residual_mm"])),
                                   "D": self.D.tolist(), "axis_model": self.model["source"],
                                   "axis_model_sha256": self.model.get("sha256")})

    def to_state(self) -> dict:
        model = None if self.model is None else {**self.model, "a_x": list(map(float, self.model["a_x"])),
                                                 "a_z": list(map(float, self.model["a_z"]))}
        return {"type": self.name, "q": self.q.tolist(), "model": model}

    def load_state(self, data: dict) -> None:
        self.q = np.asarray(data.get("q", [0.0, 0.0]), float)
        if data.get("model"):
            m = data["model"]
            self.model = {**m, "a_x": np.asarray(m["a_x"], float), "a_z": np.asarray(m["a_z"], float)}


def make_controller(profile, settings=None, *, device_id: str = "dev", artifact_id: str = "art",
                    server_root: str | Path | None = None, clock=time.time, probe_reuse: str | None = None):
    """Controller of a profile; None fields of ``control`` fall back to Settings."""
    c = profile.control
    axes = active_axes_of(profile)
    rig = getattr(profile, "rig", None)
    servo = bool(getattr(rig, "servo_enabled", True))
    if c.controller == "two_axis":
        model, error = None, None
        path = profile.resolve_path(rig.gt_odometry) if rig.gt_odometry else None
        if path is None:
            error = "rig.gt_odometry not set (fallback: golden stereo in reset context)"
        elif not path.is_file():
            error = f"{path} not found (run fit_gt_odometry.py on the E0.6 sessions)"
        else:
            model = axes_from_gt_odometry(path)
        return TwoAxisController(model, travel_mm=(c.travel.x_mm, c.travel.z_mm), gain=c.gain, z_axis=rig.z_axis,
                                 model_error=error)
    if c.controller == "fixed_mapping":
        signs = c.signs
        spm = c.steps_per_mm or getattr(settings, "steps_per_mm", 800.0)
        return FixedMappingController(
            steps_per_mm=spm,
            sign_x=signs.x if signs else getattr(settings, "sign_move_x", -1),
            sign_z=signs.z if signs else getattr(settings, "sign_move_z", -1),
            sign_pan=signs.pan if signs else getattr(settings, "sign_rotate_pan", -1),
            sign_tilt=signs.tilt if signs else getattr(settings, "sign_rotate_tilt", -1),
            active_axes=axes, servo_enabled=servo)
    store = jacobian_store_dir(c.jacobian_dir, settings, server_root) / \
        f"jacobian_{_safe(device_id)}_{_safe(artifact_id)}_{_safe(profile.name)}.json"
    return JacobianController(c, store_path=store, clock=clock, probe_reuse=probe_reuse, active_axes=axes,
                              meta={"arm": profile.name, "pose_method": profile.pose.method,
                                    "profile_hash": profile.profile_hash})


def jacobian_store_dir(jacobian_dir: str, settings=None, server_root: str | Path | None = None) -> Path:
    """Where measured Jacobians are stored.

    * absolute ``control.jacobian_dir``: used as is;
    * relative ``data/<x>`` with server Settings: ``DATA_DIR/<x>`` (runtime data,
      Docker volume), so the server never writes into the source tree;
    * otherwise relative to ``server_root`` (default: the ``server`` directory).
    """
    p = Path(jacobian_dir)
    if p.is_absolute():
        return p
    data_dir = getattr(settings, "data_dir", None)
    if data_dir is not None and p.parts and p.parts[0] == "data":
        return Path(data_dir).joinpath(*p.parts[1:])
    root = Path(server_root) if server_root else Path(__file__).resolve().parents[3]
    return root / p


def _safe(text: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "-" for ch in str(text))[:64] or "x"


def stop_check(state: ControlState, *, tol_t_mm: float, tol_R_deg: float, uncertainty_aware: bool = False,
               k_sigma: float = 2.0, check_rotation: bool = True) -> bool:
    """``check_rotation=False`` (servo disabled, K7a): the rotation cannot be actuated
    (it is left to the homography), so only ||c|| is tested."""
    if state.c_mm is None or state.theta_deg is None:
        return False
    c, th = float(np.linalg.norm(state.c_mm)), float(np.linalg.norm(state.theta_deg))
    if uncertainty_aware and state.sigma_c_mm is not None:
        c += k_sigma * float(np.linalg.norm(state.sigma_c_mm))
        th += k_sigma * float(np.linalg.norm(state.sigma_theta_deg)) if state.sigma_theta_deg is not None else 0.0
    return c <= tol_t_mm and (th <= tol_R_deg or not check_rotation) and math.isfinite(c)
