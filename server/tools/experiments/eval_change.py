#!/usr/bin/env python3
"""E3 evaluation of replay_change JSONL against GT (cita.change_gt.v1).

    python tools/experiments/eval_change.py --logs logs/experiments/E3/<run>.jsonl --pairs data/E3/test_* \
        --out results/E3/eval

Image level: ROC-AUC (image_score), TPR at FPR 5 %, false-alarm rate on
unchanged pairs (>= 1 region). Region level: a prediction matches a GT box if
IoU >= 0.25 OR its centre lies inside the GT box (greedy by score); P/R/F1;
recall by size (small < 5 mm, medium 5-15 mm, large > 15 mm); class macro-F1
on matched regions for pipelines with YOLO. P3 is scored on its SSIM regions and
the virtual row P3v on the SSIM regions confirmed by YOLO (R4). Sensitivity curve vs deliberate
misalignment (offset_mm/offset_deg). Bootstrap CIs over pairs (seeded).

v1.4 (K4, PLAN_v2.1 §4 E3) ADDS, without changing any value above:

ONE match rule for every metric (PLAN_v2.1 §4 E3, fixed at G3b): a region
matches a GT box iff IoU >= 0.25 OR the region centre lies inside the box.

* per pipeline (``summary``): FAR on unchanged pairs with its Wilson CI;
  FAR_out = share of ALL pairs with >= 1 region outside every GT box (= matching
  no box; not one-to-one); false-positive regions per image (regions matching
  no box); image_score median + CI (bootstrap print_id -> pair; a missing
  image_score counts 0, as for the AUC); run time.
* ``ai_input_quality`` (own block, never mixed with the YOLO metrics; pipelines
  whose ``regions`` are change candidates, i.e. not P3v / P4): candidate-region
  recall = share of GT damages matched by >= 1 candidate (same rule, not
  one-to-one), by size too; candidates per image.
* ``tolerance`` (``cita.pairs.v2`` pairs only, ``measure_pair_offsets.py``):
  - curves per (pipeline, offset_type, surface, lighting): level = commanded
    displacement (translation) or synthetic angle (rotation_synth), abscissa =
    median MEASURED offset of the level (none pairs: 0 by definition, slider
    home); FAR (Wilson), FAR_out, false-positive regions / image, image_score,
    region recall and the AI-input metrics of the level;
  - tau*_t per (pipeline, surface, lighting): largest displacement such that
    FAR_out <= FAR_out,0 + m AND candidate recall >= recall_0 - m hold at every
    level up to it (first crossing; linear interpolation in log(1 + d) between
    measured levels), m = 5 pp (2 and 10 pp: sensitivity); CI by stratified
    bootstrap print_id -> pair (pairs resampled inside print x level).
    Censoring: no crossing inside the measured range -> ``censored: right``
    ("> d_max"); crossing before the smallest measured level -> ``left``
    ("< d_min");
  - H2a: TOST (margin 5 pp) of FAR_out and candidate recall per (surface x
    axis yaw / pitch x level) against offset 0: equivalent when the bootstrap
    90 % CI of the difference lies inside (-5 pp, +5 pp); rotation_synth pairs
    are paired with their source zero-offset pair (``synthetic.source_image``).
    H2a for a surface is supported only if EVERY test of every level <= 4 deg
    passes (intersection-union, ``h2a``); the pooled yaw + pitch tests are
    secondary; framed is exploratory;
  - H2b: OLS slope of false-positive regions / image (primary), image_score and
    FAR_out against log(1 + d) over the translation + none pairs, per surface;
    difference glossy - matte (framed - matte: exploratory) with a stratified
    bootstrap 95 % CI;
  - EXPLORATORY cross-check of ``replacement`` pairs: observed FAR_out (Wilson
    CI) against the band predicted from the curves of the same surface
    (glossy in E2): the pooled rotation_synth curve at the measured rotation and
    the translation curve at the measured residual translation of every pair,
    [max(p_R, p_t), p_R + p_t - p_0] (clipped to [0, 1]), averaged.
"""
from __future__ import annotations

import argparse
import csv
import glob
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, expand, log_tool_run, output_file, write_json  # noqa: E402
from _pairs import PairSet  # noqa: E402

from app.experiments.stats import (bootstrap_ci, cluster_bootstrap_ci, describe, roc_auc, tpr_at_fpr,  # noqa: E402
                                   wilson_ci)
from app.experiments.trial_log import read_jsonl  # noqa: E402

SIZE_BINS = (("small", 0.0, 5.0), ("medium", 5.0, 15.0), ("large", 15.0, float("inf")))
# v1.4 (K4)
NOT_CANDIDATES = {"P3v": "YOLO-confirmed regions (AI output, not AI input)", "P4": "YOLO detections (AI output)"}
MARGINS = (0.05, 0.02, 0.10)          # tau*_t: pre-registered 5 pp first; 2 and 10 pp = sensitivity
TOST_MARGIN = 0.05
CURVE_TYPES = ("translation", "rotation_synth")
ROT_AXES = ("yaw", "pitch")
H2A_LEVELS_DEG = (0.5, 1.0, 2.0, 4.0)      # PLAN_v2.1 §4 E3: yaw and pitch x 0.5 / 1 / 2 / 4 deg
H2A_MAX_DEG = 4.0
CONFIRMATORY_SURFACES = ("matte", "glossy")   # framed: exploratory
CURVE_UNITS = {"translation": "mm", "rotation_synth": "deg"}
DEFINITIONS = {
    "registration_failed": "record status not ok, or alignment_quality resize_fallback (P0, P1): the images were not "
                           "compared. The pair is left out of AUC, every false-alarm number, precision and the "
                           "medians, and counted in n_failed / failure_rate; its damages stay in the recall "
                           "denominators (missed)",
    "match": "a region matches a GT box iff IoU >= 0.25 or the region centre lies inside the box (one rule)",
    "region_outside": "region matching no GT box",
    "far_out": "share of ALL pairs (changed or not) with >= 1 region outside every GT box",
    "fp_regions_per_image": "mean number of regions outside every GT box per pair",
    "candidate_recall": "share of GT damages matched by >= 1 candidate region (match rule, not one-to-one); "
                        "candidates = the pipeline's regions",
    "level": "translation: commanded displacement |(x, z)| (else v1 offset_mm); rotation_synth: synthetic angle; "
             "abscissa = median measured offset of the level; none pairs = 0",
    "tau_t": "first crossing of FAR_out <= FAR_out,0 + m and candidate recall >= recall_0 - m, linear in "
             "log(1 + d) between levels; censored right ('> d_max': no crossing in the measured range) or left "
             "('< d_min': crossing before the smallest measured level); m = 5 pp, 2 and 10 pp = sensitivity",
    "tost": "difference level - 0, bootstrap 90 % CI inside (-margin, +margin) <=> both one-sided tests at 5 %; "
            "per surface x axis x level (pooled axes: secondary)",
    "h2a": "supported for a surface iff every primary TOST (both axes, every level <= 4 deg, FAR_out and "
           "candidate recall) is equivalent (intersection-union); framed = exploratory",
    "slope": "OLS slope against log(1 + d), d = measured translation (none pairs: 0)",
    "bootstrap": "stratified: print_id (else pair set) -> pairs inside print x level",
    "replacement_band": "EXPLORATORY: mean over pairs of [max(p_R, p_t), min(1, p_R + p_t - p_0)] from the "
                        "FAR_out curves of the same surface (pooled rotation curve)",
}


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def is_match(pred, gt, iou_thr: float = 0.25) -> bool:
    cx, cy = (pred[0] + pred[2]) / 2, (pred[1] + pred[3]) / 2
    return iou(pred, gt) >= iou_thr or (gt[0] <= cx <= gt[2] and gt[1] <= cy <= gt[3])


def match(preds: list[dict], gts: list[dict], iou_thr: float = 0.25):
    """Greedy by score; returns (tp_pred_idx->gt_idx dict)."""
    order = sorted(range(len(preds)), key=lambda i: -(preds[i].get("score") or 0.0))
    used, pairs = set(), {}
    for i in order:
        best, best_iou = None, -1.0
        for j, g in enumerate(gts):
            if j in used or not is_match(preds[i]["bbox_ref_xyxy"], g["bbox_ref_xyxy"], iou_thr):
                continue
            v = iou(preds[i]["bbox_ref_xyxy"], g["bbox_ref_xyxy"])
            if v > best_iou:
                best, best_iou = j, v
        if best is not None:
            used.add(best)
            pairs[i] = best
    return pairs


def size_bin(mm: float | None) -> str | None:
    if mm is None:
        return None
    for name, lo, hi in SIZE_BINS:
        if lo <= mm < hi:
            return name
    return None


def macro_f1(y_true: list[str], y_pred: list[str]) -> float | None:
    classes = sorted(set(y_true))
    if not classes:
        return None
    f1s = []
    for c in classes:
        tp = sum(t == c and p == c for t, p in zip(y_true, y_pred))
        fp = sum(t != c and p == c for t, p in zip(y_true, y_pred))
        fn = sum(t == c and p != c for t, p in zip(y_true, y_pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return float(np.mean(f1s))


YOLO_PIPELINES = {"P0", "P1", "P3", "P3v", "P4"}


def is_failed(r: dict) -> bool:
    """The pair was not compared (see DEFINITIONS['registration_failed'])."""
    o = r.get("output") or {}
    return r.get("status") not in (None, "ok") or o.get("alignment_quality") == "resize_fallback"


def with_verified_rows(rows: list[dict]) -> list[dict]:
    """Add the virtual pipeline P3v (R4): the P3 record scored on its SSIM regions
    CONFIRMED by YOLO (``verified_regions``, ``image_score_verified``). The P3
    row itself stays scored on the raw SSIM regions."""
    out = list(rows)
    for r in rows:
        o = r.get("output") or {}
        if r.get("arm") == "P3" and "verified_regions" in o:
            v = dict(r)
            v["arm"] = "P3v"
            v["output"] = {**o, "regions": o["verified_regions"], "image_score": o.get("image_score_verified", 0.0)}
            out.append(v)
    return out


def inside_gt(box, gts: list[dict]) -> bool:
    return any(is_match(box, g["bbox_ref_xyxy"]) for g in gts)


def covers(box, gt_box) -> bool:
    """A candidate covers a damage iff it matches the GT box (the one match rule, G3b)."""
    return is_match(box, gt_box)


def pair_meta(ps: PairSet) -> dict:
    """pair_id -> the pair-set fields the v1.4 blocks group by."""
    out = {}
    for q in ps.pairs():
        syn = q.get("synthetic") or {}
        out[q["pair_id"]] = {
            "schema": ps.schema, "pair_set": str(ps.root), "session_id": ps.session_id,
            **{k: q.get(k) for k in ("offset_type", "surface", "lighting", "print_id", "offset_t_norm_mm",
                                     "offset_R_norm_deg", "gt_source", "command", "offset_mm", "offset_deg",
                                     "current_image")},
            "stage": q.get("stage") or (q.get("gt_data") or {}).get("stage"),
            "source_image": syn.get("source_image"), "rotation_deg": syn.get("camera_rotation_deg"),
            "rotation_axis": syn.get("axis")}
    return out


def nominal_level(m: dict) -> float | None:
    kind = m.get("offset_type")
    if kind == "none":
        return 0.0
    if kind == "translation":
        c = m.get("command") or {}
        if c.get("x_mm") is not None or c.get("z_mm") is not None:
            return round(float(np.hypot(float(c.get("x_mm") or 0.0), float(c.get("z_mm") or 0.0))), 3)
        if m.get("offset_mm") is not None:
            return round(abs(float(m["offset_mm"])), 3)
    if kind == "rotation_synth":
        v = m.get("rotation_deg") if m.get("rotation_deg") is not None else m.get("offset_deg")
        if v is not None:
            return round(abs(float(v)), 3)
    return None


def pair_fields(m: dict) -> dict:
    """Fields added to a per-pair record (``_`` keys stay internal: not in the CSV)."""
    kind = m.get("offset_type")
    measured = (0.0 if kind == "none" else m.get("offset_t_norm_mm") if kind in ("translation", "replacement")
                else m.get("offset_R_norm_deg") if kind == "rotation_synth" else None)
    pset = m.get("pair_set", "")
    return {"schema": m.get("schema"), "offset_type": kind, "surface": m.get("surface"), "lighting": m.get("lighting"),
            "print_id": m.get("print_id"), "stage": m.get("stage"), "offset_t_norm_mm": m.get("offset_t_norm_mm"),
            "offset_R_norm_deg": m.get("offset_R_norm_deg"), "level_nominal": nominal_level(m),
            "level_measured": measured, "rotation_axis": m.get("rotation_axis") if kind == "rotation_synth" else None,
            "_cluster": m.get("print_id") or m.get("session_id") or "na",
            "_key": (pset, m.get("source_image") if kind == "rotation_synth" and m.get("source_image")
                     else m.get("current_image") if kind == "none" else m.get("pair_id"))}


def evaluate(rows: list[dict], gts: dict, *, meta: dict | None = None, seed: int = 2027, n_boot: int = 2000) -> dict:
    """``meta``: pair_id -> pair_meta() fields (v1.4 grouping); None = no tolerance curves."""
    meta = meta or {}
    rows = with_verified_rows([r for r in rows if r.get("record_type") != "tool"])
    per_pair, summary = [], {}
    pipelines = sorted({r["arm"] for r in rows if r.get("input", {}).get("pair_id") in gts})
    for code in pipelines:
        recs = [r for r in rows if r["arm"] == code and r["input"].get("pair_id") in gts]
        pos, neg, unchanged_alarm = [], [], []
        tp = fp = fn = 0
        by_size = {name: [0, 0] for name, _, _ in SIZE_BINS}
        cls_true, cls_pred = [], []
        offsets = []
        for r in recs:
            gt = gts[r["input"]["pair_id"]]
            out = r.get("output") or {}
            failed = is_failed(r)
            regions = [] if failed else out.get("regions") or []
            dets = out.get("detections") or []
            changed = bool(gt["changes"])
            score = None if failed else out.get("image_score")
            if score is not None:
                (pos if changed else neg).append(score)
            if not changed and not failed:
                unchanged_alarm.append(len(regions) > 0)
            m = match(regions, gt["changes"])
            ptp = len(m)
            tp += ptp
            fp += len(regions) - ptp
            fn += len(gt["changes"]) - ptp
            matched_gt = set(m.values())
            for j, g in enumerate(gt["changes"]):
                b = size_bin(g.get("size_mm"))
                if b:
                    by_size[b][1] += 1
                    by_size[b][0] += int(j in matched_gt)
                if dets and j in matched_gt:
                    cand = [d for d in dets if is_match(d.get("bbox_ref_xyxy", d.get("bbox_xyxy")), g["bbox_ref_xyxy"])]
                    cls_true.append(g.get("class", "unknown"))
                    cls_pred.append(max(cand, key=lambda d: d["confidence"])["class_name"] if cand else "none")
            rec = {"pipeline": code, "pair_id": r["input"]["pair_id"], "changed": changed, "image_score": score,
                   "failed": failed,
                   "n_regions": len(regions), "n_gt": len(gt["changes"]), "tp": ptp,
                   "offset_mm": r["input"].get("offset_mm"), "offset_deg": r["input"].get("offset_deg"),
                   "roi_afd_px": out.get("roi_afd_px")}
            boxes = [reg["bbox_ref_xyxy"] for reg in regions]
            cov = [any(covers(b, g["bbox_ref_xyxy"]) for b in boxes) for g in gt["changes"]]
            rec.update(n_out=sum(not inside_gt(b, gt["changes"]) for b in boxes), n_covered=int(sum(cov)),
                       time_ms=(r.get("timing_ms") or {}).get("total"),
                       **pair_fields({**meta.get(r["input"]["pair_id"], {}), "pair_id": r["input"]["pair_id"]}),
                       _covered_by_size=[(size_bin(g.get("size_mm")), c) for g, c in zip(gt["changes"], cov)])
            per_pair.append(rec)
            offsets.append(rec)
        prec = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = 2 * prec * recall / (prec + recall) if prec and recall else None
        recalls = [p["tp"] / p["n_gt"] for p in per_pair if p["pipeline"] == code and p["n_gt"]]
        # Sensitivity to deliberate misalignment: false alarms / recall per offset bin
        # (translation offset in mm and rotation offset in degrees, from the pair manifest).
        def sensitivity(key: str, bins) -> list:
            out = []
            for lo, hi in bins:
                sel = [o for o in offsets if o.get(key) is not None and lo <= o[key] < hi]
                if sel:
                    un = [o for o in sel if not o["changed"] and not o["failed"]]
                    ch = [o for o in sel if o["changed"]]
                    out.append({f"{key}_bin": [lo, hi], "n": len(sel),
                                "false_alarm_rate": float(np.mean([o["n_regions"] > 0 for o in un])) if un else None,
                                "recall": float(np.mean([o["tp"] / o["n_gt"] for o in ch])) if ch else None})
            return out
        curve = sensitivity("offset_mm", ((0, 1), (1, 2), (2, 4), (4, 8), (8, float("inf"))))
        curve_deg = sensitivity("offset_deg", ((0, 0.25), (0.25, 0.5), (0.5, 1), (1, 2), (2, float("inf"))))
        summary[code] = {
            "n_pairs": len(recs), "n_changed": sum(bool(gts[r["input"]["pair_id"]]["changes"]) for r in recs),
            "n_unchanged": sum(not gts[r["input"]["pair_id"]]["changes"] for r in recs),
            "has_classes": code in YOLO_PIPELINES,
            "definition": ("SSIM regions confirmed by YOLO" if code == "P3v" else
                           "SSIM regions" if code in ("P1", "P2", "P3") else
                           "legacy contours" if code == "P0" else "YOLO detections"),
            "roc_auc": roc_auc(pos, neg), "tpr_at_fpr5": tpr_at_fpr(pos, neg, 0.05),
            "false_alarm_rate_unchanged": float(np.mean(unchanged_alarm)) if unchanged_alarm else None,
            "false_alarm_ci95": bootstrap_ci([float(a) for a in unchanged_alarm], np.mean, seed=seed, n_boot=n_boot),
            "precision": prec, "recall": recall, "f1": f1,
            "recall_ci95": bootstrap_ci(recalls, np.mean, seed=seed, n_boot=n_boot),
            "recall_by_size": {k: (v[0] / v[1] if v[1] else None) for k, v in by_size.items()},
            "n_by_size": {k: v[1] for k, v in by_size.items()},
            "class_macro_f1": macro_f1(cls_true, cls_pred) if cls_true else None,
            "sensitivity_vs_offset": curve,
            "sensitivity_vs_offset_deg": curve_deg,
            "roi_afd_px_median": float(np.median([p["roi_afd_px"] for p in per_pair if p["pipeline"] == code
                                                  and p["roi_afd_px"] is not None]))
            if any(p["roi_afd_px"] is not None for p in per_pair if p["pipeline"] == code) else None,
        }
        mine = [p for p in per_pair if p["pipeline"] == code]
        summary[code].update(pair_metrics(mine, seed=seed, n_boot=n_boot),
                             time_ms=describe([p["time_ms"] for p in mine if p["time_ms"] is not None]))
    ai = {"definition": DEFINITIONS["candidate_recall"],
          "pipelines": {code: ai_input_quality([p for p in per_pair if p["pipeline"] == code], seed=seed,
                                               n_boot=n_boot) for code in pipelines if code not in NOT_CANDIDATES},
          "excluded": {code: why for code, why in NOT_CANDIDATES.items() if code in pipelines}}
    return {"pipelines": pipelines, "summary": summary, "per_pair": per_pair, "ai_input_quality": ai,
            "tolerance": tolerance(per_pair, pipelines, seed=seed, n_boot=n_boot)}


# ---------------------------------------------------------------- v1.4 (K4)
def _compared(us: list[dict]) -> list[dict]:
    """The pairs whose registration did not fail."""
    return [u for u in us if not u.get("failed")]


def pair_metrics(us: list[dict], *, seed: int, n_boot: int) -> dict:
    """FAR (Wilson), FAR_out (Wilson), false-positive regions / image, image_score median + print CI,
    region recall over the pairs ``us``. Failed pairs only enter failure_rate and the recall denominator."""
    n_all, n_gt, n_prints = len(us), sum(u["n_gt"] for u in us), len({u["_cluster"] for u in us})
    recall = sum(u["tp"] for u in us) / n_gt if n_gt else None
    us = _compared(us)
    n_failed = n_all - len(us)
    un = [u for u in us if not u["changed"]]
    k_far = sum(u["n_regions"] > 0 for u in un)
    k_out = sum(u["n_out"] > 0 for u in us)
    scores = [float(u["image_score"]) for u in us if u["image_score"] is not None]
    clusters: dict = {}
    for u in us:
        if u["image_score"] is not None:
            clusters.setdefault(u["_cluster"], []).append(float(u["image_score"]))
    return {"n_prints": n_prints, "n_failed": n_failed, "failure_rate": n_failed / n_all if n_all else None,
            "far": k_far / len(un) if un else None, "far_wilson_ci95": wilson_ci(k_far, len(un)),
            "far_out": k_out / len(us) if us else None, "far_out_wilson_ci95": wilson_ci(k_out, len(us)),
            "fp_regions_per_image": float(np.mean([u["n_out"] for u in us])) if us else None,
            "image_score_median": float(np.median(scores)) if scores else None,
            "image_score_ci95_print": cluster_bootstrap_ci(clusters, np.median, seed=seed, n_boot=n_boot),
            "region_recall": recall}


def ai_input_quality(us: list[dict], *, seed: int, n_boot: int) -> dict:
    n_gt = sum(u["n_gt"] for u in us)
    by_size = {name: [0, 0] for name, _, _ in SIZE_BINS}
    covered: dict = {}
    cand: dict = {}
    ok = [u["n_regions"] for u in _compared(us)]
    for u in us:
        if not u.get("failed"):
            cand.setdefault(u["_cluster"], []).append(float(u["n_regions"]))
        for b, c in u["_covered_by_size"]:
            covered.setdefault(u["_cluster"], []).append(float(c))
            if b:
                by_size[b][1] += 1
                by_size[b][0] += int(c)
    return {"n_pairs": len(us), "n_gt": n_gt,
            "candidate_recall": sum(u["n_covered"] for u in us) / n_gt if n_gt else None,
            "candidate_recall_ci95_print": cluster_bootstrap_ci(covered, np.mean, seed=seed, n_boot=n_boot),
            "candidate_recall_by_size": {k: (v[0] / v[1] if v[1] else None) for k, v in by_size.items()},
            "candidates_per_image": float(np.mean(ok)) if ok else None,
            "candidates_per_image_median": float(np.median(ok)) if ok else None,
            "candidates_per_image_ci95_print": cluster_bootstrap_ci(cand, np.mean, seed=seed, n_boot=n_boot)}


def level_ai(us: list[dict]) -> dict:
    n_gt = sum(u["n_gt"] for u in us)
    ok = [u["n_regions"] for u in _compared(us)]
    return {"candidate_recall": sum(u["n_covered"] for u in us) / n_gt if n_gt else None,
            "candidates_per_image": float(np.mean(ok)) if ok else None}


def _strata(clusters: list, levels) -> list[list[np.ndarray]]:
    """[print][level] -> unit indices (the bootstrap strata); ``clusters[i]`` / ``levels[i]`` of unit i."""
    prints = sorted(set(clusters))
    levels = [int(v) for v in levels]
    cells = [[[] for _ in range(max(levels) + 1)] for _ in prints]
    for i, (c, lv) in enumerate(zip(clusters, levels)):
        cells[prints.index(c)][lv].append(i)
    return [[np.asarray(c, int) for c in row] for row in cells]


def _resample(strata: list[list[np.ndarray]], rng: np.random.Generator) -> np.ndarray:
    """Prints with replacement, then the pairs of every picked (print, level) cell with replacement."""
    picks = rng.integers(0, len(strata), size=len(strata))
    parts = [c[rng.integers(0, len(c), size=len(c))] for p in picks for c in strata[p] if len(c)]
    return np.concatenate(parts) if parts else np.empty(0, int)


def tau_star(xs, far_out, recall, margin: float) -> dict:
    """tau* on levels ``xs`` (xs[0] = 0, the baseline). NaN entries are dropped; a NaN
    baseline recall switches the recall criterion off."""
    xs, far, rec = (np.asarray(v, float) for v in (xs, far_out, recall))
    use_rec = bool(np.isfinite(rec[0]))
    keep = np.isfinite(far) & (np.isfinite(rec) if use_rec else True)
    if not keep[0]:
        return {"tau": None, "censored": None, "binding": None, "criteria": None}
    xs, far, rec = xs[keep], far[keep], rec[keep]
    u = np.log1p(xs)
    crit = {"far_out": far[0] + margin - far}
    if use_rec:
        crit["candidate_recall"] = rec - (rec[0] - margin)
    for k in range(1, len(xs)):
        cross = [(u[k - 1] + g[k - 1] / (g[k - 1] - g[k]) * (u[k] - u[k - 1]), name)
                 for name, g in crit.items() if g[k] < 0]
        if cross:
            uc, name = min(cross)
            if k == 1:      # crosses before the smallest measured level: "< d_min"
                return {"tau": float(xs[1]), "censored": "left", "binding": name, "criteria": list(crit)}
            return {"tau": float(np.expm1(uc)), "censored": None, "binding": name, "criteria": list(crit)}
    if len(xs) < 2:
        return {"tau": None, "censored": None, "binding": None, "criteria": list(crit)}
    return {"tau": float(xs[-1]), "censored": "right", "binding": None, "criteria": list(crit)}   # "> d_max"


def _level_sums(units: list[dict], lv: np.ndarray, idx: np.ndarray, n_lv: int):
    out = np.array([u["n_out"] > 0 for u in units], float)            # failed pairs have no region: 0
    ok = np.array([not u.get("failed") for u in units], float)
    cov = np.array([u["n_covered"] for u in units], float)
    gt = np.array([u["n_gt"] for u in units], float)
    n = np.bincount(lv[idx], minlength=n_lv).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        far = np.bincount(lv[idx], out[idx], n_lv) / np.bincount(lv[idx], ok[idx], n_lv)
        rec = np.bincount(lv[idx], cov[idx], n_lv) / np.bincount(lv[idx], gt[idx], n_lv)
    return n, far, rec


def tau_block(units: list[dict], xs: list[float], lv: np.ndarray, *, seed: int, n_boot: int) -> list[dict]:
    n_lv = len(xs)
    _, far, rec = _level_sums(units, lv, np.arange(len(units)), n_lv)
    strata = _strata([u["_cluster"] for u in units], lv)
    rng = np.random.default_rng(seed)
    boots: dict = {m: [] for m in MARGINS}
    censored: dict = {m: {"left": 0, "right": 0} for m in MARGINS}
    for _ in range(n_boot):
        idx = _resample(strata, rng)
        n_b, far_b, rec_b = _level_sums(units, lv, idx, n_lv)
        if n_b[0] == 0 or (np.isfinite(rec[0]) and not np.isfinite(rec_b[0])):
            continue
        far_b[n_b == 0] = np.nan
        for m in MARGINS:
            t = tau_star(xs, far_b, rec_b, m)
            if t["tau"] is not None:
                boots[m].append(t["tau"])
                if t["censored"]:
                    censored[m][t["censored"]] += 1
    out = []
    for m in MARGINS:
        est = tau_star(xs, far, rec, m)
        b = boots[m]
        out.append({"margin": m, "primary": m == MARGINS[0], **est,
                    "d_min": float(xs[1]) if len(xs) > 1 else None, "d_max": float(xs[-1]) if len(xs) > 1 else None,
                    "ci95": [float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))] if len(b) >= 2 else None,
                    "n_boot_valid": len(b), "n_boot_censored": censored[m]})
    return out


def tost(base: list[dict], level: list[dict], metric: str, *, margin: float, seed: int, n_boot: int) -> dict:
    """Difference level - 0 of FAR_out or candidate recall; units are source images (pairs
    of the level are paired with their zero-offset source when ``_key`` matches)."""
    def num_den(u):
        return (float(u["n_out"] > 0), float(not u.get("failed"))) if metric == "far_out" else (float(u["n_covered"]), float(u["n_gt"]))
    units: dict = {}
    for side, us in ((0, base), (1, level)):
        for u in us:
            cell = units.setdefault((u["_cluster"], u["_key"]), {"cluster": u["_cluster"], "v": np.zeros(4)})
            nd = num_den(u)
            cell["v"][2 * side] += nd[0]
            cell["v"][2 * side + 1] += nd[1]
    cells = list(units.values())
    vals = np.asarray([c["v"] for c in cells])

    def diff(idx):
        s = vals[idx].sum(axis=0)
        return s[2] / s[3] - s[0] / s[1] if s[1] > 0 and s[3] > 0 else np.nan
    est = diff(np.arange(len(cells)))
    res = {"metric": metric, "margin": margin, "n_units": len(cells),
           "n_paired": int(np.sum((vals[:, 1] > 0) & (vals[:, 3] > 0))) if len(cells) else 0,
           "diff": None if not np.isfinite(est) else float(est)}
    if not np.isfinite(est):
        return {**res, "ci90": None, "p_lower": None, "p_upper": None, "p_tost": None, "equivalent": None}
    strata = _strata([c["cluster"] for c in cells], [0] * len(cells))
    rng = np.random.default_rng(seed)
    b = np.asarray([diff(_resample(strata, rng)) for _ in range(n_boot)])
    b = b[np.isfinite(b)]
    lo, hi = float(np.quantile(b, 0.05)), float(np.quantile(b, 0.95))
    p_lo = (1 + int(np.sum(b <= -margin))) / (1 + len(b))
    p_hi = (1 + int(np.sum(b >= margin))) / (1 + len(b))
    return {**res, "ci90": [lo, hi], "p_lower": p_lo, "p_upper": p_hi, "p_tost": max(p_lo, p_hi),
            "equivalent": bool(lo > -margin and hi < margin), "n_boot_valid": int(len(b))}


def _slope(x: np.ndarray, y: np.ndarray) -> float | None:
    dx = x - x.mean()
    sxx = float(np.sum(dx * dx))
    return float(np.sum(dx * (y - y.mean())) / sxx) if sxx > 0 else None


SLOPE_METRICS = {"fp_regions_per_image": lambda u: float(u["n_out"]), "image_score": lambda u: float(u["image_score"]),
                 "far_out": lambda u: float(u["n_out"] > 0)}


def slope_boot(units: list[dict], metric: str, *, seed: int, n_boot: int) -> tuple[float | None, np.ndarray]:
    units = [u for u in _compared(units) if metric != "image_score" or u["image_score"] is not None]
    if len(units) < 2:
        return None, np.full(n_boot, np.nan)
    x = np.log1p(np.asarray([u["level_measured"] for u in units], float))
    y = np.asarray([SLOPE_METRICS[metric](u) for u in units], float)
    levels = sorted({u["level_nominal"] for u in units})
    strata = _strata([u["_cluster"] for u in units], [levels.index(u["level_nominal"]) for u in units])
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        idx = _resample(strata, rng)
        s = _slope(x[idx], y[idx]) if len(idx) > 1 else None
        boots.append(np.nan if s is None else s)
    return _slope(x, y), np.asarray(boots)


def _ci(b: np.ndarray, level: float = 0.95):
    b = b[np.isfinite(b)]
    return [float(np.quantile(b, (1 - level) / 2)), float(np.quantile(b, 1 - (1 - level) / 2))] if len(b) >= 2 else None


def interp_curve(curve: list[dict], x: float, key: str = "far_out") -> tuple[float | None, bool]:
    pts = [(c["level_measured"], c[key]) for c in curve if c[key] is not None]
    if not pts:
        return None, False
    xs, ys = zip(*sorted(pts))
    return float(np.interp(np.log1p(x), np.log1p(xs), ys)), bool(x > xs[-1])


def tolerance(per_pair: list[dict], pipelines: list[str], *, seed: int, n_boot: int) -> dict:
    """Tolerance curves, tau*_t, H2a TOST, H2b slopes, replacement cross-check (v2 pairs only)."""
    skipped: dict = {}
    usable = []
    for p in per_pair:
        why = ("not cita.pairs.v2 (run measure_pair_offsets.py)" if p["schema"] != "cita.pairs.v2" else
               "no offset_type" if not p["offset_type"] else
               "no measured offset" if p["level_measured"] is None else
               "no level" if p["offset_type"] in ("none",) + CURVE_TYPES and p["level_nominal"] is None else None)
        if why:
            skipped[why] = skipped.get(why, 0) + 1
        else:
            usable.append(p)
    out: dict = {"definitions": DEFINITIONS, "n_pairs_used": len(usable), "skipped": skipped, "curves": [],
                 "tau_t": [], "h2a_tost": [], "h2a": [], "h2b_slopes": [], "replacement_check": []}
    strata = sorted({(p["pipeline"], p["surface"] or "na", p["lighting"] or "na") for p in usable})
    for code, surf, light in strata:
        mine = [p for p in usable if (p["pipeline"], p["surface"] or "na", p["lighting"] or "na") == (code, surf, light)]
        base = [p for p in mine if p["offset_type"] == "none"]
        candidate = code not in NOT_CANDIDATES
        curves = {}
        groupings = [("translation", None)] + [("rotation_synth", a) for a in ROT_AXES] + [("rotation_synth", "all")]
        for kind, axis in groupings:
            moved = [p for p in mine if p["offset_type"] == kind and (axis in (None, "all") or
                                                                     p["rotation_axis"] == axis)]
            if not moved or not base:
                continue
            levels = sorted({p["level_nominal"] for p in moved} - {0.0})
            groups = [base] + [[p for p in moved if p["level_nominal"] == lvl] for lvl in levels]
            rows = []
            for lvl, us in zip([0.0] + levels, groups):
                ms = [u["level_measured"] for u in us]
                row = {"pipeline": code, "offset_type": kind, "axis": axis, "surface": surf, "lighting": light,
                       "unit": CURVE_UNITS[kind], "level_nominal": lvl,
                       "level_measured": 0.0 if lvl == 0.0 else float(np.median(ms)),
                       "measured_range": [float(min(ms)), float(max(ms))], "n_pairs": len(us),
                       **pair_metrics(us, seed=seed, n_boot=n_boot)}
                if candidate:
                    row["ai_input_quality"] = level_ai(us)
                rows.append(row)
            curves[(kind, axis)] = (rows, groups)
            out["curves"].extend(rows)
        if candidate and ("translation", None) in curves:
            rows, groups = curves[("translation", None)]
            units = [u for g in groups for u in g]
            lv = np.asarray([i for i, g in enumerate(groups) for _ in g], int)
            xs = [r["level_measured"] for r in rows]
            for t in tau_block(units, xs, lv, seed=seed, n_boot=n_boot):
                out["tau_t"].append({"pipeline": code, "surface": surf, "lighting": light, "unit": "mm",
                                     "n_prints": len({u["_cluster"] for u in units}), **t})
        tests = []
        if candidate:
            for axis in ROT_AXES + ("all",):
                if ("rotation_synth", axis) not in curves:
                    continue
                rows, groups = curves[("rotation_synth", axis)]
                for r, g in zip(rows[1:], groups[1:]):
                    for metric in ("far_out", "candidate_recall"):
                        tests.append({"pipeline": code, "surface": surf, "lighting": light, "axis": axis,
                                      "primary": axis != "all", "exploratory": surf not in CONFIRMATORY_SURFACES,
                                      "level_deg": r["level_nominal"], "level_measured_deg": r["level_measured"],
                                      **tost(groups[0], g, metric, margin=TOST_MARGIN, seed=seed, n_boot=n_boot)})
        if tests:
            out["h2a_tost"].extend(tests)
            out["h2a"].append(h2a_verdict(code, surf, light, tests))
        rep = [p for p in mine if p["offset_type"] == "replacement" and p["offset_R_norm_deg"] is not None
               and p["offset_t_norm_mm"] is not None]
        if rep:
            out["replacement_check"].append(replacement_check(code, surf, light, rep, curves))
    # H2b: slopes per surface, glossy - matte (framed - matte exploratory)
    for code in pipelines:
        for light in sorted({p["lighting"] or "na" for p in usable if p["pipeline"] == code}):
            per_surface = {}
            for surf in sorted({p["surface"] or "na" for p in usable if p["pipeline"] == code}):
                us = [p for p in usable if p["pipeline"] == code and (p["surface"] or "na") == surf
                      and (p["lighting"] or "na") == light and p["offset_type"] in ("none", "translation")]
                if len({u["level_nominal"] for u in us}) >= 2:
                    per_surface[surf] = us
            if not per_surface:
                continue
            for metric in SLOPE_METRICS:
                fits = {s: slope_boot(us, metric, seed=seed, n_boot=n_boot) for s, us in per_surface.items()}
                entry = {"pipeline": code, "lighting": light, "metric": metric,
                         "primary": metric == "fp_regions_per_image", "x": "log(1 + d_mm)",
                         "slopes": {s: {"slope": f[0], "ci95": _ci(f[1]), "n_pairs": len(per_surface[s]),
                                        "n_prints": len({u["_cluster"] for u in per_surface[s]})}
                                    for s, f in fits.items()},
                         "contrasts": []}
                if "matte" in fits:
                    for s in sorted(set(fits) - {"matte", "na"}):
                        if fits[s][0] is None or fits["matte"][0] is None:
                            continue
                        ci = _ci(fits[s][1] - fits["matte"][1])
                        entry["contrasts"].append({"a": s, "b": "matte", "diff": fits[s][0] - fits["matte"][0],
                                                   "ci95": ci, "excludes_zero": bool(ci and (ci[0] > 0 or ci[1] < 0)),
                                                   "exploratory": s != "glossy"})
                out["h2b_slopes"].append(entry)
    return out


def h2a_verdict(code: str, surf: str, light: str, tests: list[dict]) -> dict:
    """Intersection-union over the primary tests (both axes, every level <= 4 deg, both metrics)."""
    prim = [t for t in tests if t["primary"] and t["level_deg"] <= H2A_MAX_DEG]
    present = {(t["axis"], t["level_deg"]) for t in prim}
    missing = sorted(f"{a}{lv:g}" for a in ROT_AXES for lv in H2A_LEVELS_DEG if (a, lv) not in present)
    failing = [f"{t['axis']}{t['level_deg']:g}:{t['metric']}" for t in prim if not t["equivalent"]]
    return {"pipeline": code, "surface": surf, "lighting": light, "n_tests": len(prim),
            "missing_levels": missing, "failing": failing,
            "supported": bool(prim) and not missing and not failing,
            "exploratory": surf not in CONFIRMATORY_SURFACES, "rule": DEFINITIONS["h2a"]}


def replacement_check(code: str, surf: str, light: str, rep: list[dict], curves: dict) -> dict:
    res = {"pipeline": code, "surface": surf, "lighting": light, "n_pairs": len(rep), "exploratory": True,
           "curves_from": {"surface": surf, "rotation": "rotation_synth pooled (yaw + pitch)"}}
    rep = _compared(rep)
    k = sum(p["n_out"] > 0 for p in rep)
    res.update(far_out=k / len(rep) if rep else None, far_out_wilson_ci95=wilson_ci(k, len(rep)))
    if (not rep or ("translation", None) not in curves or ("rotation_synth", "all") not in curves
            or curves[("translation", None)][0][0]["far_out"] is None):
        return {**res, "band": None, "consistent": None,
                "note": "needs both the translation and the rotation_synth curve of this surface / lighting"}
    t_curve, r_curve = curves[("translation", None)][0], curves[("rotation_synth", "all")][0]
    p0 = t_curve[0]["far_out"]
    lows, highs, extrap = [], [], 0
    for p in rep:
        pr, er = interp_curve(r_curve, p["offset_R_norm_deg"])
        pt, et = interp_curve(t_curve, p["offset_t_norm_mm"])
        lo = max(pr, pt)
        lows.append(lo)
        highs.append(max(lo, min(1.0, pr + pt - p0)))
        extrap += int(er or et)
    band = [float(np.mean(lows)), float(np.mean(highs))]
    ci = res["far_out_wilson_ci95"]
    return {**res, "band": band, "n_extrapolated": extrap,
            "consistent": bool(ci[0] <= band[1] and ci[1] >= band[0])}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--logs", nargs="+", required=True)
    p.add_argument("--pairs", nargs="+", required=True, help="pair sets holding the GT files")
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=2027)
    p.add_argument("--n-boot", type=int, default=2000)
    add_log_args(p)
    args = p.parse_args(argv)
    rows = []
    for pattern in args.logs:
        for f in sorted(glob.glob(pattern)) or [pattern]:
            rows.extend(read_jsonl(f))
    gts, meta = {}, {}
    for path in args.pairs:
        ps = PairSet(Path(path))
        meta.update(pair_meta(ps))
        for q in ps.pairs():
            if q["gt_data"] is not None:
                gts[q["pair_id"]] = q["gt_data"]
    res = evaluate(rows, gts, meta=meta, seed=args.seed, n_boot=args.n_boot)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out.with_name(out.name + "_pairs.csv"), "w", newline="", encoding="utf-8") as f:
        keys = ["pipeline", "pair_id", "changed", "image_score", "n_regions", "n_gt", "tp", "offset_mm",
                "offset_deg", "roi_afd_px",
                # v1.4 (K4), appended
                "n_out", "n_covered", "time_ms", "schema", "offset_type", "surface", "lighting", "print_id",
                "stage", "offset_t_norm_mm", "offset_R_norm_deg", "level_nominal", "level_measured", "rotation_axis",
                "failed"]
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(res["per_pair"])
    write_json(output_file(out, ".json"), {"experiment": "E3", "logs": args.logs, "seed": args.seed,
                                          **{k: v for k, v in res.items() if k != "per_pair"}})
    log_tool_run("E3", "eval_change", inputs=expand(args.logs) + [str(Path(p) / "pairs.json") for p in args.pairs],
                 log_root=args.log_root, run_id=args.run_id, seed=args.seed,
                 outputs={"result": str(output_file(out, ".json")),
                          "f1": {c: res["summary"][c]["f1"] for c in res["pipelines"]},
                          "false_alarm_rate_unchanged": {c: res["summary"][c]["false_alarm_rate_unchanged"]
                                                         for c in res["pipelines"]}})
    for code in res["pipelines"]:
        s = res["summary"][code]
        print(f"{code}: failed={s['n_failed']}/{s['n_pairs']} AUC={s['roc_auc']} FA={s['false_alarm_rate_unchanged']} P={s['precision']} "
              f"R={s['recall']} F1={s['f1']}")
    tol = res["tolerance"]
    for t in tol["tau_t"]:
        if t["primary"]:
            mark = {"right": "> ", "left": "< "}.get(t["censored"], "")
            print(f"tau*_t {t['pipeline']} {t['surface']}/{t['lighting']}: {mark}{t['tau']} mm CI {t['ci95']} "
                  f"(binding {t['binding']})")
    for h in tol["h2a"]:
        print(f"H2a {h['pipeline']} {h['surface']}/{h['lighting']}: supported={h['supported']} "
              f"({h['n_tests']} tests, missing {h['missing_levels']}, failing {h['failing']})"
              + (" [exploratory]" if h["exploratory"] else ""))
    if tol["skipped"]:
        print(f"tolerance: pairs skipped {tol['skipped']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
