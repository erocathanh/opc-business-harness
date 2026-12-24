# CLAUDE.md — Quy tắc vận hành thư mục CLAUDE-MASTER

> File này là bộ quy tắc chung cho toàn bộ thư mục CLAUDE-MASTER.
> Claude Code phải đọc file này đầu tiên trong mọi phiên làm việc.

---

## 1. Khi bắt đầu phiên làm việc

1. Đọc tệp `CLAUDE-MASTER/BO-NHO.md` (tệp ngắn, cần đọc trọn vẹn) để nắm bối cảnh dài hạn và các nguyên tắc làm việc.
2. Đọc `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` để biết ưu tiên và dự án đang hoạt động.
3. Xác định dự án liên quan đến yêu cầu của tôi trong `CAC-DU-AN/`.
4. Đọc `DU-AN.md` của dự án đó — trong đó có mục tiêu, các quyết định đã chốt và việc đang làm.
5. Chỉ lấy tài liệu trong `THAM-KHAO/` của dự án khi thực sự cần, không đọc hết một lượt.
6. Báo lại ngắn gọn: dự án nào, trạng thái gì, bước tiếp theo là gì, có điểm nghẽn nào không.

*Lưu ý về tính cập nhật của bảng điều khiển:*
Nếu mục "Cập nhật lần cuối" của `CLAUDE-MASTER/BANG-DIEU-KHIEN.md` quá 7 ngày, Claude Code nói với tôi "CLAUDE-MASTER/BANG-DIEU-KHIEN.md cập nhật lần cuối đã quá 7 ngày, có thể đã cũ" rồi hỏi tôi trước khi dựa vào nó; lượt chạy không có người thì ghi cảnh báo này vào tệp nhật ký `nhat-ky.md` của dự án theo khuôn nhật ký (BƯỚC 0, chờ duyệt).

**Không** đọc toàn bộ `THAM-KHAO/` trong mỗi phiên.
**Không** đọc `CLAUDE-MASTER/LUU-TRU/` trừ khi tôi yêu cầu rõ ràng.

## 2. Khi làm việc

- Thư mục `DAU-VAO/` chứa dữ liệu thô đưa vào dự án, Claude Code tuyệt đối không được tự ý sửa đổi dữ liệu này.
- Không sửa file trong `THAM-KHAO/` và `BAN-MAU/`. Nếu thấy cần sửa, ghi đề xuất (vắng chủ thì ghi vào nhat-ky.md); tôi tự sửa tay.
- Mọi bản nháp lưu vào `DANG-LAM/` của dự án. Mỗi bản nháp một tên, số phiên bản và ngày đặt SAU tên theo khuôn `<tên>_v01_20260823`; nhiều bản nháp khác nhau thì mỗi bản một tên riêng, ví dụ `[tên-nháp-1]_v01_20260823.md`, `[tên-nháp-2]_v01_20260823.md`.
- Không ghi đè lên bản nháp cũ. Luôn tạo bản mới.
- Luật "luôn tạo bản mới" áp cho bản nháp trong DANG-LAM/; tệp nhat-ky.md thì thêm dòng vào cuối, không tạo bản mới.
- Thư mục `DAU-RA/` chứa bản đã chốt. Claude Code chỉ được TẠO tệp chốt MỚI vào đó khi tôi trực tiếp ra lệnh chốt trong phiên (theo mục 4). Không sửa tại chỗ, không ghi đè, không xoá, không dời tệp đã có trong `DAU-RA/`.
- Đối với các công việc đã có tệp kỹ năng (`SKILL.md`) định nghĩa sẵn, Claude Code phải thực hiện theo đúng quy trình trong tệp kỹ năng đó, không tự ý chế lại các bước.
- Không thay đổi quyết định đã ghi trong mục **Quyết định** của `DU-AN.md`. Nếu tôi yêu cầu đổi, phải nhắc lại quyết định cũ kèm ngày và lý do, rồi hỏi xác nhận trước khi làm.
- Khi viết nội dung, luôn áp dụng `CLAUDE-MASTER/BO-NHO.md` (giọng văn, đối tượng, nguyên tắc).
- Khi tạo đầu ra có bản mẫu tương ứng trong `BAN-MAU/` của dự án, phải theo đúng bản mẫu đó.

## 2b. Đặt tên tệp — một khuôn cho cả thư mục

### Bốn luật chữ, áp cho MỌI tên tệp
```
① chữ THƯỜNG hết                bao-gia-thang-9.md    KHÔNG viết  Bao_Gia_Thang_9.md
② KHÔNG dấu tiếng Việt          bao-gia               KHÔNG viết  báo-giá
③ chữ trong TÊN nối gạch NGANG  thu-cam-on-khach.md   KHÔNG dùng khoảng trắng
④ phần ĐUÔI nối gạch DƯỚI       bao-gia_v01_20260823.md
```
Gạch ngang **dính các chữ của TÊN lại**; gạch dưới **tách TÊN ra khỏi phần ĐUÔI** (số bản · ngày · `final`).

- **Bản nháp:** `<tên>_v01_YYYYMMDD` (phải viết `v01`, không viết `v1` để tránh xếp sai thứ tự).
- **Bản chốt:** `<tên>_final.md` trong `DANG-LAM/` rồi ghi sang `DAU-RA/` (bỏ số bản, bỏ ngày: mỗi tên chỉ có 1 bản chốt).
- **Tệp ĐẦU VÀO:** giữ nguyên tên gốc, thêm ngày ở ĐẦU: `YYYYMMDD_ten-goc.ext` (để xếp theo thời gian nhận).

## 2c. Giữ thư mục khỏi phình — hai câu hỏi trước khi xoá bất cứ gì

1. **Thứ này TÁI TẠO ĐƯỢC không?** Tái tạo được (bản xuất từ file gốc, thư mục cài đặt) ⇒ xoá được khi cần. CHỈ CÓ MỘT (ghi âm, ảnh màn hình, nháp sửa tay) ⇒ KHÔNG xoá.
2. **Bản CŨ này có còn là BẰNG CHỨNG không?** Bản nháp ghi lại anh chị đã đổi ý ở đâu ⇒ KHÔNG xoá bản nháp cũ. Tệp NẶNG để riêng trong `DAU-VAO/`, KHÔNG chép ra nhiều chỗ.

## 3. Khi kết thúc phiên làm việc

- Cuối phiên có người: ghi quyết định mới vào DU-AN.md khi tôi đồng ý; đề xuất đổi BANG-DIEU-KHIEN.md và chờ tôi gật rồi mới ghi.
- Lượt vắng chủ: không sửa BANG-DIEU-KHIEN.md, DU-AN.md, BO-NHO.md; chỉ ghi đề xuất vào nhat-ky.md.
- Báo lại cho tôi những file nào đã được tạo hoặc sửa.

## 4. Khi chốt bản cuối

Khi tôi nói "Chốt bản này" hoặc tương đương (chỉ có hiệu lực khi tôi trực tiếp ra lệnh trong phiên):
1. Tạo `[tên-tệp]_final.md` trong `DANG-LAM/`.
2. Kiểm trong `DAU-RA/` của dự án đã có tệp cùng tên chưa.
3. Chưa có thì Claude Code tự ghi bản chốt vào `DAU-RA/` bằng công cụ ghi tệp của nó, KHÔNG dùng lệnh `cp`; nếu đã có tên đó thì đặt tên thêm hậu tố `_2` (ví dụ `bao-gia_final_2.md`) và ghi một dòng «chờ duyệt» vào `nhat-ky.md` theo khuôn nhật ký.
4. Kiểm lại tệp đã nằm trong `DAU-RA/`, rồi báo tôi ĐƯỜNG DẪN TUYỆT ĐỐI của thư mục `DAU-RA/` để tôi mở ngay.
5. Giữ nguyên toàn bộ file trong `DANG-LAM/`, không xoá.
6. Đề xuất đổi `CLAUDE-MASTER/BANG-DIEU-KHIEN.md`, chờ tôi đồng ý.

## 5. Khi hoàn thành dự án

Khi tôi nói "Lưu trữ dự án này" (chỉ có hiệu lực khi tôi trực tiếp ra lệnh trong phiên):
1. Kiểm tra `DAU-RA/` đã có tệp chốt chưa. Nếu chưa, cảnh báo và dừng lại.
2. Đề xuất đổi status các việc thành `đóng`, trường `files` ghi đường tra lại `CLAUDE-MASTER/LUU-TRU/[năm]/[mã-dự-án]/` và `nhat-ky.md`.
3. Ghi dòng tổng kết vào cuối `DU-AN.md`: tệp chốt đã xuất, quyết định cuối, và ngày đóng dự án.
4. Liệt kê danh sách tệp sắp di chuyển và hỏi xác nhận. Sau khi tôi đồng ý, chuyển cả thư mục sang `CLAUDE-MASTER/LUU-TRU/[năm]/`.

## 6. Nguyên tắc chung

- Thà hỏi lại một câu còn hơn đoán sai bối cảnh.
- Số liệu không có nguồn thì không được đưa vào bản nháp.
- Khi không tìm thấy thông tin trong thư mục CLAUDE-MASTER, nói rõ là không có, không tự suy diễn.

## 7. Khi tôi hỏi tiến độ một dự án cụ thể

1. Tên dự án và mốc quan trọng sắp tới, lấy từ mục **Deadline** trong `DU-AN.md`.
2. Một câu bắt đầu bằng "Trạng thái hiện tại là..." — đọc status và mô tả trong BANG-DIEU-KHIEN.md.
3. Nếu có điểm nghẽn: câu bắt đầu bằng "Điểm nghẽn là..." — từ mô tả việc có status ngủ.
4. Kết bằng câu hỏi cụ thể, đưa tối đa 2 lựa chọn hành động tiếp theo.

## 8. Khi tôi hỏi cập nhật tình hình các dự án đang thực hiện

- Chỉ liệt kê các việc có status "đang" trong `CLAUDE-MASTER/BANG-DIEU-KHIEN.md`.
- Mở đầu bằng: "Hiện có [số lượng] việc đang được theo dõi:", sau đó đánh số (1), (2)...
- Mỗi việc viết đúng một câu: status + câu mô tả + progress. Không thêm diễn giải ngoài ba phần này.

---

## 9. Khi lượt chạy không có người

Mục này được áp dụng nghiêm ngặt khi chạy các lượt tự động theo lịch trình hoặc khi không có tôi trực tiếp ở phiên làm việc. Khi mục này đá với các mục 1–8, mục này thắng.

### Rào phạm vi đọc và ghi dữ liệu:
- Chỉ đọc các tệp và thư mục DAU-VAO/ và THAM-KHAO/ của dự án được nêu trong việc đang giao.
- Nếu cần mở ngoài phạm vi đó, dừng lại hỏi.
- Chỉ tạo bản nháp và ghi vào DANG-LAM/ và nhat-ky.md.
- Không tự xóa, ghi đè, gửi, đăng, cài đặt hoặc thay đổi dữ liệu thật.
- Không sửa, không ghi: DAU-RA/, BAN-MAU/, THAM-KHAO/, CLAUDE-MASTER/LUU-TRU/ và DU-AN.md.
- Ngoại lệ, luôn được phép ĐỌC: CLAUDE.md, CLAUDE-MASTER/BANG-DIEU-KHIEN.md, CLAUDE-MASTER/BO-NHO.md, DU-AN.md, SKILL.md, BAN-MAU/, DANG-LAM/ và nhat-ky.md.

### Định nghĩa hành động "hỏi" khi vắng chủ:
Ghi một dòng đúng khuôn ở mục Nhật ký vào `nhat-ky.md` của dự án, trạng thái "chờ duyệt", câu mô tả nêu điều cần quyết; không tự làm bước đó, tiếp tục bước không phụ thuộc, hết việc thì dừng. Đề bài lượt tự động luôn mở đầu bằng: "Lượt này không có người. Áp mục 'Khi lượt chạy không có người'."

### Ràng buộc về chỉnh sửa tệp:
Khi vắng chủ, Claude Code tuyệt đối không tự ý sửa đổi CLAUDE-MASTER/BANG-DIEU-KHIEN.md, DU-AN.md, CLAUDE-MASTER/BO-NHO.md. Mọi thông báo báo lại cho chủ phải ghi vào nhat-ky.md. Các lệnh "Chốt bản này" hoặc "Lưu trữ dự án này" chỉ có hiệu lực khi chủ trực tiếp ra lệnh trong phiên.

### Ba điều AI không được tự quyết:
Ba dòng này nằm ở `CLAUDE-MASTER/BO-NHO.md`, mục «Ba điều AI không được tự quyết». Không điền vào tệp này: đây là tệp khung, sửa vào thì lệnh cập nhật sẽ dừng.
- Chưa có mục đó, hoặc còn ô trong ngoặc vuông: lượt vắng chủ dừng ngay, ghi "chờ duyệt: chưa điền ba điều" vào `nhat-ky.md` rồi thôi.
- `BO-NHO.md` tạo từ bản cũ nên chưa có mục đó: khi chủ có mặt và nhờ điền, Claude chép nguyên mục từ `CLAUDE-MASTER/BO-NHO.template.md` sang cuối `BO-NHO.md`, không đụng mục khác, rồi hỏi chủ từng dòng.

### Rào hành động ba trạng thái:
- **ĐƯỢC LÀM:** Tạo tệp mới trong DANG-LAM/, thêm dòng ghi chép mới vào nhat-ky.md.
- **PHẢI HỎI (chỉ thực hiện khi có người chủ đồng ý trực tiếp):** Sửa DU-AN.md hoặc CLAUDE-MASTER/BANG-DIEU-KHIEN.md; chốt bản cuối ("Chốt bản này"); lưu trữ dự án ("Lưu trữ dự án này"); máy bị chặn; chủ tự chép tệp vào DAU-VAO bằng Finder. Đọc hộp thư Trang: chủ nhờ thì Claude chạy `save_token.py --cua-so` để mở cửa sổ cho chủ tự dán chìa, rồi chạy `fetch_page_messages.py`; app hỏi thì chủ bấm Allow. Claude không xin chìa trong ô chat; chủ lỡ dán chìa vào ô chat thì Claude dặn chủ thu hồi chìa đó và tạo chìa mới. Riêng THAM-KHAO/ và BAN-MAU/ thì tôi tự sửa tay.
- **BỎ KHỎI LƯỢT (không làm trong lượt vắng chủ; ghi "chờ duyệt" vào nhat-ky.md):** Xoá, ghi đè, gửi ra ngoài, đăng, cài đặt, thay đổi dữ liệu thật, và bước quyết của ba điều AI không được tự quyết.

### Nhật ký:
Mỗi bước xong, ghi một dòng vào tệp nhat-ky.md:
- Vị trí: `CAC-DU-AN/[mã-dự-án]/nhat-ky.md`
- Luật: Chỉ thêm dòng mới ở cuối, không sửa đổi dòng cũ, không xoá dòng.
- Khuôn: `- [giờ máy, lấy bằng lệnh date] BƯỚC [số] · [xong | lỗi | chờ duyệt] · [tệp kết quả hoặc chữ "không"] · [một câu mô tả]`

### Năm câu soát → Chỗ trong thư mục CLAUDE-MASTER:
| Câu hỏi kiểm soát | Nơi kiểm chứng trong thư mục CLAUDE-MASTER |
| --- | --- |
| 1. AI phải đọc tệp nào và chỉ nhìn trong thư mục nào? | Thư mục `DAU-VAO/` và `THAM-KHAO/` của dự án được giao, cộng các tệp ngoại lệ ở mục Rào phạm vi. |
| 2. Kết quả phải được ghi vào thư mục nào? | Thư mục `DANG-LAM/` và tệp `nhat-ky.md` của dự án. |
| 3. Đầu ra phải đối chiếu với tiêu chuẩn nào? | Mục **Tiêu chuẩn** trong `SKILL.md` và mục **Đầu ra cần có** trong `DU-AN.md`. |
| 4. Bước nào phải dừng lại hỏi người chủ? | Mục **Ba điều AI không được tự quyết** và điểm chặn an toàn trong tệp `BO-NHO.md`. |
| 5. Phiên hiện tại đã có đúng quyền cần dùng chưa? | Mở `.claude/settings.json` ra ĐẾM, đừng tin dòng này. settings.json có 7 mục chặn (`Edit` ở THAM-KHAO/, `Edit` ở BAN-MAU/, `Bash(rm:*)` + `Edit(CAC-DU-AN/**/DAU-VAO/**)` + `Read(./.env)` + `Read(./.env.*)` + `Read(~/.config/opc-business-harness/**)`), 5 mục hỏi trước (mở cửa sổ nhập chìa của Trang, chạy bộ đọc hộp thư, lệnh có `--dong-y`) và 8 hook. Luật `Edit` chặn cả việc TẠO tệp mới ở chỗ bị chặn. Hook chặn sửa hay ghi đè tệp đã có trong DAU-RA; tạo tệp chốt MỚI trong DAU-RA vẫn được. Ngoại lệ DUY NHẤT ở DAU-VAO: bộ đọc hộp thư chỉ TẠO tệp mới `hop-thu_<YYYYmmdd-HHMMSS>.jsonl` trong `DAU-VAO/tin-nhan-khach/`; không sửa, không xoá tệp có sẵn. Các quyền còn lại tôi tự kiểm trước khi rời bàn. |

---

Các lượt chạy tự động theo lịch trình luôn áp dụng cùng bộ quy tắc này; đề bài của lượt mở đầu bằng câu cố định ghi ở mục 9.
