"""Agreement of the two damage annotators (compare_labels.py), through the command line as in RUNBOOK 4.4."""
import csv
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "tools" / "experiments" / "compare_labels.py"
HEAD = "x1,y1,x2,y2,type,size_mm\n"


def test_mean_iou_and_unmatched_boxes(tmp_path):
    # identical box; shifted by half its width (IoU 1/3); small box inside a large one (IoU 0.04, centre rule); two lone boxes
    one = "0,0,10,10,scratch,3\n100,0,120,10,stain,5\n200,0,300,100,stain,9\n500,500,510,510,scratch,2\n"
    two = "240,40,260,60,stain,4\n0,0,10,10,scratch,3\n110,0,130,10,stain,5\n700,0,710,10,scratch,2\n"
    for name, first, second in (("P021", one, two), ("P022", two, one), ("P101", one, "")):
        (tmp_path / f"{name}_nguoi1.csv").write_text(HEAD + first, encoding="utf-8-sig")      # Excel writes a BOM
        (tmp_path / f"{name}_nguoi2.csv").write_text(HEAD + second, encoding="utf-8")
    out = tmp_path / "res" / "agreement.csv"
    subprocess.run([sys.executable, str(TOOL), str(tmp_path / "P*_nguoi1.csv"), "--out", str(out)], check=True)
    r = {x["print_id"]: x for x in csv.DictReader(out.open(encoding="utf-8"))}
    assert list(r) == ["P021", "P022", "P101"]
    for name in ("P021", "P022"):                                                             # same result when swapped
        assert (r[name]["matched"], r[name]["unmatched"], r[name]["f1"]) == ("3", "2", "0.75")
        assert float(r[name]["mean_iou"]) == round((1 + 1 / 3 + 0.04) / 3, 3)
    assert (r["P021"]["only_nguoi1_lines"], r["P021"]["only_nguoi2_lines"]) == ("[5]", "[5]")
    assert (r["P101"]["matched"], r["P101"]["unmatched"], r["P101"]["mean_iou"]) == ("0", "4", "")
