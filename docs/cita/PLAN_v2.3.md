# PLAN v2.3 – giao thức đang có hiệu lực (bài ICCITX.0)

> - Chép từ `PLAN_v2.1.md`: §17 (nguyên văn) và các định nghĩa cũ còn dùng (§18). **Không đổi ngưỡng, mức lệch hay chỉ số.** Khác bản cũ, theo file này: bỏ P0 và E1 (§17.1); bản sửa v2.3.1 (§17.3, §17.6, §18.1); test còn 7 bản, H2b chỉ mô tả, E2 mini trên P104 và P103 và quy tắc khi G1 trượt do P2 (P chốt 24/12/2026, trước mọi ảnh E3: §17.4, §17.7, §17.8, §17.9, §17.10, §18.4). Giữ số mục §17.x vì RUNBOOK, CHANGELOG và code đang dẫn theo số này.
> - Bản đầy đủ `PLAN_v2.1.md` (§0–§15), `CODE_PLAN_v1.4.md`: ở commit `0d0da56`. "PLAN §0–§15" trong code và CHANGELOG là các mục của bản đó. Chỗ nào ở đây chép lệch nghĩa thì bản đó đúng.
> - Tag đề xuất `cita-protocol-v2.3` đặt trên commit cuối của nhánh thí nghiệm trước khi chụp test (gồm cả E2 mini); **P tự tạo**.
> - Lúc chốt giao thức (23/12/2026) chưa có ảnh E3 val hay test nào. Số E0 dưới đây là chẩn đoán, không phải kết quả của bài.
> - Lệnh: `RUNBOOK_v2.md`. Việc và đầu ra: `SO_THI_NGHIEM.md`.

## 17. Giao thức v2.3 (chốt 23/12/2026, sau E0, trước mọi ảnh E3)

### 17.1 Phạm vi
- **Đích nộp: ICCITX.0, hạn 15/1/2027.** Thay hội thảo và hạn nộp của PLAN_v2.1. Cách nộp, số trang tạm tính, khai báo AI: đầu `SO_THI_NGHIEM.md`.
- Lõi: **E3** (chịu lệch và phát hiện thay đổi).
- **Bài nền:** Hung et al. 2025, Electronics 14(18):3694. **Baseline để so sánh:** PN, cài lại Nishidate et al. 2024 (§18.1). Hai bài khác vai trò, không gọi chung là "bài gốc".
- **E2 mini** (§17.10): thăm dò, chỉ mô tả, không kiểm định.
- Bỏ: **E1** (bỏ hẳn, P chốt 23/12/2026), E2 đầy đủ (H4), H1b, H1c, H2a, TOST, τ*_t làm kết luận, quay bán tổng hợp. Code cũ giữ nguyên, không gọi.
- **Bỏ P0 khỏi mọi phép so sánh, bảng và hình** (P chốt 23/12/2026, trước mọi ảnh E3). Chỉ so P2 với PN. Code P0 giữ nguyên, không dùng cho bài.
- Không làm: Docker/g2o, VCE mới, M4-T, cải tiến M2, học sâu, giao diện gán nhãn.

### 17.2 Lý do đổi (E0 chụp 18/12, `reports/E0_20261218/`)
- P2 cũ không căn được phần lớn khung E0 (36 khung thử: 5 đạt): tranh chụp tối, tương phản thấp, điểm đặc trưng dồn vào tấm mốc.
- PN hội tụ sai ở X = −40 mm (2 khung) mà vẫn báo thành công; khung hỏng của cả hai pipeline vẫn bị đem so ảnh.
- Bàn trượt xoay camera quanh trục quang khoảng 0,6° khi đi −40 → +40 mm.
- Trong ảnh thử trên bản bóng (P201, L1), điểm P2 tăng mạnh ở +10 mm. Mới có một bản, một mức dịch.

### 17.3 Căn ảnh và định nghĩa "căn hỏng" (P2 và PN dùng chung một luật)
- P2: SIFT trên ảnh cắt theo ROI tranh (ảnh hiện tại: ROI nở 8% bề ngang ảnh) + mask + CLAHE. CLAHE chỉ để tìm đặc trưng; ECC và so ảnh dùng ảnh gốc.
- **Mặt nạ ECC đặt theo hệ ảnh golden** (`templateMask` của `cv2.findTransformECCWithMask`), cho P2 và PN: camera dời thì vùng tính vẫn nằm đúng trên tranh.
- P2 hỏng khi: < 15 cặp điểm trong ROI, RANSAC không ra H, < 15 inlier, hoặc H vô lý. ECC không hội tụ mà RANSAC đạt: **không** hỏng, dùng H của RANSAC.
- PN hỏng khi: ECC không hội tụ, ρ < 0,5, hoặc H vô lý.
- "H vô lý" khi có một trong các điều sau:
  - H không hữu hạn, lật hình, hoặc tứ giác ROI không lồi;
  - diện tích tứ giác / diện tích ROI ngoài 0,8–1,25;
  - có góc ROI dời quá 8% bề ngang ảnh.
- Khung hỏng: không so ảnh, không vùng, `image_score` = null; đếm vào `failure_rate`; loại khỏi AUC, FAR, trung vị; hư hại trong khung đó tính là bỏ sót.
- Mọi bản ghi log có `registration_version = "v2.3.1"` và tham số đã dùng.

### 17.4 Bản in và lưới chụp
- **Val:** P000, P201 (chỉ S0); P021, P022 (S0, S1). S0: X = −2, 0, 2, 5, 10, 20 (5 khung) và Z = 5, 10, 20 (3 khung). S1: như lưới test.
- **Test:** 7 bản, chụp đúng thứ tự: P101, P102, P011, P012, P013, P103, P104. Gồm 2 cặp mờ:bóng (P101:P102, P103:P104) và 3 bản mờ lẻ (P011, P012, P013). S0 và S1: X = 0, 2, 5, 10, 20 và Z = 5, 10, 20, 3 khung mỗi vị trí.
- P103, P104 để cuối vì E2 mini (§17.10) dùng hai bản này. E2 mini chỉ bắt đầu khi mọi bản test đã xong S0 và S1, nên mọi bản chụp với rig không xê dịch.
- Thiếu giờ thì bỏ P013, rồi P012, rồi P011; hai cặp luôn phải đủ cả S0 và S1. **Số bản chốt trước khi xem bất kỳ kết quả test nào**, ghi CHANGELOG.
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
- Lưới ngưỡng: 0,001 đến 0,999, bước 0,001, chung cho P2 và PN. Lấy ngưỡng nhỏ nhất có FAR ≤ 5%.
- Ngưỡng rơi vào **giá trị đầu lưới**: công cụ dừng, không ghi file, báo P. Không tự mở rộng lưới.
- Các khung cùng vị trí **không độc lập**: 60 cặp không phải 60 quan sát độc lập; FAR trên val chỉ dùng để chọn ngưỡng, không báo như kết quả.
- Loại cặp căn hỏng trước khi chọn ngưỡng; còn < 20 cặp thì cảnh báo.
- Khóa ngưỡng trước khi chạy test.

### 17.7 Giả thuyết và chỉ số
- **Đơn vị độc lập = bản in** (H2b: cặp tranh, báo riêng từng cặp). Khung cùng vị trí gộp trước (trung vị của `image_score`).
- **H2b (chỉ mô tả, không kiểm định, không báo p):** trên S0, độ dốc của `image_score` (P2) theo mm dời thanh trượt; so bản bóng với bản mờ cùng tranh.
  - Chỉ số chính: trục **X**. Z báo riêng, phụ. PN báo phụ.
  - Báo độ dốc của **từng cặp**: 2 cặp test (P101:P102, P103:P104) và 2 cặp val (P000:P201, P021:P022), ghi rõ cặp nào là val. **Không gộp 4 cặp.**
  - P000:P201 đã dùng ở E0 nên không tính là bằng chứng độc lập.
  - P105, P106 cùng tranh với P101, P102: không tính là cặp mới.
  - Khai báo trong bài: mức phơi sáng được chọn trên P201 và P022 (§17.5), là hai bản bóng của 2 cặp val.
- **H3 (chính): P2 so với PN** trên 7 bản test (5 mờ, 2 bóng), cùng cách chọn ngưỡng trên val. Mỗi bản in: tỉ lệ căn hỏng, báo giả S0, recall và F1 vùng ở S1; đếm số bản P2 tốt hơn. Không tính p.
  - Báo giả tính hai cách: (i) bỏ khung hỏng; (ii) khung hỏng = báo giả. Hai cách cho kết luận khác nhau thì báo cả hai.

### 17.8 Cổng và lịch
| Cổng | Khi nào | Đạt | Trượt |
|---|---|---|---|
| **G1** | **tối 26/12**, trên S0 của 4 bản val, L1 | P2 căn được ≥ 95% khung trên **từng** bản; báo kèm PN | Do P2: theo quy tắc ngay dưới bảng. Do ảnh: chỉnh sáng, chụp lại sáng 27/12 |
| **Khóa dữ liệu** | **31/12** | Ảnh val, test và E2 mini (nếu làm) đã chép về và kiểm hash; số bản test đã ghi CHANGELOG. Nhãn test làm sau mốc này | Dùng các bản đã đủ S0 và S1 (hai cặp bắt buộc đủ); sau mốc này không chụp thêm, không chụp lại |
| **G2** | **tối 4/1/2027** | Đủ đường cong cho mọi bản test, có bảng P2/PN | Không nộp bài thiếu dữ liệu; P chọn hội thảo khác |
| **Nộp** | **mục tiêu 13/1/2027, hạn 15/1/2027 (AoE)** | Bài nộp ICCITX.0 | – |

**G1 trượt do P2** (P chốt 24/12/2026, trước mọi ảnh E3):
1. Dừng, chưa tạo hư hại trên bản đó.
2. Được sửa P2 **một lần**, chỉ dựa trên ảnh val, xong trước trưa 27/12. Tăng `registration_version`, ghi CHANGELOG, chạy lại G1 trên mọi bản val đã chụp. PN không sửa kèm. Bài phải khai báo lần sửa này.
   - Lần sửa chỉ đụng cách P2 căn ảnh, không đụng luật căn hỏng ở §17.3: diện tích 0,8–1,25; góc dời 8%; và cả mức ≥ 15 cặp điểm, ≥ 15 inlier của P2.
3. Đạt hay không đạt sau lần sửa đó, vẫn tạo hư hại và chụp S1 của P021, P022 như bình thường, rồi chụp test. Bản val đã bị tháo khỏi giá trong lúc chờ sửa thì chụp lại S0 trước khi tạo hư hại. H3 (P2 so với PN) vẫn là so sánh chính; tỉ lệ căn hỏng của P2 là kết quả, báo thẳng.
4. H2b vẫn lấy đường của P2. Vị trí nào P2 hỏng hết khung thì ghi là thiếu và báo kèm đường của PN.

### 17.9 Giới hạn phải ghi trong bài
- Xoay quanh trục quang khoảng 0,6° trên hành trình 80 mm là có thật (E0): điều kiện là "dịch bằng thanh trượt", không phải "chỉ tịnh tiến". Homography bù được phần xoay này.
- Trục hoành là mm lệnh; không đo slider bằng thước.
- Chỉ 2 cặp mờ:bóng ở test, cùng loạt tranh Monet: kết quả về mờ và bóng không suy rộng ra tranh khác.
- Một kiểu đèn, một khoảng cách, một rig, một người tạo hư hại; hư hại nhân tạo.
- Ngưỡng của luật căn hỏng được kiểm trên ảnh P000 và P201 của E0; hai bản này cũng thuộc val, không thuộc test.

### 17.10 E2 mini: đặt lại rig bằng tay (thăm dò, không kiểm định)
- **Thứ tự:** P103 (S0, S1) → P104 (S0, S1) → kiểm S1 của cả hai trên laptop → E2 mini trên P104 (chưa tháo từ S1) → gắn lại P103, chụp **golden mới** (`P103_G2`) tại vạch → E2 mini trên P103.
- **Hai bản đo hai thứ khác nhau** (cả hai bản in đều đã có hư hại của S1):

  | Bản | Golden | GT | Báo |
  |---|---|---|---|
  | P104 (bóng) | khung golden đầu của S0 | hộp hư hại của S1 | căn hỏng, báo giả, recall |
  | P103 (mờ) | golden mới, chụp trên bản đã hư hại, trước lần nhấc rig đầu tiên | rỗng (không có gì thay đổi) | căn hỏng, báo giả |
- **Thao tác:** 10 lần mỗi bản: nhấc hẳn rig ra, đặt lại bằng tay theo vạch, slider ở vạch; chụp 3 khung bằng lệnh `manual`. Tổng 2 × 10 × 3 = 60 khung.
- Phơi sáng, ngưỡng, luật căn hỏng: như E3, không chọn lại. ROI của P103 vẽ lại trên golden mới.
- Đặt theo vạch như bình thường, không nhìn ảnh để chỉnh. Giữ cả 10 lần, kể cả lần căn hỏng; chỉ loại khi hỏng kỹ thuật (camera lỗi, bản in hoặc tấm mốc bị xê dịch), ghi `excluded.json` kèm lý do.
- **Báo cho từng bản in × pipeline (P2, PN):**
  - tỉ lệ căn hỏng;
  - báo giả = khung có ít nhất một vùng nằm ngoài mọi hộp hư hại (bỏ khung hỏng, và tính khung hỏng là báo giả); với P103, mọi vùng đều là báo giả;
  - recall (khung hỏng = bỏ sót), chỉ P104;
  - độ lệch của từng lần đặt theo bảng GT: trung vị, nhỏ nhất, lớn nhất.
- **Độ lệch theo bảng GT có thể sai tới khoảng 3 mm**; mọi bảng, hình có số này phải ghi kèm. Căn cứ E0 (bảng so với chuyển động toàn ảnh): lệch ≤ 2,6 mm khi |X| ≤ 20 mm; 4,0 mm ở −40 mm; 7,6 mm ở +100 mm.
- 3 khung của một lần đặt không độc lập; 10 lần đặt của một bản dùng chung một bản in, một người đặt. Hai bản in: **chỉ mô tả**, không p-value, không so mờ với bóng như một kiểm định.
- Không dùng pose, không dùng golden stereo, không dùng công cụ của E2 cũ.
- E2 mini không vào H2b, H3 và không gộp với bộ ảnh test của E3.

## 18. Định nghĩa cũ còn dùng (số trong ngoặc = mục của PLAN_v2.1)

### 18.1 Pipeline (§4 E3)
- **P2:** căn bằng SIFT + ECC (§17.3), so SSIM, một ngưỡng cố định chọn trên val.
- **PN:** cài lại 7 bước ở Mục 5 của Nishidate et al., "Enhanced Image Differencing for Precise Change Detection in Static Environments", Information Engineering Express 10(2), 2024, DOI 10.52731/iee.v10.i2.829 (bản hội nghị: IIAI-AAI 2023, tr. 57–62). Trong bài ghi "our reimplementation" và hai danh sách (a), (b).
  1. Kênh L (Lab) + CLAHE, toàn khung, cho cả hai ảnh gốc.
  2. ECC homography trên hai ảnh L đã CLAHE.
  3. Đưa ảnh L đã CLAHE của ảnh hiện tại về hệ golden; không CLAHE lại.
  4. Làm mờ Gauss từng ảnh.
  5. d = |L hiện tại − L golden| / 255; ngoài vùng hợp lệ = 0.
  6. Một ngưỡng cố định.
  7. Co rồi nở.
  - **(a) Tham số nhóm tự chọn, vì bài không cho số:** CLAHE clip 2.0, lưới 8 × 8; thiết lập ECC (khởi tạo đơn vị, 3 tầng, cạnh dài ≤ 2000 px, 100 vòng, eps 1e-6, Gauss 5); làm mờ 5 × 5; elip 3 × 3, 2 lần; ngưỡng chọn trên val (§17.6).
  - **(b) Phần nhóm thêm:** ROI tranh (co 4 px); luật căn hỏng (§17.3); lọc vùng 4 mm²; `image_score`.
  - Thứ tự bước chốt theo bài, không theo kết quả. CLAHE chia ô theo khung hình nên khi camera dời có thể làm PN căn lệch; đó là tính chất của phương pháp, không chỉnh.

### 18.2 Khớp vùng (§13, mục 1; một quy tắc cho mọi chỉ số)
- Vùng ứng viên **khớp** hộp GT ⇔ IoU ≥ 0,25 **hoặc** tâm ứng viên nằm trong hộp GT. Không dùng chiều "tâm hộp GT nằm trong ứng viên".
- "Ngoài hộp GT" = không khớp hộp nào. Báo giả của một khung = có ít nhất một vùng ngoài mọi hộp GT; ở S0 không có hộp nào nên mọi vùng đều là báo giả.
- Precision, recall, F1 vùng: ghép tham lam 1–1 theo cùng quy tắc khớp.

### 18.3 Ground truth
- **GT thay đổi (§7.1):** hộp trong hệ ảnh golden; mỗi hư hại vẽ **một lần** trên ảnh đã căn, dùng cho mọi cặp của bản in đó. Hai người gán độc lập toàn bộ; báo IoU trung bình và F1 giữa hai người. Hai hộp khớp nhau (§18.2) thì lấy hộp của người 1 (P chốt 23/12/2026, trước khi gán nhãn val); hộp lệch đối chiếu nhật ký hư hại, còn mâu thuẫn thì người thứ ba hòa giải, có ghi. Chỉ nhãn đã chốt (`<bản>_final.csv`, chốt trước khi chạy test) được đưa vào đánh giá. Kích thước mm lấy từ nhật ký hư hại.
- **Độ dịch của E3:** mm lệnh của thanh trượt (§17.9).
- **Bảng GT (§7.1, chỉ để báo độ lệch của E2 mini):** ChArUco `DICT_5X5_100`, 5 × 7 ô, ô 30 mm, marker 22 mm, trên tấm cứng gắn cố định cạnh tranh. Sai tới khoảng 3 mm (§17.10).

### 18.4 Bản in và hư hại (§4 E3)
- **Mờ:** in giấy mờ, dán phẳng lên formex. **Bóng:** in giấy ảnh bóng hoặc cán màng bóng.
- **Cỡ ROI: 420 × 297 mm** (`--size-mm 420,297`) cho mọi bản; 4 góc ROI chấm tại mép tờ A3.
- **Mã bản in** (mã trước là bản mờ, mã sau là bản bóng):

  | Mờ / bóng | Tranh | Dùng cho |
  |---|---|---|
  | P000 / P201 | Van Gogh, Wheat Field with Cypresses | val |
  | P021 / P022 | Monet, End of Summer | val |
  | P101 / P102 | Monet, End of Day, Autumn | test |
  | P103 / P104 | Monet, Sunset, Snow Effect | test, rồi E2 mini |
  | P011 / – | Bruegel, The Harvesters | test |
  | P012 / – | Caillebotte, Paris Street; Rainy Day | test |
  | P013 / – | Hammershøi, The Music Room | test |
  | P105 / P106 | như P101 / P102 | dự phòng, không tính là cặp mới |

  P011, P012, P013 chỉ có bản mờ, không có bản bóng.
- **Tên file in → mã:**

  | File in | Mã |
  |---|---|
  | `P000_mo` | P000 |
  | `E2-U_bong` | P201 |
  | `E3-V_mo` / `E3-V_bong` | P021 / P022 |
  | `E3-TA_mo` / `E3-TA_bong` | P101 / P102 |
  | `E3-TA_mo_duphong` / `E3-TA_bong_duphong` | P105 / P106 |
  | `E3-TB_mo` / `E3-TB_bong` | P103 / P104 |
  | `E1-H_mo` | P011 |
  | `E1-M_mo` | P012 |
  | `E1-L_mo` | P013 |

  "E1", "E2" trong tên file không phải tên thí nghiệm của bài này.
- S0 = nguyên; S1 = 2–4 hư hại mỗi bản, ít nhất một cái < 5 mm, tạo tại chỗ, không chạm vào giá.
- **Nhật ký hư hại**, ghi trước khi chụp S1: loại, vị trí (mm, tính từ góc tranh), kích thước (mm), ảnh cận cảnh, người tạo, giờ.

### 18.5 Điều kiện chụp (§4, §14.1, §15.3)
- Camera–tranh khoảng 65 cm, LensPosition 1,5, nhìn thẳng; AE và AWB tắt; AWB đo một lần cho mỗi kiểu đèn.
- **L1** = đèn phòng + một đèn bàn chiếu xiên khoảng 45°; đánh dấu và chụp ảnh vị trí đèn, không di chuyển.
- Tranh và bảng GT nằm trọn khung hình ở mọi vị trí lưới. Muốn đưa tranh vào giữa khung thì chỉnh giá tranh, không chỉnh camera.
- Gốc tọa độ của thanh trượt = vạch xuất phát (không có công tắc hành trình).
- Camera bắt cố định vào xe trượt từ trước E0 tới hết E2 mini: không tháo, không kê, không xoay. Buộc phải gá lại: dừng, báo P, ghi CHANGELOG; phiên trước và sau lần gá lại không dùng chung tham số E0.
- Pan-tilt đã tháo hẳn. Phiên chụp khi camera còn trên pan-tilt: `excluded`.

### 18.6 Tránh rò rỉ và đóng băng (§7.3, §7.4)
- Bản in val không có trong test. Ngưỡng chỉ chọn trên val. Test chạy **một lần**, sau khi khóa ngưỡng.
- Không xóa phiên lỗi: ghi `excluded` kèm lý do.
- Mọi bảng, hình sinh từ file kết quả, không nhập số tay. Dữ liệu và kết quả đóng băng theo `FREEZE_PROTOCOL.md`; sửa sau đóng băng phải ghi lý do trong CHANGELOG.
- Gói `AIInputPackage` của test chỉ giao cho thành viên AI sau khi mô hình AI đã đóng băng.

### 18.7 E1 (đã bỏ hẳn, 23/12/2026)
- Không làm trong bài này (§17.1). Thiết kế cũ, chỉ để tra: PLAN_v2.1 §4 E1, §14.3, §15.1 và RUNBOOK §3 ở commit `0d0da56`.
