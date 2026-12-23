#!/usr/bin/env python3
"""Exposure of the painting in one or more capture sessions, and the brightest level that does not clip (v2.3).

    python tools/experiments/check_exposure.py --sessions "data/sessions/E3.EXP/EXP_*" \
        --roi P201=data/E3/roi/P201.json P022=data/E3/roi/P022.json

Per image, inside the painting ROI (moved with the painting: the image is registered to the golden of its session):
mean gray, % clipped = pixels with at least one channel >= 250, % dark = gray <= 5. Per level (requested exposure):
the worst image. Chosen: the brightest level where EVERY image has < 0.5 % clipped, that was captured for every print
given in --roi and whose measured ExposureTime is within 1 % of the request. Exit 1 when no level qualifies.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, expand, log_tool_run  # noqa: E402

from app.experiments.session import load_session  # noqa: E402
from app.modules.change_detection.registration import roi_homography  # noqa: E402
from app.modules.change_detection.roi import load_roi, roi_mask  # noqa: E402

CLIP_LEVEL, DARK_LEVEL, MAX_CLIPPED_PCT, MEASURED_REL = 250, 5, 0.5, 0.01


def exposure_stats(img: np.ndarray, polygon) -> dict:
    px = img[roi_mask(img.shape, polygon) > 0]
    gray = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_BGR2GRAY)
    return {"mean_gray": float(gray.mean()), "clipped_pct": float((px >= CLIP_LEVEL).any(axis=1).mean() * 100),
            "dark_pct": float((gray <= DARK_LEVEL).mean() * 100)}


def session_rows(session, polygon) -> list[dict]:
    golden_ids = {f.frame_id for f in session.golden_frames()}
    ref, cam, rows = session.golden_frames()[0].load(), session.manifest["camera"], []
    for f in session.frames:
        img, poly, moved = f.load(), polygon, True
        if f.frame_id not in golden_ids:
            reg = roi_homography(img, ref, polygon, ecc=False)
            moved = reg.failure is None
            if moved:
                poly = cv2.perspectiveTransform(np.float64(polygon).reshape(-1, 1, 2),
                                                np.linalg.inv(reg.H_ref_from_cur)).reshape(-1, 2)
        meta, want = f.get("camera_metadata") or {}, float(cam["exposure_time_us"])
        got = meta.get("ExposureTime")
        rows.append({"session": session.session_id, "print": session.manifest.get("painting_id"), "frame": f.frame_id,
                     "x_mm": (f.get("target") or {}).get("x_mm"), "level_us": want, "gain": cam.get("analogue_gain"),
                     "measured_us": got, "measured_gain": meta.get("AnalogueGain"), "roi_followed": moved,
                     "exposure_ok": got is not None and abs(got - want) <= MEASURED_REL * want,
                     **exposure_stats(img, poly)})
    return rows


def choose_level(rows: list[dict], prints: set) -> tuple[list[dict], float | None]:
    """One line per (level, gain) + the brightest level that qualifies (None: no level)."""
    table = []
    for level, gain in sorted({(r["level_us"], r["gain"]) for r in rows}):
        rs = [r for r in rows if (r["level_us"], r["gain"]) == (level, gain)]
        worst, missing = max(rs, key=lambda r: r["clipped_pct"]), sorted(prints - {r["print"] for r in rs})
        why = ([f"clipped {worst['clipped_pct']:.2f} % ({worst['print']} {worst['frame']})"]
               if worst["clipped_pct"] >= MAX_CLIPPED_PCT else []) + ([f"no image of {missing}"] if missing else []) \
            + (["measured exposure is not the requested one"] if not all(r["exposure_ok"] for r in rs) else [])
        table.append({"level_us": level, "gain": gain, "n_images": len(rs), "worst_clipped_pct": worst["clipped_pct"],
                      "worst_dark_pct": max(r["dark_pct"] for r in rs), "ok": not why, "why": "; ".join(why)})
    good = [t for t in table if t["ok"]]
    return table, max(good, key=lambda t: t["level_us"] * (t["gain"] or 1.0))["level_us"] if good else None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sessions", nargs="+", required=True, help="session folders (wildcards allowed)")
    p.add_argument("--roi", nargs="+", required=True, metavar="PRINT=roi.json")
    add_log_args(p)
    args = p.parse_args(argv)
    if not all("=" in r for r in args.roi):
        raise SystemExit("--roi needs PRINT=roi.json, for example --roi P201=data/E3/roi/P201.json")
    rois = {k: load_roi(v)["polygon_ref_px"] for k, v in (r.split("=", 1) for r in args.roi)}
    rows = []
    for path in expand(args.sessions):
        s = load_session(path)
        if s.manifest.get("painting_id") not in rois:
            raise SystemExit(f"{s.session_id}: no --roi for print {s.manifest.get('painting_id')}")
        rows += session_rows(s, rois[s.manifest["painting_id"]])
    rows.sort(key=lambda r: (r["level_us"], r["print"], r["frame"]))
    print("  level(ms) print   x_mm  mean_gray  clipped%  dark%  measured(us)  gain   frame")
    for r in rows:
        print(f"{r['level_us'] / 1000:10g}  {r['print']:6s}{r['x_mm'] or 0:6g}{r['mean_gray']:11.1f}{r['clipped_pct']:10.3f}"
              f"{r['dark_pct']:7.2f}{str(r['measured_us']):>12s}  {r['measured_gain'] or 0:6.3f}  {r['frame']}"
              + ("" if r["roi_followed"] else "  [registration failed: ROI not moved]")
              + ("" if r["exposure_ok"] else "  [EXPOSURE NOT AS REQUESTED]"))
    table, best = choose_level(rows, set(rois))
    print("\nper level:")
    for t in table:
        print(f"{t['level_us'] / 1000:8g} ms, gain {t['gain']}: {t['n_images']} images, worst clipped "
              f"{t['worst_clipped_pct']:.3f} %, worst dark {t['worst_dark_pct']:.2f} % -> {'OK' if t['ok'] else 'NO: ' + t['why']}")
    print(f"\nUS={best:.0f}   # brightest level with < {MAX_CLIPPED_PCT} % clipped in every image" if best else
          "\nNo level qualifies: stop and report")
    log_tool_run("E3", "check_exposure", inputs=[str(Path(p_) / "manifest.json") for p_ in expand(args.sessions)],
                 outputs={"rows": rows, "levels": table, "chosen_us": best}, log_root=args.log_root, run_id=args.run_id)
    return 0 if best else 1


if __name__ == "__main__":
    sys.exit(main())
