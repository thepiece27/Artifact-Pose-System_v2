# RUNBOOK – lệnh từng bước cho E3 và E2 mini (giao thức v2.3)

> - Giao thức: `PLAN_v2.3.md`. Sổ việc: `SO_THI_NGHIEM.md`. Đóng băng: `FREEZE_PROTOCOL.md`.
> - `<repo>` = `Artifact-Pose-System_v2`. Lệnh Pi chạy trong `~/<repo>/embed`; lệnh laptop chạy trong `server/`, PowerShell, đã bật `.venv`. Chi tiết từng cờ: `python <công cụ> --help`.
> - Số mục 4.x giữ như cũ. Mục 2 (E0), 3 (E1), 5 (E2 cũ) đã bỏ.
> - **Thử sáng: đọc mục 0, làm 0.2, 1, 4.0, rồi 4.1.**

## 0. Luật cố định (áp dụng mọi phiên)

1. **Luôn chạy kèm `--servo-disabled`** (đã tháo pan-tilt). Thiếu cờ này công cụ dừng ngay vì không có bo servo; `--pan`/`--tilt` ≠ 0 bị từ chối (mã 6).
2. **`jog --at-mark`** (báo cho công cụ biết xe đang ở vạch): chạy ở **đầu mỗi phiên**, **sau khi nhìn thấy** bàn trượt nằm đúng vạch; chạy lại **sau mỗi lần tắt nguồn** Pi/driver và **sau mỗi lần đẩy bàn trượt bằng tay**.
3. **Không có công tắc hành trình.** Vị trí slider chỉ đúng nếu bàn trượt ở vạch lúc `--at-mark`. Mỗi lần `jog` in vị trí hiện tại so với vạch (X, Z): đối chiếu với vạch thật trước khi chạy lệnh tiếp; hai bên khác nhau thì tin vạch thật.
4. **Không dùng lệnh `stereo` của app** (`main_app.py`, qua MQTT/server) trên rig thật: lệnh này không giới hạn hành trình, có thể **đâm đầu ray**. Không chạy `main_app` cùng lúc với `capture_session`: cả hai cùng điều khiển GPIO và camera.
5. Mọi lệnh có di chuyển kèm `--x-range-mm=MIN,MAX --z-range-mm=MIN,MAX`, đo từ vạch: khoảng trống thật tới hai đầu ray trừ 10 mm (`$C` ở mục 1 đã có). Vi phạm → mã 6, không động cơ nào chạy. **Không** nới quá khoảng trống thật.
6. Thử lệnh mới bằng `--dry-run` (thay cho `--i-know-hardware-moves`) với đúng tham số, đọc dòng `[PLAN]`, rồi mới chạy thật.
7. Không xóa phiên lỗi: ghi `excluded` + lý do vào `data/sessions/excluded.json` (`cita.excluded.v1`, xem `FREEZE_PROTOCOL.md`).
8. Vị trí `jog` nằm trong `<out>/jog_log.jsonl`: mọi lệnh của một phiên phải dùng **cùng `--out`** (mặc định `device_agent/data/sessions`; các lệnh ở mục 4 đều dùng mặc định).
9. Mã thoát của `capture_session`: 2 thiếu `--i-know-hardware-moves`, 3 không xác nhận, 4 thiếu AWB, 5 thiếu dung lượng, 6 yêu cầu di chuyển không hợp lệ (servo / hành trình).
10. **Camera không được tháo, kê hay xoay** từ E0 tới hết E2 mini (PLAN §18.5): vạch sơn ở ốc còn khớp; chiều cao tâm ống kính = ___ mm như nhật ký rig. Lệch → **DỪNG, báo P**.
11. **Phần cứng:** Raspberry Pi 4B 4 GB; Camera Module 3 (IMX708) bắt vít cố định trên xe trượt; hai slider X, Z với driver TB6600, nguồn 20 V riêng.

### 0.1 Nguồn và dây ⚠

- **Bật:** nguồn Pi trước, chờ khởi động xong → bật 20 V → kiểm đèn trên driver.
- **Tắt:** dừng chương trình → tắt 20 V → `sudo shutdown -h now` → đèn xanh trên Pi tắt hẳn → rút nguồn Pi.
- **Không** cắm hay rút dây motor, dây tín hiệu khi 20 V đang bật. Không để 20 V chạm chân nào của Pi. Cực AC của nguồn phải có nắp che.
- Xe kêu lạ hoặc sắp chạm đầu ray: tắt 20 V **ngay** và `Ctrl+C`.
- Motor, driver nóng tới mức không giữ tay được: dừng, giảm dòng một nấc, ghi nhật ký.

| Từ | Tới Pi (BCM) | Chân vật lý |
|---|---|---|
| TB6600-X PUL+ / DIR+ | GPIO17 / GPIO27 | 11 / 13 |
| TB6600-Z PUL+ / DIR+ | GPIO22 / GPIO23 | 15 / 16 |
| PUL−, DIR− của cả hai | GND | 14 |
| ENA± | không nối (motor luôn giữ lực) | – |

- DIP của TB6600: vi bước **32** (800 bước/mm); dòng giữ như đang đặt.
- Vạch: giữ như lúc E0. Buộc phải dời: tắt 20 V, đẩy xe bằng tay, dán vạch mới, đo lại khoảng trống, sửa `XR`, `ZR` ở mục 1, bật 20 V, `jog --at-mark`.

### 0.2 Mỗi phiên và cuối ngày

**Trước phiên**
- Bàn trượt ở vạch X và Z (nhìn tận mắt); camera đúng luật 10; cáp camera còn chùng ở hai đầu hành trình.
- Đèn L1 đúng vạch, bật đủ 10 phút; rèm đóng; đúng file AWB.
- Bản in đã vào chặn góc; tấm mốc cố định; tranh và bảng GT nằm trọn khung hình.
- Nhật ký giấy: mã phiên, giờ, người vận hành.

**Trong phiên**
- Không chạm bàn, giá; không đi qua giữa đèn và tranh.
- Phiên đứt giữa chừng: đưa xe về vạch, `jog --at-mark`, chụp lại thành phiên mới (`SUF=_r2`), ghi phiên dở vào `excluded.json`.

**Sau phiên**
- Bàn trượt về đúng vạch; lệch thì ghi lại độ lệch và báo P. Phiên có `manifest.json`, đủ số khung.

**Nhật ký hư hại** (ghi trước khi chụp S1, mỗi hư hại một dòng): loại; vị trí (mm, tính từ góc tranh); kích thước (mm); ảnh cận cảnh; người tạo; giờ. Mỗi bản 2–4 hư hại, ít nhất một cái < 5 mm.

**Cuối ngày**

```bash
# Pi: danh sách sha256
cd ~/Artifact-Pose-System_v2/embed/device_agent/data/sessions && find . -type f -print0 | xargs -0 sha256sum > ~/sums_$(date +%F).txt
# laptop, Git Bash, trong server/data/sessions, sau khi đã chép các phiên về (sửa ngày): không in dòng nào = đạt
scp cita@cita-rig.local:sums_2026-12-26.txt . && sha256sum -c sums_2026-12-26.txt | grep -v ': OK$'
```

- Chép thêm một bản ra ổ ngoài. Chỉ xóa trên Pi khi đã có đủ hai bản và kiểm sha256 đạt.

## 1. Pi (code giữ nguyên, không cập nhật)

- Pi giữ nguyên code `31fc3e3`. `embed/` không đổi từ commit đó tới nay nên E3 và E2 mini **không cần cập nhật Pi**.
- Đầu mỗi ngày chụp:

```bash
# Pi
cd ~/Artifact-Pose-System_v2               # sửa nếu thư mục khác
git log -1 --format=%h                   # phải là 31fc3e3 (mọi manifest E0 cũng ghi mã này); khác thì DỪNG, báo P
git status --short                       # không được có file code bị sửa; có thì DỪNG, báo P
rpicam-hello -t 2000                     # camera hiện hình 2 giây, không lỗi
cat ~/cita_env.sh                        # phải có các dòng như khối dưới
```

```bash
# ~/cita_env.sh (đã tạo khi làm E0; mất thì tạo lại). XR, ZR = khoảng trống ĐO ĐƯỢC từ vạch tới đầu ray, trừ 10 mm mỗi phía
export REPO=~/Artifact-Pose-System_v2 PY=~/venvs/cita/bin/python OP=SUA_TEN     # tên không dấu, không khoảng trắng; sửa REPO nếu thư mục khác
export XR=SUA_SO_NAY ZR=SUA_SO_NAY     # dạng -50,130: khoảng trống phía (-) là 60, phía (+) là 140
export C="--servo-disabled --x-range-mm=$XR --z-range-mm=$ZR --operator $OP --i-know-hardware-moves --confirm-envelope"
export D="--servo-disabled --x-range-mm=$XR --z-range-mm=$ZR --operator $OP --dry-run"
cd $REPO/embed
```

- Thử slider sau khi bật nguồn (đã `source ~/cita_env.sh`, xe đang ở vạch): `$PY tools/capture_session.py --exp CHK $C jog --at-mark`, rồi đổi phần cuối thành `jog --x 5`, `jog --x -5` (tương tự `--z`). Xe phải về đúng vạch; không về → **DỪNG, báo P**.

## 4. E3 – giao thức v2.3 (PLAN §17; chỉ đèn L1)

Luật của mục này:
- Pi giữ nguyên code (mục 1), không cập nhật.
- Bật đèn L1 ít nhất 10 phút trước ảnh đầu [GĐ]; không dời đèn, rig, tấm mốc từ (i) tới hết (iii); chỉ E2 mini (4.5b) được nhấc rig, sau khi mọi bản test đã xong S1. Không dời bản in từ S0 tới S1 của nó.
- Một mức phơi sáng cho mọi bản (mờ, bóng), val và test. Mức là bội số của 10 ms (đèn điện lưới 50 Hz).
- Phiên lỗi: không xóa; ghi `excluded.json` rồi chụp lại với `SUF=_r2`, ví dụ `SUF=_r2 val_s0 P021`.

### 4.0 Chuẩn bị (Pi, mỗi lần mở cửa sổ mới; trong `tmux`)

```bash
source ~/cita_env.sh                               # có $PY, $C (gồm --servo-disabled, giới hạn hành trình) và cd vào embed/
AWB=data/sessions/awb_L1_1712b.json; ls -l $AWB    # KHÔNG dùng awb_L1_1712.json (màu đèn cũ, excluded)
echo "$C"                                          # X phải chứa -2..20, Z phải chứa 0..20
df -h .                                            # cột Avail >= 10G: cả đợt 714 khung ~ 6,0-6,9 GB, thêm 20 % chụp lại và 1 GB cho phép kiểm của công cụ [GĐ]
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
# ROI tranh: mở ảnh golden bằng Paint, đọc pixel 4 góc tại MÉP TỜ A3 (trên-trái; trên-phải; dưới-phải; dưới-trái); 420,297 = cỡ tờ A3 (mm), không đo bằng thước
python tools/experiments/define_roi.py --image data/sessions/E3.EXP/EXP_P201_020/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm 420,297 --out data/E3/roi/P201_exp.json
python tools/experiments/define_roi.py --image data/sessions/E3.EXP/EXP_P022_020/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm 420,297 --out data/E3/roi/P022_exp.json
# mở data/E3/roi/P201_exp.png và P022_exp.png: khung vàng phải trùng mép tờ A3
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

**Ngoại lệ duy nhất** (PLAN §17.8): sau lần sửa P2 duy nhất, đạt hay không đạt G1 vẫn tạo hư hại và chụp S1 của P021, P022 như bình thường. Bản đã bị tháo khỏi giá trong lúc chờ sửa thì chụp lại S0 trước khi tạo hư hại.

### 4.3 Laptop: cổng G1 ngay sau S0 của từng bản val

```powershell
# thay P021 / matte bằng bản đang chụp: P000 matte, P201 glossy, P021 matte, P022 glossy
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P021_S0_*" data/sessions/E3/
python tools/experiments/define_roi.py --image data/sessions/E3/P021_S0_X/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm 420,297 --out data/E3/roi/P021.json
python tools/experiments/check_exposure.py --sessions "data/sessions/E3/P021_S0_*" --roi P021=data/E3/roi/P021.json
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z --roi data/E3/roi/P021.json --surface matte --split val --print-id P021 --lighting L1 --out data/E3/val_P021 --g1
```

- `PASS` (P2 ≥ 95 %, tức ≥ 38/39 khung) → tạo hư hại tại chỗ, ghi nhật ký hư hại (0.2), chụp S1. P000, P201 không có S1.
- `FAIL` → **DỪNG, chưa tạo hư hại, báo P** kèm bảng in ra (có cả PN); làm tiếp theo PLAN §17.8.
- Cột P0 trong bảng G1: không cần xem (đã bỏ P0 khỏi bài, PLAN §17.1); công cụ vẫn in vì code đã đóng băng.
- Mỗi lần gắn lại bản in phải làm ROI mới; không dùng lại `*_exp.json`.

### 4.4 Laptop: nhãn hư hại và ngưỡng (sau khi xong val)

```powershell
# (a) nhãn, cho P021 (matte) rồi P022 (glossy)
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P021_S1_*" data/sessions/E3/
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z --s1 data/sessions/E3/P021_S1_X data/sessions/E3/P021_S1_Z --roi data/E3/roi/P021.json --surface matte --export-label data/E3/label/P021.png
# hai người, mỗi người tự mở data/E3/label/P021.png (đã căn về golden), đọc hộp từng hư hại, ghi file riêng:
#   data/E3/label/P021_nguoi1.csv và data/E3/label/P021_nguoi2.csv, dòng đầu: x1,y1,x2,y2,type,size_mm
# DỪNG tới khi cả hai file đã xong (thiếu một file thì lệnh báo lỗi), rồi so; bảng gồm mọi bản có trong thư mục:
python tools/experiments/compare_labels.py "data/E3/label/P*_nguoi1.csv" --out results/E3/label_agreement.csv
# chốt: chép file người 1, rồi MỞ file final sửa các hộp lệch theo nhật ký hư hại (luật ở dưới)
Copy-Item data/E3/label/P021_nguoi1.csv data/E3/label/P021_final.csv
# DỪNG tới khi đã sửa xong file final:
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P021_S0_X data/sessions/E3/P021_S0_Z --s1 data/sessions/E3/P021_S1_X data/sessions/E3/P021_S1_Z --roi data/E3/roi/P021.json --surface matte --damage data/E3/label/P021_final.csv --out data/E3/val_P021 --force

# (b) ngưỡng của P2 và PN: S0, |X| <= 2 mm, Z = 0 của 4 bản val = 60 cặp, 12 vị trí (khung cùng vị trí KHÔNG độc lập)
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_P000 data/E3/val_P201 data/E3/val_P021 data/E3/val_P022 --split val --pipeline P2 --max-offset-mm 2 --out configs/thresholds.yaml
python tools/experiments/calibrate_thresholds.py --pairs data/E3/val_P000 data/E3/val_P201 data/E3/val_P021 data/E3/val_P022 --split val --pipeline PN --max-offset-mm 2 --out configs/thresholds_PN.yaml
```

**Luật gán nhãn** (val và test như nhau):
- Hai người gán độc lập: không xem file của nhau, chưa xem bất kỳ kết quả nào của P2, PN.
- Bảng in ra cho mỗi bản: `mean_iou` = IoU trung bình của các hộp khớp; `unmatched` = số hộp chỉ một người vẽ, số dòng nằm ở `only_nguoi1_lines`, `only_nguoi2_lines`. Không sửa file của hai người sau khi đã so.
- Hộp khớp: giữ hộp của người 1. Hộp lệch: đối chiếu nhật ký hư hại (0.2); có trong nhật ký thì giữ, không có thì bỏ. Hư hại có trong nhật ký mà cả hai không vẽ, hoặc nhật ký không đủ để quyết: người thứ ba quyết. Ghi lý do từng hộp vào nhật ký.
- Chốt `<bản>_final.csv` **trước khi chạy 4.6**, sau đó không sửa. **Chỉ file `_final.csv` được đưa vào `--damage`.**

**Ngưỡng:**
- Đọc dòng `registration failed: ...` và `n_unchanged_val` trong file ngưỡng: phải là 60 trừ số cặp căn hỏng. Có `WARNING` → báo P.
- Công cụ dừng vì ngưỡng ở đầu lưới (`FIRST value of the grid`) thì báo P; không tự đổi `--tau-grid`.
- P commit hai file ngưỡng và tạo tag ngưỡng **trước khi chạy bất kỳ lệnh nào của 4.6**.

### 4.5 (iii) Test S0 và S1: 7 bản, chụp đúng thứ tự

Trước khi chụp: P đã tạo tag `cita-protocol-v2.3`.

```bash
# Pi (đã làm 4.0); US = ĐÚNG mức của val
US=SUA_SO_NAY
# lặp cho từng bản, theo thứ tự: P101 P102 P011 P012 P013 P103 P104
# thiếu giờ: bỏ P013, rồi P012, rồi P011; hai cặp P101:P102 và P103:P104 luôn phải đủ S0 và S1
P=P101
$PY tools/capture_session.py --exp E3 $C jog --at-mark      # sau khi gắn bản và nhìn xe đúng vạch
test_s0 $P
# laptop kiểm S0 (dưới); đạt thì tạo hư hại TẠI CHỖ, không dời bản in, ghi nhật ký, rồi:
test_s1 $P
# P104 là bản cuối: xong test_s1 thì GIỮ NGUYÊN bản in trên giá, sang 4.5b
```

```powershell
# laptop, kiểm S0 trước khi tạo hư hại (matte: P101 P011 P012 P013 P103; glossy: P102 P104)
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P101_S0_*" data/sessions/E3/
python tools/experiments/define_roi.py --image data/sessions/E3/P101_S0_X/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm 420,297 --out data/E3/roi/P101.json
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P101_S0_X data/sessions/E3/P101_S0_Z --roi data/E3/roi/P101.json --surface matte --split test --print-id P101 --lighting L1 --out data/E3/test_P101
```

- Lệnh cuối phải in `24 pairs S0` (kiểm hash, phơi sáng, AWB, cỡ ảnh). **Không** chạy `--g1`, `replay_change`, `eval_*` trên bản test ở bước này: tỉ lệ căn hỏng cũng là kết quả test.
- Chụp xong cả hai giai đoạn: làm nhãn như 4.4 (a) (hai người, rồi `<bản>_final.csv`), đổi `val_` thành `test_`. Kết quả phải là `24 pairs S0, 24 pairs S1`.
- Thiếu giờ: bỏ P013, rồi P012, rồi P011; quyết định trước khi gắn bản đó, để còn đủ giờ cho P103, P104 (S0, S1) và E2 mini. Ghi số bản chốt vào CHANGELOG **trước** 4.6.

### 4.5b E2 mini (PLAN §17.10): P104 trước, P103 sau

Thứ tự: P103 (S0, S1) → P104 (S0, S1) → kiểm S1 cả hai trên laptop → E2 mini trên P104 → gắn lại P103, chụp golden mới → E2 mini trên P103.

**Trước khi nhấc rig:** chép `P103_S1_*`, `P104_S1_*` về laptop, chạy `--export-label` như 4.4 (a) cho cả hai, mở ảnh xem đạt. Nhấc rig rồi thì **không chụp lại S1 được** (S1 của P103 đã không chụp lại được từ lúc tháo bản).

```bash
# Pi, cùng cửa sổ với 4.5 (đã có US, cap)
e2m() {   # e2m <bản> [từ lần] [tới lần]: 10 lần đặt lại, mỗi lần một phiên 3 khung; Ctrl+C để dừng, `e2m P104 4` để chạy tiếp từ lần 4
  local i; for i in $(seq -f %02g ${2:-1} ${3:-10}); do
    cap $1 test ${1}_R$i manual --label R$i --frames 3 \
        --prompt "Lan $i/10: nhac HAN rig ra, dat lai theo vach, xe o dung vach, cho het rung" || break
  done
}
e2m P104                                                    # bản P104 còn nguyên trên giá từ S1
# xong P104: đặt rig theo vạch, tháo P104, gắn lại P103, nhìn xe đúng vạch, rồi:
$PY tools/capture_session.py --exp E3 $C jog --at-mark
cap P103 test P103_G2 grid --x 0 --z 0 --frames 1           # golden MỚI tại vạch (3 golden + 1 khung), trước lần nhấc rig đầu tiên
e2m P103
```

- Lệnh `manual` không chạy động cơ và **không tự chờ hết rung** (`--settle-s` không có tác dụng ở đây): buông tay, đợi ít nhất 5 giây [GĐ] rồi mới bấm Enter.
- Nhấc rig: không rút dây; phải rút thì tắt nguồn 20 V trước.
- Xe bị đẩy khỏi vạch khi nhấc: đẩy về đúng vạch bằng tay rồi mới bấm Enter.
- Đặt theo vạch như bình thường, **không xem ảnh để chỉnh**, không chụp lại vì thấy lệch.
- Từ lúc chụp `P103_G2` tới hết 10 lần của P103: không chạm vào bản in và tấm mốc.
- Hỏng kỹ thuật (camera lỗi, bản in hoặc tấm mốc bị xê dịch): ghi `excluded.json`, chụp lại đúng lần đó: `SUF=_r2 e2m P104 3 3`.

### 4.6 Laptop: chạy test một lần (sau khi khóa ngưỡng và số bản)

```powershell
# danh sách bản đã chốt; bỏ bản nào thì bớt ở đây và sửa hai khoảng $T[...] bên dưới
$T = "P101","P102","P011","P012","P013","P103","P104" | ForEach-Object { "data/E3/test_$_" }
python tools/experiments/measure_pair_offsets.py --pairs $T
# replay: tối đa khoảng 20 s một cặp ảnh (đo trên laptop này khi còn chạy cả P0; P2, PN chưa đo riêng) -> 7 bản (336 cặp ảnh) không quá ~ 2 giờ. Chạy 2 cửa sổ:
python tools/experiments/replay_change.py --pairs $T[0..3] --pipelines P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e3_test_a --out-dir results/E3/replay
python tools/experiments/replay_change.py --pairs $T[4..6] --pipelines P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e3_test_b --out-dir results/E3/replay
# xong cả hai:
python tools/experiments/eval_e3_prints.py --logs logs/experiments/E3/e3_test_a.jsonl logs/experiments/E3/e3_test_b.jsonl --pairs $T --pairing P101:P102,P103:P104 --out results/E3/prints
python tools/experiments/make_figures.py --e3-prints results/E3/prints.csv --out results/figures --lang vi
```

Val, **chỉ để lấy độ dốc H2b** của 2 cặp val (4 bản, 204 cặp ảnh, không quá ~ 1,2 giờ):

```powershell
$V = "P000","P201","P021","P022" | ForEach-Object { "data/E3/val_$_" }
python tools/experiments/replay_change.py --pairs $V --pipelines P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e3_val --out-dir results/E3/replay
python tools/experiments/eval_e3_prints.py --logs logs/experiments/E3/e3_val.jsonl --pairs $V --pairing P000:P201,P021:P022 --out results/E3/prints_val
python tools/experiments/make_figures.py --e3-prints results/E3/prints_val.csv --out results/figures/val --lang vi
```

- **Từ val chỉ lấy độ dốc**, không báo báo giả, recall, F1: ngưỡng được chọn trên chính các bản này.
- Độ dốc từng cặp: `slope_matte`, `slope_glossy` trong khối `h2b` của `prints.json` (test) và `prints_val.json` (val, ghi rõ là val). Không gộp 4 cặp (PLAN §17.7).
- Công cụ vẫn in `one-sided p` và `smallest attainable` vì code đã đóng băng: **không đưa vào bài**, H2b chỉ mô tả.
- Lưới X của val có thêm X = −2, tính là 2 mm.

- `matplotlib` không có trong `.venv`: lệnh cuối ghi CSV và `plot_figures.py`, in sẵn lệnh để vẽ bằng Python khác.
- Cửa sổ thứ hai phải dán lại dòng `$T = ...`. Không chạy lại vào cùng `--run-id`: log ghi nối tiếp và công cụ sẽ từ chối bản ghi trùng.
- Muốn thử chuỗi lệnh trước: chạy khối val trước khối test (sau khi đã khóa ngưỡng).

### 4.7 Laptop: E2 mini (sau 4.6; dùng lại ngưỡng của E3)

```powershell
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P104_R*" data/sessions/E3/
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P103_G2" data/sessions/E3/
scp -r "cita@cita-rig.local:~/<repo>/embed/device_agent/data/sessions/E3/P103_R*" data/sessions/E3/
# P104: golden = S0, ROI và nhãn của E3
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P104_S0_X --manual "data/sessions/E3/P104_R*" --roi data/E3/roi/P104.json --surface glossy --split test --print-id P104 --lighting L1 --damage data/E3/label/P104_final.csv --out data/E3/e2mini_P104
# P103: golden MỚI, ROI mới, GT rỗng (--no-damage thay cho --damage)
python tools/experiments/define_roi.py --image data/sessions/E3/P103_G2/f00000_g_0.png --polygon "x1,y1;x2,y2;x3,y3;x4,y4" --size-mm 420,297 --out data/E3/roi/P103_G2.json
python tools/experiments/build_e3_pairs.py --s0 data/sessions/E3/P103_G2 --manual "data/sessions/E3/P103_R*" --roi data/E3/roi/P103_G2.json --surface matte --split test --print-id P103 --lighting L1 --no-damage --out data/E3/e2mini_P103
python tools/experiments/measure_pair_offsets.py --pairs data/E3/e2mini_P104 data/E3/e2mini_P103
python tools/experiments/replay_change.py --pairs data/E3/e2mini_P104 data/E3/e2mini_P103 --pipelines P2,PN --thresholds configs/thresholds.yaml configs/thresholds_PN.yaml --run-id e2mini --out-dir results/E3/replay
python tools/experiments/eval_e3_prints.py --logs logs/experiments/E3/e2mini.jsonl --pairs data/E3/e2mini_P104 data/E3/e2mini_P103 --e2-mini --out results/E3/e2mini
```

- Hai lệnh `build` phải in `10 re-placements, 0 pairs S0, 30 pairs S1`.
- Báo `... twice`: có cả phiên hỏng lẫn phiên chụp lại của cùng một lần. Liệt kê phiên cần dùng, bỏ phiên đã ghi `excluded` (ví dụ lần 3): `$R = Get-ChildItem data/sessions/E3/P104_R* | Where-Object Name -ne "P104_R03" | ForEach-Object FullName`, rồi `--manual $R`.
- Kết quả: `results/E3/e2mini.csv` (một dòng cho mỗi lần đặt × pipeline) và `.json` (tổng theo bản in). Cột recall của P103 là `-`: không có hư hại mới để tìm. Độ lệch theo bảng GT **có thể sai tới khoảng 3 mm**; chỉ mô tả, không kiểm định.
- Không dùng công cụ của E2 cũ (`run_replacement_trials`, `eval_replacement`).

## 6. Khóa dữ liệu và đóng băng

```powershell
# (a) khóa dữ liệu (31/12), sau khi mọi phiên val, test, E2 mini đã chép về và excluded.json đã ghi đủ
python tools/experiments/freeze_data.py --root data/sessions --out data/DATA_MANIFEST.json
python tools/experiments/freeze_data.py --root data/sessions --verify data/DATA_MANIFEST.json     # chạy lại trên từng bản sao lưu
# (b) đóng băng kết quả, sau 4.6 và 4.7, cây git sạch
python tools/experiments/freeze_results.py --results results --out results/RESULTS_MANIFEST.json --data-manifest data/DATA_MANIFEST.json
```

- Hình 2: lệnh `make_figures.py` ở 4.6. Bảng 1, 2: lấy từ `results/E3/prints.json`, `e2mini.json`, không nhập số tay.
- Tag do P tạo, thứ tự và điều kiện: `FREEZE_PROTOCOL.md`.

## 7. Sự cố thường gặp

| Triệu chứng | Cách xử lý |
|---|---|
| Không thấy camera, `rpicam-hello` lỗi | Tắt nguồn, cắm lại cáp CSI; `dmesg \| grep -i imx708` |
| Camera bận | Chương trình khác giữ camera: `pgrep -af main_app` |
| Motor không quay | 20 V chưa bật; dây PUL/DIR hoặc GND sai chân (0.1) |
| Motor rung, kêu, không chạy | Cặp cuộn dây sai hoặc dòng quá thấp; báo P |
| Đi sai quãng đường | DIP vi bước khác 32 |
| Mã 4 (thiếu AWB) | Đang đứng sai thư mục (`pwd` phải là `embed/`) hoặc sai đường dẫn `$AWB` |
| Mã 5, thẻ đầy | Chép về laptop, kiểm sha256; chưa đủ hai bản thì không xóa |
| Báo session-id đã tồn tại | Công cụ không ghi đè: chụp lại với `SUF=_r2` |
| Mất SSH | SSH lại → `tmux attach` → làm lại 4.0. Lệnh đã đứt giữa chừng: như "phiên đứt" ở 0.2 |
| Mất điện | Tắt hết; bật Pi trước, 20 V sau; đưa xe về vạch; `jog --at-mark` |
| `cita-rig.local` không tìm thấy | Dùng địa chỉ IP của Pi |
| `numpy.dtype size changed` | `~/venvs/cita/bin/pip uninstall -y numpy` (numpy phải là bản cài bằng apt) |
| Giờ trong manifest sai | Pi không có Internet: `sudo date -s "<ngày giờ>"`, ghi nhật ký |
