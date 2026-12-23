"""K5: Nishidate et al. 2023 baseline, our reimplementation (PN) and the SIFT-initialised ablation (PN+)."""
import json
import sys
from pathlib import Path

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
from app.modules.change_detection import pipelines  # noqa: E402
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
        clean = run(code, ref, view(c, rot, False), roi, sc)
        damaged = run(code, ref, view(c, rot, True), roi, sc)
        assert clean["status"] == damaged["status"] == "ok" and damaged["ecc_ok"]
        assert clean["regions"] == [] and hits(damaged["regions"], gt) == len(gt)
        assert damaged["difference"] == "abs_L" and damaged["threshold"]["morphology"] == "open"
        assert damaged["image_score"] > clean["image_score"]


@pytest.mark.parametrize("c,rot", [([0.08, 0.02, 0.0], [2.0, 8.0, 0.0]), ([0.0, 0.0, 0.0], [0.0, 0.0, 17.0])])
def test_large_offset_pn_reports_ecc_failure_pn_plus_aligns(scene, c, rot):
    sc, ref, roi, gt, view = scene
    cur = view(c, rot, False)
    pn, pnp = run("PN", ref, cur, roi, sc), run("PN+", ref, cur, roi, sc)
    assert pn["status"] == "registration_failed" and pn["regions"] == [] and pn["image_score"] is None
    assert pn["ecc_ok"] is False
    assert pn["registration"]["quality"] == "ecc_failed" and pn["registration"]["ecc_failure"]
    assert pnp["status"] == "ok" and pnp["registration"]["quality"].startswith("roi_homography")
    assert pnp["regions"] == []                                        # unchanged pair, aligned


def test_threshold_calibration_and_replay_pick_their_own_file(tmp_path):
    val = synth.make_change_pairs(tmp_path, seed=52, split="val", n_unchanged=4, n_changed=2)
    files = {}
    for code in ("P2", "PN"):
        files[code] = tmp_path / f"thr_{code}.yaml"
        assert calibrate_thresholds.main(["--pairs", str(val), "--split", "val", "--pipeline", code,
                                          "--out", str(files[code]), "--log-root", str(tmp_path / "logs")]) == 0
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
