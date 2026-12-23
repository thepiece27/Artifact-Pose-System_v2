# R2 – Công trình liên quan (Đợt 2)

> Ghi chú dạng gạch đầu dòng để nhóm tự viết Related Work. Không chép câu từ nguồn.
> **Mức kiểm chứng** (cột "KC"):
> - **D** = đã mở DOI hoặc trang nhà xuất bản/CVF/arXiv của chính bài;
> - **C** = đã thấy bản ghi thư mục (dblp, PubMed, Crossref, catalog thư viện) có DOI hoặc số trang, chưa mở trang nhà xuất bản;
> - **T** = chỉ thấy qua trích dẫn ở bài khác → **chưa kiểm chứng**, không đưa vào paper nếu chưa mở.
> Tra cứu ngày 14/12/2026. Trước khi nộp, nhóm mở lại từng DOI và đọc phần liên quan.

## 1. Bảng tổng hợp

### Chủ đề 1 – Tái định vị camera chủ động (ACR) và phát hiện thay đổi chi tiết (FGCD)

| Công trình | Làm gì / đánh giá thế nào | Khác bài của nhóm | Trích ở mục | KC |
|---|---|---|---|---|
| Feng W., Tian F.-P., Zhang Q., Zhang N., Wan L., Sun J. *Fine-Grained Change Detection of Misaligned Scenes with Varied Illuminations*. ICCV 2015, tr. 1260–1268. doi:10.1109/ICCV.2015.149 | Định nghĩa FGCD cho cảnh lệch + ánh sáng thay đổi; ACR đưa camera về gần pose cũ, chụp nhiều đèn, tối ưu chung (ánh sáng, dòng hiệu chỉnh hình học, mặt nạ thay đổi); 3 bộ dữ liệu thật tự xây | Thiết bị chuyên dụng, nhiều đèn; không công bố GT pose; dữ liệu không thấy link tải | 1, 2 | D (trang CVF + DOI trên mlanthology/catalog) |
| Feng W., Tian F.-P., Zhang Q., Sun J. *6D Dynamic Camera Relocalization from Single Reference Image*. CVPR 2016 | Tái định vị 6D từ một ảnh tham chiếu trên nền tảng rẻ, sửa quay rồi tịnh tiến (chia đôi bước), đo bằng AFD (độ dịch đặc trưng trung bình) | Chỉ số AFD dựa ảnh, không GT pose; quay sửa bằng cơ khí | 2 | D (PDF CVF); DOI 10.1109/CVPR.2016.439 trong kế hoạch v1.0 → **chưa mở** |
| Tian F.-P., Feng W., Zhang Q., Wang X., Sun J., Loia V., Liu Z.-Q. *Active Camera Relocalization from a Single Reference Image without Hand-Eye Calibration*. IEEE TPAMI 41(12):2791–2806, 2019 | ACR không cần hiệu chuẩn tay–mắt; chứng minh hội tụ khi độ lệch tay–mắt bị chặn | Robot nhiều bậc tự do; nhóm dùng 2 trục slider + phần mềm | 2 | C (dblp, PubMed 31689178); DOI cần tra |
| Li N., Feng W., Zhang Q. *Illumination-Invariant Active Camera Relocalization for Fine-Grained Change Detection in the Wild*. arXiv:2204.06580, 2022 | ACR bền với ánh sáng ngoài trời; ước lượng tỉ lệ tuyệt đối bằng hệ tuyến tính → nhanh hơn ~1,6 lần; Hình 1 nêu lệch quay 0,1–0,5° vẫn làm hỏng FGCD | Cảnh 3D, không bù quay bằng homography | 1, 2, Thảo luận (đối chiếu với H2) | D (arXiv) |
| Zhang Q., Feng W., Shi Y.-B., Lin D. *Fast and robust active camera relocalization in the wild for fine-grained change detection* (rACR). Neurocomputing 495:11–25, 2022. doi:10.1016/j.neucom.2022.04.102 | ACR nhanh, bền ánh sáng, căn đám mây điểm; từ khóa: di sản, bảo tồn dự phòng; hội tụ nhanh hơn ~5 lần | Thiết bị đắt; mục tiêu cảnh ngoài trời | 1, 2 | D (PDF tác giả có DOI) |
| Huang R. và cs. *Learning to detect fine-grained change under variant imaging conditions*. ICCV Workshops 2017 | FGCD bằng học sâu cho di tích | Học sâu, ngoài phạm vi | 2 (một câu) | T – chỉ thấy PDF workshop, chưa ghi đủ thư mục |

### Chủ đề 2 – Chụp lặp lại (rephotography) có hướng dẫn

| Công trình | Làm gì | Khác | Mục | KC |
|---|---|---|---|---|
| Bae S., Agarwala A., Durand F. *Computational Rephotography*. ACM TOG 29(3), bài 24, 2010. doi:10.1145/1805964.1805968 | Hướng dẫn người chụp về điểm nhìn ảnh cũ bằng 2 mũi tên 2D; nêu khó khăn tách 6 bậc tự do và nhầm zoom/dolly; đánh giá bằng nghiên cứu người dùng | Không GT pose định lượng, không ứng dụng phát hiện thay đổi | 2; ý "hướng dẫn đặt máy" (E2) | D (PDF tác giả có DOI) |
| Yan R., Sun J., Deng L., Davis A. *ReCapture: AR-Guided Time-lapse Photography*. UIST 2022. doi:10.1145/3526113.3545641 | Hướng dẫn AR để chụp lặp lại cùng điểm nhìn bằng điện thoại | Mục tiêu time-lapse, không đo sai số với GT | 2 | D (PDF tác giả) |

### Chủ đề 3 – Pose từ marker và độ chính xác

| Công trình | Làm gì | Liên quan | Mục | KC |
|---|---|---|---|---|
| Garrido-Jurado S., Muñoz-Salinas R., Madrid-Cuevas F.J., Marín-Jiménez M.J. *Automatic generation and detection of highly reliable fiducial markers under occlusion*. Pattern Recognition 47(6):2280–2292, 2014. doi:10.1016/j.patcog.2014.01.005 | ArUco: từ điển marker, phát hiện, sửa lỗi | Nền của Diamond/ChArUco | 3, 4 | D |
| Collins T., Bartoli A. *Infinitesimal Plane-Based Pose Estimation*. IJCV 109(3):252–286, 2014. doi:10.1007/s11263-014-0725-5 | IPPE: pose giải tích từ mặt phẳng, trả về hai nghiệm khi nhập nhằng | M1 dùng IPPE_SQUARE + kiểm tra nhập nhằng | 4 | D |
| Adámek R. và cs. *Analytical Models for Pose Estimate Variance of Planar Fiducial Markers for Mobile Robot Localisation*. Sensors 23(12):5746, 2023. doi:10.3390/s23125746 | Đo và mô hình hóa phương sai pose marker; nêu giảm độ chính xác hướng khi nhìn chính diện và nhập nhằng | Bằng chứng ngoài cho W2 và cho việc M1 kém khi nhìn chính diện | 2, 4 | D |
| (Tùy chọn) Nghiên cứu vị trí đặt ArUco cho định vị trong nhà, arXiv:2509.17345 (ICAR 2025, doi:10.1109/ICAR65334.2025.11338671) | Ảnh hưởng số marker, hướng, khoảng cách | Phụ | 2 | D (arXiv; DOI thấy trên arXiv) |

### Chủ đề 4 – Kết hợp marker với keypoint

| Công trình | Làm gì | Liên quan | Mục | KC |
|---|---|---|---|---|
| Muñoz-Salinas R., Medina-Carnicer R. *UcoSLAM: Simultaneous localization and mapping by fusion of keypoints and squared planar markers*. Pattern Recognition (tập 101 – cần tra), bài 107193, 2020. doi:10.1016/j.patcog.2019.107193 | SLAM dùng marker + keypoint; kết hợp chính xác hơn từng loại riêng; marker cho tỉ lệ thật | Gần nhất về ý "lai"; nhóm khác ở chỗ pose-only một ảnh so với golden, trọng số theo VCE | 2, 4 | C (catalog + arXiv 1902.03729) |
| Muñoz-Salinas R., Marín-Jiménez M.J., Medina-Carnicer R. *SPM-SLAM: Simultaneous localization and mapping with squared planar markers*. Pattern Recognition 86, 2019. doi:10.1016/j.patcog.2018.09.003 | SLAM chỉ bằng marker vuông | Phụ | 2 | C |

### Chủ đề 5 – Ước lượng vị trí khi biết trước hướng (cơ sở cho M4-T)

| Công trình | Làm gì | Liên quan | Mục | KC |
|---|---|---|---|---|
| Kukelova Z., Bujnak M., Pajdla T. *Closed-Form Solutions to Minimal Absolute Pose Problems with Known Vertical Direction*. ACCV 2010, LNCS 6493, tr. 216–229. doi:10.1007/978-3-642-19309-5_17 | Pose tuyệt đối từ 2 tương ứng 2D–3D khi biết hướng thẳng đứng (IMU/điểm tụ) | Cùng ý: biết một phần hướng → giảm bậc tự do; nhóm biết **toàn bộ** hướng (khóa cơ khí) | 4 (M4-T) | D (trang Springer) |
| Sweeney C., Flynn J., Nuernberger B., Turk M., Höllerer T. *Efficient Computation of Absolute Pose for Gravity-Aware Augmented Reality*. ISMAR 2015, tr. 19–24 | Thuật toán 2 điểm khi có prior hướng | Cùng nhóm bài toán | 4 | C (dblp + PDF tác giả); DOI cần tra |
| Fragoso V., DeGol J., Hua G. *gDLS\*: Generalized Pose-and-Scale Estimation Given Scale and Gravity Priors*. CVPR 2020 | Đưa prior hướng/tỉ lệ vào như số hạng điều chuẩn có trọng số; prior hướng cải thiện cả quay lẫn tịnh tiến | Cơ sở cho **chế độ mềm** của M4-T (prior có σ) | 4 | D (PDF CVF) |
| Chandrasekhar A. *PoseGravity: Pose Estimation from Points and Lines with Axis Prior*. arXiv:2405.12646, 2024 | Pose khi biết trục quay; tóm tắt các lời giải P2P trước đó | Phụ | 4 | D (arXiv) |

### Chủ đề 6 – Ước lượng thành phần phương sai (VCE)

| Công trình | Làm gì | Liên quan | Mục | KC |
|---|---|---|---|---|
| Teunissen P.J.G., Amiri-Simkooei A.R. *Least-squares variance component estimation*. J. Geodesy 82:65–82, 2008. doi:10.1007/s00190-007-0157-x | Khung LS-VCE thống nhất, liên hệ với BIQUE/MINQUE/REML | Cơ sở lý thuyết cho trọng số M4 | 4 | D (trang Springer, truy cập mở) |
| Koch K.R. *Parameter Estimation and Hypothesis Testing in Linear Models*. Springer, 1999 (bản 2) | Sách giáo khoa VCE (Helmert) | Trích khi mô tả thuật toán | 4 | T (thấy trong danh mục tham khảo của Teunissen 2008) |

### Chủ đề 7 – Visual servoing không hiệu chuẩn (chỉ thảo luận ngắn)

| Công trình | Làm gì | Liên quan | Mục | KC |
|---|---|---|---|---|
| Jägersand M., Fuentes O., Nelson R. *Experimental Evaluation of Uncalibrated Visual Servoing for Precision Manipulation*. ICRA 1997, tập 4, tr. 2874–2880. doi:10.1109/ROBOT.1997.606723 | Ước lượng Jacobian ảnh trực tuyến (Broyden) không cần mô hình | Nền cho bộ điều khiển 2 trục (K7) | 4.3 hoặc 6 | C (trang tác giả + bibtex có DOI) |
| Piepmeier J.A., McMurray G.V., Lipkin H. *Uncalibrated dynamic visual servoing*. IEEE Trans. Robot. Autom. 20(1):143–147, 2004 | Quasi-Newton động, ước lượng Jacobian bằng RLS | Phụ | 6 | C (dblp) |

### Chủ đề 8 – Phát hiện thay đổi trên thiết bị rẻ / trong bảo tàng (baseline ngoài cho E3)

| Công trình | Làm gì | Liên quan | Mục | KC |
|---|---|---|---|---|
| **Nguồn chính của PN:** Nishidate et al. *Enhanced Image Differencing for Precise Change Detection in Static Environments*. Information Engineering Express 10(2), 2024. doi:10.52731/iee.v10.i2.829 (các bước ở Mục 5; xem PLAN_v2.3 §18.1). Bản hội nghị: Nishidate Y., Kohira Y., Takahashi S., Yoshioka R. *Precise Detection of Changes in Relatively Static Environments for Single-Board Computers*. IIAI-AAI 2023, tr. 57–62. doi:10.1109/IIAI-AAI59060.2023.00022 | Thuật toán nhẹ cho máy tính đơn bo (vd. Raspberry Pi): chỉnh màu Lab + CLAHE, căn ảnh ECC mô hình homography, ngưỡng đơn giản; thử 4 tình huống tại bảo tàng tỉnh Fukushima | **Baseline ngoài PN**. Theo tóm tắt: giám sát môi trường tương đối tĩnh, không có pose/không căn vật lý. Tham số (ngưỡng, CLAHE) **chưa biết** → cài lại phải ghi giả định | 2, 5 (E3) | C (catalog thư viện có DOI, số trang, tóm tắt). **Chưa đọc toàn văn** (doi.org bị giới hạn lượt truy cập trong phiên) |
| Stent S., Gherardi R., Stenger B., Cipolla R. *Detecting Change for Multi-View, Long-Term Surface Inspection*. BMVC 2015 | Phát hiện thay đổi bề mặt (đường hầm) từ camera di động; nêu sai số căn ảnh là thách thức chính | Cùng vấn đề "căn ảnh đủ tốt cho phát hiện thay đổi bề mặt" | 2 | D (tóm tắt BMVA) |

### Chủ đề 9 – Căn ảnh và độ giống nhau

| Công trình | Liên quan | KC |
|---|---|---|
| Evangelidis G.D., Psarakis E.Z. *Parametric Image Alignment Using Enhanced Correlation Coefficient Maximization*. IEEE TPAMI 30(10):1858–1865, 2008. doi:10.1109/TPAMI.2008.113 | ECC trong P2 và PN | C |
| Wang Z., Bovik A.C., Sheikh H.R., Simoncelli E.P. *Image Quality Assessment: From Error Visibility to Structural Similarity*. IEEE TIP 13(4):600–612, 2004. doi:10.1109/TIP.2003.819861 | SSIM | D (PubMed + trang tác giả) |
| Hartley R., Zisserman A. *Multiple View Geometry in Computer Vision*, 2nd ed., Cambridge Univ. Press, 2004 | Homography do quay thuần (H = K R K⁻¹, đúng với mọi cảnh) và do mặt phẳng (H = K(R − t nᵀ/d)K⁻¹) – nền lý thuyết của D2 | T (sách; DOI cần tra trước khi trích) |

### Chủ đề 10 – Giám sát tình trạng tranh/di sản bằng ảnh

| Công trình | Làm gì | Khác | Mục | KC |
|---|---|---|---|---|
| Rose W., Barazzetti L., Corda K., Wong L. *Research and Development of a Photogrammetric Condition Monitoring Workflow to Improve Change Detection in Wall Paintings*. Studies in Conservation, 2022. doi:10.1080/00393630.2022.2067969 | Quy trình photogrammetry giá phải chăng (Getty) phát hiện thay đổi dưới mm trên tranh tường | Cần chụp nhiều ảnh + dựng 3D; không camera cố định/điểm nhìn lặp | 1, 2 | D (trang nhà xuất bản + bản lưu trường) |
| Rose W., Bedford J., Howe E., Tringham S. *Trialling an accessible non-contact photogrammetric monitoring technique to detect 3D change on wall paintings*. Studies in Conservation, 2021. doi:10.1080/00393630.2021.1937457 | SfM giá rẻ, thay đổi nhỏ nhất xác nhận được ~0,5 mm; nêu so sánh ảnh 2D ("photographic monitoring") là cách phổ biến | Như trên | 1 | D |
| Manfredi M. và cs. *A New Quantitative Method for the Non-Invasive Documentation of Morphological Damage in Paintings Using RTI Surface Normals*. Sensors 14(7):12271–12284, 2014. doi:10.3390/s140712271 | RTI định lượng phát hiện hư hại hình thái trên tranh, cỡ < 0,3 mm | Thiết bị chiếu sáng nhiều hướng; khác cơ chế | 1, 2 | D (PMC) |
| Corbellini S. và cs. *Exposure-Tolerant Imaging Solution for Cultural Heritage Monitoring*. IEEE Trans. Instrum. Meas. (năm, tập, trang cần tra). doi:10.1109/TIM.2010.2090191 | Hệ chụp rẻ chịu được thay đổi phơi sáng để giám sát di sản | Không xử lý lệch điểm nhìn | 2 | C (bản lưu trường có DOI) |

### Phần AI (chỉ ghi nhận, thuộc thành viên AI)
- Ivanova D. và cs., ARTeFACT (WACV 2025, arXiv:2412.04580) và bộ `damaged-media` trên Hugging Face: **không** đánh giá ở phần của người dùng.

## 2. Khoảng trống nghiên cứu (gạch đầu dòng, nhóm tự viết lại)
- **ACR hiện có** (Feng, Tian, Li, Zhang) sửa đủ 6 bậc tự do bằng robot/nền tảng chính xác, máy ảnh chuyên dụng; coi mọi phần dư pose, kể cả quay, là có hại. Chưa thấy phân tích "bậc tự do nào thật sự cần cơ khí" cho vật thể gần phẳng.
- **Bài nền Hung 2025**: không có ứng dụng phía sau, hệ Pi chỉ đánh giá bằng pixel, sai số tịnh tiến theo GT robot lớn (hàng chục mm ở T7–T8) dù góc tốt → dấu hiệu nhập nhằng tịnh tiến–quay chưa được xử lý.
- **Phát hiện thay đổi giá rẻ** (Nishidate 2023): theo tóm tắt, dành cho môi trường tĩnh, không ước lượng pose, không có cơ chế đặt lại thiết bị.
- **Rephotography có hướng dẫn** (Bae 2010, ReCapture 2022): đánh giá bằng người dùng/ảnh, không có GT pose định lượng, không nối với chất lượng phát hiện thay đổi.
- **Giám sát tranh bằng photogrammetry/RTI**: chính xác nhưng tốn công chụp và thiết bị chiếu sáng; không phải "chụp lại một ảnh từ cùng điểm nhìn".
- **Marker + keypoint** (UcoSLAM) đã có, nhưng chưa thấy đánh giá trọng số theo nhiễu (VCE) và khóa hướng cho bài toán pose-only so với một ảnh golden, nhìn chính diện, có GT độc lập.
- **Chưa thấy công trình nào** đo **đường chịu lệch của phát hiện thay đổi tách riêng tịnh tiến và quay** trên tranh với điều kiện bề mặt (mờ/bóng/gồ/khung), rồi dùng nó để quyết định trục nào cần cơ khí. (Kiểm tra tính mới chi tiết ở R3 §2; giới hạn: tìm bằng vài truy vấn, có thể bỏ sót.)

## 3. Ghi chú dùng cho paper
- Bài Li 2022 nói lệch quay 0,1–0,5° đã làm hỏng FGCD. Với vật phẳng, H2 dự đoán quay quanh tâm chiếu được homography bù gần hết. Hai điều không mâu thuẫn: cảnh của Li là 3D và quay của robot không quanh tâm chiếu. Đây là điểm thảo luận tốt, nhưng **chỉ viết khi E3 có số**.
- Hartley & Zisserman là trích dẫn chuẩn cho hai công thức homography; phải mở sách/DOI trước khi trích.
