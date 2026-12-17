# CODE PLAN v1.3 (chờ duyệt – chưa sửa code)

> 14/12/2026. Điểm xuất phát: `cita-exp-v1.2` (`61b14e3`). Phục vụ `PLAN_v2.md`.
> Mỗi mục là một hoặc vài commit `[cita][v1.3][Kn] ...`, có test. Không tự push.
> Ước tính giờ là giờ làm của agent gồm test [GĐ]. Ưu tiên: **B** = bắt buộc, **N** = nên có, **T** = tùy chọn.
> Thứ tự làm đề xuất: K1 → K15 → K3 → K13 → K2 → K5 → K4 → K11 → K7a → K6 → K12 → (N) K14, K8, K7b, K9 → (T) K10.
> Mốc: K1, K15, K3, K13 xong trước tối 15/12 (cần cho chụp E0/E1); phần B còn lại trước tối 16/12.

## 0. Ràng buộc (giữ từ các đặc tả trước, §8.1)
- Không đọc/in/commit `.env*`. Không sửa `ai_module/**`, `client/**`, logic suy luận YOLO.
- `pbl_legacy` / P0 / C-A vẫn khớp `cita-baseline` (test hồi quy giữ nguyên).
- Mọi tính năng mới sau profile hoặc cờ; mặc định = hành vi cũ.
- Test không điều khiển phần cứng thật (FakeKit/FakeGPIO/FakeCamera).
- Python 3.11, không thêm thư viện trả phí (chỉ dùng numpy/scipy/OpenCV/scikit-image đang có).

## 1. Bảng tổng

| # | Mục | Phục vụ | Ưu tiên | Giờ |
|---|---|---|---|---|
| K1 | Chế độ không servo (Pi + server) | mọi thí nghiệm | B | 4 |
| K2 | M4-T / M5-T: khóa hướng cứng/mềm + kiểm định χ² + hiệp phương sai | E1 (H1b), ES | B | 8 |
| K3 | Đo độ lệch thật của cặp E3 bằng GT; schema `cita.pairs.v2` (`offset_type`, `surface`, …) | E3 | B | 4 |
| K4 | Đường chịu lệch theo (loại lệch × bề mặt), τ*, chỉ số đầu vào AI; `make_figures` | E3, E2 | B | 7 |
| K5 | Baseline Nishidate `PN` (+ `PN+`) | E3 (H3) | B | 3 |
| K6 | `guide_placement.py`, `run_replacement_trials.py`, `eval_replacement.py` | E2 | B | 8 |
| K7a | Bộ điều khiển 2 trục hình học (J từ golden, bỏ pha quay) | E2 nhánh c | B | 3 |
| K7b | Jacobian 2 trục thăm dò + rig ảo 2 trục có yaw đế | E2, kiểm tra | N | 5 |
| K8 | `bench_runtime.py` trên Pi 4 | E1, E3 (thời gian) | N | 3 |
| K9 | Mở rộng `synth.py`: gồ, khung, phản xạ gương; lệch tịnh tiến/quay | ES | N | 6 |
| K10 | Biến thể căn ảnh ORB/AKAZE trong P2 | E3 ablation | T | 2 |
| K11 | `freeze_data.py`, `freeze_results.py` | đóng băng | B | 3 |
| K12 | Tài liệu: RUNBOOK_v2, FREEZE_PROTOCOL, FRAMES_AND_UNITS (rig 2 trục), CHANGELOG, REPORT_AGENT | bàn giao | B | 3 |
| **K13** | **GT-A theo số bước slider** (hiệu chuẩn hướng trục trên E0, dùng trong `eval_pose`) | E1 (H1b), E0.5 | **B (mới)** | 4 |
| **K14** | **Cặp quay bán tổng hợp** H = K R K⁻¹ (có khử/tạo lại méo) | E3 (H2a) | **N (mới)** | 3 |
| **K15** | **`capture_session manual`**: chụp có nhắc người làm (xoay giá tranh, xoay chốt, đặt lại), ghi nhãn/ghi chú | E1, E2, E3 | **B (mới)** | 2 |

Tổng: B ≈ 49 giờ; N ≈ 17 giờ; T ≈ 2 giờ [GĐ]. Nếu thiếu thời gian: K7b, K9, K14, K8 lùi; danh sách tối thiểu của PLAN_v2 §8 vẫn đạt.

Thay đổi so với danh sách khởi đầu của đặc tả:
- Thêm K13 (GT-A): mô hình Fisher cho thấy bảng GT không đủ phân giải để chấm M4-T (PLAN_v2 §2 Q1).
- Thêm K14: lệch "chỉ quay" không tạo được bằng xoay giá tranh (PLAN_v2 §3.2).
- Thêm K15: E1/E2/E3 có nhiều bước thủ công cần ghi vào phiên chuẩn.
- Tách K7 thành K7a (B, cần cho E2c) và K7b (N).

## 2. Chi tiết từng mục

### K1 – Chế độ không servo (B, 4 giờ)
- **Mục đích:** D1. Không bao giờ phát PWM tới servo, kể cả về home lúc khởi động; ghi vào manifest/log.
- **File:**
  - `embed/device_agent/adapters/hardware_controller.py`: tham số `servo_enabled: bool = True`. Khi `False`: không tạo `ServoKit`, không `go_home()` trong `__init__`, `set_pan_tilt`/`approach_pan_tilt`/`release_servos`/`go_home` thành no-op có log `[SERVO] disabled`, `servo_command_log` rỗng, `current_yaw/pitch` giữ giá trị danh nghĩa.
  - `embed/device_agent/runtime/main_app.py`: `AppConfig.servo_enabled` đọc từ env `SERVO_ENABLED` (mặc định `1` = cũ). Khi tắt: bỏ qua `yaw_delta`/`pitch_delta` (cảnh báo nếu ≠ 0), ack thêm `servo_enabled: false`, `reset_position()` chỉ về home slider.
  - `embed/tools/capture_session.py`: cờ `--servo-disabled`; `Rig.goto()` không gọi `approach_pan_tilt`; từ chối `--pan/--tilt` ≠ 0 và `settle/repeat --axis pan|tilt` khi tắt; manifest `servo_enabled`; bảng kế hoạch không in dòng servo.
  - `server/app/experiments/profiles.py`: section mới `rig: {servo_enabled: true, active_axes: [x_mm, z_mm, yaw_deg, pitch_deg]}` (mặc định = cũ). Profile mới `rig2axis.yaml` (`servo_enabled: false`, `active_axes: [x_mm, z_mm]`).
  - `server/app/modules/artifact_pose/control.py`: khi `servo_enabled: false`, mọi `ActuatorCommand` có `yaw_delta = pitch_delta = 0` (assert), bỏ pha quay trong `FixedMappingController.step` (không đụng `legacy_step`).
- **Test nghiệm thu:**
  - FakeKit đếm lệnh: khởi tạo `HardwareController(servo_enabled=False, kit=FakeKit())` → 0 lệnh; `capture_session --dry-run --servo-disabled grid --x -10,0,10 --z 0` → 0 lệnh servo; manifest có `servo_enabled: false`.
  - `--servo-disabled grid --pan 2` → mã thoát khác 0, thông báo rõ.
  - Hồi quy `pbl_legacy` không đổi.

### K2 – M4-T / M5-T (B, 8 giờ)
- **Mục đích:** H1b; ES.
- **Thiết kế:**
  - `profiles.PoseSection`: thêm `method` ∈ {…, `M4-T`, `M5-T`} (hoặc `orientation_lock` trên M4/M5) và section `orientation_lock: {mode: none|hard|soft, sigma_deg: 0.05, ref: golden|session_first, test: chi2|none, alpha: 0.01}`.
  - `solver.py`: `refine_pose_blocks(..., fixed_R=None, rot_prior=None)`.
    - Cứng: tham số chỉ t (3), R = R_ref; khởi tạo t từ tâm camera của nghiệm 6 bậc tự do (t = −R_ref·C).
    - Mềm: thêm 3 phần dư prior r_p = log(R R_refᵀ)/σ_R (rad) vào `stacked_residual`.
  - `methods.py`: `_hybrid_locked(...)`: chạy M4 (6 bậc tự do) trước, rồi bản khóa; **kiểm định**: cứng – Δcost = cost_khóa − cost_6dof (đã làm trắng) > χ²₃(1−α) → bác khóa; mềm – ‖log(R̂ R_refᵀ)‖/σ_R > √χ²₃(1−α) → bác. Bị bác thì trả kết quả 6 bậc tự do, status `accepted_lock_rejected`, `extra.lock_test`.
  - `covariance.py`: hiệp phương sai cho tham số rút gọn (cứng: 3×3; mềm: thêm hàng prior vào J).
  - `ref: session_first`: R_ref = hướng M5 trên k khung đầu của phiên (cho E2; phân tích phụ).
  - Registry + profile `M4-T.yaml`, `M4-T-hard.yaml`, `M5-T.yaml`; `replay_pose`, `eval_pose` (họ so sánh định trước mới: `M4-M3, M4-M1, M4-T-M4, M4-M2`; họ phụ), `make_tables` (`E1_ORDER`).
- **Test:** tổng hợp (`synth.py`): vị trí chỉ tịnh tiến → e_t(M4-T) < e_t(M4) trên ≥ 80% vị trí; vị trí quay 2° → kiểm định bác khóa; mềm với σ_R → 0 khớp cứng, σ_R lớn khớp 6 bậc tự do (sai khác < 1e-6); Monte Carlo độ phủ 2σ ∈ [0,9; 1,0] cho bản cứng khi nhiễu đúng mô hình.

### K3 – Độ lệch thật của cặp E3 (B, 4 giờ)
- **Mục đích:** E3 đường chịu lệch theo độ lệch **đo được**, không khai báo tay.
- **Thiết kế:** `tools/experiments/measure_pair_offsets.py`:
  - GT-B (bảng) cho mọi cặp; GT-A cho cặp `translation` (nếu có `gt_odometry.yaml`); bán tổng hợp lấy từ metadata K14.
  - Ghi vào `pairs.json` (schema `cita.pairs.v2`): `offset_type` ∈ {none, translation, rotation, rotation_synth, replacement}, `offset_t_mm` [x, y, z] + `offset_t_norm_mm`, `offset_R_deg` [x, y, z] + `offset_R_norm_deg`, `gt_source`, `surface` ∈ {matte, glossy, relief, framed}, `stage`, `lighting`, `print_id`. Đọc được v1.
  - Cảnh báo khi cặp `rotation` (vật lý) có dịch dư > 2 mm [MT] (chốt chưa đúng tâm chiếu).
- **Test:** cặp tổng hợp có pose biết trước → sai số offset < 0,1 mm / 0,01°; v1 vẫn chạy `eval_change`.

### K4 – Đường chịu lệch + đầu vào AI + hình (B, 7 giờ)
- **Mục đích:** E3 (H2a, H2b), E2.
- **Thiết kế:**
  - `eval_change.py`: nhóm theo (`offset_type`, `surface`, `lighting`); mức lệch theo giá trị đo; FAR (Wilson CI), `image_score` (trung vị + CI bootstrap theo `print_id`), recall vùng, **recall vùng ứng viên** (hư hại có ≥ 1 vùng phủ, cùng luật khớp) và **số ứng viên/ảnh**; τ*_t theo định nghĩa PLAN_v2 §4 E3 (nội suy log tuyến tính + CI bootstrap); TOST cho H2a; hiệu độ dốc cho H2b.
  - Chỉ số đầu vào AI tách khối riêng `ai_input_quality`, không lẫn chỉ số YOLO.
  - `make_tables.py`: bảng E3 thêm cột recall ứng viên, ứng viên/ảnh, thời gian; bảng E3-tol (τ*_t theo bề mặt).
  - **`make_figures.py`** (mới): F2 (E1), F3 (đường chịu lệch), F4 (E2) từ file eval; matplotlib nếu có trong môi trường, nếu không thì xuất CSV + script vẽ (không thêm phụ thuộc bắt buộc).
- **Test:** dữ liệu giả có quan hệ biết trước (FAR tăng theo dịch, phẳng theo quay) → TOST/độ dốc đúng chiều; snapshot bảng mới.

### K5 – Baseline Nishidate `PN` (B, 3 giờ)
- **Mục đích:** H3 (baseline ngoài).
- **Thiết kế:** `change_detection/pipelines.py` thêm `PN`: Lab + CLAHE cả hai ảnh (`photometric clahe_lab` đã có) → ECC `MOTION_HOMOGRAPHY` khởi tạo đơn vị, đa mức → |ΔL| → làm mờ → ngưỡng τ_PN (chọn trên val) → mở hình thái → diện tích tối thiểu mm². `PN+`: ECC khởi tạo từ SIFT-RANSAC (mở rộng của nhóm, ablation). Profile `PN.yaml`, `PN+.yaml`; registry; `calibrate_thresholds` chấp nhận PN.
  - Docstring + bảng ghi "our reimplementation"; liệt kê giả định (tham số CLAHE, kiểu ngưỡng) vì chưa đọc toàn văn.
- **Test:** cặp tổng hợp lệch nhỏ (≤ 10 px) → PN căn được và phát hiện hư hại; lệch lớn → PN báo ECC thất bại (đúng bản chất camera cố định), PN+ căn được.

### K6 – Công cụ E2 (B, 8 giờ)
- **Mục đích:** E2 tuần tự (a → b → c).
- **Thiết kế:**
  - `tools/experiments/guide_placement.py`: từ 1–3 ảnh + golden → pose (M5, 6 bậc tự do) → hướng dẫn theo ngôn ngữ rig: "xoay đế 1,2° sang trái (theo chiều kim đồng hồ nhìn từ trên)", "dời đế 8 mm sang phải", "đẩy vào 5 mm", "độ cao lệch 3 mm: kiểm tra mặt đỡ" (Y chỉ cảnh báo). Ngưỡng dừng hướng dẫn: |yaw| < 0,5°, |X|, |Z| < nửa hành trình slider dự trữ [MT]. In tiếng Việt, ghi JSON.
  - `tools/experiments/run_replacement_trials.py`: đọc danh sách lệch ban đầu có seed; với mỗi lần: nhắc người làm (a), chụp, đo GT-B; chạy hướng dẫn (b) ≤ 3 vòng; gọi bộ điều khiển 2 trục (c) qua đường server có sẵn (`start-alignment` với nhánh `C-2A`), chụp cuối; ghi log `E2r` và cặp ảnh `replacement` cho E3.
  - `tools/experiments/eval_replacement.py`: lệch còn lại theo bước, tỉ lệ trong τ*_t, McNemar/dấu chính xác + Wilcoxon (Holm), thời gian, số lệnh.
- **Test:** chế độ `--virtual` với rig ảo 2 trục (K7b) hoặc mô hình đơn giản (đế dịch + yaw) → luồng a/b/c chạy hết, log đủ trường; `--dry-run` không động phần cứng.

### K7a – Điều khiển 2 trục hình học (B, 3 giờ)
- **Mục đích:** E2 nhánh c.
- **Thiết kế:** `control.py` thêm `TwoAxisController`: D = [a_x a_z] (hướng trục slider trong hệ camera, lấy từ golden: a_x từ `commanded_epipolar`, a_z từ một khung thăm dò Z lúc tạo golden hoặc từ E0); lệnh u = −(DᵀD)⁻¹Dᵀ·d, với d = ΔR·(−c) là dịch cần thiết biểu diễn trong hệ camera hiện tại; phần dư vuông góc (chủ yếu Y) báo `uncontrollable_residual_mm`; không có pha quay. Profile `C-2A.yaml` (`rig.servo_enabled: false`).
- **Test:** rig ảo/mô hình với đế yaw 10°, lệch (20, 0, 15) mm → hội tụ ≤ 3 vòng tới < 1 mm khi nhiễu 0,3 mm.

### K7b – Jacobian 2 trục + rig ảo 2 trục (N, 5 giờ)
- `JacobianController` với `active_axes: [x_mm, z_mm]` (thăm dò 2 hướng, u = −(DᵀD)⁻¹Dᵀc); `virtual_rig` thêm chế độ không servo + yaw đế quanh điểm tùy ý; preset `replacement`.
- **Test:** như K7a; so K7a vs K7b trên 50 lần mô phỏng.

### K8 – `bench_runtime.py` trên Pi 4 (N, 3 giờ)
- Đo thời gian từng phương pháp pose (M1–M5, M4-T) và pipeline tới `AIInputPackage` (P0, P2, PN) ở 3840×2160, lặp 10 lần, báo trung vị/p95, CPU, RAM; ghi phiên bản thư viện. Chạy được trên Linux x86 (để thử) và Pi (thật).

### K9 – Mở rộng dữ liệu tổng hợp (N, 6 giờ)
- `synth.py`: bản đồ độ cao (gồ), khung nổi che mép, vệt phản xạ Phong theo vị trí đèn/camera; render bằng tia cắt mặt phẳng + hiệu chỉnh thị sai (lặp điểm bất động) ở độ phân giải thấp; `make_change_pairs` nhận `offset_type`, `surface`.
- **Test:** quay thuần → ảnh lệch khớp K R K⁻¹ (sai < 0,5 mức xám trung bình); dịch với gồ 0 → khớp homography mặt phẳng.

### K10 – ORB/AKAZE trong P2 (T, 2 giờ)
- `registration.roi_homography(..., features=sift|orb|akaze)`; profile ablation.

### K11 – Công cụ đóng băng (B, 3 giờ)
- `tools/experiments/freeze_data.py`: quét phiên, kiểm sha256 từng ảnh so với manifest, sinh `DATA_MANIFEST.json` (sha256 các manifest, danh sách `excluded` + lý do), chế độ `--verify`.
- `tools/experiments/freeze_results.py`: `RESULTS_MANIFEST.json` cho `results/` (sha256, commit, profile_hash từ log), `--verify`.
- **Test:** sửa 1 byte ảnh → `--verify` báo lỗi; thêm phiên mới sau đóng băng → báo.

### K12 – Tài liệu (B, 3 giờ)
- `RUNBOOK_v2.md` (lệnh từng bước + checklist trước phiên), `FREEZE_PROTOCOL.md` (PLAN_v2 §7.4), `FRAMES_AND_UNITS.md` (rig 2 trục, trục Z theo E0.4, quy ước offset), `CHANGELOG_CITA.md` (`cita-exp-v1.3`), `REPORT_AGENT.md` mục "Đợt v1.3".

### K13 – GT-A theo số bước slider (B, 4 giờ)
- **Mục đích:** H1b, E0.5 (đối chiếu GT-A/GT-B).
- **Thiết kế:**
  - `tools/experiments/fit_gt_odometry.py`: từ phiên E0.6 (lưới X, Z có GT-B), ước lượng a_x, a_z (và hệ số thang) bằng bình phương tối thiểu bền vững → `configs/gt_odometry.yaml` (kèm sha256 phiên nguồn, phần dư RMS, CI).
  - `eval_pose.py`: `--gt odometry|board|both`; với `odometry`, GT của vị trí = x_cmd·a_x + z_cmd·a_z (quay = 0), chỉ áp dụng vị trí chỉ tịnh tiến; báo "sàn GT" (phần dư E0.5) trong `eval.json`.
  - Từ chối file `gt_odometry.yaml` ước lượng từ phiên có trong tập đánh giá (chống rò rỉ).
- **Test:** tổng hợp có trục lệch 5°, sai thang 0,5% → ước lượng đúng < 0,1°, < 0,05%; `eval_pose --gt both` chạy hết.

### K14 – Cặp quay bán tổng hợp (N, 3 giờ)
- `tools/experiments/make_rotation_pairs.py`: với mỗi ảnh lệch 0 → ảnh mới = remap qua: khử méo → H = K R K⁻¹ → tạo lại méo; R từ danh sách (yaw/pitch 0,5–4°); ghi `offset_type: rotation_synth`, R thật, sha256 ảnh nguồn.
- **Test:** đảo ngược (−R) khôi phục ảnh gốc trong vùng hợp lệ (PSNR > 35 dB); P2 trên cặp không đổi bán tổng hợp có `roi_afd_px` < 0,5.

### K15 – `capture_session manual` (B, 2 giờ)
- Lệnh con `manual --label <tên> --frames k --prompt "<việc cần làm>"`: in hướng dẫn, chờ Enter (hoặc `--yes`), chụp k khung, ghi `role: manual`, nhãn, ghi chú, người làm, thời gian vào manifest. Không di chuyển phần cứng. Dùng cho: xoay giá tranh (E1), xoay chốt (E3), các bước E2.
- **Test:** dry-run với stdin giả; manifest có trường mới.

## 3. Nghiệm thu chung (§8.2) và vòng ổn định (§8.3)
- `pytest -q` xanh trên Linux (cloud, lock file) **3 lần** và trên Windows của nhóm **3 lần**, không test chập chờn. (Agent chỉ chạy được Linux; Windows do nhóm chạy và ghi vào REPORT_AGENT.)
- `python -m compileall -q app ../embed ../ai_module` sạch.
- Smoke offline trên dữ liệu tổng hợp:
  - E1: `make_synthetic_session pose` → `fit_gt_odometry` → `e0_noise` → `replay_pose` M1, M2, M3, M4, M4-T, M5 → `eval_pose --gt both` → `make_tables` + `make_figures`;
  - E2: `run_replacement_trials --virtual` (a/b/c) → `eval_replacement`;
  - E3: cặp tổng hợp đủ `offset_type` và `surface` (+ `make_rotation_pairs`) → `measure_pair_offsets` → `calibrate_thresholds` (val) → `replay_change` P0, P1, P2, PN → `eval_change` → `make_tables` + `make_figures`;
  - `freeze_data`/`freeze_results` + `--verify`.
- `capture_session --dry-run --servo-disabled` với mọi lệnh con: 0 lệnh servo (FakeKit).
- Hồi quy: `pbl_legacy`/P0/C-A khớp `expected_baseline`.
- Lặp tới khi 2 vòng liên tiếp đều đạt → tag `cita-exp-v1.3`, cập nhật REPORT_AGENT "Đợt v1.3".

## 4. Rủi ro code
- M4-T trên Pi chậm (chạy cả 6 bậc tự do và bản khóa) → K8 đo; nếu chậm, bản khóa khởi tạo từ M4 nên chỉ thêm ~1 lần tối ưu.
- Đường server cho E2c phức tạp → K6 có chế độ đồng bộ trên máy phân tích (chụp qua `capture_session`, ước lượng tại chỗ, gửi lệnh slider) nếu đường server gặp lỗi.
- `make_figures` cần matplotlib: nếu môi trường không có, xuất CSV + script; không thêm vào `requirements.txt` của server.
