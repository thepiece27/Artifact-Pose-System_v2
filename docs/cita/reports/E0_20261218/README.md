# Báo cáo E0: đặc trưng hệ thống (dữ liệu chụp 18/12/2026, phân tích 22/12/2026)

> **Trạng thái: chẩn đoán.** Đây không phải kết quả chính thức và không phải tham số đã duyệt.
> - Không dùng các số này làm kết quả trong paper.
> - Không chép `data/gt_odometry_from_board.yaml` vào `server/configs/rig/`.
> - Chưa có gì được sửa trong code, cấu hình hay giao thức.
> - Hình trong `figures/` không có trong git; `run_all.py` (§8) tạo lại được từ ảnh E0.
> - **Bổ sung 23/12:** P2 hỏng trên bản mờ vì tương phản thấp (trong tranh chỉ có 64–66 điểm SIFT), không phải vì trần số đặc trưng. PN báo hội tụ nhưng sai hẳn ở 2 khung X = −40 mm. Xem CHANGELOG_CITA, mục v2.3.

Quy ước: "lệnh" = vị trí lệnh cho slider; "bảng" = GT-B (tấm mốc ChArUco); "toàn ảnh" = phép kiểm riêng của báo cáo này (§3.0). Tên trong cột "Nguồn" là tệp trong `data/`.

## 1. Tóm tắt

**Chưa nên chụp E1 và E3 test với cấu hình hiện tại.** Có bốn vấn đề chặn (§4):

1. Golden stereo không dựng được, nên công cụ chính thức không chạy được M1, M2, M2-full và không tạo được mô hình nhiễu.
2. GT-B sai có hệ thống 1–4 mm khi xe trượt lệch 20–40 mm theo X (so với toàn ảnh), dù nhiễu tĩnh chỉ khoảng 0,3–0,45 mm.
3. P2 chỉ đăng ký được 4/36 ảnh bản mờ dưới đèn L0.
4. Xe trượt xoay camera khoảng 0,6° quanh trục quang khi đi từ −40 tới +40 mm, nên một lần dịch không phải "chỉ tịnh tiến".

| Mục | Đánh giá | Số chính | Nguồn |
|---|---|---|---|
| E0.1 kiểm hiệu chuẩn | Đạt ngưỡng ≤ 1 px, nhưng phiên này chỉ có 1 vị trí (kế hoạch: 3) | rms bảng: trung vị 0,31, lớn nhất 0,35 px; trên lưới E0.3 và E0.6 lớn nhất 0,46 px | `03_session_summary.txt` |
| E0.2–E0.3 mô hình nhiễu | **Không đạt** | chưa có `noise_model.yaml`; cả 3 nguồn golden đều lỗi | `tool_noise_*.txt` |
| E0.3b chọn nguồn golden | **Không đạt** | RANSAC không tìm được hướng chung | `tool_stereo_check.txt` |
| E0.4 chờ hết rung | Tạm dùng được 2 s | sau 2 s, ảnh trên lưới còn dịch ≤ 0,18 px | `06_motion_after_settle.txt` |
| E0.4 độ lặp lại | Chưa kết luận được | độ lệch chuẩn khoảng 0,3 mm, ngang nhiễu của GT-B | `repeat_x.json`, `repeat_z.json` |
| E0.5 nhiễu GT-B | Đạt mức dự kiến | 0,448 mm (1 khung); 0,330 mm (trung bình 3 khung; PLAN §2 Q1 dự kiến ≈ 0,5) | `04_board_noise_and_slider.txt` |
| E0.5 GT-B so với GT-A | **Không đạt** | thang X khớp trên bảng 1,104; toàn ảnh 1,012 | `gt_odometry_from_board.yaml`, `05_whole_field_motion.txt` |
| E0.6 độ lắc xe trượt | **Lớn** | góc quanh trục quang +0,247° tại −40 mm, −0,348° tại +40 mm | `05_whole_field_motion.txt` |
| Thử đèn L1, bản bóng | Đăng ký được; vệt bóng tạo khác biệt giả rất mạnh | điểm P2 0,098 tại 0 mm, 0,669 tại +10 mm | `10_change_maps_glossy_L1.txt` |

## 2. Dữ liệu

- Tất cả chụp ngày 18/12/2026, `tool_version` `31fc3e3`. Phơi sáng thực 19,98 ms, gain 1,1228 (đọc từ `manifest.json`).
- Mã kiểm ảnh: 313 dòng trong `E0_1712.sha256`, không tệp nào sai (`sha256_check.txt`). Ảnh nằm ở `server/data/sessions/`, không có trong git.

| Phiên | Số khung | Nội dung |
|---|---|---|
| `E0.1/E01_P000` | 5 | vị trí gốc |
| `E0.3/E03_P000` | 31 | lưới 3 × 3, 3 khung mỗi vị trí; 3 golden; 1 ảnh stereo +100 mm |
| `E0.4/E04_rep_x`, `E04_rep_z` | 21 + 21 | lặp lại, dịch 20 mm, 10 lần mỗi phía |
| `E0.4/E04_settle_x`, `E04_settle_z` | 31 + 31 | thời gian hết rung |
| `E0.5/E05_burst` | 60 | đứng yên, 104 s |
| `E0.6/E06_X`, `E06_Z` | 48 + 28 | X −40…+40, Z −20…+20, bước 10 mm, 5 khung mỗi vị trí |
| `E0.L1/E0L1_P201_r2` | 5 | bản bóng P201, đèn L1 |

- Đã loại: `E0.L1/E0L1_P201` (màu đèn cũ, không chờ hết rung, ảnh +10 mm nhòe, rms bảng 1,15 px; lý do ghi trong `excluded.json`).
- Phiên kiểm tra không dùng: `CHK_P000_L0_20261217T105246` và `CHK_P000_L0_20261218T075129` (không thấy bảng).
- E0.4 chụp đúng RUNBOOK §2 (lặp lại ở 20 mm; hết rung 1 lần thử mỗi trục), nhưng RUNBOOK khác bảng E0 của PLAN §4 (10 và 40 mm).

## 3. Kết quả

### 3.0 Phép kiểm "toàn ảnh"

- Dùng điểm SIFT trên tranh cùng góc của bảng và Diamond, khớp chuyển động 6 bậc tự do của camera so với golden theo homography của mặt phẳng (script 05).
- Điểm phủ rộng hơn bảng nhiều, nên tách góc quay khỏi tịnh tiến tốt hơn.
- **Không độc lập hoàn toàn:** chung hiệu chuẩn camera; mặt phẳng và thang đo lấy từ bảng ở khung golden. Đây là phép kiểm chéo, không phải ground truth.

### 3.1 E0.1: hiệu chuẩn và vật mốc

- Phần dư chiếu lại có hệ thống trên các góc bảng: trung bình 0,30, lớn nhất 0,57 px.
- Mặt bảng và mặt Diamond lệch nhau 1,33°; tâm Diamond cách mặt bảng 2,35 mm. Giả thiết "đồng phẳng" chỉ đúng tới mức này.
- Ảnh tối: mức xám trung bình khoảng 43/255 (L0) và 57/255 (L1).
- Nguồn: `03_session_summary.txt`.

### 3.2 E0.4: hết rung và lặp lại

| Trục | t_s (1 lần thử) | Độ lệch chuẩn (cx, cy, cz), mm | Chênh giữa hai phía, mm |
|---|---|---|---|
| X | 3,33 s | 0,29; 0,36; 0,16 | 0,23 |
| Z | 1,75 s | 0,34; 0,35; 0,22 | 0,36 |

- t_s của X là 3,33 s nhưng chỉ từ một lần thử, lấy mẫu cách nhau khoảng 1,74 s. Các ảnh lưới chụp sau 2 s chỉ còn dịch tối đa 0,18 px, nên chưa có bằng chứng là 2 s không đủ.
- Độ lặp lại đo được ngang nhiễu tĩnh của GT-B. Muốn biết độ lặp lại thật của slider phải dùng thước đo khác.
- Nguồn: `settle_*.json`, `repeat_*.json`, `06_motion_after_settle.txt`.

### 3.3 E0.5: nhiễu tĩnh (60 khung)

| | 1 khung, rms (mm) | Trung bình 3 khung, rms (mm) |
|---|---|---|
| Bảng (GT-B) | 0,448 | 0,330 |
| Diamond | 1,642 | 0,982 |

- Tịnh tiến và góc quay dính chặt nhau: tương quan của bảng là 0,997 (cx, ry) và −0,991 (cy, rx).
- Trung bình 10 khung đầu và 10 khung cuối của bảng chênh −0,54 mm (cx) và +0,35 mm (cy) trong 104 s.
- Nguồn: `04_board_noise_and_slider.txt`.

### 3.4 E0.6: thang đo và độ lắc

Dọc trục X (cột "0" là vị trí lưới tại lệnh 0, không phải khung golden):

| Lệnh X (mm) | −40 | −20 | 0 | +20 | +40 | +100 |
|---|---|---|---|---|---|---|
| Bảng, cx (mm) | −45,16 | −21,94 | 0,68 | 22,41 | 42,75 | 108,25 |
| Diamond, cx (mm) | −46,05 | −22,27 | −0,01 | 20,26 | 39,11 | 99,10 |
| Toàn ảnh, cx (mm) | −41,19 | −20,52 | −0,25 | 19,77 | 40,04 | 100,62 |
| Toàn ảnh, góc quanh trục quang (°) | 0,247 | 0,116 | −0,021 | −0,180 | −0,348 | −1,156 |

- **Thang đo khớp trên bảng (GT-A):** X 1,104 (KTC 95 % 1,068–1,133), Z 1,040 (1,025–1,062), góc X–Z 92,8°, phần dư 0,78 mm, 76 khung ở 16 vị trí, 2 khung ngoại lai. Toàn ảnh: X 1,012, Z 1,029.
- **Sai số của bảng là do lẫn quay với tịnh tiến.** Ở 24 vị trí, hiệu cx (bảng − toàn ảnh) gần như bằng 663 mm × hiệu góc `ry`: tương quan 1,000; rms hiệu giảm từ 2,35 xuống 0,22 mm khi trừ phần này. Ví dụ tại +100 mm: lệch 7,62 mm, trong đó góc sai 0,70° giải thích 8,13 mm.
- Vì sao góc `ry` của bảng sai theo vị trí thì **chưa xác định**. Khả năng: bảng không phẳng, méo ống kính còn sót, bảng nằm lệch về một phía ảnh.
- **Góc quanh trục quang là thật:** tại +100 mm, bảng cho −1,145°, Diamond −1,171°, toàn ảnh −1,156°.
- Nguồn: `positions.csv`, `13_position_table.txt`, `gt_odometry_from_board.yaml`, `05_whole_field_motion.txt`.

### 3.5 E0.3: golden và ước lượng vị trí

Khoảng cách từ vị trí đo tới lệnh trên lưới 3 × 3 (trung bình từng vị trí):

| | Trung vị (mm) | Lớn nhất (mm) |
|---|---|---|
| Bảng | 2,09 | 2,95 |
| Diamond | 2,64 | 3,49 |
| Toàn ảnh | 0,61 | 0,76 |

**Vì sao golden không dựng được:**

- Chỉ giữ được 262 điểm ORB ở golden; 24 cặp khớp, 10 cặp nằm trên tranh.
- Giả thiết R = I sai khoảng 1,2° ở +100 mm: sai số epipolar trung vị của các cặp đúng là 14,5 px (cổng 1,5 px). Với tư thế toàn ảnh, sai số còn 0,9 px, nhưng vẫn chỉ có 8 điểm hợp lệ (tối thiểu 10).
- Mô phỏng tăng sáng: số cặp khớp 24 → 122 (×2,9) → 173 (×5,8).

**Nếu chỉ tăng sáng thì sao** (mô phỏng ×2,9, 3 khung golden, script 14; tranh phẳng nên điểm golden phải nằm sát mặt Diamond):

| Nguồn golden | Số điểm | Độ cao trung vị so với mặt Diamond | M4 dùng ORB | M4 so với lệnh, trung vị (M1: 2,43 mm) |
|---|---|---|---|---|
| `diamond` | 44–72 | −3,3 đến −5,2 mm | 26/27 | 1,71 mm |
| `commanded` | 18–23 | +36,8 đến +39,0 mm | 1/27 | 2,45 mm |
| `commanded_epipolar` | 23–29 | +36,7 đến +38,8 mm | 1/27 | 2,54 mm |

- Đủ sáng thì cả ba nguồn đều "dựng được", nhưng hai nguồn giả thiết R = I đặt điểm lệch mặt tranh khoảng 37 mm. Công cụ không báo lỗi này.
- **Quy tắc E0.3b đã chốt sẽ chọn nguồn sai.** Quy tắc chuyển sang `commanded_epipolar` khi góc giữa hướng Diamond và hướng epipolar > 1°. Góc đo được là 1,97–2,33°, vì chính hướng epipolar sai do xe trượt xoay; đường cơ sở theo Diamond chỉ lệch tối đa 0,98 mm.
- Tăng sáng ×2,0 chưa đủ: M4 (nguồn `diamond`) chỉ dùng ORB ở 13/27 khung.
- Ảnh L0 còn dư sáng để tăng: giá trị kênh lớn nhất ở ảnh golden là 115/255.
- Nguồn: `07_stereo_golden_diagnosis.txt`, `08_orb_vs_light.txt`, `14_golden_sources_light_*.txt`, `tool_replay_pose.txt`; hình [`figures/orb_keypoints_L0.jpg`](figures/orb_keypoints_L0.jpg).

**Xem trước các phương pháp** (27 khung; chỉ để chẩn đoán: golden stereo dựng bằng tư thế toàn ảnh, không theo giao thức; ×2,9 là tăng sáng mô phỏng):

| Phương pháp | Ảnh thật: trung vị so với lệnh (mm) | Sáng ×2,9: trung vị so với lệnh (mm) | Sáng ×2,9: so với GT-B (mm) |
|---|---|---|---|
| M1 | 2,42 | 2,34 | 2,40 |
| M4 | 2,38 (rơi về Diamond 27/27) | 1,13 (dùng ORB 27/27) | 1,80 |
| M4-T | 1,34 (rơi về Diamond 27/27) | 0,86 (bỏ khóa hướng 9/27) | 1,40 |
| M2 848 | không dựng được golden | 23,02 (21/27 khung) | 21,78 |
| M2-full | không dựng được golden | 2,78 | 2,96 |

- Với ảnh thật, M4 thực chất là "chỉ Diamond". PLAN §16.6 yêu cầu báo P trước E1 trong trường hợp này. (PLAN §16 hiện chỉ có ở `NCKH/cita_docs_1712/`, chưa có trong repo.)
- GT-B lệch lệnh 1,78 mm (trung vị từng khung, theo hướng trục đã khớp), lớn hơn sai số của M4 và M4-T ở cột ×2,9. GT-B hiện không đủ để xếp hạng hai phương pháp này.
- Nguồn: `09_pose_methods_as_captured.txt`, `09_pose_methods_light_x2.9.txt`.

### 3.6 Phát hiện thay đổi khi cảnh không đổi

`image_score` càng cao thì càng dễ báo động giả. Mỗi ô chỉ là **một cặp ảnh**, và hai loại bản in chụp dưới hai đèn khác nhau.

| Lệnh X (mm) | P2, bóng L1 | PN, bóng L1 | P2, mờ L0 | PN, mờ L0 |
|---|---|---|---|---|
| golden thứ hai | 0,094 | 0,051 | 0,076 | 0,045 |
| 0 (quay về) | 0,098 | 0,053 | **0,365** (đăng ký hỏng) | 0,057 |
| +10 | **0,669** | 0,190 | 0,094 | 0,053 |
| +20 | — | — | **0,781** (đăng ký hỏng) | 0,076 |
| +40 | — | — | 0,112 | 0,058 |

- Bản bóng: vệt phản chiếu di chuyển theo camera nên căn ảnh đúng vẫn báo khác. Hình: [golden](figures/glossy_L1_golden.jpg), [bản đồ khác biệt tại 0 mm](figures/glossy_L1_diff_x0.jpg), [tại +10 mm](figures/glossy_L1_diff_x10.jpg).
- Bản mờ: khi P2 đăng ký được, điểm tăng ít (0,076 → 0,112 tại +40 mm).

Tỉ lệ P2 đăng ký được:

| Phiên | Đăng ký được | Số cặp khớp trong vùng tranh, trung vị (tối thiểu 15) |
|---|---|---|
| E0.6 X, mờ, L0 | 4/18 | 6 |
| E0.3, mờ, L0 | 0/18 | 5 |
| E0.6 X, sáng ×2,9 (mô phỏng) | 10/18 | 24 |
| P201_r2, bóng, L1 | 2/2 | 747 |

- PN hội tụ ở mọi khung đã thử, còn P2 thì không. Nếu giữ nguyên, H3 (P2 tốt hơn PN) có thể đảo chiều chỉ vì bước đăng ký.
- **Lỗi đăng ký không hiện ở `status`:** P2 ghi lỗi vào `registration.failure` và `alignment_quality = resize_fallback`, nhưng `status` vẫn là `ok` và `image_score` vẫn được tính trên ảnh chưa căn ([pipelines.py:221-225](../../../../server/app/modules/change_detection/pipelines.py#L221-L225), [registration.py:165-167](../../../../server/app/modules/change_detection/registration.py#L165-L167)).
- Nguồn: `10_change_maps_*.txt`, `11_p2_registration_failures.txt`.

### 3.7 Mô phỏng các kiểm định đã định trước

- **TOST cho FAR (H2a), 24 cặp:** khi FAR thật tăng thêm 5,7 điểm phần trăm, kiểm định vẫn kết luận "tương đương" ở 25 % số lần chạy. Với cỡ mẫu này, một kết luận "tương đương" là bằng chứng yếu.
- Ngược lại, khi FAR thật chỉ tăng 0,9 điểm, xác suất cả 8 phép thử FAR cùng đạt chỉ khoảng 0,20.
- **E2 (H4), n = 16:** lực kiểm định 0,94 / 0,87 / 0,54 khi tỉ lệ đạt của nhánh (a) là 0 / 0,3 / 0,5 và của nhánh (c) là 0,9. Kết quả 14/16 có khoảng Wilson 0,64–0,97.
- Nguồn: `12_planned_tests_simulation.txt`.

## 4. Vấn đề chặn và cách xử lý đề xuất

| # | Vấn đề | Ảnh hưởng | Đề xuất |
|---|---|---|---|
| 1 | Golden stereo không dựng được | E1 không chạy được; không có trọng số VCE cho M4 | Tăng phơi sáng L0 (khoảng ×3) **và** dùng nguồn `diamond`; sửa quy tắc E0.3b trước khi chụp. Không cần sửa code. M2 vẫn giả thiết R = I, nên chỉ vấn đề 4 mới cứu được M2 |
| 2 | GT-B sai 1–4 mm theo vị trí | Không xếp hạng được M4, M4-T; không dùng được để hiệu chuẩn thang GT-A | Đo hành trình slider bằng thước kẹp hoặc đồng hồ so để có thang độc lập; kiểm độ phẳng của bảng; cân nhắc GT toàn ảnh hoặc bảng rộng hơn |
| 3 | P2 không đăng ký được trên bản mờ L0 | FAR của P2 đo lỗi đăng ký, không đo khả năng chịu lệch | Tăng sáng; chỉ tìm SIFT trong vùng tranh; ghi trạng thái lỗi rõ ràng và quy định trước cách tính ảnh lỗi. Kiểm lại trên bản mờ dưới L1, vì E3 dùng L1 |
| 4 | Xe trượt xoay camera | "Chỉ tịnh tiến" (H2b, golden R = I) và khóa hướng M4-T không đúng | Chỉnh ray hoặc gá; nếu không được thì báo cáo góc đo được và gọi điều kiện này là "dịch bằng slider" |

### 4.1 Phần E0 cần chụp lại

| Phần | Chụp lại? | Lý do |
|---|---|---|
| E0.3 (golden, lưới, stereo) | **Có** | ảnh quá tối; là đầu vào của mô hình nhiễu |
| E0.5 (60 khung) | **Có** | `e0_noise` ghép với E0.3, nên hai phiên phải cùng phơi sáng |
| E0.6 (lưới X, Z) | Chỉ khi chỉnh ray, gá hoặc thay bảng | ảnh hiện có vẫn dùng được để đo độ lắc |
| E0.1 (5 khung) | Chỉ khi động vào camera, ray hoặc bảng | đã đạt ≤ 1 px |
| E0.4 hết rung | Chỉ khi chỉnh ray | sau 2 s ảnh dịch ≤ 0,18 px |
| E0.4 lặp lại | Không | GT-B không đủ mịn; chụp lại cũng không biết thêm |
| Thử đèn L1, bản bóng | Không, nếu đèn chưa bị dời | P2 đăng ký được 2/2 |

Phần chưa từng đo, nên thêm: hành trình X bằng thước kẹp hoặc đồng hồ so; một bản **mờ** dưới đèn L1 (0, +10, +20 mm) để biết P2 có cần sửa không.

## 5. Tín hiệu tích cực

Chỉ là dấu hiệu để giữ hướng nghiên cứu, chưa phải bằng chứng.

- **H1a (M4 tốt hơn M1):** khi đủ sáng (mô phỏng), sai số trung vị so với lệnh giảm từ 2,43 xuống 1,71 mm với nguồn golden `diamond` của công cụ chính thức, và từ 2,34 xuống 1,13 mm với golden dựng từ tư thế toàn ảnh.
- **H2b (bề mặt bóng nhạy với lệch hơn bề mặt mờ):** tại +10 mm, điểm P2 là 0,669 (bóng) so với 0,094 (mờ).

## 6. Giới hạn của báo cáo

- Một buổi chụp, một bản in hiệu chuẩn (P000) và một bản bóng (P201).
- Tăng sáng ×2,9 là biến đổi ảnh số. Nó khuếch đại cả nhiễu và không thay cho ảnh chụp sáng hơn.
- "So với lệnh" không phải sai số thật khi thang của slider chưa được đo độc lập.
- Phép "toàn ảnh" không độc lập hoàn toàn với bảng (§3.0).
- So sánh bóng và mờ bị lẫn với khác biệt đèn (L1 và L0) và khác tranh.
- Phép "toàn ảnh" dùng 2/5 khung mỗi vị trí ở E0.6 và 1/3 ở E0.3; script 11 dùng 2 lần lặp đầu mỗi vị trí. Các số còn lại dùng mọi khung.

## 7. Việc P cần quyết

1. Có dừng E1 và E3 test tới khi sửa xong bốn vấn đề ở §4 không. Đề nghị: **có**.
2. Cổng kiểm trước khi chụp lại [đề xuất, chưa duyệt]: golden dựng được ở mọi phiên; M4 dùng ORB ở ≥ 90 % khung; P2 đăng ký được ≥ 95 %, tính cả bản mờ dưới L1.
3. Đổi quy tắc E0.3b (đề nghị: dùng `diamond`, vì xe trượt có xoay), phơi sáng L0 và cách tính ảnh lỗi: ghi thành giao thức v2.3 **trước** khi có dữ liệu test.
4. Phạm vi nếu thiếu thời gian: giữ E3 (H2b, H3) và E1 (H1a).
5. Có đưa PLAN §16 và bản RUNBOOK mới từ `NCKH/cita_docs_1712/` vào repo không.

## 8. Chạy lại

```powershell
# từ gốc repo; cần server/data/sessions; khoảng 7 phút với 2 tiến trình, mỗi tiến trình tới ~1 GB RAM
.venv/Scripts/python.exe docs/cita/reports/E0_20261218/scripts/run_all.py --cache <thư mục trống> --jobs 2
```

- Lệnh này ghi đè `data/` và `figures/`, chỉ đọc ảnh. Bốn công cụ chính thức về stereo và nhiễu thoát với mã 1; đó là kết quả ghi ở §1, không phải lỗi chạy.
- `sha256_check.txt` được tạo riêng, bằng lệnh ghi trong tệp.

| Script | Nội dung |
|---|---|
| `01`, `02` | trích góc bảng, Diamond, SIFT và ORB vào bộ nhớ tạm |
| `03`, `04` | tóm tắt phiên; nhiễu và vị trí theo bảng, Diamond |
| `05`, `06` | chuyển động theo toàn ảnh; dịch ảnh sau khi chờ |
| `07`, `08` | vì sao golden stereo hỏng; số điểm ORB theo độ sáng |
| `09` | xem trước M1, M2, M4, M4-T |
| `10`, `11` | bản đồ khác biệt; tỉ lệ P2 đăng ký được |
| `12` | mô phỏng TOST và lực kiểm định E2 |
| `13` | `positions.csv` và phép kiểm lẫn quay–tịnh tiến |
| `14` | ba nguồn golden khi tăng sáng: dựng được không, có đúng mặt tranh không |
| `run_all.py` | chạy tất cả, gồm các công cụ chính thức (`tool_*.txt`) |
