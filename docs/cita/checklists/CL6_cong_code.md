# CL6 – Duyệt cổng code G0–G4 (cho người duyệt P)

> - Quy trình: `CODE_PLAN_v1.4.md` §4.
> - Agent dừng ở mỗi cổng và gửi báo cáo theo mẫu ở §6 của `agent/PROMPT_SUA_CODE_v1.4.md`.
> - P trả lời "duyệt Gx" hoặc liệt kê việc cần sửa.
> - Mục tiêu: duyệt mỗi cổng trong ≤ 30 phút.

## Kiểm cho mọi cổng

- [ ] Có báo cáo gồm: việc đã làm, commit, test đã chạy và kết quả, câu hỏi còn mở, nợ kỹ thuật ghi nhận.
- [ ] `git log --oneline <cổng trước>..HEAD`: commit nhỏ, tên dạng `[cita][v1.4][Cx|Hn|Kn] …`.
- [ ] `git diff --stat <cổng trước>..HEAD`:
  - [ ] không đụng `ai_module/`, `client/`;
  - [ ] không đụng `docker-compose.yml`, `Dockerfile`, `.github/`;
  - [ ] không có giá trị nào từ `.env`.
- [ ] Tự chạy `cd server && pytest -q` trên laptop: xanh hết.
- [ ] Không có thư viện mới trong `requirements*.txt`. Ngoại lệ duy nhất: `embed/requirements-pi.txt` ở S3.

## Từ chối ngay nếu thấy

- framework mới, lớp trừu tượng nhiều tầng, "plugin", viết lại theo async;
- file Python bị di chuyển hoặc đổi tên mà không có trong bảng §2;
- file kỳ vọng hồi quy hoặc test đặc tính của C0 bị sửa;
- test có động tới phần cứng thật;
- tính năng không nằm sau cờ hoặc profile, làm đổi hành vi mặc định;
- tham số "đẹp số liệu", hoặc chọn tham số trên dữ liệu test.

## Riêng từng cổng

| Cổng | Kiểm thêm |
|---|---|
| **G0** | Chỉ thêm test, **không** có file nguồn nào đổi. Test mới xanh trên code cũ. Có số test trước/sau và thời gian chạy |
| **G1** | Chỉ có S1–S5. Liên kết tài liệu không hỏng. S2 chỉ làm khi P đã xác nhận "đã đổi khóa + mọi người đã sao lưu `.env`". README gốc có trỏ tới `docs/cita/README.md` |
| **G2a / G2b** | Test đặc tính C0 giữ nguyên và xanh. `profile_hash` của profile cũ không đổi. Hồi quy `pbl_legacy`/P0 khớp. Diff chỉ nằm trong các file H1–H3 (G2a) hoặc H4–H6 (G2b) |
| **G3a** | `--dry-run --servo-disabled` → 0 lệnh servo. R đã chạy bản rút gọn của CL3 trên Pi thật (`jog`, `manual`, chặn hành trình) và đạt (16/12: = `RUNBOOK_v2` §1.1 A – PLAN §14). Agent đã tạo tag `cita-capture-v1.4` sau khi P duyệt. Có hướng dẫn cập nhật Pi |
| **G3b** | Mỗi K đạt test nghiệm thu (§5). Smoke offline E1, E3, E2 (`--virtual`) chạy hết. M4-T: khung quay của K14 bị bác khóa ≥ 80% |
| **G4** | Vòng ổn định đạt 2 lần liên tiếp. Nhóm đã chạy `pytest` trên Windows 3 lần. `compileall` sạch. `REPORT_AGENT` có mục "Đợt v1.4". Agent đã tạo tag `cita-exp-v1.4`. R đã cập nhật Pi giữa hai phiên |

## Sau G4

- [ ] Chỉ nhận bản sửa lỗi có test. Không thêm tính năng cho tới khi có `cita-results-v1`.
