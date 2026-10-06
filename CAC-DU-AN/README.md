# Thư mục CAC-DU-AN/ — Quản lý các dự án vận hành

Thư mục này chứa toàn bộ các dự án thực tế của doanh nghiệp.

Mỗi dự án là một thư mục riêng biệt với cấu trúc chuẩn gồm 7 thành phần:

```text
CAC-DU-AN/<mã-dự-án>/
├── DU-AN.md           # Mục tiêu, các quyết định đã chốt và danh sách việc cần làm
├── nhat-ky.md         # Nhật ký từng bước thực hiện (chỉ nối thêm, append-only)
├── DAU-VAO/           # Dữ liệu thô đưa vào (chỉ đọc, máy cấm sửa/ghi)
├── DANG-LAM/          # Bản nháp trong quá trình làm việc (<tên>_v01_YYYYMMDD)
├── DAU-RA/            # Bản đã chốt hoàn thiện (<tên>_final.md, bất biến)
├── THAM-KHAO/         # Tài liệu tra cứu, quy chuẩn tham chiếu (chỉ đọc)
└── BAN-MAU/           # Mẫu báo cáo, biểu mẫu áp dụng (chỉ đọc)
```

## Dự án mẫu chuẩn
- `CAC-DU-AN/DU-AN-MAU-SU-THAT/`: Dự án mẫu chuẩn của bộ khung, chứa các ví dụ minh hoạ và cấu trúc thư mục quy chuẩn. Đây là thư mục chỉ đọc được hook an toàn bảo vệ.

## Bắt đầu dự án mới
Chạy script cài đặt:
```bash
/bin/bash scripts/setup.sh
```
Script sẽ khởi tạo dự án đầu tiên `THU-SU-THAT` (sao chép từ mẫu) và `DU-AN-01` với đầy đủ cấu trúc trên.
