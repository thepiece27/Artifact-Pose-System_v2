#!/usr/bin/env python3
"""Paper figures F2, F3, F4 (PLAN_v2.1 §6.1) and F5 (§17) generated ONLY from evaluation outputs.

    python tools/experiments/make_figures.py --e1 results/E1/eval.json --e3 results/E3/eval.json \
        [--e2r results/E2/eval_replacement.json] --out results/figures [--pipeline P2] [--lang en]

Always writes the figure data as CSV next to a stand-alone plot script
``plot_figures.py`` (needs only the standard library + matplotlib). When
matplotlib is importable here the script is run at once (PDF + PNG); otherwise
run it later on any machine with matplotlib:

    python results/figures/plot_figures.py results/figures [--pipeline P2] [--lang en]

matplotlib is NOT a server requirement.

* F2 (E1): ECDF of ``e_t_first`` per method from ``<eval>_units.csv``
  (``<eval>_units_odometry.csv`` with ``--e1-gt odometry``); the GT floor (GT-A
  fit residual, eval ``gt_floor``) as a vertical line when present.
  CSV: ``F2_e1_et.csv`` (method, e_t_first_mm), ``F2_floor.csv``.
* F3 (E3): FAR_out and candidate recall against the measured offset,
  translation (mm) and rotation_synth (deg; pooled yaw + pitch curve, the
  per-axis curves are in the CSV), one line per surface, for ``--pipeline``;
  tau*_t (5 pp) marked. CSV: ``F3_tolerance.csv``, ``F3_tau.csv``.
* F4 (E2 replacement, K6): residual translation against residual rotation after
  steps a / b / c, from the eval's ``residuals`` list
  [{"trial", "step", "t_norm_mm", "R_norm_deg"}]; tau*_t of the glossy surface
  (from ``--e3``) as a band. CSV: ``F4_residuals.csv`` (+ ``F3_tau.csv``).
* F5 (E3, protocol v2.3): image_score against the slider position on S0, two
  panels (X, Z), one line per print, colour = surface, for ``--pipeline``; from
  the CSV of ``eval_e3_prints.py`` (``--e3-prints``). CSV: ``F5_prints.csv``.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, log_tool_run  # noqa: E402

F3_KEYS = ["pipeline", "offset_type", "axis", "surface", "lighting", "unit", "level_nominal", "level_measured", "n_pairs",
           "far_out", "far_out_lo", "far_out_hi", "candidate_recall", "fp_regions_per_image"]
TAU_KEYS = ["pipeline", "surface", "lighting", "margin", "tau", "lo", "hi", "censored"]

PLOT_SCRIPT = r'''#!/usr/bin/env python3
"""Plot F2 / F3 / F4 / F5 from the CSV files written by make_figures.py (standard library + matplotlib).

    python plot_figures.py <dir> [--pipeline P2] [--lang vi|en] [--methods M1,M2,M3,M4,M4-T]

Writes <dir>/F2_e1_et.pdf|png, F3_tolerance.pdf|png, F4_replacement.pdf|png, F5_prints.pdf|png for the CSV files present.
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

# Categorical slots in fixed order (blue, orange, aqua, yellow, magenta, green, violet, red);
# every series also has its own line style / marker, so the figures survive greyscale print.
SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
STYLES = ["-", "--", "-.", ":", (0, (5, 1, 1, 1)), (0, (1, 1)), (0, (3, 1, 1, 1, 1, 1)), (0, (8, 2))]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SURFACES = ["matte", "glossy", "framed"]
STEPS = ["a", "b", "c"]
TEXT = {
    "en": {"et": "e_t first frame (mm)", "ecdf": "share of positions", "floor": "GT floor",
           "far_out": "FAR_out", "recall": "candidate recall", "trans": "translation (mm, measured; log(1 + d) axis)",
           "rot": "rotation (deg, synthetic; log(1 + d) axis)", "tau": "τ*_t", "tau_lines": "dotted: τ*_t (5 pp)",
           "res_t": "residual translation (mm)",
           "res_R": "residual rotation (deg)", "step": "step", "slider": "slider displacement",
           "per_print": "one line per print, undamaged stage"},
    "vi": {"et": "e_t khung đầu (mm)", "ecdf": "tỉ lệ vị trí", "floor": "sàn GT",
           "far_out": "FAR_out", "recall": "recall ứng viên", "trans": "tịnh tiến (mm, đo được; trục log(1 + d))",
           "rot": "quay (độ, bán tổng hợp; trục log(1 + d))", "tau": "τ*_t", "tau_lines": "chấm: τ*_t (biên 5 điểm %)",
           "res_t": "tịnh tiến còn lại (mm)",
           "res_R": "quay còn lại (độ)", "step": "bước", "slider": "độ dời thanh trượt",
           "per_print": "mỗi đường là một bản in, chưa hư hại"},
}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    return None if v in ("", None) else float(v)


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def save(fig, d, name):
    for ext in ("pdf", "png"):
        fig.savefig(d / f"{name}.{ext}", dpi=200, bbox_inches="tight")


def log1p_axis(ax, ticks):
    """x axis linear in log(1 + d): the scale of the tau*_t interpolation."""
    ax.set_xscale("function", functions=(lambda x: np.log1p(np.clip(x, 0, None)), np.expm1))
    ax.set_xticks(sorted(set(ticks)))
    ax.set_xticklabels([f"{v:g}" for v in sorted(set(ticks))])
    ax.set_xlim(left=0)


def legend_right(ax):
    ax.legend(frameon=False, fontsize=8, labelcolor=INK, loc="center left", bbox_to_anchor=(1.02, 0.5))


def series(i):
    return {"color": SLOTS[i % len(SLOTS)], "linestyle": STYLES[i % len(STYLES)], "marker": MARKERS[i % len(MARKERS)]}


def f2(d, plt, t, methods):
    rows = read(d / "F2_e1_et.csv")
    have = [m for m in methods if any(r["method"] == m for r in rows)]
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    for i, m in enumerate(have):
        v = sorted(float(r["e_t_first_mm"]) for r in rows if r["method"] == m)
        y = [(k + 1) / len(v) for k in range(len(v))]
        s = series(i)
        ax.step(v, y, where="post", color=s["color"], linestyle=s["linestyle"], linewidth=1.5,
                label=f"{m} (n={len(v)})")
    floor = d / "F2_floor.csv"
    if floor.is_file():
        for r in read(floor):
            if num(r["value_mm"]):
                ax.axvline(float(r["value_mm"]), color=INK2, linewidth=1.0, linestyle=(0, (2, 2)),
                           label=f"{t['floor']} = {float(r['value_mm']):.2f} mm")
    ax.set_xscale("log")
    ax.set_xlabel(t["et"], color=INK)
    ax.set_ylabel(t["ecdf"], color=INK)
    ax.set_ylim(0, 1.02)
    style(ax)
    legend_right(ax)
    save(fig, d, "F2_e1_et")
    plt.close(fig)


def f3(d, plt, t, pipeline):
    rows = [r for r in read(d / "F3_tolerance.csv") if r["pipeline"] == pipeline]
    # rotation panel: the pooled yaw + pitch curve (axis "all"; per-axis curves stay in the CSV)
    if any(r.get("axis") == "all" for r in rows):
        rows = [r for r in rows if r["offset_type"] != "rotation_synth" or r.get("axis") == "all"]
    taus = [r for r in read(d / "F3_tau.csv") if r["pipeline"] == pipeline and float(r["margin"]) == 0.05] \
        if (d / "F3_tau.csv").is_file() else []
    kinds = [k for k in ("translation", "rotation_synth") if any(r["offset_type"] == k for r in rows)]
    if not kinds:
        return False
    fig, axes = plt.subplots(2, len(kinds), figsize=(4.0 * len(kinds), 5.2), squeeze=False, sharey="row")
    groups = sorted({(r["surface"], r["lighting"]) for r in rows},
                    key=lambda g: (SURFACES.index(g[0]) if g[0] in SURFACES else 9, g[1]))
    for j, kind in enumerate(kinds):
        for i, (surf, light) in enumerate(groups):
            pts = sorted((float(r["level_measured"]), r) for r in rows
                         if r["offset_type"] == kind and (r["surface"], r["lighting"]) == (surf, light))
            if not pts:
                continue
            s = series(i)
            x = [p[0] for p in pts]
            label = surf if len({g[1] for g in groups}) == 1 else f"{surf} / {light}"
            far = [num(p[1]["far_out"]) for p in pts]
            err = [[f - (num(p[1]["far_out_lo"]) or f) for f, p in zip(far, pts)],
                   [(num(p[1]["far_out_hi"]) or f) - f for f, p in zip(far, pts)]]
            axes[0][j].errorbar(x, far, yerr=err, label=label, linewidth=1.5, markersize=5, capsize=2, **s)
            rec = [(xx, num(p[1]["candidate_recall"])) for xx, p in zip(x, pts) if num(p[1]["candidate_recall"])
                   is not None]
            if rec:
                axes[1][j].plot([a for a, _ in rec], [b for _, b in rec], label=label, linewidth=1.5,
                                markersize=5, **s)
            if kind == "translation":
                for r in taus:
                    if (r["surface"], r["lighting"]) == (surf, light) and num(r["tau"]) is not None:
                        for row in (0, 1):
                            axes[row][j].axvline(float(r["tau"]), color=s["color"], linewidth=1.0,
                                                 linestyle=(0, (2, 2)))
        ticks = [float(r["level_nominal"]) for r in rows if r["offset_type"] == kind]
        for row in (0, 1):
            ax = axes[row][j]
            log1p_axis(ax, ticks)
            style(ax)
        axes[1][j].set_xlabel(t["trans"] if kind == "translation" else t["rot"], color=INK)
    axes[0][0].set_ylabel(t["far_out"], color=INK)
    axes[1][0].set_ylabel(t["recall"], color=INK)
    axes[0][0].set_ylim(bottom=0)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.subplots_adjust(top=0.88)
    fig.legend(handles, labels, frameon=False, fontsize=8, labelcolor=INK, loc="lower center", ncol=len(labels),
               bbox_to_anchor=(0.5, 0.895))
    fig.suptitle(f"{pipeline}; {t['tau_lines']}", color=INK, fontsize=9, y=0.965)
    save(fig, d, "F3_tolerance")
    plt.close(fig)
    return True


def f4(d, plt, t):
    rows = read(d / "F4_residuals.csv")
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    taus = [r for r in read(d / "F3_tau.csv") if r["surface"] == "glossy" and float(r["margin"]) == 0.05] \
        if (d / "F3_tau.csv").is_file() else []
    for r in taus[:1]:
        if num(r["tau"]) is not None:
            ax.axvspan(0, float(r["tau"]), color=GRID, zorder=0,
                       label=f"{t['tau']} glossy ({r['pipeline']}) = {float(r['tau']):.1f} mm")
    for i, step in enumerate([s for s in STEPS if any(r["step"] == s for r in rows)]):
        s = series(i)
        pts = [(float(r["t_norm_mm"]), float(r["R_norm_deg"])) for r in rows if r["step"] == step]
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=28, color=s["color"], marker=s["marker"],
                   edgecolors="#ffffff", linewidths=0.8, label=f"{t['step']} {step} (n={len(pts)})", zorder=3)
    ax.set_xlabel(t["res_t"], color=INK)
    ax.set_ylabel(t["res_R"], color=INK)
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    style(ax)
    legend_right(ax)
    save(fig, d, "F4_replacement")
    plt.close(fig)


def f5(d, plt, t, pipeline):
    rows = [r for r in read(d / "F5_prints.csv") if r["pipeline"] == pipeline and num(r["image_score"]) is not None]
    if not rows:
        return False
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True)
    for ax, axis, key, other in zip(axes, "XZ", ("x_mm", "z_mm"), ("z_mm", "x_mm")):
        for i, surf in enumerate(SURFACES[:2]):
            for k, pid in enumerate(sorted({r["print_id"] for r in rows if r["surface"] == surf})):
                pts = sorted((float(r[key]), float(r["image_score"])) for r in rows
                             if r["print_id"] == pid and float(r[other]) == 0)
                ax.plot([p[0] for p in pts], [p[1] for p in pts], linewidth=1.3, markersize=4,
                        label=None if k else surf, **series(i))
        ax.set_xlabel(f"{t['slider']} {axis} (mm)", color=INK)
        ax.set_ylim(bottom=0)
        style(ax)
    axes[0].set_ylabel(f"{pipeline} image_score", color=INK)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.subplots_adjust(top=0.86, bottom=0.17, wspace=0.08)
    fig.legend(handles, labels, frameon=False, fontsize=8, labelcolor=INK, loc="upper center", ncol=2,
               title=t["per_print"], title_fontsize=8)
    save(fig, d, "F5_prints")
    plt.close(fig)
    return True


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("dir")
    p.add_argument("--pipeline", default="P2")
    p.add_argument("--lang", choices=("vi", "en"), default="en")
    p.add_argument("--methods", default="M1,M2,M3,M4,M4-T")
    args = p.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d, t = Path(args.dir), TEXT[args.lang]
    made = []
    if (d / "F2_e1_et.csv").is_file():
        f2(d, plt, t, [m.strip() for m in args.methods.split(",") if m.strip()])
        made.append("F2")
    if (d / "F3_tolerance.csv").is_file() and f3(d, plt, t, args.pipeline):
        made.append("F3")
    if (d / "F4_residuals.csv").is_file():
        f4(d, plt, t)
        made.append("F4")
    if (d / "F5_prints.csv").is_file() and f5(d, plt, t, args.pipeline):
        made.append("F5")
    print("plotted: " + (", ".join(made) or "nothing"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def write_csv(path: Path, keys: list[str], rows: list[dict]) -> Path:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in keys})
    return path


def units_csv(eval_path: Path, gt: str) -> Path:
    stem = eval_path.with_suffix("") if eval_path.suffix == ".json" else eval_path
    return stem.with_name(stem.name + ("_units_odometry.csv" if gt == "odometry" else "_units.csv"))


def f2_data(eval_path: Path, out: Path, gt: str) -> list[Path]:
    ev = json.loads(eval_path.read_text(encoding="utf-8"))
    src = units_csv(eval_path, gt)
    if not src.is_file():
        raise SystemExit(f"F2 needs {src} (written by eval_pose.py next to the eval JSON)")
    with open(src, newline="", encoding="utf-8") as f:
        rows = [{"method": r["arm"], "e_t_first_mm": float(r["e_t_first"])} for r in csv.DictReader(f)
                if r.get("e_t_first") not in ("", None)]
    written = [write_csv(out / "F2_e1_et.csv", ["method", "e_t_first_mm"], rows)]
    floor = ev.get("gt_floor") or {}
    value = floor.get("residual_rms_inliers_norm_mm", floor.get("residual_rms_norm_mm"))
    if gt == "odometry" and value is not None:
        written.append(write_csv(out / "F2_floor.csv", ["name", "value_mm"],
                                 [{"name": "gt_odometry_residual_rms_norm_mm", "value_mm": value}]))
    return written


def tau_rows(ev: dict) -> list[dict]:
    return [{**t, "lo": (t.get("ci95") or [None, None])[0], "hi": (t.get("ci95") or [None, None])[1]}
            for t in (ev.get("tolerance") or {}).get("tau_t") or []]


def f3_data(eval_path: Path, out: Path) -> list[Path]:
    ev = json.loads(eval_path.read_text(encoding="utf-8"))
    tol = ev.get("tolerance")
    if tol is None:
        raise SystemExit(f"F3 needs an eval_change v1.4 output with a 'tolerance' block: {eval_path}")
    rows = [{**c, "far_out_lo": (c.get("far_out_wilson_ci95") or [None, None])[0],
             "far_out_hi": (c.get("far_out_wilson_ci95") or [None, None])[1],
             "candidate_recall": (c.get("ai_input_quality") or {}).get("candidate_recall")} for c in tol["curves"]]
    return [write_csv(out / "F3_tolerance.csv", F3_KEYS, rows), write_csv(out / "F3_tau.csv", TAU_KEYS, tau_rows(ev))]


def f4_data(eval_path: Path, out: Path) -> list[Path]:
    ev = json.loads(eval_path.read_text(encoding="utf-8"))
    if "residuals" not in ev:
        raise SystemExit(f"F4 needs a 'residuals' list [{{step, t_norm_mm, R_norm_deg}}] in {eval_path}")
    return [write_csv(out / "F4_residuals.csv", ["trial", "step", "t_norm_mm", "R_norm_deg"], ev["residuals"])]


def f5_data(csv_path: Path, out: Path) -> list[Path]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["stage"] == "0"]
    return [write_csv(out / "F5_prints.csv", ["print_id", "surface", "pipeline", "x_mm", "z_mm", "image_score", "n",
                                              "n_failed"], rows)]


def have_matplotlib() -> bool:
    return importlib.util.find_spec("matplotlib") is not None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--e1", default=None, help="eval_pose JSON (F2)")
    parser.add_argument("--e1-gt", choices=("board", "odometry"), default="board")
    parser.add_argument("--e3", default=None, help="eval_change v1.4 JSON (F3; tau*_t band of F4)")
    parser.add_argument("--e3-prints", default=None, help="CSV of eval_e3_prints.py (F5)")
    parser.add_argument("--e2r", default=None, help="eval_replacement JSON with 'residuals' (F4, K6)")
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument("--pipeline", default="P2", help="pipeline of F3")
    parser.add_argument("--methods", default="M1,M2,M3,M4,M4-T", help="methods of F2, in this order")
    parser.add_argument("--lang", choices=("vi", "en"), default="en")
    add_log_args(parser)
    args = parser.parse_args(argv)
    if not (args.e1 or args.e3 or args.e2r or args.e3_prints):
        parser.error("give at least one of --e1, --e3, --e3-prints, --e2r")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    if args.e1:
        written += f2_data(Path(args.e1), out, args.e1_gt)
    if args.e3:
        written += f3_data(Path(args.e3), out)
    if args.e2r:
        written += f4_data(Path(args.e2r), out)
    if args.e3_prints:
        written += f5_data(Path(args.e3_prints), out)
    script = out / "plot_figures.py"
    script.write_text(PLOT_SCRIPT, encoding="utf-8")
    plotted = have_matplotlib()
    cmd = [sys.executable, str(script), str(out), "--pipeline", args.pipeline, "--lang", args.lang,
           "--methods", args.methods]
    if plotted:
        subprocess.run(cmd, check=True)
    else:
        print("matplotlib not found: CSV + plot script written; plot on a machine with matplotlib:\n  python "
              + " ".join(f'"{c}"' if " " in c else c for c in cmd[1:]))
    inputs = [p for p in (args.e1, args.e3, args.e2r, args.e3_prints) if p]
    log_tool_run("+".join(e for e, p in (("E1", args.e1), ("E3", args.e3 or args.e3_prints), ("E2", args.e2r)) if p), "make_figures",
                 inputs=inputs, log_root=args.log_root, run_id=args.run_id,
                 outputs={"csv": [str(p) for p in written], "script": str(script), "plotted": plotted,
                          "pipeline": args.pipeline, "lang": args.lang})
    for p in written:
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
