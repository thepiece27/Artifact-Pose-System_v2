"""Rerun the whole E0 analysis and rewrite ../data (texts, JSON, YAML, CSV) and the figures.

    .venv/Scripts/python.exe docs/cita/reports/E0_20261218/scripts/run_all.py --cache <empty folder> [--jobs 2]

Needs server/data/sessions (E0 images, not in git). Reads the images only; the pickles, tool logs and big
images stay in --cache. Machine paths are replaced by <repo> / <cache> in every text that is kept.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SRV, DATA, FIG = ROOT / "server", HERE.parent / "data", HERE.parent / "figures"
p = argparse.ArgumentParser()
p.add_argument("--cache", required=True)
p.add_argument("--jobs", type=int, default=2, help="each job needs up to ~1 GB of RAM")
a = p.parse_args()
CACHE = Path(a.cache).resolve()
CACHE.mkdir(parents=True, exist_ok=True)
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", "OMP_NUM_THREADS": "3",
       "OPENBLAS_NUM_THREADS": "3"}
TOOL = "tools/experiments/"
E = "data/sessions/"
LOG = ["--log-root", str(CACHE / "logs")]


def clean(text: str) -> str:
    for path, name in ((CACHE, "<cache>"), (ROOT, "<repo>"), (Path.home(), "<home>")):
        for form in (str(path).replace("\\", "\\\\"), str(path), path.as_posix()):
            text = text.replace(form, name)
            text = text.replace(form[0].swapcase() + form[1:], name)
    return text


def run(job):
    name, argv = job
    t0 = time.time()
    r = subprocess.run([sys.executable, *map(str, argv)], cwd=SRV, env=ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    err = r.stderr.strip().splitlines()
    text = r.stdout.rstrip() + ("" if r.returncode == 0 else f"\n[exit {r.returncode}] {err[-1] if err else ''}")
    (DATA / f"{name}.txt").write_text(clean(text).strip() + "\n", encoding="utf-8", newline="\n")
    print(f"{name:34s} exit {r.returncode}  {time.time() - t0:5.0f} s", flush=True)


def script(name, *argv):
    return name, [next(HERE.glob(name[:2] + "_*.py")), *argv]


DATA.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
C = CACHE.as_posix()
official = [("tool_fit_gt_odometry", [TOOL + "fit_gt_odometry.py", "--session", E + "E0.6/E06_X", E + "E0.6/E06_Z",
                                      "--out", DATA / "gt_odometry_from_board.yaml", *LOG])]
for ax in ("x", "z"):
    official += [(f"tool_settle_{ax}", [TOOL + "e0_settle.py", "--session", E + f"E0.4/E04_settle_{ax}", "--out",
                                        DATA / f"settle_{ax}.json", *LOG]),
                 (f"tool_repeat_{ax}", [TOOL + "e0_repeat.py", "--session", E + f"E0.4/E04_rep_{ax}", "--out",
                                        DATA / f"repeat_{ax}.json", *LOG]),
                 (f"tool_response_{ax}", [TOOL + "e0_repeat.py", "--session", E + f"E0.6/E06_{ax.upper()}", "--mode",
                                          "response", "--axis", ax, "--out", DATA / f"response_{ax}.json", *LOG])]
official += [("tool_stereo_check", [TOOL + "e0_stereo_check.py", "--sessions", E + "E0.3/E03_P000", "--out",
                                    CACHE / "stereo_check.json", *LOG])]
official += [(f"tool_noise_{s}", [TOOL + "e0_noise.py", "--golden-session", E + "E0.3/E03_P000", "--stereo-source", s,
                                  "--out", CACHE / f"noise_{s}.yaml", "--force", *LOG])
             for s in ("diamond", "commanded", "commanded_epipolar")]
official += [("tool_replay_pose", [TOOL + "replay_pose.py", "--session", E + "E0.3/E03_P000", "--methods",
                                   "M1,M2,M2-full", "--run-id", "e03_preview", *LOG])]
(CACHE / "logs/E1/e03_preview.jsonl").unlink(missing_ok=True)
stages = [
    [script("01_extract_observations", C)],
    [script("02_cache_features", C), script("03_session_summary", C), script("04_board_noise_and_slider", C),
     script("06_motion_after_settle", C)],
    [script("05_whole_field_motion", C)],
    official + [script("07_stereo_golden_diagnosis", C), script("08_orb_vs_light"),
                ("09_pose_methods_as_captured", script("09")[1] + [C, "1.0"]),
                ("09_pose_methods_light_x2.9", script("09")[1] + [C, "2.9"]),
                ("10_change_maps_glossy_L1", script("10")[1] + [
                    C, "P201", "405", "[[755,425],[2555,430],[2545,1712],[750,1712]]"]),
                ("10_change_maps_matte_L0", script("10")[1] + [C, "P000", "385"]),
                script("11_p2_registration_failures"), script("12_planned_tests_simulation"),
                script("13_position_table", C, DATA / "positions.csv"),
                ("14_golden_sources_light_1.0-2.0", script("14")[1] + [C, "1.0,1.5,2.0", "2.0"]),
                ("14_golden_sources_light_2.9-4.0", script("14")[1] + [C, "2.9,4.0", "2.9"])],
]
for stage in stages:
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(run, stage))
log = CACHE / "logs/E1/e03_preview.jsonl"
if log.is_file():
    recs = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    lines = [f"{arm:8s} {st:14s} {n}" for (arm, st), n in sorted(Counter((r["arm"], r["status"]) for r in recs).items())]
    lines += [f"{r['arm']}: {r['error']}" for r in recs if r.get("error")]
    (DATA / "tool_replay_pose.txt").write_text(clean("\n".join(lines)) + "\n", encoding="utf-8", newline="\n")
for f in list(DATA.glob("*.json")) + list(DATA.glob("*.yaml")):
    f.write_text(clean(f.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
for src, dst in (("v_orb.jpg", "orb_keypoints_L0.jpg"), ("v_p201.jpg", "glossy_L1_golden.jpg"),
                 ("v_d_x+0 z+0.jpg", "glossy_L1_diff_x0.jpg"), ("v_d_x+10 z+0.jpg", "glossy_L1_diff_x10.jpg")):
    if (CACHE / src).is_file():
        (FIG / dst).write_bytes((CACHE / src).read_bytes())
