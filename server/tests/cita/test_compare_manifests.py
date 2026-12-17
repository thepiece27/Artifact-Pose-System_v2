"""compare_manifests.py: camera settings of two sessions (v1.2 vs v1.4 check on the Pi, G3a)."""
import json

from test_c0_char_pi import clean_motion_env  # also puts embed/tools on sys.path

import capture_session  # noqa: E402
import compare_manifests  # noqa: E402

NEW_FIELDS = ("servo_enabled", "travel_range_mm", "operator")


def session(monkeypatch, out, sid, *argv):
    clean_motion_env(monkeypatch)
    assert capture_session.main(["--out", str(out), "--exp", "CMP", "--session-id", sid, "--dry-run", *argv]) == 0
    return out / "CMP" / sid


def rewrite(path, fn):
    m = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    fn(m)
    (path / "manifest.json").write_text(json.dumps(m), encoding="utf-8")


def test_same_command_old_and_new_manifest_are_identical(monkeypatch, tmp_path, capsys):
    old = session(monkeypatch, tmp_path, "v12", "burst", "--n", "2")
    new = session(monkeypatch, tmp_path, "v14", "--servo-disabled", "burst", "--n", "2")
    rewrite(old, lambda m: [m.pop(k) for k in NEW_FIELDS])          # what a v1.2 manifest lacks
    assert compare_manifests.main([str(old), str(new)]) == 0
    out = capsys.readouterr().out
    assert "GIONG HET" in out and "lens_position" in out and "[640, 360]" in out
    # The other way round, fields were removed: refused.
    assert compare_manifests.main([str(new), str(old)]) == 1
    assert "servo_enabled" in capsys.readouterr().out


def test_any_camera_difference_is_reported(monkeypatch, tmp_path):
    a = session(monkeypatch, tmp_path, "a", "burst", "--n", "1")
    for sid, argv in (("exp", ["--exposure-us", "10000"]), ("gain", ["--gain", "2.0"]), ("awb", ["--awb", "1.3,1.5"]),
                      ("lens", ["--lens-position", "1.6"]), ("res", ["--width", "1920", "--height", "1080"]),
                      ("fmt", ["--format", "jpg"])):
        b = session(monkeypatch, tmp_path, sid, *argv, "burst", "--n", "1")
        assert compare_manifests.main([str(a), str(b)]) == 1, sid


def test_measured_controls_within_one_percent(monkeypatch, tmp_path):
    a = session(monkeypatch, tmp_path, "a", "burst", "--n", "1")
    b = session(monkeypatch, tmp_path, "b", "burst", "--n", "1")

    def meta(exposure):
        def fn(m):
            m["frames"][0]["camera_metadata"].update(ExposureTime=exposure, AnalogueGain=1.0,
                                                     ColourGains=[1.2, 1.5], LensPosition=1.5)
        return fn
    rewrite(a, meta(19997))
    rewrite(b, meta(20010))
    assert compare_manifests.main([str(a), str(b)]) == 0
    rewrite(b, meta(25000))
    assert compare_manifests.main([str(a), str(b)]) == 1


def test_bad_input(tmp_path):
    assert compare_manifests.main([str(tmp_path / "missing")]) == 2
    assert compare_manifests.main([str(tmp_path / "missing"), str(tmp_path / "missing")]) == 2
