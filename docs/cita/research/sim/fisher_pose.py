#!/usr/bin/env python3
"""Fisher-information sanity check for PLAN_v2 (H1b, GT quality, E3 magnitudes).

Not product code: a back-of-the-envelope model of the rig geometry used to
justify planned sample sizes and to predict *orders of magnitude*. Every
number printed here is a model prediction (assumption), never a result.

Geometry (assumed): frontal camera at Z = 650 mm from the painting plane,
K of camera_params_lens_1.5.yaml (3840x2160, no distortion), A4 painting
(297x210 mm) centred at the origin, Diamond 40 mm centred at X = -200 mm,
reference board 5x7 / 30 mm (4x6 inner corners) centred at X = +230 mm.
Pose parameters: left perturbation [omega (rad), v (m)] of T_cw.
"""
import numpy as np

K = np.array([[2922.2458, 0, 1871.3666], [0, 2935.1435, 1047.8805], [0, 0, 1.0]])
Z0 = 0.650
R = np.diag([1.0, -1.0, -1.0])          # x_cam = X, y_cam = -Y, z_cam = -Z (camera looks at the plane)
C = np.array([0.0, 0.0, Z0])
t = -R @ C


def project(Xw, R, t):
    Xc = Xw @ R.T + t
    uv = Xc[:, :2] / Xc[:, 2:3]
    return uv @ K[:2, :2].T + K[:2, 2]


def skew(w):
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])


def exp_so3(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3) + skew(w)
    k = skew(w / th)
    return np.eye(3) + np.sin(th) * k + (1 - np.cos(th)) * k @ k


def jac(Xw, R, t, h=1e-7):
    """d(uv)/d[omega, v] for T <- exp([omega, v]) T (numeric, central)."""
    J = np.zeros((2 * len(Xw), 6))
    for k in range(6):
        e = np.zeros(6); e[k] = h
        def p(sign):
            dR = exp_so3(sign * e[:3])
            return project(Xw, dR @ R, dR @ t + sign * e[3:]).ravel()
        J[:, k] = (p(1) - p(-1)) / (2 * h)
    return J


def centre_cov(info, R, t, fixed_rotation=False):
    """Covariance of the camera centre C = -R^T t (mm^2)."""
    if fixed_rotation:
        cov_v = np.linalg.inv(info[3:, 3:])
        G = -R.T                                   # dC/dv with R fixed
        return G @ cov_v @ G.T * 1e6
    cov = np.linalg.inv(info)
    # dC/d[omega, v] numerically
    h = 1e-7
    G = np.zeros((3, 6))
    for k in range(6):
        e = np.zeros(6); e[k] = h
        def c(sign):
            dR = exp_so3(sign * e[:3]); Rn, tn = dR @ R, dR @ t + sign * e[3:]
            return -Rn.T @ tn
        G[:, k] = (c(1) - c(-1)) / (2 * h)
    return G @ cov @ G.T * 1e6


def grid(cx, cy, w, h, nx, ny):
    xs, ys = np.linspace(cx - w / 2, cx + w / 2, nx), np.linspace(cy - h / 2, cy + h / 2, ny)
    return np.array([[x, y, 0.0] for x in xs for y in ys])


rng = np.random.default_rng(2027)
diamond = np.array([[-0.02, 0.02, 0], [0.02, 0.02, 0], [0.02, -0.02, 0], [-0.02, -0.02, 0]]) + [-0.200, 0, 0]
board = grid(0.230, 0.0, 0.090, 0.150, 4, 6)                       # 4x6 inner corners, 30 mm pitch


def orb_points(n):
    return np.c_[rng.uniform(-0.1485, 0.1485, n), rng.uniform(-0.105, 0.105, n), np.zeros(n)]


def report(name, blocks, fixed=False):
    info = np.zeros((6, 6))
    for X, s in blocks:
        J = jac(X, R, t)
        info += J.T @ J / s ** 2
    cov = centre_cov(info, R, t, fixed_rotation=fixed)
    sd = np.sqrt(np.diag(cov))
    out = f"{name:58s} sigma_C [mm] x={sd[0]:6.2f} y={sd[1]:6.2f} z={sd[2]:6.2f} |C|~{np.sqrt(np.trace(cov)):6.2f}"
    if not fixed:
        c6 = np.linalg.inv(info)
        corr = c6[1, 3] / np.sqrt(c6[1, 1] * c6[3, 3])          # pan (omega_y) vs v_x
        out += f"  corr(pan, v_x)={corr:+.3f}"
    print(out)
    return sd


print("== Single-frame precision at the golden pose (model; sigma in px given per block) ==")
for sd_d in (0.3, 0.5):
    report(f"M1-like: Diamond only, sigma_d={sd_d}", [(diamond, sd_d)])
for n in (30, 100, 300):
    o = orb_points(n)
    report(f"M4-like: Diamond 0.3 + {n} ORB @1.0 px (6 DoF)", [(diamond, 0.3), (o, 1.0)])
    report(f"M4-T-like: same, orientation fixed (3 DoF)", [(diamond, 0.3), (o, 1.0)], fixed=True)
for sb in (0.1, 0.2, 0.3):
    report(f"GT board 4x6 corners, sigma_b={sb} (6 DoF)", [(board, sb)])
print("note: relative pose (current vs golden) adds the golden's own error; frame averaging divides by sqrt(k).")

print("\n== E3 magnitudes at Z=650 mm, f~2922 px (model) ==")
f = 2922.0
for T in (2, 5, 10, 20):
    par = [f * T * h / (650.0 * (650.0 - h)) for h in (0.5, 3.0, 25.0)]
    spec = 0.5 * T * f / 650.0                # highlight moves ~T/2 on the plane when light and camera are equidistant
    print(f"translation {T:>2} mm: parallax px for relief h=0.5/3/25 mm = {par[0]:.2f}/{par[1]:.2f}/{par[2]:.2f};"
          f" specular highlight shift ~{spec:.1f} px; image shift ~{T * f / 650:.0f} px")
for a in (0.5, 1, 2, 4):
    print(f"pure rotation {a} deg about the projection centre: parallax 0, highlight shift 0 (exact homography);"
          f" image shift ~{f * np.tan(np.deg2rad(a)):.0f} px")
for a in (1, 2, 4):
    print(f"stand rotated {a} deg about the painting centre: camera also moves ~{650 * np.deg2rad(a):.1f} mm relative to the painting")


def rot_sd_deg(blocks):
    info = np.zeros((6, 6))
    for X, s in blocks:
        J = jac(X, R, t)
        info += J.T @ J / s ** 2
    return np.rad2deg(np.sqrt(np.diag(np.linalg.inv(info))[:3]))


print("\n== GT board options (model, single frame, 6 DoF) ==")
board_l = grid(-0.250, 0.0, 0.090, 0.150, 4, 6)
board_r = grid(0.250, 0.0, 0.090, 0.150, 4, 6)
board_a4 = grid(0.250, 0.0, 0.125, 0.200, 6, 9)                    # 7x10 squares of 25 mm -> 6x9 inner corners
for name, blocks in (("1 board 5x7/30 mm at +230 mm, 0.15 px", [(board, 0.15)]),
                     ("1 board A4 7x10/25 mm at +250 mm, 0.15 px", [(board_a4, 0.15)]),
                     ("2 boards 5x7/30 mm at -250 and +250 mm, 0.15 px", [(board_l, 0.15), (board_r, 0.15)])):
    sd = report(name, blocks)
    r = rot_sd_deg(blocks)
    print(f"{'':58s} sigma_rot [deg] x={r[0]:.3f} y={r[1]:.3f} z={r[2]:.3f}; relative (x sqrt2) / 3-frame mean (/sqrt3): |C| ~ {np.sqrt(2/3)*np.sqrt(np.sum(sd**2)):.2f} mm")

print("\n== Orientation-lock bias (model): translation error ~ Z * orientation error ==")
for d in (0.01, 0.02, 0.05, 0.1, 0.2):
    print(f"orientation error {d:.2f} deg -> camera-centre bias ~{650*np.deg2rad(d):.2f} mm")
