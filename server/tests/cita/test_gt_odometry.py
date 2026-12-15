"""K13: GT-A from slider steps (fit_gt_odometry) and eval_pose --gt odometry|both."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import eval_pose  # noqa: E402
import fit_gt_odometry  # noqa: E402
import replay_pose  # noqa: E402
import synth  # noqa: E402


def angle_deg(u, v):
    return float(np.degrees(np.arccos(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))


def synthetic_observations(a_x, a_z, *, noise_mm, seed, outliers=0):
    """E0.6-like: an X grid session (z = 0) and a Z grid session (x = 0), 5 frames per position."""
    rng = np.random.default_rng(seed)
    obs = []
    for sid, grid in (("E06_X", [(x, 0.0) for x in range(-40, 41, 10)]),
                      ("E06_Z", [(0.0, z) for z in range(-20, 21, 10)])):
        offset = rng.normal(0, 0.1, 3)                      # golden noise of that session
        for pose_index, (x, z) in enumerate(grid):
            for _ in range(5):
                c = x * a_x + z * a_z + offset + rng.normal(0, noise_mm, 3)
                obs.append({"session_id": sid, "pose_index": pose_index, "x_cmd": float(x), "z_cmd": float(z),
                            "c_mm": c.tolist()})
    for i in rng.choice(len(obs), outliers, replace=False):
        obs[i]["c_mm"] = (np.asarray(obs[i]["c_mm"]) + rng.choice([-1, 1], 3) * 5.0).tolist()
    return obs


def test_fit_recovers_tilted_axes_and_scale():
    tilt = Rotation.from_rotvec(np.radians([0.0, 3.0, 4.0]))      # axis _|_ x: the X axis is 5 deg off
    a_x = 1.005 * tilt.apply([1.0, 0.0, 0.0])                     # +0.5 % scale
    a_z = 0.995 * tilt.apply([0.0, 0.0, 1.0])                     # -0.5 % scale
    assert angle_deg(a_x, [1, 0, 0]) == pytest.approx(5.0, abs=0.01)
    res = fit_gt_odometry.fit(synthetic_observations(a_x, a_z, noise_mm=0.02, seed=1, outliers=3),
                              n_boot=100, seed=2027)
    assert angle_deg(res["a_x"], a_x) < 0.1 and angle_deg(res["a_z"], a_z) < 0.1
    assert abs(res["scale_x"] / np.linalg.norm(a_x) - 1) < 5e-4
    assert abs(res["scale_z"] / np.linalg.norm(a_z) - 1) < 5e-4
    assert res["n_positions"] == 14 and res["n_frames"] == 70
    assert len(res["outlier_frames"]) == 3                                  # the 5 mm blunders
    assert res["residual_rms_inliers_norm_mm"] < 0.05 < res["residual_rms_norm_mm"]
    lo, hi = res["ci95"]["scale_x"]
    assert lo <= res["scale_x"] <= hi and res["ci95"]["dir_x_deg_95"] < 0.1


def test_fit_needs_both_axes():
    obs = [o for o in synthetic_observations(np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), noise_mm=0.02, seed=2)
           if o["session_id"] == "E06_X"]
    with pytest.raises(ValueError, match="span"):
        fit_gt_odometry.fit(obs, n_boot=10)


def test_command_of_a_frame():
    f = {"target": {"x_mm": 10.0, "z_mm": 0.0, "pan_deg": 0.0, "tilt_deg": 0.0}, "odometry": {"x_steps": 8004, "z_steps": 0}}
    assert fit_gt_odometry.command_mm(f, 800.0) == (10.005, 0.0)           # odometry wins
    assert fit_gt_odometry.command_mm({"target": f["target"]}, 800.0) == (10.0, 0.0)
    assert fit_gt_odometry.command_mm({"target": {**f["target"], "pan_deg": 2.0}}, 800.0) is None


# ---------------------------------------------------------------------------
# Integration on synthetic sessions (synthetic rig: slider X = camera x, Z = camera z)
# ---------------------------------------------------------------------------

def translation(x, z):
    return {"x_mm": x, "z_mm": z, "pan_deg": 0.0, "tilt_deg": 0.0}


@pytest.fixture(scope="module")
def gt_model(tmp_path_factory):
    root = tmp_path_factory.mktemp("e06")
    sx = synth.make_pose_session(root, session_id="E06_X", seed=11, frames_per_pose=2,
                                 offsets=[translation(x, 0) for x in (-20, -10, 0, 10, 20)])
    sz = synth.make_pose_session(root, session_id="E06_Z", seed=12, frames_per_pose=2,
                                 offsets=[translation(0, z) for z in (-10, 0, 10)])
    out = root / "rig" / "gt_odometry.yaml"
    assert fit_gt_odometry.main(["--session", str(sx), str(sz), "--out", str(out), "--n-boot", "50",
                                 "--log-root", str(root / "logs")]) == 0
    with pytest.raises(SystemExit):                         # never overwritten silently
        fit_gt_odometry.main(["--session", str(sx), str(sz), "--out", str(out), "--log-root", str(root / "logs")])
    return out


def test_fitted_model_file(gt_model):
    doc = yaml.safe_load(gt_model.read_text(encoding="utf-8"))
    assert doc["schema"] == "cita.gt_odometry.v1"
    assert [s["session_id"] for s in doc["sources"]] == ["E06_X", "E06_Z"]
    assert all(len(s["manifest_sha256"]) == 64 for s in doc["sources"])
    # The model fits the board GT; on these 960 px renders the board GT itself is only good to
    # ~1-3 mm (accuracy of the estimator: test_fit_recovers_tilted_axes_and_scale). Coarse check:
    assert angle_deg(doc["a_x"], [1, 0, 0]) < 10.0 and angle_deg(doc["a_z"], [0, 0, 1]) < 15.0
    assert doc["scale_x"] == pytest.approx(1.0, abs=0.1) and doc["scale_z"] == pytest.approx(1.0, abs=0.15)
    assert doc["n_frames"] == 16 and doc["n_positions"] == 8                 # golden + 5 X + 3 Z positions
    assert {"residual_rms_mm", "residual_rms_norm_mm", "ci95", "n_frames", "tool_version"} <= set(doc)


@pytest.fixture(scope="module")
def e1_logs(tmp_path_factory):
    root = tmp_path_factory.mktemp("e1")
    session = synth.make_pose_session(root, session_id="E1_S1", seed=13, frames_per_pose=2,
                                      offsets=[translation(0, 0), translation(10, 0), translation(-10, 10),
                                               {"x_mm": 5, "z_mm": 0, "pan_deg": 1.0, "tilt_deg": 0.0}])
    logs = root / "logs"
    assert replay_pose.main(["--session", str(session), "--methods", "M1,M3", "--log-root", str(logs),
                             "--run-id", "r1"]) == 0
    return logs / "E1" / "r1.jsonl"


def test_eval_pose_gt_both(gt_model, e1_logs, tmp_path):
    out = tmp_path / "ev"
    assert eval_pose.main(["--logs", str(e1_logs), "--out", str(out), "--n-boot", "100", "--gt", "both",
                           "--gt-odometry", str(gt_model), "--log-root", str(tmp_path / "logs")]) == 0
    ev = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert ev["gt_source"] == "both" and ev["gt_floor"]["fitted_on"] == ["E06_X", "E06_Z"]
    assert ev["gt_floor"]["residual_rms_norm_mm"] is not None and len(ev["gt_floor"]["gt_odometry_sha256"]) == 64
    for m in ("M1", "M3"):
        assert ev["summary"][m]["n_with_gt"] == 4                               # board: every position
        assert ev["gt_odometry"]["summary"][m]["n_with_gt"] == 3               # GT-A: translation-only only
        assert ev["gt_odometry"]["summary"][m]["e_t_first"]["median"] < 10.0
    rows = list(csv.DictReader(open(tmp_path / "ev_units_odometry.csv", encoding="utf-8")))
    assert {r["pose_index"] for r in rows if r["has_gt"] == "True"} == {"0", "1", "2"}


def test_eval_pose_gt_odometry_only_and_default(gt_model, e1_logs, tmp_path):
    out = tmp_path / "odo"
    assert eval_pose.main(["--logs", str(e1_logs), "--out", str(out), "--n-boot", "50", "--gt", "odometry",
                           "--gt-odometry", str(gt_model), "--log-root", str(tmp_path / "logs")]) == 0
    ev = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert ev["gt_source"] == "odometry" and ev["summary"]["M1"]["n_with_gt"] == 3 and "gt_odometry" not in ev
    out = tmp_path / "board"
    assert eval_pose.main(["--logs", str(e1_logs), "--out", str(out), "--n-boot", "50",
                           "--log-root", str(tmp_path / "logs")]) == 0
    ev = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert not {"gt_source", "gt_floor", "gt_odometry"} & set(ev)          # default output unchanged


def test_gt_odometry_fitted_on_an_evaluated_session_is_refused(gt_model, e1_logs, tmp_path, capsys):
    doc = yaml.safe_load(gt_model.read_text(encoding="utf-8"))
    doc["sources"].append({"session_id": "E1_S1", "manifest_sha256": "0" * 64})
    leaky = tmp_path / "leaky.yaml"
    leaky.write_text(yaml.safe_dump(doc), encoding="utf-8")
    assert eval_pose.main(["--logs", str(e1_logs), "--out", str(tmp_path / "x"), "--gt", "both",
                           "--gt-odometry", str(leaky), "--log-root", str(tmp_path / "logs")]) == 2
    assert "E1_S1" in capsys.readouterr().err and not (tmp_path / "x.json").exists()
    with pytest.raises(SystemExit):
        eval_pose.main(["--logs", str(e1_logs), "--out", str(tmp_path / "y"), "--gt", "odometry",
                        "--gt-odometry", str(tmp_path / "missing.yaml")])
