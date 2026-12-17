"""K11: freeze_data / freeze_results -- a 1-byte change to an image or a session added
after the freeze is reported by --verify; excluded sessions are kept and listed."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

SERVER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVER / "tools" / "experiments"))
import freeze_data  # noqa: E402
import freeze_results  # noqa: E402


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def make_session(root: Path, exp: str, sid: str, n: int = 3) -> Path:
    d = root / exp / sid
    d.mkdir(parents=True)
    frames = []
    for i in range(n):
        img = d / f"f{i:05d}.jpg"
        img.write_bytes(bytes([i, 1, 2, 3]) * 64)
        frames.append({"frame_id": f"f{i:05d}", "file": img.name, "sha256": sha(img)})
    (d / "manifest.json").write_text(json.dumps({"schema": "cita.session.v1", "session_id": sid, "experiment": exp,
                                                 "servo_enabled": False, "frames": frames}), encoding="utf-8")
    return d


@pytest.fixture()
def data(tmp_path):
    root = tmp_path / "data"
    make_session(root, "E1", "S01")
    make_session(root, "E1", "S02")
    ps = root / "E3" / "test_P101"
    ps.mkdir(parents=True)
    for n in ("golden.png", "cur_000.png", "gt_000.json"):
        (ps / n).write_bytes(n.encode() * 10)
    (ps / "pairs.json").write_text(json.dumps({"schema": "cita.pairs.v2", "session_id": "P101", "pairs": [
        {"pair_id": "p0", "golden_image": "golden.png", "current_image": "cur_000.png", "gt": "gt_000.json"}]}),
        encoding="utf-8")
    (root / "calibration.yaml").write_text("K: [1, 0, 0]\n", encoding="utf-8")
    (root / "excluded.json").write_text(json.dumps({"schema": "cita.excluded.v1", "sessions": [
        {"session": "E1/S02", "reason": "board moved during pose 2"}]}), encoding="utf-8")
    return root


def freeze(root: Path, tmp_path: Path, *extra) -> Path:
    out = tmp_path / "DATA_MANIFEST.json"
    assert freeze_data.main(["--root", str(root), "--out", str(out), "--log-root", str(tmp_path / "logs"),
                             *extra]) == 0
    return out


def verify(root: Path, man: Path, tmp_path: Path, capsys) -> tuple[int, str]:
    code = freeze_data.main(["--root", str(root), "--verify", str(man), "--log-root", str(tmp_path / "logs")])
    return code, capsys.readouterr().err


def test_freeze_lists_sessions_pair_sets_and_excluded(data, tmp_path, capsys):
    man = json.loads(freeze(data, tmp_path).read_text(encoding="utf-8"))
    assert man["schema"] == "cita.data_manifest.v1"
    assert [s["path"] for s in man["sessions"]] == ["E1/S01", "E1/S02"]
    assert man["sessions"][0]["manifest_sha256"] == sha(data / "E1" / "S01" / "manifest.json")
    assert man["excluded"] == [{"session": "E1/S02", "session_id": "S02", "reason": "board moved during pose 2"}]
    assert man["sessions"][1]["excluded"] is True and "excluded" not in man["sessions"][0]
    assert set(man["pair_sets"][0]["files"]) == {"golden.png", "cur_000.png", "gt_000.json"}
    assert list(man["other_files"]) == ["calibration.yaml"]                 # excluded.json is hashed apart
    assert man["counts"] == {"sessions": 2, "excluded": 1, "frames": 6, "pair_sets": 1, "other_files": 1}
    assert verify(data, tmp_path / "DATA_MANIFEST.json", tmp_path, capsys)[0] == 0


def test_one_byte_change_in_an_image_is_reported(data, tmp_path, capsys):
    man = freeze(data, tmp_path)
    img = data / "E1" / "S01" / "f00001.jpg"
    b = bytearray(img.read_bytes())
    b[10] ^= 1
    img.write_bytes(bytes(b))
    code, err = verify(data, man, tmp_path, capsys)
    assert code == 1 and "E1/S01/f00001.jpg: sha256 differs from its manifest" in err
    # the same change in a pair-set image
    img.write_bytes(bytes(b[:10]) + bytes([b[10] ^ 1]) + bytes(b[11:]))
    assert verify(data, man, tmp_path, capsys)[0] == 0
    (data / "E3" / "test_P101" / "cur_000.png").write_bytes(b"x")
    code, err = verify(data, man, tmp_path, capsys)
    assert code == 1 and "E3/test_P101/cur_000.png: changed after the freeze" in err


def test_session_added_after_the_freeze_is_reported(data, tmp_path, capsys):
    man = freeze(data, tmp_path)
    make_session(data, "E1", "S03")
    code, err = verify(data, man, tmp_path, capsys)
    assert code == 1 and "session added after the freeze: E1/S03" in err


def test_manifest_edit_missing_session_and_new_file_are_reported(data, tmp_path, capsys):
    man = freeze(data, tmp_path)
    m = data / "E1" / "S01" / "manifest.json"
    m.write_text(m.read_text(encoding="utf-8").replace('"S01"', '"S01b"'), encoding="utf-8")
    shutil.rmtree(data / "E1" / "S02")
    (data / "notes.txt").write_text("late note", encoding="utf-8")
    (data / "excluded.json").write_text(json.dumps({"schema": "cita.excluded.v1", "sessions": []}), encoding="utf-8")
    code, err = verify(data, man, tmp_path, capsys)
    assert code == 1
    for msg in ("E1/S01/manifest.json: changed after the freeze", "session missing: E1/S02",
                "notes.txt: added after the freeze", "exclusion file changed"):
        assert msg in err


def test_freeze_refuses_corrupt_data_and_bad_exclusions(data, tmp_path, capsys):
    (data / "E1" / "S01" / "f00000.jpg").write_bytes(b"corrupt")
    out = tmp_path / "DATA_MANIFEST.json"
    assert freeze_data.main(["--root", str(data), "--out", str(out), "--log-root", str(tmp_path / "logs")]) == 1
    assert not out.exists() and "f00000.jpg: sha256 differs" in capsys.readouterr().err
    make_session(tmp_path / "d2", "E1", "S01")
    (tmp_path / "d2" / "excluded.json").write_text(json.dumps({"schema": "cita.excluded.v1", "sessions": [
        {"session": "E1/S09", "reason": "x"}]}), encoding="utf-8")
    assert freeze_data.main(["--root", str(tmp_path / "d2"), "--out", str(out),
                             "--log-root", str(tmp_path / "logs")]) == 1
    assert "excluded session not found" in capsys.readouterr().err
    (tmp_path / "d2" / "excluded.json").write_text(json.dumps({"schema": "cita.excluded.v1", "sessions": [
        {"session": "E1/S01"}]}), encoding="utf-8")
    with pytest.raises(SystemExit, match="reason"):
        freeze_data.main(["--root", str(tmp_path / "d2"), "--out", str(out), "--log-root", str(tmp_path / "logs")])


def test_frozen_manifest_is_not_overwritten(data, tmp_path):
    man = freeze(data, tmp_path)
    with pytest.raises(SystemExit, match="exists"):
        freeze_data.main(["--root", str(data), "--out", str(man), "--log-root", str(tmp_path / "logs")])
    freeze(data, tmp_path, "--force")


# ------------------------------------------------------------------ results
def write_log(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


@pytest.fixture()
def results(tmp_path, monkeypatch):
    monkeypatch.setattr(freeze_results, "git_info", lambda: {"commit": "abc123", "branch": "b", "dirty": False})
    res = tmp_path / "results"
    (res / "E1").mkdir(parents=True)
    (res / "E1" / "eval.json").write_text('{"experiment": "E1"}', encoding="utf-8")
    (res / "tables").mkdir()
    (res / "tables" / "all.md").write_text("| a |\n", encoding="utf-8")
    logs = tmp_path / "logs"
    rec = {"schema": "cita.trial.v1", "exp": "E1", "run_id": "r1", "git_commit": "abc123", "git_dirty": False,
           "seed": 2027, "profile": "M4", "profile_hash": "h4"}
    write_log(logs / "E1" / "r1.jsonl", [{**rec, "arm": "M4"}, {**rec, "arm": "M1", "profile": "M1",
                                                                "profile_hash": "h1"}])
    write_log(logs / "E3" / "r2.jsonl", [{**rec, "exp": "E3", "run_id": "r2", "arm": "P2", "profile_hash_arm": "hp2",
                                          "git_commit": "def456", "git_dirty": True},
                                         {**rec, "exp": "E3", "run_id": "r2", "arm": "P2", "profile_hash_arm": "hp2"}])
    return res, logs


def run_results(res, logs, tmp_path, *args):
    return freeze_results.main(["--results", str(res), "--logs-root", str(logs), *args])


def test_results_manifest_carries_hashes_commits_and_profile_hashes(results, tmp_path, capsys):
    res, logs = results
    out = res / "RESULTS_MANIFEST.json"
    assert run_results(res, logs, tmp_path, "--out", str(out)) == 0
    man = json.loads(out.read_text(encoding="utf-8"))
    assert man["schema"] == "cita.results_manifest.v1" and man["git"]["commit"] == "abc123"
    assert man["results"] == {"E1/eval.json": sha(res / "E1" / "eval.json"), "tables/all.md": sha(res / "tables" / "all.md")}
    e1 = [e for e in man["logs"] if e["file"] == "E1/r1.jsonl"][0]
    assert e1["profiles"]["M4"]["profile_hash"] == ["h4"] and e1["profiles"]["M1"]["profile"] == ["M1"]
    assert e1["git_commits"] == ["abc123"] and e1["seeds"] == [2027] and e1["n_records"] == 2
    e3 = [e for e in man["logs"] if e["file"] == "E3/r2.jsonl"][0]
    assert e3["profiles"]["P2"]["profile_hash_arm"] == ["hp2"]
    assert any("dirty" in w for w in man["warnings"]) and any("2 commits" in w for w in man["warnings"])
    assert man["commits_in_logs"] == ["abc123", "def456"]
    assert run_results(res, logs, tmp_path, "--verify", str(out)) == 0              # own log not in the set
    assert run_results(res, logs, tmp_path, "--verify", str(out)) == 0


def test_results_verify_reports_changes(results, tmp_path, capsys):
    res, logs = results
    out = tmp_path / "RESULTS_MANIFEST.json"
    assert run_results(res, logs, tmp_path, "--out", str(out)) == 0
    (res / "tables" / "all.md").write_text("| b |\n", encoding="utf-8")
    (res / "E1" / "eval_v2.json").write_text("{}", encoding="utf-8")
    write_log(logs / "E1" / "r9.jsonl", [{"exp": "E1", "arm": "M4"}])
    with open(logs / "E3" / "r2.jsonl", "a", encoding="utf-8") as f:
        f.write('{"exp": "E3"}\n')
    capsys.readouterr()
    assert run_results(res, logs, tmp_path, "--verify", str(out)) == 1
    err = capsys.readouterr().err
    for msg in ("result tables/all.md: changed after the freeze", "result E1/eval_v2.json: added after the freeze",
                "log E1/r9.jsonl: added after the freeze", "log E3/r2.jsonl: changed after the freeze"):
        assert msg in err


def test_results_freeze_refuses_a_dirty_tree(results, tmp_path, monkeypatch, capsys):
    res, logs = results
    monkeypatch.setattr(freeze_results, "git_info", lambda: {"commit": "abc123", "branch": "b", "dirty": True})
    out = tmp_path / "RESULTS_MANIFEST.json"
    assert run_results(res, logs, tmp_path, "--out", str(out)) == 1 and not out.exists()
    assert run_results(res, logs, tmp_path, "--out", str(out), "--allow-dirty") == 0
    assert json.loads(out.read_text(encoding="utf-8"))["git"]["dirty"] is True
