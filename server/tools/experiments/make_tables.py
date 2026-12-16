#!/usr/bin/env python3
"""Paper tables (Markdown + LaTeX) generated ONLY from evaluation outputs.

    python tools/experiments/make_tables.py --eval results/E1/eval.json --out results/tables/E1
    python tools/experiments/make_tables.py --eval results/E2/eval.json results/E3/eval.json --out results/tables/all [--lang en]

The experiment is read from the ``experiment`` field of each eval JSON
(eval_pose.py -> E1, eval_reloc.py -> E2, eval_change.py -> E3). Numbers are
never typed by hand; re-run this script after every re-evaluation.

Columns (v1.2, R5.6 / R7.5 / R10):
* E1: method | e_t median [CI] | e_t p95 | e_R median | failure % | Diamond fallback % | time,
  plus the pre-registered contrasts (median difference, p_Holm);
* E2: one block per mount condition, rows C-A ... C-D: success % | total moves (median) |
  probe moves / trial | control iterations | time | final e_t | final e_R | final ROI-AFD;
* E3: rows P0, P1, P2, P3, P3v, P4: FAR on unchanged pairs [CI] | image AUC | region P / R / F1 |
  recall small (< 5 mm) | class macro-F1. Cells that do not apply are "—".

v1.4 (K4), only for an eval_change output that has the ``ai_input_quality`` block
(older evals keep the table above):
* E3 (PLAN_v2.1 T3): pipeline | FAR [Wilson CI] | FAR_out | image AUC | region F1 | recall < 5 mm |
  candidate recall | candidates / image | class macro-F1 | time (ms);
* T4 (16/12, PLAN §14.5; BOM is typed by hand, not here):
  - E2r (eval_replacement.py): rows a and c: within tau*_t (%) [Wilson CI] | residual t median (mm) |
    residual R median (deg) | slider rounds (median) | time per trial (s, median);
  - E0 (results/E0/summary.json, ``experiment: E0``): slider repeatability sigma X / Z (mm),
    backlash X / Z (mm), p95 carriage wobble (deg).
* E3-tol: tau*_t per pipeline x surface x lighting: margin 5 pp [CI] | 2 pp | 10 pp | binding criterion
  ("> d_max": no crossing in the measured range; "< d_min": crossing before the smallest level).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, log_tool_run, output_file  # noqa: E402

NA = "—"
E1_ORDER = ["M1", "M2", "M2-full", "M3", "M4", "M4-jitter", "M4-T", "M4-T-hard", "M5", "M5-T"]
E2_ORDER = ["C-A", "C-B", "C-C", "C-D"]
E3_ORDER = ["P0", "P1", "P2", "P3", "P3v", "P4", "PN", "PN+"]

HEADERS = {
    "vi": {
        "E1": ["Phương pháp", "e_t trung vị (mm) [CI]", "e_t p95 (mm)", "e_R trung vị (°)", "Thất bại (%)",
               "Rơi về Diamond (%)", "Thời gian (ms)"],
        "E1c": ["Phép so sánh", "Số đơn vị", "Chênh trung vị e_t (mm)", "p", "p_Holm"],
        "E1d": ["Phép so sánh", "Số đơn vị", "Chênh trung vị e_t (mm)", "p", "p_Holm"],
        "E2": ["Cấu hình", "Thành công (%)", "Tổng di chuyển (trung vị)", "Thăm dò/lượt", "Vòng điều khiển",
               "Thời gian (s)", "e_t cuối (mm)", "e_R cuối (°)", "ROI-AFD cuối (px)"],
        "E3": ["Pipeline", "FAR cặp không đổi (%) [CI]", "AUC mức ảnh", "P vùng", "R vùng", "F1 vùng",
               "Recall vùng nhỏ < 5 mm", "Macro-F1 lớp"],
        "E3v14": ["Pipeline", "FAR cặp không đổi (%) [CI Wilson]", "FAR_out (%)", "AUC mức ảnh", "F1 vùng",
                  "Recall vùng nhỏ < 5 mm", "Recall ứng viên", "Ứng viên/ảnh", "Macro-F1 lớp", "Thời gian (ms)"],
        "E3tol": ["Pipeline", "Bề mặt", "Ánh sáng", "Số bản in", "τ*_t (mm) [CI], biên 5 điểm %", "Biên 2 điểm %",
                  "Biên 10 điểm %", "Tiêu chí ràng buộc"],
        "E2r": ["Bước", "Trong τ*_t (%) [CI]", "t còn lại, trung vị (mm)", "R còn lại, trung vị (°)",
                "Số vòng slider (trung vị)", "Thời gian/lượt (s)"],
        "E0": ["Đại lượng", "Giá trị"],
    },
    "en": {
        "E1": ["Method", "e_t median (mm) [CI]", "e_t p95 (mm)", "e_R median (°)", "Failure (%)",
               "Diamond fallback (%)", "Time (ms)"],
        "E1c": ["Contrast", "Units", "Median e_t difference (mm)", "p", "p_Holm"],
        "E1d": ["Contrast", "Units", "Median e_t difference (mm)", "p", "p_Holm"],
        "E2": ["Configuration", "Success (%)", "Total moves (median)", "Probe moves/trial", "Control iterations",
               "Time (s)", "Final e_t (mm)", "Final e_R (°)", "Final ROI-AFD (px)"],
        "E3": ["Pipeline", "FAR unchanged pairs (%) [CI]", "Image AUC", "Region P", "Region R", "Region F1",
               "Recall small < 5 mm", "Class macro-F1"],
        "E3v14": ["Pipeline", "FAR unchanged pairs (%) [Wilson CI]", "FAR_out (%)", "Image AUC", "Region F1",
                  "Recall small < 5 mm", "Candidate recall", "Candidates/image", "Class macro-F1", "Time (ms)"],
        "E3tol": ["Pipeline", "Surface", "Lighting", "Prints", "τ*_t (mm) [CI], margin 5 pp", "Margin 2 pp",
                  "Margin 10 pp", "Binding criterion"],
        "E2r": ["Step", "Within τ*_t (%) [CI]", "Residual t, median (mm)", "Residual R, median (°)",
                "Slider rounds (median)", "Time per trial (s)"],
        "E0": ["Quantity", "Value"],
    },
}
CAPTIONS = {
    "vi": {"E1": "E1 – độ chính xác pose so với GT bảng ChArUco độc lập (đơn vị = vị trí, khung đầu tiên; CI bootstrap theo phiên)",
           "E1c": "E1 – các phép so sánh định trước (Wilcoxon ghép cặp theo vị trí, hiệu chỉnh Holm)",
           "E1d": "E1 – họ so sánh phụ (Wilcoxon ghép cặp theo vị trí, Holm trong họ)",
           "E2": "E2 – định vị lại theo điều kiện lắp (nhánh C-A…C-D)",
           "E3": "E3 – phát hiện thay đổi. P3 = vùng SSIM; P3v = vùng SSIM được YOLO xác nhận",
           "E3v14": "E3 – phát hiện thay đổi. FAR_out = tỉ lệ ảnh có vùng ngoài mọi hộp GT, trên mọi cặp; recall "
                    "ứng viên và ứng viên/ảnh = chất lượng đầu vào AI (không tính cho P3v, P4); P3 = vùng SSIM; "
                    "P3v = vùng SSIM được YOLO xác nhận",
           "E3tol": "E3 – ngưỡng chịu lệch tịnh tiến τ*_t (FAR_out ≤ FAR_out,0 + biên và recall ứng viên ≥ "
                    "recall_0 − biên; CI bootstrap phân tầng bản in → cặp; > = chưa cắt trong dải đo, < = cắt trước mức nhỏ nhất)",
           "E2r": "E2 – đặt lại thiết bị: (a) theo vạch, (c) slider 2 trục; lệch còn lại đo bằng GT-B; τ*_t = {tau}",
           "E0": "E0 – slider và độ lắc xe trượt (lặp lại, rơ: E0.4; độ lắc: E0.6)"},
    "en": {"E1": "E1 – pose accuracy against the independent ChArUco GT (unit = position, first frame; session-cluster bootstrap CI)",
           "E1c": "E1 – pre-registered contrasts (paired Wilcoxon over positions, Holm-adjusted)",
           "E1d": "E1 – secondary contrast family (paired Wilcoxon over positions, Holm within the family)",
           "E2": "E2 – relocalisation per mount condition (arms C-A…C-D)",
           "E3": "E3 – change detection. P3 = SSIM regions; P3v = SSIM regions confirmed by YOLO",
           "E3v14": "E3 – change detection. FAR_out = share of images with a region outside every GT box, over all "
                    "pairs; candidate recall and candidates/image = AI-input quality (not for P3v, P4); "
                    "P3 = SSIM regions; P3v = SSIM regions confirmed by YOLO",
           "E3tol": "E3 – translation tolerance τ*_t (FAR_out ≤ FAR_out,0 + margin and candidate recall ≥ "
                    "recall_0 − margin; stratified bootstrap CI print → pair; > = no crossing in the measured range, < = crossing "
                    "before the smallest level)",
           "E2r": "E2 – re-placement: (a) by the marks, (c) 2-axis slider; residuals measured with GT-B; τ*_t = {tau}",
           "E0": "E0 – slider and carriage wobble (repeatability, backlash: E0.4; wobble: E0.6)"},
}


def fmt(v, nd=2):
    if v is None:
        return NA
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return f"[{fmt(v[0], nd)}, {fmt(v[1], nd)}]"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def pct(v, ci=None):
    if v is None:
        return NA
    s = f"{100 * v:.1f}"
    if ci:
        s += f" [{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]"
    return s


def ordered(keys, order):
    return [k for k in order if k in keys] + sorted(k for k in keys if k not in order)


def e1_tables(ev: dict, lang: str) -> list[tuple]:
    rows = []
    for m in ordered(ev["summary"], E1_ORDER):
        s = ev["summary"][m]
        et, er = s["e_t_first"], s["e_R_first"]
        ci = et.get("median_ci95_cluster") or et.get("median_ci95")
        rows.append([m, f"{fmt(et['median'])} {fmt(ci)}", fmt(et["p95"]), fmt(er["median"], 3),
                     pct(s["failure_rate"]), pct(s.get("fallback_rate")), fmt((s.get("time_ms") or {}).get("median"), 0)])
    out = [("E1", HEADERS[lang]["E1"], rows)]
    for key, table in (("contrasts", "E1c"), ("contrasts_secondary", "E1d")):
        contrasts = (ev.get("paired_tests") or {}).get(key) or []
        if contrasts:
            crow = [[c["contrast"], str(c["n_units"]), fmt(c["median_diff"]), fmt(c["p"], 4), fmt(c["p_holm"], 4)]
                    for c in contrasts]
            out.append((table, HEADERS[lang][table], crow))
    return out


def e2_tables(ev: dict, lang: str) -> list[tuple]:
    rows = []
    for cond in ev["conditions"]:
        for arm in ordered(ev["summary"][cond], E2_ORDER):
            s = ev["summary"][cond][arm]
            rows.append([f"{cond} · {arm}", pct(s["success_gt_rate"], s.get("success_gt_ci95")),
                         fmt(s["total_moves"]["median"], 1), fmt(s["probe_moves_per_trial"], 2),
                         fmt(s["iterations"]["median"], 1), fmt(s["time_s"]["median"], 1),
                         fmt(s["final_e_t_mm"]["median"]), fmt(s["final_e_R_deg"]["median"], 3),
                         fmt(s["final_roi_afd_px"]["median"])])
    return [("E2", HEADERS[lang]["E2"], rows)]


SURFACE_ORDER = ["matte", "glossy", "framed"]
BINDING = {"vi": {"far_out": "FAR_out", "candidate_recall": "recall ứng viên", None: NA},
           "en": {"far_out": "FAR_out", "candidate_recall": "candidate recall", None: NA}}


def tau_cell(t: dict | None, with_ci: bool = False) -> str:
    if not t or t.get("tau") is None:
        return NA
    s = {"right": "> ", "left": "< "}.get(t.get("censored"), "") + fmt(t["tau"])
    return s + (f" {fmt(t.get('ci95'))}" if with_ci and t.get("ci95") else "")


def e3_v14_tables(ev: dict, lang: str) -> list[tuple]:
    ai = ev["ai_input_quality"].get("pipelines") or {}
    rows = []
    for p in ordered(ev["summary"], E3_ORDER):
        s, a = ev["summary"][p], ai.get(p) or {}
        rows.append([p, pct(s.get("far"), s.get("far_wilson_ci95")), pct(s.get("far_out")), fmt(s.get("roc_auc"), 3),
                     fmt(s.get("f1"), 3), fmt((s.get("recall_by_size") or {}).get("small"), 3),
                     fmt(a.get("candidate_recall"), 3), fmt(a.get("candidates_per_image"), 2),
                     fmt(s.get("class_macro_f1"), 3) if s.get("has_classes") else NA,
                     fmt((s.get("time_ms") or {}).get("median"), 0)])
    out = [("E3", HEADERS[lang]["E3v14"], rows, "E3v14")]
    taus = (ev.get("tolerance") or {}).get("tau_t") or []
    if taus:
        pipes = ordered({t["pipeline"] for t in taus}, E3_ORDER)
        surfs = ordered({t["surface"] for t in taus}, SURFACE_ORDER)
        keys = sorted({(t["pipeline"], t["surface"], t["lighting"]) for t in taus},
                      key=lambda k: (pipes.index(k[0]), surfs.index(k[1]), k[2]))
        trows = []
        for key in keys:
            by_m = {t["margin"]: t for t in taus if (t["pipeline"], t["surface"], t["lighting"]) == key}
            main = by_m.get(0.05)
            trows.append([*key, str((main or {}).get("n_prints", NA)), tau_cell(main, True), tau_cell(by_m.get(0.02)),
                          tau_cell(by_m.get(0.1)), BINDING[lang][(main or {}).get("binding")]])
        out.append(("E3tol", HEADERS[lang]["E3tol"], trows))
    return out


def e3_tables(ev: dict, lang: str) -> list[tuple]:
    if "ai_input_quality" in ev:
        return e3_v14_tables(ev, lang)
    rows = []
    for p in ordered(ev["summary"], E3_ORDER):
        s = ev["summary"][p]
        rows.append([p, pct(s.get("false_alarm_rate_unchanged"), s.get("false_alarm_ci95")), fmt(s.get("roc_auc"), 3),
                     fmt(s.get("precision"), 3), fmt(s.get("recall"), 3), fmt(s.get("f1"), 3),
                     fmt((s.get("recall_by_size") or {}).get("small"), 3),
                     fmt(s.get("class_macro_f1"), 3) if s.get("has_classes") else NA])
    return [("E3", HEADERS[lang]["E3"], rows)]


def e2r_tables(ev: dict, lang: str) -> list[tuple]:
    """T4, E2 part (eval_replacement.py): steps a and c."""
    rows, eff = [], ev.get("effort") or {}
    for step in ("a", "c"):
        s = (ev.get("summary") or {}).get(step)
        if not s:
            continue
        last = step == "c"
        rows.append([step, pct(s.get("within_tau"), s.get("within_tau_wilson_ci95")),
                     fmt((s.get("t_norm_mm") or {}).get("median")), fmt((s.get("R_norm_deg") or {}).get("median"), 3),
                     fmt((eff.get("slider_commands") or {}).get("median"), 1) if last else NA,
                     fmt((eff.get("time_s") or {}).get("median"), 0) if last else NA])
    return [("E2r", HEADERS[lang]["E2r"], rows)]


E0_ROWS = {"vi": (("σ lặp lại slider X (mm)", ("slider", "x", "repeat_sigma_mm"), 3),
                  ("σ lặp lại slider Z (mm)", ("slider", "z", "repeat_sigma_mm"), 3),
                  ("Rơ X (mm)", ("slider", "x", "backlash_mm"), 3), ("Rơ Z (mm)", ("slider", "z", "backlash_mm"), 3),
                  ("p95 độ lắc xe trượt (°)", ("wobble_p95_deg",), 4)),
           "en": (("Slider repeatability σ X (mm)", ("slider", "x", "repeat_sigma_mm"), 3),
                  ("Slider repeatability σ Z (mm)", ("slider", "z", "repeat_sigma_mm"), 3),
                  ("Backlash X (mm)", ("slider", "x", "backlash_mm"), 3),
                  ("Backlash Z (mm)", ("slider", "z", "backlash_mm"), 3),
                  ("Carriage wobble p95 (°)", ("wobble_p95_deg",), 4))}


def e0_tables(ev: dict, lang: str) -> list[tuple]:
    """T4, E0 part (results/E0/summary.json)."""
    rows = []
    for label, path, nd in E0_ROWS[lang]:
        v = ev
        for k in path:
            v = (v or {}).get(k) if isinstance(v, dict) else None
        rows.append([label, fmt(v, nd)])
    return [("E0", HEADERS[lang]["E0"], rows)]


BUILDERS = {"E1": e1_tables, "E2": e2_tables, "E3": e3_tables, "E2r": e2r_tables, "E0": e0_tables}


def markdown(head, rows, caption) -> str:
    out = [f"**{caption}**", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def latex(head, rows, caption, label) -> str:
    def esc(s: str) -> str:
        return (s.replace("%", r"\%").replace("_", r"\_").replace("σ", r"$\sigma$").replace("°", r"$^\circ$")
                .replace("—", "---").replace("·", r"$\cdot$").replace("<", r"$<$")
                .replace(r"τ*\_t", r"$\tau^*_t$").replace("≥", r"$\geq$").replace("≤", r"$\leq$")
                .replace("> ", r"$>$ ")
                .replace("−", "$-$").replace("→", r"$\rightarrow$"))
    cols = "l" + "r" * (len(head) - 1)
    out = [r"\begin{table}[t]", r"\centering", rf"\caption{{{esc(caption)}}}", rf"\label{{{label}}}",
           rf"\begin{{tabular}}{{{cols}}}", r"\toprule", " & ".join(esc(h) for h in head) + r" \\", r"\midrule"]
    out += [" & ".join(esc(c) for c in r) + r" \\" for r in rows]
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(out) + "\n"


def render(evals: list[dict], lang: str = "vi") -> tuple[str, str]:
    md, tex = [], []
    for ev in evals:
        exp = ev.get("experiment")
        if exp not in BUILDERS:
            raise SystemExit(f"unknown experiment {exp!r}")
        for key, head, rows, *cap in BUILDERS[exp](ev, lang):
            caption = CAPTIONS[lang][cap[0] if cap else key]
            if key == "E2r":
                caption = caption.format(tau=fmt((ev.get("tau") or {}).get("tau_t_mm")) + " mm")
            md.append(markdown(head, rows, caption))
            tex.append(latex(head, rows, caption, f"tab:{key.lower()}"))
    return "\n".join(md), "\n".join(tex)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--eval", nargs="+", required=True)
    parser.add_argument("--out", required=True, help="output prefix: writes <out>.md and <out>.tex")
    parser.add_argument("--lang", choices=("vi", "en"), default="vi")
    add_log_args(parser)
    args = parser.parse_args(argv)
    evals = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.eval]
    md, tex = render(evals, args.lang)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    output_file(out, ".md").write_text(md, encoding="utf-8")
    output_file(out, ".tex").write_text(tex, encoding="utf-8")
    exps = sorted({e.get("experiment") for e in evals})
    log_tool_run("+".join(exps), "make_tables", inputs=args.eval, log_root=args.log_root, run_id=args.run_id,
                 outputs={"markdown": str(output_file(out, ".md")), "latex": str(output_file(out, ".tex")),
                          "lang": args.lang})
    print(f"wrote {output_file(out, '.md')} and {output_file(out, '.tex')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
