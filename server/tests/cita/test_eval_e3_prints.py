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
         version="v2.3.1", p0_boxes=()):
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


def test_e2_mini_counts_per_re_placement(tmp_path, capsys):
    d, rows, pairs = tmp_path / "e2mini_P012", [], []
    d.mkdir()
    (d / "gt_S1.json").write_text(json.dumps({"split": "test", "stage": 1, "changes": GT}))
    for t in range(10):                                   # R09: every frame fails; R00: one frame fails; R01, R02: a false region
        for r in range(3):
            pid, bad = f"P012_R{t:02d}_r{r}", t == 9 or (t == 0 and r == 0)
            pairs.append({"pair_id": pid, "golden_image": "g.png", "current_image": "c.png", "gt": "gt_S1.json", "stage": 1,
                          "offset_type": "replacement", "trial": f"R{t:02d}", "print_id": "P012", "surface": "matte",
                          "offset_mm": None, "offset_deg": None, "gt_source": "board" if t < 9 else "none",
                          "offset_t_norm_mm": t + 0.1 * r if t < 9 else None, "offset_R_norm_deg": 0.5 if t < 9 else None})
            boxes = [HIT, [42, 42, 58, 58]] + ([FALSE] if t in (1, 2) else [])          # two regions on one damage: none outside
            rows.append({"arm": "P2", "input": {"pair_id": pid}, "status": "registration_failed" if bad else "ok",
                         "output": {"registration_version": "v2.3.1", "image_score": None if bad else 0.2,
                                    "regions": [] if bad else [{"bbox_ref_xyxy": b, "score": 1.0} for b in boxes]}})
    (d / "pairs.json").write_text(json.dumps({
        "schema": "cita.pairs.v2", "split": "test", "camera": {"exposure_time_us": 60000}, "pairs": pairs,
        "roi": {"polygon_ref_px": [[0, 0], [100, 0], [100, 100], [0, 100]], "size_mm": [100, 100]}}))
    log = tmp_path / "log.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in rows))
    argv = ["--logs", str(log), "--pairs", str(d), "--out", str(tmp_path / "e2"), "--log-root", str(tmp_path / "logs"), "--e2-mini"]
    assert E.main(argv) == 0
    text, res = capsys.readouterr().out, json.loads((tmp_path / "e2.json").read_text(encoding="utf-8"))
    m = res["prints"][0]
    assert (m["n_trials"], m["n_frames"], m["n_failed"]) == (10, 30, 4) and m["failure_rate"] == pytest.approx(4 / 30)
    assert m["fa_drop"] == pytest.approx(2 / 9) and m["fa_failed"] == pytest.approx((2 + 1 / 3 + 1) / 10)
    assert m["recall"] == pytest.approx(26 / 30)
    assert m["offset_mm"] == {"median": pytest.approx(4.1), "min": pytest.approx(0.1), "max": pytest.approx(8.1), "n": 9}
    assert "3 mm" in text and "không kiểm định" in text and "3 mm" in res["note"] and "p_one_sided" not in json.dumps(res)
    with open(tmp_path / "e2.csv", newline="", encoding="utf-8") as f:
        table = list(csv.DictReader(f))
    assert [r["trial"] for r in table] == [f"R{t:02d}" for t in range(10)] and table[9]["offset_mm"] == ""
    (d / "gt_S1.json").write_text(json.dumps({"split": "test", "stage": 1, "changes": []}))      # new golden: every region is false
    assert E.main(argv) == 0
    m = json.loads((tmp_path / "e2.json").read_text(encoding="utf-8"))["prints"][0]
    assert m["recall"] is None and m["fa_drop"] == 1.0 and m["regions_per_image"] == pytest.approx((7 * 2 + 2 * 3) / 9)
    with pytest.raises(SystemExit, match="no --pairing"):
        E.main([*argv, "--pairing", "P012:P112"])
    logs, dirs = make(tmp_path / "e3", {"M0": ("matte", 0.002, 0.001)})
    with pytest.raises(SystemExit, match="evaluated alone"):
        E.main(["--logs", *logs, "--pairs", *dirs, "--out", str(tmp_path / "x"), "--log-root", str(tmp_path / "logs"), "--e2-mini"])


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
