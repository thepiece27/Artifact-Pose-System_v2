"""C0 characterization tests, Pi side: hot spots H1-H3 of CODE_PLAN_v1.4 §3.

Written at stage C0 on the UNMODIFIED code (branch ``cita/v1.4-dev`` created
from ``cita/research-v2`` 56456c9 = code of ``cita-exp-v1.2`` + docs). They pin
every command that reaches the servo board (PCA9685) and the slider GPIO, so
that the refactors H1-H3 and the features K1/K15 can show that the DEFAULT
behaviour (servo enabled, no new flag) did not change.

* H1 ``HardwareController``: start-up, go_home, slider pulse trains, reset, e-stop.
* H2 ``capture_session``: ``Rig.goto`` and every sub-command in ``--dry-run``.
* H3 ``runtime/main_app.MainApp``: start-up and every command that moves hardware.

Rules (CODE_PLAN_v1.4 §3, PROMPT_SUA_CODE_v1.4 §3): this file and the snapshot
``snapshots/c0_pi.json`` are NOT edited after gate G0. Fakes only (recording
subclasses of ``capture_session.FakeKit`` / ``FakeGPIO``); no real hardware.

The snapshot was recorded once, on the unmodified code, with::

    CITA_C0_CAPTURE=1 pytest tests/cita/test_c0_char_pi.py

Never re-record it to make a refactor pass. Comparison rule: every value
recorded at C0 must still be there with the same value and type; a dict may
gain NEW keys (a feature flag may add fields), lists must match exactly.
"""
import json
import os
import sys
import types
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "embed" / "device_agent"), str(ROOT / "embed" / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import capture_session  # noqa: E402
from adapters.hardware_controller import HardwareController, SliderConfig  # noqa: E402
from adapters.motion_profile import MotionProfile  # noqa: E402

SNAPSHOT = Path(__file__).resolve().parent / "snapshots" / "c0_pi.json"
CAPTURE = os.environ.get("CITA_C0_CAPTURE") == "1"

X_PUL, X_DIR, Z_PUL, Z_DIR = 17, 27, 22, 23     # BCM pins of the rig (PBL5 wiring)
PAN, TILT = 0, 1                                # PCA9685 channels
HIGH, LOW = capture_session.FakeGPIO.HIGH, capture_session.FakeGPIO.LOW
AXIS_OF_PIN = {X_DIR: "x", X_PUL: "x", Z_DIR: "z", Z_PUL: "z"}


# ---------------------------------------------------------------------------
# Recording fakes (subclasses of the existing dry-run drivers)
# ---------------------------------------------------------------------------

class _RecordingServo:
    def __init__(self, channel, log):
        self.channel, self.log, self._angle = channel, log, None

    @property
    def angle(self):
        return self._angle

    @angle.setter
    def angle(self, value):
        self._angle = value
        self.log.append(("servo", self.channel, value))


class RecordingKit(capture_session.FakeKit):
    """Every servo write lands in ``log`` as ("servo", channel, angle)."""

    def __init__(self, log):
        super().__init__()
        self.servo = [_RecordingServo(ch, log) for ch in range(16)]


class RecordingGPIO(capture_session.FakeGPIO):
    """GPIO calls land in the same ``log``: setmode, setup (one entry per pin), out, cleanup."""

    def __init__(self, log):
        super().__init__()
        self.log = log

    def setmode(self, mode):
        self.log.append(("setmode", mode))

    def setup(self, pins, mode):
        for pin in (pins if isinstance(pins, (list, tuple)) else [pins]):
            self.log.append(("setup", pin, mode))

    def output(self, pin, value):
        super().output(pin, value)
        self.log.append(("out", pin, value))

    def cleanup(self):
        self.log.append(("cleanup",))


def motion(log, channel=None):
    """Raw log -> [["servo", ch, angle] | [axis, direction, pulses]].

    One slider entry per direction write followed by its pulses. ``channel``
    (servo | x | z) keeps one channel only (needed when X, Z and the servo run
    in parallel threads)."""
    out = []
    for ev in log:
        if ev[0] == "servo":
            if channel in (None, "servo"):
                out.append(list(ev))
        elif ev[0] == "out" and ev[1] in AXIS_OF_PIN and channel in (None, AXIS_OF_PIN[ev[1]]):
            axis = AXIS_OF_PIN[ev[1]]
            if ev[1] in (X_DIR, Z_DIR):
                out.append([axis, 1 if ev[2] == HIGH else -1, 0])
            elif ev[2] == HIGH:
                assert out and out[-1][0] == axis, f"{axis} pulse without a direction write"
                out[-1][2] += 1
    return out


def sleep_counts(sleeps):
    return [[d, n] for d, n in sorted(Counter(sleeps).items())]


def make_hw(**kwargs):
    log, sleeps = [], []
    hw = HardwareController(kit=RecordingKit(log), gpio=RecordingGPIO(log), sleep=sleeps.append, **kwargs)
    return hw, log, sleeps


def clean_motion_env(monkeypatch):
    """Motion-profile env vars (MotionProfile.resolve) must not leak into the pinned defaults."""
    for name in list(os.environ):
        if name.startswith("CITA_MOTION_"):
            monkeypatch.delenv(name)


# ---------------------------------------------------------------------------
# Snapshot helpers
# ---------------------------------------------------------------------------

def assert_matches(expected, actual, path):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: {actual!r} is not a dict"
        for key, value in expected.items():
            assert key in actual, f"{path}.{key} missing"
            assert_matches(value, actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list) and len(actual) == len(expected), f"{path}: {actual!r} != {expected!r}"
        for i, (e, a) in enumerate(zip(expected, actual)):
            assert_matches(e, a, f"{path}[{i}]")
    else:
        assert type(actual) is type(expected) and actual == expected, f"{path}: {actual!r} != {expected!r}"


def check_snapshot(key, actual):
    actual = json.loads(json.dumps(actual))
    if CAPTURE:
        data = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.exists() else {}
        data[key] = actual
        SNAPSHOT.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        return
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert key in expected, f"{key} not recorded in {SNAPSHOT.name}"
    assert_matches(expected[key], actual, key)


# ===========================================================================
# H1 - HardwareController
# ===========================================================================

def test_h1_startup_configures_gpio_then_homes_servo():
    hw, log, sleeps = make_hw()
    assert log[0] == ("setmode", "BCM")
    assert sorted(log[1:5]) == sorted(("setup", p, "OUT") for p in (X_PUL, X_DIR, Z_PUL, Z_DIR))
    assert log[5:] == [("servo", PAN, 110), ("servo", TILT, 35)]
    assert all(type(ev[2]) is int for ev in log[5:])
    assert (hw.HOME_YAW, hw.HOME_PITCH) == (110, 35)
    assert (hw.current_yaw, hw.current_pitch, hw.current_x_steps, hw.current_z_steps) == (110.0, 35.0, 0, 0)
    assert hw.servo_command_log == [(110.0, 35.0)]
    assert sleeps == []


def _install_fake_drivers(monkeypatch, log, servokit):
    gpio = RecordingGPIO(log)
    monkeypatch.setitem(sys.modules, "adafruit_servokit", types.SimpleNamespace(ServoKit=servokit))
    monkeypatch.setitem(sys.modules, "RPi", types.SimpleNamespace(GPIO=gpio))
    monkeypatch.setitem(sys.modules, "RPi.GPIO", gpio)


def test_h1_startup_without_injection_builds_servokit_and_uses_rpi_gpio(monkeypatch):
    log = []

    def servokit(**kwargs):
        log.append(("ServoKit", kwargs))
        return RecordingKit(log)
    _install_fake_drivers(monkeypatch, log, servokit)
    hw = HardwareController(sleep=lambda s: None)
    assert log[0] == ("ServoKit", {"channels": 16})
    assert log[1] == ("setmode", "BCM")
    assert sorted(log[2:6]) == sorted(("setup", p, "OUT") for p in (X_PUL, X_DIR, Z_PUL, Z_DIR))
    assert log[6:] == [("servo", PAN, 110), ("servo", TILT, 35)]
    assert hw.current_yaw == 110.0


def test_h1_missing_servo_board_stops_startup(monkeypatch):
    # R5-A4: with the default settings the controller needs the PCA9685 board.
    log = []

    def servokit(**kwargs):
        raise OSError("no PCA9685 on the I2C bus")
    _install_fake_drivers(monkeypatch, log, servokit)
    with pytest.raises(OSError):
        HardwareController(sleep=lambda s: None)
    assert not [ev for ev in log if ev[0] in ("servo", "out")]


def test_h1_go_home_and_set_pan_tilt():
    hw, log, _ = make_hw()
    log.clear()
    hw.set_pan_tilt(100.6, 40.2)
    hw.go_home()
    assert log == [("servo", PAN, 101), ("servo", TILT, 40), ("servo", PAN, 110), ("servo", TILT, 35)]
    assert hw.servo_command_log[-2:] == [(101.0, 40.0), (110.0, 35.0)]
    assert (hw.current_yaw, hw.current_pitch) == (110.0, 35.0)


def test_h1_release_and_legacy_approach():
    hw, log, sleeps = make_hw()
    log.clear()
    assert hw.approach_pan_tilt(112.4, 33.6) == [(112.4, 33.6)]
    hw.release_servos()
    assert log == [("servo", PAN, 112), ("servo", TILT, 34), ("servo", PAN, None)]
    assert sleeps == []


def test_h1_slider_pulse_trains():
    hw, log, sleeps = make_hw()
    log.clear()
    hw.move_slider_x(3, 1)
    assert log == [("out", X_DIR, HIGH)] + [("out", X_PUL, HIGH), ("out", X_PUL, LOW)] * 3
    assert sleeps == [0.0005] * 6
    log.clear()
    sleeps.clear()
    hw.move_slider_z(2, -1)
    assert log == [("out", Z_DIR, LOW)] + [("out", Z_PUL, HIGH), ("out", Z_PUL, LOW)] * 2
    assert (hw.current_x_steps, hw.current_z_steps) == (3, -2)
    log.clear()
    sleeps.clear()
    hw.move_slider_x_with_delay(2, -1, 0.001)
    hw.move_slider_z_with_delay(1, 1, 0.0)          # <= 0: falls back to slider_config.pulse_delay
    assert motion(log) == [["x", -1, 2], ["z", 1, 1]]
    assert sleeps == [0.001] * 4 + [0.0005] * 2
    assert (hw.current_x_steps, hw.current_z_steps) == (1, -1)
    log.clear()
    hw.move_slider_x(0, 1)
    hw.move_slider_z(0, -1)
    assert log == [] and (hw.current_x_steps, hw.current_z_steps) == (1, -1)


def test_h1_pulse_delay_comes_from_slider_config():
    hw, log, sleeps = make_hw(slider_config=SliderConfig(pulse_delay=0.0003))
    hw.move_slider_x(1, 1)
    assert sleeps == [0.0003, 0.0003]


def test_h1_reset_position_homes_servo_then_returns_sliders():
    hw, log, _ = make_hw()
    hw.move_slider_x(3, 1)
    hw.move_slider_z(2, -1)
    hw.set_pan_tilt(100, 40)
    hw.emergency_stop()
    log.clear()
    hw.reset_position()                             # clears the e-stop first
    assert motion(log) == [["servo", PAN, 110], ["servo", TILT, 35], ["x", -1, 3], ["z", 1, 2]]
    assert (hw.current_x_steps, hw.current_z_steps, hw.current_yaw, hw.current_pitch) == (0, 0, 110.0, 35.0)


def test_h1_emergency_stop_and_cleanup():
    hw, log, _ = make_hw()
    log.clear()
    hw.emergency_stop()
    assert log == [("out", X_PUL, LOW), ("out", Z_PUL, LOW)]
    log.clear()
    with pytest.raises(RuntimeError):
        hw.move_slider_x(2, 1)
    with pytest.raises(RuntimeError):
        hw.move_slider_z(2, -1)
    assert not [ev for ev in log if ev[0] == "out" and ev[1] in (X_PUL, Z_PUL) and ev[2] == HIGH]
    assert (hw.current_x_steps, hw.current_z_steps) == (0, 0)
    hw.clear_emergency_stop()
    log.clear()
    hw.move_slider_x(1, 1)
    assert motion(log) == [["x", 1, 1]]
    log.clear()
    hw.cleanup()
    assert log == [("out", X_PUL, LOW), ("out", Z_PUL, LOW), ("cleanup",)]


# ===========================================================================
# H2 - capture_session.Rig and the dry-run sub-commands
# ===========================================================================

def make_rig(profile=None, *, steps_per_mm=10.0, max_travel_mm=50.0, max_servo_offset_deg=15.0):
    hw, log, _ = make_hw()
    rig = capture_session.Rig(hw, profile or MotionProfile(), steps_per_mm=steps_per_mm,
                              max_travel_mm=max_travel_mm, max_servo_offset_deg=max_servo_offset_deg, dry_run=True)
    log.clear()
    return rig, hw, log


def test_h2_goto_moves_x_then_z_then_servo():
    rig, hw, log = make_rig()
    moved = []
    rig.on_move = lambda: moved.append(1)
    info = rig.goto(x_mm=2.0, z_mm=-1.5, pan_deg=1.4, tilt_deg=-2.0)
    assert motion(log) == [["x", 1, 20], ["z", -1, 15], ["servo", PAN, 111], ["servo", TILT, 33]]
    assert info == {"servo_waypoints": [[111.4, 33.0]]}
    assert rig.odometry() == {"x_steps": 20, "z_steps": -15, "yaw_deg": 111.0, "pitch_deg": 33.0}
    log.clear()
    rig.goto()
    assert motion(log) == [["x", -1, 20], ["z", 1, 15], ["servo", PAN, 110], ["servo", TILT, 35]]
    log.clear()
    rig.goto()                                      # already at the start: the servo is still commanded
    assert motion(log) == [["servo", PAN, 110], ["servo", TILT, 35]]
    assert moved == [1, 1, 1]


def test_h2_goto_targets_are_relative_to_the_session_start():
    hw, log, _ = make_hw()
    hw.move_slider_x(5, 1)
    hw.set_pan_tilt(100, 40)
    rig = capture_session.Rig(hw, MotionProfile(), steps_per_mm=10.0, max_travel_mm=50.0,
                              max_servo_offset_deg=15.0, dry_run=True)
    log.clear()
    rig.goto(x_mm=1.0)
    # Slider: relative to where it stood; servo: relative to HOME (not to the current angle).
    assert motion(log) == [["x", 1, 10], ["servo", PAN, 110], ["servo", TILT, 35]]
    assert rig.odometry()["x_steps"] == 10 and hw.current_x_steps == 15


def test_h2_goto_unidirectional_backlash():
    rig, hw, log = make_rig(MotionProfile(unidirectional=True, backlash_steps=5, approach_sign=1))
    rig.goto(x_mm=-2.0)
    rig.goto(x_mm=1.0)
    rig.goto(z_mm=-1.0)
    home = [["servo", PAN, 110], ["servo", TILT, 35]]
    assert motion(log) == ([["x", -1, 25], ["x", 1, 5]] + home
                           + [["x", 1, 30]] + home
                           + [["x", -1, 15], ["x", 1, 5], ["z", -1, 15], ["z", 1, 5]] + home)


def test_h2_goto_limits_are_checked_before_any_motion():
    rig, hw, log = make_rig()                       # +-50 mm, +-15 deg
    rig.goto(x_mm=50.0, z_mm=-50.0, pan_deg=15.0, tilt_deg=-15.0)   # on the limits: allowed
    rig.goto()
    log.clear()
    for bad in ({"x_mm": 50.5}, {"x_mm": -60.0}, {"z_mm": 50.5}, {"pan_deg": -15.5}, {"tilt_deg": 16.0},
                {"x_mm": 10.0, "z_mm": 5.0, "pan_deg": 20.0}):
        with pytest.raises(ValueError):
            rig.goto(**bad)
    assert log == []


SESSION_CASES = {
    "burst": ["burst", "--n", "2"],
    "burst_first_golden": ["burst", "--n", "2", "--first-is-golden"],
    "settle_x": ["settle", "--axis", "x", "--delta", "2", "--n-frames", "2", "--trials", "2", "--rest-s", "0"],
    "settle_pan_alternate": ["settle", "--axis", "pan", "--delta", "1", "--n-frames", "1", "--trials", "2",
                             "--alternate", "--rest-s", "0"],
    "repeat_z": ["repeat", "--axis", "z", "--levels", "1,3", "--reps", "1", "--both-sides"],
    "repeat_tilt": ["repeat", "--axis", "tilt", "--levels", "1", "--reps", "2"],
    "grid_small": ["grid", "--x", "-1,0,1", "--z", "0", "--pan", "-1,0", "--frames", "1", "--golden-frames", "2",
                   "--with-stereo", "--baseline-mm", "5", "--return-home"],
    "grid_default_pan": ["grid", "--x", "0", "--z", "0", "--frames", "1", "--golden-frames", "1"],
    "stereo": ["stereo", "--baseline-mm", "5"],
}
VOLATILE_FRAME_KEYS = {"sha256", "t_capture", "t_mono_s", "camera_metadata", "t_since_move_s",
                       "t_move_start_mono_s", "t_move_end_mono_s"}
HEADER_KEYS = ("schema", "session_id", "experiment", "split", "painting_id", "lighting", "distance_cm", "command",
               "dry_run", "seed", "steps_per_mm", "pulse_delay_us", "motion_profile", "camera", "golden", "grid")


def run_session(monkeypatch, tmp_path, argv):
    clean_motion_env(monkeypatch)
    log = []
    monkeypatch.setattr(capture_session, "FakeKit", lambda: RecordingKit(log))
    monkeypatch.setattr(capture_session, "FakeGPIO", lambda: RecordingGPIO(log))
    rc = capture_session.main(["--out", str(tmp_path), "--exp", "C0", "--session-id", "s", "--dry-run", *argv])
    assert rc == 0
    manifest = json.loads((tmp_path / "C0" / "s" / "manifest.json").read_text(encoding="utf-8"))
    return log, manifest


def session_digest(log, manifest):
    return {"hardware": motion(log),
            "header": {k: manifest[k] for k in HEADER_KEYS if k in manifest},
            "plan": {k: manifest["plan"][k] for k in ("n_targets", "n_frames", "envelope", "slider_steps_total")},
            "frames": [{k: v for k, v in f.items() if k not in VOLATILE_FRAME_KEYS} for f in manifest["frames"]]}


@pytest.mark.parametrize("name", sorted(SESSION_CASES))
def test_h2_dry_run_snapshot_c0(name, monkeypatch, tmp_path):
    log, manifest = run_session(monkeypatch, tmp_path, SESSION_CASES[name])
    check_snapshot(f"h2_session.{name}", session_digest(log, manifest))


def test_h2_dry_run_facts_that_k1_must_keep_by_default(monkeypatch, tmp_path):
    home = [["servo", PAN, 110], ["servo", TILT, 35]]
    # Start-up homes the servo; a burst sends nothing else.
    log, m = run_session(monkeypatch, tmp_path / "a", SESSION_CASES["burst"])
    assert motion(log) == home
    # grid without --pan uses -4,0,4 and, without --return-home, ends away from the start.
    log, m = run_session(monkeypatch, tmp_path / "b", SESSION_CASES["grid_default_pan"])
    assert m["grid"]["pan_deg"] == [-4.0, 0.0, 4.0]
    angles = {ev[2] for ev in motion(log) if ev[0] == "servo" and ev[1] == PAN}
    assert angles == {106, 110, 114}
    # 5 servo commands: start-up, golden, 3 grid positions; no final return to the start.
    assert len([ev for ev in motion(log) if ev[0] == "servo"]) == 2 * 5
    # settle leaves the slider at the last excursion (no return to the start).
    log, m = run_session(monkeypatch, tmp_path / "c", SESSION_CASES["settle_x"])
    assert m["frames"][-1]["odometry"]["x_steps"] == 1600


# ===========================================================================
# H3 - runtime/main_app.MainApp
# ===========================================================================

@pytest.fixture
def pi_app(monkeypatch, tmp_path):
    if "api_client" not in sys.modules:
        try:
            import api_client  # noqa: F401
        except ImportError:                                 # needs requests (not on the analysis laptop)
            stub = types.ModuleType("api_client")
            stub.APIClient = stub.APIConfig = object
            monkeypatch.setitem(sys.modules, "api_client", stub)
    from runtime import main_app                            # (first import loads device_agent/.env)
    clean_motion_env(monkeypatch)
    monkeypatch.delenv("SERVO_ENABLED", raising=False)      # switch added by H3/K1; unset = servo on

    rec = types.SimpleNamespace(log=[], hw_sleeps=[], app_sleeps=[], camera=[], uploads=[])

    def hardware(*args, **kwargs):
        return HardwareController(*args, kit=RecordingKit(rec.log), gpio=RecordingGPIO(rec.log),
                                  sleep=rec.hw_sleeps.append, **kwargs)

    class Camera:
        def __init__(self, *args, **kwargs):
            pass

        def capture_simple(self, basename, lens_position=None, **kwargs):
            rec.camera.append({"basename": basename.rsplit("_", 1)[0], "lens_position": lens_position})
            return types.SimpleNamespace(image_path=tmp_path / f"{basename}.jpg", metadata={"fake": True})

    class APIConfig:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class APIClient:
        def __init__(self, config):
            self.config = config

        def get_device_id(self, **kwargs):
            return None

        def upload_inspection(self, image_path, device_id, artifact_id, calibration_data):
            keep = ("yaw_deg", "pitch_deg", "x_steps", "z_steps", "capture_job", "capture_name_type")
            rec.uploads.append({"kind": "inspection", "artifact_id": artifact_id,
                                **{k: calibration_data[k] for k in keep}})
            return True

        def upload_stereo_pair(self, left_path, right_path, artifact_id):
            rec.uploads.append({"kind": "stereo", "artifact_id": artifact_id})
            return {"message": "ok"}

    monkeypatch.setattr(main_app, "HardwareController", hardware)
    monkeypatch.setattr(main_app, "CameraManager", Camera)
    monkeypatch.setattr(main_app, "APIClient", APIClient)
    monkeypatch.setattr(main_app, "APIConfig", APIConfig)
    monkeypatch.setattr(main_app.time, "sleep", rec.app_sleeps.append)
    # AppConfig defaults written out, so that a local .env cannot change them.
    config = main_app.AppConfig(
        device_id="c0-device", use_server_device_id=False, server_base_url="http://127.0.0.1:9",
        image_dir=tmp_path, default_artifact_id="art", mqtt_username="", lens_position=1.5,
        slider_fast_ratio=0.85, slider_fast_pulse_delay_sec=0.00035, slider_slow_pulse_delay_sec=0.0008,
        auto_capture_after_move=True, max_command_steps=100000, max_x_travel_steps=200000,
        max_z_travel_steps=200000, max_servo_delta_deg=45.0)
    app = main_app.MainApp(config)
    yield app, rec
    stop = getattr(app, "_command_worker_stop", None)
    if stop is not None:
        stop.set()


def drain(rec):
    out = {"servo": motion(rec.log, "servo"), "x": motion(rec.log, "x"), "z": motion(rec.log, "z"),
           "hw_sleeps": sleep_counts(rec.hw_sleeps), "app_sleeps": list(rec.app_sleeps),
           "camera": list(rec.camera), "uploads": list(rec.uploads)}
    for buf in (rec.log, rec.hw_sleeps, rec.app_sleeps, rec.camera, rec.uploads):
        buf.clear()
    return out


APP_SCENARIOS = {
    "manual_axes_then_reset": [
        {"action": "slider_x", "direction": "forward", "step": 1000},
        {"action": "slider_z", "direction": "down", "step": 500},
        {"action": "pan_tilt", "direction": "right", "angle": 3},
        {"action": "pan_tilt", "yaw_deg": 100, "pitch_deg": 40},
        {"action": "reset"},
    ],
    "move_translation_phase": [
        {"action": "move", "x_steps": 1600, "x_dir": -1, "z_steps": 800, "z_dir": 1, "yaw_delta": 1.5,
         "pitch_delta": -0.5, "alignment_phase": "translation"}],
    "move_rotation_phase": [
        {"action": "move", "x_steps": 1600, "x_dir": 1, "yaw_delta": -1.4, "pitch_delta": 0.6,
         "alignment_phase": "rotation"}],
    "move_parallel": [
        {"action": "move", "x_steps": 800, "x_dir": 1, "z_steps": 400, "z_dir": -1, "yaw_delta": 2.0,
         "pitch_delta": -1.0}],
    "move_movement_steps_clamped": [
        {"action": "move", "movement_steps": [{"axis": "pan", "delta": 60}, {"axis": "tilt", "delta": -2.5},
                                              {"axis": "slider_x", "steps": -1200}, {"axis": "z", "delta": 300}]}],
    "move_with_i2_profile": [
        {"action": "move", "yaw_delta": -1.4, "pitch_delta": 0.6, "x_steps": 1000, "x_dir": -1,
         "motion_profile": {"float_angles": True, "settle_s": 1.2, "unidirectional": True, "backlash_deg": 2.0,
                            "backlash_steps": 400, "servo_release_after_move": True}}],
    "move_then_auto_capture": [
        {"action": "move", "yaw_delta": -1.0, "alignment_phase": "rotation", "artifact_id": "art",
         "workflow": {"auto_alignment_loop": True}}],
    "capture_homes_servo": [
        {"action": "pan_tilt", "direction": "left", "angle": 5},
        {"action": "capture", "artifact_id": "art"}],
    "capture_keep_pose": [
        {"action": "pan_tilt", "direction": "left", "angle": 5},
        {"action": "capture", "artifact_id": "art", "keep_pose": True}],
    "capture_stereo_pair": [{"action": "capture_stereo_pair", "artifact_id": "art"}],
}


def run_scenario(app, rec, commands):
    steps = [{"step": "startup", **drain(rec)}]
    for cmd in commands:
        ack = app.execute_command(json.loads(json.dumps(cmd)))
        steps.append({"command": cmd, "ack": ack, **drain(rec)})
    return steps


@pytest.mark.parametrize("name", sorted(APP_SCENARIOS))
def test_h3_main_app_snapshot_c0(name, pi_app):
    app, rec = pi_app
    check_snapshot(f"h3_main_app.{name}", run_scenario(app, rec, APP_SCENARIOS[name]))


def test_h3_servo_paths_that_k1_must_keep_by_default(pi_app):
    app, rec = pi_app
    home = [["servo", PAN, 110], ["servo", TILT, 35]]
    assert drain(rec)["servo"] == home                          # start-up homes the servo
    assert app.execute_command({"action": "pan_tilt", "direction": "left", "angle": 5})["status"] == "ok"
    assert drain(rec)["servo"] == [["servo", PAN, 105], ["servo", TILT, 35]]
    app.execute_command({"action": "capture", "artifact_id": "art"})
    d = drain(rec)
    assert d["servo"] == home and d["app_sleeps"] == [0.5]      # capture homes the servo first
    app.execute_command({"action": "capture", "artifact_id": "art", "keep_pose": True})
    assert drain(rec)["servo"] == []
    ack = app.execute_command({"action": "move", "x_steps": 800, "yaw_delta": 1.0, "alignment_phase": "translation"})
    d = drain(rec)
    assert ack["status"] == "ok" and d["servo"] == [] and d["x"] == [["x", 1, 680], ["x", 1, 120]]
    app.execute_command({"action": "move", "x_steps": 800, "yaw_delta": 1.0, "alignment_phase": "rotation"})
    d = drain(rec)
    assert d["x"] == [] and d["servo"] == [["servo", PAN, 111], ["servo", TILT, 35]]
    app.execute_command({"action": "reset"})
    d = drain(rec)
    assert d["servo"] == home and d["x"] == [["x", -1, 800]]   # reset: servo home, slider back in one run
