"""Table of commanded position vs the camera centre / rotation measured by the board (GT-B), the Diamond
and the whole image field -> CSV. Needs 01 and 05.
Usage: python 13_position_table.py <cache> <out.csv>
"""
import csv
import pickle
import sys

from _e0 import CALIB
import cv2
import numpy as np

from app.modules.artifact_pose.common import read_calibration
from app.modules.artifact_pose.motion import as_T, average_poses, camera_center_in_golden, relative_motion, rotvec
from app.modules.ground_truth.reference_board import BoardSpec

STEPS_PER_MM = 800.0
cal = read_calibration(CALIB)
K, D = cal["K"], cal["D"]
corners = BoardSpec().board().getChessboardCorners().astype(float)


def solve(obj, img, r=None, t=None):
    if r is None:
        _, r, t = cv2.solvePnP(obj, img, K, D, flags=cv2.SOLVEPNP_IPPE)
    return as_T(*cv2.solvePnPRefineLM(obj, img, K, D, r, t))


def motion(T_golden, T):
    d = relative_motion(T_golden, T)
    return np.r_[camera_center_in_golden(d) * 1000, np.degrees(rotvec(d[:3, :3]))]


obs = pickle.load(open(sys.argv[1] + "/obs.pkl", "rb"))
whole = pickle.load(open(sys.argv[1] + "/wf.pkl", "rb"))
rows = []
for sess in ("E0.6/E06_X", "E0.6/E06_Z", "E0.3/E03_P000"):
    frames = [o for o in obs if o["sess"] == sess and o["bc"] is not None and len(o["bi"]) == 24 and o["dia"]]
    for o in frames:
        d = o["dia"]
        o["board"] = solve(corners[o["bi"]], o["bc"])
        o["diamond"] = solve(d["obj_pts"].astype(float), d["corners"].astype(float),
                             d["rvec"].reshape(3, 1).astype(float), d["tvec"].reshape(3, 1).astype(float))
    golden = [o for o in frames if o["role"] == "golden"]
    ref = {m: average_poses([o[m] for o in golden]) for m in ("board", "diamond")}
    groups = {}
    for o in frames:
        if o["role"] != "golden":
            groups.setdefault((o["odo"]["x_steps"] / STEPS_PER_MM, o["odo"]["z_steps"] / STEPS_PER_MM), []).append(o)
    for key in sorted(groups):
        for m in ("board", "diamond"):
            v = np.array([motion(ref[m], o[m]) for o in groups[key]])
            rows.append([sess, *key, m, len(v), *v.mean(0)])
        if key in whole[sess]:
            rows.append([sess, *key, "whole_field", "", *whole[sess][key]])
with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["session", "x_cmd_mm", "z_cmd_mm", "source", "n_frames", "cx_mm", "cy_mm", "cz_mm", "rx_deg", "ry_deg",
                "rz_deg"])
    w.writerows([[f"{v:.4f}" if isinstance(v, float) else v for v in r] for r in rows])
cmd = {"board": [], "diamond": [], "whole_field": []}
for r in rows:
    if r[0] == "E0.3/E03_P000" and r[1] < 100:
        cmd[r[3]].append(float(np.linalg.norm(np.array(r[5:8]) - [r[1], 0, r[2]])))
print("E0.3 grid, distance of the position mean to the command (axes taken as camera x / z, mm): " +
      "; ".join(f"{k} median {np.median(v):.2f} max {max(v):.2f}" for k, v in cmd.items()))
# Rotation / translation coupling: for a plane at depth Z0, a rotation error d_ry looks like a shift of Z0 * d_ry.
Z0 = 663.0  # mm, golden camera to plane (05_whole_field_motion.txt)
val = {(r[0], r[1], r[2], r[3]): np.array(r[5:11]) for r in rows}
pairs = []
print(f"board minus whole field along X (Z0 = {Z0:.0f} mm): session, x_cmd, z_cmd, d_cx mm, d_ry deg, Z0*d_ry mm")
for (s, x, z, m), b in val.items():
    w_ = val.get((s, x, z, "whole_field"))
    if m == "board" and w_ is not None:
        d_cx, d_ry = b[0] - w_[0], b[4] - w_[4]
        pairs.append((d_cx, Z0 * np.radians(d_ry)))
        print(f"  {s} {x:7.1f} {z:7.1f} {d_cx:7.2f} {d_ry:7.3f} {Z0 * np.radians(d_ry):7.2f}")
a = np.array(pairs)
print(f"{len(a)} positions: corr(d_cx, Z0*d_ry) = {np.corrcoef(a.T)[0, 1]:.3f}; rms d_cx {np.sqrt((a[:, 0] ** 2).mean()):.2f} mm; "
      f"rms after removing the coupled part (sign from the fit) "
      f"{np.sqrt(((a[:, 0] - a[:, 1] * np.sign(np.corrcoef(a.T)[0, 1])) ** 2).mean()):.2f} mm")
print(len(rows), "rows ->", "positions.csv")
