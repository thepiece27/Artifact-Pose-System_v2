"""K4: tolerance curves, tau*_t, H2a TOST, H2b slopes, AI-input block (eval_change v1.4).

Fake replay records with a KNOWN relation between offset and false alarms:
the outcomes are set per (print, level) exactly, so FAR_out, candidate recall,
tau*_t (log-linear interpolation) and the sign of the slopes / TOST verdicts
are known in closed form.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

SERVER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVER / "tools" / "experiments"))
import eval_change  # noqa: E402

from app.experiments.stats import wilson_ci  # noqa: E402

GT_BOX = [100.0, 100.0, 120.0, 120.0]
INSIDE = [101.0, 101.0, 119.0, 119.0]
OUTSIDE = [300.0, 300.0, 320.0, 320.0]
LEVELS = (0.0, 2.0, 5.0, 10.0, 20.0)


def region(box, score=0.5):
    return {"bbox_ref_xyxy": list(box), "score": score}


class Fake:
    """Replay rows + GT + pair meta built pair by pair."""

    def __init__(self):
        self.rows, self.gts, self.meta = [], {}, {}

    def add(self, pid, *, code="P2", surface="glossy", print_id="G1", kind="none", level=0.0, changed=False,
            n_out=0, covered=True, score=None, source=None, lighting="L1", schema="cita.pairs.v2", measured=None,
            axis="yaw"):
        regions = [region(OUTSIDE) for _ in range(n_out)]
        if changed and covered:
            regions.append(region(INSIDE, 0.9))
        self.rows.append({"arm": code, "input": {"pair_id": pid},
                          "output": {"regions": regions, "image_score": score if score is not None else
                                     float(len(regions))}, "timing_ms": {"total": 12.0}})
        self.gts[pid] = {"changes": [{"bbox_ref_xyxy": GT_BOX, "size_mm": 3.0}] if changed else []}
        m = {"schema": schema, "pair_set": "set", "session_id": "S", "offset_type": kind, "surface": surface,
             "lighting": lighting, "print_id": print_id, "current_image": f"{pid}.png", "offset_mm": None,
             "offset_deg": None, "command": None, "source_image": None, "rotation_deg": None,
             "offset_t_norm_mm": None, "offset_R_norm_deg": None}
        if kind == "translation":
            m.update(command={"x_mm": level, "z_mm": 0.0}, offset_t_norm_mm=level if measured is None else measured)
        elif kind == "rotation_synth":
            m.update(rotation_deg=level, offset_R_norm_deg=level, source_image=source, rotation_axis=axis)
        elif kind == "replacement":
            m.update(offset_t_norm_mm=level[0], offset_R_norm_deg=level[1])
        self.meta[pid] = m
        return pid

    def evaluate(self, n_boot=200):
        return eval_change.evaluate(self.rows, self.gts, meta=self.meta, n_boot=n_boot)


def translation_design(fake, surface, prints, far_by_level, *, code="P2", per_cell=10, miss_by_level=None):
    """Per (print, level): ``per_cell`` pairs, half changed; round(far * per_cell) pairs get an outside
    region; round(miss * n_changed) changed pairs are not covered."""
    for pr in prints:
        for lvl, far in zip(LEVELS, far_by_level):
            k_out = int(round(far * per_cell))
            n_miss = int(round((miss_by_level[LEVELS.index(lvl)] if miss_by_level else 0.0) * per_cell / 2))
            for i in range(per_cell):
                changed = i % 2 == 1
                fake.add(f"{code}_{pr}_t{lvl:g}_{i}", code=code, surface=surface, print_id=pr,
                         kind="none" if lvl == 0 else "translation", level=lvl, changed=changed, n_out=int(i < k_out),
                         covered=not (changed and (i // 2) < n_miss))


def by(rows, **kw):
    return [r for r in rows if all(r.get(k) == v for k, v in kw.items())]


# ------------------------------------------------------------------ closed forms
def test_wilson_ci_known_values():
    lo, hi = wilson_ci(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-4)
    lo, hi = wilson_ci(5, 10)
    assert (lo, hi) == (pytest.approx(0.2366, abs=1e-4), pytest.approx(0.7634, abs=1e-4))
    assert wilson_ci(0, 0) is None


def test_tau_star_log_linear_interpolation():
    t = eval_change.tau_star([0, 5, 10], [0.0, 0.0, 0.10], [1.0, 1.0, 1.0], 0.05)
    assert t["tau"] == pytest.approx(np.sqrt(6 * 11) - 1) and t["binding"] == "far_out" and not t["censored"]
    t = eval_change.tau_star([0, 5, 10], [0.0, 0.0, 0.0], [0.9, 0.9, 0.7], 0.05)
    assert t["tau"] == pytest.approx(6 ** 0.75 * 11 ** 0.25 - 1) and t["binding"] == "candidate_recall"
    t = eval_change.tau_star([0, 5, 10], [0.0, 0.02, 0.04], [1.0, 1.0, 0.97], 0.05)
    assert t["tau"] == 10 and t["censored"] == "right" and t["binding"] is None        # "> d_max"
    t = eval_change.tau_star([0, 2, 5], [0.0, 0.2, 0.3], [1.0, 1.0, 1.0], 0.05)        # fails at the first level
    assert t["tau"] == 2 and t["censored"] == "left" and t["binding"] == "far_out"     # "< d_min"
    t = eval_change.tau_star([0, 5, 10], [0.0, 0.0, 0.10], [1.0, 1.0, 1.0], 0.05)
    assert t["censored"] is None
    t = eval_change.tau_star([0, 5, 10], [0.0, 0.0, 0.1], [np.nan, 0.2, 0.0], 0.05)
    assert t["criteria"] == ["far_out"] and t["tau"] == pytest.approx(np.sqrt(66) - 1)
    # first crossing, not the last level where it holds again
    t = eval_change.tau_star([0, 2, 5, 10, 20], [0.0, 0.0, 0.1, 0.0, 0.0], [1, 1, 1, 1, 1], 0.05)
    assert 2 < t["tau"] < 5 and t["censored"] is None


# ------------------------------------------------------------------ curves and tau*
@pytest.fixture(scope="module")
def translation_result():
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.0, 0.0, 0.1, 0.5, 0.9))
    translation_design(f, "matte", ("M1", "M2"), (0.0, 0.0, 0.0, 0.0, 0.1))
    translation_design(f, "glossy", ("G1", "G2"), (0.0, 0.0, 0.1, 0.5, 0.9), code="P4")
    return f.evaluate()


def test_curves_use_measured_levels_and_known_rates(translation_result):
    tol = translation_result["tolerance"]
    assert tol["skipped"] == {} and tol["n_pairs_used"] == len(translation_result["per_pair"])
    gl = sorted(by(tol["curves"], pipeline="P2", surface="glossy", offset_type="translation"),
                key=lambda r: r["level_nominal"])
    assert [r["level_measured"] for r in gl] == list(LEVELS)
    assert [r["far_out"] for r in gl] == pytest.approx([0.0, 0.0, 0.1, 0.5, 0.9])
    assert all(r["n_pairs"] == 20 and r["n_prints"] == 2 for r in gl)
    assert gl[0]["far"] == 0.0 and gl[0]["far_wilson_ci95"] == pytest.approx(wilson_ci(0, 10))
    assert all(r["ai_input_quality"]["candidate_recall"] == 1.0 for r in gl)
    p4 = by(tol["curves"], pipeline="P4")
    assert p4 and all("ai_input_quality" not in r for r in p4)       # YOLO output: no AI-input metrics


def test_tau_star_per_surface(translation_result):
    taus = {(t["pipeline"], t["surface"], t["margin"]): t for t in translation_result["tolerance"]["tau_t"]}
    assert {k[0] for k in taus} == {"P2"}                            # not for YOLO outputs
    g, m = taus[("P2", "glossy", 0.05)], taus[("P2", "matte", 0.05)]
    assert g["primary"] and g["tau"] == pytest.approx(np.sqrt(3 * 6) - 1) and g["binding"] == "far_out"
    assert m["tau"] == pytest.approx(np.sqrt(11 * 21) - 1)
    assert g["ci95"][0] <= g["tau"] <= g["ci95"][1] and g["n_prints"] == 2
    # sensitivity margins: 2 pp is stricter, 10 pp looser
    assert taus[("P2", "glossy", 0.02)]["tau"] < g["tau"] < taus[("P2", "glossy", 0.10)]["tau"]
    assert (g["d_min"], g["d_max"]) == (2.0, 20.0) and g["censored"] is None
    assert set(g["n_boot_censored"]) == {"left", "right"}


def test_tau_star_censoring_in_the_pipeline():
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.0, 0.5, 0.6, 0.7, 0.9))          # fails already at 2 mm
    translation_design(f, "matte", ("M1", "M2"), (0.0,) * 5)                          # never crosses
    taus = {t["surface"]: t for t in f.evaluate(n_boot=50)["tolerance"]["tau_t"] if t["primary"]}
    assert (taus["glossy"]["censored"], taus["glossy"]["tau"]) == ("left", 2.0)
    assert (taus["matte"]["censored"], taus["matte"]["tau"]) == ("right", 20.0)


def test_tau_star_recall_binding():
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.0,) * 5, miss_by_level=(0.0, 0.0, 0.0, 0.4, 0.4))
    t = [x for x in f.evaluate()["tolerance"]["tau_t"] if x["margin"] == 0.05][0]
    # recall 1, 1, 1, 0.6: crossing at 5 + (0.05 / 0.40) of the way in log(1 + d) to 10
    assert t["binding"] == "candidate_recall"
    assert t["tau"] == pytest.approx(np.expm1(np.log(6) + 0.125 * (np.log(11) - np.log(6))))


def test_h2b_slope_difference_has_the_known_sign(translation_result):
    fp = [e for e in translation_result["tolerance"]["h2b_slopes"]
          if e["pipeline"] == "P2" and e["metric"] == "fp_regions_per_image"][0]
    assert fp["primary"] and fp["slopes"]["glossy"]["slope"] > fp["slopes"]["matte"]["slope"] > 0
    c = fp["contrasts"][0]
    assert (c["a"], c["b"], c["exploratory"]) == ("glossy", "matte", False)
    assert c["diff"] > 0 and c["excludes_zero"] and c["ci95"][0] > 0
    # reversed relation -> negative difference
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.0, 0.0, 0.0, 0.0, 0.1))
    translation_design(f, "matte", ("M1", "M2"), (0.0, 0.0, 0.1, 0.5, 0.9))
    c = [e for e in f.evaluate()["tolerance"]["h2b_slopes"] if e["metric"] == "fp_regions_per_image"][0]["contrasts"][0]
    assert c["diff"] < 0 and c["excludes_zero"] and c["ci95"][1] < 0


def test_h2b_flat_surfaces_ci_contains_zero():
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.1,) * 5)
    translation_design(f, "matte", ("M1", "M2"), (0.1,) * 5)
    c = [e for e in f.evaluate()["tolerance"]["h2b_slopes"] if e["metric"] == "fp_regions_per_image"][0]["contrasts"][0]
    assert abs(c["diff"]) < 1e-12 and not c["excludes_zero"]


# ------------------------------------------------------------------ H2a TOST
def rotation_design(f, *, extra_out_at=None, extra_axis=("yaw", "pitch"), extra=0.4, prints=("G1", "G2"),
                    per_print=20, surface="glossy", levels=(0.5, 1.0, 2.0, 4.0)):
    for pr in prints:
        for i in range(per_print):
            changed = i % 2 == 1
            src = f.add(f"{surface}_{pr}_z{i}", print_id=pr, changed=changed, n_out=int(i % 10 == 0), surface=surface)
            for axis in ("yaw", "pitch"):
                for ang in levels:
                    bump = ang == extra_out_at and axis in extra_axis and (i // 2) % 10 < round(extra * 10)
                    f.add(f"{src}_rot_{axis}{ang:g}", print_id=pr, kind="rotation_synth", level=ang, axis=axis,
                          changed=changed, n_out=int(i % 10 == 0 or bump), source=f"{src}.png", surface=surface)
    return f.evaluate()


def test_tost_per_surface_axis_level_and_h2a_intersection_union():
    tol = rotation_design(Fake())["tolerance"]
    prim = [t for t in tol["h2a_tost"] if t["primary"]]
    assert {(t["axis"], t["level_deg"], t["metric"]) for t in prim} == {
        (a, lv, m) for a in ("yaw", "pitch") for lv in (0.5, 1.0, 2.0, 4.0) for m in ("far_out", "candidate_recall")}
    pooled = [t for t in tol["h2a_tost"] if not t["primary"]]
    assert {t["axis"] for t in pooled} == {"all"} and len(pooled) == 8                # secondary only
    for t in tol["h2a_tost"]:
        assert t["diff"] == 0.0 and t["equivalent"] and t["n_units"] == 40           # 40 source images
        assert t["n_paired"] == (40 if t["metric"] == "far_out" else 20)           # recall: changed sources only
        assert t["ci90"] == [0.0, 0.0] and t["p_tost"] < 0.05
    (h,) = tol["h2a"]
    assert h["supported"] and h["n_tests"] == 16 and h["missing_levels"] == [] and not h["exploratory"]
    yaw = sorted((r for r in tol["curves"] if r["offset_type"] == "rotation_synth" and r["axis"] == "yaw"),
                 key=lambda r: r["level_nominal"])
    assert [r["level_nominal"] for r in yaw] == [0.0, 0.5, 1.0, 2.0, 4.0] and yaw[1]["n_pairs"] == 40


def test_one_failing_axis_level_rejects_h2a_for_the_surface():
    tol = rotation_design(Fake(), extra_out_at=4.0, extra_axis=("pitch",))["tolerance"]
    by_key = {(t["axis"], t["level_deg"], t["metric"]): t for t in tol["h2a_tost"]}
    p4 = by_key[("pitch", 4.0, "far_out")]
    assert p4["diff"] > 0.3 and not p4["equivalent"] and p4["ci90"][0] > 0.05 and p4["p_tost"] > 0.5
    assert by_key[("yaw", 4.0, "far_out")]["equivalent"] and by_key[("pitch", 2.0, "far_out")]["equivalent"]
    (h,) = tol["h2a"]
    assert not h["supported"] and h["failing"] == ["pitch4:far_out"]


def test_h2a_needs_every_level_and_framed_is_exploratory():
    f = Fake()
    rotation_design(f, levels=(0.5, 1.0, 2.0))                                       # 4 deg not captured
    rotation_design(f, surface="framed", prints=("F1",))
    verdicts = {h["surface"]: h for h in f.evaluate(n_boot=50)["tolerance"]["h2a"]}
    assert not verdicts["glossy"]["supported"] and verdicts["glossy"]["missing_levels"] == ["pitch4", "yaw4"]
    assert verdicts["framed"]["exploratory"] and verdicts["framed"]["supported"]


# ------------------------------------------------------------------ AI-input block, summary keys
def test_one_match_rule_for_every_metric():
    """G3b: match <=> IoU >= 0.25 OR candidate centre inside the GT box; 'outside' = matches no box;
    'covered' = >= 1 candidate matches it (not one-to-one). A GT centre inside a candidate is NOT enough."""
    big, gt = [95, 95, 165, 115], [100, 100, 110, 110]
    assert not eval_change.covers(big, gt) and not eval_change.inside_gt(big, [{"bbox_ref_xyxy": gt}])
    assert eval_change.covers([104, 104, 108, 108], gt)                               # centre inside, IoU small
    f = Fake()
    pid = f.add("two", changed=True, covered=False)                                  # one candidate on two boxes
    f.gts[pid]["changes"] = [{"bbox_ref_xyxy": [100, 100, 120, 120], "size_mm": 3.0},
                             {"bbox_ref_xyxy": [110, 100, 130, 120], "size_mm": 8.0}]
    f.rows[-1]["output"]["regions"] = [region([105, 100, 125, 120])]                 # IoU 0.6 with both
    pid = f.add("big", changed=True, covered=False)                                  # contains the GT centre only
    f.gts[pid]["changes"] = [{"bbox_ref_xyxy": gt, "size_mm": 20.0}]
    f.rows[-1]["output"]["regions"] = [region(big)]
    f.add("u", n_out=2)
    for code in ("P4", "P3v"):
        f.add(f"y_{code}", code=code, changed=True)
    res = f.evaluate()
    ai = res["ai_input_quality"]
    assert set(ai["pipelines"]) == {"P2"} and set(ai["excluded"]) == {"P4", "P3v"}
    p2 = ai["pipelines"]["P2"]
    assert p2["candidate_recall"] == pytest.approx(2 / 3) and p2["n_gt"] == 3
    assert res["summary"]["P2"]["recall"] == pytest.approx(1 / 3)                     # greedy one-to-one: 1 of 3
    assert p2["candidate_recall_by_size"] == {"small": 1.0, "medium": 1.0, "large": 0.0}
    assert p2["candidates_per_image"] == pytest.approx(4 / 3)
    s = res["summary"]["P2"]
    assert s["far_out"] == pytest.approx(2 / 3) and s["fp_regions_per_image"] == 1.0  # "big" and "u"
    assert s["far"] == 1.0 and s["far_wilson_ci95"] == pytest.approx(wilson_ci(1, 1))
    assert s["time_ms"]["median"] == 12.0
    assert "candidate_recall" not in s and "class_macro_f1" in s


def test_v1_pairs_skipped_without_changing_the_summary():
    f = Fake()
    translation_design(f, "glossy", ("G1",), (0.0, 0.0, 0.1, 0.5, 0.9))
    for m in f.meta.values():
        m["schema"] = "cita.pairs.v1"
    with_meta = f.evaluate(n_boot=50)
    without = eval_change.evaluate(f.rows, f.gts, n_boot=50)
    assert with_meta["tolerance"]["curves"] == [] and with_meta["tolerance"]["skipped"] == {
        "not cita.pairs.v2 (run measure_pair_offsets.py)": 50}
    old_keys = ("n_pairs", "roc_auc", "false_alarm_rate_unchanged", "false_alarm_ci95", "precision", "recall",
                "f1", "recall_by_size", "sensitivity_vs_offset", "sensitivity_vs_offset_deg")
    for k in old_keys:
        assert with_meta["summary"]["P2"][k] == without["summary"]["P2"][k]


def test_translation_without_measurement_is_skipped():
    f = Fake()
    translation_design(f, "glossy", ("G1",), (0.0,) * 5)
    for m in f.meta.values():
        if m["offset_type"] == "translation":
            m["offset_t_norm_mm"] = None
    assert f.evaluate(n_boot=20)["tolerance"]["skipped"] == {"no measured offset": 40}


# ------------------------------------------------------------------ replacement cross-check
def test_replacement_band_from_curves():
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.0, 0.0, 0.1, 0.5, 0.9))
    for pr in ("G1", "G2"):                                 # rotation_synth: FAR_out 0 at every level
        for i in range(10):
            for ang in (0.5, 1.0, 2.0, 4.0):
                f.add(f"{pr}_r{i}_{ang:g}", print_id=pr, kind="rotation_synth", level=ang, changed=i % 2 == 1)
    for i in range(10):                                     # replacement at 10 mm / 1 deg, half with outside regions
        f.add(f"rep{i}", print_id="G1", kind="replacement", level=(10.0, 1.0), n_out=int(i < 5))
    chk = f.evaluate(n_boot=50)["tolerance"]["replacement_check"]
    assert len(chk) == 1 and chk[0]["n_pairs"] == 10 and chk[0]["far_out"] == 0.5 and chk[0]["exploratory"]
    assert chk[0]["band"] == pytest.approx([0.5, 0.5]) and chk[0]["consistent"] and chk[0]["n_extrapolated"] == 0


# ------------------------------------------------------------------ CLI on a v2 pair set
def test_main_writes_tolerance_block_and_new_csv_columns(tmp_path):
    f = Fake()
    translation_design(f, "glossy", ("G1", "G2"), (0.0, 0.0, 0.1, 0.5, 0.9))
    pairs = []
    for pid, m in f.meta.items():
        gt = f"gt_{pid}.json"
        (tmp_path / gt).write_text(json.dumps({"pair_id": pid, **f.gts[pid]}), encoding="utf-8")
        pairs.append({"pair_id": pid, "golden_image": "golden.png", "current_image": m["current_image"], "gt": gt,
                      "offset_mm": m["command"]["x_mm"] if m["command"] else 0.0, "offset_deg": 0.0,
                      **{k: m[k] for k in ("offset_type", "surface", "lighting", "print_id", "command",
                                           "offset_t_norm_mm") if m[k] is not None},
                      "offset_R_norm_deg": 0.0})
    (tmp_path / "pairs.json").write_text(json.dumps({"schema": "cita.pairs.v2", "session_id": "S", "split": "test",
                                                     "pairs": pairs}), encoding="utf-8")
    log = tmp_path / "r.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in f.rows) + "\n", encoding="utf-8")
    out = tmp_path / "ev"
    assert eval_change.main(["--logs", str(log), "--pairs", str(tmp_path), "--out", str(out), "--n-boot", "50",
                             "--log-root", str(tmp_path / "logs")]) == 0
    ev = json.loads((tmp_path / "ev.json").read_text(encoding="utf-8"))
    assert {"ai_input_quality", "tolerance", "summary"} <= set(ev)
    t = [x for x in ev["tolerance"]["tau_t"] if x["primary"]][0]
    assert t["tau"] == pytest.approx(np.sqrt(18) - 1)
    head = (tmp_path / "ev_pairs.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
    assert head[:10] == ["pipeline", "pair_id", "changed", "image_score", "n_regions", "n_gt", "tp", "offset_mm",
                         "offset_deg", "roi_afd_px"]
    assert {"n_out", "n_covered", "offset_type", "surface", "level_measured"} <= set(head)
