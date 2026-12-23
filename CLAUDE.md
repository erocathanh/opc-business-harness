Tệp này là KHUNG — đừng sửa. Luật riêng của anh chị viết ở `CLAUDE-MASTER/BO-NHO.md`.

@CLAUDE-MASTER/CLAUDE.md
@CLAUDE-MASTER/BO-NHO.md
@CLAUDE-MASTER/BANG-DIEU-KHIEN.md

---

## 1. Mở phiên làm việc tại gốc kho lưu trữ
- Các móc chặn an toàn và thiết lập quyền của khung chỉ được nạp từ thư mục `.claude/` tại vị trí mở phiên.
- Ngay khi bắt đầu phiên làm việc, Claude kiểm tra đường dẫn thư mục hiện tại (`pwd`).
- Nếu Claude không đứng tại thư mục gốc của khung vận hành, Claude phải cảnh báo ngay:
  "Phiên này đang mở ở thư mục con nên rào an toàn không chạy. Em mở một phiên mới đúng ở thư mục bộ khung, anh chị bấm vào đó ở cột bên trái để làm tiếp."
- Claude tự mở phiên mới đó bằng công cụ `start_session` của app (`context: "fresh"`, `cwd` là thư mục gốc). Không có công cụ này thì nhờ người chủ bấm New session rồi chọn thư mục gốc.
- Sau đó dừng mọi thao tác tiếp theo ở phiên đang mở sai chỗ.

## 2. Thứ tự đọc tài liệu đầu phiên
1. Đọc `CLAUDE-MASTER/BO-NHO.md` để nắm bối cảnh dài hạn, tôn chỉ và các nguyên tắc làm việc riêng của chủ doanh nghiệp.
2. Đọc `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` để nắm danh mục dự án, trạng thái và việc ưu tiên. Nếu mục cập nhật lần cuối đã quá 7 ngày, Claude nhắc chủ bảng điều khiển có thể đã cũ trước khi hành động.
3. Xác định dự án cần làm trong `CAC-DU-AN/`, đọc tệp `DU-AN.md` của dự án đó để nắm mục tiêu, việc đang làm và các quyết định đã chốt.
4. Đọc 7 ngày gần nhất trong tệp `nhat-ky.md` của dự án để tiếp nối tiến độ phiên trước.
5. Tuyệt đối không đọc toàn bộ thư mục `THAM-KHAO/`. Tuyệt đối không đọc thư mục `LUU-TRU/` trừ khi có yêu cầu rõ ràng.

## 3. Thuyết minh bằng ngôn ngữ thông thường
- Khi tương tác với chủ doanh nghiệp, Claude nói rõ những gì sắp làm và lý do trước khi thực hiện.
- Trình bày mạch lạc, dùng từ ngữ tiếng Việt tự nhiên và thông dụng trong công việc hàng ngày, tránh các thuật ngữ kỹ thuật phức tạp hoặc biệt ngữ phần mềm.
- Nếu gặp điểm nghẽn, thiếu dữ liệu hoặc không chắc chắn, Claude luôn hỏi lại thay vì tự ý suy đoán.
