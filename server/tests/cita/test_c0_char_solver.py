"""C0 characterization test, hot spot H6 of CODE_PLAN_v1.4 §3:
``solver.refine_pose_blocks`` and ``covariance.pose_covariance``.

H6 adds optional ``fixed_R=None, rot_prior=None`` (and a covariance for a
reduced parameter set). With the defaults the OLD path must run, bit for bit.

How this is checked: below is a VERBATIM copy of the two functions as they are
at C0 (56456c9), together with the helpers they use inside ``solver.py`` /
``covariance.py`` (only the names carry a ``_c0`` prefix, and the covariance
copy builds its filtered blocks as SimpleNamespace instead of ``Block``). The
production functions run on a fixed synthetic data set and are compared with
the frozen copy ON THE SAME MACHINE: relative difference < 1e-9 (in practice 0).
Comparing on the same machine instead of with numbers stored on disk keeps the
test exact on Windows and on Linux: libm / BLAS differ in the last bits between
platforms and the numerical derivatives of pose_covariance amplify them.

Lower-level helpers that H6 does not touch (``geometry``, ``motion``) are
imported from production. NOT edited after gate G0.
"""
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from scipy.optimize import least_squares

import synth
from app.modules.artifact_pose.covariance import pose_covariance
from app.modules.artifact_pose.geometry import (DEFAULT_QUALITY, QualityConfig, camera_params, pose_matrix,
                                                project, transform_points, undistort, vector3)
from app.modules.artifact_pose.motion import as_T, camera_center_in_golden, invert, rotvec, se3_left_perturb
from app.modules.artifact_pose.solver import Block, refine_pose_blocks, refine_pose_points_only


# ===========================================================================
# Frozen copy (C0, 56456c9) of server/app/modules/artifact_pose/solver.py
# ===========================================================================

def _c0_huber_scale(norms, delta):
    rho = np.where(norms <= delta, norms ** 2, 2 * delta * norms - delta ** 2)
    return np.sqrt(np.maximum(rho, 0)) / np.maximum(norms, 1e-15)


def _c0_huber_weights(norms, delta):
    return np.where(norms <= delta, 1.0, delta / np.maximum(norms, 1e-15))


def _c0_whitened_residuals(x, blocks, undist, K):
    return [(project(b.xyz, x[:3], x[3:], K, None) - u) / b.sigma_px for b, u in zip(blocks, undist)]


def _c0_stacked_residual(x, blocks, undist, K, huber_delta, huber):
    out = []
    for b, r in zip(blocks, _c0_whitened_residuals(x, blocks, undist, K)):
        if b.robust and huber and len(r):
            r = r * _c0_huber_scale(np.linalg.norm(r, axis=1), huber_delta)[:, None]
        out.append(r.ravel())
    return np.concatenate(out) if out else np.empty(0)


def _c0_refine_pose_blocks(rvec, tvec, blocks, K, D, quality=DEFAULT_QUALITY, *,
                           huber_delta=None, huber=True, min_orb_inliers=None):
    K, D = camera_params(K, D)
    huber_delta = quality.huber_delta if huber_delta is None else huber_delta
    min_orb_inliers = quality.min_orb_inliers if min_orb_inliers is None else min_orb_inliers
    blocks = [b for b in blocks if len(b.xyz)]
    if not blocks:
        raise ValueError("No observations")
    undist = [undistort(b.xy, K, D) for b in blocks]
    x0 = np.r_[vector3(rvec), vector3(tvec)]
    all_xyz = np.vstack([b.xyz for b in blocks])
    if np.any(transform_points(pose_matrix(x0[:3], x0[3:]), all_xyz)[:, 2] <= 1e-6):
        raise ValueError("Nonpositive initial projection depth")

    def residual(x):
        return _c0_stacked_residual(x, blocks, undist, K, huber_delta, huber)

    initial_cost = float(residual(x0) @ residual(x0))
    fit = least_squares(residual, x0, method="trf", x_scale="jac", max_nfev=quality.max_iterations,
                        ftol=1e-10, xtol=1e-10, gtol=1e-8)
    x = fit.x
    finite = bool(np.isfinite(x).all())
    final_cost = float(residual(x) @ residual(x)) if finite else float("inf")
    positive = finite and bool(np.all(transform_points(pose_matrix(x[:3], x[3:]), all_xyz)[:, 2] > quality.min_depth_m))
    errors = [np.linalg.norm(project(b.xyz, x[:3], x[3:], K, D) - b.xy, axis=1) if finite
              else np.full(len(b.xyz), np.inf) for b in blocks]
    diamond_err = [e for b, e in zip(blocks, errors) if b.kind == "diamond"]
    orb_err = [e for b, e in zip(blocks, errors) if b.kind != "diamond"]
    derr = np.concatenate(diamond_err) if diamond_err else np.empty(0)
    oerr = np.concatenate(orb_err) if orb_err else np.empty(0)
    inliers = oerr <= quality.max_reprojection_px
    diamond_rms_frames = [float(np.sqrt(np.mean(e ** 2))) for e in diamond_err]
    condition, rank = float("inf"), 0
    if finite and positive:
        J_rows = []
        for b, e in zip(blocks, errors):
            keep = np.ones(len(b.xyz), bool) if b.kind == "diamond" else e <= quality.max_reprojection_px
            if not keep.any():
                continue
            _, jac = cv2.projectPoints(b.xyz[keep], x[:3], x[3:], K, None)
            J_rows.append(jac[:, :6] / b.sigma_px)
        if J_rows:
            J = np.vstack(J_rows)
            J = J / np.maximum(np.linalg.norm(J, axis=0), 1e-15)
            singular = np.linalg.svd(J, compute_uv=False)
            rank = int(np.count_nonzero(singular > singular[0] * 1e-10))
            condition = float(singular[0] / max(singular[-1], 1e-30))
    accepted = bool(finite and positive and fit.success and rank == 6
                    and condition <= quality.max_scaled_jacobian_condition
                    and final_cost <= initial_cost + 1e-8 * max(1, initial_cost)
                    and all(r <= quality.max_diamond_rms_px for r in diamond_rms_frames)
                    and (not len(oerr) or int(inliers.sum()) >= min_orb_inliers))
    return {"rvec": x[:3], "tvec": x[3:], "accepted": accepted, "converged": bool(fit.success),
            "status": str(fit.message), "backend": "scipy",
            "initial_robust_cost": initial_cost, "final_robust_cost": final_cost,
            "diamond_rms_px": float(np.sqrt(np.mean(derr ** 2))) if len(derr) else None,
            "diamond_rms_px_frames": diamond_rms_frames,
            "orb_mean_error_px": float(np.mean(oerr[inliers])) if inliers.any() else None,
            "orb_rms_px": float(np.sqrt(np.mean(oerr[inliers] ** 2))) if inliers.any() else None,
            "num_orb_inliers": int(inliers.sum()), "num_orb_outliers": int((~inliers).sum()),
            "iterations": int(fit.nfev), "optimality": float(fit.optimality),
            "jacobian_rank": rank, "scaled_jacobian_condition": condition,
            "num_residuals": int(sum(2 * len(b.xyz) for b in blocks))}


def _c0_refine_pose_points_only(rvec, tvec, xyz, xy, K, D, *, sigma_px, huber_delta, huber=True,
                                quality=DEFAULT_QUALITY, min_inliers=6):
    block = Block(xyz, xy, sigma_px, robust=True, kind="orb")
    return _c0_refine_pose_blocks(rvec, tvec, [block], K, D, quality, huber_delta=huber_delta, huber=huber,
                                  min_orb_inliers=min_inliers)


# ===========================================================================
# Frozen copy (C0, 56456c9) of server/app/modules/artifact_pose/covariance.py
# ===========================================================================

def _c0_pose_vec(T):
    return np.r_[cv2.Rodrigues(T[:3, :3])[0].ravel(), T[:3, 3]]


def _c0_numeric_jacobian(fun, n_out, h):
    J = np.empty((n_out, 6))
    for k in range(6):
        e = np.zeros(6)
        e[k] = h
        J[:, k] = (fun(e) - fun(-e)) / (2 * h)
    return J


def _c0_pose_covariance(T_cw, blocks, K, D, *, huber_delta, huber=True, T_gw=None, max_reprojection_px=None,
                        step=1e-6):
    K, D = camera_params(K, D)
    T_cw = np.asarray(T_cw, dtype=np.float64)
    T_ref_inv = invert(np.asarray(T_gw, dtype=np.float64)) if T_gw is not None else np.eye(4)
    used, undist = [], []
    x0 = _c0_pose_vec(T_cw)
    for b in blocks:
        if not len(b.xyz):
            continue
        keep = np.ones(len(b.xyz), bool)
        if b.kind != "diamond" and max_reprojection_px is not None:
            keep = np.linalg.norm(project(b.xyz, x0[:3], x0[3:], K, D) - b.xy, axis=1) <= max_reprojection_px
        if not keep.any():
            continue
        bb = SimpleNamespace(xyz=b.xyz[keep], xy=b.xy[keep], sigma_px=b.sigma_px, robust=b.robust, kind=b.kind,
                             frame=b.frame)
        used.append(bb)
        undist.append(undistort(bb.xy, K, D))
    if not used:
        return {"ok": False, "reason": "no_observations"}

    def whitened(xi):
        T = se3_left_perturb(T_cw, xi)
        x = _c0_pose_vec(T)
        return np.concatenate([((project(b.xyz, x[:3], x[3:], K, None) - u) / b.sigma_px).ravel()
                               for b, u in zip(used, undist)])

    r0 = whitened(np.zeros(6))
    m = len(r0)
    J = _c0_numeric_jacobian(whitened, m, step)
    w = np.ones(m)
    cost = 0.0
    offset = 0
    for b in used:
        n = 2 * len(b.xyz)
        r = r0[offset:offset + n].reshape(-1, 2)
        norms = np.linalg.norm(r, axis=1)
        if b.robust and huber:
            w[offset:offset + n] = np.repeat(_c0_huber_weights(norms, huber_delta), 2)
            cost += float(np.sum((r * _c0_huber_scale(norms, huber_delta)[:, None]) ** 2))
        else:
            cost += float(np.sum(r ** 2))
        offset += n
    info = J.T @ (w[:, None] * J)
    singular = np.linalg.svd(info, compute_uv=False)
    rank = int(np.count_nonzero(singular > singular[0] * 1e-12)) if singular[0] > 0 else 0
    cov = np.linalg.pinv(info) if rank < 6 else np.linalg.inv(info)
    dof = m - 6
    s2 = cost / dof if dof > 0 else float("nan")
    cov_post = s2 * cov if dof > 0 else np.full((6, 6), np.nan)

    def center_and_theta(xi):
        dT = se3_left_perturb(T_cw, xi) @ T_ref_inv
        return np.r_[camera_center_in_golden(dT), rotvec(dT[:3, :3])]

    GH = _c0_numeric_jacobian(center_and_theta, 6, step)
    G, H = GH[:3], GH[3:]
    cov_c, cov_th = G @ cov @ G.T, H @ cov @ H.T
    cov_c_post, cov_th_post = G @ cov_post @ G.T, H @ cov_post @ H.T
    sd = lambda C, scale: (np.sqrt(np.clip(np.diag(C), 0, None)) * scale).tolist()  # noqa: E731
    return {
        "ok": rank == 6, "rank": rank, "num_residuals": m, "dof": dof, "robust_cost": cost, "s2": s2,
        "cov_xi": cov.tolist(), "cov_xi_post": cov_post.tolist(),
        "cov_center_mm2": (cov_c * 1e6).tolist(), "cov_center_mm2_post": (cov_c_post * 1e6).tolist(),
        "cov_rot_deg2": (cov_th * (180 / np.pi) ** 2).tolist(),
        "sigma_center_mm": sd(cov_c, 1000.0), "sigma_center_mm_post": sd(cov_c_post, 1000.0),
        "sigma_rot_deg": sd(cov_th, 180 / np.pi), "sigma_rot_deg_post": sd(cov_th_post, 180 / np.pi),
        "xi_order": "omega_rad(3), v_m(3); left perturbation of T_cw",
    }


# ===========================================================================
# Fixed synthetic data set
# ===========================================================================

K = synth.scaled_intrinsics(960)
D = np.array([0.08, -0.15, 0.0008, -0.0005, 0.05])        # mild distortion: undistort is exercised
H = 0.02
DIAMOND = np.array([[-H, H, 0], [H, H, 0], [H, -H, 0], [-H, -H, 0]])
T_GW = synth.make_T(np.diag([1.0, -1.0, -1.0]), [0, 0, 0.65])


def _rt(T):
    return cv2.Rodrigues(T[:3, :3])[0].ravel(), T[:3, 3].copy()


def make_scene(seed, *, n_orb=150, outlier_frac=0.1, diamond_frames=1, sigma_d=0.4, sigma_o=1.2,
               diamond_noise=None):
    """Diamond block(s) + one ORB block (with gross outliers) seen from a perturbed golden pose."""
    rng = np.random.default_rng(seed)
    c_true = rng.uniform(-0.02, 0.02, 3)
    dR = synth.rotvec_deg_to_R(rng.uniform(-2, 2, 3))
    T_cw = synth.make_T(dR, -dR @ c_true) @ T_GW
    r, t = _rt(T_cw)
    orb = np.c_[rng.uniform(-0.3, 0.3, n_orb), rng.uniform(-0.2, 0.2, n_orb), rng.uniform(-0.02, 0.02, n_orb)]
    o2 = project(orb, r, t, K, D) + rng.normal(0, sigma_o, (n_orb, 2))
    n_out = int(outlier_frac * n_orb)
    o2[:n_out] += rng.uniform(-40, 40, (n_out, 2))
    blocks = []
    for f in range(diamond_frames):
        d2 = project(DIAMOND, r, t, K, D) + rng.normal(0, diamond_noise or sigma_d, (4, 2))
        blocks.append(Block(DIAMOND, d2, sigma_d, False, "diamond", frame=f))
    blocks.append(Block(orb, o2, sigma_o, True, "orb"))
    x0 = np.r_[r + rng.normal(0, 0.01, 3), t + rng.normal(0, 0.005, 3)]
    return blocks, x0


SCENES = {
    "diamond_orb": make_scene(11),
    "m5_three_diamond_frames": make_scene(12, diamond_frames=3),
    "no_outliers_large": make_scene(13, n_orb=400, outlier_frac=0.0, sigma_o=0.8),
    "diamond_too_noisy": make_scene(14, diamond_noise=8.0),
}

REFINE_CASES = {
    "default": ("diamond_orb", {}),
    "huber_delta_3": ("diamond_orb", {"huber_delta": 3.0}),
    "huber_off": ("diamond_orb", {"huber": False}),
    "m5_three_diamond_frames": ("m5_three_diamond_frames", {"huber_delta": 2.0}),
    "no_outliers_large": ("no_outliers_large", {}),
    "rejected_diamond_rms": ("diamond_too_noisy", {}),
    "rejected_min_orb_inliers": ("diamond_orb", {"min_orb_inliers": 1000}),
    "quality_custom": ("diamond_orb", {"quality": QualityConfig(max_reprojection_px=4.0, max_iterations=7)}),
}


def assert_same(actual, expected, path="result"):
    """Every key of the C0 result is present with the same value (rtol 1e-9, NaN == NaN);
    extra keys are allowed (a later feature may report more)."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict), path
        for key, value in expected.items():
            assert key in actual, f"{path}.{key} missing"
            assert_same(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, (list, tuple, np.ndarray)):
        a, e = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
        assert a.shape == e.shape, f"{path}: shape {a.shape} != {e.shape}"
        np.testing.assert_allclose(a, e, rtol=1e-9, atol=1e-15, err_msg=path)
    elif isinstance(expected, float):
        assert isinstance(actual, float), f"{path}: {type(actual)}"
        np.testing.assert_allclose(actual, expected, rtol=1e-9, atol=1e-15, err_msg=path)
    else:
        assert type(actual) is type(expected) and actual == expected, f"{path}: {actual!r} != {expected!r}"


def _refine(fn, case):
    scene, kwargs = REFINE_CASES[case]
    blocks, x0 = SCENES[scene]
    kwargs = dict(kwargs)
    quality = kwargs.pop("quality", DEFAULT_QUALITY)
    return fn(x0[:3], x0[3:], blocks, K, D, quality, **kwargs)


# ===========================================================================
# refine_pose_blocks
# ===========================================================================

@pytest.mark.parametrize("case", sorted(REFINE_CASES))
def test_h6_refine_pose_blocks_equals_c0(case):
    expected = _refine(_c0_refine_pose_blocks, case)
    actual = _refine(refine_pose_blocks, case)
    assert_same(actual, expected)


def test_h6_data_set_covers_accept_and_reject_paths():
    got = {case: _refine(_c0_refine_pose_blocks, case) for case in REFINE_CASES}
    assert got["default"]["accepted"] and got["huber_off"]["accepted"] and got["no_outliers_large"]["accepted"]
    assert got["m5_three_diamond_frames"]["accepted"] and len(got["m5_three_diamond_frames"]["diamond_rms_px_frames"]) == 3
    assert got["default"]["num_orb_outliers"] >= 10                   # the gross outliers are rejected
    assert not got["rejected_diamond_rms"]["accepted"]
    assert not got["rejected_min_orb_inliers"]["accepted"]
    assert got["quality_custom"]["iterations"] <= 7


def test_h6_refine_points_only_equals_c0():
    blocks, x0 = SCENES["diamond_orb"]
    orb = blocks[-1]
    for kwargs in ({"huber_delta": 2.0}, {"huber_delta": 2.0, "huber": False, "min_inliers": 200}):
        expected = _c0_refine_pose_points_only(x0[:3], x0[3:], orb.xyz, orb.xy, K, D, sigma_px=1.2, **kwargs)
        actual = refine_pose_points_only(x0[:3], x0[3:], orb.xyz, orb.xy, K, D, sigma_px=1.2, **kwargs)
        assert_same(actual, expected)


def test_h6_refine_errors_unchanged():
    blocks, x0 = SCENES["diamond_orb"]
    empty = [Block(np.empty((0, 3)), np.empty((0, 2)), 1.0, True, "orb")]
    behind = np.r_[x0[:3], -x0[3:]]                              # landmarks behind the camera
    for args in ((x0[:3], x0[3:], [], K, D), (x0[:3], x0[3:], empty, K, D), (behind[:3], behind[3:], blocks, K, D)):
        with pytest.raises(ValueError) as old:
            _c0_refine_pose_blocks(*args)
        with pytest.raises(ValueError) as new:
            refine_pose_blocks(*args)
        assert str(new.value) == str(old.value)


# ===========================================================================
# pose_covariance
# ===========================================================================

def _solution(scene):
    blocks, x0 = SCENES[scene]
    fit = _c0_refine_pose_blocks(x0[:3], x0[3:], blocks, K, D)
    return blocks, as_T(fit["rvec"], fit["tvec"])


COV_CASES = {
    "golden_frame_filtered": ("diamond_orb", {"huber_delta": 2.0, "T_gw": T_GW, "max_reprojection_px": 4.0}),
    "golden_frame_all_points": ("diamond_orb", {"huber_delta": 2.0, "T_gw": T_GW}),
    "relative_huber_off": ("diamond_orb", {"huber_delta": 2.0, "huber": False}),
    "m5_three_diamond_frames": ("m5_three_diamond_frames", {"huber_delta": 3.0, "T_gw": T_GW,
                                                            "max_reprojection_px": 2.0}),
    "large_step": ("no_outliers_large", {"huber_delta": 2.0, "T_gw": T_GW, "step": 1e-5}),
}


@pytest.mark.parametrize("case", sorted(COV_CASES))
def test_h6_pose_covariance_equals_c0(case):
    scene, kwargs = COV_CASES[case]
    blocks, T_cw = _solution(scene)
    expected = _c0_pose_covariance(T_cw, blocks, K, D, **kwargs)
    assert expected["ok"] and expected["rank"] == 6
    assert_same(pose_covariance(T_cw, blocks, K, D, **kwargs), expected)


def test_h6_pose_covariance_degenerate_inputs_equal_c0():
    blocks, T_cw = _solution("diamond_orb")
    orb = blocks[-1]
    two_points = [Block(orb.xyz[20:22], orb.xy[20:22], 1.2, True, "orb")]     # rank < 6, dof < 0
    expected = _c0_pose_covariance(T_cw, two_points, K, D, huber_delta=2.0)
    assert not expected["ok"] and expected["dof"] < 0
    assert_same(pose_covariance(T_cw, two_points, K, D, huber_delta=2.0), expected)
    # All ORB points rejected by the reprojection gate and no Diamond -> no observations.
    far = [Block(orb.xyz[:10], orb.xy[:10], 1.2, True, "orb")]
    expected = _c0_pose_covariance(T_cw, far, K, D, huber_delta=2.0, max_reprojection_px=1e-9)
    assert expected == {"ok": False, "reason": "no_observations"}
    assert pose_covariance(T_cw, far, K, D, huber_delta=2.0, max_reprojection_px=1e-9) == expected
