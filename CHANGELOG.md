# Nhật ký thay đổi (CHANGELOG)

Tất cả các thay đổi đáng chú ý của bộ khung `opc-business-harness` được ghi nhận tại đây.

---

## [v18.7] — 2026-12-24

**Anh chị được gì:**
- **Lưu chìa Trang Facebook bằng một cửa sổ nhỏ.** Nhờ AI mở cửa sổ, dán chìa vào đó, bấm Lưu. Mọi việc với bộ đọc hộp thư nay cũng làm ngay trong app Claude.
- **AI không thấy chìa.** Chìa đi thẳng từ cửa sổ vào tệp riêng trên máy anh chị. Lưu xong, lệnh xoá chìa khỏi bộ nhớ tạm. Không xoá được thì lệnh báo để anh chị tự thay.
- **Có câu để dán khi muốn đọc tin của Trang** (`README.md` mục 4).
- **Tệp nộp bài đúng tên bạn, ảnh nộp đúng chỗ.** AI hỏi tên gọi tắt trước khi ghi tệp, và chỉ cách chụp đúng đoạn có câu chê với bản đã sửa.

**Đổi ở phần luật:** hai mục cấm AI chạy `save_token.py` chuyển thành hỏi trước. AI chỉ mở được cửa sổ; không có `--cua-so` thì lệnh từ chối chìa đổ qua ống lệnh. AI vẫn bị chặn đọc thư mục cất chìa.

## [v18.6] — 2026-12-23

**Anh chị được gì:**
- **Cài bằng một câu.** Dán câu ở đầu `README.md` vào app Claude, thẻ Code. AI tự tải, tự kiểm, điền bộ nhớ từ những gì đã biết về anh chị, rồi mở phiên mới đúng trong thư mục bộ khung.
- **Chỉ dùng app Claude.** Mọi việc với bộ khung nay là một câu để dán: cài, thử rào, sửa bộ nhớ, cập nhật, sao lưu, gỡ. Anh chị không phải gõ lệnh nào.
- **Máy chỉ có app Claude vẫn đạt bài kiểm.** Trước đây `check_machine.sh` coi thiếu lệnh `claude` riêng là chưa đạt, nên người chỉ dùng app bị kẹt ở bước tự kiểm.
- **AI thử rào ở đầu phiên mới.** Không thấy chặn thì AI dừng, chưa làm việc thật.
- **Có hướng dẫn riêng cho AI** (`CAI-CUNG-AI.md`), bảy bước, từ xem máy tới việc thật đầu tiên. Mang dữ liệu từ thư mục cũ sang cũng do AI làm (`HUONG-DAN-GHEP.md`).
- **Mở nhầm thư mục con thì AI mở giúp phiên mới đúng chỗ,** không bảo anh chị gõ lệnh để quay về.
- **Không thấy phiên mới thì AI chỉ cách tự mở:** bấm New session, chọn thư mục nào, dán câu gì.
- **Làm lại từ đầu dễ hơn.** Máy đã có thư mục trùng tên thì đổi tên thư mục đó rồi tải lại, tệp bên trong vẫn còn nguyên.

## [v18.5] — 2026-12-23

**Anh chị được gì:**
- **Cập nhật không còn bị kẹt.** Ba dòng «Ba điều AI không được tự quyết» giờ nằm trong `CLAUDE-MASTER/BO-NHO.md`, tệp của riêng anh chị. Điền vào đó thì lần cập nhật sau vẫn chạy.
- **Lỡ sửa tệp khung cũng không mất.** Lệnh cập nhật cất bản anh chị đã sửa vào `CLAUDE-MASTER/LUU-TRU/`, rồi in sẵn lệnh làm tiếp.
- **Có câu nhờ AI điền bộ nhớ** (`README.md`, Bước 5). AI hỏi ba câu, anh chị trả lời, khoảng năm phút là xong.
- **Có câu thử rào** (`README.md`, Bước 6), để anh chị tận mắt thấy rào chặn trên dự án mẫu.
- **Rào xoá bắt được nhiều cách xoá hơn:** bỏ cả thư mục vào Thùng rác, xoá bằng Python, Node, Ruby, Perl viết thẳng trong lệnh, nhờ Finder xoá, đồng bộ kiểu xoá phần thừa.
- **AI không sửa được tệp khung và không tự tắt được rào.** Luật riêng của anh chị thì AI ghi vào `BO-NHO.md`.
- **Che được nhiều kiểu viết số điện thoại hơn:** có dấu ngoặc, gạch chéo, gạch dài, xuống dòng giữa số, thiếu số 0 đầu, viết bằng chữ, số nước ngoài. Số tiền, ngày tháng và mã số thuế không còn bị nhận nhầm là số điện thoại.
- **Giữ thêm các tệp khoá nằm ngoài `.env`:** khoá SSH, tệp `*.pem`, `~/.aws/credentials`, `~/.netrc`.

**Anh chị phải làm gì:**
- Dán câu ở `README.md` mục 4 («Đang dùng bản cũ») vào Claude Code, chờ khoảng hai phút. AI cập nhật, chạy lại lệnh cài đặt, và chép luật riêng của anh chị sang `BO-NHO.md` nếu có.
- Xong thì thoát Claude Code rồi mở lại ở đúng thư mục này.
- Số điện thoại viết kiểu lạ vẫn có thể sót. Anh chị đọc lại tệp trước khi dùng.

---

## [v17.6] — 2026-12-22

`scripts/check_manifest.sh` hết báo nhầm «có trong kho nhưng không có trong MANIFEST». Trước đây phần tra tên tệp có lúc sai dù bộ khung vẫn đủ tệp, làm `scripts/update.sh` dừng với dấu ❌.

---

## [v17.5] — 2026-12-22

Bước 1 của `README.md` có thêm cách nhờ ứng dụng Claude trên máy Mac cài giúp Claude Code CLI (một câu lệnh để chép), và dòng chữa lỗi `command not found: claude`: bộ cài của Anthropic đặt lệnh ở `~/.local/bin` nhưng không tự thêm thư mục này vào PATH.

---

## [v17.4] — 2026-12-22

Hoàn thiện năm câu hướng dẫn trong `README.md` và `HUONG-DAN-GHEP.md`: ghi rõ chờ lúc tải và mở cửa sổ Terminal mới sau khi cài Claude Code; nhắc `cd ~/opc-business-harness` mỗi lần quay lại làm tiếp; bổ sung tên thư mục `bai-tap-6-claude-workspace` từ lớp CLAUDE MASTER; và mở rộng hướng dẫn chọn **Thay thế** cho cả thư mục `DU-AN-01` trống khi lỡ chạy `setup.sh` trước.

---

## [v17.3] — 2026-12-22

Đính chính ba câu trong `README.md` (Bước 1, Bước 4 và Mục 5) để nói rõ cài Claude Code bằng lệnh bên dưới và phân biệt rào chặn với lời dặn ở `CLAUDE.md` khi mở ở thư mục con.

---

## [v17.2] — 2026-12-22

Cập nhật hướng dẫn ở `README.md` và `HUONG-DAN-GHEP.md`: bổ sung cách cài Claude Code và lưu ý cần gói trả phí ở Bước 1; nhắc mở Claude Code đúng tại thư mục gốc `~/opc-business-harness` ở Bước 4 và đưa thêm hai giới hạn vào đầu Mục 5 (mở sai thư mục và thao tác trên trình duyệt); hướng dẫn chọn **Thay thế** cho `BO-NHO.md` và `BANG-DIEU-KHIEN.md` trống khi lỡ chạy `setup.sh` trước ở `HUONG-DAN-GHEP.md`.

---

## [v17] — 2026-12-22

Sửa `scripts/setup.sh` để chép đủ dữ liệu mẫu (không chép `.gitkeep`) vào `CAC-DU-AN/THU-SU-THAT/DAU-VAO` khi ngăn này chưa có tệp và giữ nguyên nếu đã có tệp của người dùng; đồng bộ tên thư mục sao lưu `~/opc-business-harness-backups` (kèm biến `OPC_BACKUP_ROOT`) trong `README.md` và `scripts/check_machine.sh`; đổi email mẫu trong `scripts/test_hooks.sh` sang `lan.nguyen@example.com`; và bổ sung dòng nhắc ở cuối `scripts/update.sh` khi `THU-SU-THAT/DAU-VAO` đang trống. Ở bản v17.1, đồng bộ tiếp tên thư mục sao lưu `~/opc-business-harness-backups` trong `tools/inbox-reader/README.md`.

---

## [v16] — 2026-10-15

Gom các cờ `-C <thư mục>` của `git` trong `bash_parser` để tính đúng đường đích `git rm` và `git mv`, nhận diện đích ngầm `cwd/basename(nguồn)` cho `ln` một toán hạng, và chặn tạo liên kết cứng từ tệp khoá qua `ln` (một hoặc hai toán hạng, không `-s`) cùng `cp -l`/`cp --link` (vẫn cho phép liên kết mềm đặt ngoài vùng khoá).

---

## [v15] — 2026-10-15

Bổ sung nhận diện các cách ghi lạ (`>|`, `N>|`, `exec N>`, `exec >`, `exec N>>`, `sponge`, `sponge -a`) trong `bash_parser` để mọi hook cùng chặn ghi đè vùng khoá và cho nối thêm nhật ký qua `exec N>>` hoặc `sponge -a` ở Hook 4, đồng thời khôi phục đường dò dự phòng bằng biểu thức chính quy ở Hook 5 khi bộ tách lệnh không thấy đích nào (sửa chỗ nới của v14 mà vẫn bỏ qua các lệnh chỉ xoá hoặc làm rỗng tệp).

---

## [v14] — 2026-10-15

Bỏ các đích chỉ xoá, làm rỗng hoặc chạm tệp (`rm`, `git rm`, `unlink`, `rmdir`, `truncate`, `touch`) khỏi phép xét đích ghi ngoài `DAU-VAO` của Hook 5 (`guard_customer_pii.py`) để không chặn oan các lệnh chỉ nhắc dữ liệu thử và dọn tệp tạm.

---

## [v13] — 2026-10-15

Bổ sung nhận diện đích ghi cho mọi dạng `rm` và `git rm` (trừ `--cached`) trong `bash_parser` để Hook 3 và Hook 4 tự chặn xoá tệp khoá, đồng thời bảo vệ nhật ký (`nhat-ky.md` / `CHANNEL.md`) qua Bash ở Hook 4 chỉ cho nối thêm (`>>`, `tee -a`/`--append`).

---

## [v12] — 2026-10-15

Thống nhất hàm lấy gốc dự án ưu tiên theo `CLAUDE_PROJECT_DIR` (chỉ khi biến trống mới đi lên từ `cwd` của JSON) cho 4 hook `lock_raw_inputs`, `protect_final_outputs`, `guard_customer_pii` và `guard_bulk_send`.

---

## [v11] — 2026-10-15

Thống nhất luật nhận diện tên tệp env không phân biệt hoa thường cho mọi nhánh của Hook 2 (gồm cả `.envrc`, `.env-*`, `.env_*`, `*.env`, miễn `.env.example`/`.env.sample` và biến `process.env`/`import.meta.env`), và dùng chung bộ tách heredoc của `bash_parser` để không chặn oan thân heredoc chỉ ghi tài liệu vào tệp (vẫn quét giá trị secret và heredoc thực thi).

---

## [v10] — 2026-10-14

Giảm hỏi duyệt oan ở Hook 6: bỏ qua thân heredoc chỉ ghi tài liệu vào tệp (trừ khi chảy vào trình thông dịch hoặc ghi rồi chạy), chỉ hỏi duyệt smtplib khi mã Python thật sự import hoặc khởi tạo SMTP, miễn quét ruột các kịch bản test và bảo trì của chính kho, và chỉ hỏi duyệt curl có biến khi địa chỉ đích mở đầu bằng biến.

---

## [v09] — 2026-10-14

Vá 7 nhóm lỗ hook vòng 3: chặn liên kết mềm và cứng vào vùng khoá, giới hạn miễn quét thông tin khách đúng ngăn đầu vào trực tiếp của dự án, mở rộng Hook 6 hỏi duyệt khi gửi qua biến URL, tệp kịch bản hoặc SMTP, chặn dời thư mục dự án có kết quả/bản chốt và thư mục gốc dự án, chặn Glob quét rộng, mở rộng Hook 2 canh Grep trên tệp bí mật, và chặn các lệnh git push ép đẩy/xoá nhánh từ xa cùng git branch -D.

---

## [v08] — 2026-10-14

Vá 5 nhóm lỗ hook: so tên thư mục và tệp không phân biệt hoa thường, chặn python open ghi/unlink/rmdir vào vùng khoá và chỉ cho nối nhật ký vào cuối, mở rộng Hook 2 canh công cụ Read trên tệp nhạy cảm, đọc quét PII ruột tệp nguồn khi chép/dời ra ngoài DAU-VAO, và thông báo đúng tên thư mục thật theo đường dẫn.

---

## [v07] — 2026-10-14

Hook 6 hỏi duyệt các lệnh chạy script marketing có cờ gửi thật --dong-y và các endpoint đăng/xoá của Graph API, thêm luật ask lớp hai vào settings.

---

## [v06] — 2026-10-14

Tích hợp harness_layout và find_root với 4 bậc lùi an toàn, hỗ trợ song ngữ Anh-Việt và siết chặt bảo vệ secret cho kho OPC và office.

---

## [v05] — 2026-09-30

### Khác bản v04 (So sánh chi tiết với khuôn CLAUDE-WORKSPACE v04)

1. **Cấu trúc nạp bộ nhớ tự động (`CLAUDE.md` gốc):**
   - Bản v04 yêu cầu Claude đọc tay từng tệp `BO-NHO.md`, `BANG-DIEU-KHIEN.md` mỗi đầu phiên.
   - Bản v05 dùng cú pháp `@CLAUDE-MASTER/CLAUDE.md`, `@CLAUDE-MASTER/BO-NHO.md`, `@CLAUDE-MASTER/BANG-DIEU-KHIEN.md` để nạp trực tiếp vào ngữ cảnh phiên làm việc.
   - Bổ sung luật bắt buộc mở phiên ở gốc repo (`pwd` = gốc dự án), nếu mở ở thư mục con thì cảnh báo dừng ngay vì hook không nạp được.
   - Bổ sung luật thuyết minh bằng lời thường, tránh thuật ngữ kỹ thuật phức tạp gây khó hiểu cho người chủ doanh nghiệp.

2. **Rào chắn an toàn đa tầng (`.claude/settings.json` và 8 Hook):**
   - Bản v04 chỉ có 3 mục chặn: `Edit(THAM-KHAO)`, `Edit(BAN-MAU)`, `Bash(rm:*)`.
   - Bản v05 nâng cấp lên **9 mục chặn (deny)**: bổ sung cấm can thiệp `DAU-VAO`, cấm đọc `.env*`, cấm đọc thư mục chìa cá nhân `~/.config/opc-business-harness/**`, và cấm máy chạy lệnh lưu token `save_token.py`.
   - Bổ sung **2 mục hỏi trước (ask)**: khi chạy bộ đọc tin nhắn `fetch_page_messages.py`.
   - Bổ sung **8 hook an toàn viết bằng Python 3.9**:
     + `block_mass_delete.py`: Chặn `rm -rf`, `find -delete`, `git reset --hard`, `git clean -f`, `git push --force`, và ghi đè `>` vào nhật ký.
     + `block_secret_leak.py`: Chặn token API, private key, lệnh đọc `.env` và tệp chìa Meta.
     + `block_external_scan.py`: Chặn lệnh quét toàn bộ ổ đĩa (`find /`, `grep -r /Volumes`).
     + `protect_final_outputs.py`: Bảo vệ tính bất biến của bản chốt trong `DAU-RA/`, tệp `_final`, thư mục mẫu và tệp nhật ký.
     + `guard_customer_pii.py`: Chặn rò rỉ SĐT, email khách, STK vào các bản nháp ngoài `DAU-VAO`.
     + `guard_bulk_send.py`: Hỏi duyệt khi gửi tin/email ra dịch vụ bên ngoài. *Khác đặc tả ban đầu:* Hook hỏi duyệt MỌI lệnh gửi, không đếm ngưỡng 50 để đảm bảo an toàn tuyệt đối.
     + `lock_raw_inputs.py`: Khoá cứng thư mục dữ liệu thô `DAU-VAO`, cấm mọi lệnh shell ghi sửa.
     + `remind_cross_check.py`: Tự động nhắc bổ sung mục `## Ba chi tiết đã lược bỏ` cho bản nháp sự thật vận hành.

3. **Cập nhật quy tắc `CLAUDE-MASTER/CLAUDE.md`:**
   - Loại bỏ hoàn toàn cờ `claude -p --permission-mode acceptEdits` (tránh rủi ro tự động chạy không kiểm soát).
   - Quy định rõ quyền `Edit` chặn cả việc tạo tệp mới ở các ngăn bị cấm.
   - Chuyển quyền sửa `DAU-VAO/` thành hành động tay của chủ (chép qua Finder hoặc chạy bộ đọc trong Terminal).
   - Dời toàn bộ luật riêng của chủ sang `BO-NHO.template.md` (mục «Cách tôi muốn Claude làm việc»).

4. **Kỹ năng Sự Thật Vận Hành (`opc-wiki-source-of-truth`):**
   - Đưa bài tập 15B thành kỹ năng tự động hoá chính thức với 6 bước đối soát dữ liệu thô và 4 điểm dừng bắt buộc xin ý kiến chủ.
   - Bổ sung lược đồ dữ liệu `column-schema.md` và khuôn mẫu báo cáo `report-template.md`.

5. **Bộ đọc hộp thư Trang (`tools/inbox-reader/`):**
   - Bổ sung bộ đọc tin nhắn khách hàng qua Graph API Explorer chỉ bằng phương thức GET và header Bearer.
   - Tự động băm mã hoá danh tính người gửi và che PII khách hàng.
   - Phân tách rõ ràng: máy chỉ được chạy `--self-test` offline; người chủ tự gõ chìa bằng `save_token.py` trong Terminal.

6. **Tự động hoá và quản trị hệ điều hành Mac:**
   - Bổ sung các kịch bản: `check_machine.sh`, `setup.sh`, `check_manifest.sh`, `update.sh`.
   - Bổ sung lịch launchd chạy ngầm lúc 07:00: chỉ thực hiện kiểm tra máy và sao lưu dữ liệu, tuyệt đối không tự ý gọi Claude Code.

7. **Giấy phép bản quyền:**
   - Phát hành chính thức theo giấy phép Creative Commons CC BY-NC 4.0.
   - Bổ sung văn bản `ADDITIONAL-PERMISSIONS.md` cho phép mỗi cá nhân sử dụng bộ khung để vận hành nội bộ chính doanh nghiệp của mình.

### Khác đặc tả v05 (BỔ SUNG-01 theo kết quả soi đối kháng 30/09)

1. **Chuẩn hoá và nới lỏng mẫu PII (`pii_patterns.py`):**
   - Áp dụng chuẩn hoá NFKC rồi NFC, loại bỏ ký tự zero-width (`U+200B..U+200D`, `U+FEFF`), gộp khoảng trắng liên tiếp trước khi nhận diện.
   - Quét thêm các biến thể giải mã `urllib.parse.unquote` và `html.unescape`.
   - Nới regex SĐT di động: nhận diện đầu số dạng `(+84)`, `0084`, dấu gạch nối giữa các nhóm số.
   - Thêm mẫu SĐT bàn cố định: bắt buộc có `0` hoặc `84` ở đầu + `2\d` + 8 chữ số.
   - Regex Email: tên miền hỗ trợ `[\w-]`, TLD toàn chữ dài >= 2 ký tự; loại trừ chuỗi đuôi ảnh/tài nguyên (`@2x.png`, `.jpg`, `.css`), loại trừ `git@<host>:`.
   - Regex STK: cho phép 0–3 từ đứng giữa từ khoá và số tài khoản; nhận diện dấu `-` trong số.
   - Thêm bộ lọc bỏ qua số tiền (nhóm nghìn `\d{1,3}(\.\d{3})+`, hoặc có chữ `đ`/`đồng`/`VND`/`vnđ` ngay sau) và định dạng ngày tháng (`\d{2}[.\-/]\d{2}[.\-/]\d{4}`) cho cả SĐT lẫn STK nhằm chống chặn oan doanh thu hay ngày họp.
   *(opc đã tự quyết các điểm này và ghi sổ tự quyết 30/09).*

2. **Gia cố hook kiểm soát gửi tin (`guard_bulk_send.py`):**
   - Gộp các dòng nối bằng dấu `\` cuối dòng trước khi phân tích.
   - Tách và xét độc lập từng lệnh con (`&&`, `||`, `;`, `|`, xuống dòng).
   - Phân biệt hoa thường cho các cờ curl ngắn (`-d` khác `-D`, `-F` khác `-f`), nhận diện cờ gộp (`-sd`).
   - Nhận diện cổng `:443`, `-X 'POST'`, `--request=POST`, `-T`/`--upload-file`.
   - Bắt các yêu cầu batch/relative_url chứa `messages` tới `graph.facebook.com`.
   - Hỏi duyệt khi phát hiện cả `graph.facebook.com` lẫn `/messages` ở bất kỳ đâu trong lệnh (kể cả heredoc Python).
   - Hỏi duyệt khi dùng `curl -K`/`--config`.
   - Miễn trừ `/conversations` chỉ áp dụng khi lệnh con là curl thuần, không có POST/data và không chứa `/messages`.
   - Bổ sung các công cụ MCP: `reply`, `forward`, `post_message`, `publish` ngoài `send|broadcast`.

3. **Gia cố hook chặn PII (`guard_customer_pii.py`):**
   - Xoá hoàn toàn lớp `FallbackPII`; nếu thiếu `pii_patterns.py` thì in stderr và thoát mã 2 ngay lập tức.
   - Bỏ các miễn trừ chuỗi con nguy hiểm (`mask_pii.py/test_hooks` và `DAU-VAO not in cmd`).
   - Lệnh Bash dùng chung hàm `extract_bash_write_targets` với hook 7; chỉ quét PII khi có ít nhất một đích ghi nằm ngoài `CAC-DU-AN/*/DAU-VAO/`. Lệnh chỉ đọc được cho qua.
   - Quét đệ quy toàn bộ chuỗi trong `tool_input` (bao gồm `file_path` và `notebook_path`).

4. **Sửa cấu trúc `.claude/settings.json`:**
   - Cập nhật đúng cấu trúc Claude Code: mảng `hooks` lồng trong mỗi matcher, mỗi phần tử có `type: "command"` và `command`.
   - Bổ sung phép kiểm cấu trúc hợp lệ và đối chứng âm trong `scripts/test_hooks.sh` và `scripts/check_machine.sh`.

5. **Cải tiến hook nhắc chi tiết lược bỏ (`remind_cross_check.py`):**
   - Nhận diện tiêu đề bằng regex đầu dòng `(?m)^##\s+Ba chi tiết đã lược bỏ\s*$`.
   - Phạm vi mục kéo dài tới tiêu đề cấp 2 (`^##\s`) kế tiếp.
   - So khớp tên tệp không phân biệt hoa thường (`.lower()`).
   - Chuẩn hoá Unicode NFC trước khi so sánh nội dung.

### Khác đặc tả v05 (BỔ SUNG-05 và BỔ SUNG-06 sửa bộ đọc hộp thư theo quyết định của chủ repo dùng Graph API v25.0)

1. **Bộ đọc hộp thư Trang (`tools/inbox-reader/`):**
   - Thống nhất một luồng mã `run()` duy nhất cho cả chạy thật và `--self-test` thông qua `MockOpener`, loại bỏ hoàn toàn `dest_override`.
   - Nâng cấp phiên bản Graph API mặc định lên v25.0 (hỗ trợ tới 29/07/2028 theo quyết định của chủ repo), bổ sung cờ `--api-version` và cảnh báo quá hạn; bộ đọc báo phiên bản Meta đang phục vụ khi khác phiên bản hỏi qua header `facebook-api-version`.
   - Căn cứ dùng header Bearer: gửi token qua header `Authorization: Bearer <token>` theo chuẩn RFC 6750, tuyệt đối không truyền qua tham số URL (`access_token`) để chống rò rỉ qua log máy chủ trung gian và proxy mạng.
   - Bổ sung cờ `--limit` (mặc định 15, tối đa 50), chuẩn hoá 3 câu GET dùng `urllib.parse.urlencode` với tiền tố `GRAPH_BASE`.
   - Xử lý lỗi chi tiết: nhận diện lỗi tạm thời (HTTP >= 500, mã 1, mã 2, `is_transient`), chìa Người dùng (mã 100 ở bước me) và lỗi header ngoài bảng; bọc try/except riêng từng hội thoại ở bước đọc tin nhắn để bỏ qua và đếm số hội thoại lỗi.
   - Hàm che tên độc lập `mask_names`: che họ tên đầy đủ và tên gọi độc lập (từ cuối >= 3 ký tự) trên toàn bộ tin nhắn kể cả tin của Trang; che tên có chuẩn hoá Unicode NFC cho cả văn bản và danh sách tên; kết hợp `pii_patterns` che SĐT, email, STK.
   - Rào an toàn đường ra: kiểm tra quyền tệp chìa 600 (`st_mode & 0o077 == 0`), bắt buộc có quy tắc `/CAC-DU-AN/*` trong `.gitignore` gốc repo trước khi xuất tệp, đường ra từ chối lối tắt (symlink ra ngoài `CAC-DU-AN`).
   - Cờ lạ bị từ chối: hàm `parse_args` từ chối các cờ không thuộc danh sách hoặc thiếu giá trị cần thiết.
   - `save_token.py`: bộ lưu chìa không ràng định dạng chìa (chỉ chặn chuỗi chắc chắn sai: rỗng, khoảng trắng, ký tự lạ, nháy, đường dẫn, quá ngắn), kiểm tra terminal ở đầu `main()`, ghi tệp chìa và muối an toàn qua tệp tạm mở `O_EXCL` quyền 600 rồi `os.replace`, không dùng `O_TRUNC`.
   - Bộ tự kiểm `--self-test`: 25 phép kiểm định danh rõ ràng chạy trên đường mã thật qua `MockOpener` với gốc giả `fake-root`, kèm đối chứng âm `--self-test-break given-name`. Bộ tự kiểm soi cả chữ in qua `out`, che họ tên và tiền tố họ tên chặt chẽ hơn, bọc lỗi thiết lập lượt chạy đầu, bổ sung kiểm tra hình dạng chìa, từ chối luồng không phải terminal, và thông báo phiên bản Meta đang phục vụ.

### Khác đặc tả v05 (Bổ sung gia cố bộ đọc hộp thư sau vòng soi đối kháng độc lập)

1. **Bộ đọc hộp thư Trang (`tools/inbox-reader/`):**
   - Dò lại sau khi che PII: gọi lại `pii_patterns.scan_pii` sau `mask_pii`; nếu còn sót dữ liệu riêng chưa che được thì thay nội dung bằng `[nội dung đã bỏ: còn dữ liệu riêng chưa che được]` và đếm vào biến `withheld` (hiển thị dòng «Tin bỏ nội dung: N» trên màn hình).
   - Che tên không dấu và dấu cách lạ: viết lại `mask_names` chuẩn hoá NFC, lọc ký tự vô hình; dùng hàm `fold(s)` ánh xạ 1-1 không dấu; nhận diện họ tên không phân biệt hoa thường với dấu cách bất kỳ (`\s+`), tên gọi gõ không dấu, tên có dấu `+` ở cuối bằng `(?<!\w)...(?!\w)`.
   - Lọc chìa trong nội dung: nội dung tin nhắn được lọc qua `scrub(..., token)` trước khi ghi tệp.
   - Chuẩn hoá trường thời gian: `thoi_gian` chỉ nhận chuỗi khớp khuôn `\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{4}`, các trường hợp khác gán chuỗi rỗng.
   - Kiểm tra mã hợp lệ: mã Trang phải khớp `[0-9A-Za-z_]{1,64}` (sai thoát mã 1 ngay), mã hội thoại khớp `[0-9A-Za-z_.:-]{1,128}` (sai tính bỏ qua).
   - Cô lập xử lý từng hội thoại: mỗi hội thoại nằm trong một khối `try` riêng trong bộ nhớ; phản hồi 200 chứa `error` hoặc schema hỏng (`messages: null`, `from: null`) được tính là bỏ qua và tiếp tục hội thoại sau.
   - Mã thoát khi mọi hội thoại lỗi: nếu toàn bộ hội thoại đều lỗi, thoát mã 1 và không tạo tệp; nếu một phần lỗi thì ghi các hội thoại thành công kèm dòng thông báo số hội thoại không đọc được.
   - Mở thư mục đích theo từng tầng: sử dụng hàm `open_dest_dir` với cờ `os.O_NOFOLLOW` ở mọi tầng con, chống tranh chấp lối tắt (symlink swap).
   - Ghi qua tệp tạm: tạo tệp tạm `.hop-thu_<giờ>.partial` với `O_EXCL | O_NOFOLLOW` quyền 600, atomic replace bằng `os.replace` với `dir_fd`, bọc `try/finally` tự động xoá tệp tạm nếu gặp ngắt `KeyboardInterrupt` hoặc lỗi.
   - Kiểm tra dòng phủ định `!` trong `.gitignore`: từ chối nếu có dòng phủ định mở lại thư mục tin khách trong `CAC-DU-AN`.
   - Kiểm khuôn header phiên bản: chỉ nhận giá trị khớp `v[0-9]{1,3}\.[0-9]{1,2}`, bỏ qua header chứa ký tự điều khiển ESC hoặc chuỗi lạ.
   - Muối tối thiểu 16 byte: thêm hàm `load_salt` kiểm tra quyền 600 và độ dài >= 16 byte; `run()` từ chối muối ngắn hoặc rỗng.
   - Gia cố `save_token.py`: loại bỏ `warnings.simplefilter` cấp cao nhất (chuyển vào `main()` bọc trong `catch_warnings()`); từ chối nếu thư mục cấu hình là lối tắt; kiểm tra tệp muối cũ >= 16 byte trước khi ghi chìa; kiểm tra đường dẫn bằng `"://" in s`.
   - Nâng cấp bộ tự kiểm `--self-test`: mở rộng lên 38 phép tự kiểm định danh chạy trên đường mã thật (bổ sung 13 phép kiểm cho các ca đối kháng độc lập).

### Khác đặc tả v05 (Gia cố chuẩn hoá dữ liệu riêng, công bố tệp an toàn và kiểm tra bảo vệ cấu hình)

1. **Chuẩn hoá dữ liệu riêng và bất biến đầu ra (`tools/inbox-reader/`):**
   - Hàm chuẩn hoá dùng chung `normalize_text(s)`: lặp tối đa 4 vòng NFKC + NFC, loại bỏ nhóm Unicode `Cf`, `Cc` (trừ `\n`, `\t`), và các dấu chọn kiểu hiển thị / khung phím (`\uFE00..\uFE0F`, `\u20E3`). Bỏ hoàn toàn hằng danh sách ký tự vô hình viết tay.
   - Trình tự xử lý tin: chuẩn hoá trước khi dò PII, che PII tại chỗ và dò lại, che họ tên và tên gọi (gồm cả dạng không dấu của tên một từ từ 3 ký tự), che chuỗi token, và dò lại PII lần cuối trước khi ghi. Giữ bất biến mọi dòng xuất đều có `scan_pii()[0] == False`.
   - Phân biệt dữ liệu lạ ở bước lấy danh sách: kiểm tra thân phản hồi HTTP 200 chặt chẽ (từ chối nếu không phải dict, có trường `error`, hoặc `data` không phải danh sách; chỉ `{"data": []}` là hộp thư rỗng).
   - Kiểm tra mã hội thoại: từ chối các mã `.` hoặc `..`, hoặc có chứa `..` để không gọi yêu cầu mạng lạ.
2. **Công bố tệp an toàn và phân loại lỗi hệ thống:**
   - Tên tệp tạm độc nhất: định dạng `.hop-thu_<giờ>_<pid>_<8 hex ngẫu nhiên>.partial`, chỉ xoá tệp tạm do chính lượt chạy hiện tại tạo.
   - Công bố không ghi đè: sử dụng `os.link` từ tệp tạm sang tệp chính với chỉ số tăng dần (thử tối đa 100 lần), kiểm tra lỗi hệ thống tập tin và dọn tệp tạm an toàn nếu ổ đĩa không hỗ trợ. `flush` và `os.fsync` trước khi công bố; mở tệp với `errors='backslashreplace'`.
   - Phân loại lỗi mở thư mục đích: phân biệt lỗi lối tắt (`ELOOP`/`ENOTDIR`) với các lỗi quyền ghi/dung lượng đĩa khác; bọc đóng file descriptor bằng `try/finally`.
3. **Bộ đọc `.gitignore` bảo thủ và kiểm soát lối tắt cấu hình:**
   - Đọc `.gitignore` bằng mã hoá `utf-8-sig`; dòng bắt buộc `/CAC-DU-AN/*` chỉ bỏ dấu cách cuối dòng; kiểm soát chặt các dòng phủ định `!` và kiểm tra cả tệp `CAC-DU-AN/.gitignore`.
   - Nạp chìa và muối an toàn: `load_token` và `load_salt` mở tệp bằng `O_RDONLY | os.O_NOFOLLOW`, phát hiện lỗi lối tắt `ELOOP`, kiểm tra `fstat` quyền 600 và đọc trực tiếp từ descriptor.
   - `save_token.py`: kiểm tra từ chối tệp chìa/muối là lối tắt trước khi ghi; mở tệp muối cũ bằng `O_NOFOLLOW` và siết quyền qua `os.fchmod`. Cho phép thư mục cha `~/.config` là lối tắt.
4. **Bộ tự kiểm `--self-test`:**
   - Mở rộng 10 phép tự kiểm cũ và bổ sung 4 phép mới (nâng tổng số lên 42 phép tự kiểm định danh đạt chuẩn): kiểm tra đầu ra sạch PII trên mọi dòng, phản hồi danh sách bất thường, tính độc nhất của tệp tạm và chống ghi đè, và cơ chế chặn lối tắt cho chìa/muối.

### Khác đặc tả v05 (BỔ SUNG-09 dọn lần cuối trước phát hành: chuẩn hoá đọc gitignore, an toàn công bố tệp và hoàn thiện tự kiểm)

1. **Từ chối tên dự án trùng dự án mẫu:**
   - So khớp không phân biệt hoa thường với `DU-AN-MAU-SU-THAT` trong `check_project_destination` để bảo vệ dữ liệu mẫu trên các hệ thống tập tin không phân biệt hoa thường.
2. **Đọc `.gitignore` chuẩn xác như git:**
   - Hàm dùng chung đọc nhị phân, bỏ BOM byte `\xef\xbb\xbf`, chỉ ngắt dòng tại `\n`, loại bỏ `\r` cuối dòng và giải mã UTF-8 chặt chẽ.
   - Bắt lỗi giải mã và đọc tệp ở cả `.gitignore` gốc và tệp lồng `CAC-DU-AN/.gitignore` (kể cả khi là lối tắt treo).
3. **Gia cố quy trình ghi tệp và dọn tệp tạm:**
   - Sinh tên tạm và lấy thời gian nằm trong phạm vi khối `try/finally` giữ file descriptor của thư mục đích; luôn đóng descriptor; cố gắng dọn tệp tạm trên mọi đường lỗi hoặc ngắt; nếu tiến trình bị giết đột ngột có thể còn tệp `.hop-thu_*.partial` trong thư mục đích.
   - Phân loại lỗi đĩa đầy (`ENOSPC`, `EDQUOT`) với thông báo rõ ràng cho người dùng.
4. **Bảo vệ nạp và lưu tệp chìa/muối:**
   - Thêm cờ `os.O_NONBLOCK` khi nạp chìa, muối và mở muối cũ, đóng file descriptor an toàn trên mọi nhánh lỗi.
   - Công bố tệp muối mới sinh bằng `os.link` không ghi đè, xử lý tranh chấp tạo muối đồng thời an toàn và dọn tệp tạm.
5. **Bộ tự kiểm `--self-test`:**
   - Hoàn thiện và cập nhật 9 phép kiểm định danh, bổ sung 2 phép mới (`last-scan-catches-late-pii` và `ignore-file-read-like-git`), nâng tổng số lên 44 phép tự kiểm định danh đạt chuẩn.

### Khác đặc tả v06 (BỔ SUNG-10 vá sau phát hành: xử lý lỗi sau công bố, kiểm tra muối có sẵn và hoàn thiện tự kiểm)

1. **Xử lý lỗi sau khi đã công bố tệp kết quả:**
   - Nhận «đã công bố» bằng định danh inode/device của tệp tạm (so khớp qua descriptor); tránh nhận nhầm tệp của tiến trình khác khi gặp cuộc đua cùng giây. Cố gắng thông báo «Đã lưu kết quả tại ...» (lỗi đầu ra hay ngắt lặp có thể làm mất thông báo).
   - Bao cả bước đóng dest_fd và helper thông báo vào khối bảo vệ sau công bố. Quy định mã thoát thống nhất: ưu tiên ngắt ngang KeyboardInterrupt (130) kể cả khi ngắt xảy ra trong lúc dọn dẹp hoặc in thông báo; lệnh kết thúc SystemExit khác 0 giữ đúng mã (code số); lỗi dọn dẹp hoặc lỗi thông thường sau công bố thoát mã 0 (kèm cảnh báo vì dữ liệu chính đã an toàn; thông báo được scrub sạch token trước cả 2 đầu ra out và stderr dự phòng). Trước công bố không nuốt ngắt và thống nhất ưu tiên KeyboardInterrupt (130) > SystemExit khác 0 > lỗi thường.
2. **Kiểm tra nghiêm ngặt tệp muối có sẵn:**
   - Mở và kiểm tra tệp muối có sẵn trên descriptor an toàn (tệp thường, đúng 32 byte, thuộc người dùng hiện tại, không có nhiều tên liên kết; quyền lỏng ⇒ siết về 600 rồi dùng (có báo dòng «Đã siết quyền tệp muối về 600.»); nếu tệp muối đang có nhiều liên kết thì thử lại tối đa 3 lần cách 0.2s rồi khuyên đợi chạy lại, không đổi tên muối) trước khi công bố chìa; thông báo rõ khi dùng muối có sẵn và từ chối lưu chìa nếu muối hỏng (lối tắt, không phải tệp thường, quá ngắn, dài hơn 32 byte, không thuộc người dùng hiện tại). Bắt các lỗi kiểm tra thông thường thành câu thông báo chuẩn, không traceback.
3. **Mở rộng và gia cố bộ tự kiểm (47 phép):**
   - Phép 41: Bọc `SystemExit` và `Exception` tránh gãy ngang bộ tự kiểm khi trùng tên tệp tạm.
   - Phép 44: Thêm các ca từ chối nghiêm ngặt cho tệp `.gitignore` (dòng thừa `\r`, byte NUL, tệp chỉ có BOM, tệp rỗng, lỗi mở tệp do quyền 000 kèm báo đường dẫn).
   - Phép 35: Thống nhất `load_salt` trả `bytes`, `hash_id` nhận và chuyển đổi `bytearray` sang `bytes`; so sánh các trường thật `ma_nguoi` và `hoi_thoai` bắt buộc hiện diện, đúng kiểu str, không rỗng; bọc `try/except Exception` để ném lỗi băm không làm gãy traceback toàn tiến trình.
   - Phép 38: Bổ sung kiểm tra mở FIFO trong luồng có giới hạn thời gian 5 giây, bảo đảm không bị treo nhờ cờ `O_NONBLOCK`; quản lý hoàn nguyên trạng thái toàn cục (stdout/stderr/stdin/getpass/HOME) tại luồng chính để tránh làm câm các phép kiểm tiếp theo khi luồng phụ bị treo.
   - Phép 39: Mở rộng quét PII đệ quy trên mọi trường chuỗi của các bản ghi của phép quét; thêm ca đối chứng bản ghi lồng có PII để phát hiện đột biến quét nông.
   - Phép 45: Kiểm tra xử lý lỗi sau công bố khi không xoá được tệp tạm (bơm OSError), thoát mã 0, so khớp cả `st_dev` và `st_ino`, kiểm tra quyền 0o600 và đủ 4 bản ghi mock.
   - Phép 46: Kiểm tra từ chối tệp muối có sẵn hỏng (16/33 byte, nlink > 1 giữ chìa cũ/nội dung/quyền cả hai tên), thêm ca thử lại thành công khi `st_nlink > 1` tạm thời, chạy ca thua liên kết với muối hỏng qua `save_token.main()` thật; kiểm tra đối chứng dương với muối 32 byte quyền 600 và ca siết quyền tệp muối lỏng về 600 có thông báo.
   - Phép 47: Kiểm tra xử lý ngắt ngang sau công bố khi không xoá được tệp tạm (bơm KeyboardInterrupt), thoát mã 130 và thông báo «Đã lưu kết quả tại ...» kèm tên tệp tạm còn sót; ca ngắt ngay sau link kết hợp lỗi unlink dọn dẹp; ca 4b bảo toàn nội dung tệp lạ, dọn sạch tệp tạm và kiểm tra cả stderr dự phòng trong ca âm; ca 5..9 kiểm tra tích luỹ ngoại lệ ngắt/SystemExit qua `select_exit_priority`, bảo đảm dọn tệp tạm trong `try/finally` khi `os.stat` ngắt và ca dương lọc chìa trên stderr dự phòng.
   - Phép 13 (Mở rộng): Thu thập và quét toàn bộ các buffer mới và stderr dự phòng, khẳng định không rò rỉ token giả.
   - Lượt 6 (Vá B.7.1 & B.7.2): Bổ sung hàm hợp nhất ưu tiên mã thoát `select_exit_priority` (KeyboardInterrupt 130 > SystemExit khác 0 > lỗi thường 0), bọc đối chiếu inode trong `try/finally` bảo đảm luôn dọn tệp tạm kể cả khi `os.stat` bị ngắt, và bổ sung 5 ca thử nghiệm cho Phép 47 (tổng 10 ca con).

