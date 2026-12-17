# CODE PLAN v1.4 – sửa code theo giai đoạn, có cổng duyệt (thay CODE_PLAN v1.3)

> **Ngày:** 14/12/2026.
> **Điểm xuất phát:** `cita-exp-v1.2` (`61b14e3`) + bản vá tài liệu (`cita/research-v2`).
> **Phục vụ:** `PLAN_v2.1.md`.
>
> **Vì sao có v1.4.** Ngày 14/12 người dùng duyệt v1.3 ("Được rồi") và yêu cầu thêm:
> - **tái cấu trúc thư mục, refactor trước khi sửa;**
> - **chia giai đoạn;**
> - **không over-engineering.**
>
> **v1.4 = v1.3 cộng thêm:**
> - đánh giá cách chia giai đoạn (§1);
> - phạm vi tái cấu trúc (§2);
> - phạm vi refactor (§3);
> - giai đoạn C0–C5 có cổng duyệt (§4);
> - danh sách K rút gọn theo R5 (§5).
>
> **Quy ước:**
> - Giờ = giờ làm của agent, đã gồm viết test [GĐ].
> - Ưu tiên: **B** = bắt buộc, **T** = tùy chọn, **✗** = đã cắt.
>
> **Tài liệu liên quan:**
> - prompt giao việc: `agent/PROMPT_SUA_CODE_v1.4.md`;
> - cách dựng môi trường cho agent: `agent/HUONG_DAN_AGENT.md`;
> - danh sách kiểm cho người duyệt cổng: `checklists/CL6_cong_code.md`.

---

## 0. Nguyên tắc

### 0.1 Ràng buộc cứng (giữ từ các đặc tả trước)

- **File `.env*`:** không đọc, in hay commit giá trị trong `.env*`, kể cả `.env.example`. Tên biến lấy từ code (`getenv`, `_env_*`).
- **Phạm vi:** không sửa `ai_module/**`, `client/**`, logic suy luận YOLO.
- **Hồi quy:** `pbl_legacy`, P0, C-A vẫn khớp `cita-baseline`. Không sửa file kỳ vọng hồi quy.
- **Mặc định = hành vi cũ:** mọi tính năng mới nằm sau profile hoặc cờ.
- **Không động phần cứng thật trong test:** dùng FakeKit, FakeGPIO, FakeCamera, `--dry-run`.
- **Thư viện:**
  - Python 3.11;
  - không thêm thư viện; chỉ dùng numpy, scipy, OpenCV, scikit-image, PyYAML đang có;
  - matplotlib chỉ dùng khi môi trường đã có sẵn.
- **Commit và tag:**
  - commit nhỏ, đặt tên `[cita][v1.4][Cx|Hn|Kn] …`;
  - không tự push;
  - tag của code chỉ tạo sau khi P duyệt cổng;
  - tag giao thức, tham số, dữ liệu, ngưỡng, kết quả do P tạo.
- **Đọc được dữ liệu cũ:** code mới phải đọc được `cita.session.v1`, `cita.pairs.v1`, `cita.trial.v1`. Dữ liệu E0 được chụp bằng v1.2.

### 0.2 Chống over-engineering (luật cho agent)

- **Không thêm:** framework; lớp trừu tượng nhiều tầng; plugin; DI container; viết lại theo async; CLI framework mới; file cấu hình mới khi chưa có ai dùng.
- **Không đổi tên, không di chuyển file Python.** Ngoại lệ duy nhất: việc có trong bảng §2.
- **Refactor:**
  - chỉ ở 6 điểm nóng của §3;
  - mỗi điểm có **test đặc tính viết trước** (giai đoạn C0).
- **Không "dọn":** code ngoài phạm vi CITA (routes, services, models, Flutter, AI) giữ nguyên, kể cả khi thấy chỗ chưa đẹp. Ghi những chỗ đó vào báo cáo, mục "nợ kỹ thuật".
- **Không tối ưu hiệu năng khi chưa đo.**
- **Mỗi tính năng có đúng một cờ hoặc một profile.** Không thêm tùy chọn "phòng khi cần".
- **Khi nghi ngờ:** dừng, ghi câu hỏi vào báo cáo cổng. Không tự đoán ý người dùng.

---

## 1. Đánh giá phương án chia giai đoạn

### 1.1 Các ràng buộc chi phối quyết định

- **Lịch phần cứng:**
  - 15/12: nhóm cài lại Pi và bắt đầu E0. E0.7 cần servo, nên chạy trên v1.2. (16/12: bỏ – đã tháo pan-tilt, E0.7 cắt, mọi lần chụp dùng `cita-capture-v1.4` – xem PLAN §14.)
  - 16–18/12: chụp E1 và E3.
  - 19/12: chụp E2.
- **Tách luồng được (R5-E1):** dữ liệu chụp không phụ thuộc code phân tích mới, chỉ phụ thuộc K1 và K15 (an toàn, tiện ích).
- **Lưới chứng minh code cũ không đổi:**
  - test hồi quy `pbl_legacy`/P0;
  - 170 test hiện đang xanh (Linux, 14/12; 1 test bị skip).
- **Người duyệt:** P là người duyệt chính và cũng bận chụp E0 ngày 15–16/12. Vì vậy mỗi cổng phải duyệt được trong ≤ 30 phút.

### 1.2 Ba phương án

| | A. Làm một lần (big-bang) | B. Làm dần qua các cổng, tách luồng (**chọn**) | C. Làm tính năng trước, dọn sau |
|---|---|---|---|
| Cách làm | Tái cấu trúc + refactor toàn bộ → làm tính năng → mới chụp | C0 lưới an toàn → C1 tái cấu trúc (tài liệu, cấu hình, env) → C2 refactor giữ hành vi (Pi trước) → C3 tính năng (Pi trước) → C4 ổn định → C5 tài liệu. Việc chụp chạy song song bằng code đã khóa | Làm K1…K15 trên code hiện tại; refactor sau khi nộp bài |
| Có chặn việc chụp không | Có, 3–4 ngày | Không. E0 chạy trên v1.2; từ 16/12 chạy trên `cita-capture-v1.4` | Không |
| Rủi ro hồi quy | Cao: đụng mọi import, Docker, CI, code của thành viên AI | Thấp: mỗi bước có test đặc tính và test hồi quy | Thấp–vừa |
| Đáp ứng yêu cầu "refactor trước khi sửa" | Có | Có, ở mọi chỗ mà tính năng chạm tới | Không |
| Công [GĐ] | ~90–110 giờ | ~64 giờ | ~50 giờ |
| Kết luận | **Loại:** không vừa 15 ngày, rủi ro cao | **Chọn** | Dự phòng khi G2 trễ quá ½ ngày |

### 1.3 Vì sao không tái cấu trúc toàn bộ code

- **Cấu trúc hiện tại đã phân tầng:**
  - server: `app/{api,core,modules,experiments,services}`, `tools/experiments`, `tests`, `configs/profiles`;
  - Pi: `device_agent/{adapters,runtime}`, `tools`.
- **Import trên Pi dễ vỡ:** code Pi import phẳng (`from adapters…`), dựa vào `sys.path` và `PYTHONPATH=.`. Dời file là hỏng cả agent lẫn `capture_session`.
- **Nhiều nơi trỏ vào đường dẫn hiện tại:** `EXPERIMENT_CODE_GUIDE`, RUNBOOK, Docker, CI, snapshot test và tài liệu deploy.
- **Cân nhắc:** dời code không đem lại lợi ích gì cho paper, nhưng làm lịch có nguy cơ trễ.
- → Việc tái cấu trúc code sâu được ghi thành nợ kỹ thuật, làm **sau 29/12** (§7.3).

---

## 2. Phạm vi tái cấu trúc (giai đoạn C1)

| # | Việc | Lý do | Ảnh hưởng | Cách giữ tương thích |
|---|---|---|---|---|
| S1 | `docs/cita/` chia thư mục: `setup/`, `checklists/`, `agent/`, `research/`, `archive/`, kèm `README.md` mục lục | Tài liệu tăng nhanh; người mới đọc đúng thứ tự | Liên kết trong tài liệu | Đã làm trong bản vá tài liệu 14/12. Agent chỉ kiểm liên kết và chuỗi `docs/cita/...` trong code (vd. `e0_stereo_check.py` trỏ `CHANGELOG_CITA.md`, file này vẫn giữ chỗ cũ) |
| S2 | Bỏ theo dõi `server/.env`, `server/.env.docker`, `embed/device_agent/.env` (`git rm --cached`; `.gitignore` đã có sẵn các luật này nhưng file vẫn bị theo dõi); thêm `server/.env.example` chỉ chứa **tên** biến lấy từ code | Repo public đang chứa file env | Sau khi pull commit này, **git xóa file `.env` trong thư mục làm việc** của người khác và của Pi | **Chỉ làm khi P xác nhận** (a) nhóm đã đổi khóa, (b) mọi người đã sao lưu `.env`. Ghi bước khôi phục vào SETUP §5.6. Đã có sẵn `server/env.docker.example` và `embed/device_agent/.env.example` |
| S3 | `embed/requirements-pi.txt`: ghim `adafruit-circuitpython-servokit==1.3.24`, `paho-mqtt==2.2.0`, `requests==2.34.2` | Cài Pi tái lập được (R5-A3) | Không | Thêm mới. Ghi chú trong file: numpy, opencv, picamera2, RPi.GPIO cài bằng **apt** |
| S4 | `server/configs/rig/`: chỗ cho `gt_odometry.yaml` (K13) và `noise_model.yaml` (E0) khi các file này được tạo | Tách cấu hình rig khỏi profile phương pháp | Đường dẫn mặc định của K13/`e0_noise` | Tham số dòng lệnh vẫn cho chọn đường dẫn khác; không tạo file rỗng |
| S5 | `README.md` gốc: thêm mục "Nghiên cứu CITA 2027 → `docs/cita/README.md`" | Có một điểm vào duy nhất | Không | — |

**Không làm** (ghi rõ để agent không tự làm):
- di chuyển hoặc đổi tên `embed/device_agent/**`, `embed/tools/**`, `server/app/**`, `server/tools/**`;
- dời `DEPLOY_INSTRUCTION.md`, `SYSTEM_INSTRUCTION.md`, `artifact_db.sql` khỏi thư mục gốc;
- sửa `client/**`, `ai_module/**`, `docker-compose.yml`, `Dockerfile`, CI.

---

## 3. Phạm vi refactor (giai đoạn C2): 6 điểm nóng, giữ nguyên hành vi

| # | File | Vấn đề hiện tại | Refactor (hành vi mặc định không đổi) | Mở đường cho |
|---|---|---|---|---|
| H1 | `embed/device_agent/adapters/hardware_controller.py` | `__init__` luôn tạo `ServoKit` và gọi `go_home()`; servo và slider gắn chặt trong một lớp | Gom việc khởi tạo và lệnh servo vào các phương thức riêng, có tham số `servo_enabled=True` (mặc định giữ hành vi cũ). Gom 4 chân GPIO vào một chỗ. Không đổi tên hàm public | K1 |
| H2 | `embed/tools/capture_session.py` (`Rig`) | `goto()` luôn gọi `approach_pan_tilt`; giới hạn hành trình đối xứng (`max_travel_mm`); đoạn chụp k khung lặp lại ở nhiều lệnh con | Tách `_capture_frames()` dùng chung. Giới hạn hành trình thành `(min, max)` cho từng trục; mặc định ±`max_travel_mm`, như cũ. `goto()` gọi servo qua một hàm có kiểm cờ | K1, K15 (`manual`, `jog`) |
| H3 | `embed/device_agent/runtime/main_app.py` | `reset_position`/`go_home` khi chụp (dòng ~540, ~987, ~1049); `_handle_compound_move` luôn gửi lệnh pan-tilt | Mọi lệnh servo đi qua `HardwareController`, nơi đã có cờ. `AppConfig.servo_enabled` đọc từ env `SERVO_ENABLED` (mặc định `1`) | K1 |
| H4 | `server/app/experiments/profiles.py` | Chưa có section `rig`; `PoseSection.methods` cố định | Thêm section `rig` (mặc định 4 trục, servo bật) và chỗ cho `orientation_lock` (mặc định `none`). **`profile_hash` của các profile cũ không đổi** (bỏ qua section mặc định khi băm) | K2, K7a |
| H5 | `server/app/modules/artifact_pose/control.py` | `AXES` cố định 4 trục; `ActuatorCommand.to_move_payload` luôn có `yaw_delta`, `pitch_delta` | `active_axes` lấy từ profile (mặc định 4 trục). Payload chỉ chứa các trục đang bật, **và chỉ khi** cờ mới được bật | K7a |
| H6 | `server/app/modules/artifact_pose/solver.py` (`refine_pose_blocks`), `covariance.py` (`pose_covariance`) | Cố định 6 tham số pose | Thêm tham số tùy chọn `fixed_R=None`, `rot_prior=None`; khi là `None` thì chạy đúng đường cũ, kết quả trùng từng bit. Covariance nhận được số tham số rút gọn | K2 |

**Test đặc tính** (viết ở C0, trước khi refactor; giữ nguyên tới hết C4):
- `HardwareController` với FakeKit/FakeGPIO: chuỗi lệnh servo và GPIO khi khởi tạo, khi gọi `go_home`, khi di chuyển slider.
- `Rig.goto`: các lệnh slider và servo được phát ra.
- `ActuatorCommand.to_move_payload`: các khóa và giá trị.
- `profile_hash` của mọi profile trong `server/configs/profiles/`.
- `refine_pose_blocks` và `pose_covariance` trên một bộ dữ liệu tổng hợp cố định: sai khác < 1e-9.

**Không refactor:**
- `app/api/**`, `app/services/**`, `app/models/**`, `native/**`, `sim/**`;
- `change_detection/**`, ngoại trừ việc thêm PN ở K5;
- `ground_truth/**`, ngoại trừ K13.

---

## 4. Giai đoạn C0–C5 và cổng duyệt

| Giai đoạn | Nội dung | Đầu ra | Cổng (người duyệt) | Giờ [GĐ] | Hạn [GĐ] |
|---|---|---|---|---|---|
| **C0 – Lưới an toàn** | Tạo nhánh `cita/v1.4-dev`. Ghi kết quả `pytest -q` và `compileall`. Viết test đặc tính cho H1–H6. Xác nhận `pbl_legacy`/P0 khớp | Commit test; báo cáo G0 | **G0** (P): test mới xanh **trên code cũ**; không file nguồn nào đổi | 3 | 15/12 trưa |
| **C1 – Tái cấu trúc** | S1–S5 (§2); S2 chỉ làm khi P đã xác nhận | Mỗi S một commit; báo cáo G1 kèm `git diff --stat` | **G1** (P): test xanh; không có thay đổi nào ngoài §2 | 2 | 15/12 chiều |
| **C2 – Refactor giữ hành vi** | C2a: H1–H3 (Pi). C2b: H4–H6 (server), làm sau G3a | Mỗi H một commit; báo cáo G2a, G2b | **G2a / G2b** (P): test đặc tính C0 **không bị sửa** và vẫn xanh; test hồi quy khớp; `profile_hash` cũ không đổi | 6 | G2a: 15/12 tối; G2b: 16/12 chiều |
| **C3a – Tính năng cho Pi** | K1, K15 | Hướng dẫn cập nhật Pi; tag `cita-capture-v1.4` (agent tạo sau khi G3a đạt) | **G3a** (P, R): dry-run phát 0 lệnh servo. Trên Pi thật: `jog` 5 mm đúng chiều; `manual` chụp đủ số khung; giới hạn hành trình chặn lệnh vượt vạch. (16/12: G3a = `RUNBOOK_v2` §1.1 A – xem PLAN §14) | 6 | 16/12 trưa |
| **C3b – Tính năng phân tích** | K13 → K3 → K14 → K2 → K5 → K4 → K11 → K7a → K6 → K12 | Mỗi K một hoặc vài commit, có test | **G3b** (P): mỗi K đạt test nghiệm thu ở §5; smoke offline E1, E3 và E2 (rig ảo) chạy hết | ~43 | K13, K3, K14: 16/12; K2, K5, K4: 17/12; còn lại: 18/12 chiều |
| **C4 – Ổn định** | Vòng ổn định ở §6 | Báo cáo G4 | **G4** (P): 2 vòng liên tiếp đạt → agent tạo tag `cita-exp-v1.4`; R cập nhật Pi | 4 | 18/12 tối |
| **C5 – Tài liệu** | Thuộc K12: `RUNBOOK_v2`, `FREEZE_PROTOCOL`, `FRAMES_AND_UNITS`, `EXPERIMENT_CODE_GUIDE` (lệnh mới), `CHANGELOG_CITA`, `REPORT_AGENT` | — | Duyệt cùng G4 | (nằm trong K12) | 18/12 |

**Quy trình ở mỗi cổng:**
- Agent dừng lại và gửi báo cáo theo mẫu ở §6 của prompt.
- Agent chờ P trả lời "duyệt Gx" hoặc yêu cầu sửa.
- P duyệt theo `checklists/CL6_cong_code.md`.

**Sau G4:**
- chỉ sửa lỗi, và mỗi lần sửa phải có test;
- không thêm tính năng cho tới khi có `cita-results-v1`.

**Thứ tự tổng:**

C0 → **G0** → C1 → **G1** → C2a (H1–H3) → **G2a** → K1 → K15 → **G3a** → C2b (H4–H6) → **G2b** → K13 → K3 → K14 → K2 → K5 → K4 → K11 → K7a → K6 → K12 → **G3b** → C4 → **G4**

- H4–H6 làm sau G3a để phần Pi đến tay nhóm sớm. H4–H6 không ảnh hưởng tới code Pi.

---

## 5. Danh sách K (rút gọn theo R5)

| # | Mục | Phục vụ | Ưu tiên | Giờ | Giai đoạn | Khác với v1.3 |
|---|---|---|---|---|---|---|
| K1 | Chế độ không servo (**phía Pi**) + giới hạn hành trình bất đối xứng | Mọi lần chụp sau E0.7 (16/12: mọi lần chụp, kể cả E0 – xem PLAN §14) | B | 3 | C3a | Thêm giới hạn hành trình (R5-A1). Phần server chuyển sang K7a |
| K15 | `capture_session manual` + **`jog`** | E2; đưa bàn trượt về vạch | B | 3 | C3a | Thêm `jog` (R5-A1) |
| K13 | GT-A theo số bước slider | E1 (H1b), E0.5 | B | 4 | C3b | — |
| K3 | Độ lệch thật của cặp ảnh; `cita.pairs.v2` | E3 | B | 3 | C3b | Bỏ `rotation` vật lý và `relief` |
| K14 | Cặp quay bán tổng hợp | E3 (H2a), E1 (χ²) | **B** | 3 | C3b | Từ N lên B (R5-B3, R5-B4) |
| K2 | M4-T / M5-T + kiểm định χ² | E1 (H1b), E2 (phụ) | B | 8 | C3b | Test χ² trên khung quay của K14 |
| K5 | PN / PN+ (Nishidate, cài lại) | E3 (H3) | B | 3 | C3b | — |
| K4 | Đường chịu lệch, τ*, chỉ số đầu vào AI, `make_figures` | E3, E2 | B | 7 | C3b | Bỏ ES |
| K11 | Công cụ đóng băng dữ liệu và kết quả | Đóng băng | B | 3 | C3b | — |
| K7a | Điều khiển 2 trục + **phần server của chế độ không servo** | E2 (c) | B | 3 | C3b | Nhận phần server của K1; hướng trục lấy từ `gt_odometry.yaml` |
| K6 | Công cụ E2 chạy trên laptop, gọi Pi qua SSH/scp | E2 | B | 6 | C3b | Bỏ đường server/MQTT/DB (R5-B5) |
| K12 | Tài liệu | Bàn giao | B | 3 | C3b/C5 | Thêm lệnh mới vào `EXPERIMENT_CODE_GUIDE` |
| K8 | `bench_runtime` trên Pi (16/12: cắt – xem PLAN §14) | Cột thời gian Pi ở T2 | T | 3 | Sau G4 | Từ N xuống T |
| K7b | Jacobian 2 trục + rig ảo | — | ✗ | — | — | Cắt (R5-B5) |
| K9 | Mở rộng `synth.py` | — | ✗ | — | — | Cắt (R5-B1) |
| K10 | Biến thể ORB/AKAZE trong P2 | — | ✗ | — | — | Cắt |

**Tổng [GĐ]:**
- C0–C2: ~11 giờ;
- K bắt buộc: ~49 giờ;
- C4: ~4 giờ;
- cộng lại ≈ **64 giờ**; K8 tùy chọn thêm 3 giờ.

### K1 – Chế độ không servo, phía Pi (B, 3 giờ, C3a)

- **Mục đích:**
  - D1: không bao giờ phát PWM tới servo, kể cả lệnh về home lúc khởi động;
  - ghi trạng thái này vào manifest và log;
  - giới hạn hành trình theo vạch xuất phát (R5-A1).
- **Thay đổi theo file** (dựa trên chỗ tách đã làm ở H1–H3):
  - `hardware_controller.py`:
    - khi `servo_enabled=False`: không tạo `ServoKit`; không gọi `go_home()` trong `__init__`;
    - `set_pan_tilt`, `approach_pan_tilt`, `release_servos`, `go_home` thành no-op và ghi log `[SERVO] disabled`;
    - `servo_command_log` rỗng; `current_yaw/pitch` giữ giá trị danh nghĩa.
  - `runtime/main_app.py`:
    - đọc env `SERVO_ENABLED`, mặc định `1` (hành vi cũ);
    - khi tắt: bỏ qua `yaw_delta`/`pitch_delta` (cảnh báo nếu khác 0); thêm `servo_enabled: false` vào ACK; `reset_position()` chỉ đưa slider về home.
  - `capture_session.py`:
    - cờ `--servo-disabled`; khi bật cờ:
      - `Rig.goto()` không gọi servo;
      - mặc định của `grid` đổi thành `--pan 0 --tilt 0` (mặc định cũ là `-4,0,4`);
      - chỉ báo lỗi khi người dùng **tự truyền** `--pan`/`--tilt` khác 0, hoặc `settle/repeat --axis pan|tilt`;
      - `grid` mặc định bật `--return-home`;
      - manifest ghi `servo_enabled`.
    - Cờ `--x-range-mm MIN,MAX` và `--z-range-mm MIN,MAX`:
      - tính so với vạch xuất phát;
      - mặc định ±`max_travel_mm`, giữ hành vi cũ;
      - lệnh vượt giới hạn thì thoát với mã khác 0 và thông báo rõ.
- **Test nghiệm thu:**
  - `HardwareController(servo_enabled=False, kit=FakeKit())` → 0 lệnh servo;
  - `capture_session --dry-run --servo-disabled grid --x -10,0,10 --z 0` → 0 lệnh servo; manifest có `servo_enabled: false`;
  - `--servo-disabled grid --pan 2` → thoát với mã khác 0;
  - `--x-range-mm -60,130` + `grid --x -70` → thoát với mã khác 0;
  - test đặc tính và test hồi quy không đổi.

### K15 – `capture_session manual` và `jog` (B, 3 giờ, C3a)

- **`manual --label <tên> --frames k [--prompt "<việc cần làm>"] [--yes]`:**
  - in hướng dẫn; chờ Enter (hoặc bỏ qua chờ nếu có `--yes`);
  - chụp k khung, **không di chuyển phần cứng**;
  - manifest ghi `role: manual`, nhãn, ghi chú, người thao tác (`--operator`), thời gian.
  - Dùng cho các bước E2 và mọi lần chụp thủ công.
- **`jog --x <mm> --z <mm>`:**
  - dịch tương đối từ vị trí hiện tại; không chụp;
  - cần `--i-know-hardware-moves` (hoặc chạy `--dry-run`); tôn trọng `--x-range-mm`/`--z-range-mm`;
  - in số bước đã chạy; ghi một dòng vào `jog_log.jsonl`.
  - Dùng để: đưa bàn trượt về vạch; xác định chiều + của trục; nhận lệnh từ K7a trong E2.
- **Test:**
  - dry-run với stdin giả → manifest có trường mới;
  - `jog` dry-run → FakeGPIO nhận đúng số xung và đúng chiều;
  - `jog` vượt giới hạn → bị chặn.

### K13 – GT-A theo số bước slider (B, 4 giờ)

- **`tools/experiments/fit_gt_odometry.py`:**
  - đầu vào: phiên E0.6 (lưới X, Z có GT-B);
  - ước lượng hướng trục a_x, a_z trong hệ camera và hệ số thang, bằng bình phương tối thiểu bền vững;
  - đầu ra: `server/configs/rig/gt_odometry.yaml`, kèm sha256 phiên nguồn, phần dư RMS và CI.
- **`eval_pose.py --gt odometry|board|both`:**
  - với GT-A, pose GT của mỗi vị trí = x_cmd·a_x + z_cmd·a_z (quay = 0); chỉ áp dụng cho vị trí chỉ tịnh tiến;
  - ghi "sàn GT" (phần dư E0.5) vào `eval.json`.
- **Chống rò rỉ:** từ chối `gt_odometry.yaml` nếu file được ước lượng từ phiên nằm trong tập đánh giá.
- **Test:**
  - dữ liệu tổng hợp với trục lệch 5° và sai thang 0,5% → ước lượng sai < 0,1° và < 0,05%;
  - `eval_pose --gt both` chạy hết.

### K3 – Độ lệch thật của cặp ảnh E3 (B, 3 giờ)

- **Công cụ:** `tools/experiments/measure_pair_offsets.py`.
- **Nguồn GT:**
  - GT-B (bảng) cho mọi cặp;
  - thêm GT-A cho cặp `translation` (khi đã có `gt_odometry.yaml`);
  - cặp bán tổng hợp lấy độ lệch từ metadata của K14.
- **Ghi vào `pairs.json` (`cita.pairs.v2`):**
  - `offset_type` ∈ {none, translation, rotation_synth, replacement};
  - `offset_t_mm` [x, y, z] + `offset_t_norm_mm`; `offset_R_deg` [x, y, z] + `offset_R_norm_deg`;
  - `gt_source`, `surface` ∈ {matte, glossy, framed}, `stage`, `lighting`, `print_id`.
- **Tương thích:** vẫn đọc được `cita.pairs.v1`.
- **Test:**
  - cặp tổng hợp có pose biết trước → sai số offset < 0,1 mm và < 0,01°;
  - file v1 vẫn chạy được `eval_change`.

### K14 – Cặp quay bán tổng hợp (B, 3 giờ)

- **Công cụ:** `tools/experiments/make_rotation_pairs.py`.
- **Cách tạo:**
  - từ mỗi ảnh lệch 0, tạo ảnh mới bằng `remap` theo chuỗi: khử méo → H = K R K⁻¹ → tạo lại méo;
  - R lấy từ danh sách yaw/pitch 0,5–4°.
- **Ghi lại:** `offset_type: rotation_synth`, R thật, sha256 ảnh nguồn.
- **Dùng cho:**
  - E3 (H2a);
  - kiểm định χ² của M4-T trên khung E1.
- **Test:**
  - quay ngược (−R) khôi phục ảnh gốc trong vùng hợp lệ (PSNR > 35 dB);
  - P2 trên cặp không đổi bán tổng hợp cho `roi_afd_px` < 0,5.

### K2 – M4-T / M5-T (B, 8 giờ)

- **Profile:**
  - `PoseSection` (đã mở chỗ ở H4) thêm method `M4-T`, `M5-T`;
  - section `orientation_lock: {mode: none|hard|soft, sigma_deg: 0.05, ref: golden|session_first, test: chi2|none, alpha: 0.01}`.
- **Solver** (dựa trên chỗ mở ở H6): `refine_pose_blocks(..., fixed_R=None, rot_prior=None)`.
  - Bản cứng: chỉ ước lượng t (3 tham số), R = R_ref; khởi tạo t từ tâm camera của nghiệm 6 bậc tự do (t = −R_ref·C).
  - Bản mềm: thêm 3 phần dư prior r_p = log(R R_refᵀ)/σ_R (rad) vào `stacked_residual`.
- **`methods.py` – `_hybrid_locked`:**
  - chạy M4 (6 bậc tự do) trước, sau đó chạy bản khóa;
  - kiểm định:
    - bản cứng: Δcost = cost_khóa − cost_6dof (đã làm trắng); bác khóa khi Δcost > χ²₃(1−α);
    - bản mềm: bác khóa khi θᵀ(Σ_θ + σ_R² I)⁻¹θ > χ²₃(1−α), θ = log(R̂ R_refᵀ) của lời giải 6 bậc tự do, Σ_θ = hiệp phương sai của θ, α = 0,01 (chốt tại G3b; bản ‖θ‖/σ_R cũ bác nhầm vị trí chỉ tịnh tiến);
  - khi khóa bị bác: trả kết quả 6 bậc tự do, status `accepted_lock_rejected`, ghi `extra.lock_test`.
- **Hiệp phương sai:** tính cho tham số rút gọn; bản mềm thêm hàng prior vào J.
- **`ref: session_first`:** R_ref = hướng M5 trên k khung đầu của phiên (cho E2, phân tích phụ).
- **Đăng ký:**
  - registry và profile `M4-T.yaml`, `M4-T-hard.yaml`, `M5-T.yaml`;
  - `eval_pose`: họ so sánh chính `M4-M3, M4-M1, M4-T-M4, M4-M2`, cộng họ phụ;
  - `make_tables`: cập nhật `E1_ORDER`.
- **Test:**
  - vị trí chỉ tịnh tiến (tổng hợp) → e_t(M4-T) < e_t(M4) trên ≥ 80% vị trí;
  - khung quay K14 ≥ 0,5° → khóa bị bác ≥ 80%;
  - bản mềm với σ_R → 0 khớp bản cứng; σ_R lớn khớp 6 bậc tự do (sai < 1e-6);
  - Monte Carlo: độ phủ 2σ của bản cứng ∈ [0,9; 1,0] khi nhiễu đúng mô hình.

### K5 – Baseline Nishidate `PN` (B, 3 giờ)

- **`PN` trong `change_detection/pipelines.py`:**
  - Lab + CLAHE cho cả hai ảnh (dùng `photometric clahe_lab` đã có);
  - ECC `MOTION_HOMOGRAPHY`, khởi tạo đơn vị, nhiều mức;
  - |ΔL| → làm mờ → ngưỡng τ_PN (chọn trên val) → mở hình thái → diện tích tối thiểu (mm²).
- **`PN+`:** khởi tạo ECC từ SIFT-RANSAC. Đây là mở rộng của nhóm, dùng cho ablation.
- **Đăng ký:** profile `PN.yaml`, `PN+.yaml`; thêm vào registry; `calibrate_thresholds` chấp nhận PN.
- **Ghi công:**
  - docstring và bảng ghi "our reimplementation";
  - liệt kê giả định (tham số CLAHE, kiểu ngưỡng), vì chưa đọc toàn văn. P sẽ đọc toàn văn ngày 15/12 và báo lại.
- **Test:**
  - cặp tổng hợp lệch nhỏ (≤ 10 px) → PN căn được và phát hiện hư hại;
  - lệch lớn → PN báo ECC thất bại (đúng bản chất camera cố định), còn PN+ căn được.

### K4 – Đường chịu lệch, đầu vào AI, hình (B, 7 giờ)

- **`eval_change.py`:**
  - nhóm theo (`offset_type`, `surface`, `lighting`); mức lệch theo giá trị **đo được**;
  - chỉ số:
    - FAR (CI Wilson);
    - FAR_out;
    - số vùng dương tính giả trên mỗi ảnh;
    - `image_score` (trung vị + CI bootstrap theo `print_id`);
    - recall vùng;
    - **recall vùng ứng viên**;
    - **số ứng viên trên mỗi ảnh**;
  - τ*_t theo PLAN_v2.1 §4 E3;
  - TOST cho H2a; hiệu độ dốc cho H2b;
  - kiểm chéo bằng cặp `replacement`.
- **Chỉ số đầu vào AI:** nằm trong khối riêng `ai_input_quality`, không trộn với chỉ số YOLO.
- **`make_tables.py`:** cột mới; thêm bảng E3-tol.
- **`make_figures.py`** (mới):
  - vẽ F2, F3, F4 từ file eval;
  - nếu môi trường có matplotlib thì vẽ bằng matplotlib; nếu không thì xuất CSV + script vẽ;
  - không thêm matplotlib vào requirements của server.
- **Test:**
  - dữ liệu giả có quan hệ biết trước → TOST và độ dốc đúng chiều;
  - snapshot cho các bảng mới.

### K11 – Công cụ đóng băng (B, 3 giờ)

- **`freeze_data.py`:**
  - kiểm sha256 từng ảnh so với manifest;
  - sinh `DATA_MANIFEST.json`, có danh sách phiên `excluded` kèm lý do;
  - có chế độ `--verify`.
- **`freeze_results.py`:**
  - sinh `RESULTS_MANIFEST.json` (sha256, commit, `profile_hash` lấy từ log);
  - có chế độ `--verify`.
- **Test:**
  - sửa 1 byte ảnh → `--verify` báo lỗi;
  - thêm phiên mới sau khi đóng băng → bị phát hiện.

### K7a – Điều khiển 2 trục + phần server của chế độ không servo (B, 3 giờ)

- **Profile:**
  - section `rig: {servo_enabled, active_axes}` (đã mở ở H4);
  - profile mới `C-2A.yaml` (`servo_enabled: false`, `active_axes: [x_mm, z_mm]`).
- **`control.py`:**
  - khi servo tắt: mọi `ActuatorCommand` có `yaw_delta = pitch_delta = 0` (assert);
  - `FixedMappingController.step` bỏ pha quay; `legacy_step` giữ nguyên.
- **`TwoAxisController`:**
  - D = [a_x a_z] lấy từ `gt_odometry.yaml` (dự phòng: a_x từ `commanded_epipolar` của golden);
  - lệnh u = (DᵀD)⁻¹Dᵀ·d, với d = ΔR·(−c) là độ dịch cần thiết, biểu diễn trong hệ camera hiện tại (d đã mang dấu của độ dịch cần thiết nên không thêm dấu trừ; tương đương u = −(DᵀD)⁻¹Dᵀ·ΔR·c; chốt tại G3b);
  - phần dư vuông góc (chủ yếu theo Y) báo bằng `uncontrollable_residual_mm`;
  - không có pha quay;
  - lệnh vượt giới hạn hành trình → trạng thái `out_of_range`.
- **Test:** mô hình đế dịch + yaw 10°, lệch (20, 0, 15) mm → hội tụ ≤ 3 vòng tới < 1 mm khi nhiễu 0,3 mm.

### K6 – Công cụ E2 trên laptop (B, 6 giờ)

- **`tools/experiments/guide_placement.py`:**
  - đầu vào: 1–3 ảnh + golden;
  - tính pose bằng M5, 6 bậc tự do;
  - in hướng dẫn bằng tiếng Việt, theo ngôn ngữ của rig, ví dụ:
    - "xoay đế 1,2° theo chiều kim đồng hồ (nhìn từ trên)";
    - "dời đế 8 mm sang phải";
    - "đẩy vào 5 mm";
  - độ cao (Y) chỉ cảnh báo;
  - ngưỡng dừng [MT]: |yaw| < 0,5°; |X| và |Z| nhỏ hơn hành trình dự trữ của slider;
  - ghi kết quả ra JSON.
- **`tools/experiments/run_replacement_trials.py`** (chạy trên laptop):
  - đọc danh sách lệch ban đầu có seed;
  - với mỗi lần thử:
    - **(a)** nhắc người thao tác → `ssh <pi> "<python> tools/capture_session.py … --servo-disabled manual --frames 3 --yes"` → `scp -r` phiên về `server/data/sessions/E2/` → đo bằng GT-B;
    - **(b)** in hướng dẫn, tối đa 3 vòng: người chỉnh đế → chụp → đo;
    - **(c)** K7a tính lệnh → `ssh … jog --x … --z …` → chụp → đo, tối đa 3 vòng;
  - ghi log `E2r` (`cita.trial.v1`) và cặp `replacement` cho E3;
  - **không dùng MQTT, server, DB.**
- **`tools/experiments/eval_replacement.py`:**
  - lệch còn lại sau từng bước; tỉ lệ nằm trong τ*_t;
  - McNemar / kiểm định dấu chính xác + Wilcoxon (Holm);
  - thời gian, số lệnh.
- **Test:**
  - chế độ `--virtual` (mô hình đế dịch + yaw, không SSH) → luồng a/b/c chạy hết, log đủ trường;
  - `--dry-run` không động phần cứng;
  - lệnh SSH được dựng đúng (kiểm chuỗi lệnh, không chạy thật).

### K12 – Tài liệu (B, 3 giờ)

- `RUNBOOK_v2.md`: lệnh từng bước; tham chiếu `checklists/CL4`, `CL5`.
- `FREEZE_PROTOCOL.md`: theo PLAN_v2.1 §7.4.
- `FRAMES_AND_UNITS.md`: rig 2 trục; trục Z theo kết quả E0.4; vạch xuất phát; quy ước offset.
- `EXPERIMENT_CODE_GUIDE.md`: thêm `--servo-disabled`, `manual`, `jog`, `--x-range-mm`.
- `CHANGELOG_CITA.md`: `cita-capture-v1.4`, `cita-exp-v1.4`.
- `REPORT_AGENT.md`: thêm mục "Đợt v1.4".

### K8 – `bench_runtime.py` trên Pi 4 (T, 3 giờ, sau G4)

(16/12: cắt – xem PLAN §14.)

- **Đo:**
  - thời gian từng phương pháp pose và pipeline tới `AIInputPackage`, ở độ phân giải 3840×2160;
  - lặp 10 lần; báo trung vị và p95, CPU, RAM.
- **Môi trường:** chạy trong **venv riêng trên Pi**, không dùng `--system-site-packages`, để không chạm môi trường chụp.
- **Điều kiện:** chỉ làm khi nhóm muốn có cột thời gian Pi trong T2.

---

## 6. Nghiệm thu chung và vòng ổn định (C4)

- `pytest -q` xanh **3 lần** trên Linux và **3 lần** trên Windows của nhóm.
  - Agent chạy Linux.
  - Nhóm chạy Windows và ghi kết quả vào `REPORT_AGENT`.
  - Không có test chập chờn.
- `python -m compileall -q app ../embed ../ai_module` chạy sạch (biên dịch chỉ để kiểm cú pháp, không sửa `ai_module`).
- **Smoke offline trên dữ liệu tổng hợp:**
  - **E1:** `make_synthetic_session pose` → `fit_gt_odometry` → `e0_noise` → `replay_pose` (M1, M2, M3, M4, M4-T, M5) → `eval_pose --gt both` → `make_tables` + `make_figures`.
  - **E3:** tạo cặp tổng hợp đủ mọi `offset_type`/`surface` + `make_rotation_pairs` → `measure_pair_offsets` → `calibrate_thresholds` (val) → `replay_change` (P0, P1, P2, PN) → `eval_change` → bảng + hình.
  - **E2:** `run_replacement_trials --virtual` → `eval_replacement`.
  - **Đóng băng:** `freeze_data` / `freeze_results` + `--verify`.
- **Không động servo:** `capture_session --dry-run --servo-disabled` với mọi lệnh con → 0 lệnh servo (FakeKit).
- **Dữ liệu cũ:** một phiên `cita.session.v1` (dry-run v1.2) vẫn replay/eval được.
- **Hồi quy:** `pbl_legacy`, P0, C-A khớp `expected_baseline`. Test đặc tính của C0 không bị sửa.
- **Tích hợp trên Pi (người làm, theo CL3 rút gọn):**
  - camera;
  - `jog` ±5 mm;
  - `manual`;
  - `grid` 3 vị trí với `--servo-disabled`;
  - chép phiên về laptop;
  - replay 1 phương pháp.
- **Điều kiện kết thúc:** lặp lại tới khi 2 vòng liên tiếp đều đạt → tag `cita-exp-v1.4`; cập nhật `REPORT_AGENT` mục "Đợt v1.4".

---

## 7. Rủi ro, quay lui, nợ kỹ thuật

### 7.1 Rủi ro code

| Rủi ro | Dấu hiệu | Cách xử lý |
|---|---|---|
| Refactor làm đổi hành vi | Test đặc tính đỏ | Hoàn tác commit H đó (`git revert`); làm lại nhỏ hơn |
| G2 trễ quá ½ ngày | Chưa có H1–H3 vào tối 15/12 | Phương án C: làm K1/K15 thẳng trên code cũ (vẫn kèm test); phần H còn lại dời sau khi nộp bài |
| `profile_hash` đổi | Test đặc tính H4 đỏ | Bỏ qua section mặc định khi tính hash; không sửa hash kỳ vọng |
| SSH từ Windows | `scp` hoặc `ssh` lỗi | Dùng OpenSSH có sẵn trên Windows 10/11, hoặc chạy trong WSL; K6 dựng lệnh qua một hàm duy nhất để dễ đổi |
| M4-T chạy chậm | Thời gian replay tăng gấp đôi | Bản khóa khởi tạo từ M4 nên chỉ thêm ~1 lần tối ưu; chưa tối ưu khi chưa đo |
| Không có matplotlib | `make_figures` lỗi import | Xuất CSV + script vẽ |

### 7.2 Quay lui

- Mỗi giai đoạn bắt đầu từ commit đã qua cổng trước.
- Có lỗi → `git revert` theo commit. Không `reset --hard` trên nhánh dùng chung.
- Trên Pi chỉ chạy **tag**, không chạy commit lẻ:
  - `cita-exp-v1.2` → `cita-capture-v1.4` → `cita-exp-v1.4`.
  - Quay lui = `git checkout <tag cũ>`.

### 7.3 Nợ kỹ thuật, làm sau 29/12 (không làm bây giờ)

- Đóng gói `embed` thành package có `pyproject` (bỏ các mẹo `sys.path`).
- Gom tài liệu ở thư mục gốc vào `docs/system/`.
- Chạy được pose trên Pi (nếu cần cho triển khai thật).
- Đưa luồng 2 trục vào workflow của server/app.
- Migration DB có phiên bản.
- Tách `test_inspect_pipeline*.py` khỏi `server/tools/`.
