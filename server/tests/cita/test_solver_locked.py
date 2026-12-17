"""Orientation lock in the solver and the covariance (CODE_PLAN_v1.4 H6, groundwork for K2).

The default (unlocked) path is pinned bit for bit by test_c0_char_solver.py.
"""
import cv2
import numpy as np
import pytest
from scipy.spatial.transform import Rotation

import synth
from app.modules.artifact_pose.covariance import pose_covariance
from app.modules.artifact_pose.geometry import project
from app.modules.artifact_pose.motion import as_T
from app.modules.artifact_pose.solver import Block, RotationPrior, refine_pose_blocks

K = synth.scaled_intrinsics(960)
D = np.array([0.08, -0.15, 0.0008, -0.0005, 0.05])
H = 0.02
DIAMOND = np.array([[-H, H, 0], [H, H, 0], [H, -H, 0], [-H, -H, 0]])
T_GW = synth.make_T(np.diag([1.0, -1.0, -1.0]), [0, 0, 0.65])


def scene(seed, *, noise=True):
    rng = np.random.default_rng(seed)
    c_true = rng.uniform(-0.02, 0.02, 3)
    dR = synth.rotvec_deg_to_R(rng.uniform(-1, 1, 3))
    T_cw = synth.make_T(dR, -dR @ c_true) @ T_GW
    r, t = cv2.Rodrigues(T_cw[:3, :3])[0].ravel(), T_cw[:3, 3].copy()
    orb = np.c_[rng.uniform(-0.3, 0.3, 150), rng.uniform(-0.2, 0.2, 150), rng.uniform(-0.02, 0.02, 150)]
    sd, so = (0.4, 1.2) if noise else (0.0, 0.0)
    blocks = [Block(DIAMOND, project(DIAMOND, r, t, K, D) + rng.normal(0, sd, (4, 2)), 0.4, False, "diamond"),
              Block(orb, project(orb, r, t, K, D) + rng.normal(0, so, (150, 2)), 1.2, True, "orb")]
    x0 = np.r_[r + rng.normal(0, 0.01, 3), t + rng.normal(0, 0.005, 3)]
    return blocks, x0, T_cw


def test_hard_lock_estimates_t_only():
    blocks, x0, T_true = scene(1, noise=False)
    fit = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, fixed_R=T_true[:3, :3])
    assert fit["orientation_lock"] == "hard" and fit["num_params"] == 3 and fit["prior_cost"] == 0.0
    assert fit["accepted"] and fit["jacobian_rank"] == 3
    np.testing.assert_allclose(cv2.Rodrigues(fit["rvec"].reshape(3, 1))[0], T_true[:3, :3], atol=1e-12)
    np.testing.assert_allclose(fit["tvec"], T_true[:3, 3], atol=1e-9)        # noise-free: exact
    blocks, x0, T_true = scene(2)
    assert refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, fixed_R=T_true[:3, :3])["accepted"]


def test_hard_lock_starts_from_the_camera_centre_of_the_6dof_guess():
    blocks, x0, _ = scene(3)
    R0 = cv2.Rodrigues(x0[:3].reshape(3, 1))[0]
    locked = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, fixed_R=R0)   # R_ref = R of the guess
    free = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D)
    assert locked["initial_robust_cost"] == pytest.approx(free["initial_robust_cost"], rel=1e-12)


def angle(rvec_a, rvec_b):
    """Rotation angle between two poses (rad). rvec values cannot be compared directly:
    the poses here are near 180 deg, where nearby rotations have distant rvecs."""
    return np.linalg.norm((Rotation.from_rotvec(rvec_a) * Rotation.from_rotvec(rvec_b).inv()).as_rotvec())


def test_prior_residual_is_exact_for_tiny_rotations():
    # cv2.Rodrigues(matrix) returns 0 below ~1e-5 rad; the prior must not be flat there.
    R_ref = synth.rotvec_deg_to_R([179.0, 0.5, -0.3])
    prior = RotationPrior(R_ref, 1e-4)
    for a in (1e-3, 1e-6, 1e-8):
        delta = np.array([a, -2 * a, 0.5 * a])
        rvec = (Rotation.from_rotvec(delta) * Rotation.from_matrix(R_ref)).as_rotvec()
        np.testing.assert_allclose(prior.residual(rvec), delta / 1e-4, rtol=1e-6)


def test_soft_lock_limits():
    blocks, x0, T_true = scene(4)
    R_ref = T_true[:3, :3]
    hard = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, fixed_R=R_ref)
    stiff = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, rot_prior=RotationPrior(R_ref, 1e-8))
    free = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D)
    loose = refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, rot_prior=RotationPrior(R_ref, 1e3))
    assert stiff["orientation_lock"] == "soft" and stiff["num_params"] == 6 and stiff["accepted"]
    assert angle(free["rvec"], hard["rvec"]) > 1e-3                         # the data pull away from R_ref
    assert angle(stiff["rvec"], hard["rvec"]) < 1e-9                        # sigma -> 0: hard lock
    np.testing.assert_allclose(stiff["tvec"], hard["tvec"], atol=1e-6)
    assert angle(loose["rvec"], free["rvec"]) < 1e-6                        # sigma large: 6 dof
    np.testing.assert_allclose(loose["tvec"], free["tvec"], atol=1e-6)
    assert loose["prior_cost"] < 1e-9 and stiff["final_robust_cost"] >= stiff["prior_cost"]


def test_locks_are_exclusive_and_sigma_positive():
    blocks, x0, T_true = scene(5)
    with pytest.raises(ValueError, match="exclusive"):
        refine_pose_blocks(x0[:3], x0[3:], blocks, K, D, fixed_R=T_true[:3, :3],
                           rot_prior=RotationPrior(T_true[:3, :3], 0.01))
    with pytest.raises(ValueError, match="exclusive"):
        pose_covariance(T_true, blocks, K, D, huber_delta=2.0, fixed_rotation=True,
                        rot_prior=RotationPrior(T_true[:3, :3], 0.01))
    with pytest.raises(ValueError):
        RotationPrior(np.eye(3), 0.0)


def test_default_results_have_no_new_keys():
    blocks, x0, T_true = scene(6)
    assert not {"orientation_lock", "num_params", "prior_cost"} & set(refine_pose_blocks(x0[:3], x0[3:], blocks, K, D))
    assert not {"orientation_lock", "num_params"} & set(pose_covariance(T_true, blocks, K, D, huber_delta=2.0))


def test_covariance_with_hard_lock():
    blocks, _, T_true = scene(7)
    full = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW)
    hard = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW, fixed_rotation=True)
    assert hard["ok"] and hard["rank"] == 3 and hard["num_params"] == 3 and hard["orientation_lock"] == "hard"
    assert hard["dof"] == full["dof"] + 3
    cov = np.asarray(hard["cov_xi"])
    assert np.all(cov[:3, :] == 0) and np.all(cov[:, :3] == 0)
    assert hard["sigma_rot_deg"] == [0.0, 0.0, 0.0]
    # Fixing the rotation removes the rotation / translation correlation: the centre is better known.
    assert np.all(np.asarray(hard["sigma_center_mm"]) < np.asarray(full["sigma_center_mm"]))


def test_covariance_with_soft_lock_limits():
    blocks, _, T_true = scene(8)
    R_ref = T_true[:3, :3]
    full = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW)
    hard = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW, fixed_rotation=True)
    loose = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW, rot_prior=RotationPrior(R_ref, 1e3))
    stiff = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW, rot_prior=RotationPrior(R_ref, 1e-8))
    mid = pose_covariance(T_true, blocks, K, D, huber_delta=2.0, T_gw=T_GW, rot_prior=RotationPrior(R_ref, 1e-4))
    assert loose["ok"] and loose["num_params"] == 6 and loose["num_residuals"] == full["num_residuals"] + 3
    np.testing.assert_allclose(loose["sigma_center_mm"], full["sigma_center_mm"], rtol=1e-6)
    np.testing.assert_allclose(stiff["sigma_center_mm"], hard["sigma_center_mm"], rtol=1e-6)
    np.testing.assert_allclose(stiff["sigma_rot_deg"], np.rad2deg(1e-8), rtol=1e-3)   # rotation known to sigma
    # In between: tighter than 6 dof, looser than the hard lock.
    assert np.all(np.asarray(hard["sigma_center_mm"]) <= np.asarray(mid["sigma_center_mm"]))
    assert np.all(np.asarray(mid["sigma_center_mm"]) <= np.asarray(full["sigma_center_mm"]))
