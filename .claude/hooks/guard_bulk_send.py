#!/usr/bin/env python3
"""Hook 6: guard_bulk_send.py
Kiểm soát các lệnh gửi tin nhắn/email ra ngoài (Meta, Zalo, Resend, SendGrid, SMTP hoặc MCP send/broadcast/reply...).
Hỏi duyệt (ask) trước khi thực hiện.
gửi qua công cụ trình duyệt: chưa có máy giữ
Cập nhật theo BỔ SUNG-01, OPC v07, v09 và v10:
- Gộp dòng nối bằng dấu backslash.
- Tách và kiểm tra từng lệnh con độc lập (&&, ||, ;, |, newline).
- Nhận diện cờ curl POST/data phân biệt hoa/thường, nhận cờ ngắn gộp (-sd).
- Nhận diện cổng :443, -X 'POST', --request=POST, -T/--upload-file.
- Nhận diện batch/relative_url chứa messages tới graph.facebook.com.
- Nhận diện lệnh có cả graph.facebook.com và /messages, /feed, /comments, /photos hoặc lệnh xoá (delete).
- Nhận diện lệnh xoá tới graph.facebook.com (curl -X DELETE/--request DELETE hoặc mã có delete).
- Nhận diện cờ --dong-y khi chạy script (python, node, bash, sh, zsh, hoặc tệp .py/.sh/.js/.mjs).
- Nhận diện curl -K / --config.
- Nhận diện curl gửi dữ liệu tới địa chỉ đích mở đầu bằng biến ($X, ${X}/...).
- Nhận diện chạy tệp kịch bản trong dự án (< 1 MB, giải đường theo cd đứng trước) chứa mẫu địa chỉ gửi, miễn trừ bộ kịch bản bảo trì/test của kho.
- Thân heredoc ghi vào tệp là dữ liệu (chỉ xét khi chảy vào shell/trình thông dịch hoặc tệp vừa ghi được chạy ở lệnh con sau).
- Nhận diện SMTP (import smtplib, from smtplib, smtplib.SMTP, smtp://, smtps://, --mail-rcpt, sendmail).
- Miễn trừ /conversations chỉ khi lệnh con là curl, không có POST/data và không có endpoint gửi/đăng.
- Mở rộng mẫu MCP: reply, forward, post_message, publish.
"""

import json
import os
import re
import shlex
import sys

HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
if HOOKS_DIR not in sys.path:
    sys.path.insert(0, HOOKS_DIR)

import bash_parser

try:
    import harness_layout as layout
except ImportError:
    import layout

try:
    from find_root import find_root
except ImportError:
    find_root = None

HOOK_NAME = "guard_bulk_send"
MAX_SCRIPT_SIZE = 1024 * 1024  # 1 MB

# Các kịch bản test/bảo trì của chính kho không quét ruột tìm mẫu gửi
EXEMPT_REPO_SCRIPTS = {
    "scripts/test_hooks.sh",
    "scripts/check_manifest.sh",
    "scripts/setup.sh",
    "scripts/check_machine.sh",
}

# Các endpoint gửi tin/đăng bài ra ngoài cần duyệt
BULK_SEND_ENDPOINTS = [
    re.compile(r'graph\.facebook\.com(?::\d+)?/.*?/(?:messages|feed|comments|photos)\b', re.IGNORECASE),
    re.compile(r'openapi\.zalo\.me', re.IGNORECASE),
    re.compile(r'api\.resend\.com(?::\d+)?/+(?:emails|broadcasts)', re.IGNORECASE),
    re.compile(r'api\.sendgrid\.com', re.IGNORECASE),
]

# Mẫu SMTP cần hỏi duyệt (trong Python chỉ hỏi khi thật sự import/dùng smtplib)
SMTP_PATTERN = re.compile(
    r'(?:\bimport\s+smtplib\b|\bfrom\s+smtplib\b|\bsmtplib\.SMTP\b|smtps?://|--mail-rcpt\b|\bsendmail\b)',
    re.IGNORECASE,
)

# Mẫu địa chỉ đích mở đầu bằng biến shell ($VAR hoặc ${VAR})
SHELL_VAR_START_PATTERN = re.compile(r'^\$(?:[A-Za-z_][A-Za-z0-9_]*|\{[A-Za-z_][A-Za-z0-9_]*\})')

# Các cờ curl nhận 1 tham số kế tiếp (không phải URL đích, trừ --url)
CURL_VALUE_FLAGS = {
    '-X', '--request',
    '-d', '--data', '--data-raw', '--data-binary', '--data-urlencode', '--data-ascii',
    '-F', '--form', '--form-string', '--json',
    '-H', '--header', '-u', '--user', '-A', '--user-agent', '-e', '--referer',
    '-o', '--output', '-D', '--dump-header', '-b', '--cookie', '-c', '--cookie-jar',
    '-T', '--upload-file', '-K', '--config', '-w', '--write-out',
    '-m', '--max-time', '--connect-timeout', '-x', '--proxy',
}

# Kiểm tra cờ gửi dữ liệu trong curl (PHÂN BIỆT HOA/THƯỜNG cho các cờ ngắn)
# -d khác -D, -F khác -f
CURL_POST_FLAG_PATTERNS = [
    re.compile(r'-X\s*[\'"]?POST\b'),
    re.compile(r'--request[\s=]+[\'"]?POST\b'),
    re.compile(r'(?:^|\s)-[A-Za-z]*[dF](?:\b|@|\'|")'),
    re.compile(r'--data\b'),
    re.compile(r'--data-[\w-]+\b'),
    re.compile(r'--form\b'),
    re.compile(r'--form-[\w-]+\b'),
    re.compile(r'--json\b'),
    re.compile(r'-T\b'),
    re.compile(r'--upload-file\b'),
]

# Kiểm tra cờ DELETE trong curl
CURL_DELETE_FLAG_PATTERNS = [
    re.compile(r'-X\s*[\'"]?DELETE\b', re.IGNORECASE),
    re.compile(r'--request[\s=]+[\'"]?DELETE\b', re.IGNORECASE),
]

# Kiểm tra MCP gửi tin/nội dung
MCP_SEND_PATTERN = re.compile(r'mcp__.*(?:send|broadcast|reply|forward|post_message|publish)', re.IGNORECASE)

# Các trình chạy script và đuôi tệp script
SCRIPT_RUNNERS = {'python', 'python3', 'node', 'bash', 'sh', 'zsh'}
SCRIPT_EXTENSIONS = ('.py', '.sh', '.js', '.mjs')
EXEMPT_PRINT_COMMANDS = {'echo', 'printf', 'grep', 'rg', 'cat', 'sed', 'awk', 'head', 'tail', 'less'}


def split_tokens(sub_cmd: str) -> list[str]:
    return bash_parser.split_shell_tokens(sub_cmd)


def has_curl_post_flags(cmd: str) -> bool:
    """Kiểm tra xem lệnh curl có cờ POST hay gửi kèm dữ liệu không."""
    for pattern in CURL_POST_FLAG_PATTERNS:
        if pattern.search(cmd):
            return True
    return False


def has_curl_delete_flags(cmd: str) -> bool:
    """Kiểm tra xem lệnh curl có cờ DELETE không."""
    for pattern in CURL_DELETE_FLAG_PATTERNS:
        if pattern.search(cmd):
            return True
    return False


def is_curl_command(sub_cmd: str) -> bool:
    """Kiểm tra lệnh con có bắt đầu bằng curl không."""
    tokens = sub_cmd.strip().split()
    if not tokens:
        return False
    first = tokens[0].strip('\'"')
    return first == "curl" or first.endswith("/curl")


def has_curl_variable_url(sub_cmd: str) -> bool:
    """Kiểm tra lệnh curl có địa chỉ đích mở đầu bằng biến ($X, ${X}/...) không."""
    tokens = split_tokens(sub_cmd)
    if not tokens:
        return False

    idx = 0
    while idx < len(tokens) and '=' in tokens[idx] and not tokens[idx].startswith('-'):
        idx += 1
    if idx >= len(tokens):
        return False

    first = tokens[idx].strip('\'"')
    if not (first == "curl" or first.endswith("/curl")):
        return False

    i = idx + 1
    while i < len(tokens):
        tok = tokens[i]
        clean = tok.strip('\'"')
        if clean == '--url' and i + 1 < len(tokens):
            url_val = tokens[i + 1].strip('\'"')
            if SHELL_VAR_START_PATTERN.match(url_val):
                return True
            i += 2
            continue
        if clean.startswith('--url='):
            url_val = clean.split('=', 1)[1].strip('\'"')
            if SHELL_VAR_START_PATTERN.match(url_val):
                return True
            i += 1
            continue
        if clean in CURL_VALUE_FLAGS:
            i += 2
            continue
        if clean.startswith('-'):
            i += 1
            continue
        # Positional argument của curl là URL đích: chỉ hỏi khi mở đầu bằng biến
        if SHELL_VAR_START_PATTERN.match(clean):
            return True
        i += 1
    return False


def split_heredocs(raw_cmd: str):
    return bash_parser.split_heredocs(raw_cmd)


def extract_cd_target(sub_cmd: str, current_cwd: str) -> str:
    """Nếu sub_cmd là lệnh cd <dir>, trả về thư mục mới; ngược lại trả về current_cwd."""
    tokens = split_tokens(sub_cmd)
    if not tokens:
        return current_cwd
    if tokens[0].strip('\'"') == 'cd' and len(tokens) >= 2:
        target = tokens[1].strip('\'"')
        if target and target != '-':
            expanded = os.path.expanduser(target)
            if os.path.isabs(expanded):
                return os.path.normpath(expanded)
            return os.path.normpath(os.path.join(current_cwd, expanded))
    return current_cwd


def is_exempt_repo_script(script_path: str, current_cwd: str) -> bool:
    """Kiểm tra tệp kịch bản có thuộc danh sách bộ test/bảo trì của chính kho không (đường tính từ find_root)."""
    if find_root is None:
        return False
    try:
        root_dir = layout.resolve_project_root(current_cwd)
        if not root_dir:
            return False
        for sp, rd in (
            (os.path.realpath(script_path), os.path.realpath(root_dir)),
            (os.path.normpath(script_path), os.path.normpath(root_dir)),
        ):
            rel = os.path.relpath(sp, rd).replace("\\", "/")
            if rel in EXEMPT_REPO_SCRIPTS:
                return True
    except Exception:
        return False
    return False


def scan_script_content(content: str, label: str) -> str:
    """Quét nội dung kịch bản tìm các mẫu địa chỉ gửi hoặc SMTP."""
    for endpoint in BULK_SEND_ENDPOINTS:
        if endpoint.search(content):
            return f"Phát hiện tệp kịch bản ({label}) chứa địa chỉ gửi dữ liệu ra ngoài ({endpoint.pattern}). Cần người chủ trực tiếp xác nhận."
    if SMTP_PATTERN.search(content):
        return f"Phát hiện tệp kịch bản ({label}) chứa kết nối gửi email qua SMTP. Cần người chủ trực tiếp xác nhận."
    return ""


def check_script_file_bulk_send(sub_cmd: str, current_cwd: str, heredoc_written_files=None) -> str:
    """Nếu lệnh chạy một tệp kịch bản (< 1MB hoặc vừa được ghi bởi heredoc trong cùng lệnh),
    đọc ruột tệp và xét các mẫu địa chỉ gửi.
    """
    script_arg = bash_parser.get_executed_script_arg(sub_cmd)
    if not script_arg:
        return ""

    # Ngoại lệ «ghi rồi chạy»: tệp vừa được ghi bằng heredoc ở lệnh con trước trong cùng lệnh
    if heredoc_written_files:
        hd_body = bash_parser.find_heredoc_body_for_script(script_arg, heredoc_written_files)
        if hd_body:
            clean_arg = script_arg.strip('\'"')
            base_arg = os.path.basename(clean_arg)
            reason = scan_script_content(hd_body, base_arg or clean_arg)
            if reason:
                return reason

    expanded = os.path.expanduser(script_arg)
    if os.path.isabs(expanded):
        script_path = os.path.normpath(expanded)
    else:
        script_path = os.path.normpath(os.path.join(current_cwd, expanded))

    # Miễn trừ bộ test và kịch bản bảo trì của chính kho
    if is_exempt_repo_script(script_path, current_cwd):
        return ""

    try:
        if not os.path.isfile(script_path):
            return ""
        if os.path.getsize(script_path) >= MAX_SCRIPT_SIZE:
            return ""
        with open(script_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(MAX_SCRIPT_SIZE)
    except OSError:
        return ""

    return scan_script_content(content, os.path.basename(script_path))


def check_script_dong_y(sub_cmd: str) -> bool:
    """Kiểm tra lệnh con chạy script có cờ gửi thật --dong-y không."""
    if not re.search(r'(?:^|[\s\'"])--dong-y(?:$|[\s\'"])', sub_cmd):
        return False
    tokens = split_tokens(sub_cmd)
    if not tokens:
        return False

    idx = 0
    while idx < len(tokens) and '=' in tokens[idx] and not tokens[idx].startswith('-'):
        idx += 1
    if idx >= len(tokens):
        return False

    first_token = tokens[idx].strip('\'"')
    base_cmd = os.path.basename(first_token)

    # Lệnh chỉ in hay tìm chữ thì cho qua
    if base_cmd in EXEMPT_PRINT_COMMANDS:
        return False

    is_script = (
        base_cmd in SCRIPT_RUNNERS
        or any(first_token.endswith(ext) for ext in SCRIPT_EXTENSIONS)
        or any(base_cmd.endswith(ext) for ext in SCRIPT_EXTENSIONS)
    )
    if not is_script:
        return False

    for i, arg in enumerate(tokens[idx + 1:], start=idx + 1):
        clean_arg = arg.strip('\'"')
        if clean_arg == '--dong-y':
            return True
        if tokens[i - 1] in ('-c', '-lc') and check_script_dong_y(arg):
            return True
    return False


def should_ask_approval(tool_name: str, tool_input: dict, cwd: str = "") -> str:
    # 1. Kiểm tra công cụ MCP
    if tool_name.startswith("mcp__") or tool_name.startswith("mcp_"):
        if MCP_SEND_PATTERN.search(tool_name):
            return f"Công cụ MCP ({tool_name}) thực hiện gửi dữ liệu ra bên ngoài. Cần xác nhận của chủ trước khi gửi."

    # 2. Kiểm tra lệnh Bash
    if tool_name == "Bash":
        raw_cmd = tool_input.get("command", "")
        if not raw_cmd:
            return ""

        base_cwd = cwd or os.getcwd()

        # Tách thân các heredoc chỉ ghi vào tệp (cat > f <<X, cat >> f <<X, tee f <<X)
        cmd_active, heredoc_written_files = split_heredocs(raw_cmd)

        # Gộp các dòng nối bằng '\' ở cuối dòng trước khi xét
        cmd_joined = re.sub(r'\\\s*\n', ' ', cmd_active)

        # 2a. Kiểm tra curl có dùng -K hoặc --config không
        if re.search(r'\bcurl\b.*?(?:-K\b|--config\b)', cmd_joined):
            return "Phát hiện lệnh curl sử dụng tệp cấu hình (-K/--config) có thể gửi yêu cầu ra ngoài. Cần xác nhận của chủ."

        # 2b. Kiểm tra lệnh có cả graph.facebook.com và endpoint gửi/đăng hoặc xoá
        tokens = cmd_joined.strip().split()
        first_tok = tokens[0].strip('\'"') if tokens else ""
        is_top_curl = (first_tok == "curl" or first_tok.endswith("/curl"))

        if "graph.facebook.com" in cmd_joined:
            if not is_top_curl:
                if any(ep in cmd_joined for ep in ('/messages', 'me/messages', '/feed', '/comments', '/photos')):
                    return "Phát hiện mã/lệnh kết nối tới graph.facebook.com gửi tin nhắn hoặc đăng bài/bình luận/ảnh. Cần người chủ trực tiếp xác nhận."
                if re.search(r'\bdelete\b', cmd_joined, re.IGNORECASE):
                    return "Phát hiện mã/lệnh xoá dữ liệu tới graph.facebook.com. Cần người chủ trực tiếp xác nhận."

            # 2c. Kiểm tra batch gửi tới graph.facebook.com
            if ("batch=" in cmd_joined or "relative_url" in cmd_joined) and any(ep in cmd_joined for ep in ('messages', 'feed', 'comments', 'photos')):
                return "Phát hiện batch request gửi dữ liệu qua graph.facebook.com. Cần người chủ trực tiếp xác nhận."

        # Tách lệnh con ở && || ; | và ở chỗ xuống dòng; xét TỪNG lệnh con
        sub_cmds = re.split(r'&&|\|\||;|\||\n', cmd_joined)
        cur_cwd = base_cwd

        for raw_sub in sub_cmds:
            sub = raw_sub.strip()
            if not sub:
                continue

            # Cập nhật cur_cwd nếu là lệnh cd
            new_cwd = extract_cd_target(sub, cur_cwd)
            if new_cwd != cur_cwd:
                cur_cwd = new_cwd
                continue

            # (a) Cờ --dong-y khi chạy script
            if check_script_dong_y(sub):
                return "Phát hiện lệnh chạy script với cờ gửi/đăng thật (--dong-y). Cần người chủ trực tiếp xác nhận."

            # (b) Kiểm tra SMTP
            if SMTP_PATTERN.search(sub):
                return "Phát hiện lệnh kết nối/gửi email qua giao thức SMTP (smtplib/smtp/sendmail). Cần người chủ trực tiếp xác nhận."

            sub_is_curl = is_curl_command(sub)

            if sub_is_curl:
                # Kiểm tra curl DELETE tới graph.facebook.com
                if "graph.facebook.com" in sub and has_curl_delete_flags(sub):
                    return "Phát hiện lệnh curl DELETE tới graph.facebook.com xoá dữ liệu. Cần người chủ trực tiếp xác nhận."

                # Kiểm tra curl có cờ gửi dữ liệu mà địa chỉ đích mở đầu bằng biến ($X, ${X}/...)
                if has_curl_post_flags(sub) and has_curl_variable_url(sub):
                    return "Phát hiện lệnh curl gửi dữ liệu tới địa chỉ mở đầu bằng biến môi trường/shell. Cần người chủ trực tiếp xác nhận."

                # Miễn trừ /conversations: CHỈ áp khi lệnh con là curl, không có cờ POST hay data, và không có endpoint gửi/đăng
                if "graph.facebook.com" in sub and "conversations" in sub:
                    if not has_curl_post_flags(sub) and not any(ep in sub for ep in ('/messages', 'me/messages', '/feed', '/comments', '/photos')):
                        continue

            # Kiểm tra xem lệnh con có nhắm vào các endpoint gửi tin không
            for endpoint in BULK_SEND_ENDPOINTS:
                if endpoint.search(sub):
                    if sub_is_curl:
                        # Với curl, chỉ hỏi khi có cờ POST / data / upload
                        if has_curl_post_flags(sub):
                            return "Phát hiện lệnh POST gửi tin nhắn/đăng bài ra dịch vụ bên ngoài. Cần người chủ trực tiếp xác nhận."
                    else:
                        # Với công cụ khác (wget, http, python, node, v.v.), có endpoint gửi là hỏi
                        return f"Phát hiện lệnh kết nối gửi tin/đăng bài ra dịch vụ bên ngoài ({endpoint.pattern}). Cần người chủ trực tiếp xác nhận."

            # (c) Kiểm tra chạy tệp kịch bản trong dự án (< 1 MB hoặc vừa ghi từ heredoc)
            script_reason = check_script_file_bulk_send(sub, cur_cwd, heredoc_written_files)
            if script_reason:
                return script_reason

    return ""


def main():
    try:
        raw_input = sys.stdin.read()
        if not raw_input or not raw_input.strip():
            sys.stderr.write(f"[opc-harness:{HOOK_NAME}] stdin rỗng, chặn cho chắc.\n")
            sys.exit(2)

        data = json.loads(raw_input)
        if "tool_input" not in data:
            sys.stderr.write(f"[opc-harness:{HOOK_NAME}] thiếu tool_input trong dữ liệu đầu vào, chặn cho chắc.\n")
            sys.exit(2)

        tool_name = data.get("tool_name", "")
        tool_input = data.get("tool_input", {})
        cwd = data.get("cwd", os.getcwd())

        ask_reason = should_ask_approval(tool_name, tool_input, cwd)
        if ask_reason:
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": ask_reason
                }
            }
            print(json.dumps(output, ensure_ascii=False))
            sys.exit(0)

        # Cho qua, stdout rỗng
        sys.exit(0)
    except SystemExit:
        raise
    except Exception:
        sys.stderr.write(f"[opc-harness:{HOOK_NAME}] lỗi nội bộ hook, chặn cho chắc\n")
        sys.exit(2)


if __name__ == "__main__":
    main()
