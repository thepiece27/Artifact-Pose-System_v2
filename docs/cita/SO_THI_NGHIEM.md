# Sổ thí nghiệm – bài ICCITX.0 (hạn 15/1/2027), giao thức v2.3

> **Nộp:** PaperCept, mục tiêu 13/1, hạn 15/1 (AoE). Số trang chưa rõ, P đang hỏi; tạm tính 6 trang mẫu IEEE hai cột. **AI:** theo quy định IEEE, nội dung do AI tạo phải khai trong Acknowledgments (công cụ nào, phần nào, mức độ nào). **Cách ghi:** đánh dấu [x] khi xong, ghi ngày thật. Ô `___` = chưa có, **không điền số chưa đo**. Lệnh: `RUNBOOK_v2.md`, mục ghi trong cột "RB". `E3/` = `server/data/sessions/E3/`.

## 1. Việc, theo đúng thứ tự

| ☐ | Việc | Bản in | Ngày | RB | Đầu ra | Đạt khi |
|---|---|---|---|---|---|---|
| [ ] | Thử sáng | P201, P022 | ___ (trước val) | 4.1 | mức `US = ___`, ghi CHANGELOG | mọi ảnh cháy < 0,5%; phơi sáng thực đo sai ≤ 1% |
| [ ] | Val S0 + **cổng G1** | P000, P201, P021, P022 | ___ (G1: tối 26/12) | 4.2, 4.3 | `E3/P*_S0_*`, `data/E3/val_*` | P2 căn được ≥ 95% khung trên **từng** bản |
| [ ] | Val S1 + nhãn val | P021, P022 | ___ | 4.2, 4.4 (a) | `data/E3/label/P02*_final.csv` | hai người gán riêng; `39 pairs S0, 24 pairs S1` mỗi bản |
| [ ] | Chọn ngưỡng P2, PN | 4 bản val, S0, \|X\| ≤ 2 mm | ___ | 4.4 (b) | `configs/thresholds.yaml`, `thresholds_PN.yaml` | không có `WARNING` |
| [ ] | Tag (P tạo) | – | ___ (trước ảnh test đầu tiên) | 4.4, 4.5 | `cita-protocol-v2.3`, `cita-thresholds-v2.3` | cây git sạch |
| [ ] | **E3 test, 5 cặp** (đúng thứ tự) | [ ] P101:P102 · [ ] P103:P104 · [ ] P011:P111 · [ ] P013:P113 · [ ] P012:P112 | ___ | 4.5 | `E3/P1*`, `E3/P01*` | S0 in `24 pairs S0` trước khi tạo hư hại; S1 cặp cuối đạt trên laptop |
| [ ] | E2 mini, golden = S0 | P112 | ___ | 4.5b | `E3/P112_R01`…`R10` | 10 lần × 3 khung |
| [ ] | E2 mini, golden mới | P012 | ___ | 4.5b | `E3/P012_G2`, `P012_R01`…`R10` | 10 lần × 3 khung |
| [ ] | **Khóa dữ liệu** | tất cả | ___ (31/12) | 6 | `data/DATA_MANIFEST.json`; số cặp chốt = ___ | `--verify` in `OK`; 2 bản sao lưu |
| [ ] | Nhãn test | 10 bản test | ___ | 4.4 (a), 4.5 | `data/E3/label/P*_final.csv`, `data/E3/test_*`, `results/E3/label_agreement.csv` | hai người gán riêng; `24 pairs S0, 24 pairs S1` mỗi bản |
| [ ] | **Chạy test một lần** | 10 bản test; E2 mini | ___ | 4.6, 4.7 | `results/E3/prints.*`, `e2mini.*` | không thiếu, không trùng bản ghi |
| [ ] | Hình, bảng, đóng băng (**G2**) | – | ___ (G2: tối 4/1) | 4.6, 6 | `results/figures/`, `RESULTS_MANIFEST.json` | mọi số trong bài truy được về file |

- Thiếu giờ: dừng sau một cặp trọn vẹn; chốt số cặp **trước** khi chạy test. Dưới 5 cặp: H2b chỉ mô tả.

## 2. Bài cần gì

| Mục | Nội dung | File kết quả (trong `server/`) | Sinh bằng |
|---|---|---|---|
| Hình 1 | Rig và pipeline | – | vẽ tay, ảnh chụp rig |
| Hình 2 | Đường chịu lệch, mờ và bóng (F5) | `results/figures/F5_prints.csv` + hình | `make_figures.py --e3-prints results/E3/prints.csv` (4.6) |
| Hình 3 | Ví dụ ảnh: golden, ảnh lệch, vùng phát hiện | ảnh gốc trong `E3/`; vùng cắt ở `results/E3/replay/<run-id>/P2/<cặp>/ai_input/` | `replay_change.py` (4.6), ghép tay |
| Bảng 1 | P2 / PN / P0: căn hỏng, báo giả, recall, F1 | `results/E3/prints.json`, `prints.csv` | `eval_e3_prints.py` (4.6) |
| Bảng 2 | E2 mini | `results/E3/e2mini.json`, `e2mini.csv` | `eval_e3_prints.py --e2-mini` (4.7) |

## 3. Thông số hệ thống

| Thông số | Giá trị | Nguồn trong repo |
|---|---|---|
| Máy trên rig, camera | Raspberry Pi 4B 4 GB; Camera Module 3 (IMX708) | `RUNBOOK_v2.md` §0 |
| Slider X, Z | 32 vi bước, 800 bước/mm, nửa chu kỳ xung 500 µs, không công tắc hành trình | `embed/device_agent/adapters/hardware_controller.py`, `manifest.json` |
| Ảnh | PNG 3840 × 2160, tiêu cự khóa 1,5 dioptre, gain 1 | `embed/tools/capture_session.py`, `manifest.json` |
| Phơi sáng | `___` ms (một mức cho mọi bản) | CHANGELOG, sau 4.1 |
| Điều kiện chụp | cách tranh khoảng 65 cm; AWB khóa theo `awb_L1_1712b.json`; chờ 3,5 s sau mỗi lần dịch | `RUNBOOK_v2.md` 4.0 |
| Hiệu chuẩn camera | tiêu cự 1,5 | `server/data/camera_params/camera_params_lens_1.5.yaml` |
| Bảng GT | ChArUco 5 × 7, ô 30 mm, marker 22 mm, `DICT_5X5_100` | `server/app/experiments/profiles.py` |
| Căn ảnh, luật căn hỏng | SIFT 3000 điểm, RANSAC 3 px, ≥ 15 inlier, tỉ lệ diện tích 0,8–1,25, góc dời ≤ 8% bề ngang | `server/app/modules/change_detection/registration.py` |
| Pipeline | P2, PN (cài lại Nishidate et al. 2023), P0 | `server/configs/profiles/` |
| Phần mềm | laptop: Python 3.11, thư viện đã ghim; Pi: code `31fc3e3` | `server/requirements-lock.txt`; `manifest.json` |

## 4. Giới hạn phải ghi trong bài

- Trục hoành là **mm lệnh** của slider, chưa đo lại bằng thước kẹp.
- Độ lệch theo bảng GT có thể sai tới khoảng 3 mm.
- Tranh in, không phải tranh thật; hư hại tự tạo; một rig, một phòng, một kiểu đèn, một khoảng cách.
- 5 cặp tranh: đơn vị độc lập là bản in, p nhỏ nhất đạt được là 1/32.
- E2 mini là thăm dò: hai bản in, chỉ mô tả; hai bản dùng golden và GT khác nhau, không so với nhau.

## 5. Không được khẳng định

- Hơn Hung et al.; pose chính xác hơn (bài này không đánh giá pose).
- Phân tích chạy trên Pi (Pi chỉ chụp và chạy slider); dùng g2o; đã kiểm chứng ở nhà máy hay bảo tàng thật.
