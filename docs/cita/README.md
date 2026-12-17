# Tài liệu CITA 2027 – mục lục và thứ tự đọc

> Cập nhật 14/12/2026.
> - **Kế hoạch hiện hành:** `PLAN_v2.1.md`.
> - **Kế hoạch code hiện hành:** `CODE_PLAN_v1.4.md`.
> - **Phạm vi của nhóm:** pose + phát hiện thay đổi, tới bước tạo đầu vào AI. Phần AI do thành viên AI phụ trách.
> - **Lưu ý học thuật:** mọi tài liệu ở đây là kế hoạch hoặc ghi chú. **Nhóm tự viết paper** (CITA coi văn bản do LLM tạo là đạo văn).

## Đọc theo vai

| Vai | Đọc trước | Dùng hằng ngày |
|---|---|---|
| P – pose, phân tích, duyệt cổng | `PLAN_v2.1.md` (§0, §1.10, §4, §7, §8), `research/R5_rereview_v2.1.md`, `CODE_PLAN_v1.4.md` §1–§4 | `checklists/CL4`, `CL6`, `CL7` |
| R – vận hành rig | `setup/SETUP_TU_DAU.md` | `checklists/CL1`–`CL5` |
| D – in ấn, hư hại, nhãn | `setup/SETUP_TU_DAU.md` §2.3, PLAN §4 E3 | `checklists/CL0`, `CL5` (phần E3) |
| A – thành viên AI | PLAN §4 "Phần AI (giao diện bàn giao)", §7.3 | — |
| W – viết bài | PLAN §1, §6 | `checklists/CL7` |
| Agent sửa code | `agent/HUONG_DAN_AGENT.md`, `agent/PROMPT_SUA_CODE_v1.4.md` | `CODE_PLAN_v1.4.md` |

## Danh sách tài liệu

| Thư mục / tệp | Nội dung |
|---|---|
| `PLAN_v2.1.md` | Kế hoạch nghiên cứu: RQ, giả thuyết, thí nghiệm, GT, đóng băng, lịch ba luồng + cổng, cắt giảm |
| `CODE_PLAN_v1.4.md` | Đánh giá phân giai đoạn; phạm vi tái cấu trúc và refactor; giai đoạn C0–C5; các mục K |
| `setup/SETUP_TU_DAU.md` | Dựng lại phần cứng, nguồn, thẻ nhớ (Raspberry Pi OS Legacy), phần mềm Pi, laptop, smoke test, sự cố |
| `checklists/CL0`–`CL7` | Chuẩn bị · thẻ nhớ + Pi · phần cứng + nguồn · tích hợp · E0 · mỗi phiên + cuối ngày · cổng code · đóng băng + nộp bài |
| `agent/` | Prompt cho agent sửa code và cách dựng môi trường cho agent |
| `research/` | R0–R5 (hiện trạng, bài gốc, liên quan, benchmark + tính mới + quy định CITA, tự phản biện, rà soát lần 2), LOG, mô hình Fisher |
| `EXPERIMENT_CODE_GUIDE.md` | Lệnh chạy thí nghiệm (§7: lệnh mới v1.4). Từ G4 dùng thêm `RUNBOOK_v2.md` |
| `RUNBOOK_v2.md`, `FREEZE_PROTOCOL.md` | Lệnh từng bước theo ngày + luật cố định của rig; quy trình ghi và đóng băng (K11) |
| `CODE_MAP.md`, `FRAMES_AND_UNITS.md` | Bản đồ code; hệ trục và đơn vị |
| `CHANGELOG_CITA.md`, `REPORT_AGENT.md` | Lịch sử tag và các đợt sửa |
| `archive/` | `PLAN_v2.md`, `CODE_PLAN_v1.3.md` (đã thay thế; chỉ để tra cứu) |

## Mốc gần nhất

| Ngày | Mốc |
|---|---|
| 14/12 | Duyệt v2 → hoàn thành v2.1 (tài liệu) |
| 15/12 | G-H1 (Pi + phần cứng chạy); E0 phần servo và slider; G0, G1, G2a (code) |
| 16/12 | `cita-protocol-v2.1` (sáng); G3a → `cita-capture-v1.4`; `cita-params-v2.1` (tối) |
| 17–18/12 | Chụp E1, E3; G4 → `cita-exp-v1.4` |
| 19/12 | E2; `cita-data-v1` |
| 20–21/12 | `cita-thresholds-v2.1` → đánh giá → `cita-results-v1` |
| 23/12 | Bản nháp đầy đủ |
| 29/12 | Nộp bài (hạn chót 31/12) |
