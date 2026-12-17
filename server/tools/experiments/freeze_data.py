#!/usr/bin/env python3
"""K11: freeze the raw data -> ``DATA_MANIFEST.json`` (PLAN_v2.1 §7.4 step 3).

    python tools/experiments/freeze_data.py --root data/sessions --out data/DATA_MANIFEST.json \
        [--excluded data/sessions/excluded.json]
    python tools/experiments/freeze_data.py --root data/sessions --verify data/DATA_MANIFEST.json

Freeze:
* every capture session (a ``manifest.json`` with ``frames``): each image is
  re-hashed and must match the sha256 its manifest recorded (else exit 1,
  nothing written); the entry keeps the sha256 of the manifest itself;
* every E3 pair set (``pairs.json``): sha256 of ``pairs.json`` and of every
  file it names (golden, current, GT) -- ``pairs.json`` records no hashes;
* every other file under ``--root`` (calibration, damage logs, ...): sha256.
* sessions listed in the exclusion file are KEPT and hashed like the others
  and also listed under ``excluded`` with their reason (never deleted). The
  exclusion file (``cita.excluded.v1``)::

      {"schema": "cita.excluded.v1",
       "sessions": [{"session": "E1/S03", "reason": "board fell during pose 4"}]}

  ``session`` = the session directory relative to ``--root`` (or its session_id).

``--verify`` re-hashes everything and reports (exit 1) changed images or
manifests, missing files, and sessions / pair sets / files added after the
freeze. Paths are relative to ``--root`` with ``/``.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import add_log_args, log_tool_run  # noqa: E402

from app.experiments.trial_log import git_info, sha256_file  # noqa: E402

SCHEMA = "cita.data_manifest.v1"
EXCLUDED_SCHEMA = "cita.excluded.v1"
IGNORED_NAMES = {"manifest.json.tmp", "DATA_MANIFEST.json"}


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def in_root(path: Path, root: Path) -> str | None:
    try:
        return rel(path, root)
    except ValueError:
        return None


def load_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def find_sets(root: Path) -> tuple[list[Path], list[Path]]:
    """Session directories (manifest.json with frames) and pair-set directories (pairs.json)."""
    sessions = sorted(p.parent for p in root.rglob("manifest.json")
                      if isinstance((load_json(p) or {}).get("frames"), list))
    pair_sets = sorted(p.parent for p in root.rglob("pairs.json") if "pairs" in (load_json(p) or {}))
    return sessions, pair_sets


def load_excluded(path: Path | None) -> dict:
    if path is None or not path.is_file():
        return {}
    data = load_json(path) or {}
    if data.get("schema") != EXCLUDED_SCHEMA:
        raise SystemExit(f"{path}: schema must be {EXCLUDED_SCHEMA}")
    out = {}
    for e in data.get("sessions") or []:
        if not e.get("session") or not e.get("reason"):
            raise SystemExit(f"{path}: every entry needs 'session' and 'reason': {e}")
        out[str(e["session"]).strip("/")] = e["reason"]
    return out


def session_entry(d: Path, root: Path) -> tuple[dict, list[str]]:
    man = load_json(d / "manifest.json") or {}
    errors = []
    for f in man.get("frames") or []:
        img = d / f["file"]
        if not img.is_file():
            errors.append(f"{rel(d, root)}/{f['file']}: missing")
        elif f.get("sha256") and sha256_file(img) != f["sha256"]:
            errors.append(f"{rel(d, root)}/{f['file']}: sha256 differs from its manifest")
        elif not f.get("sha256"):
            errors.append(f"{rel(d, root)}/{f['file']}: no sha256 in the manifest")
    return {"path": rel(d, root), "session_id": man.get("session_id"), "experiment": man.get("experiment"),
            "manifest_sha256": sha256_file(d / "manifest.json"), "n_frames": len(man.get("frames") or []),
            "servo_enabled": man.get("servo_enabled")}, errors


def pair_set_entry(d: Path, root: Path) -> tuple[dict, list[str]]:
    man = load_json(d / "pairs.json") or {}
    names = sorted({p[k] for p in man.get("pairs") or [] for k in ("golden_image", "current_image", "gt") if p.get(k)})
    files, errors = {}, []
    for n in names:
        f = d / n
        if f.is_file():
            files[n] = sha256_file(f)
        else:
            errors.append(f"{rel(d, root)}/{n}: missing")
    return {"path": rel(d, root), "session_id": man.get("session_id"), "schema": man.get("schema"),
            "pairs_sha256": sha256_file(d / "pairs.json"), "n_pairs": len(man.get("pairs") or []),
            "files": files}, errors


def covered_files(root: Path, sessions: list[dict], pair_sets: list[dict]) -> set[str]:
    out = set()
    for s in sessions:
        man = load_json(root / s["path"] / "manifest.json") or {}
        out.add(f"{s['path']}/manifest.json")
        out.update(f"{s['path']}/{f['file']}" for f in man.get("frames") or [])
    for p in pair_sets:
        out.add(f"{p['path']}/pairs.json")
        out.update(f"{p['path']}/{n}" for n in p["files"])
    return {o[2:] if o.startswith("./") else o for o in out}


def other_files(root: Path, covered: set[str], skip: set[Path]) -> dict:
    out = {}
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.name in IGNORED_NAMES or f.resolve() in skip:
            continue
        r = rel(f, root)
        if r not in covered:
            out[r] = sha256_file(f)
    return out


def build(root: Path, excluded_file: Path | None, skip: set[Path]) -> tuple[dict, list[str]]:
    excluded = load_excluded(excluded_file)
    session_dirs, pair_dirs = find_sets(root)
    sessions, pair_sets, errors = [], [], []
    for d in session_dirs:
        entry, errs = session_entry(d, root)
        sessions.append(entry)
        errors += errs
    for d in pair_dirs:
        entry, errs = pair_set_entry(d, root)
        pair_sets.append(entry)
        errors += errs
    keys = {s["path"]: s for s in sessions} | {s["session_id"]: s for s in sessions if s["session_id"]}
    unknown = sorted(k for k in excluded if k not in keys)
    errors += [f"excluded session not found under {root}: {k}" for k in unknown]
    ex = [{"session": keys[k]["path"], "session_id": keys[k]["session_id"], "reason": r}
          for k, r in sorted(excluded.items()) if k in keys]
    for e in ex:
        keys[e["session"]]["excluded"] = True
    if excluded_file is not None and excluded_file.is_file():
        skip = skip | {excluded_file.resolve()}
    others = other_files(root, covered_files(root, sessions, pair_sets), skip)
    git = git_info()
    manifest = {"schema": SCHEMA, "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "tool": "freeze_data.py", "tool_version": git.get("commit"), "root": root.as_posix(),
                "excluded_file": None if excluded_file is None or not excluded_file.is_file() else
                {"path": excluded_file.as_posix(), "in_root": in_root(excluded_file, root),
                 "sha256": sha256_file(excluded_file)},
                "counts": {"sessions": len(sessions), "excluded": len(ex), "frames": sum(s["n_frames"] for s in sessions),
                           "pair_sets": len(pair_sets), "other_files": len(others)},
                "sessions": sessions, "excluded": ex, "pair_sets": pair_sets, "other_files": others}
    return manifest, errors


def verify(root: Path, frozen: dict, skip: set[Path]) -> list[str]:
    """Differences between the data under ``root`` and the frozen manifest."""
    problems = []
    ex = frozen.get("excluded_file") or {}
    ex_file = ex.get("path")
    if ex_file:
        p = root / ex["in_root"] if ex.get("in_root") else Path(ex_file)
        if not p.is_file():
            problems.append(f"exclusion file missing: {ex_file}")
        elif sha256_file(p) != frozen["excluded_file"]["sha256"]:
            problems.append(f"exclusion file changed: {ex_file}")
        else:
            skip = skip | {p.resolve()}
    session_dirs, pair_dirs = find_sets(root)
    now_s = {rel(d, root): d for d in session_dirs}
    now_p = {rel(d, root): d for d in pair_dirs}
    old_s = {s["path"]: s for s in frozen["sessions"]}
    old_p = {p["path"]: p for p in frozen["pair_sets"]}
    problems += [f"session added after the freeze: {k}" for k in sorted(set(now_s) - set(old_s))]
    problems += [f"session missing: {k}" for k in sorted(set(old_s) - set(now_s))]
    problems += [f"pair set added after the freeze: {k}" for k in sorted(set(now_p) - set(old_p))]
    problems += [f"pair set missing: {k}" for k in sorted(set(old_p) - set(now_p))]
    for k in sorted(set(now_s) & set(old_s)):
        entry, errs = session_entry(now_s[k], root)
        problems += errs
        if entry["manifest_sha256"] != old_s[k]["manifest_sha256"]:
            problems.append(f"{k}/manifest.json: changed after the freeze")
    for k in sorted(set(now_p) & set(old_p)):
        entry, errs = pair_set_entry(now_p[k], root)
        problems += errs
        if entry["pairs_sha256"] != old_p[k]["pairs_sha256"]:
            problems.append(f"{k}/pairs.json: changed after the freeze")
        for n in sorted(set(entry["files"]) | set(old_p[k]["files"])):
            if entry["files"].get(n) != old_p[k]["files"].get(n) and n in entry["files"]:
                problems.append(f"{k}/{n}: changed after the freeze" if n in old_p[k]["files"]
                                else f"{k}/{n}: added after the freeze")
    covered = covered_files(root, [s for k, s in old_s.items() if k in now_s],
                            [p for k, p in old_p.items() if k in now_p])
    now_o = other_files(root, covered, skip)
    old_o = frozen.get("other_files") or {}
    for n in sorted(set(now_o) | set(old_o)):
        if n not in old_o:
            problems.append(f"{n}: added after the freeze")
        elif n not in now_o:
            if not (root / n).is_file():
                problems.append(f"{n}: missing")
        elif now_o[n] != old_o[n]:
            problems.append(f"{n}: changed after the freeze")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", required=True, help="data root holding the sessions / pair sets")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", help="write DATA_MANIFEST.json here")
    group.add_argument("--verify", help="check the data against this DATA_MANIFEST.json")
    parser.add_argument("--excluded", default=None, help="cita.excluded.v1 file (default: <root>/excluded.json)")
    parser.add_argument("--force", action="store_true", help="overwrite an existing --out")
    add_log_args(parser)
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        raise SystemExit(f"--root {root} is not a directory")
    target = Path(args.out or args.verify)
    skip = {target.resolve()}
    if args.verify:
        frozen = json.loads(target.read_text(encoding="utf-8"))
        if frozen.get("schema") != SCHEMA:
            raise SystemExit(f"{target}: schema must be {SCHEMA}")
        problems = verify(root, frozen, skip)
        for p in problems:
            print(f"VERIFY FAIL: {p}", file=sys.stderr)
        log_tool_run("DATA", "freeze_data_verify", inputs=[str(target)], log_root=args.log_root, run_id=args.run_id,
                     outputs={"manifest_sha256": sha256_file(target), "n_problems": len(problems)},
                     status="ok" if not problems else "error")
        print(f"{target}: {'OK' if not problems else f'{len(problems)} problem(s)'}")
        return 0 if not problems else 1
    if target.exists() and not args.force:
        raise SystemExit(f"{target} exists (frozen data are not overwritten; --force to rebuild before tagging)")
    excluded_file = Path(args.excluded) if args.excluded else root / "excluded.json"
    manifest, errors = build(root, excluded_file, skip)
    if errors:
        for e in errors:
            print(f"FREEZE REFUSED: {e}", file=sys.stderr)
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    log_tool_run("DATA", "freeze_data", inputs=[str(target)], log_root=args.log_root, run_id=args.run_id,
                 outputs={"manifest": str(target), "manifest_sha256": sha256_file(target), **manifest["counts"]})
    c = manifest["counts"]
    print(f"wrote {target}: {c['sessions']} sessions ({c['excluded']} excluded, {c['frames']} frames), "
          f"{c['pair_sets']} pair sets, {c['other_files']} other files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
