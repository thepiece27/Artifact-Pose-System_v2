#!/usr/bin/env python3
"""K13 / E0.5 (ii)-(iii): GT-A = slider command -> camera centre, fitted on the board GT (GT-B).

    python tools/experiments/fit_gt_odometry.py --session data/sessions/E0.6/<x grid> data/sessions/E0.6/<z grid> \
        [--out configs/rig/gt_odometry.yaml] [--n-boot 500] [--force]

Model, per frame of a TRANSLATION-ONLY position (pan = tilt = 0):

    c_board(frame) = x_cmd * a_x + z_cmd * a_z + b_session          (mm, golden camera frame)

* ``c_board`` = camera centre in the golden camera frame from the reference
  board, computed exactly as ``replay_pose`` does (board pose of every frame,
  golden = average of the golden frames, FRAMES_AND_UNITS §4);
* ``x_cmd, z_cmd`` = commanded slider position (mm) from the frame odometry
  (steps / steps_per_mm), or its target when there is no odometry;
* ``a_x, a_z`` = camera-centre motion per commanded mm (direction x scale);
  ``b_session`` absorbs the golden noise of each source session.

Robust least squares (Huber, scale from the MAD of the OLS residuals); 95 %
CIs by bootstrap over positions. The YAML records the sha256 of every source
manifest: ``eval_pose --gt odometry|both`` refuses a model fitted on a session
it evaluates (PLAN_v2.1 §7.3: GT-A is calibrated on E0 data only).
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_common_args, load_calibration, log_tool_run, resolve_calibration, setup  # noqa: E402

from app.experiments.session import load_session  # noqa: E402
from app.experiments.trial_log import git_info, sha256_file  # noqa: E402
from app.modules.artifact_pose.motion import average_poses, camera_center_in_golden  # noqa: E402
from app.modules.ground_truth.reference_board import BoardSpec, relative_motion_gt  # noqa: E402

SCHEMA = "cita.gt_odometry.v1"
DEFAULT_OUT = "configs/rig/gt_odometry.yaml"


def command_mm(frame: dict, steps_per_mm: float) -> tuple[float, float] | None:
    """Commanded (x, z) in mm of a translation-only frame, else None."""
    target = frame.get("target") or {}
    if abs(target.get("pan_deg", 0) or 0) > 1e-9 or abs(target.get("tilt_deg", 0) or 0) > 1e-9:
        return None
    odo = frame.get("odometry") or {}
    if odo.get("x_steps") is not None and odo.get("z_steps") is not None:
        return odo["x_steps"] / steps_per_mm, odo["z_steps"] / steps_per_mm
    if target and target.get("x_mm") is not None and target.get("z_mm") is not None:
        return float(target["x_mm"]), float(target["z_mm"])
    return None


def board_observations(session, K, D, spec: BoardSpec) -> list[dict]:
    """Board-GT camera centre (mm) + command of every usable frame of one session."""
    from replay_pose import board_state
    boards = board_state(session.frames, K, D, spec)
    golden = [boards[f.frame_id]["det"] for f in session.golden_frames() if boards[f.frame_id]["det"]["ok"]]
    if not golden:
        raise SystemExit(f"{session.session_id}: the board is not detected in any golden frame")
    T_cb_golden = average_poses([np.asarray(d["T_cb"]) for d in golden])
    spm = float(session.manifest.get("steps_per_mm") or 800.0)
    obs = []
    for f in session.frames:
        det = boards[f.frame_id]["det"]
        cmd = command_mm(f.data, spm)
        if cmd is None or not det["ok"] or f.frame_id == (session.manifest["golden"] or {}).get("stereo_right_frame_id"):
            continue
        c_mm = camera_center_in_golden(relative_motion_gt(T_cb_golden, det)) * 1000.0
        obs.append({"session_id": session.session_id, "pose_index": f.pose_index, "frame_id": f.frame_id,
                    "x_cmd": cmd[0], "z_cmd": cmd[1], "c_mm": c_mm.tolist()})
    return obs


def _design(obs: list[dict], sessions: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Rows of the linear model; parameters = a_x (3), a_z (3), b per session (3 each)."""
    n_p = 6 + 3 * len(sessions)
    A, y = np.zeros((3 * len(obs), n_p)), np.zeros(3 * len(obs))
    for i, o in enumerate(obs):
        s = sessions.index(o["session_id"])
        for k in range(3):
            row = 3 * i + k
            A[row, k], A[row, 3 + k], A[row, 6 + 3 * s + k] = o["x_cmd"], o["z_cmd"], 1.0
            y[row] = o["c_mm"][k]
    return A, y


def solve(obs: list[dict]) -> dict:
    """Robust (Huber) linear least squares; returns a_x, a_z, offsets, residuals."""
    sessions = sorted({o["session_id"] for o in obs})
    A, y = _design(obs, sessions)
    if np.linalg.matrix_rank(A) < A.shape[1]:
        raise ValueError("commands do not span X and Z (need positions along both axes)")
    p = np.linalg.lstsq(A, y, rcond=None)[0]
    scale = None
    for _ in range(5):
        # Robust scale from the residuals of the current fit (the OLS residuals are inflated by
        # outliers), then Huber again with that scale; stops when the scale is stable.
        r = y - A @ p
        new = max(1.4826 * float(np.median(np.abs(r - np.median(r)))), 1e-4)
        if scale is not None and abs(new - scale) <= 0.01 * scale:
            break
        scale = new
        p = least_squares(lambda q: A @ q - y, p, loss="huber", f_scale=1.345 * scale, method="trf").x
    res = (y - A @ p).reshape(-1, 3)
    return {"a_x": p[0:3], "a_z": p[3:6], "offsets": {s: p[6 + 3 * i:9 + 3 * i] for i, s in enumerate(sessions)},
            "residual_mm": res, "robust_scale_mm": scale}


def _angle_deg(u, v) -> float:
    c = float(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v)))
    return float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0))))


def fit(obs: list[dict], *, n_boot: int = 500, seed: int = 2027) -> dict:
    """Estimate + bootstrap CIs (resampling positions)."""
    est = solve(obs)
    a_x, a_z = est["a_x"], est["a_z"]
    res = est["residual_mm"]
    positions = sorted({(o["session_id"], o["pose_index"]) for o in obs}, key=str)
    by_pos = {k: [o for o in obs if (o["session_id"], o["pose_index"]) == k] for k in positions}
    rng = np.random.default_rng(seed)
    boot = {"scale_x": [], "scale_z": [], "dir_x_deg": [], "dir_z_deg": [], "angle_xz_deg": []}
    for _ in range(n_boot):
        pick = [positions[i] for i in rng.integers(0, len(positions), len(positions))]
        sample = [o for k in pick for o in by_pos[k]]
        try:
            b = solve(sample)
        except ValueError:
            continue
        boot["scale_x"].append(np.linalg.norm(b["a_x"]))
        boot["scale_z"].append(np.linalg.norm(b["a_z"]))
        boot["dir_x_deg"].append(_angle_deg(b["a_x"], a_x))
        boot["dir_z_deg"].append(_angle_deg(b["a_z"], a_z))
        boot["angle_xz_deg"].append(_angle_deg(b["a_x"], b["a_z"]))
    ci = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in boot.items()
          if k in ("scale_x", "scale_z", "angle_xz_deg") and v}
    ci.update({f"{k}_95": float(np.percentile(v, 95)) for k, v in boot.items() if k.startswith("dir_") and v})
    inlier = np.all(np.abs(res) <= 3.5 * est["robust_scale_mm"], axis=1)
    outliers = [o.get("frame_id") or f"{o['session_id']}#{i}" for i, o in enumerate(obs) if not inlier[i]]
    return {
        "a_x": a_x.tolist(), "a_z": a_z.tolist(),
        "scale_x": float(np.linalg.norm(a_x)), "scale_z": float(np.linalg.norm(a_z)),
        "dir_x": (a_x / np.linalg.norm(a_x)).tolist(), "dir_z": (a_z / np.linalg.norm(a_z)).tolist(),
        "angle_xz_deg": _angle_deg(a_x, a_z),
        "offsets_mm": {s: v.tolist() for s, v in est["offsets"].items()},
        "residual_rms_mm": np.sqrt(np.mean(res ** 2, axis=0)).tolist(),
        "residual_rms_norm_mm": float(np.sqrt(np.mean(np.sum(res ** 2, axis=1)))),
        "residual_rms_inliers_norm_mm": float(np.sqrt(np.mean(np.sum(res[inlier] ** 2, axis=1)))) if inlier.any() else None,
        "robust_scale_mm": est["robust_scale_mm"],
        "outlier_frames": outliers,
        "ci95": ci, "n_boot": len(boot["scale_x"]), "seed": seed,
        "n_frames": len(obs), "n_positions": len(positions),
    }


def main(argv=None) -> int:
    import yaml
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--session", nargs="+", required=True, help="E0.6 session directories (X and Z grids)")
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--n-boot", type=int, default=500)
    parser.add_argument("--force", action="store_true", help="overwrite an existing output (old one kept as .bak)")
    parser.add_argument("--no-verify", action="store_true", help="skip SHA-256 verification of images")
    add_common_args(parser)
    args = parser.parse_args(argv)
    base, seed, _ = setup(args)
    out = Path(args.out)
    if out.exists() and not args.force:
        raise SystemExit(f"{out} exists (use --force; the old file is kept as .bak)")
    spec = BoardSpec.from_profile(base.ground_truth.board)
    obs, sources = [], []
    for path in args.session:
        session = load_session(path, verify=not args.no_verify)
        cal = load_calibration(resolve_calibration(session, args.calib))
        obs += board_observations(session, cal["K"], cal["D"], spec)
        sources.append({"session_id": session.session_id, "experiment": session.experiment,
                        "manifest_sha256": sha256_file(session.root / "manifest.json")})
    if len(obs) < 6:
        raise SystemExit(f"only {len(obs)} usable translation-only frames")
    result = fit(obs, n_boot=args.n_boot, seed=seed)
    doc = {"schema": SCHEMA, "frame": "golden camera (OpenCV, FRAMES_AND_UNITS §4); mm of camera centre per "
                                      "commanded mm; GT-A c = x_cmd * a_x + z_cmd * a_z",
           **result, "sources": sources, "board": base.ground_truth.board.__dict__,
           "tool_version": git_info().get("commit"), "t_created": datetime.now(timezone.utc).isoformat()}
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.replace(out.with_name(out.name + ".bak"))
    out.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    log_tool_run("E0", "fit_gt_odometry", inputs=[str(Path(p) / "manifest.json") for p in args.session],
                 log_root=args.log_root, run_id=args.run_id, seed=seed,
                 outputs={"gt_odometry": str(out), "sha256": sha256_file(out), "scale_x": result["scale_x"],
                          "scale_z": result["scale_z"], "residual_rms_norm_mm": result["residual_rms_norm_mm"]})
    print(f"GT-A: scale X {result['scale_x']:.5f} Z {result['scale_z']:.5f} | angle X-Z {result['angle_xz_deg']:.3f} deg"
          f" | residual RMS {result['residual_rms_norm_mm']:.3f} mm over {result['n_frames']} frames -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
