"""K2 / decision Q1 at G2b: covariance theta derivative near the golden orientation.

motion.rotvec (cv2.Rodrigues) returns 0 below ~1e-5 rad, so sigma_rot was 0 near
the golden orientation. For |theta| < 1e-4 rad covariance.py now uses scipy's log
map; outside that region the result must equal the old code (frozen C0 copy).
"""
import cv2
import numpy as np
import pytest

import synth
from app.modules.artifact_pose.covariance import pose_covariance
from test_c0_char_solver import _c0_pose_covariance  # frozen C0 copy
from app.modules.artifact_pose.geometry import project
from app.modules.artifact_pose.solver import Block

K = synth.scaled_intrinsics(960)
D = np.zeros(5)
H = 0.02
DIAMOND = np.array([[-H, H, 0], [H, H, 0], [H, -H, 0], [-H, -H, 0]])

# Golden orientation slightly off 180 deg: exactly at 180 deg the rvec round trip of
# pose_covariance (_pose_vec / cv2.Rodrigues) loses one Jacobian column (pre-existing).
T_G2 = synth.make_T(synth.rotvec_deg_to_R([178.0, 1.5, -0.7]), [0.01, -0.005, 0.66])


# ---------------------------------------------------------------------------

def view(theta_rad, rng, c=(0.004, -0.002, 0.003)):
    """Noisy Diamond + ORB blocks of a translation-only view; the pose is evaluated rotated by theta."""
    T_obs = synth.make_T(np.eye(3), -np.asarray(c)) @ T_G2
    r, t = cv2.Rodrigues(T_obs[:3, :3])[0].ravel(), T_obs[:3, 3]
    orb = np.c_[rng.uniform(-0.3, 0.3, 120), rng.uniform(-0.2, 0.2, 120), rng.uniform(-0.02, 0.02, 120)]
    blocks = [Block(DIAMOND, project(DIAMOND, r, t, K, D) + rng.normal(0, 0.3, (4, 2)), 0.3, False, "diamond"),
              Block(orb, project(orb, r, t, K, D) + rng.normal(0, 1.0, (120, 2)), 1.0, True, "orb")]
    dR = synth.rotvec_deg_to_R(np.degrees([0.0, theta_rad, 0.0]))
    return blocks, synth.make_T(dR, -dR @ np.asarray(c)) @ T_G2


def test_covariance_theta_derivative_near_identity():
    rng = np.random.default_rng(5)
    sig = {}
    for theta in (0.0, 1e-6, 2e-4):
        blocks, T_cw = view(theta, rng)
        cov = pose_covariance(T_cw, blocks, K, D, huber_delta=2.0, T_gw=T_G2)
        assert cov["ok"] and cov["rank"] == 6
        sig[theta] = np.asarray(cov["sigma_rot_deg"])
    assert np.all(sig[0.0] > 0) and np.all(sig[1e-6] > 0)                  # was exactly 0 before K2
    np.testing.assert_allclose(sig[0.0], sig[2e-4], rtol=0.2)              # continuous across the switch


@pytest.mark.parametrize("theta", [1.01e-4, 2e-4, 1e-3, 0.02])     # region |theta| < 1e-4 rad is open
def test_covariance_unchanged_outside_the_small_angle_region(theta):
    blocks, T_cw = view(theta, np.random.default_rng(6))
    new = pose_covariance(T_cw, blocks, K, D, huber_delta=2.0, T_gw=T_G2)
    old = _c0_pose_covariance(T_cw, blocks, K, D, huber_delta=2.0, T_gw=T_G2)
    for key in ("cov_xi", "cov_center_mm2", "cov_rot_deg2", "sigma_center_mm", "sigma_rot_deg", "s2"):
        np.testing.assert_allclose(new[key], old[key], rtol=1e-12, atol=0, err_msg=key)
