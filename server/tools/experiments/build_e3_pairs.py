#!/usr/bin/env python3
"""E3 (protocol v2.3): capture sessions of ONE print -> pair set (``pairs.json`` cita.pairs.v2 + GT cita.change_gt.v1).

    # 1) undamaged stage, right after the capture; --g1 prints the registration gate G1
    python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z \
        --roi data/E3/roi/P021.json --surface matte --out data/E3/val_P021 --g1
    # 2) damaged stage: an S1 image aligned to the golden, to read the damage boxes in any image tool
    python tools/experiments/build_e3_pairs.py --s0 ... --s1 data/sessions/E3/P021_S1_X data/sessions/E3/P021_S1_Z \
        --roi ... --surface matte --export-label data/E3/label/P021.png
    # 3) both stages with the boxes
    python tools/experiments/build_e3_pairs.py --s0 ... --s1 ... --roi ... --surface matte \
        --damage data/E3/label/P021_final.csv --out data/E3/val_P021 --force
    # E2 mini (PLAN 17.10): rig lifted off and put back by hand after S1, one ``manual`` session per re-placement
    python tools/experiments/build_e3_pairs.py --s0 ... --manual "data/sessions/E3/P012_R*" --roi ... --surface matte \
        --damage data/E3/label/P012_final.csv --out data/E3/e2mini_P012

Golden = first golden frame of the FIRST --s0 session, for S0 and S1. Every ``grid`` frame is one pair with
``command`` = {x_mm, z_mm} of its target (0, 0 -> offset_type none, else translation). The images are not copied
or re-encoded: the pair set points to the session files. Damage CSV: header ``x1,y1,x2,y2,type,size_mm``, golden pixels.
Refused: ROI without --size-mm; sessions with a different print, lighting, split, exposure, gain, AWB, focus or image
size; a dry run; a changed image file (sha256); two frames with the same position (or label) and repetition.
With --manual the set holds ONLY the manual frames, damaged stage, ``offset_type`` replacement: no command, offset unknown
until measure_pair_offsets.py reads the reference board. --no-damage instead of --damage: --s0 is a NEW golden of the already
damaged print (put back on the easel), so nothing changed and the GT is empty.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, expand, log_tool_run  # noqa: E402
from _pairs import PAIRS_SCHEMA_V2, PairSet  # noqa: E402

from app.experiments.profiles import load_profile  # noqa: E402
from app.experiments.session import Session, load_session  # noqa: E402
from app.experiments.trial_log import git_info, sha256_file  # noqa: E402
from app.modules.change_detection.registration import ecc_identity, legacy_whole_frame, roi_homography  # noqa: E402
from app.modules.change_detection.roi import load_roi, point_in_polygon, px_per_mm  # noqa: E402

CAMERA_KEYS = ("width", "height", "exposure_time_us", "analogue_gain", "colour_gains", "lens_position")
SAME_REL = 0.01          # requested and measured values may differ by 1 % between sessions
G1_MIN_RATE = 0.95


def _same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    return bool(np.allclose(np.atleast_1d(a), np.atleast_1d(b), rtol=SAME_REL, atol=1e-9))


def load_stage(paths: list[str], manual: bool = False) -> list[Session]:
    out = [load_session(p, verify=True) for p in paths]
    for s in out:
        if s.manifest.get("dry_run"):
            raise SystemExit(f"{s.session_id}: dry run, not a capture")
        if manual != all(f.role == "manual" for f in s.frames):
            raise SystemExit(f"{s.session_id}: --manual takes the sessions of the manual command, --s0 and --s1 the others")
    return out


def check_sessions(sessions: list[Session], given: dict) -> dict:
    """The fields every session must share: {print_id, lighting, split}; SystemExit on any difference."""
    first, bad = sessions[0].manifest, []
    meta = {"print_id": first.get("painting_id"), "lighting": first.get("lighting"), "split": first.get("split")}
    for key, value in given.items():
        if value is not None and value != meta[key]:
            bad.append(f"--{key.replace('_', '-')} {value}, but {sessions[0].session_id} says {meta[key]}")
    if meta["split"] not in ("val", "test"):
        bad.append(f"split {meta['split']!r}: must be val or test")
    lead = lambda s: s.golden_frames() or [f for f in s.frames if f.role == "manual"]  # noqa: E731  (manual: no golden)
    measured = lambda s: lead(s)[0].get("camera_metadata") or {}  # noqa: E731
    for s in sessions:
        if not lead(s):
            raise SystemExit(f"{s.session_id}: no golden frame")
        m, cam = s.manifest, s.manifest.get("camera") or {}
        for name, a, b in (("print", m.get("painting_id"), meta["print_id"]), ("lighting", m.get("lighting"), meta["lighting"]),
                           ("split", m.get("split"), meta["split"])):
            if a != b:
                bad.append(f"{s.session_id}: {name} {a} != {b}")
        for k in CAMERA_KEYS:
            if not _same(cam.get(k), first["camera"].get(k)):
                bad.append(f"{s.session_id}: camera {k} {cam.get(k)} != {first['camera'].get(k)}")
        for k in ("ExposureTime", "AnalogueGain"):
            if not _same(measured(s).get(k), measured(sessions[0]).get(k)):
                bad.append(f"{s.session_id}: measured {k} {measured(s).get(k)} != {measured(sessions[0]).get(k)}")
    if bad:
        raise SystemExit("Refused, the sessions do not belong together:\n  " + "\n  ".join(bad))
    return meta


def load_damage(path: str, roi: dict) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"{path}: no damage box")
    out = []
    for i, r in enumerate(rows, 2):
        try:
            box = [float(r[k]) for k in ("x1", "y1", "x2", "y2")]
            size, kind = float(r["size_mm"]), r["type"].strip()
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise SystemExit(f"{path} line {i}: needs x1,y1,x2,y2,type,size_mm as numbers ({exc!r})") from exc
        if not (box[0] < box[2] and box[1] < box[3] and size > 0 and kind and math.isfinite(sum(box) + size)):
            raise SystemExit(f"{path} line {i}: needs x1 < x2, y1 < y2, size_mm > 0 and a type")
        if not point_in_polygon([[(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]], roi["polygon_ref_px"])[0]:
            raise SystemExit(f"{path} line {i}: the box centre is outside the painting ROI (golden pixels expected)")
        out.append({"class": kind, "bbox_ref_xyxy": box, "size_mm": size, "log_ref": f"{Path(path).name}#{i}"})
    return out


def build(stages: dict[int, list[Session]], roi: dict, meta: dict, surface: str, changes: list, out: Path,
          manual: bool = False) -> Path:
    def ref(path: Path) -> str:
        try:
            return Path(os.path.relpath(path.resolve(), out.resolve())).as_posix()
        except ValueError:                                  # another drive (Windows)
            return path.resolve().as_posix()
    golden = stages[0][0].golden_frames()[0]
    pairs, seen = [], set()
    out.mkdir(parents=True, exist_ok=True)
    for stage, sessions in stages.items():
        if manual and stage == 0:                           # S0 only gives the golden
            continue
        gt = f"gt_S{stage}.json"
        (out / gt).write_text(json.dumps({"schema": "cita.change_gt.v1", "print_id": meta["print_id"], "split": meta["split"],
                                          "stage": stage, "changes": changes if stage else []}, indent=2), encoding="utf-8")
        for s in sessions:
            for f in s.evaluation_frames():
                if f.role != ("manual" if manual else "grid"):
                    continue
                if manual:
                    pid = f"{meta['print_id']}_{f.get('label')}_r{f.get('rep')}"
                    offset = {"offset_type": "replacement", "trial": f.get("label"), "offset_mm": None, "offset_deg": None}
                else:
                    x, z = float(f.get("target")["x_mm"]), float(f.get("target")["z_mm"])
                    pid = f"{meta['print_id']}_S{stage}_x{x:g}_z{z:g}_r{f.get('rep')}"
                    offset = {"offset_type": "none" if x == z == 0 else "translation", "command": {"x_mm": x, "z_mm": z},
                              "offset_mm": math.hypot(x, z), "offset_deg": 0.0}
                if pid in seen:
                    raise SystemExit(f"{pid} twice (session {s.session_id}): give each position or label in one session only")
                seen.add(pid)
                pairs.append({"pair_id": pid, "golden_image": ref(golden.path), "current_image": ref(f.path), "gt": gt,
                              **offset, "stage": stage, "rep": f.get("rep"),
                              "surface": surface, "lighting": meta["lighting"], "print_id": meta["print_id"],
                              "session": s.session_id, "frame_id": f.frame_id})
    manifest = {"schema": PAIRS_SCHEMA_V2, "session_id": f"{'E2mini' if manual else 'E3'}_{meta['split']}_{meta['print_id']}",
                "experiment": "E2mini" if manual else "E3",
                "surface": surface, **meta, "camera": stages[0][0].manifest["camera"], "px_per_mm": px_per_mm(roi),
                "roi": {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in roi.items()},
                "golden": {"session": stages[0][0].session_id, "frame_id": golden.frame_id, "sha256": golden.get("sha256")},
                "sources": [{"stage": st, "session": s.session_id, "manifest_sha256": sha256_file(s.root / "manifest.json")}
                            for st, ss in stages.items() for s in ss],
                "built": {"tool": "build_e3_pairs.py", "tool_version": git_info().get("commit"),
                          "t": datetime.now(timezone.utc).isoformat(timespec="seconds")}, "pairs": pairs}
    path = out / "pairs.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def gate_g1(ps: PairSet) -> dict:
    """Share of the S0 frames each pipeline can register (no threshold needed): P2, PN by the v2.3 rule, P0 = legacy
    alignment that did not fall back to a resize."""
    poly, cfg = ps.roi()["polygon_ref_px"], {c: load_profile(c).inspection for c in ("P2", "PN")}
    count: dict = {}
    for q in (q for q in ps.pairs() if q["stage"] == 0):
        ref, cur = cv2.imread(str(q["golden_path"])), cv2.imread(str(q["current_path"]))
        cv2.setRNGSeed(2027)
        ecc = lambda c: dict(levels=c.ecc.levels, max_iter=c.ecc.max_iter, eps=c.ecc.eps, erode_px=c.roi_erode_px,  # noqa: E731
                             max_side_px=c.ecc.max_side_px)
        ok = {"P2": roi_homography(cur, ref, poly, ecc=False, erode_px=cfg["P2"].roi_erode_px).failure is None,
              "PN": ecc_identity(cur, ref, poly, **ecc(cfg["PN"])).failure is None,
              "P0": legacy_whole_frame(cur, ref).quality != "resize_fallback"}
        cell = count.setdefault((q["command"]["x_mm"], q["command"]["z_mm"]), {"n": 0, "P2": 0, "PN": 0, "P0": 0})
        cell["n"] += 1
        for c, v in ok.items():
            cell[c] += int(v)
    total = {k: sum(c[k] for c in count.values()) for k in ("n", "P2", "PN", "P0")}
    print(f"G1 {ps.manifest['print_id']} (S0), registered frames:\n  x_mm  z_mm   n  P2  PN  P0")
    for (x, z), c in sorted(count.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        print(f"{x:6g}{z:6g}{c['n']:4d}{c['P2']:4d}{c['PN']:4d}{c['P0']:4d}")
    rate = {c: total[c] / total["n"] for c in ("P2", "PN", "P0")}
    passed = rate["P2"] >= G1_MIN_RATE
    print("  total " + ", ".join(f"{c} {total[c]}/{total['n']} = {rate[c]:.1%}" for c in rate)
          + f"\n  G1 (P2 >= {G1_MIN_RATE:.0%} on this print): {'PASS' if passed else 'FAIL - do not damage the print, report'}")
    return {"n": total["n"], "rate": rate, "passed": passed}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--s0", nargs="+", required=True, help="session folder(s) of the undamaged stage; the first gives the golden")
    p.add_argument("--s1", nargs="+", default=[], help="session folder(s) of the damaged stage")
    p.add_argument("--manual", nargs="+", default=[], help="E2 mini: manual sessions after S1 (globs), one label per re-placement")
    p.add_argument("--roi", required=True, help="roi.json on the golden (define_roi.py ... --size-mm)")
    p.add_argument("--surface", required=True, choices=("matte", "glossy"))
    p.add_argument("--lighting", default=None, help="checked against the manifests")
    p.add_argument("--print-id", default=None, help="checked against the manifests")
    p.add_argument("--split", default=None, choices=("val", "test"), help="checked against the manifests")
    p.add_argument("--damage", default=None, help="CSV x1,y1,x2,y2,type,size_mm in golden pixels (needed with --s1 / --manual)")
    p.add_argument("--no-damage", action="store_true", help="with --manual: golden retaken after the damage, empty GT")
    p.add_argument("--export-label", default=None, metavar="PNG", help="write one aligned S1 image (offset 0) and stop")
    p.add_argument("--out", default=None, help="pair-set folder")
    p.add_argument("--force", action="store_true", help="replace an existing pair set")
    p.add_argument("--g1", action="store_true", help="registration rate of P2 / PN / P0 on S0; exit 1 when P2 < 95 %%")
    add_log_args(p)
    args = p.parse_args(argv)
    if not Path(args.roi).is_file():
        raise SystemExit(f"No ROI file {args.roi}: make it with define_roi.py --polygon ... --size-mm W,H")
    roi = load_roi(args.roi)
    if not roi.get("size_mm") or not px_per_mm(roi):
        raise SystemExit(f"{args.roi}: no size in mm (define_roi.py --size-mm W,H)")
    if args.manual and (args.s1 or args.g1 or args.export_label):
        raise SystemExit("--manual makes a set of its own: no --s1, --g1 or --export-label")
    if args.no_damage and (args.damage or not args.manual):
        raise SystemExit("--no-damage goes with --manual and without --damage")
    s1 = expand(args.manual) or args.s1
    stages = {0: load_stage(args.s0), **({1: load_stage(s1, bool(args.manual))} if s1 else {})}
    meta = check_sessions([s for ss in stages.values() for s in ss],
                          {"print_id": args.print_id, "lighting": args.lighting, "split": args.split})
    golden = stages[0][0].golden_frames()[0].load()
    size = (golden.shape[1], golden.shape[0])
    cam = stages[0][0].manifest["camera"]
    if size != (cam["width"], cam["height"]) or roi["polygon_ref_px"].min() < 0 or (roi["polygon_ref_px"] > size).any():
        raise SystemExit(f"Golden image {size}: must match the manifest {cam['width']}x{cam['height']} and contain the ROI")
    if args.export_label:
        frame = next((f for s in stages.get(1, []) for f in s.evaluation_frames()
                      if f.role == "grid" and f.get("target")["x_mm"] == f.get("target")["z_mm"] == 0), None)
        if frame is None:
            raise SystemExit("--export-label needs --s1 with a grid frame at x = z = 0")
        reg = roi_homography(frame.load(), golden, roi["polygon_ref_px"])
        if reg.failure:
            raise SystemExit(f"{frame.path}: registration failed ({reg.failure}), no label image")
        Path(args.export_label).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(args.export_label, reg.aligned)
        print(f"{frame.path.name} aligned to the golden -> {args.export_label}\nRead the boxes in pixels of this image; "
              "CSV header: x1,y1,x2,y2,type,size_mm")
        return 0
    if not args.out:
        raise SystemExit("give --out (or --export-label)")
    if bool(s1) != bool(args.damage or args.no_damage):
        raise SystemExit("--s1 (or --manual) and --damage go together (boxes: use --export-label first)")
    out = Path(args.out)
    if (out / "pairs.json").exists() and not args.force:
        raise SystemExit(f"{out / 'pairs.json'} exists; pass --force to replace it")
    (out / "pairs.json.bak").unlink(missing_ok=True)         # copy made by measure_pair_offsets for the old set
    path = build(stages, roi, meta, args.surface, load_damage(args.damage, roi) if args.damage else [], out,
                 manual=bool(args.manual))
    ps = PairSet(path)
    n = [sum(q["stage"] == k for q in ps.pairs()) for k in (0, 1)]
    trials = f"{len({q['trial'] for q in ps.pairs()})} re-placements, " if args.manual else ""
    print(f"{ps.session_id}: {trials}{n[0]} pairs S0, {n[1]} pairs S1, {ps.manifest['px_per_mm']:.3f} px/mm -> {path}")
    g1 = gate_g1(ps) if args.g1 else None
    log_tool_run("E3", "build_e3_pairs", inputs=[str(s.root / "manifest.json") for ss in stages.values() for s in ss] + [args.roi],
                 log_root=args.log_root, run_id=args.run_id, outputs={"pairs": str(path), "n_s0": n[0], "n_s1": n[1], "g1": g1})
    return 0 if g1 is None or g1["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
