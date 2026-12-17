# CL3 – Kiểm tra tích hợp (cổng G-H1, trưa 15/12; bản rút gọn khi cập nhật Pi 16/12 và 18/12)

> Chi tiết: `setup/SETUP_TU_DAU.md` §6–§7, §9. Người làm: P + R.

## Laptop

- [ ] Bản vá tài liệu đã áp; venv Python 3.11; `pytest -q` → 170 passed, 1 skipped.
- [ ] SSH không cần mật khẩu: `ssh cita@cita-rig.local hostname`.

## Trên Pi (thư mục `embed`, `PY=~/venvs/cita/bin/python`)

- [ ] 1. `--dry-run burst --n 3` chạy xong và có `manifest.json`.
- [ ] 2. `--i-know-hardware-moves burst --n 2`: có ảnh thật; servo về home (trước khi khóa servo). (16/12: bỏ – xem PLAN §14) Dùng `--servo-disabled`; không có servo.
- [ ] 3. Dung lượng thật: ___ MB/ảnh PNG → thẻ còn trống ___ GB, chứa được khoảng ___ ảnh.
- [ ] 4. Bật 20 V. Đặt bàn trượt ở vạch. Chạy `grid --x 0,5 --z 0 --pan 0 --tilt 0 --frames 1 --golden-frames 1 --return-home` (16/12: thay bằng `--servo-disabled grid --x 0,5 --z 0 --frames 1 --golden-frames 1` – PLAN §14):
  - [ ] bàn trượt đi 5 mm (đo bằng thước: ___ mm) rồi quay về vạch;
  - [ ] đã dán nhãn "+X".
- [ ] 5. Làm tương tự cho Z: đi ___ mm rồi về vạch; đã dán nhãn "+Z".
- [ ] 6. Chép phiên `SMOKE` về laptop (scp/rsync); mở được ảnh.
- [ ] 7. Kiểm tham số hiệu chuẩn (SETUP §7 bước 7):
  - [ ] `reproj_rms_px` trung bình = ___ px (đạt khi ≤ 1 px);
  - [ ] nếu không đạt → **dừng, báo P**.
- [ ] 8. Ghi vào nhật ký rig: commit, MB/ảnh, chiều +X/+Z, rms → **G-H1 đạt** (giờ: ____).

## Bản rút gọn khi cập nhật code trên Pi (16/12: `cita-capture-v1.4`; 18/12: `cita-exp-v1.4`)

- [ ] Chỉ cập nhật **giữa** các phiên. Ghi tag mới vào nhật ký rig.
- [ ] `git checkout <tag>`; `pip install -r embed/requirements-pi.txt`.
- [ ] `--dry-run --servo-disabled grid --x -10,0,10 --z 0` → log có 0 lệnh servo.
- [ ] Bàn trượt ở vạch:
  - [ ] `jog --x 5` rồi `jog --x -5` → bàn trượt về đúng vạch;
  - [ ] làm tương tự cho Z.
- [ ] `--x-range-mm -60,130` + lệnh vượt giới hạn → bị chặn, thoát với mã khác 0.
- [ ] `manual --frames 2 --yes` → chụp đủ 2 khung, manifest có `role: manual`.
- [ ] Từ đây có thể tháo HAT (tùy chọn); luôn chạy kèm `--servo-disabled`. (16/12: HAT đã tháo; bản rút gọn này = `RUNBOOK_v2` §1.1 A, thêm `rpicam-hello -t 2000` – PLAN §14)
