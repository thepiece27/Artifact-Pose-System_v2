#!/usr/bin/env python3
"""K6 / E2 step (b): placement guidance for the rig base from 1-3 images.

    python tools/experiments/guide_placement.py --golden data/sessions/E3/<golden S0 session> \
        --current data/sessions/E2/<capture session> [--reserve-x-mm 40 --reserve-z-mm 40] [--out guide.json]

Pose by M5 (6 DoF, ``configs/profiles/M5.yaml``; k = number of current images,
1-3) against the golden model built from the golden session (golden frame +
stereo-right frame); the reference board is masked like in ``replay_pose``.

With the servo disabled the camera is rigid on the base, so the base frame is
the current camera frame (x right, y down, z towards the painting). Needed
displacement d = dR (-c); needed base rotation = rotvec(dR) (FRAMES_AND_UNITS
§4: theta is the inverse of the physical rotation, i.e. exactly the correction).
Instructions (Vietnamese, rig words):

* yaw (about the vertical): "xoay đế 1,2° theo chiều kim đồng hồ (nhìn từ trên)"
  -- given ALONE while |yaw| >= ``--yaw-stop-deg`` (rotating the base about
  its own pivot moves the camera, so the translation is re-measured after it);
* then X / Z: "dời đế 8 mm sang phải" / "sang trái", "đẩy vào 5 mm" / "kéo ra 5 mm";
* height (Y), pitch and roll: warnings only (the base cannot correct them).

Stop rule [MT]: |yaw| < 0.5° and |d_x| < reserve X and |d_z| < reserve Z
(the rest is left to the slider, step c). Result JSON: pose, d, instructions,
warnings, ``stop``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, load_calibration, log_tool_run, resolve_calibration  # noqa: E402

YAW_STOP_DEG = 0.5
Y_WARN_MM = 2.0
TILT_WARN_DEG = 0.5


def vn(v: float, nd: int = 1) -> str:
    """Vietnamese decimal comma: 1.25 -> '1,3' (nd = 1)."""
    return f"{abs(v):.{nd}f}".replace(".", ",")


def guidance(c_mm, theta_deg, *, reserve_mm=(40.0, 40.0), yaw_stop_deg: float = YAW_STOP_DEG,
             y_warn_mm: float = Y_WARN_MM, tilt_warn_deg: float = TILT_WARN_DEG) -> dict:
    """Instructions for one measured state (c in the golden frame, theta = rotvec(dR) in degrees)."""
    c, th = np.asarray(c_mm, float), np.asarray(theta_deg, float)
    dR = Rotation.from_rotvec(np.deg2rad(th)).as_matrix()
    d = dR @ (-c)                                           # base / current camera frame
    pitch, yaw, roll = (float(v) for v in th)               # about camera x, y (down), z (forward)
    steps, warnings = [], []
    if abs(yaw) >= yaw_stop_deg:
        # Positive rotation about +y (pointing down) turns the view to the right: clockwise seen from above.
        steps.append({"action": "rotate", "deg": yaw,
                      "text": f"xoay đế {vn(yaw)}° {'theo' if yaw > 0 else 'ngược'} chiều kim đồng hồ (nhìn từ trên)"})
    else:
        if abs(d[0]) >= 0.5:
            steps.append({"action": "shift_x", "mm": float(d[0]),
                          "text": f"dời đế {vn(d[0], 0)} mm sang {'phải' if d[0] > 0 else 'trái'}"})
        if abs(d[2]) >= 0.5:
            steps.append({"action": "shift_z", "mm": float(d[2]),
                          "text": f"{'đẩy vào' if d[2] > 0 else 'kéo ra'} {vn(d[2], 0)} mm"})
    if abs(d[1]) >= y_warn_mm:
        warnings.append({"axis": "y", "mm": float(d[1]),
                         "text": f"cảnh báo: camera {'cao' if d[1] > 0 else 'thấp'} hơn golden {vn(d[1], 0)} mm "
                                 f"(đế không chỉnh được độ cao)"})
    for name, v in (("pitch", pitch), ("roll", roll)):
        if abs(v) >= tilt_warn_deg:
            warnings.append({"axis": name, "deg": v, "text": f"cảnh báo: lệch {name} {vn(v)}° (đế không chỉnh được)"})
    stop = bool(abs(yaw) < yaw_stop_deg and abs(d[0]) < reserve_mm[0] and abs(d[2]) < reserve_mm[1])
    if stop:
        steps = [{"action": "stop", "text": "đạt: chuyển sang bước (c), slider chỉnh phần còn lại"}]
    return {"c_mm": c.tolist(), "theta_deg": th.tolist(), "yaw_deg": yaw, "pitch_deg": pitch, "roll_deg": roll,
            "d_mm": d.tolist(), "instructions": steps, "warnings": warnings, "stop": stop,
            "rule": {"yaw_stop_deg": yaw_stop_deg, "reserve_mm": list(reserve_mm)}}


class GoldenContext:
    """Golden model (built once) + board masking; ``pose(images)`` = M5 on 1-3 images."""

    def __init__(self, golden_dir: Path, *, calib: str | None = None, profile_name: str = "M5",
                 noise_model: str | None = None) -> None:
        import tempfile

        from app.experiments.profiles import load_profile
        from app.experiments.session import load_session
        from app.modules.artifact_pose.geometry import DEFAULT_QUALITY
        from app.modules.artifact_pose.methods import PoseMethodConfig, build_golden_model
        from app.modules.artifact_pose.motion import average_poses
        from app.modules.ground_truth.reference_board import BoardSpec, detect_reference_board

        self.session = load_session(golden_dir)
        cal = load_calibration(resolve_calibration(self.session, calib))
        self.K, self.D, self.calibration_sha256 = cal["K"], cal["D"], cal["sha256"]
        self.profile = load_profile(profile_name, overrides={"pose": {"noise_model": noise_model}}
                                    if noise_model else None)
        self.spec = BoardSpec.from_profile(self.profile.ground_truth.board)
        gframes, right = self.session.golden_frames(), self.session.stereo_right()
        if not gframes or right is None:
            raise SystemExit(f"{golden_dir}: golden session needs golden.frame_ids and golden.stereo_right_frame_id")
        self.cfg = PoseMethodConfig.from_profile(self.profile, quality=DEFAULT_QUALITY)
        left, rimg = gframes[0].load(), right.load()
        self.golden = build_golden_model(left, rimg, self.K, self.D, cfg=self.cfg,
                                         workdir=Path(tempfile.mkdtemp(prefix="guide_")),
                                         stereo_source=self.profile.golden.stereo_source,
                                         baseline_m=self.profile.golden.baseline_mm / 1000,
                                         masks=(self.mask(left), self.mask(rimg)), build_hybrid=True,
                                         build_markerless=False)
        dets = [detect_reference_board(f.load(), self.K, self.D, self.spec) for f in gframes]
        ok = [np.asarray(d["T_cb"]) for d in dets if d.get("ok")]
        self.T_cb_golden = average_poses(ok) if ok else None       # GT-B reference (E2 measurement)
        st = (self.golden.meta or {}).get("hybrid_stereo") or {}
        # K7a fallback axis model: golden stereo pair (left, slider X +baseline, right)
        self.stereo = ({"T_right_left": st["T_right_left"], "baseline_m": st.get("commanded_baseline_m")
                        or st.get("baseline_m")} if st.get("T_right_left") is not None else None)

    def board(self, img) -> dict:
        from app.modules.ground_truth.reference_board import detect_reference_board
        return detect_reference_board(img, self.K, self.D, self.spec)

    def mask(self, img, det: dict | None = None):
        from app.modules.ground_truth.reference_board import board_mask
        det = det if det is not None else self.board(img)
        return board_mask(img.shape, det.get("hull_polygon_px"), self.spec.mask_dilate_px)

    def pose(self, images: list[Path]) -> dict:
        from dataclasses import replace

        import cv2

        from app.modules.artifact_pose.methods import estimate_pose
        imgs = [cv2.imread(str(p)) for p in images]
        if not imgs or any(i is None for i in imgs):
            return {"ok": False, "status": "unreadable_image", "estimate": None}
        cfg = replace(self.cfg, frames=len(imgs)) if self.cfg.frames != len(imgs) else self.cfg
        est = estimate_pose(imgs, self.golden, cfg, masks=[self.mask(i) for i in imgs])
        return {"ok": bool(est.ok), "status": est.status, "estimate": est.to_json(), "profile": self.profile.name,
                "profile_hash": self.profile.profile_hash, "calibration_sha256": self.calibration_sha256}

    def measure_gt(self, images: list[Path]) -> dict:
        """GT-B of the current images against the golden board pose (offsets of measure_pair_offsets)."""
        import cv2

        from app.modules.artifact_pose.motion import average_poses
        from measure_pair_offsets import offset_from_board
        if self.T_cb_golden is None:
            return {"ok": False, "reason": "no board in the golden frames"}
        dets = [self.board(cv2.imread(str(p))) for p in images]
        ok = [np.asarray(d["T_cb"]) for d in dets if d.get("ok")]
        if not ok:
            return {"ok": False, "reason": "; ".join(sorted({str(d.get("reason")) for d in dets}))}
        return {"ok": True, "n_frames": len(ok), **offset_from_board(self.T_cb_golden, average_poses(ok))}


def estimate(golden_dir: Path, current: list[Path], *, calib: str | None, profile_name: str = "M5",
             noise_model: str | None = None) -> dict:
    """M5 pose of the current images against the golden session (board masked)."""
    return GoldenContext(golden_dir, calib=calib, profile_name=profile_name, noise_model=noise_model).pose(current)


def current_images(paths: list[str]) -> list[Path]:
    """Image files, or the frames of capture-session directories (manifest order)."""
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            man = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
            out += [p / f["file"] for f in man["frames"]]
        else:
            out.append(p)
    if not 1 <= len(out) <= 3:
        raise SystemExit(f"--current: 1-3 images expected, got {len(out)}")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--golden", required=True, help="golden capture session (golden + stereo-right frames)")
    parser.add_argument("--current", nargs="+", required=True, help="1-3 images or a capture session directory")
    parser.add_argument("--calib", default=None)
    parser.add_argument("--profile", default="M5")
    parser.add_argument("--noise-model", default=None, help="override pose.noise_model (E0 noise_model.yaml)")
    parser.add_argument("--reserve-x-mm", type=float, default=40.0, help="slider reserve travel X (step c)")
    parser.add_argument("--reserve-z-mm", type=float, default=40.0, help="slider reserve travel Z (step c)")
    parser.add_argument("--yaw-stop-deg", type=float, default=YAW_STOP_DEG)
    parser.add_argument("--out", default=None, help="result JSON")
    add_log_args(parser)
    args = parser.parse_args(argv)
    imgs = current_images(args.current)
    pose = estimate(Path(args.golden), imgs, calib=args.calib, profile_name=args.profile,
                    noise_model=args.noise_model)
    result = {"schema": "cita.guide.v1", "golden": args.golden, "current": [str(p) for p in imgs], **pose}
    if pose["ok"]:
        e = pose["estimate"]
        result["guidance"] = guidance(e["c_mm"], e["rotvec_deg"], reserve_mm=(args.reserve_x_mm, args.reserve_z_mm),
                                      yaw_stop_deg=args.yaw_stop_deg)
        for s in result["guidance"]["instructions"]:
            print(f"-> {s['text']}")
        for w in result["guidance"]["warnings"]:
            print(f"!! {w['text']}")
    else:
        print(f"Không tính được pose ({pose['status']}): chụp lại.", file=sys.stderr)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    log_tool_run("E2r", "guide_placement", inputs=[str(p) for p in imgs], log_root=args.log_root, run_id=args.run_id,
                 outputs={"ok": pose["ok"], "stop": (result.get("guidance") or {}).get("stop"),
                          "profile_hash": pose["profile_hash"]})
    return 0 if pose["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
