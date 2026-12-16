# RUNBOOK v2 – lệnh từng bước (CITA 2027, code `cita-exp-v1.4`)

> - Kế hoạch: `PLAN_v2.1.md` §4 (thí nghiệm), §7.4 (đóng băng). Chi tiết từng cờ: `EXPERIMENT_CODE_GUIDE.md` §7.
> - Checklist in ra giấy: `checklists/CL4_E0_15-16-12.md` (E0), `checklists/CL5_moi_phien_va_cuoi_ngay.md` (mỗi phiên + cuối ngày).
> - Đóng băng: `FREEZE_PROTOCOL.md`.
> - Ký hiệu: `$AWB` = file `awb_gains.json` của đúng kiểu đèn (trên Pi); `$PI` = `pi@<máy Pi>`; lệnh Pi chạy trong `embed/`, lệnh server/laptop chạy trong `server/` với `.venv`.

## 0. Luật cố định (áp dụng mọi phiên)

1. **Luôn chạy kèm `--servo-disabled`** (pan-tilt đã khóa, D1). Lệnh nào có `--pan`/`--tilt` ≠ 0 sẽ bị từ chối (mã 6).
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

## 1. Cập nhật Pi lên tag (CL3 rút gọn)

```bash
cd ~/<repo> && git fetch --tags && git checkout cita-capture-v1.4   # sau G4: cita-exp-v1.4
git describe --tags                                                 # ghi vào nhật ký rig
cd embed && python tools/capture_session.py --exp TEST --servo-disabled --dry-run burst --n 2
```

So cài đặt camera v1.2 và v1.4 (một lần, khi lên tag mới): chạy cùng lệnh `burst --n 2` ở hai tag, rồi

```bash
python tools/compare_manifests.py data/sessions/TEST/<phiên v1.2> data/sessions/TEST/<phiên v1.4>
```

Độ phân giải, định dạng, exposure, gain, AWB gains, LensPosition phải **giống hệt** (mã 0).

### 1.1 Kiểm tra trước E2 (R; sau khi Pi đã ở tag mới; G3b mục 9)

Ký hiệu: trên Pi `PY=~/venvs/cita/bin/python`, thư mục `~/<repo>/embed` (runner dùng `--pi-out data/sessions`, tức `embed/data/sessions`; mặc định của `capture_session` là `embed/device_agent/data/sessions`); trên laptop thư mục `server/`, `$PI=cita@cita-rig.local`; `<d->`, `<d+>` = số đo vạch (CL4), ví dụ `--x-range-mm=-50,130`. Ghi mọi kết quả vào nhật ký rig.

**A. CL3 rút gọn (trên Pi)**

```bash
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
    --x-range-mm=<..> --z-range-mm=<..> --dry-run --n-trials 1 --run-id E2r_dryrun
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

## 2. E0 (15–16/12, CL4)

```bash
# Pi – AWB mỗi kiểu đèn
python tools/capture_session.py --exp E0 --lighting L1 awb --awb-out data/sessions/awb_L1.json
# Pi – E0.6 lưới X và Z (GT-A); về vạch cuối phiên
python tools/capture_session.py --exp E0.6 --painting-id P000 --lighting L1 --distance-cm 65 --servo-disabled \
    --x-range-mm=<..> --z-range-mm=<..> --awb-from $AWB --i-know-hardware-moves grid --x -40,-20,-10,0,10,20,40 --z 0 --frames 3
python tools/capture_session.py --exp E0.6 ... grid --x 0 --z -20,-10,0,10,20 --frames 3
# Pi – E0.2/E0.3 (VCE) và golden stereo
python tools/capture_session.py --exp E0.3 ... --servo-disabled grid --x -20,0,20 --z -10,0,10 --frames 3 --with-stereo
```

```bash
# laptop – tối 16/12 (P)
python tools/experiments/fit_gt_odometry.py --session data/sessions/E0.6/<lưới X> data/sessions/E0.6/<lưới Z> \
    --out configs/rig/gt_odometry.yaml
python tools/experiments/e0_noise.py ...            # -> configs/noise_model.yaml (EXPERIMENT_CODE_GUIDE §E0.3)
python tools/experiments/e0_stereo_check.py ...     # -> nguồn golden
```

Ghi các quyết định vào `CHANGELOG_CITA.md`, rồi P tạo tag `cita-params-v2.1` **trước** mọi lần đánh giá E1/E2/E3. Trục Z thật (theo `a_z`) ghi vào `FRAMES_AND_UNITS.md` §5.1.

## 3. E1 (CL5)

```bash
# Pi – mỗi tranh × đèn một phiên, sau `jog --at-mark`
python tools/capture_session.py --exp E1 --painting-id P101 --lighting L1 --distance-cm 65 --split test \
    --servo-disabled --x-range-mm=<..> --z-range-mm=<..> --awb-from $AWB --i-know-hardware-moves \
    grid --x <mức PLAN> --z <mức PLAN> --frames 3 --with-stereo
# laptop
python tools/experiments/replay_pose.py --session data/sessions/E1/<id> \
    --methods M1,M2,M2-full,M3,M4,M4-jitter,M4-T,M4-T-hard,M5,M5-T --noise-model configs/noise_model.yaml --run-id E1_<id>
python tools/experiments/eval_pose.py --logs "logs/experiments/E1/E1_*.jsonl" --out results/E1/eval \
    --gt both --gt-odometry configs/rig/gt_odometry.yaml
```

## 4. E3 (val 16/12, test 17–18/12; CL5)

```bash
# Pi – mỗi giai đoạn S0/S1/S2: lệch 0 ×3 + các mức tịnh tiến của PLAN (tự về vạch)
python tools/capture_session.py --exp E3 --painting-id P101 --lighting L1 --split test --servo-disabled \
    --x-range-mm=<..> --z-range-mm=<..> --awb-from $AWB --i-know-hardware-moves grid --x 0,2,5,10,20 --z 0 --frames 1
# laptop – dựng cặp (pairs.json + GT), sinh cặp quay bán tổng hợp, RỒI đo offset (lệnh đo cũng điền góc của cặp quay)
python tools/experiments/make_rotation_pairs.py pairs --pairs data/E3/test_P101 --angles 0.5,1,2,4 --axes yaw,pitch
python tools/experiments/measure_pair_offsets.py --pairs data/E3/test_P101 --gt-odometry configs/rig/gt_odometry.yaml \
    --surface glossy --lighting L1 --print-id P101
# ngưỡng (chỉ val) -> tag cita-thresholds-v2.1 -> test MỘT lần
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_* --split val --pipeline P2 --out configs/thresholds_P2.yaml
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_* --split val --pipeline PN --out configs/thresholds_PN.yaml
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_* --split val --pipeline PN+ --out configs/thresholds_PN+.yaml
python tools/experiments/replay_change.py --pairs data/E3/test_* --pipelines P0,P1,P2,PN,PN+ \
    --thresholds configs/thresholds_P2.yaml configs/thresholds_PN.yaml configs/thresholds_PN+.yaml --run-id E3_test
python tools/experiments/eval_change.py --logs logs/experiments/E3/E3_test.jsonl --pairs data/E3/test_* \
    data/E3/replacement_* --out results/E3/eval
```

Gói `AIInputPackage` của test chỉ bàn giao **sau khi** mô hình AI đã đóng băng (PLAN §5).

## 5. E2 (19/12; laptop điều phối, không server/MQTT/DB)

```bash
# 0) thử: ảo, rồi lệnh thật với phần cứng giả trên Pi
python tools/experiments/run_replacement_trials.py --painting P101 --virtual --n-trials 2 --log-root /tmp/cita/logs
python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E3/<golden S0 P101> \
    --pi $PI --pi-embed /home/pi/<repo>/embed --pi-python /home/pi/<venv>/bin/python --x-range-mm=<..> --z-range-mm=<..> --dry-run --n-trials 1
# 1) thật: mỗi tranh 12 lượt, 2 người luân phiên (tool tự chạy `jog --at-mark` sau khi người vận hành xác nhận)
python tools/experiments/run_replacement_trials.py --painting P101 --golden data/sessions/E3/<golden S0 P101> \
    --pi $PI --pi-embed /home/pi/<repo>/embed --pi-python /home/pi/<venv>/bin/python --awb-from <$AWB trên Pi> \
    --gt-odometry configs/rig/gt_odometry.yaml --noise-model configs/noise_model.yaml \
    --x-range-mm=<..> --z-range-mm=<..> --operators A,B --n-trials 12 --seed 2027 \
    --pairs-out data/E3/replacement_P101 --change-gt <cita.change_gt.v1 của P101> --run-id E2r_P101
# 2) đánh giá (τ*_t lấy từ eval E3: P2, glossy, L1)
python tools/experiments/eval_replacement.py --logs "logs/experiments/E2r/E2r_*.jsonl" --e3-eval results/E3/eval.json \
    --out results/E2/eval_replacement
```

Nếu G3b trễ: chạy tay theo PLAN §8 (`manual` + `guide_placement` + `jog`), `eval_replacement` chạy sau.

## 6. Bảng, hình, đóng băng

```bash
python tools/experiments/make_tables.py --eval results/E1/eval.json results/E3/eval.json --out results/tables/all
python tools/experiments/make_figures.py --e1 results/E1/eval.json --e1-gt odometry --e3 results/E3/eval.json \
    --e2r results/E2/eval_replacement.json --out results/figures
```

Rồi làm theo `FREEZE_PROTOCOL.md` (`freeze_data`, `freeze_results`, tag `cita-data-v1`, `cita-results-v1`).
