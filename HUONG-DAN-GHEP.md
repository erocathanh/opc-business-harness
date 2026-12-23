# Mang dữ liệu từ CLAUDE-WORKSPACE cũ sang

> Dành cho máy đã có thư mục `CLAUDE-WORKSPACE` hoặc `bai-tap-6-claude-workspace` từ lớp CLAUDE MASTER.
> AI làm các bước dưới đây, sau khi tải bộ khung và **trước khi chạy `setup.sh`**. Người học chỉ trả lời câu hỏi. Từ đây chỉ dùng **một** bộ não.

## Bước 1. Hỏi mang sang những gì

Mở thư mục cũ, kê cho người học: bộ nhớ có điền chưa, có những dự án nào. Rồi hỏi: A mang bộ nhớ và mọi dự án · B chỉ mang bộ nhớ · C chọn từng dự án · D không mang gì.

## Bước 2. Sao lưu thư mục cũ

```bash
ditto -c -k --keepParent "<thư mục cũ>" "<thư mục cũ>_backup_$(date +%Y%m%d-%H%M).zip"
```

Có tệp `.zip` rồi mới làm tiếp. Không sửa, không xoá, không dời thư mục cũ.

## Bước 3. Chép sang, không đè

Chép vào `~/opc-business-harness`, dùng `cp -n` cho tệp và `cp -Rn` cho thư mục:

| Trong thư mục cũ | Chép vào |
|---|---|
| `CLAUDE-MASTER/BO-NHO.md` | `CLAUDE-MASTER/BO-NHO.md` |
| `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` | `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` |
| từng thư mục trong `CAC-DU-AN/` | `CAC-DU-AN/` |

- **Không chép** `CLAUDE.md`, `.claude/`, `scripts/` hay hook của bản cũ: bộ khung có luật và rào mới.
- **Trùng tên:** so hai bản trước. Bản đang có trong bộ khung giống hệt tệp mẫu `.template.md`, hoặc `DU-AN-01` còn trống, thì thay bằng bản cũ của người học. Khác mẫu thì dừng, cho người học xem hai bản khác nhau ở đâu, hỏi giữ bản nào.

## Bước 4. Làm tiếp

Quay lại Bước 3 của [CAI-CUNG-AI.md](CAI-CUNG-AI.md). `setup.sh` không ghi đè tệp đã có, chỉ thêm phần còn thiếu.

## Bước 5. Kiểm ở phiên mới

Đọc `BANG-DIEU-KHIEN.md` rồi kể lại: đang có những dự án nào, việc nào ở ô Q1. Hỏi người học đúng chưa.
