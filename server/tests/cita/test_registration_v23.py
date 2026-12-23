"""v2.3 (B1): SIFT inside the ROI, one failure rule for P2 and PN, failed pairs in the evaluation tools."""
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
import replay_change  # noqa: E402
import synth  # noqa: E402
from app.experiments.profiles import load_profile  # noqa: E402
from app.experiments.trial_log import read_jsonl  # noqa: E402
from app.modules.change_detection import registration as RG  # noqa: E402
from app.modules.change_detection.pipelines import run_pipeline, run_server_pipeline  # noqa: E402

ROI = np.array([[300, 200], [900, 200], [900, 600], [300, 600]], float)
SHAPE = (800, 1200)


def texture(seed, amplitude, cell=6):
    rng = np.random.default_rng(seed)
    small = rng.uniform(-1, 1, (SHAPE[0] // cell + 1, SHAPE[1] // cell + 1)).astype(np.float32)
    return cv2.resize(small, (SHAPE[1], SHAPE[0]), interpolation=cv2.INTER_CUBIC) * amplitude


def frame(seed_painting=1, seed_marker=2, painting_amp=10.0, marker_amp=110.0):
    """A low-contrast painting (ROI) inside high-contrast surroundings (markers, board)."""
    img = 128 + texture(seed_marker, marker_amp, 8)
    x0, y0, x1, y1 = 300, 200, 900, 600
    img[y0:y1, x0:x1] = 60 + texture(seed_painting, painting_amp, 10)[y0:y1, x0:x1]
    return cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def run(code, ref, cur, roi=ROI):
    cfg = load_profile(code, overrides={"inspection": {"threshold": {"tau": 0.1}}}).inspection
    return run_pipeline(code, reference=ref, current=cur, cfg=cfg, roi={"polygon_ref_px": roi}, px_per_mm=3.0)


def test_unrelated_images_fail_for_both_and_are_not_compared():
    ref, cur = frame(1, 2, painting_amp=60), frame(11, 12, painting_amp=60)
    for code in ("P2", "PN"):
        out = run(code, ref, cur)
        assert out["status"] == "registration_failed" and out["registration"]["failure"]
        assert out["regions"] == [] and out["image_score"] is None and out["d"] is None
        assert out["registration_version"] == "v2.3.1" and out["registration_params"]["area_ratio_range"] == [0.8, 1.25]


def test_low_contrast_painting_beside_a_high_contrast_marker_registers():
    ref = frame()
    cur = cv2.warpAffine(ref, np.float32([[1, 0, 12.0], [0, 1, -5.0]]), (SHAPE[1], SHAPE[0]), borderMode=cv2.BORDER_REFLECT)
    src, dst = RG._sift_matches(cur, ref)                                      # before v2.3: whole frame
    assert RG.point_in_polygon(dst, ROI, 4).sum() < 15
    reg = RG.roi_homography(cur, ref, ROI)
    assert reg.failure is None and reg.n_inliers >= 15
    moved = cv2.perspectiveTransform(ROI.reshape(-1, 1, 2), np.linalg.inv(reg.H_ref_from_cur)).reshape(-1, 2)
    np.testing.assert_allclose(moved - ROI, np.tile([12.0, -5.0], (4, 1)), atol=0.5)
    assert reg.notes["roi_max_corner_shift_px"] == pytest.approx(13.0, abs=0.5)
    assert reg.notes["roi_area_ratio"] == pytest.approx(1.0, abs=0.01)


def painting_moved(dx, dy):
    """(golden, current): the painting moved by (dx, dy) px, the surroundings of the current image are ANOTHER texture."""
    paint = 128 + texture(5, 60, 120) + texture(6, 25, 15)
    ref, cur = 128 + texture(7, 60, 120) + texture(8, 25, 15), 128 + texture(9, 60, 120) + texture(10, 25, 15)
    x0, y0, x1, y1 = 300, 200, 900, 600
    ref[y0:y1, x0:x1] = cur[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = paint[y0:y1, x0:x1]
    return [np.clip(i, 0, 255).astype(np.uint8) for i in (ref, cur)]


@pytest.mark.parametrize("start", ["identity", "2 px off"])
@pytest.mark.parametrize("dx,dy", [(0, 0), (20, 0), (60, 30), (90, 0)])
def test_the_ecc_mask_stays_on_the_painting_when_the_camera_moves(dx, dy, start):
    ref, cur = painting_moved(dx, dy)
    H0 = np.eye(3)                                                             # reference <- current
    if start != "identity":
        H0[:2, 2] = -dx + 2.0, -dy
    H, _ = RG._ecc(ref, cur, H0, RG.roi_mask(ref.shape, ROI, 4), 3, 100, 1e-6)
    corners = cv2.perspectiveTransform(ROI.reshape(-1, 1, 2), np.linalg.inv(H)).reshape(-1, 2)
    assert np.linalg.norm(corners - ROI - [dx, dy], axis=1).max() < 0.5


def test_ecc_failure_keeps_the_ransac_homography(monkeypatch):
    ref = frame()
    monkeypatch.setattr(RG, "_ecc", lambda *a, **k: (_ for _ in ()).throw(cv2.error("no convergence")))
    reg = RG.roi_homography(ref, ref, ROI)
    assert reg.failure is None and reg.ecc_ok is False and reg.H_ref_from_cur is not None


@pytest.mark.parametrize("cur_from_ref,why", [
    (np.diag([1.0, 1.0, 1.0]), None),
    (np.array([[1, 0, 95.0], [0, 1, 0], [0, 0, 1]]), None),                     # 7.9 % of the width
    (np.array([[1, 0, 97.0], [0, 1, 0], [0, 0, 1]]), "h_corner_shift"),         # 8.1 %
    (np.array([[1.13, 0, -78.0], [0, 1.13, -52.0], [0, 0, 1]]), "h_area_ratio"),
    (np.array([[0.88, 0, 72.0], [0, 0.88, 48.0], [0, 0, 1]]), "h_area_ratio"),
    (np.array([[-1, 0, 1200.0], [0, 1, 0], [0, 0, 1]]), "h_flips_roi"),
    (np.array([[1, 0, 0], [0, 1, 0], [-1 / 600.0, 0, 1]]), "h_folds_roi"),
    (np.full((3, 3), np.nan), "h_not_finite")])
def test_the_rule(cur_from_ref, why):
    H = cur_from_ref if np.isnan(cur_from_ref).any() else np.linalg.inv(cur_from_ref)
    assert RG.unreasonable_h(H, ROI, SHAPE, SHAPE)[0] == why


def test_pn_rejects_a_wrong_but_converged_ecc(monkeypatch):
    wrong = np.linalg.inv(np.array([[1.5, 0, -300.0], [0, 1.5, -200.0], [0, 0, 1]]))
    monkeypatch.setattr(RG, "_ecc", lambda *a, **k: (wrong, 0.59))
    out = run("PN", frame(), frame())
    assert out["status"] == "registration_failed" and out["registration"]["failure"] == "h_area_ratio"


def test_server_reports_a_failed_registration_not_a_clean_result(tmp_path):
    ref, cur = frame(1, 2, painting_amp=60), frame(11, 12, painting_amp=60)
    for name, img in (("ref", ref), ("cur", cur)):
        cv2.imwrite(str(tmp_path / f"{name}.png"), img)
    res = run_server_pipeline(load_profile("P2", overrides={"inspection": {"threshold": {"tau": 0.1}}}),
                              current_path=tmp_path / "cur.png", reference_path=tmp_path / "ref.png", artifact_id="a1",
                              ts_ms=1, model_service=None, model_name="default", uploads_artifacts_dir=tmp_path / "up")
    assert (res["analysis_status"], res["analysis_error"]) == ("failed", "registration_failed")


def rec(pair, status, regions, score, quality="x"):
    return {"arm": "P2", "status": status, "input": {"pair_id": pair},
            "output": {"regions": regions, "image_score": score, "alignment_quality": quality}}


def test_failed_pairs_do_not_improve_the_scores():
    box = {"bbox_ref_xyxy": [10, 10, 20, 20], "score": 0.9}
    gts = {"u1": {"changes": []}, "u2": {"changes": []}, "u3": {"changes": []},
           "c1": {"changes": [{"bbox_ref_xyxy": [10, 10, 20, 20]}]}, "c2": {"changes": [{"bbox_ref_xyxy": [10, 10, 20, 20]}]}}
    rows = [rec("u1", "ok", [box], 0.3), rec("u2", "registration_failed", [], None),
            rec("u3", "ok", [box], 0.2, "resize_fallback"),                    # P0: resize fallback = failed
            rec("c1", "ok", [box], 0.9), rec("c2", "registration_failed", [], None)]
    s = eval_change.evaluate(rows, gts, n_boot=50)["summary"]["P2"]
    assert (s["n_failed"], s["n_pairs"], s["failure_rate"]) == (3, 5, 0.6)
    assert s["false_alarm_rate_unchanged"] == s["far"] == 1.0                 # one compared pair, one alarm (not 1/3)
    assert s["roc_auc"] == 1.0 and s["image_score_median"] == pytest.approx(0.6)
    assert s["recall"] == s["region_recall"] == 0.5                          # the failed damaged pair counts as missed


def test_calibration_drops_failed_pairs_and_replay_logs_the_version(tmp_path, capsys):
    val = synth.make_change_pairs(tmp_path, seed=61, split="val", n_unchanged=3, n_changed=0)
    rng = np.random.default_rng(0)
    bad = val / "cur_001.png"
    cv2.imwrite(str(bad), rng.integers(0, 255, cv2.imread(str(bad)).shape, dtype=np.uint8))
    thr = tmp_path / "t.yaml"
    assert calibrate_thresholds.main(["--pairs", str(val), "--split", "val", "--out", str(thr),
                                      "--log-root", str(tmp_path / "logs")]) == 0
    text = capsys.readouterr()
    assert "registration failed: 1 of 3 pairs dropped" in text.out and "only 2 unchanged" in text.err
    t = yaml.safe_load(thr.read_text(encoding="utf-8"))
    assert t["n_unchanged_val"] == 2 and t["n_registration_failed"] == 1 and t["registration_version"] == "v2.3.1"
    assert replay_change.main(["--pairs", str(val), "--pipelines", "P0,P2", "--thresholds", str(thr), "--log-root",
                               str(tmp_path / "logs"), "--run-id", "r", "--out-dir", str(tmp_path / "out")]) == 0
    rows = read_jsonl(tmp_path / "logs" / "E3" / "r.jsonl")
    assert all(r["output"]["registration_version"] == "v2.3.1" and r["output"]["registration_params"] for r in rows)
    assert [r["status"] for r in rows if r["arm"] == "P2"] == ["ok", "registration_failed", "ok"]
    p0 = [r for r in rows if r["arm"] == "P0"]                          # no YOLO model: P0 is still scored, not "failed"
    assert [r["status"] for r in p0] == ["ok"] * 3 and p0[0]["output"]["alignment_quality"] == "sift_homography"
    assert [eval_change.is_failed(r) for r in p0] == [False, p0[1]["output"]["alignment_quality"] == "resize_fallback", False]
    assert json.dumps(rows[-1]["output"]["registration"])
