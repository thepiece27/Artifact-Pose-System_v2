"""v2.3 (B2): capture sessions of one print -> pair set, through measure -> replay -> eval."""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import build_e3_pairs as B  # noqa: E402
import calibrate_thresholds  # noqa: E402
import eval_change  # noqa: E402
import measure_pair_offsets  # noqa: E402
import replay_change  # noqa: E402
import synth  # noqa: E402
from _pairs import PairSet  # noqa: E402
from app.experiments.trial_log import read_jsonl, sha256_file  # noqa: E402
from app.modules.change_detection.roi import save_roi  # noqa: E402

DAMAGE = synth.DEFAULT_DAMAGES


def write_session(root, sc, name, positions, damaged=False, **camera):
    """A capture_session-like folder: one golden + one grid frame per (x, z) in mm."""
    d = root / name
    d.mkdir(parents=True)
    rng, frames = np.random.default_rng(len(name)), []
    meta = {"ExposureTime": camera.pop("measured_us", 60010), "AnalogueGain": 1.12}
    for i, (role, x, z) in enumerate([("golden", 0, 0)] + [("grid", *p) for p in positions]):
        img = sc.render(sc.pose_from_motion([x / 1000, 0, z / 1000]), noise_sigma=1.0, rng=rng, supersample=2,
                        texture=sc.damaged_texture(DAMAGE) if damaged else None)
        f = d / f"f{i:05d}.png"
        cv2.imwrite(str(f), img)
        frames.append({"frame_id": f.stem, "file": f.name, "sha256": sha256_file(f), "role": role, "rep": 0,
                       "pose_index": i - 1, "target": {"x_mm": float(x), "z_mm": float(z)}, "camera_metadata": meta})
    man = {"schema": "cita.session.v1", "session_id": name, "experiment": "E3", "split": "val", "painting_id": "P021",
           "lighting": "L1", "dry_run": False, "golden": {"frame_ids": ["f00000"]}, "frames": frames,
           "camera": {"width": sc.image_size[0], "height": sc.image_size[1], "exposure_time_us": 60000, "analogue_gain": 1.0,
                      "colour_gains": [2.25, 1.72], "lens_position": 1.5, **camera}}
    (d / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    return str(d)


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    root = tmp_path_factory.mktemp("e3b")
    sc = synth.make_scene(71)
    S = {"s0x": write_session(root, sc, "P021_S0_X", [(0, 0), (10, 0)]),
         "s0z": write_session(root, sc, "P021_S0_Z", [(0, 10)]),
         "s1x": write_session(root, sc, "P021_S1_X", [(0, 0), (10, 0)], damaged=True)}
    roi = save_roi(root / "roi.json", sc.painting_polygon_image(sc.T_gw()), size_mm=[297, 210])
    with open(root / "d.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["x1", "y1", "x2", "y2", "type", "size_mm"])
        w.writerows([*sc.damage_bbox_image(sc.T_gw(), d), d.kind, d.size_mm] for d in DAMAGE)
    return root, sc, S, str(roi), str(root / "d.csv"), str(synth.write_calibration(root / "cal.yaml", sc))


def args(data, out, *extra, s0=("s0x", "s0z"), s1=("s1x",)):
    root, _, S, roi, _, _ = data
    return (["--s0", *[S.get(k, k) for k in s0]] + (["--s1", *[S.get(k, k) for k in s1]] if s1 else [])
            + ["--roi", roi, "--surface", "matte", "--log-root", str(root / "logs"), "--out", str(out), *extra])


def test_chain_build_measure_replay_eval(data, tmp_path):
    root, sc, S, roi, dmg, cal = data
    out, log = tmp_path / "set" / "val_P021", str(tmp_path / "logs")
    assert B.main(args(data, out, "--damage", dmg)) == 0
    ps = PairSet(out)
    q = {p["pair_id"]: p for p in ps.pairs()}
    assert set(q) == {"P021_S0_x0_z0_r0", "P021_S0_x10_z0_r0", "P021_S0_x0_z10_r0",
                      "P021_S1_x0_z0_r0", "P021_S1_x10_z0_r0"}
    golden = Path(S["s0x"]) / "f00000.png"
    assert all(p["golden_path"].resolve() == golden.resolve() for p in q.values())      # S0 golden, also for S1 and Z
    assert not list(out.glob("*.png")) and ps.split == "val" and ps.manifest["surface"] == "matte"
    moved = q["P021_S0_x0_z10_r0"]
    assert (moved["offset_type"], moved["command"], moved["stage"]) == ("translation", {"x_mm": 0.0, "z_mm": 10.0}, 0)
    assert q["P021_S1_x0_z0_r0"]["offset_type"] == "none" and len(q["P021_S1_x0_z0_r0"]["gt_data"]["changes"]) == len(DAMAGE)
    assert q["P021_S0_x0_z0_r0"]["gt_data"]["changes"] == []

    assert measure_pair_offsets.main(["--pairs", str(out), "--calib", cal, "--log-root", log]) == 0
    q = {p["pair_id"]: p for p in PairSet(out).pairs()}
    assert q["P021_S0_x10_z0_r0"]["offset_t_norm_mm"] == pytest.approx(10.0, abs=1.0)   # 960 px board: 0.07 deg = 0.8 mm at 65 cm
    near = tmp_path / "near.yaml"                                     # v2.3: the threshold uses |X| <= 2 mm only
    assert calibrate_thresholds.main(["--pairs", str(out), "--split", "val", "--max-offset-mm", "2", "--out", str(near),
                                      "--log-root", log]) == 0
    t = yaml.safe_load(near.read_text(encoding="utf-8"))
    assert (t["n_unchanged_val"], t["n_changed_val"], t["max_offset_mm"]) == (1, 1, 2.0)
    thr = tmp_path / "t.yaml"
    thr.write_text("schema: cita.thresholds.v1\npipeline: P2\ntau: 0.35\n", encoding="utf-8")
    assert replay_change.main(["--pairs", str(out), "--pipelines", "P2", "--thresholds", str(thr), "--log-root", log,
                               "--run-id", "r", "--out-dir", str(tmp_path / "o")]) == 0
    rows = read_jsonl(Path(log) / "E3" / "r.jsonl")
    assert len(rows) == 5 and {r["status"] for r in rows} == {"ok"}
    assert eval_change.main(["--logs", str(Path(log) / "E3" / "r.jsonl"), "--pairs", str(out), "--out",
                             str(tmp_path / "ev"), "--n-boot", "50", "--log-root", log]) == 0
    ev = json.loads((tmp_path / "ev.json").read_text(encoding="utf-8"))
    assert ev["summary"]["P2"]["failure_rate"] == 0 and ev["summary"]["P2"]["recall"] > 0.6
    assert ev["tolerance"]["n_pairs_used"] == 5


def test_gate_g1_and_label_image(data, tmp_path, capsys):
    root, sc, S, *_ = data
    assert B.main(args(data, tmp_path / "g", "--g1", s1=())) == 0
    text = capsys.readouterr().out
    assert "P2 3/3 = 100.0%" in text and "PASS" in text and "P0" in text
    label = tmp_path / "label.png"
    assert B.main(args(data, tmp_path / "x", "--export-label", str(label))) == 0
    assert cv2.imread(str(label)).shape[:2] == (sc.image_size[1], sc.image_size[0]) and not (tmp_path / "x").exists()


def test_bad_input_is_refused(data, tmp_path):
    root, sc, S, roi, dmg, _ = data

    def refused(why, argv):
        with pytest.raises(SystemExit, match=why):
            B.main(argv)
    ok = ["--damage", dmg]
    for key, kw in (("exposure_time_us", {"exposure_time_us": 80000}), ("measured ExposureTime", {"measured_us": 39990}),
                    ("analogue_gain", {"analogue_gain": 2.0}), ("colour_gains", {"colour_gains": [2.0, 1.72]}),
                    ("width", {"width": 1280})):
        s1 = write_session(tmp_path, sc, f"bad_{key.replace(' ', '_')}", [(0, 0)], **kw)
        refused(key, args(data, tmp_path / "o", *ok, s1=(s1,)))
    refused("--print-id P022", args(data, tmp_path / "o", *ok, "--print-id", "P022"))
    refused("go together", args(data, tmp_path / "o"))
    refused("twice", args(data, tmp_path / "o", s0=("s0x", "s0x"), s1=()))
    no_size = save_roi(tmp_path / "r.json", sc.painting_polygon_image(sc.T_gw()))
    refused("size in mm", args(data, tmp_path / "o", "--roi", str(no_size), s1=()))
    refused("No ROI file", args(data, tmp_path / "o", "--roi", str(tmp_path / "none.json"), s1=()))
    for name, line in (("order", "50,10,20,40,scratch,5"), ("outside", "1,1,5,5,scratch,5"), ("number", "a,1,5,5,scratch,5")):
        f = tmp_path / f"{name}.csv"
        f.write_text("x1,y1,x2,y2,type,size_mm\n" + line + "\n", encoding="utf-8")
        refused({"order": "x1 < x2", "outside": "outside the painting", "number": "as numbers"}[name],
                args(data, tmp_path / "o", "--damage", str(f)))
