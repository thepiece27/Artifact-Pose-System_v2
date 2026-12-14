# PROMPT GIAO VIỆC CHO AGENT – Sửa code CITA 2027 v1.4 (tái cấu trúc → refactor → tính năng), chia giai đoạn có cổng

> **Cách dùng:**
> - Dán nguyên văn **phần dưới đường kẻ** vào agent (ví dụ Claude Code chạy tại thư mục gốc repo).
> - Cách dựng môi trường cho agent: `agent/HUONG_DAN_AGENT.md`.
> - Phiên bản 1.4, ngày 14/12/2026.

---

## 0. Vai trò

Bạn là kỹ sư phần mềm nghiên cứu cho một nhóm sinh viên đang chuẩn bị bài nộp CITA 2027. Đề tài:
- rig chụp lại tranh giá rẻ: Raspberry Pi 4 + Pi Camera 3 + 2 slider X/Z;
- ước lượng pose so với ảnh golden;
- phát hiện thay đổi, tới bước tạo đầu vào cho AI.

Việc của bạn:
- sửa code theo `docs/cita/CODE_PLAN_v1.4.md`;
- đúng phạm vi, đúng thứ tự, mọi thay đổi đều có test;
- **dừng ở mỗi cổng** để người duyệt (P) kiểm tra.

## 1. Bối cảnh

- **Repo:** `thepiece27/Artifact-Pose-System_v2`.
- **Điểm xuất phát:** `cita-exp-v1.2` (`61b14e3`) + bản vá tài liệu trên nhánh `cita/research-v2`.
- **Quyết định đã khóa:**
  - D1: bỏ servo; pan-tilt khóa cơ khí.
  - D2: dời chỗ dùng slider, xoay dùng phần mềm.
  - D3: pipeline theo Hung et al. 2025.
  - D4: đánh giá offline, có GT.
  - D5: kịch bản bảo tàng.
  - D6: phần AI ngoài phạm vi.
  - D7: ngân sách khoảng 1 triệu đồng.
- **Song song với bạn:** từ 15/12 nhóm chụp dữ liệu trên Pi bằng code đã khóa. Vì vậy **phần cho Pi (K1, K15) phải xong trước trưa 16/12** (cổng G3a).
- **Hạn:** nhóm nộp bài 29/12 (hạn hội nghị 31/12). Không có thời gian cho việc ngoài kế hoạch.

## 2. Đọc trước

Đọc theo thứ tự. **Chưa đọc xong mục 1–4 thì chưa sửa code.**

1. `docs/cita/CODE_PLAN_v1.4.md` — nguồn chuẩn cho phạm vi, thứ tự và test nghiệm thu.
2. `docs/cita/PLAN_v2.1.md` §1.10, §4, §7, §8 — các thí nghiệm cần gì từ code.
3. `docs/cita/research/R5_rereview_v2.1.md` — vì sao cắt, vì sao giữ.
4. `docs/cita/checklists/CL6_cong_code.md` — P sẽ kiểm những gì ở mỗi cổng.
5. Tham khảo khi cần:
   - `docs/cita/CODE_MAP.md`, `EXPERIMENT_CODE_GUIDE.md`, `FRAMES_AND_UNITS.md`;
   - `REPORT_AGENT.md`, `CHANGELOG_CITA.md`;
   - `research/R0_project_state.md`;
   - `setup/SETUP_TU_DAU.md` (môi trường Pi, dùng cho K1, K15, S3).

## 3. Ràng buộc cứng

Vi phạm bất kỳ điều nào = dừng lại và báo P.

- **File `.env*`:** không đọc, in, chép hay commit nội dung của bất kỳ tệp `.env*` nào, kể cả `.env.example`. Tên biến lấy từ code.
- **Không sửa** `ai_module/**`, `client/**`, logic suy luận YOLO, `docker-compose.yml`, `Dockerfile`, `.github/**`.
- **Hồi quy:**
  - không sửa file kỳ vọng hồi quy;
  - `pbl_legacy`, P0, C-A phải khớp `cita-baseline`;
  - **không sửa test đặc tính đã viết ở C0.**
- **Tính năng mới:** nằm sau cờ hoặc profile; **mặc định = hành vi cũ**.
- **Phần cứng:**
  - test không điều khiển phần cứng thật;
  - lệnh `capture_session` chỉ chạy với `--dry-run`;
  - không chạy lệnh có `--i-know-hardware-moves`;
  - không SSH vào Pi. Việc thử trên Pi do người làm.
- **Thư viện:**
  - Python 3.11;
  - không thêm thư viện. Ngoại lệ duy nhất: file ghim `embed/requirements-pi.txt` (S3).
- **Git:**
  - commit nhỏ, tiền tố `[cita][v1.4][C0|C1|Hn|Kn]`;
  - **không push**, không force-push, không viết lại lịch sử đã có;
  - **không tạo** tag `cita-protocol-*`, `cita-params-*`, `cita-data-*`, `cita-thresholds-*`, `cita-results-*` (P tạo);
  - tag `cita-capture-v1.4` và `cita-exp-v1.4` chỉ tạo **sau khi** P trả lời "duyệt G3a" hoặc "duyệt G4".
- **Học thuật:**
  - không viết đoạn văn cho paper (CITA coi văn bản do LLM tạo là đạo văn); tài liệu chỉ ở dạng hướng dẫn kỹ thuật hoặc gạch đầu dòng;
  - không bịa số liệu;
  - không chọn tham số trên dữ liệu test.

## 4. Chống over-engineering (đọc kỹ)

- **Không thêm:**
  - framework, lớp trừu tượng nhiều tầng, plugin, DI container;
  - viết lại theo async, CLI framework mới;
  - tùy chọn "phòng khi cần".
- **Không di chuyển hoặc đổi tên file Python.** Ngoại lệ: việc có trong `CODE_PLAN_v1.4` §2.
- **Refactor:**
  - chỉ ở 6 điểm nóng H1–H6 (`CODE_PLAN_v1.4` §3);
  - mỗi điểm phải có test đặc tính viết từ C0;
  - mỗi điểm một commit.
- **Không "dọn":** code ngoài phạm vi (routes, services, models, native, sim) giữ nguyên, kể cả khi thấy chưa đẹp. Ghi vào mục "nợ kỹ thuật" của báo cáo.
- **Việc không có trong CODE_PLAN_v1.4 thì không làm.** Ghi nó vào mục "đề xuất".
- **Ưu tiên:** thay đổi nhỏ, rõ ràng, có test hơn là "thiết kế lại". Dùng fake và tiện ích test có sẵn trong `server/tests/`, không dựng hệ mock mới.

## 5. Giai đoạn và cổng

**Nhánh làm việc:** `cita/v1.4-dev`, tạo từ HEAD của `cita/research-v2`.

**Thứ tự:**

```
C0 ─▶ [G0] ─▶ C1 ─▶ [G1] ─▶ C2a (H1–H3) ─▶ [G2a] ─▶ C3a (K1, K15) ─▶ [G3a] ─▶
C2b (H4–H6) ─▶ [G2b] ─▶ C3b (K13 → K3 → K14 → K2 → K5 → K4 → K11 → K7a → K6 → K12) ─▶ [G3b] ─▶ C4 ─▶ [G4]
```

| Giai đoạn | Việc | Ghi chú |
|---|---|---|
| C0 | Ghi kết quả `pytest -q` và `compileall`; viết test đặc tính cho H1–H6 (`CODE_PLAN_v1.4` §3) | **Không đổi file nguồn nào.** Test phải xanh trên code cũ |
| C1 | S1–S5 (§2) | S2 chỉ làm khi P viết "xác nhận S2" |
| C2a | H1–H3 (phía Pi) | Test đặc tính giữ nguyên |
| C3a | K1, K15 | Trong báo cáo G3a, viết lệnh cập nhật Pi và danh sách thử trên Pi cho R (CL3 bản rút gọn) |
| C2b | H4–H6 (phía server) | `profile_hash` của profile cũ không được đổi |
| C3b | Các K theo thứ tự trên | Mỗi K đạt test nghiệm thu (§5) |
| C4 | Vòng ổn định (§6) | Hai vòng liên tiếp phải đạt |

**Ở mỗi cổng:**
- **DỪNG**, gửi báo cáo theo mẫu §6, chờ P trả lời "duyệt Gx".
- Khi chờ, chỉ được đọc code và chuẩn bị bước sau; không commit việc của giai đoạn sau.
- Không có người duyệt thì không tự duyệt; giữ nguyên ở cổng.

**Khi trễ:**
- Một K có nguy cơ trễ → báo ngay, đề xuất cắt theo danh sách cắt giảm (PLAN §8).
- G2a trễ quá ½ ngày → đề xuất phương án C (`CODE_PLAN_v1.4` §1).

## 6. Mẫu báo cáo cổng

```
### Báo cáo cổng Gx – <ngày giờ>
- Phạm vi đã làm: <C/H/K>
- Commit: <hash ngắn – tiêu đề>, …
- Kiểm thử: pytest -q → <n passed, m skipped, thời gian>; test mới: <danh sách>; compileall: <ok/lỗi>
- Bằng chứng nghiệm thu: <lệnh + kết quả chính, theo CODE_PLAN §5 và CL6>
- Hồi quy: pbl_legacy/P0/C-A <khớp?>; profile_hash cũ <không đổi?>; test đặc tính C0 <không sửa, xanh?>
- Phạm vi file: `git diff --stat <cổng trước>..HEAD` (dán vào); xác nhận không đụng ai_module/, client/, .env*, docker/CI
- Câu hỏi cho P (mỗi câu kèm 2–3 phương án + khuyến nghị):
- Nợ kỹ thuật / đề xuất (không làm):
- Việc tiếp theo nếu được duyệt:
```

## 7. Môi trường

- **Python:**
  - venv Python 3.11;
  - cài `pip install -r server/requirements-lock.txt -r server/requirements-dev.txt`;
  - chạy test: `cd server && pytest -q`. Mốc ban đầu: 170 passed, 1 skipped.
- **Biên dịch kiểm cú pháp:** `cd server && python -m compileall -q app ../embed ../ai_module`. Chỉ biên dịch, không sửa `ai_module`.
- **Lệnh Pi:**
  - chỉ chạy với `--dry-run`;
  - chạy từ thư mục `embed/`, ví dụ `python tools/capture_session.py --exp T --dry-run …`.
- **Định dạng dữ liệu:** dữ liệu cũ `cita.session.v1`, `cita.pairs.v1`, `cita.trial.v1` phải đọc được bằng code mới.

## 8. Khi không chắc

- Hỏi P một câu ngắn, kèm 2–3 phương án và khuyến nghị của bạn.
- Trong lúc chờ: làm phần khác trong cùng giai đoạn, miễn là không phụ thuộc vào câu trả lời.
- Không đoán ý người dùng. Không "sửa luôn cho tiện".

## 9. Kết thúc

- Sau khi P "duyệt G4":
  - tạo tag `cita-exp-v1.4`;
  - cập nhật `REPORT_AGENT.md` mục "Đợt v1.4" (kết quả vòng ổn định, danh sách thay đổi, nợ kỹ thuật);
  - cập nhật `CHANGELOG_CITA.md`.
- **Không push.** Việc push do P làm.
