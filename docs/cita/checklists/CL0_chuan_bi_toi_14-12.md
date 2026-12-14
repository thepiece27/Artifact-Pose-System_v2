# CL0 – Chuẩn bị (tối 14/12, trước khi dựng lại)

> Hướng dẫn chi tiết: `setup/SETUP_TU_DAU.md`. Đánh dấu [x] khi xong; ghi tên người làm.

## Mua và chuẩn bị

- [ ] Thẻ microSD ≥ 128 GB, A2/U3, hàng chính hãng (thêm 1 thẻ dự phòng); có đầu đọc thẻ.
- [ ] Ổ ngoài để sao lưu dữ liệu; laptop còn trống ≥ 150 GB [GĐ].
- [ ] Nguồn Pi 5 V – 3 A chính hãng.
- [ ] Nguồn tổ ong 20 V: cực AC đã có nắp hoặc hộp che.
- [ ] Dụng cụ:
  - [ ] thước kẹp, thước thẳng, thước dây;
  - [ ] đồng hồ vạn năng;
  - [ ] tua vít, dây rút, keo, băng dính, bút kim.
- [ ] 1 đèn bàn cho L1 (chiếu xiên).
- [ ] 2 khung ảnh sâu ~20 mm, **không kính** (cho bản framed).
- [ ] Vật tư tạo hư hại cho D (dao rọc, giấy nhám, vết ố…) + sổ nhật ký hư hại.
- [ ] Sổ nhật ký rig (giấy): ngày, giờ, người làm, commit/tag, đèn, ghi chú.

## In ấn (100% tỉ lệ, tắt "fit to page")

- [ ] Tấm mốc dùng chung:
  - [ ] Diamond (DICT_4X4_50, ô 40 mm, marker 25 mm, ID 10/20/30/40);
  - [ ] bảng GT (DICT_5X5_100, 5×7 ô 30 mm, marker 22 mm; hoặc A4 7×10 ô 25 mm);
  - [ ] cả hai dán lên **tấm cứng phẳng** (thay cho bìa carton, R5-A2).
- [ ] Đo cạnh ô bằng thước kẹp (≥ 3 ô) → ghi: Diamond ___ mm; bảng ___ mm.
- [ ] Kiểm phẳng: khe hở dưới thước thẳng ≤ 0,5 mm.
- [ ] Bản in tranh (tranh thuộc phạm vi công cộng), dán phẳng lên formex:
  - [ ] P000 (E0);
  - [ ] 4 tranh mờ cho E1 (kết cấu cao / vừa / thấp / nhiều mảng phẳng);
  - [ ] 8 bản E3:
    - [ ] matte ×3 (1 val + 2 test);
    - [ ] glossy ×3 (1 val + 2 test);
    - [ ] framed ×2 (1 val + 1 test).
- [ ] Dán nhãn mã bản in (P000, E1-1…4, E3-…) ở mặt sau.

## Phần mềm và tài khoản

- [ ] Laptop đã có: Python 3.11, Git (kèm Git Bash), Raspberry Pi Imager bản mới nhất.
- [ ] Áp bản vá tài liệu vào repo trên laptop; `pytest -q` → 170 passed, 1 skipped (SETUP §6.1).
- [ ] **Bảo mật:**
  - [ ] đổi mật khẩu/khóa: MQTT, DB, `AUTH_SECRET_KEY`, khóa thiết bị;
  - [ ] cân nhắc chuyển repo sang private;
  - [ ] lưu mật khẩu mới ở chỗ riêng của nhóm, **không** ghi vào repo.
- [ ] Gửi email cita@vku.udn.vn hỏi hình thức review (ẩn danh hay không).
- [ ] Chọn nơi chạy agent sửa code (`agent/HUONG_DAN_AGENT.md`); mở phiên agent tối nay hoặc sáng 15/12.

## Phân vai ngày 15/12

- [ ] Ghi tên vào từng vai:
  - R (rig) ____;
  - D (in ấn, hư hại, nhãn) ____;
  - P (pose, phân tích, duyệt cổng) ____;
  - A (AI) ____;
  - W (viết) ____.
- [ ] R đọc trước SETUP §1–§5. P đọc SETUP §6–§7, CL4 và CL6.
- [ ] **Không** tháo hay cài gì trước khi đã chụp ảnh hiện trạng (SETUP §1).
