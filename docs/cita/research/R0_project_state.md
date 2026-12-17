# R0 – Hiện trạng dự án (Đợt 0)

> Ngày 14/12/2026. Repo `thepiece27/Artifact-Pose-System_v2`, nhánh `cita/experiment-ready`, HEAD `61b14e3` = tag `cita-exp-v1.2`.
> Đặc tả: `AGENT_PROMPT_CITA2027_research_plan_v2.md` (bản 2.0, 14/12/2026).
> Ghi chú dạng gạch đầu dòng, không phải văn bản cho paper.

## 0. Đã đọc gì, đã chạy gì

- `docs/cita/*`: `EXPERIMENT_CODE_GUIDE`, `REPORT_AGENT` (gồm mục "Đợt v1.2"), `CHANGELOG_CITA`, `FRAMES_AND_UNITS`, `CODE_MAP`.
- `docs/cita/plan/` **không có trong repo**. Đã đọc các file tương ứng từ Project claude.ai:
  - `CITA2027_Ke_hoach_Phan1.md`, `CITA2027_Ke_hoach_Phan2.md` (kế hoạch v1.0);
  - `CITA2027_Agent_prompt_v1.2.md`, `CITA2027_Agent_prompt_sua_code.md`;
  - báo cáo PBL5 (bản markdown, phần chữ).
- Code: `server/app/modules/{artifact_pose,change_detection,ground_truth,sim}`, `server/app/experiments/*`, `server/tools/experiments/*`, `server/configs/profiles/*`, `embed/tools/capture_session.py`, `embed/device_agent/{adapters,runtime}`, `server/tests/synth.py`.
- **Không mở** `server/.env`, `server/.env.docker`, `embed/device_agent/.env`.
- Kiểm tra trên Linux (cloud, Python 3.11.18, cài từ `requirements-lock.txt`; OpenCV 4.14.0, numpy 2.4.6, scipy 1.17.1, scikit-image 0.26.0):
  - `pytest -q` (thư mục `server/`): **170 passed, 1 skipped**, 104 s. Test bị bỏ qua là test parity g2o (không build module native), giống REPORT_AGENT §10.4.
  - `python -m compileall -q app ../embed ../ai_module`: sạch.
  - Chưa chạy trên Windows (không có máy Windows trong phiên này).

## 1. Hiện trạng code (`cita-exp-v1.2`)

### 1.1 Hạ tầng thí nghiệm (dùng được ngay)
- Profile YAML có `extends`, kiểm kiểu chặt, `profile_hash` (`app/experiments/profiles.py`); registry nhánh (`registry.py`).
- Log JSONL `cita.trial.v1`: commit, cờ dirty, profile_hash, seed, phiên bản thư viện, sha256 ảnh vào (`trial_log.py`).
- Phiên chụp `cita.session.v1` (`session.py`), replay offline, công cụ đánh giá và `make_tables` (md + tex, vi/en, có test snapshot).
- Thống kê (`stats.py`): bootstrap cụm hai tầng, Friedman, Wilcoxon + Holm trên so sánh định trước, McNemar, ROC.
- Các tag `cita-baseline`, `cita-freezeA/B/C`, `cita-exp-v1.0/1.1/1.2` **đã có trên GitHub** (kiểm bằng `git ls-remote`, 14/12). Mục §10.5.1 của REPORT_AGENT đã lỗi thời.

### 1.2 Ước lượng pose
- M1 (Diamond, IPPE_SQUARE + kiểm tra nhập nhằng), M2 (kiểu Hung: ORB+QuadTree, ratio 0,6, stereo 100 mm ra lệnh, EPnP-RANSAC + tối ưu pose-only có Huber, 848×480 hoặc full-res), M3 (trọng số PBL), M4 (σ từ VCE + hiệp phương sai), M5 (M4 gộp 3 khung, xếp chồng phần dư), M4-jitter (ablation).
- Nguồn golden: `diamond` / `commanded` / `commanded_epipolar` + công cụ `e0_stereo_check`.
- Hiệp phương sai bậc nhất (a priori, a posteriori) lan truyền sang tâm camera và góc (`covariance.py`).
- Solver `refine_pose_blocks` (scipy) tham số hóa **6 bậc tự do** (rvec, tvec); chưa có chế độ khóa hướng.
- M2 khác bài gốc ở chỗ: không dùng g2o (scipy), tam giác hóa bằng `geometry.triangulate` thay cho module native (REPORT_AGENT §4).

### 1.3 Phát hiện thay đổi và đầu vào AI
- P0 (code PBL nguyên văn, giữ lỗi tọa độ crop), P1 (P0 + ROI), P2 (homography trong ROI + ECC + `gain_offset` + SSIM chuẩn + ngưỡng cố định chọn trên val + diện tích tối thiểu theo mm²).
- P3, P3v, P4 dùng YOLO → **thuộc thành viên AI**, giữ nguyên.
- `photometric.normalize` đã có chế độ `clahe_lab` (ghi chú "Nishidate et al. 2023") nhưng **chưa có pipeline nào dùng**.
- `registration.py`: SIFT (ratio 0,65) + RANSAC; ROI-AFD; ECC đa mức. Chưa có ORB/AKAZE.
- `AIInputPackage` (`cita.ai_input.v1`): vùng SSIM trong hệ ảnh golden + crop chặt/rộng từ ảnh đã căn.
- `eval_change`: FAR cặp không đổi, AUC, P/R/F1 vùng (IoU ≥ 0,25 hoặc tâm trong hộp), recall theo cỡ (< 5 / 5–15 / > 15 mm), đường theo `offset_mm` và `offset_deg` (giá trị **khai báo tay** trong `pairs.json`).
- `calibrate_thresholds`: chỉ nhận split `val`, cảnh báo khi số cặp không đổi < 1/FAR.

### 1.4 GT và mô phỏng
- GT bảng ChArUco 5×7 (30/22 mm, DICT_5X5_100), IPPE + LM, `board_mask` loại vùng bảng khỏi đặc trưng của mọi phương pháp (`reference_board.py`).
- `tests/synth.py`: cảnh **phẳng** render bằng homography (không méo ống kính, không thị sai, không phản xạ gương), có Diamond, bảng, hư hại giả, vật gây nhiễu.
- Rig ảo 4 trục (`sim/virtual_rig.py`): lệch trục slider, tâm quay servo lệch, rơ, vùng chết, lượng tử PWM, nhiễu đo.

### 1.5 Phía Pi
- `capture_session.py`: `burst`, `settle`, `repeat`, `grid`, `stereo`, `awb`; `--dry-run`, kiểm tra vùng di chuyển, thời gian, dung lượng; `ManualCameraSession` (AE/AWB tắt, `LensPosition` cố định).
- Calibration: `camera_params_lens_1.5.yaml`, 3840×2160, fx ≈ 2922 px, RMS 0,713 px (bảng 11×8, ô 40 mm).
- Quy đổi hữu ích (ở 65 cm): 1 mm trên tranh ≈ 4,5 px; quay 1° quanh tâm camera dịch ảnh ≈ 51 px ≈ dịch ngang 11 mm.

## 2. Dùng lại được nguyên trạng cho hướng 2 trục

| Thành phần | Dùng cho | Ghi chú |
|---|---|---|
| Profile, registry, logger, session, `make_tables`, `stats` | mọi thí nghiệm | |
| M1, M2, M2-full, M3, M4, M5, M4-jitter, `commanded_epipolar`, `e0_stereo_check` | E1 | Golden stereo vẫn chụp bằng slider X 100 mm, không cần servo |
| `e0_noise` (VCE), `e0_settle --axis x/z`, `e0_repeat` | E0.2–E0.4 | `e0_repeat --mode response --axis x` đã báo cả `rx/ry/rz` theo vị trí → **dùng được cho E0.6** (độ lắc xe trượt), chỉ thiếu bản tóm tắt độ dốc °/mm |
| `capture_session repeat/settle --axis pan` | E0.7 (servo) | Chạy **trước** K1 trên code v1.2 |
| GT bảng + `board_mask` | E0.5, E1, E2, E3 | |
| `replay_pose`, `eval_pose` | E1 | Cần đăng ký M4-T (K2) |
| P0, P1, P2, `calibrate_thresholds`, `replay_change`, `define_roi`, `AIInputPackage` | E3 | |
| `photometric clahe_lab`, ECC trong `registration.py` | baseline Nishidate (K5) | Chỉ cần ráp thành pipeline |
| `tests/synth.py` | ES | Cần mở rộng (K9) cho thị sai và phản xạ |

## 3. Phải đổi (đầu vào cho CODE_PLAN_v1.3)

1. **Servo vẫn bị ra lệnh ở nhiều chỗ, kể cả khi không di chuyển pan/tilt:**
   - `HardwareController.__init__` khởi tạo `ServoKit` và gọi `go_home()` vô điều kiện → nếu tháo PCA9685, agent không khởi động được; nếu còn PCA9685, servo nhận PWM mỗi lần khởi động.
   - `capture_session.Rig.goto()` luôn gọi `approach_pan_tilt(...)`, kể cả khi pan = tilt = 0.
   - `main_app.py`: `reset_position()` khi capture (về home), `go_home()` trong luồng stereo, `approach_pan_tilt` trong `_handle_compound_move`.
   - Server: `FixedMappingController`, `JacobianController` (`AXES` 4 trục), `inspection_service` (vòng cũ) đều sinh `yaw_delta`/`pitch_delta`.
   → K1 (chế độ không servo, ở cả Pi và server).
2. **Solver chỉ có 6 bậc tự do** → K2 (M4-T/M5-T: khóa hướng cứng 3 tham số, hoặc prior hướng mềm; hiệp phương sai tương ứng).
3. **E3: độ lệch của cặp ảnh đang khai báo tay** (`offset_mm`, `offset_deg`); không phân biệt tịnh tiến/quay; không có loại bề mặt → K3, K4.
4. **Chưa có chỉ số chất lượng đầu vào AI** (recall vùng ứng viên, số ứng viên/ảnh) tách khỏi chỉ số YOLO → K4.
5. **Chưa có pipeline baseline Nishidate** → K5.
6. **Chưa có công cụ cho E2 "đặt lại thiết bị"** (hướng dẫn đặt máy, ghi lệch trước/sau, nhánh a/b/c) → K6. `run_reloc_trials` hiện tại mô hình hóa nhiễu do rig tự tạo và vòng điều khiển 4 trục, không khớp kịch bản mới.
7. **Bộ điều khiển và rig ảo 4 trục** → K7 (2 trục, bỏ pha quay).
8. **Chưa có đo thời gian chạy trên Pi 4** → K8.
9. **Dữ liệu tổng hợp chỉ có cảnh phẳng Lambert** → không kiểm được H2 (thị sai, phản xạ gương) → K9.
10. **Chưa có công cụ đóng băng dữ liệu/kết quả** (manifest sha256 tổng, kiểm tính toàn vẹn) → K11.
11. Tài liệu: `FRAMES_AND_UNITS` §5 còn ghi trục Z "CHƯA XÁC MINH"; đặc tả v2 chốt Z vuông góc mặt tranh. Cần E0.4 xác nhận rồi ghi lại → K12.

## 4. Phát hiện cần nhóm biết ngay

1. **Repo là public** (công cụ add_repo báo "public repository") và đang track `server/.env`, `server/.env.docker`, `embed/device_agent/.env` (REPORT_AGENT §8 đã cảnh báo). Agent không mở các file này. Khuyến nghị: đổi mọi khóa/mật khẩu ngay; `git rm --cached`; nếu cần, dọn lịch sử có phối hợp.
2. **Repo public và có tên thành viên trong tài liệu** → nếu CITA review ẩn danh, không đặt link repo này vào bản nộp (xem R3).
3. **Kế hoạch v1.0 và đặc tả v2 nói "xoay giá tranh" để tạo lệch quay** (E1, E3). Xoay giá tranh quanh trục của nó **không** phải phép quay thuần của camera: so với tranh, camera vừa quay vừa dịch trên cung tròn bán kính ~650 mm (2° ⇒ dịch ≈ 23 mm), và hướng đèn so với mặt tranh cũng đổi. Dùng được cho E1 (pose có quay, GT đo được), **không dùng được** cho đường "chỉ quay" của E3. Xem PLAN_v2 §E3.
4. **Đặt lại rig trên cùng mặt bàn phẳng** chỉ còn 3 bậc tự do tự do: dịch X, dịch Z, xoay yaw. Độ cao Y, pitch, roll do mặt bàn giữ. Đây là lập luận hình học mạnh cho D1/D2 (slider sửa X/Z, homography bù yaw). Xem PLAN_v2 §1.
5. Khi pan-tilt bị khóa, camera và hai trục slider là **một khối cứng**: hướng của trục slider trong hệ camera không đổi giữa các lần đặt lại. Hướng trục X đã ước lượng được từ cặp stereo golden (`commanded_epipolar`) → Jacobian 2 trục có thể lấy từ golden, không cần thăm dò mỗi phiên (đầu vào cho K7).
6. M4-T "khóa hướng theo golden" chỉ đúng khi máy **không bị đặt lại** (lưới slider E1). Sau khi đặt lại, hướng camera đã lệch yaw so với golden; hướng tham chiếu đúng là hướng ước lượng ở khung đầu của phiên (đầu vào cho K2).
