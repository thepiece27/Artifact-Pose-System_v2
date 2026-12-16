#!/usr/bin/env python3
"""K6 / E2 (PLAN_v2.1 §4 E2): re-placement trials, run on the LAPTOP (no MQTT, server or DB).

    # real rig (Pi over SSH; servo always disabled)
    python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E3/<golden S0> \
        --pi pi@raspberrypi.local --pi-embed /home/pi/artifact/embed --pi-python /home/pi/venv/bin/python \
        --gt-odometry configs/rig/gt_odometry.yaml --x-range-mm=-60,60 --z-range-mm=-40,40 \
        --operators A,B --n-trials 12 --run-id E2r_P101
    # --x/z-range-mm = allowed travel from the start mark (mark measurements d-, d+): required on the rig;
    # also the controller travel and the (b) reserve min(-MIN, MAX) per axis (PLAN_v2.1 §13)
    # same commands, fake hardware on the Pi:      ... --dry-run
    # no SSH at all (base translation + yaw model): ... --virtual

Every trial (seeded, shuffled list of initial offsets: shift 5-30 cm, yaw 5-20°):
  0. the operator lifts the rig off its marks and puts it down at the listed offset;
  (a) the operator puts it back on the marks -> ``manual --frames 3`` -> GT-B;
  (b) ``guide_placement`` guidance on the last images, <= 3 rounds: operator adjusts the base -> capture -> GT-B;
  (c) 2-axis controller (K7a, ``C-2A``; axis model from ``--gt-odometry``, else the golden stereo pair)
      -> ``jog --x --z`` -> capture -> GT-B, <= 3 rounds; then the slider is jogged back to the mark.
The controller and the guidance use the M5 pose; GT-B (reference board) only measures.

Log ``E2r`` (cita.trial.v1): one record per capture (arm a | b | c, round k) with the GT-B offsets,
the M5 pose, the guidance / slider command, and one ``trial`` record. With ``--pairs-out`` the
golden + last image of a, b and c become ``replacement`` pairs (cita.pairs.v2) for E3.

Pi side: ``capture_session.py`` with ``--servo-disabled`` always; ``--dry-run`` replaces
``--i-know-hardware-moves --confirm-envelope``. At the start: ``jog --at-mark`` after the operator
has seen the carriage on its mark (RUNBOOK rule).
"""
from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SERVER, add_log_args  # noqa: E402
from guide_placement import guidance  # noqa: E402

from app.experiments.trial_log import TrialLogger, git_info, sha256_file  # noqa: E402
from app.modules.artifact_pose.control import (ControlState, Stop, TwoAxisController,  # noqa: E402
                                               axes_from_gt_odometry)

MAX_ROUNDS = 3
PLAN_SIZE = 12          # PLAN_v2.1 §4 E2: 12 seeded offsets per print; §14.3 uses the first 8
STEPS = ("a", "b", "c")


def initial_offsets(seed: int, n: int, operators: list[str]) -> list[dict]:
    """Seeded list (shift 5-30 cm in a random direction on the table, yaw +-5-20 deg), shuffled;
    operators alternate. Always drawn for max(n, PLAN_SIZE) entries, then the first n are kept, so
    --n-trials 8 gives exactly the first 8 entries of the locked 12-entry list (PLAN §14.3)."""
    size = max(n, PLAN_SIZE)
    rng = np.random.default_rng(seed)
    out = [{"shift_cm": float(rng.uniform(5, 30)), "direction_deg": float(rng.uniform(0, 360)),
            "yaw_deg": float(rng.uniform(5, 20) * rng.choice([-1, 1]))} for _ in range(size)]
    order = rng.permutation(size)[:n]
    return [{"trial": i, **out[k], "operator": operators[i % len(operators)]} for i, k in enumerate(order)]


def parse_steps(text: str) -> tuple:
    steps = tuple(x.strip() for x in str(text).split(",") if x.strip())
    if steps not in (("a", "b", "c"), ("a", "c")):
        raise SystemExit(f"--steps {text}: must be a,b,c or a,c")
    return steps


def offsets_of(gt: dict) -> dict:
    """Residual of a GT-B measurement: c (mm, golden frame) and rotvec(dR) (deg; x pitch, y yaw, z roll)."""
    if not gt or not gt.get("ok"):
        return {"ok": False, "reason": (gt or {}).get("reason")}
    t, r = np.asarray(gt["t_mm"], float), np.asarray(gt["R_deg"], float)
    return {"ok": True, "t_mm": t.tolist(), "t_norm_mm": float(np.linalg.norm(t)), "R_deg": r.tolist(),
            "R_norm_deg": float(np.linalg.norm(r)), "yaw_deg": float(r[1]), "pitch_deg": float(r[0]),
            "roll_deg": float(r[2])}


# --------------------------------------------------------------------------- backends
def _rot(axis, deg) -> np.ndarray:
    return Rotation.from_rotvec(np.deg2rad(deg) * np.asarray(axis, float)).as_matrix()


class VirtualBackend:
    """Base translated + yawed on the table, servo disabled (camera rigid on the base, slider
    axes constant in the camera frame). Operator: placement on marks N(0, 4 mm / 1.5 deg),
    executes guidance with 10 % error + 1 mm / 0.2 deg noise; base pivot 100 mm behind the
    camera. GT-B noise 0.3 mm / 0.03 deg, M5 noise 0.5 mm / 0.05 deg."""

    name = "virtual"

    def __init__(self, seed: int, *, D_true=None, pivot_mm=(0.0, 0.0, -100.0)) -> None:
        self.rng = np.random.default_rng(seed)
        self.D_true = np.asarray(D_true if D_true is not None else
                                 np.column_stack([1.02 * _rot([0, 1, 0], 1.5) @ [1, 0, 0],
                                                  0.985 * _rot([0, 1, 0], 1.5) @ [0, 0, 1]]), float)
        self.pivot = np.asarray(pivot_mm, float)
        self.p = np.zeros(3)          # base reference point (camera centre at slider 0), golden frame, mm
        self.psi = 0.0                # base yaw: camera->golden = rot(-y, psi)
        self.s = np.zeros(2)          # slider, commanded mm from the mark
        self.events: list[dict] = []
        self.stereo = None

    def R_b(self) -> np.ndarray:
        return _rot([0, -1, 0], self.psi)

    def C(self) -> np.ndarray:
        return self.p + self.R_b() @ (self.D_true @ self.s)

    def at_mark(self) -> dict:
        self.s = np.zeros(2)
        return {"returncode": 0}

    def lift(self, offset: dict, prompt: str) -> None:
        a = np.deg2rad(offset["direction_deg"])
        self.p = 10 * offset["shift_cm"] * np.array([np.cos(a), 0.0, np.sin(a)])
        self.psi = offset["yaw_deg"]
        self.events.append({"prompt": prompt})

    def place_on_marks(self, prompt: str) -> None:
        self.p = np.array([self.rng.normal(0, 4), self.rng.normal(0, 1), self.rng.normal(0, 4)])
        self.psi = float(self.rng.normal(0, 1.5))
        self.events.append({"prompt": prompt})

    def follow(self, steps: list[dict], prompt: str) -> None:
        self.events.append({"prompt": prompt})
        for st in steps:
            err = 1 + self.rng.normal(0, 0.1)
            if st["action"] == "rotate":
                P = self.C() + self.R_b() @ self.pivot
                self.psi -= st["deg"] * err + self.rng.normal(0, 0.2)
                self.p = P - self.R_b() @ self.pivot - self.R_b() @ (self.D_true @ self.s)
            elif st["action"] in ("shift_x", "shift_z"):
                v = np.zeros(3)
                v[0 if st["action"] == "shift_x" else 2] = st["mm"] * err + self.rng.normal(0, 1.0)
                self.p = self.p + self.R_b() @ v

    def capture(self, label: str) -> dict:
        c, th = self.C(), np.degrees(Rotation.from_matrix(self.R_b().T).as_rotvec())
        gt = {"ok": True, "t_mm": (c + self.rng.normal(0, 0.3, 3)).tolist(),
              "R_deg": (th + self.rng.normal(0, 0.03, 3)).tolist()}
        est = {"ok": True, "c_mm": (c + self.rng.normal(0, 0.5, 3)).tolist(),
               "rotvec_deg": (th + self.rng.normal(0, 0.05, 3)).tolist(),
               "camera_center_in_golden_m": ((c + self.rng.normal(0, 0.5, 3)) / 1000).tolist()}
        est["camera_center_in_golden_m"] = (np.asarray(est["c_mm"]) / 1000).tolist()
        return {"label": label, "images": [], "session_dir": None, "gt": gt,
                "pose": {"ok": True, "status": "accepted", "estimate": est}, "true_c_mm": c.tolist(),
                "true_rot_deg": th.tolist()}

    def jog(self, x_mm: float, z_mm: float) -> dict:
        self.s = self.s + [x_mm, z_mm]
        return {"returncode": 0}


class PiBackend:
    """Capture / jog on the Pi through SSH, sessions copied back with scp, GT-B and M5 on the laptop.
    ``runner`` (default subprocess.run) and ``ask`` (default input) are injectable for tests."""

    name = "pi"

    def __init__(self, args, golden=None, *, runner=None, ask=None) -> None:
        self.a = args
        self.golden = golden                       # guide_placement.GoldenContext (None in command tests)
        self.runner = runner or (lambda cmd: subprocess.run(cmd, check=False))
        self.ask = ask or input
        self.local_root = Path(args.sessions_out)
        self.commands: list[list[str]] = []
        self.stereo = getattr(golden, "stereo", None)

    def common(self, operator: str | None) -> list[str]:
        a = self.a
        out = ["--exp", "E2", "--out", a.pi_out, "--painting-id", a.painting, "--lighting", a.lighting,
               "--servo-disabled"]
        out += ["--dry-run"] if a.dry_run else ["--i-know-hardware-moves", "--confirm-envelope"]
        if operator:
            out += ["--operator", operator]
        if a.awb_from:
            out += ["--awb-from", a.awb_from]
        if a.x_range_mm:
            out += ["--x-range-mm", a.x_range_mm]
        if a.z_range_mm:
            out += ["--z-range-mm", a.z_range_mm]
        return out

    def ssh(self, argv: list[str]) -> list[str]:
        remote = f"cd {shlex.quote(self.a.pi_embed)} && {shlex.quote(self.a.pi_python)} tools/capture_session.py " + \
            " ".join(shlex.quote(x) for x in argv)
        return ["ssh", self.a.pi, remote]

    def run(self, cmd: list[str]) -> int:
        self.commands.append(cmd)
        res = self.runner(cmd)
        return int(getattr(res, "returncode", 0) or 0)

    def at_mark(self, operator: str | None = None) -> dict:
        self.ask("[E2] Nhìn thấy bàn trượt đúng vạch rồi bấm Enter (jog --at-mark): ")
        return {"returncode": self.run(self.ssh(self.common(operator) + ["jog", "--at-mark"]))}

    def lift(self, offset: dict, prompt: str) -> None:
        self.ask(f"[E2] {prompt} -- xong bấm Enter: ")

    def place_on_marks(self, prompt: str) -> None:
        self.ask(f"[E2] {prompt} -- xong bấm Enter: ")

    def follow(self, steps: list[dict], prompt: str) -> None:
        self.ask(f"[E2] {prompt} -- xong bấm Enter: ")

    def capture(self, label: str, operator: str | None = None) -> dict:
        sid = f"{self.a.run_id}_{label}"
        rc = self.run(self.ssh(self.common(operator) + ["--session-id", sid, "manual", "--label", label,
                                                         "--frames", str(self.a.frames), "--yes"]))
        dest = self.local_root / "E2"
        dest.mkdir(parents=True, exist_ok=True)
        rc = rc or self.run(["scp", "-r", f"{self.a.pi}:{self.a.pi_out.rstrip('/')}/E2/{sid}", str(dest)])
        out = {"label": label, "session_id": sid, "session_dir": str(dest / sid), "returncode": rc, "images": []}
        man = dest / sid / "manifest.json"
        if rc or not man.is_file():
            return {**out, "gt": {"ok": False, "reason": f"capture failed (rc {rc})"},
                    "pose": {"ok": False, "status": "capture_failed"}}
        frames = json.loads(man.read_text(encoding="utf-8"))["frames"]
        imgs = [dest / sid / f["file"] for f in frames]
        out["images"] = [str(p) for p in imgs]
        if self.golden is None:
            return {**out, "gt": {"ok": False, "reason": "no golden"}, "pose": {"ok": False, "status": "no_golden"}}
        return {**out, "gt": self.golden.measure_gt(imgs), "pose": self.golden.pose(imgs)}

    def jog(self, x_mm: float, z_mm: float, operator: str | None = None) -> dict:
        return {"returncode": self.run(self.ssh(self.common(operator) + ["jog", "--x", f"{x_mm:.3f}",
                                                                         "--z", f"{z_mm:.3f}"]))}


# --------------------------------------------------------------------------- trial
def parse_range(text: str | None, name: str) -> tuple[float, float] | None:
    """``MIN,MAX`` slider range from the start mark (``MIN <= 0 <= MAX``), as capture_session takes it."""
    if text is None:
        return None
    lo, hi = (float(v) for v in str(text).split(","))
    if not lo <= 0.0 <= hi:
        raise SystemExit(f"{name}={text}: must satisfy MIN <= 0 <= MAX (0 = start mark)")
    return lo, hi


def slider_limits(args) -> tuple[tuple, tuple]:
    """(controller travel per axis, guidance reserve per axis), G3b: read from the mark measurements
    d-, d+ given as --x-range-mm / --z-range-mm (required on the real rig). Reserve = what the slider
    can still correct in either direction = min(-MIN, MAX); --reserve-* override it."""
    ranges = [parse_range(args.x_range_mm, "--x-range-mm"), parse_range(args.z_range_mm, "--z-range-mm")]
    if not args.virtual and None in ranges:
        raise SystemExit("--x-range-mm and --z-range-mm are required on the rig: the allowed travel from the "
                         "start mark (mark measurements d-, d+, CL4), e.g. --x-range-mm=-60,60")
    virtual = [(-100.0, 100.0), (-100.0, 100.0)]
    travel = tuple(r if r is not None else v for r, v in zip(ranges, virtual))
    given = (args.reserve_x_mm, args.reserve_z_mm)
    reserve = tuple(g if g is not None else min(-t[0], t[1]) if r is not None else 40.0
                    for g, t, r in zip(given, travel, ranges))
    return travel, reserve


def axis_model(args, stereo) -> TwoAxisController:
    prof_travel = args.travel
    if args.gt_odometry:
        return TwoAxisController(axes_from_gt_odometry(args.gt_odometry), travel_mm=prof_travel, gain=1.0)
    ctrl = TwoAxisController(None, travel_mm=prof_travel, gain=1.0, model_error="no --gt-odometry")
    ctrl.reset({"golden_stereo": stereo} if stereo else None)
    return ctrl


def _state(cap: dict, tol_t_mm: float) -> ControlState | None:
    pose = cap.get("pose") or {}
    if not pose.get("ok"):
        return None
    return ControlState.from_estimate(0, pose["estimate"], tol_t_mm, 1.0)


def run_trial(backend, offset: dict, args, log: TrialLogger, ctrl: TwoAxisController) -> dict:
    trial, op = offset["trial"], offset["operator"]
    t0 = time.time()
    caps: dict = {}

    def capture(step: str, k: int, extra: dict) -> dict:
        label = f"t{trial:02d}_{step}{k}"
        ts = time.time()
        cap = backend.capture(label, operator=op) if isinstance(backend, PiBackend) else backend.capture(label)
        res = offsets_of(cap["gt"])
        est = (cap.get("pose") or {}).get("estimate") or {}
        out = {"gt_b": res, "pose_ok": bool((cap.get("pose") or {}).get("ok")),
               "pose_c_mm": est.get("c_mm"), "pose_rotvec_deg": est.get("rotvec_deg"),
               "images": cap.get("images"), "session_dir": cap.get("session_dir"),
               "t_capture_s": time.time() - ts, **extra}
        if "true_c_mm" in cap:
            out.update(true_c_mm=cap["true_c_mm"], true_rot_deg=cap["true_rot_deg"])
        log.log(arm=step, input={"trial": trial, "round": k, "painting": args.painting, "operator": op,
                                 "label": label, "initial_offset": offset, "backend": backend.name},
                output=out, status="ok" if res["ok"] else "no_gt", record_type="capture")
        caps.setdefault(step, []).append({**cap, "residual": res})
        return cap

    # 0 + (a)
    backend.lift(offset, f"Nhấc rig khỏi vạch, đặt lệch {offset['shift_cm']:.0f} cm (hướng "
                         f"{offset['direction_deg']:.0f}°), xoay {offset['yaw_deg']:+.0f}°")
    backend.place_on_marks(f"(a) {op}: đặt lại rig theo vạch")
    last = capture("a", 0, {})
    # (b) -- skipped with --steps a,c (PLAN §14: step b cut)
    steps = getattr(args, "steps", STEPS)
    rounds_b, g = 0, None
    for k in (range(1, MAX_ROUNDS + 1) if "b" in steps else ()):
        st = _state(last, args.tol_t_mm)
        if st is None:
            break
        g = guidance(st.c_mm, st.theta_deg, reserve_mm=args.reserve)
        if g["stop"]:
            break
        backend.follow(g["instructions"], "(b) " + "; ".join(s["text"] for s in g["instructions"]))
        rounds_b = k
        last = capture("b", k, {"guidance": g})
    if rounds_b == 0 and "b" in steps:
        caps["b"] = [caps["a"][-1]]                   # nothing to do: b = a
    # (c)
    ctrl.q = np.zeros(2)
    n_cmd, stop_c = 0, None
    for k in range(1, MAX_ROUNDS + 1):
        st = _state(last, args.tol_t_mm)
        if st is None:
            stop_c = "no_pose"
            break
        if float(np.linalg.norm(st.c_mm)) <= args.tol_t_mm:
            stop_c = "converged"
            break
        cmd = ctrl.step(st)
        if isinstance(cmd, Stop):
            stop_c = cmd.reason
            break
        u = cmd.dq[:2]
        jr = backend.jog(float(u[0]), float(u[1]), operator=op) if isinstance(backend, PiBackend) else \
            backend.jog(float(u[0]), float(u[1]))
        n_cmd += 1
        last = capture("c", k, {"command": cmd.to_json(), "jog_returncode": jr.get("returncode")})
    else:
        stop_c = "max_rounds"
    if "c" not in caps:
        caps["c"] = [caps["b" if "b" in steps else "a"][-1]]
    # slider back to the mark for the next trial
    if np.any(ctrl.q != 0):
        if isinstance(backend, PiBackend):
            backend.jog(float(-ctrl.q[0]), float(-ctrl.q[1]), operator=op)
        else:
            backend.jog(float(-ctrl.q[0]), float(-ctrl.q[1]))
    final = {s: caps[s][-1]["residual"] for s in steps}
    summary = {"trial": trial, "operator": op, "initial_offset": offset, "final": final,
               "rounds_b": rounds_b, "rounds_c": n_cmd, "n_slider_commands": n_cmd, "stop_c": stop_c,
               "slider_q_mm": ctrl.q.tolist(), "time_s": time.time() - t0,
               "steps": list(steps),
               "last_images": {s: (caps[s][-1].get("images") or [None])[-1] for s in steps}}
    log.log(arm="trial", input={"trial": trial, "painting": args.painting, "backend": backend.name},
            output=summary, status="ok", record_type="trial")
    return summary


def _cap(backend, label: str, op: str | None) -> dict:
    return backend.capture(label, operator=op) if isinstance(backend, PiBackend) else backend.capture(label)


def _jog(backend, x: float, z: float, op: str | None) -> dict:
    return backend.jog(x, z, operator=op) if isinstance(backend, PiBackend) else backend.jog(x, z)


def slider_check(backend, args, log: TrialLogger, ctrl: TwoAxisController) -> dict:
    """One step-(c) round from a KNOWN slider offset (G3b item 9, before E2): with the rig on its
    marks, ``jog --x X`` -> capture -> C-2A command -> jog -> capture -> back to the mark.
    Passes when the X command opposes the offset, |u_x + X| <= 30 % of |X| (axis scale) and the
    GT-B residual after the round is < 1 mm."""
    op = (args.operators.split(",") or [None])[0]
    X = float(args.slider_check)
    out: dict = {"x_offset_mm": X}
    out["at_mark"] = offsets_of(_cap(backend, "chk_mark", op)["gt"])
    _jog(backend, X, 0.0, op)
    pos = np.array([X, 0.0])                # slider position from the mark (commanded mm)
    c0 = _cap(backend, "chk_offset", op)
    out["offset_gt_b"] = offsets_of(c0["gt"])
    st = _state(c0, args.tol_t_mm)
    cmd = None
    if st is None:
        out.update(ok=False, reason="no M5 pose at the offset position")
    else:
        ctrl.q = np.zeros(2)
        cmd = ctrl.step(st)
        if isinstance(cmd, Stop):
            out.update(ok=False, reason=cmd.reason)
            cmd = None
    if cmd is not None:
        u = [float(v) for v in cmd.dq[:2]]
        _jog(backend, u[0], u[1], op)
        pos += u
        res = offsets_of(_cap(backend, "chk_after", op)["gt"])
        out.update(command_mm=u, pose_c_mm=st.c_mm.tolist(), after_gt_b=res,
                   sign_ok=bool(u[0] * X < 0), scale_ok=bool(abs(u[0] + X) <= 0.3 * abs(X)),
                   residual_ok=bool(res["ok"] and res["t_norm_mm"] < 1.0))
        out["ok"] = out["sign_ok"] and out["scale_ok"] and out["residual_ok"]
    out["back_to_mark_mm"] = (-pos).tolist()
    _jog(backend, float(-pos[0]), float(-pos[1]), op)
    log.log(arm="slider_check", input={"painting": args.painting, "backend": backend.name},
            output=out, status="ok" if out.get("ok") else "fail", record_type="slider_check")
    return out


def write_pairs(out: Path, golden_image: Path, trials: list[dict], args) -> Path:
    """golden + last image of every step -> cita.pairs.v2 ``replacement`` pairs (images copied)."""
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(golden_image, out / "golden.png")
    gt_name = None
    if args.change_gt:
        gt_name = "gt_change.json"
        shutil.copy2(args.change_gt, out / gt_name)
    pairs = []
    for t in trials:
        for step in t["final"]:
            src, res = t["last_images"].get(step), t["final"][step]
            if not src:
                continue
            name = f"t{t['trial']:02d}_{step}{Path(src).suffix}"
            shutil.copy2(src, out / name)
            pairs.append({"pair_id": f"{args.run_id}_t{t['trial']:02d}_{step}", "golden_image": "golden.png",
                          "current_image": name, **({"gt": gt_name} if gt_name else {}),
                          "offset_type": "replacement", "e2_step": step, "surface": args.surface,
                          "lighting": args.lighting, "print_id": args.painting, "gt_source": "board" if res["ok"]
                          else "none", "offset_t_mm": res.get("t_mm"), "offset_t_norm_mm": res.get("t_norm_mm"),
                          "offset_R_deg": res.get("R_deg"), "offset_R_norm_deg": res.get("R_norm_deg"),
                          "offset_mm": res.get("t_norm_mm"), "offset_deg": res.get("R_norm_deg")})
    manifest = {"schema": "cita.pairs.v2", "session_id": f"{args.run_id}_replacement", "split": "test",
                "surface": args.surface, "lighting": args.lighting, "print_id": args.painting, "pairs": pairs,
                "offsets": {"tool": "run_replacement_trials.py", "tool_version": git_info().get("commit"),
                            "gt_source": "board (GT-B)", "sha256_golden": sha256_file(golden_image)}}
    (out / "pairs.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return out / "pairs.json"


def main(argv=None, *, runner=None, ask=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--painting", required=True)
    p.add_argument("--golden", default=None, help="golden capture session (E3 golden S0 of this print)")
    p.add_argument("--calib", default=None)
    p.add_argument("--noise-model", default=None, help="override pose.noise_model of M5 (E0 noise_model.yaml)")
    p.add_argument("--n-trials", type=int, default=12, help="first N entries of the seeded 12-entry list")
    p.add_argument("--steps", default="a,b,c", help="a,b,c (default) or a,c (PLAN §14: step b cut)")
    p.add_argument("--seed", type=int, default=2027)
    p.add_argument("--operators", default="A,B")
    p.add_argument("--lighting", default="L1")
    p.add_argument("--surface", default="glossy")
    p.add_argument("--frames", type=int, default=3)
    p.add_argument("--gt-odometry", default=None, help="K7a axis model (else: golden stereo pair)")
    p.add_argument("--tol-t-mm", type=float, default=1.0, help="(c) stops when ||c|| (M5) <= this")
    p.add_argument("--reserve-x-mm", type=float, default=None,
                   help="override of the (b) stop reserve; default min(-MIN, MAX) of --x-range-mm (virtual: 40)")
    p.add_argument("--reserve-z-mm", type=float, default=None)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--virtual", action="store_true", help="base translation + yaw model, no SSH")
    mode.add_argument("--dry-run", action="store_true", help="Pi commands with --dry-run (fake hardware)")
    p.add_argument("--pi", default=None, help="user@host of the Pi")
    p.add_argument("--pi-embed", default="~/artifact/embed")
    p.add_argument("--pi-python", default="python3")
    p.add_argument("--pi-out", default="data/sessions", help="capture_session --out on the Pi (relative to embed)")
    p.add_argument("--awb-from", default=None, help="awb_gains.json on the Pi")
    p.add_argument("--x-range-mm", default=None,
                   help="MIN,MAX from the start mark (mark measurements d-, d+; write --x-range-mm=-60,60): "
                        "passed to capture_session, controller travel and (b) reserve; required on the rig")
    p.add_argument("--z-range-mm", default=None, help="MIN,MAX from the start mark, as --x-range-mm")
    p.add_argument("--sessions-out", default=str(SERVER / "data" / "sessions"))
    p.add_argument("--pairs-out", default=None, help="write the replacement pairs for E3 here")
    p.add_argument("--slider-check", type=float, default=None, metavar="X_MM",
                   help="instead of the trials: one step-(c) round from a known slider offset of X_MM along X "
                        "(rig on its marks), to check the slider direction; exit 1 if it fails")
    p.add_argument("--change-gt", default=None, help="cita.change_gt.v1 of the print (copied to every pair)")
    add_log_args(p)
    args = p.parse_args(argv)
    args.run_id = args.run_id or f"E2r_{args.painting}_{time.strftime('%Y%m%dT%H%M%S')}"
    if not args.virtual and not args.pi:
        p.error("--pi is required (or --virtual)")
    args.travel, args.reserve = slider_limits(args)
    args.steps = parse_steps(args.steps)
    operators = [o.strip() for o in args.operators.split(",") if o.strip()]
    plan = initial_offsets(args.seed, args.n_trials, operators)
    if args.virtual:
        backend = VirtualBackend(args.seed)
        stereo = None
        if not args.gt_odometry:
            stereo = {"T_right_left": [[1, 0, 0, -0.1], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], "baseline_m": 0.1}
    else:
        golden = None
        if args.golden and runner is None:
            from guide_placement import GoldenContext
            golden = GoldenContext(Path(args.golden), calib=args.calib, noise_model=args.noise_model)
        backend = PiBackend(args, golden, runner=runner, ask=ask)
        stereo = backend.stereo
    ctrl = axis_model(args, stereo)
    log = TrialLogger("E2r", root=args.log_root or "logs/experiments", run_id=args.run_id, seed=args.seed,
                      base_dir=SERVER)
    log.log(arm="plan", input={"painting": args.painting, "backend": backend.name, "argv": sys.argv[1:]},
            output={"offsets": plan, "axis_model": None if ctrl.model is None else
                    {"source": ctrl.model["source"], "sha256": ctrl.model.get("sha256"), "D": ctrl.D.tolist()},
                    "steps": list(args.steps),
                    "rule": {"tol_t_mm": args.tol_t_mm, "reserve_mm": list(args.reserve),
                             "travel_mm": [list(t) for t in args.travel],
                             "max_rounds": MAX_ROUNDS}}, record_type="plan")
    at = backend.at_mark()
    if at.get("returncode"):
        print(f"jog --at-mark failed (rc {at['returncode']}): stop", file=sys.stderr)
        return 1
    if args.slider_check is not None:
        chk = slider_check(backend, args, log, ctrl)
        u = chk.get("command_mm")
        print(f"slider check: offset X {chk['x_offset_mm']:+.1f} mm -> command "
              + (f"X {u[0]:+.2f} Z {u[1]:+.2f} mm, residual after "
                 f"{(chk['after_gt_b'] or {}).get('t_norm_mm')} mm" if u else f"none ({chk.get('reason')})")
              + f" -> {'OK' if chk.get('ok') else 'KIEM LAI (xem log)'}")
        print(f"E2r log: {log.path} ({log.count} records)")
        return 0 if chk.get("ok") else 1
    trials = []
    for off in plan:
        t = run_trial(backend, off, args, log, ctrl)
        trials.append(t)
        f = t["final"]
        print(f"t{t['trial']:02d} {t['operator']}: " + "  ".join(
            f"{s}={f[s]['t_norm_mm']:.1f}mm/{f[s]['R_norm_deg']:.2f}deg" if f[s]["ok"] else f"{s}=-" for s in f)
            + f"  (b {t['rounds_b']} rounds, c {t['n_slider_commands']} jogs, {t['stop_c']})")
    if args.pairs_out and not args.virtual:
        g = backend.golden.session.golden_frames()[0].path if backend.golden is not None else None
        if g is not None:
            print(f"pairs: {write_pairs(Path(args.pairs_out), Path(g), trials, args)}")
    print(f"E2r log: {log.path} ({log.count} records)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
