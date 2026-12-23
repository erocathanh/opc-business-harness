#!/usr/bin/env python3
# Use raw docstring so backslash examples like \cmd do not trigger SyntaxWarning.
r"""
bash_parser.py — Bộ phân tích cú pháp Bash dùng chung cho các hook của opc-business-harness.
Tuân thủ tiêu chuẩn POSIX / Bash cơ bản, hỗ trợ:
- Tách pipeline, compound commands (;, &&, ||, |, newline) an toàn, tôn trọng nháy và escape.
- Bóc tách command substitution $(...), `...` (chỉ ngoài nháy đơn).
- Bóc tách heredoc (<<EOF ... EOF, <<'EOF' ... EOF).
- Phân biệt toán tử chuyển hướng (>, >>, <) với chuỗi có nháy ('>', "<").
- Bóc tách wrappers: command (-p), env, sudo, \cmd, đường dẫn tuyệt đối /bin/cmd.
- Bóc tách control flow (then, do, else, elif) và subshell (cmd).
- Đệ quy phân tích sh/bash/zsh cờ gộp (-lc, -c, -ec), eval.
- Theo dõi cd (-P, -L, --) cập nhật working directory.
- Theo dõi ln -s (giải target tương đối từ dirname của link).
- Chuẩn hoá đường dẫn (expanduser, normpath, realpath).
- Trích xuất write targets cho các lệnh sửa/ghi file phổ biến.
- Báo lỗi cú pháp khi nháy chưa khép (fail-closed).
"""

import os
import sys
import re
import shlex
from typing import List, Tuple, Dict, Any, Optional

try:
    import harness_layout as layout
except ImportError:
    try:
        import layout
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import harness_layout as layout
        except ImportError:
            import layout


class BashParseError(Exception):
    """Lỗi cú pháp hoặc unclosed quote cần fail-closed."""
    pass

class SimpleCommand:
    def __init__(self, raw_str: str, cwd: str):
        self.raw_str = raw_str.strip()
        self.cwd = cwd
        self.words: List[str] = []
        self.executable: str = ""
        self.raw_executable: str = ""
        self.redirections: List[Tuple[str, str]] = [] # list of (op, target) e.g. ('>', 'file.txt')
        self.env_vars: Dict[str, str] = {}
        self.parse()

    def parse(self):
        tokens, redirs = tokenize_command(self.raw_str)
        self.redirections = redirs

        # Bỏ qua các từ khoá điều khiển shell nếu đứng đầu (then, do, else, elif, if, fi)
        while tokens and tokens[0].lower() in ('then', 'do', 'else', 'elif', 'fi', 'done', 'time'):
            tokens = tokens[1:]

        # Lọc biến môi trường đầu lệnh: FOO=BAR cmd ...
        idx = 0
        while idx < len(tokens):
            tok = tokens[idx]
            if re.match(r'^[A-Za-z_][A-Za-z0-9_]*=.*$', tok) and not self.executable:
                if '=' in tok:
                    k, v = tok.split('=', 1)
                    self.env_vars[k] = v
                idx += 1
            else:
                break

        remaining_tokens = tokens[idx:]
        if not remaining_tokens:
            return

        # Bóc tách wrapper (command, env, sudo, exec, builtin, \)
        w_idx = 0
        while w_idx < len(remaining_tokens):
            w = remaining_tokens[w_idx]
            clean_w = w.lstrip('\\')
            base_w = os.path.basename(clean_w).lower()

            if base_w in ('builtin', 'exec'):
                w_idx += 1
                continue
            elif base_w == 'command':
                w_idx += 1
                # command hỗ trợ cờ -p, -v, -V
                while w_idx < len(remaining_tokens) and remaining_tokens[w_idx].startswith('-'):
                    w_idx += 1
                continue
            elif base_w == 'sudo':
                w_idx += 1
                while w_idx < len(remaining_tokens) and remaining_tokens[w_idx].startswith('-'):
                    w_idx += 1
                continue
            elif base_w == 'env':
                w_idx += 1
                while w_idx < len(remaining_tokens):
                    cur = remaining_tokens[w_idx]
                    if cur.startswith('-') or ('=' in cur and not cur.startswith('=')):
                        w_idx += 1
                    else:
                        break
                continue
            else:
                break

        self.words = remaining_tokens[w_idx:]
        if self.words:
            first = self.words[0].lstrip('\\')
            # Nếu bắt đầu bằng subshell ( ví dụ (rm -rf ...)
            if first.startswith('('):
                first = first.lstrip('(')
            self.raw_executable = first
            self.executable = os.path.basename(first).lower()

def tokenize_command(cmd_str: str) -> Tuple[List[str], List[Tuple[str, str]]]:
    """
    Tách các word tokens và toán tử chuyển hướng ngoài nháy.
    Đảm bảo:
    - '>' trong nháy đơn/kép là word token, không phải redirection.
    - > hoặc >> hoặc 1> ngoài nháy là redirection.
    - Nháy không khép sẽ raise BashParseError.
    """
    tokens: List[str] = []
    redirections: List[Tuple[str, str]] = []

    chars = list(cmd_str)
    length = len(chars)
    i = 0

    current_word = []
    in_single = False
    in_double = False
    escaped = False

    def flush_word():
        nonlocal current_word
        if current_word:
            tokens.append(''.join(current_word))
            current_word = []

    while i < length:
        ch = chars[i]

        if escaped:
            current_word.append(ch)
            escaped = False
            i += 1
            continue

        if ch == '\\' and not in_single:
            escaped = True
            i += 1
            continue

        if ch == "'" and not in_double:
            in_single = not in_single
            i += 1
            continue

        if ch == '"' and not in_single:
            in_double = not in_double
            i += 1
            continue

        if not in_single and not in_double:
            if ch.isspace():
                flush_word()
                i += 1
                continue

            # Kiểm tra redirection ngoài nháy: >, >>, >|, <, N>, N>>, N>|, N<
            # Xét xem ký tự này có phải là bắt đầu toán tử redirection không
            is_redir = False
            op = ""
            step = 0

            if ch in ('>', '<'):
                if i + 1 < length and chars[i:i+2] == ['>', '>']:
                    op = '>>'
                    step = 2
                elif i + 1 < length and chars[i:i+2] == ['>', '|']:
                    op = '>|'
                    step = 2
                else:
                    op = ch
                    step = 1
                is_redir = True

            elif ch.isdigit() and not current_word:
                # Ví dụ 1>, 2>, 0<, 1>>, 2>|, 3>, 3>>
                d_end = i
                while d_end < length and chars[d_end].isdigit():
                    d_end += 1
                if d_end < length and chars[d_end] in ('>', '<'):
                    fd_str = ''.join(chars[i:d_end])
                    if d_end + 1 < length and chars[d_end:d_end+2] == ['>', '>']:
                        op = fd_str + '>>'
                        step = (d_end - i) + 2
                    elif d_end + 1 < length and chars[d_end:d_end+2] == ['>', '|']:
                        op = fd_str + '>|'
                        step = (d_end - i) + 2
                    else:
                        op = fd_str + chars[d_end]
                        step = (d_end - i) + 1
                    is_redir = True

            if is_redir:
                flush_word()
                i += step
                # Đọc target của redirection (bỏ qua khoảng trắng)
                while i < length and chars[i].isspace():
                    i += 1

                target_chars = []
                t_in_single = False
                t_in_double = False
                t_escaped = False

                while i < length:
                    tch = chars[i]
                    if t_escaped:
                        target_chars.append(tch)
                        t_escaped = False
                        i += 1
                        continue
                    if tch == '\\' and not t_in_single:
                        t_escaped = True
                        i += 1
                        continue
                    if tch == "'" and not t_in_double:
                        t_in_single = not t_in_single
                        i += 1
                        continue
                    if tch == '"' and not t_in_single:
                        t_in_double = not t_in_double
                        i += 1
                        continue
                    if not t_in_single and not t_in_double:
                        if tch.isspace() or tch in (';', '&', '|', '>', '<'):
                            break
                    target_chars.append(tch)
                    i += 1

                target_str = ''.join(target_chars)
                if target_str:
                    redirections.append((op, target_str))
                continue

        current_word.append(ch)
        i += 1

    if in_single or in_double or escaped:
        raise BashParseError("Unclosed quote or trailing escape in command")

    flush_word()
    return tokens, redirections

def split_compound_commands(full_cmd: str) -> List[Tuple[str, Optional[str]]]:
    """
    Tách chuỗi lệnh bash thành các đơn vị lệnh đơn + toán tử liên kết.
    Hỗ trợ:
    - Quoting ', ", escape.
    - Heredoc <<EOF / <<'EOF'.
    - Bỏ qua command substitution trong nháy đơn.
    - Báo lỗi nếu nháy chưa đóng.
    """
    results: List[Tuple[str, Optional[str]]] = []

    lines = full_cmd.splitlines(keepends=True)
    current_cmd = []

    in_single = False
    in_double = False
    escaped = False
    subshell_depth = 0
    backtick = False

    heredoc_delim = None

    for line in lines:
        # Nếu đang trong heredoc body
        if heredoc_delim is not None:
            stripped = line.strip()
            if stripped == heredoc_delim:
                # Kết thúc heredoc
                heredoc_delim = None
            continue

        chars = list(line)
        length = len(chars)
        i = 0

        while i < length:
            ch = chars[i]

            if escaped:
                current_cmd.append(ch)
                escaped = False
                i += 1
                continue

            if ch == '\\' and not in_single:
                escaped = True
                current_cmd.append(ch)
                i += 1
                continue

            if ch == "'" and not in_double:
                in_single = not in_single
                current_cmd.append(ch)
                i += 1
                continue

            if ch == '"' and not in_single:
                in_double = not in_double
                current_cmd.append(ch)
                i += 1
                continue

            if not in_single and not in_double:
                # Comment
                if ch == '#' and (i == 0 or chars[i-1].isspace()):
                    break

                # Heredoc detection: <<EOF, <<'EOF', <<"EOF", <<-EOF
                if ch == '<' and i + 1 < length and chars[i+1] == '<':
                    # Đọc delimiter
                    hd_idx = i + 2
                    if hd_idx < length and chars[hd_idx] == '-':
                        hd_idx += 1
                    while hd_idx < length and chars[hd_idx].isspace():
                        hd_idx += 1
                    delim_chars = []
                    while hd_idx < length and not chars[hd_idx].isspace() and chars[hd_idx] not in (';', '&', '|'):
                        delim_chars.append(chars[hd_idx])
                        hd_idx += 1
                    raw_delim = ''.join(delim_chars).strip("'\"")
                    if raw_delim:
                        heredoc_delim = raw_delim
                    current_cmd.extend(chars[i:hd_idx])
                    i = hd_idx
                    continue

                # Command substitution $(...) ngoài nháy đơn
                if ch == '$' and i + 1 < length and chars[i+1] == '(':
                    subshell_depth += 1
                    current_cmd.append(ch)
                    current_cmd.append(chars[i+1])
                    i += 2
                    continue

                if ch == ')' and subshell_depth > 0:
                    subshell_depth -= 1
                    current_cmd.append(ch)
                    i += 1
                    continue

                # Backtick ngoài nháy đơn
                if ch == '`':
                    backtick = not backtick
                    current_cmd.append(ch)
                    i += 1
                    continue

                if subshell_depth > 0 or backtick:
                    current_cmd.append(ch)
                    i += 1
                    continue

                # Toán tử chuyển hướng ghi đè >| (không phải ống |)
                if ch == '>' and i + 1 < length and chars[i+1] == '|':
                    current_cmd.append(ch)
                    current_cmd.append(chars[i+1])
                    i += 2
                    continue

                # Toán tử phân tách: &&, ||, ;, |, \n, &
                op = None
                if i + 1 < length and chars[i:i+2] in (['&', '&'], ['|', '|'], ['|', '&']):
                    op = ''.join(chars[i:i+2])
                    step = 2
                elif ch in (';', '|', '\n', '&'):
                    op = ch
                    step = 1

                if op is not None:
                    seg = ''.join(current_cmd).strip()
                    if seg:
                        results.append((seg, op))
                    current_cmd = []
                    i += step
                    continue

            current_cmd.append(ch)
            i += 1

    if in_single or in_double or escaped or backtick or subshell_depth > 0:
        raise BashParseError("Unclosed quote or syntax structure in command")

    remaining = ''.join(current_cmd).strip()
    if remaining:
        results.append((remaining, None))

    return results

def extract_substitutions_safe(cmd_str: str) -> List[str]:
    """
    Trích xuất command substitutions $(...) hoặc `...`
    CHỈ KHI CHÚNG NẰM NGOÀI NHÁY ĐƠN!
    """
    subs: List[str] = []
    chars = list(cmd_str)
    length = len(chars)
    i = 0

    in_single = False
    in_double = False
    escaped = False

    while i < length:
        ch = chars[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if ch == '\\' and not in_single:
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            i += 1
            continue

        if not in_single:
            # $(...)
            if ch == '$' and i + 1 < length and chars[i+1] == '(':
                depth = 1
                sub_chars = []
                j = i + 2
                s_single = False
                s_double = False
                s_esc = False
                while j < length:
                    c = chars[j]
                    if s_esc:
                        sub_chars.append(c)
                        s_esc = False
                        j += 1
                        continue
                    if c == '\\' and not s_single:
                        s_esc = True
                        sub_chars.append(c)
                        j += 1
                        continue
                    if c == "'" and not s_double:
                        s_single = not s_single
                        sub_chars.append(c)
                        j += 1
                        continue
                    if c == '"' and not s_single:
                        s_double = not s_double
                        sub_chars.append(c)
                        j += 1
                        continue
                    if not s_single and not s_double:
                        if c == '$' and j + 1 < length and chars[j+1] == '(':
                            depth += 1
                        elif c == ')':
                            depth -= 1
                            if depth == 0:
                                j += 1
                                break
                    sub_chars.append(c)
                    j += 1
                subs.append(''.join(sub_chars))
                i = j
                continue

            # `...`
            if ch == '`':
                sub_chars = []
                j = i + 1
                b_esc = False
                while j < length:
                    c = chars[j]
                    if b_esc:
                        sub_chars.append(c)
                        b_esc = False
                        j += 1
                        continue
                    if c == '\\':
                        b_esc = True
                        sub_chars.append(c)
                        j += 1
                        continue
                    if c == '`':
                        j += 1
                        break
                    sub_chars.append(c)
                    j += 1
                subs.append(''.join(sub_chars))
                i = j
                continue

        i += 1

    return subs

def parse_bash_script(full_cmd: str, initial_cwd: str) -> Tuple[List[SimpleCommand], Dict[str, str]]:
    """
    Phân tích toàn diện một lệnh bash.
    Theo dõi cd và ln -s.
    Phân tích substitution theo đúng cwd thời điểm thực thi.
    """
    commands: List[SimpleCommand] = []
    symlinks: Dict[str, str] = {}
    current_cwd = initial_cwd

    # Tách các segments
    segments = split_compound_commands(full_cmd)

    for seg_text, op in segments:
        clean_seg = seg_text.strip()
        if not clean_seg:
            continue

        # 1. Nếu segment chứa substitution $(...) ngoài nháy đơn:
        # Phân tích substitutions với current_cwd hiện tại!
        subs = extract_substitutions_safe(clean_seg)
        for sub in subs:
            sub_list, sub_links = parse_bash_script(sub, current_cwd)
            commands.extend(sub_list)
            symlinks.update(sub_links)

        # 2. Xử lý subshell: ( ... )
        if clean_seg.startswith('(') and clean_seg.endswith(')'):
            inner = clean_seg[1:-1].strip()
            sub_list, sub_links = parse_bash_script(inner, current_cwd)
            commands.extend(sub_list)
            symlinks.update(sub_links)
            continue

        cmd = SimpleCommand(clean_seg, current_cwd)
        cmd.symlinks = dict(symlinks)
        commands.append(cmd)

        # Xử lý `cd`: bỏ qua các cờ -P, -L, --
        if cmd.executable == 'cd' and cmd.words:
            dest = ""
            for w in cmd.words[1:]:
                if w in ('-P', '-L', '--'):
                    continue
                if not w.startswith('-'):
                    dest = w
                    break
            if dest and dest not in ('-',):
                new_dir = os.path.normpath(os.path.join(current_cwd, os.path.expanduser(dest)))
                current_cwd = new_dir

        # Xử lý `ln -s`: giải target tương đối từ dirname của link
        if cmd.executable == 'ln' and cmd.words:
            flags = []
            non_flags = []
            after_dd = False
            for w in cmd.words[1:]:
                if not after_dd:
                    if w == '--':
                        after_dd = True
                        continue
                    if w.startswith('-'):
                        flags.append(w)
                        continue
                clean_w = w.strip("'\"")
                if clean_w:
                    non_flags.append(clean_w)

            is_symbolic = any(f == '--symbolic' or (not f.startswith('--') and 's' in f) for f in flags)
            if is_symbolic and len(non_flags) >= 1:
                src_target = non_flags[0]
                link_name = non_flags[1] if len(non_flags) >= 2 else os.path.basename(src_target.rstrip('/'))

                if link_name:
                    abs_link = os.path.normpath(os.path.join(current_cwd, os.path.expanduser(link_name)))
                    link_dir = os.path.dirname(abs_link)

                    # Nếu target là tương đối: giải từ link_dir!
                    if not os.path.isabs(src_target):
                        abs_src = os.path.normpath(os.path.join(link_dir, os.path.expanduser(src_target)))
                    else:
                        abs_src = os.path.normpath(os.path.expanduser(src_target))

                    symlinks[abs_link] = abs_src
                    symlinks[link_name] = abs_src

        # Xử lý đệ quy cho sh -c, bash -c, zsh -c, eval (kể cả cờ gộp như -lc, -ec)
        if cmd.executable in ('sh', 'bash', 'zsh', 'ksh') and len(cmd.words) > 1:
            for c_idx, w in enumerate(cmd.words[1:], start=1):
                # Nhận cờ có chứa 'c' (ví dụ -c, -lc, -ec, -xc)
                if w.startswith('-') and 'c' in w and c_idx + 1 < len(cmd.words):
                    nested_cmd = cmd.words[c_idx + 1]
                    nested_list, nested_links = parse_bash_script(nested_cmd, current_cwd)
                    commands.extend(nested_list)
                    symlinks.update(nested_links)
                    break
        elif cmd.executable == 'eval' and len(cmd.words) > 1:
            nested_cmd = " ".join(cmd.words[1:])
            nested_list, nested_links = parse_bash_script(nested_cmd, current_cwd)
            commands.extend(nested_list)
            symlinks.update(nested_links)

    return commands, symlinks

def canonical_path(raw_path: str, cwd: str, project_dir: str, symlinks_map: Optional[Dict[str, str]] = None) -> str:
    """
    Chuẩn hoá một đường dẫn thành đường dẫn tương đối so với project_dir.
    Giải quyết symlink cả trên đĩa và symlink tạo trong chuỗi lệnh.
    """
    p = raw_path.strip().strip("'\"")
    if not p:
        return ""

    if symlinks_map:
        abs_p = os.path.normpath(os.path.join(cwd, os.path.expanduser(p))) if not os.path.isabs(p) else os.path.normpath(os.path.expanduser(p))
        for link_k, target_v in symlinks_map.items():
            abs_link_k = os.path.normpath(os.path.join(cwd, os.path.expanduser(link_k))) if not os.path.isabs(link_k) else os.path.normpath(os.path.expanduser(link_k))
            abs_target_v = os.path.normpath(os.path.join(cwd, os.path.expanduser(target_v))) if not os.path.isabs(target_v) else os.path.normpath(os.path.expanduser(target_v))

            if abs_p == abs_link_k:
                p = abs_target_v
                break
            elif abs_p.startswith(abs_link_k + '/'):
                p = abs_target_v + abs_p[len(abs_link_k):]
                break

    if not os.path.isabs(p):
        full_p = os.path.join(cwd, os.path.expanduser(p))
    else:
        full_p = os.path.expanduser(p)

    full_p = os.path.normpath(full_p)

    try:
        real_p = os.path.realpath(full_p)
    except Exception:
        real_p = full_p

    real_project_dir = os.path.realpath(os.path.expanduser(project_dir))
    if real_p.lower().startswith(real_project_dir.lower() + '/'):
        real_p = real_project_dir + real_p[len(real_project_dir):]

    try:
        rel = os.path.relpath(real_p, real_project_dir)
    except ValueError:
        rel = real_p

    return rel.replace('\\', '/')


def logical_rel_path(raw_path: str, cwd: str, project_dir: str) -> str:
    """
    Chuẩn hoá đường dẫn của CHÍNH mục đích (giải realpath thư mục cha nhưng giữ nguyên basename cuối),
    không áp symlinks_map lên chính mục đích để xét vị trí thật của liên kết mới tạo/ghi đè.
    """
    p = raw_path.strip().strip("'\"")
    if not p:
        return ""
    if not os.path.isabs(p):
        full_p = os.path.normpath(os.path.join(cwd, os.path.expanduser(p)))
    else:
        full_p = os.path.normpath(os.path.expanduser(p))

    parent_dir = os.path.dirname(full_p)
    leaf_name = os.path.basename(full_p)
    try:
        real_parent = os.path.realpath(parent_dir) if parent_dir else os.path.realpath(cwd)
    except Exception:
        real_parent = parent_dir

    combined = os.path.normpath(os.path.join(real_parent, leaf_name)) if leaf_name else real_parent
    real_project_dir = os.path.realpath(os.path.expanduser(project_dir))
    if combined.lower().startswith(real_project_dir.lower() + '/'):
        combined = real_project_dir + combined[len(real_project_dir):]
    elif combined.lower() == real_project_dir.lower():
        combined = real_project_dir

    try:
        rel = os.path.relpath(combined, real_project_dir)
    except ValueError:
        rel = combined

    return rel.replace('\\', '/')


def is_in_project_dau_vao(rel_path: str) -> bool:
    """Kiểm tra rel_path có nằm trong projects/<project>/inputs/... hoặc CAC-DU-AN/<project>/DAU-VAO/... không."""
    norm = rel_path.replace('\\', '/')
    parts = [p for p in norm.split('/') if p and p != '.']
    if '..' in parts:
        return False
    if len(parts) >= 3 and layout.is_projects_root(parts[0]) and layout.is_inputs_dir(parts[2]):
        return True
    return False

def is_in_du_an_mau(rel_path: str) -> bool:
    """Kiểm tra rel_path có thuộc projects/_sample-ground-truth/... hoặc CAC-DU-AN/DU-AN-MAU-SU-THAT/... không (không match ...-2)."""
    norm = rel_path.replace('\\', '/')
    parts = [p for p in norm.split('/') if p and p != '.']
    if len(parts) >= 2 and layout.is_projects_root(parts[0]) and layout.is_sample_ground_truth(parts[1]):
        return True
    return False

def is_dau_ra_or_final(rel_path: str) -> bool:
    """Kiểm tra rel_path có thuộc outputs / DAU-RA hoặc có _final trong tên file."""
    norm = rel_path.replace('\\', '/')
    parts = [p for p in norm.split('/') if p and p != '.']
    filename = os.path.basename(norm)
    if len(parts) >= 3 and layout.is_projects_root(parts[0]) and layout.is_outputs_dir(parts[2]):
        return True
    if layout.FINAL_SUFFIX.lower() in filename.lower():
        return True
    return False


def extract_python_inline_write_targets(py_code: str) -> List[Tuple[str, str]]:
    """Trích xuất đích ghi từ đoạn mã python -c (open chế độ ghi, shutil.copy/move, os.unlink/rmdir, Path.write_*)."""
    py_targets: List[Tuple[str, str]] = []
    if not py_code:
        return py_targets

    # 1. open('path', 'w'|'a'|'x'|'r+'|...) hoặc io.open(...)
    open_re = re.compile(
        r'\b(?:io\.)?open\s*\(\s*([\'"])(.*?)\1\s*,\s*(?:mode\s*=\s*)?([\'"])(.*?)\3'
    )
    for m in open_re.finditer(py_code):
        path_val = m.group(2)
        mode_val = m.group(4)
        if path_val and any(ch in mode_val for ch in ('w', 'a', 'x', '+')):
            py_targets.append((path_val, f"python open({mode_val})"))

    # 2. shutil.copy / copy2 / copyfile / move
    shutil_re = re.compile(
        r'\bshutil\s*\.\s*(copy2?|copyfile|move)\s*\(\s*([\'"])(.*?)\2\s*,\s*([\'"])(.*?)\4'
    )
    for m in shutil_re.finditer(py_code):
        fn_name = m.group(1)
        src_val = m.group(3)
        dst_val = m.group(5)
        if fn_name == 'move' and src_val:
            py_targets.append((src_val, "python shutil.move source"))
        if dst_val:
            py_targets.append((dst_val, f"python shutil.{fn_name} destination"))

    # 3. os.unlink / os.remove / os.rmdir
    os_rm_re = re.compile(
        r'\bos\s*\.\s*(unlink|remove|rmdir)\s*\(\s*([\'"])(.*?)\2'
    )
    for m in os_rm_re.finditer(py_code):
        fn_name = m.group(1)
        target_val = m.group(3)
        if target_val:
            py_targets.append((target_val, f"python os.{fn_name}"))

    # 4. Path('...').write_text / write_bytes / unlink / rmdir
    path_re = re.compile(
        r'\bPath\s*\(\s*([\'"])(.*?)\1\s*\)\s*\.\s*(write_text|write_bytes|unlink|rmdir)\s*\('
    )
    for m in path_re.finditer(py_code):
        target_val = m.group(2)
        fn_name = m.group(3)
        if target_val:
            py_targets.append((target_val, f"python Path.{fn_name}"))

    return py_targets


def extract_write_targets(cmd: SimpleCommand, symlinks_map: Optional[Dict[str, str]] = None) -> List[Tuple[str, str]]:
    """
    Trích xuất tất cả đích ghi từ một SimpleCommand.
    Trả về danh sách (raw_path, reason_type).
    """
    targets: List[Tuple[str, str]] = []

    # 1. Redirections: >, >>, >|, N>, N>>, N>|
    for op, target in cmd.redirections:
        clean_target = target.strip("'\"")
        if clean_target in ('/dev/null', '&1', '&2') or clean_target.startswith('&'):
            continue
        if re.match(r'^\d*(?:>>|>\||>)$', op):
            targets.append((clean_target, f"redirection {op}"))

    # 2. Lệnh ghi file: cp, mv, git mv, ln, install, rsync, ditto, touch, truncate, unlink, rmdir, tee, sponge, sed, perl, dd, python -c
    base = cmd.executable
    words = cmd.words

    if base in ('cp', 'install', 'rsync', 'ditto'):
        flags = []
        non_flags = []
        skip_next = False
        after_dd = False
        for w in words[1:]:
            if skip_next:
                skip_next = False
                continue
            if not after_dd:
                if w == '--':
                    after_dd = True
                    continue
                if base == 'install' and w in ('-m', '-o', '-g', '-S'):
                    skip_next = True
                    continue
                if w.startswith('-'):
                    flags.append(w)
                    continue
            clean_w = w.strip("'\"")
            if clean_w:
                non_flags.append(clean_w)
        if len(non_flags) >= 2:
            dest = non_flags[-1]
            sources = non_flags[:-1]
            is_cp_hardlink = (base == 'cp') and any(
                f == '--link' or (f.startswith('-') and not f.startswith('--') and 'l' in f[1:])
                for f in flags
            )
            if is_cp_hardlink:
                for s in sources:
                    targets.append((s, "cp hardlink source"))
            dest_abs = os.path.normpath(os.path.join(cmd.cwd, os.path.expanduser(dest)))
            if dest.endswith('/') or os.path.isdir(dest_abs) or layout.is_outputs_dir(os.path.basename(dest_abs)):
                for s in sources:
                    targets.append((os.path.join(dest, os.path.basename(s)), f"{base} to directory"))
            else:
                targets.append((dest, f"{base} destination"))

    elif base == 'ln':
        flags = []
        non_flags = []
        after_dd = False
        for w in words[1:]:
            if not after_dd:
                if w == '--':
                    after_dd = True
                    continue
                if w.startswith('-'):
                    flags.append(w)
                    continue
            clean_w = w.strip("'\"")
            if clean_w:
                non_flags.append(clean_w)
        is_symbolic = any(f == '--symbolic' or (not f.startswith('--') and 's' in f) for f in flags)
        if len(non_flags) == 1:
            src = non_flags[0]
            if not is_symbolic:
                targets.append((src, "ln hardlink source"))
            implicit_dest = os.path.basename(src.rstrip('/'))
            if implicit_dest:
                targets.append((implicit_dest, "ln destination"))
        elif len(non_flags) >= 2:
            dest = non_flags[-1]
            sources = non_flags[:-1]
            if not is_symbolic:
                for s in sources:
                    targets.append((s, "ln hardlink source"))
            dest_abs = os.path.normpath(os.path.join(cmd.cwd, os.path.expanduser(dest)))
            if dest.endswith('/') or os.path.isdir(dest_abs) or layout.is_outputs_dir(os.path.basename(dest_abs)):
                for s in sources:
                    targets.append((os.path.join(dest, os.path.basename(s)), "ln to directory"))
            else:
                targets.append((dest, "ln destination"))

    elif base == 'mv':
        non_flags = [w.strip("'\"") for w in words[1:] if not w.startswith('-')]
        for a in non_flags:
            targets.append((a, "mv source or destination"))

    elif base == 'git':
        w_idx = 1
        subcmd = None
        subcmd_args: List[str] = []
        git_cwd = cmd.cwd
        while w_idx < len(words):
            w = words[w_idx]
            if w == '-C':
                if w_idx + 1 < len(words):
                    c_dir = words[w_idx + 1].strip("'\"")
                    if c_dir:
                        git_cwd = os.path.normpath(os.path.join(git_cwd, os.path.expanduser(c_dir)))
                w_idx += 2
                continue
            if w.startswith('-C') and len(w) > 2:
                c_dir = w[2:].strip("'\"")
                if c_dir:
                    git_cwd = os.path.normpath(os.path.join(git_cwd, os.path.expanduser(c_dir)))
                w_idx += 1
                continue
            if w in ('-c', '--git-dir', '--work-tree'):
                w_idx += 2
                continue
            if w.startswith('-'):
                w_idx += 1
                continue
            subcmd = w
            subcmd_args = words[w_idx + 1:]
            break

        def resolve_git_path(raw_arg: str) -> str:
            clean_a = raw_arg.strip("'\"")
            if not clean_a:
                return ""
            if git_cwd != cmd.cwd and not os.path.isabs(clean_a):
                return os.path.normpath(os.path.join(git_cwd, os.path.expanduser(clean_a)))
            return clean_a

        if subcmd == 'mv':
            after_dd = False
            for a in subcmd_args:
                if not after_dd:
                    if a == '--':
                        after_dd = True
                        continue
                    if a.startswith('-'):
                        continue
                resolved_a = resolve_git_path(a)
                if resolved_a:
                    targets.append((resolved_a, "git mv source or destination"))
        elif subcmd == 'rm':
            has_cached = False
            after_dd = False
            rm_paths = []
            for a in subcmd_args:
                if not after_dd:
                    if a == '--':
                        after_dd = True
                        continue
                    if a == '--cached':
                        has_cached = True
                        continue
                    if a.startswith('-'):
                        continue
                resolved_a = resolve_git_path(a)
                if resolved_a:
                    rm_paths.append(resolved_a)
            if not has_cached:
                for p in rm_paths:
                    targets.append((p, "git rm target"))

    elif base in ('rm', 'touch', 'truncate', 'unlink', 'rmdir'):
        after_dd = False
        skip_next = False
        for w in words[1:]:
            if skip_next:
                skip_next = False
                continue
            if not after_dd:
                if w == '--':
                    after_dd = True
                    continue
                if base == 'truncate' and w in ('-s', '--size', '-r', '--reference'):
                    skip_next = True
                    continue
                if base == 'touch' and w in ('-t', '-d', '-r'):
                    skip_next = True
                    continue
                if w.startswith('-'):
                    continue
            clean_w = w.strip("'\"")
            if clean_w:
                targets.append((clean_w, f"{base} target"))

    elif base == 'tee':
        is_append = any(
            w == '--append' or (w.startswith('-') and not w.startswith('--') and 'a' in w[1:])
            for w in words[1:]
        )
        reason_label = "tee append target" if is_append else "tee overwrite target"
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
                targets.append((clean_w, reason_label))

    elif base == 'sponge':
        is_append = any(
            w == '--append' or (w.startswith('-') and not w.startswith('--') and 'a' in w[1:])
            for w in words[1:]
        )
        reason_label = "sponge append target" if is_append else "sponge overwrite target"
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
                targets.append((clean_w, reason_label))

    elif base == 'sed':
        has_inplace = any(w.startswith('-i') or w == '-i' for w in words[1:])
        if has_inplace:
            passed_script = False
            for w in words[1:]:
                if w.startswith('-'):
                    continue
                clean_w = w.strip("'\"")
                if not clean_w:
                    continue
                if not passed_script and (clean_w.startswith('s/') or clean_w.startswith('y/') or clean_w.startswith('d') or ';' in clean_w):
                    passed_script = True
                    continue
                if not passed_script and ('s/' in clean_w or 'g' in clean_w):
                    passed_script = True
                    continue
                targets.append((clean_w, "sed inplace"))

    elif base == 'perl':
        has_inplace = any('i' in w and w.startswith('-') for w in words[1:])
        if has_inplace:
            skip_next = False
            for w in words[1:]:
                if skip_next:
                    skip_next = False
                    continue
                if w == '-e':
                    skip_next = True
                    continue
                if w.startswith('-'):
                    continue
                targets.append((w.strip("'\""), "perl inplace"))

    elif base == 'dd':
        for w in words[1:]:
            if w.startswith('of='):
                dest = w[3:].strip("'\"")
                targets.append((dest, "dd output file"))

    elif base in ('python', 'python3') or base.startswith('python3.'):
        for idx, w in enumerate(words[1:], start=1):
            if w.startswith('-') and 'c' in w and idx + 1 < len(words):
                py_code = words[idx + 1]
                targets.extend(extract_python_inline_write_targets(py_code))
                break

    return targets


# ==============================================================================
# HÀM DÙNG CHUNG NHẬN DIỆN HEREDOC GHI TỆP VÀ NGOẠI LỆ «GHI RỒI CHẠY» (v10/v11)
# ==============================================================================

HEREDOC_OPEN_REGEX = re.compile(r'(?<!<)<<(?!<)(-?)\s*([\'"]?)([A-Za-z0-9_]+)\2')

SCRIPT_RUNNERS = {'python', 'python3', 'node', 'bash', 'sh', 'zsh', 'ruby', 'perl', 'osascript', 'source', '.'}
SCRIPT_EXTENSIONS = ('.py', '.sh', '.js', '.mjs')
EXEMPT_PRINT_COMMANDS = {'echo', 'printf', 'grep', 'rg', 'cat', 'sed', 'awk', 'head', 'tail', 'less'}


def split_shell_tokens(sub_cmd: str) -> List[str]:
    try:
        return shlex.split(sub_cmd)
    except Exception:
        return sub_cmd.strip().split()


def extract_heredoc_file_write_target(header_line: str) -> str:
    """Nếu dòng mở heredoc là cat > f <<X, cat >> f <<X hay tee [-a] f <<X (không nối ống sang trình chạy),
    trả về tên tệp đích f; ngược lại trả về chuỗi rỗng.
    """
    segments = re.split(r'&&|\|\||;', header_line)
    hd_seg = ""
    for seg in segments:
        if HEREDOC_OPEN_REGEX.search(seg):
            hd_seg = seg.strip()
            break
    if not hd_seg:
        return ""

    without_hd = HEREDOC_OPEN_REGEX.sub("", hd_seg).strip()

    if "|" in without_hd or "|" in hd_seg:
        pipe_parts = [p.strip() for p in HEREDOC_OPEN_REGEX.sub("", hd_seg).split("|") if p.strip()]
        if len(pipe_parts) == 2:
            first_toks = split_shell_tokens(pipe_parts[0])
            second_toks = split_shell_tokens(pipe_parts[1])
            if first_toks and os.path.basename(first_toks[0].strip('\'"')) == "cat":
                if second_toks and os.path.basename(second_toks[0].strip('\'"')) == "tee":
                    for arg in second_toks[1:]:
                        clean_arg = arg.strip('\'"')
                        if clean_arg and not clean_arg.startswith("-"):
                            return clean_arg
        return ""

    redir_match = re.search(r'(?:^|\s)\d*>>?\s*([^\s><|;&]+)', without_hd)
    cmd_without_redir = re.sub(r'(?:^|\s)\d*>>?\s*[^\s><|;&]+', ' ', without_hd).strip()
    toks = split_shell_tokens(cmd_without_redir)
    idx = 0
    while idx < len(toks) and '=' in toks[idx] and not toks[idx].startswith('-'):
        idx += 1
    if idx >= len(toks):
        return ""

    exe_base = os.path.basename(toks[idx].strip('\'"'))
    if exe_base == "cat" and redir_match:
        return redir_match.group(1).strip('\'"')
    if exe_base == "tee":
        for arg in toks[idx + 1:]:
            clean_arg = arg.strip('\'"')
            if clean_arg and not clean_arg.startswith("-"):
                return clean_arg
        if redir_match:
            return redir_match.group(1).strip('\'"')
    return ""


def split_heredocs(raw_cmd: str) -> Tuple[str, Dict[str, str]]:
    """Tách thân các heredoc ghi vào tệp khỏi chuỗi lệnh chính.
    Trả về (cmd_without_file_heredoc_bodies, heredoc_written_files).
    Các heredoc chảy thẳng vào shell/trình thông dịch giữ nguyên trong chuỗi lệnh.
    """
    cmd_active, heredoc_written_files, _ = split_heredocs_detailed(raw_cmd)
    return cmd_active, heredoc_written_files


def split_heredocs_detailed(raw_cmd: str) -> Tuple[str, Dict[str, str], List[str]]:
    """Tách heredoc chi tiết:
    Trả về (cmd_without_file_heredoc_bodies, heredoc_written_files, active_heredoc_bodies).
    """
    lines = raw_cmd.splitlines()
    active_lines: List[str] = []
    heredoc_written_files: Dict[str, str] = {}
    active_heredoc_bodies: List[str] = []

    in_hd = False
    hd_delim = ""
    hd_strip_tabs = False
    hd_target_file = ""
    hd_body_lines: List[str] = []

    for line in lines:
        if in_hd:
            check_line = line.lstrip('\t') if hd_strip_tabs else line
            if check_line.strip() == hd_delim:
                body_text = "\n".join(hd_body_lines)
                if hd_target_file:
                    clean_key = hd_target_file.strip('\'"')
                    if clean_key.startswith("./"):
                        clean_key = clean_key[2:]
                    heredoc_written_files[clean_key] = body_text
                    base_key = os.path.basename(clean_key)
                    if base_key:
                        heredoc_written_files[base_key] = body_text
                else:
                    active_lines.extend(hd_body_lines)
                    active_lines.append(line)
                    active_heredoc_bodies.append(body_text)
                in_hd = False
                hd_delim = ""
                hd_target_file = ""
                hd_body_lines = []
            else:
                hd_body_lines.append(line)
        else:
            m = HEREDOC_OPEN_REGEX.search(line)
            if m:
                in_hd = True
                hd_strip_tabs = (m.group(1) == "-")
                hd_delim = m.group(3)
                hd_target_file = extract_heredoc_file_write_target(line)
                hd_body_lines = []
                active_lines.append(line)
            else:
                active_lines.append(line)

    if in_hd and hd_body_lines:
        active_lines.extend(hd_body_lines)
        active_heredoc_bodies.append("\n".join(hd_body_lines))

    return "\n".join(active_lines), heredoc_written_files, active_heredoc_bodies


def get_executed_script_arg(sub_cmd: str) -> str:
    """Nếu sub_cmd chạy một tệp kịch bản (qua bash/sh/zsh/python/python3/node/ruby/perl/osascript/source/. hoặc ./f),
    trả về đối số đường dẫn kịch bản; ngược lại trả về chuỗi rỗng.
    """
    tokens = split_shell_tokens(sub_cmd)
    if not tokens:
        return ""

    idx = 0
    while idx < len(tokens) and '=' in tokens[idx] and not tokens[idx].startswith('-'):
        idx += 1
    if idx >= len(tokens):
        return ""

    first_token = tokens[idx].strip('\'"')
    base_cmd = os.path.basename(first_token)

    if base_cmd in EXEMPT_PRINT_COMMANDS:
        return ""

    script_arg = ""
    if base_cmd in SCRIPT_RUNNERS:
        i = idx + 1
        while i < len(tokens):
            arg = tokens[i].strip('\'"')
            if arg in ('-c', '-lc', '-e'):
                return ""
            if arg.startswith('-'):
                i += 1
                continue
            script_arg = arg
            break
    elif first_token.startswith('./') or first_token.startswith('../') or any(first_token.endswith(ext) for ext in SCRIPT_EXTENSIONS):
        script_arg = first_token

    if not script_arg or script_arg == '-':
        return ""
    return script_arg


def find_heredoc_body_for_script(script_arg: str, heredoc_written_files: Optional[Dict[str, str]]) -> str:
    """Tìm nội dung heredoc vừa ghi cho tệp script_arg trong cùng chuỗi lệnh (ngoại lệ «ghi rồi chạy»)."""
    if not heredoc_written_files or not script_arg:
        return ""
    clean_arg = script_arg.strip('\'"')
    if clean_arg.startswith("./"):
        clean_arg = clean_arg[2:]
    base_arg = os.path.basename(clean_arg)
    return heredoc_written_files.get(clean_arg) or heredoc_written_files.get(base_arg) or ""


def extract_executed_heredocs(raw_cmd: str) -> List[str]:
    """Trả về danh sách các thân heredoc cần kiểm tra như mã/lệnh thực thi:
    1) Heredoc chảy thẳng vào shell hoặc trình thông dịch (không phải cat > f / cat >> f / tee f);
    2) Heredoc ghi vào tệp f mà tệp f được chạy ở lệnh con sau trong cùng chuỗi lệnh.
    """
    cmd_active, heredoc_written_files, active_heredoc_bodies = split_heredocs_detailed(raw_cmd)
    result = list(active_heredoc_bodies)
    if heredoc_written_files:
        cmd_joined = re.sub(r'\\\s*\n', ' ', cmd_active)
        for raw_sub in re.split(r'&&|\|\||;|\||\n', cmd_joined):
            sub = raw_sub.strip()
            if not sub:
                continue
            script_arg = get_executed_script_arg(sub)
            if script_arg:
                hd_body = find_heredoc_body_for_script(script_arg, heredoc_written_files)
                if hd_body:
                    result.append(hd_body)
    return result

