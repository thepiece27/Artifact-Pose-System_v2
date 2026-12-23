# `server/configs/rig/` – cấu hình của rig

- Thư mục này chứa các thông số **đo trên rig cụ thể** (dữ liệu E0). Profile phương pháp vẫn ở `configs/profiles/` (CODE_PLAN_v1.4 §2, mục S4).
- Hiện chưa có file nào. Một file chỉ xuất hiện khi công cụ tương ứng chạy trên dữ liệu E0 thật; không tạo file rỗng.

| File | Sinh bởi | Dùng bởi | Ghi chú |
|---|---|---|---|
| `gt_odometry.yaml` | `tools/experiments/fit_gt_odometry.py` (K13), từ phiên E0.6 | `eval_pose.py --gt odometry\|both` (GT-A); bộ điều khiển 2 trục (K7a) | Đây là đường dẫn mặc định của K13; đổi được bằng tham số dòng lệnh. File bị từ chối nếu được ước lượng từ phiên thuộc tập đánh giá. Khóa trong tag `cita-params-v2.1` |
| `slider_scale_caliper.yaml` | người đo điền, theo mẫu `slider_scale_caliper.example.yaml` (giao thức v2.3) | `measure_pair_offsets.py --gt-odometry` | Chưa đo thì không có file này; không điền 1.0. Mẫu chỉ có `null` |

- `noise_model*.yaml` (E0.2–E0.3, `e0_noise.py`) **vẫn nằm ở `server/configs/`**:
  - profile `M4`, `M4-jitter`, `proposed` trỏ tới `configs/noise_model.yaml` và `configs/noise_model_jitter.yaml`;
  - `profile_hash` của các profile này không được đổi (test C0, H4).
