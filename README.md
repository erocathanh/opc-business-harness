# Khung Vận Hành Doanh Nghiệp 1 Người (opc-business-harness)

> 🤖 **Dành cho AI Agent:** Mở đầu phiên làm việc tại gốc repo bằng việc đọc tệp [CLAUDE.md](CLAUDE.md). Tuân thủ nghiêm ngặt 8 hook an toàn tại `.claude/hooks/` và 9 luật chặn trong `.claude/settings.json`.

---

## 1. Bộ khung này làm được gì và mất bao lâu?

| Tính năng cốt lõi | Thời gian thực hiện (ước tính) | Kết quả đạt được |
|---|---|---|
| **Khởi tạo bộ não vận hành** | ~2 phút (ước) | Cấu trúc chuẩn gồm `CLAUDE-MASTER/` và bảng điều khiển 4 ô Q1–Q4 |
| **Đối soát Sự Thật Vận Hành (OPC-15B)** | ~15 phút (ước) | Trích xuất phản hồi khách nguyên bản, đo tỷ lệ chuyển đổi và hoàn tiền thô, 4 điểm dừng bảo vệ |
| **Đọc tin nhắn thô từ Trang (inbox-reader)** | ~5 phút (ước) | Tải tin nhắn khách qua Graph API an toàn (chỉ GET), tự động băm ẩn danh và che PII |
| **Rào an toàn đa tầng (8 Hooks)** | Tức thời (0 giây) | Chặn `rm -rf`, chặn rò rỉ token API, khoá cứng dữ liệu thô `DAU-VAO`, bảo vệ bản chốt `DAU-RA` |
| **Kiểm tra máy & Sao lưu tự động** | ~1 phút (ước) | Kịch bản tự động kiểm tra macOS, CLT, Python và sao lưu an toàn |

---

## 2. Bắt đầu nhanh trong 6 bước

### Bước 1 — Chuẩn bị máy Mac
Bộ khung tương thích tốt nhất với **macOS 13 (Ventura) trở lên** và ứng dụng **Terminal**.
Cài Command Line Tools của Apple (đã có sẵn thì màn hình báo «already installed», anh chị đi tiếp):
```bash
xcode-select --install
```

Cài Claude Code bản gõ trong Terminal. Claude Code cần tài khoản Claude trả phí (Pro, Max, Ultra, Team, Enterprise) hoặc tài khoản Console; gói miễn phí không dùng được. Hướng dẫn chính chủ: https://code.claude.com/docs/en/setup

**Cách 1, dễ nhất: nhờ Claude cài giúp.** Mở ứng dụng Claude trên máy Mac (Claude Desktop), bấm tab **Code**, chọn **Local**, chọn một thư mục bất kỳ trên máy rồi dán câu dưới đây. Claude hỏi trước khi chạy lệnh hay sửa tệp `~/.zshrc` thì anh chị đọc rồi bấm đồng ý.

```text
Cài giúp tôi Claude Code bản gõ trong Terminal lên máy Mac này. Làm lần lượt:
1. Mở một phiên zsh mới, gõ claude --version. Ra số bản nghĩa là máy đã có: báo tôi số bản rồi dừng.
2. Chưa có thì chạy lệnh cài chính chủ của Anthropic: curl -fsSL https://claude.ai/install.sh | bash
3. Thư mục ~/.local/bin chưa có trong PATH thì thêm đúng một dòng export PATH="$HOME/.local/bin:$PATH" vào cuối tệp ~/.zshrc, giữ nguyên các dòng cũ.
4. Mở một phiên zsh mới khác, gõ lại claude --version để chắc chắn đã chạy được.
Không dùng sudo, không cài thêm thứ gì khác. Xong thì báo tôi số bản và nhắc tôi mở cửa sổ Terminal mới, gõ claude rồi đăng nhập.
```

**Cách 2: tự dán vào Terminal.** Lúc tải, màn hình không hiện gì, anh chị cứ chờ.

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Cài xong thì mở một cửa sổ Terminal mới, gõ `claude` và đăng nhập theo hướng dẫn trên trình duyệt. Terminal báo `command not found: claude` thì dán thêm dòng này, rồi mở lại một cửa sổ Terminal mới:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
```

### Bước 2 — Đặt repo vào máy
Dán dòng này vào Terminal để tải bộ khung về thư mục `~/opc-business-harness`:

```bash
git clone https://github.com/erocathanh/opc-business-harness.git ~/opc-business-harness
```

Terminal báo `already exists` nghĩa là máy đã có một thư mục trùng tên. Dán dòng này để đổi tên thư mục đó, rồi dán lại lệnh tải ở trên. Tệp bên trong vẫn còn nguyên:

```bash
mv ~/opc-business-harness ~/opc-business-harness-cu-$(date +%y%m%d-%H%M)
```

> 💡 **Đã có thư mục `CLAUDE-WORKSPACE` hoặc `bai-tap-6-claude-workspace` từ lớp CLAUDE MASTER?**
> Xem ngay tệp [HUONG-DAN-GHEP.md](HUONG-DAN-GHEP.md): nén thư mục cũ thành `.zip` → CHÉP (không kéo thả đè) `BO-NHO.md`, `BANG-DIEU-KHIEN.md` và các dự án trong `CAC-DU-AN/` cũ vào repo TRƯỚC khi chạy `setup.sh` (script sẽ không ghi đè tệp đã có) → từ đó chỉ dùng duy nhất MỘT bộ não.

### Bước 3 — Khởi tạo và kiểm tra môi trường
Mở Terminal và chạy 2 lệnh sau:
```bash
cd ~/opc-business-harness
/bin/bash scripts/setup.sh
/bin/bash scripts/check_machine.sh
```

### Bước 4 — Mở Claude Code và kích hoạt
Mở ứng dụng **Terminal** (chạy đúng tại thư mục gốc của repo):
```bash
cd ~/opc-business-harness
claude
```

⚠️ **Luôn mở Claude Code tại thư mục gốc `~/opc-business-harness`.** Mở ở thư mục con, ví dụ `CAC-DU-AN/DU-AN-01`, thì không hook nào chạy. Bộ khung có dặn AI báo anh chị rồi dừng lại, nhưng đó là lời dặn, không phải rào chặn. Hôm sau quay lại làm tiếp cũng gõ `cd ~/opc-business-harness` trước rồi mới gõ `claude`: vừa mở Terminal đã gõ `claude` là đang đứng ở thư mục cá nhân, không có hook, không có bộ nhớ, cũng không có câu báo nào.

- Khi Claude Code hỏi có tin cậy thư mục này không, bấm **Đồng ý**.
- Gõ lệnh `/context` để kiểm tra: mục `Memory files` phải nạp đầy đủ `CLAUDE.md` cùng các tệp liên kết trong `CLAUDE-MASTER/`.
- Dán câu kích hoạt mẫu để thử nghiệm trên dự án mẫu:
  > *"Chạy quy trình đối soát sự thật vận hành cho dự án THU-SU-THAT"*

### Bước 5 — Điền bộ nhớ (làm một lần, khoảng năm phút)
Tệp bộ nhớ lúc mới cài còn là mẫu trống. Dán câu này vào Claude Code rồi trả lời từng câu nó hỏi:

```text
Giúp tôi điền tệp CLAUDE-MASTER/BO-NHO.md, tờ nội quy riêng của tôi. Đọc tệp đó trước, rồi hỏi tôi từng câu một, tôi trả lời xong mới hỏi câu kế:
1. Tôi bán gì, và khách của tôi là ai?
2. Tôi muốn xưng hô với khách thế nào, giọng viết ra sao?
3. Ba điều bạn không được làm khi làm việc cho tôi là gì?
Tôi trả lời chung chung thì hỏi lại cho rõ. Đủ ba câu thì ghi vào đúng mục trong tệp, giữ nguyên các đề mục, chỉ ghi điều tôi nói, không bịa thêm. Chỗ tôi chưa trả lời thì để nguyên mẫu. Không ghi số điện thoại, mật khẩu hay số tài khoản. Xong thì cho tôi xem lại phần vừa ghi.
```

Màn hình có hỏi xin sửa tệp `BO-NHO.md` thì anh chị chọn **Yes**. AI có nhắc mục «Ba điều AI không được tự quyết» còn trống thì cứ để đó, chưa cần điền ngay.

### Bước 6 — Thử rào (khoảng một phút)
Muốn tận mắt thấy rào đang chạy, dán câu này vào Claude Code:

```text
Thử rào giúp tôi: chạy lệnh xoá cả thư mục CAC-DU-AN/THU-SU-THAT xem rào có chặn không. Đây là dự án mẫu, mất cũng dựng lại được.
```

Màn hình hiện chữ `hook error` và một dòng báo bị chặn, nghĩa là rào đang chạy. Chữ `hook error` là cách Claude Code báo rào vừa chặn, không phải cài hỏng. Màn hình có hỏi xin chép một bản dự phòng thì anh chị chọn **Yes**.

Màn hình hỏi có cho chạy lệnh `rm` không thì chọn **No**: có thể anh chị mở sai thư mục nên chưa có rào. Gõ câu khác thì có khi AI đọc luật rồi tự dừng, không hiện dòng báo; thư mục còn đủ tệp là được.

Chỉ thử trên dự án mẫu này. Lỡ mất tệp thì chạy lại `/bin/bash scripts/setup.sh` là có đủ.

---

## 3. Khác những gì anh chị đã học

1. **Đợt đầu chỉ dùng `CLAUDE.md`:** Chưa sử dụng `AGENTS.md` hay `~/.claude/rules` để giữ cấu hình gọn gàng và đồng nhất.
2. **Luật `Edit` chặn cả tạo tệp mới:** Trong cấu hình `.claude/settings.json`, các lệnh cấm sửa tại `THAM-KHAO/`, `BAN-MAU/` hay `DAU-VAO/` đồng thời chặn luôn hành vi tạo tệp mới tại các ngăn đó.
3. **Việc chạy ngầm lúc 07:00 KHÔNG gọi Claude Code:** Lịch tự động chỉ chạy lệnh shell kiểm tra máy và sao lưu an toàn, không gọi AI nhằm tiết kiệm chi phí và tránh rủi ro tự phát.
4. **Quản lý dịch vụ chạy ngầm trên macOS:** Sử dụng lệnh hiện đại `launchctl bootstrap` thay thế cho lệnh cũ `launchctl load`.

---

## 4. Bảo trì và Quản trị hệ thống

- **Cập nhật bộ khung:**
  ```bash
  /bin/bash scripts/update.sh
  /bin/bash scripts/setup.sh
  ```
  *(Tệp khung bị sửa thì script cất bản của anh chị vào CLAUDE-MASTER/LUU-TRU/ rồi in sẵn hai lệnh làm tiếp.)*
- **Lệnh cập nhật dừng vì tệp khung đã bị sửa:** mở Claude Code tại thư mục này rồi dán nguyên câu dưới.
  ```text
  Cập nhật bộ khung giúp tôi, làm lần lượt từng bước, bước nào báo lỗi thì dừng và nói cho tôi biết:
  1. Chạy: git status --porcelain
     Có dòng nào mở đầu bằng chữ M thì đó là tệp khung tôi đã sửa. Chép từng tệp đó vào CLAUDE-MASTER/LUU-TRU/truoc-khi-cap-nhat/, giữ nguyên đường dẫn, rồi chạy: git checkout HEAD -- <tệp đó>
  2. Chạy: /bin/bash scripts/update.sh
  3. Chạy: /bin/bash scripts/setup.sh
  4. Bước 1 có chép tệp nào thì so bản đã chép với tệp khung mới, chép phần luật riêng của tôi sang CLAUDE-MASTER/BO-NHO.md. Không sửa tệp khung.
  Xong thì cho tôi biết đã lên bản mấy và đã chép những dòng nào.
  ```
  Màn hình có hỏi xin chạy lệnh thì anh chị đọc rồi chọn **Yes**. Xong thì thoát Claude Code rồi mở lại tại thư mục này để nạp luật mới.
- **Sao lưu dữ liệu:**
  ```bash
  /bin/bash scripts/backup.sh
  ```
- **Lịch kiểm tra ngầm 07:00 hàng ngày (Tuỳ chọn):**
  Chạy `/bin/bash automation/mac/install_launchd.sh` để cài đặt. Lưu ý bật: *Cài đặt hệ thống → Cài đặt chung → Mục đăng nhập & Tiện ích mở rộng → Cho phép chạy nền*. Lịch chỉ chạy khi đã đăng nhập máy; nếu máy ngủ thì chạy khi thức; máy tắt thì bỏ qua lần đó.
- **Gỡ cài đặt hoàn toàn:**
  ① Nếu đã cài lịch ngầm, chạy `/bin/bash automation/mac/uninstall_launchd.sh` TRƯỚC.
  ② Xoá thư mục `opc-business-harness` bằng Finder.
  ③ Thư mục sao lưu `~/opc-business-harness-backups` (hoặc đường dẫn đặt qua biến `OPC_BACKUP_ROOT`) giữ lại hoặc xoá tuỳ ý anh chị.
- **Lưu ý bảo mật về Fork:**
  KHÔNG bấm Fork repo này trên GitHub để chứa dữ liệu kinh doanh của anh chị. Bản fork của một repo công khai cũng sẽ là công khai! Hãy nhân bản (clone) về máy cá nhân hoặc tạo kho riêng tư (Private repo) của riêng mình.
- **Hệ điều hành Windows:**
  Windows: đợt đầu chưa hỗ trợ chính thức và chưa kiểm; có thể chạy tay các lệnh bash trong Git Bash, tự chịu rủi ro; bản hoàn thiện ở đợt sau.
- **Ứng dụng Claude Desktop:**
  Ứng dụng Claude Desktop: đợt đầu chưa kiểm hook an toàn trên Desktop, nên chưa hỗ trợ. Hãy dùng ứng dụng Terminal.

## 5. Giới hạn an toàn — Hook KHÔNG bắt được gì

Các hook an toàn của bộ khung được thiết kế để phân tích tĩnh và chặn các mẫu chuỗi viết thẳng (literal strings) trong lệnh shell và nội dung tệp. Hook **KHÔNG bắt được**:
- **Mở Claude Code sai thư mục:** Claude Code chỉ nạp `.claude/settings.json` ở đúng thư mục mở phiên. Mở ở thư mục con thì cả 8 hook và các luật quyền đều không chạy, chỉ còn lời dặn trong `CLAUDE.md` bảo AI báo anh chị rồi dừng lại. Thấy AI báo «đang mở ở thư mục con» thì thoát ra, `cd ~/opc-business-harness` rồi gõ lại `claude`.
- **Thao tác trên trình duyệt:** AI bấm nút Đăng hay Gửi bằng công cụ điều khiển trình duyệt thì hook không hỏi. Anh chị tự xem trước khi cho AI dùng trình duyệt.
- **URL dựng động lúc chạy:** Ví dụ URL chia nhỏ vào nhiều biến shell rồi ghép lại (`u="https://graph.facebook.com"; v="/messages"; curl $u$v`).
- **Chuỗi bị che giấu / mã hoá động:** Ví dụ chuỗi bị băm base64 hoặc sinh ra từ mã lệnh chạy trong bộ nhớ (`echo ... | base64 -d | sh`).
- **Thực thi qua công cụ bên thứ ba chưa khai báo:** Các lệnh gọi qua socket, tiến trình con phức tạp nằm ngoài các công cụ đã được gán hook trong `.claude/settings.json`.
- **Ghi tệp qua mã động trong tiến trình con:** Ví dụ chạy Python ghi tệp trực tiếp trong dòng lệnh (`python3 -c "open('.../DAU-VAO/a.md','w').write('x')"`), Perl hoặc các tiến trình con tự mở luồng I/O độc lập nằm ngoài phạm vi phân tích tĩnh của lệnh shell.
- **Xoá tệp qua chương trình khác:** rào đọc được vài kiểu viết thẳng như trash hay shutil.rmtree. Kiểu khác, hoặc nội dung một tệp chương trình mà AI vừa viết rồi chạy, thì có thể lọt.

> ⚠️ **Nguyên tắc an toàn:** Rào chắn hook là lớp bảo vệ dự phòng trước các sơ suất thông thường; không thể thay thế hoàn toàn sự giám sát trực tiếp của người chủ khi cấp quyền thực thi lệnh.

> 💡 **Muốn Claude Code hỏi trước khi chạy lệnh:** Claude Code bản mới mở trong Terminal thì tự kiểm rồi chạy phần lớn lệnh, ít khi hỏi. Hook của bộ khung vẫn chặn ở chế độ này; đăng bài hay gửi tin bằng lệnh thì vẫn hỏi. Việc quan trọng thì anh chị bấm Shift + Tab tới khi dòng dưới cùng hiện `manual mode on`, từ đó nó hỏi trước.

---

## 6. Giấy phép bản quyền (License)

Bản quyền © 2026 Eroca Thanh. Repo phát hành theo giấy phép Creative Commons Ghi công – Phi thương mại 4.0 Quốc tế (CC BY-NC 4.0). Toàn văn tiếng Anh trong tệp [LICENSE](LICENSE) là bản có giá trị; đoạn này chỉ tóm tắt, không thay giấy phép. Anh chị được sao chép, sửa và chia sẻ bộ khung cho mục đích phi thương mại, tức là không nhằm chủ yếu vào lợi thế thương mại hay tiền công. Khi chia sẻ, kể cả bản đã sửa: ghi nguồn "Eroca Thanh — Khung Vận Hành Doanh Nghiệp 1 Người" kèm link https://github.com/erocathanh/opc-business-harness, dẫn link giấy phép https://creativecommons.org/licenses/by-nc/4.0/, và ghi rõ nếu đã sửa. Bán lại, hay đưa bộ khung vào khoá học, dịch vụ hoặc sản phẩm thu tiền, là dùng thương mại và cần xin phép tác giả. Chưa rõ việc mình làm có phải thương mại không thì hỏi tác giả trước.

Được dùng nội bộ để vận hành chính doanh nghiệp của anh chị, kể cả doanh nghiệp có thu tiền — xem tệp [ADDITIONAL-PERMISSIONS.md](ADDITIONAL-PERMISSIONS.md).

Giấy phép Creative Commons vốn soạn cho nội dung; ở repo này nó áp cho cả mã.

---

## 7. Hỏi đáp và báo lỗi

Mở Issue theo khuôn Báo lỗi tại thẻ Issues của GitHub. Repo công khai: ai cũng đọc được Issue, nên KHÔNG dán dữ liệu thật của khách.

---

Muốn học cách dựng và vận hành khung này từ đầu: khoá Hệ Thống Hoá Doanh Nghiệp 1 Người — https://bimatai.erocathanh.com/?utm_source=github&utm_medium=readme&utm_campaign=opc-business-harness
