---
name: opc-wiki-source-of-truth
description: Đối soát sự thật vận hành, trích xuất nguyên văn phản hồi của khách hàng, kiểm tra chỉ số chuyển đổi, hoàn tiền và phát hiện điểm nghẽn hệ thống mà không làm méo mó dữ liệu. Kích hoạt khi người dùng yêu cầu: "đối soát sự thật", "kiểm tra vận hành", "báo cáo sự thật", "soát tin nhắn khách", hoặc "chạy quy trình sự thật vận hành".
---

# Kỹ năng: Đối soát Sự Thật Vận Hành (opc-wiki-source-of-truth)

Quy trình 6 bước và 4 điểm dừng giúp chủ doanh nghiệp tiếp cận trực tiếp dữ liệu thô, loại bỏ các tầng lọc trung gian làm sai lệch thực tế.

## Nguyên tắc cốt lõi
- Dữ liệu thô trong `CAC-DU-AN/<dự-án>/DAU-VAO/` là nguồn chân lý duy nhất. Tuyệt đối không suy diễn, không gọt giũa làm đẹp số liệu.
- Mọi bản nháp được lưu tại `CAC-DU-AN/<dự-án>/DANG-LAM/su-that-van-hanh_vNN_YYYYMMDD.md` theo khuôn `references/report-template.md`.
- Mỗi bước hoàn thành phải ghi một dòng vào `CAC-DU-AN/<dự-án>/nhat-ky.md`.

---

## Quy trình thực hiện 6 bước

### Bước 1 — Nhận diện rào cản và Chống làm méo dữ liệu
Tự khoá các phản xạ tóm tắt làm mất sắc thái. Nhận thức rõ 4 bẫy làm méo:
1. Lọc bỏ chi tiết gay gắt, chỉ giữ lại lời khen.
2. Diễn giải theo khuôn mẫu có sẵn của AI.
3. Tổng hợp chung chung làm mất đi các trường hợp cá biệt nhưng nghiêm trọng.
4. Làm đẹp số liệu hoặc làm tròn số thiếu căn cứ.

*DỪNG 1:* Quét toàn bộ tệp trong `DAU-VAO/`. Nếu phát hiện SĐT, email cá nhân hoặc STK thật, dừng lại ngay và yêu cầu chủ chạy `python3 .claude/skills/opc-wiki-source-of-truth/references/mask_pii.py` trước khi tiếp tục.

### Bước 2 — Tiếp nhận phản hồi nguyên bản của khách hàng
- Nguồn đọc: `CAC-DU-AN/<dự-án>/DAU-VAO/tin-nhan-khach/`, `khieu-nai/`, và `khach-roi-di/`.
- Trích xuất tối thiểu 5–10 câu nguyên văn tiêu biểu nhất. Giữ nguyên dấu câu, chữ viết hoa, sự bức xúc, không sửa lỗi chính tả hay giảm nhẹ mức độ phàn nàn.
- Lưu ý: Việc nhắn tin hay liên hệ hỏi khách rời đi là việc TAY của người chủ; kỹ năng này không tự ý soạn tin hay gửi tin. Ngăn `chien-dich/` không được đọc tự động (duyệt chiến dịch là việc tay của chủ; hook an toàn sẽ hỏi trước khi gửi).

### Bước 3 — Đối soát dữ liệu số thô
- Nguồn đọc: `CAC-DU-AN/<dự-án>/DAU-VAO/chuyen-doi/so-lieu-tuan.csv` và `hoan-tien/hoan-tien-30-ngay.csv` (theo lược đồ `references/column-schema.md`).
- Tính toán trực tiếp 2 chỉ số thô:
  1. Tỷ lệ chuyển đổi = Tổng số đơn đã thanh toán / Tổng lượt xem trang.
  2. Tỷ lệ hoàn tiền = Số đơn hoàn tiền / Tổng số đơn đã bán.
- Liệt kê 3 lý do hoàn tiền xuất hiện nhiều nhất từ cột `ly_do`.

*DỪNG 2 (Đặt ngay sau Bước 3):* Nếu tỷ lệ hoàn tiền > 5% hoặc có từ 3 khiếu nại về cùng một lỗi sản phẩm/dịch vụ, dừng lại ngay và báo động khẩn cấp cho người chủ thay vì tiếp tục chạy ngầm.

### Bước 4 — Thẩm tra hệ thống 7 ngày gần nhất
- Nguồn đọc: 7 ngày gần nhất trong `CAC-DU-AN/<dự-án>/nhat-ky.md` và các tệp nhật ký hệ thống trong `DAU-VAO/nhat-ky-he-thong/` do chủ xuất tay.
- Phát hiện các điểm gãy: thời gian phản hồi tin nhắn bị chậm, tỷ lệ đơn hàng bị huỷ đột biến, hoặc lỗi hệ thống lặp lại.

### Bước 5 — Tự kiểm tra tầng trung gian của AI
Bắt buộc tạo một mục riêng trong báo cáo: `## Ba chi tiết đã lược bỏ`.
- Liệt kê rõ 3 chi tiết nhỏ, ý kiến thiểu số hoặc số liệu ngoại lai mà bản tóm tắt có xu hướng bỏ qua.
- Mỗi chi tiết bắt buộc phải có lý do giải thích rõ ràng (chứa từ «vì»).

*DỪNG 3:* Trước khi ghi bản nháp, in ra 3 chi tiết đã lược bỏ và hỏi người chủ: «Chủ có muốn đưa chi tiết thiểu số nào vào báo cáo chính thức không?».

### Bước 6 — Phân bổ đòn bẩy và xuất xưởng bản nháp
Gom toàn bộ sự thật tìm thấy vào 2 trục hành động:
- **Trục Vận hành:** Điểm tắc nghẽn ở khâu Tiếp thị, Bán hàng, Chăm sóc khách hàng, Vận hành hay Hoá đơn.
- **Trục Tăng trưởng:** Cần cải tiến gì ở Sản phẩm, Trang đích, hay Trải nghiệm khách hàng.

Ghi bản nháp vào `CAC-DU-AN/<dự-án>/DANG-LAM/su-that-van-hanh_v01_YYYYMMDD.md`.
Đề xuất (chờ chủ duyệt mới ghi):
- Bài học rút ra cho `CLAUDE-MASTER/BO-NHO.md` (chỉ bài học còn đúng ≥ 3 tháng).
- Khối công việc mới cho `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` theo khuôn 8 trường v04.

*DỪNG 4:* Kết thúc phiên làm việc, đưa ra 2 câu hỏi thức tỉnh để người chủ tự vấn:
1. *Mình đang trực tiếp nghe, nhìn sự thật?*
2. *Hay đang nghe báo cáo về sự thật?*
