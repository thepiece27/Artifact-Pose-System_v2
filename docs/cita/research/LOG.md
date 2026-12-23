# Nhật ký nghiên cứu (PLAN v2)

> Mỗi đợt: đã làm gì, nguồn nào, quyết định gì. Nguồn chưa mở được thì ghi "chưa kiểm chứng".

## Đợt 0 – Đọc dự án (14/12/2026)

- Clone `cita/experiment-ready` tại `61b14e3` (mã mới: `5751257`). Tạo nhánh làm việc cục bộ `cita/research-v2` (không push).
- `docs/cita/plan/` không có trong repo → đọc kế hoạch v1.0, hai prompt cũ và báo cáo PBL5 từ Project claude.ai.
- `pytest -q` trên Linux (Python 3.11.18, lock file): 170 passed, 1 skipped. `compileall` sạch. Chưa chạy Windows.
- Không mở các file `.env*`.
- Quyết định/ghi nhận: xem `R0_project_state.md` §3 (danh sách phải đổi) và §4 (phát hiện).

## Đợt 1 – Bài gốc (14/12/2026)

- Mở trang MDPI của Hung 2025 (DOI chuyển hướng) qua công cụ đọc trang hai lần (pipeline/bảng số; mục/tham chiếu). Mở DOI IDW 2023 (chỉ có tóm tắt).
- Phát hiện: IDW 2023 có DOI 10.36463/idw.2023.1408 = "Pose Estimation and Calibration System for Monocular Camera" (Hung, Chen), độ chính xác tóm tắt 0,1° / 2 mm. Một bài IDW 2023 khác của Hung & Chou (phát hiện vết nứt) chưa có DOI → chưa kiểm chứng.
- Hung 2025: hiện vật là **tượng gỗ**; sai số tịnh tiến theo GT robot lên tới hàng chục mm (T7/T8); "3 px" chỉ từ template matching.
- Đầu ra: `R1_original_paper.md`.

## Đợt 2 – Công trình liên quan (14/12/2026)

- ~25 truy vấn web; mỗi chủ đề có ≥ 2 nguồn mức D hoặc C (xem bảng R2).
- Không mở được trang doi.org của Nishidate 2023 (công cụ đọc trang báo giới hạn lượt truy cập, thử 2 lần); thông tin lấy từ bản ghi catalog thư viện (tiêu đề, tác giả, trang, DOI, tóm tắt). Cần nhóm đọc toàn văn trên IEEE Xplore trước khi chốt tham số PN.
- Mô hình Fisher (`sim/fisher_pose.py`, chỉ là dự đoán): tương quan pan–dịch X ≈ −0,999 ở mọi cấu hình 6 bậc tự do; khóa hướng giảm σ tâm camera hàng chục lần nhưng chịu sai lệch ≈ 11 mm/độ sai hướng; bảng 5×7 đơn cho GT tương đối ~0,5 mm (3 khung) → **đủ cho M1–M5, không đủ cho M4-T** → cần GT theo số bước slider.
- Đầu ra: `R2_related_work.md`, `sim/fisher_pose.py`.

## Đợt 3 – Benchmark, tính mới, CITA (14/12/2026)

- Benchmark: không bộ nào đạt "phù hợp ≥ 2 + giấy phép + ≤ 1 ngày" → không dùng EB; bộ dữ liệu của nhóm là benchmark chính; ES tổng hợp.
- Tính mới: không thấy công trình trùng (giới hạn: chỉ tìm web).
- CITA 2027: hạn 31/12/2026 ("expected"), LNCS 10–12 trang, LNNS, similarity > 20% bị loại, văn bản LLM bị xem là đạo văn, hình thức review không nêu.
- Đầu ra: `R3_benchmarks_novelty_cita.md`.

## Đợt 4–5 – PLAN_v2 và CODE_PLAN_v1.3 (14/12/2026)

- `PLAN_v2.md`: RQ1–RQ3, H1a–c, H2a–b, H3, H4; GT hai tầng; E0 (thêm E0.8), E1 (8 phiên), E3 (4 bề mặt, quay vật lý bằng chốt + bán tổng hợp), E2 tuần tự, ES; threats; bảng "nếu X thì Y"; lịch tới 29/12; cắt giảm/tối thiểu.
- Quyết định lệch khỏi đặc tả mặc định (chờ duyệt): GT-A bắt buộc; không dùng xoay giá tranh cho lệch "chỉ quay" của E3; E2 tuần tự; 8 phiên E1; E0.8.
- `CODE_PLAN_v1.3.md`: K1–K12 đối chiếu code thật + K13 (GT-A), K14 (quay bán tổng hợp), K15 (`capture_session manual`); tách K7a/K7b. B ≈ 49 giờ.

## Đợt 6 – Tự phản biện (14/12/2026)

- 3 reviewer, 23 điểm (`R4_self_review.md`). Sửa trực tiếp: thiết kế E3 (FAR_out trên mọi cặp, 2 bản test cho matte/glossy, S0 hai lượt, bootstrap phân tầng); vai trò quay vật lý; yêu cầu vận hành; BOM; thời điểm bàn giao gói test cho AI; phân tích độ nhạy biên τ*.
- Rủi ro lớn nhất còn lại: giờ rig (~13–14 giờ/3 ngày); H2b yếu nếu đèn xiên không tạo vệt phản xạ đủ mạnh → thử đèn 15 phút ngày 15/12.

## ⛔ Điểm dừng
- Chưa sửa code. Chờ người dùng trả lời "duyệt" hoặc yêu cầu chỉnh.

## Đợt 6b – Người dùng duyệt v2 và rà soát lần 2 (14/12/2026, chiều)

**Người dùng trả lời "Được rồi" và yêu cầu thêm:**
- rà soát lại kế hoạch, không over-engineering, vừa với tài nguyên nhóm;
- cập nhật tài liệu và memory;
- các checklist cơ bản;
- trình tự setup lại phần cứng, nguồn, thẻ nhớ, Pi;
- prompt, cách dựng môi trường và tài liệu để agent sửa code;
- tái cấu trúc và refactor trước khi sửa, có chia giai đoạn.

**Đọc lại:**
- code `embed/` (`hardware_controller`, `capture_session`, `camera_manager`, `main_app`);
- `DEPLOY_INSTRUCTION.md`, `SYSTEM_INSTRUCTION.md`, PBL5 Bảng 2.1–2.2;
- trang CITA 2027, trang tải Raspberry Pi OS, PyPI.

**Đã kiểm:**
- Nhánh remote `feature/update_device` là nhánh cũ (09/2026), đã nằm trong `main` → không có code mới so với commit `5751257`.
- `paho-mqtt` 2.2.0 chạy được `Client(client_id=…)` theo kiểu gọi của code Pi.

**Kết quả:** `research/R5_rereview_v2.1.md`.
- Phát hiện Nặng:
  - slider không có công tắc hành trình;
  - `grid` mặc định `--pan -4,0,4`, không có `--return-home`;
  - Diamond in trên carton;
  - Imager mặc định cài Trixie (Python 3.13);
  - lịch cần tách luồng chụp và luồng phân tích.
- Cắt: ES, relief, quay vật lý quanh chốt, xoay giá tranh ở E1, K7b, K9, K10.

**Tài liệu mới hoặc cập nhật:**
- `PLAN_v2.1.md`; `CODE_PLAN_v1.4.md` (giai đoạn C0–C5, cổng G0–G4);
- `setup/SETUP_TU_DAU.md`; `checklists/CL0`–`CL7`;
- `agent/PROMPT_SUA_CODE_v1.4.md`, `agent/HUONG_DAN_AGENT.md`;
- `README.md` (mục lục).
- `PLAN_v2.md` và `CODE_PLAN_v1.3.md` chuyển vào `archive/`.

**Điểm dừng:** vẫn **chưa sửa code**. Việc sửa code do agent làm theo `agent/PROMPT_SUA_CODE_v1.4.md`, dừng ở từng cổng để P duyệt.
