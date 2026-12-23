"""DIAGNOSTIC ONLY: can the three official golden sources be built when the light is brighter, and are they any
good? Light gain is simulated. Quality = height of the landmarks above the Diamond plane (the painting is flat)
and M1 / M4 on the 27 E0.3 grid frames, against the command and the whole-field motion.
Usage: python 14_golden_sources_vs_light.py <cache> <gain,gain,...> <gain used for the pose check, 0 = none>
"""
import pickle
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from _e0 import CALIB, SESSIONS
import cv2
import numpy as np

import app.modules.artifact_pose.methods as M
from app.experiments.session import load_session
from app.modules.artifact_pose.common import read_calibration
from app.modules.ground_truth.reference_board import BoardSpec, board_mask, detect_reference_board

cv2.setNumThreads(2)
cal = read_calibration(CALIB)
K, D = cal["K"], cal["D"]
spec = BoardSpec()
session = load_session(str(SESSIONS) + "/E0.3/E03_P000", verify=False)
whole = pickle.load(open(sys.argv[1] + "/wf.pkl", "rb"))["E0.3/E03_P000"]
x = np.arange(256) / 255.0
linear = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def lut(gain):
    v = np.clip(linear * gain, 0, 1)
    return np.clip(255 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055), 0, 255).astype(np.uint8)


def load(frame):
    im = frame.load()
    d = detect_reference_board(im, K, D, spec)
    return im, board_mask(im.shape, d.get("hull_polygon_px"), spec.mask_dilate_px)


def q(e):
    return f"med {np.median(e):.2f} p90 {np.percentile(e, 90):.2f} max {np.max(e):.2f}"


golden, right = [load(g) for g in session.golden_frames()], load(session.stereo_right())
m1 = M.PoseMethodConfig(method="M1", backend="python")
m4 = M.PoseMethodConfig(method="M4", backend="python", covariance=True)
pose_gain = float(sys.argv[3])
frames = []
if pose_gain:
    with ThreadPoolExecutor(3) as ex:
        frames = [(f.get("target"), cv2.LUT(im, lut(pose_gain)), m)
                  for f, (im, m) in zip(session.evaluation_frames(), ex.map(load, session.evaluation_frames()))]
for gain in [float(g) for g in sys.argv[2].split(",")]:
    table = lut(gain)
    for source in ("diamond", "commanded", "commanded_epipolar"):
        out, first, rule = [], None, []
        for im, mask in golden:
            try:
                gm = M.build_golden_model(cv2.LUT(im, table), cv2.LUT(right[0], table), K, D, cfg=m4,
                                          workdir=tempfile.mkdtemp(), stereo_source=source, masks=(mask, right[1]))
                z = np.asarray(gm.hybrid["points_3d"])[:, 2] * 1000
                first = first or gm
                rule.append(gm.meta["hybrid_stereo"])
                out.append(f"{len(z)} points, height med {np.median(z):.1f} p10..p90 "
                           f"{np.percentile(z, 10):.1f}..{np.percentile(z, 90):.1f} mm")
            except ValueError as exc:
                out.append(str(exc)[:52])
        print(f"x{gain:.1f} {source}: " + " | ".join(out), flush=True)
        if source == "commanded_epipolar" and rule:   # inputs of the fixed rule of e0_stereo_check.py
            print("    e0_stereo_check inputs (limits: 2 mm, 1 deg): Diamond baseline - 100 mm = " +
                  ", ".join(f"{m['diamond_baseline_mm'] - 100:.2f}" for m in rule) + " mm; angle Diamond-epipolar = " +
                  ", ".join(f"{m['angle_to_diamond_deg']:.2f}" for m in rule) + " deg", flush=True)
        if gain != pose_gain or first is None:
            continue

        def one(item):
            target, im, mask = item
            key = (float(target["x_mm"]), float(target["z_mm"]))
            res = []
            for cfg in (m1, m4):
                e = M.estimate_pose([im], first, cfg, masks=[mask])
                c = np.asarray(e.camera_center_in_golden_m) * 1000
                res.append((np.linalg.norm(c - [key[0], 0, key[1]]), np.linalg.norm(c - whole[key][:3]),
                            e.strategy_used != "diamond"))
            return res

        with ThreadPoolExecutor(3) as ex:
            r = np.array(list(ex.map(one, frames)), float)
        for i, name in enumerate(("M1", "M4")):
            print(f"    {name}: ORB used {int(r[:, i, 2].sum())}/{len(r)}; vs command {q(r[:, i, 0])}; "
                  f"vs whole field {q(r[:, i, 1])} mm", flush=True)
