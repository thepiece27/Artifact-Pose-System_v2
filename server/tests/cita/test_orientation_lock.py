"""K2: M4-T / M5-T (orientation lock + chi2 test), covariance near the golden orientation."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "server" / "tools" / "experiments"))

import eval_pose  # noqa: E402
import make_rotation_pairs  # noqa: E402
import replay_pose  # noqa: E402
import synth  # noqa: E402
from app.experiments import profiles as P  # noqa: E402
from app.experiments import registry  # noqa: E402
from app.experiments.trial_log import read_jsonl  # noqa: E402
from app.modules.artifact_pose import methods  # noqa: E402
from app.modules.artifact_pose.covariance import pose_covariance  # noqa: E402
from app.modules.artifact_pose.geometry import DEFAULT_QUALITY, project  # noqa: E402
from app.modules.artifact_pose.motion import as_T, camera_center_in_golden, relative_motion  # noqa: E402
from app.modules.artifact_pose.solver import Block, refine_pose_blocks  # noqa: E402

NOISE = "schema: cita.noise_model.v1\ndiamond_sigma_px: 0.15\norb_sigma_px: 0.7\n"


def translation(x, z):
    return {"x_mm": x, "z_mm": z, "pan_deg": 0.0, "tilt_deg": 0.0}


def test_method_lists_agree():
    assert set(P.POSE_METHOD_CHOICES) == set(methods.METHODS)
    assert set(registry.POSE_METHODS) == set(methods.METHODS) - {"legacy"}
    assert {"M4-T", "M5-T"} <= set(registry.POSE_METHODS) and "M4-T-hard" in registry.POSE_ABLATIONS
    for arm in ("M4-T", "M4-T-hard", "M5-T"):
        assert registry.load_arm_profile(arm).pose.method in P.LOCKED_METHODS


def test_profile_validation():
    assert P.load_profile("M4-T").orientation_lock.mode == "soft"
    assert P.load_profile("M4-T-hard").orientation_lock.mode == "hard"
    assert P.load_profile("M5-T").pose.frames == 3
    with pytest.raises(P.ProfileError, match="needs orientation_lock"):
        P.load_profile("M4-T", overrides={"orientation_lock": {"mode": "none"}})
    with pytest.raises(P.ProfileError, match="needs pose.method"):
        P.load_profile("M4", overrides={"orientation_lock": {"mode": "soft"}})
    for bad in ({"ref": "first"}, {"test": "lr"}, {"alpha": 1.5}, {"sigma_deg": 0.0}):
        with pytest.raises(P.ProfileError):
            P.load_profile("M4-T", overrides={"orientation_lock": bad})
    assert eval_pose.parse_contrasts("M4-T-M4,M4-T-hard-M4-T", {"M4", "M4-T", "M4-T-hard"}) == \
        [("M4-T", "M4"), ("M4-T-hard", "M4-T")]


# ---------------------------------------------------------------------------
# Synthetic E1 frames: translation-only grid + K14 rotations of the zero frame
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def replayed(tmp_path_factory):
    root = tmp_path_factory.mktemp("k2")
    offsets = [translation(0, 0)] + [translation(x, z) for x in (-20, -10, 10, 20) for z in (-10, 10)] + \
              [translation(5, 0), translation(-5, 0)]
    session = synth.make_pose_session(root, session_id="T", seed=3, frames_per_pose=1, offsets=offsets)
    (root / "nm.yaml").write_text(NOISE)
    assert make_rotation_pairs.main(["session", "--session", str(session), "--out-root", str(root / "rot"),
                                     "--angles", "0.5,1", "--log-root", str(root / "l")]) == 0
    truth = json.loads((session / "truth.json").read_text())
    out = {}
    for path, run in ((session, "T"), (root / "rot" / "T_rot", "R")):
        assert replay_pose.main(["--session", str(path), "--methods", "M4,M4-T,M4-T-hard", "--noise-model",
                                 str(root / "nm.yaml"), "--log-root", str(root / "logs"), "--run-id", run]) == 0
        out[run] = [r for r in read_jsonl(root / "logs" / "E1" / f"{run}.jsonl") if r["arm"] in ("M4", "M4-T", "M4-T-hard")]
    return out, truth, root


def by_frame(rows):
    d = {}
    for r in rows:
        d.setdefault(r["input"]["frame_ids"][0], {})[r["arm"]] = r["output"]
    return d


def test_translation_only_positions_m4t_beats_m4(replayed):
    out, truth, _ = replayed
    frames = by_frame(out["T"])
    e = {arm: {f: np.linalg.norm(np.array(o[arm]["c_mm"]) - np.array(truth[f]["c_m"]) * 1000)
               for f, o in frames.items()} for arm in ("M4", "M4-T")}
    better = sum(e["M4-T"][f] < e["M4"][f] for f in frames)
    assert len(frames) == 11 and better >= 0.8 * len(frames)                 # spec: >= 80 % of positions
    tests = [o["M4-T"]["extra"]["lock_test"] for o in frames.values()]
    assert all(t["mode"] == "soft" and t["ref"] == "golden" and t["statistic_kind"] == "mahalanobis_theta"
               for t in tests)
    assert sum(t["rejected"] for t in tests) <= 1                           # chi2 at alpha = 0.01 under H0
    locked = [o["M4-T"] for o in frames.values() if not o["M4-T"]["extra"]["lock_test"]["rejected"]]
    assert all(o["extra"]["lock"]["applied"] and o["status"] in ("accepted", "accepted_diamond_fallback") for o in locked)
    assert all(o["sigma_center_mm"] and min(o["sigma_rot_deg"]) > 0 for o in locked)


def test_rotated_frames_reject_the_lock(replayed):
    out, _, _ = replayed
    frames = by_frame(out["R"])
    assert len(frames) == 4                                                  # 0.5 / 1 deg x yaw / pitch
    for arm in ("M4-T", "M4-T-hard"):
        rejected = [o[arm]["status"] == "accepted_lock_rejected" for o in frames.values()]
        assert sum(rejected) >= 0.8 * len(rejected), arm                     # spec: >= 80 % for >= 0.5 deg
        for o in frames.values():                                            # rejected -> the 6-dof result
            if o[arm]["status"] == "accepted_lock_rejected":
                assert np.allclose(o[arm]["c_mm"], o["M4"]["c_mm"], atol=1e-6)


def test_session_first_reference(replayed, tmp_path):
    _, _, root = replayed
    # E2-like: the first position has 3 static frames (the reference), then translation-only positions.
    synth.make_pose_session(tmp_path, session_id="SF", seed=8, frames_per_pose=3,
                            offsets=[translation(0, 0), translation(10, 0), translation(-5, 5)])
    assert replay_pose.main(["--session", str(tmp_path / "SF"), "--methods", "M4-T", "--noise-model",
                             str(root / "nm.yaml"), "--override", "orientation_lock.ref=session_first",
                             "--max-groups", "3", "--log-root", str(tmp_path / "logs"), "--run-id", "sf"]) == 0
    rows = read_jsonl(tmp_path / "logs" / "E1" / "sf.jsonl")
    golden = [r for r in rows if r["arm"] == "M4-T:golden"][0]["output"]
    assert golden["session_reference"]["ok"] and len(golden["session_reference"]["frame_ids"]) == 3
    est = [r["output"] for r in rows if r["arm"] == "M4-T"]
    assert est and all(o["extra"]["lock_test"]["ref"] == "session_first" for o in est)
    # The reference frames themselves: the locked estimate keeps their orientation.
    assert est[0]["extra"]["lock_test"]["theta_6dof_norm_deg"] < 0.05 and not est[0]["extra"]["lock_test"]["rejected"]


def test_m5t_on_static_frames(replayed, tmp_path):
    _, _, root = replayed
    synth.make_pose_session(tmp_path, session_id="S5", seed=9, frames_per_pose=3,
                            offsets=[translation(0, 0), translation(10, -5), translation(-5, 5)])
    assert replay_pose.main(["--session", str(tmp_path / "S5"), "--methods", "M5,M5-T", "--noise-model",
                             str(root / "nm.yaml"), "--log-root", str(tmp_path / "logs"), "--run-id", "m5t"]) == 0
    rows = read_jsonl(tmp_path / "logs" / "E1" / "m5t.jsonl")
    m5t = [r for r in rows if r["arm"] == "M5-T"]
    assert len(m5t) == 3 and all(len(r["input"]["frame_ids"]) == 3 for r in m5t)
    assert all(r["output"]["method"] == "M5-T" and r["output"]["frames_used"] == 3 for r in m5t)
    assert all(r["output"]["extra"]["lock_test"]["mode"] == "soft" for r in m5t)


# ---------------------------------------------------------------------------
# Solver-level: soft limits through estimate_pose, Monte Carlo coverage of the hard lock
# ---------------------------------------------------------------------------

K = synth.scaled_intrinsics(960)
D = np.zeros(5)
H_ = 0.02
DIAMOND = np.array([[-H_, H_, 0], [H_, H_, 0], [H_, -H_, 0], [-H_, -H_, 0]])
T_GW = synth.make_T(np.diag([1.0, -1.0, -1.0]), [0, 0, 0.65])


def blocks_at(c_true, rng, sigma_d=0.3, sigma_o=1.0, n_orb=120, T_g=T_GW):
    """Translation-only view (R = R_golden): Diamond + ORB blocks with matching noise."""
    T_cw = synth.make_T(np.eye(3), -np.asarray(c_true)) @ T_g
    r, t = (lambda T: (np.asarray(__import__("cv2").Rodrigues(T[:3, :3])[0]).ravel(), T[:3, 3]))(T_cw)
    orb = np.c_[rng.uniform(-0.3, 0.3, n_orb), rng.uniform(-0.2, 0.2, n_orb), rng.uniform(-0.02, 0.02, n_orb)]
    return [Block(DIAMOND, project(DIAMOND, r, t, K, D) + rng.normal(0, sigma_d, (4, 2)), sigma_d, False, "diamond"),
            Block(orb, project(orb, r, t, K, D) + rng.normal(0, sigma_o, (n_orb, 2)), sigma_o, True, "orb")], r, t


def test_hard_lock_two_sigma_coverage():
    rng = np.random.default_rng(2027)
    R_ref = T_GW[:3, :3]
    z = []
    for _ in range(150):
        c_true = rng.uniform(-0.02, 0.02, 3)
        blocks, r, t = blocks_at(c_true, rng)
        fit = refine_pose_blocks(r + rng.normal(0, 0.003, 3), t + rng.normal(0, 0.003, 3), blocks, K, D,
                                 DEFAULT_QUALITY, huber_delta=3.0, fixed_R=R_ref)
        T_est = as_T(fit["rvec"], fit["tvec"])
        cov = pose_covariance(T_est, blocks, K, D, huber_delta=3.0, T_gw=T_GW, max_reprojection_px=1e9,
                              fixed_rotation=True)
        err = (camera_center_in_golden(relative_motion(T_GW, T_est)) - c_true) * 1000
        z.append(np.abs(err) / np.asarray(cov["sigma_center_mm"]))
        assert cov["sigma_rot_deg"] == [0.0, 0.0, 0.0]
    frac = float(np.mean(np.asarray(z) <= 2.0))
    assert 0.9 <= frac <= 1.0, frac                                         # spec: [0.9, 1.0]
