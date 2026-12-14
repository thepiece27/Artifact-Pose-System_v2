# R3 – Benchmark, kiểm tra tính mới, quy định CITA 2027 (Đợt 3)

> Tra cứu ngày 14/12/2026. Mức kiểm chứng như R2 (D/C/T).

## 1. Benchmark và dataset công khai

Tiêu chí dùng thêm benchmark công khai (theo đặc tả §3.2): phù hợp ≥ 2 (thang 0–3), giấy phép cho phép, làm ≤ 1 ngày.
Thang phù hợp: 0 = không liên quan; 1 = cùng loại bài toán nhưng khác miền/khác GT; 2 = khớp một nửa (miền hoặc GT); 3 = khớp gần đúng (vật phẳng/chính diện, GT pose mét hoặc nhãn thay đổi mức hư hại).

### 1.a Ước lượng vị trí / tái định vị

| Bộ | Link | Giấy phép | Kích thước | GT | Phù hợp | Chi phí chạy | KC |
|---|---|---|---|---|---|---|---|
| POT-210 (Liang và cs., "Planar Object Tracking in the Wild", ICRA 2018, arXiv:1703.07938) | https://www3.cs.stonybrook.edu/~hling/data/POT-210/planar_benchmark.html | "research purpose only" (README) | 210 video × 501 khung, 30 vật phẳng | **Homography** từ 4 góc gán bán thủ công (không phải pose mét) | 1 | ~1 ngày để bọc M2; M1/M3/M4 không chạy được (không có Diamond) | D |
| PlanarTrack (Liu và cs., arXiv:2303.07625) | https://hengfan2010.github.io/projects/PlanarTrack/ | chưa kiểm | 1.000 video, > 490K khung | Homography | 1 | như trên | D (arXiv) |
| Map-free relocalization (Arnold và cs., ECCV 2022: pose mét so với **một ảnh** tham chiếu) | chưa mở | chưa kiểm | lớn | Pose mét | 1–2 (đúng dạng bài toán, sai miền: cảnh ngoài trời, điện thoại) | > 1 ngày; M4 cần Diamond → không áp dụng | T (thấy qua trích dẫn trong arXiv:2412.08376) |
| 7-Scenes, Cambridge Landmarks | — | — | — | Pose | 0–1 (cảnh 3D, cần bản đồ) | — | không tra (biết sẵn, không phù hợp) |

**Quyết định (1.a): không** đánh giá pose trên benchmark công khai. Không bộ nào vừa có marker vừa có GT pose mét cho cảnh phẳng nhìn chính diện. Thay vào đó: ES (tổng hợp, GT tuyệt đối) + dữ liệu của nhóm.

### 1.b Phát hiện thay đổi giữa cặp ảnh lệch nhau

| Bộ | Link | Giấy phép | Kích thước | GT | Phù hợp | Chi phí | KC |
|---|---|---|---|---|---|---|---|
| VL-CMU-CD (Alcantarilla và cs., Autonomous Robots 42(7):1301–1322, 2018, doi:10.1007/s10514-018-9734-5) | dữ liệu gốc từ 3dvis.ri.cmu.edu (theo bài) | không rõ | 1.362 cặp (933 train / 429 test), 1024×768 | Mặt nạ thay đổi (vật thể đường phố) | 1 (cảnh 3D, thay đổi lớn cấp vật thể) | P2 thiết kế cho vật phẳng có ROI → vô nghĩa | C |
| PCD (Sakurada & Okatani, BMVC 2015): TSUNAMI + GSV | trang Tohoku có bộ khác của nhóm | chưa kiểm | 2 × 100 cặp panorama 1024×224 | Mặt nạ | 0–1 | như trên | T (thấy qua bài khác) |
| ChangeSim (Park và cs., IROS 2021, doi:10.1109/IROS51168.2021.9636350) | https://sammica.github.io/ChangeSim | "không rõ" theo khảo sát dataset | ~168 GB (mô phỏng kho trong nhà) | Mặt nạ đa lớp, pose camera | 1 | quá lớn | D |
| CYWS (Sachdeva & Zisserman, WACV 2023, tr. 3993–4002): COCO-Inpainted, Kubric-Change, VIRAT-STD, Synthtext-Change; CYWS-3D (arXiv:2308.10417) thêm cặp thật có nhãn | https://www.robots.ox.ac.uk/~vgg/research/cyws/ | chưa kiểm | vài nghìn cặp | **Hộp** thay đổi cấp vật thể | 1 (thay đổi cấp vật thể, không phải hư hại bề mặt nhỏ) | ~1 ngày | D |
| Bộ FGCD của Feng 2015 (3 bộ thật, cảnh lệch + nhiều đèn) | trang dự án không có link tải | không rõ | không nêu | không nêu | 2 nếu có (đúng FGCD di sản) | không lấy được | D (trang dự án) |

**Quyết định (1.b): không** dùng benchmark công khai cho E3 trong bài này. Bộ duy nhất có thể đạt "phù hợp 2" (FGCD của Feng) không có link tải. Các bộ còn lại là thay đổi cấp vật thể trên cảnh 3D, P2 không được thiết kế cho chúng; chạy chúng chỉ đo sai miền.
- Phương án tùy chọn (chỉ khi dư ≥ 1 ngày sau đóng băng): chạy P2/PN trên một tập con **phẳng** của CYWS (Synthtext-Change hoặc COCO-Inpainted có biến đổi affine) như kiểm tra tổng quát. Ghi là "kiểm tra phụ, khác miền".

### 1.c Dữ liệu hư hại tranh (chỉ ghi nhận – phần AI)
- ARTeFACT (WACV 2025), `damaged-media` (Hugging Face). Không đánh giá ở phần này.

### 1.d Kết luận
- **Bộ dữ liệu của nhóm là benchmark chính** và sẽ được công bố (C4): ảnh 4K, pose GT (bảng + số bước slider), nhãn thay đổi, nhật ký hư hại, code tái lập.
- **ES** (tổng hợp, GT tuyệt đối) là kiểm tra chéo. Cần mở rộng `tests/synth.py` cho thị sai và phản xạ gương (K9), nếu không ES không kiểm được H2.

## 2. Kiểm tra tính mới (2023–2026)

Truy vấn đã chạy (web): ACR/FGCD 2023–2025; "low-cost Raspberry Pi camera repositioning artwork monitoring"; "camera repositioning accuracy ground truth change detection tolerance paintings"; "change detection false alarms viewpoint misalignment parallax specular"; rephotography 2021–2023; known-rotation pose.

Kết quả gần nhất và khác biệt:
| Gần nhất | Khác bài nhóm |
|---|---|
| Hung 2025 (Pi + gimbal, tượng gỗ) | Không GT độc lập cho hệ Pi; không phát hiện thay đổi |
| Nishidate 2023 (Pi, Lab+CLAHE+ECC, bảo tàng) | Theo tóm tắt: không pose, không đặt lại thiết bị |
| Dòng ACR của Feng/Tian/Li/Zhang | Robot đắt, sửa đủ 6D bằng cơ khí; GT pose không công bố |
| Rose 2021/2022 (photogrammetry tranh tường) | Dựng 3D nhiều ảnh, không chụp lại một điểm nhìn |
| Bae 2010, ReCapture 2022 | Đánh giá người dùng, không GT, không phát hiện thay đổi |

- **Không tìm thấy** công trình nào cùng lúc: (i) rig chụp lặp giá rẻ cho tranh, (ii) GT pose độc lập, (iii) nối độ chính xác pose với độ chịu lệch của phát hiện thay đổi, **tách tịnh tiến/quay**, (iv) dùng kết quả đó để quyết định trục cơ khí.
- Giới hạn: vài truy vấn web, không tra Scopus/IEEE Xplore trực tiếp → nhóm nên tra thêm trên Google Scholar/Scopus của trường với từ khóa: "rephotography" + "painting"; "camera relocalization" + "cultural heritage" + 2024–2026; "change detection" + "misregistration tolerance".
- **Điều chỉnh đóng góp**: không tuyên bố "đầu tiên" một cách tuyệt đối; dùng "to our knowledge".

## 3. Quy định CITA 2027

Nguồn: trang chủ https://cita-conf.org/ (đọc 14/12/2026; công cụ ghi bản lưu lúc 06:38 UTC). Trang "Authors" (`/menu/14`) còn thông tin CITA 2026, không có hướng dẫn mới.

| Mục | Nội dung | Ghi chú |
|---|---|---|
| Tên, lần thứ | The Conference on Information Technology and its Applications, lần 16 | |
| Thời gian, địa điểm | 13–14/7/2027, Bangkok, Thái Lan; đồng tổ chức VKU và KMUTNB | |
| **Hạn nộp bài** | **31/12/2026** (trang ghi "expected") | CITA 2025 từng gia hạn tới 28/02/2025; CITA 2026 hạn 31/01/2026 → có thể gia hạn, **không được trông vào** |
| Thông báo / camera-ready / đăng ký | 10/4/2027 / 20/4/2027 / 30/4/2027 | |
| Hệ thống nộp | EasyChair `cita2027` | |
| Mẫu, số trang | Springer LNCS/LNAI, tiếng Anh, **10–12 trang** | Hướng dẫn cũ (CITA 2025/2026): không đổi font/định dạng/header-footer, không đánh số trang, tối đa 12 trang |
| Chủ đề | 16 chủ đề, gồm Computer Vision; IoT & Industrial IoT; Digital Transformation | Bài hợp track CV hoặc Digital Transformation |
| **Kỷ yếu** | Springer **LNNS** (trang ghi được index DBLP, Scopus, WoS) | CFP CITA 2026 trên EasyChair ghi **CCIS**; CITA 2025 là LNNS vol. 1581 → kiểm tra lại khi có CFP chính thức |
| Quy trình review | Lọc bàn (desk reject) → 2–4 reviewer → meta-review | **Không nói** single- hay double-blind |
| **Trùng lặp** | Similarity > **20%** → desk reject | Mục tiêu nội bộ < 15% |
| **LLM** | Trang xếp "văn bản sinh bởi ChatGPT/LLM" vào mục đạo văn/tự đạo văn | Agent chỉ viết kế hoạch/gạch đầu dòng (§9 đặc tả) |
| Trình bày | Bài được nhận phải có một tác giả đăng ký và trình bày (theo hướng dẫn CITA 2025) | |

**Ảnh hưởng tới kế hoạch:**
1. Hình thức review chưa rõ → chuẩn bị **bản có link ẩn danh** (anonymous.4open.science hoặc "released upon acceptance") và hỏi ban tổ chức (email trên trang: cita@vku.udn.vn). Repo hiện **public, có tên thành viên** → không dùng link repo thật trong bản nộp nếu review ẩn danh.
2. Giới hạn 12 trang gồm cả tài liệu tham khảo (cách hiểu thận trọng) → tối đa ~5 hình + 5 bảng, chừa ~2 trang cho phần AI.
3. Mốc nội bộ 29/12 giữ nguyên; coi 31/12 là hạn cứng.
