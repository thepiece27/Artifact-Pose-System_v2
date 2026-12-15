#!/usr/bin/env python3
"""K11: freeze the results -> ``RESULTS_MANIFEST.json`` (PLAN_v2.1 §7.4 step 5).

    python tools/experiments/freeze_results.py --results results --out results/RESULTS_MANIFEST.json \
        [--logs-root logs/experiments] [--data-manifest data/DATA_MANIFEST.json]
    python tools/experiments/freeze_results.py --results results --verify results/RESULTS_MANIFEST.json

Freeze:
* sha256 of every file under ``--results`` (eval JSON / CSV, tables, figures);
* every trial log (``*.jsonl`` under ``--logs-root``): sha256, record count and
  what the records carry -- experiments, run ids, ``git_commit`` (+ dirty
  flag), ``profile`` / ``profile_hash`` / ``profile_hash_arm`` per arm, seeds;
* the current commit (refused on a dirty tree unless ``--allow-dirty``) and,
  optionally, the sha256 of the frozen ``DATA_MANIFEST.json``.
Warnings (kept in the manifest): a log written from a dirty tree, or with more
than one commit.

The tools' own logs (``<logs-root>/DATA``, ``<logs-root>/RESULTS``) are not
part of the frozen set, so ``--verify`` (which writes one) stays repeatable.
``--verify`` re-hashes everything and reports (exit 1) changed, missing and
added results files and logs.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SERVER, add_log_args, log_tool_run  # noqa: E402

from app.experiments.trial_log import git_info, sha256_file  # noqa: E402

SCHEMA = "cita.results_manifest.v1"
TOOL_LOG_DIRS = {"DATA", "RESULTS"}
IGNORED_NAMES = {"RESULTS_MANIFEST.json"}


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def results_files(root: Path, skip: set[Path]) -> dict:
    return {rel(f, root): sha256_file(f) for f in sorted(root.rglob("*"))
            if f.is_file() and f.name not in IGNORED_NAMES and f.resolve() not in skip}


def log_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(f for f in root.rglob("*.jsonl") if f.relative_to(root).parts[0] not in TOOL_LOG_DIRS)


def log_entry(f: Path, root: Path) -> dict:
    records = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                records.append(json.loads(line))
            except ValueError:
                records.append({"_unparsable": True})
    profiles: dict = {}
    for r in records:
        if r.get("record_type") == "tool" or r.get("arm") is None:
            continue
        p = profiles.setdefault(r["arm"], {"profile": set(), "profile_hash": set(), "profile_hash_arm": set()})
        for k in p:
            if r.get(k) is not None:
                p[k].add(r[k])
    return {"file": rel(f, root), "sha256": sha256_file(f), "n_records": len(records),
            "n_unparsable": sum(1 for r in records if r.get("_unparsable")),
            "experiments": sorted({r["exp"] for r in records if r.get("exp")}),
            "run_ids": sorted({r["run_id"] for r in records if r.get("run_id")}),
            "git_commits": sorted({r["git_commit"] for r in records if r.get("git_commit")}),
            "git_dirty": any(bool(r.get("git_dirty")) for r in records),
            "seeds": sorted({r["seed"] for r in records if r.get("seed") is not None}),
            "profiles": {arm: {k: sorted(v) for k, v in p.items()} for arm, p in sorted(profiles.items())}}


def warnings_of(logs: list[dict]) -> list[str]:
    out = []
    for e in logs:
        if e["git_dirty"]:
            out.append(f"{e['file']}: written from a dirty tree")
        if len(e["git_commits"]) > 1:
            out.append(f"{e['file']}: {len(e['git_commits'])} commits {e['git_commits']}")
        if e["n_unparsable"]:
            out.append(f"{e['file']}: {e['n_unparsable']} unparsable line(s)")
    return out


def build(results: Path, logs_root: Path, data_manifest: Path | None, skip: set[Path]) -> dict:
    logs = [log_entry(f, logs_root) for f in log_files(logs_root)]
    git = git_info()
    return {"schema": SCHEMA, "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "tool": "freeze_results.py", "git": git, "results_root": results.as_posix(),
            "logs_root": logs_root.as_posix(),
            "data_manifest": None if data_manifest is None else {"path": data_manifest.as_posix(),
                                                                 "sha256": sha256_file(data_manifest)},
            "results": results_files(results, skip), "logs": logs, "warnings": warnings_of(logs),
            "commits_in_logs": sorted({c for e in logs for c in e["git_commits"]})}


def verify(results: Path, logs_root: Path, frozen: dict, skip: set[Path]) -> list[str]:
    problems = []

    def compare(kind: str, now: dict, old: dict) -> None:
        for n in sorted(set(now) | set(old)):
            if n not in old:
                problems.append(f"{kind} {n}: added after the freeze")
            elif n not in now:
                problems.append(f"{kind} {n}: missing")
            elif now[n] != old[n]:
                problems.append(f"{kind} {n}: changed after the freeze")
    compare("result", results_files(results, skip), frozen["results"])
    compare("log", {rel(f, logs_root): sha256_file(f) for f in log_files(logs_root)},
            {e["file"]: e["sha256"] for e in frozen["logs"]})
    dm = frozen.get("data_manifest")
    if dm:
        p = Path(dm["path"])
        if not p.is_file():
            problems.append(f"data manifest missing: {dm['path']}")
        elif sha256_file(p) != dm["sha256"]:
            problems.append(f"data manifest changed: {dm['path']}")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", required=True, help="results directory")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", help="write RESULTS_MANIFEST.json here")
    group.add_argument("--verify", help="check results + logs against this RESULTS_MANIFEST.json")
    parser.add_argument("--logs-root", default=None, help="trial logs (default: server/logs/experiments)")
    parser.add_argument("--data-manifest", default=None, help="frozen DATA_MANIFEST.json to reference")
    parser.add_argument("--allow-dirty", action="store_true", help="freeze from a tree with uncommitted changes")
    parser.add_argument("--force", action="store_true", help="overwrite an existing --out")
    add_log_args(parser)
    args = parser.parse_args(argv)
    results = Path(args.results)
    if not results.is_dir():
        raise SystemExit(f"--results {results} is not a directory")
    logs_root = Path(args.logs_root) if args.logs_root else SERVER / "logs" / "experiments"
    target = Path(args.out or args.verify)
    skip = {target.resolve()}
    tool_log_root = args.log_root or str(logs_root)
    if args.verify:
        frozen = json.loads(target.read_text(encoding="utf-8"))
        if frozen.get("schema") != SCHEMA:
            raise SystemExit(f"{target}: schema must be {SCHEMA}")
        problems = verify(results, logs_root, frozen, skip)
        for p in problems:
            print(f"VERIFY FAIL: {p}", file=sys.stderr)
        log_tool_run("RESULTS", "freeze_results_verify", inputs=[str(target)], log_root=tool_log_root,
                     run_id=args.run_id, outputs={"manifest_sha256": sha256_file(target), "n_problems": len(problems)},
                     status="ok" if not problems else "error")
        print(f"{target}: {'OK' if not problems else f'{len(problems)} problem(s)'}")
        return 0 if not problems else 1
    if target.exists() and not args.force:
        raise SystemExit(f"{target} exists (frozen results are not overwritten; --force to rebuild before tagging)")
    git = git_info()
    if git.get("dirty") and not args.allow_dirty:
        print("FREEZE REFUSED: the working tree has uncommitted changes (commit first, or --allow-dirty)",
              file=sys.stderr)
        return 1
    dm = Path(args.data_manifest) if args.data_manifest else None
    if dm is not None and not dm.is_file():
        raise SystemExit(f"--data-manifest {dm} not found")
    manifest = build(results, logs_root, dm, skip)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    for w in manifest["warnings"]:
        print(f"WARNING: {w}", file=sys.stderr)
    log_tool_run("RESULTS", "freeze_results", inputs=[str(target)], log_root=tool_log_root, run_id=args.run_id,
                 outputs={"manifest": str(target), "manifest_sha256": sha256_file(target),
                          "n_results": len(manifest["results"]), "n_logs": len(manifest["logs"]),
                          "n_warnings": len(manifest["warnings"])})
    print(f"wrote {target}: {len(manifest['results'])} results files, {len(manifest['logs'])} logs, "
          f"{len(manifest['warnings'])} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
