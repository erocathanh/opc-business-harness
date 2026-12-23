#!/usr/bin/env python3
"""Hook 1: block_mass_delete.py
Chặn các lệnh xoá hàng loạt, phá huỷ git, hoặc ghi đè tệp nhật ký.
Tuân thủ đầy đủ kết quả rà soát an toàn chuyên sâu (review 30/09/2026).
"""

import sys
import json
import os
import re

# Nạp module bash_parser dùng chung
HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
if HOOKS_DIR not in sys.path:
    sys.path.insert(0, HOOKS_DIR)

import bash_parser

try:
    import harness_layout as layout
except ImportError:
    import layout

HOOK_NAME = "block_mass_delete"
DIR_DELETE_MSG = "Lệnh này xoá cả thư mục nên bị chặn. Hãy xoá từng tệp cụ thể, hoặc anh chị tự xoá bằng Finder."


def _check_trash_command(words: list, cwd: str) -> str:
    """Block macOS trash calls on directories, globs, multiple files, or nonexistent targets."""
    targets = []
    after_dd = False
    for w in words[1:]:
        if not after_dd:
            if w == '--':
                after_dd = True
                continue
            if w.startswith('-'):
                continue
        clean_w = w.strip("'\"")
        if clean_w:
            targets.append(clean_w)

    if not targets:
        return ""
    if len(targets) > 1:
        return DIR_DELETE_MSG

    target = targets[0]
    if target in ('.', '..') or target.endswith('/'):
        return DIR_DELETE_MSG
    if any(ch in target for ch in ('*', '?', '[')):
        return DIR_DELETE_MSG

    abs_target = os.path.normpath(os.path.join(cwd, os.path.expanduser(target)))
    if os.path.isdir(abs_target):
        return DIR_DELETE_MSG
    # Require an actual existing regular file (or non-dir symlink) so nonexistent dir names cannot slip through.
    is_real_file = os.path.isfile(abs_target) and not os.path.isdir(abs_target)
    if not is_real_file:
        return DIR_DELETE_MSG
    return ""


def _mask_quotes_and_regex(code: str, allow_slash_regex: bool = False) -> str:
    """Replace string/comment (and optional /regex/) interiors with spaces to prevent literal-text false positives."""
    out = []
    n = len(code)
    i = 0
    last_sig = ""
    last_word = ""
    regex_prev_tokens = set("(=~!,;[{(?:&|")
    regex_prev_words = {"if", "unless", "while", "until", "when", "grep", "map", "split", "return", "and", "or", "not", "print"}

    while i < n:
        ch = code[i]
        # Skip single-line '#' comments
        if ch == '#':
            while i < n and code[i] != '\n':
                i += 1
            continue
        # Skip quoted strings while keeping quotes
        if ch in ('"', "'", "`"):
            quote = ch
            out.append(quote)
            i += 1
            while i < n:
                c = code[i]
                if c == '\\' and i + 1 < n:
                    i += 2
                    continue
                if c == quote:
                    out.append(quote)
                    i += 1
                    break
                out.append(' ')
                i += 1
            last_sig = quote
            last_word = ""
            continue
        # Optionally mask Perl/Ruby/JS /pattern/ regex literals (avoiding division)
        if allow_slash_regex and ch == '/' and (not last_sig or last_sig in regex_prev_tokens or last_word in regex_prev_words):
            out.append('/')
            i += 1
            while i < n:
                c = code[i]
                if c == '\\' and i + 1 < n:
                    i += 2
                    continue
                if c == '/':
                    out.append('/')
                    i += 1
                    while i < n and code[i].isalpha():
                        i += 1
                    break
                if c == '\n':
                    break
                out.append(' ')
                i += 1
            last_sig = '/'
            last_word = ""
            continue

        out.append(ch)
        if ch.isalnum() or ch == '_':
            if not (i > 0 and (code[i - 1].isalnum() or code[i - 1] == '_')):
                last_word = ch
            else:
                last_word += ch
            last_sig = ch
        elif not ch.isspace():
            last_sig = ch
            last_word = ""
        i += 1

    return "".join(out)


def _extract_const_str(node) -> str:
    """Return string value for a Constant(str) AST node, else empty string."""
    import ast
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _python_code_deletes_tree(code: str, cwd: str = "") -> bool:
    """Detect shutil.rmtree or destructive os.system / subprocess shell invocations in Python via AST."""
    import ast
    import shlex
    if not code or not code.strip():
        return False
    try:
        tree = ast.parse(code)
    except SyntaxError:
        stripped = _mask_quotes_and_regex(code, allow_slash_regex=False)
        return bool(re.search(r'\b(?:shutil\s*\.\s*rmtree|rmtree|os\s*\.\s*system)\s*\(', stripped))

    rmtree_names = set()
    os_system_names = set()
    subproc_names = set()
    subproc_aliases = {'subprocess'}
    os_aliases = {'os'}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == 'subprocess':
                    subproc_aliases.add(alias.asname or alias.name)
                elif alias.name == 'os':
                    os_aliases.add(alias.asname or alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module == 'shutil':
                for alias in node.names:
                    if alias.name == 'rmtree':
                        rmtree_names.add(alias.asname or alias.name)
            elif node.module == 'os':
                for alias in node.names:
                    if alias.name in ('system', 'popen'):
                        os_system_names.add(alias.asname or alias.name)
            elif node.module == 'subprocess':
                for alias in node.names:
                    if alias.name in ('run', 'call', 'check_call', 'check_output', 'Popen'):
                        subproc_names.add(alias.asname or alias.name)

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Attribute) and fn.attr == 'rmtree':
                return True
            if isinstance(fn, ast.Name) and fn.id in rmtree_names:
                return True

            is_os_exec = (
                (isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name)
                 and fn.value.id in os_aliases and fn.attr in ('system', 'popen'))
                or (isinstance(fn, ast.Name) and fn.id in os_system_names)
            )
            if is_os_exec:
                if node.args:
                    s_arg = _extract_const_str(node.args[0])
                    if s_arg:
                        if check_command(s_arg, cwd):
                            return True
                    else:
                        return True
                continue

            is_subproc = (
                (isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name)
                 and fn.value.id in subproc_aliases and fn.attr in ('run', 'call', 'check_call', 'check_output', 'Popen'))
                or (isinstance(fn, ast.Name) and fn.id in subproc_names)
            )
            if is_subproc:
                cmd_arg = node.args[0] if node.args else None
                if cmd_arg is None:
                    for kw in node.keywords:
                        if kw.arg == 'args':
                            cmd_arg = kw.value
                            break
                if cmd_arg is not None:
                    s_arg = _extract_const_str(cmd_arg)
                    if s_arg:
                        if check_command(s_arg, cwd):
                            return True
                    elif isinstance(cmd_arg, (ast.List, ast.Tuple)):
                        items = [_extract_const_str(el) for el in cmd_arg.elts]
                        if all(isinstance(x, str) and x for x in items):
                            rebuilt = " ".join(shlex.quote(x) for x in items)
                            if check_command(rebuilt, cwd):
                                return True
                        elif any(x in ('rm', 'trash', '/usr/bin/trash', 'rsync', 'find') for x in items):
                            return True
    return False


def _osascript_deletes_via_finder(code: str) -> bool:
    """Block AppleScript asking Finder to delete / move to trash / empty trash without flagging display notifications."""
    raw = re.sub(r'--[^\n]*', '', code or "")
    stripped = _mask_quotes_and_regex(raw, allow_slash_regex=False).lower()
    # Notice 'tell application "Finder"' keeps quotes empty in stripped; check raw for Finder target outside display strings.
    raw_no_comments = re.sub(r'--[^\n]*', '', code or "")
    has_finder = bool(re.search(r'(?i)\b(?:tell|using\s+terms\s+from)\s+application\s+"Finder"', raw_no_comments))
    if not has_finder:
        return False
    return bool(re.search(r'\b(?:delete|empty\s+trash)\b|\bmove\b.*\bto\s+trash\b', stripped))


def _perl_code_deletes_tree(code: str, flags: list) -> bool:
    """Detect File::Path rmtree / remove_tree calls in Perl without flagging regex literals like /rmtree/."""
    has_file_path_flag = any(f.startswith('-MFile::Path') for f in flags)
    stripped = _mask_quotes_and_regex(code or "", allow_slash_regex=True)
    if re.search(r'\buse\s+File::Path\b', stripped):
        return True
    if re.search(r'\bFile::Path\s*::\s*(?:rmtree|remove_tree)\b', stripped):
        return True
    if re.search(r'\b(?:rmtree|remove_tree)\b', stripped):
        return True
    if has_file_path_flag and re.search(r'\b(?:rmtree|remove_tree)\b', stripped):
        return True
    return False


def _ruby_code_deletes_tree(code: str) -> bool:
    """Detect FileUtils recursive deletion calls in Ruby outside string/regex literals."""
    stripped = _mask_quotes_and_regex(code or "", allow_slash_regex=True)
    return bool(re.search(r'\b(?:FileUtils\s*\.\s*(?:rm_rf|rm_r|rmtree|remove_dir|remove_entry_secure)|rm_rf|rm_r)\b', stripped))


def _node_code_deletes_tree(code: str) -> bool:
    """Detect fs recursive deletion calls (rmSync/rmdirSync/fs.rm) in Node.js outside string/comment literals."""
    raw = re.sub(r'/\*.*?\*/', ' ', code or "", flags=re.DOTALL)
    raw = re.sub(r'//[^\n]*', '', raw)
    stripped = _mask_quotes_and_regex(raw, allow_slash_regex=False)
    if re.search(r'\b(?:rmSync|rmdirSync)\s*\(', stripped):
        return True
    if re.search(r'\b(?:fs(?:\s*\.\s*promises)?|promises)\s*\.\s*rm\s*\(', stripped):
        return True
    return False


def _extract_flag_codes(words: list, short_chars: str, long_prefixes: tuple = ()) -> tuple:
    """Collect (flags, code_snippets) for -c / -e / --eval style inline script flags."""
    flags = []
    codes = []
    idx = 1
    while idx < len(words):
        w = words[idx]
        matched_long = False
        for lp in long_prefixes:
            if w == lp and idx + 1 < len(words):
                flags.append(w)
                codes.append(words[idx + 1])
                idx += 2
                matched_long = True
                break
            if w.startswith(lp + '='):
                flags.append(lp)
                codes.append(w.split('=', 1)[1])
                idx += 1
                matched_long = True
                break
        if matched_long:
            continue
        if w.startswith('-') and not w.startswith('--'):
            flags.append(w)
            pos = -1
            for ci, ch in enumerate(w[1:], start=1):
                if ch in short_chars:
                    pos = ci
                    break
            if pos != -1:
                if pos + 1 < len(w):
                    codes.append(w[pos + 1:])
                elif idx + 1 < len(words):
                    codes.append(words[idx + 1])
                    idx += 2
                    continue
        idx += 1
    return flags, codes


def _check_inline_runtime(exe: str, words: list, cwd: str = "") -> str:
    """Inspect python/perl/ruby/node/osascript inline execution flags (-c/-e) for directory-tree deletion."""
    if exe == 'python' or exe.startswith('python3'):
        _, codes = _extract_flag_codes(words, 'c')
        for code in codes:
            if _python_code_deletes_tree(code, cwd):
                return DIR_DELETE_MSG
    elif exe.startswith('perl'):
        flags, codes = _extract_flag_codes(words, 'eE')
        for code in codes:
            if _perl_code_deletes_tree(code, flags):
                return DIR_DELETE_MSG
    elif exe.startswith('ruby'):
        _, codes = _extract_flag_codes(words, 'e')
        for code in codes:
            if _ruby_code_deletes_tree(code):
                return DIR_DELETE_MSG
    elif exe in ('node', 'nodejs'):
        _, codes = _extract_flag_codes(words, 'ep', ('--eval', '--print'))
        for code in codes:
            if _node_code_deletes_tree(code):
                return DIR_DELETE_MSG
    elif exe == 'osascript':
        _, codes = _extract_flag_codes(words, 'e')
        combined = "\n".join(codes)
        if _osascript_deletes_via_finder(combined):
            return DIR_DELETE_MSG
    return ""


def _detect_heredoc_runner(header_line: str) -> str:
    """Identify the script interpreter receiving a non-file heredoc on stdin (directly or via pipe)."""
    cleaned = bash_parser.HEREDOC_OPEN_REGEX.sub("", header_line).strip()
    pipe_parts = [p.strip() for p in cleaned.split("|") if p.strip()]
    if not pipe_parts:
        return ""
    candidate_seg = pipe_parts[-1] if len(pipe_parts) >= 2 else pipe_parts[0]
    toks = bash_parser.split_shell_tokens(candidate_seg)
    idx = 0
    while idx < len(toks) and '=' in toks[idx] and not toks[idx].startswith('-'):
        idx += 1
    if idx >= len(toks):
        return ""
    first = os.path.basename(toks[idx].strip("'\"").lstrip('\\')).lower()
    if len(pipe_parts) == 1 and first in bash_parser.EXEMPT_PRINT_COMMANDS:
        return ""
    return first


def _check_executed_heredocs_b1(cmd: str, cwd: str) -> str:
    """Check heredocs piped/fed into script interpreters (e.g. python3 - <<'E') without blocking doc heredocs."""
    lines = cmd.splitlines()
    cmd_active, heredoc_written_files, _ = bash_parser.split_heredocs_detailed(cmd)

    # Scan non-file heredocs directly with knowledge of their stdin runner.
    in_hd = False
    hd_delim = ""
    hd_strip_tabs = False
    hd_runner = ""
    hd_flags = []
    hd_lines = []

    for line in lines:
        if in_hd:
            check_line = line.lstrip('\t') if hd_strip_tabs else line
            if check_line.strip() == hd_delim:
                body = "\n".join(hd_lines)
                if hd_runner:
                    if hd_runner == 'python' or hd_runner.startswith('python3'):
                        if _python_code_deletes_tree(body, cwd):
                            return DIR_DELETE_MSG
                    elif hd_runner.startswith('perl'):
                        if _perl_code_deletes_tree(body, hd_flags):
                            return DIR_DELETE_MSG
                    elif hd_runner.startswith('ruby'):
                        if _ruby_code_deletes_tree(body):
                            return DIR_DELETE_MSG
                    elif hd_runner in ('node', 'nodejs'):
                        if _node_code_deletes_tree(body):
                            return DIR_DELETE_MSG
                    elif hd_runner == 'osascript':
                        if _osascript_deletes_via_finder(body):
                            return DIR_DELETE_MSG
                    elif hd_runner in ('sh', 'bash', 'zsh', 'ksh'):
                        reason = check_command(body, cwd)
                        if reason:
                            return reason
                in_hd = False
                hd_delim = ""
                hd_runner = ""
                hd_flags = []
                hd_lines = []
            else:
                hd_lines.append(line)
        else:
            m = bash_parser.HEREDOC_OPEN_REGEX.search(line)
            if m:
                target_file = bash_parser.extract_heredoc_file_write_target(line)
                in_hd = True
                hd_strip_tabs = (m.group(1) == "-")
                hd_delim = m.group(3)
                hd_runner = "" if target_file else _detect_heredoc_runner(line)
                hd_flags = bash_parser.split_shell_tokens(line)
                hd_lines = []

    # Also catch write-then-run file heredocs returned by extract_executed_heredocs.
    if heredoc_written_files:
        cmd_joined = re.sub(r'\\\s*\n', ' ', cmd_active)
        for raw_sub in re.split(r'&&|\|\||;|\||\n', cmd_joined):
            sub = raw_sub.strip()
            if not sub:
                continue
            script_arg = bash_parser.get_executed_script_arg(sub)
            if not script_arg:
                continue
            hd_body = bash_parser.find_heredoc_body_for_script(script_arg, heredoc_written_files)
            if not hd_body:
                continue
            runner_toks = bash_parser.split_shell_tokens(sub)
            runner_exe = os.path.basename(runner_toks[0].strip("'\"").lstrip('\\')).lower() if runner_toks else ""
            if runner_exe == 'python' or runner_exe.startswith('python3') or script_arg.endswith('.py'):
                if _python_code_deletes_tree(hd_body, cwd):
                    return DIR_DELETE_MSG
            elif runner_exe.startswith('perl') or script_arg.endswith('.pl'):
                if _perl_code_deletes_tree(hd_body, runner_toks):
                    return DIR_DELETE_MSG
            elif runner_exe.startswith('ruby') or script_arg.endswith('.rb'):
                if _ruby_code_deletes_tree(hd_body):
                    return DIR_DELETE_MSG
            elif runner_exe in ('node', 'nodejs') or script_arg.endswith(('.js', '.mjs')):
                if _node_code_deletes_tree(hd_body):
                    return DIR_DELETE_MSG
            else:
                reason = check_command(hd_body, cwd)
                if reason:
                    return reason

    return ""


def check_command(cmd: str, cwd: str) -> str:
    """Kiểm tra một chuỗi lệnh bash. Trả về lý do chặn nếu vi phạm, rỗng nếu an toàn."""
    if not cmd or not cmd.strip():
        return ""

    heredoc_violation = _check_executed_heredocs_b1(cmd, cwd)
    if heredoc_violation:
        return heredoc_violation

    commands, _ = bash_parser.parse_bash_script(cmd, cwd)

    for sc in commands:
        exe = sc.executable
        words = sc.words

        # 0. Block directory/glob deletion via macOS trash and inline scripting runtimes
        if exe == 'trash':
            reason = _check_trash_command(words, sc.cwd)
            if reason:
                return reason
            continue

        runtime_violation = _check_inline_runtime(exe, words, sc.cwd)
        if runtime_violation:
            return runtime_violation

        # 0b. Block rsync --delete variants (destructive sync)
        if exe == 'rsync':
            for w in words[1:]:
                if w == '--':
                    break
                if w == '--del' or w == '--delete' or w.startswith('--delete-'):
                    return DIR_DELETE_MSG

        # 1. Kiểm tra lệnh rm với tuỳ chọn đệ quy (-r/-R/--recursive)
        if exe == 'rm':
            for w in words[1:]:
                if w == '--recursive':
                    return "Lệnh rm có tuỳ chọn đệ quy (-r/-R/--recursive) bị chặn. Hãy xoá từng tệp cụ thể không đệ quy."
                if w.startswith('-') and not w.startswith('--'):
                    if 'r' in w or 'R' in w:
                        return "Lệnh rm có tuỳ chọn đệ quy (-r/-R/--recursive) bị chặn. Hãy xoá từng tệp cụ thể không đệ quy."

        # Kiểm tra qua xargs rm -r
        elif exe == 'xargs':
            idx = 1
            x_flags_with_val = {'-n', '-I', '-s', '-P', '-L', '-E', '-d', '--max-args', '--max-procs', '--max-chars', '--delimiter'}
            sub_exe = None
            while idx < len(words):
                w = words[idx]
                if w in x_flags_with_val:
                    idx += 2
                    continue
                if any(w.startswith(f + '=') for f in ('--max-args', '--max-procs', '--max-chars', '--delimiter')) or (w.startswith('-') and len(w) > 2 and w[1] in 'nIsPLEd'):
                    idx += 1
                    continue
                if w.startswith('-'):
                    idx += 1
                    continue
                sub_exe = os.path.basename(w.lstrip('\\'))
                break
            if sub_exe == 'rm':
                for w in words[1:]:
                    if w == '--recursive' or (w.startswith('-') and not w.startswith('--') and ('r' in w or 'R' in w)):
                        return "Lệnh rm có tuỳ chọn đệ quy (-r/-R/--recursive) qua xargs bị chặn. Hãy xoá từng tệp cụ thể không đệ quy."
            elif sub_exe == 'trash':
                return DIR_DELETE_MSG
            elif sub_exe == 'rsync':
                for w in words[1:]:
                    if w == '--del' or w == '--delete' or w.startswith('--delete-'):
                        return DIR_DELETE_MSG

        # 2. Kiểm tra lệnh find -delete hoặc find -exec rm/trash
        elif exe == 'find':
            if '-delete' in words:
                return "Lệnh find ... -delete bị chặn để tránh xoá hàng loạt. Hãy kiểm tra danh sách tệp trước."
            for idx, w in enumerate(words):
                if w in ('-exec', '-execdir') and idx + 1 < len(words):
                    exec_cmd = os.path.basename(words[idx + 1].lstrip('\\'))
                    if exec_cmd == 'rm':
                        return "Lệnh find -exec gọi rm bị chặn để tránh xoá hàng loạt."
                    if exec_cmd == 'trash':
                        return DIR_DELETE_MSG

        # 3. Kiểm tra git reset --hard, git clean -f/--force, git push --force/-f
        elif exe == 'git':
            # Tìm subcommand của git (bỏ qua cờ global như -C, -c, --git-dir)
            w_idx = 1
            subcmd = None
            while w_idx < len(words):
                w = words[w_idx]
                if w in ('-C', '-c', '--git-dir', '--work-tree'):
                    w_idx += 2
                    continue
                if w.startswith('-'):
                    w_idx += 1
                    continue
                subcmd = w
                subcmd_args = words[w_idx + 1:]
                break

            if subcmd == 'reset':
                if '--hard' in subcmd_args:
                    return "Lệnh git reset --hard bị chặn để bảo vệ lịch sử làm việc. Hãy dùng git checkout hoặc stash."
            elif subcmd == 'clean':
                for a in subcmd_args:
                    if a == '--force':
                        return "Lệnh git clean -f/--force bị chặn để tránh mất tệp chưa commit. Hãy xoá tệp cụ thể bằng tay."
                    if a.startswith('-') and not a.startswith('--') and 'f' in a:
                        return "Lệnh git clean -f/--force bị chặn để tránh mất tệp chưa commit. Hãy xoá tệp cụ thể bằng tay."
            elif subcmd == 'push':
                for a in subcmd_args:
                    if a in ('--force', '--force-with-lease') or a.startswith('--force-with-lease'):
                        return "Lệnh git push --force bị chặn để bảo vệ nhánh từ xa."
                    if a == '--delete':
                        return "Lệnh git push --delete xoá nhánh từ xa bị chặn."
                    if a.startswith('-') and not a.startswith('--'):
                        if 'f' in a:
                            return "Lệnh git push --force bị chặn để bảo vệ nhánh từ xa."
                        if 'd' in a:
                            return "Lệnh git push -d xoá nhánh từ xa bị chặn."
                    if a.startswith('+') and len(a) > 1:
                        return "Lệnh git push có refspec mở đầu bằng + (ép đẩy nhánh) bị chặn để bảo vệ nhánh từ xa."
                    if a.startswith(':') and len(a) > 1:
                        return "Lệnh git push :nhánh xoá nhánh từ xa bị chặn."
            elif subcmd == 'branch':
                has_force = False
                has_del = False
                for a in subcmd_args:
                    if a == '-D' or (a.startswith('-') and not a.startswith('--') and 'D' in a):
                        return "Lệnh git branch -D xoá ép buộc nhánh bị chặn. Hãy dùng git branch -d khi nhánh đã được gộp an toàn."
                    if a in ('-f', '--force') or (a.startswith('-') and not a.startswith('--') and 'f' in a):
                        has_force = True
                    if a in ('-d', '--delete') or (a.startswith('-') and not a.startswith('--') and 'd' in a):
                        has_del = True
                if has_force and has_del:
                    return "Lệnh git branch xoá ép buộc nhánh (-d -f) bị chặn. Hãy dùng git branch -d khi nhánh đã được gộp an toàn."

        # 4. Kiểm tra ghi đè nhật ký bằng > hoặc 1> (cho phép nối thêm >> hoặc 1>>)
        for op, target in sc.redirections:
            if op in ('>', '1>'):
                clean_target = target.strip("'\"")
                target_base = os.path.basename(clean_target)
                if layout.is_channel_file(target_base):
                    return f"Ghi đè bằng dấu > vào {target_base} bị chặn. Tệp nhật ký chỉ được phép nối thêm bằng >>."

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

        tool_input = data.get("tool_input", {})
        cmd = tool_input.get("command", "")
        cwd = data.get("cwd", os.getcwd())

        if not cmd:
            sys.exit(0)

        violation = check_command(cmd, cwd)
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
