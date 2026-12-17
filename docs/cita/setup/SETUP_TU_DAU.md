# SETUP TỪ ĐẦU – phần cứng, nguồn, thẻ nhớ, Pi, laptop (cho ngày 15/12/2026)

> **Dùng cùng các danh sách kiểm:** `checklists/CL0` (tối 14/12), `CL1` (thẻ nhớ + Pi), `CL2` (phần cứng + nguồn), `CL3` (kiểm tra tích hợp).
>
> **Phạm vi:**
> - Gồm những gì cần cho **thực nghiệm E0–E3**.
> - Server Docker, app Flutter và agent MQTT là **tùy chọn** (§8), chỉ dùng cho demo hệ thống.
>
> **Nguồn thông tin:**
> - code `embed/` ở `cita-exp-v1.2`;
> - `DEPLOY_INSTRUCTION.md`, `SYSTEM_INSTRUCTION.md`;
> - báo cáo PBL5 (Bảng 2.1, 2.2);
> - trang tải Raspberry Pi OS và PyPI (cả hai mở ngày 14/12/2026).
>
> **Ký hiệu:**
> - ⚠ = an toàn hoặc tính đúng của dữ liệu, không được bỏ qua;
> - [kiểm] = phải đo hoặc xác nhận tại chỗ, tài liệu không có;
> - [GĐ] = ước tính.

---

## 0. Tổng quan

```
 Rig: 2 slider X/Z + camera cố định trên xe trượt (16/12: đã tháo pan-tilt – PLAN §14)
   │  CSI (camera)   GPIO 17/27/22/23 → 2× TB6600   (I2C/PCA9685: bỏ – PLAN §14)
   ▼
 Raspberry Pi 4B (Raspberry Pi OS Legacy 64-bit, Python 3.11)
   │  chạy embed/tools/capture_session.py (không cần server)
   │  Wi-Fi / LAN, SSH
   ▼
 Laptop (Python 3.11): phân tích (server/tools/experiments), SSH/scp, sao lưu
   (tùy chọn: Docker server + MQTT + app, §8)
```

**Thứ tự sáng 15/12 [GĐ]:**

| Bước | Việc | Thời gian | Người làm |
|---|---|---|---|
| 1 | Chụp ảnh hiện trạng, giữ lại thẻ nhớ cũ | 15 phút | R |
| 2 | Ghi thẻ nhớ + cài HĐH | 45 phút | R |
| 3 | Lắp phần cứng + nguồn (song song với bước 2) | 45 phút | R, D |
| 4 | Cài phần mềm trên Pi | 45 phút | R |
| 5 | Chuẩn bị laptop (song song) | 30 phút | P |
| 6 | Kiểm tra tích hợp | 30 phút | P, R |

- Đạt bước 6 = cổng **G-H1**, cần xong trước trưa.
- Buổi chiều: chạy E0 theo `CL4`.

---

## 1. Trước khi tháo hoặc cài

- ⚠ **Chụp ảnh trước khi tháo:**
  - dây nối Pi – TB6600 – HAT;
  - **DIP switch của 2 TB6600**;
  - vị trí camera và pan-tilt;
  - nhãn motor, nhãn nguồn.
- ⚠ **Thẻ nhớ cũ: không ghi đè.** Dùng thẻ mới (§4.1) và cất thẻ cũ làm bản dự phòng.
- **Nếu buộc phải dùng lại thẻ cũ:**
  - sao lưu toàn bộ thẻ trước:
    - Windows: Win32 Disk Imager, chọn "Read";
    - Linux: `sudo dd if=/dev/sdX of=pbl5_backup.img bs=4M status=progress`;
  - chép riêng thư mục `…/embed/device_agent/data/`.
- **Tham số hiệu chuẩn:** đã nằm trong repo tại `server/data/camera_params/camera_params_lens_1.5.yaml`, không cần lấy từ thẻ cũ.

---

## 2. Cơ khí

### 2.1 Slider và camera

- Hai slider:
  - hành trình 200 mm mỗi trục (PBL5);
  - **X** song song mặt tranh, **Z** vuông góc mặt tranh.
- [kiểm] Đo hành trình thật L_x, L_z bằng thước; ghi vào nhật ký rig.
- Siết ốc khớp nối motor–vít me và ốc chân đế; không để rơ.
- Cáp CSI:
  - cắm đúng mặt tiếp điểm, không gập gắt;
  - đủ dài cho toàn hành trình X/Z: tắt nguồn rồi kéo bàn trượt hết hành trình bằng tay để thử.

### 2.2 Pan-tilt (trước và sau E0.7) (16/12: bỏ – xem PLAN §14)

- 16/12: đã tháo hẳn Pan-Tilt HAT và 2 servo; camera bắt vít cố định lên xe trượt, nhìn thẳng tranh. Toàn bộ mục này không còn áp dụng.

- **Trước E0.7:** để nguyên, servo hoạt động bình thường (E0.7 đo chính servo).
- **Sau E0.7:**
  1. đưa camera về góc nhìn thẳng tranh (home trong code: 110° / 35°);
  2. khóa cơ khí bằng keo, ốc, dây rút hoặc nêm;
  3. vạch dấu bằng bút qua khe để phát hiện xê dịch;
  4. chụp ảnh;
  5. **rút dây 2 servo** khỏi HAT (kênh 0 = pan, kênh 1 = tilt).
- ⚠ **Giữ HAT/PCA9685 trên I2C.** Code v1.2 khởi tạo `ServoKit` và dừng chương trình nếu không thấy bo (R5-A4). Chỉ tháo HAT khi Pi đã chạy `cita-capture-v1.4` với `--servo-disabled`.

### 2.3 Tấm tranh, Diamond, bảng GT (R5-A2)

- **In marker:** Diamond và bảng GT in **đúng 100% tỉ lệ** (tắt "fit to page") trên giấy mờ, rồi dán lên tấm phẳng cứng: formex/foam ≥ 5 mm, mica hoặc kính.
  - Diamond: `DICT_4X4_50`, ô 40 mm, marker 25 mm, ID 10/20/30/40.
  - Bảng GT (mặc định code): `DICT_5X5_100`, 5×7 ô 30 mm, marker 22 mm.
  - Nếu in bảng A4 7×10 ô 25 mm thì phải sửa profile `BoardSection`.
- ⚠ **Đo cạnh ô** bằng thước kẹp: đo ≥ 3 ô, lấy trung bình; ghi vào nhật ký rig và profile.
- **Kiểm phẳng:** đặt thước thẳng chéo hai đường; khe hở ≤ 0,5 mm [MT].
- **Cách khuyến nghị: dùng chung một "tấm mốc".**
  - Tấm mốc = Diamond + bảng GT trên **một** tấm cứng, đo và kiểm phẳng một lần.
  - Bắt vít hoặc kẹp tấm mốc **cố định vào giá**, đặt cạnh vùng tranh.
  - Bản in (E1/E3) đặt vào chỗ có chặn góc trên cùng giá; không chạm vào giá trong suốt phiên.
  - Ưu điểm: in 1 bộ thay vì 13 bộ, phẳng hơn, đo một lần.
  - Cách thay thế: dán cả ba (bản in + Diamond + bảng GT) lên cùng một tấm formex cho từng bản in.
- **Vùng nhìn:**
  - bản in, Diamond và bảng GT không được che nhau;
  - cả ba phải nằm trọn trong khung hình ở mọi vị trí lưới. Khi X đi ±40 mm, ảnh trôi khoảng ±180 px [MH].
  - Lệch 0 ở đầu và cuối mỗi phiên giúp phát hiện trôi giữa bản in và tấm mốc.
- **Giá tranh:**
  - cố định chân giá bằng băng dính và vạch;
  - dán chặn góc cho tấm tranh trên giá;
  - trong E3, **không tháo tấm** suốt S0 → S2.

### 2.4 Vạch xuất phát slider (R5-A1) ⚠

- **Cơ chế:** không có công tắc hành trình; gốc tọa độ là vị trí bàn trượt **lúc chương trình khởi động**.
- **Vạch X:**
  - cách đầu (−) khoảng 60–70 mm, sao cho phía (+) còn ≥ 130 mm;
  - lý do: stereo đi +100 mm, lưới E1 đi tới ±40 mm.
- **Vạch Z:** ở giữa ray.
- **Chiều (+) của mỗi trục:** xác định ở bước kiểm tra (§7, bước 4–5), sau đó dán nhãn "+X", "+Z" lên ray.
- **Cách đánh dấu:** băng dính + bút kim. Ghi khoảng cách từ vạch tới hai đầu ray vào nhật ký.
- **Đưa bàn trượt về vạch:**
  - trước khi có lệnh `jog`: tắt nguồn 20 V → xoay khớp nối bằng tay → bật lại;
  - từ `cita-capture-v1.4`: dùng `capture_session jog`.
- ⚠ **Với code v1.2, mọi lệnh `grid` phải có `--pan 0 --tilt 0 --return-home`** (R5-A1b). (16/12: bỏ – xem PLAN §14) Mọi lệnh dùng `cita-capture-v1.4` với `--servo-disabled`.
  - Mặc định của `grid` là `--pan -4,0,4`.
  - Không có `--return-home` thì bàn trượt không quay về vạch sau khi chạy.

### 2.5 Đèn

- **L0:** đèn phòng.
- **L1:** L0 + một đèn bàn chiếu xiên khoảng 45°.
  - Vạch vị trí chân đèn và hướng chiếu.
  - **Không di chuyển** đèn trong suốt E2/E3; chụp ảnh vị trí đèn.
- Che ánh sáng ngoài (rèm), vì ánh sáng ban ngày thay đổi theo giờ.

### 2.6 Mặt bàn cho E2

- Dán 2 góc chữ L bằng băng dính để định vị đế rig.
- Chụp ảnh vị trí rig lúc chụp golden.

---

## 3. Điện và nguồn ⚠

### 3.1 Linh kiện (PBL5 Bảng 2.1)

| Linh kiện | Thông số | Nguồn cấp |
|---|---|---|
| Raspberry Pi 4B **4 GB** (16/12) | GPIO 40 chân | **Nguồn riêng 5 V – 3 A** (USB-C) |
| Pi Camera Module 3 (IMX708) | CSI | Từ Pi |
| Pan-Tilt HAT (PCA9685, I2C 0x40, 16 kênh) (16/12: bỏ – xem PLAN §14) | 2 servo MG90S | đã tháo |
| 2 động cơ bước + 2 driver TB6600 | 9–42 VDC, ≤ 4 A | **Nguồn tổ ong 20 V – 10 A** |

### 3.2 Bảng nối dây (PBL5 Bảng 2.2 + `SliderConfig` trong code)

| Từ | Tới (chân Pi, đánh số BCM) | Chân vật lý trên header |
|---|---|---|
| TB6600-X PUL+ | GPIO17 | 11 |
| TB6600-X DIR+ | GPIO27 | 13 |
| TB6600-Z PUL+ | GPIO22 | 15 |
| TB6600-Z DIR+ | GPIO23 | 16 |
| PUL− và DIR− của cả 2 TB6600 | GND chung | 14 (hoặc 6, 9, 20, 25) |
| ENA± của TB6600 | Không nối: driver luôn bật, motor luôn giữ lực | — |
| HAT SDA / SCL (16/12: bỏ – xem PLAN §14) | GPIO2 / GPIO3 | 3 / 5 |
| Dây motor 1A, 1B, 2A, 2B | TB6600 A+, A−, B+, B− | — |
| TB6600 VCC / GND | Nguồn 20 V (+) / (−) | — |

- Quy ước theo PBL5: slider A = trục X, slider B = trục Z. [kiểm] Dán nhãn lên dây.
- Số chân GPIO cố định trong code (`SliderConfig`). Không tự đổi chân.

### 3.3 Driver TB6600

- **Vi bước = 32.**
  - Lấy từ code: `microstep: int = 32` và 800 bước/mm.
  - Suy ra: 6400 bước/vòng, tức vít me 8 mm/vòng. [kiểm] ở E0.4: ra lệnh 10 mm, đo được 10 mm.
  - Gạt DIP theo bảng in trên vỏ driver.
- **Dòng:** giữ đúng như PBL5 (xem ảnh DIP chụp ở §1); không tự tăng.

### 3.4 Thứ tự bật và tắt ⚠

- **Bật:**
  1. kiểm dây theo §3.2 và §3.6;
  2. cắm nguồn Pi, chờ khởi động xong;
  3. chưa chạy lệnh di chuyển nào;
  4. bật nguồn 20 V;
  5. kiểm đèn trên driver;
  6. chạy lệnh thử nhỏ (§7).
- **Tắt:**
  1. dừng chương trình;
  2. tắt nguồn 20 V;
  3. chạy `sudo shutdown -h now`;
  4. chờ đèn LED xanh trên Pi tắt hẳn;
  5. rút nguồn Pi.
- **Không bao giờ được:**
  - cắm hoặc rút dây motor hay dây tín hiệu khi nguồn 20 V đang bật;
  - đưa 20 V vào bất kỳ chân nào của Pi;
  - để hở cực AC của nguồn tổ ong; phải có nắp hoặc hộp che;
  - để motor hay driver nóng tới mức không giữ tay được; nếu nóng, giảm dòng xuống 1 nấc.

### 3.5 Servo và HAT (16/12: bỏ – xem PLAN §14)

- [kiểm] HAT lấy 5 V từ đâu.
  - Nếu lấy từ Pi: chạy `vcgencmd get_throttled` trước và sau E0.7.
  - Kết quả khác `throttled=0x0` nghĩa là bị sụt áp. Ghi vào nhật ký; đây là bằng chứng phụ cho quyết định D1.
- Sau khi khóa: rút dây servo, **giữ HAT** (§2.2).

### 3.6 Kiểm điện trước lần bật đầu tiên

- Dùng đồng hồ vạn năng:
  - đo đúng 20 V và đúng cực tại TB6600;
  - kiểm không chập (+) với (−);
  - kiểm mass chung giữa Pi và TB6600 có thông mạch.

---

## 4. Thẻ nhớ và hệ điều hành (R5-A3)

### 4.1 Chọn thẻ và hệ điều hành

- **Thẻ:** ≥ 128 GB, A2/U3, hàng chính hãng (R5-A5).
- **Hệ điều hành:** chọn **Raspberry Pi OS (Legacy, 64-bit)**.
  - Dựa trên Bookworm (Debian 12), Python 3.11, bản dựng 10/12/2026.
  - ⚠ **Không** chọn bản mặc định của Imager: bản đó là Trixie, Python 3.13, khác với Python 3.11 mà dự án chốt.

### 4.2 Ghi thẻ bằng Raspberry Pi Imager (bản mới nhất)

1. **Device:** Raspberry Pi 4.
2. **OS:** Raspberry Pi OS (other) → **Raspberry Pi OS (Legacy, 64-bit)**.
3. **Storage:** chọn thẻ mới. Kiểm kỹ đúng ổ đĩa.
4. **Tùy chỉnh:**
   - hostname `cita-rig`;
   - user `cita` + mật khẩu mạnh, lưu ở chỗ lưu mật khẩu của nhóm, **không** ghi vào repo;
   - Wi-Fi: SSID, mật khẩu, quốc gia VN;
   - múi giờ `Asia/Ho_Chi_Minh`;
   - bật SSH (dùng khóa công khai của laptop nếu đã có, hoặc mật khẩu).
5. Ghi thẻ và chọn kiểm lại (verify).

### 4.3 Khởi động lần đầu

```bash
ssh cita@cita-rig.local            # Windows 10/11 có sẵn ssh trong PowerShell
grep CODENAME /etc/os-release      # VERSION_CODENAME=bookworm
python3 --version                  # Python 3.11.x
uname -m                           # aarch64
sudo apt update && sudo apt full-upgrade -y && sudo reboot
```

- Nếu `cita-rig.local` không phân giải: xem IP của Pi trên router hoặc hotspot.
- **Giờ hệ thống:** chạy `timedatectl`, cần thấy `System clock synchronized: yes` (phải có Internet).
  - Không có Internet: đặt tay bằng `sudo date -s "2026-12-15 08:00:00"` và ghi chú vào nhật ký rig.

### 4.4 Bật giao tiếp phần cứng

```bash
sudo raspi-config nonint do_i2c 0  # 0 = bật I2C
sudo raspi-config nonint do_vnc 0  # tùy chọn: xem màn hình từ xa
sudo reboot
```

- Camera Module 3 được Bookworm tự nhận (`camera_auto_detect=1` trong `/boot/firmware/config.txt`).

---

## 5. Phần mềm trên Pi

### 5.1 Gói hệ thống (apt)

```bash
sudo apt install -y git rsync tmux i2c-tools build-essential python3-dev python3-venv \
  python3-picamera2 python3-numpy python3-opencv python3-rpi.gpio python3-yaml python3-requests
```

### 5.2 Mã nguồn

```bash
cd ~
git clone https://github.com/thepiece27/Artifact-Pose-System_v2.git
cd Artifact-Pose-System_v2
git checkout cita-exp-v1.2          # bản dùng cho E0 ngày 15/12
git log -1 --oneline                # phải là 61b14e3
```

- Nếu repo đã chuyển sang private: dùng token chỉ đọc của GitHub, hoặc chép bằng `git bundle` (§9).

### 5.3 Môi trường Python

```bash
python3 -m venv --system-site-packages ~/venvs/cita
~/venvs/cita/bin/pip install adafruit-circuitpython-servokit==1.3.24 paho-mqtt==2.2.0
~/venvs/cita/bin/python -c "import numpy, cv2, picamera2, RPi.GPIO, adafruit_servokit, paho.mqtt.client; print(numpy.__version__, numpy.__file__); print(cv2.__version__)"
```

- ⚠ **Không** `pip install numpy` hay `opencv-python` trên Pi. Các gói này cài bằng apt để khớp với picamera2.
- **Kiểm:** `numpy.__file__` phải nằm trong `/usr/lib/python3/dist-packages`.
  - Nếu lại nằm trong `~/venvs/cita`: chạy `~/venvs/cita/bin/pip uninstall -y numpy`.
- **paho-mqtt ghim bản 2.2.0:** đã thử, kiểu gọi `Client(client_id=…)` của code chạy được, chỉ có cảnh báo deprecated.
- **Sau giai đoạn C1** thì cài bằng `pip install -r embed/requirements-pi.txt`.

### 5.4 Camera

```bash
rpicam-hello --list-cameras                        # phải thấy imx708
rpicam-still -o ~/test.jpg --width 3840 --height 2160 -t 2000
```

### 5.5 I2C (16/12: bỏ – xem PLAN §14)

Không còn bắt buộc: không có PCA9685 trên I2C.

```bash
i2cdetect -y 1                                     # phải thấy 40 (PCA9685)
```

### 5.6 Tệp `.env`

- Tệp này chỉ cần cho agent MQTT (§8). `capture_session` **không** cần.
- `embed/device_agent/.env` hiện đang bị git theo dõi và chứa giá trị cũ. **Không commit thay đổi** của tệp này.
- Khi giai đoạn C1/S2 bỏ theo dõi tệp, lần `git pull` hoặc `git checkout` sau đó sẽ **xóa** tệp khỏi thư mục làm việc. Vì vậy:
  - sao lưu trước: `cp embed/device_agent/.env ~/env_backup_device_agent`;
  - chép lại sau khi cập nhật.
- Tên các biến môi trường: xem `DEPLOY_INSTRUCTION.md` §8.

---

## 6. Laptop (máy phân tích)

> Trên Windows, lệnh kiểu bash (`<<'EOF'`, `sha256sum`, `rsync`) chạy trong **Git Bash** (đi kèm Git for Windows) hoặc **WSL**. Dòng nào ghi "Windows PowerShell" thì chạy trong PowerShell.

### 6.1 Python 3.11 và repo

```bash
git clone https://github.com/thepiece27/Artifact-Pose-System_v2.git
cd Artifact-Pose-System_v2
git checkout -b cita/research-v2 cita-exp-v1.2
git am -k cita-docs-v2.1.patch      # bản vá tài liệu gửi kèm (đã gồm cả bản vá v2)
# Windows:  py -3.11 -m venv .venv ; .venv\Scripts\activate
# Linux:    python3.11 -m venv .venv ; source .venv/bin/activate
pip install -r server/requirements-lock.txt -r server/requirements-dev.txt
cd server && pytest -q              # kỳ vọng: 170 passed, 1 skipped
```

### 6.2 SSH tới Pi (không phải nhập mật khẩu)

```bash
ssh-keygen -t ed25519               # nếu laptop chưa có khóa
# Windows PowerShell:
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh cita@cita-rig.local "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
# Linux/WSL:
ssh-copy-id cita@cita-rig.local
ssh cita@cita-rig.local hostname    # đạt khi không bị hỏi mật khẩu
```

### 6.3 Chép dữ liệu từ Pi về laptop

```bash
# Windows (PowerShell, scp có sẵn) hoặc Linux:
scp -r cita@cita-rig.local:~/Artifact-Pose-System_v2/embed/device_agent/data/sessions/E0.4 server/data/sessions/
# Linux/WSL (khuyến nghị, chỉ chép phần mới):
rsync -av --ignore-existing cita@cita-rig.local:~/Artifact-Pose-System_v2/embed/device_agent/data/sessions/ server/data/sessions/
```

- `server/data/` đã nằm trong `.gitignore`. Không commit ảnh.

### 6.4 Kiểm toàn vẹn và sao lưu (R5-A5) ⚠

- Laptop cần còn trống ≥ 150 GB [GĐ]; có thêm một ổ ngoài để sao lưu.
- Mỗi tối:

```bash
# Trên Pi: lập danh sách sha256
cd ~/Artifact-Pose-System_v2/embed/device_agent/data/sessions && find . -type f -print0 | xargs -0 sha256sum > ~/sums_$(date +%F).txt
# Trên laptop (Linux/WSL, hoặc Git Bash trên Windows): chép danh sách về rồi kiểm
cd server/data/sessions && sha256sum -c ~/sums_2026-12-15.txt | grep -v ': OK$'   # không in ra dòng nào = đạt
```

- **Chỉ xóa trên Pi khi** dữ liệu đã có đủ 2 bản (laptop + ổ ngoài) và kiểm sha256 đạt.
- [kiểm] Ở bước smoke test (§7, bước 3), ghi lại dung lượng thật của mỗi ảnh để tính sức chứa của thẻ.

---

## 7. Kiểm tra tích hợp (smoke test)

Chạy trên Pi, trong thư mục `embed`:

```bash
cd ~/Artifact-Pose-System_v2/embed
PY=~/venvs/cita/bin/python
# 1. Chạy giả, không động phần cứng
$PY tools/capture_session.py --exp SMOKE --dry-run burst --n 3
# 2. Chụp ảnh thật (trước khi khóa servo: servo sẽ về home)
$PY tools/capture_session.py --exp SMOKE --i-know-hardware-moves burst --n 2
# 3. Ghi lại dung lượng mỗi ảnh (MB/ảnh) vào nhật ký
ls -lh device_agent/data/sessions/SMOKE/*/
# 4. Bật 20 V. Đặt bàn trượt X ở vạch. Thử trục X: tới +5 mm rồi về; quan sát chiều chạy, dán nhãn "+X"
$PY tools/capture_session.py --exp SMOKE --i-know-hardware-moves grid --x 0,5 --z 0 --pan 0 --tilt 0 --frames 1 --golden-frames 1 --return-home
# 5. Thử trục Z tương tự; dán nhãn "+Z"
$PY tools/capture_session.py --exp SMOKE --i-know-hardware-moves grid --x 0 --z 0,5 --pan 0 --tilt 0 --frames 1 --golden-frames 1 --return-home
```

6. Chép phiên `SMOKE` về laptop (§6.3) và mở một ảnh PNG để xem.
7. Trên laptop, kiểm nhanh tham số hiệu chuẩn (E0.1). Chụp bảng GT ở 3 vị trí (`burst --n 1` sau mỗi lần dời tấm), chép về, rồi chạy trong `server/`:

```bash
python - <<'EOF'
import glob, cv2
from app.modules.artifact_pose.common import load_camera_params
from app.modules.ground_truth.reference_board import detect_reference_board, BoardSpec
K, D = load_camera_params()          # camera_params_lens_1.5.yaml
spec = BoardSpec()                   # 5x7, ô 30 mm; nếu đo được cạnh khác thì BoardSpec(square_mm=..., marker_mm=...)
for f in sorted(glob.glob("data/sessions/SMOKE/*/*.png")):
    r = detect_reference_board(cv2.imread(f), K, D, spec)
    print(f[-40:], r["ok"], r["n_corners"], r["reproj_rms_px"])
EOF
```

   - **Đạt:** `reproj_rms_px` trung bình ≤ 1 px [MT].
   - **Không đạt:** báo P. Cần hiệu chuẩn lại trước mọi thí nghiệm.
8. Bước 1–7 đạt hết = **cổng G-H1**. Ghi vào nhật ký rig: commit đang chạy, MB/ảnh, chiều +X/+Z, `reproj_rms_px`.

---

## 8. Tùy chọn: hệ thống đầy đủ (server Docker + agent MQTT + app)

- Không cần cho E0–E3. Chỉ làm khi cần demo hoặc ảnh cho F1.
- **Laptop:**
  - Docker Desktop (+ WSL2);
  - `cd server && cp env.docker.example .env.docker`, rồi đặt mật khẩu **mới**;
  - `docker compose --env-file .env.docker up -d --build`;
  - kiểm bằng `curl http://127.0.0.1:8000/health`.
  - Chi tiết: `DEPLOY_INSTRUCTION.md` §4.
- **Pi:**
  - trong `embed/device_agent/.env`, đặt `SERVER_BASE_URL` và `MQTT_HOST` = IP của laptop, cùng thông tin MQTT mới;
  - chạy `cd embed/device_agent && PYTHONPATH=. ~/venvs/cita/bin/python runtime/main_app.py`.
- **Tường lửa Windows:** cho phép cổng 8000 và 1883.
- **Smoke test:** `DEPLOY_INSTRUCTION.md` §10 (`server/tools/smoke_test_api_mqtt_ack.py`).
- ⚠ Lệnh `queue_move` có `x_steps` hoặc `z_steps` khác 0 sẽ làm phần cứng di chuyển thật.
- ⚠ **Không chạy agent MQTT cùng lúc với `capture_session`**: cả hai cùng điều khiển GPIO và camera.

---

## 9. Cập nhật code trên Pi (16/12 và 18/12)

- Chỉ cập nhật **giữa các phiên**, không cập nhật trong phiên. Ghi tag mới vào nhật ký rig.
- **Cách 1 – qua GitHub:**
  - P push nhánh và tag sau khi duyệt cổng;
  - trên Pi: `git fetch --tags && git checkout cita-capture-v1.4`.
- **Cách 2 – không push:**
  - trên laptop: `git bundle create v14.bundle cita-capture-v1.4`, rồi `scp v14.bundle cita@cita-rig.local:~`;
  - trên Pi: `cd ~/Artifact-Pose-System_v2 && git fetch ~/v14.bundle 'refs/tags/*:refs/tags/*' && git checkout cita-capture-v1.4`.
- **Sau khi cập nhật:**
  - chạy `~/venvs/cita/bin/pip install -r embed/requirements-pi.txt`;
  - chạy lại §7 các bước 1, 4, 5, lần này thêm `--servo-disabled` và thử `jog --x 5` / `jog --x -5`.
- **Gợi ý:** nên chuyển repo sang **private** trước khi push tài liệu CITA, vì repo đang public và có lịch sử chứa `.env`.

---

## 10. Sự cố thường gặp

| Triệu chứng | Nguyên nhân có thể | Cách xử lý |
|---|---|---|
| `rpicam-hello` không thấy camera | Cáp CSI cắm ngược hoặc lỏng | Tắt nguồn, cắm lại; chạy `dmesg \| grep -i imx708` |
| `capture_session` dừng ngay, báo lỗi PCA9685/I2C | Thiếu `--servo-disabled` (16/12: đã tháo HAT – PLAN §14) | Thêm `--servo-disabled`; không gắn lại HAT |
| Motor không quay | 20 V chưa bật; thiếu mass chung; dây PUL/DIR sai chân | Kiểm lại §3.2 và §3.6 |
| Motor rung, kêu nhưng không chạy | Cặp cuộn dây sai; dòng quá thấp; xung quá nhanh | Đổi A+/A−; tăng 1 nấc dòng; tăng `--pulse-delay-us` |
| Đi sai quãng đường | DIP vi bước khác 32 | Gạt lại DIP (§3.3) |
| Pi tự khởi động lại, hiện biểu tượng tia sét, `get_throttled` khác `0x0` | Nguồn 5 V yếu, hoặc servo kéo dòng | Dùng nguồn Pi chính hãng 5 V – 3 A; ghi vào nhật ký |
| `numpy.dtype size changed`, lỗi simplejpeg | pip đã cài numpy vào venv | `~/venvs/cita/bin/pip uninstall -y numpy` |
| `ValueError: Unsupported callback API version` | Cài nhầm paho-mqtt 2.0.x | `pip install paho-mqtt==2.2.0` |
| Thẻ đầy | Chưa xả dữ liệu | Kiểm bằng `df -h`; làm theo §6.4 |
| Giờ trong manifest bị sai | Pi không có Internet | Đặt giờ tay (§4.3) và ghi chú |
| `Could not resolve hostname cita-rig.local` | mDNS không chạy trên mạng này | Dùng IP thay cho tên |
| Phiên bị ngắt giữa chừng (Ctrl-C, mất điện) | Bàn trượt không còn ở vạch | Đưa về vạch (§2.4) trước khi chạy tiếp; đánh dấu phiên dở là `excluded` kèm lý do |
