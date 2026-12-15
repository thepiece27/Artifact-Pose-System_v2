"""servo_enabled=False (D1: pan-tilt locked, servo wires removed), CODE_PLAN_v1.4 H1-H3 / K1.

Fakes only (recording drivers of the C0 characterization tests); no real hardware.
The default (servo enabled) is pinned by test_c0_char_pi.py.
"""
import sys
import types

import pytest

from test_c0_char_pi import RecordingGPIO, RecordingKit, drain, motion, pi_app  # noqa: F401  (pi_app = fixture)

from adapters.hardware_controller import HardwareController  # noqa: E402  (path set by test_c0_char_pi)


def make_hw(**kwargs):
    log, sleeps = [], []
    hw = HardwareController(kit=RecordingKit(log), gpio=RecordingGPIO(log), sleep=sleeps.append,
                            servo_enabled=False, **kwargs)
    return hw, log, sleeps


# ---------------------------------------------------------------------------
# H1 - HardwareController
# ---------------------------------------------------------------------------

def test_no_servo_command_at_startup_and_gpio_still_configured():
    hw, log, _ = make_hw()
    assert not [ev for ev in log if ev[0] == "servo"]
    assert log[0] == ("setmode", "BCM")
    assert sorted(ev[1] for ev in log if ev[0] == "setup") == sorted(hw.slider_pins)
    assert hw.servo_enabled is False
    assert (hw.current_yaw, hw.current_pitch) == (float(hw.HOME_YAW), float(hw.HOME_PITCH))
    assert hw.servo_command_log == []


def test_servo_board_is_not_needed(monkeypatch):
    # R5-A4: with the servo disabled the PCA9685 may be removed from the I2C bus.
    log = []

    def servokit(**kwargs):
        raise OSError("no PCA9685 on the I2C bus")
    gpio = RecordingGPIO(log)
    monkeypatch.setitem(sys.modules, "adafruit_servokit", types.SimpleNamespace(ServoKit=servokit))
    monkeypatch.setitem(sys.modules, "RPi", types.SimpleNamespace(GPIO=gpio))
    monkeypatch.setitem(sys.modules, "RPi.GPIO", gpio)
    hw = HardwareController(sleep=lambda s: None, servo_enabled=False)
    hw.move_slider_x(2, 1)
    assert motion(log) == [["x", 1, 2]]


def test_servo_methods_are_noops_with_a_log_line(capsys):
    hw, log, sleeps = make_hw()
    capsys.readouterr()
    hw.set_pan_tilt(100.0, 40.0)
    assert hw.approach_pan_tilt(112.0, 30.0) == []
    hw.release_servos()
    hw.go_home()
    assert not [ev for ev in log if ev[0] == "servo"]
    assert sleeps == []
    assert (hw.current_yaw, hw.current_pitch) == (110.0, 35.0) and hw.servo_command_log == []
    out = capsys.readouterr().out
    assert out.count("[SERVO] disabled") == 4


def test_rig_goto_sends_no_servo_command():
    import capture_session
    from adapters.motion_profile import MotionProfile
    hw, log, _ = make_hw()
    prof = MotionProfile(servo_release_after_move=True)
    rig = capture_session.Rig(hw, prof, steps_per_mm=10.0, max_travel_mm=50.0, max_servo_offset_deg=15.0,
                              dry_run=True)
    log.clear()
    info = rig.goto(x_mm=2.0, z_mm=-1.0)
    rig.settle(0.0)
    rig.goto()
    assert info == {"servo_waypoints": []}
    assert motion(log) == [["x", 1, 20], ["z", -1, 10], ["x", -1, 20], ["z", 1, 10]]
    assert rig.odometry() == {"x_steps": 0, "z_steps": 0, "yaw_deg": 110.0, "pitch_deg": 35.0}


def test_sliders_and_reset_unchanged_without_servo():
    hw, log, sleeps = make_hw()
    log.clear()
    hw.move_slider_x(3, 1)
    hw.move_slider_z(2, -1)
    hw.reset_position()
    assert motion(log) == [["x", 1, 3], ["z", -1, 2], ["x", -1, 3], ["z", 1, 2]]
    assert sleeps == [0.0005] * 20
    assert (hw.current_x_steps, hw.current_z_steps) == (0, 0)


# ---------------------------------------------------------------------------
# H3 - runtime/main_app
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value,expected", [(None, True), ("1", True), ("true", True), ("0", False), ("no", False)])
def test_app_config_servo_enabled_from_env(pi_app, monkeypatch, value, expected):
    from runtime import main_app
    if value is None:
        monkeypatch.delenv("SERVO_ENABLED", raising=False)
    else:
        monkeypatch.setenv("SERVO_ENABLED", value)
    assert main_app.AppConfig().servo_enabled is expected


@pytest.fixture
def off_app(pi_app):
    """A second MainApp built with servo_enabled=False (same fakes / recorder as pi_app)."""
    import dataclasses
    from runtime import main_app
    app, rec = pi_app
    drain(rec)
    off = main_app.MainApp(dataclasses.replace(app.config, servo_enabled=False))
    yield off, rec
    stop = getattr(off, "_command_worker_stop", None)
    if stop is not None:
        stop.set()


def test_main_app_without_servo_sends_no_servo_command(off_app):
    off, rec = off_app
    assert off.hardware.servo_enabled is False
    assert drain(rec)["servo"] == []                        # no homing at start-up
    for cmd in ({"action": "pan_tilt", "direction": "left", "angle": 5},
                {"action": "capture", "artifact_id": "art"},
                {"action": "move", "yaw_delta": 1.0, "pitch_delta": -0.5, "alignment_phase": "rotation"},
                {"action": "move", "x_steps": 800, "yaw_delta": 1.0}):
        assert off.execute_command(cmd)["status"] == "ok"
        assert drain(rec)["servo"] == [], cmd
    assert off.execute_command({"action": "reset"})["status"] == "ok"
    d = drain(rec)
    assert d["servo"] == [] and d["x"] == [["x", -1, 800]]   # reset = slider back only
    assert (off.hardware.current_yaw, off.hardware.current_pitch) == (110.0, 35.0)


# ---------------------------------------------------------------------------
# K1 - main_app ACK and capture without servo
# ---------------------------------------------------------------------------

def test_k1_move_ack_reports_no_rotation(off_app, capsys):
    off, rec = off_app
    capsys.readouterr()
    ack = off.execute_command({"action": "move", "x_steps": 800, "yaw_delta": 1.5, "pitch_delta": -0.5})
    assert ack["status"] == "ok" and ack["servo_enabled"] is False
    c = ack["commanded"]
    assert (c["yaw_delta_applied"], c["pitch_delta_applied"]) == (0.0, 0.0)
    assert (c["yaw_deg"], c["pitch_deg"], c["x_steps"]) == (110.0, 35.0, 800)
    d = drain(rec)
    assert d["servo"] == [] and d["x"] == [["x", 1, 680], ["x", 1, 120]]
    assert "CANH BAO servo disabled" in capsys.readouterr().out
    # Absolute angles and movement_steps rotations are ignored as well.
    for cmd in ({"action": "move", "yaw_deg": 120, "pitch_deg": 30, "alignment_phase": "rotation"},
                {"action": "move", "movement_steps": [{"axis": "pan", "delta": 4}, {"axis": "tilt", "delta": -2}]}):
        c = off.execute_command(cmd)["commanded"]
        assert (c["yaw_delta_applied"], c["pitch_delta_applied"]) == (0.0, 0.0)
        assert drain(rec)["servo"] == []
    # No warning when no rotation is asked.
    capsys.readouterr()
    off.execute_command({"action": "move", "z_steps": 100, "alignment_phase": "translation"})
    assert "CANH BAO" not in capsys.readouterr().out


def test_k1_every_ack_carries_servo_enabled_false(off_app):
    off, rec = off_app
    for cmd in ({"action": "noop"}, {"action": "pan_tilt", "direction": "left", "angle": 5}, {"action": "reset"},
                {"action": "slider_x", "direction": "forward", "step": 10}, {"action": "estop"},
                {"action": "unknown_action"}):
        assert off.execute_command(cmd)["servo_enabled"] is False, cmd


def test_k1_capture_without_servo_does_not_home_or_wait(off_app):
    off, rec = off_app
    off.execute_command({"action": "capture", "artifact_id": "art"})
    d = drain(rec)
    assert d["servo"] == [] and d["app_sleeps"] == [] and len(d["uploads"]) == 1
    off.execute_command({"action": "capture_stereo_pair", "artifact_id": "art"})
    d = drain(rec)
    assert d["servo"] == [] and d["app_sleeps"] == [0.5]        # only the wait after the slider move
    assert [c["basename"] for c in d["camera"]] == ["stereo_left_art", "stereo_right_art"]


def test_k1_default_ack_has_no_new_field(pi_app):
    app, rec = pi_app
    for cmd in ({"action": "noop"}, {"action": "move", "x_steps": 10, "yaw_delta": 1.0}):
        assert "servo_enabled" not in app.execute_command(cmd)
