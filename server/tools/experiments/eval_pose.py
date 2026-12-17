#!/usr/bin/env python3
"""E1 evaluation (v1.2, R5): replay_pose JSONL + board GT -> per-POSITION errors and statistics.

    python tools/experiments/eval_pose.py --logs logs/experiments/E1/*.jsonl --out results/E1/eval \
        [--contrasts M4-M1,M4-T-M4,M4-M2] [--contrasts-secondary ...] [--cluster session|none]

Unit = rig position ``(session_id, pose_index)``:
* single-frame methods (M1-M4, M2-full, M4-jitter): ``e_t_first`` = error of the
  frame with the smallest rep (rep 0, "one shot", PRIMARY), ``e_t_med`` = median
  over the frames of the position (secondary);
* M5: one value per position (its own frame group);
* GT of the unit = SE(3) mean of the board GT of all frames of the position.

Paired tests on ``e_t_first`` over the units EVERY method solved (M5 included):
Friedman + Wilcoxon on the pre-registered ``--contrasts`` (main family) and
``--contrasts-secondary`` (secondary family), Holm within each family; all
pairs are reported as an appendix. CIs: two-stage cluster bootstrap
(sessions, then units) and the iid bootstrap (both reported; a warning is
printed with < 5 sessions). Per method: failure rate, Diamond-fallback rate,
ORB inliers (median, p10), e_t split hybrid / fallback, 2-sigma coverage of
the a-priori and a-posteriori covariance. Accuracy is ALWAYS measured against
an independent GT, never against reprojection error.

GT source (v1.4, K13), ``--gt``:
* ``board`` (default, unchanged): reference board GT-B;
* ``odometry``: GT-A from ``--gt-odometry`` (``fit_gt_odometry.py``), only for
  translation-only positions: dR = I, c = x_cmd * a_x + z_cmd * a_z;
* ``both``: board as the main result + a ``gt_odometry`` block (and
  ``<out>_units_odometry.csv``).
With GT-A the JSON also carries ``gt_floor`` (fit residual of E0.5). A GT-A
model fitted on one of the evaluated sessions is refused (exit 2).
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, expand, log_tool_run, output_file, write_json  # noqa: E402

from app.experiments.stats import (bootstrap_ci, cluster_bootstrap_ci, coverage, describe, friedman_wilcoxon,  # noqa: E402
                                   rmse, wilcoxon_contrasts)
from app.experiments.trial_log import read_jsonl, sha256_file  # noqa: E402
from app.modules.artifact_pose.motion import average_poses, pose_errors  # noqa: E402

# Pre-registered families (PLAN_v2.1 §4 E1, §15.1: M3 dropped), Holm within each family.
DEFAULT_CONTRASTS = "M4-M1,M4-T-M4,M4-M2"                          # main: H1a, H1b, H1c
DEFAULT_CONTRASTS_SECONDARY = "M5-M4,M4-M4-jitter,M2-full-M2,M4-T-hard-M4-T,M5-T-M5"
GT_ODOMETRY_SCHEMA = "cita.gt_odometry.v1"
DEFAULT_GT_ODOMETRY = "configs/rig/gt_odometry.yaml"


def _T(summary: dict) -> np.ndarray:
    T = np.eye(4)
    T[:3, :3] = np.asarray(summary["delta_R"])
    T[:3, 3] = np.asarray(summary["delta_t"] if "delta_t" in summary else summary["delta_t_m"])
    return T


def load_records(paths: list[str]) -> list[dict]:
    return [r for f in expand(paths) for r in read_jsonl(f)]


def parse_contrasts(text: str, methods: set[str]) -> list[tuple[str, str]]:
    """``A-B`` where A and B may contain '-' (M2-full, M4-jitter): split at the
    dash that leaves two known names. Unknown/missing pairs are skipped."""
    out = []
    for item in [c.strip() for c in text.split(",") if c.strip()]:
        for i, ch in enumerate(item):
            if ch == "-" and item[:i] in methods and item[i + 1:] in methods:
                out.append((item[:i], item[i + 1:]))
                break
    return out


def is_fallback(out: dict) -> bool:
    return out.get("strategy_used") == "diamond" or out.get("status") == "accepted_diamond_fallback"


def is_hybrid_capable(out: dict) -> bool:
    """The method runs the hybrid Diamond+ORB path (M3/M4/M5...): it either
    used it or reported an explicit Diamond fallback. Diamond-only (M1) and
    marker-less (M2) methods are not, so their fallback rate is "not applicable"."""
    return out.get("strategy_used") == "hybrid" or out.get("status") == "accepted_diamond_fallback"


def board_gt(rows: list[dict]) -> dict:
    """GT-B of every unit: SE(3) mean of the board GT of its frames."""
    gt_frames: dict = {}
    for r in rows:
        if r.get("arm") == "GT" and r.get("status") == "ok":
            inp = r["input"]
            gt_frames.setdefault((inp["session_id"], inp.get("pose_index")), []).append(_T(r["output"]))
    return {k: average_poses(v) for k, v in gt_frames.items()}


def translation_only(target: dict | None) -> bool:
    return bool(target) and abs(target.get("pan_deg") or 0) < 1e-9 and abs(target.get("tilt_deg") or 0) < 1e-9 \
        and target.get("x_mm") is not None and target.get("z_mm") is not None


def odometry_gt(rows: list[dict], model: dict) -> dict:
    """GT-A of every translation-only unit: dR = I, c = x_cmd a_x + z_cmd a_z (golden camera, mm)."""
    a_x, a_z = np.asarray(model["a_x"], float), np.asarray(model["a_z"], float)
    gt: dict = {}
    for r in rows:
        inp = r.get("input") or {}
        key = (inp.get("session_id"), inp.get("pose_index"))
        if key in gt or key[0] is None or not translation_only(inp.get("target")):
            continue
        c_mm = float(inp["target"]["x_mm"]) * a_x + float(inp["target"]["z_mm"]) * a_z
        T = np.eye(4)
        T[:3, 3] = -c_mm / 1000.0                     # dR = I: delta_t = -c
        gt[key] = T
    return gt


def load_gt_odometry(path: str | Path) -> dict:
    import yaml
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f"GT-A model not found: {path} (run fit_gt_odometry.py on the E0.6 sessions)")
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if doc.get("schema") != GT_ODOMETRY_SCHEMA:
        raise SystemExit(f"{path}: schema {doc.get('schema')!r} is not {GT_ODOMETRY_SCHEMA}")
    return {**doc, "_path": str(path), "_sha256": sha256_file(path)}


def leaked_sessions(model: dict, rows: list[dict]) -> list[str]:
    """Evaluated sessions that were also used to fit the GT-A model (PLAN_v2.1 §7.3)."""
    evaluated = {(r.get("input") or {}).get("session_id") for r in rows} - {None}
    return sorted(evaluated & {s.get("session_id") for s in model.get("sources") or []})


def gt_floor(model: dict) -> dict:
    """GT-A floor = residual of the GT-B -> GT-A fit on the E0 grid (E0.5 ii)."""
    return {"gt_odometry_file": model["_path"], "gt_odometry_sha256": model["_sha256"],
            "residual_rms_mm": model.get("residual_rms_mm"), "residual_rms_norm_mm": model.get("residual_rms_norm_mm"),
            "residual_rms_inliers_norm_mm": model.get("residual_rms_inliers_norm_mm"),
            "n_outlier_frames": len(model.get("outlier_frames") or []),
            "scale_x": model.get("scale_x"), "scale_z": model.get("scale_z"), "ci95": model.get("ci95"),
            "fitted_on": [s.get("session_id") for s in model.get("sources") or []]}


def build_units(rows: list[dict], gt: dict | None = None) -> tuple[dict, list[dict]]:
    """Units with their errors against ``gt`` (default: the board GT-B)."""
    gt = board_gt(rows) if gt is None else gt
    grouped: dict = {}
    for r in rows:
        arm = r.get("arm", "")
        inp = r.get("input") or {}
        if arm == "GT" or ":" in arm or r.get("record_type") == "tool" or not inp.get("frame_ids"):
            continue
        key = (inp["session_id"], inp.get("pose_index"))
        grouped.setdefault(arm, {}).setdefault(key, []).append(r)
    units = []
    for arm, by_key in grouped.items():
        for key, recs in by_key.items():
            recs = sorted(recs, key=lambda r: min(x for x in (r["input"].get("reps") or [0]) if x is not None)
                          if r["input"].get("reps") else 0)
            first = recs[0]
            u = {"arm": arm, "session_id": key[0], "pose_index": key[1], "n_frames": sum(len(r["input"]["frame_ids"]) for r in recs),
                 "has_gt": key in gt, "status_first": first.get("status"),
                 "time_ms": (first.get("timing_ms") or {}).get("total"),
                 "target": first["input"].get("target") or {}}
            out = first.get("output") or {}
            u["fallback"] = is_fallback(out) if first.get("status") == "ok" else None
            u["hybrid_capable"] = any(is_hybrid_capable(r.get("output") or {}) for r in recs)
            u["n_orb_inliers"] = out.get("n_orb_inliers")
            if key in gt:
                dT_gt = gt[key]
                u["c_gt_mm"] = (-(dT_gt[:3, :3].T @ dT_gt[:3, 3]) * 1000).tolist()
                if first.get("status") == "ok" and out.get("delta_R") is not None:
                    e = pose_errors(_T(out), dT_gt)
                    u.update(e_t_first=e["e_t_mm"], e_R_first=e["e_R_deg"], c_err_mm=e["c_err_mm"])
                    if out.get("sigma_center_mm"):
                        u["sigma_center_mm"] = out["sigma_center_mm"]
                        u["sigma_rot_deg"] = out.get("sigma_rot_deg")
                    post = (out.get("covariance") or {}).get("sigma_center_mm_post")
                    if post:
                        u["sigma_center_mm_post"] = post
                errs = [pose_errors(_T(r["output"]), dT_gt)["e_t_mm"] for r in recs
                        if r.get("status") == "ok" and (r.get("output") or {}).get("delta_R") is not None]
                u["e_t_med"] = float(np.median(errs)) if errs else None
            units.append(u)
    return gt, units


def summarise(units: list[dict], *, seed: int, n_boot: int, cluster: str) -> dict:
    out = {}
    for m in sorted({u["arm"] for u in units}):
        us = [u for u in units if u["arm"] == m]
        with_gt = [u for u in us if u["has_gt"]]
        good = [u for u in with_gt if "e_t_first" in u]
        et = [u["e_t_first"] for u in good]
        by_session: dict = {}
        for u in good:
            by_session.setdefault(u["session_id"], []).append(u["e_t_first"])
        cerr = np.asarray([u["c_err_mm"] for u in good]) if good else np.empty((0, 3))
        cov_prior = cov_post = None
        sig = [u for u in good if u.get("sigma_center_mm")]
        if sig:
            cov_prior = coverage(np.ravel([u["c_err_mm"] for u in sig]), np.ravel([u["sigma_center_mm"] for u in sig]), 2.0)
        sigp = [u for u in good if u.get("sigma_center_mm_post")]
        if sigp:
            cov_post = coverage(np.ravel([u["c_err_mm"] for u in sigp]),
                                np.ravel([u["sigma_center_mm_post"] for u in sigp]), 2.0)
        # Diamond fallback only exists for hybrid methods; M1 / M2 -> None ("—" in the table).
        hybrid_method = any(u.get("hybrid_capable") for u in us)
        hyb = [u["e_t_first"] for u in good if u.get("fallback") is False] if hybrid_method else []
        fb = [u["e_t_first"] for u in good if u.get("fallback")] if hybrid_method else []
        inl = [u["n_orb_inliers"] for u in good if u.get("n_orb_inliers") is not None]
        e_t = {**describe(et),
               "median_ci95_cluster": cluster_bootstrap_ci(by_session, np.median, seed=seed, n_boot=n_boot),
               "median_ci95_iid": bootstrap_ci(et, np.median, seed=seed, n_boot=n_boot),
               "rmse_ci95_cluster": cluster_bootstrap_ci(by_session, rmse, seed=seed, n_boot=n_boot),
               "n_sessions": len(by_session)}
        e_t["median_ci95"] = e_t["median_ci95_cluster"] if cluster == "session" else e_t["median_ci95_iid"]
        out[m] = {
            "n_units": len(us), "n_with_gt": len(with_gt), "n_success": len(good),
            "failure_rate": (1 - len(good) / len(with_gt)) if with_gt else None,
            "fallback_rate": (len(fb) / len(good)) if good and hybrid_method else None,
            "e_t_first": e_t,
            "e_t_med": describe([u.get("e_t_med") for u in with_gt]),
            "e_R_first": {**describe([u["e_R_first"] for u in good]),
                          "median_ci95": bootstrap_ci([u["e_R_first"] for u in good], np.median, seed=seed, n_boot=n_boot)},
            "e_t_hybrid": describe(hyb), "e_t_fallback": describe(fb),
            "n_orb_inliers": {"median": float(np.median(inl)) if inl else None,
                              "p10": float(np.percentile(inl, 10)) if inl else None},
            "bias_mm": cerr.mean(axis=0).tolist() if len(cerr) else None,
            "coverage_2sigma": cov_prior, "coverage_2sigma_post": cov_post,
            "sigma_center_mm_median": np.median([u["sigma_center_mm"] for u in sig], axis=0).tolist() if sig else None,
            "sigma_rot_deg_median": np.median([u["sigma_rot_deg"] for u in sig if u.get("sigma_rot_deg")], axis=0).tolist()
            if any(u.get("sigma_rot_deg") for u in sig) else None,
            "time_ms": describe([u["time_ms"] for u in us if u.get("time_ms") is not None]),
        }
    return out


def evaluate(rows: list[dict], *, seed: int = 2027, n_boot: int = 2000, contrasts: str = DEFAULT_CONTRASTS,
             cluster: str = "session", gt_mode: str = "board", odometry: dict | None = None,
             contrasts_secondary: str = DEFAULT_CONTRASTS_SECONDARY) -> dict:
    """``gt_mode`` board (default) | odometry | both (needs ``odometry``)."""
    kw = dict(seed=seed, n_boot=n_boot, contrasts=contrasts, cluster=cluster, contrasts_secondary=contrasts_secondary)
    if gt_mode == "board":
        return _evaluate(rows, None, **kw)
    if odometry is None:
        raise ValueError(f"--gt {gt_mode} needs a GT-A model (fit_gt_odometry.py)")
    odo = _evaluate(rows, odometry_gt(rows, odometry), **kw)
    extra = {"gt_source": gt_mode, "gt_floor": gt_floor(odometry)}
    if gt_mode == "odometry":
        return {**odo, **extra}
    board = _evaluate(rows, None, **kw)
    return {**board, **extra, "gt_odometry": {k: v for k, v in odo.items() if k != "units"},
            "units_odometry": odo["units"]}


def _evaluate(rows: list[dict], gt_override: dict | None, *, seed: int, n_boot: int, contrasts: str,
              cluster: str, contrasts_secondary: str = "") -> dict:
    gt, units = build_units(rows, gt_override)
    methods = sorted({u["arm"] for u in units})
    summary = summarise(units, seed=seed, n_boot=n_boot, cluster=cluster)
    warnings = []
    n_sessions = len({u["session_id"] for u in units})
    if n_sessions < 5:
        warnings.append(f"only {n_sessions} session(s): cluster-bootstrap CIs are wide (this is correct)")
    keyed = {m: {(u["session_id"], u["pose_index"]): u.get("e_t_first") for u in units if u["arm"] == m}
             for m in methods}
    common = sorted(set.intersection(*(set(k for k, v in d.items() if v is not None) for d in keyed.values()))
                    if keyed else set(), key=str)
    paired: dict = {"n_common_units": len(common), "methods": methods}
    if len(methods) >= 2 and len(common) >= 3:
        table = {m: [keyed[m][k] for k in common] for m in methods}
        paired["all_pairs"] = friedman_wilcoxon(table)
        paired["contrasts"] = wilcoxon_contrasts(table, parse_contrasts(contrasts, set(methods)))
        paired["contrasts_secondary"] = wilcoxon_contrasts(table, parse_contrasts(contrasts_secondary, set(methods)))
    odo = []
    for u in units:
        t = u.get("target") or {}
        if u["arm"] != methods[0] or not u.get("c_gt_mm") or not t:
            continue
        if abs(t.get("pan_deg", 0) or 0) < 1e-9 and abs(t.get("tilt_deg", 0) or 0) < 1e-9:
            cmd = float(np.hypot(t.get("x_mm", 0) or 0, t.get("z_mm", 0) or 0))
            if cmd > 0:
                odo.append(float(np.linalg.norm(u["c_gt_mm"])) / cmd)
    return {"methods": methods, "unit": "position (session_id, pose_index)", "primary_metric": "e_t_first",
            "cluster_bootstrap": cluster, "n_sessions": n_sessions, "warnings": warnings, "summary": summary,
            "paired_tests": paired, "odometry_scale_board_over_command": describe(odo), "units": units}


def write_csv(path: Path, units: list[dict]) -> None:
    keys = ["arm", "session_id", "pose_index", "n_frames", "status_first", "has_gt", "e_t_first", "e_t_med",
            "e_R_first", "fallback", "n_orb_inliers", "c_err_mm", "sigma_center_mm", "sigma_center_mm_post",
            "c_gt_mm", "time_ms"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for u in units:
            w.writerow({k: u.get(k) for k in keys})


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--logs", nargs="+", required=True, help="replay_pose JSONL files / globs")
    parser.add_argument("--out", required=True, help="output prefix (writes <out>.json, <out>_units.csv)")
    parser.add_argument("--contrasts", default=DEFAULT_CONTRASTS, help="pre-registered main family A-B (Holm)")
    parser.add_argument("--contrasts-secondary", default=DEFAULT_CONTRASTS_SECONDARY,
                        help="pre-registered secondary family A-B (Holm within the family)")
    parser.add_argument("--cluster", choices=("session", "none"), default="session",
                        help="CI reported as median_ci95 (both are always written)")
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--gt", choices=("board", "odometry", "both"), default="board",
                        help="GT source: board (GT-B, default), odometry (GT-A, translation-only positions), both")
    parser.add_argument("--gt-odometry", default=DEFAULT_GT_ODOMETRY, help="GT-A model from fit_gt_odometry.py")
    add_log_args(parser)
    args = parser.parse_args(argv)
    rows = load_records(args.logs)
    odometry = None
    if args.gt != "board":
        odometry = load_gt_odometry(args.gt_odometry)
        leaked = leaked_sessions(odometry, rows)
        if leaked:
            print(f"Refusing {args.gt_odometry}: it was fitted on evaluated session(s) {leaked} (GT-A must come "
                  "from E0 sessions only, PLAN_v2.1 §7.3)", file=sys.stderr)
            return 2
    result = evaluate(rows, seed=args.seed, n_boot=args.n_boot, contrasts=args.contrasts, cluster=args.cluster,
                      gt_mode=args.gt, odometry=odometry, contrasts_secondary=args.contrasts_secondary)
    out = Path(args.out)
    write_csv(out.with_name(out.name + "_units.csv"), result["units"])
    if "units_odometry" in result:
        write_csv(out.with_name(out.name + "_units_odometry.csv"), result["units_odometry"])
    write_json(output_file(out, ".json"), {"experiment": "E1", "seed": args.seed, "logs": args.logs,
                                          "contrasts_requested": args.contrasts,
                                          "contrasts_secondary_requested": args.contrasts_secondary,
                                          **{k: v for k, v in result.items() if k not in ("units", "units_odometry")}})
    outputs = {"result": str(output_file(out, ".json")), "units_csv": str(out.with_name(out.name + "_units.csv")),
               "e_t_first_median_mm": {m: result["summary"][m]["e_t_first"]["median"] for m in result["methods"]},
               "warnings": result["warnings"]}
    if args.gt != "board":
        outputs.update(gt=args.gt, gt_odometry=result["gt_floor"]["gt_odometry_file"],
                       gt_odometry_sha256=result["gt_floor"]["gt_odometry_sha256"])
    log_tool_run("E1", "eval_pose", inputs=expand(args.logs), log_root=args.log_root, run_id=args.run_id,
                 seed=args.seed, outputs=outputs)
    for w in result["warnings"]:
        print(f"WARNING: {w}", file=sys.stderr)
    for m in result["methods"]:
        s = result["summary"][m]
        print(f"{m:10s} units={s['n_with_gt']:4d} fail={s['failure_rate']} fallback={s['fallback_rate']} "
              f"e_t_first med={s['e_t_first']['median']} CI(cluster)={s['e_t_first']['median_ci95_cluster']} "
              f"cov2={s['coverage_2sigma']}/{s['coverage_2sigma_post']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
