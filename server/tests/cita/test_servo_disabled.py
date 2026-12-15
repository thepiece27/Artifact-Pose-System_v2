"""servo_enabled=False (D1: pan-tilt locked, servo wires removed), CODE_PLAN_v1.4 H1-H3 / K1.

Fakes only (recording drivers of the C0 characterization tests); no real hardware.
The default (servo enabled) is pinned by test_c0_char_pi.py.
"""
import sys
import types

import pytest

from test_c0_char_pi import PAN, TILT, X_DIR, X_PUL, RecordingGPIO, RecordingKit, motion  # noqa: F401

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
