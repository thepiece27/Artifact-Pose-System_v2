# R5 – Rà soát lần 2 sau khi duyệt PLAN_v2 (14/12/2026)

> **Mục đích:** soát lại `PLAN_v2` và `CODE_PLAN_v1.3` theo 5 tiêu chí người dùng đặt ngày 14/12:
> 1. không lạc đề tài;
> 2. không lạc tính ứng dụng (kịch bản bảo tàng);
> 3. bám pipeline Hung 2025;
> 4. không over-engineering;
> 5. vừa với tài nguyên, kỹ năng và nền sẵn có của nhóm.
>
> Thêm một việc: chuẩn bị cài lại Pi, thẻ nhớ và phần cứng ngày 15/12.
>
> **Nguồn đọc lại lần này:**
> - code `embed/`: `hardware_controller.py`, `capture_session.py`, `camera_manager.py`, `runtime/main_app.py`;
> - `DEPLOY_INSTRUCTION.md`, `SYSTEM_INSTRUCTION.md`;
> - báo cáo PBL5 (Bảng 2.1 linh kiện, Bảng 2.2 nối chân, mục hướng phát triển);
> - trang CITA 2027, trang tải Raspberry Pi OS và PyPI (cả ba mở lại ngày 14/12);
> - memory dự án (Diamond in trên bìa carton; servo giật; slider rung nhưng không mất bước).
>
> **Mức độ:**
> - **Nặng:** sai số liệu, mất an toàn hoặc chặn lịch;
> - **Vừa:** tốn công, hoặc có rủi ro nhưng tránh được;
> - **Nhẹ:** câu chữ, trình bày.
>
> **Kết luận:**
> - Giữ nguyên: khung RQ1–RQ3, H1–H4, GT hai tầng, E2 tuần tự, đóng băng ba tag.
> - **Cắt 6 hạng mục:** ES; bề mặt relief; quay vật lý quanh chốt; xoay giá tranh ở E1; K7b; K9/K10.
> - **Thêm 6 yêu cầu vận hành:** R5-A1 đến R5-A6.
> - **Code:** chia giai đoạn C0–C5 có cổng duyệt (`CODE_PLAN_v1.4`).
> - **Lịch:** tách luồng chụp và luồng phân tích.

---

## 1. Kiểm theo 5 tiêu chí

| Tiêu chí | Tình trạng ở v2 | Sửa trong v2.1 |
|---|---|---|
| Đề tài | RQ1–RQ3 bám đúng bài toán "chụp lại tranh bằng rig rẻ, phát hiện thay đổi tới đầu vào AI". ES và K9 (dựng ảnh tổng hợp có gồ, khung, phản xạ) kéo sang đồ họa máy tính | Bỏ ES và K9 khỏi paper (R5-B1) |
| Ứng dụng | Đã có kịch bản D5, giới hạn về marker và mặt đỡ. Còn thiếu bảng nối "bước làm trong bảo tàng ↔ thí nghiệm". C2 ghi "trên Pi" trong khi pose và phát hiện thay đổi chạy trên máy phân tích | Thêm bảng §1.10 của PLAN (R5-C1); sửa C2 (R5-C2) |
| Pipeline Hung | M2 (bản cài lại) vừa là bước khởi tạo vừa là baseline. M3, M4, M4-T chỉ thay bước ước lượng; P2 chỉ thay bước kiểm tra | Giữ nguyên, ghi rõ ở §1.10 (R5-C5) |
| Over-engineering | Ba thao tác thủ công khó (chốt xoay, xoay giá tranh, làm bản gồ); 5 mục code mức N/T; ES; điều phối E2 qua server, MQTT và DB | Cắt hoặc đơn giản hóa (R5-B1 đến R5-B7) |
| Tài nguyên | 5 người, ~15 giờ rig, 1 rig. Slider không có công tắc hành trình. Diamond in trên carton. Thẻ nhớ cài lại từ đầu | 6 yêu cầu vận hành mới (R5-A1 đến R5-A6); lịch tách luồng (R5-E1) |

---

## 2. Phát hiện

### Nhóm A – Khả thi và an toàn vận hành (phát hiện mới khi soát code và phần cứng)

- **R5-A1 (Nặng) – Slider không có công tắc hành trình; vị trí 0 là chỗ bàn trượt đứng lúc chương trình khởi động.**
  - Hiện trạng:
    - `HardwareController` đặt `current_x_steps = 0` khi khởi tạo.
    - Hành trình mỗi trục 20 cm (PBL5 Bảng 2.1).
    - `capture_session --max-travel-mm` mặc định 120 và đối xứng hai phía.
    - Lệnh `stereo` đi +100 mm. Lưới E1 đi ±40 mm.
    - Nếu bàn trượt bắt đầu ở giữa thì +100 mm chạm sát đầu ray; nếu một phiên bị ngắt giữa chừng thì phiên sau lấy sai gốc.
  - Sửa:
    - **Vạch xuất phát X** sao cho phía − còn ≥ 60 mm và phía + còn ≥ 130 mm (≈ 60–70 mm tính từ đầu âm). Vạch Z đặt ở giữa ray.
    - Kiểm vạch đầu và cuối mỗi phiên (CL5).
    - Code: giới hạn hành trình bất đối xứng (mục K1) và lệnh `jog` để đưa bàn trượt về vạch (mục K15).
  - Áp vào: SETUP §2.4, CL5, CODE_PLAN K1/K15.

- **R5-A2 (Nặng) – Diamond in trên bìa carton.**
  - Carton cong làm 4 góc Diamond không đồng phẳng. Lỗi này gây lệch hệ thống cho M1/M3/M4, và cho GT-B nếu bảng GT cũng in trên giấy mềm. Hướng dẫn hệ thống (`SYSTEM_INSTRUCTION` §9) đã yêu cầu "marker phải phẳng, in đúng tỉ lệ".
  - Sửa:
    - In lại Diamond và bảng GT, dán lên tấm cứng phẳng (formex/foam ≥ 5 mm, mica hoặc kính).
    - Đo cạnh ô bằng thước kẹp và ghi kích thước đo được vào profile, không dùng số danh nghĩa.
    - Thêm phép kiểm phẳng (thước thẳng + khe hở) vào E0.1.
  - Áp vào: CL0, E0.1.

- **R5-A3 (Nặng) – Hệ điều hành trên thẻ nhớ.**
  - Hiện trạng:
    - Bản mặc định trong Raspberry Pi Imager nay là Raspberry Pi OS dựa trên **Debian 13 Trixie (Python 3.13)**.
    - Dự án chốt Python 3.11.
    - Code Pi dùng `RPi.GPIO`, `adafruit-circuitpython-servokit` và kiểu gọi paho-mqtt cũ: `Client(client_id=…)`.
  - Chọn **Raspberry Pi OS (Legacy, 64-bit)**:
    - dựa trên Bookworm, Python 3.11;
    - bản dựng ngày 10/12/2026 vẫn được cập nhật bảo mật;
    - nằm trong Imager tại mục "Raspberry Pi OS (other)".
  - Đã thử trên Python 3.11: paho-mqtt 2.2.0 chạy được `Client(client_id=…)` (chỉ có cảnh báo deprecated).
  - Ghim phiên bản cho Pi: `paho-mqtt==2.2.0`, `adafruit-circuitpython-servokit==1.3.24` (bản mới nhất trên PyPI ngày 14/12).
  - Không dùng pip cài numpy/opencv lên Pi: dùng gói apt để tránh xung đột ABI với picamera2.
  - Áp vào: SETUP §4–§5, CL1.

- **R5-A1b (Nặng) – Mặc định của `capture_session grid` không hợp với rig 2 trục.**
  - `grid` mặc định `--pan -4,0,4`. Khi servo đã khóa, các vị trí pan ±4 vẫn được ghi vào manifest như thể camera có quay, trong khi thực tế không quay → làm sai dữ liệu.
  - `grid` chỉ đưa bàn trượt về gốc khi có `--return-home`. Không có cờ này thì lần chạy sau lấy sai gốc.
  - Cho tới khi có K1: **mọi lệnh `grid` phải ghi rõ `--pan 0 --tilt 0 --return-home`** (CL4, CL5).
  - K1 đổi mặc định khi dùng `--servo-disabled`.
- **R5-A4 (Vừa) – Code v1.2 phụ thuộc bo PCA9685 dù servo đã bỏ.**
  - `HardwareController.__init__` luôn tạo `ServoKit` và gọi `go_home()`. Tháo bo thì device agent và `capture_session` dừng ngay khi khởi động.
  - Cho tới khi có K1:
    - **giữ bo trên bus I2C** (địa chỉ 0x40);
    - sau khi khóa cơ khí, chỉ rút dây 2 servo.
  - Áp vào: SETUP §3.5, CL2.

- **R5-A5 (Vừa) – Dung lượng lưu trữ.**
  - Ảnh chụp lưu PNG 3840×2160, ước ~15–25 MB/ảnh [GĐ]; con số thật đo ở bước smoke test ngày 15/12.
  - Lệnh `settle` của E0 chụp 30 khung × 20 lần cho mỗi trục. Tổng toàn bộ thí nghiệm ước vài nghìn ảnh, hàng chục GB [GĐ].
  - Sửa:
    - thẻ nhớ ≥ 128 GB;
    - mỗi tối chép dữ liệu về laptop, kiểm sha256 theo `manifest.json`;
    - sao lưu thêm một ổ ngoài; chỉ xóa trên Pi sau khi kiểm xong.
  - Áp vào: CL5, SETUP §6.4.

- **R5-A6 (Vừa) – Nguồn điện.**
  - Hiện trạng (PBL5): Pi dùng nguồn 5 V 3 A riêng; TB6600 và motor dùng nguồn tổ ong 20 V 10 A. Cực AC của nguồn tổ ong để hở, phải có nắp che.
  - Mass tín hiệu phải nối chung giữa Pi và TB6600 (PUL−/DIR−).
  - Không cắm hoặc rút dây motor khi driver đang có điện.
  - Thứ tự bật: Pi trước, rồi 20 V. Thứ tự tắt: 20 V trước, rồi Pi.
  - Áp vào: SETUP §3, CL2.

### Nhóm B – Over-engineering (cắt hoặc giảm)

- **R5-B1 – Bỏ ES và K9 khỏi paper.**
  - Không RQ nào cần ES.
  - Mô hình Fisher (`fisher_pose.py`) đã đủ cho lập luận về bậc độ lớn.
  - Dữ liệu tổng hợp chỉ còn dùng trong unit test.
  - Tiết kiệm khoảng 6 giờ code và 1 ngày phân tích [GĐ].

- **R5-B2 – Bỏ bề mặt relief: E3 còn 8 bản in thay vì 10.**
  - Theo mô hình [MH], gồ 3 mm chỉ gây thị sai ≤ 0,42 px khi dịch 20 mm, nhỏ hơn sai số căn ảnh.
  - Paper nêu điểm này như một lập luận từ mô hình, không đo.
  - Làm bản gồ thủ công khó lặp lại.
  - Tiết kiệm khoảng 1 giờ rig và 2 bản in.

- **R5-B3 – Bỏ quay vật lý quanh chốt trong E3 (không làm đồ gá chốt).**
  - Lý do bỏ:
    - phải xoay tay khoảng 48 lần;
    - sau mỗi lần xoay phải đưa rig về 0, nên làm lệch các lần chụp sau của cùng giai đoạn hư hại;
    - định vị chốt dưới tâm chiếu mất công.
  - Kiểm chéo vật lý (yêu cầu của R4-A2) **chuyển sang các cặp `replacement` của E2**: có quay thật 0,5–5° [GĐ] và dịch dư, đo bằng GT-B, trên tranh bóng dưới đèn L1, đúng dải quan tâm của kịch bản bảo tàng.
  - Giới hạn còn lại: bán tổng hợp không mô phỏng vignetting cố định theo cảm biến; vẫn ghi trong Limitations.

- **R5-B4 – Bỏ "xoay giá tranh" trong E1.**
  - Kiểm định χ² của M4-T được kiểm bằng hai nguồn:
    - (i) khung E1 quay bán tổng hợp (K14). Đây đúng là loại vi phạm "camera quay quanh tâm chiếu", lại có GT chính xác;
    - (ii) E2: sau khi đặt lại, khóa hướng theo golden phải bị bác.
  - Lý do bỏ: xoay giá tranh vừa quay vừa dịch, lại đổi hướng đèn.
  - Tiết kiệm khoảng 30 phút rig và một thao tác thủ công khó đo.

- **R5-B5 – Danh sách code.**
  - Cắt K7b, K9, K10.
  - K8 chuyển thành tùy chọn.
  - K14 lên mức bắt buộc vì nay là nguồn chính của dữ liệu quay.
  - K6 đơn giản hóa: E2 chạy trên laptop, gọi Pi qua SSH/scp (`capture_session manual|jog`); **không** đi đường server/MQTT/DB.

- **R5-B6 – Hình và bảng.**
  - Phần của nhóm tối đa 4 hình + 4 bảng; F5 (định tính) gộp vào F3 nếu thiếu chỗ.
  - T2 chỉ có cột "thời gian trên Pi" khi đã làm K8.

- **R5-B7 – Tái cấu trúc và refactor: không viết lại toàn bộ.**
  - Cấu trúc hiện tại đã phân tầng hợp lý:
    - `server/app/{api,core,modules,experiments,services}`, `server/tools/experiments`, `server/tests`;
    - `embed/device_agent/{adapters,runtime}`, `embed/tools`.
  - Chỗ thật sự rối:
    - tài liệu `docs/cita` để phẳng;
    - các file `.env` đang được git theo dõi trong repo public;
    - cài đặt Pi không tái lập được (không có file requirements cho Pi);
    - 6 điểm nóng trong code chặn K1/K2/K7a/K15.
  - Di chuyển code Python sẽ phá: import phẳng `from adapters…` (dựa vào `sys.path`), lệnh trong RUNBOOK, Docker, CI và code của thành viên AI.
  - → Tái cấu trúc ở mức tài liệu, cấu hình và môi trường; refactor có mục tiêu; giữ hành vi cũ (CODE_PLAN_v1.4 §2–§3).

### Nhóm C – Tính ứng dụng và bám pipeline

- **R5-C1:** thêm bảng "bước trong bảo tàng ↔ bước pipeline (Hung) ↔ thí nghiệm" (PLAN §1.10).
- **R5-C2:** pose và phát hiện thay đổi chạy trên máy phân tích (server/laptop); Pi chỉ chụp ảnh và điều khiển slider.
  - Sửa C2 và T2 cho đúng.
  - Câu "chạy được trên Pi" chỉ được viết khi đã làm K8.
- **R5-C3:** hệ thống sản phẩm (app Flutter + server + MQTT) dùng cùng module pose và thay đổi với công cụ offline.
  - Paper ghi: "đánh giá offline bằng cùng module để có GT và lặp lại được".
  - Smoke test hệ thống đầy đủ là tùy chọn, dùng cho F1/demo, không phải bằng chứng định lượng.
- **R5-C4:** yêu cầu vận hành về marker: tấm định vị tháo lắp (Diamond + bảng) gắn cố định với khung hoặc tường bằng chốt. Đưa vào Method/F1, không chỉ để ở Limitations.
- **R5-C5:** bám Hung.
  - Khởi tạo stereo 100 mm, ORB+QuadTree, EPnP-RANSAC giữ nguyên dưới dạng M2 (bản cài lại).
  - Mọi đóng góp là mở rộng của bước ước lượng (M3/M4/M4-T) và bước kiểm tra (P2).
  - Không thêm hướng mới (SLAM, học sâu cho pose).

### Nhóm D – Đã kiểm lại, giữ nguyên

- GT-A + GT-B; 8 phiên E1; E2 tuần tự; ngưỡng theo FAR 5% trên val; kiểm định χ²; E0.8; họ so sánh định trước + Holm; quy trình đóng băng.
- CITA 2027 (mở lại 14/12), không đổi:
  - hạn 31/12/2026; báo kết quả 10/4/2027; camera-ready 20/4/2027;
  - 10–12 trang LNCS, sai định dạng bị loại ngay;
  - kỷ yếu LNNS; nộp qua EasyChair `cita2027`;
  - trùng lặp > 20% bị loại; văn bản do LLM tạo bị coi là đạo văn;
  - **hình thức review vẫn chưa công bố** (cần email cita@vku.udn.vn).

### Nhóm E – Lịch

- **R5-E1 (Nặng):** dữ liệu E0, E1, E3 **không phụ thuộc code mới**, ngoại trừ K1/K15 (chỉ là tiện ích).
  - Luồng chụp chạy trước:
    - E0.7, E0.4, E0.6 trên v1.2 (giữ bo PCA9685);
    - các bước còn lại trên tag `cita-capture-v1.4`.
  - Luồng phân tích (K2, K3, K4, K5, K13, K14) làm song song.
  - E2 là thí nghiệm duy nhất cần K6/K7a.
  - Code trễ 1–2 ngày không chặn việc chụp.

---

## 3. Ảnh hưởng tới khối lượng (ước tính, [GĐ])

| Hạng mục | v2 | v2.1 |
|---|---|---|
| Bản in E3 | 10 (4 val + 6 test) | 8 (3 val + 5 test) |
| Giờ rig E3 | ~6,5 giờ | ~4–4,5 giờ |
| Giờ rig E1 | ~3,5 giờ (kể cả xoay giá tranh) | ~3–3,5 giờ |
| Tổng giờ rig (E0–E3) | ~16–17 giờ | ~14–15 giờ |
| Code (giờ agent, gồm test) | B 49 + N 17 + T 2 = 68 | C0–C2 ~11 + K bắt buộc ~49 + C4 ~4 ≈ 64; K8 tùy chọn thêm 3 |
| Thao tác thủ công khó | chốt xoay, xoay giá tranh, làm gồ | không còn |

---

## 4. Việc cần nhóm quyết hoặc làm (không do agent làm được)

1. **Đổi khóa và mật khẩu** đã nằm trong lịch sử git của repo public:
   - MQTT, DB, `AUTH_SECRET_KEY`, khóa thiết bị;
   - sau đó, giai đoạn C1 bỏ theo dõi `.env*`.
2. **Email ban tổ chức** về hình thức review (ẩn danh hay không).
3. **Chọn nơi chạy agent sửa code:**
   - Claude Code trên laptop nhóm (khuyến nghị); hoặc
   - tiếp tục trong cuộc trò chuyện này (`agent/HUONG_DAN_AGENT.md`).
4. **Mua và in:**
   - thẻ ≥ 128 GB;
   - Diamond + bảng GT trên tấm cứng;
   - 8 bản in E3 + 4 bản in E1 + P000;
   - ổ ngoài sao lưu (CL0).
