"""K6: E2 re-placement tools on the laptop -- guide_placement wording, the a/b/c flow in
--virtual mode (all log fields), --dry-run / real SSH command strings (never executed), and
eval_replacement on known data."""
import json
import shlex
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

SERVER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVER / "tools" / "experiments"))
import eval_replacement  # noqa: E402
import guide_placement as G  # noqa: E402
import run_replacement_trials as R  # noqa: E402

from app.experiments.trial_log import read_jsonl  # noqa: E402


# ------------------------------------------------------------------ guidance
def theta_of_physical_turn(deg_left: float) -> list:
    """rotvec(dR) when the camera is physically turned ``deg_left`` to the LEFT (seen from above)."""
    R_phys = Rotation.from_rotvec([0, -np.deg2rad(deg_left), 0]).as_matrix()   # camera -> golden
    return np.degrees(Rotation.from_matrix(R_phys.T).as_rotvec()).tolist()


def test_yaw_first_and_clockwise_when_turned_left():
    g = G.guidance([0.0, 0.0, 0.0], theta_of_physical_turn(2.0))
    assert [s["action"] for s in g["instructions"]] == ["rotate"] and not g["stop"]
    assert g["instructions"][0]["text"] == "xoay đế 2,0° theo chiều kim đồng hồ (nhìn từ trên)"
    g = G.guidance([30.0, 0.0, 0.0], theta_of_physical_turn(-1.24))          # turned right: counter-clockwise
    assert g["instructions"][0]["text"] == "xoay đế 1,2° ngược chiều kim đồng hồ (nhìn từ trên)"
    assert len(g["instructions"]) == 1                                         # translation re-measured after


def test_translation_words_reserve_stop_and_warnings():
    # camera 8 mm left of and 5 mm behind the golden, 3 mm low, pitched 0.8 deg
    g = G.guidance([-8.0, 3.0, -5.0], [0.8, 0.0, 0.0], reserve_mm=(2.0, 2.0))
    texts = [s["text"] for s in g["instructions"]]
    assert texts[0] == "dời đế 8 mm sang phải" and texts[1].startswith("đẩy vào ") and texts[1].endswith(" mm")
    assert not g["stop"]
    warn = " | ".join(w["text"] for w in g["warnings"])
    assert "camera thấp hơn golden 3 mm" in warn and "pitch 0,8°" in warn
    g = G.guidance([12.0, 0.0, 6.0], [0.0, 0.0, 0.0], reserve_mm=(2.0, 2.0))
    assert [s["text"] for s in g["instructions"]] == ["dời đế 12 mm sang trái", "kéo ra 6 mm"]
    g = G.guidance([12.0, 0.0, 6.0], [0.0, 0.3, 0.0], reserve_mm=(40.0, 40.0))  # |yaw| < 0.5 and inside reserve
    assert g["stop"] and g["instructions"][0]["action"] == "stop"


# ------------------------------------------------------------------ --virtual flow
def test_virtual_flow_runs_a_b_c_and_logs_every_field(tmp_path):
    assert R.main(["--painting", "P101", "--virtual", "--n-trials", "4", "--log-root", str(tmp_path / "logs"),
                   "--run-id", "v"]) == 0
    rows = read_jsonl(tmp_path / "logs" / "E2r" / "v.jsonl")
    plan = [r for r in rows if r["arm"] == "plan"]
    assert len(plan) == 1 and len(plan[0]["output"]["offsets"]) == 4
    assert plan[0]["output"]["axis_model"]["source"] == "golden_stereo_fallback"
    caps = [r for r in rows if r.get("record_type") == "capture"]
    assert {r["arm"] for r in caps} == {"a", "b", "c"}
    for r in caps:
        assert {"trial", "round", "painting", "operator", "label", "initial_offset"} <= set(r["input"])
        assert {"gt_b", "pose_ok", "pose_c_mm", "pose_rotvec_deg", "t_capture_s"} <= set(r["output"])
        assert r["git_commit"] is not None and r["schema"] == "cita.trial.v1"
    assert all("guidance" in r["output"] for r in caps if r["arm"] == "b")
    for r in (r for r in caps if r["arm"] == "c"):
        cmd = r["output"]["command"]
        assert cmd["axes"] == ["x_mm", "z_mm"] and cmd["servo_enabled"] is False and cmd["dq"][2:] == [0.0, 0.0]
    trials = [r["output"] for r in rows if r["arm"] == "trial"]
    assert len(trials) == 4 and {t["operator"] for t in trials} == {"A", "B"}
    for t in trials:
        assert set(t["final"]) == {"a", "b", "c"} and t["stop_c"] in ("converged", "max_rounds", "out_of_range")
        assert t["final"]["c"]["t_norm_mm"] < t["final"]["a"]["t_norm_mm"] + 1.0
    assert np.median([t["final"]["c"]["t_norm_mm"] for t in trials]) < 2.0


def test_initial_offsets_are_seeded_and_in_range():
    a, b = R.initial_offsets(7, 12, ["A", "B"]), R.initial_offsets(7, 12, ["A", "B"])
    assert a == b and a != R.initial_offsets(8, 12, ["A", "B"])
    assert all(5 <= o["shift_cm"] <= 30 and 5 <= abs(o["yaw_deg"]) <= 20 for o in a)
    assert [o["operator"] for o in a[:4]] == ["A", "B", "A", "B"]


# ------------------------------------------------------------------ SSH commands (not executed)
def pi_args(tmp_path, *extra):
    return ["--painting", "P101", "--pi", "pi@rig.local", "--pi-embed", "/home/pi/artifact/embed",
            "--pi-python", "/home/pi/venv/bin/python", "--n-trials", "1", "--sessions-out", str(tmp_path / "sess"),
            "--log-root", str(tmp_path / "logs"), "--run-id", "r", "--awb-from", "data/awb_gains.json",
            "--x-range-mm=-60,60", "--z-range-mm=-40,40", *extra]


def run_fake(tmp_path, *extra):
    cmds, prompts = [], []

    def runner(cmd):
        cmds.append(cmd)
        return type("Res", (), {"returncode": 0})()
    assert R.main(pi_args(tmp_path, *extra), runner=runner, ask=lambda text: prompts.append(text) or "") == 0
    return cmds, prompts


def remote_argv(cmd):
    assert cmd[0] == "ssh" and cmd[1] == "pi@rig.local"
    head, _, tail = cmd[2].partition(" && ")
    assert head == "cd /home/pi/artifact/embed"
    argv = shlex.split(tail)
    assert argv[:2] == ["/home/pi/venv/bin/python", "tools/capture_session.py"]
    return argv[2:]


def test_dry_run_commands(tmp_path):
    cmds, prompts = run_fake(tmp_path, "--dry-run")
    at = remote_argv(cmds[0])
    assert at[-2:] == ["jog", "--at-mark"] and "--servo-disabled" in at and "--dry-run" in at
    cap = remote_argv(cmds[1])
    assert cap[cap.index("--session-id") + 1] == "r_t00_a0"
    assert cap[-6:] == ["manual", "--label", "t00_a0", "--frames", "3", "--yes"]
    for flag, value in (("--exp", "E2"), ("--out", "data/sessions"), ("--painting-id", "P101"), ("--lighting", "L1"),
                        ("--operator", "A"), ("--awb-from", "data/awb_gains.json")):
        assert cap[cap.index(flag) + 1] == value
    assert cmds[2] == ["scp", "-r", "pi@rig.local:data/sessions/E2/r_t00_a0", str(tmp_path / "sess" / "E2")]
    every = [x for c in cmds if c[0] == "ssh" for x in remote_argv(c)]
    assert "--i-know-hardware-moves" not in every and "--servo-disabled" in every
    assert all("--servo-disabled" in remote_argv(c) for c in cmds if c[0] == "ssh")
    assert any("jog --at-mark" in p for p in prompts) and any("đặt lại rig theo vạch" in p for p in prompts)


def test_real_mode_commands_and_jog(tmp_path):
    cmds, _ = run_fake(tmp_path)
    cap = remote_argv(cmds[1])
    assert "--i-know-hardware-moves" in cap and "--confirm-envelope" in cap and "--dry-run" not in cap
    assert cap[cap.index("--x-range-mm") + 1] == "-60,60"
    import argparse
    args = argparse.Namespace(pi="pi@rig.local", pi_embed="/e", pi_python="py", pi_out="data/sessions",
                              painting="P1", lighting="L1", dry_run=True, awb_from=None, x_range_mm=None,
                              z_range_mm=None, sessions_out=str(tmp_path), run_id="r", frames=3)
    seen = []
    pi = R.PiBackend(args, None, runner=lambda c: seen.append(c) or type("Res", (), {"returncode": 0})(), ask=str)
    pi.jog(1.25, -3.0, operator="B")
    argv = shlex.split(seen[0][2].partition(" && ")[2])
    assert argv[-5:] == ["jog", "--x", "1.250", "--z", "-3.000"] and "--operator" in argv


def test_slider_limits_come_from_the_mark_ranges(tmp_path):
    import argparse
    ns = argparse.Namespace(virtual=False, x_range_mm="-30,120", z_range_mm="-40,40", reserve_x_mm=None,
                            reserve_z_mm=None)
    assert R.slider_limits(ns) == (((-30.0, 120.0), (-40.0, 40.0)), (30.0, 40.0))
    ns.reserve_x_mm = 20.0
    assert R.slider_limits(ns)[1] == (20.0, 40.0)
    ns.z_range_mm = None
    with pytest.raises(SystemExit, match="required on the rig"):
        R.slider_limits(ns)
    ns.z_range_mm = "5,40"
    with pytest.raises(SystemExit, match="MIN <= 0 <= MAX"):
        R.slider_limits(ns)
    ns = argparse.Namespace(virtual=True, x_range_mm=None, z_range_mm=None, reserve_x_mm=None, reserve_z_mm=None)
    assert R.slider_limits(ns) == (((-100.0, 100.0), (-100.0, 100.0)), (40.0, 40.0))
    # the controller refuses a command leaving the asymmetric range
    from app.modules.artifact_pose.control import TwoAxisController
    ctrl = TwoAxisController({"a_x": np.array([1.0, 0, 0]), "a_z": np.array([0, 0, 1.0]), "source": "t"},
                             travel_mm=((-30.0, 120.0), (-40.0, 40.0)))
    from app.modules.artifact_pose.control import ControlState
    st = ControlState(iteration=0, c_mm=np.array([35.0, 0.0, 0.0]), theta_deg=np.zeros(3))   # needs x -35 < -30
    assert ctrl.step(st).reason == "out_of_range"
    st = ControlState(iteration=0, c_mm=np.array([-100.0, 0.0, 0.0]), theta_deg=np.zeros(3))  # x +100 <= 120
    assert ctrl.step(st).dq[0] == pytest.approx(100.0)


# ------------------------------------------------------------------ eval_replacement
def fake_rows(finals: list[dict]) -> list[dict]:
    rows = []
    for i, f in enumerate(finals):
        out = {"trial": i, "operator": "A", "final": {}, "rounds_b": 1, "n_slider_commands": 2, "time_s": 300.0,
               "stop_c": "converged"}
        for s, (t, r) in f.items():
            out["final"][s] = {"ok": True, "t_mm": [t, 0.0, 0.0], "t_norm_mm": t, "R_deg": [0.0, r, 0.0],
                               "R_norm_deg": r, "yaw_deg": r, "pitch_deg": 0.0, "roll_deg": 0.0}
        rows.append({"arm": "trial", "record_type": "trial", "input": {"painting": "P101"}, "output": out,
                     "run_id": "x"})
    return rows


def test_eval_replacement_known_rates_and_tests():
    # 20 trials: a within tau (3 mm) in 4, b in 8, c in 18
    finals = [{"a": (2.0 if i < 4 else 9.0, 2.0), "b": (2.5 if i < 8 else 6.0, 0.4),
               "c": (1.0 if i < 18 else 4.0, 0.4)} for i in range(20)]
    res = eval_replacement.evaluate(fake_rows(finals), {"tau_t_mm": 3.0})
    assert [res["summary"][s]["within_tau"] for s in "abc"] == [0.2, 0.4, 0.9]
    ac = [x for x in res["paired_tests"]["within_tau"] if x["contrast"] == "a-c"][0]
    assert (ac["only_first"], ac["only_c"]) == (0, 14) and ac["p_holm"] < 0.001
    assert res["h4"]["supported"] and res["paired_tests"]["residual_t"][0]["median_diff_mm"] == 8.0
    assert len(res["residuals"]) == 60 and {"trial", "step", "t_norm_mm", "R_norm_deg"} <= set(res["residuals"][0])
    # c at 0.75 < 0.8 -> H4 not supported even if better than a
    finals = [{**f, "c": (1.0 if i < 15 else 4.0, 0.4)} for i, f in enumerate(finals)]
    assert not eval_replacement.evaluate(fake_rows(finals), {"tau_t_mm": 3.0})["h4"]["supported"]


def test_eval_replacement_cli_with_tau_from_e3(tmp_path):
    log = tmp_path / "e2r.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in fake_rows([{"a": (5.0, 1.0), "b": (4.0, 0.3), "c": (1.0, 0.3)}] * 5))
                   + "\n", encoding="utf-8")
    e3 = tmp_path / "e3.json"
    e3.write_text(json.dumps({"experiment": "E3", "tolerance": {"tau_t": [
        {"pipeline": "P2", "surface": "glossy", "lighting": "L1", "margin": 0.05, "primary": True, "tau": 4.5,
         "censored": False, "ci95": [3.0, 6.0]},
        {"pipeline": "P2", "surface": "matte", "lighting": "L1", "margin": 0.05, "primary": True, "tau": 9.0,
         "censored": False, "ci95": None}]}}), encoding="utf-8")
    out = tmp_path / "ev"
    assert eval_replacement.main(["--logs", str(log), "--e3-eval", str(e3), "--out", str(out),
                                  "--log-root", str(tmp_path / "logs")]) == 0
    ev = json.loads((tmp_path / "ev.json").read_text(encoding="utf-8"))
    assert ev["tau"]["tau_t_mm"] == 4.5 and ev["summary"]["b"]["within_tau"] == 1.0
    assert ev["summary"]["a"]["within_tau"] == 0.0 and "trials" not in ev and ev["residuals"]
    assert (tmp_path / "ev_trials.csv").read_text(encoding="utf-8").count("\n") == 16


# ------------------------------------------------------------------ M5 + GT-B on a synthetic session
def test_golden_context_pose_and_gt_agree_on_a_synthetic_session(tmp_path):
    sys.path.insert(0, str(SERVER / "tests"))
    import synth
    session = synth.make_pose_session(tmp_path, session_id="E2S", seed=4, frames_per_pose=3,
                                      offsets=[{"x_mm": 0, "z_mm": 0, "pan_deg": 0, "tilt_deg": 0},
                                               {"x_mm": 10, "z_mm": 0, "pan_deg": 0, "tilt_deg": 0}])
    (tmp_path / "nm.yaml").write_text("schema: cita.noise_model.v1\ndiamond_sigma_px: 0.15\norb_sigma_px: 0.7\n")
    ctx = G.GoldenContext(session, noise_model=str(tmp_path / "nm.yaml"))
    man = json.loads((session / "manifest.json").read_text(encoding="utf-8"))
    moved = [session / f["file"] for f in man["frames"] if (f.get("target") or {}).get("x_mm") == 10][:3]
    assert len(moved) == 3
    pose, gt = ctx.pose(moved), ctx.measure_gt(moved)
    assert pose["ok"] and gt["ok"] and pose["profile"] == "M5"
    # plumbing (frames, signs, units), not accuracy: synthetic images are low resolution (K13: board GT
    # ~1.7 mm at 960 px), so both are only required near the true +10 mm along x
    c_pose, c_gt = np.asarray(pose["estimate"]["c_mm"]), np.asarray(gt["t_mm"])
    for c in (c_pose, c_gt):
        assert np.linalg.norm(c - [10.0, 0.0, 0.0]) < 3.0 and abs(c[0]) > 3 * max(abs(c[1]), abs(c[2]))
    g = G.guidance(c_pose, pose["estimate"]["rotvec_deg"], reserve_mm=(2.0, 2.0))
    assert g["instructions"][0]["action"] == "shift_x" and "sang trái" in g["instructions"][0]["text"]


# ------------------------------------------------------------------ slider-direction check (G3b item 9)
def test_slider_check_virtual_passes_and_returns_to_the_mark(tmp_path):
    assert R.main(["--painting", "P101", "--virtual", "--slider-check", "10", "--gt-odometry",
                   str(_gt_odometry(tmp_path)), "--log-root", str(tmp_path / "logs"), "--run-id", "chk"]) == 0
    (rec,) = [r for r in read_jsonl(tmp_path / "logs" / "E2r" / "chk.jsonl") if r["arm"] == "slider_check"]
    o = rec["output"]
    assert o["ok"] and o["sign_ok"] and o["scale_ok"] and o["residual_ok"]
    assert o["command_mm"][0] == pytest.approx(-10.0 / 1.02, abs=1.5)                # back along -X
    assert np.sum(o["back_to_mark_mm"]) + 10 + np.sum(o["command_mm"]) == pytest.approx(0.0, abs=1e-9)


def test_slider_check_fails_when_the_axis_sign_is_wrong(tmp_path):
    bad = _gt_odometry(tmp_path, a_x=(-1.0, 0.0, 0.0))                              # model says X moves -x
    assert R.main(["--painting", "P101", "--virtual", "--slider-check", "10", "--gt-odometry", str(bad),
                   "--log-root", str(tmp_path / "logs"), "--run-id", "bad"]) == 1
    (rec,) = [r for r in read_jsonl(tmp_path / "logs" / "E2r" / "bad.jsonl") if r["arm"] == "slider_check"]
    assert not rec["output"]["ok"] and not rec["output"]["sign_ok"]


def test_slider_check_ssh_commands(tmp_path):
    cmds = []
    ok = type("Res", (), {"returncode": 0})()
    assert R.main(pi_args(tmp_path, "--dry-run", "--slider-check", "10"), runner=lambda c: cmds.append(c) or ok,
                  ask=lambda text: "") == 1                                         # fake SSH: no images, no pose
    jogs = [remote_argv(c) for c in cmds if c[0] == "ssh" and "jog" in remote_argv(c)]
    assert jogs[0][-2:] == ["jog", "--at-mark"] and jogs[1][-5:] == ["jog", "--x", "10.000", "--z", "0.000"]
    assert jogs[-1][-5:] == ["jog", "--x", "-10.000", "--z", "-0.000"]               # no pose (fake): undo the offset
    labels = [remote_argv(c)[remote_argv(c).index("--label") + 1] for c in cmds if c[0] == "ssh"
              and "manual" in remote_argv(c)]
    assert labels == ["chk_mark", "chk_offset"]


def _gt_odometry(tmp_path, a_x=(1.0, 0.0, 0.0), a_z=(0.0, 0.0, 1.0)) -> Path:
    import yaml
    p = tmp_path / f"gt_{a_x[0]:+g}.yaml"
    p.write_text(yaml.safe_dump({"schema": "cita.gt_odometry.v1", "a_x": list(a_x), "a_z": list(a_z)}),
                 encoding="utf-8")
    return p


# ------------------------------------------------------------------ E2 per PLAN §14: a -> c, first 8 of the 12-entry list
def test_steps_a_c_first_8_of_the_locked_list_and_eval(tmp_path):
    assert R.initial_offsets(2027, 8, ["A", "B"]) == R.initial_offsets(2027, 12, ["A", "B"])[:8]
    assert R.main(["--painting", "P101", "--virtual", "--steps", "a,c", "--n-trials", "8", "--seed", "2027",
                   "--log-root", str(tmp_path / "logs"), "--run-id", "ac"]) == 0
    rows = read_jsonl(tmp_path / "logs" / "E2r" / "ac.jsonl")
    (plan,) = [r for r in rows if r["arm"] == "plan"]
    assert plan["output"]["steps"] == ["a", "c"]
    assert plan["output"]["offsets"] == R.initial_offsets(2027, 12, ["A", "B"])[:8]
    assert {r["arm"] for r in rows if r.get("record_type") == "capture"} <= {"a", "c"}
    trials = [r["output"] for r in rows if r["arm"] == "trial"]
    assert len(trials) == 8 and all(set(t["final"]) == {"a", "c"} and t["rounds_b"] == 0 for t in trials)
    res = eval_replacement.evaluate(rows, {"tau_t_mm": 3.0})
    assert res["steps"] == ["a", "c"] and set(res["summary"]) == {"a", "c"}
    assert [x["contrast"] for x in res["paired_tests"]["within_tau"]] == ["a-c"]
    assert [x["contrast"] for x in res["paired_tests"]["residual_t"]] == ["a-c"]
    assert {x["step"] for x in res["residuals"]} == {"a", "c"} and res["h4"]["p_holm_a_vs_c"] is not None
    with pytest.raises(SystemExit, match="a,b,c or a,c"):
        R.main(["--painting", "P101", "--virtual", "--steps", "a,b", "--log-root", str(tmp_path / "logs")])
