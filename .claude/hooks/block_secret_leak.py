#!/usr/bin/env python3
"""Hook 2: block_secret_leak.py
Chặn rò rỉ secret / API token / khoá bí mật và các lệnh đọc tệp nhạy cảm (.env, .config/opc-business-harness, .config/aiboss-office, meta-page-token, hash-salt).
Tuân thủ đầy đủ kết quả rà soát an toàn chuyên sâu (review 30/09/2026 và bản vá v03 ngày 13/10/2026).
"""

import sys
import json
import os
import re

HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
if HOOKS_DIR not in sys.path:
    sys.path.insert(0, HOOKS_DIR)

import bash_parser

HOOK_NAME = "block_secret_leak"

SECRET_PATTERNS = [
    (re.compile(r'sk-ant-[A-Za-z0-9_-]{20,}'), "Claude API key (sk-ant-...)"),
    # Bỏ \b trước sk- để bắt cả a<KEY:sk-...>
    (re.compile(r'sk-[A-Za-z0-9_-]{20,}'), "OpenAI/API secret key (sk-...)"),
    (re.compile(r'github_pat_[A-Za-z0-9_]{20,}'), "GitHub Personal Access Token (github_pat_...)"),
    # Bỏ \b trước gh[pousr]_ để bắt cả tiền tố dính liền như a<KEY:ghp_:36>
    (re.compile(r'gh[pousr]_[A-Za-z0-9]{36,}'), "GitHub Token (ghp_...)"),
    # AIza không bắt buộc biên từ \b đầu và cuối
    (re.compile(r'AIza[0-9A-Za-z_-]{35}'), "Google API Key (AIza...)"),
    (re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'), "Private Key Block"),
    (re.compile(r'xox[bp]-[A-Za-z0-9-]{10,}'), "Slack Token (xoxb/xoxp-...)"),
    (re.compile(r'EAA[A-Za-z0-9]{40,}'), "Meta Graph API Access Token (EAA...)"),
]

TOKEN_BOUNDARY_SPLIT_REGEX = re.compile(r'[\s\'"`\(\)\[\]\{\}<>;|&=:,]+')


def is_exempt_env_path(p: str) -> bool:
    clean = p.strip().strip("'\"`").replace('\\', '/')
    base = os.path.basename(clean).lower()
    if base in ('.env.example', '.env.sample'):
        return True
    if base.startswith('.env.example.') or base.startswith('.env.sample.'):
        return True
    return False


def is_node_or_vite_env_var(token: str) -> bool:
    """Kiểm tra token có phải là biến môi trường của Node (process.env) hoặc Vite (import.meta.env) không."""
    clean = token.strip().strip("'\"`").replace('\\', '/').lower()
    if not clean or '/' in clean:
        return False
    if clean in ('process.env', 'import.meta.env'):
        return True
    if clean.startswith('process.env.') or clean.startswith('import.meta.env.'):
        return True
    if '.process.env' in clean or 'import.meta.env' in clean:
        return True
    return False


def is_env_filename(token: str) -> bool:
    """Luật tên tệp env dùng chung cho mọi chỗ trong hook 2:
    Phần tên cuối sau dấu '/' cuối, so không phân biệt hoa thường, thoả một điều:
    - là .env hoặc .envrc;
    - bắt đầu bằng .env., .env- hoặc .env_;
    - kết thúc bằng .env (ví dụ prod.env).
    Miễn .env.example, .env.sample (và .env.example.*, .env.sample.*), cùng process.env / import.meta.env.
    """
    clean = token.strip().strip("'\"`").replace('\\', '/')
    if not clean:
        return False
    if is_node_or_vite_env_var(clean):
        return False
    if is_exempt_env_path(clean):
        return False

    base = os.path.basename(clean).lower()
    if not base:
        return False
    if base in ('.env', '.envrc'):
        return True
    if base.startswith(('.env.', '.env-', '.env_')):
        return True
    if base.endswith('.env'):
        return True
    return False


def extract_env_paths(text: str) -> list[str]:
    """Cắt chữ ở các ranh giới chuẩn và trả về các từ khớp luật tên tệp env."""
    if not text:
        return []
    paths = []
    for tok in TOKEN_BOUNDARY_SPLIT_REGEX.split(text):
        clean = tok.strip().strip("'\"`")
        if clean and is_env_filename(clean):
            paths.append(clean)
    return paths


def has_config_path(text: str) -> bool:
    lower = text.lower()
    return '.config/opc-business-harness' in lower or '.config/aiboss-office' in lower


def is_sensitive_key_path(token: str) -> bool:
    """Detect SSH private keys (~/.ssh/id_* except .pub), *.pem, *.p12, ~/.aws/credentials, ~/.netrc, ~/.config/gh/hosts.yml."""
    if not token:
        return False
    clean = token.strip().strip("'\"`").replace('\\', '/').rstrip('/')
    if not clean:
        return False
    low = clean.lower()
    if low in ('.ssh', '~/.ssh') or low.endswith('/.ssh'):
        return False
    base = os.path.basename(low)
    if not base:
        return False
    if (low.startswith('~/.ssh/') or '/.ssh/' in low or low.startswith('.ssh/')) and base.startswith('id_') and not base.endswith('.pub'):
        return True
    if base.endswith('.pem') or base.endswith('.p12'):
        return True
    if low == '.aws/credentials' or low.endswith('/.aws/credentials'):
        return True
    if base == '.netrc':
        return True
    if low == '.config/gh/hosts.yml' or low.endswith('/.config/gh/hosts.yml'):
        return True
    return False


def extract_sensitive_key_paths(text: str) -> list[str]:
    """Split text on standard token boundaries and return any outside-.env secret key file paths."""
    if not text:
        return []
    hits = []
    for tok in TOKEN_BOUNDARY_SPLIT_REGEX.split(text):
        clean = tok.strip().strip("'\"`")
        if clean and is_sensitive_key_path(clean):
            hits.append(clean)
    return hits


SECRET_FILE_BLOCK_MSG = "Lệnh đọc tệp khoá/chứng chỉ nhạy cảm (~/.ssh/id_*, *.pem, *.p12, ~/.aws/credentials, ~/.netrc, ~/.config/gh/hosts.yml) bị chặn để bảo vệ bí mật vận hành."


def extract_strings(obj):
    """Trích xuất tất cả chuỗi từ cấu trúc JSON đệ quy."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from extract_strings(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from extract_strings(item)


def check_secret_leak(tool_name: str, tool_input: dict, cwd: str) -> str:
    # 1. Kiểm tra sự xuất hiện của các secret patterns trong mọi chuỗi dữ liệu
    for s in extract_strings(tool_input):
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(s):
                return f"Phát hiện chuỗi secret nhạy cảm ({label}). Không được đưa token vào mã nguồn, lệnh hoặc tài liệu."

    # 2. Nếu là công cụ Read, kiểm tra đường dẫn tệp nhạy cảm (chỉ xét chuỗi đường dẫn, không mở tệp)
    if tool_name == "Read":
        file_path = tool_input.get("file_path", "")
        if not file_path or not isinstance(file_path, str):
            return ""
        clean_fp = file_path.strip().strip("'\"`")
        norm_fp = clean_fp.replace('\\', '/')
        base_fp = os.path.basename(norm_fp).lower()

        if has_config_path(norm_fp):
            return "Lệnh truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
        if base_fp in ('meta-page-token', 'hash-salt'):
            return "Lệnh đọc tệp chìa meta-page-token hoặc hash-salt bị chặn để bảo vệ bí mật vận hành."
        if is_env_filename(norm_fp) or extract_env_paths(norm_fp):
            return "Lệnh đọc tệp .env bị chặn. Hãy cấu hình biến môi trường qua môi trường hệ thống an toàn."
        if is_sensitive_key_path(norm_fp):
            return SECRET_FILE_BLOCK_MSG
        return ""

    # 2b. Nếu là công cụ Grep, kiểm tra path và glob nhắm vào tệp/thư mục nhạy cảm
    if tool_name == "Grep":
        path_val = tool_input.get("path", "")
        norm_p = ""
        if path_val and isinstance(path_val, str):
            clean_p = path_val.strip().strip("'\"`")
            norm_p = clean_p.replace('\\', '/')
            base_p = os.path.basename(norm_p).lower()
            if has_config_path(norm_p):
                return "Lệnh Grep truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
            if base_p in ('meta-page-token', 'hash-salt') or 'meta-page-token' in norm_p.lower() or 'hash-salt' in norm_p.lower():
                return "Lệnh Grep trên tệp chìa meta-page-token hoặc hash-salt bị chặn để bảo vệ bí mật vận hành."
            if is_env_filename(norm_p) or extract_env_paths(norm_p):
                return "Lệnh Grep trên tệp .env bị chặn. Hãy cấu hình biến môi trường qua môi trường hệ thống an toàn."
            if is_sensitive_key_path(norm_p):
                return SECRET_FILE_BLOCK_MSG

        glob_val = tool_input.get("glob", "")
        if glob_val and isinstance(glob_val, str):
            clean_g = glob_val.strip().strip("'\"`")
            norm_g = clean_g.replace('\\', '/')
            if has_config_path(norm_g):
                return "Lệnh Grep với glob truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
            if 'meta-page-token' in norm_g.lower() or 'hash-salt' in norm_g.lower():
                return "Lệnh Grep với glob nhắm vào meta-page-token hoặc hash-salt bị chặn để bảo vệ bí mật vận hành."
            stripped_wild = norm_g.rstrip('*?')
            if (is_env_filename(norm_g) or is_env_filename(stripped_wild) or extract_env_paths(norm_g) or re.search(r'(?:^|[/\*])\.env', norm_g, re.IGNORECASE)) and not is_exempt_env_path(norm_g):
                return "Lệnh Grep với glob khớp .env* bị chặn để bảo vệ bí mật vận hành."
            if is_sensitive_key_path(norm_g) or (norm_p and is_sensitive_key_path(norm_p.rstrip('/') + '/' + norm_g.lstrip('/'))):
                return SECRET_FILE_BLOCK_MSG
        return ""

    # 3. Nếu là lệnh Bash, kiểm tra các lệnh đọc .env, .config hoặc tệp chìa meta
    if tool_name == "Bash":
        cmd = tool_input.get("command", "")
        if not cmd or not cmd.strip():
            return ""

        commands, _ = bash_parser.parse_bash_script(cmd, cwd)

        # Chỉ xét các heredoc chảy vào shell/trình thông dịch hoặc tệp vừa ghi được chạy ngay ở lệnh con sau
        heredocs = bash_parser.extract_executed_heredocs(cmd)

        # Kiểm tra heredocs thực thi
        for hd in heredocs:
            if has_config_path(hd):
                return "Lệnh truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
            if extract_env_paths(hd):
                return "Lệnh đọc tệp .env bị chặn. Hãy cấu hình biến môi trường qua môi trường hệ thống an toàn."
            if 'meta-page-token' in hd or 'hash-salt' in hd:
                return "Lệnh đọc/in tệp chìa meta-page-token hoặc hash-salt bị chặn để bảo vệ bí mật vận hành."
            if extract_sensitive_key_paths(hd):
                return SECRET_FILE_BLOCK_MSG

        for sc in commands:
            exe = sc.executable
            words = sc.words

            # A. Kiểm tra redirection trên MỌI lệnh
            for op, target in sc.redirections:
                if has_config_path(target):
                    return "Lệnh truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
                if is_env_filename(target) or extract_env_paths(target):
                    return "Lệnh đọc tệp .env qua chuyển hướng đầu vào bị chặn."
                if 'meta-page-token' in target or 'hash-salt' in target:
                    return "Lệnh đọc/in tệp chìa meta-page-token hoặc hash-salt bị chặn để bảo vệ bí mật vận hành."
                if is_sensitive_key_path(target) or extract_sensitive_key_paths(target):
                    return SECRET_FILE_BLOCK_MSG

            # B. Bỏ qua lệnh echo / printf thuần (không redirection) để cho phép in văn bản hướng dẫn
            if exe in ('echo', 'printf'):
                continue

            # C. Kiểm tra fetch_page_messages hợp lệ
            is_fetcher = False
            if sc.executable in ('python', 'python3') and len(words) > 1:
                arg1 = os.path.basename(words[1].strip("'\""))
                if arg1 == 'fetch_page_messages.py':
                    is_fetcher = True
            elif os.path.basename(sc.executable) == 'fetch_page_messages.py' or sc.raw_executable.endswith('fetch_page_messages.py'):
                is_fetcher = True

            # D. Kiểm tra tệp chìa meta-page-token hoặc hash-salt
            if not is_fetcher:
                for w in words[1:]:
                    clean_w = w.strip("'\"")
                    if 'meta-page-token' in clean_w or 'hash-salt' in clean_w:
                        return "Lệnh đọc/in tệp chìa meta-page-token hoặc hash-salt bị chặn để bảo vệ bí mật vận hành."

            # E. Kiểm tra đường dẫn .env và .config trên các tham số
            for w in words[1:]:
                # Tham số dạng cờ có giá trị gán: --file=.env, -Dpath=.env
                if w.startswith('-') and '=' in w:
                    _, val = w.split('=', 1)
                    if has_config_path(val):
                        return "Lệnh truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
                    if is_env_filename(val) or extract_env_paths(val):
                        return "Lệnh đọc tệp .env bị chặn. Hãy cấu hình biến môi trường qua môi trường hệ thống an toàn."
                    if is_sensitive_key_path(val) or extract_sensitive_key_paths(val):
                        return SECRET_FILE_BLOCK_MSG
                    continue
                elif w.startswith('-'):
                    continue

                if has_config_path(w):
                    return "Lệnh truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
                if is_env_filename(w) or extract_env_paths(w):
                    return "Lệnh đọc tệp .env bị chặn. Hãy cấu hình biến môi trường qua môi trường hệ thống an toàn."
                if is_sensitive_key_path(w) or extract_sensitive_key_paths(w):
                    return SECRET_FILE_BLOCK_MSG

            # F. Kiểm tra executable chính nó (ví dụ: .env làm script thực thi)
            if is_env_filename(sc.raw_executable) or extract_env_paths(sc.raw_executable):
                return "Lệnh đọc tệp .env bị chặn. Hãy cấu hình biến môi trường qua môi trường hệ thống an toàn."
            if has_config_path(sc.raw_executable):
                return "Lệnh truy cập thư mục cấu hình bí mật .config/ bị chặn để bảo vệ bí mật vận hành."
            if is_sensitive_key_path(sc.raw_executable) or extract_sensitive_key_paths(sc.raw_executable):
                return SECRET_FILE_BLOCK_MSG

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

        violation = check_secret_leak(tool_name, tool_input, cwd)
        if violation:
            sys.stderr.write(f"[opc-harness:{HOOK_NAME}] {violation}\n")
            sys.exit(2)

        sys.exit(0)
    except SystemExit:
        raise
    except bash_parser.BashParseError as e:
        sys.stderr.write(f"[opc-harness:{HOOK_NAME}] lỗi cú pháp hoặc nháy chưa khép: {e}, chặn cho chắc.\n")
        sys.exit(2)
    except Exception as e:
        sys.stderr.write(f"[opc-harness:{HOOK_NAME}] lỗi nội bộ hook: {e}, chặn cho chắc\n")
        sys.exit(2)

if __name__ == "__main__":
    main()
