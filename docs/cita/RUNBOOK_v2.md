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
11. **Phần cứng:** Raspberry Pi 4B 4 GB; Camera Module 3 (IMX708) bắt vít cố định trên xe trượt; hai slider X, Z với driver TB6600, nguồn 20 V riêng.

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

## 4. E3 – giao thức v2.3 (PLAN §17; thay bản v2.2 của mục này; chỉ đèn L1)

Luật của mục này:
- Pi giữ nguyên code `31fc3e3`: từ đó tới nay `embed/` không đổi, không cần cập nhật Pi cho E3.
- Bật đèn L1 ít nhất 10 phút trước ảnh đầu [GĐ]; không dời đèn, rig, tấm mốc từ (i) tới hết (iii); chỉ E2 mini (4.5b) được nhấc rig, sau khi mọi bản test đã xong S1. Không dời bản in từ S0 tới S1 của nó.
- Một mức phơi sáng cho mọi bản (mờ, bóng), val và test. Mức là bội số của 10 ms (đèn điện lưới 50 Hz).
- Phiên lỗi: không xóa; ghi `excluded.json` rồi chụp lại với `SUF=_r2`, ví dụ `SUF=_r2 val_s0 P021`.

### 4.0 Chuẩn bị (Pi, mỗi lần mở cửa sổ mới; trong `tmux`)

```bash
source ~/cita_env.sh                               # có $PY, $C (gồm --servo-disabled, giới hạn hành trình) và cd vào embed/
AWB=data/sessions/awb_L1_1712b.json; ls -l $AWB    # KHÔNG dùng awb_L1_1712.json (màu đèn cũ, excluded)
echo "$C"                                          # X phải chứa -2..20, Z phải chứa 0..20
df -h .                                            # cột Avail >= 12G: cả đợt 882 khung ~ 7,4-8,5 GB, thêm 20 % chụp lại và 1 GB cho phép kiểm của công cụ [GĐ]
E3="--lighting L1 --distance-cm 65 --awb-from $AWB --gain 1 --settle-s 3.5"
cap() {   # cap <bản> <split> <tên phiên> <grid ...>
  local P=$1 SP=$2 ID=$3; shift 3
  : "${US:?chua dat US = phoi sang, micro giay}"
  $PY tools/capture_session.py --exp E3 $E3 $C --painting-id $P --split $SP --exposure-us $US --session-id $ID$SUF "$@"
}
val_s0()  { cap $1 val  ${1}_S0_X grid --x=-2,0,2,5,10,20 --z 0 --frames 5 && cap $1 val  ${1}_S0_Z grid --x 0 --z 5,10,20 --frames 3 --golden-frames 1; }
val_s1()  { cap $1 val  ${1}_S1_X grid --x 0,2,5,10,20 --z 0 --frames 3    && cap $1 val  ${1}_S1_Z grid --x 0 --z 5,10,20 --frames 3 --golden-frames 1; }
test_s0() { cap $1 test ${1}_S0_X grid --x 0,2,5,10,20 --z 0 --frames 3    && cap $1 test ${1}_S0_Z grid --x 0 --z 5,10,20 --frames 3 --golden-frames 1; }
test_s1() { cap $1 test ${1}_S1_X grid --x 0,2,5,10,20 --z 0 --frames 3    && cap $1 test ${1}_S1_Z grid --x 0 --z 5,10,20 --frames 3 --golden-frames 1; }
```

Thử khô một lần (không động cơ, không camera): đổi `C="$D"` rồi `US=20000 SUF=_dry val_s0 P201`; xong chạy lại `source ~/cita_env.sh` và dán lại khối trên.

### 4.1 (i) Thử phơi sáng: P201 và P022, X = 0 và 20 mm

```bash
# Pi – gắn P201, nhìn thấy bàn trượt đúng vạch
P=P201
$PY tools/capture_session.py --exp E3 $C jog --at-mark
for MS in 20 40 60 80 100; do
  $PY tools/capture_session.py --exp E3.EXP $E3 $C --painting-id $P --split val --exposure-us $((MS*1000)) \
      --session-id EXP_${P}_$(printf %03d $MS)$SUF grid --x 0,20 --z 0 --frames 1 --golden-frames 1 || break
done
# thay bằng P022 (xe vẫn ở vạch), đặt P=P022 rồi chạy lại từ dòng `$PY ... jog --at-mark`

# phơi sáng THỰC ĐO: mỗi mức phải có một dòng ~ đúng mức đó (dòng tròn 20000, 40000... là giá trị yêu cầu)
grep -h '"ExposureTime"' device_agent/data/sessions/E3.EXP/*/manifest.json | sort | uniq -c
```

Giá trị thực đo khác mức yêu cầu hơn 1 % → **DỪNG, báo P**.

Trên laptop (PowerShell, trong `server/`, đã bật `.venv`; mỗi lệnh một dòng):

```powershell
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3.EXP" data/sessions/
# ROI tranh: mở ảnh golden bằng Paint, đọc pixel 4 góc PHẦN TRANH (trên-trái; trên-phải; dưới-phải; dưới-trái); W,H = cỡ phần tranh đo bằng thước, mm
python tools/experiments/define_roi.py --image data/sessions/E3.EXP/EXP_P201_020/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm W,H --out data/E3/roi/P201_exp.json
python tools/experiments/define_roi.py --image data/sessions/E3.EXP/EXP_P022_020/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm W,H --out data/E3/roi/P022_exp.json
# mở data/E3/roi/P201_exp.png và P022_exp.png: khung vàng phải trùng mép tranh
python tools/experiments/check_exposure.py --sessions "data/sessions/E3.EXP/EXP_*" --roi P201=data/E3/roi/P201_exp.json P022=data/E3/roi/P022_exp.json
```

- Dòng cuối in `US=...` là mức phải dùng ở 4.2 và 4.5. Báo P mức này để ghi CHANGELOG.
- `No level qualifies`, hoặc có dòng `EXPOSURE NOT AS REQUESTED` → **DỪNG, báo P**.

### 4.2 (ii) Val và cổng G1: S0 của P000, P201, P021, P022; S1 của P021, P022

```bash
# Pi
US=SUA_SO_NAY        # thay bằng mức đã chọn ở 4.1, micro giây (60 ms = 60000); quên sửa thì lệnh chụp báo lỗi, không chụp
$PY tools/capture_session.py --exp E3 $C jog --at-mark      # mỗi lần thay bản in: nhìn xe đúng vạch rồi chạy lại dòng này
val_s0 P000        # rồi thay bản
val_s0 P201        # rồi thay bản
val_s0 P021        # GIỮ NGUYÊN bản trên giá; kiểm trên laptop (4.3); đạt thì tạo hư hại tại chỗ, rồi:
val_s1 P021
val_s0 P022        # như trên
val_s1 P022
```

**Chưa tạo hư hại trước khi S0 của bản đó đạt cổng G1:** hỏng S0 mà tranh đã có hư hại thì không chụp lại được.

### 4.3 Laptop: cổng G1 ngay sau S0 của từng bản val

```powershell
# thay P021 / matte bằng bản đang chụp: P000 matte, P201 glossy, P021 matte, P022 glossy
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P021_S0_*" data/sessions/E3/
python tools/experiments/define_roi.py --image data/sessions/E3/P021_S0_X/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm W,H --out data/E3/roi/P021.json
python tools/experiments/check_exposure.py --sessions "data/sessions/E3/P021_S0_*" --roi P021=data/E3/roi/P021.json
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z --roi data/E3/roi/P021.json --surface matte --split val --print-id P021 --lighting L1 --out data/E3/val_P021 --g1
```

- `PASS` (P2 ≥ 95 %, tức ≥ 38/39 khung) → tạo hư hại tại chỗ, ghi nhật ký hư hại (CL5), chụp S1. P000, P201 không có S1.
- `FAIL` → **chưa tạo hư hại, báo P** kèm bảng in ra (có cả PN và P0).
- Mỗi lần gắn lại bản in phải làm ROI mới; không dùng lại `*_exp.json`.

### 4.4 Laptop: nhãn hư hại và ngưỡng (sau khi xong val)

```powershell
# (a) nhãn, cho P021 (matte) rồi P022 (glossy)
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P021_S1_*" data/sessions/E3/
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z --s1 data/sessions/E3/P021_S1_X data/sessions/E3/P021_S1_Z --roi data/E3/roi/P021.json --surface matte --export-label data/E3/label/P021.png
# mở data/E3/label/P021.png (đã căn về golden), đọc hộp từng hư hại, ghi data/E3/label/P021.csv, dòng đầu: x1,y1,x2,y2,type,size_mm
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z --s1 data/sessions/E3/P021_S1_X data/sessions/E3/P021_S1_Z --roi data/E3/roi/P021.json --surface matte --damage data/E3/label/P021.csv --out data/E3/val_P021 --force

# (b) ngưỡng của P2 và PN: S0, |X| <= 2 mm, Z = 0 của 4 bản val = 60 cặp, 12 vị trí (khung cùng vị trí KHÔNG độc lập)
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_P000 data/E3/val_P201 data/E3/val_P021 data/E3/val_P022 --split val --pipeline P2 --max-offset-mm 2 --out configs/thresholds.yaml
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_P000 data/E3/val_P201 data/E3/val_P021 data/E3/val_P022 --split val --pipeline PN --max-offset-mm 2 --out configs/thresholds_PN.yaml
```

- Đọc dòng `registration failed: ...` và `n_unchanged_val` trong file ngưỡng: phải là 60 trừ số cặp căn hỏng. Có `WARNING` → báo P.
- P commit hai file ngưỡng và tạo tag ngưỡng **trước khi chạy bất kỳ lệnh nào của 4.6**.

### 4.5 (iii) Test S0 và S1: chụp đúng thứ tự, dừng sau một cặp trọn vẹn

Trước khi chụp: P đã tạo tag `cita-protocol-v2.3`.

```bash
# Pi (đã làm 4.0); US = ĐÚNG mức của val
US=SUA_SO_NAY
# lặp cho từng bản, theo thứ tự: P101 P102 | P103 P104 | P011 P111 | P013 P113 | P012 P112   ( | = chỗ được dừng)
P=P101
$PY tools/capture_session.py --exp E3 $C jog --at-mark      # sau khi gắn bản và nhìn xe đúng vạch
test_s0 $P
# laptop kiểm S0 (dưới); đạt thì tạo hư hại TẠI CHỖ, không dời bản in, ghi nhật ký, rồi:
test_s1 $P
# P112 là bản cuối: xong test_s1 thì GIỮ NGUYÊN bản in trên giá, sang 4.5b
```

```powershell
# laptop, kiểm S0 trước khi tạo hư hại (matte: P101 P103 P011 P013 P012; glossy: P102 P104 P111 P113 P112)
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P101_S0_*" data/sessions/E3/
python tools/experiments/define_roi.py --image data/sessions/E3/P101_S0_X/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm W,H --out data/E3/roi/P101.json
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P101_S0_X data/sessions/E3/P101_S0_Z --roi data/E3/roi/P101.json --surface matte --split test --print-id P101 --lighting L1 --out data/E3/test_P101
```

- Lệnh cuối phải in `24 pairs S0` (kiểm hash, phơi sáng, AWB, cỡ ảnh). **Không** chạy `--g1`, `replay_change`, `eval_*` trên bản test ở bước này: tỉ lệ căn hỏng cũng là kết quả test.
- Chụp xong cả hai giai đoạn: làm nhãn như 4.4 (a), đổi `val_` thành `test_`. Kết quả phải là `24 pairs S0, 24 pairs S1`.
- Thiếu giờ: dừng sau một cặp trọn vẹn (cả S0 và S1 của bản mờ và bản bóng). Ghi số cặp chốt vào CHANGELOG **trước** 4.6.

### 4.5b E2 mini (PLAN §17.10): P112 trước, P012 sau

Thứ tự: P012 (S0, S1) → P112 (S0, S1) → kiểm S1 cả hai trên laptop → E2 mini trên P112 → gắn lại P012, chụp golden mới → E2 mini trên P012.

**Trước khi nhấc rig:** chép `P012_S1_*`, `P112_S1_*` về laptop, chạy `--export-label` như 4.4 (a) cho cả hai, mở ảnh xem đạt. Nhấc rig rồi thì **không chụp lại S1 được** (S1 của P012 đã không chụp lại được từ lúc tháo bản).

```bash
# Pi, cùng cửa sổ với 4.5 (đã có US, cap)
e2m() {   # e2m <bản> [từ lần] [tới lần]: 10 lần đặt lại, mỗi lần một phiên 3 khung; Ctrl+C để dừng, `e2m P112 4` để chạy tiếp từ lần 4
  local i; for i in $(seq -f %02g ${2:-1} ${3:-10}); do
    cap $1 test ${1}_R$i manual --label R$i --frames 3 \
        --prompt "Lan $i/10: nhac HAN rig ra, dat lai theo vach, xe o dung vach, cho het rung" || break
  done
}
e2m P112                                                    # bản P112 còn nguyên trên giá từ S1
# xong P112: đặt rig theo vạch, tháo P112, gắn lại P012, nhìn xe đúng vạch, rồi:
$PY tools/capture_session.py --exp E3 $C jog --at-mark
cap P012 test P012_G2 grid --x 0 --z 0 --frames 1           # golden MỚI tại vạch (3 golden + 1 khung), trước lần nhấc rig đầu tiên
e2m P012
```

- Lệnh `manual` không chạy động cơ và **không tự chờ hết rung** (`--settle-s` không có tác dụng ở đây): buông tay, đợi ít nhất 5 giây [GĐ] rồi mới bấm Enter.
- Nhấc rig: không rút dây; phải rút thì tắt nguồn 20 V trước.
- Xe bị đẩy khỏi vạch khi nhấc: đẩy về đúng vạch bằng tay rồi mới bấm Enter.
- Đặt theo vạch như bình thường, **không xem ảnh để chỉnh**, không chụp lại vì thấy lệch.
- Từ lúc chụp `P012_G2` tới hết 10 lần của P012: không chạm vào bản in và tấm mốc.
- Hỏng kỹ thuật (camera lỗi, bản in hoặc tấm mốc bị xê dịch): ghi `excluded.json`, chụp lại đúng lần đó: `SUF=_r2 e2m P112 3 3`.

### 4.6 Laptop: chạy test một lần (sau khi khóa ngưỡng và số cặp)

```powershell
# danh sách bản đã chốt; bớt đi nếu dừng sớm
$T = "P101","P102","P103","P104","P011","P111","P013","P113","P012","P112" | ForEach-Object { "data/E3/test_$_" }
python tools/experiments/measure_pair_offsets.py --pairs $T
# replay: khoảng 20 s một cặp ảnh cho cả ba pipeline (đo trên laptop này) -> 10 bản ~ 2,5 giờ. Chạy 2 cửa sổ, mỗi cửa sổ một nửa:
python tools/experiments/replay_change.py --pairs $T[0..4] --pipelines P0,P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e3_test_a --out-dir results/E3/replay
python tools/experiments/replay_change.py --pairs $T[5..9] --pipelines P0,P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e3_test_b --out-dir results/E3/replay
# xong cả hai:
python tools/experiments/eval_e3_prints.py --logs logs/experiments/E3/e3_test_a.jsonl logs/experiments/E3/e3_test_b.jsonl --pairs $T --pairing P101:P102,P103:P104,P011:P111,P013:P113,P012:P112 --out results/E3/prints
python tools/experiments/make_figures.py --e3-prints results/E3/prints.csv --out results/figures --lang vi
```

- Chỉ khi đã đo thước kẹp: thêm `--gt-odometry configs/rig/slider_scale_caliper.yaml` vào `measure_pair_offsets.py`. Chưa đo thì bỏ; trục hoành là mm lệnh.
- `matplotlib` không có trong `.venv`: lệnh cuối ghi CSV và `plot_figures.py`, in sẵn lệnh để vẽ bằng Python khác.
- Cửa sổ thứ hai phải dán lại dòng `$T = ...`. Không chạy lại vào cùng `--run-id`: log ghi nối tiếp và công cụ sẽ từ chối bản ghi trùng.
- Muốn thử chuỗi lệnh trước: chạy đúng khối này với các bộ `data/E3/val_*`, `--run-id e3_val`, `--pairing P021:P022`.

### 4.7 Laptop: E2 mini (sau 4.6; dùng lại ngưỡng của E3)

```powershell
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P112_R*" data/sessions/E3/
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P012_G2" data/sessions/E3/
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P012_R*" data/sessions/E3/
# P112: golden = S0, ROI và nhãn của E3
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P112_S0_X --manual "data/sessions/E3/P112_R*" --roi data/E3/roi/P112.json --surface glossy --split test --print-id P112 --lighting L1 --damage data/E3/label/P112.csv --out data/E3/e2mini_P112
# P012: golden MỚI, ROI mới, GT rỗng (--no-damage thay cho --damage)
python tools/experiments/define_roi.py --image data/sessions/E3/P012_G2/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm W,H --out data/E3/roi/P012_G2.json
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P012_G2 --manual "data/sessions/E3/P012_R*" --roi data/E3/roi/P012_G2.json --surface matte --split test --print-id P012 --lighting L1 --no-damage --out data/E3/e2mini_P012
python tools/experiments/measure_pair_offsets.py --pairs data/E3/e2mini_P112 data/E3/e2mini_P012
python tools/experiments/replay_change.py --pairs data/E3/e2mini_P112 data/E3/e2mini_P012 --pipelines P0,P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e2mini --out-dir results/E3/replay
python tools/experiments/eval_e3_prints.py --logs logs/experiments/E3/e2mini.jsonl --pairs data/E3/e2mini_P112 data/E3/e2mini_P012 --e2-mini --out results/E3/e2mini
```

- Hai lệnh `build` phải in `10 re-placements, 0 pairs S0, 30 pairs S1`.
- Báo `... twice`: có cả phiên hỏng lẫn phiên chụp lại của cùng một lần. Liệt kê phiên cần dùng, bỏ phiên đã ghi `excluded` (ví dụ lần 3): `$R = Get-ChildItem data/sessions/E3/P112_R* | Where-Object Name -ne "P112_R03" | ForEach-Object FullName`, rồi `--manual $R`.
- Kết quả: `results/E3/e2mini.csv` (một dòng cho mỗi lần đặt × pipeline) và `.json` (tổng theo bản in). Cột recall của P012 là `-`: không có hư hại mới để tìm. Độ lệch theo bảng GT **có thể sai tới khoảng 3 mm**; chỉ mô tả, không kiểm định.
- Không dùng `run_replacement_trials.py`, `eval_replacement.py` (E2 cũ).

## 5. E2 – **đã bỏ ở giao thức v2.3 (PLAN §17.1); E2 mini nằm ở §4.5b và §4.7**; giữ lệnh để tra (19/12; laptop điều phối, không server/MQTT/DB; PLAN §14.3: 2 tranh × 8 lần, a → c)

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
