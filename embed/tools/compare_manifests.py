#!/usr/bin/env python3
"""Compare the camera settings of two capture sessions (e.g. v1.2 vs v1.4).

    python tools/compare_manifests.py <session_A> <session_B>

A session is a directory with ``manifest.json`` (or the manifest file itself).
Printed side by side, and required to be IDENTICAL:

* requested camera controls (manifest ``camera``): width, height,
  exposure_time_us, analogue_gain, colour_gains, lens_position;
* image format and real size of the first frame (PNG header);
* controls reported by the camera for the first frame (``camera_metadata``:
  ExposureTime, AnalogueGain, ColourGains, LensPosition), within 1 % (dry-run
  sessions have none).

Also checks that B only ADDS manifest fields: every top-level / frame key of A
must exist in B. Exit code 0 = all identical, 1 = a difference, 2 = bad input.
Standard library only (runs on the Pi and on the laptop).
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

REQUESTED = ("width", "height", "exposure_time_us", "analogue_gain", "colour_gains", "lens_position")
MEASURED = ("ExposureTime", "AnalogueGain", "ColourGains", "LensPosition")
REL_TOL = 0.01


def load(path: str) -> tuple[Path, dict]:
    p = Path(path)
    manifest = p / "manifest.json" if p.is_dir() else p
    return manifest.parent, json.loads(manifest.read_text(encoding="utf-8"))


def image_info(session_dir: Path, manifest: dict) -> dict:
    frames = manifest.get("frames") or []
    if not frames:
        return {"format": None, "size": None}
    path = session_dir / frames[0]["file"]
    info = {"format": path.suffix.lstrip(".").lower(), "size": None}
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            info["size"] = list(struct.unpack(">II", head[16:24]))
    except OSError:
        pass
    return info


def _close(a, b) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= REL_TOL * max(abs(a), abs(b), 1e-12)
    return a == b


def compare(a_path: str, b_path: str) -> tuple[list[tuple], list[str]]:
    """Rows (group, field, A, B, ok) and messages about removed fields."""
    a_dir, a = load(a_path)
    b_dir, b = load(b_path)
    rows = []
    for key in REQUESTED:
        va, vb = (a.get("camera") or {}).get(key), (b.get("camera") or {}).get(key)
        rows.append(("requested", key, va, vb, va == vb))
    ia, ib = image_info(a_dir, a), image_info(b_dir, b)
    for key in ("format", "size"):
        rows.append(("image", key, ia[key], ib[key], ia[key] == ib[key]))
    ma = ((a.get("frames") or [{}])[0].get("camera_metadata") or {})
    mb = ((b.get("frames") or [{}])[0].get("camera_metadata") or {})
    for key in MEASURED:
        va, vb = ma.get(key), mb.get(key)
        rows.append(("measured", key, va, vb, _close(va, vb)))
    removed = [f"manifest: '{k}' co trong A nhung khong co trong B" for k in a if k not in b]
    fa, fb = (a.get("frames") or [{}])[0], (b.get("frames") or [{}])[0]
    removed += [f"frame: '{k}' co trong A nhung khong co trong B" for k in fa if k not in fb]
    return rows, removed


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        rows, removed = compare(argv[0], argv[1])
    except (OSError, ValueError, KeyError) as exc:
        print(f"Khong doc duoc manifest: {exc}", file=sys.stderr)
        return 2
    print(f"A = {argv[0]}\nB = {argv[1]}")
    print(f"{'nhom':<10} {'truong':<18} {'A':<28} {'B':<28} ket qua")
    for group, key, va, vb, ok in rows:
        print(f"{group:<10} {key:<18} {json.dumps(va):<28} {json.dumps(vb):<28} {'giong' if ok else 'KHAC'}")
    for msg in removed:
        print(f"KHAC  {msg}")
    ok = all(r[4] for r in rows) and not removed
    print("KET QUA: GIONG HET" if ok else "KET QUA: CO KHAC BIET")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
