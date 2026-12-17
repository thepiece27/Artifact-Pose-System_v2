**E3 – phát hiện thay đổi. FAR_out = tỉ lệ ảnh có vùng ngoài mọi hộp GT, trên mọi cặp; recall ứng viên và ứng viên/ảnh = chất lượng đầu vào AI (không tính cho P3v, P4); P3 = vùng SSIM; P3v = vùng SSIM được YOLO xác nhận**

| Pipeline | FAR cặp không đổi (%) [CI Wilson] | FAR_out (%) | AUC mức ảnh | F1 vùng | Recall vùng nhỏ < 5 mm | Recall ứng viên | Ứng viên/ảnh | Macro-F1 lớp | Thời gian (ms) |
|---|---|---|---|---|---|---|---|---|---|
| P0 | 18.0 [10.0, 31.0] | 44.0 | 0.811 | 0.469 | 0.000 | 0.550 | 6.10 | — | 35 |
| P2 | 5.0 [2.0, 14.0] | 12.0 | 0.931 | 0.820 | 0.611 | 0.912 | 2.35 | — | 88 |
| P3v | 2.0 [0.0, 9.0] | 5.0 | 0.948 | 0.837 | 0.500 | — | — | 0.688 | 310 |
| P4 | 4.0 [1.0, 13.0] | 9.0 | 0.962 | 0.861 | 0.611 | — | — | 0.702 | 240 |
| PN | 15.0 [7.0, 29.0] | 31.0 | 0.844 | 0.611 | 0.400 | 0.800 | 3.00 | — | 61 |

**E3 – ngưỡng chịu lệch tịnh tiến τ*_t (FAR_out ≤ FAR_out,0 + biên và recall ứng viên ≥ recall_0 − biên; CI bootstrap phân tầng bản in → cặp; > = chưa cắt trong dải đo, < = cắt trước mức nhỏ nhất)**

| Pipeline | Bề mặt | Ánh sáng | Số bản in | τ*_t (mm) [CI], biên 5 điểm % | Biên 2 điểm % | Biên 10 điểm % | Tiêu chí ràng buộc |
|---|---|---|---|---|---|---|---|
| P2 | matte | L1 | 2 | > 20.00 [14.20, 20.00] | 14.20 | > 20.00 | — |
| P2 | glossy | L1 | 2 | 7.12 [5.00, 9.80] | 5.50 | 12.40 | FAR_out |
| PN | glossy | L1 | 2 | 4.10 [2.60, 6.00] | < 2.00 | 6.20 | FAR_out |
