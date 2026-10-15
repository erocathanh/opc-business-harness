#!/usr/bin/env python3
"""Hook 5: guard_customer_pii.py
Chặn rò rỉ PII (SĐT, Email khách, STK ngân hàng) vào các bản nháp, tài liệu hoặc lệnh ngoài DAU-VAO.
Sử dụng chung quy tắc regex với references/pii_patterns.py.

Cập nhật theo BỔ SUNG-01:
- Xoá hoàn toàn FallbackPII; thiếu pii_patterns.py thì in stderr và exit 2 ngay.
- Bỏ miễn trừ chuỗi con 'mask_pii.py/test_hooks' và 'DAU-VAO not in cmd'.
- Dùng chung hàm tìm đích ghi extract_bash_write_targets (§5.1) với hook 7.
- Chỉ quét Bash khi có ít nhất một đích ghi nằm ngoài CAC-DU-AN/*/DAU-VAO/. Lệnh chỉ đọc cho qua.
- Quét đệ quy MỌI chuỗi trong tool_input (kể cả file_path, notebook_path).
"""

import sys
import os
import json
import re
from typing import List

HOOK_NAME = "guard_customer_pii"

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    import harness_layout as layout
except ImportError:
    import layout

try:
    import find_root
except ImportError:
    import office_root as find_root

project_dir = layout.resolve_project_root()
references_dir = os.path.join(project_dir, ".claude", "skills", "opc-wiki-source-of-truth", "references")
if references_dir not in sys.path:
    sys.path.insert(0, references_dir)

try:
    import pii_patterns
except ImportError:
    sys.stderr.write(f"[opc-harness:{HOOK_NAME}] thiếu pii_patterns.py, chặn cho chắc\n")
    sys.exit(2)


import bash_parser

MAX_SOURCE_FILE_BYTES = 2 * 1024 * 1024


def is_dau_vao_path(path: str, cwd: str, project_dir: str) -> bool:
    """Kiểm tra đường dẫn có nằm ngay dưới ngăn đầu vào của dự án (CAC-DU-AN/<dự án>/DAU-VAO/ hoặc projects/<dự án>/inputs/) không."""
    if not path:
        return False
    rel = bash_parser.canonical_path(path, cwd, project_dir)
    if bash_parser.is_in_project_dau_vao(rel):
        return True
    logical_rel = bash_parser.logical_rel_path(path, cwd, project_dir)
    if bash_parser.is_in_project_dau_vao(logical_rel):
        return True
    return False


DELETE_OR_EMPTY_REASONS = {
    "rm target",
    "git rm target",
    "unlink target",
    "rmdir target",
    "truncate target",
    "touch target",
    "python os.unlink",
    "python os.remove",
    "python os.rmdir",
    "python Path.unlink",
    "python Path.rmdir",
}


def is_delete_or_empty_reason(reason: str) -> bool:
    """Kiểm tra nhãn lý do có phải chỉ xoá, làm rỗng hay chạm tệp (không ghi nội dung khách) không."""
    return reason in DELETE_OR_EMPTY_REASONS


def extract_bash_write_targets(command: str, cwd: str, project_dir: str):
    """Trích xuất các file đích mà lệnh Bash sẽ ghi nội dung vào (bỏ qua đích chỉ xoá hay làm rỗng)."""
    targets = []
    try:
        commands, symlinks = bash_parser.parse_bash_script(command, cwd)
        raw_targets = []
        for sc in commands:
            for t_path, reason in bash_parser.extract_write_targets(sc, symlinks):
                raw_targets.append((t_path, reason, sc.cwd))
        if raw_targets:
            for t_path, reason, t_cwd in raw_targets:
                if is_delete_or_empty_reason(reason):
                    continue
                targets.append((t_path, t_cwd))
            return targets
    except Exception:
        pass

    sub_cmds = re.split(r'&&|\|\||;|\||\n', command)
    current_cwd = cwd

    for raw_cmd in sub_cmds:
        cmd = raw_cmd.strip()
        if not cmd:
            continue

        # Cập nhật cwd nếu có cd
        cd_match = re.match(r'cd\s+([^\s;&|]+)', cmd)
        if cd_match:
            new_dir = cd_match.group(1).strip('"\'')
            current_cwd = os.path.normpath(os.path.join(current_cwd, os.path.expanduser(new_dir)))
            continue

        # 1. Bắt chuyển hướng >> hoặc >
        redir_matches = re.finditer(r'(?:>>|>)\s*([^\s;&|]+)', cmd)
        for rm in redir_matches:
            dest = rm.group(1).strip('"\'')
            if dest in ('/dev/null', '&1', '&2'):
                continue
            targets.append((dest, current_cwd))

        # 2. Bắt các lệnh ghi nội dung: tee, cp, ln, mv, rsync, ditto, install, sed -i, perl -i
        tokens = cmd.split()
        if not tokens:
            continue
        base_cmd = os.path.basename(tokens[0])

        if base_cmd == "tee":
            for arg in tokens[1:]:
                if not arg.startswith('-'):
                    targets.append((arg.strip('"\''), current_cwd))
        elif base_cmd in ("cp", "ln", "rsync", "ditto", "install"):
            non_flag_args = [a for a in tokens[1:] if not a.startswith('-')]
            if len(non_flag_args) >= 2:
                targets.append((non_flag_args[-1].strip('"\''), current_cwd))
        elif base_cmd == "mv":
            non_flag_args = [a for a in tokens[1:] if not a.startswith('-')]
            for arg in non_flag_args:
                targets.append((arg.strip('"\''), current_cwd))
        elif base_cmd in ("sed", "perl"):
            if "-i" in tokens:
                for arg in tokens[1:]:
                    if not arg.startswith('-') and not arg.startswith('s/') and not arg.startswith('e'):
                        targets.append((arg.strip('"\''), current_cwd))

    return targets


def extract_copy_operations(command: str, cwd: str):
    """Trích xuất danh sách (src_path, dst_path, cmd_cwd) cho cp, mv, rsync, ditto, install, cat >, và python shutil."""
    ops = []
    try:
        commands, _ = bash_parser.parse_bash_script(command, cwd)
    except Exception:
        return ops

    shutil_re = re.compile(
        r'\bshutil\s*\.\s*(?:copy2?|copyfile|move)\s*\(\s*([\'"])(.*?)\1\s*,\s*([\'"])(.*?)\3'
    )

    for sc in commands:
        base = sc.executable
        words = sc.words

        if base in ('cp', 'mv', 'rsync', 'ditto', 'install'):
            non_flags = []
            skip_next = False
            for w in words[1:]:
                if skip_next:
                    skip_next = False
                    continue
                if base == 'install' and w in ('-m', '-o', '-g', '-S'):
                    skip_next = True
                    continue
                if not w.startswith('-'):
                    non_flags.append(w.strip("'\""))
            if len(non_flags) >= 2:
                dest = non_flags[-1]
                for src in non_flags[:-1]:
                    ops.append((src, dest, sc.cwd))

        elif base == 'cat':
            sources = [w.strip("'\"") for w in words[1:] if not w.startswith('-')]
            dests = [
                target.strip("'\"")
                for op, target in sc.redirections
                if op in ('>', '>>', '1>', '1>>') and target.strip("'\"") not in ('/dev/null', '&1', '&2')
            ]
            for dst in dests:
                for src in sources:
                    ops.append((src, dst, sc.cwd))

        elif base in ('python', 'python3') or base.startswith('python3.'):
            for idx, w in enumerate(words[1:], start=1):
                if w.startswith('-') and 'c' in w and idx + 1 < len(words):
                    py_code = words[idx + 1]
                    for m in shutil_re.finditer(py_code):
                        src = m.group(2)
                        dst = m.group(4)
                        if src and dst:
                            ops.append((src, dst, sc.cwd))
                    break

    return ops


def check_copied_sources_pii(command: str, cwd: str, project_dir: str) -> str:
    """Đọc và quét PII trong ruột tệp nguồn khi chép hoặc dời tệp ra ngoài DAU-VAO/inputs."""
    ops = extract_copy_operations(command, cwd)
    for src, dst, op_cwd in ops:
        if is_dau_vao_path(dst, op_cwd, project_dir):
            continue

        if not os.path.isabs(src):
            src_full = os.path.normpath(os.path.join(op_cwd, os.path.expanduser(src)))
        else:
            src_full = os.path.normpath(os.path.expanduser(src))

        if not os.path.isfile(src_full):
            sys.stderr.write(f"[opc-harness:{HOOK_NAME}] nhắc: nguồn ({src}) không phải tệp thường hoặc không đọc được, cho qua.\n")
            continue

        try:
            file_size = os.path.getsize(src_full)
            if file_size >= MAX_SOURCE_FILE_BYTES:
                sys.stderr.write(f"[opc-harness:{HOOK_NAME}] nhắc: tệp nguồn ({src}) quá cỡ (>= 2 MB), cho qua.\n")
                continue
            with open(src_full, "r", encoding="utf-8", errors="replace") as f:
                src_content = f.read()
        except Exception:
            sys.stderr.write(f"[opc-harness:{HOOK_NAME}] nhắc: không đọc được tệp nguồn ({src}), cho qua.\n")
            continue

        has_pii, reasons = pii_patterns.scan_pii(src_content)
        if has_pii:
            reason_str = ", ".join(reasons)
            return f"Tệp nguồn ({os.path.basename(src)}) chứa thông tin định danh cá nhân ({reason_str}) khi chép hoặc dời ra ngoài DAU-VAO. Hãy ẩn danh hoá dữ liệu khách hàng trước."

    return ""


def extract_all_strings(val) -> List[str]:
    """Trích xuất đệ quy mọi chuỗi trong cấu trúc dữ liệu tool_input."""
    strings = []
    if isinstance(val, str):
        strings.append(val)
    elif isinstance(val, dict):
        for v in val.values():
            strings.extend(extract_all_strings(v))
    elif isinstance(val, list):
        for v in val:
            strings.extend(extract_all_strings(v))
    return strings


def check_pii(tool_name: str, tool_input: dict, cwd: str, project_dir: str) -> str:
    # 1. Sửa tệp (Write, Edit, MultiEdit, NotebookEdit)
    if tool_name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""

        # Nếu đích ghi nằm hoàn toàn trong DAU-VAO thì không chặn PII thô ở đầu vào
        if file_path and is_dau_vao_path(file_path, cwd, project_dir):
            return ""

        # Quét MỌI chuỗi trong tool_input, bao gồm cả file_path và notebook_path
        all_strings = extract_all_strings(tool_input)
        for s in all_strings:
            has_pii, reasons = pii_patterns.scan_pii(s)
            if has_pii:
                reason_str = ", ".join(reasons)
                return f"Phát hiện thông tin định danh cá nhân ({reason_str}) trong thao tác tệp ngoài DAU-VAO ({os.path.basename(file_path) if file_path else 'tệp'}). Hãy chạy mask_pii.py trước khi lưu nháp."

    # 2. Lệnh Bash
    elif tool_name == "Bash":
        cmd = tool_input.get("command", "")
        if not cmd:
            return ""

        # Tìm các đích ghi của lệnh Bash
        targets = extract_bash_write_targets(cmd, cwd, project_dir)

        # Nếu lệnh không có đích ghi (chỉ đọc như grep -c, git clone, ls, v.v.) thì cho qua
        if not targets:
            return ""

        # Chỉ quét khi có ít nhất MỘT đích ghi nằm ngoài CAC-DU-AN/*/DAU-VAO/
        has_target_outside_dau_vao = any(not is_dau_vao_path(t, t_cwd, project_dir) for t, t_cwd in targets)
        if not has_target_outside_dau_vao:
            return ""

        # Quét PII trong lệnh
        has_pii, reasons = pii_patterns.scan_pii(cmd)
        if has_pii:
            reason_str = ", ".join(reasons)
            return f"Lệnh chứa thông tin định danh cá nhân ({reason_str}) nhắm vào đích ngoài DAU-VAO. Hãy ẩn danh hoá dữ liệu khách hàng trước."

        # Quét PII trong ruột tệp nguồn của lệnh chép/dời
        copied_violation = check_copied_sources_pii(cmd, cwd, project_dir)
        if copied_violation:
            return copied_violation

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
        project_dir = layout.resolve_project_root(cwd)

        violation = check_pii(tool_name, tool_input, cwd, project_dir)
        if violation:
            sys.stderr.write(f"[opc-harness:{HOOK_NAME}] {violation}\n")
            sys.exit(2)

        sys.exit(0)
    except SystemExit:
        raise
    except Exception:
        sys.stderr.write(f"[opc-harness:{HOOK_NAME}] lỗi nội bộ hook, chặn cho chắc\n")
        sys.exit(2)


if __name__ == "__main__":
    main()
