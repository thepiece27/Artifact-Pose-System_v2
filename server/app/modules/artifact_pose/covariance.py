"""First-order pose covariance (I1, CITA Appendix A.3).

At the solution T* (camera <- world) the whitened residuals r(xi) of the pose
``exp(xi) T*`` are differentiated numerically (central differences) w.r.t. the
left perturbation xi = [omega (rad), v (m)]. With IRLS weights of the Huber
kernel W = diag(rho'(s_i)):

    Sigma_xi      = (J^T W J)^-1                    (a priori)
    Sigma_xi_post = s^2 Sigma_xi, s^2 = cost / (m - 6)   (a posteriori)
    Sigma_c       = G Sigma_xi G^T, G = dc/dxi           (camera centre, golden frame)
    Sigma_theta   = H Sigma_xi H^T, H = dtheta/dxi       (rotation vector of dR)

This is a linearisation; it is only meaningful if the noise model (sigmas) is
right. It is computed in Python from the final pose whatever the optimisation
backend was (g2o or scipy), so both backends are comparable.

v1.4 (H6, for K2): ``fixed_rotation`` = only v is free (hard orientation
lock); ``rot_prior`` adds its 3 rows to J and to the cost (soft lock). The
reduced covariance is reported in the 6x6 layout with zeros for the fixed
parameters. Without them the result is unchanged, bit for bit.
"""
from __future__ import annotations

import numpy as np
import cv2
from scipy.spatial.transform import Rotation

from .geometry import camera_params, project, undistort
from .motion import camera_center_in_golden, invert, rotvec, se3_left_perturb
from .solver import Block, RotationPrior, huber_scale, huber_weights

SMALL_THETA_RAD = 1e-4


def _pose_vec(T: np.ndarray) -> np.ndarray:
    return np.r_[cv2.Rodrigues(T[:3, :3])[0].ravel(), T[:3, 3]]


def _rotvec_scipy(R: np.ndarray) -> np.ndarray:
    return Rotation.from_matrix(np.asarray(R, dtype=np.float64)).as_rotvec()


def _numeric_jacobian(fun, n_out: int, h: float, cols=range(6)) -> np.ndarray:
    """Central differences w.r.t. the components ``cols`` of the 6-vector xi."""
    cols = list(cols)
    J = np.empty((n_out, len(cols)))
    for j, k in enumerate(cols):
        e = np.zeros(6)
        e[k] = h
        J[:, j] = (fun(e) - fun(-e)) / (2 * h)
    return J


def pose_covariance(T_cw: np.ndarray, blocks: list[Block], K, D, *, huber_delta: float, huber: bool = True,
                    T_gw: np.ndarray | None = None, max_reprojection_px: float | None = None,
                    step: float = 1e-6, fixed_rotation: bool = False,
                    rot_prior: RotationPrior | None = None) -> dict:
    """Covariance of the pose ``T_cw`` and of (c, theta) relative to ``T_gw``.

    ``T_gw`` = golden camera <- world. When None, ``T_cw`` is already the
    relative motion dT (M2: landmarks live in the golden camera frame).
    ORB points whose final reprojection error exceeds ``max_reprojection_px``
    are excluded (they are outliers for the pose acceptance test too).
    ``fixed_rotation`` / ``rot_prior``: hard / soft orientation lock (K2).
    """
    if fixed_rotation and rot_prior is not None:
        raise ValueError("fixed_rotation and rot_prior are exclusive")
    free = [3, 4, 5] if fixed_rotation else list(range(6))
    n = len(free)
    K, D = camera_params(K, D)
    T_cw = np.asarray(T_cw, dtype=np.float64)
    T_ref_inv = invert(np.asarray(T_gw, dtype=np.float64)) if T_gw is not None else np.eye(4)
    used, undist = [], []
    x0 = _pose_vec(T_cw)
    for b in blocks:
        if not len(b.xyz):
            continue
        keep = np.ones(len(b.xyz), bool)
        if b.kind != "diamond" and max_reprojection_px is not None:
            keep = np.linalg.norm(project(b.xyz, x0[:3], x0[3:], K, D) - b.xy, axis=1) <= max_reprojection_px
        if not keep.any():
            continue
        bb = Block(b.xyz[keep], b.xy[keep], b.sigma_px, b.robust, b.kind, b.frame)
        used.append(bb)
        undist.append(undistort(bb.xy, K, D))
    if not used:
        return {"ok": False, "reason": "no_observations"}

    def whitened(xi):
        T = se3_left_perturb(T_cw, xi)
        x = _pose_vec(T)
        r = np.concatenate([((project(b.xyz, x[:3], x[3:], K, None) - u) / b.sigma_px).ravel()
                            for b, u in zip(used, undist)])
        if rot_prior is not None:
            r = np.concatenate([r, rot_prior.residual(x[:3])])
        return r

    r0 = whitened(np.zeros(6))
    m = len(r0)
    J = _numeric_jacobian(whitened, m, step, free)
    # IRLS weights (per 2D residual, both components) and robust cost.
    w = np.ones(m)
    cost = 0.0
    offset = 0
    for b in used:
        n_b = 2 * len(b.xyz)
        r = r0[offset:offset + n_b].reshape(-1, 2)
        norms = np.linalg.norm(r, axis=1)
        if b.robust and huber:
            w[offset:offset + n_b] = np.repeat(huber_weights(norms, huber_delta), 2)
            cost += float(np.sum((r * huber_scale(norms, huber_delta)[:, None]) ** 2))
        else:
            cost += float(np.sum(r ** 2))
        offset += n_b
    if rot_prior is not None:
        cost += float(np.sum(r0[offset:] ** 2))        # prior rows: weight 1
    info = J.T @ (w[:, None] * J)
    singular = np.linalg.svd(info, compute_uv=False)
    rank = int(np.count_nonzero(singular > singular[0] * 1e-12)) if singular[0] > 0 else 0
    cov = np.linalg.pinv(info) if rank < n else np.linalg.inv(info)
    dof = m - n
    s2 = cost / dof if dof > 0 else float("nan")
    cov_post = s2 * cov if dof > 0 else np.full((n, n), np.nan)
    if n < 6:                                          # back to the 6x6 layout, fixed parameters = 0
        cov6, post6 = np.zeros((6, 6)), np.zeros((6, 6))
        cov6[np.ix_(free, free)], post6[np.ix_(free, free)] = cov, cov_post
        cov, cov_post = cov6, post6

    # K2: motion.rotvec (cv2.Rodrigues) returns 0 for rotations below ~1e-5 rad, so near
    # the golden orientation (e.g. a hard orientation lock: dR = I exactly) the theta
    # derivative vanished. There (|theta| < SMALL_THETA_RAD) scipy's log map is used;
    # elsewhere the old path, so those results are unchanged bit for bit.
    theta0 = Rotation.from_matrix((T_cw @ T_ref_inv)[:3, :3]).as_rotvec()
    log_map = _rotvec_scipy if np.linalg.norm(theta0) < SMALL_THETA_RAD else rotvec

    def center_and_theta(xi):
        dT = se3_left_perturb(T_cw, xi) @ T_ref_inv
        return np.r_[camera_center_in_golden(dT), log_map(dT[:3, :3])]

    GH = _numeric_jacobian(center_and_theta, 6, step)
    G, H = GH[:3], GH[3:]
    cov_c, cov_th = G @ cov @ G.T, H @ cov @ H.T
    cov_c_post, cov_th_post = G @ cov_post @ G.T, H @ cov_post @ H.T
    sd = lambda C, scale: (np.sqrt(np.clip(np.diag(C), 0, None)) * scale).tolist()  # noqa: E731
    out = {
        "ok": rank == n, "rank": rank, "num_residuals": m, "dof": dof, "robust_cost": cost, "s2": s2,
        "cov_xi": cov.tolist(), "cov_xi_post": cov_post.tolist(),
        "cov_center_mm2": (cov_c * 1e6).tolist(), "cov_center_mm2_post": (cov_c_post * 1e6).tolist(),
        "cov_rot_deg2": (cov_th * (180 / np.pi) ** 2).tolist(),
        "sigma_center_mm": sd(cov_c, 1000.0), "sigma_center_mm_post": sd(cov_c_post, 1000.0),
        "sigma_rot_deg": sd(cov_th, 180 / np.pi), "sigma_rot_deg_post": sd(cov_th_post, 180 / np.pi),
        "xi_order": "omega_rad(3), v_m(3); left perturbation of T_cw",
    }
    if fixed_rotation or rot_prior is not None:
        out.update(orientation_lock="hard" if fixed_rotation else "soft", num_params=n)
    return out
