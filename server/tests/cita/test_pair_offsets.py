"""K3: measured pair offsets, cita.pairs.v2 (v1 still read)."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import calibrate_thresholds  # noqa: E402
import eval_change  # noqa: E402
import measure_pair_offsets as M  # noqa: E402
import replay_change  # noqa: E402
import synth  # noqa: E402
from _pairs import PairSet  # noqa: E402
from app.experiments.trial_log import read_jsonl  # noqa: E402


def test_offset_from_known_board_poses_is_exact():
    T_cb_golden = synth.make_T(synth.rotvec_deg_to_R([178.0, 1.5, -0.7]), [0.03, -0.02, 0.66])
    c_mm, rot_deg = np.array([12.3, -4.5, 7.8]), np.array([0.3, -1.2, 0.05])
    dR = synth.rotvec_deg_to_R(rot_deg)
    dT = synth.make_T(dR, -dR @ (c_mm / 1000))                      # FRAMES_AND_UNITS §4
    off = M.offset_from_board(T_cb_golden, dT @ T_cb_golden)
    assert np.abs(np.asarray(off["t_mm"]) - c_mm).max() < 1e-9      # spec: < 0.1 mm
    assert np.abs(np.asarray(off["R_deg"]) - rot_deg).max() < 1e-9   # spec: < 0.01 deg
    tiny = M.offset_from_board(T_cb_golden, synth.make_T(synth.rotvec_deg_to_R([1e-5, 0, 0]), [0, 0, 0]) @ T_cb_golden)
    assert tiny["R_deg"][0] == pytest.approx(1e-5, rel=1e-6)         # not flattened by cv2.Rodrigues


def test_offset_type_inference():
    assert M.infer_offset_type({"pair_id": "a", "offset_mm": 0.0, "offset_deg": 0.0}) == "none"
    assert M.infer_offset_type({"pair_id": "a", "offset_mm": 5.0, "offset_deg": 0.0}) == "translation"
    assert M.infer_offset_type({"pair_id": "a", "offset_mm": 5.0, "offset_deg": 1.0, "offset_type": "replacement"}) \
        == "replacement"
    with pytest.raises(ValueError, match="offset_type"):
        M.infer_offset_type({"pair_id": "a", "offset_mm": 5.0, "offset_deg": 1.0})
    with pytest.raises(ValueError, match="offset_type"):
        M.infer_offset_type({"pair_id": "a", "offset_type": "rotation"})


@pytest.fixture
def pair_set(tmp_path):
    out = synth.make_change_pairs(tmp_path, seed=31, split="test", n_unchanged=2, n_changed=2)
    man = json.loads((out / "pairs.json").read_text(encoding="utf-8"))
    for p in man["pairs"]:
        p["offset_type"] = "replacement"                            # synthetic: rotation + translation
    man["pairs"][0].update(offset_type="translation", offset_deg=0.0, command={"x_mm": 5.0, "z_mm": -2.0})
    man["pairs"][1].update(offset_type="rotation_synth", synthetic={"rotvec_deg": [0.0, 1.0, 0.0]})
    (out / "pairs.json").write_text(json.dumps(man), encoding="utf-8")
    return out


def test_measure_writes_v2_and_keeps_v1_fields(pair_set, tmp_path):
    before = json.loads((pair_set / "pairs.json").read_text(encoding="utf-8"))
    model = tmp_path / "gt_odometry.yaml"
    model.write_text(yaml.safe_dump({"schema": "cita.gt_odometry.v1", "a_x": [1.0, 0.0, 0.0], "a_z": [0.0, 0.0, 1.0],
                                     "sources": [{"session_id": "E06_X"}]}), encoding="utf-8")
    assert M.main(["--pairs", str(pair_set), "--surface", "glossy", "--lighting", "L1", "--print-id", "P201",
                   "--gt-odometry", str(model), "--log-root", str(tmp_path / "logs")]) == 0
    man = json.loads((pair_set / "pairs.json").read_text(encoding="utf-8"))
    assert man["schema"] == "cita.pairs.v2" and man["offsets"]["gt_odometry"]["sha256"]
    assert json.loads((pair_set / "pairs.json.bak").read_text(encoding="utf-8")) == before
    for old, new in zip(before["pairs"], man["pairs"]):
        assert {k: new[k] for k in old} == old                         # v1 fields kept as they were
        assert (new["surface"], new["lighting"], new["print_id"]) == ("glossy", "L1", "P201")
        assert new["stage"] in (0, 1)
    p0, p1, p2 = man["pairs"][:3]
    assert p0["gt_source"] == "odometry" and p0["offset_t_mm"] == [5.0, 0.0, -2.0] and p0["offset_R_deg"] == [0, 0, 0]
    assert p0["offset_board"]["t_mm"] and p0["offset_t_norm_mm"] == pytest.approx(np.hypot(5.0, 2.0))
    assert p1["gt_source"] == "synthetic" and p1["offset_R_deg"] == [0.0, 1.0, 0.0] and p1["offset_R_norm_deg"] == 1.0
    # Rendered replacement pair: board GT vs the synthetic truth (960 px renders: board GT ~1-3 mm).
    gt2 = json.loads((pair_set / p2["gt"]).read_text(encoding="utf-8"))
    assert p2["gt_source"] == "board"
    assert p2["offset_t_norm_mm"] == pytest.approx(gt2["offset_mm"], abs=3.0)
    assert p2["offset_R_norm_deg"] == pytest.approx(gt2["offset_deg"], abs=0.3)
    # A second run keeps the ORIGINAL v1 file as .bak.
    assert M.main(["--pairs", str(pair_set), "--log-root", str(tmp_path / "logs")]) == 0
    assert json.loads((pair_set / "pairs.json.bak").read_text(encoding="utf-8")) == before
    assert PairSet(pair_set).schema == "cita.pairs.v2"


def test_gt_odometry_of_the_same_session_is_refused(pair_set, tmp_path):
    sid = json.loads((pair_set / "pairs.json").read_text(encoding="utf-8"))["session_id"]
    model = tmp_path / "leaky.yaml"
    model.write_text(yaml.safe_dump({"schema": "cita.gt_odometry.v1", "a_x": [1, 0, 0], "a_z": [0, 0, 1],
                                     "sources": [{"session_id": sid}]}), encoding="utf-8")
    assert M.main(["--pairs", str(pair_set), "--gt-odometry", str(model), "--log-root", str(tmp_path / "logs")]) == 2
    assert json.loads((pair_set / "pairs.json").read_text(encoding="utf-8"))["schema"] == "cita.pairs.v1"


def test_v1_and_v2_pair_sets_run_the_e3_tools(tmp_path):
    v1 = synth.make_change_pairs(tmp_path, seed=32, split="val", n_unchanged=4, n_changed=2, session_id="E3_V1")
    v2 = tmp_path / "E3_V2"
    shutil.copytree(v1, v2)
    man = json.loads((v2 / "pairs.json").read_text(encoding="utf-8"))
    for p in man["pairs"]:
        p["offset_type"] = "replacement"
    (v2 / "pairs.json").write_text(json.dumps(man), encoding="utf-8")
    assert M.main(["--pairs", str(v2), "--surface", "matte", "--log-root", str(tmp_path / "logs")]) == 0
    assert PairSet(v1).schema == "cita.pairs.v1" and PairSet(v2).schema == "cita.pairs.v2"
    results = {}
    for ps in (v1, v2):
        logs = tmp_path / "logs" / ps.name
        thr = tmp_path / f"thr_{ps.name}.yaml"
        assert calibrate_thresholds.main(["--pairs", str(ps), "--split", "val", "--out", str(thr),
                                          "--log-root", str(logs)]) == 0
        assert replay_change.main(["--pairs", str(ps), "--pipelines", "P2", "--thresholds", str(thr), "--mock-yolo",
                                   "--log-root", str(logs), "--run-id", "r", "--out-dir", str(tmp_path / "out" / ps.name)]) == 0
        assert len(read_jsonl(logs / "E3" / "r.jsonl")) == 6
        assert eval_change.main(["--logs", str(logs / "E3" / "r.jsonl"), "--pairs", str(ps), "--out",
                                 str(tmp_path / f"ev_{ps.name}"), "--n-boot", "50", "--log-root", str(logs)]) == 0
        summary = json.loads((tmp_path / f"ev_{ps.name}.json").read_text(encoding="utf-8"))["summary"]["P2"]
        summary.pop("time_ms")                                           # run time (K4): not an image metric
        results[ps.name] = (yaml.safe_load(thr.read_text(encoding="utf-8"))["tau"], summary)
    assert results["E3_V1"] == results["E3_V2"]                          # same images: same thresholds and metrics
