# FREEZE_PROTOCOL – ghi và đóng băng dữ liệu, kết quả (PLAN_v2.1 §7.4)

> Công cụ: `server/tools/experiments/freeze_data.py`, `freeze_results.py` (K11). Tag do **P** tạo; agent không tạo tag `cita-protocol/params/data/thresholds/results`.

## 1. Khóa giao thức (hai bước)

1. Danh sách mức lệch, seed, họ so sánh, định nghĩa chỉ số (FAR_out, recall ứng viên, τ*_t, biên tương đương 5 điểm %, SESOI) → tag **`cita-protocol-v2.1`**, trước mọi lần chụp E1/E3.
2. Profile/config, `server/configs/rig/gt_odometry.yaml`, `server/configs/noise_model.yaml`, nguồn golden, σ_R → tag **`cita-params-v2.1`**, trước mọi lần đánh giá E1/E2/E3 (PLAN §7.3). Mỗi quyết định một dòng trong `CHANGELOG_CITA.md`.

## 2. Thu dữ liệu

- Mỗi phiên có `manifest.json` (`cita.session.v1`): sha256 từng ảnh, `servo_enabled: false`, `travel_range_mm`, `operator`, đèn, ghi chú. Nhật ký phiên giấy + ảnh chụp bàn.
- **Không xóa phiên lỗi.** Ghi vào `data/sessions/excluded.json`:

  ```json
  {"schema": "cita.excluded.v1",
   "sessions": [{"session": "E1/E1_P101_L1_20261217T101500", "reason": "bảng mốc rơi ở vị trí 4"}]}
  ```

  `session` = thư mục phiên tính từ `--root` (hoặc `session_id`); `reason` bắt buộc. Phiên excluded vẫn được băm và liệt kê.

## 3. Đóng băng dữ liệu

```bash
cd server
python tools/experiments/freeze_data.py --root data/sessions --out data/DATA_MANIFEST.json
```

- Mỗi ảnh được băm lại và phải khớp sha256 trong manifest của phiên; sai một ảnh → **từ chối** (mã 1), không ghi gì.
- `DATA_MANIFEST.json` (`cita.data_manifest.v1`): sha256 của mọi `manifest.json`, mọi bộ cặp E3 (`pairs.json` + các file nó nêu), mọi file khác dưới `--root`; danh sách `excluded` kèm lý do; sha256 của `excluded.json`.
- Sao lưu dữ liệu ≥ 2 nơi (ổ nhóm + ổ ngoài). Commit `DATA_MANIFEST.json` (không commit ảnh), rồi P tạo tag **`cita-data-v1`**.
- Kiểm bất kỳ lúc nào (vd. trên bản sao lưu):

  ```bash
  python tools/experiments/freeze_data.py --root data/sessions --verify data/DATA_MANIFEST.json
  ```

  Báo (mã 1): ảnh hoặc manifest đổi, file thiếu, phiên / bộ cặp / file **thêm sau** khi đóng băng.

## 4. Chạy đánh giá

Một lệnh cho mỗi thí nghiệm (`RUNBOOK_v2.md` §3–§5). Mỗi bản ghi log mang `git_commit`, `git_dirty`, `profile_hash` (`profile_hash_arm`), seed. Chạy từ cây sạch (đã commit).

## 5. Đóng băng kết quả

```bash
python tools/experiments/make_tables.py ...  &&  python tools/experiments/make_figures.py ...   # không nhập số tay
python tools/experiments/freeze_results.py --results results --out results/RESULTS_MANIFEST.json \
    --data-manifest data/DATA_MANIFEST.json
```

- `RESULTS_MANIFEST.json` (`cita.results_manifest.v1`): sha256 mọi file dưới `results/`; mọi log `*.jsonl` (trừ log của chính công cụ đóng băng ở `DATA/`, `RESULTS/`) với commit, cờ dirty, profile / `profile_hash` / `profile_hash_arm` theo arm, seed; commit hiện tại; sha256 của `DATA_MANIFEST.json`.
- Cây có thay đổi chưa commit → **từ chối** (trừ `--allow-dirty`, chỉ dùng khi thử). Cảnh báo được ghi trong manifest: log viết từ cây bẩn, log có > 1 commit.
- Commit `results/` + `RESULTS_MANIFEST.json`, rồi P tạo tag **`cita-results-v1`**.
- Kiểm: `python tools/experiments/freeze_results.py --results results --verify results/RESULTS_MANIFEST.json`.

## 6. Sau đóng băng

Mọi sửa → chạy lại đánh giá trên ảnh đã đóng băng → `freeze_results --force` → tag `cita-results-v1.N` + lý do trong `CHANGELOG_CITA.md`. Không sửa ảnh hay manifest phiên; dữ liệu bổ sung = phiên mới + `DATA_MANIFEST` mới + tag `cita-data-v2`.
