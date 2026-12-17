# R4 – Tự phản biện (Đợt 6)

> Đóng vai ba reviewer CITA đọc `PLAN_v2.md` (bản trước khi sửa). Mức độ: **Nặng** (có thể bị từ chối), **Vừa** (bị trừ điểm), **Nhẹ**.
> Cột "Xử lý": đã sửa ở mục nào của PLAN_v2, hoặc vì sao chấp nhận rủi ro.

## R-A – Chuyên computer vision

| # | Điểm yếu | Mức | Xử lý |
|---|---|---|---|
| A1 | H2a ("homography bù quay thuần") là kiến thức sách giáo khoa; dễ bị coi là không mới | Nặng | Đóng góp chuyển trọng tâm sang **H2b + τ\*_t theo bề mặt** và quyết định bậc tự do cơ khí (C1, C3). H2a chỉ là kiểm chứng rằng quay **thực tế** (chốt xoay không hoàn hảo, vignetting) vẫn gần lý tưởng. Đã ghi ở §1.5, §6.3 |
| A2 | Quay bán tổng hợp K R K⁻¹ rồi căn bằng homography là vòng lặp (dùng cùng mô hình) | Nặng | Quay vật lý 1° và 4° bằng chốt dưới tâm chiếu là phép kiểm chính cho tính hợp lệ; bán tổng hợp chỉ để có nhiều mẫu. Tiêu chí: điểm vật lý nằm trong CI của bán tổng hợp (§4 E3). Chấp nhận rủi ro còn lại, nêu trong Limitations |
| A3 | M4-T giả định biết hướng; sau khi đặt lại máy hướng đã đổi | Vừa | H1b giới hạn ở phiên không đặt lại (E1); kiểm định χ² bác khóa khi vi phạm; `ref: session_first` cho E2 chỉ là phân tích phụ (§1.5, K2) |
| A4 | GT-B (bảng đồng phẳng, gần chính diện) cùng chịu nhập nhằng X–pan như phương pháp | Vừa | GT-A (số bước slider) cho vị trí chỉ tịnh tiến; E0.5 đối chiếu GT-B/GT-A; khuyến nghị bảng A4 7×10; ES có GT tuyệt đối (§7.1) |
| A5 | So M2 (848×480) với M4 (4K) có thể bị coi là bất công | Nhẹ | Có M2-full; ghi rõ 848×480 là để tái hiện bài gốc (§4 E1) |
| A6 | PN cài lại khi chưa đọc toàn văn → nguy cơ "người rơm" | Vừa | Đọc toàn văn trước khi chốt (việc của P, 15/12); ngưỡng PN chọn trên val như mọi pipeline; thêm PN+ (ECC khởi tạo từ đặc trưng); ghi giả định (K5) |
| A7 | Hiệu ứng thị sai của gồ nhẹ quá nhỏ (≤ 0,4 px) → điều kiện relief có thể không cho thông tin | Vừa | Đã dự đoán bằng mô hình; relief chỉ có 1 bản test (thăm dò), nằm trong danh sách cắt giảm (§8) |
| A8 | Kết quả bề mặt bóng phụ thuộc vị trí đèn | Vừa | Cố định đèn, ghi hình học (góc, khoảng cách), chụp ảnh bố trí; nêu Limitations; tùy chọn vị trí đèn thứ hai (§4 quy ước, §5) |

## R-B – Chuyên hệ thống nhúng và ứng dụng

| # | Điểm yếu | Mức | Xử lý |
|---|---|---|---|
| B1 | Kịch bản bảo tàng giả định cùng mặt đỡ phẳng có vạch; thực tế có thể dùng chân máy/xe đẩy → Y, pitch, roll không kiểm soát | Nặng | Nêu là **yêu cầu vận hành** (kệ/bàn cố định có vạch hoặc chốt định vị); E2 báo phần dư Y/roll; `guide_placement` cảnh báo khi Y vượt ngưỡng (§1.9, K6) |
| B2 | Thời gian chạy trên Pi chưa đo; M4-T/M5 có thể chậm | Vừa | K8 (`bench_runtime`); kiến trúc hiện tại chạy pose ở server – báo cả hai (§4 E1) |
| B3 | Bỏ servo làm hệ "tự căn chỉnh" yếu đi so với PBL | Vừa | Lập luận 3 bậc tự do của đế (§1.4) + E0.7 (bằng chứng servo kém) + E3 (quay không cần cơ khí). Trình bày là thiết kế tối thiểu có cơ sở, không phải cắt bớt |
| B4 | Khóa cơ khí có thể xê dịch khi vận chuyển → Jacobian lấy từ golden sai | Vừa | E0.8; quy trình mỗi chuyến chụp lại cặp stereo 100 mm (≈ 1 phút) để cập nhật hướng trục X (§4 E0) |
| B5 | Thiếu bảng chi phí (BOM) thật, trong khi luận điểm là "giá rẻ" | Nhẹ | Thêm BOM có giá mua thực tế vào T4 hoặc phần System (§6.1) |
| B6 | Bảo tàng có thể không cho dán marker/bảng cạnh tranh | Vừa | Nêu Limitations; M2 (không marker) là phương án; marker có thể đặt trên khung/tường hoặc đế tháo lắp có chốt (§1.9) |
| B7 | E2 phụ thuộc người đặt (học dần, kỹ năng) | Nhẹ | Hai người luân phiên, ghi người đặt, báo theo người; danh sách lệch ban đầu có seed (§4 E2) |

## R-C – Khó tính về phương pháp và thống kê

| # | Điểm yếu | Mức | Xử lý |
|---|---|---|---|
| C1 | Nhiều giả thuyết, nhiều điều kiện → "nhiều đường rẽ"; định nghĩa τ\* (FAR + 5 điểm %, recall − 5 điểm %) tùy ý | Nặng | Khóa định nghĩa trong tag `cita-protocol-v2` trước khi có dữ liệu; phân tích độ nhạy với biên 2 và 10 điểm % (phụ lục) (§4 E3, §7.3) |
| C2 | **E3 quá ít cặp không đổi mỗi ô**: bản cũ chỉ có 1 bản test/bề mặt và 1 lần chụp không đổi/mức lệch → FAR theo ô gần như không ước lượng được; bootstrap "theo bản in" suy biến | **Nặng** | **Đã sửa:** (1) chỉ số chính của đường chịu lệch là **số vùng dương tính giả/ảnh** (vùng ngoài hộp GT) đo trên **mọi** cặp S0–S2, cộng recall ứng viên; FAR mức ảnh là phụ; (2) matte và glossy có **2 bản test** mỗi loại; (3) S0 chụp **2 lượt** mỗi mức lệch; (4) bootstrap phân tầng (bản in → cặp) và ghi rõ suy luận có điều kiện theo bản in cho relief/framed (§4 E3) |
| C3 | Họ so sánh chính trộn GT khác nhau (GT-A cho H1b, GT-B cho H1a) | Vừa | Ghi rõ GT và tập đơn vị của từng so sánh trong protocol; Holm vẫn trên cả họ (§4 E1) |
| C4 | Ngưỡng hiệu ứng tối thiểu (20%, 30%) không có cơ sở | Vừa | Coi là SESOI định trước; giải thích: 20% ≈ mức chênh nhìn thấy được trên rig; 30% cho M4-T vì mô hình dự đoán chênh rất lớn [MH]; báo cả CI để người đọc tự đánh giá (§1.5) |
| C5 | E2 tuần tự: nhánh không độc lập, thứ tự cố định → không tách được hiệu ứng thời gian | Vừa | Câu hỏi là **phần cải thiện thêm** của mỗi bước nên tuần tự là đúng thiết kế; lệch ban đầu xáo theo seed; báo quỹ đạo từng lần. Phương án ba nhánh độc lập để người dùng chọn (§3.3) |
| C6 | GT-A hiệu chuẩn bằng GT-B → không hoàn toàn độc lập | Nhẹ | Chỉ ~6 tham số ước lượng từ nhiều vị trí trên phiên E0 khác; nhiễu từng vị trí độc lập với E1 (§7.1) |
| C7 | Chọn ngưỡng trên 4 bản val với mục tiêu FAR 5% cần ≥ 20 cặp không đổi | Vừa | Đếm: 4 bản × 6 lần chụp không đổi + quay bán tổng hợp ≤ 1° → ≥ 24 cặp; vẫn tương quan theo bản in → báo cảnh báo của `calibrate_thresholds` (§4 E3) |
| C8 | Thành viên AI có thể vô tình chỉnh mô hình trên cặp test | Vừa | Chỉ bàn giao `AIInputPackage` của test **sau khi** mô hình AI đã đóng băng; val bàn giao trước (§4 phần AI, §7.3) |

## Kết luận tự phản biện
- Hai điểm Nặng đã sửa trực tiếp trong kế hoạch: C2 (thiết kế E3) và A2 (vai trò quay vật lý).
- Hai điểm Nặng chấp nhận có kiểm soát: A1 (định vị lại đóng góp), B1 (yêu cầu vận hành, nêu Limitations), C1 (khóa định nghĩa trước + phân tích độ nhạy).
- Rủi ro lớn nhất còn lại: **thời gian rig** (~13–14 giờ trong 3 ngày) và **H2b có thể yếu** nếu đèn xiên không tạo vệt phản xạ đủ mạnh → thử nhanh 15 phút ngày 15/12 (chụp bản bóng lệch 0 và 10 mm, xem bằng mắt bản đồ SSIM) trước khi chốt vị trí đèn.
