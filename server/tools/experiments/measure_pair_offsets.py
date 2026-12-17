#!/usr/bin/env python3
"""K3: measured offset of every E3 pair -> ``pairs.json`` ``cita.pairs.v2``.

    python tools/experiments/measure_pair_offsets.py --pairs data/E3/test_P101 [...] \
        [--gt-odometry configs/rig/gt_odometry.yaml] [--surface glossy] [--lighting L1] [--print-id P101]

Per pair (fields ADDED to the v1 entry; ``offset_mm`` / ``offset_deg`` of v1 are kept):

* ``offset_type`` none | translation | rotation_synth | replacement. Kept if
  present; for a v1 entry: none when offset_mm = offset_deg = 0, translation
  when offset_deg = 0; anything else must be set explicitly.
* ``offset_t_mm`` [x, y, z] (camera centre of the current image in the golden
  camera frame) + ``offset_t_norm_mm``; ``offset_R_deg`` = rotvec(dR) [x, y, z]
  (FRAMES_AND_UNITS §4) + ``offset_R_norm_deg``; ``gt_source``:
  - ``board``: reference board in the golden and the current image (GT-B);
  - ``odometry``: translation pair with ``command`` {x_mm, z_mm} and
    ``--gt-odometry`` (GT-A; the board value is kept in ``offset_board``);
  - ``synthetic``: rotation_synth pair, exact rotation from its ``synthetic``
    block (make_rotation_pairs.py, K14);
  - ``none``: no measurement (``gt_status`` says why).
* ``surface`` (matte | glossy | framed), ``lighting``, ``print_id``: pair value,
  else pair-set value, else the CLI default; ``stage`` from the pair GT file.

``pairs.json`` is rewritten in place; the previous file is kept as
``pairs.json.bak`` (once: an existing .bak is never overwritten).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_common_args, load_calibration, log_tool_run, resolve_calibration, setup  # noqa: E402
from _pairs import PAIRS_SCHEMA_V2, PairSet  # noqa: E402
from eval_pose import leaked_sessions, load_gt_odometry  # noqa: E402

from app.experiments.trial_log import git_info  # noqa: E402
from app.modules.artifact_pose.motion import camera_center_in_golden  # noqa: E402
from app.modules.ground_truth.reference_board import BoardSpec, detect_reference_board, relative_motion_gt  # noqa: E402

OFFSET_TYPES = ("none", "translation", "rotation_synth", "replacement")
SURFACES = ("matte", "glossy", "framed")


def offset_from_motion(dT: np.ndarray) -> dict:
    """c (mm) and rotvec(dR) (deg). scipy's log map: cv2.Rodrigues is 0 below ~1e-5 rad."""
    t = camera_center_in_golden(dT) * 1000.0
    r = np.degrees(Rotation.from_matrix(dT[:3, :3]).as_rotvec())
    return {"t_mm": t.tolist(), "R_deg": r.tolist()}


def offset_from_board(T_cb_golden, T_cb_current) -> dict:
    return offset_from_motion(relative_motion_gt(T_cb_golden, T_cb_current))


def offset_from_odometry(command: dict, model: dict) -> dict:
    c = float(command["x_mm"]) * np.asarray(model["a_x"]) + float(command["z_mm"]) * np.asarray(model["a_z"])
    return {"t_mm": c.tolist(), "R_deg": [0.0, 0.0, 0.0]}


def infer_offset_type(pair: dict) -> str:
    if pair.get("offset_type"):
        if pair["offset_type"] not in OFFSET_TYPES:
            raise ValueError(f"{pair['pair_id']}: offset_type {pair['offset_type']!r} not in {OFFSET_TYPES}")
        return pair["offset_type"]
    mm, deg = pair.get("offset_mm"), pair.get("offset_deg")
    if mm is not None and deg is not None and float(deg) == 0.0:
        return "none" if float(mm) == 0.0 else "translation"
    raise ValueError(f"{pair['pair_id']}: set offset_type (none|translation|rotation_synth|replacement) in pairs.json")


def measure_set(ps: PairSet, *, K, D, spec: BoardSpec, model: dict | None, defaults: dict) -> tuple[list, list]:
    """Updated pair entries of one pair set + warnings."""
    warnings, dets = [], {}

    def board(path: Path) -> dict:
        if path not in dets:
            img = cv2.imread(str(path))
            dets[path] = detect_reference_board(img, K, D, spec) if img is not None else {"ok": False,
                                                                                        "reason": "unreadable"}
        return dets[path]

    out = []
    for raw, q in zip(ps.manifest["pairs"], ps.pairs()):
        p = dict(raw)
        p["offset_type"] = infer_offset_type(p)
        for key in ("surface", "lighting", "print_id"):
            p[key] = p.get(key) or ps.manifest.get(key) or defaults.get(key)
        if p["surface"] is not None and p["surface"] not in SURFACES:
            raise ValueError(f"{p['pair_id']}: surface {p['surface']!r} not in {SURFACES}")
        if q["gt_data"] is not None and q["gt_data"].get("stage") is not None:
            p["stage"] = q["gt_data"]["stage"]
        measured, source, status = None, "none", None
        if p["offset_type"] == "rotation_synth":
            syn = p.get("synthetic") or {}
            if syn.get("rotvec_deg") is not None:
                measured = {"t_mm": [0.0, 0.0, 0.0], "R_deg": [float(v) for v in syn["rotvec_deg"]]}
                source = "synthetic"
            else:
                status = "rotation_synth pair without synthetic.rotvec_deg"
        else:
            dg, dc = board(q["golden_path"]), board(q["current_path"])
            if dg.get("ok") and dc.get("ok"):
                p["offset_board"] = offset_from_board(dg["T_cb"], dc["T_cb"])
                measured, source = p["offset_board"], "board"
            else:
                status = f"board: golden {dg.get('reason')}, current {dc.get('reason')}"
            if p["offset_type"] == "translation" and model is not None and p.get("command"):
                measured, source, status = offset_from_odometry(p["command"], model), "odometry", None
        if measured is None:
            warnings.append(f"{p['pair_id']}: no measured offset ({status})")
            p.update(offset_t_mm=None, offset_t_norm_mm=None, offset_R_deg=None, offset_R_norm_deg=None)
        else:
            p.update(offset_t_mm=measured["t_mm"], offset_t_norm_mm=float(np.linalg.norm(measured["t_mm"])),
                     offset_R_deg=measured["R_deg"], offset_R_norm_deg=float(np.linalg.norm(measured["R_deg"])))
        p["gt_source"] = source
        if status:
            p["gt_status"] = status
        else:
            p.pop("gt_status", None)
        out.append(p)
    return out, warnings


def write_v2(ps: PairSet, pairs: list[dict], info: dict) -> Path:
    path = ps.root / "pairs.json"
    bak = ps.root / "pairs.json.bak"
    if not bak.exists():
        shutil.copy2(path, bak)
    manifest = {**ps.manifest, "schema": PAIRS_SCHEMA_V2, "pairs": pairs, "offsets": info}
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pairs", nargs="+", required=True, help="pair-set directories (pairs.json v1 or v2)")
    parser.add_argument("--gt-odometry", default=None, help="GT-A model for translation pairs with a command")
    parser.add_argument("--surface", choices=SURFACES, default=None)
    parser.add_argument("--lighting", default=None)
    parser.add_argument("--print-id", default=None)
    add_common_args(parser)
    args = parser.parse_args(argv)
    base, seed, _ = setup(args)
    spec = BoardSpec.from_profile(base.ground_truth.board)
    model = load_gt_odometry(args.gt_odometry) if args.gt_odometry else None
    defaults = {"surface": args.surface, "lighting": args.lighting, "print_id": args.print_id}
    written, n_warn = [], 0
    for path in args.pairs:
        ps = PairSet(Path(path))
        if model is not None:
            leaked = leaked_sessions(model, [{"input": {"session_id": ps.session_id}}])
            if leaked:
                print(f"Refusing {args.gt_odometry}: fitted on {leaked}", file=sys.stderr)
                return 2
        name = (ps.manifest.get("camera") or {}).get("calibration_file")
        own = ps.root / name if name else None
        cal = load_calibration(Path(args.calib) if args.calib else own if own and own.is_file()
                               else resolve_calibration(None, None))
        pairs, warnings = measure_set(ps, K=cal["K"], D=cal["D"], spec=spec, model=model, defaults=defaults)
        info = {"tool": "measure_pair_offsets.py", "tool_version": git_info().get("commit"),
                "t_measured": datetime.now(timezone.utc).isoformat(), "calibration_sha256": cal["sha256"],
                "board": base.ground_truth.board.__dict__,
                "gt_odometry": None if model is None else {"file": model["_path"], "sha256": model["_sha256"]},
                "warnings": warnings}
        written.append(str(write_v2(ps, pairs, info)))
        n_warn += len(warnings)
        for w in warnings:
            print(f"WARNING: {w}", file=sys.stderr)
        for p in pairs:
            print(f"{p['pair_id']:28s} {p['offset_type']:14s} {p['gt_source']:9s} "
                  f"t={p['offset_t_norm_mm'] if p['offset_t_norm_mm'] is None else round(p['offset_t_norm_mm'], 3)} mm "
                  f"R={p['offset_R_norm_deg'] if p['offset_R_norm_deg'] is None else round(p['offset_R_norm_deg'], 4)} deg")
    log_tool_run("E3", "measure_pair_offsets", inputs=written, log_root=args.log_root, run_id=args.run_id, seed=seed,
                 outputs={"pairs": written, "n_warnings": n_warn,
                          "gt_odometry": None if model is None else model["_sha256"]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
