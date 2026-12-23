#!/usr/bin/env python3
"""Two annotators, one print each: mean IoU of the matched damage boxes, number of boxes only one of them drew.

    python tools/experiments/compare_labels.py "data/E3/label/P*_nguoi1.csv" --out results/E3/label_agreement.csv

<print>_nguoi2.csv lies next to <print>_nguoi1.csv (x1,y1,x2,y2,type,size_mm, golden pixels). Matched = the match rule
of the evaluation (PLAN 18.2) in either direction, one to one, highest IoU first.
"""
import csv
import sys
from pathlib import Path

from _common import expand
from eval_change import iou, is_match


def compare(file1, file2) -> dict:
    a, b = ([[float(r[k]) for k in ("x1", "y1", "x2", "y2")] for r in csv.DictReader(
        Path(f).read_text(encoding="utf-8-sig").splitlines())] for f in (file1, file2))
    left1, left2, ious = set(range(len(a))), set(range(len(b))), []
    for v, i, j in sorted(((iou(p, q), i, j) for i, p in enumerate(a) for j, q in enumerate(b)
                           if is_match(p, q) or is_match(q, p)), reverse=True):
        if i in left1 and j in left2:
            left1.remove(i), left2.remove(j), ious.append(v)
    return {"print_id": Path(file1).name.removesuffix("_nguoi1.csv"), "n1": len(a), "n2": len(b), "matched": len(ious),
            "mean_iou": round(sum(ious) / len(ious), 3) if ious else None, "unmatched": len(left1) + len(left2),
            "f1": round(2 * len(ious) / (len(a) + len(b)), 3) if a or b else None,
            "only_nguoi1_lines": [i + 2 for i in sorted(left1)], "only_nguoi2_lines": [j + 2 for j in sorted(left2)]}


if __name__ == "__main__":
    pattern, out = sys.argv[1], Path(sys.argv[sys.argv.index("--out") + 1])
    rows = [compare(f, f.replace("_nguoi1.csv", "_nguoi2.csv")) for f in expand([pattern])]
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader(), w.writerows(rows)
    print(*rows, sep="\n")
