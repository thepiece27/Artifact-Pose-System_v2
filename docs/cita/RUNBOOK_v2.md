# RUNBOOK v2 – lệnh từng bước (CITA 2027, code `cita-exp-v1.4`)

> - Kế hoạch: `PLAN_v2.1.md` §4 (thí nghiệm), §7.4 (đóng băng). Chi tiết từng cờ: `EXPERIMENT_CODE_GUIDE.md` §7.
> - Checklist in ra giấy: `checklists/CL4_E0_15-16-12.md` (E0), `checklists/CL5_moi_phien_va_cuoi_ngay.md` (mỗi phiên + cuối ngày).
> - Đóng băng: `FREEZE_PROTOCOL.md`.
> - Ký hiệu: `$AWB` = file `awb_gains.json` của đúng kiểu đèn (trên Pi); `$PI` = `pi@<máy Pi>`; lệnh Pi chạy trong `embed/`, lệnh server/laptop chạy trong `server/` với `.venv`.

## 0. Luật cố định (áp dụng mọi phiên)

1. **Luôn chạy kèm `--servo-disabled`** (đã tháo pan-tilt, PLAN §14). Lệnh nào có `--pan`/`--tilt` ≠ 0 sẽ bị từ chối (mã 6).
2. **`jog --at-mark`:**
   - chạy ở **đầu mỗi phiên**, **sau khi nhìn thấy** bàn trượt nằm đúng vạch;
   - chạy lại **sau mỗi lần tắt nguồn** Pi/driver và **sau mỗi lần đẩy bàn trượt bằng tay**;
   - luôn kèm `--servo-disabled`.

   ```bash
   python tools/capture_session.py --exp <EXP> --servo-disabled --operator <tên> --i-know-hardware-moves jog --at-mark
   ```
3. **Không có công tắc hành trình.** Vị trí slider chỉ đúng nếu bàn trượt ở vạch lúc `--at-mark`. Mỗi lần `jog` in vị trí hiện tại so với vạch (X, Z): đối chiếu với vạch thật trước khi chạy lệnh tiếp.
4. **Không dùng lệnh `stereo` của app** (`main_app.py`, qua MQTT/server) trên rig thật: lệnh này không giới hạn hành trình (`capture_stereo_pair`), có thể **đâm đầu ray** nếu bàn trượt không ở vạch. Cặp stereo golden chụp bằng `capture_session grid --with-stereo` (có kiểm hành trình).
5. Mọi lệnh có di chuyển kèm `--x-range-mm MIN,MAX --z-range-mm MIN,MAX` đo từ vạch (CL4: `<−(d₋−10)>,<d₊−10>`); viết `--x-range-mm=-60,60` khi giá trị đầu âm. Vi phạm → mã 6, không động cơ nào chạy.
6. Thử từng lệnh bằng `--dry-run` (thay cho `--i-know-hardware-moves`) với đúng tham số, đọc dòng `[PLAN]`, rồi mới chạy thật.
7. Không xóa phiên lỗi: ghi `excluded` + lý do vào `data/sessions/excluded.json` (`cita.excluded.v1`, xem `FREEZE_PROTOCOL.md`).
8. Vị trí `jog` nằm trong `<out>/jog_log.jsonl`: mọi lệnh `jog` (kể cả `--at-mark`) của một phiên phải dùng **cùng `--out`**. `run_replacement_trials` dùng `--pi-out` (mặc định `data/sessions`, tính từ `embed/`); khi chạy tay xen giữa, dùng đúng `--out` đó.
9. Mã thoát của `capture_session`: 2 thiếu `--i-know-hardware-moves`, 3 không xác nhận, 4 thiếu AWB, 5 thiếu dung lượng, 6 yêu cầu di chuyển không hợp lệ (servo / hành trình).
10. **Trước phiên:** Camera chưa bị tháo, kê hay xoay so với lúc E0: vạch sơn ở ốc còn khớp; chiều cao tâm ống kính = ___ mm như nhật ký rig (PLAN §15.3).

## 1. Cập nhật Pi (git bundle, không push)

Pi chỉ cập nhật **một lần** lên commit `26b3a35` (in vị trí `jog` trước mọi lỗi). Tag `cita-capture-v1.4` sẽ đặt trên chính commit này khi §1.1 A đạt.

```bash
# laptop, trong thư mục repo
git bundle create ../cita-v14.bundle cita/v1.4-dev
git bundle verify ../cita-v14.bundle
scp ../cita-v14.bundle cita@cita-rig.local:~/
```

```bash
# Pi
cd ~/<repo>
git status --short        # không được có file code bị sửa; nếu có: DỪNG, báo P (không stash, không đụng .env)
git fetch ~/cita-v14.bundle cita/v1.4-dev:refs/remotes/bundle/cita-v1.4-dev
git checkout --detach 26b3a35f94c0b892badc5cbc793595a1d04a4a4f
git log -1 --format=%H    # phải in đúng 26b3a35f94c0b892badc5cbc793595a1d04a4a4f
~/venvs/cita/bin/pip install -r embed/requirements-pi.txt     # đã đủ thì không đổi gì
```

Ghi hash vào nhật ký rig. Pan-tilt đã tháo (PLAN §14): mọi lệnh `capture_session` đều có `--servo-disabled`; thiếu cờ này tool sẽ dừng ngay khi khởi động vì không có PCA9685. Nếu chạy `main_app` thì `SERVO_ENABLED=0` trong `.env` của thiết bị (P/R tự sửa; agent không đọc `.env`).

### 1.1 Kiểm tra trước E2 (R; sau khi Pi đã ở tag mới; G3b mục 9)

Ký hiệu: trên Pi `PY=~/venvs/cita/bin/python`, thư mục `~/<repo>/embed` (runner dùng `--pi-out data/sessions`, tức `embed/data/sessions`; mặc định của `capture_session` là `embed/device_agent/data/sessions`); trên laptop thư mục `server/`, `$PI=cita@cita-rig.local`; `<d->`, `<d+>` = số đo vạch (CL4), ví dụ `--x-range-mm=-50,130`. Ghi mọi kết quả vào nhật ký rig.

**A. CL3 rút gọn (trên Pi) = thử Pi của cổng G3a**

```bash
rpicam-hello -t 2000          # camera vừa tháo lắp: phải hiện hình 2 s, không lỗi
cd ~/<repo>/embed
$PY tools/capture_session.py --exp CHK --servo-disabled --dry-run grid --x -10,0,10 --z 0 --frames 1   # "[HW] ... servo disabled", 0 lệnh servo
# bàn trượt ĐANG Ở VẠCH (nhìn tận mắt):
$PY tools/capture_session.py --exp CHK --servo-disabled --operator R --i-know-hardware-moves jog --at-mark
$PY tools/capture_session.py --exp CHK --servo-disabled --x-range-mm=<..> --z-range-mm=<..> --operator R --i-know-hardware-moves --confirm-envelope jog --x 5
$PY tools/capture_session.py --exp CHK --servo-disabled --x-range-mm=<..> --z-range-mm=<..> --operator R --i-know-hardware-moves --confirm-envelope jog --x -5   # về đúng vạch? (thước)
#   ... làm tương tự với --z 5 / --z -5
$PY tools/capture_session.py --exp CHK --servo-disabled --x-range-mm=-60,130 --z-range-mm=<..> --i-know-hardware-moves --confirm-envelope jog --x 200   # phải bị chặn: mã 6, không chạy
$PY tools/capture_session.py --exp CHK --servo-disabled --awb-from $AWB --operator R --i-know-hardware-moves --confirm-envelope manual --label chk --frames 2 --yes   # manifest: role manual
```

**B. `run_replacement_trials --dry-run` qua SSH thật (trên laptop; Pi chạy phần cứng giả, không động gì)**

```bash
python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E3/<golden S0 P101> \
    --pi $PI --pi-embed /home/cita/<repo>/embed --pi-python /home/cita/venvs/cita/bin/python \
    --x-range-mm=<..> --z-range-mm=<..> --steps a,c --dry-run --n-trials 1 --run-id E2r_dryrun
```

Đạt khi: chạy hết 1 lượt; các phiên `E2r_dryrun_t00_*` được chép về `data/sessions/E2/`; log `logs/experiments/E2r/E2r_dryrun.jsonl` có bản ghi `plan`, `a`, `trial`. Ảnh dry-run là ảnh xám nên pose/GT-B báo lỗi — đó là bình thường ở bước này.

**C. Một vòng (c) thật từ lệch X = 10 mm đã biết (kiểm chiều slider)**

```bash
# 1) Pi, bàn trượt ở vạch, tấm mốc + bản in trong khung hình: golden tại vạch có cặp stereo (cần d+ >= 110 mm)
$PY tools/capture_session.py --out data/sessions --exp E2CHK --session-id E2CHK_golden --painting-id P101 --lighting L1 --servo-disabled \
    --x-range-mm=<..> --z-range-mm=<..> --awb-from $AWB --operator R --i-know-hardware-moves --confirm-envelope \
    grid --x 0 --z 0 --frames 3 --with-stereo --baseline-mm 100
# 2) laptop: chép phiên golden về, rồi chạy kiểm tra (tool tự: jog --at-mark -> chụp ở vạch -> jog --x 10 -> chụp
#    -> lệnh C-2A -> jog -> chụp -> về vạch)
scp -r $PI:/home/cita/<repo>/embed/data/sessions/E2CHK/E2CHK_golden data/sessions/E2CHK/
python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E2CHK/E2CHK_golden \
    --pi $PI --pi-embed /home/cita/<repo>/embed --pi-python /home/cita/venvs/cita/bin/python --awb-from <$AWB trên Pi> \
    --gt-odometry configs/rig/gt_odometry.yaml --noise-model configs/noise_model.yaml \
    --x-range-mm=<..> --z-range-mm=<..> --operators R --slider-check 10 --run-id E2CHK_slider
```

Đạt khi dòng cuối là `slider check: offset X +10.0 mm -> command X ≈ -10 ... -> OK` (mã 0): lệnh X ngược dấu với độ lệch, |u_x + 10| ≤ 3 mm, lệch còn lại (GT-B) < 1 mm, và bàn trượt về đúng vạch (kiểm bằng mắt). `KIEM LAI` (mã 1) → **dừng, báo P** kèm log `logs/experiments/E2r/E2CHK_slider.jsonl`.

## 2. E0 (16/12, PLAN §14.3; thứ tự theo CL4, đã bỏ E0.7, khóa servo, E0.8)

Trước khi bật nguồn: kiểm phần cứng theo PLAN §14.1 (dây TB6600 vào chân 11, 13, 15, 16, 14 – chỉ cắm/rút khi tắt 20 V; camera bắt vít chắc; cáp CSI còn chùng ở hai đầu hành trình; camera–tranh ~65 cm).

```bash
# Pi, trong ~/<repo>/embed; PY=~/venvs/cita/bin/python
# 0) AWB mỗi kiểu đèn (một lần)
$PY tools/capture_session.py --exp E0 --lighting L0 --servo-disabled awb --awb-out data/sessions/awb_L0.json
$PY tools/capture_session.py --exp E0 --lighting L1 --servo-disabled awb --awb-out data/sessions/awb_L1.json
A0=data/sessions/awb_L0.json; A1=data/sessions/awb_L1.json

# 1) Vạch xuất phát: đưa bàn trượt về vạch, đo khoảng trống còn lại hai phía của X (d₋, d₊) và Z (z₋, z₊), mm.
#    Hành trình cho phép = khoảng trống trừ 10 mm (CL4). Ví dụ d₋ = 60, d₊ = 140 -> XR=-50,130
XR=-<d₋-10>,<d₊-10>; ZR=-<z₋-10>,<z₊-10>
C="--servo-disabled --x-range-mm=$XR --z-range-mm=$ZR --operator R --i-know-hardware-moves --confirm-envelope"
$PY tools/capture_session.py --exp E0 $C jog --at-mark        # sau khi NHÌN THẤY bàn trượt đúng vạch

# 2) E0.1 – kiểm hiệu chuẩn: chụp P000 tại vạch, rồi chạy đoạn kiểm ở SETUP_TU_DAU §7 bước 7 (lỗi chiếu lại ≤ 1 px)
$PY tools/capture_session.py --exp E0.1 --painting-id P000 --lighting L0 --distance-cm 65 --awb-from $A0 $C burst --n 5

# 3) Thử đèn L1 15 phút: bản glossy, lệch 0 và X +10 mm; vệt phản xạ phải dịch rõ, rồi chốt vị trí đèn
$PY tools/capture_session.py --exp E0.L1 --painting-id <bản glossy> --lighting L1 --distance-cm 65 --awb-from $A1 $C \
    grid --x 0,10 --z 0 --frames 1

# 4) E0.4 rút gọn (P000; tấm mốc trong khung hình): settle 1 lần mỗi trục; repeat 20 mm, 10 lần mỗi chiều, X và Z
$PY tools/capture_session.py --exp E0.4 --session-id E04_settle_x --painting-id P000 --lighting L0 --awb-from $A0 $C \
    settle --axis x --delta 10 --n-frames 30 --trials 1
$PY tools/capture_session.py --exp E0.4 --session-id E04_settle_z --painting-id P000 --lighting L0 --awb-from $A0 $C \
    settle --axis z --delta 10 --n-frames 30 --trials 1
$PY tools/capture_session.py --exp E0.4 --session-id E04_rep_x --painting-id P000 --lighting L0 --awb-from $A0 $C \
    --settle-s 2 repeat --axis x --levels 20 --reps 10 --both-sides
$PY tools/capture_session.py --exp E0.4 --session-id E04_rep_z --painting-id P000 --lighting L0 --awb-from $A0 $C \
    --settle-s 2 repeat --axis z --levels 20 --reps 10 --both-sides
#    Nhìn bằng mắt: lệnh Z có đưa camera lại gần / ra xa tranh không (Z phải là chiều sâu; nếu là lên–xuống: DỪNG, báo P)

# 5) E0.6 + E0.5 (P000): lưới X, lưới Z (5 khung mỗi vị trí, tự về vạch), rồi burst 60 khung ở vạch (E0.5 i)
$PY tools/capture_session.py --exp E0.6 --session-id E06_X --painting-id P000 --lighting L0 --distance-cm 65 --awb-from $A0 $C \
    --settle-s 2 grid --x -40,-30,-20,-10,0,10,20,30,40 --z 0 --frames 5
$PY tools/capture_session.py --exp E0.6 --session-id E06_Z --painting-id P000 --lighting L0 --distance-cm 65 --awb-from $A0 $C \
    --settle-s 2 grid --x 0 --z -20,-10,0,10,20 --frames 5
$PY tools/capture_session.py --exp E0.5 --session-id E05_burst --painting-id P000 --lighting L0 --distance-cm 65 --awb-from $A0 $C \
    --settle-s 2 burst --n 60 --first-is-golden

# 6) E0.2–E0.3 (P000, có cặp stereo golden; cần d₊ ≥ 110 mm)
$PY tools/capture_session.py --exp E0.3 --session-id E03_P000 --painting-id P000 --lighting L0 --distance-cm 65 --awb-from $A0 $C \
    --settle-s 2 grid --x -20,0,20 --z -10,0,10 --frames 3 --with-stereo

# 7) Xả dữ liệu về laptop (CL5 – cuối ngày)
#    laptop: rsync -av --ignore-existing cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/ server/data/sessions/
```

- `--settle-s 2` là giá trị an toàn cho hôm nay; thời gian chờ đo ở E0.4 sẽ dùng từ E1.
- Phiên chụp khi camera còn trên pan-tilt: ghi `excluded` (PLAN §14.1).
- Xong E0: P gửi đường dẫn các phiên cho agent (xử lý ở mục dưới, Việc 4).

```bash
# laptop – agent chạy khi P báo "E0 xong"
python tools/experiments/fit_gt_odometry.py --session data/sessions/E0.6/E06_X data/sessions/E0.6/E06_Z \
    --out configs/rig/gt_odometry.yaml
python tools/experiments/e0_stereo_check.py --sessions data/sessions/E0.3/E03_P000    # -> nguồn golden (E0.3b)
python tools/experiments/e0_noise.py --golden-session data/sessions/E0.3/E03_P000 --burst data/sessions/E0.5/E05_burst \
    --out configs/noise_model.yaml
python tools/experiments/e0_settle.py --session data/sessions/E0.4/E04_settle_x --out results/E0/settle_x.json
python tools/experiments/e0_repeat.py --session data/sessions/E0.4/E04_rep_x --out results/E0/repeat_x.json
```

Ghi các quyết định vào `CHANGELOG_CITA.md`, rồi P tạo tag `cita-params-v2.1` **trước** mọi lần đánh giá E1/E2/E3. Trục Z thật (theo `a_z`) ghi vào `FRAMES_AND_UNITS.md` §5.1.

## 3. E1 (CL5; PLAN §14.3: 3 tranh × 2 phiên = 6 phiên, hai phiên của một tranh khác ngày; chỉ đèn L0)

```bash
# Pi – mỗi tranh một phiên mỗi ngày, sau `jog --at-mark`
python tools/capture_session.py --exp E1 --painting-id P101 --lighting L0 --distance-cm 65 --split test \
    --servo-disabled --x-range-mm=<..> --z-range-mm=<..> --awb-from $AWB --i-know-hardware-moves \
    grid --x <mức PLAN> --z <mức PLAN> --frames 3 --with-stereo
# laptop (PLAN §14.2, §15.1: M1, M2, M2-full, M4, M4-T; M5 vì E2 (c) dùng M5; bỏ M3, M4-jitter, M4-T-hard, M5-T)
python tools/experiments/replay_pose.py --session data/sessions/E1/<id> \
    --methods M1,M2,M2-full,M4,M4-T,M5 --noise-model configs/noise_model.yaml --run-id E1_<id>
python tools/experiments/eval_pose.py --logs "logs/experiments/E1/E1_*.jsonl" --out results/E1/eval \
    --gt both --gt-odometry configs/rig/gt_odometry.yaml --contrasts M4-M1,M4-T-M4,M4-M2   # họ Holm chính (PLAN §15.1)
```

## 4. E3 (PLAN §14.3: val 2 bản – 1 matte, 1 glossy, S0 và S1; test 4 bản – 2 matte, 2 glossy, S0 ×2 lượt, S1, S2; chỉ đèn L1)

```bash
# Pi – đèn L1 sau khi đổi màu đèn bàn (18/12): KHÔNG dùng awb_L1_1712.json (màu cũ, excluded)
AWB=data/sessions/awb_L1_1712b.json
# Thời gian chờ sau mỗi lần dịch (18/12): tạm thời 2 s; thay bằng t_s đo ở E0.4 (E04_settle_x/z) khi có
TS=2
# Pi – mỗi giai đoạn: lệch 0 ×3 + các mức tịnh tiến của PLAN (tự về vạch)
python tools/capture_session.py --exp E3 --painting-id P101 --lighting L1 --split test --servo-disabled \
    --x-range-mm=<..> --z-range-mm=<..> --awb-from $AWB --settle-s $TS --i-know-hardware-moves grid --x 0,2,5,10,20 --z 0 --frames 1
# laptop – dựng cặp (pairs.json + GT), sinh cặp quay bán tổng hợp, RỒI đo offset (lệnh đo cũng điền góc của cặp quay)
python tools/experiments/make_rotation_pairs.py pairs --pairs data/E3/test_P101 --angles 0.5,1,2,4 --axes yaw,pitch
python tools/experiments/measure_pair_offsets.py --pairs data/E3/test_P101 --gt-odometry configs/rig/gt_odometry.yaml \
    --surface glossy --lighting L1 --print-id P101
# ngưỡng (chỉ val) -> tag cita-thresholds-v2.1 -> test MỘT lần
# Bộ cặp đưa vào calibrate_thresholds (PLAN §4 E3, §14.3): CHỈ cặp không đổi của S0 ở lệch 0 và 2 mm, cộng cặp quay
# bán tổng hợp <= 1° sinh từ chính các cặp lệch 0 đó. Dựng riêng cho mỗi bản val một thư mục data/E3/val_<bản>_calib
# (golden S0 + ảnh S0 lệch 0 và 2 mm, GT rỗng). Các cặp val khác (5, 10 mm; S1) vẫn giữ ở data/E3/val_<bản>,
# không dùng để chọn ngưỡng.
python tools/experiments/make_rotation_pairs.py pairs --pairs data/E3/val_<bản>_calib --angles 0.5,1 --axes yaw,pitch
python tools/experiments/measure_pair_offsets.py --pairs data/E3/val_<bản>_calib --gt-odometry configs/rig/gt_odometry.yaml \
    --surface <matte|glossy> --lighting L1 --print-id <bản>
# Dự kiến với 2 bản val: mỗi bản 4 cặp thật (3 lệch 0 + 1 lệch 2 mm) + 12 cặp quay (3 nguồn x yaw/pitch x 0,5°/1°)
# = 32 cặp không đổi; nếu golden là một trong 3 ảnh lệch 0 thì 2 x (3 + 8) = 22. calibrate_thresholds in số này (n_unchanged_val);
# < 20 -> DỪNG, báo P.
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_*_calib --split val --pipeline P2 --out configs/thresholds_P2.yaml
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_*_calib --split val --pipeline PN --out configs/thresholds_PN.yaml
# PLAN §14.2: P0 (ngưỡng Otsu gốc), P2, PN; bỏ P1, PN+
python tools/experiments/replay_change.py --pairs data/E3/test_* --pipelines P0,P2,PN \
    --thresholds configs/thresholds_P2.yaml configs/thresholds_PN.yaml --run-id E3_test
python tools/experiments/eval_change.py --logs logs/experiments/E3/E3_test.jsonl --pairs data/E3/test_* \
    data/E3/replacement_* --out results/E3/eval
```

Gói `AIInputPackage` của test chỉ bàn giao **sau khi** mô hình AI đã đóng băng (PLAN §5).

## 5. E2 (19/12; laptop điều phối, không server/MQTT/DB; PLAN §14.3: 2 tranh × 8 lần, a → c)

- Nhánh (c) tính lệnh từ **M5** (3 khung mỗi lần chụp, mô hình nhiễu `configs/noise_model.yaml`; profile `C-2A`, trục slider từ `configs/rig/gt_odometry.yaml`). GT-B (tấm mốc) **chỉ để đo**, không đi vào lệnh. M5 có một dòng mô tả trong T2.
- (16/12) Nhánh (b) đã cắt: chạy `--steps a,c`. `--n-trials 8` lấy đúng 8 mục đầu của danh sách 12 mục đã khóa (seed 2027; cùng danh sách cho cả hai tranh). `eval_replacement` khi không có b chỉ so a với c (McNemar, Wilcoxon).
- (18/12) Đèn L1 đã đổi màu: AWB trên Pi = `data/sessions/awb_L1_1712b.json` (tính từ `embed/`); không dùng `awb_L1_1712.json` (màu cũ, excluded).
- (18/12) Thời gian chờ: `run_replacement_trials` **chưa có** `--settle-s`, và `manual` chụp ngay, không chờ. Khoảng chờ thật giữa lúc `jog` dừng và khung đầu = thời gian SSH + khởi động Python/camera, **chưa đo**. Kiểm ở §1.1 C:
  - ảnh chụp sau `jog` nét như golden (rms bảng ≤ 1 px);
  - chờ thật = `t_capture` của khung đầu − (`t` của dòng `jog` trong `jog_log.jsonl` + số bước × 2 × `pulse_delay_us`) ≥ TS (t_s của E0.4, tạm thời 2 s).
  - Không đạt → dừng, báo P.

```bash
# 0) thử: ảo, rồi lệnh thật với phần cứng giả trên Pi
python tools/experiments/run_replacement_trials.py --painting P101 --virtual --n-trials 2 --log-root /tmp/cita/logs
python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E3/<golden S0 P101> \
    --pi $PI --pi-embed /home/pi/<repo>/embed --pi-python /home/pi/<venv>/bin/python --x-range-mm=<..> --z-range-mm=<..> --steps a,c --dry-run --n-trials 1
# 1) thật: mỗi tranh 8 lượt (a -> c), 2 người luân phiên (tool tự chạy `jog --at-mark` sau khi người vận hành xác nhận)
python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E3/<golden S0 P101> \
    --pi $PI --pi-embed /home/pi/<repo>/embed --pi-python /home/pi/<venv>/bin/python --awb-from data/sessions/awb_L1_1712b.json \
    --gt-odometry configs/rig/gt_odometry.yaml --noise-model configs/noise_model.yaml \
    --x-range-mm=<..> --z-range-mm=<..> --operators A,B --steps a,c --n-trials 8 --seed 2027 \
    --pairs-out data/E3/replacement_P101 --change-gt <cita.change_gt.v1 của P101> --run-id E2r_P101
# 2) đánh giá (τ*_t lấy từ eval E3: P2, glossy, L1)
python tools/experiments/eval_replacement.py --logs "logs/experiments/E2r/E2r_*.jsonl" --e3-eval results/E3/eval.json \
    --out results/E2/eval_replacement
```

Nếu G3b trễ: chạy tay theo PLAN §8 (`manual` + `jog`), `eval_replacement` chạy sau. (16/12: bỏ `guide_placement` – xem PLAN §14.)

## 6. Bảng, hình, đóng băng

```bash
python tools/experiments/make_tables.py --eval results/E1/eval.json results/E3/eval.json --out results/tables/all
python tools/experiments/make_figures.py --e1 results/E1/eval.json --e1-gt odometry --e3 results/E3/eval.json \
    --e2r results/E2/eval_replacement.json --out results/figures
```

Rồi làm theo `FREEZE_PROTOCOL.md` (`freeze_data`, `freeze_results`, tag `cita-data-v1`, `cita-results-v1`).
