# Hướng dẫn ghép dữ liệu từ CLAUDE-WORKSPACE cũ

> Dành cho anh chị đã có thư mục `CLAUDE-WORKSPACE` hoặc `bai-tap-6-claude-workspace` từ lớp CLAUDE MASTER và muốn chuyển dữ liệu sang bộ khung mới `opc-business-harness`.
> Từ đây, toàn bộ hoạt động chỉ dùng **MỘT bộ não duy nhất**.

---

## 1. Bước 1 — Sao lưu thư mục cũ
1. Mở Finder, tìm đến thư mục `CLAUDE-WORKSPACE` cũ của anh chị.
2. Bấm chuột phải → chọn **Nén "CLAUDE-WORKSPACE"** thành một tệp `.zip` (ví dụ `CLAUDE-WORKSPACE_backup_YYYYMMDD.zip`).
3. Cất tệp `.zip` vào một nơi an toàn.

## 2. Bước 2 — Chép dữ liệu sang opc-business-harness (TRƯỚC KHI CHẠY SETUP)
Tải hoặc clone repo `opc-business-harness` về máy (khuyến nghị đặt tại thư mục cá nhân, ví dụ `~/opc-business-harness`).

Thực hiện sao chép các tệp dữ liệu thật của anh chị vào repo mới:
1. Chép tệp `CLAUDE-MASTER/BO-NHO.md` cũ vào `opc-business-harness/CLAUDE-MASTER/BO-NHO.md`.
2. Chép tệp `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` cũ vào `opc-business-harness/CLAUDE-MASTER/BANG-DIEU-KHIEN.md`.
3. Chép toàn bộ các thư mục dự án đang làm trong `CAC-DU-AN/` cũ vào `opc-business-harness/CAC-DU-AN/`.

⚠️ **Lưu ý quan trọng:**
- CHÉP từng phần, **KHÔNG kéo thả đè cả thư mục** để tránh ghi đè làm mất cấu hình an toàn mới (.claude/, scripts/, hooks...).
- Finder hỏi trùng tên ở `BO-NHO.md`, `BANG-DIEU-KHIEN.md` hoặc thư mục `DU-AN-01` (vì anh chị đã lỡ chạy `setup.sh` trước): chọn **Thay thế**. Các bản có sẵn trong bộ khung còn trống, bản cũ của anh chị đã nằm trong tệp `.zip` ở Bước 1. Đã ghi gì vào bản mới thì chép phần đó sang bản cũ trước.
- Các tệp và thư mục khác bị trùng tên: chọn **Giữ cả hai (Keep Both)** hoặc xem kỹ trước khi thay thế.

## 3. Bước 3 — Chạy khởi tạo hệ thống
Mở ứng dụng Terminal và chạy:
```bash
cd ~/opc-business-harness
/bin/bash scripts/setup.sh
/bin/bash scripts/check_machine.sh
```
Script `setup.sh` được lập trình để **KHÔNG ghi đè** lên các tệp `BO-NHO.md`, `BANG-DIEU-KHIEN.md` hay dự án mà anh chị đã chép sang từ trước. Nó chỉ bổ sung các phần còn thiếu.

## 4. Bước 4 — Kiểm tra sau khi ghép
1. Mở Claude Code tại thư mục repo:
   ```bash
   claude
   ```
2. Bấm đồng ý khi Claude Code hỏi tin cậy thư mục này.
3. Gõ lệnh `/context` và kiểm tra mục `Memory files`:
   - Phải thấy `CLAUDE.md` cùng các tệp được import từ `CLAUDE-MASTER/`.
4. Hỏi thử: *"Tôi đang có những dự án nào và việc nào ở Q1?"* để kiểm tra Claude đọc đúng trạng thái bảng điều khiển.
