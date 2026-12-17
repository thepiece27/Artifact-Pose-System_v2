"""K4: make_figures writes the F2 / F3 / F4 data as CSV + a stand-alone plot script;
it plots only when matplotlib is importable (not a server requirement)."""
import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SERVER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVER / "tools" / "experiments"))
import make_figures  # noqa: E402


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture()
def evals(tmp_path):
    e1 = tmp_path / "E1" / "eval.json"
    e1.parent.mkdir()
    e1.write_text(json.dumps({"experiment": "E1", "gt_floor": {"residual_rms_norm_mm": 0.31,
                                                               "residual_rms_inliers_norm_mm": 0.22}}),
                  encoding="utf-8")
    for name in ("eval_units.csv", "eval_units_odometry.csv"):
        with open(e1.parent / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["arm", "session_id", "pose_index", "e_t_first"])
            w.writerows([["M1", "S", 0, 6.1], ["M1", "S", 1, 7.3], ["M4", "S", 0, 0.9], ["M4", "S", 1, ""]])
    curves = [{"pipeline": "P2", "offset_type": kind, "surface": surf, "lighting": "L1", "unit": unit,
               "level_nominal": lv, "level_measured": lv, "n_pairs": 10, "far_out": far,
               "far_out_wilson_ci95": [max(0.0, far - 0.1), min(1.0, far + 0.1)], "fp_regions_per_image": far,
               "ai_input_quality": {"candidate_recall": 1.0 - far / 4, "candidates_per_image": 2.0}}
              for kind, unit, levels in (("translation", "mm", (0, 2, 5, 10, 20)), ("rotation_synth", "deg",
                                                                                    (0, 0.5, 1, 2, 4)))
              for surf, k in (("matte", 0.01), ("glossy", 0.04)) for lv, far in ((lv, min(1.0, k * lv)) for lv in levels)]
    taus = [{"pipeline": "P2", "surface": "glossy", "lighting": "L1", "margin": 0.05, "tau": 1.4, "ci95": [1.0, 2.1],
             "censored": False}, {"pipeline": "P2", "surface": "matte", "lighting": "L1", "margin": 0.05,
                                  "tau": 20.0, "ci95": None, "censored": True}]
    e3 = tmp_path / "E3.json"
    e3.write_text(json.dumps({"experiment": "E3", "tolerance": {"curves": curves, "tau_t": taus}}), encoding="utf-8")
    e2 = tmp_path / "E2r.json"
    e2.write_text(json.dumps({"experiment": "E2r", "residuals": [
        {"trial": i, "step": s, "t_norm_mm": t, "R_norm_deg": r} for i in range(4)
        for s, t, r in (("a", 12.0 + i, 3.0), ("b", 4.0 + i, 0.8), ("c", 0.6 + 0.1 * i, 0.7))]}), encoding="utf-8")
    return e1, e3, e2


def test_csv_and_plot_script_without_matplotlib(evals, tmp_path, monkeypatch, capsys):
    e1, e3, e2 = evals
    monkeypatch.setattr(make_figures, "have_matplotlib", lambda: False)
    out = tmp_path / "fig"
    assert make_figures.main(["--e1", str(e1), "--e1-gt", "odometry", "--e3", str(e3), "--e2r", str(e2),
                              "--out", str(out), "--log-root", str(tmp_path / "logs")]) == 0
    assert "matplotlib not found" in capsys.readouterr().out
    f2 = read_csv(out / "F2_e1_et.csv")
    assert [(r["method"], float(r["e_t_first_mm"])) for r in f2] == [("M1", 6.1), ("M1", 7.3), ("M4", 0.9)]
    assert read_csv(out / "F2_floor.csv")[0]["value_mm"] == "0.22"              # inlier residual preferred
    f3 = read_csv(out / "F3_tolerance.csv")
    assert len(f3) == 20 and f3[0]["far_out_lo"] == "0.0" and f3[3]["candidate_recall"] == "0.975"
    tau = read_csv(out / "F3_tau.csv")
    assert [(r["surface"], r["tau"], r["lo"], r["censored"]) for r in tau] == [("glossy", "1.4", "1.0", "False"),
                                                                              ("matte", "20.0", "", "True")]
    assert len(read_csv(out / "F4_residuals.csv")) == 12
    script = (out / "plot_figures.py").read_text(encoding="utf-8")
    compile(script, "plot_figures.py", "exec")                                   # valid stand-alone script
    assert "import matplotlib" in script and "from app" not in script and "_common" not in script
    assert not list(out.glob("*.png"))


def test_board_gt_has_no_floor_and_missing_inputs_fail(evals, tmp_path, monkeypatch):
    e1, e3, _ = evals
    monkeypatch.setattr(make_figures, "have_matplotlib", lambda: False)
    out = tmp_path / "fig"
    assert make_figures.main(["--e1", str(e1), "--out", str(out), "--log-root", str(tmp_path / "logs")]) == 0
    assert (out / "F2_e1_et.csv").is_file() and not (out / "F2_floor.csv").exists()
    old = tmp_path / "old_e3.json"
    old.write_text(json.dumps({"experiment": "E3", "summary": {}}), encoding="utf-8")
    with pytest.raises(SystemExit, match="tolerance"):
        make_figures.main(["--e3", str(old), "--out", str(out), "--log-root", str(tmp_path / "logs")])
    with pytest.raises(SystemExit):
        make_figures.main(["--out", str(out)])


@pytest.mark.skipif(importlib.util.find_spec("matplotlib") is None, reason="matplotlib not installed")
def test_plots_when_matplotlib_is_available(evals, tmp_path):
    e1, e3, e2 = evals
    out = tmp_path / "fig"
    assert make_figures.main(["--e1", str(e1), "--e3", str(e3), "--e2r", str(e2), "--out", str(out),
                              "--log-root", str(tmp_path / "logs")]) == 0
    for name in ("F2_e1_et", "F3_tolerance", "F4_replacement"):
        assert (out / f"{name}.png").is_file() and (out / f"{name}.pdf").is_file()
