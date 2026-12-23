#!/usr/bin/env python3
"""E3, protocol v2.3: H2b (glossy - matte tolerance slope) and H3 (P2 against PN). The independent unit is the PRINT.

    python tools/experiments/eval_e3_prints.py --logs "logs/experiments/E3/test.jsonl" --pairs data/E3/test_P* \
        --pairing P101:P102,P103:P104 --out results/E3/prints          # MATTE:GLOSSY, one entry per painting

Frames of one position are reduced first (median of image_score, mean of the rates), then the positions of a print.
* H2b, stage S0: slope of image_score against the slider displacement (mm), X (primary) and Z apart, per print; per
  painting pair glossy - matte on the positions BOTH prints have. Exact one-sided sign-flip test over the pairs
  (alternative: glossy steeper); with n pairs the smallest attainable p is 1 / 2^n, above 0.05 -> descriptive only.
* H3: failure rate, false alarms on S0 counted twice ((i) failed frames left out, (ii) failed frame = false alarm),
  recall and region F1 on S1 (failed frame = every damage missed); number of prints where P2 beats PN. No p-value.
  P0 (legacy Otsu threshold, whole frame) is a descriptive reference: only regions centred in the painting ROI count,
  resize fallback = failed, and its image_score (another definition) is not reported.
Displacement = commanded mm, or the caliper-scaled value when measure_pair_offsets.py wrote it (gt_source odometry).
Writes <out>.json and <out>.csv (one line per print x pipeline x stage x position; figure: make_figures.py --e3-prints).

--e2-mini (PLAN 17.10, exploratory, no test): pair sets of ``build_e3_pairs.py --manual``, rig put back by hand. Per print and
pipeline: failure rate, false alarms (>= 1 region outside every damage box; (i) and (ii) as above), recall, and the
offset of the re-placements read from the reference board, which may be wrong by about 3 mm.
"""
from __future__ import annotations

import argparse
import csv
import sys
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, expand, log_tool_run, output_file, write_json  # noqa: E402
from _pairs import PairSet  # noqa: E402
from eval_change import inside_gt, is_failed, match  # noqa: E402

from app.experiments.trial_log import read_jsonl  # noqa: E402
from app.modules.change_detection.registration import REGISTRATION_VERSION  # noqa: E402
from app.modules.change_detection.roi import point_in_polygon  # noqa: E402

CODES, ALPHA = ("P2", "PN", "P0"), 0.05
CSV_KEYS = ["print_id", "surface", "pipeline", "stage", "x_mm", "z_mm", "d_mm", "n", "n_failed", "image_score",
            "fa_drop", "fa_failed", "regions_per_image", "tp", "fp", "fn"]
E2_KEYS = ["print_id", "surface", "pipeline", "trial", "n", "n_failed", "fa_drop", "fa_failed", "regions_per_image", "tp", "fn",
           "offset_mm", "offset_deg"]
E2_NOTE = "Độ lệch đo theo bảng GT, có thể sai tới khoảng 3 mm. E2 mini: thăm dò, chỉ mô tả, không kiểm định."
METRICS = {"failure_rate": -1, "fa_drop": -1, "fa_failed": -1, "recall": 1, "f1": 1}        # sign: +1 = higher is better


def mean(values) -> float | None:
    v = [x for x in values if x is not None]
    return float(np.mean(v)) if v else None


def load_frames(logs: list[str], pair_dirs: list[str], e2: bool = False) -> list[dict]:
    sets = [PairSet(Path(p)) for p in pair_dirs]
    if len({s.split for s in sets}) > 1:
        raise SystemExit("val and test pair sets must not be mixed")
    if len({(s.manifest.get("camera") or {}).get("exposure_time_us") for s in sets}) > 1:
        raise SystemExit("the pair sets were captured with different exposures: protocol v2.3 uses ONE level")
    pairs = {q["pair_id"]: (q, s) for s in sets for q in s.pairs()}
    if {q.get("offset_type") == "replacement" for q, _ in pairs.values()} != {e2}:
        raise SystemExit("re-placement pair sets (E2 mini) are evaluated alone, with --e2-mini; the E3 sets without it")
    frames: dict = {}
    for r in (r for f in expand(logs) for r in read_jsonl(f)):
        code, pid, out = r.get("arm"), (r.get("input") or {}).get("pair_id"), r.get("output") or {}
        if r.get("record_type") == "tool" or code not in CODES or pid not in pairs:
            continue
        if (code, pid) in frames:
            raise SystemExit(f"{code} {pid}: two records, give the log of one replay only")
        if out and out.get("registration_version") != REGISTRATION_VERSION:
            raise SystemExit(f"{code} {pid}: replayed before {REGISTRATION_VERSION}, run replay_change.py again")
        q, s = pairs[pid]
        failed, regions, gts = is_failed(r), out.get("regions") or [], q["gt_data"]["changes"]
        if code == "P0" and regions:
            b = np.array([x["bbox_ref_xyxy"] for x in regions], float)
            keep = point_in_polygon((b[:, :2] + b[:, 2:]) / 2, s.roi()["polygon_ref_px"])
            regions = [x for x, k in zip(regions, keep) if k]
        regions = [] if failed else regions
        x, z = (None, None) if e2 else (float(q["command"]["x_mm"]), float(q["command"]["z_mm"]))
        tp = len(match(regions, gts))
        n_out = sum(not inside_gt(b["bbox_ref_xyxy"], gts) for b in regions)
        frames[code, pid] = {
            "print_id": q["print_id"], "surface": q["surface"], "pipeline": code, "stage": q["stage"], "x_mm": x, "z_mm": z,
            "trial": q.get("trial"), "offset_mm": q.get("offset_t_norm_mm"), "offset_deg": q.get("offset_R_norm_deg"),
            "d_mm": None if e2 else q["offset_t_norm_mm"] if q.get("gt_source") == "odometry" else abs(x) + abs(z) if not x * z else None,
            "failed": failed, "score": None if failed or code == "P0" else out.get("image_score"),
            "n_regions": n_out if e2 else len(regions), "tp": tp, "fp": len(regions) - tp, "fn": len(gts) - tp}
    missing = [(c, p) for c in sorted({c for c, _ in frames}) for p in pairs if (c, p) not in frames]
    if missing or not frames:
        raise SystemExit(f"{len(missing)} pairs have no record, for example {missing[:3]}: replay every pair set")
    return list(frames.values())


def by_position(frames: list[dict]) -> list[dict]:
    """One row per (print, pipeline, stage, position)."""
    keys = ("print_id", "surface", "pipeline", "stage", "x_mm", "z_mm", "d_mm")
    groups: dict = {}
    for f in frames:
        groups.setdefault(tuple(f[k] for k in keys), []).append(f)
    rows = []
    for key, fs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][2], kv[0][3], kv[0][5], kv[0][4])):
        ok = [f for f in fs if not f["failed"]]
        scores, alarm = [f["score"] for f in ok if f["score"] is not None], [float(f["n_regions"] > 0) for f in ok]
        rows.append({**dict(zip(keys, key)), "n": len(fs), "n_failed": len(fs) - len(ok),
                     "image_score": float(np.median(scores)) if scores else None, "fa_drop": mean(alarm),
                     "fa_failed": mean(alarm + [1.0] * (len(fs) - len(ok))), "regions_per_image": mean(f["n_regions"] for f in ok),
                     **{k: sum(f[k] for f in fs) for k in ("tp", "fp", "fn")}})
    return rows


def curve(rows: list[dict], print_id: str, code: str, axis: str) -> dict:
    """{(x, z): (d_mm, median score)} of S0 along one axis; positions whose frames all failed are absent."""
    other = "z_mm" if axis == "X" else "x_mm"
    return {(r["x_mm"], r["z_mm"]): (r["d_mm"], r["image_score"]) for r in rows
            if (r["print_id"], r["pipeline"], r["stage"]) == (print_id, code, 0) and r[other] == 0
            and r["image_score"] is not None}


def slope(points: list[tuple[float, float]]) -> float | None:
    """Least-squares slope of score against mm; None below three different displacements."""
    if len({d for d, _ in points}) < 3:
        return None
    return float(np.polyfit(*np.array(points, float).T, 1)[0])


def sign_flip_p(diffs: list[float]) -> tuple[float | None, float | None]:
    """Exact one-sided sign-flip test of mean(diffs) > 0: (p, smallest attainable p)."""
    if not diffs:
        return None, None
    d = np.asarray(diffs, float)
    sums = np.array([np.dot(s, d) for s in product((1.0, -1.0), repeat=len(d))])
    return float(np.mean(sums >= d.sum() - 1e-12 * np.abs(d).sum())), 0.5 ** len(d)


def h2b(rows: list[dict], pairing: list[tuple[str, str]], code: str, axis: str) -> dict:
    pairs = []
    for matte, glossy in pairing:
        cm, cg = curve(rows, matte, code, axis), curve(rows, glossy, code, axis)
        common = sorted(set(cm) & set(cg))
        sm, sg = slope([cm[p] for p in common]), slope([cg[p] for p in common])
        pairs.append({"matte": matte, "glossy": glossy, "slope_matte": sm, "slope_glossy": sg, "n_positions": len(common),
                      "positions_lost": sorted(set(cm) ^ set(cg)), "diff": None if sm is None or sg is None else sg - sm})
    diffs = [p["diff"] for p in pairs if p["diff"] is not None]
    p, p_min = sign_flip_p(diffs)
    return {"pipeline": code, "axis": axis, "primary": code == "P2" and axis == "X", "unit": "image_score per mm",
            "pairs": pairs, "n_pairs": len(diffs), "median_diff": float(np.median(diffs)) if diffs else None,
            "n_glossy_steeper": sum(d > 1e-12 for d in diffs), "p_one_sided": p, "p_min_attainable": p_min,
            "descriptive_only": p_min is None or p_min > ALPHA}


def print_metrics(rows: list[dict], print_id: str, code: str) -> dict:
    mine = [r for r in rows if (r["print_id"], r["pipeline"]) == (print_id, code)]
    s0, s1 = [r for r in mine if r["stage"] == 0], [r for r in mine if r["stage"] == 1]
    tp, fp, fn = (sum(r[k] for r in s1) for k in ("tp", "fp", "fn"))
    return {"print_id": print_id, "surface": mine[0]["surface"], "pipeline": code, "n_frames": sum(r["n"] for r in mine),
            "n_failed": sum(r["n_failed"] for r in mine), "failure_rate": sum(r["n_failed"] for r in mine) / sum(r["n"] for r in mine),
            **{k: mean(r[k] for r in s0) for k in ("fa_drop", "fa_failed", "regions_per_image")},
            "recall": tp / (tp + fn) if tp + fn else None, "f1": 2 * tp / (2 * tp + fp + fn) if tp + fn else None,
            **{f"slope_{a}": slope(list(curve(rows, print_id, code, a).values())) for a in ("X", "Z")}}


def h3(prints: list[dict]) -> dict:
    by, out = {(p["print_id"], p["pipeline"]): p for p in prints}, {}
    for m, sign in METRICS.items():
        d = [sign * (by[i, "P2"][m] - by[i, "PN"][m]) for i in sorted({p["print_id"] for p in prints})
             if all(by.get((i, c), {}).get(m) is not None for c in ("P2", "PN"))]
        out[m] = {"n_prints": len(d), "p2_better": sum(x > 1e-12 for x in d), "pn_better": sum(x < -1e-12 for x in d),
                  "median_advantage_p2": float(np.median(d)) if d else None}
    side = {m: int(np.sign(out[m]["p2_better"] - out[m]["pn_better"])) for m in ("fa_drop", "fa_failed")}
    out["warning"] = None if side["fa_drop"] == side["fa_failed"] else (
        "the two false-alarm counts disagree on P2 against PN (failed frames left out / counted as false alarms): report both")
    return out


def e2_mini(frames: list[dict]) -> tuple[list[dict], list[dict]]:
    """(one row per print x pipeline x re-placement, one summary per print x pipeline). Descriptive only."""
    groups: dict = {}
    for f in frames:
        groups.setdefault((CODES.index(f["pipeline"]), f["print_id"], f["trial"]), []).append(f)
    med = lambda v: float(np.median(v)) if v else None  # noqa: E731
    known = lambda fs, k: [f[k] for f in fs if f[k] is not None]  # noqa: E731
    trials = [{**by_position(fs)[0], "trial": t, **{k: med(known(fs, k)) for k in ("offset_mm", "offset_deg")}}
              for (_, _, t), fs in sorted(groups.items())]
    out = []
    for code, pid in dict.fromkeys((t["pipeline"], t["print_id"]) for t in trials):
        ts = [t for t in trials if (t["pipeline"], t["print_id"]) == (code, pid)]
        n, bad, tp, fn = (sum(t[k] for t in ts) for k in ("n", "n_failed", "tp", "fn"))
        spread = {k: {"median": med(v), "min": min(v, default=None), "max": max(v, default=None), "n": len(v)}
                  for k in ("offset_mm", "offset_deg") for v in [known(ts, k)]}
        out.append({"print_id": pid, "surface": ts[0]["surface"], "pipeline": code, "n_trials": len(ts), "n_frames": n,
                    "n_failed": bad, "failure_rate": bad / n, "recall": tp / (tp + fn) if tp + fn else None,
                    **{k: mean(t[k] for t in ts) for k in ("fa_drop", "fa_failed", "regions_per_image")}, **spread})
    return trials, out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--logs", nargs="+", required=True, help="replay_change.py logs (P2, PN, P0)")
    p.add_argument("--pairs", nargs="+", required=True)
    p.add_argument("--pairing", default="", help="MATTE:GLOSSY,... prints of the same painting (H2b)")
    p.add_argument("--e2-mini", action="store_true", help="re-placement pair sets (build_e3_pairs.py --manual)")
    p.add_argument("--out", required=True)
    add_log_args(p)
    args = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")            # Vietnamese text also when redirected on Windows
    dirs = expand(args.pairs)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fmt = lambda v: "-" if v is None else f"{v:.4g}"  # noqa: E731

    def write(rows: list[dict], keys: list[str], res: dict) -> None:
        with open(output_file(out, ".csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        write_json(output_file(out, ".json"), res)
        log_tool_run("E3", "eval_e3_prints", inputs=expand(args.logs) + [str(Path(d) / "pairs.json") for d in dirs],
                     outputs={"result": str(output_file(out, ".json"))}, log_root=args.log_root, run_id=args.run_id)
    if args.e2_mini:
        if args.pairing:
            raise SystemExit("--e2-mini is descriptive: no --pairing")
        trials, prints = e2_mini(load_frames(args.logs, dirs, e2=True))
        write(trials, E2_KEYS, {"experiment": "E2mini", "protocol": "v2.3", "note": E2_NOTE, "prints": prints, "trials": trials})
        print("print  surface pipe trials failed   FA(i)  FA(ii) reg/img recall  offset mm: median [min, max]   deg")
        for m in prints:
            print(f"{m['print_id']:6s} {m['surface']:7s} {m['pipeline']:4s} {m['n_trials']:4d}   {m['n_failed']}/{m['n_frames']:<5d} "
                  + " ".join(f"{fmt(m[k]):>7s}" for k in ("fa_drop", "fa_failed", "regions_per_image", "recall"))
                  + "  " + "   ".join(f"{fmt(v['median'])} [{fmt(v['min'])}, {fmt(v['max'])}] (n={v['n']})"
                                      for v in (m["offset_mm"], m["offset_deg"])))
        print(E2_NOTE)
        return 0
    rows = by_position(load_frames(args.logs, dirs))
    surface = {r["print_id"]: r["surface"] for r in rows}
    pairing = [tuple(x.strip().split(":")) for x in args.pairing.split(",") if x.strip()]
    for x in pairing:
        if len(x) != 2 or [surface.get(i) for i in x] != ["matte", "glossy"]:
            raise SystemExit(f"--pairing {':'.join(x)}: needs MATTE:GLOSSY prints of the pair sets ({surface})")
    codes = [c for c in CODES if any(r["pipeline"] == c for r in rows)]
    prints = [print_metrics(rows, i, c) for c in codes for i in sorted(surface)]
    res = {"experiment": "E3", "protocol": "v2.3", "unit": "print", "prints": prints,
           "h2b": [h2b(rows, pairing, c, a) for c in codes if c != "P0" for a in ("X", "Z")] if pairing else [],
           "h3": h3(prints) if {"P2", "PN"} <= set(codes) else None, "p0": "descriptive reference only"}
    write(rows, CSV_KEYS, res)
    print("print  surface pipe failed   FA(i)  FA(ii) reg/img recall F1     slopeX    slopeZ")
    for m in prints:
        print(f"{m['print_id']:6s} {m['surface']:7s} {m['pipeline']:4s} {m['n_failed']}/{m['n_frames']:<5d} "
              + " ".join(f"{fmt(m[k]):>7s}" for k in ("fa_drop", "fa_failed", "regions_per_image", "recall", "f1", "slope_X", "slope_Z")))
    for h in res["h2b"]:
        print(f"H2b {h['pipeline']} {h['axis']}{' (primary)' if h['primary'] else ''}: median glossy - matte {fmt(h['median_diff'])} /mm, "
              f"{h['n_glossy_steeper']}/{h['n_pairs']} pairs steeper, one-sided p = {fmt(h['p_one_sided'])} "
              f"(smallest attainable {fmt(h['p_min_attainable'])})" + (" - chỉ báo mô tả" if h["descriptive_only"] else ""))
    for m, v in (res["h3"] or {}).items():
        print(f"WARNING: {v}" if m == "warning" and v else "" if m == "warning" else
              f"H3 {m}: P2 better on {v['p2_better']}/{v['n_prints']} prints, PN on {v['pn_better']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
