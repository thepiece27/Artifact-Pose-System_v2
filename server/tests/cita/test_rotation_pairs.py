"""K14: semi-synthetic rotation pairs (make_rotation_pairs.py)."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import make_rotation_pairs as R  # noqa: E402
import measure_pair_offsets  # noqa: E402
import synth  # noqa: E402
from app.experiments.session import load_session  # noqa: E402
from app.modules.change_detection import registration  # noqa: E402
from app.modules.ground_truth.reference_board import detect_reference_board  # noqa: E402

D_TEST = np.array([0.05, -0.08, 0.0005, -0.0003, 0.02])


def psnr(a, b, mask):
    err = (a.astype(np.float64) - b.astype(np.float64))[mask]
    return float(10 * np.log10(255.0 ** 2 / max(np.mean(err ** 2), 1e-12)))


@pytest.fixture(scope="module")
def scene():
    s = synth.make_scene(5)
    return s, s.render(s.T_gw(), noise_sigma=0.0, supersample=3)


def test_inverse_rotation_recovers_the_image(scene):
    sc, img = scene
    dR = R.delta_R("yaw", 2.0) @ R.delta_R("pitch", -1.0)
    fwd, v1 = R.rotate_image(img, sc.K, D_TEST, dR)
    back, v2 = R.rotate_image(fwd, sc.K, D_TEST, dR.T)
    v_fwd_at_back, _ = R.rotate_image(v1.astype(np.uint8) * 255, sc.K, D_TEST, dR.T)   # forward-valid, seen back
    valid = cv2.erode((v2 & (v_fwd_at_back > 254)).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    assert valid.mean() > 0.8
    assert psnr(back, img, valid) > 35.0                                    # spec: PSNR > 35 dB


def test_warp_equals_a_really_rotated_camera_and_the_sign_convention(scene):
    sc, img = scene
    dR = R.delta_R("yaw", 2.0)
    warped, valid = R.rotate_image(img, sc.K, sc.D, dR)
    rotvec_deg = np.degrees(cv2.Rodrigues(dR)[0].ravel())
    assert rotvec_deg[1] == pytest.approx(-2.0, abs=1e-9)                    # FRAMES §4: opposite sign
    truth = sc.render(sc.pose_from_motion([0.0, 0.0, 0.0], rotvec_deg), noise_sigma=0.0, supersample=3)
    inner = cv2.erode(valid.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    assert psnr(warped, truth, inner) > 30.0
    # The reference board sees the same rotation (what measure_pair_offsets would report).
    dg = detect_reference_board(img, sc.K, sc.D)
    dc = detect_reference_board(warped, sc.K, sc.D)
    off = measure_pair_offsets.offset_from_board(dg["T_cb"], dc["T_cb"])
    np.testing.assert_allclose(off["R_deg"], rotvec_deg, atol=0.05)
    assert np.linalg.norm(off["t_mm"]) < 3.0


def test_p2_registration_compensates_the_rotation(scene):
    sc, img = scene
    poly = sc.painting_polygon_image(sc.T_gw())
    same, _ = R.rotate_image(img, sc.K, sc.D, np.eye(3))                     # identity: no shift
    reg0 = registration.roi_homography(same, img, poly)
    assert reg0.roi_afd_px is not None and reg0.roi_afd_px < 0.5            # spec: roi_afd_px < 0.5
    dR = R.delta_R("pitch", 2.0)
    rotated, _ = R.rotate_image(img, sc.K, sc.D, dR)
    reg = registration.roi_homography(rotated, img, poly)
    H_true = sc.K @ dR.T @ np.linalg.inv(sc.K)                              # current pixel -> golden pixel (D = 0)
    pts = np.c_[poly, np.ones(len(poly))]
    a = (reg.H_ref_from_cur @ pts.T).T
    b = (H_true @ pts.T).T
    assert np.mean(np.linalg.norm(a[:, :2] / a[:, 2:] - b[:, :2] / b[:, 2:], axis=1)) < 0.5


def test_pairs_mode(tmp_path):
    ps = synth.make_change_pairs(tmp_path, seed=41, split="val", n_unchanged=1, n_changed=1)
    man = json.loads((ps / "pairs.json").read_text(encoding="utf-8"))
    man["pairs"][0].update(offset_mm=0.0, offset_deg=0.0)                    # the zero-offset capture
    (ps / "pairs.json").write_text(json.dumps(man), encoding="utf-8")
    assert R.main(["pairs", "--pairs", str(ps), "--angles", "0.5,2", "--log-root", str(tmp_path / "logs")]) == 0
    new = json.loads((ps / "pairs.json").read_text(encoding="utf-8"))["pairs"][2:]
    assert [p["pair_id"].split("_rot_")[1] for p in new] == ["yaw0.5", "yaw2", "pitch0.5", "pitch2"]
    for p in new:
        syn = p["synthetic"]
        assert p["offset_type"] == "rotation_synth" and len(syn["source_sha256"]) == 64
        assert syn["source_image"] == man["pairs"][0]["current_image"] and 0.9 < syn["roi_valid_fraction"] <= 1.0
        gt = json.loads((ps / p["gt"]).read_text(encoding="utf-8"))
        assert gt["pair_id"] == p["pair_id"] and gt["changes"] == []
    assert np.linalg.norm(new[1]["synthetic"]["rotvec_deg"]) == pytest.approx(2.0)     # yaw 2 deg
    # Running again adds nothing; measure_pair_offsets takes the synthetic rotation as GT.
    assert R.main(["pairs", "--pairs", str(ps), "--angles", "0.5,2", "--log-root", str(tmp_path / "logs")]) == 0
    assert len(json.loads((ps / "pairs.json").read_text(encoding="utf-8"))["pairs"]) == 6
    man = json.loads((ps / "pairs.json").read_text(encoding="utf-8"))
    for p in man["pairs"][:2]:
        p.setdefault("offset_type", "none" if p is man["pairs"][0] else "replacement")
    (ps / "pairs.json").write_text(json.dumps(man), encoding="utf-8")
    assert measure_pair_offsets.main(["--pairs", str(ps), "--surface", "matte", "--log-root", str(tmp_path / "logs")]) == 0
    measured = json.loads((ps / "pairs.json").read_text(encoding="utf-8"))["pairs"]
    assert [p["gt_source"] for p in measured[2:]] == ["synthetic"] * 4


def test_session_mode(tmp_path):
    src = synth.make_pose_session(tmp_path, session_id="E1_Z", seed=42, frames_per_pose=2,
                                  offsets=[{"x_mm": 0, "z_mm": 0, "pan_deg": 0, "tilt_deg": 0},
                                           {"x_mm": 10, "z_mm": 0, "pan_deg": 0, "tilt_deg": 0}])
    assert R.main(["session", "--session", str(src), "--out-root", str(tmp_path / "rot"), "--angles", "1",
                   "--axes", "yaw,pitch", "--log-root", str(tmp_path / "logs")]) == 0
    out = load_session(tmp_path / "rot" / "E1_Z_rot", verify=True)            # sha256 of every frame checked
    rotated = out.evaluation_frames()
    assert len(rotated) == 4 and {f.pose_index for f in rotated} == {1000, 1001}
    assert rotated[0].get("target") == {"x_mm": 0.0, "z_mm": 0.0, "pan_deg": 1.0, "tilt_deg": 0.0}
    assert rotated[0].get("synthetic_rotation")["rotvec_deg"][1] == pytest.approx(-1.0)
    for g in out.golden_frames() + [out.stereo_right()]:
        assert g.path.read_bytes() == (src / g.data["file"]).read_bytes()
    assert out.manifest["derived_from"]["session_id"] == "E1_Z"
    with pytest.raises(SystemExit):                                         # never overwrites
        R.main(["session", "--session", str(src), "--out-root", str(tmp_path / "rot"), "--log-root", str(tmp_path / "logs")])
