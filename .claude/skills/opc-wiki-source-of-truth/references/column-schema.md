# Lược đồ cột dữ liệu thô (Column Schema)

Tài liệu quy định cấu trúc cột cho các tệp dữ liệu thô định dạng CSV trong `CAC-DU-AN/<dự-án>/DAU-VAO/`.

---

## 1. Tệp số liệu chuyển đổi: `chuyen-doi/so-lieu-tuan.csv`

Lưu trữ số liệu chuyển đổi theo từng tuần.

**Các cột bắt buộc:**
- `tuan`: Định danh tuần theo năm (ví dụ: `2026-W38`, `2026-W39`).
- `luot_xem_trang`: Tổng số lượt xem trang đích hoặc trang thanh toán (số nguyên dương).
- `so_don_da_thanh_toan`: Số lượng đơn hàng đã thanh toán thành công (số nguyên dương).

**Ví dụ:**
```csv
tuan,luot_xem_trang,so_don_da_thanh_toan
2026-W37,1250,25
2026-W38,1420,31
2026-W39,1800,40
```

---

## 2. Tệp số liệu hoàn tiền: `hoan-tien/hoan-tien-30-ngay.csv`

Lưu trữ danh sách các ca hoàn tiền phát sinh trong 30 ngày gần nhất.

**Các cột bắt buộc:**
- `ngay`: Ngày phát sinh yêu cầu hoàn tiền (`YYYY-MM-DD`).
- `ma_don`: Mã đơn hàng đối soát (ví dụ: `DON-10023`).
- `so_tien`: Số tiền hoàn trả (VNĐ, số nguyên).
- `ly_do`: Lý do hoàn tiền nguyên văn từ ghi chú khách hàng hoặc bộ phận hỗ trợ.

**Ví dụ:**
```csv
ngay,ma_don,so_tien,ly_do
2026-09-12,DON-10015,1500000,Không phù hợp với mô hình kinh doanh hiện tại
2026-09-20,DON-10028,1500000,Gặp lỗi kỹ thuật khi kết nối hệ thống
2026-09-28,DON-10039,1500000,Trùng đơn thanh toán hai lần
```
