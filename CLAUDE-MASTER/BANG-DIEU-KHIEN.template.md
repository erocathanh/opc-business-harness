# CLAUDE-MASTER/BANG-DIEU-KHIEN.md — Bảng điều khiển

> Tệp này là bảng theo dõi mọi việc đang làm trong cả thư mục `CLAUDE-MASTER`, xếp theo Q1 đến Q4, và là bản trạng thái thu nhỏ của hệ thống vận hành.

**Cập nhật lần cuối:** [YYYY-MM-DD]

---

## Định nghĩa nhóm công việc

- **Q1 LÀM NGAY:** Việc có hạn hoàn thành trong vòng 3 ngày, hoặc đang chặn công việc khác, hoặc đang chờ tôi duyệt/quyết.
- **Q2 QUAN TRỌNG LÀM SAU:** Việc quan trọng nhưng có hạn xa hơn 3 ngày, mang tính chất xây dựng nền móng lâu dài.
- **Q3 CHỜ BÊN NGOÀI:** Việc đang tạm dừng để chờ phản hồi từ khách hàng, đối tác, hoặc người khác (tuyệt đối không phải chờ tôi).
- **Q4 CHƯA RÕ:** Việc chưa xếp được nhóm, cần tôi xem xét và phân loại lại.

## Khi nào chuyển ô

Tới hạn trong 3 ngày → lên Q1; đang chờ người ngoài → Q3, trả lời xong thì về Q1 hoặc Q2; xong → status «đã-xong», giữ ở ô cũ tới lần dọn; đóng hẳn → status «đóng»; chưa rõ → Q4 tới khi tôi xếp. Chuyển ô cũng là sửa CLAUDE-MASTER/BANG-DIEU-KHIEN.md, nên cần tôi đồng ý.

## Giải nghĩa 8 trường thông tin trong khuôn việc

- `owned_by`: Người chịu trách nhiệm thực hiện công việc (chỉ nhận giá trị `tôi` hoặc `Claude`).
- `progress`: Tiến độ công việc, biểu diễn dưới dạng `bước-xong/tổng-bước`.
- `checkpoint`: Danh sách cửa tôi phải duyệt, dạng `[đã-duyệt]/[tổng] — [tên cửa 1] ✔ · [tên cửa 2] ☐`.
- `status`: Trạng thái thực thi hiện tại, chỉ nhận 1 trong 5 giá trị: `nháp` · `đang` · `đã-xong` · `ngủ` · `đóng`, sau đó dấu gạch dài và MỘT câu: đang ở đâu · bước tiếp theo (việc `ngủ` vì nghẽn thì câu theo khuôn `nghẽn: [gì] — vì: … — từ ngày: … — dự phòng: …`).
- `since`: Ngày bắt đầu hoặc ngày ghi nhận công việc này, định dạng `YYYY-MM-DD`.
- `why`: Lý do vì sao công việc này quan trọng hoặc cần thực hiện.
- `files`: Luôn có thư mục dự án `CAC-DU-AN/[mã-dự-án]/` để biết việc thuộc dự án nào; một dự án nhiều việc thì mỗi việc một khối, cùng thư mục.
- `added_by`: Người đã thêm công việc này vào bảng điều khiển.

---

## Q1 LÀM NGAY

- **[mã-việc]** [Tên công việc mẫu]
  - owned_by: [tôi | Claude]
  - progress: [bước-xong/tổng-bước]
  - checkpoint: [đã-duyệt]/[tổng] — [tên cửa] ☐
  - status: [nháp | đang | đã-xong | ngủ | đóng] — [đang ở đâu · bước tiếp theo]
  - since: [YYYY-MM-DD]
  - why: [Lý do vì sao công việc mẫu này thuộc Q1]
  - files: CAC-DU-AN/[mã-dự-án]/[tệp liên quan]
  - added_by: [Người đã thêm công việc]

## Q2 QUAN TRỌNG LÀM SAU

- **[mã-việc]** [Tên công việc mẫu]
  - owned_by: [tôi | Claude]
  - progress: [bước-xong/tổng-bước]
  - checkpoint: [đã-duyệt]/[tổng] — [tên cửa] ☐
  - status: [nháp | đang | đã-xong | ngủ | đóng] — [đang ở đâu · bước tiếp theo]
  - since: [YYYY-MM-DD]
  - why: [Lý do vì sao công việc mẫu này thuộc Q2]
  - files: CAC-DU-AN/[mã-dự-án]/[tệp liên quan]
  - added_by: [Người đã thêm công việc]

## Q3 CHỜ BÊN NGOÀI

- **[mã-việc]** [Tên công việc mẫu]
  - owned_by: [tôi | Claude]
  - progress: [bước-xong/tổng-bước]
  - checkpoint: [đã-duyệt]/[tổng] — [tên cửa] ☐
  - status: [nháp | đang | đã-xong | ngủ | đóng] — [đang ở đâu · bước tiếp theo]
  - since: [YYYY-MM-DD]
  - why: [Lý do vì sao công việc mẫu này thuộc Q3]
  - files: CAC-DU-AN/[mã-dự-án]/[tệp liên quan]
  - added_by: [Người đã thêm công việc]

## Q4 CHƯA RÕ

- **[mã-việc]** [Tên công việc mẫu]
  - owned_by: [tôi | Claude]
  - progress: [bước-xong/tổng-bước]
  - checkpoint: [đã-duyệt]/[tổng] — [tên cửa] ☐
  - status: [nháp | đang | đã-xong | ngủ | đóng] — [đang ở đâu · bước tiếp theo]
  - since: [YYYY-MM-DD]
  - why: [Lý do vì sao công việc mẫu này thuộc Q4]
  - files: CAC-DU-AN/[mã-dự-án]/[tệp liên quan]
  - added_by: [Người đã thêm công việc]

---

> **Luật quan trọng về cập nhật CLAUDE-MASTER/BANG-DIEU-KHIEN.md:**
> Claude Code không được tự ý sửa đổi tệp CLAUDE-MASTER/BANG-DIEU-KHIEN.md này khi vắng chủ. Claude Code chỉ được sửa đổi CLAUDE-MASTER/BANG-DIEU-KHIEN.md khi có sự đồng ý trực tiếp của tôi trong phiên làm việc. Cuối phiên có người, Claude Code sẽ đề xuất các dòng cần thay đổi và chờ tôi xác nhận; trong các lượt chạy không có người (vắng chủ), Claude Code tuyệt đối không tự sửa, mà chỉ ghi đề xuất đổi vào tệp nhật ký nhat-ky.md để tôi duyệt sau.

---

## Ghi chú nhanh

- [Bất kỳ điều gì tôi muốn Claude Code nhớ khi mở phiên làm việc tiếp theo]
