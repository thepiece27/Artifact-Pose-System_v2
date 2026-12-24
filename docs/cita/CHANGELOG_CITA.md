# CHANGELOG CITA 2027

Code đã đóng băng từ 23/12/2026: chỉ sửa lỗi, mỗi lần một commit và một mục ở đây. Mỗi mục ghi: ngày, mã commit, mô tả lỗi, file đã sửa, ảnh hưởng tới kết quả đã có, cần chạy lại replay nào.

Tên tag trong các mục cũ bên dưới: tra mã commit ở bảng "Xóa tag cũ".

| Tag | Ngày | Nội dung |
|---|---|---|
| `cita-baseline` | 18/11/2026 | Commit `eaed45e` (trước mọi thay đổi CITA) |
| `cita-freezeA` | 18/11/2026 | Phase 0–1: fixture + `expected_baseline`, profile, logger, registry, session, GT bảng ChArUco, I2 trên thiết bị, `capture_session.py`, `e0_noise`/`e0_settle`/`e0_repeat` (kèm lõi pose Phase 2 mà `e0_noise` cần) |
| `cita-freezeB` | 18/11/2026 | Phase 2: M1–M5, hiệp phương sai, `replay_pose`/`eval_pose`/`make_tables`, PoseService chọn phương pháp theo profile |
| `cita-freezeC` | 18/11/2026 | Phase 3–4: bộ điều khiển (C-A…C-D), `AlignmentSession`, rig ảo, `run_reloc_trials`/`eval_reloc`, phát hiện thay đổi P0–P4, `AIInputPackage`, công cụ E3 |
| `cita-exp-v1.0` | 18/11/2026 | Phase 5–6: lock file, `CITA_PROFILE` trong compose, smoke server, `grid --with-stereo` (thiếu ảnh stereo trong phiên E1), cảnh báo cỡ mẫu khi chọn ngưỡng, tài liệu, REPORT_AGENT |
| `cita-exp-v1.1` | 18/11/2026 | Sửa lỗi khi rà soát lại đặc tả: (1) server lưu J ở `DATA_DIR/control`, trước đây ghi vào cây mã nguồn `server/data/control`; (2) `eval_pose`/`eval_reloc`/`eval_change`/`make_tables`/`define_roi` ghi bản ghi JSONL `cita.trial.v1`; (3) `eval_change` thêm đường độ nhạy theo `offset_deg`; (4) test chế độ `render` của rig ảo. Không ảnh hưởng kết quả pose/kiểm tra đã có; chỉ cần chạy lại `eval_change` nếu muốn có đường theo độ |
| `cita-exp-v1.2` | 18/11/2026 | Đợt sửa theo `AGENT_PROMPT_CITA2027_v1.2.md`. **Chưa có dữ liệu thật nào bị ảnh hưởng**: chưa có phiên thật nào được chụp hay chạy. Chi tiết ở mục "Đợt v1.2" bên dưới và trong REPORT_AGENT. |
| (tài liệu, chưa tag) | 14/12/2026 | Kế hoạch v2.1 sau rà soát lần 2 (R5): `PLAN_v2.1`, `CODE_PLAN_v1.4` (giai đoạn C0–C5, cổng G0–G4), `setup/SETUP_TU_DAU`, `checklists/CL0–CL7`, `agent/PROMPT_SUA_CODE_v1.4`, `agent/HUONG_DAN_AGENT`, `README` mục lục; `PLAN_v2`, `CODE_PLAN_v1.3` chuyển vào `archive/`. **Không đổi code; không ảnh hưởng dữ liệu.** Tag dự kiến: `cita-protocol-v2.1`, `cita-params-v2.1` (P), `cita-capture-v1.4`, `cita-exp-v1.4` (sau cổng G3a, G4) |

## 24/12/2026 – Không in thêm P111, P112, P113: test còn 7 bản, H2b chỉ mô tả

P chốt ngày 24/12/2026, trước mọi ảnh E3. **Lý do: không in thêm** bản bóng P111, P112, P113. Chỉ sửa tài liệu, không đổi code, ngưỡng hay luật căn hỏng. Không có kết quả nào phải chạy lại. Thay các quyết định 23/12 về 5 cặp test, kiểm định H2b và bản in của E2 mini ở mục "Giao thức v2.3" bên dưới.

- **Test 7 bản, đúng thứ tự:** P101, P102, P011, P012, P013, P103, P104. Có 2 cặp mờ:bóng (P101:P102, P103:P104) và 3 bản mờ lẻ. Thiếu giờ thì bỏ P013, rồi P012, rồi P011; hai cặp luôn phải đủ. Số bản chốt trước khi xem kết quả test (PLAN §17.4).
- **H2b chỉ mô tả**, không kiểm định, không báo p (PLAN §17.7). Báo độ dốc từng cặp: 2 cặp test, và 2 cặp val (P000:P201, P021:P022) ghi rõ là val; không gộp 4 cặp. P000:P201 đã dùng ở E0 nên không tính là bằng chứng độc lập. P105, P106 không tính là cặp mới. Khai báo: mức phơi sáng chọn trên P201 và P022.
- **H3:** P2 so với PN trên 7 bản test, 5 mờ và 2 bóng.
- **E2 mini:** P104 thay P112 (golden S0, có hộp hư hại); P103 thay P012 (golden mới `P103_G2`, GT rỗng). Thứ tự: P103 S0, S1 → P104 S0, S1 → kiểm S1 → E2 mini P104 → gắn lại P103, golden mới → E2 mini P103 (PLAN §17.10; RUNBOOK 4.5, 4.5b, 4.7).
- **RUNBOOK 4.6:** `$T` còn 7 bản, `--pairing P101:P102,P103:P104`; thêm khối `$V` (4 bộ val, `--run-id e3_val`, kết quả ở `results/E3/prints_val.*`, `results/figures/val`). Từ val chỉ lấy độ dốc, không báo báo giả, recall, F1. RUNBOOK 4.0: cả đợt còn 714 khung.
- **PLAN §18.4:** P011, P012, P013 không có bản bóng; thêm bảng tên file in → mã.
- **Giới hạn phải ghi trong bài:** chỉ 2 cặp mờ:bóng ở test, cùng loạt tranh Monet, không suy rộng (PLAN §17.9).
- **Chạy thử trên dữ liệu giả:** khối 4.6 (`$T` và `$V`) và 4.7 lấy nguyên từ RUNBOOK (bỏ dòng `scp`, điền góc ROI), chạy hết, không lỗi. `eval_e3_prints.py` vẫn in p vì code đã đóng băng: không dùng.

## 24/12/2026 – Quy tắc mới khi G1 trượt do P2

P chốt ngày 24/12/2026, trước mọi ảnh E3. Chỉ sửa tài liệu (PLAN §17.8, RUNBOOK 4.2, 4.3), không đổi code. Không có kết quả nào phải chạy lại.

- **Bỏ quy tắc cũ:** "G1 trượt do P2 thì dùng PN làm chính, chỉ giữ H2b".
- **Quy tắc mới:**
  1. Dừng, chưa tạo hư hại trên bản đó.
  2. Được sửa P2 một lần, chỉ dựa trên ảnh val, xong trước trưa 27/12; tăng `registration_version`, ghi CHANGELOG, chạy lại G1 trên mọi bản val đã chụp. PN không sửa kèm; bài phải khai báo lần sửa này.
     - Lần sửa chỉ đụng cách P2 căn ảnh, không đụng luật căn hỏng ở PLAN §17.3: diện tích 0,8–1,25; góc dời 8%; và cả mức ≥ 15 cặp điểm, ≥ 15 inlier của P2.
  3. Đạt hay không đạt sau lần sửa đó, vẫn tạo hư hại và chụp S1 của P021, P022 như bình thường, rồi chụp test; đây là ngoại lệ duy nhất của câu "chưa tạo hư hại trước khi đạt G1" ở RUNBOOK 4.2. Bản val đã bị tháo khỏi giá trong lúc chờ sửa thì chụp lại S0 trước khi tạo hư hại. H3 (P2 so với PN) vẫn là so sánh chính; tỉ lệ căn hỏng của P2 là kết quả, báo thẳng.
  4. H2b vẫn lấy đường của P2; vị trí nào P2 hỏng hết khung thì ghi là thiếu và báo kèm đường của PN.
- Quy tắc khi G1 trượt do ảnh giữ nguyên: chỉnh sáng, chụp lại sáng 27/12.

## 23/12/2026 – Bản sửa v2.3.1: mặt nạ ECC, thứ tự bước của PN, lưới ngưỡng

Lần sửa code cuối trước khi chụp val, đúng 3 lỗi. Chưa có ảnh E3, chưa có ngưỡng nào, nên không có kết quả nào phải chạy lại. OpenCV 4.14.0 (bản khóa 4.14.0.94).

| Lỗi | Commit | Lý do | Sửa |
|---|---|---|---|
| 1 | `05a0ab2` | ROI vẽ theo ảnh golden nhưng được truyền vào `inputMask`, vốn thuộc hệ ảnh hiện tại: camera dời bao nhiêu, vùng tính ECC lệch bấy nhiêu (P2, PN, PN+) | `registration.py`: `cv2.findTransformECCWithMask`, ROI là `templateMask`. `requirements.txt`: `opencv-contrib-python>=4.13,<5` |
| 2 | `2c043fe` | Thứ tự bước của PN khác Mục 5 của Nishidate et al. 2024 (DOI 10.52731/iee.v10.i2.829) | CLAHE trên L của hai ảnh gốc → ECC → đưa về hệ golden → làm mờ từng ảnh → trừ; bản đồ d không bị làm mờ lần hai. PN+ giữ cách căn, các bước sau như PN |
| 3 | `99c46cb` | Lưới cũ bắt đầu ở 0,05: ngưỡng có thể do mép lưới quyết định, không phải do FAR 5% | `calibrate_thresholds.py`: lưới 0,001 đến 0,999, bước 0,001; ngưỡng ở giá trị đầu lưới thì dừng, không ghi file |

- `registration_version` = `v2.3.1`; log và file ngưỡng của bản trước không dùng lại. Trường `protocol` vẫn là `v2.3`. File profile, luật căn hỏng, lọc 4 mm² và ROI co 4 px không đổi.
- **Test:** trước khi sửa 481 đạt, 2 bỏ qua; sau khi sửa 491 đạt, 2 bỏ qua (10 test mới).
- **Test cũ phải sửa:**
  - `test_registration_v23.py`, `test_eval_e3_prints.py`: chuỗi phiên bản `v2.3` → `v2.3.1`.
  - `test_pn_baseline.py`, ca lệch lớn: hai độ lệch cũ nằm sát ranh giới hội tụ của ECC nên PN căn đúng được sau khi sửa. Đổi sang độ lệch mà PN hỏng rõ (xoay 15° → 17°; ca xoay kèm dịch → dịch 50 mm). Yêu cầu của test giữ nguyên.
  - `test_pn_baseline.py`, ca lệch nhỏ: ngưỡng thử 0,1 → 0,06, vì thang giá trị của d đã đổi theo thứ tự bước mới.
- **Bỏ hẳn E1** (P chốt 23/12/2026), không còn là phần tùy chọn (PLAN §17.1, §17.8, §18.7).
- **Vai trò hai bài:** bài nền là Hung et al. 2025; baseline để so sánh là PN (Nishidate et al. 2024).

## 23/12/2026 – Bỏ P0 khỏi bài

P chốt ngày 23/12/2026, trước mọi ảnh E3. Chỉ sửa tài liệu; code P0 giữ nguyên. Không có kết quả nào phải chạy lại.

- **Chỉ so P2 với PN.** P0 không vào phép so sánh, bảng hay hình nào (PLAN §17.1). Thay quyết định "P0 chỉ mô tả" ở mục "Giao thức v2.3" bên dưới. Ngưỡng, mức lệch, luật căn hỏng, H2b, H3: không đổi.
- **PLAN:** bỏ các chỗ về P0 ở §17.3, 17.6, 17.7, 17.8, 17.10, 18.1; dòng đầu file ghi rõ chỗ này khác `PLAN_v2.1.md`.
- **RUNBOOK:** 4.6, 4.7 chạy `--pipelines P2,PN`; 4.3 ghi cột P0 của bảng G1 không cần xem; 4.4 và ghi chú thời gian ở 4.6 sửa theo.
- **SO_THI_NGHIEM:** Bảng 1 và dòng Pipeline chỉ còn P2, PN.
- **Chạy thử trên dữ liệu giả**, log chỉ có P2, PN: `eval_e3_prints.py` chạy đạt cho cả E3 và `--e2-mini`; mọi số của P2, PN trùng với lần chạy có P0. File JSON của E3 vẫn có trường cố định `"p0": "descriptive reference only"`: bỏ qua.

## 23/12/2026 – Sửa tài liệu cho khớp quyết định đã chốt

Chỉ sửa tài liệu, không đổi code, ngưỡng, mức lệch hay chỉ số. Chưa có ảnh E3 nào; không phải chạy lại gì.

- **Cỡ ROI:** mọi bản dùng `--size-mm 420,297`, 4 góc ROI chấm tại mép tờ A3, không đo bằng thước (`RUNBOOK_v2.md` 4.1, 4.3, 4.5, 4.7; PLAN §18.4).
- **Slider:** không đo bằng thước, trục hoành là mm lệnh (PLAN §17.9). Bỏ hướng dẫn `--gt-odometry` với thước kẹp ở `RUNBOOK_v2.md` 4.6; cờ và file mẫu trong code giữ nguyên.
- **Mốc nộp:** mục tiêu 13/1, hạn 15/1/2027 (AoE) (PLAN §17.8).
- **Mã bản in:** thêm bảng mã, tranh, vai trò vào PLAN §18.4; P105/P106 là cặp dự phòng.
- **`README.md` ở gốc:** mục nghiên cứu đổi tên thành ICCITX.0 2027, ghi rõ rig không còn pan-tilt.
- **Đã xóa** `docs/05`, `docs/06`, `docs/07` (bản rà soát tháng 9, đã cũ); xem lại: `git show 5f5fa88:docs/<file>`. Giữ `docs/01`–`04`; sửa chỗ nhắc trong `FRAMES_AND_UNITS.md`.

## 23/12/2026 – Xóa tag cũ ở local

Mọi tag dưới đây đã xóa ở local. Mọi commit trong bảng đều nằm trong `main`, tra bằng mã.

| Tag đã xóa | Commit | Ghi chú |
|---|---|---|
| `archive/truoc-don-20261223` | `0d0da564d63c3aa2578f4df4de810014d1d07d51` | nhãn trỏ thẳng vào commit |
| `cita-baseline` | `eaed45e4070f3ef639699df8621accd163c30795` | nhãn trỏ thẳng vào commit |
| `cita-exp-v1.0` | `6c5220a12333cb3727b0f53a7b9374fba13904de` | nhãn trỏ thẳng vào commit |
| `cita-exp-v1.1` | `54d2e9ac8b38231e184df29e3397550f6c1d3ba6` | nhãn trỏ thẳng vào commit |
| `cita-exp-v1.2` | `5751257e4ee9c82c1e76d8bf041dbbe9355acb43` | có chú thích, đặt lúc 18/11/2026 16:45:05 (UTC+7): "CITA 2027 experiment-ready v1.2 (R1-R10)" |
| `cita-freezeA` | `d5e8ee710f167d0eda664e18b07cd81d40908841` | nhãn trỏ thẳng vào commit |
| `cita-freezeB` | `025a1897d74e1fee6b10234e51cc49121fe18bac` | nhãn trỏ thẳng vào commit |
| `cita-freezeC` | `917cb140446135d73bee44e0e05645988f6e8004` | nhãn trỏ thẳng vào commit |
| `cita-protocol-v2.1` | `4367e419c02947b7a5663a1c4ed6029ab211fd85` | có chú thích, đặt lúc 16/12/2026 12:56:38 (UTC+7): "Protocol v2.1 + §13 + §14" |
| `cita-protocol-v2.2` | `d4f194154d183927eaef0b4113da1623edb46dce` | có chú thích, đặt lúc 17/12/2026 06:53:35 (UTC+7): "PLAN_v2.1 + §15: bo M3, ho Holm 3 so sanh, g2o->SciPy, ga camera" |

- `cita-params-v2.1`, `cita-capture-v1.4`, `cita-exp-v1.4` có nhắc ở các mục cũ nhưng **chưa từng được tạo**. Bản chạy trên Pi là commit `31fc3e3406c034622a81d966b70cbd93db338e23`, nằm trong `main`.
- Chú thích trong code, test và docs đã đổi từ tên tag sang mã commit; lệnh chạy không đổi. Giữ nguyên, tra bảng trên: `embed/device_agent/adapters/motion_profile.py` (`embed/` phải giống bản trên Pi), `tests/cita/test_c0_char_pi.py` (test C0 không được sửa) và trường `description` của `pbl_legacy.yaml` (nằm trong `profile_hash`; đổi chữ là đổi hash của mọi profile).
- Tag sẽ tạo khi thí nghiệm (P tạo): `cita-protocol-v2.3`, `cita-thresholds-v2.3`, sau đó `cita-data-v1`, `cita-results-v1`.

## 23/12/2026 – Dọn repo, đóng băng code

- **Đóng băng code:** từ đây chỉ sửa lỗi, mỗi lần sửa một commit và một dòng ở file này. Việc thí nghiệm làm trên nhánh `exp/iccitx2027`.
- **Pi giữ nguyên `31fc3e3`.** `embed/` không đổi, không cập nhật Pi.
- **Mốc trước khi dọn:** commit `0d0da56`. Xem lại một file đã xóa: `git show 0d0da56:<đường dẫn>`.
- **Code (`4c44929`):** xóa `server/tools/experiments/smoke_server.py`, không test nào bị xóa. Các công cụ khác của thí nghiệm đã bỏ vẫn giữ vì phần giữ lại còn dẫn tới:
  - `run_reloc_trials.py`, `eval_reloc.py`: `test_change_detection.py` import;
  - `run_replacement_trials.py`, `eval_replacement.py`, `guide_placement.py`: `make_figures.py`, `make_tables.py` và test của chúng dẫn tới;
  - `make_rotation_pairs.py`: `measure_pair_offsets.py` dẫn tới, `test_orientation_lock.py` import;
  - mọi profile: `app/experiments/registry.py` và test khóa hash profile.
- **Kiểm sau khi xóa code:** 480 test đạt, 2 bỏ qua, bằng trước khi xóa. Chuỗi E3 và E2 mini trên dữ liệu giả (136 file kết quả) và căn ảnh 38 khung E0 (P2, PN): mọi con số trùng hoàn toàn với trước khi xóa, chỉ khác thời gian chạy và giờ tạo file.
- **Tài liệu:** thêm `PLAN_v2.3.md` (§17 chép nguyên văn, §18 là các định nghĩa cũ còn dùng; không đổi ngưỡng, mức lệch, chỉ số). `RUNBOOK_v2.md` bỏ mục 2, 3, 5; thêm đấu dây, bật/tắt nguồn, kiểm phiên, sự cố từ các file đã xóa; lệnh của mục 4.0–4.7 giữ nguyên. Cập nhật `FREEZE_PROTOCOL.md`, `README.md`.
- **Đã xóa 21 file tài liệu:** `PLAN_v2.1`, `CODE_PLAN_v1.4`, `CODE_MAP`, `REPORT_AGENT`, `EXPERIMENT_CODE_GUIDE`, `agent/`, `archive/`, `checklists/`, `setup/`, `research/R0`, `R4`, `R5`.
- **Nhãn hư hại:** giữ hai người gán độc lập (`<bản>_nguoi1.csv`, `<bản>_nguoi2.csv`), chốt `<bản>_final.csv` theo nhật ký hư hại trước khi chạy test; chỉ file final vào đánh giá. Thêm `compare_labels.py` (IoU trung bình của hộp khớp, số hộp lệch, F1) và một test. Cách tính của E3 không đổi.
- `.gitignore`: ẩn `docs/cita/reports/**/*.jpg` (ảnh vẫn còn trên máy).
- Bỏ theo dõi `server/.env`, `server/.env.docker`, `embed/device_agent/.env` (file vẫn còn trên máy); thêm `server/.env.example` chỉ có tên biến. **Ai kéo `main` mới về phải sao lưu ba file này trước:** git sẽ xóa chúng khỏi thư mục làm việc.

## 23/12/2026 – Giao thức v2.3 (PLAN §17), trước mọi ảnh E3

**Trạng thái dữ liệu:** chưa có ảnh E3 val/test, chưa có ngưỡng nào được chọn. Không có kết quả nào phải chạy lại. Báo cáo E0 (`reports/E0_20261218/`) tính bằng code trước v2.3 và giữ nguyên.

**Tag đề xuất:** `cita-protocol-v2.3` trên commit cuối của nhánh trước khi chụp test. P tự tạo.

### Quyết định của P (23/12)
- E3 là lõi; E1 nhỏ, tùy chọn. Bỏ E2 đầy đủ, H1b, H1c, H2a, TOST, quay bán tổng hợp. Không làm mục B6 (golden bằng mặt phẳng).
- Căn ảnh P2: phương án (c') cắt theo ROI + mask + CLAHE. Một luật "căn hỏng" cho P2 và PN; ngưỡng 0,8–1,25 và 8% định trước khi chạy lại E0, không nới.
- H3 chính = P2 so với PN; P0 chỉ mô tả, ngưỡng Otsu gốc, chỉ đếm vùng có tâm trong ROI, không so `image_score`.
- H2b: 5 cặp mờ:bóng, X là trục chính, Z tách riêng; dưới 5 cặp chỉ mô tả; số cặp chốt trước khi xem kết quả test.
- Val: P000, P201, P021, P022; ngưỡng chọn trên S0 tại X = −2, 0, 2 (60 cặp, 12 vị trí; khung cùng vị trí không độc lập). Cổng G1 dùng luôn các ảnh S0 này.
- Phơi sáng: một mức cho mọi bản, gain 1; thay mức 20 ms đã chốt ngày 18/12. Mức cụ thể: chờ thử sáng.
- **Đích nộp: ICCITX.0, hạn 15/1/2027.** Lịch: G1 tối 26/12, khóa dữ liệu 31/12, G2 tối 4/1 (PLAN §17.8).
- Thứ tự chụp test: P101:P102, P103:P104, P011:P111, P013:P113, P012:P112 (cặp có E2 mini để cuối).
- Thêm **E2 mini** (PLAN §17.10): thăm dò trên P112 và P012, 10 lần nhấc rig rồi đặt lại bằng tay; chỉ mô tả, không pose, không golden stereo.
- Thứ tự E2 mini (sửa cùng ngày): xong S0, S1 của cả P012 và P112 mới nhấc rig. P112 dùng golden S0 (căn hỏng, báo giả, recall); P012 gắn lại, golden mới, GT rỗng (căn hỏng, báo giả). Nhờ vậy cặp P012:P112 cùng điều kiện với bốn cặp kia.
- Sổ theo dõi việc và đầu ra: `SO_THI_NGHIEM.md`.
- Hằng số căn ảnh nằm trong code (`registration.py`), không vào `P2.yaml`, để hash profile không đổi; mỗi bản ghi log mang `registration_version` và tham số.

### Thay đổi code
| Mục | Commit | Nội dung |
|---|---|---|
| B1 | `c126fd0` | `registration.py`, `pipelines.py`, `calibrate_thresholds.py`, `eval_change.py`, `replay_change.py`: căn trong ROI, luật căn hỏng, khung hỏng không được chấm |
| B2 | `c65483b` | `build_e3_pairs.py`: phiên chụp → bộ cặp; ảnh gán nhãn; `--g1` |
| B3 | `adafa72` | `check_exposure.py`; mẫu `slider_scale_caliper.example.yaml` |
| B4 | `585275a` | `eval_e3_prints.py`; hình F5 trong `make_figures.py`; `calibrate_thresholds.py --max-offset-mm` |
| E2 mini | `153e7e7`; `--no-damage`: commit thêm `SO_THI_NGHIEM.md` | `build_e3_pairs.py --manual` (phiên `manual` → cặp `offset_type = replacement`, bộ riêng; `--no-damage` = golden mới, GT rỗng); `eval_e3_prints.py --e2-mini` (tỉ lệ căn hỏng, báo giả ngoài hộp, recall, độ lệch theo bảng GT). Cách tính của E3 không đổi. `embed/` không đổi |

### Hành vi đổi, không nằm sau cờ
- P2, P3, PN+ và P4 (phần đánh giá), `eval_reloc`: điểm đặc trưng tìm trong ROI. Số tính bằng code cũ không so trực tiếp với số mới.
- Trạng thái `ecc_failed` của PN đổi tên thành `registration_failed`; lý do nằm ở `registration.failure`.
- Căn hỏng: trước đây vẫn so ảnh (thu phóng thô), nay không so. Server trả `analysis_status = failed`, `analysis_error = registration_failed`, không báo "không có hư hại".
- `eval_change.py`: `image_score` null không còn thành 0; khung hỏng ra khỏi AUC, FAR, trung vị, precision; vẫn tính là bỏ sót trong recall; thêm `n_failed`, `failure_rate`.
- `legacy.py` và nhánh P0, P1: không đổi cách tính. P0 ghi thêm `alignment_quality`.
- P0 chạy không có model YOLO: trước đây `legacy.py` ném lỗi sau khi đã có vùng SSIM và bản ghi mang trạng thái `failed`; nay nhận bộ dò rỗng, trạng thái `ok`. Vùng và điểm SSIM không đổi.

### Kiểm trên ảnh E0 (chẩn đoán, 36 khung P000 + 2 khung P201)
| | P2 | PN |
|---|---|---|
| Căn được | 38/38 | 36/38 |
| Bị loại | 0 | 2: X = −40, tỉ lệ diện tích 2,24 và 7,97; góc dời 129% và 159% bề ngang |
| Khung đúng: tỉ lệ diện tích | 0,968–1,034 | 0,968–1,034 |
| Khung đúng: góc dời lớn nhất | 4,95% bề ngang (X = +40) | 4,95% |

- Trên 36 khung cả hai cùng căn được, góc ROI của P2 và PN lệch nhau tối đa 0,006 px.

### Nợ đã biết, chưa sửa
- `calibrate_thresholds.py` `region_hits` (chọn `min_area` khi có `--min-area-grid`) chỉ dùng luật "tâm nằm trong hộp", khác luật khớp chung IoU ≥ 0,25 hoặc tâm (PLAN §13). Giao thức v2.3 không dùng `--min-area-grid` nên không ảnh hưởng ngưỡng; `val_region_recall` trong file ngưỡng tính theo luật hẹp này, không trích dẫn.
- `eval_change.py` gộp mức X và Z theo khoảng cách; v2.3 lấy số theo trục từ `eval_e3_prints.py`.
- PLAN §16 (ghi chú 17/12, danh sách bản in §16.3) vẫn chỉ nằm ngoài repo.

## 17/12/2026 – Đối chiếu SHA sau khi xóa dòng `Co-Authored-By`

Đã viết lại 77 commit từ `910907aa` đến `4ed0f75` để xóa các dòng `Co-Authored-By`. Có 72 commit chứa dòng này. Năm commit còn lại đổi SHA do SHA của commit cha thay đổi. **Tree hash trùng khớp 77/77 cặp**. Nội dung tệp, tác giả, người tạo commit và các mốc thời gian đều giữ nguyên. Không cần chạy lại thí nghiệm do lần viết lại này.

Tra SHA đầy đủ của các commit trong tài liệu và manifest cũ bằng [SHA_MAP_20261217.tsv](SHA_MAP_20261217.tsv). Tìm mã hoặc tiền tố ở cột `sha_cu`, đọc mã tương ứng ở `sha_moi` và kiểm tra cây tệp ở cột `tree`. Giữ nguyên mã đã ghi trong hồ sơ gốc.

| Commit cũ | Commit mới | Mốc đối chiếu |
|---|---|---|
| `87387d7` | `4367e419c02947b7a5663a1c4ed6029ab211fd85` | Giao thức `cita-protocol-v2.1` |
| `26b3a35` | `31fc3e3406c034622a81d966b70cbd93db338e23` | Bản đang chạy trên Pi |
| `48311d8` | `7200c179e32ecf0aa3d60a770a8e44fbe052db2e` | Đầu nhánh `origin/cita/v1.4-dev` trước khi đồng bộ |
| `291d37a` | `36eaba90b7e842e43ed1df5387d0b0db2b882ab1` | Tài liệu PLAN §15 |
| `4ed0f75` | `d4f194154d183927eaef0b4113da1623edb46dce` | Đầu nhánh `cita/v1.4-dev` trước khi viết lại |

**Pi và G3a.** Theo xác nhận của người phụ trách, Pi đang chạy `26b3a35`. Cây tệp giống hệt `31fc3e3` nên không cần cập nhật Pi. Khi người phụ trách báo đạt G3a, đặt tag `cita-capture-v1.4` trên commit mới `31fc3e3406c034622a81d966b70cbd93db338e23`. Mốc này thay cho các mã ứng viên ghi trước ngày 17/12. Chưa tạo tag trong lần viết lại này.

Bảy tag đầu trong bảng đã được đặt lại cùng tên trên các commit mới tương ứng. Trong số đó, hai tag có chú thích giữ nguyên thông điệp, người gắn tag và thời gian. Bảng ghi SHA của **commit đích**.

Lúc **06:53:35 ngày 17/12/2026 (UTC+7)**, nhóm tạo mới tag có chú thích `cita-protocol-v2.2` trên `d4f1941` để đánh dấu PLAN §15. Commit này có cùng tree hash `bc84349ecdb8a69de8ecb5d8ce3ba682a09189d3` với `4ed0f75` trong lịch sử cũ. Trước đó chưa có tag `cita-protocol-v2.2`.

| Tag | Commit cũ | Commit mới |
|---|---|---|
| `cita-freezeA` | `745bfcd` | `d5e8ee710f167d0eda664e18b07cd81d40908841` |
| `cita-freezeB` | `83b7e34` | `025a1897d74e1fee6b10234e51cc49121fe18bac` |
| `cita-freezeC` | `322a72c` | `917cb140446135d73bee44e0e05645988f6e8004` |
| `cita-exp-v1.0` | `ace780b` | `6c5220a12333cb3727b0f53a7b9374fba13904de` |
| `cita-exp-v1.1` | `7016514` | `54d2e9ac8b38231e184df29e3397550f6c1d3ba6` |
| `cita-exp-v1.2` | `61b14e3` | `5751257e4ee9c82c1e76d8bf041dbbe9355acb43` |
| `cita-protocol-v2.1` | `87387d7` | `4367e419c02947b7a5663a1c4ed6029ab211fd85` |
| `cita-protocol-v2.2` | `4ed0f75` | `d4f194154d183927eaef0b4113da1623edb46dce` |

## Đợt v1.4 (nhánh `cita/v1.4-dev`; tag `cita-capture-v1.4` sau G3a, `cita-exp-v1.4` sau G4)

### Tag

| Tag | Trạng thái | Nội dung |
|---|---|---|
| `cita-capture-v1.4` | **Chưa tạo.** Commit ứng viên `f9563eb`; chỉ tạo khi P báo "G3a: Pi đạt A–G", đúng trên commit đã thử trên Pi | Phía Pi: C0 (test đặc tả hóa), S3 `requirements-pi.txt`, H1–H3 (cờ servo, hành trình theo trục, `_capture_frames`), K1 (`--servo-disabled`, `--x/z-range-mm`, mã 6, ACK `servo_enabled=false`, số bước âm → `ValueError`), K15 (`manual`, `jog`, `jog_log.jsonl`, `--at-mark`), `compare_manifests.py` |
| `cita-exp-v1.4` | Sau G4 | Toàn bộ nhánh: H4–H6 (profile `rig`/`orientation_lock`, `active_axes`, khóa hướng trong solver), K13 (GT-A), K3 (`cita.pairs.v2`), K14 (quay bán tổng hợp), K2 (M4-T/M5-T, họ so sánh), K5 (PN/PN+), K4 (đường chịu lệch, τ*_t, `make_figures`), K11 (đóng băng), K7a (C-2A), K6 (E2 trên laptop), K12 (tài liệu); thêm commit nhỏ in vị trí `jog` trước mọi thông báo lỗi (sau tag `cita-capture-v1.4`, R thử lại bước F) |

### Điều chỉnh 16/12 (PLAN §14)

- Đã tháo Pan-Tilt HAT và 2 servo; camera cố định trên xe trượt. Mọi lần chụp, kể cả E0, dùng `cita-capture-v1.4` với `--servo-disabled`; code `cita-exp-v1.2` không còn chạy được trên rig.
- Thu gọn phạm vi (PLAN §14.2–§14.3): E0 rút gọn (bỏ E0.7, khóa servo, E0.8); E1 3 tranh × 2 phiên, chỉ L0, M1/M2/M2-full/M3/M4/M4-T (+M5 cho E2); E3 val 2 bản, test 4 bản (matte, glossy), chỉ L1, P0/P2/PN; E2 2 tranh × 8 lần, a → c. Code của các mục bị cắt giữ nguyên.
- `26b3a35`: `jog` in vị trí hiện tại so với vạch trước mọi thông báo lỗi (quyết định G2b). Pi cập nhật một lần lên commit này; tag `cita-capture-v1.4` đặt trên nó khi `RUNBOOK_v2` §1.1 A đạt.
- G3a = `RUNBOOK_v2` §1.1 A (bỏ burst v1.2 và `compare_manifests`). Seed giữ nguyên, không tạo seed mới.
- `run_replacement_trials`: cờ `--steps` (mặc định `a,b,c`; E2 chạy `--steps a,c`); danh sách lệch luôn sinh đủ 12 mục theo seed rồi lấy N mục đầu theo `--n-trials` (N = 12 cho kết quả như trước; N < 12 trước đây cho danh sách khác). `eval_replacement` chạy được khi không có b: chỉ so a với c. Chưa có dữ liệu E2 nào.
- `calibrate_thresholds` (quyết định P, 16/12): bộ cặp đưa vào chỉ gồm cặp không đổi S0 lệch 0 và 2 mm + cặp quay bán tổng hợp ≤ 1° (`data/E3/val_<bản>_calib`, `RUNBOOK_v2` §4); dự kiến 32 cặp (22 nếu golden là một trong 3 ảnh lệch 0).
- Phiên chụp khi camera còn trên pan-tilt: `excluded`. Số đo vạch d₋, d₊ và giá trị dự trữ/hành trình của E2 sẽ ghi ở đây khi P cung cấp.

### Điều chỉnh 16/12 lần 2 (PLAN §15; giao thức v2.2)

- Bỏ M3 khỏi thiết kế (E1: M1, M2, M4, M4-T; E2 phân tích phụ: M1, M2, M4): trọng số 10⁴:1 của PBL5 do nhóm tự đặt, không đo; code `cita-baseline` thực tế dùng 9:1, nên "trọng số PBL" không xác định. Code giữ nguyên (`M3.yaml` cho `extends` của M4; method `"M3"` cho VCE trong `e0_noise`).
- Họ Holm chính còn 3 so sánh M4−M1 (H1a mới), M4-T−M4 (H1b), M4−M2 (H1c): bỏ M3 thì M4−M3 không còn; M1 là baseline nội bộ cho pose. Lệnh `eval_pose` ở `RUNBOOK_v2` §3 và `EXPERIMENT_CODE_GUIDE` truyền `--contrasts M4-M1,M4-T-M4,M4-M2`.
- SciPy `least_squares` (`pose.backend: python`) cho mọi nhánh, g2o chỉ để kiểm chéo (`test_backend_parity.py`): cờ `backend` đổi cả bộ trích ORB, và M2, M5, M4-T không có đường g2o; cùng bộ giải thì khác biệt giữa các nhánh chỉ đến từ phương pháp.
- Gá camera (PLAN §15.3): camera cố định từ trước E0 tới hết E2, không tháo, kê hay xoay; kiểm vạch sơn và chiều cao tâm ống kính trước mỗi phiên (`RUNBOOK_v2` §0 luật 10, CL5): `gt_odometry.yaml`, σ_R và noise model đo ở E0 trên đúng khối camera–slider này.

### Thay đổi hành vi không nằm sau cờ / profile

Mọi tính năng khác của đợt nằm sau cờ hoặc profile (mặc định = hành vi v1.2). Danh sách commit: `git log --oneline 56456c9..cita/v1.4-dev`.

| Mục | Commit | Nội dung | Ảnh hưởng tới dữ liệu | File |
|---|---|---|---|---|
| K1 | `4712506` | `HardwareController.move_slider_x/z` (và bản `_with_delay`) báo `ValueError` khi số bước < 0, trước mọi xung GPIO. Trước v1.4: không phát xung nhưng vẫn cộng số âm vào odometry | Không đường gọi nào hiện có truyền số bước âm (phân tích trong báo cáo G1). Dữ liệu chụp bằng v1.2 không bị ảnh hưởng | `embed/device_agent/adapters/hardware_controller.py` |
| K2 | `161a71d` | `pose_covariance`: phần đạo hàm theo θ dùng log map của scipy khi \|θ\| < 1e-4 rad (so với golden). Trước v1.4: `motion.rotvec` (`cv2.Rodrigues`) trả về 0 dưới ~1e-5 rad nên `sigma_rot_deg` = 0 ở gần hướng golden (lỗi lộ ra với khóa cứng M4-T, nơi ΔR = I). Ngoài vùng đó kết quả trùng bản cũ (test, rtol 1e-12); `motion.rotvec` và `_pose_vec` không đổi | Chưa có dữ liệu thật nào bị ảnh hưởng | `server/app/modules/artifact_pose/covariance.py` |
| K2 | `c537f4b` | `eval_pose`: họ so sánh định trước mặc định theo PLAN_v2.1 §4 E1: họ chính `M4-M3, M4-M1, M4-T-M4, M4-M2`; họ phụ `M5-M4, M4-M4-jitter, M2-full-M2, M4-T-hard-M4-T, M5-T-M5` (`--contrasts-secondary`, Holm trong từng họ; `make_tables` thêm bảng E1d). Trước v1.4: một họ `M3-M1, M4-M3, M5-M4, M4-M2, M4-M4-jitter` (vẫn chọn được bằng `--contrasts`) | Chưa có kết quả E1 nào | `server/tools/experiments/eval_pose.py`, `make_tables.py` |
| K4 | `ec81f8d` | `eval_change` chỉ **thêm**: khóa mới trong `summary` (FAR + CI Wilson, FAR_out, vùng dương tính giả/ảnh, `image_score` trung vị + CI theo bản in, `time_ms`), khối `ai_input_quality`, khối `tolerance` (đường chịu lệch, τ*_t, TOST H2a, độ dốc H2b, kiểm chéo `replacement`; chỉ với cặp `cita.pairs.v2`), cột mới ở cuối `_pairs.csv`. Mọi giá trị cũ trùng bản trước (kiểm trên 630 bản ghi giả). `make_tables`: eval có `ai_input_quality` → bảng E3 theo T3 + bảng E3-tol; eval cũ giữ bảng v1.2 | Chưa có kết quả E3 nào | `server/tools/experiments/eval_change.py`, `make_tables.py`, `app/experiments/stats.py` |
| G3b | `72d7eb6` | Định nghĩa chốt tại G3b (PLAN_v2.1 §13): (1) một quy tắc khớp cho mọi chỉ số E3 v1.4 — ứng viên khớp hộp GT ⇔ IoU ≥ 0,25 hoặc tâm ứng viên trong hộp; recall ứng viên **bỏ** chiều "tâm hộp GT trong ứng viên" (trước: có); (2) TOST H2a theo (bề mặt × trục × mức), khối mới `tolerance.h2a` (intersection–union), bản gộp trục thành phụ; đường quay có thêm đường theo trục (`axis`); (3) τ*_t kiểm duyệt `censored: right` ("> d_max") / `left` ("< d_min"; trước: nội suy giữa 0 và mức nhỏ nhất), thêm `d_min`, `d_max`, `n_boot_censored`; bảng E3-tol in "> " / "< "; (4) kiểm chéo `replacement` ghi `exploratory`; (5) `run_replacement_trials`: hành trình bộ điều khiển và dự trữ bước (b) lấy từ `--x-range-mm`/`--z-range-mm` (số đo vạch d₋, d₊), bắt buộc khi chạy trên rig; `TwoAxisController` nhận hành trình (min, max) | Chưa có kết quả E3/E2 nào | `server/tools/experiments/eval_change.py`, `make_tables.py`, `make_figures.py`, `run_replacement_trials.py`, `app/modules/artifact_pose/control.py` |
| §15 | `[cfg-15]` | `eval_pose`: họ chính mặc định `M4-M1, M4-T-M4, M4-M2` (PLAN §15.1). Trước: `M4-M3, M4-M1, M4-T-M4, M4-M2` (vẫn chọn được bằng `--contrasts`). Logic không đổi; `make_tables`, `make_figures` chạy được khi log không có M3 | Chưa có dữ liệu E1 | `server/tools/experiments/eval_pose.py`, `server/tests/cita/test_eval_pose_r5.py` |

## `cita-exp-v1.2` (18/11/2026)

**Ảnh hưởng tới dữ liệu.** Chưa có dữ liệu thật nào bị ảnh hưởng, vì đợt này diễn ra trước mọi phiên thật.
* Log dạng cũ vẫn đọc được, và `noise_model` v1 vẫn được nạp.
* File J dạng cũ (v1, tên không chứa nhánh) không còn được đọc. Lần đầu, mỗi nhánh sẽ thăm dò J lại.
* Sau khi có dữ liệu thật, chạy theo thứ tự trong EXPERIMENT_CODE_GUIDE:
  1. `e0_noise` (VCE) và `e0_stereo_check`;
  2. `replay_pose`, rồi `eval_pose`;
  3. `eval_reloc` với τ ghi rõ;
  4. `replay_change`, rồi `eval_change`.

| Mục | Commit | Nội dung | File chính |
|---|---|---|---|
| R1 | `c237219` | CI đỏ trên Linux. So sánh P0 với `expected_baseline` dùng dung sai đo được giữa hai nền: ssim 1e-5, `valid_mask_ratio` 1e-3, `region_ssim` 5e-3. Khóa, lớp, hộp và đếm vẫn so khớp tuyệt đối. CI cài `requirements-lock.txt` và in phiên bản thư viện. `expected_baseline` **không** bị ghi lại | `tests/cita/test_legacy_regression.py`, `.github/workflows/ci.yml` |
| R2 | `413ef9f` | σ_d và σ_o ước lượng **cùng một định nghĩa** (phần dư chiếu lại), bằng VCE Helmert/Förstner trên tranh hiệu chuẩn P000. Mặc định là `--estimator vce`. `noise_model` v2 có `golden_stereo_source`. Thêm ablation `M4-jitter` | `artifact_pose/noise_vce.py`, `methods.py`, `tools/experiments/e0_noise.py`, `configs/profiles/M4-jitter.yaml` |
| R3 | `bad872c` | Mỗi nhánh có file J riêng; J của nhánh khác bị từ chối. `probe.reuse` có ba chế độ `ttl` / `per_block` / `never`, và `block_id`. Workflow nhận `cita_probe_reuse` / `cita_block_id` | `control.py`, `alignment_loop.py`, `profiles.py`, `inspection_service.py`, `schemas/workflow.py` |
| R5 | `22467b5` | Thống kê E1: đơn vị là vị trí `(session, pose_index)`, chỉ số chính `e_t_first`, M5 có trong kiểm định cặp. Các so sánh định trước (M3−M1, M4−M3, M5−M4, M4−M2, M4−M4-jitter) hiệu chỉnh Holm. Bootstrap cụm hai tầng, `fallback_rate`. `make_tables` viết lại cho E1/E2/E3 | `stats.py`, `eval_pose.py`, `replay_pose.py`, `make_tables.py` |
| R4 | `c309d4b` | `verified_regions` = vùng SSIM có phát hiện YOLO trùng (IoU ≥ 0,25 hoặc tâm nằm trong vùng). Hàng P3v được chấm riêng với P3. YOLO không đổi | `pipelines.py`, `replay_change.py`, `eval_change.py` |
| R6 | `e65687c` | Thêm `golden.stereo_source = commanded_epipolar`: hướng baseline lấy từ ràng buộc epipolar tịnh tiến thuần, độ dài lấy theo lệnh. Thêm `e0_stereo_check.py` cùng quy tắc chọn nguồn | `stereo_direction.py`, `methods.py`, `tools/experiments/e0_stereo_check.py` |
| R7 | `defd0d8` | E2 có hai điều kiện lắp, `aligned` và `yawed25`, ở cả chế độ ảo lẫn thật (`--mount-condition` bắt buộc khi chạy thật). Chỉ số chính là `total_moves`. τ bắt buộc trong `eval_reloc`. Thêm `--pwm-step-deg`, `--noise-from`, và dọn J cũ (`*.stale`) | `sim/virtual_rig.py`, `run_reloc_trials.py`, `eval_reloc.py` |
| R8 | `8ecc00b` | `capture_session.py`: in vùng di chuyển, thời gian và dung lượng rồi đòi xác nhận `yes`. Kiểm tra đĩa (1,2×, đo lại sau khung đầu). Thêm lệnh con `awb` và `--awb-from` (thiếu AWB khi chạy thật thì báo lỗi), `--pulse-delay-us`. `release_servos` **chỉ nhả pan**, không bao giờ nhả tilt (cả `main_app`) | `embed/tools/capture_session.py`, `adapters/hardware_controller.py`, `adapters/camera_manager.py` |
| R9 | `5d0338c` | Tài liệu: dấu của `rotvec(ΔR)` (FRAMES_AND_UNITS §4); đính chính REPORT §5.5 (giới hạn là rơ và vùng chết, không phải lượng tử hóa); mục "Trước mỗi phiên trên rig"; mục changelog này | `docs/cita/*` |
| R10 | `bb7b9a2` | Test snapshot cho bảng E1/E2/E3 (`.md` + `.tex`, vi/en): đúng cột, thứ tự hàng P0, P1, P2, P3, P3v, P4, và ô "—". Sửa lỗi `--out` có dấu chấm (ví dụ `eval_v1.2` bị `with_suffix` cắt thành `eval_v1.json` và có thể ghi đè kết quả khác) ở `eval_pose`/`eval_reloc`/`eval_change`/`make_tables` | `tests/cita/test_tables_snapshot.py`, `tools/experiments/_common.py` |
| R5 (bổ sung) | `c27503c` | Phát hiện khi smoke: `fallback_rate` chỉ áp dụng cho phương pháp lai; M1/M2 hiện "—" thay vì "100%" | `eval_pose.py` |
| R7 (bổ sung) | `93ef8d3` | Phát hiện khi smoke: `eval_reloc` cảnh báo khi τ của bộ điều khiển lỏng hơn τ chấm (giá trị giữ chỗ 10 mm trong `C-*`) | `eval_reloc.py` |
