#!/usr/bin/env python3
"""K14: semi-synthetic rotations of zero-offset images (pure camera rotation about its centre).

    # E3 (H2a): add rotation_synth pairs to a pair set, from every pair with offset_type none
    python tools/experiments/make_rotation_pairs.py pairs --pairs data/E3/test_P201 --angles 0.5,1,2,4 --axes yaw,pitch

    # E1 (chi2 test of M4-T): derived session <id>_rot with rotated copies of the zero-offset frames
    python tools/experiments/make_rotation_pairs.py session --session data/sessions/E1/<id> \
        --out-root data/sessions/E1_rot --angles 0.5,1,2,4 --axes yaw,pitch

For each output pixel (distorted): undistort -> ray of the rotated camera ->
ray of the original camera (dR^T ray) -> project with distortion -> sample
the original image (cv2.remap, Lanczos). A pure rotation needs no depth, so
the result is exact up to interpolation; pixels that come from outside the
original image are black (``valid_fraction`` / ``roi_valid_fraction`` record
how much is covered).

Convention (FRAMES_AND_UNITS §4): the camera turns by ``yaw`` about its y axis
and ``pitch`` about its x axis (physical rotation R_phys); dR = R_phys^T maps
original-camera coordinates to rotated-camera coordinates, and the recorded
``rotvec_deg`` = rotvec(dR), i.e. what a pose estimate of the rotated image
reports (sign opposite to the physical rotation). Every output records the
true rotation, the source file and its sha256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_calibration, log_tool_run, resolve_calibration  # noqa: E402
from _pairs import PairSet  # noqa: E402

from app.experiments.session import load_session  # noqa: E402
from app.experiments.trial_log import git_info  # noqa: E402

AXES = {"yaw": "y", "pitch": "x"}
INTERPOLATION = "lanczos4"


def delta_R(axis: str, angle_deg: float) -> np.ndarray:
    """dR of FRAMES_AND_UNITS §4 for a physical camera rotation of ``angle_deg`` about ``axis``."""
    return Rotation.from_euler(AXES[axis], angle_deg, degrees=True).as_matrix().T


def rotation_maps(K, D, dR: np.ndarray, size: tuple[int, int], rows_per_chunk: int = 256):
    """cv2.remap maps (float32) from the rotated view to the original image."""
    w, h = size
    K = np.asarray(K, np.float64)
    D = np.asarray(D, np.float64).reshape(-1)
    map_x, map_y = np.empty((h, w), np.float32), np.empty((h, w), np.float32)
    xs = np.arange(w, dtype=np.float64)
    criteria = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 40, 1e-10)
    for y0 in range(0, h, rows_per_chunk):
        y1 = min(h, y0 + rows_per_chunk)
        gx, gy = np.meshgrid(xs, np.arange(y0, y1, dtype=np.float64))
        pts = np.stack([gx.ravel(), gy.ravel()], axis=1).reshape(-1, 1, 2)
        norm = cv2.undistortPointsIter(pts, K, D, None, None, criteria).reshape(-1, 2)
        rays = np.c_[norm, np.ones(len(norm))] @ dR            # rows of dR^T @ ray
        src = cv2.projectPoints(rays, np.zeros(3), np.zeros(3), K, D)[0].reshape(-1, 2)
        map_x[y0:y1] = src[:, 0].reshape(y1 - y0, w)
        map_y[y0:y1] = src[:, 1].reshape(y1 - y0, w)
    return map_x, map_y


def rotate_image(img: np.ndarray, K, D, dR: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rotated view of ``img`` and its valid mask (bool: sampled inside the original)."""
    h, w = img.shape[:2]
    map_x, map_y = rotation_maps(K, D, dR, (w, h))
    out = cv2.remap(img, map_x, map_y, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    valid = (map_x >= 0) & (map_x <= w - 1) & (map_y >= 0) & (map_y <= h - 1)
    return out, valid


def polygon_valid_fraction(valid: np.ndarray, polygon) -> float | None:
    if polygon is None or len(polygon) < 3:
        return None
    region = np.zeros(valid.shape, np.uint8)
    cv2.fillPoly(region, [np.rint(np.asarray(polygon, np.float64)).astype(np.int32)], 1)
    n = int(region.sum())
    return float((valid & (region > 0)).sum() / n) if n else None


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def levels(args) -> list[tuple[str, float]]:
    angles = [float(v) for v in args.angles.split(",") if v.strip()]
    axes = [a.strip() for a in args.axes.split(",") if a.strip()]
    unknown = [a for a in axes if a not in AXES]
    if unknown:
        raise SystemExit(f"--axes: unknown {unknown} (yaw, pitch)")
    return [(a, ang) for a in axes for ang in angles]


def synthetic_block(axis: str, angle: float, dR: np.ndarray, source: Path, valid: np.ndarray, roi) -> dict:
    return {"axis": axis, "camera_rotation_deg": angle, "rotvec_deg": np.degrees(Rotation.from_matrix(dR).as_rotvec()).tolist(),
            "delta_R": dR.tolist(), "source_image": source.name, "source_sha256": sha256_file(source),
            "interpolation": INTERPOLATION, "valid_fraction": float(valid.mean()),
            "roi_valid_fraction": polygon_valid_fraction(valid, roi), "tool": "make_rotation_pairs.py",
            "tool_version": git_info().get("commit")}


def is_zero_pair(p: dict) -> bool:
    if p.get("offset_type"):
        return p["offset_type"] == "none"
    return float(p.get("offset_mm") or 0) == 0.0 and float(p.get("offset_deg") or 0) == 0.0


def cmd_pairs(args) -> list[str]:
    written = []
    for path in args.pairs:
        ps = PairSet(Path(path))
        name = (ps.manifest.get("camera") or {}).get("calibration_file")
        calib = Path(args.calib) if args.calib else (ps.root / name if name and (ps.root / name).is_file()
                                                     else resolve_calibration(None, None))
        cal = load_calibration(calib)
        roi = (ps.manifest.get("roi") or {}).get("polygon_ref_px")
        existing = {p["pair_id"] for p in ps.manifest["pairs"]}
        new_pairs = []
        for raw, q in zip(list(ps.manifest["pairs"]), ps.pairs()):
            if not is_zero_pair(raw):
                continue
            img = cv2.imread(str(q["current_path"]), cv2.IMREAD_UNCHANGED)
            for axis, angle in levels(args):
                pair_id = f"{raw['pair_id']}_rot_{axis}{angle:g}"
                if pair_id in existing:
                    print(f"skip {pair_id}: already in {ps.root / 'pairs.json'}")
                    continue
                dR = delta_R(axis, angle)
                out, valid = rotate_image(img, cal["K"], cal["D"], dR)
                image = f"rot_{pair_id}.png"
                cv2.imwrite(str(ps.root / image), out)
                entry = {k: raw[k] for k in ("golden_image", "surface", "lighting", "print_id", "stage") if k in raw}
                entry.update(pair_id=pair_id, current_image=image, offset_mm=0.0, offset_deg=float(abs(angle)),
                             offset_type="rotation_synth",
                             synthetic=synthetic_block(axis, angle, dR, q["current_path"], valid, roi))
                if q["gt_data"] is not None:                 # same changes, boxes in golden coordinates
                    gt = {**q["gt_data"], "pair_id": pair_id, "current_image": image, "offset_mm": 0.0,
                          "offset_deg": float(abs(angle))}
                    entry["gt"] = f"gt_{pair_id}.json"
                    (ps.root / entry["gt"]).write_text(json.dumps(gt, indent=2), encoding="utf-8")
                new_pairs.append(entry)
                existing.add(pair_id)
        if new_pairs:
            bak = ps.root / "pairs.json.bak"
            if not bak.exists():
                shutil.copy2(ps.root / "pairs.json", bak)
            manifest = {**ps.manifest, "pairs": ps.manifest["pairs"] + new_pairs}
            (ps.root / "pairs.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{ps.root}: +{len(new_pairs)} rotation_synth pairs")
        written.append(str(ps.root / "pairs.json"))
    return written


def zero_offset(target) -> bool:
    return bool(target) and all(abs(float(target.get(k) or 0)) < 1e-9 for k in ("x_mm", "z_mm", "pan_deg", "tilt_deg"))


def cmd_session(args) -> list[str]:
    src = load_session(args.session, verify=not args.no_verify)
    cal = load_calibration(resolve_calibration(src, args.calib))
    out = Path(args.out_root) / f"{src.session_id}_rot"
    if out.exists():
        raise SystemExit(f"{out} exists")
    out.mkdir(parents=True)
    keep_ids = set((src.manifest.get("golden") or {}).get("frame_ids") or [])
    right = (src.manifest.get("golden") or {}).get("stereo_right_frame_id")
    if right:
        keep_ids.add(right)
    frames = []
    for f in src.frames:                                     # golden + stereo right: byte copies
        if f.frame_id in keep_ids:
            shutil.copy2(f.path, out / f.data["file"])
            frames.append(dict(f.data))
    calib_name = (src.manifest.get("camera") or {}).get("calibration_file")
    if calib_name and (src.root / calib_name).is_file():
        shutil.copy2(src.root / calib_name, out / calib_name)
    zero = [f for f in src.evaluation_frames() if zero_offset(f.get("target"))]
    if not zero:
        raise SystemExit(f"{src.session_id}: no zero-offset evaluation frame")
    for k, (axis, angle) in enumerate(levels(args)):
        dR = delta_R(axis, angle)
        for f in zero:
            img = cv2.imread(str(f.path), cv2.IMREAD_UNCHANGED)
            rotated, valid = rotate_image(img, cal["K"], cal["D"], dR)
            fid = f"{f.frame_id}_rot_{axis}{angle:g}"
            name = f"{fid}{Path(f.data['file']).suffix}"
            cv2.imwrite(str(out / name), rotated)
            target = {"x_mm": 0.0, "z_mm": 0.0, "pan_deg": angle if axis == "yaw" else 0.0,
                      "tilt_deg": angle if axis == "pitch" else 0.0}
            frames.append({**f.data, "frame_id": fid, "file": name, "sha256": sha256_file(out / name),
                           "pose_index": 1000 + k, "target": target,
                           "synthetic_rotation": synthetic_block(axis, angle, dR, f.path, valid, None)})
    manifest = {**src.manifest, "session_id": out.name, "frames": frames,
                "derived_from": {"session_id": src.session_id,
                                 "manifest_sha256": sha256_file(src.root / "manifest.json")},
                "synthetic_rotation": {"levels": [[a, ang] for a, ang in levels(args)],
                                       "target_note": "pan_deg / tilt_deg = physical camera yaw / pitch (synthetic)"}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{out}: {len(frames) - len(keep_ids)} rotated frames")
    return [str(out / "manifest.json")]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)
    for name in ("pairs", "session"):
        s = sub.add_parser(name)
        s.add_argument("--angles", default="0.5,1,2,4", help="physical camera rotations (deg)")
        s.add_argument("--axes", default="yaw,pitch")
        s.add_argument("--calib", default=None)
        s.add_argument("--log-root", default=None)
        s.add_argument("--run-id", default=None)
        if name == "pairs":
            s.add_argument("--pairs", nargs="+", required=True)
        else:
            s.add_argument("--session", required=True)
            s.add_argument("--out-root", required=True)
            s.add_argument("--no-verify", action="store_true")
    args = p.parse_args(argv)
    written = cmd_pairs(args) if args.mode == "pairs" else cmd_session(args)
    log_tool_run("E3" if args.mode == "pairs" else "E1", "make_rotation_pairs", inputs=written,
                 log_root=args.log_root, run_id=args.run_id,
                 outputs={"mode": args.mode, "levels": levels(args), "written": written})
    return 0


if __name__ == "__main__":
    sys.exit(main())
