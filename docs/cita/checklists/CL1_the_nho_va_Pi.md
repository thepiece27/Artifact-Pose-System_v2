# CL1 – Thẻ nhớ, hệ điều hành, phần mềm Pi (sáng 15/12)

> Chi tiết: `setup/SETUP_TU_DAU.md` §4–§5. Người làm: R. Thời gian [GĐ]: 1,5 giờ.

## Thẻ nhớ

- [ ] Thẻ cũ đã cất riêng (hoặc đã sao lưu toàn bộ thẻ) — **không ghi đè**.
- [ ] Thẻ mới ≥ 128 GB.
- [ ] Imager:
  - [ ] Device = Raspberry Pi 4;
  - [ ] OS = **Raspberry Pi OS (Legacy, 64-bit)** (Bookworm);
  - [ ] Storage = đúng thẻ mới.
- [ ] Tùy chỉnh:
  - [ ] hostname `cita-rig`;
  - [ ] user `cita` + mật khẩu mạnh;
  - [ ] Wi-Fi, quốc gia VN;
  - [ ] múi giờ `Asia/Ho_Chi_Minh`;
  - [ ] bật SSH.
- [ ] Ghi thẻ và verify thành công.

## Khởi động lần đầu

- [ ] SSH vào được bằng `ssh cita@cita-rig.local` (hoặc IP: ____________).
- [ ] Kiểm phiên bản:
  - [ ] `VERSION_CODENAME=bookworm`;
  - [ ] `python3 --version` = 3.11.x;
  - [ ] `uname -m` = `aarch64`.
- [ ] `sudo apt update && sudo apt full-upgrade -y`, rồi reboot.
- [ ] `timedatectl`: đồng hồ đã đồng bộ (nếu không, đặt giờ tay và ghi chú).
- [ ] Bật I2C (`raspi-config nonint do_i2c 0`), rồi reboot. (16/12: không còn bắt buộc – đã tháo HAT, PLAN §14)

## Phần mềm

- [ ] Đã cài các gói apt theo SETUP §5.1.
- [ ] Repo:
  - [ ] clone xong;
  - [ ] `git checkout cita-exp-v1.2`;
  - [ ] `git log -1` = `61b14e3`.
  - (16/12: bỏ – Pi cập nhật lên commit của `RUNBOOK_v2` §1 bằng git bundle; xem PLAN §14)
- [ ] Môi trường Python:
  - [ ] tạo venv `~/venvs/cita` với `--system-site-packages`;
  - [ ] cài `adafruit-circuitpython-servokit==1.3.24` và `paho-mqtt==2.2.0`.
- [ ] Dòng lệnh kiểm import (SETUP §5.3) chạy được, và `numpy.__file__` nằm trong `/usr/lib/python3/dist-packages`.
- [ ] **Không** dùng pip cài numpy hay opencv.
- [ ] Camera: `rpicam-hello --list-cameras` thấy `imx708`; `rpicam-still` cho ra ảnh 3840×2160.
- [ ] I2C: `i2cdetect -y 1` thấy `40`. (16/12: không còn bắt buộc – PLAN §14)
- [ ] Ghi vào nhật ký rig: phiên bản HĐH, Python, commit, IP.
