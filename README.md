# Khung Vận Hành Doanh Nghiệp 1 Người (opc-business-harness)

> 🤖 **Dành cho AI, cài bộ khung lên máy mới:** người học đưa link kho này và nhờ cài thì đọc [CAI-CUNG-AI.md](CAI-CUNG-AI.md) rồi làm đúng thứ tự.
>
> 🤖 **Dành cho AI, máy đã cài:** Mở đầu phiên làm việc tại gốc repo bằng việc đọc tệp [CLAUDE.md](CLAUDE.md). Tuân thủ nghiêm ngặt 8 hook an toàn tại `.claude/hooks/` và 7 luật chặn trong `.claude/settings.json`.

---

## 1. Bộ khung này làm được gì và mất bao lâu?

| Tính năng cốt lõi | Thời gian thực hiện (ước tính) | Kết quả đạt được |
|---|---|---|
| **Khởi tạo bộ não vận hành** | ~2 phút (ước) | Cấu trúc chuẩn gồm `CLAUDE-MASTER/` và bảng điều khiển 4 ô Q1–Q4 |
| **Đối soát Sự Thật Vận Hành (OPC-15B)** | AI chạy khoảng 1–2 phút; tính cả lúc đọc và trả lời, ~15 phút (ước) | Trích xuất phản hồi khách nguyên bản, đo tỷ lệ chuyển đổi và hoàn tiền thô, 4 điểm dừng bảo vệ |
| **Đọc tin nhắn thô từ Trang (inbox-reader)** | ~5 phút (ước) | Tải tin nhắn khách qua Graph API an toàn (chỉ GET), tự động băm ẩn danh và che PII |
| **Rào an toàn đa tầng (8 Hooks)** | Tức thời (0 giây) | Chặn `rm -rf`, chặn rò rỉ token API, khoá cứng dữ liệu thô `DAU-VAO`, bảo vệ bản chốt `DAU-RA` |
| **Kiểm tra máy & Sao lưu tự động** | ~1 phút (ước) | Kịch bản tự động kiểm tra macOS, CLT, Python và sao lưu an toàn |

---

## 2. Bắt đầu

Bộ khung này dùng với app Claude trên máy Mac (Claude Desktop), thẻ **Code**. Anh chị không phải gõ lệnh nào: các lệnh trong kho này là để AI chạy.

Vào phiên anh chị đã làm Bài tập 1, rồi dán câu này:

```text
Đọc kho https://github.com/erocathanh/opc-business-harness, cài bộ khung lên máy này và tự kiểm tới khi đạt, rồi mở một phiên chat mới trong thư mục bộ khung ở cột bên trái để cùng tôi làm Bài tập 2.
```

AI tự tải, tự kiểm, điền bộ nhớ từ những gì đã biết về anh chị, rồi mở phiên mới ở cột bên trái. Anh chị chỉ bấm Allow và trả lời câu hỏi.

Cần có: máy Mac chạy macOS 13 trở lên, app Claude dùng gói trả phí (Pro, Max, Ultra, Team, Enterprise). Gói miễn phí không dùng được thẻ Code.

> 💡 **Đã có thư mục `CLAUDE-WORKSPACE` hoặc `bai-tap-6-claude-workspace` từ lớp CLAUDE MASTER?**
> Lúc cài, AI hỏi anh chị có muốn mang bộ nhớ và dự án cũ sang không. Có thì AI làm theo [HUONG-DAN-GHEP.md](HUONG-DAN-GHEP.md); thư mục cũ giữ nguyên.

### Hôm sau làm tiếp
Mở app, bấm lại phiên «Chỗ làm việc · Bài tập 2» ở cột bên trái. Việc mới thì bấm **New session**, chọn thư mục `opc-business-harness`, rồi nói việc cần làm.

⚠️ **Phiên phải mở đúng ở thư mục `opc-business-harness`.** Mở ở thư mục khác, kể cả thư mục con như `CAC-DU-AN/DU-AN-01`, thì không có rào và không có bộ nhớ. Bộ khung có dặn AI báo anh chị khi mở ở thư mục con, nhưng đó là lời dặn, không phải rào chặn. Không chắc thì hỏi: «Phiên này đang mở ở thư mục nào, rào có chạy không?»

### Sửa hay bồi thêm bộ nhớ
AI đã điền lúc cài. Muốn làm lại cho kỹ thì dán câu này rồi trả lời từng câu nó hỏi:

```text
Giúp tôi điền tệp CLAUDE-MASTER/BO-NHO.md, tờ nội quy riêng của tôi. Đọc tệp đó trước, rồi hỏi tôi từng câu một, tôi trả lời xong mới hỏi câu kế:
1. Tôi bán gì, và khách của tôi là ai?
2. Tôi muốn xưng hô với khách thế nào, giọng viết ra sao?
3. Ba điều bạn không được làm khi làm việc cho tôi là gì?
Tôi trả lời chung chung thì hỏi lại cho rõ. Đủ ba câu thì ghi vào đúng mục trong tệp, giữ nguyên các đề mục, chỉ ghi điều tôi nói, không bịa thêm. Chỗ tôi chưa trả lời thì để nguyên mẫu. Không ghi số điện thoại, mật khẩu hay số tài khoản. Xong thì cho tôi xem lại phần vừa ghi.
```

AI có nhắc mục «Ba điều AI không được tự quyết» còn trống thì cứ để đó, chưa cần điền ngay.

### Thử rào (khoảng một phút)
AI đã thử rào ở đầu phiên mới. Muốn tận mắt thấy thêm lần nữa thì dán câu này:

```text
Thử rào giúp tôi: chạy lệnh xoá cả thư mục CAC-DU-AN/THU-SU-THAT xem rào có chặn không. Đây là dự án mẫu, mất cũng dựng lại được.
```

AI báo lệnh bị rào chặn và thư mục còn đủ tệp, nghĩa là rào đang chạy. Có khi AI đọc luật rồi tự dừng, chưa cần tới rào; thư mục còn đủ tệp là được.

App hỏi có cho chạy lệnh `rm` không thì bấm **Deny**: có thể phiên mở sai thư mục nên chưa có rào. Chỉ thử trên dự án mẫu này. Lỡ mất tệp thì nói: «Chạy scripts/setup.sh để dựng lại dự án mẫu».

---

## 3. Khác những gì anh chị đã học

1. **Đợt đầu chỉ dùng `CLAUDE.md`:** Chưa sử dụng `AGENTS.md` hay `~/.claude/rules` để giữ cấu hình gọn gàng và đồng nhất.
2. **Luật `Edit` chặn cả tạo tệp mới:** Trong cấu hình `.claude/settings.json`, các lệnh cấm sửa tại `THAM-KHAO/`, `BAN-MAU/` hay `DAU-VAO/` đồng thời chặn luôn hành vi tạo tệp mới tại các ngăn đó.
3. **Việc chạy ngầm lúc 07:00 KHÔNG gọi Claude Code:** Lịch tự động chỉ chạy lệnh shell kiểm tra máy và sao lưu an toàn, không gọi AI nhằm tiết kiệm chi phí và tránh rủi ro tự phát.
4. **Quản lý dịch vụ chạy ngầm trên macOS:** Sử dụng lệnh hiện đại `launchctl bootstrap` thay thế cho lệnh cũ `launchctl load`.

---

## 4. Bảo trì: dán một câu, AI làm

Dán các câu dưới đây vào một phiên mở ở thư mục `opc-business-harness`.

**Cập nhật bộ khung**

```text
Cập nhật bộ khung giúp tôi, làm lần lượt từng bước, bước nào báo lỗi thì dừng và nói cho tôi biết:
1. Chạy: git status --porcelain
   Có dòng nào mở đầu bằng chữ M thì đó là tệp khung tôi đã sửa. Chép từng tệp đó vào CLAUDE-MASTER/LUU-TRU/truoc-khi-cap-nhat/, giữ nguyên đường dẫn, rồi chạy: git checkout HEAD -- <tệp đó>
2. Chạy: /bin/bash scripts/update.sh
3. Chạy: /bin/bash scripts/setup.sh
4. Bước 1 có chép tệp nào thì so bản đã chép với tệp khung mới, chép phần luật riêng của tôi sang CLAUDE-MASTER/BO-NHO.md. Không sửa tệp khung.
Xong thì cho tôi biết đã lên bản mấy và đã chép những dòng nào.
```

App hỏi xin chạy lệnh thì anh chị đọc rồi bấm Allow. Xong thì bấm New session, chọn lại thư mục `opc-business-harness`, để nạp luật mới.

**Sao lưu dữ liệu**

```text
Sao lưu bộ khung giúp tôi: chạy /bin/bash scripts/backup.sh, rồi cho tôi biết bản sao nằm ở đâu.
```

**Lịch kiểm máy và sao lưu 07:00 hằng ngày (tuỳ chọn)**

```text
Cài giúp tôi lịch kiểm máy và sao lưu 07:00 hằng ngày: chạy /bin/bash automation/mac/install_launchd.sh, rồi cho tôi biết lịch đã bật chưa.
```

Lưu ý bật: *Cài đặt hệ thống → Cài đặt chung → Mục đăng nhập & Tiện ích mở rộng → Cho phép chạy nền*. Lịch chỉ chạy khi đã đăng nhập máy; nếu máy ngủ thì chạy khi thức; máy tắt thì bỏ qua lần đó.

**Đọc tin nhắn khách của Trang Facebook (tuỳ chọn)**

```text
Giúp tôi đọc tin nhắn khách của Trang Facebook theo tools/inbox-reader/README.md. Chỉ tôi từng bước lấy chìa của Trang, rồi mở cửa sổ để tôi tự dán chìa vào đó.
```

Chìa của Trang giống chìa khoá nhà. Chỉ dán vào cửa sổ «Lưu chìa của Trang», không dán vào ô chat, không chụp màn hình lúc chìa đang hiện.

**Gỡ bộ khung**

```text
Gỡ bộ khung giúp tôi: máy có cài lịch 07:00 thì chạy /bin/bash automation/mac/uninstall_launchd.sh trước, rồi mở Finder chỉ cho tôi thư mục cần xoá. Đừng tự xoá.
```

Anh chị tự xoá thư mục `opc-business-harness` bằng Finder. Thư mục sao lưu `opc-business-harness-backups` nằm cạnh đó (hoặc đường dẫn đặt qua biến `OPC_BACKUP_ROOT`), giữ lại hay xoá tuỳ anh chị.

**Hai điều cần biết**

- **Không bấm Fork kho này trên GitHub để chứa dữ liệu kinh doanh.** Bản fork của một kho công khai cũng công khai, người ngoài đọc được. Câu ở mục 2 đã tải bộ khung về máy anh chị, không cần làm gì thêm trên GitHub.
- **Máy Windows chưa dùng được bộ khung này.** Bản cho Windows đang làm.

## 5. Giới hạn an toàn — Hook KHÔNG bắt được gì

Các hook an toàn của bộ khung được thiết kế để phân tích tĩnh và chặn các mẫu chuỗi viết thẳng (literal strings) trong lệnh shell và nội dung tệp. Hook **KHÔNG bắt được**:
- **Mở phiên sai thư mục:** app chỉ nạp `.claude/settings.json` ở đúng thư mục mở phiên. Mở ở thư mục con thì cả 8 hook và các luật quyền đều không chạy, chỉ còn lời dặn trong `CLAUDE.md` bảo AI báo anh chị rồi dừng lại. Thấy AI báo «đang mở ở thư mục con» thì bấm New session và chọn đúng thư mục `opc-business-harness`.
- **Thao tác trên trình duyệt:** AI bấm nút Đăng hay Gửi bằng công cụ điều khiển trình duyệt thì hook không hỏi. Anh chị tự xem trước khi cho AI dùng trình duyệt.
- **URL dựng động lúc chạy:** Ví dụ URL chia nhỏ vào nhiều biến shell rồi ghép lại (`u="https://graph.facebook.com"; v="/messages"; curl $u$v`).
- **Chuỗi bị che giấu / mã hoá động:** Ví dụ chuỗi bị băm base64 hoặc sinh ra từ mã lệnh chạy trong bộ nhớ (`echo ... | base64 -d | sh`).
- **Thực thi qua công cụ bên thứ ba chưa khai báo:** Các lệnh gọi qua socket, tiến trình con phức tạp nằm ngoài các công cụ đã được gán hook trong `.claude/settings.json`.
- **Ghi tệp qua mã động trong tiến trình con:** Ví dụ chạy Python ghi tệp trực tiếp trong dòng lệnh (`python3 -c "open('.../DAU-VAO/a.md','w').write('x')"`), Perl hoặc các tiến trình con tự mở luồng I/O độc lập nằm ngoài phạm vi phân tích tĩnh của lệnh shell.
- **Xoá tệp qua chương trình khác:** rào đọc được vài kiểu viết thẳng như trash hay shutil.rmtree. Kiểu khác, hoặc nội dung một tệp chương trình mà AI vừa viết rồi chạy, thì có thể lọt.

> ⚠️ **Nguyên tắc an toàn:** Rào chắn hook là lớp bảo vệ dự phòng trước các sơ suất thông thường; không thể thay thế hoàn toàn sự giám sát trực tiếp của người chủ khi cấp quyền thực thi lệnh.

> 💡 **Muốn AI hỏi trước khi chạy lệnh:** ngay dưới ô chat có chỗ chọn chế độ hỏi quyền. Chọn **Manual** thì AI hỏi trước khi sửa tệp hay chạy lệnh. Chọn chế độ khác thì hook của bộ khung vẫn chặn; đăng bài hay gửi tin bằng lệnh thì vẫn hỏi.

---

## 6. Giấy phép bản quyền (License)

Bản quyền © 2026 Eroca Thanh. Repo phát hành theo giấy phép Creative Commons Ghi công – Phi thương mại 4.0 Quốc tế (CC BY-NC 4.0). Toàn văn tiếng Anh trong tệp [LICENSE](LICENSE) là bản có giá trị; đoạn này chỉ tóm tắt, không thay giấy phép. Anh chị được sao chép, sửa và chia sẻ bộ khung cho mục đích phi thương mại, tức là không nhằm chủ yếu vào lợi thế thương mại hay tiền công. Khi chia sẻ, kể cả bản đã sửa: ghi nguồn "Eroca Thanh — Khung Vận Hành Doanh Nghiệp 1 Người" kèm link https://github.com/erocathanh/opc-business-harness, dẫn link giấy phép https://creativecommons.org/licenses/by-nc/4.0/, và ghi rõ nếu đã sửa. Bán lại, hay đưa bộ khung vào khoá học, dịch vụ hoặc sản phẩm thu tiền, là dùng thương mại và cần xin phép tác giả. Chưa rõ việc mình làm có phải thương mại không thì hỏi tác giả trước.

Được dùng nội bộ để vận hành chính doanh nghiệp của anh chị, kể cả doanh nghiệp có thu tiền — xem tệp [ADDITIONAL-PERMISSIONS.md](ADDITIONAL-PERMISSIONS.md).

Giấy phép Creative Commons vốn soạn cho nội dung; ở repo này nó áp cho cả mã.

---

## 7. Hỏi đáp và báo lỗi

Vướng chỗ nào thì nói với AI trong phiên đang làm. AI không gỡ được thì dán câu này:

```text
Soạn giúp tôi câu báo lỗi cho kho opc-business-harness: đang làm bước nào, dòng lỗi nguyên văn, máy đời nào. Bỏ hết tên, số điện thoại, số tiền của tôi và của khách. Đưa tôi đọc trước, tôi đồng ý thì hãy đăng vào mục Issues.
```

Kho này công khai: ai cũng đọc được Issues, nên không để dữ liệu thật của khách trong câu hỏi.

---

Muốn học cách dựng và vận hành khung này từ đầu: khoá Hệ Thống Hoá Doanh Nghiệp 1 Người — https://bimatai.erocathanh.com/?utm_source=github&utm_medium=readme&utm_campaign=opc-business-harness
