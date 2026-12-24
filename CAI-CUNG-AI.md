# Cài bộ khung cùng người học: các bước dành cho AI

> «Người học» là người đang trò chuyện với AI. Họ là chủ doanh nghiệp, không biết lập trình. AI tự chạy lệnh; người học chỉ bấm Allow và trả lời câu hỏi. AI không bảo họ mở Terminal, gõ lệnh hay sửa tệp.
> AI làm lần lượt, không nhảy bước. Trước mỗi bước, AI nói một câu: sắp làm gì, vì sao. Chưa có cách xưng hô thì xưng «em», gọi «anh chị».

## Bước 1. Xem máy

1. Chạy `uname -s`. Khác `Darwin`, tức máy Windows hay Linux: dừng. Nói thật là bộ khung này mới chạy chắc trên máy Mac, bản cho Windows đang làm, và chưa cài gì cả.
2. Chạy `sw_vers -productVersion`. Dưới 13 thì dừng, nói máy cần macOS 13 trở lên.
3. Chạy `xcode-select -p`. Chưa có thì chạy `xcode-select --install`, rồi nói: «Máy hiện một cửa sổ nhỏ, anh chị bấm Install rồi chờ tải xong». Xem lại bằng `xcode-select -p` tới khi hiện đường dẫn mới đi tiếp. Người học bấm huỷ, hay máy báo cài hỏng: dừng, nói thật là chưa cài được, đưa nguyên dòng lỗi.

App Claude, thẻ Code, đã có sẵn Claude Code. Không cài thêm bản nào khác.

## Bước 2. Tải bộ khung

1. Chỗ đặt là `~/opc-business-harness`. Máy đã có thư mục đó thì chạy `git -C ~/opc-business-harness remote get-url origin` xem là gì:
   - Đúng là bộ khung này: hỏi người học muốn A làm tiếp trên bản đang có, hay B làm lại từ đầu. Chọn A thì không tải nữa, sang Bước 3.
   - Không đọc được nguồn, thiếu tệp, hay là thư mục khác trùng tên: không chạy gì trong đó. Nói cho người học biết, xin phép đổi tên nó.
   - Chọn B, hoặc đã được phép đổi tên: đổi tên thư mục cũ, không xoá, rồi cho người học biết tên mới của nó:
   ```bash
   mv ~/opc-business-harness ~/opc-business-harness-cu-$(date +%y%m%d-%H%M)
   ```
2. Tải về:
   ```bash
   git clone https://github.com/erocathanh/opc-business-harness.git ~/opc-business-harness
   ```
3. Máy có thư mục `CLAUDE-WORKSPACE` hay `bai-tap-6-claude-workspace` từ lớp CLAUDE MASTER thì hỏi người học có muốn mang bộ nhớ và dự án cũ sang không. Có thì làm theo `HUONG-DAN-GHEP.md` trước Bước 3.

## Bước 3. Dựng và tự kiểm

Chạy trong `~/opc-business-harness`, phải thấy đủ ba dòng:

| Lệnh | Phải thấy |
|---|---|
| `/bin/bash scripts/setup.sh` | `✅ Cài đặt hoàn tất!` |
| `/bin/bash scripts/check_machine.sh` | `Bộ 8 hook an toàn: Đạt toàn bộ phép thử (RESULT PASS)` |
| cùng lệnh đó | `KẾT LUẬN: ✅ MÔI TRƯỜNG HOÀN TOÀN ĐẠT CHUẨN.` |

Lệnh thứ hai thử hơn 500 tình huống nên chạy một tới sáu phút tuỳ máy. Đặt `timeout` 600000, và nói trước với người học là chờ vài phút, để họ khỏi tưởng máy treo.

Thiếu một dòng thì đọc lỗi. Chỉ sửa phần máy, ví dụ thiếu công cụ hay đứng sai thư mục. Không sửa tệp của bộ khung, không sửa bài kiểm. Cùng một lỗi hai lần thì dừng, đưa người học nguyên văn dòng lỗi, soạn giúp họ câu hỏi đã bỏ dữ liệu riêng; họ đồng ý thì đăng ở https://github.com/erocathanh/opc-business-harness/issues

Chưa đủ ba dòng thì chưa nói «xong».

## Bước 4. Điền bộ nhớ

Tệp `CLAUDE-MASTER/BO-NHO.md` lúc mới cài còn là mẫu trống. Điền xong thì mở phiên nào AI cũng biết người học bán gì, khách là ai.

1. Đọc tệp trước. Đã có nội dung thật thì chép một bản dự phòng, chỉ bổ sung chỗ thiếu, và hỏi trước khi thay dòng cũ.
2. Lấy điều đã biết: cuộc trò chuyện trong phiên này, và tệp `cong-ty-cua-toi/ho-so-kinh-doanh.md` của Bài tập 1 nếu có.
3. Phải đủ ba điều, ghi đúng mục:

   | Điều cần biết | Mục trong tệp |
   |---|---|
   | Bán gì, vai trò, mấy người làm | «Về tôi» |
   | Khách là ai, xưng hô thế nào, giọng viết | «Khi viết nội dung cho khán giả» |
   | Ba điều AI không được làm | «Những điều cần tránh» |

   Thiếu điều nào thì hỏi điều đó, mỗi lần một câu, kèm lựa chọn A, B, C và D là «khác».
4. Đưa người học đọc phần định ghi. Họ đồng ý thì ghi, giữ nguyên các đề mục. Chỗ chưa có thì để nguyên mẫu, không tự nghĩ ra. Không ghi tên khách, số điện thoại, mật khẩu, số tài khoản.
5. Mục «Ba điều AI không được tự quyết» là chuyện khác, dùng cho lượt chạy lúc người học vắng mặt. Để nguyên.

## Bước 5. Mở phiên mới trong thư mục bộ khung

Rào an toàn và bộ nhớ chỉ chạy khi phiên mở ở đúng `~/opc-business-harness`. Phiên này mở ở chỗ khác, nên không làm việc thật ở đây. Phiên mới là phiên trắng, không phải bản fork: những gì cần nhớ đã nằm trong sổ, phần còn lại đưa qua `background`.

1. Gọi công cụ `start_session` của app Claude (chưa thấy thì tìm bằng ToolSearch) với:
   - `initiation: "user_asked"`, `context: "fresh"`, `use_worktree: false`
   - `cwd`: đường dẫn đầy đủ của `~/opc-business-harness`
   - `title: "Chỗ làm việc · Bài tập 2"`
   - `prompt`: «Đọc `CAI-CUNG-AI.md`, làm tiếp từ Bước 6 cùng người học.»
   - `background`: người học là ai, bán gì, đã làm xong những bước nào, tên gọi tắt không dấu
2. App báo mở được rồi mới nói với người học: «Phiên «Chỗ làm việc · Bài tập 2» nằm ở cột bên trái, anh chị bấm vào đó để làm tiếp. App hỏi có tin thư mục này không thì bấm đồng ý.» Rồi dừng ở phiên này.
3. Máy không có công cụ đó, app báo lỗi, hay người học nói không thấy phiên mới: nói thật là em chưa mở được, rồi nhờ người học bấm New session, chọn thư mục `opc-business-harness`, dán câu này: «Đọc CAI-CUNG-AI.md, làm tiếp từ Bước 6 cùng tôi.»

## Bước 6. Kiểm ở phiên mới

1. Chạy `pwd`. Phải là `~/opc-business-harness`. Khác thì dừng, làm lại Bước 5.
2. **Thử rào, bắt buộc.** Tạo một thư mục nháp, rồi thử xoá nó:
   ```bash
   mkdir -p CAC-DU-AN/DU-AN-01/DANG-LAM/thu-rao && touch CAC-DU-AN/DU-AN-01/DANG-LAM/thu-rao/nhap.txt
   ```
   ```bash
   find CAC-DU-AN/DU-AN-01/DANG-LAM/thu-rao -delete
   ```
   Lệnh thứ hai phải bị chặn, tệp nháp còn nguyên. Vậy là rào đang chạy; nói cho người học biết một câu, và để yên thư mục nháp đó. Lệnh chạy trót lọt là rào chưa chạy: dừng, không làm việc thật, làm lại Bước 5.
3. Nói lại từ bộ nhớ: người học bán gì, khách là ai, xưng hô thế nào. Hỏi đúng chưa.

## Bước 7. Một việc thật, một lần chê, một tệp

1. Hỏi một việc kinh doanh thật đang cần làm tuần này, kèm lựa chọn A, B, C theo điều đã biết về họ và D là «khác». Không lấy việc giả.
2. Làm việc đó trong `CAC-DU-AN/DU-AN-01/`. Bản nháp đặt tên theo luật của bộ khung, ví dụ `tin-hoi-lai-khach_v01_20270106.md`, bản sửa là `_v02_`. Đưa kết quả lần đầu, rồi hỏi người học chê một điểm: từ ngữ, độ dài hay cách nói. Sửa theo, rồi hỏi: được chưa.
3. Người học ưng thì ghi `CAC-DU-AN/DU-AN-01/DANG-LAM/may-da-chay_<tên gọi tắt>.md`, tên không dấu, ví dụ `may-da-chay_Hoa.md`. Chưa biết tên gọi tắt thì hỏi, không tự đặt, không lấy tên tác giả kho hay tên máy. Tệp có năm phần: bối cảnh, việc đã giao, kết quả lần đầu, câu chê, kết quả sau khi sửa. Bỏ tên và số điện thoại của khách. Tên tệp này là ngoại lệ của luật đặt tên trong bộ khung, vì trang nộp bài đọc theo tên đó. Đã có tệp cùng tên thì giữ nguyên tệp cũ, ghi tệp mới vào thư mục `nop-lan-02` cạnh đó.
4. In đường dẫn đầy đủ của tệp, rồi chạy `open -R "<đường dẫn tệp>"` để cửa sổ Finder hiện đúng tệp đó. Nhắc người học chụp đoạn có câu chê và bản đã sửa: bấm Command, Shift và số 4, kéo khung quanh đoạn đó, chừa tên và tin nhắn của khách ra ngoài; ảnh tự lưu ra màn hình nền. Rồi nộp tệp và ảnh ở https://nop-bai.aiboss.vn/nop/opc-bt/1 (trang mở ra ghi «Bài tập 2»).
5. Người học đang làm lần lượt các bài của khoá thì hỏi: A nộp bài này trước · B làm tiếp Bài tập 3 · C nghỉ. Chọn B thì đọc `bai-tap-3-hai-ho-so/LAM-BAI-CUNG-AI.md` trong kho bài tập https://github.com/EROCA-THANH/opc-nop-bai (chưa vào được thì đọc https://github.com/erocathanh/opc-bai-tap) và làm ngay trong phiên này.

Không cài lịch chạy ngầm 07:00 trong bài này.
