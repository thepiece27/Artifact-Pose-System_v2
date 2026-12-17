# CL7 – Đóng băng dữ liệu, kết quả và nộp bài (19/12 → 29/12)

> Quy trình: `PLAN_v2.1.md` §7. Sau K12 dùng thêm `FREEZE_PROTOCOL.md`. Tag do P tạo.

## Dữ liệu (tối 19/12)

- [ ] Mọi phiên E0–E3 đã chép về laptop; sha256 đã kiểm; ổ ngoài đã có bản sao.
- [ ] `freeze_data.py` → `DATA_MANIFEST.json`.
  - [ ] `--verify` đạt;
  - [ ] danh sách `excluded` có lý do cho từng phiên.
- [ ] Tag **`cita-data-v1`**. Tag chỉ chứa manifest, không chứa ảnh.

## Ngưỡng và đánh giá (20/12)

- [ ] `calibrate_thresholds` chạy **chỉ trên val**.
- [ ] Tag **`cita-thresholds-v2.1`**.
- [ ] Chạy test E3 **đúng một lần**.
- [ ] Đánh giá E1 và E2 bằng tham số đã khóa ở `cita-params-v2.1`.
- [ ] Gói `AIInputPackage` của test chỉ giao cho thành viên AI **sau khi** mô hình AI đã đóng băng (có tag hoặc sha256 của file `.pt`).

## Kết quả (21/12)

- [ ] Mỗi thí nghiệm chạy bằng một lệnh. Log có commit, `profile_hash`, seed.
- [ ] Bảng và hình chỉ sinh bằng `make_tables` / `make_figures`. **Không gõ số bằng tay.**
- [ ] `freeze_results.py` → `RESULTS_MANIFEST.json`; `--verify` đạt.
- [ ] Tag **`cita-results-v1`**.
- [ ] Mọi sửa đổi sau tag → `cita-results-v1.N`, kèm lý do trong CHANGELOG.

## Bài viết (22/12 → 29/12)

- [ ] **Nhóm tự viết.** CITA coi văn bản do LLM tạo là đạo văn; tài liệu của agent chỉ là kế hoạch và ghi chú.
- [ ] Mọi con số trong bài truy được về một file trong `results/`.
- [ ] Báo cáo cả kết quả bất lợi, theo bảng "nếu X thì Y" ở PLAN §6.3.
- [ ] Limitations có đủ:
  - quay bán tổng hợp + cặp E2;
  - gồ chỉ lập luận bằng mô hình;
  - tính toán chạy trên máy phân tích;
  - yêu cầu về marker và mặt đỡ;
  - một rig, một phòng.
- [ ] Tài liệu tham khảo: mỗi mục có DOI hoặc link mở được, đã đối chiếu.
  - [ ] M2 và PN ghi "our reimplementation";
  - [ ] không chép hình hay văn từ bài Hung.
- [ ] Hình ảnh: chỉ tranh thuộc phạm vi công cộng; không có dữ liệu cá nhân.
- [ ] Mẫu Springer LNCS; **10–12 trang**. CITA loại ngay nếu sai định dạng.
- [ ] Kiểm trùng lặp < 15% [MT]. CITA loại nếu > 20%.
- [ ] Ẩn danh theo câu trả lời của ban tổ chức. Nếu review ẩn danh: không link repo, không lời cảm ơn, không tự trích dẫn lộ danh tính.
- [ ] Giảng viên hướng dẫn đã duyệt.
- [ ] Nộp qua EasyChair `cita2027` **trước 29/12**; hạn chót của hội nghị là 31/12/2026. Lưu email xác nhận.
