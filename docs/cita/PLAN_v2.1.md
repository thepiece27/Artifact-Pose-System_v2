# PLAN v2.1 – Kế hoạch research paper CITA 2027 (phần pose + phát hiện thay đổi tới đầu vào AI)

> **Phiên bản 2.1 (14/12/2026).**
> - v2.0 được người dùng duyệt ngày 14/12.
> - v2.1 = v2.0 + rà soát lần 2 (`research/R5_rereview_v2.1.md`): gọn hơn, vừa tài nguyên nhóm. Danh sách thay đổi ở §12.
> - v2.1 thay thế v2.0 (lưu ở `archive/PLAN_v2.md`) và v1.0 (18/11) ở mọi điểm mâu thuẫn.
> - **Sửa đổi 16/12 (§14):** đã tháo pan-tilt; thu gọn phạm vi. §14 thay cho mọi chỗ mâu thuẫn trong file này và trong CODE_PLAN, SETUP, checklist, RUNBOOK.
> - **Sửa đổi 16/12 lần 2 (§15):** bỏ M3 khỏi thiết kế thí nghiệm; ghi rõ g2o → SciPy; quy tắc gá camera. §15 thay cho mọi chỗ mâu thuẫn, kể cả §14.
> - **Sửa đổi 23/12 (§17, giao thức v2.3):** đích nộp ICCITX.0 (hạn 15/1/2027); E3 là lõi; bỏ E2 (H4), H1b, H1c, H2a, TOST, chỉ còn E2 mini thăm dò; luật căn hỏng; đơn vị độc lập là bản in. §17 thay cho mọi chỗ mâu thuẫn, kể cả §14, §15. §16 (ghi chú 17/12) nằm ngoài repo.
>
> **Nguồn:** `research/R0`–`R3`, `R5`; mô hình `research/sim/fisher_pose.py`.
> **Tự phản biện:** `research/R4_self_review.md` (§11) và `R5` (§12).
> **Tài liệu đi kèm:** code `CODE_PLAN_v1.4.md`; cài đặt `setup/SETUP_TU_DAU.md`; danh sách kiểm `checklists/`.
> **Quy ước số liệu:** [GĐ] = giả định/ước tính; [MT] = mục tiêu hoặc tiêu chí định trước; [MH] = dự đoán của mô hình Fisher (không phải kết quả). Không có con số nào trong file này là kết quả thực nghiệm.
> **Chỉ gạch đầu dòng.** Không có đoạn văn để dán vào paper (CITA xếp văn bản LLM vào đạo văn).
> **Phần AI** (YOLO, dữ liệu huấn luyện, phân lớp) thuộc thành viên AI; ở đây chỉ có giao diện bàn giao và chỗ trống.

---

## 0. Tóm tắt một trang

- **Vấn đề:** chụp lại một bức tranh từ cùng điểm nhìn bằng rig rẻ, sau khi mang máy đi và đặt lại bằng tay, sao cho phát hiện thay đổi không báo động giả.
- **Ý chính:** đặt rig trên mặt phẳng chỉ còn 3 bậc tự do tự do (dịch X, dịch Z, xoay yaw). Quay quanh tâm chiếu được homography bù **đúng cho mọi cảnh**; dịch chuyển thì không (thị sai, phản xạ gương). Vậy dịch thì dùng slider, quay thì dùng phần mềm (D2).
- **Ba câu hỏi:** RQ1 pose chính xác tới đâu (Hung vs các biến thể kết hợp marker, VCE, khóa hướng); RQ2 phát hiện thay đổi chịu được bao nhiêu lệch, **tách tịnh tiến/quay, theo bề mặt**; RQ3 rig 2 trục + hướng dẫn có đưa lần đặt lại vào trong ngưỡng chịu lệch không.
- **Thí nghiệm:**
  - E0: đặc trưng hệ thống, khoảng 1 ngày.
  - E1: so sánh pose offline, lõi của RQ1.
  - E3: đường chịu lệch, lõi của RQ2.
  - E2: đặt lại thiết bị, quy mô nhỏ, cho RQ3; đồng thời là phép kiểm chéo vật lý cho phần quay.
  - ES đã bỏ ở v2.1; dữ liệu tổng hợp chỉ dùng cho unit test.
  - Không dùng benchmark công khai (R3 §1).
- **Thay đổi quan trọng so với đặc tả gốc (có lý do ở §3):**
  1. GT hai tầng: **GT-A = số bước slider** (cho vị trí chỉ tịnh tiến) + **GT-B = bảng ChArUco** (cho mọi vị trí). Mô hình [MH] cho thấy bảng ChArUco (kể cả A4 7×10) không đủ phân giải để chấm M4-T.
  2. Lệch "chỉ quay" trong E3 **không** tạo bằng xoay giá tranh (xoay giá tranh vừa quay vừa dịch camera ~11 mm/độ so với tranh, và đổi hướng đèn). Từ v2.1:
     - nguồn chính là **ảnh bán tổng hợp H = K R K⁻¹**;
     - kiểm chéo vật lý bằng **các cặp đặt lại thật của E2**;
     - bỏ đồ gá chốt xoay (R5-B3).
  3. M4-T có **kiểm định χ²** tự bỏ khóa khi giả định "hướng cố định" bị vi phạm.
  4. E2 dùng thiết kế **tuần tự ghép cặp** (a → b → c trên cùng một lần đặt), rẻ hơn và mạnh hơn ba nhánh độc lập.
  5. **Thay đổi của v2.1 (R5):**
     - bỏ ES, bỏ bề mặt relief, bỏ xoay giá tranh ở E1;
     - thêm yêu cầu vận hành: vạch xuất phát slider, marker phẳng, Raspberry Pi OS Legacy (Python 3.11), dung lượng lưu trữ, nguồn điện;
     - lịch **tách luồng chụp và luồng phân tích**;
     - code chia giai đoạn C0–C5 có cổng duyệt (xem §8, §12).

---

## 1. Định vị nghiên cứu (đặc tả §6.1)

### 1.1 Bối cảnh và động cơ
- Bảo tồn dự phòng cần chụp tranh định kỳ từ cùng điểm nhìn rồi so sánh (photographic monitoring) [R2 chủ đề 10].
- Thiết bị chuyên dụng (robot 6 trục, DSLR, dòng ACR của Feng/Tian/Li/Zhang) đắt, cồng kềnh [R2 chủ đề 1].
- Thiết bị rẻ đặt lại bằng tay thì lệch điểm nhìn → báo động giả; Hung 2025 đưa pose lên Pi nhưng không có GT độc lập cho hệ Pi và không có ứng dụng phía sau [R1].
- Kịch bản thật (D5): mang máy vào bảo tàng chụp golden; ~1 tuần sau mang lại, đặt lại bằng tay trên cùng mặt đỡ, căn chỉnh, rồi kiểm tra.

### 1.2 Vấn đề nghiên cứu (1–2 câu, ý để nhóm tự viết)
- Với rig một camera giá rẻ đặt lại bằng tay, cần biết (i) pose so với golden ước lượng được chính xác tới đâu, (ii) lệch bao nhiêu và lệch kiểu nào thì phát hiện thay đổi trên tranh còn tin được, (iii) phần lệch nào phải sửa bằng cơ khí, phần nào để phần mềm bù.

### 1.3 Mục đích
- Đề xuất và đánh giá một quy trình chụp lặp giá rẻ (rig 2 trục, không servo) có GT độc lập, từ ảnh tới `AIInputPackage`.
- Cung cấp số liệu định lượng để chọn bậc tự do cơ khí theo vật liệu bề mặt tranh.

### 1.4 Nguyên tắc thiết kế và lập luận hình học (cơ sở cho D1, D2; nhóm tự viết lại)
- **Đặt rig trên mặt phẳng** (cùng bàn/kệ, có vạch): đế rig có 3 bậc tự do tự do = dịch X, dịch Z trên mặt bàn + xoay yaw. Độ cao Y, pitch, roll do mặt bàn giữ → phần dư nhỏ, đo và báo (không có trục điều khiển).
- **Yaw của đế** quay quanh một điểm bất kỳ của đế (không qua tâm chiếu) → camera vừa quay δψ vừa dịch ≈ r·δψ trong mặt phẳng ngang. Phần dịch này nằm trong mặt phẳng X–Z → **slider sửa được**. Phần quay còn lại là quay quanh tâm chiếu → **homography H = K R K⁻¹ bù đúng với mọi cảnh** (Hartley & Zisserman).
- **Khóa pan-tilt** làm camera và hai trục slider thành một khối cứng: hướng của trục slider trong hệ camera không đổi giữa các lần đặt lại → Jacobian 2 trục lấy được từ golden (hướng X từ cặp stereo `commanded_epipolar`), không cần thăm dò mỗi phiên. Servo quay quanh trục lệch tâm quang 20–40 mm [R0, FRAMES_AND_UNITS §5] và rơ/vùng chết [REPORT §5.5] phá giả định này.
- **Dịch chuyển gây gì** (ở 65 cm, f ≈ 2922 px) [MH]:

| Hiện tượng | Dịch 2 mm | Dịch 20 mm | Quay thuần 0,5–4° |
|---|---|---|---|
| Dịch toàn ảnh | ~9 px | ~90 px | ~25–204 px (homography bù hết) |
| Thị sai gồ 0,5 mm / 3 mm / khung 25 mm | 0,01 / 0,04 / 0,36 px | 0,07 / 0,42 / 3,6 px | 0 |
| Dịch vệt phản xạ gương (đèn và camera cùng khoảng cách) | ~4,5 px | ~45 px | 0 |

  → Dự đoán: tranh **mờ phẳng** gần như không nhạy với dịch ≤ 20 mm; tranh **bóng dưới đèn xiên** rất nhạy; gồ nhẹ ít nhạy; khung nhạy ở mép.
- **Nhập nhằng tịnh tiến–quay khi nhìn chính diện** [MH]: tương quan giữa quay pan và dịch X ≈ −0,999 với mọi tổ hợp Diamond/ORB → sai số tâm camera chủ yếu nằm trên hướng X–pan. Khóa hướng (M4-T) loại bỏ hướng này; đổi lại, sai hướng δθ gây lệch ≈ 650 mm × δθ (≈ 1,1 mm cho 0,1°).

### 1.5 Câu hỏi nghiên cứu và giả thuyết (có thể bác bỏ)

**RQ1 – Pose.** Hệ đơn camera giá rẻ ước lượng vị trí camera so với golden chính xác tới đâu; pipeline kiểu Hung khác bao nhiêu so với các biến thể kết hợp marker, trọng số theo nhiễu, khóa hướng?
- **H1a:** trên các vị trí E1, M4 (trọng số VCE) có trung vị `e_t_first` nhỏ hơn M3 (trọng số PBL 10⁴:1) và nhỏ hơn M1 (chỉ Diamond). Ủng hộ khi p_Holm < 0,05 **và** giảm ≥ 20% [MT]. Bác bỏ nếu không đạt một trong hai.
- **H1b:** trên các vị trí **chỉ tịnh tiến** (hướng cố định cơ khí), M4-T (khóa mềm) có trung vị `e_t_first` nhỏ hơn M4. Ủng hộ khi p_Holm < 0,05 **và** giảm ≥ 30% [MT], chấm bằng **GT-A**. Bác bỏ nếu không đạt.
- **H1c (baseline ngoài):** M4 có trung vị `e_t_first` nhỏ hơn M2 (bản cài lại kiểu Hung, 848×480), p_Holm < 0,05.
- Dự đoán [MH]: M1 ~5–8 mm; M4 6 DoF ~0,6–2,5 mm; M4-T ~0,1 mm + lệch do sai hướng (E0.6). Chỉ là bậc độ lớn.

**RQ2 – Độ chịu lệch.** Phát hiện thay đổi chịu được bao nhiêu sai lệch điểm nhìn, tách tịnh tiến và quay, theo bề mặt? Pipeline căn ảnh nào bù tốt nhất?
- **H2a (quay):** với quay quanh tâm chiếu ≤ 4°, FAR_out của P2 (tỉ lệ ảnh có vùng ứng viên ngoài mọi hộp GT, §4 E3) tăng không quá **5 điểm %** so với lệch 0, và recall vùng ứng viên giảm không quá **5 điểm %**, trên **mọi** bề mặt [MT, kiểm định tương đương].
- **H2b (tịnh tiến):** số vùng dương tính giả/ảnh và FAR_out tăng (recall giảm) theo độ lớn tịnh tiến; độ dốc của bề mặt **bóng (đèn xiên)** lớn hơn bề mặt **mờ phẳng** [MT: CI 95% của hiệu độ dốc không chứa 0]. Bề mặt có khung: thăm dò, cùng hướng dự đoán. Bề mặt gồ đã bỏ ở v2.1.
- **H3:** ở lệch 0 và ở lệch do đặt lại (E2), P2 (homography trong ROI + ECC + chuẩn hóa sáng) có FAR thấp hơn P0 (PBL) và PN (Nishidate cài lại), cùng một mục tiêu FAR khi chọn ngưỡng trên val; AUC mức ảnh của P2 ≥ của P0 và PN.

**RQ3 – Đặt lại thiết bị.** Rig 2 trục + hướng dẫn đặt máy + bù quay bằng phần mềm có đưa ảnh sau khi đặt lại vào trong ngưỡng chịu lệch tìm được ở RQ2 không?
- **H4:** tỉ lệ lần đặt lại nằm trong ngưỡng chịu lệch τ*_t (bề mặt bóng) sau nhánh (c) ≥ 80% [MT] và lớn hơn nhánh (a) (kiểm định dấu chính xác/McNemar ghép cặp, p < 0,05).

### 1.6 Khoảng trống (từ R2 §2, R3 §2)
- ACR sửa đủ 6 bậc tự do bằng robot đắt; coi mọi lệch, kể cả quay, là có hại; chưa phân tích bậc tự do nào thật cần cơ khí cho vật gần phẳng.
- Hung 2025: hệ Pi chỉ đánh giá bằng pixel; sai số tịnh tiến theo GT robot lớn dù góc tốt; không có ứng dụng phía sau.
- Nishidate 2023: phát hiện thay đổi trên máy tính đơn bo cho môi trường tĩnh, không có pose (theo tóm tắt).
- Rephotography có hướng dẫn: không có GT pose định lượng, không nối với chất lượng phát hiện thay đổi.
- Chưa thấy công trình đo **đường chịu lệch tách tịnh tiến/quay theo bề mặt tranh** và dùng nó để chọn bậc tự do cơ khí (giới hạn tìm kiếm ở R3 §2; dùng "to our knowledge").

### 1.7 Đóng góp (mỗi ý gắn thí nghiệm)
- **C1 – Rig 2 trục theo nguyên tắc "dời chỗ dùng cơ khí, xoay dùng phần mềm"** + hướng dẫn đặt máy. Bằng chứng: E0.6/E0.7/E0.8 (cơ khí), E3 (vì sao chỉ cần sửa dịch), E2 (đặt lại thực tế).
- **C2 – Đánh giá có GT độc lập các phương pháp pose cho rig Pi giá rẻ.**
  - Pi 4 + Pi Camera 3 chụp ảnh; tính toán chạy trên máy phân tích.
  - Các phương pháp:
    - baseline Hung cài lại (M2);
    - PBL (M3);
    - VCE (M4);
    - khóa hướng có kiểm định (M4-T);
    - gộp khung (M5).
  - Bằng chứng:
    - E1 (GT-A, GT-B);
    - E2 (quay thật, GT-B).
  - Thời gian chạy trên Pi 4 chỉ báo nếu làm K8 (tùy chọn) (R5-C2).
- **C3 – Phát hiện thay đổi có ý thức mặt phẳng, tới đầu vào AI.**
  - Kèm **đường chịu lệch tách tịnh tiến/quay theo bề mặt**.
  - Kèm chỉ số chất lượng đầu vào AI (recall vùng ứng viên).
  - Bằng chứng:
    - E3;
    - các cặp đặt lại của E2.
- **C4 – Bộ dữ liệu công khai**: ảnh 4K, pose GT (bảng + số bước slider), nhãn thay đổi, nhật ký hư hại, code tái lập. Bằng chứng: E1–E3 + quy trình đóng băng (§7.4).

### 1.8 Bảng khác biệt với bài gốc
- Xem `research/R1_original_paper.md` §3 (11 hàng: mục tiêu, hiện vật, phần cứng, bậc tự do, khởi tạo, ước lượng, căn chỉnh, GT, chỉ số, thống kê, ứng dụng). Trong paper: một bảng (T1) gộp với các hệ liên quan, ghi "số do tác giả công bố".

### 1.9 Phạm vi và giới hạn (đưa vào Limitations)
- Tranh in trên formex, không phải tranh thật; hư hại tạo thủ công.
- Một rig, một phòng, một camera; hai điều kiện sáng (L0 khuếch tán, L1 có đèn xiên).
- Không điều khiển Y và roll; giả định mặt đỡ phẳng và cùng mặt đỡ giữa các lần đặt. Đây là **yêu cầu vận hành** (kệ/bàn cố định có vạch hoặc chốt định vị), không phải tính chất của mọi bảo tàng (R4-B1).
- Giả định marker (Diamond) và bảng GT gắn cố định với tranh; nếu marker bị dời giữa hai lần đến bảo tàng, M1/M3/M4/M5 mất hệ tọa độ (M2 thì không) → nêu rõ. Bảo tàng có thể không cho dán marker cạnh tranh → phương án: marker trên khung/tường hoặc đế tháo lắp có chốt; M2 là phương án không marker (R4-B6).
- Khoảng cách làm việc ~65 cm; không xét tranh lớn hơn trường nhìn.
- **Quay bán tổng hợp (K R K⁻¹)** không mô phỏng vignetting cố định theo cảm biến.
  - Kiểm chéo bằng các cặp đặt lại thật của E2 (quay thật + dịch dư, GT-B).
  - Không có thí nghiệm quay thuần bằng vật lý (R5-B3).
- **Gồ/impasto** không đo; chỉ lập luận bằng mô hình [MH]: gồ 3 mm → ≤ 0,42 px khi dịch 20 mm (R5-B2).
- **Nơi chạy tính toán:** pose và phát hiện thay đổi chạy trên máy phân tích; Pi chỉ chụp và điều khiển slider. Không khẳng định "chạy trên Pi" nếu không làm K8 (R5-C2).
- **Hệ sản phẩm** (app + server + MQTT) dùng cùng module. Số liệu định lượng lấy từ công cụ offline để có GT và lặp lại được (R5-C3).
- **Slider không có công tắc hành trình;** gốc tọa độ là vạch xuất phát, kiểm ở đầu và cuối mỗi phiên (R5-A1).

### 1.10 Gắn với ứng dụng và pipeline (v2.1, R5-C1, R5-C5)

| Bước trong bảo tàng (D5) | Bước pipeline (Hung 2025 → phần mở rộng của nhóm) | Thí nghiệm / bằng chứng | Câu hỏi |
|---|---|---|---|
| Lần đầu: đặt rig, chụp golden | Khởi tạo: stereo 100 mm (lệnh slider X), ORB+QuadTree, tam giác hóa (Hung) → thêm Diamond, chọn nguồn golden (E0.3b) | E0 (nhiễu, VCE, độ lắc, độ cứng); E1 (golden mỗi phiên) | nền cho RQ1 |
| ~1 tuần sau: mang rig lại, đặt bằng tay theo vạch | — (thao tác của người) | E2 nhánh (a) | RQ3 |
| Ước lượng độ lệch so với golden | EPnP-RANSAC + tinh chỉnh (Hung, M2) → trọng số VCE (M4), khóa hướng có kiểm định (M4-T) | E1 (GT-A, GT-B); E2 (quay thật) | RQ1 |
| Hướng dẫn dời/xoay đế | — → `guide_placement` (mới) | E2 nhánh (b) | RQ3 |
| Sửa phần dịch bằng cơ khí | Gimbal 1 trục dịch + 2 trục quay (Hung) → slider X/Z + bộ điều khiển 2 trục (K7a) | E2 nhánh (c) | RQ3 |
| Bù phần quay bằng phần mềm | — → homography trong ROI (P2) | E3 (bán tổng hợp) + cặp E2 | RQ2 (H2a) |
| Chụp kiểm tra, so với golden | Hung không có bước phát hiện thay đổi; PBL5 có P0 → ROI + ECC + chuẩn hóa sáng + SSIM + vùng ứng viên (P2) | E3 (P0, P2, PN) | RQ2 (H2b, H3) |
| Gửi cho phần AI | — → `AIInputPackage` (recall vùng ứng viên) | E3 | giao diện với phần AI |

- **Không thêm hướng mới** (SLAM, học sâu cho pose, điều khiển servo). Mọi đóng góp là mở rộng một bước có sẵn trong pipeline.

---

## 2. Quyết định cho các câu hỏi mở (§3 đặc tả)

| # | Câu hỏi | Quyết định | Lý do / nguồn |
|---|---|---|---|
| Q1 | GT lấy từ đâu | **Hai tầng + tổng hợp**: GT-A số bước slider (vít me, 800 bước/mm) với hướng trục hiệu chuẩn trên **dữ liệu E0** (không dùng dữ liệu E1); GT-B bảng ChArUco đồng phẳng, trung bình 3 khung, **in lại trên tấm cứng, đo cạnh ô bằng thước kẹp** (R5-A2). Dữ liệu tổng hợp chỉ dùng cho unit test (v2.1). Khuyến nghị in **bảng A4 7×10 ô 25 mm** thay cho 5×7/30 mm (đổi bằng profile, không cần code) | [MH] GT-B tương đối (3 khung): 5×7 ≈ 0,5 mm; A4 7×10 ≈ 0,25 mm; đủ cho M1–M5 (~0,6–8 mm) nhưng **không** đủ cho M4-T (~0,1 mm) → M4-T chấm bằng GT-A trên vị trí chỉ tịnh tiến. Tiêu chí "GT nhỏ hơn sai số phương pháp ≥ 3 lần" kiểm cho từng phương pháp (§7.1) |
| Q2 | Benchmark công khai | **Không dùng** (không bộ nào đạt phù hợp ≥ 2 + giấy phép + ≤ 1 ngày). Bộ dữ liệu của nhóm là benchmark chính (ES đã bỏ ở v2.1). Tùy chọn sau đóng băng: tập con phẳng của CYWS như kiểm tra phụ | R3 §1 |
| Q3 | M4-T cứng hay mềm | **Mặc định mềm** (prior hướng σ_R = max(độ lắc đo ở E0.6, 0,005°)) + **kiểm định χ²** bỏ khóa khi vi phạm. Cứng chỉ là ablation. Quy tắc: nếu 650 mm × p95(độ lắc) < ⅓ σ_C của M4 (E0.3) thì báo thêm bản cứng như cận dưới | Nhóm bài "known vertical direction" (Kukelova 2010, Sweeney 2015) giảm bậc tự do khi biết một phần hướng; gDLS* (CVPR 2020) đưa prior hướng thành số hạng có trọng số. [MH] lệch ≈ 11 mm/độ sai hướng |
| Q4 | Có giữ căn chỉnh vật lý không | **Giữ E2 quy mô nhỏ**, thiết kế tuần tự ghép cặp: 2 tranh × 12 lần đặt; mỗi lần đo (a) → (b) → (c) | Cần cho RQ3 và C1. Tuần tự: mỗi lần đặt cho cả 3 nhánh, so sánh ghép cặp, ~2–3 giờ rig [GĐ] |
| Q5 | Baseline | Pose: **M2** (Hung, cài lại, 848×480 + full-res) = ngoài; **M3** (PBL) = nội bộ; M1 = đối chứng marker. Phát hiện thay đổi: **PN** (Nishidate, cài lại) = ngoài; **P0** (PBL) = nội bộ; P1 = ablation. Không cài thêm baseline khác (CYWS là học sâu cấp vật thể, ngoài phạm vi) | R1, R2 chủ đề 8, R3 §1.b |
| Q6 | RQ đủ hẹp cho 15 ngày | Có, và v2.1 chặt hơn: E1/E3 phân tích offline; quay "chỉ quay" dùng bán tổng hợp, kiểm chéo bằng cặp E2; E2 tuần tự; bỏ ES, relief, xoay giá tranh; chụp không chờ code mới | Lịch §8; R5 |

---

## 3. Những chỗ kế hoạch này sửa đặc tả mặc định (để người dùng duyệt)

1. **GT-A bắt buộc** (thêm mục code K13). Lý do: [MH] M4-T tốt hơn khả năng phân giải của bảng; không có GT-A thì H1b không kiểm được.
2. **E3 "chỉ quay" không dùng xoay giá tranh** (đặc tả §6.2 E3). Từ v2.1 thay bằng:
   - **Bán tổng hợp:** chiếu lại ảnh thật bằng H = K R K⁻¹ (khử méo → warp → tạo lại méo). Mỗi lần chụp lệch 0 cho thêm các mức quay mà không tốn giờ rig. Mục code K14, bắt buộc.
   - **Kiểm chéo vật lý:** dùng các cặp `replacement` của E2 (quay thật + dịch dư, đo bằng GT-B).
   - **Đã bỏ đồ gá chốt dưới tâm chiếu** (R5-B3).
   - **Đã bỏ xoay giá tranh ở E1** (R5-B4). Kiểm định χ² của M4-T được kiểm bằng ảnh E1 quay bán tổng hợp và bằng E2.
3. **E2 tuần tự** thay ba nhánh độc lập. Nếu người dùng muốn giữ ba nhánh độc lập: 2 tranh × 10 lần × 3 nhánh, xáo theo khối, ~2× giờ rig.
4. **E1 tăng số phiên lên 8** (4 tranh × 2 phiên) vì bootstrap theo cụm cần ≥ 5 cụm (REPORT_AGENT: cảnh báo khi < 5 phiên).
5. **E0.8 mới (nên có):** kiểm độ cứng khối camera–slider sau khi vận chuyển (hướng trục X trong hệ camera trước/sau, đo bằng `e0_stereo_check`).
6. **Chọn ngưỡng cho từng pipeline trên val với cùng mục tiêu FAR 5%** để so P0/P2/PN công bằng; P0 thêm hàng "ngưỡng gốc Otsu".

---

## 4. Thực nghiệm (đặc tả §6.2)

Quy ước chung:
- Mọi lệnh chạy theo `RUNBOOK_v2` (Đợt 8). Mọi log `cita.trial.v1`; mọi phiên có `manifest.json` + sha256.
- Khoảng cách làm việc 65 cm; LensPosition 1,5; AE/AWB tắt; AWB đo một lần cho mỗi đèn (`awb`).
- **Gốc tọa độ slider = vạch xuất phát**, vì không có công tắc hành trình (R5-A1).
  - Kiểm vạch ở đầu và cuối mỗi phiên.
  - Phiên bị ngắt giữa chừng thì đưa bàn trượt về vạch rồi mới chạy tiếp (CL5).
- **Mã nguồn trên Pi khi chụp:**
  - `cita-exp-v1.2` cho tới hết E0.6;
  - sau đó `cita-capture-v1.4`;
  - từ E2 dùng `cita-exp-v1.4`.
  - Commit đang chạy ghi trong manifest và trong nhật ký rig.
- Đèn: **L0** = đèn phòng khuếch tán; **L1** = L0 + một đèn bàn chiếu xiên ~45°, vị trí đèn đánh dấu trên bàn, **không di chuyển** trong suốt E2/E3.
- Vai trò: **P** = người dùng (pose + phát hiện thay đổi, phân tích), **R** = vận hành rig, **D** = in ấn/hư hại/nhãn, **A** = thành viên AI, **W** = biên tập bài, **GV** = thầy cô.

### E0 – Đặc trưng hệ thống (~1 ngày rig; 15–16/12)

| Mã | Mục đích | Cách làm | Kết quả | Thời gian [GĐ] | Ai |
|---|---|---|---|---|---|
| E0.1 | Calibration + vật mốc | Giữ `camera_params_lens_1.5.yaml` (RMS 0,713 px). **Kiểm nhanh:** chụp bảng GT ở 3 vị trí; lỗi chiếu lại trung bình ≤ 1 px [MT], nếu không đạt thì hiệu chuẩn lại trước mọi thí nghiệm. **Diamond và bảng GT in lại trên tấm cứng:** đo cạnh ô bằng thước kẹp, ghi vào profile; kiểm phẳng bằng thước thẳng, khe hở ≤ 0,5 mm [MT] (R5-A2). Kiểm fingerprint trong mọi manifest | RMS, cạnh ô đo được, độ phẳng | 30 phút | P, D |
| **E0.7** | **Bằng chứng D1** (làm **trước** khi khóa servo, trên code v1.2) | `repeat --axis pan --levels 2,5 --reps 20 --both-sides`; tương tự `tilt`; `burst --n 60 --interval-s 30` khi giữ PWM (trôi ~30 phút) | Độ lặp lại (σ), trễ (rơ), trôi theo thời gian; so với ngưỡng quay cần | ~1 giờ | R, P |
| (khóa) | Khóa pan-tilt cơ khí ở vị trí ngắm thẳng; ngắt servo = **rút dây 2 servo nhưng giữ bo PCA9685 trên I2C**, vì code v1.2 cần bo này (R5-A4) | Keo/ốc + băng dính; chụp ảnh trạng thái | Ghi vào nhật ký rig | 20 phút | R |
| (vạch) | Đặt vạch xuất phát cho slider (R5-A1) | Đo hành trình thật. Vạch X: phía − còn ≥ 60 mm, phía + còn ≥ 130 mm. Vạch Z ở giữa ray. Xác định chiều + bằng một lệnh nhỏ 5 mm | Ghi vào nhật ký rig và `FRAMES_AND_UNITS` | 20 phút | R |
| E0.4 | Slider: độ lặp lại, rơ, thời gian chờ hết rung; **xác nhận trục Z là chiều sâu** | `settle --axis x/z`, `repeat --axis x/z --levels 10,40 --both-sides` | t_s, σ lặp lại, rơ (µm); dấu trục; ghi FRAMES_AND_UNITS | ~1,5 giờ | R |
| E0.6 | **Độ lắc xe trượt** (quyết định M4-T) | `grid --x -40..40 bước 10 --z 0 --frames 5`, rồi `--x 0 --z -20..20 bước 10`; `e0_repeat --mode response` → rx, ry, rz theo vị trí | Độ dốc °/mm, p95 của độ lớn góc dọc hành trình; quy tắc Q3 | ~40 phút | R, P |
| E0.5 | Chất lượng GT | (i) `burst --n 60` ở golden → jitter tĩnh GT-B; (ii) **so GT-B với GT-A** trên lưới E0.6 → tỉ lệ thang, phần dư RMS; (iii) hiệu chuẩn hướng trục X/Z cho GT-A (bình phương tối thiểu, **dữ liệu E0, không phải E1**) | σ_GT-B (mm, °) cho 1 và 3 khung; σ_GT-A; bảng "sàn GT" | dùng chung dữ liệu E0.6 + 15 phút | P |
| E0.2–E0.3 | Nhiễu và σ bằng VCE trên tranh hiệu chuẩn **P000** | `grid --x -20,0,20 --z -10,0,10 --frames 3 --with-stereo` (không còn pan) | `noise_model.yaml` (σ_d, σ_o, độ dư) | ~30 phút + chạy offline | R, P |
| E0.3b | Chọn nguồn golden | `e0_stereo_check` trên phiên E0.3 | Quy tắc có sẵn; ghi CHANGELOG **trước** eval E1 | offline | P |
| E0.8 (nên có) | Độ cứng khối camera–slider sau vận chuyển | Cặp stereo trước và sau khi nhấc rig, mang đi ~50 m, đặt lại; so `angle_to_camera_x` | Thay đổi hướng trục X trong hệ camera (°); nếu > 0,2° [MT] thì phải hiệu chuẩn lại J mỗi chuyến | 20 phút | R |

- Tiêu chí E0: tất cả số liệu trên có trong `results/E0/*.json` và CHANGELOG **trước** tag `cita-params-v2.1` (xem §7.3).
- Rủi ro: servo không khóa chắc → E0.8 phát hiện; trục Z không phải chiều sâu → sửa lưới E1 và ghi Limitations.

### E1 – So sánh thuật toán ước lượng vị trí (offline; lõi RQ1; 17–18/12)

- **Mục đích:** H1a, H1b, H1c.
- **Thiết lập:** 4 tranh mờ in trên formex (kết cấu cao / vừa / thấp / nhiều mảng phẳng), **không** dùng P000. Mỗi tranh **2 phiên** độc lập (khác thời điểm, golden + stereo riêng) → 8 phiên.
  - Lưới chỉ tịnh tiến: X ∈ {−40, −20, −10, −5, 0, 5, 10, 20, 40} mm × Z ∈ {−20, −10, 0, 10, 20} mm = 45 vị trí/phiên, 3 khung/vị trí, thứ tự xáo theo seed.
  - **Không xoay giá tranh** (bỏ ở v2.1, R5-B4). Kiểm định χ² của M4-T dùng:
    - khung lệch 0 của E1, quay bán tổng hợp (K14; yaw/pitch 0,5–4°);
    - các lần đặt lại của E2.
  - Ánh sáng: L0 cho cả 8 phiên. L1 tùy chọn (danh sách cắt giảm).
  - Hai phiên của cùng một tranh làm **khác ngày**: phiên 1–4 ngày 17/12, phiên 5–8 ngày 18/12.
- **Biến độc lập:** phương pháp; tranh; (phụ) độ lớn tịnh tiến. **Biến phụ thuộc:** `e_t_first` (mm, chính), `e_R` (°), thất bại, rơi về Diamond, độ phủ 2σ, thời gian.
- **Nhánh:** M1; M2 (848×480), M2-full; M3; M4; **M4-T (mềm, có χ²)**; M5; M5-T nếu kịp. Ablation: M4-T cứng; nguồn golden (3 nguồn); Huber tắt; M4-jitter.
- **GT:** GT-A cho vị trí chỉ tịnh tiến (chính cho H1b; phụ cho H1a); GT-B cho mọi vị trí (chính cho H1a, H1c); báo cả hai, kèm "sàn GT" từ E0.5.
- **Cỡ mẫu và lý do:** ~8 × 45 = 360 đơn vị tịnh tiến, cộng các khung quay bán tổng hợp dùng cho kiểm định χ². Bootstrap theo cụm cần ≥ 5 phiên → 8 phiên. Với so sánh ghép cặp Wilcoxon, n hiệu dụng giảm do tương quan trong phiên nhưng vẫn dư cho hiệu ứng ≥ 20% [GĐ].
- **Thứ tự:** lưới xáo theo seed; thứ tự tranh xáo; 2 phiên của cùng tranh cách nhau ≥ 2 giờ hoặc khác ngày.
- **Chỉ số:** trung vị, p95, RMSE, CI 95% bootstrap cụm; thiên lệch theo trục; tỉ lệ thất bại; tỉ lệ khóa bị bác (M4-T); độ phủ 2σ (a priori/a posteriori); thời gian trên máy phân tích (trên Pi 4 chỉ khi làm K8).
- **Thống kê:** đơn vị = vị trí; Friedman trên mọi phương pháp (đơn vị chung); Wilcoxon ghép cặp cho **họ so sánh định trước**, Holm trong họ:
  - họ chính: M4−M3, M4−M1 (H1a); M4-T−M4 trên đơn vị tịnh tiến (H1b); M4−M2 (H1c);
  - họ phụ (báo riêng, Holm riêng): M5−M4, M4−M4-jitter, M2-full−M2, M4-T cứng−mềm, Huber tắt.
- **Tiêu chí:** như H1a–H1c (§1.5). Thêm: kiểm định χ² phải bác khóa ≥ 80% [MT] trong hai trường hợp: (i) khung quay bán tổng hợp ≥ 0,5°; (ii) lần đặt lại E2 khi khóa theo golden. Nếu không đạt, M4-T không an toàn để triển khai → nói rõ.
- **Dữ liệu ghi:** phiên `cita.session.v1` + manifest + sha256; log replay/eval; `eval_units.csv`.
- **Thời gian rig [GĐ]:** ~20–25 phút/phiên → ~3–3,5 giờ.
- **Ai:** R chụp; P replay/eval.
- **Rủi ro:** độ lắc lớn làm M4-T kém → báo trung thực (§9); bảng bị lóa → che sáng; ít đặc trưng trên tranh kết cấu thấp → đó là kết quả.

### E3 – Phát hiện thay đổi tới đầu vào AI (RQ2; lõi thứ hai; val 16/12, test 17–18/12)

- **Mục đích:** H2a, H2b, H3; ước lượng ngưỡng chịu lệch τ*_t theo bề mặt (đầu vào cho RQ3).
- **Bản in và bề mặt:**
  - 8 bản ở v2.1, tách val/test theo bản in (sửa sau R4-C2).
  - Bỏ relief (R5-B2).

| Bề mặt | Cách làm (rẻ) | val | test | Vai trò |
|---|---|---|---|---|
| matte (mờ phẳng) | In giấy mờ, dán phẳng lên formex | 1 | **2** | chính |
| glossy (bóng) | In giấy ảnh bóng hoặc cán màng bóng | 1 | **2** | chính |
| framed (có khung) | Bản mờ đặt trong khung ảnh sâu ~20 mm, **không kính** | 1 | 1 | thăm dò |

- **Bố trí tranh và mốc:**
  - bản in đặt vào chỗ có chặn góc trên giá;
  - **tấm mốc dùng chung** (Diamond + bảng GT trên một tấm cứng) cố định vào cùng giá (`setup/SETUP_TU_DAU.md` §2.3).
  - Bản in **không được tháo khỏi giá** trong suốt S0 → S2.
  - Hư hại tạo tại chỗ, cẩn thận không chạm vào giá.

- **Đèn:** L1 cho toàn bộ E3 (cần đèn xiên để bề mặt bóng thể hiện). L0 tùy chọn cho matte + glossy ở lệch 0, 10 mm.
- **Giai đoạn hư hại:** S0 (nguyên), S1, S2 (cộng dồn); S3 nếu kịp. Mỗi giai đoạn thêm 2–4 hư hại, ít nhất 1 cái < 5 mm; **nhật ký**: loại, vị trí (mm, so với góc tranh), kích thước (mm), ảnh cận cảnh, người tạo, giờ.
- **Loại cặp ảnh** (golden = S0 lệch 0; current = giai đoạn Sk ở lệch d):

| `offset_type` | Mức | Tạo bằng | Ghi chú |
|---|---|---|---|
| none | 0, lặp 3 lần | slider về home | Đo FAR nền và độ lặp lại |
| translation | X: 2, 5, 10, 20 mm; Z: 5, 10, 20 mm | slider (GT-A) | Tự động |
| rotation_synth | 0,5°, 1°, 2°, 4° (yaw và pitch) | K R K⁻¹ trên mọi ảnh lệch 0 | Không tốn giờ rig (K14); ghi rõ "bán tổng hợp"; **nguồn chính cho H2a** |
| replacement | Theo E2 (quay thật ~0,5–5° [GĐ] + dịch dư) | Đặt lại bằng tay (E2), lệch đo bằng GT-B | Lấy từ E2; **kiểm chéo vật lý cho H2a** (thay cho quay quanh chốt, R5-B3) |

- **Cỡ mẫu [GĐ]** (sửa sau R4-C2):
  - **Test, mỗi bản:**
    - S0 chụp **2 lượt**, mỗi lượt gồm lệch 0 ×3 và 7 mức tịnh tiến = 20 lần;
    - S1 và S2 mỗi giai đoạn 1 lượt = 10 lần;
    - tổng 40 lần chụp/bản; 5 bản → ~200 lần chụp.
  - **Bán tổng hợp:** mỗi lần chụp lệch 0 × 8 mức quay → ~5 bản × 3 giai đoạn × 3–6 × 8 ≈ 500 cặp, không tốn giờ rig.
  - **Val, mỗi bản:**
    - S0 và S1, mỗi giai đoạn gồm lệch 0 ×3 + tịnh tiến 2, 5, 10 mm = 12 lần;
    - 3 bản → 36 lần.
  - **Cặp không đổi ở val:**
    - 3 × 6 = 18 cặp thật;
    - cộng bán tổng hợp ≤ 1° (≥ 36);
    - đủ yêu cầu ≥ 20 cặp của `calibrate_thresholds`;
    - các cặp vẫn tương quan theo bản in → ghi cảnh báo.
- **GT thay đổi:** hộp trong hệ ảnh golden; mỗi hư hại vẽ **một lần** trên ảnh đã căn của giai đoạn nó xuất hiện, rồi dùng cho mọi cặp (hộp cố định trong hệ golden). **Hai người gán độc lập toàn bộ** (số hư hại nhỏ, ~70 [GĐ]) → độ đồng thuận (IoU trung bình của hộp khớp, F1 giữa hai người). Kích thước mm lấy từ nhật ký.
- **Pipeline:** P0 (PBL; ngưỡng Otsu gốc + bản ngưỡng chọn trên val); P1; **P2**; **PN** (Nishidate cài lại: Lab + CLAHE, ECC homography khởi tạo đơn vị, ngưỡng trên |ΔL|, ghi "our reimplementation" và các giả định); PN+ (ECC khởi tạo từ SIFT-RANSAC; mở rộng của nhóm, ablation). K10 (ORB/AKAZE) đã cắt ở v2.1. P3/P3v/P4 thuộc phần AI.
- **Ngưỡng:** mỗi pipeline một ngưỡng, chọn **chỉ trên val** với FAR mục tiêu 5% trên cặp không đổi lệch ≤ 2 mm; khóa bằng tag `cita-thresholds-v2.1`; chạy test **một lần**.
- **Chỉ số (phần không phân lớp):**
  - **chỉ số chính của đường chịu lệch** (sửa sau R4-C2): **FAR_out** = tỉ lệ ảnh có ≥ 1 vùng ứng viên nằm ngoài mọi hộp GT, tính trên **mọi** cặp S0–S2 (nhiều mẫu hơn hẳn chỉ dùng cặp không đổi), và **số vùng dương tính giả/ảnh**;
  - FAR trên cặp không đổi (CI Wilson) – phụ; AUC mức ảnh; TPR ở FPR 5%; P/R/F1 mức vùng (IoU ≥ 0,25 hoặc tâm trong hộp);
  - recall theo cỡ (< 5 / 5–15 / > 15 mm); thời gian chạy (máy phân tích, Pi 4);
  - **đầu vào AI:** recall vùng ứng viên (tỉ lệ hư hại thật có ≥ 1 vùng ứng viên phủ) và số ứng viên/ảnh.
- **Đường chịu lệch:** cho từng (bề mặt × loại lệch): FAR_out, số vùng dương tính giả/ảnh, recall vùng ứng viên, `image_score` (trung vị + CI) theo độ lớn đo được. **Ngưỡng chịu lệch** τ*_t(bề mặt) = độ dịch lớn nhất mà FAR_out ≤ FAR_out,0 + 5 điểm % **và** recall ứng viên ≥ recall_0 − 5 điểm % (nội suy log tuyến tính giữa các mức đo; CI bằng bootstrap phân tầng: bản in → cặp) [MT]. Phân tích độ nhạy (phụ lục): biên 2 và 10 điểm %.
- **Thống kê:**
  - **H2a:**
    - Kiểm định tương đương (TOST, biên 5 điểm %) cho FAR_out và recall ứng viên ở mỗi mức quay so với lệch 0, theo bề mặt.
    - Dữ liệu bán tổng hợp là nguồn chính.
    - Kiểm chéo vật lý bằng cặp `replacement` sau nhánh (c) của E2 (glossy, L1): FAR_out của chúng phải nằm trong dải dự đoán từ (quay bán tổng hợp cùng độ lớn) kết hợp (tịnh tiến bằng dịch dư đo được).
  - **H2b:**
    - Độ dốc của số vùng dương tính giả/ảnh (và `image_score`) theo log(1 + d); so glossy với matte (2 bản mỗi loại; bootstrap phân tầng bản in → cặp).
    - framed so với matte là thăm dò: chỉ 1 bản, suy luận có điều kiện theo bản in, ghi rõ.
  - H3: Cochran Q cho FAR (cặp không đổi) và FAR_out (mọi cặp) của P0, P2, PN trên cùng cặp, rồi McNemar ghép cặp có Holm; AUC so bằng bootstrap ghép cặp.
- **Tiêu chí:** như H2a, H2b, H3.
- **Dữ liệu ghi:** `pairs.json` (`cita.pairs.v2`: `offset_type`, `offset_t_mm`, `offset_R_deg`, `gt_source`, `surface`, `stage`, `lighting`, `print_id`), GT `cita.change_gt.v1`, nhật ký hư hại, `AIInputPackage` từng cặp.
- **Thời gian rig [GĐ]:** test ~35–40 phút/bản × 5 + val ~20 phút/bản × 3 ≈ 4–4,5 giờ, đã gồm thời gian tạo hư hại tại chỗ. Nếu trễ: cắt framed (§8).
- **Ai:** D tạo hư hại + nhật ký + nhãn (2 người gán); R chụp; P replay/eval; A nhận `AIInputPackage`.
- **Rủi ro:** độ dốc của glossy phụ thuộc vị trí đèn → cố định và chụp ảnh vị trí đèn; hư hại nhỏ khó gán → dùng nhật ký mm.

### E2 – Đặt lại thiết bị (RQ3; quy mô nhỏ; 19/12)

- **Mục đích:** H4; số liệu cho C1.
- **Thiết lập:**
  - Rig đặt trên mặt bàn có vạch cho đế (2 góc chữ L dán băng dính).
  - Laptop điều phối qua SSH tới Pi (`capture_session manual|jog`) và tính pose tại chỗ. **Không** đi qua server/MQTT/DB (K6, R5-B5). 2 tranh **bóng** dưới L1: (i) một bản không đổi (đo FAR), (ii) một trong hai bản glossy test của E3 ở giai đoạn cuối (đo recall), golden của bản (ii) là golden S0 của E3.
- **Quy trình mỗi lần thử (tuần tự ghép cặp):**
  1. nhấc rig khỏi vạch, đặt sang chỗ khác theo danh sách lệch ngẫu nhiên có seed (dịch 5–30 cm, xoay 5–20°) [GĐ];
  2. **(a)** người đặt lại theo vạch → chụp 3 khung → đo lệch bằng GT-B;
  3. **(b)** chạy `guide_placement` trên ảnh vừa chụp → người chỉnh đế theo hướng dẫn (≤ 3 vòng) → chụp → đo;
  4. **(c)** bộ điều khiển 2 trục (K7a; hướng trục lấy từ `gt_odometry.yaml`/golden) tính lệnh X/Z → `jog` → chụp 3 khung → đo; tối đa 3 vòng;
  5. lưu cặp ảnh (golden, ảnh cuối mỗi bước) cho E3 (`offset_type: replacement`).
- **Cỡ mẫu:** 2 tranh × 12 lần = 24 lần đặt (mỗi lần cho cả a, b, c). Lý do: kiểm định dấu chính xác ghép cặp với 24 cặp đủ phát hiện chênh tỉ lệ đạt ngưỡng 30% → 90% [GĐ].
- **Thứ tự:** danh sách lệch ban đầu xáo theo seed; 2 người đặt luân phiên (ghi ai đặt).
- **Chỉ số:** lệch tịnh tiến (mm, theo X/Y/Z) và quay (°, yaw/pitch/roll) còn lại sau a, b, c; số vòng hướng dẫn, số lệnh slider, thời gian; **tỉ lệ nằm trong τ*_t** (từ E3); FAR/recall của cặp ảnh sau mỗi bước.
- **Thống kê:** kiểm định dấu chính xác (McNemar) cho tỉ lệ trong ngưỡng (a vs c, b vs c), Wilcoxon ghép cặp cho lệch còn lại; Holm trong họ.
- **Phân tích phụ** (R5-B4, không tốn thêm giờ rig):
  - sai số pose của M1–M4 so với GT-B khi có quay thật (RQ1);
  - tỉ lệ kiểm định χ² bác khóa theo golden;
  - cặp ảnh sau (c) dùng làm kiểm chéo vật lý cho H2a.
- **Tiêu chí:** H4. Thêm: Y và roll còn lại được báo, không tính vào thành công.
- **Thời gian rig [GĐ]:** ~6 phút/lần → ~2,5 giờ.
- **Ai:** R + một người đặt; P chạy công cụ.
- **Rủi ro:** người đặt quá giỏi (a đã trong ngưỡng) → kết quả là "slider không cần cho mức lệch này" → nói đúng như vậy; slider hết hành trình → ghi `out_of_range`, đó là lý do có (b).

### ES – Đã bỏ khỏi paper (v2.1, R5-B1)

- Dữ liệu tổng hợp (`synth.py` hiện có) chỉ dùng cho unit test và smoke test của code.
- Paper không có mục ES; không làm K9.
- Tùy chọn sau khi đóng băng kết quả (chỉ khi dư ≥ 1 ngày): quét sai hướng δθ cho M4/M4-T trên `synth.py` hiện có, báo như phụ lục và ghi rõ "synthetic".

### EB – Benchmark công khai
- Không làm (R3 §1). Tùy chọn sau đóng băng (≤ 1 ngày): tập con phẳng của CYWS.

### Phần AI (giao diện bàn giao)
- `AIInputPackage` (`cita.ai_input.v1`): vùng ứng viên trong hệ ảnh golden + crop chặt/rộng từ ảnh đã căn, `bbox_src_xyxy`, `src`.
- Bên pose/thay đổi cam kết: recall vùng ứng viên và số ứng viên/ảnh theo từng điều kiện (E3).
- Kết quả phân lớp: "do thành viên AI cung cấp" (P3/P3v/P4).
- **Thời điểm bàn giao (R4-C8):** gói của val bàn giao ngay; gói của test chỉ bàn giao **sau khi** mô hình AI đã đóng băng (có tag hoặc sha256 file `.pt`), để không ai chỉnh mô hình trên test.

---

## 5. Mối đe dọa với tính đúng đắn (đặc tả §6.3)

| Nhóm | Rủi ro | Cách giảm |
|---|---|---|
| Nội tại | GT có sai số | Hai tầng GT; báo "sàn GT" từ E0.5 cạnh mọi bảng; phương pháp có sai số < 3 × sàn GT-B thì chấm bằng GT-A |
| Nội tại | Marker/bảng GT không phẳng, sai tỉ lệ in (Diamond trên carton) | In lại trên tấm cứng; đo cạnh ô bằng thước kẹp, ghi vào profile; kiểm phẳng ở E0.1 (R5-A2) |
| Nội tại | Gốc slider trôi (không có công tắc hành trình) | Vạch xuất phát; kiểm vạch đầu/cuối phiên; lệnh `jog`; giới hạn hành trình bất đối xứng (R5-A1) |
| Nội tại | Tranh/bảng trôi giữa các lần chụp | Tấm mốc (Diamond + bảng) cố định vào giá, bản in có chặn góc, hoặc dán cả ba lên cùng một tấm formex; chụp lệch 0 lặp lại đầu và cuối phiên; cặp lệch 0 cho biết trôi |
| Nội tại | Ánh sáng đổi trong phiên dài | AE/AWB tắt, AWB đo một lần; đèn cố định; phiên ngắn (≤ 1 giờ); cặp lệch 0 cuối phiên |
| Nội tại | Rò rỉ tham số | Chọn σ, nguồn golden, chế độ M4-T trên E0; ngưỡng trên val; tag trước khi đánh giá (§7.3) |
| Nội tại | Hướng trục slider cho GT-A ước lượng trên chính E1 | Hiệu chuẩn trên dữ liệu E0, đóng băng trước E1 |
| Cấu trúc | Bản in khác tranh thật (lớp sơn, vecni, khung kính) | Ba bề mặt có chủ đích (mờ, bóng, có khung); gồ chỉ lập luận bằng mô hình; Limitations |
| Cấu trúc | Hư hại thủ công | Nhật ký mm; nhiều cỡ; hai người gán |
| Cấu trúc | Quay bán tổng hợp không có vignetting cố định | Kiểm chéo bằng cặp đặt lại thật của E2 (quay thật + dịch dư đo bằng GT-B) |
| Ngoại tại | Một rig, một phòng, một khoảng cách | Nêu rõ; dữ liệu công bố để người khác thử |
| Thống kê | Cỡ mẫu nhỏ, đơn vị tương quan | Đơn vị = vị trí; bootstrap theo cụm (phiên, bản in); ≥ 5 cụm |
| Thống kê | Nhiều phép so sánh | Họ so sánh định trước + Holm; họ phụ tách riêng |
| Thống kê | Chọn kết quả đẹp | Báo mọi nhánh, mọi phiên (kể cả `excluded` có lý do) |

---

## 6. Trình bày kết quả

### 6.1 Bảng và hình dự kiến (đặc tả §6.4)

- Phần của nhóm tối đa 4 hình + 4 bảng (R5-B6).
- F5 gộp vào F3 nếu thiếu chỗ.
- T2 chỉ có cột thời gian trên Pi khi đã làm K8.

| Mã | Nội dung | Nguồn số liệu |
|---|---|---|
| F1 | Rig + nguyên tắc D2 (3 bậc tự do của đế; dịch → slider, quay → homography) + pipeline tới AI | Vẽ tay (không dùng hình bài gốc) |
| F2 | E1: phân bố `e_t_first` theo phương pháp (hộp hoặc CDF), đánh dấu sàn GT | `eval_pose` → `make_figures` (K4) |
| F3 | **Đường chịu lệch**: FAR và recall ứng viên theo tịnh tiến và theo quay, từng bề mặt | `eval_change` → `make_figures` |
| F4 | E2: lệch còn lại sau a/b/c (tịnh tiến vs quay), vùng ngưỡng τ* | `eval_replacement` → `make_figures` |
| F5 | Ví dụ định tính (vệt phản xạ dịch theo tịnh tiến; crop đầu vào AI) + chỗ cho hình của phần AI | ảnh từ phiên đã đóng băng |
| T1 | So với hệ liên quan (Hung, ACR, Nishidate, nhóm) – "số do tác giả công bố" | R1, R2 |
| T2 | E1: e_t, e_R, thất bại, rơi về Diamond, độ phủ 2σ, thời gian (máy phân tích; Pi nếu có K8); dòng sàn GT | `make_tables` E1 |
| T3 | E3: P0/P1/P2/PN(+) – FAR, AUC, F1 vùng, recall < 5 mm, recall ứng viên, ứng viên/ảnh, thời gian | `make_tables` E3 |
| T4 | E2 + E0 rút gọn (độ lặp lại servo vs slider, độ lắc) + **BOM có giá mua thực tế** (R4-B5) | `make_tables` E2/E0; BOM từ hóa đơn nhóm |
| T5 | Phần AI | thành viên AI |

### 6.2 Dàn ý paper (đặc tả §6.5; 12 trang LNCS, chỉ gạch đầu dòng)

| Mục | Trang | Nội dung | Người viết |
|---|---|---|---|
| Abstract | — | vấn đề; nguyên tắc D2; 3 con số chính (E1, E3, E2) | W + P |
| 1 Introduction | 1,0 | giám sát tranh; chi phí ACR; câu hỏi "trục nào cần cơ khí"; đóng góp C1–C4 | W |
| 2 Related Work | 1,0 | ACR/FGCD; rephotography; pose marker + keypoint, known rotation; phát hiện thay đổi giá rẻ; giám sát tranh | P |
| 3 System and Principle | 1,25 | rig 2 trục, khóa pan-tilt; lập luận 3 bậc tự do; homography quay thuần vs mặt phẳng; F1 | P |
| 4 Method | 2,0 | 4.1 pose (M2 kế thừa Hung; M4 VCE; M4-T + χ²); 4.2 hướng dẫn đặt máy + điều khiển 2 trục; 4.3 P2 + đầu vào AI | P |
| 5 AI module | 1,0 | **thành viên AI** | A |
| 6 Experiments | 4,0 | 6.1 setup, GT, giao thức, yêu cầu vận hành; 6.2 E1; 6.3 E3; 6.4 E2; (6.5 AI – thành viên AI) | P (+A) |
| 7 Discussion & Limitations | 0,5 | §1.9; kết quả bất lợi | P + W |
| 8 Conclusion | 0,25 | | W |
| References | ~1,0 | ~20–25 mục, đủ DOI (R2) | P |

### 6.3 Diễn giải định trước: "nếu kết quả là X thì nói Y" (đặc tả §9.4)

| Kết quả | Paper nói gì |
|---|---|
| H1a đúng | Trọng số theo nhiễu (VCE) đáng dùng; trọng số PBL làm hệ lai gần như "chỉ Diamond" |
| M4 ≈ M3 | Nhiễu Diamond thực tế đủ nhỏ để trọng số không quan trọng ở 4K; giá trị còn lại là độ bền (tỉ lệ thất bại, rơi về Diamond) |
| H1b đúng | Khóa hướng bằng cơ khí là "thông tin miễn phí", giảm sai số tịnh tiến; giới hạn: chỉ khi không đặt lại máy hoặc có hướng tham chiếu |
| M4-T ≈ hoặc kém M4 | Độ lắc xe trượt (E0.6) đặt sàn; báo con số °/mm và khuyến nghị ray tốt hơn; không giấu |
| χ² không bác khóa với quay bán tổng hợp hoặc khi đặt lại (E2) | M4-T không an toàn để triển khai; chỉ dùng trong phiên không đặt lại |
| H1c đúng (M4 < M2) | Mốc tỉ lệ từ marker + trọng số đúng giúp so với pipeline không marker; ghi M2 là bản cài lại |
| M2 ≈ M4 | Tranh nhiều kết cấu thì không cần marker cho pose; marker vẫn cho hệ world cố định |
| H2a đúng | Quay ≤ 4° được phần mềm bù; không cần trục quay cơ khí |
| H2a đúng trên bán tổng hợp nhưng cặp đặt lại (E2) kém hơn dự đoán | Phần chênh do vignetting, dịch dư hoặc đèn; báo dịch dư đo bằng GT-B và nêu giới hạn |
| H2b đúng | Slider cần thiết cho bề mặt bóng/khung; τ*_t là yêu cầu kỹ thuật cho rig |
| H2b sai với matte (phẳng mờ không nhạy dịch) | Đúng dự đoán vật lý: với tranh mờ phẳng homography đủ; slider chỉ cần khi bề mặt bóng/khung |
| H2b sai với cả glossy | Dưới L1 vệt phản xạ không đủ mạnh hoặc ROI/chuẩn hóa sáng che; báo và thảo luận hướng đèn |
| H3 đúng | ROI + ECC + chuẩn hóa sáng giảm báo động giả so với PBL và Nishidate |
| P2 ≈ PN | Căn ảnh tốt là đủ; khác biệt nằm ở ROI/ngưỡng; báo trung thực |
| H4 đúng | Rig 2 trục + hướng dẫn đưa ≥ 80% lần đặt lại vào ngưỡng |
| (a) đã đạt ngưỡng | Với vạch tốt, slider không cần cho mức lệch này; giá trị của hệ là kiểm chứng định lượng |

---

## 7. GT, đối chứng, đóng băng số liệu (đặc tả §7)

### 7.1 Ground truth
- **GT-A (số bước slider):** c_gt = x_cmd · a_x + z_cmd · a_z (+ hằng số), a_x, a_z ước lượng bằng bình phương tối thiểu từ GT-B trên **phiên E0.6** (không dùng E1), đóng băng trong `configs/rig/gt_odometry.yaml`. Độ bất định: sai số bước vít me + sai số hướng; báo từ phần dư E0.5.
- **GT-B (bảng ChArUco):**
  - Bảng nằm cùng mặt phẳng với tranh, dán chắc lên tấm cứng; cạnh ô đo bằng thước kẹp (E0.1).
  - `board_mask` loại vùng bảng khỏi đặc trưng của mọi phương pháp.
  - Trung bình 3 khung.
  - Độ bất định lấy từ E0.5: jitter tĩnh, tỉ lệ thang GT-B/GT-A, phần dư.
- **GT-C:** bỏ ở v2.1; chỉ dùng trong unit test.
- **Quy tắc dùng GT [MT]:** mỗi phương pháp, nếu trung vị e_t (GT-B) < 3 × sàn GT-B thì so sánh liên quan dùng GT-A (chỉ vị trí tịnh tiến) và ghi chú dưới bảng.
- **GT thay đổi:** hộp trong hệ ảnh golden; hai người gán độc lập toàn bộ; báo IoU trung bình và F1 giữa hai người; kích thước mm từ nhật ký. Nhãn mâu thuẫn được hòa giải bởi người thứ ba, có ghi.

### 7.2 Đối chứng và so sánh
- Mọi bảng: ≥ 1 baseline ngoài (M2 cho pose, PN cho thay đổi), 1 baseline nội bộ (M3, P0), phương pháp đề xuất.
- Cùng dữ liệu, cùng tham số đã khóa; ghi rõ bản cài lại và điểm khác với bài gốc.

### 7.3 Tránh rò rỉ và chọn tham số thiên vị
- **Khóa theo hai bước (v2.1):**
  - (a) **`cita-protocol-v2.1`**, sáng 16/12, **trước mọi lần chụp E1/E2/E3**: PLAN_v2.1, danh sách mức lệch, seed, họ so sánh, định nghĩa chỉ số.
  - (b) **`cita-params-v2.1`**, tối 16/12, **trước mọi lần đánh giá E1/E2/E3**: σ (VCE), nguồn golden, chế độ M4-T, σ_R, `gt_odometry.yaml`, `noise_model.yaml`. Các tham số này chỉ chọn trên dữ liệu **E0** (P000 + lưới E0.6) và ghi vào CHANGELOG.
- Ngưỡng P0/P2/PN: chỉ trên **val**; tag `cita-thresholds-v2.1` trước khi chạy test; test chạy **một lần**.
- Định nghĩa τ*, FAR_out, biên tương đương (5 điểm %), SESOI (20%, 30%), họ so sánh: ghi trong `cita-protocol-v2.1`, **trước** khi có dữ liệu (R4-C1).
- Gói `AIInputPackage` của test bàn giao cho thành viên AI sau khi mô hình AI đóng băng (R4-C8).
- Tranh E0 (P000) không xuất hiện ở E1; bản in val không ở test; bản in E1 không ở E3.

### 7.4 Quy trình ghi và đóng băng (đưa vào `FREEZE_PROTOCOL.md`, Đợt 8)
1. **Khóa giao thức (hai bước):**
   - danh sách mức lệch, seed, họ so sánh, định nghĩa chỉ số → tag `cita-protocol-v2.1`;
   - profile/config, `gt_odometry.yaml`, `noise_model.yaml` → tag `cita-params-v2.1` (§7.3).
2. **Thu dữ liệu:** mỗi phiên `manifest.json` (sha256 từng ảnh, `servo_enabled: false`, đèn, người chụp, ghi chú); nhật ký phiên giấy + ảnh chụp bàn; không xóa phiên lỗi, đánh dấu `excluded` + lý do.
3. **Đóng băng dữ liệu:** `DATA_MANIFEST.json` (sha256 của mọi manifest) do `freeze_data.py` (K11) sinh; sao lưu ≥ 2 nơi (ổ nhóm + ổ ngoài); tag `cita-data-v1` (chỉ manifest, không ảnh).
4. **Chạy đánh giá:** một lệnh cho mỗi thí nghiệm (RUNBOOK); log mang commit, profile_hash, seed.
5. **Đóng băng kết quả:** `results/` + `RESULTS_MANIFEST.json` (`freeze_results.py`); bảng/hình sinh bằng `make_tables`/`make_figures`, không nhập số tay; tag `cita-results-v1`.
6. **Sau đóng băng:** mọi sửa → `cita-results-v1.N` + lý do trong `CHANGELOG_CITA.md`.

---

## 8. Lịch, phân công, cắt giảm (đặc tả §6.6)

### 8.1 Ba luồng song song và các cổng (v2.1, R5-E1)

- **Luồng H (phần cứng + chụp)** – R, D, P:
  - chạy code đã khóa cho việc chụp: `cita-exp-v1.2` tới hết E0.6 → `cita-capture-v1.4` → `cita-exp-v1.4` (từ E2);
  - **không cập nhật code trên Pi giữa một phiên chụp.**
- **Luồng C (code)** – agent + P duyệt cổng: giai đoạn C0 → C5 theo `CODE_PLAN_v1.4`. Mỗi cổng có danh sách kiểm `checklists/CL6`.
- **Luồng W (viết)** – W, P, A:
  - nhóm tự viết (CITA coi văn bản LLM là đạo văn);
  - phần không phụ thuộc kết quả viết từ 16/12: Intro, Related Work, System, Method.

| Cổng | Điều kiện qua cổng | Người duyệt | Hạn [GĐ] |
|---|---|---|---|
| G-H1 | Pi + thẻ nhớ + phần cứng chạy; smoke test đạt (CL1–CL3) | R, P | 15/12 trưa |
| G0, G1 | Lưới an toàn; tái cấu trúc tài liệu/cấu hình/env. Test xanh, hồi quy khớp | P | 15/12 tối |
| G2a, G2b | Refactor giữ hành vi: G2a phần Pi (H1–H3), G2b phần server (H4–H6). Test đặc tính + hồi quy khớp | P | G2a: 15/12 tối; G2b: 16/12 chiều |
| G3a | **`cita-capture-v1.4`** (K1, K15, giới hạn hành trình): dry-run 0 lệnh servo; thử thật trên Pi | P, R | 16/12 trưa |
| G-P | (a) **tag `cita-protocol-v2.1`**: PLAN_v2.1, mức lệch, seed, họ so sánh; trước mọi lần chụp E1/E3. (b) E0 xong; `gt_odometry.yaml`, `noise_model.yaml`, nguồn golden ghi vào CHANGELOG → **tag `cita-params-v2.1`** | P | (a) 16/12 sáng; (b) 16/12 tối |
| G3b | Đủ K bắt buộc; E2 chạy hết với rig ảo | P | 18/12 chiều |
| G4 | Vòng ổn định đạt → **tag `cita-exp-v1.4`**; cập nhật Pi | P, R | 18/12 tối |
| G-D | Đủ dữ liệu E0–E3 → **`cita-data-v1`** | P | 19/12 tối |
| G-T | Ngưỡng chọn trên val → **`cita-thresholds-v2.1`** | P | 20/12 |
| G-R | Kết quả → **`cita-results-v1`** | P | 21/12 |

### 8.2 Lịch theo ngày

| Ngày | Luồng H (rig) | Luồng C (code) | Luồng W (viết) | Mốc |
|---|---|---|---|---|
| 14/12 (T2) | Tối: CL0 (in, mua, sạc pin, sao lưu thẻ cũ) | Gửi tài liệu và prompt | — | v2.1 |
| 15/12 (T3) | Sáng: SETUP + CL1–CL3. Chiều: E0.1; **E0.7 (servo, v1.2)** → khóa servo, rút dây servo; đặt vạch slider; thử đèn 15 phút; E0.4; E0.6 (+E0.5). Tối: xả dữ liệu (CL5) | C0 → G0; C1 → G1; C2a (H1–H3) → G2a (tối) | P đọc toàn văn Nishidate (cho K5) | G-H1 |
| 16/12 (T4) | Sáng: tag `cita-protocol-v2.1` (P); E0.2–E0.3 (P000), E0.8, vẫn trên v1.2 nếu G3a chưa xong. Trưa, giữa hai phiên: cập nhật Pi lên `cita-capture-v1.4` (CL3 rút gọn). Chiều: E3 val (3 bản: S0, S1) | K1, K15 → G3a (trưa); C2b (H4–H6) → G2b; K13, K3, K14 | Intro, Related Work (ý chính) | G3a, **G-P** |
| 17/12 (T5) | E1 phiên 1–4; E3 test: S0 (2 lượt) → S1 → S2 cho 2–3 bản | K2, K5, K4 | System, Method | — |
| 18/12 (T6) | E1 phiên 5–8 (khác ngày với phiên 1–4); E3 test các bản còn lại; gán nhãn 2 người | K11, K7a, K6, K12; C4 → G4; tối: cập nhật Pi lên `cita-exp-v1.4` | Method, F1 | G3b, **G4** |
| 19/12 (T7) | **E2** (24 lần đặt, K6/K7a); chụp bù | Chỉ sửa lỗi, không thêm tính năng | — | **G-D** |
| 20/12 (CN) | — | P: chọn ngưỡng trên val → G-T; eval E1, E3 test (một lần), E2 | — | **G-T** |
| 21/12 (T2) | — | P: `make_tables`/`make_figures` | Nhận số | **G-R** |
| 22–23/12 | — | — | Experiments, Discussion; **nháp đầy đủ 23/12** | nháp |
| 24–28/12 | — | — | GV góp ý; sửa; kiểm trùng lặp (< 15% [MT]; CITA loại nếu > 20%); LNCS ≤ 12 trang; bản ẩn danh nếu cần | — |
| 29/12 (T3) | — | — | **Nộp EasyChair** (dự phòng 30–31/12) | nộp |

**Phương án dự phòng:**
- Nếu G2 trễ quá nửa ngày: làm K1/K15 thẳng trên code cũ (phương án C trong `CODE_PLAN_v1.4` §1). Phần refactor còn lại dời sang sau khi nộp bài.
- Nếu G3b trễ: chạy E2 với K7a + `guide_placement` gọi tay (`jog` + `manual`); `eval_replacement` chạy sau.

**Danh sách cắt giảm (cắt trước → sau):**
1. EB
2. L1 ở E1
3. M5-T
4. S3
5. PN+
6. K8
7. E0.8
8. cho hai phiên E1 của một tranh chạy cùng ngày (cách ≥ 2 giờ)
9. nhánh (b) của E2 (giữ a và c)
10. bề mặt framed

**Đã cắt hẳn ở v2.1:** ES, relief, quay vật lý quanh chốt, xoay giá tranh ở E1, K7b, K9, K10.

**Danh sách tối thiểu, không được cắt:**
- E0.1, E0.4, E0.5, E0.6, E0.7.
- E1:
  - M1, M2, M3, M4, M4-T;
  - ≥ 5 phiên;
  - có GT-A và GT-B.
- E3:
  - matte + glossy, mỗi loại ≥ 2 bản test;
  - tịnh tiến ≥ 4 mức + quay bán tổng hợp;
  - P0, P2, PN;
  - val/test tách riêng.
- E2: nhánh a và c, ≥ 16 lần đặt.
- Quy trình đóng băng.

---

## 9. Ràng buộc học thuật (nhắc lại cho nhóm)
- Agent chỉ viết kế hoạch/gạch đầu dòng; nhóm tự viết bài.
- Không bịa số liệu/trích dẫn; mọi số ở đây là [GĐ]/[MT]/[MH].
- Ghi kế thừa Hung (M2, khởi tạo stereo, ORB+QuadTree); ghi "our reimplementation" cho M2 và PN; không chép hình/văn của bài gốc.
- Báo cả kết quả bất lợi (§6.3).
- Tranh public domain; không dữ liệu cá nhân; link ẩn danh nếu review ẩn danh.

---

## 10. Checklist tổng (§10 đặc tả)

**Nghiên cứu**
- [x] Đã đọc toàn văn Hung 2025 qua trang MDPI (công cụ đọc trang; nhóm nên đọc lại PDF) và tóm tắt IDW 2023 (không có toàn văn); có phiếu đọc và bảng khác biệt (R1).
- [x] Mỗi chủ đề Đợt 2 có ≥ 2 nguồn đã kiểm chứng (D/C) (R2). Ngoại lệ ghi rõ: Nishidate chỉ mức C (chưa đọc toàn văn); Hartley–Zisserman, Koch mức T.
- [x] Đã tìm và đánh giá benchmark công khai; quyết định "không dùng" kèm lý do (R3 §1).
- [x] Đã kiểm tra tính mới 2023–2026 (web; có giới hạn) (R3 §2).
- [x] Đã kiểm chứng quy định CITA 2027: hạn, mẫu, trang, trùng lặp, LLM, kỷ yếu; **hình thức ẩn danh chưa được công bố** → cần hỏi ban tổ chức (R3 §3).

**Kế hoạch**
- [x] Vấn đề, mục đích, RQ1–RQ3, giả thuyết bác bỏ được (§1.2–1.5).
- [x] Gap; 4 đóng góp gắn thí nghiệm (§1.6–1.7).
- [x] Bảng khác biệt với bài gốc (R1 §3, §1.8).
- [x] GT cho từng thí nghiệm, độ bất định, kiểm tra chéo (§7.1).
- [x] Mỗi thí nghiệm có nhánh, đối chứng, cỡ mẫu, chỉ số, thống kê, tiêu chí (§4).
- [x] Baseline ngoài cho pose (M2) và thay đổi (PN) (§2 Q5).
- [x] Tham số chọn trước; tách val/test (§7.3).
- [x] Threats to validity và Limitations (§5, §1.9).
- [x] Bảng "nếu X thì Y" (§6.3).
- [x] Quy trình đóng băng (§7.4).
- [x] Lịch theo ngày tới 29/12, cắt giảm, tối thiểu (§8).
- [x] Phần AI chỉ có giao diện bàn giao và chỗ trống (§4, §6.2).

**Code**
- [x] `CODE_PLAN_v1.3` được duyệt (14/12, "Được rồi"). Thay bằng `CODE_PLAN_v1.4`: giai đoạn C0–C5 + cổng, theo yêu cầu "tái cấu trúc và refactor trước khi sửa".
- [ ] G0–G2: lưới an toàn, tái cấu trúc, refactor giữ hành vi.
- [ ] G3a `cita-capture-v1.4`.
- [ ] G4 `cita-exp-v1.4`.
- [ ] `RUNBOOK_v2`, `FREEZE_PROTOCOL` (K12).

**Cài đặt và vận hành (v2.1)**
- [x] `setup/SETUP_TU_DAU.md` và `checklists/CL0`–`CL7`.
- [ ] G-H1: Pi + thẻ nhớ + phần cứng chạy (15/12).

**Tuân thủ**
- [x] Không có văn xuôi để dán vào paper; không số liệu/trích dẫn bịa (số đều gắn nhãn).
- [x] Không đụng `.env*`, `ai_module/**`, `client/**`.

---

## 11. Thay đổi sau tự phản biện (Đợt 6)
- Xem `research/R4_self_review.md` (23 điểm, 3 reviewer). Các sửa đã đưa vào bản này:
  - R4-C2 (Nặng): E3 dùng FAR_out và số vùng dương tính giả/ảnh trên mọi cặp; matte và glossy có 2 bản test; S0 chụp 2 lượt; bootstrap phân tầng.
  - R4-A2 (Nặng): cần một phép kiểm vật lý cho phần bán tổng hợp. Ở v2 dùng chốt dưới tâm chiếu; **v2.1 thay bằng cặp đặt lại thật của E2** (R5-B3).
  - R4-A1, R4-C1: định vị lại đóng góp vào H2b/τ*; khóa định nghĩa trước + phân tích độ nhạy biên.
  - R4-B1, R4-B6: yêu cầu vận hành (mặt đỡ cố định) và giới hạn về marker trong bảo tàng.
  - R4-B5: BOM có giá thật trong T4.
  - R4-C8: thời điểm bàn giao gói test cho thành viên AI.
  - Từ trước: GT-A bắt buộc cho H1b; 8 phiên E1; kiểm định χ² cho M4-T; ngưỡng theo cùng FAR mục tiêu cho mọi pipeline; E2 tuần tự; hai người gán toàn bộ nhãn; thử đèn 15 phút trước khi chốt L1.

---

## 12. Thay đổi v2 → v2.1 (rà soát lần 2, `research/R5_rereview_v2.1.md`)

| Mã R5 | Thay đổi | Mục bị sửa |
|---|---|---|
| R5-A1 | Vạch xuất phát slider; kiểm vạch đầu/cuối phiên; lệnh `jog`; giới hạn hành trình bất đối xứng | §4 quy ước, E0 (vạch), §5; K1, K15 |
| R5-A2 | In lại Diamond và bảng GT trên tấm cứng; đo cạnh ô bằng thước kẹp; kiểm phẳng | E0.1, §2 Q1, §5, §7.1 |
| R5-A3 | Thẻ nhớ dùng Raspberry Pi OS (Legacy, 64-bit) Bookworm, Python 3.11; ghim phiên bản gói trên Pi | `setup/SETUP_TU_DAU.md` §4–§5 |
| R5-A4 | Giữ bo PCA9685 cho tới khi Pi chạy `cita-capture-v1.4` | E0 (khóa servo) |
| R5-A5, R5-A6 | Dung lượng: thẻ ≥ 128 GB, xả dữ liệu mỗi tối. Nguồn: thứ tự bật/tắt | SETUP, CL2, CL5 |
| R5-B1 | Bỏ ES (và K9) | §0, §1.7, §2 Q1, ES, §5, §6.2, §7.1 |
| R5-B2 | Bỏ bề mặt relief; E3 còn 8 bản in | §1.5 H2b, §1.9, E3, §5 |
| R5-B3 | Bỏ quay vật lý quanh chốt; kiểm chéo vật lý bằng cặp E2 | §0, §1.9, §3, E3, §5, §6.3 |
| R5-B4 | Bỏ xoay giá tranh ở E1; kiểm định χ² kiểm bằng quay bán tổng hợp + E2 | §3, E1, E2, §6.3 |
| R5-B5 | Code: cắt K7b, K9, K10; K8 tùy chọn; K14 bắt buộc; K6 chạy qua SSH | `CODE_PLAN_v1.4` |
| R5-B6 | Phần của nhóm tối đa 4 hình + 4 bảng | §6.1 |
| R5-B7 | Tái cấu trúc ở mức tài liệu, cấu hình, môi trường; refactor có mục tiêu, giữ hành vi | `CODE_PLAN_v1.4` §2–§3 |
| R5-C1, R5-C5 | Bảng nối bước trong bảo tàng ↔ pipeline ↔ thí nghiệm | §1.10 |
| R5-C2, R5-C3 | Sửa câu chữ "trên Pi"; số liệu lấy từ công cụ offline dùng cùng module | §1.7, §1.9, §6.1 |
| R5-E1 | Lịch ba luồng + cổng; việc chụp không chờ code mới; khóa giao thức hai bước | §7.3, §7.4, §8 |
| — | Tag mới: `cita-protocol-v2.1`, `cita-params-v2.1`, `cita-thresholds-v2.1`, `cita-capture-v1.4`, `cita-exp-v1.4` | §7, §8 |

---

## 13. Định nghĩa đã chốt (G3b, 16/12/2026)

Chốt trước tag `cita-protocol-v2.1`; code tương ứng: `server/tools/experiments/eval_change.py`, `eval_replacement.py`, `app/modules/artifact_pose/control.py`, profile `C-2A`, `M4-T`/`M5-T`.

1. **Khớp vùng (E3, một quy tắc cho mọi chỉ số):** vùng ứng viên **khớp** hộp GT ⇔ IoU ≥ 0,25 **hoặc** tâm ứng viên nằm trong hộp GT (§4 E3).
   - "Ngoài hộp GT" = không khớp hộp nào → FAR_out, số vùng dương tính giả/ảnh.
   - "Phủ" (recall vùng ứng viên) = hộp GT có ≥ 1 ứng viên khớp (không ghép 1–1).
   - Không dùng chiều "tâm hộp GT nằm trong ứng viên".
   - P/R/F1 vùng giữ ghép tham lam 1–1 theo cùng quy tắc khớp.
2. **TOST cho H2a:** không gộp trục. Kiểm từng (bề mặt × trục yaw/pitch × mức 0,5/1/2/4°), cho FAR_out và recall ứng viên, so với lệch 0; biên ±5 điểm %; tương đương khi CI 90 % bootstrap (phân tầng bản in → cặp; cặp quay ghép với ảnh nguồn lệch 0) nằm trong (−5, +5) điểm %.
   - H2a cho một bề mặt **chỉ được ủng hộ khi mọi mức ≤ 4°** của cả hai trục, cả hai chỉ số, đều đạt (intersection–union; thiếu mức nào cũng là không ủng hộ).
   - Bản gộp yaw + pitch chỉ báo phụ. framed báo như thăm dò.
3. **τ*_t:** điểm cắt **đầu tiên** của (FAR_out ≤ FAR_out,0 + biên **và** recall ứng viên ≥ recall_0 − biên), nội suy tuyến tính theo log(1 + d) giữa các mức đo; cặp lệch 0 có d = 0; mức = độ dịch đã ra lệnh, hoành độ = trung vị độ dịch đo được của mức.
   - CI 95 % bằng bootstrap phân tầng print_id → cặp (cặp lấy lại trong từng ô bản in × mức).
   - Kiểm duyệt: không cắt trong dải đo → "> d_max"; cắt trước mức nhỏ nhất → "< d_min".
   - Biên chính 5 điểm %; phân tích độ nhạy với biên 2 và 10 điểm %.
4. **Kiểm chéo `replacement` (thăm dò):** FAR_out quan sát (CI Wilson) so với dải dự đoán = trung bình theo cặp của [max(p_R, p_t), p_R + p_t − p_0] (kẹp về [0, 1]); p_R đọc từ đường quay bán tổng hợp (gộp yaw + pitch) của bề mặt glossy tại góc đo được của từng cặp, p_t từ đường tịnh tiến glossy tại độ dịch dư đo được, p_0 = FAR_out ở lệch 0.
5. **Kiểm định χ² của khóa mềm (M4-T, M5-T):** bác khóa khi θᵀ(Σ_θ + σ_R² I)⁻¹θ > χ²₃(1 − α), α = 0,01; θ = log(R̂ R_refᵀ) của lời giải 6 bậc tự do. Báo trong G4 (dữ liệu tổng hợp): tỉ lệ bác nhầm trên vị trí chỉ tịnh tiến (mục tiêu ≈ α, ≤ 5 %) và tỉ lệ bác đúng trên khung quay K14 ≥ 0,5° (mục tiêu ≥ 80 %, §4 E1).
6. **Bộ điều khiển 2 trục (K7a, E2 bước c):** d = ΔR·(−c) là độ dịch cần thiết trong hệ camera hiện tại; lệnh u = (DᵀD)⁻¹Dᵀ·d, D = [a_x a_z] từ `configs/rig/gt_odometry.yaml`.
7. **Giá trị của E2:** `C-2A` dừng khi ‖c‖ ≤ 1,0 mm, tối đa 3 vòng (chốt; không thay bằng τ*_t). Dự trữ slider của bước (b) và hành trình của bộ điều khiển lấy từ số đo vạch (d₋, d₊) mà P cung cấp trước E2, truyền qua `--x-range-mm`/`--z-range-mm` (bắt buộc khi chạy trên rig; dự trữ = min(−MIN, MAX) mỗi trục); giá trị ghi vào `CHANGELOG_CITA.md`.

---

## 14. Điều chỉnh ngày 16/12: tháo pan-tilt, thu gọn phạm vi

> - §14 thay cho mọi chỗ mâu thuẫn trong §0–§13, `CODE_PLAN_v1.4`, `setup/SETUP_TU_DAU.md`, `checklists/` và `RUNBOOK_v2`.
> - Có hiệu lực trước mọi lần chụp. Tag `cita-protocol-v2.1` đặt trên commit chứa mục này.
> - Mọi số giờ là [GĐ].

### 14.1 Phần cứng: đã tháo hẳn pan-tilt
- Đã tháo Pan-Tilt HAT (PCA9685) và 2 servo MG90S; không gắn lại. Camera gắn cố định lên xe trượt, nhìn thẳng vào tranh.
- Rig còn: 2 slider X/Z, camera cố định, Pi 4B **4 GB**.
- **Không đổi:** thuật toán, pipeline, RQ1–RQ3, giả thuyết, cách đánh giá quay.
  - Quay vẫn đánh giá bằng ảnh bán tổng hợp K R K⁻¹ (K14) và cặp đặt lại thật của E2, như v2.1.
  - Giả định "hướng camera cố định so với trục slider" (§1.4, M4-T) nay đúng theo cấu tạo. Độ lắc xe trượt vẫn đo ở E0.6.
- **Hệ quả:**
  - Code `cita-exp-v1.2` không chạy được nữa (cần bo PCA9685, R5-A4). Mọi lần chụp, kể cả E0, dùng `cita-capture-v1.4` với `--servo-disabled`. R5-A4 hết hiệu lực.
  - Bỏ E0.7 và bước khóa servo. Nếu E0.7 đã chụp trước khi tháo thì giữ số liệu cho D1; nếu chưa thì D1 chỉ dựa vào lập luận hình học ở §1.4.
  - Thử Pi ở G3a = RUNBOOK §1.1 A. Bỏ bước burst trên v1.2 và bước `compare_manifests`.
  - Phiên nào chụp khi camera còn gắn trên pan-tilt: đánh dấu `excluded`, không dùng để chọn tham số.
  - T4 bỏ hàng servo; BOM không có pan-tilt.
  - Limitations thêm: chiều cao và hướng nhìn của camera cố định; tranh phải nằm trọn trong khung hình ở ~65 cm.
- **Kiểm trước E0:**
  - dây TB6600 cắm thẳng vào header của Pi: chân 11 (X PUL+), 13 (X DIR+), 15 (Z PUL+), 16 (Z DIR+), 14 (GND); chỉ cắm hoặc rút khi nguồn 20 V đang tắt;
  - camera bắt vít chắc vào xe trượt; cáp CSI còn chùng khi slider chạy hết hành trình;
  - khoảng cách camera–tranh ~65 cm (LensPosition 1,5);
  - E0.1 kiểm lại hiệu chuẩn: lỗi chiếu lại ≤ 1 px.

### 14.2 Phạm vi chốt: không còn mục "tùy chọn"
- **Giữ (lõi):**
  - E1: M1, M2, M3, M4, M4-T (mềm, có χ²); GT-A và GT-B; họ so sánh chính M4−M3, M4−M1, M4-T−M4, M4−M2 (Holm).
  - E3: P0 (kèm hàng ngưỡng Otsu gốc), **P2**, PN; matte và glossy; tịnh tiến và quay bán tổng hợp; τ*_t; TOST theo §13.
  - E2: nhánh (a) và (c).
  - Tách val/test, các tag, quy trình đóng băng.
- **Chỉ báo mô tả, không kiểm định:**
  - M2-full: một dòng trong T2;
  - M5: chỉ khi E2 (c) dùng M5 để tính lệnh;
  - cặp `replacement` của E2: kiểm chéo thăm dò cho H2a.
- **Cắt hẳn** (không làm trong bài này):
  - E0.7, E0.8; EB/CYWS; K8 (không khẳng định "chạy trên Pi");
  - E1: đèn L1, M5-T, mọi ablation (M4-T cứng, 3 nguồn golden, Huber tắt, M4-jitter), toàn bộ họ phụ;
  - E3: bề mặt framed, S3, đèn L0, P1, PN+;
  - E2: nhánh (b) (`guide_placement`);
  - trong bài: phụ lục độ nhạy biên 2/10 điểm % và TOST gộp hai trục (kết quả code đã tính thì để nguyên).
- Code đã viết cho các mục bị cắt: giữ nguyên, không xóa, không làm thêm.

### 14.3 Cỡ thí nghiệm sau khi thu gọn [GĐ]

| Thí nghiệm | Trước (§4) | Sau | Giờ rig |
|---|---|---|---|
| E0 | E0.1, E0.7, khóa servo, vạch, E0.4, E0.6 + E0.5, E0.2–E0.3, E0.8 (~5,5 giờ) | E0.1; vạch (đo d₋, d₊); E0.4 rút gọn; E0.6 + E0.5; E0.2–E0.3 (+ E0.3b offline); thử đèn 15 phút | ~3,5 giờ |
| E1 | 4 tranh × 2 phiên = 8 phiên | 3 tranh (kết cấu cao / vừa / thấp; bỏ tranh "nhiều mảng phẳng") × 2 phiên = 6 phiên; hai phiên của một tranh khác ngày | ~2–2,5 giờ |
| E3 | val 3 bản; test 5 bản (có framed) | val 2 bản (1 matte, 1 glossy; S0, S1); test 4 bản (2 matte, 2 glossy; S0 ×2 lượt, S1, S2); chỉ đèn L1 | ~3–3,5 giờ |
| E2 | 2 tranh × 12 lần; a → b → c | 2 tranh × 8 lần = 16 lần; a → c | ~1,5 giờ |
| **Tổng** | **~15 giờ** | | **~10–11 giờ** |

- E0.4 rút gọn: `settle` 1 lần cho mỗi trục; `repeat` một mức 20 mm, ~10 lần mỗi chiều, cho X và Z; vẫn xác nhận trục Z là chiều sâu.
- Seed: giữ seed cũ. E1 bỏ 2 phiên của tranh bị cắt. E2 dùng các mục đầu của danh sách lệch có seed (8 mục cho mỗi tranh). Không tạo seed mới.
- Mức lệch, thứ tự xáo, định nghĩa chỉ số: giữ như §4 và §13.
- H2b chỉ so glossy với matte. H4 so (c) với (a): kiểm định dấu chính xác/McNemar ghép cặp.
- `calibrate_thresholds` với 2 bản val vẫn phải có ≥ 20 cặp không đổi (thật + bán tổng hợp ≤ 1°).
- **Mức tối thiểu** (thấp hơn thì dừng và báo P): E1 ≥ 5 phiên; E3 có 2 bản test cho mỗi loại matte và glossy; E2 ≥ 12 lần đặt.

### 14.4 Lịch mới [GĐ]

| Ngày | Rig (R, D) | Code (agent) và P | Mốc |
|---|---|---|---|
| 16/12 chiều–tối | kiểm phần cứng (§14.1); cập nhật Pi; RUNBOOK §1.1 A; E0; xả dữ liệu | commit in vị trí jog; commit §14; T4; tối: xử lý E0 | `cita-capture-v1.4`, `cita-protocol-v2.1` |
| 17/12 | E3 val (2 bản); E1 phiên 1–3; E3 test bản 1–2 (1 matte, 1 glossy) | tham số từ E0; RUNBOOK §1.1 B, C | `cita-params-v2.1`, `cita-exp-v1.4` |
| 18/12 | E1 phiên 4–6; E3 test bản 3–4; gán nhãn 2 người | chỉ sửa lỗi | — |
| 19/12 | E2 (16 lần); chụp bù | chỉ sửa lỗi | G-D `cita-data-v1` |
| từ 20/12 | như §8.2 | | |

- `cita-protocol-v2.1` phải có **trước** khi chụp E3 val.
- `cita-params-v2.1` phải có trước RUNBOOK §1.1 C và trước mọi lần đánh giá.
- Bản glossy dùng cho E2 (ii): chụp E3 test sau cùng (18/12), để nguyên trên giá, giữ nguyên vị trí đèn L1 tới hết E2.

### 14.5 Ghi chú cho phần viết (nhóm tự viết)
- §3 System: "camera gắn cố định, không pan-tilt" thay cho "khóa pan-tilt"; F1 vẽ rig không có pan-tilt.
- C1: bỏ "hướng dẫn đặt máy"; bằng chứng cơ khí = E0.4, E0.6.
- RQ3, H4: rig 2 trục + bù quay bằng phần mềm; so (c) với (a). Bảng §1.10 bỏ hàng `guide_placement`.
- T2: M1, M2, M2-full, M3, M4, M4-T (+ M5 nếu E2 dùng). T3: P0, P2, PN. T4: E2 + E0 (slider, độ lắc) + BOM. F4: a và c.
- Phần cứng: ghi Pi 4B 4 GB.
- Định vị đóng góp (tra cứu 16/12):
  - Bae, Agarwala & Durand 2010 (ACM TOG 29(3), DOI 10.1145/1805964.1805968) cũng để người dời máy và bù quay bằng homography vô cực → nguyên tắc "dời bằng cơ khí, quay bằng phần mềm" **không** phải ý mới. Đóng góp của nhóm = đường chịu lệch theo bề mặt + rig 2 trục giá rẻ + GT độc lập + nối tới phát hiện thay đổi.
  - Đối chiếu dòng ACR dùng cơ cấu quay: Feng et al., CVPR 2016 (DOI 10.1109/CVPR.2016.439); Tian et al., TPAMI 2019 (DOI 10.1109/TPAMI.2018.2870646).
  - Nguồn cho H = K R K⁻¹: Hartley & Zisserman 2004 (DOI 10.1017/CBO9780511811685), §8.4.2 và §13.4; đối chiếu bản in trước khi trích nguyên văn.
  - Chưa thấy nguồn bình duyệt nào nói "không cần cơ cấu quay cho vật gần phẳng" → trình bày như lập luận thiết kế của nhóm, kèm "to our knowledge".
- Threats: ảnh bán tổng hợp thường "dễ" hơn ảnh thật (HPatches, CVPR 2017) và nội suy hai lần → cặp đặt lại thật của E2 là bằng chứng bắt buộc; không cắt E2 dưới mức tối thiểu; ghi rõ kernel nội suy.

## 15. Sửa đổi 16/12, lần 2 (sau tag `cita-protocol-v2.1`, trước mọi dữ liệu E1/E3)

> - §15 thay cho mọi chỗ mâu thuẫn trong §0–§14 và tài liệu đi kèm.
> - PLAN_v2.1 + §15 = giao thức v2.2. Tag `cita-protocol-v2.2` đặt trên commit chứa mục này, **trước khi chụp E3 val và E1**. Tag `cita-protocol-v2.1` giữ nguyên.
> - Không đổi giờ rig, không đổi code chụp, không đổi E0.

### 15.1 Bỏ M3 khỏi thiết kế thí nghiệm
- Lý do:
  - Trọng số 10⁴:1 do nhóm tự đặt trong báo cáo PBL5, không đo, không có nguồn. Thắng một trọng số tự chọn không chứng minh được gì.
  - Code ở tag `cita-baseline` thực tế dùng σ 0,5 / 1,5 px (tỉ lệ trọng số 9:1), không phải 10⁴:1 (ghi chú trong `pbl_legacy.yaml`). "Trọng số PBL" vì vậy không xác định rõ.
- Thay đổi:
  - E1 không chạy, không báo M3. T2: M1, M2, M4, M4-T; M2-full và M5 chỉ mô tả như §14.2.
  - **H1a (mới):** M4 có trung vị `e_t_first` nhỏ hơn M1 (chỉ Diamond). Ủng hộ khi p_Holm < 0,05 **và** giảm ≥ 20% [MT]; bác bỏ nếu không đạt một trong hai. H1b, H1c giữ nguyên.
  - **Họ Holm chính (3 so sánh):** M4−M1 (H1a); M4-T−M4 trên vị trí chỉ tịnh tiến (H1b); M4−M2 (H1c).
  - Baseline nội bộ cho pose = M1 (§2 Q5, §7.2). Phát hiện thay đổi vẫn là P0.
  - §6.3: bỏ hàng "M4 ≈ M3"; hàng "H1a đúng" đọc là "gộp Diamond + ORB với trọng số ước lượng từ dữ liệu (VCE) tốt hơn chỉ Diamond".
  - E2 phân tích phụ: M1, M2, M4 (bỏ M3). Danh sách tối thiểu §8: E1 gồm M1, M2, M4, M4-T.
- Trong bài: VCE là cách đặt trọng số từ dữ liệu thay cho chọn tay. **Không** khẳng định VCE tốt hơn một trọng số chọn tay nào, vì không còn phép so sánh đó.
- Code giữ nguyên, không xóa: `M3.yaml` (M4 kế thừa bằng `extends: M3`) và method `"M3"` trong solver (khung bài toán lai Diamond + ORB; `e0_noise.py` dùng nó để chạy VCE). "M3" trong code = khung bài toán lai, không phải nhánh so sánh.

### 15.2 G2O và bộ giải SciPy (đối chiếu PBL5 và Hung 2025)
- PBL5: "tối ưu đồ thị lai" bằng g2o = 1 đỉnh pose (SE3); mọi điểm 3D cố định (4 góc Diamond, điểm ORB tam giác hóa từ stereo); cạnh = sai số chiếu lại có ma trận thông tin; Huber δ = 2 px cho ORB; Levenberg–Marquardt. Đây là bình phương tối thiểu phi tuyến bền vững trên 6 tham số pose (pose-only), không phải bundle adjustment.
- Hung 2025: EPnP rồi tinh chỉnh bằng g2o, tối thiểu sai số chiếu lại; giữ pose khi > 5 inlier (R1 §2.3).
  - Theo phiếu R1 (nhóm cần đối chiếu PDF): bài không nêu loại cạnh, kernel, trọng số, số vòng lặp của bước g2o → độ trung thành của M2 nằm ở hàm mục tiêu và các tham số bài có nêu (848×480, ORB + QuadTree, ratio 0,6, stereo 10 cm, EPnP, > 5 inlier), không ở tên thư viện.
  - Bài **không** so số của nhóm với số Hung công bố (khác camera, GT, vật thể); số của Hung chỉ vào T1, ghi "số do tác giả công bố". Phép so sánh là M2 với M4, M4-T trên cùng ảnh, cùng GT, cùng bộ giải.
- Code CITA: cùng hàm mục tiêu (cùng trọng số, cùng Huber trên phần dư 2D đã chuẩn hóa, điểm 3D cố định), giải bằng SciPy `least_squares` (`pose.backend: python` trong M1–M5). Backend g2o vẫn còn trong code (`backend: g2o|auto`, `native/pose_solver_cpp`); `test_backend_parity.py` so hai backend (< 0,1 mm, < 0,01°, dữ liệu tổng hợp) nhưng bị bỏ qua khi môi trường chạy test không nạp được module native.
- Lý do dùng SciPy cho **mọi** nhánh:
  - profile M1–M5 chọn `backend: python` có chủ đích (`M3.yaml`: "scipy is the reference backend for experiments"); trong repo, module C++ có g2o được build trong Docker image của server (`server/Dockerfile`), còn công cụ CITA (replay, eval, pytest) chạy bằng Python ngoài Docker;
  - cờ `backend` đổi cả bộ trích ORB (QuadTree C++ thay cho OpenCV) lẫn bộ giải → trộn backend giữa các nhánh làm các nhánh khác nhau cả về đặc trưng;
  - theo code bản 14/12: M2 (chỉ ORB) và M5 (gộp khung) chỉ có đường giải Python; đường g2o chỉ nối với bài toán lai Diamond + ORB một khung; M4-T (prior hướng + χ²) không có trong module g2o;
  - mọi phương pháp dùng cùng bộ trích đặc trưng và cùng bộ giải → khác biệt giữa các nhánh đến từ phương pháp, không từ thư viện.
- Kiểm chứng: P build được g2o; nạp module (API 2) vào môi trường chạy test, chạy `test_backend_parity.py` (chênh < 0,1 mm, < 0,01°); ghi kết quả vào CHANGELOG và R1 §2.7. Không đạt → dừng trước khi đánh giá E1, tìm nguyên nhân, ghi CHANGELOG; không âm thầm đổi bộ giải.
- Trong bài: mô tả phương pháp là tinh chỉnh pose-only, tối thiểu sai số chiếu lại có trọng số, Huber; phần cài đặt ghi SciPy `least_squares`, vì đó là bộ giải sinh ra số liệu. M2 ghi "our reimplementation; SciPy thay g2o, cùng hàm mục tiêu". Không viết "dùng g2o" cho kết quả CITA.

### 15.3 Gá camera và độ cao
- Camera bắt cố định vào xe trượt **trước E0** và giữ nguyên tới hết E2: không tháo, không kê thêm, không xoay.
  - Lý do: `gt_odometry.yaml` (hướng trục X, Z trong hệ camera; dùng cho GT-A ở E1 và bộ điều khiển K7a ở E2), σ_R (độ lắc E0.6, cho M4-T) và noise model đều đo ở E0 trên đúng khối camera–slider này, rồi khóa trong `cita-params-v2.1`.
  - Đánh dấu ốc và chân gá bằng bút sơn, chụp ảnh, ghi chiều cao tâm ống kính so với mặt bàn vào nhật ký rig (để phát hiện nếu bị va).
  - Nếu buộc phải gá lại: dừng; chụp lại E0.6 + E0.5 (thêm E0.3 nếu khoảng cách đổi); fit lại `gt_odometry.yaml`; ghi CHANGELOG; phiên trước và sau lần gá lại không dùng chung tham số E0.
- Độ cao so với mặt bàn **không** phải biến số của phân tích. Giữ giống nhau ở mọi thí nghiệm: khoảng cách camera–tranh ~65 cm (`--distance-cm 65`, LensPosition 1,5), nhìn thẳng; tranh, Diamond, bảng GT nằm trọn khung hình ở mọi vị trí lưới. Muốn đưa tranh vào giữa khung hình thì chỉnh giá tranh, không chỉnh camera.
- Trong một phiên (golden → mọi khung; E3: S0 → S2 của một bản in): không đổi gì ngoài lệnh slider.
- E2: nhấc và đặt lại rig trên **cùng mặt bàn**, không kê đế; mặt bàn giữ độ cao, pitch, roll (§1.4).

---

## 17. Giao thức v2.3 (chốt 23/12/2026, sau E0, trước mọi ảnh E3)

> - §17 thay cho mọi chỗ mâu thuẫn trong §0–§15 và trong bản kế hoạch 17/12 (§16, nằm ngoài repo).
> - PLAN_v2.1 + §17 = giao thức v2.3. Tag đề xuất `cita-protocol-v2.3` đặt trên commit cuối của nhánh trước khi chụp test (gồm cả E2 mini); **P tự tạo**. Các tag cũ giữ nguyên.
> - Bổ sung cùng ngày 23/12: đích nộp và lịch (§17.8), thứ tự chụp test (§17.4), E2 mini (§17.10).
> - Lúc chốt mục này chưa có ảnh E3 val hay test nào. Số E0 dưới đây là chẩn đoán, không phải kết quả của bài.

### 17.1 Phạm vi
- **Đích nộp: ICCITX.0, hạn 15/1/2027.** Thay hội thảo và hạn nộp ghi ở §0, §8. Mẫu bài, số trang, quy định về AI của ICCITX.0: chưa kiểm.
- Lõi: **E3** (chịu lệch và phát hiện thay đổi). E1 nhỏ, tùy chọn, chỉ làm khi E3 xong.
- **E2 mini** (§17.10): thăm dò, chỉ mô tả, không kiểm định.
- Bỏ: E2 đầy đủ (H4), H1b, H1c, H2a, TOST, τ*_t làm kết luận, quay bán tổng hợp. Code cũ giữ nguyên, không gọi.
- Không làm: Docker/g2o, VCE mới, M4-T, cải tiến M2, học sâu, giao diện gán nhãn.

### 17.2 Lý do đổi (E0 chụp 18/12, `reports/E0_20261218/`)
- P2 cũ không căn được phần lớn khung E0 (36 khung thử: 5 đạt): tranh chụp tối, tương phản thấp, điểm đặc trưng dồn vào tấm mốc.
- PN hội tụ sai ở X = −40 mm (2 khung) mà vẫn báo thành công; khung hỏng của cả hai pipeline vẫn bị đem so ảnh.
- Bàn trượt xoay camera quanh trục quang khoảng 0,6° khi đi −40 → +40 mm.
- Trong ảnh thử trên bản bóng (P201, L1), điểm P2 tăng mạnh ở +10 mm. Mới có một bản, một mức dịch.

### 17.3 Căn ảnh và định nghĩa "căn hỏng" (P2 và PN dùng chung một luật)
- P2: SIFT trên ảnh cắt theo ROI tranh (ảnh hiện tại: ROI nở 8% bề ngang ảnh) + mask + CLAHE. CLAHE chỉ để tìm đặc trưng; ECC và so ảnh dùng ảnh gốc.
- P2 hỏng khi: < 15 cặp điểm trong ROI, RANSAC không ra H, < 15 inlier, hoặc H vô lý. ECC không hội tụ mà RANSAC đạt: **không** hỏng, dùng H của RANSAC.
- PN hỏng khi: ECC không hội tụ, ρ < 0,5, hoặc H vô lý.
- "H vô lý" khi có một trong các điều sau:
  - H không hữu hạn, lật hình, hoặc tứ giác ROI không lồi;
  - diện tích tứ giác / diện tích ROI ngoài 0,8–1,25;
  - có góc ROI dời quá 8% bề ngang ảnh.
- P0: rơi về `resize_fallback` = căn hỏng. Code P0 không sửa.
- Khung hỏng: không so ảnh, không vùng, `image_score` = null; đếm vào `failure_rate`; loại khỏi AUC, FAR, trung vị; hư hại trong khung đó tính là bỏ sót.
- Mọi bản ghi log có `registration_version = "v2.3"` và tham số đã dùng.

### 17.4 Bản in và lưới chụp
- **Val:** P000, P201 (chỉ S0); P021, P022 (S0, S1). S0: X = −2, 0, 2, 5, 10, 20 (5 khung) và Z = 5, 10, 20 (3 khung). S1: như lưới test.
- **Test:** 5 cặp mờ:bóng, chụp đúng thứ tự: P101:P102, P103:P104, P011:P111, P013:P113, P012:P112 (P111–P113 = bản bóng in thêm). S0 và S1: X = 0, 2, 5, 10, 20 và Z = 5, 10, 20, 3 khung mỗi vị trí.
- P012:P112 để cuối vì E2 mini (§17.10) dùng hai bản này. E2 mini chỉ bắt đầu khi cả 5 cặp đã xong S0 và S1, nên mọi cặp chụp với rig không xê dịch.
- Thiếu giờ thì dừng sau một cặp trọn vẹn. **Số cặp chốt trước khi xem bất kỳ kết quả test nào**, ghi CHANGELOG.
- Bản in, rig, đèn không xê dịch từ S0 tới S1 của một bản. Golden = khung golden đầu của S0, dùng cho cả S1.
- Đèn L1 cho mọi bản.
- Không dùng bản test để chỉnh tham số.

### 17.5 Phơi sáng
- Thử 20, 40, 60, 80, 100 ms, gain 1, trên P201 và P022, tại X = 0 và 20.
- % cháy = % điểm trong ROI có ít nhất một kênh ≥ 250.
- Chọn mức sáng nhất mà **mọi** ảnh cháy < 0,5%; dùng **một** mức đó cho mọi bản mờ, bóng, val, test.
- `ExposureTime` thực đo ở ảnh đầu phải khớp mức yêu cầu (sai ≤ 1%).

### 17.6 Ngưỡng
- P2 và PN: chọn riêng, cùng quy tắc (FAR mục tiêu 5%), trên S0 của 4 bản val tại X = −2, 0, 2 mm: 4 bản × 3 vị trí × 5 khung = **60 cặp, 12 vị trí**.
- Các khung cùng vị trí **không độc lập**: 60 cặp không phải 60 quan sát độc lập; FAR trên val chỉ dùng để chọn ngưỡng, không báo như kết quả.
- Loại cặp căn hỏng trước khi chọn ngưỡng; còn < 20 cặp thì cảnh báo.
- P0: ngưỡng Otsu gốc.
- Khóa ngưỡng trước khi chạy test.

### 17.7 Giả thuyết và chỉ số
- **Đơn vị độc lập = bản in** (H2b: cặp tranh). Khung cùng vị trí gộp trước (trung vị của `image_score`).
- **H2b:** trên S0, độ dốc của `image_score` (P2) theo mm dời thanh trượt; bản bóng dốc hơn bản mờ cùng tranh.
  - Chỉ số chính: trục **X**. Z báo riêng, phụ. PN báo phụ.
  - Kiểm định hoán vị đổi dấu chính xác, một phía, trên các cặp tranh; in kèm p nhỏ nhất đạt được (5 cặp: 1/32; 4 cặp: 1/16; 3 cặp: 1/8).
  - Dưới 5 cặp: chỉ mô tả.
- **H3 (chính): P2 so với PN**, cùng cách chọn ngưỡng trên val. Mỗi bản in: tỉ lệ căn hỏng, báo giả S0, recall và F1 vùng ở S1; đếm số bản P2 tốt hơn. Không tính p.
  - Báo giả tính hai cách: (i) bỏ khung hỏng; (ii) khung hỏng = báo giả. Hai cách cho kết luận khác nhau thì báo cả hai.
- **P0:** mốc tham khảo, chỉ mô tả. Chỉ đếm vùng có tâm trong ROI tranh. Không so `image_score` của P0 với P2/PN (khác định nghĩa).

### 17.8 Cổng và lịch
| Cổng | Khi nào | Đạt | Trượt |
|---|---|---|---|
| **G1** | **tối 26/12**, trên S0 của 4 bản val, L1 | P2 căn được ≥ 95% khung trên **từng** bản; báo kèm PN và P0 | Do P2: dùng PN làm chính, chỉ giữ H2b. Do ảnh: chỉnh sáng, chụp lại sáng 27/12, bỏ hẳn E1 |
| **Khóa dữ liệu** | **31/12** | Ảnh val, test và E2 mini (nếu làm) đã chép về và kiểm hash; số cặp đã ghi CHANGELOG. Nhãn test làm sau mốc này | Dùng số cặp trọn vẹn đã có; sau mốc này không chụp thêm, không chụp lại |
| **G2** | **tối 4/1/2027** | Đủ đường cong cho mọi bản test, có bảng P0/PN/P2 | Không nộp bài thiếu dữ liệu; P chọn hội thảo khác |
| **Nộp** | **15/1/2027** | Bài nộp ICCITX.0 | – |

### 17.9 Giới hạn phải ghi trong bài
- Xoay quanh trục quang khoảng 0,6° trên hành trình 80 mm là có thật (E0): điều kiện là "dịch bằng thanh trượt", không phải "chỉ tịnh tiến". Homography bù được phần xoay này.
- Trục hoành là mm lệnh, trừ khi có hệ số đo bằng thước kẹp (`configs/rig/slider_scale_caliper.yaml`). Hệ số này: **chưa đo**.
- Một kiểu đèn, một khoảng cách, một rig, một người tạo hư hại; hư hại nhân tạo.
- Ngưỡng của luật căn hỏng được kiểm trên ảnh P000 và P201 của E0; hai bản này cũng thuộc val, không thuộc test.

### 17.10 E2 mini: đặt lại rig bằng tay (thăm dò, không kiểm định)
- **Thứ tự:** P012 (S0, S1) → P112 (S0, S1) → kiểm S1 của cả hai trên laptop → E2 mini trên P112 (chưa tháo từ S1) → gắn lại P012, chụp **golden mới** tại vạch → E2 mini trên P012.
- **Hai bản đo hai thứ khác nhau** (cả hai bản in đều đã có hư hại của S1):

  | Bản | Golden | GT | Báo |
  |---|---|---|---|
  | P112 (bóng) | khung golden đầu của S0 | hộp hư hại của S1 | căn hỏng, báo giả, recall |
  | P012 (mờ) | golden mới, chụp trên bản đã hư hại, trước lần nhấc rig đầu tiên | rỗng (không có gì thay đổi) | căn hỏng, báo giả |
- **Thao tác:** 10 lần mỗi bản: nhấc hẳn rig ra, đặt lại bằng tay theo vạch, slider ở vạch; chụp 3 khung bằng lệnh `manual`. Tổng 2 × 10 × 3 = 60 khung.
- Phơi sáng, ngưỡng, luật căn hỏng: như E3, không chọn lại. ROI của P012 vẽ lại trên golden mới.
- Đặt theo vạch như bình thường, không nhìn ảnh để chỉnh. Giữ cả 10 lần, kể cả lần căn hỏng; chỉ loại khi hỏng kỹ thuật (camera lỗi, bản in hoặc tấm mốc bị xê dịch), ghi `excluded.json` kèm lý do.
- **Báo cho từng bản in × pipeline (P2, PN; P0 để tham khảo):**
  - tỉ lệ căn hỏng;
  - báo giả = khung có ít nhất một vùng nằm ngoài mọi hộp hư hại (bỏ khung hỏng, và tính khung hỏng là báo giả); với P012, mọi vùng đều là báo giả;
  - recall (khung hỏng = bỏ sót), chỉ P112;
  - độ lệch của từng lần đặt theo bảng GT: trung vị, nhỏ nhất, lớn nhất.
- **Độ lệch theo bảng GT có thể sai tới khoảng 3 mm**; mọi bảng, hình có số này phải ghi kèm. Căn cứ E0 (bảng so với chuyển động toàn ảnh): lệch ≤ 2,6 mm khi |X| ≤ 20 mm; 4,0 mm ở −40 mm; 7,6 mm ở +100 mm.
- 3 khung của một lần đặt không độc lập; 10 lần đặt của một bản dùng chung một bản in, một người đặt. Hai bản in: **chỉ mô tả**, không p-value, không so mờ với bóng như một kiểm định.
- Không dùng pose, không dùng golden stereo, không dùng công cụ của E2 cũ.
- E2 mini không vào H2b, H3 và không gộp với bộ cặp test của E3.
