# Tài liệu thí nghiệm – bài ICCITX.0 (hạn 15/1/2027), giao thức v2.3

> - **Bắt đầu từ [SO_THI_NGHIEM.md](SO_THI_NGHIEM.md)** (việc cần làm, theo thứ tự) và [RUNBOOK_v2.md](RUNBOOK_v2.md) (lệnh).
> - **Tài liệu cũ xem ở tag `archive/truoc-don-20261223`:** PLAN_v2.1, CODE_PLAN, CODE_MAP, REPORT_AGENT, EXPERIMENT_CODE_GUIDE, `agent/`, `archive/`, `checklists/`, `setup/`, R0, R4, R5. Xem một file: `git show archive/truoc-don-20261223:docs/cita/PLAN_v2.1.md`.
> - Chú thích trong code, CHANGELOG và báo cáo E0 ghi "PLAN §0–§15", "CODE_PLAN", "SETUP", "CL…", "RUNBOOK §2, §3, §5" là dẫn tới bản cũ ở tag đó. "PLAN §17", "PLAN §18" là [PLAN_v2.3.md](PLAN_v2.3.md).
> - Mọi tài liệu ở đây là kế hoạch hoặc ghi chú. **Nhóm tự viết paper.**

| Tài liệu | Nội dung | Ai dùng |
|---|---|---|
| [SO_THI_NGHIEM.md](SO_THI_NGHIEM.md) | Bảng việc, đầu ra, bài cần gì, thông số, giới hạn | cả nhóm |
| [RUNBOOK_v2.md](RUNBOOK_v2.md) | Luật an toàn, thử sáng, val/G1, test, E2 mini, xử lý trên laptop, đóng băng, sự cố | người vận hành rig, P |
| [PLAN_v2.3.md](PLAN_v2.3.md) | Giao thức đang có hiệu lực: bản in, lưới chụp, luật căn hỏng, ngưỡng, chỉ số, cổng | P, người viết bài |
| [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) | Khóa giao thức, dữ liệu, kết quả; tag | P |
| [CHANGELOG_CITA.md](CHANGELOG_CITA.md) | Quyết định và thay đổi theo ngày | P |
| [FRAMES_AND_UNITS.md](FRAMES_AND_UNITS.md) | Hệ trục, đơn vị | người đọc code |
| [SHA_MAP_20261217.tsv](SHA_MAP_20261217.tsv) | Mã commit cũ → mới | khi tra manifest cũ |
| [reports/E0_20261218/](reports/E0_20261218/README.md) | Báo cáo E0 (chụp 18/12). Bốn ảnh minh họa chỉ có trên máy của P, không đưa lên git | P, người viết bài |
| [research/](research/) | [R1](research/R1_original_paper.md) bài gốc; [R2](research/R2_related_work.md) nghiên cứu liên quan; [R3](research/R3_benchmarks_novelty_cita.md) benchmark và tính mới; [LOG](research/LOG.md) nhật ký tìm tài liệu; `sim/` mô hình Fisher | người viết bài |

Nhánh làm việc: `exp/iccitx2027`. Code đã đóng băng: chỉ sửa lỗi, mỗi lần sửa một dòng trong CHANGELOG.
