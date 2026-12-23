"""v2.3 (B3): exposure table, choice of the level, caliper template."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import check_exposure as X  # noqa: E402
from app.modules.change_detection.roi import save_roi  # noqa: E402
from eval_pose import load_gt_odometry  # noqa: E402

ROI = [[100, 100], [300, 100], [300, 250], [100, 250]]          # 201 x 151 px


def session(root, name, pid, us, n_clipped, measured=None):
    d = root / name
    d.mkdir()
    img = np.full((400, 600, 3), 90, np.uint8)
    img[:60] = 255                                                # clipped outside the painting: not counted
    img[120, 110:110 + n_clipped, 2] = 250                        # one channel is enough
    img[130, 110:120] = 3
    cv2.imwrite(str(d / "g.png"), img)
    man = {"schema": "cita.session.v1", "session_id": name, "experiment": "E3.EXP", "painting_id": pid, "split": "val",
           "camera": {"exposure_time_us": us, "analogue_gain": 1.0}, "golden": {"frame_ids": ["g"]},
           "frames": [{"frame_id": "g", "file": "g.png", "role": "golden", "target": {"x_mm": 0.0, "z_mm": 0.0},
                       "camera_metadata": {"ExposureTime": measured or us - 20, "AnalogueGain": 1.12}}]}
    (d / "manifest.json").write_text(json.dumps(man), encoding="utf-8")


def test_statistics_inside_the_roi():
    img = np.full((400, 600, 3), 90, np.uint8)
    img[120, 110:140, 0], img[130, 110:120] = 250, 5
    n = 201 * 151
    s = X.exposure_stats(img, ROI)
    assert s["clipped_pct"] == pytest.approx(3000 / n) and s["dark_pct"] == pytest.approx(1000 / n)
    img[120, 110:140, 0] = 249
    assert X.exposure_stats(img, ROI)["clipped_pct"] == 0


def test_brightest_level_every_image_must_pass(tmp_path, capsys):
    for pid, clipped in (("P201", (0, 100, 190, 0)), ("P022", (0, 0, 0, 0))):       # 0.5 % = 151.8 px
        for us, n in zip((20000, 40000, 60000, 80000), clipped):
            if (pid, us) != ("P022", 80000):
                session(tmp_path, f"EXP_{pid}_{us}", pid, us, n)
    roi = str(save_roi(tmp_path / "roi.json", ROI))
    argv = ["--sessions", str(tmp_path / "EXP_*"), "--roi", f"P201={roi}", f"P022={roi}", "--log-root", str(tmp_path / "l")]
    assert X.main(argv) == 0
    out = capsys.readouterr().out
    assert "US=40000 " in out and "no image of ['P022']" in out and "clipped 0.63 % (P201 g)" in out
    with pytest.raises(SystemExit, match="no --roi for print P022"):
        X.main(argv[:2] + ["--roi", f"P201={roi}", "--log-root", str(tmp_path / "l")])


def test_level_with_a_wrong_measured_exposure_is_not_chosen(tmp_path):
    session(tmp_path, "EXP_a", "P201", 60000, 0, measured=33000)
    roi = str(save_roi(tmp_path / "roi.json", ROI))
    assert X.main(["--sessions", str(tmp_path / "EXP_a"), "--roi", f"P201={roi}", "--log-root", str(tmp_path / "l")]) == 1


def test_caliper_template_is_readable_and_empty():
    doc = load_gt_odometry(ROOT / "server" / "configs" / "rig" / "slider_scale_caliper.example.yaml")
    assert doc["a_x"] == [None, 0.0, 0.0] and doc["a_z"] == [0.0, 0.0, None] and doc["sources"] == []
    assert doc["measured_on"] is None and all(m["caliper_mm"] is None for m in doc["measurements"])
