"""K5: Nishidate et al. 2024 baseline, our reimplementation (PN) and the SIFT-initialised ablation (PN+)."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import calibrate_thresholds  # noqa: E402
import eval_change  # noqa: E402
import make_tables  # noqa: E402
import replay_change  # noqa: E402
import synth  # noqa: E402
from app.experiments import registry  # noqa: E402
from app.experiments.profiles import load_profile  # noqa: E402
from app.experiments.trial_log import read_jsonl  # noqa: E402
from app.modules.change_detection import pipelines, regions, registration  # noqa: E402
from app.modules.change_detection.pipelines import run_pipeline  # noqa: E402


@pytest.fixture(scope="module")
def scene():
    sc = synth.make_scene(51)
    rng = np.random.default_rng(0)
    T_g = sc.T_gw()
    ref = sc.render(T_g, noise_sigma=1.0, rng=rng, supersample=3)
    roi = {"polygon_ref_px": sc.painting_polygon_image(T_g)}
    gt = [sc.damage_bbox_image(T_g, d) for d in synth.DEFAULT_DAMAGES]

    def view(c, rot, damaged):
        return sc.render(sc.pose_from_motion(c, rot), noise_sigma=1.0, rng=rng, supersample=3,
                         texture=sc.damaged_texture(synth.DEFAULT_DAMAGES) if damaged else None)
    return sc, ref, roi, gt, view


def hits(regions, gt):
    n = 0
    for g in gt:
        if any(g[0] <= (r["bbox_ref_xyxy"][0] + r["bbox_ref_xyxy"][2]) / 2 <= g[2] and
               g[1] <= (r["bbox_ref_xyxy"][1] + r["bbox_ref_xyxy"][3]) / 2 <= g[3] for r in regions):
            n += 1
    return n


def run(code, ref, cur, roi, sc, tau=0.1):
    cfg = load_profile(code, overrides={"inspection": {"threshold": {"tau": tau}}}).inspection
    return run_pipeline(code, reference=ref, current=cur, cfg=cfg, roi=roi, px_per_mm=sc.px_per_mm_golden())


def test_registry_profiles_and_attribution():
    assert {"PN", "PN+"} <= set(registry.PIPELINES)
    pn, pnp = load_profile("PN").inspection, load_profile("PN+").inspection
    assert (pn.registration, pn.photometric, pn.threshold.mode) == ("ecc_identity", "clahe_lab", "fixed")
    assert pnp.registration == "roi_homography" and pnp.photometric == "clahe_lab"
    assert pn.threshold.file != load_profile("P2").inspection.threshold.file   # own threshold file
    assert "OUR REIMPLEMENTATION" in pipelines.__doc__ and "our reimplementation" in registry.get("PN").description
    assert make_tables.E3_ORDER[-2:] == ["PN", "PN+"]


def test_small_offset_pn_aligns_and_detects_the_damage(scene):
    sc, ref, roi, gt, view = scene
    c, rot = [0.003, -0.002, 0.002], [0.2, -0.3, 0.1]                 # a few px: fixed-camera regime
    for code in ("PN", "PN+"):
        clean = run(code, ref, view(c, rot, False), roi, sc, tau=0.06)       # d of the clean pair stays below 0.04
        damaged = run(code, ref, view(c, rot, True), roi, sc, tau=0.06)
        assert clean["status"] == damaged["status"] == "ok" and damaged["ecc_ok"]
        assert clean["regions"] == [] and hits(damaged["regions"], gt) == len(gt)
        assert damaged["difference"] == "abs_L" and damaged["threshold"]["morphology"] == "open"
        assert damaged["image_score"] > clean["image_score"]


@pytest.mark.parametrize("c,rot", [([0.05, 0.0, 0.0], [0.0, 0.0, 0.0]), ([0.0, 0.0, 0.0], [0.0, 0.0, 17.0])])
def test_large_offset_pn_reports_ecc_failure_pn_plus_aligns(scene, c, rot):
    sc, ref, roi, gt, view = scene
    cur = view(c, rot, False)
    pn, pnp = run("PN", ref, cur, roi, sc), run("PN+", ref, cur, roi, sc)
    assert pn["status"] == "registration_failed" and pn["regions"] == [] and pn["image_score"] is None
    assert pn["ecc_ok"] is False
    assert pn["registration"]["quality"] == "ecc_failed" and pn["registration"]["ecc_failure"]
    assert pnp["status"] == "ok" and pnp["registration"]["quality"].startswith("roi_homography")
    assert pnp["regions"] == []                                        # unchanged pair, aligned


def test_pn_follows_the_order_of_the_paper(scene, monkeypatch):
    sc, ref, roi, _, view = scene
    cur, H, seen, blurs = view([0.003, -0.002, 0.002], [0.2, -0.3, 0.1], True), np.eye(3), [], []
    H[:2, 2] = 3.4, -2.6
    monkeypatch.setattr(registration, "_ecc", lambda r, c, *a: (seen.append((r, c)), (H, 0.99))[1])
    real_threshold, real_score = regions.threshold_map, regions.image_score
    monkeypatch.setattr(pipelines, "threshold_map", lambda *a, **k: (blurs.append(k["blur"]), real_threshold(*a, **k))[1])
    monkeypatch.setattr(pipelines, "image_score", lambda *a, **k: (blurs.append(k["blur"]), real_score(*a, **k))[1])
    out = run("PN", ref, cur, roi, sc)
    l_ref, l_cur = (cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(i, cv2.COLOR_BGR2LAB)[..., 0]) for i in (ref, cur))
    np.testing.assert_array_equal(seen[0][0], l_ref)                    # ECC gets the two L images after CLAHE
    np.testing.assert_array_equal(seen[0][1], l_cur)
    size = (ref.shape[1], ref.shape[0])
    soft = [cv2.GaussianBlur(i.astype(np.float32), (5, 5), 0) for i in (cv2.warpPerspective(l_cur, H, size), l_ref)]
    d = np.where(out["valid"] > 0, np.abs(soft[0] - soft[1]) / 255, 0)   # blur of each image, then the difference
    np.testing.assert_allclose(out["d"], d, atol=1e-6)
    assert out["image_score"] == pytest.approx(np.percentile(d[out["valid"] > 0], 99.9), abs=1e-6)     # no second blur
    assert blurs == [False, False]
    np.testing.assert_array_equal(out["aligned"], cv2.warpPerspective(cur, H, size))                   # colour, original
    mask, _ = regions.threshold_map(d, None, "fixed", 0.1, close=False, blur=False)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    np.testing.assert_array_equal(mask, cv2.dilate(cv2.erode(np.uint8(d > 0.1) * 255, kernel, iterations=2), kernel, iterations=2))
    blurs.clear()
    run("PN+", ref, cur, roi, sc), run("P2", ref, cur, roi, sc)
    assert blurs == [False, False, True, True]


def test_calibration_refuses_a_threshold_on_the_first_grid_value(tmp_path):
    val, out = synth.make_change_pairs(tmp_path, seed=53, split="val", n_unchanged=2, n_changed=0), tmp_path / "thr.yaml"
    argv = ["--pairs", str(val), "--split", "val", "--pipeline", "PN", "--out", str(out), "--log-root", str(tmp_path / "logs")]
    with pytest.raises(SystemExit, match="FIRST value of the grid"):
        calibrate_thresholds.main([*argv, "--tau-grid", "0.8:0.9:0.05"])
    assert not out.exists()
    assert calibrate_thresholds.main(argv) == 0                          # default grid: a value inside it
    assert 0.001 < yaml.safe_load(out.read_text(encoding="utf-8"))["tau"] < 0.2


def test_threshold_calibration_and_replay_pick_their_own_file(tmp_path, monkeypatch):
    val = synth.make_change_pairs(tmp_path, seed=52, split="val", n_unchanged=4, n_changed=2)
    files, blurs, real = {}, {"P2": set(), "PN": set()}, calibrate_thresholds.threshold_map
    for code in ("P2", "PN"):
        monkeypatch.setattr(calibrate_thresholds, "threshold_map", lambda *a, **k: (blurs[code].add(k["blur"]), real(*a, **k))[1])
        files[code] = tmp_path / f"thr_{code}.yaml"
        assert calibrate_thresholds.main(["--pairs", str(val), "--split", "val", "--pipeline", code,
                                          "--out", str(files[code]), "--log-root", str(tmp_path / "logs")]) == 0
    assert blurs == {"P2": {True}, "PN": {False}}                       # same map as the replay
    thr = {k: yaml.safe_load(v.read_text(encoding="utf-8")) for k, v in files.items()}
    assert thr["PN"]["pipeline"] == "PN" and thr["P2"]["pipeline"] == "P2"
    assert replay_change.pick_thresholds("PN", [str(files["P2"]), str(files["PN"])]) == str(files["PN"])
    assert replay_change.pick_thresholds("P3", [str(files["PN"]), str(files["P2"])]) == str(files["P2"])
    assert replay_change.pick_thresholds("PN+", [str(files["P2"]), str(files["PN"])]) is None   # -> profile file
    assert replay_change.main(["--pairs", str(val), "--pipelines", "P2,PN", "--thresholds", str(files["P2"]),
                               str(files["PN"]), "--log-root", str(tmp_path / "logs"), "--run-id", "pn",
                               "--out-dir", str(tmp_path / "out")]) == 0
    rows = read_jsonl(tmp_path / "logs" / "E3" / "pn.jsonl")
    taus = {r["arm"]: r["output"]["threshold"]["tau"] for r in rows if r["arm"] in ("P2", "PN")}
    assert taus == {"P2": thr["P2"]["tau"], "PN": thr["PN"]["tau"]}
    assert eval_change.main(["--logs", str(tmp_path / "logs" / "E3" / "pn.jsonl"), "--pairs", str(val),
                             "--out", str(tmp_path / "ev"), "--n-boot", "50", "--log-root", str(tmp_path / "logs")]) == 0
    assert set(json.loads((tmp_path / "ev.json").read_text(encoding="utf-8"))["pipelines"]) == {"P2", "PN"}
