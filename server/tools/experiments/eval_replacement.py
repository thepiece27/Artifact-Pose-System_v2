#!/usr/bin/env python3
"""K6 / E2 evaluation of the re-placement trials (``run_replacement_trials.py`` logs, exp E2r).

    python tools/experiments/eval_replacement.py --logs logs/experiments/E2r/*.jsonl \
        (--tau-t-mm 6.5 | --e3-eval results/E3/eval.json [--tau-pipeline P2 --tau-surface glossy]) \
        --out results/E2/eval_replacement

Per step a / b / c (final capture of every trial, GT-B): residual translation (norm and
X / Y / Z) and rotation (norm and yaw / pitch / roll), share of trials within tau*_t
(translation norm <= tau*_t, Wilson CI); time, guidance rounds, slider commands. Steps = those present
in every trial (``--steps a,c`` of the runner: no b; then the paired tests compare a with c only).
Paired tests over the trials with GT-B at all three steps: exact McNemar on "within
tau*_t" (a vs c, b vs c) and Wilcoxon signed-rank on the residual translation
(a vs c, b vs c), Holm inside each family. H4 supported when rate(c) >= 0.8 and
rate(c) > rate(a) with p_Holm(a vs c) < 0.05. Y and roll are reported, never counted.
``residuals`` (trial, step, t_norm_mm, R_norm_deg) feeds make_figures F4.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, expand, log_tool_run, output_file, write_json  # noqa: E402

from app.experiments.stats import describe, holm, mcnemar, wilson_ci  # noqa: E402
from app.experiments.trial_log import read_jsonl  # noqa: E402

STEPS = ("a", "b", "c")
H4_RATE = 0.8


def tau_from_e3(path: str, pipeline: str, surface: str, lighting: str | None) -> dict:
    ev = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = [t for t in (ev.get("tolerance") or {}).get("tau_t") or [] if t.get("primary")
            and t["pipeline"] == pipeline and t["surface"] == surface and (lighting is None or t["lighting"] == lighting)]
    if len(rows) != 1:
        raise SystemExit(f"{path}: expected one primary tau*_t for {pipeline}/{surface}/{lighting}, got {len(rows)}")
    t = rows[0]
    return {"tau_t_mm": t["tau"], "censored": t["censored"], "ci95": t.get("ci95"), "source": path,
            "pipeline": pipeline, "surface": surface, "lighting": t["lighting"]}


def trials_of(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        if r.get("arm") == "trial" and r.get("record_type") == "trial":
            o = r["output"]
            out.append({**o, "painting": r["input"].get("painting"), "run_id": r.get("run_id")})
    return out


def steps_of(trials: list[dict]) -> list[str]:
    """Steps logged for every trial (a, c without b when the runner ran --steps a,c)."""
    return [s for s in STEPS if all(s in t["final"] for t in trials)] if trials else list(STEPS)


def step_summary(trials: list[dict], step: str, tau: float) -> dict:
    res = [t["final"][step] for t in trials if t["final"][step].get("ok")]
    within = [r["t_norm_mm"] <= tau for r in res]
    k = int(sum(within))
    absv = lambda key, i=None: describe([abs(r[key][i]) if i is not None else abs(r[key]) for r in res])  # noqa: E731
    return {"n_trials": len(trials), "n_with_gt": len(res), "within_tau": k / len(res) if res else None,
            "within_tau_wilson_ci95": wilson_ci(k, len(res)),
            "t_norm_mm": describe([r["t_norm_mm"] for r in res]), "R_norm_deg": describe([r["R_norm_deg"] for r in res]),
            "abs_x_mm": absv("t_mm", 0), "abs_y_mm": absv("t_mm", 1), "abs_z_mm": absv("t_mm", 2),
            "abs_yaw_deg": absv("yaw_deg"), "abs_pitch_deg": absv("pitch_deg"), "abs_roll_deg": absv("roll_deg")}


def paired_tests(trials: list[dict], tau: float, steps: list[str] | None = None) -> dict:
    from scipy import stats
    STEPS = steps or steps_of(trials)          # noqa: N806 (local: the steps present)
    units = [t for t in trials if all(t["final"][s].get("ok") for s in STEPS)]
    out = {"n_units": len(units), "within_tau": [], "residual_t": []}
    if not units:
        return out
    within = {s: [t["final"][s]["t_norm_mm"] <= tau for t in units] for s in STEPS}
    t_norm = {s: np.asarray([t["final"][s]["t_norm_mm"] for t in units]) for s in STEPS}
    raw_m, raw_w = {}, {}
    for a in [s for s in ("a", "b") if s in STEPS]:
        m = mcnemar(within[a], within["c"])
        raw_m[f"{a}-c"] = {"only_first": m["a_only"], "only_c": m["b_only"], "p_exact": m["p_exact"],
                           "rate_first": float(np.mean(within[a])), "rate_c": float(np.mean(within["c"]))}
        diff = t_norm[a] - t_norm["c"]
        p = 1.0 if len(units) < 3 or np.allclose(diff, 0) else float(stats.wilcoxon(t_norm[a], t_norm["c"]).pvalue)
        raw_w[f"{a}-c"] = {"p": p, "median_diff_mm": float(np.median(diff))}
    adj_m = holm({k: v["p_exact"] for k, v in raw_m.items()})
    adj_w = holm({k: v["p"] for k, v in raw_w.items()})
    out["within_tau"] = [{"contrast": k, **v, "p_holm": adj_m[k]} for k, v in raw_m.items()]
    out["residual_t"] = [{"contrast": k, **v, "p_holm": adj_w[k]} for k, v in raw_w.items()]
    return out


def evaluate(rows: list[dict], tau: dict) -> dict:
    trials = trials_of(rows)
    t = float(tau["tau_t_mm"])
    steps = steps_of(trials)
    summary = {s: step_summary(trials, s, t) for s in steps}
    paired = paired_tests(trials, t, steps)
    ac = next((x for x in paired["within_tau"] if x["contrast"] == "a-c"), None)
    rc = summary["c"]["within_tau"]
    h4 = {"rate_c": rc, "rate_a": summary["a"]["within_tau"], "threshold": H4_RATE,
          "p_holm_a_vs_c": None if ac is None else ac["p_holm"],
          "supported": bool(ac is not None and rc is not None and rc >= H4_RATE and ac["rate_c"] > ac["rate_first"]
                            and ac["p_holm"] < 0.05)}
    by_painting = {p: {s: step_summary([x for x in trials if x["painting"] == p], s, t) for s in steps}
                   for p in sorted({x["painting"] for x in trials})}
    residuals = [{"trial": x["trial"], "painting": x["painting"], "step": s, "t_norm_mm": x["final"][s]["t_norm_mm"],
                  "R_norm_deg": x["final"][s]["R_norm_deg"]} for x in trials for s in steps if x["final"][s].get("ok")]
    effort = {"time_s": describe([x["time_s"] for x in trials]), "rounds_b": describe([x["rounds_b"] for x in trials]),
              "slider_commands": describe([x["n_slider_commands"] for x in trials]),
              "stop_c": {k: sum(1 for x in trials if str(x.get("stop_c")) == k)
                         for k in sorted({str(x.get("stop_c")) for x in trials})}}
    return {"experiment": "E2r", "tau": tau, "n_trials": len(trials), "steps": steps, "summary": summary,
            "paired_tests": paired,
            "h4": h4, "by_painting": by_painting, "effort": effort, "residuals": residuals, "trials": trials}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--logs", nargs="+", required=True)
    tau = p.add_mutually_exclusive_group(required=True)
    tau.add_argument("--tau-t-mm", type=float, help="tau*_t (mm), fixed by the team")
    tau.add_argument("--e3-eval", help="eval_change v1.4 JSON: primary tau*_t of --tau-pipeline / --tau-surface")
    p.add_argument("--tau-pipeline", default="P2")
    p.add_argument("--tau-surface", default="glossy")
    p.add_argument("--tau-lighting", default="L1")
    p.add_argument("--out", required=True)
    add_log_args(p)
    args = p.parse_args(argv)
    files = expand(args.logs)
    rows = [r for f in files for r in read_jsonl(f)]
    tau_info = ({"tau_t_mm": args.tau_t_mm, "censored": None, "source": "--tau-t-mm"} if args.tau_t_mm is not None
                else tau_from_e3(args.e3_eval, args.tau_pipeline, args.tau_surface, args.tau_lighting))
    res = evaluate(rows, tau_info)
    out = Path(args.out)
    write_json(output_file(out, ".json"), {**{k: v for k, v in res.items() if k != "trials"}, "logs": files})
    with open(out.with_name(out.name + "_trials.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["painting", "trial", "operator", "step", "ok", "t_norm_mm", "x_mm", "y_mm", "z_mm", "R_norm_deg",
                    "yaw_deg", "pitch_deg", "roll_deg", "rounds_b", "slider_commands", "time_s"])
        for x in res["trials"]:
            for s in res["steps"]:
                r = x["final"][s]
                t = r.get("t_mm") or [None] * 3
                w.writerow([x["painting"], x["trial"], x.get("operator"), s, r.get("ok"), r.get("t_norm_mm"), *t,
                            r.get("R_norm_deg"), r.get("yaw_deg"), r.get("pitch_deg"), r.get("roll_deg"),
                            x["rounds_b"], x["n_slider_commands"], x["time_s"]])
    log_tool_run("E2r", "eval_replacement", inputs=files, log_root=args.log_root, run_id=args.run_id,
                 outputs={"result": str(output_file(out, ".json")), "h4": res["h4"],
                          "within_tau": {s: res["summary"][s]["within_tau"] for s in res["steps"]}})
    for s in res["steps"]:
        m = res["summary"][s]
        print(f"{s}: within tau*_t {m['within_tau']} (n={m['n_with_gt']}), t median {m['t_norm_mm']['median']} mm")
    print(f"H4 supported: {res['h4']['supported']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
