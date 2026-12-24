# Bộ Đọc Hộp Thư Trang (tools/inbox-reader)

Bộ công cụ hỗ trợ người chủ doanh nghiệp tải và lưu trữ phản hồi thô của khách hàng từ Trang Meta về máy tính cá nhân để phân tích sự thật vận hành.

---

## 1. Mục đích
- Đọc lời nói của khách hàng để thấu hiểu vấn đề thực tế tại điểm chạm khách hàng.
- Hoạt động ở chế độ **CHỈ ĐỌC (Read-only)**, tuyệt đối không có tính năng gửi tin hay can thiệp vào hộp thư.

---

## 2. Bốn luật an toàn cốt lõi

1. **Chỉ thực hiện lệnh GET:** Bộ đọc chỉ gửi yêu cầu lấy dữ liệu (GET), không có bất kỳ lệnh POST/PUT/DELETE hay API gửi tin nào.
2. **Chìa khoá không bao giờ xuất hiện trên dòng lệnh hay trong ô chat:** người chủ tự dán Page Token vào một cửa sổ nhỏ, chữ được che, AI không nhìn thấy. Chìa được cất vào `~/.config/opc-business-harness/meta-page-token` với quyền bảo mật 600. Không bao giờ lưu token trong mã nguồn, git hay nhật ký.
3. **Kết quả đưa vào thư mục riêng:** Tệp dữ liệu thô được ghi mới vào `CAC-DU-AN/<dự-án>/DAU-VAO/tin-nhan-khach/` với định dạng JSONL (quyền 600). Thư mục này được rào chắn bởi gitignore và hook an toàn.
4. **Mặc định che thông tin định danh (PII):** Tự động thay ID người gửi và ID hội thoại bằng mã giả danh (tính từ tệp muối riêng của máy; lộ tệp muối thì mã không còn kín), che số điện thoại, email, số tài khoản. Tên khách hàng được nhận diện và che từ người gửi và từ `CLAUDE-MASTER/ten-that.txt`; tên gọi dưới 3 ký tự và tên khách KHÔNG có trong hai nguồn đó có thể còn sót, do đó người chủ cần đọc lại tệp trước khi đưa cho máy xử lý.

---

## Giới hạn — những thứ bộ đọc CHƯA che được

Những dữ liệu và trường hợp bộ đọc chưa thể che tự động:
- Biệt danh và tên người thứ ba không có trong hai nguồn tên (`CLAUDE-MASTER/ten-that.txt` và tên khách trong phản hồi Meta).
- Tên gọi dưới 3 ký tự.
- Số điện thoại thiếu số 0 ở đầu mà không có chữ gợi ý đứng cạnh, trộn chữ với số, tách sang nhiều tin hoặc kiểu viết lạ có thể sót, đọc lại tệp trước khi dùng.
- Email viết kiểu `ten [at] mien [dot] com`.
- Số tài khoản không kèm chữ STK hoặc ngắn hơn 10 số.
- Số căn cước công dân, số hộ chiếu, biển số xe, mã số thuế, địa chỉ nhà.
- Đường dẫn và tên tệp nằm trong tin.

Chữ số và chữ cái dạng rộng, ký hiệu ghép, biểu tượng phím số được đưa về dạng thường trước khi che; ký tự vô hình bị bỏ. Số điện thoại hay email bị cố ý viết lách (chèn dấu vào giữa chữ số, viết số bằng chữ, tách ra nhiều tin) thì bộ đọc không nhận ra.

Bước chuẩn hoá có thể làm mất phân biệt giữa các ký hiệu (số mũ, phân số, chữ ghép) và bỏ ký tự điều khiển, nên tệp kết quả không phải bản nguyên văn từng ký tự; cần đúng từng ký hiệu thì đối chiếu tin gốc trên Trang.

Tin có dữ liệu riêng viết khác thường mà bộ đọc dò ra nhưng không che được thì bị bỏ nội dung, đếm ở dòng «Tin bỏ nội dung». Số ở dòng "Tin bỏ nội dung" cao bất thường thì xem lại tin gốc trên Trang; bộ đọc không sửa gì trên Trang. Khách có tên gọi trùng một từ thường gặp (ví dụ Mai, Hoa) thì từ đó cũng bị thay bằng mã, cả khi gõ có dấu lẫn không dấu. Bộ đọc không tự ngăn máy AI đọc tệp chìa — việc đó do bộ hook của repo làm. Người chủ đọc lại tệp trước khi đưa cho máy AI.

---

## 3. Hướng dẫn lấy Page Token từ Meta

Đã kiểm ngày 30/09/2026 với một app Meta mới (loại Business, có business portfolio): đọc được tin của khách qua Graph API Explorer. Bộ đọc trong repo là mã mới, chạy lần đầu trên máy anh chị.

### Các bước thực hiện:
1. **Tạo ứng dụng:** Truy cập cổng phát triển `developers.facebook.com` → Tạo ứng dụng mới → Chọn loại ứng dụng **Business** (Doanh nghiệp) → Kết nối ứng dụng với **Business Portfolio** của anh chị.
2. **Cấu hình quyền hạn:** Thêm sản phẩm *Facebook Login for Business* hoặc *Messenger* với các quyền sau:
   - `pages_show_list`
   - `pages_messaging`
   - `pages_manage_metadata`
   - `pages_read_engagement`
   *(Nếu Trang thuộc Portfolio nhưng không hiển thị trong danh sách, thêm quyền `business_management`).*
3. **Tạo token qua Graph API Explorer:**
   - Mở công cụ Graph API Explorer.
   - Tại ô **User or Page**, bấm chọn đúng Trang doanh nghiệp của anh chị (tài khoản thao tác cần có quyền quản trị hoặc nhắn tin trên Trang).
   - Bấm nút **Generate Token** để tạo Page Token ngắn hạn.
4. **Lưu chìa vào máy bằng cửa sổ nhỏ:**
   Chép chìa vừa tạo, rồi nói với AI: «Mở cửa sổ để tôi dán chìa của Trang.» AI chạy lệnh dưới đây, app hỏi thì bấm Allow:
   ```bash
   python3 tools/inbox-reader/save_token.py --cua-so
   ```
   - Máy hiện cửa sổ «Lưu chìa của Trang». Anh chị dán chìa vào ô rồi bấm **Lưu**. Chữ trong ô được che. AI chỉ nhận câu báo đã lưu hay chưa.
   - **Không dán chìa vào ô chat.** Chữ trong ô chat được gửi tới máy chủ AI và nằm lại trong phiên. Lỡ dán rồi thì tạo chìa mới, bỏ chìa cũ.
   - Cửa sổ chờ khoảng một phút rưỡi. Hết giờ thì nhờ AI mở lại.
   - Lưu xong, lệnh xoá chìa khỏi bộ nhớ tạm, nếu bộ nhớ tạm vẫn đang giữ đúng chìa đó. Chưa xoá được thì lệnh báo: chép một dòng chữ bất kỳ để thay nó. Máy có phần mềm lưu lịch sử chép dán thì mở phần mềm đó, xoá dòng có chìa.
   - Máy đang lưu một chìa cũ thì cửa sổ nói rõ: bấm **Lưu** là chìa mới thay chìa cũ.

   Chi tiết cho AI: chạy bằng tài khoản thường, không `sudo`. Bộ lưu chìa chỉ chặn chuỗi rỗng, có khoảng trắng, có ký tự lạ, có dấu nháy, là đường dẫn, hoặc quá ngắn. Kho cấu hình cần đặt trên ổ hỗ trợ quyền POSIX (ổ trong của máy); ổ ngoài FAT/exFAT hay thư mục mạng có thể bị từ chối vì không giữ quyền 600/chủ sở hữu. Khi lưu, nếu tệp muối đã có sẵn, bộ lưu chìa kiểm tra chặt chẽ tính hợp lệ (phải là tệp thường, đúng 32 byte, thuộc người dùng hiện tại, không có nhiều tên liên kết; quyền lỏng ⇒ siết về 600 rồi dùng (có báo)) trước khi công bố chìa; nếu muối có sẵn không đạt chuẩn (lối tắt, không phải tệp thường, quá ngắn, dài hơn 32 byte, không thuộc người dùng hiện tại) sẽ từ chối lưu chìa. Khi tệp muối đang có nhiều tên liên kết (có thể một lượt lưu khác chưa dọn xong), bộ lưu chìa thử lại tối đa 3 lần cách 0.2s; nếu vẫn còn nhiều tên liên kết sẽ từ chối lưu chìa với hướng dẫn đợi một lúc rồi chạy lại, không tự ý đổi tên tệp muối. Thư mục cấu hình `opc-business-harness`, tệp chìa cũ hoặc tệp muối cũ nếu là lối tắt thì bộ lưu chìa từ chối thao tác (thư mục cha `~/.config` là lối tắt thì được chấp nhận).

---

## 4. Cách sử dụng bộ đọc tin nhắn

Lưu chìa xong, nói với AI: «Đọc tin nhắn của Trang về dự án <tên dự án>.» AI chạy lệnh dưới đây, app hỏi thì bấm Allow:
```bash
python3 tools/inbox-reader/fetch_page_messages.py --du-an THU-SU-THAT
```

Không đặt tên dự án trùng tên dự án mẫu, kể cả viết thường.

- Màn hình sẽ chỉ in số đếm thống kê: số hội thoại, số tin nhắn, số vị trí đã che, số tin bỏ nội dung, số bỏ qua và đường dẫn tệp kết quả.
- Tệp kết quả có định dạng: `hop-thu_<YYYYmmdd-HHMMSS>.jsonl`.
- Nếu mọi hội thoại đều lỗi: bộ đọc in «Không đọc được hội thoại nào (N hội thoại đều lỗi). Đợi ít phút rồi chạy lại.», mã 1, không tạo tệp.
- Nếu có hội thoại bỏ qua nhưng không phải tất cả: bộ đọc ghi bình thường, sau các dòng số đếm in thêm «Có N hội thoại không đọc được; các hội thoại còn lại đã ghi đủ.», mã 0.
- Nếu lỗi hoặc ngắt xảy ra sau khi tệp kết quả đã công bố: bộ đọc cố gắng thông báo «Đã lưu kết quả tại <đường dẫn đầy đủ>. Lỗi sau khi lưu: <lý do>{còn tệp tạm <tên> nếu có}» (đầu ra thông báo được lọc sạch token trước khi in; ngắt phát sinh trong lúc thông báo vẫn được tôn trọng). Mã thoát: ưu tiên ngắt ngang (KeyboardInterrupt) thoát mã 130 (kể cả khi ngắt xảy ra trong lúc dọn dẹp hoặc in thông báo); lệnh kết thúc (SystemExit khác 0) giữ đúng mã; lỗi dọn dẹp hoặc lỗi thông thường sau công bố thoát mã 0 (kèm cảnh báo vì dữ liệu chính đã an toàn).

### Phiên bản Graph API và cờ tuỳ chọn:
- **Phiên bản API:** Bộ đọc hỏi Graph API v25.0 (Meta hỗ trợ bản này tới 29/07/2028). App Meta gọi API lần đầu sau khi đã có bản mới hơn sẽ được Meta tự phục vụ bằng bản mới hơn; khi đó bộ đọc in một dòng cho biết bản đang phục vụ. Muốn hỏi thẳng một bản khác: `--api-version vNN.N`.
- **Cờ `--limit N`:** Giới hạn số lượng hội thoại cần đọc (mặc định 15, tối đa 50). Ví dụ: `--limit 20`.
- **An toàn thư mục và ổ đĩa:** Thư mục `CAC-DU-AN` có lối tắt thì bộ đọc từ chối ghi. Chạy bằng tài khoản thường (không `sudo`), kho cấu hình và thư mục dự án đặt trên ổ hỗ trợ quyền POSIX (ổ trong của máy); ổ ngoài FAT/exFAT hay thư mục mạng có thể bị từ chối vì không giữ quyền 600/chủ sở hữu. Bộ đọc dùng cơ chế công bố tệp an toàn (không ghi đè qua liên kết cứng); nếu ổ đĩa không hỗ trợ cách ghi này thì bộ đọc báo lỗi và yêu cầu chuyển thư mục dự án sang ổ trong của máy rồi chạy lại.

### Một số lưu ý về giới hạn của Meta:
- Mỗi hội thoại, Graph API chỉ trả về tối đa 20 tin nhắn gần nhất.
- Các tin nhắn chờ hoặc hội thoại im lặng quá 30 ngày sẽ không xuất hiện trong danh sách.
- Page Token ngắn hạn sẽ hết hạn sau một khoảng thời gian; khi hết hạn thì lấy chìa mới rồi nhờ AI mở lại cửa sổ dán chìa.
- Quy định 24 giờ của Meta chỉ áp dụng khi GỬI tin nhắn. Bộ đọc này chỉ ĐỌC nên không bị ảnh hưởng bởi chính sách 24 giờ.

---

## 5. Dữ liệu tin nhắn và Trách nhiệm bảo mật

- **Mục đích sử dụng:** Dữ liệu tin nhắn chỉ được dùng nội bộ để thấu hiểu nhu cầu và nâng cao chất lượng phục vụ khách hàng. Tuyệt đối không dùng để dựng hồ sơ quảng cáo trái phép hay mua bán dữ liệu.
- **Xoá dữ liệu:** Khi không còn nhu cầu phân tích, hãy chủ động xoá các tệp `hop-thu_*.jsonl` trong thư mục dự án và cả trong thư mục sao lưu (`~/opc-business-harness-backups`). Nếu khách hàng yêu cầu xoá dữ liệu cá nhân, người chủ có trách nhiệm xoá triệt để ở cả hai nơi.
- **Bảo mật token:** Giữ kín token trên máy cá nhân, không chia sẻ hay chụp ảnh màn hình chứa token.
- **Tuân thủ chính sách:** Việc đưa nội dung tin nhắn cho các dịch vụ AI xử lý thuộc trách nhiệm của người chủ, cần đảm bảo tuân thủ Điều khoản Nền tảng Meta:
  - https://developers.facebook.com/terms
  - https://developers.facebook.com/devpolicy
