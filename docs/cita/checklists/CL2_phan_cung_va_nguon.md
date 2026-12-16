# CL2 – Phần cứng, nối dây, nguồn (sáng 15/12, song song với CL1)

> Chi tiết: `setup/SETUP_TU_DAU.md` §1–§3. Người làm: R (+ D). ⚠ = an toàn.

## Trước khi tháo

- [ ] Đã chụp ảnh: dây nối, **DIP 2 TB6600**, camera/pan-tilt, nhãn motor, nhãn nguồn.

## Cơ khí

- [ ] Đo hành trình thật: L_x = ___ mm; L_z = ___ mm.
- [ ] Đã siết ốc khớp nối và ốc chân đế; không còn rơ.
- [ ] Cáp CSI đúng chiều; đã kéo hết hành trình X/Z bằng tay mà cáp không căng.
- [ ] Pan-tilt **còn chạy** (để làm E0.7); HAT đã gắn và có I2C. (16/12: bỏ – xem PLAN §14) Camera bắt vít cố định lên xe trượt; cáp CSI còn chùng khi slider chạy hết hành trình.
- [ ] Giá tranh đã cố định (băng dính + vạch); tấm mốc đã bắt chặt vào giá; chặn góc cho bản in đã có.
- [ ] Vị trí chân đèn L1 đã được vạch; đã chụp ảnh vị trí đèn.
- [ ] Đã dán 2 góc chữ L trên mặt bàn (cho E2).

## Nối dây

- [ ] Nối theo bảng SETUP §3.2:
  - [ ] X: PUL+ → GPIO17 (chân 11), DIR+ → GPIO27 (chân 13);
  - [ ] Z: PUL+ → GPIO22 (chân 15), DIR+ → GPIO23 (chân 16);
  - [ ] PUL− và DIR− → GND (chân 14);
  - [ ] ENA để trống.
- [ ] HAT: SDA → chân 3, SCL → chân 5. [kiểm] HAT lấy 5 V từ: Pi / nguồn ngoài (gạch một). (16/12: bỏ – xem PLAN §14)
- [ ] Motor A+ A− B+ B− nối đúng theo PBL5; đã dán nhãn dây X và Z.
- [ ] DIP TB6600: vi bước = **32**; dòng giữ như PBL5 (đối chiếu ảnh đã chụp).

## Kiểm điện ⚠ (trước lần bật đầu tiên)

- [ ] Đồng hồ vạn năng: 20 V đúng cực tại TB6600; không chập (+)/(−).
- [ ] Mass chung giữa Pi và TB6600 thông mạch.
- [ ] Không có dây 20 V nào chạm vào chân của Pi.
- [ ] Cực AC của nguồn tổ ong đã có nắp che.

## Thứ tự bật/tắt ⚠

- [ ] **Bật:**
  1. bật Pi, chờ khởi động xong;
  2. **sau đó** bật 20 V;
  3. kiểm đèn trên driver.
- [ ] **Tắt:**
  1. dừng chương trình;
  2. tắt 20 V;
  3. `sudo shutdown -h now`;
  4. rút nguồn Pi.
- [ ] Không cắm hoặc rút dây motor/tín hiệu khi 20 V còn bật.
- [ ] Sau 10 phút chạy: motor và driver ở mức ấm tay được. Nếu quá nóng, giảm dòng 1 nấc và ghi lại.

## Sau E0.7 (chiều 15/12)

(16/12: E0.7, khóa servo và giữ HAT – bỏ, xem PLAN §14. Bước **vạch xuất phát** bên dưới vẫn giữ.)

- [ ] Đưa camera về góc nhìn thẳng tranh; **khóa cơ khí**; vạch dấu; chụp ảnh.
- [ ] Rút dây 2 servo (kênh 0, 1); **giữ HAT** trên I2C (code v1.2 cần HAT).
- [ ] Đặt **vạch xuất phát**:
  - [ ] X cách đầu (−) ___ mm, phía (+) còn ≥ 130 mm;
  - [ ] Z ở giữa ray;
  - [ ] đã dán nhãn "+X", "+Z".
