#!/usr/bin/env python3
"""Bộ đọc hộp thư Trang Meta tải tin nhắn khách hàng qua Graph API Explorer.
Tuân thủ nghiêm ngặt nguyên tắc chỉ GET, sử dụng header Bearer, che PII và băm ẩn danh.
"""

import sys
import os
import re
import io
import json
import hmac
import shutil
import unicodedata
import contextlib
import importlib.util
import urllib.request
import urllib.error
import urllib.parse
import secrets
import errno
import stat
import threading
import time
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Tuple, Optional, Union

GRAPH_API_VERSION = 'v25.0'
GRAPH_API_VERSION_EXPIRES = '2028-07-29'
GRAPH_BASE = 'https://graph.facebook.com/'

TIME_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{4}$')
PAGE_ID_PATTERN = re.compile(r'^[0-9A-Za-z_]{1,64}$')
CONV_ID_PATTERN = re.compile(r'^[0-9A-Za-z_.:-]{1,128}$')
API_VERSION_HEADER_PATTERN = re.compile(r'^v[0-9]{1,3}\.[0-9]{1,2}$')
WITHHELD_MSG = "[nội dung đã bỏ: còn dữ liệu riêng chưa che được]"

def normalize_text(s: str) -> str:
    """Chuẩn hoá văn bản dùng chung: lặp tối đa 4 vòng NFKC + NFC, loại bỏ nhóm Cf, Cc trừ \\n/\\t, và dấu chọn/khung phím."""
    curr = str(s)
    for _ in range(4):
        prev = curr
        curr = unicodedata.normalize('NFKC', curr)
        curr = unicodedata.normalize('NFC', curr)
        res = []
        for ch in curr:
            cat = unicodedata.category(ch)
            if cat == 'Cf':
                continue
            if cat == 'Cc' and ch not in ('\n', '\t'):
                continue
            if '\uFE00' <= ch <= '\uFE0F' or ch == '\u20E3':
                continue
            res.append(ch)
        curr = "".join(res)
        if curr == prev:
            break
    return curr

# Nạp module pii_patterns dùng chung
current_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.normpath(os.path.join(current_dir, "..", ".."))
references_dir = os.path.join(project_dir, ".claude", "skills", "opc-wiki-source-of-truth", "references")
if references_dir not in sys.path:
    sys.path.insert(0, references_dir)

import pii_patterns

# Trình xử lý redirect chặn mọi chuyển hướng HTTP
class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Chuyển hướng không được phép", headers, fp)

def build_get_request(target_url: str, token_str: str) -> urllib.request.Request:
    """Tạo đối tượng Request phương thức GET với header Bearer token an toàn."""
    if not target_url.startswith(GRAPH_BASE):
        raise ValueError("lỗi nội bộ")
    req = urllib.request.Request(target_url)
    req.add_unredirected_header('Authorization', 'Bearer ' + token_str)
    return req

def scrub(s: str, secret_key: str = "") -> str:
    """Ẩn chuỗi token nhạy cảm khỏi thông báo."""
    if not s:
        return ""
    res = str(s)
    if secret_key and len(secret_key) >= 10:
        res = res.replace(secret_key, "[ĐÃ-ẨN]")
    res = re.sub(r'EAA[A-Za-z0-9]{20,}', '[ĐÃ-ẨN]', res)
    return res

def say(msg: str, secret_key: str = "", out=sys.stdout):
    """In thông báo ra màn hình sau khi đã qua bộ lọc che token."""
    cleaned = scrub(str(msg), secret_key)
    print(cleaned, file=out)

def parse_error_response(err_payload: bytes, status_code: int = 200) -> Tuple[int, int, str, bool]:
    """Trích xuất mã lỗi, mã phụ, thông điệp và cờ tạm thời từ phản hồi Graph API."""
    try:
        payload_obj = json.loads(err_payload.decode('utf-8', errors='replace'))
        err = payload_obj.get("error", {})
        code = int(err.get("code", 0))
        subcode = int(err.get("error_subcode", 0))
        msg = str(err.get("message", ""))
        is_transient = bool(err.get("is_transient", False))
        return code, subcode, msg, is_transient
    except Exception:
        return 0, 0, "", False

def format_graph_error(code: int, subcode: int, step: str = "", status_code: int = 200, is_transient: bool = False) -> str:
    """Chuyển mã lỗi Graph API thành thông điệp tiếng Việt dễ hiểu cho người chủ."""
    if status_code >= 500 or code in (1, 2) or is_transient:
        return f"Meta đang lỗi tạm thời (mã {code}). Đợi ít phút rồi chạy lại."

    if step == "me":
        if code == 100:
            return "Đây là chìa Người dùng, chưa phải chìa Trang. Trong Graph API Explorer, ở ô User or Page chọn đúng Trang rồi lấy lại chìa."
        if code == 190:
            if subcode in (463, 467):
                return f"Lỗi {code}/{subcode}: Chìa đã hết hạn hoặc không hợp lệ. Lấy chìa mới ở Graph API Explorer rồi lưu lại bằng save_token.py --cua-so."
            elif subcode == 460:
                return f"Lỗi {code}/{subcode}: Mật khẩu tài khoản đã đổi. Lấy chìa mới ở Graph API Explorer rồi lưu lại bằng save_token.py --cua-so."
            return f"Lỗi {code}: Phiên làm việc của chìa đã hết. Lấy chìa mới ở Graph API Explorer rồi lưu lại bằng save_token.py --cua-so."
        elif subcode == 492:
            return f"Lỗi {code}/{subcode}: Tài khoản không có vai trò trên Trang để đọc tin nhắn."
        elif code == 10 or (200 <= code <= 299):
            return f"Lỗi {code}: Ứng dụng thiếu quyền hạn cần thiết (pages_messaging/pages_read_engagement). Vui lòng kiểm tra quyền trên Meta Developers."
        elif code in (4, 17, 32, 613, 80006):
            return f"Lỗi {code}: Đạt giới hạn gọi API tạm thời của Meta. Vui lòng đợi ít phút rồi chạy lại."
        return "Meta không nhận chìa qua header — mở Issue."

    if code == 190:
        if subcode in (463, 467):
            return f"Lỗi {code}/{subcode}: Chìa đã hết hạn hoặc không hợp lệ. Lấy chìa mới ở Graph API Explorer rồi lưu lại bằng save_token.py --cua-so."
        elif subcode == 460:
            return f"Lỗi {code}/{subcode}: Mật khẩu tài khoản đã đổi. Lấy chìa mới ở Graph API Explorer rồi lưu lại bằng save_token.py --cua-so."
        return f"Lỗi {code}: Phiên làm việc của chìa đã hết. Lấy chìa mới ở Graph API Explorer rồi lưu lại bằng save_token.py --cua-so."
    elif subcode == 492:
        return f"Lỗi {code}/{subcode}: Tài khoản không có vai trò trên Trang để đọc tin nhắn."
    elif code == 10 or (200 <= code <= 299):
        return f"Lỗi {code}: Ứng dụng thiếu quyền hạn cần thiết (pages_messaging/pages_read_engagement). Vui lòng kiểm tra quyền trên Meta Developers."
    elif code in (4, 17, 32, 613, 80006):
        return f"Lỗi {code}: Đạt giới hạn gọi API tạm thời của Meta. Vui lòng đợi ít phút rồi chạy lại."
    elif code == 100:
        return "Đây là chìa Người dùng, chưa phải chìa Trang. Trong Graph API Explorer, ở ô User or Page chọn đúng Trang rồi lấy lại chìa."
    return f"Lỗi API {code} (mã phụ {subcode}). Vui lòng kiểm tra cấu hình app Meta."

def hash_id(salt: Union[bytes, bytearray], page_id: str, raw_id: str) -> str:
    """Tạo mã định danh ẩn danh dạng chữ cái từ id gốc."""
    if isinstance(salt, bytearray):
        salt = bytes(salt)
    h = hmac.new(salt, f"{page_id}|{raw_id}".encode('utf-8'), 'sha256').hexdigest()
    letters = 'abcdefghijklmnop'
    code = ''.join(letters[int(c, 16)] for c in h[:10])
    return f"ng-{code}"

def load_names_to_scrub(root_dir: str) -> List[str]:
    """Nạp danh sách tên cần ẩn danh từ CLAUDE-MASTER/ten-that.txt nếu có."""
    tfile = os.path.join(root_dir, "CLAUDE-MASTER", "ten-that.txt")
    if os.path.exists(tfile):
        try:
            with open(tfile, "r", encoding="utf-8") as f:
                return [unicodedata.normalize('NFC', line.strip()) for line in f if line.strip() and not line.startswith('#')]
        except Exception:
            pass
    return []

def fold(s: str) -> str:
    """Chuyển chuỗi về dạng không dấu 1-1: mỗi ký tự ra đúng một ký tự."""
    res = []
    for ch in s:
        if ch == 'đ':
            res.append('d')
        elif ch == 'Đ':
            res.append('D')
        else:
            nfd = unicodedata.normalize('NFD', ch)
            res.append(nfd[0] if nfd else ch)
    return "".join(res)

def mask_names(text: str, name_to_code: Dict[str, str], break_given_name: bool = False) -> Tuple[str, int]:
    """Che họ tên đầy đủ và tên gọi độc lập theo đúng quy trình 4 bước."""
    masked_count = 0
    text = normalize_text(text)

    clean_name_to_code: Dict[str, str] = {}
    for k, v in name_to_code.items():
        ck = normalize_text(k).strip()
        if ck:
            clean_name_to_code[ck] = v

    # 3. Từng tên (tên dài trước)
    sorted_names = sorted(clean_name_to_code.keys(), key=len, reverse=True)

    for name in sorted_names:
        code = clean_name_to_code[name]
        words = name.split()
        if len(words) >= 2:
            # Họ tên từ 2 từ trở lên: dò trên fold(text)
            folded_words = [fold(w) for w in words]
            p_full = re.compile(r'(?<!\w)' + r'\s+'.join(re.escape(fw) for fw in folded_words) + r'(?!\w)', re.IGNORECASE)
            fold_text = fold(text)
            matches = list(p_full.finditer(fold_text))
            if matches:
                masked_count += len(matches)
                for m in reversed(matches):
                    text = text[:m.start()] + code + text[m.end():]

            # Tên gọi (từ cuối, từ 3 ký tự)
            if not break_given_name:
                last_word = words[-1]
                if len(last_word) >= 3:
                    # Dò đúng chữ (không phân biệt hoa thường)
                    p_given = re.compile(r'(?<!\w)' + re.escape(last_word) + r'(?!\w)', re.IGNORECASE)
                    matches_given = list(p_given.finditer(text))
                    if matches_given:
                        masked_count += len(matches_given)
                        for m in reversed(matches_given):
                            text = text[:m.start()] + code + text[m.end():]

                    # Nếu fold(tên gọi) khác tên gọi thì dò thêm đúng chữ dạng đã gấp
                    folded_last = fold(last_word)
                    if folded_last != last_word:
                        p_fgiven = re.compile(r'(?<!\w)' + re.escape(folded_last) + r'(?!\w)', re.IGNORECASE)
                        matches_fgiven = list(p_fgiven.finditer(text))
                        if matches_fgiven:
                            masked_count += len(matches_fgiven)
                            for m in reversed(matches_fgiven):
                                text = text[:m.start()] + code + text[m.end():]
        elif len(words) == 1:
            # Tên chỉ một từ: dò đúng chữ (không phân biệt hoa thường)
            single_word = words[0]
            p_single = re.compile(r'(?<!\w)' + re.escape(single_word) + r'(?!\w)', re.IGNORECASE)
            matches_single = list(p_single.finditer(text))
            if matches_single:
                masked_count += len(matches_single)
                for m in reversed(matches_single):
                    text = text[:m.start()] + code + text[m.end():]

            # Thêm phép dò dạng không dấu khi tên từ 3 ký tự trở lên và khác dạng gốc
            if not break_given_name and len(single_word) >= 3:
                folded_single = fold(single_word)
                if folded_single != single_word:
                    p_fsingle = re.compile(r'(?<!\w)' + re.escape(folded_single) + r'(?!\w)', re.IGNORECASE)
                    matches_fsingle = list(p_fsingle.finditer(text))
                    if matches_fsingle:
                        masked_count += len(matches_fsingle)
                        for m in reversed(matches_fsingle):
                            text = text[:m.start()] + code + text[m.end():]

    return unicodedata.normalize('NFC', text), masked_count

def read_gitignore_lines(file_path: str) -> List[str]:
    """Đọc tệp .gitignore đúng như git: mở nhị phân, bỏ BOM, tách tại byte \\n, bỏ \\r cuối mỗi dòng, giải mã utf-8 chặt."""
    with open(file_path, "rb") as f:
        raw = f.read()
    if b"\x00" in raw:
        raise ValueError("Tệp .gitignore chứa byte NUL")
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    raw_lines = raw.split(b"\n")
    lines = []
    for rl in raw_lines:
        if rl.endswith(b"\r"):
            rl = rl[:-1]
        lines.append(rl.decode("utf-8"))
    return lines

def check_project_destination(root_dir: str, du_an: str) -> Tuple[bool, str, str]:
    """Kiểm tra tính hợp lệ và an toàn của thư mục dự án nhận tin nhắn theo .gitignore và chống lối tắt."""
    gitignore_path = os.path.join(root_dir, ".gitignore")
    if not os.path.exists(gitignore_path):
        return False, "Không tìm thấy tệp .gitignore ở gốc thư mục.", ""

    try:
        gi_lines = read_gitignore_lines(gitignore_path)
    except Exception as e:
        return False, f"Lỗi đọc .gitignore ({gitignore_path}): {type(e).__name__}", ""

    has_mandatory = False
    for raw_line in gi_lines:
        norm = raw_line.rstrip(' ')
        if norm == "/CAC-DU-AN/*":
            has_mandatory = True
            break

    if not has_mandatory:
        return False, "Thư mục CAC-DU-AN chưa được git bỏ qua; không ghi tin khách vào đó.", ""

    for raw_line in gi_lines:
        line = raw_line.rstrip(' ')
        if line.startswith("!"):
            line_no_slash = line.rstrip('/')
            if line_no_slash == "!/CAC-DU-AN/README.md" or line_no_slash == "!/CAC-DU-AN/DU-AN-MAU-SU-THAT":
                continue
            if line.startswith("!/"):
                seg = line[2:].split('/')[0]
                if seg and re.fullmatch(r'[A-Za-z0-9._-]+', seg) and seg.upper() != "CAC-DU-AN":
                    continue
            return False, "Tệp .gitignore có dòng phủ định mà bộ đọc không chắc là an toàn. Bỏ dòng đó, hoặc viết nó bắt đầu bằng \"/\" kèm tên thư mục đầy đủ, rồi chạy lại.", ""

    cda_gi = os.path.join(root_dir, "CAC-DU-AN", ".gitignore")
    if os.path.lexists(cda_gi):
        try:
            cda_lines = read_gitignore_lines(cda_gi)
        except Exception as e:
            return False, f"Không đọc được tệp CAC-DU-AN/.gitignore ({type(e).__name__}); bộ đọc không chắc thư mục tin khách còn được git bỏ qua.", ""
        for rline in cda_lines:
            line_str = rline.rstrip(' ')
            if line_str.startswith("!"):
                return False, "Tệp .gitignore có dòng phủ định mà bộ đọc không chắc là an toàn. Bỏ dòng đó, hoặc viết nó bắt đầu bằng \"/\" kèm tên thư mục đầy đủ, rồi chạy lại.", ""

    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', du_an):
        return False, "Tên dự án chứa ký tự không hợp lệ.", ""
    if du_an.upper() == "DU-AN-MAU-SU-THAT":
        return False, "Dự án DU-AN-MAU-SU-THAT là dữ liệu mẫu quy chuẩn, cấm ghi tin nhắn vào đây.", ""

    root_real = os.path.realpath(root_dir)
    expected = os.path.join(root_real, 'CAC-DU-AN', du_an, 'DAU-VAO', 'tin-nhan-khach')
    dest_dir = os.path.join(root_dir, 'CAC-DU-AN', du_an, 'DAU-VAO', 'tin-nhan-khach')
    real_dest = os.path.realpath(dest_dir)

    if real_dest != expected:
        return False, "Đường ra đang bị dẫn ra ngoài thư mục dự án (có lối tắt trong CAC-DU-AN). Không ghi tin khách.", ""

    return True, "", dest_dir

def open_dest_dir(root_dir: str, du_an: str) -> int:
    """Mở thư mục đích theo từng tầng bằng O_NOFOLLOW chặn đứng tranh chấp lối tắt."""
    fd = os.open(root_dir, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in ('CAC-DU-AN', du_an, 'DAU-VAO', 'tin-nhan-khach'):
            try:
                os.mkdir(part, 0o700, dir_fd=fd)
            except FileExistsError:
                pass
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except OSError:
        os.close(fd)
        raise

def load_token(token_file: str, out=sys.stdout) -> str:
    """Kiểm tra quyền bảo mật 600 trước khi nạp chìa từ tệp bằng O_NOFOLLOW."""
    try:
        fd = os.open(token_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        say(f"Chưa tìm thấy tệp chìa: {token_file}", out=out)
        sys.exit(1)
    except OSError as e:
        if getattr(e, 'errno', None) == errno.ELOOP:
            say("Tệp chìa đang là lối tắt; bộ đọc không đọc qua lối tắt.", out=out)
            sys.exit(1)
        say(f"lỗi nội bộ: {type(e).__name__}", out=out)
        sys.exit(1)

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            say("Tệp chìa không phải tệp thường.", out=out)
            sys.exit(1)
        if st.st_mode & 0o077 != 0:
            say(f"Tệp chìa đang để quyền lỏng. Chạy: chmod 600 {token_file}", out=out)
            sys.exit(1)
        with os.fdopen(fd, "r", encoding="utf-8") as f:
            fd = None
            return f.read().strip()
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

def load_salt(salt_file: str, out=sys.stdout) -> bytes:
    """Kiểm tra quyền 600 và độ dài tối thiểu 16 byte trước khi nạp muối băm bằng O_NOFOLLOW."""
    try:
        fd = os.open(salt_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        say(f"Chưa tìm thấy tệp muối: {salt_file}", out=out)
        sys.exit(1)
    except OSError as e:
        if getattr(e, 'errno', None) == errno.ELOOP:
            say("Tệp muối đang là lối tắt; bộ đọc không đọc qua lối tắt.", out=out)
            sys.exit(1)
        say(f"lỗi nội bộ: {type(e).__name__}", out=out)
        sys.exit(1)

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            say("Tệp muối không phải tệp thường.", out=out)
            sys.exit(1)
        if st.st_mode & 0o077 != 0:
            say(f"Tệp muối đang để quyền lỏng. Chạy: chmod 600 {salt_file}", out=out)
            sys.exit(1)
        with os.fdopen(fd, "rb") as sf:
            fd = None
            data = sf.read()
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    if len(data) < 16:
        say("Tệp muối hỏng (quá ngắn). Đổi tên tệp hash-salt cũ rồi lưu lại chìa bằng save_token.py --cua-so.", out=out)
        sys.exit(1)
    return data

def expiry_reminder(today_val, user_specified: bool) -> str:
    """Nhắc nhở nếu phiên bản Graph API mặc định đã quá hạn hỗ trợ của Meta."""
    if user_specified:
        return ""
    if isinstance(today_val, (datetime, date)):
        today_str = today_val.strftime("%Y-%m-%d")
    else:
        today_str = str(today_val)
    if today_str > GRAPH_API_VERSION_EXPIRES:
        return f"Nhắc nhở: Phiên bản Graph API mặc định ({GRAPH_API_VERSION}) đã quá hạn hỗ trợ của Meta ({GRAPH_API_VERSION_EXPIRES}). Hãy dùng cờ --api-version hoặc nâng cấp mã nguồn."
    return ""

def parse_args(argv: List[str]) -> Dict[str, Any]:
    """Phân tích các cờ dòng lệnh, từ chối tham số không hợp lệ."""
    valid_flags = ["--du-an", "--limit", "--api-version", "--self-test", "--self-test-break", "--help", "-h"]
    res = {
        "self_test": False,
        "self_test_break": "",
        "du_an": "THU-SU-THAT",
        "limit": 15,
        "api_version": GRAPH_API_VERSION,
        "user_specified_ver": False
    }
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("--help", "-h"):
            say("Sử dụng: fetch_page_messages.py [--du-an <tên>] [--limit <1-50>] [--api-version <vNN.N>] [--self-test]")
            sys.exit(0)
        elif arg == "--self-test":
            res["self_test"] = True
            i += 1
        elif arg == "--self-test-break":
            if i + 1 >= len(argv):
                say("Lỗi: Cờ --self-test-break cần giá trị (ví dụ: given-name). Các cờ hợp lệ: " + ", ".join(valid_flags), out=sys.stderr)
                sys.exit(1)
            res["self_test_break"] = argv[i + 1]
            i += 2
        elif arg == "--du-an":
            if i + 1 >= len(argv):
                say("Lỗi: Cờ --du-an cần giá trị tên dự án. Các cờ hợp lệ: " + ", ".join(valid_flags), out=sys.stderr)
                sys.exit(1)
            res["du_an"] = argv[i + 1]
            i += 2
        elif arg == "--limit":
            if i + 1 >= len(argv):
                say("Lỗi: Cờ --limit cần giá trị số từ 1 đến 50. Các cờ hợp lệ: " + ", ".join(valid_flags), out=sys.stderr)
                sys.exit(1)
            try:
                res["limit"] = int(argv[i + 1])
            except ValueError:
                say("Tham số limit phải là một số nguyên từ 1 đến 50.", out=sys.stderr)
                sys.exit(1)
            i += 2
        elif arg == "--api-version":
            if i + 1 >= len(argv):
                say(f"Lỗi: Cờ --api-version cần giá trị (ví dụ: {GRAPH_API_VERSION}). Các cờ hợp lệ: " + ", ".join(valid_flags), out=sys.stderr)
                sys.exit(1)
            res["api_version"] = argv[i + 1]
            res["user_specified_ver"] = True
            i += 2
        elif arg.startswith("-"):
            say(f"Lỗi: Không hiểu tham số '{arg}'. Các cờ hợp lệ: " + ", ".join(valid_flags), out=sys.stderr)
            sys.exit(1)
        else:
            say(f"Lỗi: Tham số không hợp lệ '{arg}'. Các cờ hợp lệ: " + ", ".join(valid_flags), out=sys.stderr)
            sys.exit(1)
    return res

def run(
    opener,
    token: str,
    salt: bytes,
    root_dir: str,
    du_an: str,
    limit: int = 15,
    api_version: str = GRAPH_API_VERSION,
    names_extra: Optional[List[str]] = None,
    out=sys.stdout,
    break_given_name: bool = False
) -> Dict[str, Any]:
    """Hàm lõi thực hiện trọn vẹn ba câu GET, che PII và ghi tệp kết quả."""
    if not isinstance(salt, (bytes, bytearray)) or len(salt) < 16:
        say("lỗi nội bộ: muối quá ngắn", token, out=out)
        sys.exit(1)

    ok, err_msg, target_dir = check_project_destination(root_dir, du_an)
    if not ok:
        say(err_msg, token, out=out)
        sys.exit(1)

    if not (1 <= limit <= 50):
        say("Tham số limit phải nằm trong khoảng từ 1 đến 50.", token, out=out)
        sys.exit(1)

    if not re.fullmatch(r'v[0-9]{1,3}\.[0-9]{1,2}', api_version):
        say(f"Phiên bản Graph API không hợp lệ (ví dụ: {GRAPH_API_VERSION}).", token, out=out)
        sys.exit(1)

    # 1. Câu GET 1: me?fields=id,category
    q1 = urllib.parse.urlencode({'fields': 'id,category'})
    url1 = f"{GRAPH_BASE}{api_version}/me?{q1}"
    req1 = build_get_request(url1, token)

    served_ver = ""
    try:
        with opener.open(req1, timeout=30) as resp:
            resp_headers = getattr(resp, 'headers', None)
            if resp_headers:
                raw_hdr_val = None
                if hasattr(resp_headers, 'get'):
                    raw_hdr_val = resp_headers.get('facebook-api-version') or resp_headers.get('Facebook-Api-Version')
                if raw_hdr_val is None and hasattr(resp_headers, 'items'):
                    for k, v in resp_headers.items():
                        if str(k).lower() == 'facebook-api-version' and v:
                            raw_hdr_val = v
                            break
                if raw_hdr_val is not None:
                    candidate = str(raw_hdr_val).strip()
                    if API_VERSION_HEADER_PATTERN.fullmatch(candidate):
                        served_ver = candidate

            me_obj = json.loads(resp.read().decode('utf-8'))
            page_id = str(me_obj.get("id", ""))
    except urllib.error.HTTPError as e:
        code, subcode, msg, is_trans = parse_error_response(e.read(), status_code=e.code)
        say(format_graph_error(code, subcode, step="me", status_code=e.code, is_transient=is_trans), token, out=out)
        sys.exit(1)
    except Exception as e:
        say(f"lỗi nội bộ: {type(e).__name__}", token, out=out)
        sys.exit(1)

    if not PAGE_ID_PATTERN.fullmatch(page_id):
        say("lỗi nội bộ: mã Trang lạ", token, out=out)
        sys.exit(1)

    if served_ver and served_ver != api_version:
        say(f"Meta đang phục vụ bằng {served_ver} (bộ đọc hỏi {api_version}). App Meta của bạn không dùng được bản cũ hơn; không cần sửa gì.", token, out=out)

    # 2. Câu GET 2: <page_id>/conversations?platform=messenger&fields=id,updated_time&limit=N
    q2 = urllib.parse.urlencode({'platform': 'messenger', 'fields': 'id,updated_time', 'limit': str(limit)})
    url2 = f"{GRAPH_BASE}{api_version}/{page_id}/conversations?{q2}"
    req2 = build_get_request(url2, token)

    try:
        with opener.open(req2, timeout=30) as resp:
            conv_obj = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        code, subcode, msg, is_trans = parse_error_response(e.read(), status_code=e.code)
        say(format_graph_error(code, subcode, step="conversations", status_code=e.code, is_transient=is_trans), token, out=out)
        sys.exit(1)
    except Exception as e:
        say(f"lỗi nội bộ: {type(e).__name__}", token, out=out)
        sys.exit(1)

    if not isinstance(conv_obj, dict) or "error" in conv_obj or not isinstance(conv_obj.get("data"), list):
        say("Meta trả dữ liệu lạ ở bước lấy danh sách hội thoại. Đợi ít phút rồi chạy lại.", token, out=out)
        sys.exit(1)

    conversations = conv_obj["data"]
    if len(conversations) == 0:
        say("Không thấy hội thoại nào. Nếu Meta Business Suite vẫn thấy tin, app có thể cần Advanced Access (App Review); trong lúc chờ, xuất tin tay rồi chép vào DAU-VAO.", token, out=out)
        return {"conversations": 0, "messages": 0, "masked": 0, "withheld": 0, "skipped": 0, "out_file": "", "served_version": served_ver}

    known_names = load_names_to_scrub(root_dir)
    if names_extra:
        known_names.extend(names_extra)

    total_convs = len(conversations)
    total_messages = 0
    total_masked = 0
    total_withheld = 0
    total_skipped = 0
    all_memory_lines = []

    for conv in conversations:
        if not isinstance(conv, dict):
            total_skipped += 1
            continue

        conv_id = conv.get("id", "")
        if not isinstance(conv_id, str) or not CONV_ID_PATTERN.fullmatch(conv_id) or conv_id in (".", "..") or ".." in conv_id:
            total_skipped += 1
            continue

        conv_lines = []
        conv_masked_count = 0
        conv_withheld_count = 0

        try:
            h_conv = hash_id(salt, page_id, conv_id)

            # 3. Câu GET 3: <conv_id>?fields=messages.limit(20){id,created_time,from,message}
            q3 = urllib.parse.urlencode({'fields': 'messages.limit(20){id,created_time,from,message}'})
            url3 = f"{GRAPH_BASE}{api_version}/{conv_id}?{q3}"
            req3 = build_get_request(url3, token)

            with opener.open(req3, timeout=30) as resp:
                raw_body = resp.read()
                msg_obj = json.loads(raw_body.decode('utf-8'))

            if not isinstance(msg_obj, dict) or "error" in msg_obj:
                total_skipped += 1
                continue

            msg_wrapper = msg_obj.get("messages")
            if not isinstance(msg_wrapper, dict):
                total_skipped += 1
                continue

            data_list = msg_wrapper.get("data")
            if not isinstance(data_list, list):
                total_skipped += 1
                continue

            name_to_code: Dict[str, str] = {}
            for kn in known_names:
                name_to_code[kn] = "ng-ten-that"

            for m in data_list:
                if not isinstance(m, dict):
                    raise ValueError("Tin nhắn không phải dict")
                from_dict = m.get("from")
                if not isinstance(from_dict, dict):
                    raise ValueError("from không phải dict")
                from_id = str(from_dict.get("id", ""))
                from_name = str(from_dict.get("name", ""))
                if from_id != page_id and from_name:
                    name_to_code[from_name] = hash_id(salt, page_id, from_id)

            for m in data_list:
                from_dict = m.get("from")
                if not isinstance(from_dict, dict):
                    raise ValueError("from không phải dict")
                from_id = str(from_dict.get("id", ""))
                raw_msg = str(m.get("message", ""))
                created_at = m.get("created_time")
                if isinstance(created_at, str) and TIME_PATTERN.fullmatch(created_at):
                    valid_thoi_gian = created_at
                else:
                    valid_thoi_gian = ""

                ai_noi = "trang" if from_id == page_id else "khach"
                ma_nguoi = hash_id(salt, page_id, from_id)

                t = normalize_text(raw_msg)
                line_withheld = False

                has_pii, _ = pii_patterns.scan_pii(t)
                if has_pii:
                    conv_masked_count += 1
                    masked_pii_msg = pii_patterns.mask_pii(t)
                    still_has_pii, _ = pii_patterns.scan_pii(masked_pii_msg)
                    if still_has_pii:
                        masked_msg = WITHHELD_MSG
                        line_withheld = True
                    else:
                        masked_msg = masked_pii_msg
                else:
                    masked_msg = t

                if not line_withheld:
                    masked_msg, n_name_masked = mask_names(masked_msg, name_to_code, break_given_name=break_given_name)
                    conv_masked_count += n_name_masked

                masked_msg = scrub(masked_msg, token)

                # DÒ LẦN CUỐI: nội dung sắp ghi mà scan_pii còn báo có => bỏ nội dung
                final_has_pii, _ = pii_patterns.scan_pii(masked_msg)
                if final_has_pii:
                    masked_msg = WITHHELD_MSG
                    if not line_withheld:
                        line_withheld = True

                if line_withheld:
                    conv_withheld_count += 1

                row = {
                    "hoi_thoai": h_conv,
                    "thoi_gian": valid_thoi_gian,
                    "ai_noi": ai_noi,
                    "ma_nguoi": ma_nguoi,
                    "noi_dung": masked_msg
                }
                conv_lines.append(json.dumps(row, ensure_ascii=False) + "\n")

            all_memory_lines.extend(conv_lines)
            total_messages += len(conv_lines)
            total_masked += conv_masked_count
            total_withheld += conv_withheld_count
        except Exception:
            total_skipped += 1
            continue

    if total_convs > 0 and total_skipped == total_convs:
        say(f"Không đọc được hội thoại nào ({total_convs} hội thoại đều lỗi). Đợi ít phút rồi chạy lại.", token, out=out)
        sys.exit(1)

    try:
        dest_fd = open_dest_dir(root_dir, du_an)
    except OSError as e:
        if getattr(e, 'errno', None) in (errno.ELOOP, errno.ENOTDIR):
            say("Đường ra đang bị dẫn ra ngoài thư mục dự án (có lối tắt trong CAC-DU-AN). Không ghi tin khách.", token, out=out)
        else:
            say(f"Không tạo hoặc mở được thư mục đích ({type(e).__name__}). Kiểm quyền ghi và chỗ trống của ổ đĩa.", token, out=out)
        sys.exit(1)

    published_file = None
    tmp_unlink_err = None
    tmp_created = False
    tmp_filename = ""
    cand_published_path = None
    cand_name = None
    tmp_dev_ino = None
    post_publish_exc = None
    close_dest_err = None
    recovery_stat_exc = None

    def select_exit_priority(*excs) -> tuple:
        flat = []
        for item in excs:
            if isinstance(item, (list, tuple)):
                flat.extend([e for e in item if e is not None])
            elif item is not None:
                flat.append(item)
        if not flat:
            return 0, None
        kbd = next((e for e in flat if isinstance(e, KeyboardInterrupt)), None)
        if kbd is not None:
            return 130, kbd
        sys_err = next((e for e in flat if isinstance(e, SystemExit) and e.code not in (0, None)), None)
        if sys_err is not None:
            c = sys_err.code if isinstance(sys_err.code, int) else 1
            return c, sys_err
        return 0, flat[0]

    def notify_post_publish(msg: str) -> list:
        cleaned = scrub(str(msg), token)
        notify_excs = []
        printed = False
        try:
            print(cleaned, file=out)
            printed = True
        except BaseException as e:
            notify_excs.append(e)
        if not printed:
            try:
                sys.__stderr__.write(cleaned + "\n")
                sys.__stderr__.flush()
            except BaseException as e:
                notify_excs.append(e)
        return notify_excs

    try:
        now_str = datetime.now().strftime("%Y%m%d-%H%M%S")
        tmp_filename = f".hop-thu_{now_str}_{os.getpid()}_{secrets.token_hex(4)}.partial"
        final_linked = False
        tmp_fd = None
        main_filename = ""

        try:
            try:
                tmp_fd = os.open(tmp_filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=dest_fd)
                tmp_created = True
                st_tmp = os.fstat(tmp_fd)
                tmp_dev_ino = (st_tmp.st_dev, st_tmp.st_ino)
                with os.fdopen(tmp_fd, "w", encoding="utf-8", errors="backslashreplace") as out_f:
                    tmp_fd = None
                    for line in all_memory_lines:
                        out_f.write(line)
                    out_f.flush()
                    os.fsync(out_f.fileno())
            except OSError as e:
                if getattr(e, 'errno', None) in (errno.ENOSPC, errno.EDQUOT):
                    say("Ổ đĩa hết chỗ; chưa ghi được tệp kết quả. Dọn bớt rồi chạy lại.", token, out=out)
                else:
                    say(f"lỗi nội bộ: {type(e).__name__}", token, out=out)
                sys.exit(1)

            for idx in range(101):
                cand_name = f"hop-thu_{now_str}.jsonl" if idx == 0 else f"hop-thu_{now_str}_{idx}.jsonl"
                cand_published_path = os.path.join(target_dir, cand_name)
                try:
                    os.link(tmp_filename, cand_name, src_dir_fd=dest_fd, dst_dir_fd=dest_fd)
                    main_filename = cand_name
                    published_file = cand_published_path
                    final_linked = True
                    break
                except FileExistsError:
                    cand_published_path = None
                    cand_name = None
                    continue
                except OSError as e:
                    cand_published_path = None
                    cand_name = None
                    if getattr(e, 'errno', None) in (errno.ENOSPC, errno.EDQUOT):
                        say("Ổ đĩa hết chỗ; chưa ghi được tệp kết quả. Dọn bớt rồi chạy lại.", token, out=out)
                    else:
                        say(f"Ổ đĩa này không hỗ trợ cách ghi an toàn của bộ đọc ({type(e).__name__}). Chép thư mục dự án sang ổ trong của máy rồi chạy lại.", token, out=out)
                    sys.exit(1)

            if not final_linked:
                say("lỗi nội bộ: trùng tên tệp", token, out=out)
                sys.exit(1)

        finally:
            # Nhánh khôi phục bằng INODE: đối chiếu TRƯỚC KHI xoá tệp tạm
            # Bọc đối chiếu trong try/finally để bước dọn tệp tạm luôn chạy kể cả khi stat ném KeyboardInterrupt/SystemExit
            try:
                if published_file is None and cand_name is not None and tmp_dev_ino is not None:
                    try:
                        cand_st = os.stat(cand_name, dir_fd=dest_fd, follow_symlinks=False)
                        if (cand_st.st_dev, cand_st.st_ino) == tmp_dev_ino:
                            published_file = cand_published_path
                            main_filename = cand_name
                    except OSError:
                        pass
                    except BaseException as e:
                        recovery_stat_exc = e
            finally:
                if tmp_fd is not None:
                    try:
                        os.close(tmp_fd)
                    except OSError:
                        pass
                if tmp_created:
                    try:
                        os.unlink(tmp_filename, dir_fd=dest_fd)
                        tmp_created = False
                    except BaseException as e:
                        tmp_unlink_err = e
    except BaseException as e:
        post_publish_exc = e
    finally:
        if dest_fd is not None:
            try:
                os.close(dest_fd)
            except BaseException as e:
                close_dest_err = e

    # Quyết định mã thoát và xử lý lỗi:
    if published_file is None:
        all_pre_excs = [e for e in [post_publish_exc, recovery_stat_exc, tmp_unlink_err, close_dest_err] if e is not None]
        if all_pre_excs:
            kbd_exc = next((e for e in all_pre_excs if isinstance(e, KeyboardInterrupt)), None)
            if kbd_exc is not None:
                sys.exit(130)
            sys_exc = next((e for e in all_pre_excs if isinstance(e, SystemExit) and e.code not in (0, None)), None)
            if sys_exc is not None:
                raise sys_exc
            if post_publish_exc is not None:
                raise post_publish_exc
            if recovery_stat_exc is not None:
                raise recovery_stat_exc
            if tmp_unlink_err is not None:
                raise tmp_unlink_err
            if close_dest_err is not None:
                raise close_dest_err

    # Sau công bố:
    all_post_excs = [e for e in [post_publish_exc, recovery_stat_exc, tmp_unlink_err, close_dest_err] if e is not None]
    if published_file is not None and all_post_excs:
        exit_code, winning_exc = select_exit_priority(all_post_excs)

        tmp_info = f" (còn tệp tạm {tmp_filename})" if tmp_created else ""
        if isinstance(winning_exc, SystemExit):
            if isinstance(winning_exc.code, int):
                err_name = f"SystemExit({winning_exc.code})"
            else:
                err_name = "SystemExit(không phải mã số)"
        else:
            err_name = type(winning_exc).__name__

        notify_excs = notify_post_publish(f"Đã lưu kết quả tại {published_file}. Lỗi sau khi lưu: {err_name}{tmp_info}.")
        combined_post_excs = all_post_excs + notify_excs
        final_exit_code, _ = select_exit_priority(combined_post_excs)

        sys.exit(final_exit_code)

    try:
        out_file = os.path.join(target_dir, main_filename)

        say(f"Hội thoại: {total_convs}", token, out=out)
        say(f"Tin nhắn: {total_messages}", token, out=out)
        say(f"Vị trí đã che: {total_masked}", token, out=out)
        say(f"Tin bỏ nội dung: {total_withheld}", token, out=out)
        say(f"Bỏ qua: {total_skipped}", token, out=out)
        say(f"Tệp kết quả: {out_file}", token, out=out)
        if total_skipped > 0:
            say(f"Có {total_skipped} hội thoại không đọc được; các hội thoại còn lại đã ghi đủ.", token, out=out)

        return {
            "conversations": total_convs,
            "messages": total_messages,
            "masked": total_masked,
            "withheld": total_withheld,
            "skipped": total_skipped,
            "out_file": out_file,
            "served_version": served_ver
        }
    except BaseException as e:
        if published_file is not None:
            tmp_info = f" (còn tệp tạm {tmp_filename})" if tmp_created else ""
            if isinstance(e, KeyboardInterrupt):
                err_name = "KeyboardInterrupt"
            elif isinstance(e, SystemExit):
                err_name = f"SystemExit({e.code})" if isinstance(e.code, int) else "SystemExit(không phải mã số)"
            else:
                err_name = type(e).__name__
            notify_excs = notify_post_publish(f"Đã lưu kết quả tại {published_file}. Lỗi sau khi lưu: {err_name}{tmp_info}.")
            combined_excs = [e] + notify_excs
            final_exit_code, _ = select_exit_priority(combined_excs)
            sys.exit(final_exit_code)
        raise

class MockResponse:
    def __init__(self, response_dict: dict, status_code: int = 200, headers: Optional[Dict[str, str]] = None):
        self.body_bytes = json.dumps(response_dict, ensure_ascii=False).encode('utf-8')
        self.code = status_code
        self.headers = headers if headers is not None else {}

    def read(self) -> bytes:
        return self.body_bytes

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

class MockOpener:
    def __init__(self, fixture_dict: dict, headers: Optional[Dict[str, str]] = None):
        self.fixture_dict = fixture_dict
        self.headers = headers
        self.calls_log = []

    def open(self, req, timeout=None):
        self.calls_log.append(req)
        url = req.full_url
        if "/me?" in url:
            return MockResponse(self.fixture_dict.get("me", {"id": "page_123", "category": "Business"}), headers=self.headers)
        elif "/conversations?" in url:
            return MockResponse(self.fixture_dict.get("conversations", {"data": []}))
        elif "/t_10001?" in url:
            return MockResponse(self.fixture_dict.get("messages_t_10001", {}))
        elif "/t_10002?" in url:
            raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, io.BytesIO(b'{"error":{"code":2,"message":"Failed"}}'))
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{"error":{"code":404,"message":"Not Found"}}'))

def run_self_test(break_given_name: bool = False) -> int:
    """Chạy trọn vẹn 47 phép tự kiểm tra offline trên đường mã thật."""
    global mask_names, scrub
    test_json_file = os.path.join(project_dir, "tests", "inbox_reader", "mau-hop-thu.json")
    if not os.path.exists(test_json_file):
        print("Lỗi: Không tìm thấy tệp dữ liệu mẫu:", test_json_file)
        return 1

    with open(test_json_file, "r", encoding="utf-8") as tf:
        fixture_dict = json.load(tf)

    test_logs_dir = os.path.join(project_dir, "logs", "self-test-inbox")
    if os.path.exists(test_logs_dir):
        shutil.rmtree(test_logs_dir)
    os.makedirs(test_logs_dir, mode=0o700, exist_ok=True)

    fake_root = os.path.join(test_logs_dir, "fake-root")
    os.makedirs(fake_root, exist_ok=True)
    with open(os.path.join(fake_root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("# ignore\n/CAC-DU-AN/*\n!/CAC-DU-AN/README.md\n!/CAC-DU-AN/DU-AN-MAU-SU-THAT/\n")
    claude_master_dir = os.path.join(fake_root, "CLAUDE-MASTER")
    os.makedirs(claude_master_dir, exist_ok=True)
    with open(os.path.join(fake_root, "CLAUDE-MASTER", "ten-that.txt"), "w", encoding="utf-8") as f:
        f.write("# ten gia mau\nLê Văn Mẫunhân\n")

    fake_token = "EAA" + "TestTokenKeySecret1234567890abcdef"
    fake_salt = b"test_salt_1234567890abcdef123456"

    mock_opener = MockOpener(fixture_dict)
    capture_out = io.StringIO()

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    run_setup_err = None
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            counts = run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="THU-SU-THAT",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=capture_out,
                break_given_name=break_given_name
            )
    except (Exception, SystemExit) as e:
        run_setup_err = type(e).__name__

    if run_setup_err is not None:
        print(f"FAIL self-test-setup {run_setup_err}")
        print("SELF-TEST FAIL")
        shutil.rmtree(test_logs_dir, ignore_errors=True)
        return 1

    all_passed = True

    # 1. only-get-calls
    all_calls_get = len(mock_opener.calls_log) > 0 and all(
        req.get_method() == 'GET' and getattr(req, 'data', None) is None for req in mock_opener.calls_log
    )
    if all_calls_get:
        print("OK only-get-calls")
    else:
        print("FAIL only-get-calls")
        all_passed = False

    # 2. url-base-and-version
    urls_ok = all(req.full_url.startswith(GRAPH_BASE + GRAPH_API_VERSION + "/") for req in mock_opener.calls_log)
    conv_url_ok = any("platform=messenger" in req.full_url and "limit=15" in req.full_url for req in mock_opener.calls_log)

    mock_opener_v24 = MockOpener(fixture_dict)
    v24_out = io.StringIO()
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        run(
            opener=mock_opener_v24,
            token=fake_token,
            salt=fake_salt,
            root_dir=fake_root,
            du_an="THU-SU-THAT",
            limit=15,
            api_version="v24.0",
            out=v24_out,
            break_given_name=break_given_name
        )
    v24_urls_ok = all(req.full_url.startswith(GRAPH_BASE + "v24.0/") for req in mock_opener_v24.calls_log)

    bad_v1_out = io.StringIO()
    bad_v1_exit = False
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            run(opener=mock_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="THU-SU-THAT", api_version="25.0", out=bad_v1_out)
    except SystemExit as se:
        bad_v1_exit = (se.code == 1)

    bad_v2_out = io.StringIO()
    bad_v2_exit = False
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            run(opener=mock_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="THU-SU-THAT", api_version="v25.0\n", out=bad_v2_out)
    except SystemExit as se:
        bad_v2_exit = (se.code == 1)

    all_out_buffers = [capture_out, v24_out, bad_v1_out, bad_v2_out]

    if urls_ok and conv_url_ok and v24_urls_ok and bad_v1_exit and bad_v2_exit:
        print("OK url-base-and-version")
    else:
        print("FAIL url-base-and-version")
        all_passed = False

    # 3. token-only-in-header
    no_token_in_url = all(fake_token not in req.full_url for req in mock_opener.calls_log + mock_opener_v24.calls_log)
    header_bearer_ok = all(
        req.headers.get("Authorization", "").startswith("Bearer " + fake_token)
        or req.unredirected_hdrs.get("Authorization", "").startswith("Bearer " + fake_token)
        for req in mock_opener.calls_log + mock_opener_v24.calls_log
    )
    if no_token_in_url and header_bearer_ok:
        print("OK token-only-in-header")
    else:
        print("FAIL token-only-in-header")
        all_passed = False

    # 4. three-step-fetch
    expected_calls = 2 + len(fixture_dict.get("conversations", {}).get("data", []))
    if len(mock_opener.calls_log) == expected_calls:
        print("OK three-step-fetch")
    else:
        print(f"FAIL three-step-fetch (nhận {len(mock_opener.calls_log)} yêu cầu, cần {expected_calls})")
        all_passed = False

    # Đọc tệp kết quả JSONL
    out_file = counts.get("out_file", "")
    out_lines = []
    if out_file and os.path.exists(out_file):
        with open(out_file, "r", encoding="utf-8") as rf:
            out_lines = rf.readlines()
    full_output_text = unicodedata.normalize('NFC', "".join(out_lines))

    # 5. given-name-masked
    if "Mẫuthử" not in full_output_text:
        print("OK given-name-masked")
    else:
        print("FAIL given-name-masked")
        all_passed = False

    # 6. full-name-masked
    if "Nguyễn Văn Mẫuthử" not in full_output_text and "Nguyễn Văn" not in full_output_text:
        print("OK full-name-masked")
    else:
        print("FAIL full-name-masked")
        all_passed = False

    # 7. phone-email-masked
    phone1_masked = "0912.345.678" not in full_output_text
    phone2_masked = "0912345678" not in full_output_text
    email_masked = "ai-do@mien-gia.test" not in full_output_text
    pii_phone_ok = not bool(pii_patterns.find_phones(full_output_text))
    pii_email_ok = not bool(pii_patterns.find_emails(full_output_text))
    if phone1_masked and phone2_masked and email_masked and pii_phone_ok and pii_email_ok:
        print("OK phone-email-masked")
    else:
        print("FAIL phone-email-masked")
        all_passed = False

    # 8. no-sender-name-field
    parsed_rows = [json.loads(line) for line in out_lines if line.strip()]
    no_sender_name = len(parsed_rows) > 0 and all("name" not in r for r in parsed_rows)
    if no_sender_name:
        print("OK no-sender-name-field")
    else:
        print("FAIL no-sender-name-field")
        all_passed = False

    # 9. ai-noi-correct
    ai_noi_valid = (
        len(parsed_rows) == 4
        and parsed_rows[0].get("ai_noi") == "khach"
        and parsed_rows[1].get("ai_noi") == "trang"
        and parsed_rows[2].get("ai_noi") == "trang"
        and parsed_rows[3].get("ai_noi") == "khach"
        and all(bool(r.get("hoi_thoai")) and bool(r.get("thoi_gian")) and bool(r.get("ma_nguoi")) for r in parsed_rows)
    )
    if ai_noi_valid:
        print("OK ai-noi-correct")
    else:
        print("FAIL ai-noi-correct")
        all_passed = False

    # 10. output-mode-600
    file_perm_ok = oct(os.stat(out_file).st_mode & 0o777) == oct(0o600) if out_file else False
    if file_perm_ok:
        print("OK output-mode-600")
    else:
        print("FAIL output-mode-600")
        all_passed = False

    # 11. skipped-counted
    if counts.get("skipped") == 1 and counts.get("conversations") == 2 and counts.get("messages") == 4:
        print("OK skipped-counted")
    else:
        print(f"FAIL skipped-counted (skipped={counts.get('skipped')})")
        all_passed = False

    # 12. error-messages
    err_fixtures = fixture_dict.get("errors", {})
    err_tests_passed = True
    token_like_dynamic = "EAA" + "TokenDynamicLikeKeySecret999888777"
    for err_name, err_body in err_fixtures.items():
        if err_name == "token_like":
            body_copy = json.loads(json.dumps(err_body))
            body_copy["error"]["message"] = body_copy["error"]["message"].replace("__TOKEN_LIKE__", token_like_dynamic)
            mock_err_body = body_copy
        else:
            mock_err_body = err_body

        class SingleErrorOpener:
            def open(self, req, timeout=None):
                payload_bytes = json.dumps(mock_err_body, ensure_ascii=False).encode('utf-8')
                status = 500 if err_name == "2_transient" else 400
                raise urllib.error.HTTPError(req.full_url, status, "Error", {}, io.BytesIO(payload_bytes))

        single_opener = SingleErrorOpener()
        err_out = io.StringIO()
        exit_code = 0
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            try:
                run(
                    opener=single_opener,
                    token=fake_token,
                    salt=fake_salt,
                    root_dir=fake_root,
                    du_an="THU-SU-THAT",
                    out=err_out
                )
            except SystemExit as se:
                exit_code = se.code

        all_out_buffers.append(err_out)
        out_content = err_out.getvalue()
        if exit_code != 1:
            err_tests_passed = False
            break

        if err_name == "2_transient" and "lỗi tạm thời" not in out_content:
            err_tests_passed = False
            break
        elif err_name == "unknown_auth" and "Meta không nhận chìa qua header" not in out_content:
            err_tests_passed = False
            break
        elif err_name == "100" and "chìa Người dùng" not in out_content:
            err_tests_passed = False
            break
        elif err_name == "190_463" and "hết hạn" not in out_content:
            err_tests_passed = False
            break
        elif err_name == "200" and "thiếu quyền" not in out_content:
            err_tests_passed = False
            break
        elif err_name == "80006" and "giới hạn gọi" not in out_content:
            err_tests_passed = False
            break

    if err_tests_passed:
        print("OK error-messages")
    else:
        print("FAIL error-messages")
        all_passed = False

    # 13. no-token-on-screen
    captured_screen = stdout_buf.getvalue() + stderr_buf.getvalue() + "".join(b.getvalue() for b in all_out_buffers)
    if fake_token not in captured_screen and token_like_dynamic not in captured_screen:
        print("OK no-token-on-screen")
    else:
        print("FAIL no-token-on-screen")
        all_passed = False

    # 14. loose-token-file-refused
    loose_token_path = os.path.join(test_logs_dir, "loose-token")
    with open(loose_token_path, "w", encoding="utf-8") as ltf:
        ltf.write("fake_token_value_xyz\n")
    os.chmod(loose_token_path, 0o644)
    lt_out = io.StringIO()
    lt_exit = 0
    try:
        load_token(loose_token_path, out=lt_out)
    except SystemExit as se:
        lt_exit = se.code
    lt_text = lt_out.getvalue()

    os.chmod(loose_token_path, 0o600)
    tok_loaded = load_token(loose_token_path, out=io.StringIO())
    if lt_exit == 1 and "quyền lỏng" in lt_text and tok_loaded == "fake_token_value_xyz":
        print("OK loose-token-file-refused")
    else:
        print("FAIL loose-token-file-refused")
        all_passed = False

    # 15. gitignore-required
    bad_gi_root = os.path.join(test_logs_dir, "bad-gi-root")
    os.makedirs(bad_gi_root, exist_ok=True)
    with open(os.path.join(bad_gi_root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("# empty\n")
    gi_bad_ok, _, _ = check_project_destination(bad_gi_root, "DU-AN-TEST")
    gi_good_ok, _, _ = check_project_destination(fake_root, "DU-AN-TEST")
    if (not gi_bad_ok) and gi_good_ok:
        print("OK gitignore-required")
    else:
        print("FAIL gitignore-required")
        all_passed = False

    # 16. bad-project-refused
    mau_ok, _, _ = check_project_destination(fake_root, "DU-AN-MAU-SU-THAT")
    mau_lower_ok, _, _ = check_project_destination(fake_root, "du-an-mau-su-that")
    mau_mixed_ok, _, _ = check_project_destination(fake_root, "Du-An-Mau-Su-That")
    rel_ok, _, _ = check_project_destination(fake_root, "../x")
    newline_ok, _, _ = check_project_destination(fake_root, "abc\n")
    valid_ctrl_ok, _, _ = check_project_destination(fake_root, "THU-SU-THAT")
    if (not mau_ok) and (not mau_lower_ok) and (not mau_mixed_ok) and (not rel_ok) and (not newline_ok) and valid_ctrl_ok:
        print("OK bad-project-refused")
    else:
        print("FAIL bad-project-refused")
        all_passed = False

    # 17. expired-version-reminder
    exp_date = datetime.strptime(GRAPH_API_VERSION_EXPIRES, "%Y-%m-%d").date()
    day_after = exp_date + timedelta(days=1)
    day_before = exp_date - timedelta(days=1)
    rem_after = expiry_reminder(day_after, False)
    rem_after_user = expiry_reminder(day_after, True)
    rem_before = expiry_reminder(day_before, False)
    rem_after_lines = [l for l in rem_after.strip().splitlines() if l.strip()]
    if len(rem_after_lines) == 1 and rem_after_user == "" and rem_before == "":
        print("OK expired-version-reminder")
    else:
        print("FAIL expired-version-reminder")
        all_passed = False

    # 18. symlink-escape-refused
    outside_dir1 = os.path.join(test_logs_dir, "outside1")
    os.makedirs(outside_dir1, exist_ok=True)
    escape1_proj = os.path.join(fake_root, "CAC-DU-AN", "ESC1")
    os.makedirs(escape1_proj, exist_ok=True)
    dau_vao_symlink1 = os.path.join(escape1_proj, "DAU-VAO")
    if not os.path.exists(dau_vao_symlink1):
        os.symlink(outside_dir1, dau_vao_symlink1)

    esc1_exit = 0
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        try:
            run(opener=mock_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="ESC1", out=io.StringIO())
        except SystemExit as se:
            esc1_exit = se.code

    files_outside1 = os.listdir(outside_dir1)

    outside_dir2 = os.path.join(test_logs_dir, "outside2")
    os.makedirs(outside_dir2, exist_ok=True)
    escape2_proj_symlink = os.path.join(fake_root, "CAC-DU-AN", "ESC2")
    if not os.path.exists(escape2_proj_symlink):
        os.symlink(outside_dir2, escape2_proj_symlink)

    esc2_exit = 0
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        try:
            run(opener=mock_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="ESC2", out=io.StringIO())
        except SystemExit as se:
            esc2_exit = se.code

    files_outside2 = os.listdir(outside_dir2)

    if esc1_exit == 1 and len(files_outside1) == 0 and esc2_exit == 1 and len(files_outside2) == 0:
        print("OK symlink-escape-refused")
    else:
        print("FAIL symlink-escape-refused")
        all_passed = False

    # 19. nfd-name-masked
    name_map = {"Nguyễn Văn Mẫuthử": "ng-test-code"}
    nfd_given = unicodedata.normalize('NFD', "Mẫuthử")
    nfd_full = unicodedata.normalize('NFD', "Nguyễn Văn Mẫuthử")
    nfd_msg1, _ = mask_names(f"Tôi là {nfd_given} đây", name_map)
    nfd_msg2, _ = mask_names(f"Chào bạn {nfd_full}", name_map)
    nfd_name_map = {nfd_full: "ng-test-code"}
    nfd_msg3, _ = mask_names("Gửi Nguyễn Văn Mẫuthử", nfd_name_map)
    res_nfc1 = unicodedata.normalize('NFC', nfd_msg1)
    res_nfc2 = unicodedata.normalize('NFC', nfd_msg2)
    res_nfc3 = unicodedata.normalize('NFC', nfd_msg3)
    if "Mẫuthử" not in res_nfc1 and "Nguyễn Văn Mẫuthử" not in res_nfc2 and "Nguyễn Văn Mẫuthử" not in res_nfc3:
        print("OK nfd-name-masked")
    else:
        print("FAIL nfd-name-masked")
        all_passed = False

    # 20. case-insensitive-masked
    lower_out = full_output_text.lower()
    if not break_given_name:
        case_ok = ("mẫuthử" not in lower_out) and ("nguyễn văn mẫuthử" not in lower_out)
    else:
        case_ok = ("nguyễn văn mẫuthử" not in lower_out)
    if case_ok:
        print("OK case-insensitive-masked")
    else:
        print("FAIL case-insensitive-masked")
        all_passed = False

    # 21. ten-that-masked
    if "Lê Văn Mẫunhân" not in full_output_text and "ng-ten-that" in full_output_text:
        print("OK ten-that-masked")
    else:
        print("FAIL ten-that-masked")
        all_passed = False

    # 22. unknown-flag-refused
    flag1_exit = 0
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            parse_args(["--du-na", "X"])
    except SystemExit as se:
        flag1_exit = se.code

    flag2_exit = 0
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            parse_args(["--limit"])
    except SystemExit as se:
        flag2_exit = se.code

    if flag1_exit == 1 and flag2_exit == 1:
        print("OK unknown-flag-refused")
    else:
        print("FAIL unknown-flag-refused")
        all_passed = False

    # 23. token-shape-check (mở rộng với HTTPS:// viết hoa và chuỗi http không có ://)
    import warnings
    filters_before_save_token = list(warnings.filters)
    save_token_path = os.path.join(current_dir, "save_token.py")
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    spec = importlib.util.spec_from_file_location("save_token", save_token_path)
    if spec and spec.loader:
        save_token_mod = importlib.util.module_from_spec(spec)
        sys.modules["save_token"] = save_token_mod
        spec.loader.exec_module(save_token_mod)
        token_shape_func = getattr(save_token_mod, "token_shape_problem", None)
    else:
        token_shape_func = None

    c1 = ("E" + "A" + "A") + ("x" * 40)
    c2 = ("a" * 50) + "_-|.%=" + ("b" * 144)
    c3 = ("Z" * 15) + ("8" * 20)
    c4 = "http_prefix_without_url_scheme_" + ("z" * 30)

    acc_ok = (
        callable(token_shape_func)
        and token_shape_func(c1) == ""
        and token_shape_func(c2) == ""
        and token_shape_func(c3) == ""
        and token_shape_func(c4) == ""
    )

    r1 = ""
    m1 = "Chưa dán gì cả."
    r2 = ("a" * 15) + " " + ("b" * 15)
    m2 = "Chuỗi vừa dán có khoảng trắng hoặc xuống dòng ở giữa. Chép lại cho trọn một dòng."
    r3 = ("a" * 15) + "\n" + ("b" * 15)
    m3 = "Chuỗi vừa dán có khoảng trắng hoặc xuống dòng ở giữa. Chép lại cho trọn một dòng."
    r4 = "Nguyễn" + ("a" * 25)
    m4 = "Chuỗi vừa dán có ký tự lạ. Chép lại đúng chuỗi ở Graph API Explorer."
    r5 = "'" + ("x" * 32) + "'"
    m5 = "Bỏ dấu nháy quanh chuỗi rồi dán lại."
    r6 = "https://" + ("example.com/" * 3)
    r6_upper = "HTTPS://" + ("example.com/" * 3)
    m6 = "Đây là đường dẫn, không phải Page Token."
    r7 = "a" * 12
    m7 = "Chuỗi vừa dán quá ngắn, không giống Page Token."

    rej_ok = (
        callable(token_shape_func)
        and token_shape_func(r1) == m1
        and token_shape_func(r2) == m2
        and token_shape_func(r3) == m3
        and token_shape_func(r4) == m4
        and token_shape_func(r5) == m5
        and token_shape_func(r6) == m6
        and token_shape_func(r6_upper) == m6
        and token_shape_func(r7) == m7
    )

    if acc_ok and rej_ok:
        print("OK token-shape-check")
    else:
        print("FAIL token-shape-check")
        all_passed = False

    # 24. save-token-refuses-non-terminal
    fake_home = os.path.join(test_logs_dir, "fake-home")
    if os.path.exists(fake_home):
        shutil.rmtree(fake_home, ignore_errors=True)

    orig_stdin = sys.stdin
    orig_home = os.environ.get("HOME")
    save_token_exit = None
    save_token_out = io.StringIO()
    try:
        sys.stdin = io.StringIO("test_input\n")
        os.environ["HOME"] = fake_home
        with contextlib.redirect_stdout(save_token_out), contextlib.redirect_stderr(save_token_out):
            save_token_mod.main()
    except SystemExit as se:
        save_token_exit = se.code
    finally:
        sys.stdin = orig_stdin
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    term_refusal_msg = "Lệnh này chờ người chủ tự gõ chìa, không nhận chìa qua ống lệnh."
    st_refusal_ok = (save_token_exit == 1 and term_refusal_msg in save_token_out.getvalue())
    st_no_file_ok = not os.path.exists(fake_home)

    if st_refusal_ok and st_no_file_ok:
        print("OK save-token-refuses-non-terminal")
    else:
        print("FAIL save-token-refuses-non-terminal")
        all_passed = False

    # 25. served-version-notice
    mock_opener_v26 = MockOpener(fixture_dict, headers={"facebook-api-version": "v26.0"})
    out_v26 = io.StringIO()
    counts_v26 = run(
        opener=mock_opener_v26,
        token=fake_token,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        limit=15,
        api_version=GRAPH_API_VERSION,
        out=out_v26
    )

    mock_opener_no_hdr = MockOpener(fixture_dict, headers=None)
    out_no_hdr = io.StringIO()
    counts_no_hdr = run(
        opener=mock_opener_no_hdr,
        token=fake_token,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        limit=15,
        api_version=GRAPH_API_VERSION,
        out=out_no_hdr
    )

    mock_opener_same_hdr = MockOpener(fixture_dict, headers={"facebook-api-version": GRAPH_API_VERSION})
    out_same_hdr = io.StringIO()
    counts_same_hdr = run(
        opener=mock_opener_same_hdr,
        token=fake_token,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        limit=15,
        api_version=GRAPH_API_VERSION,
        out=out_same_hdr
    )

    v26_notice_lines = [l for l in out_v26.getvalue().splitlines() if "Meta đang phục vụ bằng" in l]
    no_hdr_notice_lines = [l for l in out_no_hdr.getvalue().splitlines() if "Meta đang phục vụ bằng" in l]
    same_hdr_notice_lines = [l for l in out_same_hdr.getvalue().splitlines() if "Meta đang phục vụ bằng" in l]

    v26_ok = (
        len(v26_notice_lines) == 1
        and "v26.0" in v26_notice_lines[0]
        and GRAPH_API_VERSION in v26_notice_lines[0]
        and counts_v26.get("served_version") == "v26.0"
    )
    no_hdr_ok = (len(no_hdr_notice_lines) == 0 and counts_no_hdr.get("served_version") == "")
    same_hdr_ok = (len(same_hdr_notice_lines) == 0 and counts_same_hdr.get("served_version") == GRAPH_API_VERSION)

    if v26_ok and no_hdr_ok and same_hdr_ok:
        print("OK served-version-notice")
    else:
        print("FAIL served-version-notice")
        all_passed = False

    # 26. encoded-pii-withheld
    # Bảy ca phải ra NHÃN CHE tại chỗ, phần câu ngoài chỗ che giữ nguyên; hai ca %40, &#64; vẫn bị bỏ nội dung; đối chứng mau@mien-gia.test
    test_26_input_messages = [
        "Liên hệ mau%40mien-gia.test",
        "Liên hệ mau&#64;mien-gia.test",
        "Liên hệ mau\u2060@mien-gia.test",
        "Gọi 090\u20600000000",
        "Gọi \uff10\uff19\uff10\uff10\uff10\uff10\uff10\uff10\uff10\uff10",
        "Gọi 090\u200b0000000",
        "Gọi 090\u00ad0000000",
        "Gọi " + "".join(c + "\uFE0F\u20E3" for c in "0900000000"),
        "Gọi 090\x070000000",
        "Liên hệ mau@mien-gia.test"
    ]
    class EncodedPiiOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_enc", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_enc_1"}]})
            elif "/t_enc_1?" in url:
                return MockResponse({
                    "messages": {
                        "data": [
                            {"id": f"m{idx+1}", "created_time": f"2026-10-06T10:0{idx}:00+0000", "from": {"id": "u1", "name": "User 1"}, "message": msg}
                            for idx, msg in enumerate(test_26_input_messages)
                        ]
                    }
                })
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    enc_out = io.StringIO()
    enc_counts = run(
        opener=EncodedPiiOpener(),
        token=fake_token,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        out=enc_out
    )
    enc_file = enc_counts.get("out_file", "")
    enc_rows = []
    if enc_file and os.path.exists(enc_file):
        with open(enc_file, "r", encoding="utf-8") as f:
            enc_rows = [json.loads(line) for line in f if line.strip()]

    enc_withheld_ok = (
        enc_counts.get("withheld") == 2
        and len(enc_rows) == 10
        and enc_rows[0].get("noi_dung") == WITHHELD_MSG
        and enc_rows[1].get("noi_dung") == WITHHELD_MSG
        and enc_rows[2].get("noi_dung") == "Liên hệ [EMAIL-ĐÃ-ẨN]"
        and enc_rows[3].get("noi_dung") == "Gọi [SĐT-ĐÃ-ẨN]"
        and enc_rows[4].get("noi_dung") == "Gọi [SĐT-ĐÃ-ẨN]"
        and enc_rows[5].get("noi_dung") == "Gọi [SĐT-ĐÃ-ẨN]"
        and enc_rows[6].get("noi_dung") == "Gọi [SĐT-ĐÃ-ẨN]"
        and enc_rows[7].get("noi_dung") == "Gọi [SĐT-ĐÃ-ẨN]"
        and enc_rows[8].get("noi_dung") == "Gọi [SĐT-ĐÃ-ẨN]"
        and enc_rows[9].get("noi_dung") == "Liên hệ [EMAIL-ĐÃ-ẨN]"
    )
    if enc_withheld_ok:
        print("OK encoded-pii-withheld")
    else:
        print("FAIL encoded-pii-withheld")
        all_passed = False

    # 27. time-field-shape
    class TimeShapeOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_time", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_time_1"}]})
            elif "/t_time_1?" in url:
                return MockResponse({
                    "messages": {
                        "data": [
                            {"id": "m1", "created_time": {"from": {"name": "Lộ Tên", "email": "mau@test.com"}}, "from": {"id": "u1", "name": "User"}, "message": "Tin 1"},
                            {"id": "m2", "created_time": 123456789, "from": {"id": "u1", "name": "User"}, "message": "Tin 2"},
                            {"id": "m3", "created_time": "2026-13-99 lạ hoắc", "from": {"id": "u1", "name": "User"}, "message": "Tin 3"},
                            {"id": "m4", "created_time": "2026-10-06T20:45:00+0000", "from": {"id": "u1", "name": "User"}, "message": "Tin 4"}
                        ]
                    }
                })
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    time_out = io.StringIO()
    time_counts = run(
        opener=TimeShapeOpener(),
        token=fake_token,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        out=time_out
    )
    time_file = time_counts.get("out_file", "")
    time_rows = []
    if time_file and os.path.exists(time_file):
        with open(time_file, "r", encoding="utf-8") as f:
            time_rows = [json.loads(line) for line in f if line.strip()]

    time_shape_ok = (
        len(time_rows) == 4
        and time_rows[0].get("thoi_gian") == ""
        and "Lộ Tên" not in json.dumps(time_rows[0])
        and time_rows[1].get("thoi_gian") == ""
        and time_rows[2].get("thoi_gian") == ""
        and time_rows[3].get("thoi_gian") == "2026-10-06T20:45:00+0000"
    )
    if time_shape_ok:
        print("OK time-field-shape")
    else:
        print("FAIL time-field-shape")
        all_passed = False

    # 28. bad-schema-conversation-skipped
    class BadSchemaOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_schema", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [
                    {"id": "t_good_1"},
                    {"id": "t_null_msg"},
                    {"id": "t_null_from"},
                    {"id": "t_200_error"},
                    {"id": "t_good_then_bad"},
                    {"id": "t_good_2"}
                ]})
            elif "/t_good_1?" in url:
                return MockResponse({"messages": {"data": [{"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": "Tin tot 1"}]}})
            elif "/t_null_msg?" in url:
                return MockResponse({"messages": None})
            elif "/t_null_from?" in url:
                return MockResponse({"messages": {"data": [{"id": "m2", "created_time": "2026-10-06T10:01:00+0000", "from": None, "message": "Tin hong"}]}})
            elif "/t_200_error?" in url:
                return MockResponse({"error": {"code": 100, "message": "Param error"}})
            elif "/t_good_then_bad?" in url:
                return MockResponse({
                    "messages": {
                        "data": [
                            {"id": "m_gtb_1", "created_time": "2026-10-06T10:01:30+0000", "from": {"id": "u1", "name": "U1"}, "message": "Tin tot dung truoc tin hong"},
                            {"id": "m_gtb_2", "created_time": "2026-10-06T10:01:40+0000", "from": None, "message": "Tin hong sau"}
                        ]
                    }
                })
            elif "/t_good_2?" in url:
                return MockResponse({"messages": {"data": [{"id": "m3", "created_time": "2026-10-06T10:02:00+0000", "from": {"id": "u2", "name": "U2"}, "message": "Tin tot 2"}]}})
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    schema_out = io.StringIO()
    schema_counts = run(
        opener=BadSchemaOpener(),
        token=fake_token,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        out=schema_out
    )
    schema_file = schema_counts.get("out_file", "")
    schema_rows = []
    if schema_file and os.path.exists(schema_file):
        with open(schema_file, "r", encoding="utf-8") as f:
            schema_rows = [json.loads(line) for line in f if line.strip()]

    schema_ok = (
        schema_counts.get("conversations") == 6
        and schema_counts.get("skipped") == 4
        and len(schema_rows) == 2
        and schema_rows[0].get("noi_dung") == "Tin tot 1"
        and schema_rows[1].get("noi_dung") == "Tin tot 2"
        and not any("Tin tot dung truoc tin hong" in r.get("noi_dung", "") for r in schema_rows)
    )
    if schema_ok:
        print("OK bad-schema-conversation-skipped")
    else:
        print("FAIL bad-schema-conversation-skipped")
        all_passed = False

    # 29. no-partial-file-left
    class InterruptOpener:
        def __init__(self):
            self.step = 0
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_int", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_int_1"}, {"id": "t_int_2"}]})
            elif "/t_int_1?" in url:
                return MockResponse({"messages": {"data": [{"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": "Tin 1"}]}})
            elif "/t_int_2?" in url:
                raise KeyboardInterrupt("Giả lập ngắt giữa chừng")
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    int_raised = False
    dest_path_check = os.path.join(fake_root, "CAC-DU-AN", "INT-TEST", "DAU-VAO", "tin-nhan-khach")
    try:
        run(
            opener=InterruptOpener(),
            token=fake_token,
            salt=fake_salt,
            root_dir=fake_root,
            du_an="INT-TEST",
            out=io.StringIO()
        )
    except KeyboardInterrupt:
        int_raised = True

    leftover_files = []
    if os.path.exists(dest_path_check):
        leftover_files = [f for f in os.listdir(dest_path_check) if f.startswith("hop-thu_") or f.endswith(".partial")]

    if int_raised and len(leftover_files) == 0:
        print("OK no-partial-file-left")
    else:
        print("FAIL no-partial-file-left")
        all_passed = False

    # 30. all-failed-exit-1
    class AllFailOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_fail", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_f1"}, {"id": "t_f2"}]})
            elif "/t_f1?" in url or "/t_f2?" in url:
                raise urllib.error.HTTPError(url, 500, "Error", {}, io.BytesIO(b'{"error":{"code":2,"message":"Fail"}}'))
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    all_fail_out = io.StringIO()
    all_fail_exit = 0
    dest_all_fail = os.path.join(fake_root, "CAC-DU-AN", "ALL-FAIL-TEST", "DAU-VAO", "tin-nhan-khach")
    try:
        run(
            opener=AllFailOpener(),
            token=fake_token,
            salt=fake_salt,
            root_dir=fake_root,
            du_an="ALL-FAIL-TEST",
            out=all_fail_out
        )
    except SystemExit as se:
        all_fail_exit = se.code

    fail_output = all_fail_out.getvalue()
    files_in_fail_dest = os.listdir(dest_all_fail) if os.path.exists(dest_all_fail) else []
    all_failed_ok = (
        all_fail_exit == 1
        and "Không đọc được hội thoại nào (2 hội thoại đều lỗi)" in fail_output
        and "Có 4 hội thoại không đọc được; các hội thoại còn lại đã ghi đủ." in schema_out.getvalue()
        and len(files_in_fail_dest) == 0
    )
    if all_failed_ok:
        print("OK all-failed-exit-1")
    else:
        print("FAIL all-failed-exit-1")
        all_passed = False

    # 31. token-in-message-scrubbed
    custom_dyn_key = "SEC_CUSTOM_" + secrets.token_hex(16)
    class TokenMsgOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_tok", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_tok_1"}]})
            elif "/t_tok_1?" in url:
                return MockResponse({
                    "messages": {
                        "data": [
                            {"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": f"Mã bảo mật 1: {fake_token} xin chớ để lộ"},
                            {"id": "m2", "created_time": "2026-10-06T10:01:00+0000", "from": {"id": "u1", "name": "U1"}, "message": f"Mã bảo mật 2: {custom_dyn_key} không có tiền tố"}
                        ]
                    }
                })
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    tok_msg_out = io.StringIO()
    tok_counts = run(
        opener=TokenMsgOpener(),
        token=custom_dyn_key,
        salt=fake_salt,
        root_dir=fake_root,
        du_an="THU-SU-THAT",
        out=tok_msg_out
    )
    tok_file = tok_counts.get("out_file", "")
    tok_file_content = open(tok_file, "r", encoding="utf-8").read() if os.path.exists(tok_file) else ""

    if fake_token not in tok_file_content and custom_dyn_key not in tok_file_content and "[ĐÃ-ẨN]" in tok_file_content:
        print("OK token-in-message-scrubbed")
    else:
        print("FAIL token-in-message-scrubbed")
        all_passed = False

    # 32. odd-ids-refused
    class OddPageOpener:
        def __init__(self):
            self.calls = []
        def open(self, req, timeout=None):
            self.calls.append(req.full_url)
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_id_odd?x=1", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_odd/bad"}]})
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    odd_p_opener = OddPageOpener()
    odd_p_out = io.StringIO()
    odd_p_exit = 0
    try:
        run(opener=odd_p_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="THU-SU-THAT", out=odd_p_out)
    except SystemExit as se:
        odd_p_exit = se.code

    page_id_refused = (odd_p_exit == 1 and len(odd_p_opener.calls) == 1 and "mã Trang lạ" in odd_p_out.getvalue())

    class OddConvOpener:
        def __init__(self):
            self.calls = []
        def open(self, req, timeout=None):
            self.calls.append(req.full_url)
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_clean", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [
                    {"id": "t_valid"},
                    {"id": "t_slash/bad"},
                    {"id": "."},
                    {"id": ".."},
                    {"id": "bad..dots"}
                ]})
            elif "/t_valid?" in url:
                return MockResponse({"messages": {"data": [{"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": "Hi"}]}})
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    odd_c_opener = OddConvOpener()
    odd_c_out = io.StringIO()
    odd_c_counts = run(opener=odd_c_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="THU-SU-THAT", out=odd_c_out)
    valid_content_ok = False
    odd_c_file = odd_c_counts.get("out_file", "")
    if odd_c_file and os.path.exists(odd_c_file):
        with open(odd_c_file, "r", encoding="utf-8") as f:
            lines_c = [json.loads(line) for line in f if line.strip()]
            if len(lines_c) == 1 and lines_c[0].get("noi_dung") == "Hi":
                valid_content_ok = True

    conv_id_skipped = (
        odd_c_counts.get("skipped") == 4
        and len(odd_c_opener.calls) == 3
        and not any("t_slash" in u for u in odd_c_opener.calls)
        and not any(u.endswith("/.") or u.endswith("/..") or "/.?fields=" in u or "/..?fields=" in u or "bad..dots" in u for u in odd_c_opener.calls)
        and any("t_valid" in u for u in odd_c_opener.calls)
        and valid_content_ok
    )

    if page_id_refused and conv_id_skipped:
        print("OK odd-ids-refused")
    else:
        print("FAIL odd-ids-refused")
        all_passed = False

    # 33. served-version-shape
    mock_opener_esc = MockOpener(fixture_dict, headers={"facebook-api-version": "\x1b[31mv26.0\x1b[0m"})
    out_esc = io.StringIO()
    counts_esc = run(opener=mock_opener_esc, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="THU-SU-THAT", out=out_esc)

    mock_opener_word = MockOpener(fixture_dict, headers={"facebook-api-version": "unstable-version"})
    out_word = io.StringIO()
    counts_word = run(opener=mock_opener_word, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="THU-SU-THAT", out=out_word)

    esc_ok = (
        counts_esc.get("served_version") == ""
        and "\x1b" not in out_esc.getvalue()
        and "Meta đang phục vụ bằng" not in out_esc.getvalue()
        and counts_word.get("served_version") == ""
        and "Meta đang phục vụ bằng" not in out_word.getvalue()
    )
    if esc_ok:
        print("OK served-version-shape")
    else:
        print("FAIL served-version-shape")
        all_passed = False

    # 34. gitignore-negation-refused
    neg_td = os.path.join(test_logs_dir, "neg-cases")
    os.makedirs(neg_td, exist_ok=True)

    rej_cases = [
        ("bracket-class", "/CAC-DU-AN/*\n!/C[A]C-DU-AN/x/\n"),
        ("lowercase-cda", "/CAC-DU-AN/*\n!/cac-du-an/x/\n"),
        ("backslash-esc", "/CAC-DU-AN/*\n!/C\\AC-DU-AN/x/\n"),
        ("unanchored", "/CAC-DU-AN/*\n!DU-AN-GIA/\n"),
        ("bom-negation", "\ufeff/CAC-DU-AN/*\n!/CAC-DU-AN/x/\n"),
        ("bom-neg-first", "\ufeff!/CAC-DU-AN/x/\n/CAC-DU-AN/*\n"),
        ("wildcard-prefix", "/CAC-DU-AN/*\n!/CA*-DU-AN/x/\n"),
        ("leading-space-mand", " /CAC-DU-AN/*\n"),
        ("trailing-tab-mand", "/CAC-DU-AN/*\t\n")
    ]
    all_rej_ok = True
    for cname, ccontent in rej_cases:
        cdir = os.path.join(neg_td, cname)
        os.makedirs(cdir, exist_ok=True)
        with open(os.path.join(cdir, ".gitignore"), "w", encoding="utf-8") as f:
            f.write(ccontent)
        ok_r, msg_r, _ = check_project_destination(cdir, "P1")
        if ok_r:
            all_rej_ok = False
            break

    # Ca CAC-DU-AN/.gitignore có dòng !
    cda_gi_dir = os.path.join(neg_td, "cda-gi")
    os.makedirs(os.path.join(cda_gi_dir, "CAC-DU-AN"), exist_ok=True)
    with open(os.path.join(cda_gi_dir, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("/CAC-DU-AN/*\n")
    with open(os.path.join(cda_gi_dir, "CAC-DU-AN", ".gitignore"), "w", encoding="utf-8") as f:
        f.write("!bad\n")
    ok_cdagi, msg_cdagi, _ = check_project_destination(cda_gi_dir, "P1")
    cda_gi_refused = (not ok_cdagi and "dòng phủ định" in msg_cdagi)

    # Đối chứng được nhận
    acc_cases = [
        ("gitkeep", "/CAC-DU-AN/*\n!/CLAUDE-MASTER/LUU-TRU/.gitkeep\n"),
        ("trailing-space-mand", "/CAC-DU-AN/*   \n"),
        ("crlf-format", "/CAC-DU-AN/*\r\n!/CLAUDE-MASTER/LUU-TRU/.gitkeep\r\n"),
        ("bom-mand-first", "\ufeff/CAC-DU-AN/*\n")
    ]
    all_acc_ok = True
    for cname, ccontent in acc_cases:
        cdir = os.path.join(neg_td, cname)
        os.makedirs(cdir, exist_ok=True)
        with open(os.path.join(cdir, ".gitignore"), "w", encoding="utf-8") as f:
            f.write(ccontent)
        ok_a, _, _ = check_project_destination(cdir, "P1")
        if not ok_a:
            all_acc_ok = False
            break

    ok_real, _, _ = check_project_destination(project_dir, "THU-SU-THAT")

    neg_refused = all_rej_ok and cda_gi_refused and all_acc_ok and ok_real
    if neg_refused:
        print("OK gitignore-negation-refused")
    else:
        print("FAIL gitignore-negation-refused")
        all_passed = False

    # 35. short-salt-refused
    class CountOpener:
        def __init__(self):
            self.count = 0
        def open(self, req, timeout=None):
            self.count += 1
            return mock_opener.open(req, timeout)

    count_opener = CountOpener()
    salt_15_out = io.StringIO()
    salt_15_exit = 0
    try:
        run(opener=count_opener, token=fake_token, salt=b"1" * 15, root_dir=fake_root, du_an="THU-SU-THAT", out=salt_15_out)
    except SystemExit as se:
        salt_15_exit = se.code

    salt_8_out = io.StringIO()
    salt_8_exit = 0
    try:
        run(opener=count_opener, token=fake_token, salt=b"12345678", root_dir=fake_root, du_an="THU-SU-THAT", out=salt_8_out)
    except SystemExit as se:
        salt_8_exit = se.code

    short_salt_file = os.path.join(test_logs_dir, "short-salt-15")
    with open(short_salt_file, "wb") as sf:
        sf.write(b"1" * 15)
    os.chmod(short_salt_file, 0o600)
    ls_short_out = io.StringIO()
    ls_short_exit = 0
    try:
        load_salt(short_salt_file, out=ls_short_out)
    except SystemExit as se:
        ls_short_exit = se.code

    exact_16_salt_file = os.path.join(test_logs_dir, "exact-16-salt")
    with open(exact_16_salt_file, "wb") as sf:
        sf.write(b"0123456789abcdef")
    os.chmod(exact_16_salt_file, 0o600)
    salt_16_val = load_salt(exact_16_salt_file, out=io.StringIO())

    loose_salt_file = os.path.join(test_logs_dir, "loose-salt")
    with open(loose_salt_file, "wb") as sf:
        sf.write(b"0123456789abcdef0123456789")
    os.chmod(loose_salt_file, 0o644)
    ls_loose_out = io.StringIO()
    ls_loose_exit = 0
    try:
        load_salt(loose_salt_file, out=ls_loose_out)
    except SystemExit as se:
        ls_loose_exit = se.code

    salt_16_run_out = io.StringIO()
    salt_16_run_exit = 0
    run_16_counts = {}
    try:
        run_16_counts = run(opener=mock_opener, token=fake_token, salt=b"0123456789abcdef", root_dir=fake_root, du_an="THU-SU-THAT", out=salt_16_run_out)
    except SystemExit as se:
        salt_16_run_exit = se.code
    except Exception:
        salt_16_run_exit = 99

    salt_ba_run_out = io.StringIO()
    salt_ba_run_exit = 0
    run_ba_counts = {}
    try:
        run_ba_counts = run(opener=mock_opener, token=fake_token, salt=bytearray(b"0123456789abcdef"), root_dir=fake_root, du_an="THU-SU-THAT", out=salt_ba_run_out)
    except SystemExit as se:
        salt_ba_run_exit = se.code
    except Exception:
        salt_ba_run_exit = 99

    # So sánh hash_id của 2 lượt run (bytes vs bytearray)
    run_hash_match = False
    f_16 = run_16_counts.get("out_file") if isinstance(run_16_counts, dict) else None
    f_ba = run_ba_counts.get("out_file") if isinstance(run_ba_counts, dict) else None
    if f_16 and f_ba and os.path.exists(f_16) and os.path.exists(f_ba):
        try:
            with open(f_16, "r", encoding="utf-8") as f1, open(f_ba, "r", encoding="utf-8") as f2:
                rows_16 = [json.loads(l) for l in f1 if l.strip()]
                rows_ba = [json.loads(l) for l in f2 if l.strip()]
            r1_ma = [r.get("ma_nguoi") for r in rows_16]
            r2_ma = [r.get("ma_nguoi") for r in rows_ba]
            r1_ht = [r.get("hoi_thoai") for r in rows_16]
            r2_ht = [r.get("hoi_thoai") for r in rows_ba]
            run_hash_match = (
                len(rows_16) > 0
                and len(rows_16) == len(rows_ba)
                and all(isinstance(x, str) and len(x) > 0 for x in r1_ma)
                and all(isinstance(x, str) and len(x) > 0 for x in r1_ht)
                and r1_ma == r2_ma
                and r1_ht == r2_ht
            )
        except Exception:
            run_hash_match = False

    # Thống nhất load_salt trả bytes, hash_id nhận bytes và bytearray, kết quả băm trùng nhau
    bytearray_ok = False
    try:
        salt_bytes = b"0123456789abcdef"
        salt_ba = bytearray(salt_bytes)
        h_bytes = hash_id(salt_bytes, "page_123", "user_456")
        h_ba = hash_id(salt_ba, "page_123", "user_456")
        bytearray_ok = (isinstance(salt_16_val, bytes) and h_bytes == h_ba and bool(h_bytes))
    except Exception:
        bytearray_ok = False

    salt_tests_ok = (
        salt_15_exit == 1 and "muối quá ngắn" in salt_15_out.getvalue()
        and count_opener.count == 0
        and salt_8_exit == 1 and "muối quá ngắn" in salt_8_out.getvalue()
        and ls_short_exit == 1 and "quá ngắn" in ls_short_out.getvalue()
        and salt_16_val == b"0123456789abcdef"
        and salt_16_run_exit == 0 and isinstance(run_16_counts, dict) and run_16_counts.get("conversations", 0) > 0
        and salt_ba_run_exit == 0 and isinstance(run_ba_counts, dict) and run_ba_counts.get("conversations", 0) > 0
        and run_hash_match
        and ls_loose_exit == 1 and "quyền lỏng" in ls_loose_out.getvalue()
        and bytearray_ok
    )
    if salt_tests_ok:
        print("OK short-salt-refused")
    else:
        print("FAIL short-salt-refused")
        all_passed = False

    # 36. name-variants-masked
    fake_name_map = {"Nguyễn Văn Hằngthử": "ng-test-hang", "Mẫuthử": "ng-test-mau", "Thành+": "ng-test-plus"}
    test_36_input_messages = [
        "Chào nguyen van hangthu nhé",
        "Chào hangthu nhé",
        "Chào mauthu nhé",
        "Nguyễn\u00a0Văn\u00a0Hằngthử oi",
        "Nguyễn  Văn  Hằngthử oi",
        "chào Hằng\u200bthử nhé",
        "gặp Thành+ xem",
        "giao hàngthử hôm nay"
    ]
    m1, _ = mask_names(test_36_input_messages[0], fake_name_map)
    m2, _ = mask_names(test_36_input_messages[1], fake_name_map)
    m3, _ = mask_names(test_36_input_messages[2], fake_name_map)
    m_nbsp, _ = mask_names(test_36_input_messages[3], fake_name_map)
    m_2space, _ = mask_names(test_36_input_messages[4], fake_name_map)
    m_zw_given, _ = mask_names(test_36_input_messages[5], fake_name_map)
    m_plus_name, _ = mask_names(test_36_input_messages[6], fake_name_map)
    m_accent_diff, _ = mask_names(test_36_input_messages[7], fake_name_map)

    names_variant_ok = (
        m1 == "Chào ng-test-hang nhé"
        and m2 == "Chào ng-test-hang nhé"
        and m3 == "Chào ng-test-mau nhé"
        and "Nguyễn" not in m_nbsp and "Hằngthử" not in m_nbsp
        and "Nguyễn" not in m_2space and "Hằngthử" not in m_2space
        and "Hằngthử" not in m_zw_given and "Hằng" not in m_zw_given
        and "Thành+" not in m_plus_name and "Thành" not in m_plus_name
        and "hàngthử" in m_accent_diff
    )
    if names_variant_ok:
        print("OK name-variants-masked")
    else:
        print("FAIL name-variants-masked")
        all_passed = False

    # 37. symlink-at-every-level-refused
    sym_outside = os.path.join(test_logs_dir, "sym-outside")
    os.makedirs(sym_outside, exist_ok=True)

    levels_ok = True
    # 4 tầng: CAC-DU-AN, du_an, DAU-VAO, tin-nhan-khach
    for lvl in ("CAC-DU-AN", "proj", "DAU-VAO", "tin-nhan-khach"):
        lvl_root = os.path.join(test_logs_dir, f"lvl-root-{lvl}")
        os.makedirs(lvl_root, exist_ok=True)
        with open(os.path.join(lvl_root, ".gitignore"), "w", encoding="utf-8") as f:
            f.write("/CAC-DU-AN/*\n")
        os.makedirs(os.path.join(lvl_root, "CLAUDE-MASTER"), exist_ok=True)

        if lvl == "CAC-DU-AN":
            os.symlink(sym_outside, os.path.join(lvl_root, "CAC-DU-AN"))
        elif lvl == "proj":
            os.makedirs(os.path.join(lvl_root, "CAC-DU-AN"), exist_ok=True)
            os.symlink(sym_outside, os.path.join(lvl_root, "CAC-DU-AN", "P1"))
        elif lvl == "DAU-VAO":
            os.makedirs(os.path.join(lvl_root, "CAC-DU-AN", "P1"), exist_ok=True)
            os.symlink(sym_outside, os.path.join(lvl_root, "CAC-DU-AN", "P1", "DAU-VAO"))
        elif lvl == "tin-nhan-khach":
            os.makedirs(os.path.join(lvl_root, "CAC-DU-AN", "P1", "DAU-VAO"), exist_ok=True)
            os.symlink(sym_outside, os.path.join(lvl_root, "CAC-DU-AN", "P1", "DAU-VAO", "tin-nhan-khach"))

        lvl_exit = 0
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            try:
                run(opener=mock_opener, token=fake_token, salt=fake_salt, root_dir=lvl_root, du_an="P1", out=io.StringIO())
            except SystemExit as se:
                lvl_exit = se.code

        if lvl_exit != 1 or len(os.listdir(sym_outside)) != 0:
            levels_ok = False
            break

    # Đổi giữa chừng tầng tin-nhan-khach
    swap_root = os.path.join(test_logs_dir, "swap-root")
    os.makedirs(swap_root, exist_ok=True)
    with open(os.path.join(swap_root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("/CAC-DU-AN/*\n")
    os.makedirs(os.path.join(swap_root, "CLAUDE-MASTER"), exist_ok=True)

    class MidSwapOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_swap", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_swap"}]})
            elif "/t_swap?" in url:
                target_tnk = os.path.join(swap_root, "CAC-DU-AN", "SWAP", "DAU-VAO", "tin-nhan-khach")
                if os.path.exists(target_tnk):
                    shutil.rmtree(target_tnk)
                os.makedirs(os.path.dirname(target_tnk), exist_ok=True)
                os.symlink(sym_outside, target_tnk)
                return MockResponse({"messages": {"data": [{"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": "Alo"}]}})
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    swap_exit = 0
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        try:
            run(opener=MidSwapOpener(), token=fake_token, salt=fake_salt, root_dir=swap_root, du_an="SWAP", out=io.StringIO())
        except SystemExit as se:
            swap_exit = se.code

    swap_tnk_ok = (swap_exit == 1 and len(os.listdir(sym_outside)) == 0)

    # Đổi giữa chừng tầng dự án (<dự án>)
    swap_proj_root = os.path.join(test_logs_dir, "swap-proj-root")
    os.makedirs(swap_proj_root, exist_ok=True)
    with open(os.path.join(swap_proj_root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("/CAC-DU-AN/*\n")
    os.makedirs(os.path.join(swap_proj_root, "CLAUDE-MASTER"), exist_ok=True)
    os.makedirs(os.path.join(swap_proj_root, "CAC-DU-AN"), exist_ok=True)

    class MidSwapProjOpener:
        def __init__(self):
            self.t_served = False
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_swap_proj", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_swap_proj"}]})
            elif "/t_swap_proj?" in url:
                self.t_served = True
                target_proj = os.path.join(swap_proj_root, "CAC-DU-AN", "SWAP_PROJ")
                if os.path.exists(target_proj):
                    shutil.rmtree(target_proj)
                os.symlink(sym_outside, target_proj)
                return MockResponse({"messages": {"data": [{"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": "Alo"}]}})
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    mid_proj_opener = MidSwapProjOpener()
    swap_proj_out = io.StringIO()
    swap_proj_exit = 0
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        try:
            run(opener=mid_proj_opener, token=fake_token, salt=fake_salt, root_dir=swap_proj_root, du_an="SWAP_PROJ", out=swap_proj_out)
        except SystemExit as se:
            swap_proj_exit = se.code

    swap_proj_ok = (
        swap_proj_exit == 1
        and os.path.islink(os.path.join(swap_proj_root, "CAC-DU-AN", "SWAP_PROJ"))
        and mid_proj_opener.t_served
        and "lối tắt" in swap_proj_out.getvalue()
        and len(os.listdir(sym_outside)) == 0
    )

    # Đổi giữa chừng tầng DAU-VAO
    swap_dv_root = os.path.join(test_logs_dir, "swap-dv-root")
    os.makedirs(swap_dv_root, exist_ok=True)
    with open(os.path.join(swap_dv_root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("/CAC-DU-AN/*\n")
    os.makedirs(os.path.join(swap_dv_root, "CLAUDE-MASTER"), exist_ok=True)
    os.makedirs(os.path.join(swap_dv_root, "CAC-DU-AN", "SWAP_DV"), exist_ok=True)

    class MidSwapDvOpener:
        def __init__(self):
            self.t_served = False
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_swap_dv", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_swap_dv"}]})
            elif "/t_swap_dv?" in url:
                self.t_served = True
                target_dv = os.path.join(swap_dv_root, "CAC-DU-AN", "SWAP_DV", "DAU-VAO")
                if os.path.exists(target_dv):
                    shutil.rmtree(target_dv)
                os.symlink(sym_outside, target_dv)
                return MockResponse({"messages": {"data": [{"id": "m1", "created_time": "2026-10-06T10:00:00+0000", "from": {"id": "u1", "name": "U1"}, "message": "Alo"}]}})
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    mid_dv_opener = MidSwapDvOpener()
    swap_dv_out = io.StringIO()
    swap_dv_exit = 0
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        try:
            run(opener=mid_dv_opener, token=fake_token, salt=fake_salt, root_dir=swap_dv_root, du_an="SWAP_DV", out=swap_dv_out)
        except SystemExit as se:
            swap_dv_exit = se.code

    swap_dv_ok = (
        swap_dv_exit == 1
        and os.path.islink(os.path.join(swap_dv_root, "CAC-DU-AN", "SWAP_DV", "DAU-VAO"))
        and mid_dv_opener.t_served
        and "lối tắt" in swap_dv_out.getvalue()
        and len(os.listdir(sym_outside)) == 0
    )

    if levels_ok and swap_tnk_ok and swap_proj_ok and swap_dv_ok:
        print("OK symlink-at-every-level-refused")
    else:
        print("FAIL symlink-at-every-level-refused")
        all_passed = False

    # 38. save-token-safe-import-and-dir
    import getpass
    filters_after = list(warnings.filters)
    filters_unchanged = (filters_before_save_token == filters_after)

    save_tok_dir_root = os.path.join(test_logs_dir, "st-dir-test")
    os.makedirs(save_tok_dir_root, exist_ok=True)
    outside_cfg_dir = os.path.join(test_logs_dir, "outside-cfg")
    os.makedirs(outside_cfg_dir, exist_ok=True)

    fake_st_home = os.path.join(save_tok_dir_root, "home")
    os.makedirs(fake_st_home, exist_ok=True)
    home_dot_config = os.path.join(fake_st_home, ".config")
    os.makedirs(home_dot_config, exist_ok=True)
    os.symlink(outside_cfg_dir, os.path.join(home_dot_config, "opc-business-harness"))

    orig_stdin = sys.stdin
    orig_home = os.environ.get("HOME")
    orig_getpass = getpass.getpass

    st_sym_exit = 0
    st_sym_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(st_sym_out), contextlib.redirect_stderr(st_sym_out):
            save_token_mod.main()
    except SystemExit as se:
        st_sym_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    st_sym_ok = (
        st_sym_exit == 1
        and "lối tắt" in st_sym_out.getvalue()
        and len(os.listdir(outside_cfg_dir)) == 0
    )

    # Ca muối cũ 8 byte
    fake_st_home2 = os.path.join(save_tok_dir_root, "home2")
    cfg2 = os.path.join(fake_st_home2, ".config", "opc-business-harness")
    os.makedirs(cfg2, exist_ok=True)
    with open(os.path.join(cfg2, "hash-salt"), "wb") as sf:
        sf.write(b"12345678")

    st_short_salt_exit = 0
    st_short_salt_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home2
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(st_short_salt_out), contextlib.redirect_stderr(st_short_salt_out):
            save_token_mod.main()
    except SystemExit as se:
        st_short_salt_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    token_created_in_cfg2 = os.path.exists(os.path.join(cfg2, "meta-page-token"))
    st_short_salt_ok = (
        st_short_salt_exit == 1
        and "quá ngắn" in st_short_salt_out.getvalue()
        and not token_created_in_cfg2
    )

    # Ca tệp muối cũ là lối tắt bị từ chối và chìa không được ghi
    fake_st_home_symsalt = os.path.join(save_tok_dir_root, "home-symsalt")
    cfg_symsalt = os.path.join(fake_st_home_symsalt, ".config", "opc-business-harness")
    os.makedirs(cfg_symsalt, exist_ok=True)
    outside_salt_target = os.path.join(outside_cfg_dir, "target-salt")
    with open(outside_salt_target, "wb") as f:
        f.write(b"1" * 32)
    os.symlink(outside_salt_target, os.path.join(cfg_symsalt, "hash-salt"))

    st_sym_salt_exit = 0
    st_sym_salt_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_symsalt
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(st_sym_salt_out), contextlib.redirect_stderr(st_sym_salt_out):
            save_token_mod.main()
    except SystemExit as se:
        st_sym_salt_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    sym_salt_ok = (
        st_sym_salt_exit == 1
        and "Tệp muối đang là lối tắt; không dùng." in st_sym_salt_out.getvalue()
        and not os.path.exists(os.path.join(cfg_symsalt, "meta-page-token"))
    )

    # Đường ghi thành công trong HOME giả với chuỗi sinh lúc chạy: thư mục 700, hai tệp 600, muối 32 byte, lưu lần hai giữ nguyên muối
    fake_st_home_good = os.path.join(save_tok_dir_root, "home-good")
    cfg_good = os.path.join(fake_st_home_good, ".config", "opc-business-harness")
    dyn_tok_1 = "EAA" + secrets.token_hex(20)
    dyn_tok_2 = "EAA" + secrets.token_hex(22)

    st_good1_exit = 0
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_good
        getpass.getpass = lambda prompt="": dyn_tok_1
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            save_token_mod.main()
    except SystemExit as se:
        st_good1_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    tok_f_good = os.path.join(cfg_good, "meta-page-token")
    salt_f_good = os.path.join(cfg_good, "hash-salt")

    cfg_mode = os.stat(cfg_good).st_mode & 0o777 if os.path.exists(cfg_good) else 0
    tok_mode = os.stat(tok_f_good).st_mode & 0o777 if os.path.exists(tok_f_good) else 0
    salt_mode = os.stat(salt_f_good).st_mode & 0o777 if os.path.exists(salt_f_good) else 0

    read_tok1 = open(tok_f_good, "r", encoding="utf-8").read() if os.path.exists(tok_f_good) else ""
    read_salt1 = open(salt_f_good, "rb").read() if os.path.exists(salt_f_good) else b""

    # Lưu lần hai
    st_good2_exit = 0
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_good
        getpass.getpass = lambda prompt="": dyn_tok_2
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            save_token_mod.main()
    except SystemExit as se:
        st_good2_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    read_tok2 = open(tok_f_good, "r", encoding="utf-8").read() if os.path.exists(tok_f_good) else ""
    read_salt2 = open(salt_f_good, "rb").read() if os.path.exists(salt_f_good) else b""

    st_good_ok = (
        st_good1_exit == 0
        and st_good2_exit == 0
        and cfg_mode == 0o700
        and tok_mode == 0o600
        and salt_mode == 0o600
        and read_tok1 == dyn_tok_1
        and len(read_salt1) == 32
        and read_tok2 == dyn_tok_2
        and read_salt1 == read_salt2
    )

    # Ca muối cũ quyền 644 => thành 600, nội dung giữ nguyên
    fake_st_home_644 = os.path.join(save_tok_dir_root, "home-644")
    cfg_644 = os.path.join(fake_st_home_644, ".config", "opc-business-harness")
    os.makedirs(cfg_644, exist_ok=True)
    orig_salt_644_content = b"k" * 32
    salt_644_file = os.path.join(cfg_644, "hash-salt")
    with open(salt_644_file, "wb") as sf:
        sf.write(orig_salt_644_content)
    os.chmod(salt_644_file, 0o644)

    st_644_exit = 0
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_644
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            save_token_mod.main()
    except SystemExit as se:
        st_644_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    salt_644_mode = os.stat(salt_644_file).st_mode & 0o777
    salt_644_ok = (
        st_644_exit == 0
        and salt_644_mode == 0o600
        and open(salt_644_file, "rb").read() == orig_salt_644_content
    )

    # Ca chìa cũ là lối tắt bị từ chối, không có gì được ghi
    fake_st_home_symtok = os.path.join(save_tok_dir_root, "home-symtok")
    cfg_symtok = os.path.join(fake_st_home_symtok, ".config", "opc-business-harness")
    os.makedirs(cfg_symtok, exist_ok=True)
    outside_tok_target = os.path.join(outside_cfg_dir, "target-tok")
    with open(outside_tok_target, "w", encoding="utf-8") as f:
        f.write("outside token content")
    os.symlink(outside_tok_target, os.path.join(cfg_symtok, "meta-page-token"))

    st_sym_tok_exit = 0
    st_sym_tok_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_symtok
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(st_sym_tok_out), contextlib.redirect_stderr(st_sym_tok_out):
            save_token_mod.main()
    except SystemExit as se:
        st_sym_tok_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    sym_tok_ok = (
        st_sym_tok_exit == 1
        and "Tệp chìa đang là lối tắt; không dùng." in st_sym_tok_out.getvalue()
        and open(outside_tok_target, "r", encoding="utf-8").read() == "outside token content"
        and not os.path.exists(os.path.join(cfg_symtok, "hash-salt"))
    )

    # Ca .config là lối tắt được nhận
    fake_st_home_symconfig = os.path.join(save_tok_dir_root, "home-symconfig")
    os.makedirs(fake_st_home_symconfig, exist_ok=True)
    outside_dot_config = os.path.join(save_tok_dir_root, "outside-dot-config")
    os.makedirs(outside_dot_config, exist_ok=True)
    os.symlink(outside_dot_config, os.path.join(fake_st_home_symconfig, ".config"))

    st_symcfg_exit = 0
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_symconfig
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            save_token_mod.main()
    except SystemExit as se:
        st_symcfg_exit = se.code
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    sym_cfg_ok = (
        st_symcfg_exit == 0
        and os.path.exists(os.path.join(outside_dot_config, "opc-business-harness", "meta-page-token"))
        and os.path.exists(os.path.join(outside_dot_config, "opc-business-harness", "hash-salt"))
    )

    # Ca muối đã do «lượt khác» tạo ngay trước lúc công bố => muối đó được giữ, lượt này vẫn báo thành công, không sót tệp tạm
    fake_st_home_race = os.path.join(save_tok_dir_root, "home-race")
    cfg_race = os.path.join(fake_st_home_race, ".config", "opc-business-harness")
    os.makedirs(cfg_race, exist_ok=True)
    race_salt_target = os.path.join(cfg_race, "hash-salt")

    orig_save_link = os.link
    other_runner_salt = b"other_salt_winner_1234567890abcd"
    def race_link(src, dst, *args, **kwargs):
        if dst == race_salt_target:
            with open(race_salt_target, "wb") as f:
                f.write(other_runner_salt)
            os.chmod(race_salt_target, 0o600)
            raise FileExistsError("Simulated race condition in salt creation")
        return orig_save_link(src, dst, *args, **kwargs)

    st_race_exit = 0
    try:
        os.link = race_link
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_race
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            save_token_mod.main()
    except SystemExit as se:
        st_race_exit = se.code
    finally:
        os.link = orig_save_link
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    remaining_tmps = [f for f in os.listdir(cfg_race) if f.startswith("hash-salt.tmp")]
    race_salt_ok = (
        st_race_exit == 0
        and open(race_salt_target, "rb").read() == other_runner_salt
        and len(remaining_tmps) == 0
    )

    # Ca đặt FIFO đúng chỗ tệp muối trong HOME giả: từ chối tức thì không treo (trong luồng phụ <= 5s)
    fake_st_home_fifo = os.path.join(save_tok_dir_root, "home-fifo")
    cfg_fifo = os.path.join(fake_st_home_fifo, ".config", "opc-business-harness")
    os.makedirs(cfg_fifo, exist_ok=True)
    fifo_path = os.path.join(cfg_fifo, "hash-salt")
    try:
        os.mkfifo(fifo_path, 0o600)
    except OSError:
        pass

    fifo_exit = None
    fifo_out = io.StringIO()
    def run_fifo_test():
        nonlocal fifo_exit
        try:
            save_token_mod.main()
        except SystemExit as se:
            fifo_exit = se.code
        except Exception:
            fifo_exit = 99

    import threading
    orig_s = sys.stdin
    orig_h = os.environ.get("HOME")
    orig_gp = getpass.getpass
    orig_out = sys.stdout
    orig_err = sys.stderr

    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_fifo
        getpass.getpass = lambda prompt="": fake_token
        sys.stdout = fifo_out
        sys.stderr = fifo_out

        t_fifo = threading.Thread(target=run_fifo_test, daemon=True)
        t_fifo.start()
        t_fifo.join(timeout=5.0)
        fifo_hung = t_fifo.is_alive()
    finally:
        sys.stdout = orig_out
        sys.stderr = orig_err
        sys.stdin = orig_s
        getpass.getpass = orig_gp
        if orig_h is not None:
            os.environ["HOME"] = orig_h
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    fifo_salt_ok = (
        not fifo_hung
        and fifo_exit == 1
        and not os.path.exists(os.path.join(cfg_fifo, "meta-page-token"))
        and fake_token not in fifo_out.getvalue()
    )

    if (filters_unchanged and st_sym_ok and st_short_salt_ok and sym_salt_ok and st_good_ok
            and salt_644_ok and sym_tok_ok and sym_cfg_ok and race_salt_ok and fifo_salt_ok):
        print("OK save-token-safe-import-and-dir")
    else:
        print("FAIL save-token-safe-import-and-dir")
        all_passed = False

    # 40. list-step-error-refused
    class ListStepOpener:
        def __init__(self, conv_resp):
            self.conv_resp = conv_resp
            self.calls = 0
        def open(self, req, timeout=None):
            self.calls += 1
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_list_test", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse(self.conv_resp)
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    dest_list_test = os.path.join(fake_root, "CAC-DU-AN", "LIST-TEST", "DAU-VAO", "tin-nhan-khach")
    if os.path.exists(dest_list_test):
        shutil.rmtree(dest_list_test)

    # 4 ca lỗi (3 ca cũ + 1 ca vừa có data là danh sách vừa có khoá error)
    err_cases = [
        {"error": {"code": 190, "message": "Fake err"}},
        {"data": None},
        [{"id": "t1"}],
        {"data": [{"id": "t1"}], "error": {"code": 190, "message": "Both data and error"}}
    ]
    all_list_err_ok = True
    for ec in err_cases:
        l_opener = ListStepOpener(ec)
        l_out = io.StringIO()
        l_exit = 0
        try:
            run(opener=l_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="LIST-TEST", out=l_out)
        except SystemExit as se:
            l_exit = se.code
        files_l = os.listdir(dest_list_test) if os.path.exists(dest_list_test) else []
        if (l_exit != 1 or "dữ liệu lạ ở bước lấy danh sách hội thoại" not in l_out.getvalue()
                or len(files_l) != 0 or l_opener.calls != 2):
            all_list_err_ok = False
            break

    # Ca rỗng {"data": []}
    empty_opener = ListStepOpener({"data": []})
    empty_out = io.StringIO()
    empty_res = run(opener=empty_opener, token=fake_token, salt=fake_salt, root_dir=fake_root, du_an="LIST-TEST", out=empty_out)
    files_empty = os.listdir(dest_list_test) if os.path.exists(dest_list_test) else []
    empty_ok = (
        empty_res.get("conversations") == 0
        and "Không thấy hội thoại nào." in empty_out.getvalue()
        and len(files_empty) == 0
        and empty_opener.calls == 2
    )

    if all_list_err_ok and empty_ok:
        print("OK list-step-error-refused")
    else:
        print("FAIL list-step-error-refused")
        all_passed = False

    # 41. unique-temp-and-no-overwrite
    t41_passed = False
    try:
        dest_t41 = os.path.join(fake_root, "CAC-DU-AN", "T41-TEST", "DAU-VAO", "tin-nhan-khach")
        os.makedirs(dest_t41, exist_ok=True)

        # Tệp tạm của lượt khác mang đúng tên dùng chung kiểu cũ .hop-thu_<giờ>.partial cho giây hiện tại và 2 giây kế
        now_t41 = datetime.now()
        old_partials = {}
        for offset_sec in (0, 1, 2):
            t_str = (now_t41 + timedelta(seconds=offset_sec)).strftime("%Y%m%d-%H%M%S")
            fn = os.path.join(dest_t41, f".hop-thu_{t_str}.partial")
            c_text = f"old partial content {offset_sec}"
            with open(fn, "w", encoding="utf-8") as f:
                f.write(c_text)
            old_partials[fn] = c_text

        orig_t41_link = os.link
        captured_tmps = []
        inject_race = False
        injected_first_dst = None
        preempted_content = json.dumps({"hoi_thoai": "h_chen_giua", "thoi_gian": "", "ai_noi": "khach", "ma_nguoi": "m_1", "noi_dung": "tin chen giua"}) + "\n"

        def t41_link(src, dst, *args, **kwargs):
            captured_tmps.append(src)
            nonlocal inject_race, injected_first_dst
            if inject_race and injected_first_dst is None:
                injected_first_dst = dst
                dst_dir_fd = kwargs.get("dst_dir_fd")
                if dst_dir_fd is not None:
                    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=dst_dir_fd)
                    with os.fdopen(fd, "w", encoding="utf-8") as pf:
                        pf.write(preempted_content)
            return orig_t41_link(src, dst, *args, **kwargs)

        res_r1 = None
        res_r2 = None
        try:
            os.link = t41_link

            # Lượt 1
            inject_race = False
            os.makedirs(os.path.join(fake_root, "CAC-DU-AN", "T41-RUN1", "DAU-VAO", "tin-nhan-khach"), exist_ok=True)
            res_r1 = run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T41-RUN1",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=io.StringIO()
            )

            # Lượt 2: chen giữa
            inject_race = True
            res_r2 = run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T41-TEST",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=io.StringIO()
            )
        finally:
            os.link = orig_t41_link

        tmp1 = captured_tmps[0] if len(captured_tmps) > 0 else ""
        tmp2 = captured_tmps[1] if len(captured_tmps) > 1 else ""

        pattern_tmp = r"^\.hop-thu_\d{8}-\d{6}_\d+_[0-9a-f]{8}\.partial$"
        tmps_valid = (
            bool(re.match(pattern_tmp, tmp1))
            and bool(re.match(pattern_tmp, tmp2))
            and (tmp1 != tmp2)
        )

        r2_out_file = res_r2.get("out_file", "") if res_r2 else ""
        r2_suffix_ok = bool(re.search(r"_\d+\.jsonl$", r2_out_file)) and os.path.exists(r2_out_file)
        preempted_file_path = os.path.join(dest_t41, injected_first_dst) if injected_first_dst else ""
        preempted_intact = (
            os.path.exists(preempted_file_path)
            and open(preempted_file_path, "r", encoding="utf-8").read() == preempted_content
            and preempted_file_path != r2_out_file
        )

        old_partials_intact = all(
            os.path.exists(fn) and open(fn, "r", encoding="utf-8").read() == c
            for fn, c in old_partials.items()
        )

        remaining_partials = [
            f for f in os.listdir(dest_t41)
            if f.startswith(".hop-thu_") and os.path.join(dest_t41, f) not in old_partials
        ]

        if tmps_valid and r2_suffix_ok and preempted_intact and old_partials_intact and len(remaining_partials) == 0:
            t41_passed = True
    except (SystemExit, Exception):
        t41_passed = False

    if t41_passed:
        print("OK unique-temp-and-no-overwrite")
    else:
        print("FAIL unique-temp-and-no-overwrite")
        all_passed = False

    # 42. key-and-salt-not-through-symlink
    sym_test_dir = os.path.join(test_logs_dir, "sym-key-salt-test")
    os.makedirs(sym_test_dir, exist_ok=True)

    good_tok_file = os.path.join(sym_test_dir, "good-token")
    with open(good_tok_file, "w", encoding="utf-8") as f:
        f.write(fake_token)
    os.chmod(good_tok_file, 0o600)

    sym_tok_file = os.path.join(sym_test_dir, "sym-token")
    os.symlink(good_tok_file, sym_tok_file)

    tok_sym_out = io.StringIO()
    tok_sym_exit = 0
    try:
        load_token(sym_tok_file, out=tok_sym_out)
    except SystemExit as se:
        tok_sym_exit = se.code

    tok_good_val = load_token(good_tok_file, out=io.StringIO())

    good_salt_file = os.path.join(sym_test_dir, "good-salt")
    with open(good_salt_file, "wb") as f:
        f.write(fake_salt)
    os.chmod(good_salt_file, 0o600)

    sym_salt_file = os.path.join(sym_test_dir, "sym-salt")
    os.symlink(good_salt_file, sym_salt_file)

    salt_sym_out = io.StringIO()
    salt_sym_exit = 0
    try:
        load_salt(sym_salt_file, out=salt_sym_out)
    except SystemExit as se:
        salt_sym_exit = se.code

    salt_good_val = load_salt(good_salt_file, out=io.StringIO())

    key_sym_ok = (
        tok_sym_exit == 1
        and "Tệp chìa đang là lối tắt; bộ đọc không đọc qua lối tắt." in tok_sym_out.getvalue()
        and tok_good_val == fake_token
    )
    salt_sym_ok = (
        salt_sym_exit == 1
        and "Tệp muối đang là lối tắt; bộ đọc không đọc qua lối tắt." in salt_sym_out.getvalue()
        and salt_good_val == fake_salt
    )

    if key_sym_ok and salt_sym_ok:
        print("OK key-and-salt-not-through-symlink")
    else:
        print("FAIL key-and-salt-not-through-symlink")
        all_passed = False

    # 43. last-scan-catches-late-pii
    class SingleMsgOpener:
        def open(self, req, timeout=None):
            url = req.full_url
            if "/me?" in url:
                return MockResponse({"id": "page_p43", "category": "Business"})
            elif "/conversations?" in url:
                return MockResponse({"data": [{"id": "t_p43_1"}]})
            elif "/t_p43_1?" in url:
                return MockResponse({
                    "id": "t_p43_1",
                    "participants": {"data": [{"id": "page_p43"}, {"id": "c_43", "name": "Khach"}]},
                    "messages": {"data": [{
                        "id": "m_43",
                        "created_time": "2026-10-06T10:00:00+0000",
                        "from": {"id": "c_43"},
                        "message": "Xin chao"
                    }]}
                })
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{}'))

    orig_mask_names = mask_names
    orig_scrub = scrub
    p43_phone_ok = False
    p43_email_ok = False

    try:
        # Ca 1: mask_names trả về câu có SĐT giả
        mask_names = lambda text, name_to_code, break_given_name=False: ("gọi 0901234567", 0)
        res43_1 = run(
            opener=SingleMsgOpener(),
            token=fake_token,
            salt=fake_salt,
            root_dir=fake_root,
            du_an="P43-PHONE",
            limit=15,
            api_version=GRAPH_API_VERSION,
            out=io.StringIO()
        )
        out1_file = res43_1.get("out_file", "")
        if res43_1.get("withheld") == 1 and os.path.exists(out1_file):
            with open(out1_file, "r", encoding="utf-8") as f:
                line_data = json.loads(f.readline())
                if line_data.get("noi_dung") == WITHHELD_MSG:
                    p43_phone_ok = True

        # Ca 2: scrub trả về câu có email giả
        mask_names = orig_mask_names
        scrub = lambda text, token="": "liên hệ mau@mien-gia.test"
        res43_2 = run(
            opener=SingleMsgOpener(),
            token=fake_token,
            salt=fake_salt,
            root_dir=fake_root,
            du_an="P43-EMAIL",
            limit=15,
            api_version=GRAPH_API_VERSION,
            out=io.StringIO()
        )
        out2_file = res43_2.get("out_file", "")
        if res43_2.get("withheld") == 1 and os.path.exists(out2_file):
            with open(out2_file, "r", encoding="utf-8") as f:
                line_data = json.loads(f.readline())
                if line_data.get("noi_dung") == WITHHELD_MSG:
                    p43_email_ok = True
    finally:
        mask_names = orig_mask_names
        scrub = orig_scrub

    if p43_phone_ok and p43_email_ok:
        print("OK last-scan-catches-late-pii")
    else:
        print("FAIL last-scan-catches-late-pii")
        all_passed = False

    # 44. ignore-file-read-like-git
    dest_t44_root = os.path.join(test_logs_dir, "t44-test")
    os.makedirs(os.path.join(dest_t44_root, "CAC-DU-AN", "DAU-VAO"), exist_ok=True)
    t44_gi_root = os.path.join(dest_t44_root, ".gitignore")
    t44_gi_cda = os.path.join(dest_t44_root, "CAC-DU-AN", ".gitignore")

    # 4 ca từ chối
    # 1. /CAC-DU-AN/* nối \r đứng một mình rồi tới một dòng ghi chú
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\r# note\n")
    if os.path.exists(t44_gi_cda):
        os.remove(t44_gi_cda)
    ok_r1, msg_r1, _ = check_project_destination(dest_t44_root, "PROJ")

    # 2. tệp chỉ dùng \r làm ngắt dòng
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\r!/CAC-DU-AN/test/\r")
    ok_r2, msg_r2, _ = check_project_destination(dest_t44_root, "PROJ")

    # 3. tệp lồng có dòng phủ định kèm một byte không hợp lệ UTF-8
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\n")
    with open(t44_gi_cda, "wb") as f:
        f.write(b"!/CAC-DU-AN/\xff\n")
    ok_r3, msg_r3, _ = check_project_destination(dest_t44_root, "PROJ")

    # 4. tệp gốc có một byte không hợp lệ UTF-8
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\n\xff")
    if os.path.exists(t44_gi_cda):
        os.remove(t44_gi_cda)
    ok_r4, msg_r4, _ = check_project_destination(dest_t44_root, "PROJ")

    # 5. /CAC-DU-AN/*\r\r\n (mẫu còn \r ở đuôi nên không khớp)
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\r\r\n")
    if os.path.exists(t44_gi_cda):
        os.remove(t44_gi_cda)
    ok_r5, msg_r5, _ = check_project_destination(dest_t44_root, "PROJ")

    # 6. tệp có byte NUL
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\n\x00")
    ok_r6, msg_r6, _ = check_project_destination(dest_t44_root, "PROJ")

    # 6b. tệp lồng CAC-DU-AN/.gitignore có byte NUL
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\n")
    with open(t44_gi_cda, "wb") as f:
        f.write(b"*\n\x00")
    ok_r6b, msg_r6b, _ = check_project_destination(dest_t44_root, "PROJ")
    if os.path.exists(t44_gi_cda):
        os.remove(t44_gi_cda)

    # 7. tệp chỉ có BOM (0 mẫu)
    with open(t44_gi_root, "wb") as f:
        f.write(b"\xef\xbb\xbf")
    ok_r7, msg_r7, _ = check_project_destination(dest_t44_root, "PROJ")

    # 8. tệp rỗng
    with open(t44_gi_root, "wb") as f:
        f.write(b"")
    ok_r8, msg_r8, _ = check_project_destination(dest_t44_root, "PROJ")

    # 9. lỗi mở tệp do quyền 000 (câu lỗi nêu đường tệp)
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\n")
    os.chmod(t44_gi_root, 0o000)
    ok_r9, msg_r9, _ = check_project_destination(dest_t44_root, "PROJ")
    os.chmod(t44_gi_root, 0o644)

    refused_ok = (
        (not ok_r1) and "Thư mục CAC-DU-AN chưa được git bỏ qua" in msg_r1
        and (not ok_r2) and "Thư mục CAC-DU-AN chưa được git bỏ qua" in msg_r2
        and (not ok_r3) and "Không đọc được tệp CAC-DU-AN/.gitignore" in msg_r3
        and (not ok_r4) and "Lỗi đọc .gitignore" in msg_r4
        and (not ok_r5) and "Thư mục CAC-DU-AN chưa được git bỏ qua" in msg_r5
        and (not ok_r6) and "Lỗi đọc .gitignore" in msg_r6 and "ValueError" in msg_r6
        and (not ok_r6b) and "Không đọc được tệp CAC-DU-AN/.gitignore" in msg_r6b and "ValueError" in msg_r6b
        and (not ok_r7) and "Thư mục CAC-DU-AN chưa được git bỏ qua" in msg_r7
        and (not ok_r8) and "Thư mục CAC-DU-AN chưa được git bỏ qua" in msg_r8
        and (not ok_r9) and "Lỗi đọc .gitignore" in msg_r9 and t44_gi_root in msg_r9
    )

    # 3 ca được nhận
    # 1. tệp dùng \r\n
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\r\n")
    if os.path.exists(t44_gi_cda):
        os.remove(t44_gi_cda)
    ok_a1, _, _ = check_project_destination(dest_t44_root, "PROJ")

    # 2. tệp không có ký tự xuống dòng ở cuối
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*")
    ok_a2, _, _ = check_project_destination(dest_t44_root, "PROJ")

    # 3. tệp lồng chỉ có mẫu thường
    with open(t44_gi_root, "wb") as f:
        f.write(b"/CAC-DU-AN/*\n")
    with open(t44_gi_cda, "wb") as f:
        f.write(b"*.tmp\n")
    ok_a3, _, _ = check_project_destination(dest_t44_root, "PROJ")

    accepted_ok = (ok_a1 and ok_a2 and ok_a3)

    if refused_ok and accepted_ok:
        print("OK ignore-file-read-like-git")
    else:
        print("FAIL ignore-file-read-like-git")
        all_passed = False

    # 39. final-content-has-no-detectable-pii
    all_jsonl_rows = []
    read_json_err = False
    for root_dir_w, _, files_w in os.walk(test_logs_dir):
        for fw in files_w:
            if fw.endswith(".jsonl"):
                fpath = os.path.join(root_dir_w, fw)
                try:
                    with open(fpath, "r", encoding="utf-8") as jf:
                        for jline in jf:
                            if jline.strip():
                                all_jsonl_rows.append(json.loads(jline))
                except Exception:
                    read_json_err = True
                    break

    final_pii_clean = (not read_json_err) and (len(all_jsonl_rows) > 0)
    nested_catches_pii = False
    nested_clean_passes = False
    if final_pii_clean:
        def extract_strings(obj):
            if isinstance(obj, str):
                yield obj
            elif isinstance(obj, dict):
                for v in obj.values():
                    yield from extract_strings(v)
            elif isinstance(obj, (list, tuple)):
                for item in obj:
                    yield from extract_strings(item)

        def scan_row_pii(row_obj):
            for s in extract_strings(row_obj):
                has_p, _ = pii_patterns.scan_pii(s)
                if has_p:
                    return True
            return False

        # Ca kiểm tra đối chứng: bản ghi giả có SĐT giả nằm trong trường lồng không phải noi_dung
        nested_pii_row = {
            "id": "msg_001",
            "noi_dung": "Tin nhan binh thuong khong co so",
            "meta": {"ghi_chu": "Lien he sdt 0912 345 678 nhe"}
        }
        nested_list_pii_row = {
            "id": "msg_003",
            "noi_dung": "Tin nhan binh thuong khong co so",
            "ds": [{"x": "0912 345 678"}]
        }
        nested_clean_row = {
            "id": "msg_002",
            "noi_dung": "Tin nhan sach",
            "meta": {"ghi_chu": "Moi thong tin da che [SDT-1]"}
        }

        nested_catches_pii = (
            scan_row_pii(nested_pii_row) is True
            and scan_row_pii(nested_list_pii_row) is True
        )
        nested_clean_passes = (scan_row_pii(nested_clean_row) is False)

        for r in all_jsonl_rows:
            if scan_row_pii(r):
                final_pii_clean = False
                break

    # Kiểm tra normalize_text(normalize_text(x)) == normalize_text(x) trên các tin đầu vào của phép 26 và 36
    norm_idempotent = True
    combined_inputs = test_26_input_messages + test_36_input_messages
    for raw_inp in combined_inputs:
        n1 = normalize_text(raw_inp)
        n2 = normalize_text(n1)
        if n1 != n2:
            norm_idempotent = False
            break

    if final_pii_clean and norm_idempotent and nested_catches_pii and nested_clean_passes:
        print("OK final-content-has-no-detectable-pii")
    else:
        print("FAIL final-content-has-no-detectable-pii")
        all_passed = False

    # 45. post-publish-error-handled
    dest_t45 = os.path.join(fake_root, "CAC-DU-AN", "T45-TEST", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t45, exist_ok=True)
    t45_out = io.StringIO()
    t45_exit = None
    partial_ino_45 = None
    partial_dev_45 = None

    orig_unlink_45 = os.unlink
    def injected_unlink(path, *args, **kwargs):
        nonlocal partial_ino_45, partial_dev_45
        base_n = os.path.basename(path) if isinstance(path, str) else ""
        if base_n.startswith(".hop-thu_") and base_n.endswith(".partial"):
            try:
                st_p = os.stat(os.path.join(dest_t45, base_n))
                partial_ino_45 = st_p.st_ino
                partial_dev_45 = st_p.st_dev
            except Exception:
                pass
            raise OSError("Simulated unlink failure after publish")
        return orig_unlink_45(path, *args, **kwargs)

    try:
        os.unlink = injected_unlink
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T45-TEST",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t45_out
            )
        except SystemExit as se:
            t45_exit = se.code
        except Exception:
            t45_exit = 99
    finally:
        os.unlink = orig_unlink_45

    out_val_45 = t45_out.getvalue()
    published_jsonls = [f for f in os.listdir(dest_t45) if f.startswith("hop-thu_") and f.endswith(".jsonl")]
    remaining_partials_45 = [f for f in os.listdir(dest_t45) if f.startswith(".hop-thu_") and f.endswith(".partial")]

    # Trích xuất đường dẫn được báo từ out_val_45
    reported_path_45 = ""
    for line in out_val_45.splitlines():
        if "Đã lưu kết quả tại" in line:
            parts = line.split("Đã lưu kết quả tại", 1)[1].split(". Lỗi sau khi lưu:", 1)
            reported_path_45 = parts[0].strip()
            break

    reported_valid_45 = False
    reported_same_dev_ino_45 = False
    reported_perm_45 = False
    if reported_path_45 and os.path.exists(reported_path_45):
        try:
            st_rep = os.stat(reported_path_45)
            reported_same_dev_ino_45 = (
                partial_ino_45 is not None
                and partial_dev_45 is not None
                and (st_rep.st_dev, st_rep.st_ino) == (partial_dev_45, partial_ino_45)
            )
            reported_perm_45 = ((st_rep.st_mode & 0o777) == 0o600)
            with open(reported_path_45, "r", encoding="utf-8") as rf:
                rows_45 = [json.loads(l) for l in rf if l.strip()]
                reported_valid_45 = (
                    len(rows_45) == 4
                    and all(bool(r.get("noi_dung")) and bool(r.get("hoi_thoai")) and bool(r.get("ma_nguoi")) for r in rows_45)
                )
        except Exception:
            reported_valid_45 = False

    t45_ok = (
        t45_exit == 0
        and "Đã lưu kết quả tại" in out_val_45
        and len(published_jsonls) == 1
        and len(remaining_partials_45) == 1
        and remaining_partials_45[0] in out_val_45
        and reported_path_45 == os.path.join(dest_t45, published_jsonls[0])
        and reported_same_dev_ino_45
        and reported_perm_45
        and reported_valid_45
    )
    if t45_ok:
        print("OK post-publish-error-handled")
    else:
        print("FAIL post-publish-error-handled")
        all_passed = False

    # 46. existing-salt-validation
    fake_st_home_t46 = os.path.join(save_tok_dir_root, "home-t46")
    cfg_t46 = os.path.join(fake_st_home_t46, ".config", "opc-business-harness")
    os.makedirs(cfg_t46, exist_ok=True)
    salt_t46 = os.path.join(cfg_t46, "hash-salt")
    tok_t46 = os.path.join(cfg_t46, "meta-page-token")

    # Ca 1: Muối 16 byte bị từ chối, chìa cũ (nếu có) được giữ nguyên, không công bố chìa mới
    with open(salt_t46, "wb") as sf:
        sf.write(b"1" * 16)
    os.chmod(salt_t46, 0o600)
    with open(tok_t46, "w", encoding="utf-8") as tf:
        tf.write("old_token_content_preserved")
    os.chmod(tok_t46, 0o600)

    t46_16_exit = None
    t46_16_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(t46_16_out), contextlib.redirect_stderr(t46_16_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_16_exit = se.code
    except Exception:
        t46_16_exit = 99
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    t46_16_tok_kept = False
    if os.path.exists(tok_t46):
        with open(tok_t46, "r", encoding="utf-8") as tf:
            t46_16_tok_kept = (tf.read() == "old_token_content_preserved")

    t46_16_ok = (
        t46_16_exit == 1
        and t46_16_tok_kept
        and "Tệp muối có sẵn không hợp lệ:" in t46_16_out.getvalue()
        and "quá ngắn" in t46_16_out.getvalue()
        and "Chưa lưu chìa. Đổi tên tệp muối hỏng rồi chạy lại." in t46_16_out.getvalue()
    )

    # Ca 1b: Muối 33 byte bị từ chối ("dài hơn 32 byte"), chìa cũ được giữ nguyên
    with open(salt_t46, "wb") as sf:
        sf.write(b"2" * 33)
    os.chmod(salt_t46, 0o600)

    t46_33_exit = None
    t46_33_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(t46_33_out), contextlib.redirect_stderr(t46_33_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_33_exit = se.code
    except Exception:
        t46_33_exit = 99
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    t46_33_tok_kept = False
    if os.path.exists(tok_t46):
        with open(tok_t46, "r", encoding="utf-8") as tf:
            t46_33_tok_kept = (tf.read() == "old_token_content_preserved")

    t46_33_ok = (
        t46_33_exit == 1
        and t46_33_tok_kept
        and "Tệp muối có sẵn không hợp lệ:" in t46_33_out.getvalue()
        and "dài hơn 32 byte" in t46_33_out.getvalue()
    )

    # Ca 1c: Muối có st_nlink > 1 (hard link) bị từ chối ("nhiều tên liên kết"), không gọi muối hỏng, giữ chìa cũ, giữ nguyên 2 tên
    with open(salt_t46, "wb") as sf:
        sf.write(b"H" * 32)
    os.chmod(salt_t46, 0o600)
    salt_t46_extra = salt_t46 + ".extra"
    if os.path.exists(salt_t46_extra):
        os.remove(salt_t46_extra)
    os.link(salt_t46, salt_t46_extra)

    t46_nlink_exit = None
    t46_nlink_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(t46_nlink_out), contextlib.redirect_stderr(t46_nlink_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_nlink_exit = se.code
    except Exception:
        t46_nlink_exit = 99
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    t46_nlink_tok_kept = False
    if os.path.exists(tok_t46):
        with open(tok_t46, "r", encoding="utf-8") as tf:
            t46_nlink_tok_kept = (tf.read() == "old_token_content_preserved")

    st_salt_orig = os.stat(salt_t46)
    st_salt_extra = os.stat(salt_t46_extra)
    with open(salt_t46, "rb") as sf1, open(salt_t46_extra, "rb") as sf2:
        salt_bytes_1 = sf1.read()
        salt_bytes_2 = sf2.read()

    t46_nlink_ok = (
        t46_nlink_exit == 1
        and t46_nlink_tok_kept
        and "Tệp muối đang có nhiều tên liên kết (có thể một lượt lưu khác chưa dọn xong). Chưa lưu chìa. Đợi một lúc rồi chạy lại; không đổi tên tệp muối." in t46_nlink_out.getvalue()
        and "muối hỏng" not in t46_nlink_out.getvalue()
        and salt_bytes_1 == b"H" * 32
        and salt_bytes_2 == b"H" * 32
        and (st_salt_orig.st_mode & 0o777) == 0o600
        and (st_salt_extra.st_mode & 0o777) == 0o600
    )

    if os.path.exists(salt_t46_extra):
        os.remove(salt_t46_extra)

    # Ca 1c-retry: Muối có st_nlink > 1 tạm thời rồi hết (sau 0.1s dọn liên kết thừa) -> retry thành công
    with open(salt_t46, "wb") as sf:
        sf.write(b"R" * 32)
    os.chmod(salt_t46, 0o600)
    salt_t46_retry_extra = salt_t46 + ".retry_extra"
    if os.path.exists(salt_t46_retry_extra):
        os.remove(salt_t46_retry_extra)
    os.link(salt_t46, salt_t46_retry_extra)

    def unlink_extra_async():
        time.sleep(0.1)
        if os.path.exists(salt_t46_retry_extra):
            try:
                os.remove(salt_t46_retry_extra)
            except Exception:
                pass

    t46_retry_exit = 0
    t46_retry_out = io.StringIO()
    th_retry = threading.Thread(target=unlink_extra_async)
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        th_retry.start()
        with contextlib.redirect_stdout(t46_retry_out), contextlib.redirect_stderr(t46_retry_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_retry_exit = se.code
    except Exception:
        t46_retry_exit = 99
    finally:
        th_retry.join()
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]
        if os.path.exists(salt_t46_retry_extra):
            try:
                os.remove(salt_t46_retry_extra)
            except Exception:
                pass

    t46_retry_tok_saved = False
    if os.path.exists(tok_t46):
        with open(tok_t46, "r", encoding="utf-8") as tf:
            t46_retry_tok_saved = (tf.read() == fake_token)

    t46_retry_ok = (
        t46_retry_exit == 0
        and t46_retry_tok_saved
        and "dùng muối có sẵn" in t46_retry_out.getvalue()
    )

    # Ca 1d: Thua liên kết khi muối có sẵn bị hỏng (16 byte), chạy qua save_token.main() thật
    if os.path.exists(salt_t46):
        os.remove(salt_t46)
    with open(tok_t46, "w", encoding="utf-8") as tf:
        tf.write("old_token_content_preserved")
    os.chmod(tok_t46, 0o600)

    orig_os_link = os.link
    def mock_link_race_bad(src, dst, *args, **kwargs):
        # Mô phỏng tiến trình khác thắng cuộc nhưng ghi muối hỏng 16 bytes vào salt_file
        with open(dst, "wb") as bad_sf:
            bad_sf.write(b"X" * 16)
        os.chmod(dst, 0o600)
        raise FileExistsError("Simulated race: another process created bad salt file first")

    t46_race_exit = None
    t46_race_out = io.StringIO()
    try:
        os.link = mock_link_race_bad
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(t46_race_out), contextlib.redirect_stderr(t46_race_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_race_exit = se.code
    except Exception:
        t46_race_exit = 99
    finally:
        os.link = orig_os_link
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    t46_race_tok_kept = False
    if os.path.exists(tok_t46):
        with open(tok_t46, "r", encoding="utf-8") as tf:
            t46_race_tok_kept = (tf.read() == "old_token_content_preserved")

    t46_race_bad_ok = (
        t46_race_exit == 1
        and t46_race_tok_kept
        and "Tệp muối có sẵn không hợp lệ:" in t46_race_out.getvalue()
        and "quá ngắn" in t46_race_out.getvalue()
        and "Chưa lưu chìa. Đổi tên tệp muối hỏng rồi chạy lại." in t46_race_out.getvalue()
    )

    # Xoá token cũ để test đối chứng dương
    if os.path.exists(tok_t46):
        os.remove(tok_t46)

    # Đối chứng dương: Muối 32 byte quyền 600 lưu thành công
    with open(salt_t46, "wb") as sf:
        sf.write(b"3" * 32)
    os.chmod(salt_t46, 0o600)
    if os.path.exists(tok_t46):
        os.remove(tok_t46)

    t46_pos_exit = 0
    t46_pos_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(t46_pos_out), contextlib.redirect_stderr(t46_pos_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_pos_exit = se.code
    except Exception:
        t46_pos_exit = 99
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    t46_pos_ok = (
        t46_pos_exit == 0
        and os.path.exists(tok_t46)
        and "dùng muối có sẵn" in t46_pos_out.getvalue()
    )

    # Ca 3: Muối 32 byte quyền lỏng (644) được siết về 600, in thông báo, lưu thành công
    with open(salt_t46, "wb") as sf:
        sf.write(b"4" * 32)
    os.chmod(salt_t46, 0o644)
    if os.path.exists(tok_t46):
        os.remove(tok_t46)

    t46_tight_exit = 0
    t46_tight_out = io.StringIO()
    try:
        sys.stdin = io.StringIO()
        setattr(sys.stdin, "isatty", lambda: True)
        os.environ["HOME"] = fake_st_home_t46
        getpass.getpass = lambda prompt="": fake_token
        with contextlib.redirect_stdout(t46_tight_out), contextlib.redirect_stderr(t46_tight_out):
            save_token_mod.main()
    except SystemExit as se:
        t46_tight_exit = se.code
    except Exception:
        t46_tight_exit = 99
    finally:
        sys.stdin = orig_stdin
        getpass.getpass = orig_getpass
        if orig_home is not None:
            os.environ["HOME"] = orig_home
        elif "HOME" in os.environ:
            del os.environ["HOME"]

    salt_mode_t46 = stat.S_IMODE(os.stat(salt_t46).st_mode)
    t46_tight_ok = (
        t46_tight_exit == 0
        and os.path.exists(tok_t46)
        and "Đã siết quyền tệp muối về 600." in t46_tight_out.getvalue()
        and "dùng muối có sẵn" in t46_tight_out.getvalue()
        and salt_mode_t46 == 0o600
    )

    if t46_16_ok and t46_33_ok and t46_nlink_ok and t46_retry_ok and t46_race_bad_ok and t46_pos_ok and t46_tight_ok:
        print("OK existing-salt-validation")
    else:
        print("FAIL existing-salt-validation")
        all_passed = False

    # 47. post-publish-interrupt-handled
    dest_t47 = os.path.join(fake_root, "CAC-DU-AN", "T47-TEST", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47, exist_ok=True)
    t47_out = io.StringIO()
    t47_exit = None
    partial_ino_47 = None

    orig_unlink_47 = os.unlink
    orig_close_47 = os.close
    orig_open_47 = os.open

    # Ca 1: Ngắt khi unlink -> mã thoát 130, kết quả cùng inode với tệp tạm, tệp tạm còn
    def injected_unlink_47(path, *args, **kwargs):
        nonlocal partial_ino_47
        base = os.path.basename(path) if isinstance(path, (str, bytes)) else str(path)
        if ".partial" in str(base):
            try:
                partial_ino_47 = os.stat(os.path.join(dest_t47, base)).st_ino
            except Exception:
                pass
            raise KeyboardInterrupt()
        return orig_unlink_47(path, *args, **kwargs)

    try:
        os.unlink = injected_unlink_47
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-TEST",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_out
            )
        except SystemExit as se:
            t47_exit = se.code
        except Exception:
            t47_exit = 99
    finally:
        os.unlink = orig_unlink_47

    out_val_47 = t47_out.getvalue()
    published_jsonls_47 = [f for f in os.listdir(dest_t47) if f.startswith("hop-thu_") and f.endswith(".jsonl")]
    remaining_partials_47 = [f for f in os.listdir(dest_t47) if f.startswith(".hop-thu_") and f.endswith(".partial")]

    # Trích xuất đường dẫn được báo từ out_val_47
    reported_path_47 = ""
    for line in out_val_47.splitlines():
        if "Đã lưu kết quả tại" in line:
            # Format: Đã lưu kết quả tại <path>. Lỗi sau khi lưu: ...
            parts = line.split("Đã lưu kết quả tại", 1)[1].split(". Lỗi sau khi lưu:", 1)
            reported_path_47 = parts[0].strip()
            break

    c1_valid = False
    c1_same_ino = False
    if reported_path_47 and os.path.exists(reported_path_47):
        try:
            c1_same_ino = (partial_ino_47 is not None and os.stat(reported_path_47).st_ino == partial_ino_47)
            with open(reported_path_47, "r", encoding="utf-8") as rf:
                rows_47 = [json.loads(l) for l in rf if l.strip()]
                c1_valid = (len(rows_47) > 0 and bool(rows_47[0].get("noi_dung")))
        except Exception:
            c1_valid = False

    t47_c1_ok = (
        t47_exit == 130
        and "Đã lưu kết quả tại" in out_val_47
        and "Lỗi sau khi lưu: KeyboardInterrupt" in out_val_47
        and len(published_jsonls_47) == 1
        and len(remaining_partials_47) == 1
        and remaining_partials_47[0] in out_val_47
        and reported_path_47 == os.path.join(dest_t47, published_jsonls_47[0])
        and c1_same_ino
        and c1_valid
    )

    # Ca 2: Ngắt sau link (KeyboardInterrupt lúc đóng dest_fd) VÀ unlink bị OSError
    # -> KeyboardInterrupt (130) thắng OSError (0), mã thoát 130, thông báo có tên tệp .partial
    dest_t47_c2 = os.path.join(fake_root, "CAC-DU-AN", "T47-C2", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c2, exist_ok=True)
    t47_c2_out = io.StringIO()
    t47_c2_exit = None
    unlink_called_c2 = False

    def injected_unlink_c2(path, *args, **kwargs):
        nonlocal unlink_called_c2
        base = os.path.basename(path) if isinstance(path, (str, bytes)) else str(path)
        if ".partial" in str(base):
            unlink_called_c2 = True
            raise OSError("Simulated unlink failure")
        return orig_unlink_47(path, *args, **kwargs)

    def injected_close_c2(fd):
        orig_close_47(fd)
        if unlink_called_c2:
            raise KeyboardInterrupt("Simulated interrupt when closing dest_fd")

    try:
        os.unlink = injected_unlink_c2
        os.close = injected_close_c2
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C2",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c2_out
            )
        except SystemExit as se:
            t47_c2_exit = se.code
        except Exception:
            t47_c2_exit = 99
    finally:
        os.unlink = orig_unlink_47
        os.close = orig_close_47

    out_c2 = t47_c2_out.getvalue()
    published_c2 = [f for f in os.listdir(dest_t47_c2) if f.startswith("hop-thu_") and f.endswith(".jsonl")]
    partials_c2 = [f for f in os.listdir(dest_t47_c2) if f.startswith(".hop-thu_") and f.endswith(".partial")]

    t47_c2_ok = (
        t47_c2_exit == 130
        and "Đã lưu kết quả tại" in out_c2
        and "Lỗi sau khi lưu: KeyboardInterrupt" in out_c2
        and len(published_c2) == 1
        and len(partials_c2) == 1
        and partials_c2[0] in out_c2
    )

    # Ca 3: SystemExit(7) sau link (lúc đóng dest_fd) VÀ unlink bị OSError
    # -> SystemExit(7) thắng OSError (0), mã thoát 7, thông báo có tên tệp .partial
    dest_t47_c3 = os.path.join(fake_root, "CAC-DU-AN", "T47-C3", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c3, exist_ok=True)
    t47_c3_out = io.StringIO()
    t47_c3_exit = None
    unlink_called_c3 = False

    def injected_unlink_c3(path, *args, **kwargs):
        nonlocal unlink_called_c3
        base = os.path.basename(path) if isinstance(path, (str, bytes)) else str(path)
        if ".partial" in str(base):
            unlink_called_c3 = True
            raise OSError("Simulated unlink failure")
        return orig_unlink_47(path, *args, **kwargs)

    def injected_close_c3(fd):
        orig_close_47(fd)
        if unlink_called_c3:
            sys.exit(7)

    try:
        os.unlink = injected_unlink_c3
        os.close = injected_close_c3
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C3",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c3_out
            )
        except SystemExit as se:
            t47_c3_exit = se.code
        except Exception:
            t47_c3_exit = 99
    finally:
        os.unlink = orig_unlink_47
        os.close = orig_close_47

    out_c3 = t47_c3_out.getvalue()
    published_c3 = [f for f in os.listdir(dest_t47_c3) if f.startswith("hop-thu_") and f.endswith(".jsonl")]
    partials_c3 = [f for f in os.listdir(dest_t47_c3) if f.startswith(".hop-thu_") and f.endswith(".partial")]

    t47_c3_ok = (
        t47_c3_exit == 7
        and "Đã lưu kết quả tại" in out_c3
        and "Lỗi sau khi lưu: SystemExit(7)" in out_c3
        and len(published_c3) == 1
        and len(partials_c3) == 1
        and partials_c3[0] in out_c3
    )

    # Ca 4a: Khôi phục bằng inode: ngắt ngay sau khi link thành công VÀ unlink tệp tạm bị OSError
    # -> Khôi phục nhận đúng vì trùng inode; lỗi dọn tệp tạm không che ngắt (mã thoát 130), có thông báo "Đã lưu kết quả tại" kèm cảnh báo tệp .partial
    dest_t47_c4a = os.path.join(fake_root, "CAC-DU-AN", "T47-C4A", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c4a, exist_ok=True)
    t47_c4a_out = io.StringIO()
    t47_c4a_exit = None

    orig_link_47 = os.link
    orig_unlink_47 = os.unlink

    def injected_link_c4a(src, dst, *args, **kwargs):
        orig_link_47(src, dst, *args, **kwargs)
        raise KeyboardInterrupt("Simulated interrupt right after link")

    def injected_unlink_c4a(path, *args, **kwargs):
        base = os.path.basename(path) if isinstance(path, (str, bytes)) else str(path)
        if ".partial" in str(base):
            raise OSError("Simulated unlink failure during recovery")
        return orig_unlink_47(path, *args, **kwargs)

    try:
        os.link = injected_link_c4a
        os.unlink = injected_unlink_c4a
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C4A",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c4a_out
            )
        except SystemExit as se:
            t47_c4a_exit = se.code
        except Exception:
            t47_c4a_exit = 99
    finally:
        os.link = orig_link_47
        os.unlink = orig_unlink_47

    out_c4a = t47_c4a_out.getvalue()
    published_c4a = [f for f in os.listdir(dest_t47_c4a) if f.startswith("hop-thu_") and f.endswith(".jsonl")]
    partials_c4a = [f for f in os.listdir(dest_t47_c4a) if f.startswith(".hop-thu_") and f.endswith(".partial")]
    t47_c4a_ok = (
        t47_c4a_exit == 130
        and "Đã lưu kết quả tại" in out_c4a
        and len(published_c4a) == 1
        and len(partials_c4a) == 1
        and partials_c4a[0] in out_c4a
    )

    # Ca 4b: Khác inode: Tệp cùng tên có sẵn nhưng link bị ngắt trước khi link (khác inode)
    # -> Code chuẩn so inode từ chối nhận nhầm; giữ nguyên tệp lạ, dọn tệp tạm, không nhận nhầm trên cả out và stderr dự phòng
    dest_t47_c4b = os.path.join(fake_root, "CAC-DU-AN", "T47-C4B", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c4b, exist_ok=True)
    t47_c4b_out = io.StringIO()
    t47_c4b_stderr = io.StringIO()
    t47_c4b_exit = None

    foreign_cand_path = None
    def injected_link_c4b(src, dst, *args, **kwargs):
        nonlocal foreign_cand_path
        foreign_cand_path = dst if os.path.isabs(dst) else os.path.join(dest_t47_c4b, dst)
        with open(foreign_cand_path, "w", encoding="utf-8") as f:
            f.write("foreign content\n")
        raise KeyboardInterrupt("Simulated interrupt before link, foreign file exists")

    orig_sys_stderr_47 = sys.__stderr__
    try:
        sys.__stderr__ = t47_c4b_stderr
        os.link = injected_link_c4b
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C4B",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c4b_out
            )
        except SystemExit as se:
            t47_c4b_exit = se.code
        except Exception:
            t47_c4b_exit = 99
    finally:
        sys.__stderr__ = orig_sys_stderr_47
        os.link = orig_link_47

    out_c4b = t47_c4b_out.getvalue()
    err_c4b = t47_c4b_stderr.getvalue()
    foreign_content_preserved = False
    if foreign_cand_path and os.path.exists(foreign_cand_path):
        with open(foreign_cand_path, "r", encoding="utf-8") as ff:
            foreign_content_preserved = (ff.read() == "foreign content\n")

    partials_c4b = [f for f in os.listdir(dest_t47_c4b) if f.startswith(".hop-thu_") and f.endswith(".partial")]

    t47_c4b_ok = (
        t47_c4b_exit == 130
        and "Đã lưu kết quả tại" not in out_c4b
        and "Đã lưu kết quả tại" not in err_c4b
        and foreign_content_preserved
        and len(partials_c4b) == 0
    )

    # Ca 5 (B.7.1 Lịch 1): Dọn dẹp ném KeyboardInterrupt (quyết định 130), out.write khi in cảnh báo ném SystemExit(0)
    # -> Ngoại lệ in SystemExit(0) KHÔNG được hạ quyết định ngắt, mã thoát vẫn là 130
    dest_t47_c5 = os.path.join(fake_root, "CAC-DU-AN", "T47-C5", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c5, exist_ok=True)
    t47_c5_exit = None

    class BrokenOutC5(io.StringIO):
        def write(self, s):
            if "Đã lưu kết quả tại" in str(s):
                raise SystemExit(0)
            return super().write(s)

    t47_c5_out = BrokenOutC5()
    t47_c5_stderr = io.StringIO()
    def injected_unlink_c5(path, *args, **kwargs):
        base = os.path.basename(path) if isinstance(path, (str, bytes)) else str(path)
        if ".partial" in str(base):
            raise KeyboardInterrupt("Simulated cleanup interrupt")
        return orig_unlink_47(path, *args, **kwargs)

    orig_sys_stderr_c5 = sys.__stderr__
    try:
        sys.__stderr__ = t47_c5_stderr
        os.unlink = injected_unlink_c5
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C5",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c5_out
            )
        except SystemExit as se:
            t47_c5_exit = se.code
        except Exception:
            t47_c5_exit = 99
    finally:
        sys.__stderr__ = orig_sys_stderr_c5
        os.unlink = orig_unlink_47

    t47_c5_ok = (t47_c5_exit == 130)

    # Ca 6 (B.7.1 Lịch 2): Dọn dẹp ném OSError, out.write ném SystemExit(7), sys.__stderr__.write ném KeyboardInterrupt
    # -> Ngắt phát sinh tại stderr thắng SystemExit(7) của out, mã thoát là 130
    dest_t47_c6 = os.path.join(fake_root, "CAC-DU-AN", "T47-C6", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c6, exist_ok=True)
    t47_c6_exit = None

    class BrokenOutC6(io.StringIO):
        def write(self, s):
            if "Đã lưu kết quả tại" in str(s):
                raise SystemExit(7)
            return super().write(s)

    class BrokenStderrC6(io.StringIO):
        def write(self, s):
            if "Đã lưu kết quả tại" in str(s):
                raise KeyboardInterrupt("Simulated stderr interrupt")
            return super().write(s)

    t47_c6_out = BrokenOutC6()
    t47_c6_stderr = BrokenStderrC6()

    def injected_unlink_c6(path, *args, **kwargs):
        base = os.path.basename(path) if isinstance(path, (str, bytes)) else str(path)
        if ".partial" in str(base):
            raise OSError("Simulated unlink failure")
        return orig_unlink_47(path, *args, **kwargs)

    orig_sys_stderr_c6 = sys.__stderr__
    try:
        sys.__stderr__ = t47_c6_stderr
        os.unlink = injected_unlink_c6
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C6",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c6_out
            )
        except SystemExit as se:
            t47_c6_exit = se.code
        except Exception:
            t47_c6_exit = 99
    finally:
        sys.__stderr__ = orig_sys_stderr_c6
        os.unlink = orig_unlink_47

    t47_c6_ok = (t47_c6_exit == 130)

    # Ca 7 (B.7.2 Lịch 1): os.link ném KeyboardInterrupt trước khi tạo đích, os.stat khôi phục ném KeyboardInterrupt lần hai
    # -> Nhờ try/finally bao quanh đối chiếu inode, bước cleanup tệp tạm vẫn chạy sạch sẽ, mã thoát 130
    dest_t47_c7 = os.path.join(fake_root, "CAC-DU-AN", "T47-C7", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c7, exist_ok=True)
    t47_c7_out = io.StringIO()
    t47_c7_exit = None

    orig_stat_47 = os.stat
    def injected_link_c7(src, dst, *args, **kwargs):
        raise KeyboardInterrupt("Simulated link interrupt before dest created")

    def injected_stat_c7(path, *args, **kwargs):
        if "hop-thu_" in str(path) and "T47-C7" in str(path):
            raise KeyboardInterrupt("Simulated stat interrupt during recovery")
        return orig_stat_47(path, *args, **kwargs)

    try:
        os.link = injected_link_c7
        os.stat = injected_stat_c7
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C7",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c7_out
            )
        except SystemExit as se:
            t47_c7_exit = se.code
        except Exception:
            t47_c7_exit = 99
    finally:
        os.link = orig_link_47
        os.stat = orig_stat_47

    partials_c7 = [f for f in os.listdir(dest_t47_c7) if f.startswith(".hop-thu_") and f.endswith(".partial")]
    t47_c7_ok = (t47_c7_exit == 130 and len(partials_c7) == 0)

    # Ca 8 (B.7.2 Biến thể): os.link ném KeyboardInterrupt, os.stat khôi phục ném SystemExit(7)
    # -> Ngắt ban đầu từ link thắng SystemExit(7) từ stat (mã thoát 130), tệp tạm được dọn sạch
    dest_t47_c8 = os.path.join(fake_root, "CAC-DU-AN", "T47-C8", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c8, exist_ok=True)
    t47_c8_out = io.StringIO()
    t47_c8_exit = None

    def injected_link_c8(src, dst, *args, **kwargs):
        raise KeyboardInterrupt("Simulated link interrupt before dest created")

    def injected_stat_c8(path, *args, **kwargs):
        if "hop-thu_" in str(path) and "T47-C8" in str(path):
            raise SystemExit(7)
        return orig_stat_47(path, *args, **kwargs)

    try:
        os.link = injected_link_c8
        os.stat = injected_stat_c8
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root,
                du_an="T47-C8",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c8_out
            )
        except SystemExit as se:
            t47_c8_exit = se.code
        except Exception:
            t47_c8_exit = 99
    finally:
        os.link = orig_link_47
        os.stat = orig_stat_47

    partials_c8 = [f for f in os.listdir(dest_t47_c8) if f.startswith(".hop-thu_") and f.endswith(".partial")]
    t47_c8_ok = (t47_c8_exit == 130 and len(partials_c8) == 0)

    # Ca 9: Ca DƯƠNG dự phòng lọc chìa: out.write hỏng thật sự, cảnh báo đi qua sys.__stderr__ và đường dẫn gốc chứa fake_token được lọc sạch
    fake_root_t47_c9 = os.path.join(test_logs_dir, f"path-with-{fake_token}")
    dest_t47_c9 = os.path.join(fake_root_t47_c9, "CAC-DU-AN", "T47-C9", "DAU-VAO", "tin-nhan-khach")
    os.makedirs(dest_t47_c9, exist_ok=True)
    with open(os.path.join(fake_root_t47_c9, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("# ignore\n/CAC-DU-AN/*\n")
    t47_c9_exit = None

    class BrokenOutC9(io.StringIO):
        def write(self, s):
            raise OSError("Simulated broken out stream")

    t47_c9_out = BrokenOutC9()
    t47_c9_stderr = io.StringIO()

    orig_sys_stderr_c9 = sys.__stderr__
    try:
        sys.__stderr__ = t47_c9_stderr
        try:
            run(
                opener=mock_opener,
                token=fake_token,
                salt=fake_salt,
                root_dir=fake_root_t47_c9,
                du_an="T47-C9",
                limit=15,
                api_version=GRAPH_API_VERSION,
                out=t47_c9_out
            )
        except SystemExit as se:
            t47_c9_exit = se.code
        except Exception:
            t47_c9_exit = 99
    finally:
        sys.__stderr__ = orig_sys_stderr_c9

    err_c9_val = t47_c9_stderr.getvalue()
    t47_c9_ok = (
        t47_c9_exit == 0
        and "Đã lưu kết quả tại" in err_c9_val
        and fake_token not in err_c9_val
        and token_like_dynamic not in err_c9_val
    )

    t47_ok = (
        t47_c1_ok and t47_c2_ok and t47_c3_ok and t47_c4a_ok and t47_c4b_ok
        and t47_c5_ok and t47_c6_ok and t47_c7_ok and t47_c8_ok and t47_c9_ok
    )
    if t47_ok:
        print("OK post-publish-interrupt-handled")
    else:
        print("FAIL post-publish-interrupt-handled")
        all_passed = False

    # Bổ sung kiểm tra token giả không xuất hiện trong toàn bộ các buffer mới và stderr dự phòng (phép 13 / B.5)
    extra_new_buffers = [
        fifo_out,
        salt_ba_run_out,
        t45_out,
        t46_16_out,
        t46_33_out,
        t46_nlink_out,
        t46_retry_out,
        t46_race_out,
        t46_pos_out,
        t46_tight_out,
        t47_out,
        t47_c2_out,
        t47_c3_out,
        t47_c4a_out,
        t47_c4b_out,
        t47_c4b_stderr,
        t47_c5_out,
        t47_c5_stderr,
        t47_c6_out,
        t47_c6_stderr,
        t47_c7_out,
        t47_c8_out,
        t47_c9_out,
        t47_c9_stderr
    ]
    leak_detected = any(
        (fake_token in b.getvalue() or token_like_dynamic in b.getvalue())
        for b in extra_new_buffers if b is not None
    )
    if leak_detected:
        print("FAIL token-leaked-in-new-buffers")
        all_passed = False

    # 48. save-token-window: the owner pastes the key into a hidden-answer window; no window is opened by this test
    win_root = os.path.join(test_logs_dir, "st-window")
    win_key = "EAA" + secrets.token_hex(24)
    orig_ask, orig_clear, orig_platform = save_token_mod.ask_window, save_token_mod.clear_clipboard_if, sys.platform
    win_buffers, budget = [], []

    def run_window(name, answers, platform="darwin", args=None, clip="cleared", disk_full=False):
        """Run the saver with prepared window answers. Returns (exit code, printed text, texts shown in the windows, saved key)."""
        home, shown, queue, code, buf = os.path.join(win_root, name), [], list(answers), 0, io.StringIO()
        os.makedirs(home, exist_ok=True)

        def fake_ask(text, seconds):
            shown.append(text)
            budget.append(seconds)
            return queue.pop(0)

        def no_room(*_a, **_k):
            raise OSError(28, "No space left on device")

        old_home, old_stdin, old_replace = os.environ.get("HOME"), sys.stdin, os.replace
        try:
            sys.stdin = io.StringIO("")  # not a terminal, as when an AI runs the command
            os.environ["HOME"] = home
            save_token_mod.ask_window = fake_ask
            save_token_mod.clear_clipboard_if = lambda key: clip if key in (win_key, win_key[::-1]) else "other"
            if disk_full:
                os.replace = no_room
            sys.platform = platform
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                save_token_mod.main(["--cua-so"] if args is None else args)
        except SystemExit as se:
            code = se.code
        finally:
            sys.stdin, sys.platform, os.replace = old_stdin, orig_platform, old_replace
            save_token_mod.ask_window, save_token_mod.clear_clipboard_if = orig_ask, orig_clear
            if old_home is not None:
                os.environ["HOME"] = old_home
            elif "HOME" in os.environ:
                del os.environ["HOME"]
        win_buffers.append(buf)
        saved = os.path.join(home, ".config", "opc-business-harness", "meta-page-token")
        kept = ""
        if os.path.exists(saved):
            with open(saved, "r", encoding="utf-8") as kf:
                kept = kf.read()
            if os.stat(saved).st_mode & 0o777 != 0o600:
                kept = "wrong mode"
        return code, buf.getvalue(), shown, kept

    w_good = run_window("good", [("key", win_key)])
    w_second = run_window("second", [("key", "quá ngắn"), ("key", " " + win_key + "\n")])
    w_three = run_window("three", [("key", ""), ("key", "abc"), ("key", "https://example.com/" + "a" * 40), ("key", win_key)])
    w_cancel = run_window("cancel", [("cancel", "")])
    w_late = run_window("late", [("timeout", "")])
    w_broken = run_window("broken", [("error", "")])
    w_other = run_window("other", [("key", win_key)], platform="linux")
    w_typo = run_window("typo", [("key", win_key)], args=["--cua-so", "them"])
    w_again = run_window("good", [("key", win_key)])  # a key is already saved there: the window must say it will be replaced
    w_clip = run_window("clip", [("key", win_key)], clip="failed")
    w_full = run_window("good", [("key", win_key[::-1])], disk_full=True)  # the older key must survive a full disk
    os.makedirs(os.path.join(win_root, "link", ".config"))
    os.makedirs(os.path.join(win_root, "elsewhere"))
    os.symlink(os.path.join(win_root, "elsewhere"), os.path.join(win_root, "link", ".config", "opc-business-harness"))
    w_link = run_window("link", [("key", win_key)])
    os.makedirs(os.path.join(win_root, "salt", ".config", "opc-business-harness"))
    with open(os.path.join(win_root, "salt", ".config", "opc-business-harness", "hash-salt"), "wb") as sf:
        sf.write(b"S" * 16)  # a broken salt: nothing is saved, the clipboard is still cleaned
    w_salt = run_window("salt", [("key", win_key)])

    # The two helpers themselves, with a stand-in for the system commands: no window opens, the clipboard is not touched
    import subprocess
    import types
    orig_sub, helper_calls = save_token_mod.subprocess, []

    def with_command(answers, action):
        """Run action() while every system command gets the next prepared answer: (output, exit code) or an exception."""
        queue = list(answers)

        def fake_run(cmd, **kw):
            helper_calls.append((list(cmd), kw.get("input")))
            answer = queue.pop(0) if queue else (b"", 1)  # one command too many: the count below reports it
            if isinstance(answer, Exception):
                raise answer
            return types.SimpleNamespace(stdout=answer[0], returncode=answer[1])

        save_token_mod.subprocess = types.SimpleNamespace(
            run=fake_run, DEVNULL=subprocess.DEVNULL, PIPE=subprocess.PIPE,
            TimeoutExpired=subprocess.TimeoutExpired, SubprocessError=subprocess.SubprocessError)
        try:
            return action()
        finally:
            save_token_mod.subprocess = orig_sub

    note = 'Chữ "thử" $HOME'
    ask_ok = [with_command([a], lambda: save_token_mod.ask_window(note, 9)) for a in (
        (("KEY:" + win_key + "\n").encode(), 0), (b"CANCEL\n", 0), (b"TIMEOUT\n", 0), (b"", 1), (b"khac\n", 0),
        subprocess.TimeoutExpired("osascript", 19), OSError("no such file"))] == [
        ("key", win_key), ("cancel", ""), ("timeout", ""), ("error", ""), ("error", ""), ("timeout", ""), ("error", "")]
    ask_ok = ask_ok and all(c == [save_token_mod.OSASCRIPT, "-e", save_token_mod.WINDOW_SCRIPT, note, "9"] for c, _ in helper_calls)
    ask_ok = ask_ok and "with hidden answer" in save_token_mod.WINDOW_SCRIPT
    helper_calls.clear()
    held = ((win_key + "\n").encode(), 0)
    clip_ok = [with_command(a, lambda: save_token_mod.clear_clipboard_if(win_key)) for a in (
        [held, (b"", 0)], [(b"another text", 0)], [held, (b"", 1)], [(b"", 1)], [OSError("no such file")])] == [
        "cleared", "other", "failed", "failed", "failed"]
    clip_ok = clip_ok and [(c, sent) for c, sent in helper_calls] == [
        (["/usr/bin/pbpaste"], None), (["/usr/bin/pbcopy"], b""), (["/usr/bin/pbpaste"], None),
        (["/usr/bin/pbpaste"], None), (["/usr/bin/pbcopy"], b""), (["/usr/bin/pbpaste"], None), (["/usr/bin/pbpaste"], None)]

    script_ok = True
    if orig_platform == "darwin" and os.path.exists("/usr/bin/osacompile"):
        script_ok = subprocess.run(
            ["/usr/bin/osacompile", "-o", os.path.join(win_root, "window.scpt"), "-e", save_token_mod.WINDOW_SCRIPT],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ).returncode == 0
    window_ok = (
        w_good[0] == 0 and w_good[3] == win_key and len(w_good[2]) == 1 and "Đã xoá chìa khỏi bộ nhớ tạm" in w_good[1]
        and w_second[0] == 0 and w_second[3] == win_key and len(w_second[2]) == 2 and "Chuỗi vừa dán" in w_second[2][1]
        and w_three[0] == 1 and w_three[3] == "" and len(w_three[2]) == 3 and "Ba lần dán" in w_three[1]
        and w_cancel[0] == 1 and w_cancel[3] == "" and "Thôi" in w_cancel[1]
        and w_late[0] == 1 and w_late[3] == "" and "Hết giờ chờ" in w_late[1]
        and w_broken[0] == 1 and w_broken[3] == "" and "Không mở được cửa sổ" in w_broken[1]
        and w_other[0] == 1 and w_other[2] == [] and "chỉ có trên máy Mac" in w_other[1]
        and w_typo[0] == 1 and w_typo[2] == [] and w_typo[3] == "" and "chỉ nhận đúng một lựa chọn" in w_typo[1]
        and w_again[0] == 0 and "chìa mới thay chìa cũ" in w_again[2][0] and "chìa cũ" not in w_good[2][0]
        and w_clip[0] == 0 and w_clip[3] == win_key and "Chưa xoá được bộ nhớ tạm" in w_clip[1]
        and w_full[0] == 1 and w_full[3] == win_key and "Không lưu được chìa" in w_full[1] and "Traceback" not in w_full[1]
        and not [n for n in os.listdir(os.path.join(win_root, "good", ".config", "opc-business-harness")) if ".tmp." in n]
        and w_link[0] == 1 and w_link[2] == [] and os.listdir(os.path.join(win_root, "elsewhere")) == []
        and "Đã xoá chìa khỏi bộ nhớ tạm" in w_full[1] and "Đã xoá chìa khỏi bộ nhớ tạm" in w_salt[1] and w_salt[0] == 1 and w_salt[3] == ""
        and save_token_mod.WINDOW_SECONDS + 10 + 10 <= 110 and max(budget) <= save_token_mod.WINDOW_SECONDS  # an AI stops a command after two minutes
        and script_ok and ask_ok and clip_ok
    )
    window_quiet = not any(win_key in b.getvalue() for b in win_buffers) and not any(win_key in s for w in (w_good, w_second, w_three) for s in w[2])
    if window_ok and window_quiet:
        print("OK save-token-window")
    else:
        print("FAIL save-token-window")
        all_passed = False

    shutil.rmtree(test_logs_dir, ignore_errors=True)

    if all_passed:
        print("SELF-TEST PASS")
        return 0
    else:
        print("SELF-TEST FAIL")
        return 1

def main():
    args = parse_args(sys.argv[1:])

    if args["self_test"]:
        break_given = (args["self_test_break"] == "given-name")
        sys.exit(run_self_test(break_given_name=break_given))

    du_an = args["du_an"]
    limit = args["limit"]
    api_ver = args["api_version"]

    reminder = expiry_reminder(date.today(), args["user_specified_ver"])
    if reminder:
        say(reminder)

    config_dir = os.path.expanduser("~/.config/opc-business-harness")
    token_file = os.path.join(config_dir, "meta-page-token")
    salt_file = os.path.join(config_dir, "hash-salt")

    if os.path.islink(token_file):
        say("Tệp chìa đang là lối tắt; bộ đọc không đọc qua lối tắt.")
        sys.exit(1)
    if os.path.islink(salt_file):
        say("Tệp muối đang là lối tắt; bộ đọc không đọc qua lối tắt.")
        sys.exit(1)

    if not os.path.exists(token_file) or not os.path.exists(salt_file):
        say("Chưa tìm thấy Page Token hoặc muối băm.")
        say("Vui lòng chạy: python3 tools/inbox-reader/save_token.py để thiết lập trước.")
        sys.exit(1)

    token = load_token(token_file)
    salt = load_salt(salt_file)

    say(f"=== ĐỌC HỘP THƯ TRANG META CHO DỰ ÁN: {du_an} ===")
    opener = urllib.request.build_opener(NoRedirectHandler)

    try:
        run(
            opener=opener,
            token=token,
            salt=salt,
            root_dir=project_dir,
            du_an=du_an,
            limit=limit,
            api_version=api_ver
        )
    except SystemExit:
        raise
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        say(f"lỗi nội bộ: {type(e).__name__}")
        sys.exit(1)

if __name__ == "__main__":
    main()
