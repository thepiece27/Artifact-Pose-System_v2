**E3 – change detection. FAR_out = share of images with a region outside every GT box, over all pairs; candidate recall and candidates/image = AI-input quality (not for P3v, P4); P3 = SSIM regions; P3v = SSIM regions confirmed by YOLO**

| Pipeline | FAR unchanged pairs (%) [Wilson CI] | FAR_out (%) | Image AUC | Region F1 | Recall small < 5 mm | Candidate recall | Candidates/image | Class macro-F1 | Time (ms) |
|---|---|---|---|---|---|---|---|---|---|
| P0 | 18.0 [10.0, 31.0] | 44.0 | 0.811 | 0.469 | 0.000 | 0.550 | 6.10 | — | 35 |
| P2 | 5.0 [2.0, 14.0] | 12.0 | 0.931 | 0.820 | 0.611 | 0.912 | 2.35 | — | 88 |
| P3v | 2.0 [0.0, 9.0] | 5.0 | 0.948 | 0.837 | 0.500 | — | — | 0.688 | 310 |
| P4 | 4.0 [1.0, 13.0] | 9.0 | 0.962 | 0.861 | 0.611 | — | — | 0.702 | 240 |
| PN | 15.0 [7.0, 29.0] | 31.0 | 0.844 | 0.611 | 0.400 | 0.800 | 3.00 | — | 61 |

**E3 – translation tolerance τ*_t (FAR_out ≤ FAR_out,0 + margin and candidate recall ≥ recall_0 − margin; stratified bootstrap CI print → pair; > = no crossing in the measured range, < = crossing before the smallest level)**

| Pipeline | Surface | Lighting | Prints | τ*_t (mm) [CI], margin 5 pp | Margin 2 pp | Margin 10 pp | Binding criterion |
|---|---|---|---|---|---|---|---|
| P2 | matte | L1 | 2 | > 20.00 [14.20, 20.00] | 14.20 | > 20.00 | — |
| P2 | glossy | L1 | 2 | 7.12 [5.00, 9.80] | 5.50 | 12.40 | FAR_out |
| PN | glossy | L1 | 2 | 4.10 [2.60, 6.00] | < 2.00 | 6.20 | FAR_out |
