# PLAN v2 – Kế hoạch research paper CITA 2027 (phần pose + phát hiện thay đổi tới đầu vào AI)

> Phiên bản 2.0-draft (14/12/2026), viết theo `AGENT_PROMPT_CITA2027_research_plan_v2.md`. Thay thế kế hoạch v1.0 (18/11) ở mọi điểm mâu thuẫn.
> Nguồn: `research/R0`–`R3`, mô hình `research/sim/fisher_pose.py`. Tự phản biện: `research/R4_self_review.md` (đã xử lý trong bản này, xem §11).
> **Quy ước số liệu:** [GĐ] = giả định/ước tính; [MT] = mục tiêu hoặc tiêu chí định trước; [MH] = dự đoán của mô hình Fisher (không phải kết quả). Không có con số nào trong file này là kết quả thực nghiệm.
> **Chỉ gạch đầu dòng.** Không có đoạn văn để dán vào paper (CITA xếp văn bản LLM vào đạo văn).
> **Phần AI** (YOLO, dữ liệu huấn luyện, phân lớp) thuộc thành viên AI; ở đây chỉ có giao diện bàn giao và chỗ trống.

---

## 0. Tóm tắt một trang

- **Vấn đề:** chụp lại một bức tranh từ cùng điểm nhìn bằng rig rẻ, sau khi mang máy đi và đặt lại bằng tay, sao cho phát hiện thay đổi không báo động giả.
- **Ý chính:** đặt rig trên mặt phẳng chỉ còn 3 bậc tự do tự do (dịch X, dịch Z, xoay yaw). Quay quanh tâm chiếu được homography bù **đúng cho mọi cảnh**; dịch chuyển thì không (thị sai, phản xạ gương). Vậy dịch thì dùng slider, quay thì dùng phần mềm (D2).
- **Ba câu hỏi:** RQ1 pose chính xác tới đâu (Hung vs các biến thể kết hợp marker, VCE, khóa hướng); RQ2 phát hiện thay đổi chịu được bao nhiêu lệch, **tách tịnh tiến/quay, theo bề mặt**; RQ3 rig 2 trục + hướng dẫn có đưa lần đặt lại vào trong ngưỡng chịu lệch không.
- **Thí nghiệm:** E0 (đặc trưng hệ thống, 1 ngày), E1 (so sánh pose offline, lõi RQ1), E3 (đường chịu lệch, lõi RQ2), E2 (đặt lại thiết bị, nhỏ, RQ3), ES (tổng hợp, GT tuyệt đối). Không dùng benchmark công khai (R3 §1).
- **Thay đổi quan trọng so với đặc tả gốc (có lý do ở §3):**
  1. GT hai tầng: **GT-A = số bước slider** (cho vị trí chỉ tịnh tiến) + **GT-B = bảng ChArUco** (cho mọi vị trí). Mô hình [MH] cho thấy bảng ChArUco (kể cả A4 7×10) không đủ phân giải để chấm M4-T.
  2. Lệch "chỉ quay" trong E3 **không** tạo bằng xoay giá tranh (xoay giá tranh vừa quay vừa dịch camera ~11 mm/độ so với tranh, và đổi hướng đèn). Dùng **trục xoay đặt dưới tâm chiếu của camera** + ảnh bán tổng hợp H = K R K⁻¹ để kiểm chéo.
  3. M4-T có **kiểm định χ²** tự bỏ khóa khi giả định "hướng cố định" bị vi phạm.
  4. E2 dùng thiết kế **tuần tự ghép cặp** (a → b → c trên cùng một lần đặt), rẻ hơn và mạnh hơn ba nhánh độc lập.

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
- **H2b (tịnh tiến):** số vùng dương tính giả/ảnh và FAR_out tăng (recall giảm) theo độ lớn tịnh tiến; độ dốc của bề mặt **bóng (đèn xiên)** lớn hơn bề mặt **mờ phẳng** [MT: CI 95% của hiệu độ dốc không chứa 0]. Bề mặt có khung và gồ: thăm dò, cùng hướng dự đoán.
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
- **C2 – Đánh giá có GT độc lập các phương pháp pose trên Pi**: baseline Hung cài lại (M2), PBL (M3), VCE (M4), khóa hướng có kiểm định (M4-T), gộp khung (M5); thời gian chạy trên Pi 4. Bằng chứng: E1, ES, K8.
- **C3 – Phát hiện thay đổi có ý thức mặt phẳng tới đầu vào AI**, kèm **đường chịu lệch tách tịnh tiến/quay theo bề mặt** và chỉ số chất lượng đầu vào AI (recall vùng ứng viên). Bằng chứng: E3, ES.
- **C4 – Bộ dữ liệu công khai**: ảnh 4K, pose GT (bảng + số bước slider), nhãn thay đổi, nhật ký hư hại, code tái lập. Bằng chứng: E1–E3 + quy trình đóng băng (§7.4).

### 1.8 Bảng khác biệt với bài gốc
- Xem `research/R1_original_paper.md` §3 (11 hàng: mục tiêu, hiện vật, phần cứng, bậc tự do, khởi tạo, ước lượng, căn chỉnh, GT, chỉ số, thống kê, ứng dụng). Trong paper: một bảng (T1) gộp với các hệ liên quan, ghi "số do tác giả công bố".

### 1.9 Phạm vi và giới hạn (đưa vào Limitations)
- Tranh in trên formex, không phải tranh thật; hư hại tạo thủ công.
- Một rig, một phòng, một camera; hai điều kiện sáng (L0 khuếch tán, L1 có đèn xiên).
- Không điều khiển Y và roll; giả định mặt đỡ phẳng và cùng mặt đỡ giữa các lần đặt. Đây là **yêu cầu vận hành** (kệ/bàn cố định có vạch hoặc chốt định vị), không phải tính chất của mọi bảo tàng (R4-B1).
- Giả định marker (Diamond) và bảng GT gắn cố định với tranh; nếu marker bị dời giữa hai lần đến bảo tàng, M1/M3/M4/M5 mất hệ tọa độ (M2 thì không) → nêu rõ. Bảo tàng có thể không cho dán marker cạnh tranh → phương án: marker trên khung/tường hoặc đế tháo lắp có chốt; M2 là phương án không marker (R4-B6).
- Khoảng cách làm việc ~65 cm; không xét tranh lớn hơn trường nhìn.
- Bán tổng hợp quay (K R K⁻¹) không mô phỏng vignetting cố định theo cảm biến → kiểm chéo bằng quay vật lý.

---

## 2. Quyết định cho các câu hỏi mở (§3 đặc tả)

| # | Câu hỏi | Quyết định | Lý do / nguồn |
|---|---|---|---|
| Q1 | GT lấy từ đâu | **Hai tầng + tổng hợp**: GT-A số bước slider (vít me, 800 bước/mm) với hướng trục hiệu chuẩn trên **dữ liệu E0** (không dùng dữ liệu E1); GT-B bảng ChArUco đồng phẳng, trung bình 3 khung; GT-C dữ liệu tổng hợp (ES). Khuyến nghị in **bảng A4 7×10 ô 25 mm** thay cho 5×7/30 mm (đổi bằng profile, không cần code) | [MH] GT-B tương đối (3 khung): 5×7 ≈ 0,5 mm; A4 7×10 ≈ 0,25 mm; đủ cho M1–M5 (~0,6–8 mm) nhưng **không** đủ cho M4-T (~0,1 mm) → M4-T chấm bằng GT-A trên vị trí chỉ tịnh tiến. Tiêu chí "GT nhỏ hơn sai số phương pháp ≥ 3 lần" kiểm cho từng phương pháp (§7.1) |
| Q2 | Benchmark công khai | **Không dùng** (không bộ nào đạt phù hợp ≥ 2 + giấy phép + ≤ 1 ngày). Bộ dữ liệu của nhóm là benchmark chính; ES là kiểm chéo. Tùy chọn sau đóng băng: tập con phẳng của CYWS như kiểm tra phụ | R3 §1 |
| Q3 | M4-T cứng hay mềm | **Mặc định mềm** (prior hướng σ_R = max(độ lắc đo ở E0.6, 0,005°)) + **kiểm định χ²** bỏ khóa khi vi phạm. Cứng chỉ là ablation. Quy tắc: nếu 650 mm × p95(độ lắc) < ⅓ σ_C của M4 (E0.3) thì báo thêm bản cứng như cận dưới | Nhóm bài "known vertical direction" (Kukelova 2010, Sweeney 2015) giảm bậc tự do khi biết một phần hướng; gDLS* (CVPR 2020) đưa prior hướng thành số hạng có trọng số. [MH] lệch ≈ 11 mm/độ sai hướng |
| Q4 | Có giữ căn chỉnh vật lý không | **Giữ E2 quy mô nhỏ**, thiết kế tuần tự ghép cặp: 2 tranh × 12 lần đặt; mỗi lần đo (a) → (b) → (c) | Cần cho RQ3 và C1. Tuần tự: mỗi lần đặt cho cả 3 nhánh, so sánh ghép cặp, ~2–3 giờ rig [GĐ] |
| Q5 | Baseline | Pose: **M2** (Hung, cài lại, 848×480 + full-res) = ngoài; **M3** (PBL) = nội bộ; M1 = đối chứng marker. Phát hiện thay đổi: **PN** (Nishidate, cài lại) = ngoài; **P0** (PBL) = nội bộ; P1 = ablation. Không cài thêm baseline khác (CYWS là học sâu cấp vật thể, ngoài phạm vi) | R1, R2 chủ đề 8, R3 §1.b |
| Q6 | RQ đủ hẹp cho 15 ngày | Có, nếu: E1/E3 phân tích offline; quay "chỉ quay" chủ yếu bán tổng hợp + 2 mức vật lý; E2 tuần tự; ES dùng lại `synth.py` | Lịch §8; danh sách cắt giảm |

---

## 3. Những chỗ kế hoạch này sửa đặc tả mặc định (để người dùng duyệt)

1. **GT-A bắt buộc** (thêm mục code K13). Lý do: [MH] M4-T tốt hơn khả năng phân giải của bảng; không có GT-A thì H1b không kiểm được.
2. **E3 "chỉ quay" không dùng xoay giá tranh** (đặc tả §6.2 E3). Thay bằng:
   - đồ gá xoay đế rig quanh một chốt đặt **thẳng dưới tâm chiếu** camera ở vị trí home (đinh vít + thước góc in, chi phí ~0); GT-B đo góc thật và phần dịch dư;
   - bán tổng hợp: chiếu lại ảnh thật bằng H = K R K⁻¹ (khử méo → warp → tạo lại méo), mỗi lần chụp lệch 0 cho thêm 4 mức quay không tốn giờ rig (thêm mục code K14).
   - Xoay giá tranh **vẫn dùng ở E1** để có vị trí có quay (kiểm M4-T khi giả định bị vi phạm) — ghi đúng bản chất: quay + dịch.
3. **E2 tuần tự** thay ba nhánh độc lập. Nếu người dùng muốn giữ ba nhánh độc lập: 2 tranh × 10 lần × 3 nhánh, xáo theo khối, ~2× giờ rig.
4. **E1 tăng số phiên lên 8** (4 tranh × 2 phiên) vì bootstrap theo cụm cần ≥ 5 cụm (REPORT_AGENT: cảnh báo khi < 5 phiên).
5. **E0.8 mới (nên có):** kiểm độ cứng khối camera–slider sau khi vận chuyển (hướng trục X trong hệ camera trước/sau, đo bằng `e0_stereo_check`).
6. **Chọn ngưỡng cho từng pipeline trên val với cùng mục tiêu FAR 5%** để so P0/P2/PN công bằng; P0 thêm hàng "ngưỡng gốc Otsu".

---

## 4. Thực nghiệm (đặc tả §6.2)

Quy ước chung:
- Mọi lệnh chạy theo `RUNBOOK_v2` (Đợt 8). Mọi log `cita.trial.v1`; mọi phiên có `manifest.json` + sha256.
- Khoảng cách làm việc 65 cm; LensPosition 1,5; AE/AWB tắt; AWB đo một lần mỗi đèn (`awb`).
- Đèn: **L0** = đèn phòng khuếch tán; **L1** = L0 + một đèn bàn chiếu xiên ~45°, vị trí đèn đánh dấu trên bàn, **không di chuyển** trong suốt E2/E3.
- Vai trò: **P** = người dùng (pose + phát hiện thay đổi, phân tích), **R** = vận hành rig, **D** = in ấn/hư hại/nhãn, **A** = thành viên AI, **W** = biên tập bài, **GV** = thầy cô.

### E0 – Đặc trưng hệ thống (~1 ngày rig; 15–16/12)

| Mã | Mục đích | Cách làm | Kết quả | Thời gian [GĐ] | Ai |
|---|---|---|---|---|---|
| E0.1 | Calibration | Giữ `camera_params_lens_1.5.yaml` (RMS 0,713 px). Kiểm fingerprint trong mọi manifest | Ghi RMS, độ phân giải | 10 phút | P |
| **E0.7** | **Bằng chứng D1** (làm **trước** khi khóa servo, trên code v1.2) | `repeat --axis pan --levels 2,5 --reps 20 --both-sides`; tương tự `tilt`; `burst --n 60 --interval-s 30` khi giữ PWM (trôi ~30 phút) | Độ lặp lại (σ), trễ (rơ), trôi theo thời gian; so với ngưỡng quay cần | ~1 giờ | R, P |
| (khóa) | Khóa pan-tilt cơ khí ở vị trí ngắm thẳng; ngắt nguồn servo | Keo/ốc + băng dính; chụp ảnh trạng thái | Ghi vào nhật ký rig | 20 phút | R |
| E0.4 | Slider: độ lặp lại, rơ, thời gian chờ hết rung; **xác nhận trục Z là chiều sâu** | `settle --axis x/z`, `repeat --axis x/z --levels 10,40 --both-sides` | t_s, σ lặp lại, rơ (µm); dấu trục; ghi FRAMES_AND_UNITS | ~1,5 giờ | R |
| E0.6 | **Độ lắc xe trượt** (quyết định M4-T) | `grid --x -40..40 bước 10 --z 0 --frames 5`, rồi `--x 0 --z -20..20 bước 10`; `e0_repeat --mode response` → rx, ry, rz theo vị trí | Độ dốc °/mm, p95 của độ lớn góc dọc hành trình; quy tắc Q3 | ~40 phút | R, P |
| E0.5 | Chất lượng GT | (i) `burst --n 60` ở golden → jitter tĩnh GT-B; (ii) **so GT-B với GT-A** trên lưới E0.6 → tỉ lệ thang, phần dư RMS; (iii) hiệu chuẩn hướng trục X/Z cho GT-A (bình phương tối thiểu, **dữ liệu E0, không phải E1**) | σ_GT-B (mm, °) cho 1 và 3 khung; σ_GT-A; bảng "sàn GT" | dùng chung dữ liệu E0.6 + 15 phút | P |
| E0.2–E0.3 | Nhiễu và σ bằng VCE trên tranh hiệu chuẩn **P000** | `grid --x -20,0,20 --z -10,0,10 --frames 3 --with-stereo` (không còn pan) | `noise_model.yaml` (σ_d, σ_o, độ dư) | ~30 phút + chạy offline | R, P |
| E0.3b | Chọn nguồn golden | `e0_stereo_check` trên phiên E0.3 | Quy tắc có sẵn; ghi CHANGELOG **trước** eval E1 | offline | P |
| E0.8 (nên có) | Độ cứng khối camera–slider sau vận chuyển | Cặp stereo trước và sau khi nhấc rig, mang đi ~50 m, đặt lại; so `angle_to_camera_x` | Thay đổi hướng trục X trong hệ camera (°); nếu > 0,2° [MT] thì phải hiệu chuẩn lại J mỗi chuyến | 20 phút | R |

- Tiêu chí E0: tất cả số liệu trên có trong `results/E0/*.json` và CHANGELOG **trước** tag `cita-protocol-v2`.
- Rủi ro: servo không khóa chắc → E0.8 phát hiện; trục Z không phải chiều sâu → sửa lưới E1 và ghi Limitations.

### E1 – So sánh thuật toán ước lượng vị trí (offline; lõi RQ1; 17/12)

- **Mục đích:** H1a, H1b, H1c.
- **Thiết lập:** 4 tranh mờ in trên formex (kết cấu cao / vừa / thấp / nhiều mảng phẳng), **không** dùng P000. Mỗi tranh **2 phiên** độc lập (khác thời điểm, golden + stereo riêng) → 8 phiên.
  - Lưới chỉ tịnh tiến: X ∈ {−40, −20, −10, −5, 0, 5, 10, 20, 40} mm × Z ∈ {−20, −10, 0, 10, 20} mm = 45 vị trí/phiên, 3 khung/vị trí, thứ tự xáo theo seed.
  - Vị trí có quay (1 phiên/tranh): xoay giá tranh tay ±1°, ±3° (4 vị trí), **ghi rõ là quay + dịch tương đối**; GT-B.
  - Ánh sáng: L0 cho cả 8 phiên. L1 tùy chọn (danh sách cắt giảm).
- **Biến độc lập:** phương pháp; loại vị trí (tịnh tiến/có quay); tranh. **Biến phụ thuộc:** `e_t_first` (mm, chính), `e_R` (°), thất bại, rơi về Diamond, độ phủ 2σ, thời gian.
- **Nhánh:** M1; M2 (848×480), M2-full; M3; M4; **M4-T (mềm, có χ²)**; M5; M5-T nếu kịp. Ablation: M4-T cứng; nguồn golden (3 nguồn); Huber tắt; M4-jitter.
- **GT:** GT-A cho vị trí chỉ tịnh tiến (chính cho H1b; phụ cho H1a); GT-B cho mọi vị trí (chính cho H1a, H1c); báo cả hai, kèm "sàn GT" từ E0.5.
- **Cỡ mẫu và lý do:** ~8 × 45 = 360 đơn vị tịnh tiến + 16 đơn vị có quay. Bootstrap theo cụm cần ≥ 5 phiên → 8 phiên. Với so sánh ghép cặp Wilcoxon, n hiệu dụng giảm do tương quan trong phiên nhưng vẫn dư cho hiệu ứng ≥ 20% [GĐ].
- **Thứ tự:** lưới xáo theo seed; thứ tự tranh xáo; 2 phiên của cùng tranh cách nhau ≥ 2 giờ hoặc khác ngày.
- **Chỉ số:** trung vị, p95, RMSE, CI 95% bootstrap cụm; thiên lệch theo trục; tỉ lệ thất bại; tỉ lệ khóa bị bác (M4-T); độ phủ 2σ (a priori/a posteriori); thời gian trên máy phân tích và trên Pi 4 (K8).
- **Thống kê:** đơn vị = vị trí; Friedman trên mọi phương pháp (đơn vị chung); Wilcoxon ghép cặp cho **họ so sánh định trước**, Holm trong họ:
  - họ chính: M4−M3, M4−M1 (H1a); M4-T−M4 trên đơn vị tịnh tiến (H1b); M4−M2 (H1c);
  - họ phụ (báo riêng, Holm riêng): M5−M4, M4−M4-jitter, M2-full−M2, M4-T cứng−mềm, Huber tắt.
- **Tiêu chí:** như H1a–H1c (§1.5). Thêm: M4-T trên vị trí có quay phải bị kiểm định χ² bác ≥ 80% [MT]; nếu không, M4-T không an toàn để triển khai → nói rõ.
- **Dữ liệu ghi:** phiên `cita.session.v1` + manifest + sha256; log replay/eval; `eval_units.csv`.
- **Thời gian rig [GĐ]:** ~20 phút/phiên → ~3 giờ + 30 phút vị trí có quay.
- **Ai:** R chụp; P replay/eval.
- **Rủi ro:** độ lắc lớn làm M4-T kém → báo trung thực (§9); bảng bị lóa → che sáng; ít đặc trưng trên tranh kết cấu thấp → đó là kết quả.

### E3 – Phát hiện thay đổi tới đầu vào AI (RQ2; lõi thứ hai; 17–18/12)

- **Mục đích:** H2a, H2b, H3; ước lượng ngưỡng chịu lệch τ*_t theo bề mặt (đầu vào cho RQ3).
- **Bản in và bề mặt** (10 bản, tách val/test theo bản in; sửa sau R4-C2):

| Bề mặt | Cách làm (rẻ) | val | test | Vai trò |
|---|---|---|---|---|
| matte (mờ phẳng) | in giấy mờ, dán phẳng formex | 1 | **2** | chính |
| glossy (bóng) | in giấy ảnh bóng hoặc cán màng bóng | 1 | **2** | chính |
| relief (gồ nhẹ) | vò giấy rồi dán phẳng, hoặc quét gel medium trong suốt 1–3 mm | 1 | 1 | thăm dò (suy luận có điều kiện theo bản in) |
| framed (có khung) | bản mờ đặt trong khung ảnh sâu ~20 mm, **không kính** | 1 | 1 | thăm dò |

- **Đèn:** L1 cho toàn bộ E3 (cần đèn xiên để bề mặt bóng thể hiện). L0 tùy chọn cho matte + glossy ở lệch 0, 10 mm.
- **Giai đoạn hư hại:** S0 (nguyên), S1, S2 (cộng dồn); S3 nếu kịp. Mỗi giai đoạn thêm 2–4 hư hại, ít nhất 1 cái < 5 mm; **nhật ký**: loại, vị trí (mm, so với góc tranh), kích thước (mm), ảnh cận cảnh, người tạo, giờ.
- **Loại cặp ảnh** (golden = S0 lệch 0; current = giai đoạn Sk ở lệch d):

| `offset_type` | Mức | Tạo bằng | Ghi chú |
|---|---|---|---|
| none | 0, lặp 3 lần | slider về home | Đo FAR nền và độ lặp lại |
| translation | X: 2, 5, 10, 20 mm; Z: 5, 10, 20 mm | slider (GT-A) | Tự động |
| rotation (vật lý) | 1°, 4° (test); 0 (val) | xoay đế quanh chốt dưới tâm chiếu; GT-B đo góc và dịch dư | Thủ công |
| rotation_synth | 0,5°, 1°, 2°, 4° (yaw và pitch) | K R K⁻¹ trên mọi ảnh lệch 0 | Không tốn giờ rig (K14); ghi rõ "bán tổng hợp" |
| replacement | theo E2 | đặt lại tay (E2) | Lấy từ E2 |

- **Cỡ mẫu [GĐ]** (sửa sau R4-C2):
  - test, mỗi bản: S0 chụp **2 lượt** (lệch 0 ×3, 7 mức tịnh tiến, 2 mức quay vật lý) = 24 lần; S1, S2 mỗi giai đoạn 1 lượt = 12 lần → 48 lần chụp/bản; 6 bản → ~290 lần chụp;
  - bán tổng hợp: mỗi lần chụp lệch 0 × 8 mức quay → ~6 bản × 3 giai đoạn × 3–6 × 8 ≈ 600 cặp (không tốn giờ rig);
  - val, mỗi bản: S0 + S1 × (lệch 0 ×3 + tịnh tiến 2, 5, 10 mm) = 12 lần; 4 bản → 48 lần. Cặp không đổi ở val: 4 × 6 + bán tổng hợp ≤ 1° → ≥ 24 cặp, đủ yêu cầu ≥ 20 của `calibrate_thresholds` (vẫn tương quan theo bản in → ghi cảnh báo).
- **GT thay đổi:** hộp trong hệ ảnh golden; mỗi hư hại vẽ **một lần** trên ảnh đã căn của giai đoạn nó xuất hiện, rồi dùng cho mọi cặp (hộp cố định trong hệ golden). **Hai người gán độc lập toàn bộ** (số hư hại nhỏ, ~70 [GĐ]) → độ đồng thuận (IoU trung bình của hộp khớp, F1 giữa hai người). Kích thước mm lấy từ nhật ký.
- **Pipeline:** P0 (PBL; ngưỡng Otsu gốc + bản ngưỡng chọn trên val); P1; **P2**; **PN** (Nishidate cài lại: Lab + CLAHE, ECC homography khởi tạo đơn vị, ngưỡng trên |ΔL|, ghi "our reimplementation" và các giả định); PN+ (ECC khởi tạo từ SIFT-RANSAC; mở rộng của nhóm, ablation); biến thể căn ảnh ORB/AKAZE nếu rẻ (K10). P3/P3v/P4 thuộc phần AI.
- **Ngưỡng:** mỗi pipeline một ngưỡng, chọn **chỉ trên val** với FAR mục tiêu 5% trên cặp không đổi lệch ≤ 2 mm; khóa bằng tag `cita-thresholds-v2`; chạy test **một lần**.
- **Chỉ số (phần không phân lớp):**
  - **chỉ số chính của đường chịu lệch** (sửa sau R4-C2): **FAR_out** = tỉ lệ ảnh có ≥ 1 vùng ứng viên nằm ngoài mọi hộp GT, tính trên **mọi** cặp S0–S2 (nhiều mẫu hơn hẳn chỉ dùng cặp không đổi), và **số vùng dương tính giả/ảnh**;
  - FAR trên cặp không đổi (CI Wilson) – phụ; AUC mức ảnh; TPR ở FPR 5%; P/R/F1 mức vùng (IoU ≥ 0,25 hoặc tâm trong hộp);
  - recall theo cỡ (< 5 / 5–15 / > 15 mm); thời gian chạy (máy phân tích, Pi 4);
  - **đầu vào AI:** recall vùng ứng viên (tỉ lệ hư hại thật có ≥ 1 vùng ứng viên phủ) và số ứng viên/ảnh.
- **Đường chịu lệch:** cho từng (bề mặt × loại lệch): FAR_out, số vùng dương tính giả/ảnh, recall vùng ứng viên, `image_score` (trung vị + CI) theo độ lớn đo được. **Ngưỡng chịu lệch** τ*_t(bề mặt) = độ dịch lớn nhất mà FAR_out ≤ FAR_out,0 + 5 điểm % **và** recall ứng viên ≥ recall_0 − 5 điểm % (nội suy log tuyến tính giữa các mức đo; CI bằng bootstrap phân tầng: bản in → cặp) [MT]. Phân tích độ nhạy (phụ lục): biên 2 và 10 điểm %.
- **Thống kê:**
  - H2a: kiểm định tương đương (TOST, biên 5 điểm %) cho FAR_out và recall ứng viên ở mỗi mức quay so với lệch 0, theo bề mặt; dữ liệu bán tổng hợp là chính, quay vật lý 1°/4° là kiểm chéo (phải nằm trong CI của bán tổng hợp).
  - H2b: độ dốc của số vùng dương tính giả/ảnh (và `image_score`) theo log(1 + d), so glossy với matte (2 bản mỗi loại; bootstrap phân tầng bản in → cặp); framed và relief so với matte là thăm dò (1 bản, suy luận có điều kiện theo bản in, ghi rõ).
  - H3: Cochran Q cho FAR (cặp không đổi) và FAR_out (mọi cặp) của P0, P2, PN trên cùng cặp, rồi McNemar ghép cặp có Holm; AUC so bằng bootstrap ghép cặp.
- **Tiêu chí:** như H2a, H2b, H3.
- **Dữ liệu ghi:** `pairs.json` (`cita.pairs.v2`: `offset_type`, `offset_t_mm`, `offset_R_deg`, `gt_source`, `surface`, `stage`, `lighting`, `print_id`), GT `cita.change_gt.v1`, nhật ký hư hại, `AIInputPackage` từng cặp.
- **Thời gian rig [GĐ]:** test ~45–50 phút/bản × 6 + val ~25 phút/bản × 4 ≈ 6,5 giờ (gồm tạo hư hại). Nếu trễ: cắt relief rồi framed (§8).
- **Ai:** D tạo hư hại + nhật ký + nhãn (2 người gán); R chụp; P replay/eval; A nhận `AIInputPackage`.
- **Rủi ro:** độ dốc của glossy phụ thuộc vị trí đèn → cố định và chụp ảnh vị trí đèn; hư hại nhỏ khó gán → dùng nhật ký mm.

### E2 – Đặt lại thiết bị (RQ3; quy mô nhỏ; 19/12)

- **Mục đích:** H4; số liệu cho C1.
- **Thiết lập:** rig đặt trên mặt bàn có vạch (2 góc chữ L dán băng dính) cho đế. 2 tranh **bóng** dưới L1: (i) một bản không đổi (đo FAR), (ii) một trong hai bản glossy test của E3 ở giai đoạn cuối (đo recall), golden của bản (ii) là golden S0 của E3.
- **Quy trình mỗi lần thử (tuần tự ghép cặp):**
  1. nhấc rig khỏi vạch, đặt sang chỗ khác theo danh sách lệch ngẫu nhiên có seed (dịch 5–30 cm, xoay 5–20°) [GĐ];
  2. **(a)** người đặt lại theo vạch → chụp 3 khung → đo lệch bằng GT-B;
  3. **(b)** chạy `guide_placement` trên ảnh vừa chụp → người chỉnh đế theo hướng dẫn (≤ 3 vòng) → chụp → đo;
  4. **(c)** bộ điều khiển 2 trục sửa X/Z bằng slider (K7a; Jacobian K7b nếu có) → chụp 3 khung → đo;
  5. lưu cặp ảnh (golden, ảnh cuối mỗi bước) cho E3 (`offset_type: replacement`).
- **Cỡ mẫu:** 2 tranh × 12 lần = 24 lần đặt (mỗi lần cho cả a, b, c). Lý do: kiểm định dấu chính xác ghép cặp với 24 cặp đủ phát hiện chênh tỉ lệ đạt ngưỡng 30% → 90% [GĐ].
- **Thứ tự:** danh sách lệch ban đầu xáo theo seed; 2 người đặt luân phiên (ghi ai đặt).
- **Chỉ số:** lệch tịnh tiến (mm, theo X/Y/Z) và quay (°, yaw/pitch/roll) còn lại sau a, b, c; số vòng hướng dẫn, số lệnh slider, thời gian; **tỉ lệ nằm trong τ*_t** (từ E3); FAR/recall của cặp ảnh sau mỗi bước.
- **Thống kê:** kiểm định dấu chính xác (McNemar) cho tỉ lệ trong ngưỡng (a vs c, b vs c), Wilcoxon ghép cặp cho lệch còn lại; Holm trong họ.
- **Tiêu chí:** H4. Thêm: Y và roll còn lại được báo, không tính vào thành công.
- **Thời gian rig [GĐ]:** ~6 phút/lần → ~2,5 giờ.
- **Ai:** R + một người đặt; P chạy công cụ.
- **Rủi ro:** người đặt quá giỏi (a đã trong ngưỡng) → kết quả là "slider không cần cho mức lệch này" → nói đúng như vậy; slider hết hành trình → ghi `out_of_range`, đó là lý do có (b).

### ES – Benchmark tổng hợp có GT tuyệt đối (offline; 18–20/12, chạy song song)

- **Mục đích:** kiểm chéo E1/E3 khi GT không có sai số; tách từng yếu tố.
- **Pose:** quét σ điểm, số điểm ORB, **sai hướng δθ ∈ {0; 0,02; 0,05; 0,1; 0,2}°** → đường e_t của M4 và M4-T theo δθ; điểm cắt kiểm quy tắc Q3.
- **Thay đổi:** mở rộng `synth.py` (K9): bản đồ độ cao (gồ), khung nổi, vệt phản xạ Phong theo hướng nhìn; lệch tịnh tiến/quay; hư hại kích thước biết trước → đường chịu lệch tổng hợp phải cùng xu hướng với E3.
- **Báo cáo:** kết quả phụ (một hình nhỏ hoặc một dòng bảng), ghi rõ "synthetic".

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
| Nội tại | GT có sai số | Hai tầng GT; báo "sàn GT" từ E0.5 cạnh mọi bảng; phương pháp có sai số < 3 × sàn GT-B thì chấm bằng GT-A; ES với GT tuyệt đối |
| Nội tại | Tranh/bảng trôi giữa các lần chụp | Bảng và Diamond dán cùng tấm formex với tranh; chụp lệch 0 lặp lại đầu và cuối phiên; cặp lệch 0 cho biết trôi |
| Nội tại | Ánh sáng đổi trong phiên dài | AE/AWB tắt, AWB đo một lần; đèn cố định; phiên ngắn (≤ 1 giờ); cặp lệch 0 cuối phiên |
| Nội tại | Rò rỉ tham số | Chọn σ, nguồn golden, chế độ M4-T trên E0; ngưỡng trên val; tag trước khi đánh giá (§7.3) |
| Nội tại | Hướng trục slider cho GT-A ước lượng trên chính E1 | Hiệu chuẩn trên dữ liệu E0, đóng băng trước E1 |
| Cấu trúc | Bản in khác tranh thật (lớp sơn, vecni, khung kính) | Bốn bề mặt có chủ đích; Limitations |
| Cấu trúc | Hư hại thủ công | Nhật ký mm; nhiều cỡ; hai người gán |
| Cấu trúc | Quay bán tổng hợp không có vignetting cố định | Kiểm chéo bằng quay vật lý 1° và 4° |
| Ngoại tại | Một rig, một phòng, một khoảng cách | Nêu rõ; dữ liệu công bố để người khác thử |
| Thống kê | Cỡ mẫu nhỏ, đơn vị tương quan | Đơn vị = vị trí; bootstrap theo cụm (phiên, bản in); ≥ 5 cụm |
| Thống kê | Nhiều phép so sánh | Họ so sánh định trước + Holm; họ phụ tách riêng |
| Thống kê | Chọn kết quả đẹp | Báo mọi nhánh, mọi phiên (kể cả `excluded` có lý do) |

---

## 6. Trình bày kết quả

### 6.1 Bảng và hình dự kiến (đặc tả §6.4; tối đa ~5 + 5)

| Mã | Nội dung | Nguồn số liệu |
|---|---|---|
| F1 | Rig + nguyên tắc D2 (3 bậc tự do của đế; dịch → slider, quay → homography) + pipeline tới AI | Vẽ tay (không dùng hình bài gốc) |
| F2 | E1: phân bố `e_t_first` theo phương pháp (hộp hoặc CDF), đánh dấu sàn GT | `eval_pose` → `make_figures` (K4) |
| F3 | **Đường chịu lệch**: FAR và recall ứng viên theo tịnh tiến và theo quay, từng bề mặt | `eval_change` → `make_figures` |
| F4 | E2: lệch còn lại sau a/b/c (tịnh tiến vs quay), vùng ngưỡng τ* | `eval_replacement` → `make_figures` |
| F5 | Ví dụ định tính (vệt phản xạ dịch theo tịnh tiến; crop đầu vào AI) + chỗ cho hình của phần AI | ảnh từ phiên đã đóng băng |
| T1 | So với hệ liên quan (Hung, ACR, Nishidate, nhóm) – "số do tác giả công bố" | R1, R2 |
| T2 | E1: e_t, e_R, thất bại, rơi về Diamond, độ phủ 2σ, thời gian Pi; dòng sàn GT | `make_tables` E1 |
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
| 6 Experiments | 4,0 | 6.1 setup, GT, giao thức; 6.2 E1; 6.3 E3; 6.4 E2; 6.5 ES (ngắn); (6.6 AI – thành viên AI) | P (+A) |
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
| χ² không bác khóa khi xoay giá tranh | M4-T không an toàn để triển khai; chỉ dùng trong phiên không đặt lại |
| H1c đúng (M4 < M2) | Mốc tỉ lệ từ marker + trọng số đúng giúp so với pipeline không marker; ghi M2 là bản cài lại |
| M2 ≈ M4 | Tranh nhiều kết cấu thì không cần marker cho pose; marker vẫn cho hệ world cố định |
| H2a đúng | Quay ≤ 4° được phần mềm bù; không cần trục quay cơ khí |
| H2a sai trên vật lý nhưng đúng bán tổng hợp | Phần khác là vignetting/cơ khí xoay không quanh tâm chiếu; nêu giới hạn và đo phần dịch dư |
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
- **GT-A (số bước slider):** c_gt = x_cmd · a_x + z_cmd · a_z (+ hằng số), a_x, a_z ước lượng bằng bình phương tối thiểu từ GT-B trên **phiên E0.6** (không dùng E1), đóng băng trong `configs/gt_odometry.yaml`. Độ bất định: sai số bước vít me + sai số hướng; báo từ phần dư E0.5.
- **GT-B (bảng ChArUco):** bảng cùng mặt phẳng tranh, dán chắc; `board_mask` loại vùng bảng khỏi đặc trưng của mọi phương pháp. Trung bình 3 khung. Độ bất định từ E0.5 (jitter tĩnh, tỉ lệ thang GT-B/GT-A, phần dư).
- **GT-C:** dữ liệu tổng hợp (ES), không sai số.
- **Quy tắc dùng GT [MT]:** mỗi phương pháp, nếu trung vị e_t (GT-B) < 3 × sàn GT-B thì so sánh liên quan dùng GT-A (chỉ vị trí tịnh tiến) và ghi chú dưới bảng.
- **GT thay đổi:** hộp trong hệ ảnh golden; hai người gán độc lập toàn bộ; báo IoU trung bình và F1 giữa hai người; kích thước mm từ nhật ký. Nhãn mâu thuẫn được hòa giải bởi người thứ ba, có ghi.

### 7.2 Đối chứng và so sánh
- Mọi bảng: ≥ 1 baseline ngoài (M2 cho pose, PN cho thay đổi), 1 baseline nội bộ (M3, P0), phương pháp đề xuất.
- Cùng dữ liệu, cùng tham số đã khóa; ghi rõ bản cài lại và điểm khác với bài gốc.

### 7.3 Tránh rò rỉ và chọn tham số thiên vị
- σ (VCE), nguồn golden, chế độ M4-T, σ_R: chọn trên **E0** (P000 + lưới E0.6), ghi CHANGELOG, tag `cita-protocol-v2` **trước** khi chụp E1/E2/E3.
- Ngưỡng P0/P2/PN: chỉ trên **val**; tag `cita-thresholds-v2` trước khi chạy test; test chạy **một lần**.
- Định nghĩa τ*, FAR_out, biên tương đương (5 điểm %), SESOI (20%, 30%), họ so sánh: ghi trong `cita-protocol-v2`, **trước** khi có dữ liệu (R4-C1).
- Gói `AIInputPackage` của test bàn giao cho thành viên AI sau khi mô hình AI đóng băng (R4-C8).
- Tranh E0 (P000) không xuất hiện ở E1; bản in val không ở test; bản in E1 không ở E3.

### 7.4 Quy trình ghi và đóng băng (đưa vào `FREEZE_PROTOCOL.md`, Đợt 8)
1. **Khóa giao thức:** commit profile/config, `gt_odometry.yaml`, `noise_model.yaml`, danh sách mức lệch, seed, họ so sánh → tag `cita-protocol-v2`.
2. **Thu dữ liệu:** mỗi phiên `manifest.json` (sha256 từng ảnh, `servo_enabled: false`, đèn, người chụp, ghi chú); nhật ký phiên giấy + ảnh chụp bàn; không xóa phiên lỗi, đánh dấu `excluded` + lý do.
3. **Đóng băng dữ liệu:** `DATA_MANIFEST.json` (sha256 của mọi manifest) do `freeze_data.py` (K11) sinh; sao lưu ≥ 2 nơi (ổ nhóm + ổ ngoài); tag `cita-data-v1` (chỉ manifest, không ảnh).
4. **Chạy đánh giá:** một lệnh cho mỗi thí nghiệm (RUNBOOK); log mang commit, profile_hash, seed.
5. **Đóng băng kết quả:** `results/` + `RESULTS_MANIFEST.json` (`freeze_results.py`); bảng/hình sinh bằng `make_tables`/`make_figures`, không nhập số tay; tag `cita-results-v1`.
6. **Sau đóng băng:** mọi sửa → `cita-results-v1.N` + lý do trong `CHANGELOG_CITA.md`.

---

## 8. Lịch, phân công, cắt giảm (đặc tả §6.6)

| Ngày | Việc | Ai | Mốc |
|---|---|---|---|
| 14/12 (CN) | Kế hoạch + code plan gửi duyệt | agent | — |
| 15/12 | **Duyệt**; in bản in/bảng (A4 7×10), dán formex; **E0.7 (servo) rồi khóa servo**; E0.1, E0.4, E0.6, E0.5; **thử đèn 15 phút** (bản bóng, lệch 0 và 10 mm, xem bản đồ SSIM) để chốt vị trí đèn L1; P đọc toàn văn Nishidate; agent bắt đầu v1.3 (K1, K15, K3, K13 trước) | P, R, D, agent | E0 cơ khí xong |
| 16/12 | E0.2–E0.3 (P000), E0.3b, E0.8; dry-run v1.3; hoàn tất v1.3 (K2, K5, K4, K11, K6, K7a); tag `cita-exp-v1.3`; **tag `cita-protocol-v2`** | P, R, agent | v1.3 + protocol |
| 17/12 | E1 (8 phiên + vị trí có quay); E3 val (4 bản); bắt đầu tạo hư hại S1 test | R, D | E1 chụp xong |
| 18/12 | E3 test (6 bản × S0–S2, lệch tịnh tiến + quay vật lý); nhãn hai người song song | R, D | E3 chụp xong |
| 19/12 | E2 (24 lần đặt); chụp bù; **`cita-data-v1`** | R, P | dữ liệu đóng băng |
| 20/12 | Replay/eval E1, ES; chọn ngưỡng val → `cita-thresholds-v2` → test E3 một lần; eval E2 | P | — |
| 21/12 | `make_tables`/`make_figures`; **`cita-results-v1`**; bàn giao số cho W, A | P | kết quả đóng băng |
| 21–23/12 | Bản nháp đầy đủ (nhóm tự viết) | W, P, A | nháp 23/12 |
| 24–28/12 | GV góp ý; sửa; kiểm trùng lặp (< 15%); kiểm LNCS ≤ 12 trang; bản ẩn danh nếu cần | cả nhóm, GV | — |
| 29/12 | Nộp EasyChair | W | nộp |

**Danh sách cắt giảm (cắt trước → sau):** EB; L1 ở E1; M5-T; K10 (ORB/AKAZE); S3; bề mặt relief; ES phần thay đổi (giữ ES pose); K7b (Jacobian 2 trục, giữ K7a); E0.8; PN+; nhánh (b) của E2 (giữ a và c); bề mặt framed.

**Danh sách tối thiểu không được cắt:** E0.4, E0.5, E0.6, E0.7; E1 với M1, M2, M3, M4, M4-T trên ≥ 5 phiên, có GT-A và GT-B; E3 với matte + glossy, lệch tịnh tiến (≥ 4 mức) + quay (bán tổng hợp + ≥ 1 mức vật lý), P0/P2/PN, val/test tách; E2 với nhánh a và c (≥ 16 lần đặt); quy trình đóng băng.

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
- [x] `CODE_PLAN_v1.3.md` có giờ và ưu tiên. [ ] Người dùng duyệt.
- [ ] Nghiệm thu §8.2–8.3; tag `cita-exp-v1.3` (sau duyệt).
- [ ] `RUNBOOK_v2`, `FREEZE_PROTOCOL` (Đợt 8, sau duyệt).

**Tuân thủ**
- [x] Không có văn xuôi để dán vào paper; không số liệu/trích dẫn bịa (số đều gắn nhãn).
- [x] Không đụng `.env*`, `ai_module/**`, `client/**`.

---

## 11. Thay đổi sau tự phản biện (Đợt 6)
- Xem `research/R4_self_review.md` (23 điểm, 3 reviewer). Các sửa đã đưa vào bản này:
  - R4-C2 (Nặng): E3 dùng FAR_out và số vùng dương tính giả/ảnh trên mọi cặp; matte và glossy có 2 bản test; S0 chụp 2 lượt; bootstrap phân tầng.
  - R4-A2 (Nặng): quay vật lý bằng chốt dưới tâm chiếu là phép kiểm hợp lệ cho bán tổng hợp.
  - R4-A1, R4-C1: định vị lại đóng góp vào H2b/τ*; khóa định nghĩa trước + phân tích độ nhạy biên.
  - R4-B1, R4-B6: yêu cầu vận hành (mặt đỡ cố định) và giới hạn về marker trong bảo tàng.
  - R4-B5: BOM có giá thật trong T4.
  - R4-C8: thời điểm bàn giao gói test cho thành viên AI.
  - Từ trước: GT-A bắt buộc cho H1b; 8 phiên E1; kiểm định χ² cho M4-T; ngưỡng theo cùng FAR mục tiêu cho mọi pipeline; E2 tuần tự; hai người gán toàn bộ nhãn; thử đèn 15 phút trước khi chốt L1.
