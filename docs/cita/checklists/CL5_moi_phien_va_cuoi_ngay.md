# CL5 – Trước, trong và sau mỗi phiên chụp (E1, E3, E2) + cuối ngày

> - Kế hoạch: `PLAN_v2.1.md` §4.
> - Lệnh: `EXPERIMENT_CODE_GUIDE.md` §0.6, §2, §3; từ G4 dùng `RUNBOOK_v2.md`.
> - In mỗi phiên một bản, đánh dấu tay.

## Trước phiên

- [ ] Tag trên Pi = ________. Kiểm bằng `git describe --tags`; ghi vào nhật ký rig.
- [ ] Bàn trượt **ở vạch** X và Z (nhìn tận mắt).
- [ ] Camera chưa bị tháo, kê hay xoay so với lúc E0: vạch sơn ở ốc còn khớp; chiều cao tâm ống kính = ___ mm như nhật ký rig (PLAN §15.3).
- [ ] Đèn đúng giao thức (L0 hoặc L1); vạch đèn còn nguyên; rèm đã đóng; dùng đúng file AWB của kiểu đèn này.
- [ ] Bản in đã vào chặn góc; tấm mốc đã cố định; không ai chạm vào giá hoặc bàn.
- [ ] Dung lượng trống trên Pi (`df -h`) ≥ (số ảnh dự kiến × MB/ảnh) + 20%.
- [ ] Đã kiểm tham số lệnh: `--exp`, `--painting-id`, `--lighting`, `--distance-cm 65`, `--split`, `--seed`, `--awb-from`.
  - v1.2: `--pan 0 --tilt 0 --return-home`. (16/12: bỏ – xem PLAN §14)
  - v1.4: `--servo-disabled`, `--x-range-mm`, `--z-range-mm`.
- [ ] Nhật ký giấy: mã phiên, giờ bắt đầu, người vận hành.

## Trong phiên

- [ ] Không chạm vào bàn hoặc giá; không đi qua giữa đèn và tranh; không đặt điện thoại hay vật nặng lên bàn rig.
- [ ] Phiên dừng giữa chừng:
  1. **không xóa** phiên đó;
  2. đưa bàn trượt về vạch;
  3. ghi lý do;
  4. chạy lại thành một phiên mới;
  5. đánh dấu phiên dở là `excluded`.

## Sau phiên

- [ ] Bàn trượt về đúng vạch. Nếu lệch: ghi lại độ lệch và đánh dấu phiên để kiểm tra.
- [ ] Phiên có `manifest.json`; số khung đúng dự kiến (___ / ___).
- [ ] Ghi giờ kết thúc và mọi điểm bất thường.

## Riêng E3

- [ ] Trước khi chụp Sk, ghi **nhật ký hư hại** cho từng hư hại:
  - loại;
  - vị trí (mm, tính từ góc tranh);
  - kích thước (mm);
  - ảnh chụp cận;
  - người tạo;
  - giờ.
- [ ] Bản in **không tháo** khỏi giá trong suốt S0 → S2.
- [ ] Thứ tự trong mỗi giai đoạn: lệch 0 ×3 trước, sau đó tới các mức tịnh tiến (theo seed).

## Riêng E1

- [ ] Hai phiên của cùng một tranh làm **khác ngày** (17/12 và 18/12).
- [ ] Không dùng P000 cho E1.

## Riêng E2

- [ ] Danh sách lệch ban đầu lấy theo seed; ghi tên người đặt đế trong từng lần thử.
- [ ] Góc chữ L trên bàn còn nguyên.
- [ ] Theo dõi `run_replacement_trials`: (a) → (b) → (c); ghi số vòng hướng dẫn.

## Cuối ngày ⚠

- [ ] Chép dữ liệu về laptop (rsync/scp).
- [ ] Lập danh sách sha256 trên Pi và kiểm trên laptop: không có dòng lỗi (SETUP §6.4).
- [ ] Chép sang ổ ngoài.
- [ ] Chỉ khi đã có đủ 2 bản: mới được xóa trên Pi (không bắt buộc).
- [ ] Tắt máy theo đúng thứ tự: dừng chương trình → tắt 20 V → `shutdown` → rút nguồn Pi.
- [ ] Gửi nhóm danh sách phiên đã xong, phiên `excluded` và lý do, các sự cố.
