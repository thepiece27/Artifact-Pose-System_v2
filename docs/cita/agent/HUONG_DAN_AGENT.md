# Hướng dẫn dựng agent sửa code v1.4 và bộ tài liệu cần cung cấp

> - **Dành cho:** P (người duyệt) và người sẽ ngồi với agent.
> - **Prompt dùng để dán:** `agent/PROMPT_SUA_CODE_v1.4.md`.
> - **Kế hoạch code:** `CODE_PLAN_v1.4.md`.
> - **Danh sách kiểm khi duyệt cổng:** `checklists/CL6_cong_code.md`.

## 1. Chọn nơi chạy agent

| Phương án | Ưu điểm | Nhược điểm | Khuyến nghị |
|---|---|---|---|
| **A. Claude Code trên laptop của nhóm**, mở tại thư mục gốc repo | Có repo đầy đủ lịch sử; chạy `pytest` trên chính máy của nhóm (có cả Windows); P xem diff ngay trên máy; agent không chạm vào Pi | Phải cài và đăng nhập Claude Code (theo hướng dẫn chính thức tại docs.claude.com); tốn lượt dùng | **Khuyến nghị** |
| **B. Tiếp tục trong cuộc trò chuyện claude.ai này** | Agent đã có ngữ cảnh; repo đã clone sẵn trong máy ảo | Ngữ cảnh đã dài; không chạy được test trên Windows; mỗi cổng giao nhận bằng file patch | Dự phòng |

## 2. Chuẩn bị repo trên laptop (phương án A)

1. Clone repo, rồi tạo nhánh `cita/research-v2` từ `cita-exp-v1.2` và áp bản vá tài liệu (`setup/SETUP_TU_DAU.md` §6.1):

```bash
git checkout -b cita/research-v2 cita-exp-v1.2
git am -k cita-docs-v2.1.patch
```

2. Tạo venv Python 3.11; cài `server/requirements-lock.txt` và `requirements-dev.txt`; chạy `pytest -q` → kết quả phải là 170 passed, 1 skipped.
3. Tạo tệp **`CLAUDE.md`** ở gốc repo theo mẫu ở §3, để quy tắc cứng luôn có mặt trong mọi phiên agent.
   - Nếu không muốn commit tệp này: thêm dòng `CLAUDE.md` vào `.git/info/exclude`.
4. Mỗi người tự sao lưu các tệp `.env*` của mình ra **ngoài** repo. Việc này chuẩn bị cho S2: sau khi git bỏ theo dõi các tệp đó, lần pull tiếp theo sẽ xóa chúng khỏi thư mục làm việc.
5. **Không** đưa cho agent:
   - các tệp `.env*`;
   - mật khẩu, khóa;
   - ảnh dữ liệu thật (agent không cần);
   - tài liệu của phần AI.

## 3. Nội dung mẫu cho `CLAUDE.md` (ở gốc repo)

```markdown
# Quy tắc cố định cho agent (CITA 2027, v1.4)
- Trước khi làm: đọc docs/cita/agent/PROMPT_SUA_CODE_v1.4.md và docs/cita/CODE_PLAN_v1.4.md.
- Không đọc/in/commit .env* (kể cả .env.example). Không sửa ai_module/**, client/**, docker-compose.yml, Dockerfile, .github/**.
- Không push, không force; không tạo tag cita-protocol/params/data/thresholds/results.
- Test không động phần cứng; capture_session chỉ chạy --dry-run; không SSH vào Pi.
- Dừng ở mỗi cổng (G0, G1, G2a, G3a, G2b, G3b, G4), gửi báo cáo, chờ "duyệt Gx".
- Không thêm thư viện/framework; không di chuyển file Python ngoài CODE_PLAN_v1.4 §2; refactor chỉ ở H1–H6.
- Không viết văn xuôi cho paper; không bịa số liệu.
```

## 4. Bộ tài liệu cung cấp cho agent

Tất cả đã có trong repo sau khi áp bản vá.

| Tài liệu | Dùng để | Bắt buộc đọc |
|---|---|---|
| `docs/cita/agent/PROMPT_SUA_CODE_v1.4.md` | Prompt giao việc | ✔ |
| `docs/cita/CODE_PLAN_v1.4.md` | Phạm vi, thứ tự, test nghiệm thu | ✔ |
| `docs/cita/PLAN_v2.1.md` | Thí nghiệm cần gì từ code (§1.10, §4, §7, §8) | ✔ |
| `docs/cita/research/R5_rereview_v2.1.md` | Lý do cắt, lý do giữ | ✔ |
| `docs/cita/checklists/CL6_cong_code.md` | Tiêu chí duyệt cổng | ✔ |
| `docs/cita/CODE_MAP.md`, `EXPERIMENT_CODE_GUIDE.md`, `FRAMES_AND_UNITS.md` | Bản đồ code, lệnh chạy, quy ước hệ trục | Tham khảo |
| `docs/cita/REPORT_AGENT.md`, `CHANGELOG_CITA.md` | Lịch sử v1.0–v1.2, các vòng ổn định trước | Tham khảo |
| `docs/cita/research/R0_project_state.md` | Hiện trạng code, các điểm nóng | Tham khảo |
| `docs/cita/setup/SETUP_TU_DAU.md` | Môi trường Pi (cho K1, K15, S3) | Tham khảo |

## 5. Giao việc theo từng cổng

1. Mở agent tại gốc repo, dán toàn văn phần dưới đường kẻ trong `PROMPT_SUA_CODE_v1.4.md`.
2. Agent đọc tài liệu → làm C0 → gửi báo cáo **G0**.
3. P kiểm theo CL6 (không quá 30 phút) → trả lời "duyệt G0" hoặc liệt kê việc cần sửa.
4. Lặp lại tương tự cho G1 → G2a → G3a → G2b → G3b → G4.
   - **Tại G3a:**
     - R cập nhật Pi theo CL3 (bản rút gọn), giữa hai phiên chụp;
     - P báo lại cho agent, ví dụ "duyệt G3a, Pi đạt CL3 rút gọn lúc 11:30";
     - sau đó agent mới tạo tag `cita-capture-v1.4`.
5. Mỗi tối, P làm một trong hai việc để chuyển code sang Pi (`setup/SETUP_TU_DAU.md` §9):
   - đẩy nhánh lên remote (nên đặt repo ở chế độ private); hoặc
   - tạo `git bundle`.
6. Nếu agent làm việc ngoài phạm vi, trả lời: "Dừng. Việc này ngoài CODE_PLAN_v1.4 §… Ghi vào mục đề xuất, không làm."

## 6. Mẫu câu trả lời của P

| Tình huống | Câu trả lời |
|---|---|
| Đạt cổng G0 | `duyệt G0` |
| Đạt G1, cho phép làm S2 | `duyệt G1; xác nhận S2: nhóm đã đổi khóa và mọi người đã sao lưu .env` |
| Đạt G1, chưa cho làm S2 | `duyệt G1; chưa làm S2` |
| Cần sửa ở G2a | `G2a chưa đạt: test đặc tính H2 bị sửa ở commit abc123, hoàn tác rồi gửi lại` |
| Đạt G3a | `duyệt G3a; Pi đạt CL3 rút gọn lúc 11:30; tạo tag cita-capture-v1.4` |
| Cắt bớt việc | `cắt K8; giữ nguyên thứ tự còn lại` |
| Đạt G4 | `duyệt G4; tạo tag cita-exp-v1.4` |

## 7. Nếu dùng phương án B (trong cuộc trò chuyện này)

- Trả lời "bắt đầu C0" trong cuộc trò chuyện.
- Agent làm trên bản clone trong máy ảo và gửi **patch sau mỗi cổng**.
- P áp patch trên laptop bằng `git am -k <file>.patch`, rồi chạy `pytest` (gồm cả trên Windows) trước khi trả lời "duyệt Gx".
