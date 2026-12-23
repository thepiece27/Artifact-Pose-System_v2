"""v2.3 (B4): per-print E3 statistics: slopes, exact sign-flip test, failed frames, P0 inside the ROI, F5 data."""
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import eval_e3_prints as E  # noqa: E402
import make_figures  # noqa: E402

POS = [(0, 0), (2, 0), (5, 0), (10, 0), (20, 0), (0, 5), (0, 10), (0, 20)]
GT = [{"bbox_ref_xyxy": [40, 40, 60, 60], "class": "scratch", "size_mm": 5.0}]
HIT, FALSE = [41, 41, 59, 59], [70, 70, 80, 80]


def make(root, prints, *, failed=lambda code, pid, stage, x, z, r: False, outlier=False, exposure=60000, false_x=99,
         version="v2.3", p0_boxes=()):
    """prints: {print_id: (surface, slope_x, slope_z)}; image_score of P2 = 0.1 + slope * mm (PN: + 0.05)."""
    rows, dirs = [], []
    for pid, (surface, kx, kz) in prints.items():
        d = root / f"test_{pid}"
        d.mkdir(parents=True)
        pairs = []
        for stage in (0, 1):
            (d / f"gt_S{stage}.json").write_text(json.dumps({"split": "test", "stage": stage, "changes": GT if stage else []}))
            for x, z in POS:
                for r in range(3):
                    name = f"{pid}_S{stage}_x{x}_z{z}_r{r}"
                    pairs.append({"pair_id": name, "golden_image": "g.png", "current_image": "c.png", "gt": f"gt_S{stage}.json",
                                  "command": {"x_mm": x, "z_mm": z}, "stage": stage, "print_id": pid, "surface": surface})
                    for code in ("P2", "PN", "P0"):
                        bad = failed(code, pid, stage, x, z, r)
                        boxes = ([HIT] if stage else []) + ([FALSE] if x >= false_x and code == "PN" else [])
                        boxes += [list(b) for b in p0_boxes] if code == "P0" else []
                        score = 0.1 + kx * x + kz * z + 0.05 * (code == "PN") + (0.4 if outlier and r == 2 else 0.0)
                        rows.append({"arm": code, "input": {"pair_id": name}, "status": "registration_failed" if bad else "ok",
                                     "output": {"registration_version": version, "image_score": None if bad else score,
                                                "regions": [] if bad else [{"bbox_ref_xyxy": b, "score": 1.0} for b in boxes]}})
        man = {"schema": "cita.pairs.v2", "split": "test", "camera": {"exposure_time_us": exposure}, "pairs": pairs,
               "roi": {"polygon_ref_px": [[0, 0], [100, 0], [100, 100], [0, 100]], "size_mm": [100, 100]}}
        (d / "pairs.json").write_text(json.dumps(man))
        dirs.append(str(d))
    log = root / "log.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in rows))
    return [str(log)], dirs


def run(root, logs, dirs, pairing=""):
    assert E.main(["--logs", *logs, "--pairs", *dirs, "--pairing", pairing, "--out", str(root / "res"), "--log-root",
                   str(root / "logs")]) == 0
    return json.loads((root / "res.json").read_text(encoding="utf-8"))


def pick(res, print_id, code):
    return next(p for p in res["prints"] if (p["print_id"], p["pipeline"]) == (print_id, code))


@pytest.mark.parametrize("n,p_min,descriptive", [(3, 1 / 8, True), (4, 1 / 16, True), (5, 1 / 32, False)])
def test_known_slopes_and_smallest_p(tmp_path, capsys, n, p_min, descriptive):
    prints = {}
    for i in range(n):
        prints[f"M{i}"], prints[f"G{i}"] = ("matte", 0.002, 0.001), ("glossy", 0.005 + 0.001 * i, 0.001)
    logs, dirs = make(tmp_path, prints, outlier=True)          # one odd frame per position: the median ignores it
    res = run(tmp_path, logs, dirs, ",".join(f"M{i}:G{i}" for i in range(n)))
    assert pick(res, "M0", "P2")["slope_X"] == pytest.approx(0.002) and pick(res, "G0", "P2")["slope_X"] == pytest.approx(0.005)
    x = next(h for h in res["h2b"] if h["primary"])
    assert (x["pipeline"], x["axis"], x["n_pairs"], x["n_glossy_steeper"]) == ("P2", "X", n, n)
    assert x["median_diff"] == pytest.approx(0.003 + 0.001 * (n - 1) / 2)
    assert x["p_one_sided"] == x["p_min_attainable"] == p_min and x["descriptive_only"] is descriptive
    assert ("chỉ báo mô tả" in capsys.readouterr().out) is descriptive
    z = next(h for h in res["h2b"] if h["pipeline"] == "P2" and h["axis"] == "Z")       # same slope: no effect on Z
    assert z["median_diff"] == pytest.approx(0, abs=1e-12) and not z["primary"]
    assert "image_score" not in pick(res, "M0", "P0") and pick(res, "M0", "P0")["slope_X"] is None


def test_sign_flip_is_exact():
    assert E.sign_flip_p([1.0, 2.0, -0.5]) == (2 / 8, 1 / 8)                  # sums >= 2.5: 3.5 and 2.5
    assert E.sign_flip_p([-1.0, -1.0, -1.0])[0] == 1.0 and E.sign_flip_p([]) == (None, None)


def test_failed_frames_never_improve_a_score(tmp_path, capsys):
    prints = {"M0": ("matte", 0.002, 0.001), "G0": ("glossy", 0.005, 0.001)}
    a, b = tmp_path / "a", tmp_path / "b"
    base = run(a, *make(a, prints, false_x=20), "M0:G0")
    fail = run(b, *make(b, prints, false_x=20, failed=lambda c, pid, s, x, z, r: c == "PN" and x == 20), "M0:G0")
    p, q = pick(base, "M0", "PN"), pick(fail, "M0", "PN")
    assert p["failure_rate"] == 0 and q["failure_rate"] == pytest.approx(1 / 8)
    assert p["fa_drop"] == p["fa_failed"] == pytest.approx(1 / 8)
    assert q["fa_drop"] == 0 and q["fa_failed"] == pytest.approx(1 / 8)        # (i) hides them, (ii) does not
    assert q["recall"] == pytest.approx(7 / 8) and p["recall"] == 1.0 and q["f1"] < 1.0
    assert fail["h3"]["fa_drop"]["p2_better"] == 0 and fail["h3"]["fa_failed"]["p2_better"] == 2
    assert "disagree" in fail["h3"]["warning"] and base["h3"]["warning"] is None and "WARNING" in capsys.readouterr().out
    assert fail["h3"]["failure_rate"] == {"n_prints": 2, "p2_better": 2, "pn_better": 0,
                                          "median_advantage_p2": pytest.approx(1 / 8)}


def test_a_position_lost_by_one_print_is_dropped_for_its_pair(tmp_path):
    prints = {"M0": ("matte", 0.002, 0.001), "G0": ("glossy", 0.005, 0.001)}
    res = run(tmp_path, *make(tmp_path, prints, failed=lambda c, pid, s, x, z, r: c == "P2" and pid == "G0" and x == 20), "M0:G0")
    pair = next(h for h in res["h2b"] if h["primary"])["pairs"][0]
    assert pair["n_positions"] == 4 and pair["positions_lost"] == [[20.0, 0.0]] and pair["diff"] == pytest.approx(0.003)


def test_p0_counts_only_regions_centred_in_the_painting(tmp_path):
    logs, dirs = make(tmp_path / "in", {"M0": ("matte", 0.002, 0.001)}, p0_boxes=([90, 40, 130, 60], [300, 300, 320, 320]))
    assert pick(run(tmp_path, logs, dirs), "M0", "P0")["regions_per_image"] == 0
    logs, dirs = make(tmp_path / "out", {"M0": ("matte", 0.002, 0.001)}, p0_boxes=([70, 40, 120, 60],))
    assert pick(run(tmp_path, logs, dirs), "M0", "P0")["regions_per_image"] == 1


def test_bad_input_is_refused(tmp_path):
    p = {"M0": ("matte", 0.002, 0.001)}
    la, da = make(tmp_path / "a", p)
    lb, db = make(tmp_path / "b", {"G0": ("glossy", 0.002, 0.001)}, exposure=20000)
    lc, dc = make(tmp_path / "c", p, version=None)
    for why, logs, dirs, pairing in (("ONE level", la + lb, da + db, ""), ("no record", la, da + make(
            tmp_path / "d", {"G1": ("glossy", 0.0, 0.0)})[1], ""), ("two records", la + la, da, ""),
            ("replayed before", lc, dc, ""), ("needs MATTE:GLOSSY", la, da, "M0:M0")):
        with pytest.raises(SystemExit, match=why):
            run(tmp_path, logs, dirs, pairing)


def test_figure_f5_data(tmp_path, monkeypatch):
    run(tmp_path, *make(tmp_path, {"M0": ("matte", 0.002, 0.001), "G0": ("glossy", 0.005, 0.001)}))
    monkeypatch.setattr(make_figures, "have_matplotlib", lambda: False)
    assert make_figures.main(["--e3-prints", str(tmp_path / "res.csv"), "--out", str(tmp_path / "fig"), "--log-root",
                              str(tmp_path / "logs")]) == 0
    with open(tmp_path / "fig" / "F5_prints.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2 * 3 * len(POS)                                        # S0 only
    compile((tmp_path / "fig" / "plot_figures.py").read_text(encoding="utf-8"), "plot_figures.py", "exec")
