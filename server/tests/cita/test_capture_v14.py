"""Pi-side additions of CODE_PLAN_v1.4: H2 travel ranges, K1, K15. Dry-run / fakes only."""
import json

import pytest

from test_c0_char_pi import clean_motion_env, make_hw, motion, run_session  # also puts embed/ on sys.path

import capture_session  # noqa: E402
from adapters.motion_profile import MotionProfile  # noqa: E402


def make(x_range=None, z_range=None):
    hw, log, _ = make_hw()
    rig = capture_session.Rig(hw, MotionProfile(), steps_per_mm=10.0, max_travel_mm=50.0,
                              max_servo_offset_deg=15.0, dry_run=True, x_range_mm=x_range, z_range_mm=z_range)
    log.clear()
    return rig, log


def test_default_range_is_symmetric_max_travel():
    rig, _ = make()
    assert rig.x_range_mm == (-50.0, 50.0) and rig.z_range_mm == (-50.0, 50.0)


def test_asymmetric_ranges_relative_to_the_start_mark():
    rig, log = make(x_range=(-6.0, 13.0), z_range=(-2.0, 2.0))
    rig.goto(x_mm=13.0, z_mm=-2.0)
    rig.goto(x_mm=-6.0, z_mm=2.0)
    rig.goto()
    log.clear()
    for bad in ({"x_mm": -6.5}, {"x_mm": 13.1}, {"z_mm": 2.5}, {"z_mm": -3.0}, {"x_mm": 20.0, "z_mm": 0.0}):
        with pytest.raises(ValueError, match="outside the safety range"):
            rig.goto(**bad)
    assert log == []                                # refused before any motion


@pytest.mark.parametrize("bad", [(1.0, 5.0), (-5.0, -1.0), (3.0, -3.0)])
def test_range_must_contain_the_start_mark(bad):
    with pytest.raises(ValueError):
        make(x_range=bad)


# ---------------------------------------------------------------------------
# K1 - negative step counts are refused (decision at G1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("call", ["move_slider_x", "move_slider_z", "move_slider_x_with_delay",
                                  "move_slider_z_with_delay"])
def test_negative_steps_raise_before_any_output(call):
    hw, log, _ = make_hw()
    hw.move_slider_x(5, 1)
    hw.move_slider_z(5, 1)
    log.clear()
    args = (-3, 1, 0.001) if call.endswith("_with_delay") else (-3, 1)
    with pytest.raises(ValueError):
        getattr(hw, call)(*args)
    assert log == []
    assert (hw.current_x_steps, hw.current_z_steps) == (5, 5)
    getattr(hw, call)(*((0,) + args[1:]))              # zero steps: still a no-op
    assert log == [] and (hw.current_x_steps, hw.current_z_steps) == (5, 5)


# ---------------------------------------------------------------------------
# K1 - capture_session --servo-disabled and --x/z-range-mm
# ---------------------------------------------------------------------------

def run_rc(monkeypatch, tmp_path, argv):
    """capture_session.main in dry-run; returns (exit code, recorded hardware log, session dir)."""
    clean_motion_env(monkeypatch)
    log = []
    from test_c0_char_pi import RecordingGPIO, RecordingKit
    monkeypatch.setattr(capture_session, "FakeKit", lambda: RecordingKit(log))
    monkeypatch.setattr(capture_session, "FakeGPIO", lambda: RecordingGPIO(log))
    rc = capture_session.main(["--out", str(tmp_path), "--exp", "K1", "--session-id", "s", "--dry-run", *argv])
    return rc, log, tmp_path / "K1" / "s"


SERVO_OFF_COMMANDS = {
    "burst": ["burst", "--n", "2"],
    "settle": ["settle", "--axis", "x", "--delta", "2", "--n-frames", "1", "--trials", "2", "--rest-s", "0"],
    "repeat": ["repeat", "--axis", "z", "--levels", "1", "--reps", "1", "--both-sides"],
    "grid": ["grid", "--x", "-10,0,10", "--z", "0", "--frames", "1", "--golden-frames", "1"],
    "grid_with_stereo": ["grid", "--x", "-1,1", "--z", "-1,1", "--frames", "1", "--golden-frames", "1",
                         "--with-stereo"],
    "stereo": ["stereo", "--baseline-mm", "5"],
}


@pytest.mark.parametrize("name", sorted(SERVO_OFF_COMMANDS))
def test_servo_disabled_sends_no_servo_command(name, monkeypatch, tmp_path):
    log, m = run_session(monkeypatch, tmp_path, ["--servo-disabled", *SERVO_OFF_COMMANDS[name]])
    assert [ev for ev in motion(log) if ev[0] == "servo"] == []
    assert m["servo_enabled"] is False
    assert all(f["odometry"]["yaw_deg"] == 110.0 and f["odometry"]["pitch_deg"] == 35.0 for f in m["frames"])


def test_servo_disabled_grid_defaults(monkeypatch, tmp_path):
    log, m = run_session(monkeypatch, tmp_path, ["--servo-disabled", *SERVO_OFF_COMMANDS["grid"]])
    assert m["grid"]["pan_deg"] == [0.0] and m["grid"]["tilt_deg"] == [0.0]
    assert len(m["frames"]) == 1 + 3                        # golden + 3 X positions (no pan loop)
    assert sum(ev[1] * ev[2] for ev in motion(log) if ev[0] == "x") == 0   # back on the start mark
    assert m["plan"]["envelope"]["pan_deg"] == [0.0, 0.0]
    # --no-return-home still possible.
    log, m = run_session(monkeypatch, tmp_path / "b", ["--servo-disabled", *SERVO_OFF_COMMANDS["grid"],
                                                       "--no-return-home"])
    final_steps = sum(ev[1] * ev[2] for ev in motion(log) if ev[0] == "x")
    assert final_steps == m["frames"][-1]["odometry"]["x_steps"] == round(m["frames"][-1]["target"]["x_mm"] * 800)
    assert m["frames"][-1]["target"]["x_mm"] != 0          # seed 2027 order ends away from the mark


@pytest.mark.parametrize("argv", [
    ["grid", "--x", "0", "--z", "0", "--pan", "2"],
    ["grid", "--x", "0", "--z", "0", "--pan", "-2,0,2"],
    ["grid", "--x", "0", "--z", "0", "--tilt", "0,1"],
    ["settle", "--axis", "pan", "--delta", "1"],
    ["repeat", "--axis", "tilt", "--levels", "1"],
])
def test_servo_disabled_refuses_servo_requests(argv, monkeypatch, tmp_path, capsys):
    rc, log, session = run_rc(monkeypatch, tmp_path, ["--servo-disabled", *argv])
    assert rc == 6 and not session.exists() and log == []
    assert "--servo-disabled" in capsys.readouterr().err


def test_servo_disabled_accepts_explicit_zero_angles(monkeypatch, tmp_path):
    rc, log, session = run_rc(monkeypatch, tmp_path, ["--servo-disabled", "grid", "--x", "0", "--z", "0",
                                                      "--pan", "0", "--tilt", "0", "--frames", "1",
                                                      "--golden-frames", "1"])
    assert rc == 0 and [ev for ev in motion(log) if ev[0] == "servo"] == []


@pytest.mark.parametrize("argv", [
    ["--x-range-mm", "-60,130", "grid", "--x", "-70", "--z", "0", "--pan", "0"],
    ["--x-range-mm", "-60,90", "stereo", "--baseline-mm", "100"],
    ["--z-range-mm", "-5,5", "grid", "--x", "0", "--z", "-10,0", "--pan", "0"],
    # Backlash overshoot (800 steps = 1 mm) below a -1 mm target leaves the range.
    ["--unidirectional", "--backlash-steps", "800", "--x-range-mm", "-1.5,10", "grid", "--x", "-1,0", "--z", "0",
     "--pan", "0"],
    ["--x-range-mm", "5,130", "burst", "--n", "1"],           # range must contain the start mark
    ["--x-range-mm", "-60", "burst", "--n", "1"],             # MIN,MAX expected
])
def test_travel_range_violations_exit_before_anything_moves(argv, monkeypatch, tmp_path, capsys):
    rc, log, session = run_rc(monkeypatch, tmp_path, argv)
    assert rc == 6 and not session.exists() and log == []
    assert "[ERROR]" in capsys.readouterr().err


def test_travel_range_inside_is_accepted_and_recorded(monkeypatch, tmp_path):
    log, m = run_session(monkeypatch, tmp_path, ["--servo-disabled", "--x-range-mm", "-60,130", "--z-range-mm",
                                                 "-20,20", "grid", "--x", "-40,0,40", "--z", "-20,20",
                                                 "--frames", "1", "--golden-frames", "1", "--with-stereo"])
    assert m["travel_range_mm"] == {"x_mm": [-60.0, 130.0], "z_mm": [-20.0, 20.0]}
    assert m["plan"]["envelope"]["x_mm"] == [-40.0, 100.0]


def test_default_manifest_only_gains_fields(monkeypatch, tmp_path):
    log, m = run_session(monkeypatch, tmp_path, ["burst", "--n", "1"])
    assert m["servo_enabled"] is True
    assert m["travel_range_mm"] == {"x_mm": [-120.0, 120.0], "z_mm": [-120.0, 120.0]}


# ---------------------------------------------------------------------------
# K15 - manual
# ---------------------------------------------------------------------------

def test_manual_waits_for_enter_moves_nothing_and_records_fields(monkeypatch, tmp_path):
    prompts = []
    monkeypatch.setattr("builtins.input", lambda prompt="": prompts.append(prompt) or "")
    log, m = run_session(monkeypatch, tmp_path, ["--servo-disabled", "--operator", "R", "manual", "--label",
                                                 "E2_t01_a", "--frames", "3", "--prompt", "dat lai de theo vach"])
    assert len(prompts) == 1
    assert motion(log) == []                        # no slider pulse, no servo command
    assert [f["role"] for f in m["frames"]] == ["manual"] * 3
    f = m["frames"][0]
    assert (f["label"], f["note"], f["target"], f["rep"]) == ("E2_t01_a", "dat lai de theo vach", None, 0)
    assert m["operator"] == "R" and m["servo_enabled"] is False
    assert m["manual"]["label"] == "E2_t01_a" and m["manual"]["confirmed_by"] == "enter" and m["manual"]["t_confirmed"]
    assert m["plan"]["n_frames"] == 3 and m["plan"]["slider_steps_total"] == 0
    from app.experiments.session import load_session
    s = load_session(tmp_path / "C0" / "s", verify=True)
    assert len(s.evaluation_frames()) == 3 and s.golden_frames() == []


def test_manual_yes_skips_the_wait_and_eof_cancels(monkeypatch, tmp_path):
    monkeypatch.setattr("builtins.input", lambda prompt="": pytest.fail("must not wait with --yes"))
    log, m = run_session(monkeypatch, tmp_path, ["manual", "--label", "x", "--frames", "1", "--yes"])
    assert m["manual"]["confirmed_by"] == "--yes"
    assert motion(log) == [["servo", 0, 110], ["servo", 1, 35]]     # servo enabled: start-up homing only

    def eof(prompt=""):
        raise EOFError
    monkeypatch.setattr("builtins.input", eof)
    rc, log, session = run_rc(monkeypatch, tmp_path / "c", ["--servo-disabled", "manual", "--label", "x"])
    assert rc == 3 and not session.exists() and log == []


# ---------------------------------------------------------------------------
# K15 - jog
# ---------------------------------------------------------------------------

def jog_records(out):
    return [json.loads(line) for line in (out / "jog_log.jsonl").read_text(encoding="utf-8").splitlines()]


def test_jog_pulses_direction_and_log(monkeypatch, tmp_path, capsys):
    rc, log, session = run_rc(monkeypatch, tmp_path, ["--servo-disabled", "--operator", "R", "jog", "--x", "5",
                                                      "--z", "-1.25"])
    assert rc == 0 and not session.exists()        # no capture, no session directory
    assert motion(log) == [["x", 1, 4000], ["z", -1, 1000]]
    rc, log, _ = run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--x", "-2.5"])
    assert rc == 0 and motion(log) == [["x", -1, 2000]]    # abs + direction, never a negative count
    recs = jog_records(tmp_path)
    assert [r["position_after_steps"] for r in recs] == [{"x": 4000, "z": -1000}, {"x": 2000, "z": -1000}]
    assert recs[1]["position_before_steps"] == {"x": 4000, "z": -1000}
    assert recs[0]["schema"] == "cita.jog.v1" and recs[0]["event"] == "jog" and recs[0]["dry_run"] is True
    assert recs[0]["complete"] is True and recs[0]["operator"] == "R" and recs[0]["steps"] == {"x": 4000, "z": -1000}
    assert "X +2.50 mm, Z -1.25 mm" in capsys.readouterr().out


def test_jog_respects_ranges_relative_to_the_mark(monkeypatch, tmp_path):
    base = ["--servo-disabled", "--x-range-mm", "-60,130", "--z-range-mm", "-20,20", "jog"]
    assert run_rc(monkeypatch, tmp_path, base + ["--x", "100"])[0] == 0
    rc, log, _ = run_rc(monkeypatch, tmp_path, base + ["--x", "40"])          # would end at +140 mm
    assert rc == 6 and log == []
    assert run_rc(monkeypatch, tmp_path, base + ["--x", "30"])[0] == 0        # +130 mm: on the limit
    rc, log, _ = run_rc(monkeypatch, tmp_path, base + ["--z", "-25"])
    assert rc == 6 and log == []
    assert len(jog_records(tmp_path)) == 2                                   # refused jogs are not logged
    # Default range (+-max_travel_mm) applies to jog too; backlash overshoot counts.
    assert run_rc(monkeypatch, tmp_path / "d", ["--servo-disabled", "jog", "--x", "121"])[0] == 6
    assert run_rc(monkeypatch, tmp_path / "e", ["--servo-disabled", "--unidirectional", "--backlash-steps", "800",
                                                "--x-range-mm", "-1.5,10", "jog", "--x", "-1"])[0] == 6


def test_jog_at_mark_separate_modes_and_corrupt_log(monkeypatch, tmp_path):
    assert run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--x", "3"])[0] == 0
    rc, log, _ = run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--at-mark"])
    assert rc == 0 and log == []                                             # nothing built, nothing moved
    assert jog_records(tmp_path)[-1]["event"] == "at_mark"
    assert jog_records(tmp_path)[-1]["position_after_steps"] == {"x": 0, "z": 0}
    # A record of the real rig does not change the dry-run position (and vice versa).
    with open(tmp_path / "jog_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"dry_run": False, "position_after_steps": {"x": 50000, "z": 0}}) + "\n")
    assert run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--x", "1"])[0] == 0
    assert jog_records(tmp_path)[-1]["position_after_steps"] == {"x": 800, "z": 0}
    assert capture_session.jog_position(tmp_path / "jog_log.jsonl", dry_run=False) == (50000, 0)
    assert run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--at-mark", "--x", "1"])[0] == 6
    # A damaged log stops jog until the carriage is put back on the mark.
    (tmp_path / "jog_log.jsonl").write_text("not json\n", encoding="utf-8")
    rc, log, _ = run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--x", "1"])
    assert rc == 6 and log == []
    assert run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--at-mark"])[0] == 0


def test_jog_on_the_real_rig_needs_the_hardware_flag(tmp_path, monkeypatch):
    monkeypatch.setattr(capture_session, "HardwareController",
                        lambda *a, **k: pytest.fail("hardware must not be constructed"))
    assert capture_session.main(["--out", str(tmp_path), "--exp", "K15", "jog", "--x", "1"]) == 2
    assert not (tmp_path / "jog_log.jsonl").exists()


def test_every_jog_error_prints_the_current_position_first(monkeypatch, tmp_path, capsys):
    """G2b: the position vs the mark (X, Z) comes before every jog error message."""
    base = ["--servo-disabled", "--x-range-mm", "-60,130", "--z-range-mm", "-20,20", "jog"]
    assert run_rc(monkeypatch, tmp_path, base + ["--x", "100", "--z", "-2"])[0] == 0
    capsys.readouterr()
    for argv, rc_expected in ((base + ["--x", "40"], 6),                                   # travel range
                              (["--servo-disabled", "jog", "--at-mark", "--x", "1"], 6),    # at-mark + move
                              (["--servo-disabled", "--x-range-mm", "5,10", "jog", "--x", "1"], 6)):  # bad range
        assert run_rc(monkeypatch, tmp_path, argv)[0] == rc_expected
        err = capsys.readouterr().err
        pos = err.index("[JOG] Vi tri hien tai so voi vach: X +100.00 mm, Z -2.00 mm")
        assert pos < err.index("[ERROR]")
    assert capture_session.main(["--out", str(tmp_path), "--exp", "K15", "jog", "--x", "1"]) == 2     # real rig
    err = capsys.readouterr().err
    assert err.index("[JOG] Vi tri hien tai") < err.index("Refusing to move real hardware")
    (tmp_path / "jog_log.jsonl").write_text("not json\n", encoding="utf-8")                       # damaged log
    assert run_rc(monkeypatch, tmp_path, ["--servo-disabled", "jog", "--x", "1"])[0] == 6
    assert "KHONG DOC DUOC" in capsys.readouterr().err
