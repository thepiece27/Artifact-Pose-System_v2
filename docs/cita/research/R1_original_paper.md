# R1 – Phiếu đọc bài nền (Hung et al. 2025) (Đợt 1)

> Ghi chú cho nhóm, dạng gạch đầu dòng. Không chép câu chữ hay hình của bài nền vào paper.
> Nguồn đã mở (14/12/2026):
> - Hung 2025: https://www.mdpi.com/2079-9292/14/18/3694 (DOI 10.3390/electronics14183694 chuyển hướng tới trang này; CC BY 4.0).
> - IDW 2023: DOI 10.36463/idw.2023.1408 → https://pub.confit.atlas.jp/en/event/idw2023/presentation/3DSAp2-16 (chỉ có tóm tắt, không có toàn văn).
> - Đọc qua công cụ đọc trang (trích bảng số, mục, tham chiếu). **Nhóm cần tự đọc lại toàn văn PDF** trước khi viết Related Work và bảng khác biệt.

## 1. Định danh

| | Hung 2025 | IDW 2023 |
|---|---|---|
| Tác giả | Chung-Wen Hung, Ting-An Chang (liên hệ), Xuan-Ni Chen, Chun-Chieh Wang (NYUST, Đài Loan) | Chung Wen Hung, Xuan Ni Chen (NYUST) |
| Tiêu đề | Monocular Camera Pose Estimation and Calibration System Based on Raspberry Pi | Pose Estimation and Calibration System for Monocular Camera |
| Nơi đăng | Electronics 14(18), bài 3694, đăng 18/09/2025, 17 trang | Proc. IDW '23 (vol. 30), hội nghị 3DSA lần thứ 14, poster 3DSAp2-16L, 7/12/2023 |
| DOI | 10.3390/electronics14183694 (đã mở) | 10.36463/idw.2023.1408 (đã mở; số trang không ghi trên trang) |
| Ghi chú | Bài 2025 trích IDW 2023 là "Hung & Chen, 3DSA 2023" | Tóm tắt: pose một camera dựa trên đặc trưng, kiểm bằng cánh tay robot 6 trục, độ chính xác "0,1° và 2 mm" |

- Bài 2025 còn trích một bài IDW 2023 **khác** của cùng nhóm: Hung & Chou, phát hiện vết nứt và bảo tồn hiện vật gỗ (Random Forest + WGAN-GP). Chưa mở được, chưa có DOI → **chưa kiểm chứng**. Nếu trích, phải mở trước.

## 2. Phiếu đọc Hung 2025

### 2.1 Bài toán và giả định
- Chụp lại hiện vật từ cùng điểm nhìn qua nhiều phiên, thay cho camera cố định hoặc cánh tay robot (đắt).
- Hệ một camera, xử lý trên thiết bị, giá rẻ, di động.
- Hiện vật thử nghiệm: **5 loại tượng gỗ** (vật thể 3D), không phải tranh phẳng.
- Không có marker; tỉ lệ mét lấy từ một cặp stereo chụp một lần (dịch 10 cm).

### 2.2 Phần cứng, số bậc tự do
- Raspberry Pi 4B, giao diện Qt C++.
- Camera Intel RealSense D435 (chỉ dùng ảnh màu), 848×480.
- Gimbal điện ZEAPON (BLE, chạy pin). Bài gọi là "ba trục" nhưng mô tả điều khiển **tịnh tiến X + quay quanh X và Y**. Mâu thuẫn nội bộ: có chỗ nói di chuyển tùy ý theo ba trục.
- Cánh tay robot 6 trục (không nêu model, không nêu độ lặp lại) chỉ dùng làm GT ở thí nghiệm pose.

### 2.3 Pipeline từng bước (tham số bài nêu)
1. Khởi tạo stereo một lần: ảnh trái, dịch camera **10 cm sang phải**, ảnh phải; độ sâu từ thị sai có nội suy dưới pixel. Không nói ai/cái gì thực hiện phép dịch 10 cm trên hệ Pi.
2. Đặc trưng ORB (FAST + BRIEF), chia lưới **28×16 khối 30 px**, lọc QuadTree để phủ đều. Không nêu số đặc trưng, số tầng pyramid. (Lưu ý 28×16×30 px = 840×480, không khớp 848×480.)
3. So khớp Hamming, brute-force, **ratio test 0,6**; các khung sau tìm trong lân cận.
4. Pose ban đầu: solvePnP **EPnP**. Không nêu tham số RANSAC, ngưỡng chiếu lại.
5. Tinh chỉnh **g2o** (tối thiểu sai số chiếu lại); giữ pose khi số inlier sau tối ưu **> 5**.
6. Vòng hiệu chỉnh: sai lệch pose → lệnh hướng + bước tăng dần cho gimbal; dừng khi **5 lần ước lượng liên tiếp** nằm trong ngưỡng "gần 0" (không nêu giá trị).

### 2.4 GT, chỉ số, kết quả chính
- GT = pose đầu cánh tay robot. Thử: quay 5° từng trục; dịch 10 cm từng trục; kết hợp.
- Chỉ số: sai số tịnh tiến/quay theo trục, số cặp khớp đúng, thời gian, độ lệch pixel bằng template matching.

| Bảng (số do tác giả công bố) | Kết quả đáng chú ý |
|---|---|
| T1 (chỉ solvePnP), dịch X 100 mm | ước 91,889 mm; lệch Y 3,428 mm, Z 7,757 mm |
| T2 (sau g2o), dịch X 100 mm | ước 100,608 mm; Y 2,065 mm, Z 0,086 mm; quay < 0,1° |
| T6 (chỉ quay ~4–5,6°) | góc ước sai ≤ ~0,5°; **tịnh tiến ước tới 6,91 mm** trong khi thật ≈ 0 |
| T7 (chỉ dịch ~100 mm) | X: 100,5 → 82,4 mm; **Y: −99,1 → −73,4 mm**; Z: 99,7 → 99,1 mm |
| T8 (dịch + quay) | **X: 100,5 → 65,8 mm**; Y: −99,1 → −83,7 mm; Z: 99,7 → 120,9 mm; góc sai ≤ ~0,6° |
| T3–T5 | ORB nhanh nhất (0,07 s, 230 cặp khớp); ổn định khi đổi sáng ±50% |
| Mục 4.3–4.4 | Template matching: hệ cánh tay lệch 1 px; **hệ Pi + gimbal lệch 3 px (X), 2 px (Y)**; 10 lần thử trên 5 tượng gỗ, lệch tối đa 3 px |

- Tóm tắt bài nêu độ chính xác "trong vòng ba pixel": con số này chỉ đến từ template matching ở 848×480, **không** từ GT mét. Không nêu khoảng cách camera–hiện vật nên không quy được ra mm.

### 2.5 Giới hạn tác giả tự nêu
- Sai số tịnh tiến lớn hơn sai số quay (bài nói hướng tịnh tiến vẫn đúng).
- Chỉ thử trong nhà, trên hiện vật gỗ; chưa thử ánh sáng đa dạng, che khuất, hư hại bề mặt.
- Nguồn sai số: méo ống kính, nhiễu đặc trưng, dung sai gimbal.
- Không so sánh với hệ khác.

### 2.6 Giới hạn agent tự nhận ra (dùng cho gap, viết lại bằng lời của nhóm)
- **Không có GT độc lập cho hệ Pi + gimbal**: chỉ đo pixel bằng template matching, 10 lần, không thống kê.
- Sai số tịnh tiến theo GT robot lên tới hàng chục mm (T7, T8) dù góc chính xác < 1°: dấu hiệu của **nhập nhằng tịnh tiến–quay** khi nhìn gần chính diện và của sai tỉ lệ từ stereo. Đây chính là chỗ khóa hướng (M4-T) và mốc tỉ lệ từ marker có lý do tồn tại.
- Tham số không đủ để tái lập chính xác (RANSAC, ngưỡng dừng, số đặc trưng) → bản cài lại của nhóm phải ghi rõ giả định.
- Hiện vật 3D + gimbal quay quanh trục không qua tâm quang → quay cũng gây dịch; bài không phân tích.
- Không có ứng dụng phía sau (không phát hiện thay đổi/hư hại); không đo "căn đúng tới mức nào thì đủ".
- Bản thảo có vài chỗ giống ghi chú sửa bài còn sót và mâu thuẫn nhỏ (số trục gimbal, kích thước lưới). Không nên nêu điều này trong paper; chỉ cần cẩn thận khi trích.

### 2.7 Nhóm tái hiện được gì
| Thành phần | Tái hiện được? | Cách làm trong repo |
|---|---|---|
| ORB + QuadTree, ratio 0,6, Hamming | Có | `common.extract_orb`, `markerless.py` |
| Stereo 10 cm một lần | Có, bằng slider X ra lệnh 100 mm | `golden.stereo_source: commanded`, `build_markerless_golden` |
| EPnP + tinh chỉnh pose-only | Có (scipy thay g2o; g2o native có code nhưng chưa build) | M2; ghi "our reimplementation" |
| Độ phân giải 848×480 | Có (resize ảnh 4K + K tương ứng) | `M2` (848×480), `M2-full` |
| Camera D435 | **Không** (dùng Pi Camera 3) | Ghi khác biệt cảm biến |
| GT cánh tay robot | **Không** | Thay bằng bảng ChArUco + số bước slider (PLAN_v2 §7.1) |
| Gimbal ZEAPON (X + 2 quay) | **Không**; rig nhóm: slider X/Z, không servo | Khác biệt có chủ đích (D1, D2) |
| Vòng dừng "5 lần liên tiếp" | Có thể, nhưng ngưỡng không biết | Không dùng làm đối chứng chính (D4) |
| Tượng gỗ | Không; nhóm dùng tranh in phẳng | Ghi trong Limitations |

## 3. Bảng "Bài nền so với bài của nhóm" (ý, nhóm tự viết lại)

| Hàng | Hung et al. 2025 | Bài của nhóm (đề xuất) |
|---|---|---|
| Mục tiêu | Chụp lại cùng điểm nhìn cho hiện vật, giá rẻ | Chụp lại cùng điểm nhìn **để phát hiện thay đổi trên tranh**; đo đủ chính xác tới đâu thì phát hiện thay đổi còn đúng |
| Hiện vật | Tượng gỗ (3D) | Tranh in trên formex (phẳng), có điều kiện bóng/gồ/khung |
| Phần cứng | Pi 4B + RealSense D435 (848×480) + gimbal ZEAPON | Pi 4B + Pi Camera 3 (3840×2160, lấy nét tay) + 2 slider vít me X/Z, **không servo** |
| Bậc tự do điều khiển | Tịnh tiến X + quay quanh X, Y | Tịnh tiến X, Z; quay bù bằng phần mềm (homography) |
| Khởi tạo | Stereo dịch 10 cm một lần | Stereo slider X 100 mm (ra lệnh, hướng từ epipolar) + Diamond cho tỉ lệ/hệ world |
| Ước lượng pose | ORB+QuadTree, ratio 0,6, EPnP, g2o | Bản cài lại kiểu Hung (M2) + biến thể kết hợp Diamond, trọng số VCE (M4), khóa hướng (M4-T), gộp khung (M5) |
| Căn chỉnh | Vòng kín gimbal, dừng khi 5 lần liên tiếp gần 0 | Hướng dẫn đặt máy + slider 2 trục; quay còn lại bù bằng homography |
| GT | Cánh tay robot 6 trục (không nêu độ chính xác) | Bảng ChArUco đồng phẳng (độ bất định đo ở E0.5) + số bước slider + dữ liệu tổng hợp |
| Chỉ số | Sai số theo trục (1 lần thử/điều kiện), pixel template matching | e_t, e_R (trung vị, p95, CI), tỉ lệ thất bại, độ phủ 2σ, thời gian trên Pi; FAR, AUC, F1, recall ứng viên |
| Thống kê | Không | Bootstrap theo cụm, Friedman + Wilcoxon-Holm, so sánh định trước |
| Ứng dụng | Không có | Phát hiện thay đổi tới đầu vào AI; đường chịu lệch tách tịnh tiến/quay |

## 4. Hệ quả cho kế hoạch
- Baseline ngoài cho pose = M2 (cài lại theo Hung, 848×480 và full-res). Ghi rõ những điểm phải giả định.
- Không so trực tiếp con số của nhóm với bảng của Hung (khác camera, khác GT, khác hiện vật). Nếu đặt cạnh nhau thì ghi "số do tác giả công bố".
- Luận điểm khác biệt chính: (1) GT độc lập và thống kê; (2) nối độ chính xác pose với ứng dụng phát hiện thay đổi; (3) tách vai trò cơ khí (dịch) và phần mềm (quay).
