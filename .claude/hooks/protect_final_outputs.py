#!/usr/bin/env python3
"""Hook 4: protect_final_outputs.py
Bảo vệ các đầu ra đã chốt trong DAU-RA/, tệp _final, dự án mẫu DU-AN-MAU-SU-THAT và tệp nhật ký.
Tuân thủ đầy đủ kết quả rà soát an toàn chuyên sâu (review 30/09/2026).
Giới hạn đã biết: os.rename và shutil.move trong python3 -c chưa xét.
"""

import sys
import json
import os
import re

HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
if HOOKS_DIR not in sys.path:
    sys.path.insert(0, HOOKS_DIR)

import bash_parser

try:
    import harness_layout as layout
except ImportError:
    import layout

try:
    import find_root
except ImportError:
    import office_root as find_root

HOOK_NAME = "protect_final_outputs"
DISABLE_HOOKS_MSG = "Rào an toàn không tắt được từ phía AI. Cần tắt thì anh chị tự mở tệp ra sửa."


def _strip_dot_slash(rel_path: str) -> str:
    """Strip leading ./ without using str.lstrip('./') which would corrupt .claude paths."""
    norm = rel_path.replace('\\', '/')
    while norm.startswith('./'):
        norm = norm[2:]
    return norm.rstrip('/')


def load_framework_files(project_dir: str):
    """Read framework paths + parent directories from MANIFEST.md (case-insensitive map for macOS FS)."""
    manifest_path = os.path.join(project_dir, "MANIFEST.md")
    if not os.path.isfile(manifest_path):
        return {}, {}
    files = {}
    try:
        with open(manifest_path, "r", encoding="utf-8", errors="replace") as f:
            for raw_line in f:
                line = raw_line.rstrip("\r\n")
                m = re.match(r'^[0-9a-f]{8} +[0-9]* *(.*)$', line)
                if m:
                    rel_item = _strip_dot_slash(m.group(1))
                    if rel_item:
                        files[rel_item.lower()] = rel_item
    except OSError:
        return {}, {}
    if files:
        files["manifest.md"] = "MANIFEST.md"
    dirs = {}
    for canonical in files.values():
        parts = canonical.split('/')
        for i in range(1, len(parts)):
            d = '/'.join(parts[:i])
            if d:
                dirs[d.lower()] = d
    return files, dirs


def match_framework_file(candidates, framework_files):
    """Return matching canonical MANIFEST path if any candidate refers to a framework file (case-insensitive)."""
    if not framework_files:
        return ""
    for cand in candidates:
        norm = _strip_dot_slash(cand).lower()
        if norm in framework_files:
            return framework_files[norm]
    return ""


def match_framework_dir(candidates, framework_dirs):
    """Return canonical directory name if candidate refers to a folder containing framework files."""
    if not framework_dirs:
        return ""
    for cand in candidates:
        norm = _strip_dot_slash(cand).lower()
        if norm in framework_dirs:
            return framework_dirs[norm]
    return ""


def _is_settings_target(candidates) -> bool:
    """Return True if any path points to .claude/settings.json or .claude/settings.local.json."""
    for cand in candidates:
        norm = _strip_dot_slash(cand).lower()
        if norm in (".claude/settings.json", ".claude/settings.local.json"):
            return True
    return False


def _extract_extra_targets_b2(sc):
    """Extract write/delete targets for trash, curl -o/--output/-O, and patch commands."""
    extra = []
    exe = sc.executable
    words = sc.words
    if exe == 'trash':
        after_dd = False
        for w in words[1:]:
            if not after_dd:
                if w == '--':
                    after_dd = True
                    continue
                if w.startswith('-'):
                    continue
            cw = w.strip("'\"")
            if cw:
                extra.append((cw, "trash target"))
    elif exe == 'curl':
        i = 1
        while i < len(words):
            w = words[i]
            if w in ('-o', '--output') and i + 1 < len(words):
                cw = words[i + 1].strip("'\"")
                if cw:
                    extra.append((cw, "curl output"))
                i += 2
                continue
            if w.startswith('-o') and len(w) > 2:
                extra.append((w[2:].strip("'\""), "curl output"))
                i += 1
                continue
            if w.startswith('--output='):
                extra.append((w.split('=', 1)[1].strip("'\""), "curl output"))
                i += 1
                continue
            i += 1
    elif exe == 'patch':
        patch_dir = ""
        value_flags = {'-d', '--directory', '-p', '--strip', '-i', '--input', '-r', '--reject-file',
                       '-B', '--prefix', '-V', '--version-control', '-z', '--suffix', '-F', '--fuzz',
                       '-g', '--get', '-D', '--ifdef', '-Y', '--basename-prefix'}
        out_file = ""
        positional = []
        i = 1
        after_dd = False
        while i < len(words):
            w = words[i]
            if not after_dd:
                if w == '--':
                    after_dd = True
                    i += 1
                    continue
                if w in ('-o', '--output') and i + 1 < len(words):
                    out_file = words[i + 1].strip("'\"")
                    i += 2
                    continue
                if w.startswith('--output='):
                    out_file = w.split('=', 1)[1].strip("'\"")
                    i += 1
                    continue
                if w in ('-d', '--directory') and i + 1 < len(words):
                    patch_dir = words[i + 1].strip("'\"")
                    i += 2
                    continue
                if w in value_flags and i + 1 < len(words):
                    i += 2
                    continue
                if w.startswith('-'):
                    i += 1
                    continue
            cw = w.strip("'\"")
            if cw:
                positional.append(cw)
            i += 1
        if out_file:
            t_out = os.path.join(patch_dir, out_file) if patch_dir and not os.path.isabs(out_file) else out_file
            extra.append((t_out, "patch output"))
        elif positional:
            orig = positional[0]
            t_orig = os.path.join(patch_dir, orig) if patch_dir and not os.path.isabs(orig) else orig
            extra.append((t_orig, "patch target"))
    return extra


def _framework_msg(rel_path: str) -> str:
    return f"{rel_path} là tệp khung, sửa vào thì lần cập nhật sau sẽ dừng. Luật riêng của anh chị ghi ở CLAUDE-MASTER/BO-NHO.md."

def get_sample_labels(rel_path: str):
    parts = [p for p in rel_path.replace('\\', '/').split('/') if p and p != '.']
    if len(parts) >= 2:
        return f"{parts[0]}/{parts[1]}", parts[1]
    return f"{layout.OPC_PROJECTS_DIR}/{layout.OPC_SAMPLE_GROUND_TRUTH_DIR}", layout.OPC_SAMPLE_GROUND_TRUTH_DIR


def get_outputs_labels(rel_path: str):
    parts = [p for p in rel_path.replace('\\', '/').split('/') if p and p != '.']
    is_en = len(parts) >= 1 and parts[0].lower() == layout.PROJECTS_DIR.lower()
    if len(parts) >= 3 and layout.is_outputs_dir(parts[2]):
        out_label = parts[2]
    else:
        out_label = layout.OUTPUTS_DIR if is_en else layout.OPC_OUTPUTS_DIR
    wip_label = f"{layout.WIP_DIR}/" if is_en else f"{layout.OPC_WIP_DIR}/"
    return out_label, wip_label


def get_journal_label(file_path: str, rel_path: str) -> str:
    base = os.path.basename(file_path)
    if layout.is_channel_file(base):
        return base
    rel_base = os.path.basename(rel_path)
    if layout.is_channel_file(rel_base):
        return rel_base
    return layout.OPC_CHANNEL_FILE


def project_has_outputs_or_final(proj_abs: str) -> bool:
    """Kiểm tra thư mục dự án có chứa ngăn kết quả (DAU-RA/outputs) hoặc tệp _final không."""
    if not os.path.isdir(proj_abs):
        return False
    try:
        for root_dir, dirs, files in os.walk(proj_abs):
            for d in dirs:
                if layout.is_outputs_dir(d):
                    return True
            for f in files:
                if layout.FINAL_SUFFIX.lower() in f.lower():
                    return True
    except Exception:
        return True
    return False


def check_protection(tool_name: str, tool_input: dict, cwd: str, project_dir: str) -> str:
    # Framework file protection turns off only when the hook process itself has OPC_HARNESS_DEV=1.
    if os.environ.get("OPC_HARNESS_DEV") == "1":
        framework_files, framework_dirs = {}, {}
    else:
        framework_files, framework_dirs = load_framework_files(project_dir)

    # 1. Kiểm tra công cụ sửa tệp (Write, Edit, MultiEdit, NotebookEdit)
    if tool_name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if not file_path:
            return ""

        rel = bash_parser.canonical_path(file_path, cwd, project_dir)
        logical_rel = bash_parser.logical_rel_path(file_path, cwd, project_dir)

        # AI cannot disable safety hooks regardless of OPC_HARNESS_DEV or MANIFEST state.
        if _is_settings_target((logical_rel, rel)):
            written_fragments = [
                tool_input.get("content", ""),
                tool_input.get("new_string", ""),
                tool_input.get("new_source", ""),
            ]
            for ed in tool_input.get("edits", []) or []:
                if isinstance(ed, dict):
                    written_fragments.append(ed.get("new_string", ""))
            if any("disableAllHooks" in str(frag) for frag in written_fragments if frag):
                return DISABLE_HOOKS_MSG

        # Rào 1: Bảo vệ toàn bộ dự án mẫu DU-AN-MAU-SU-THAT / _sample-ground-truth (read-only)
        if bash_parser.is_in_du_an_mau(rel):
            sample_full, _ = get_sample_labels(rel)
            return f"Thư mục {sample_full} là dữ liệu mẫu quy chuẩn, không được ghi sửa hay xoá."

        # Rào 2: Bảo vệ DAU-RA / outputs và tệp _final
        if bash_parser.is_dau_ra_or_final(rel):
            out_label, wip_label = get_outputs_labels(rel)
            if tool_name in ("Edit", "MultiEdit", "NotebookEdit"):
                return f"Tệp đã chốt ({os.path.basename(file_path)}) trong {out_label} không được phép sửa. Hãy tạo bản nháp mới trong {wip_label}."
            if tool_name == "Write":
                # Giải symlink tĩnh để kiểm tra tệp đích thực sự
                abs_path = os.path.normpath(os.path.join(cwd, os.path.expanduser(file_path)))
                real_path = os.path.realpath(abs_path)
                if os.path.exists(real_path) or os.path.lexists(abs_path):
                    return f"Tệp ({os.path.basename(file_path)}) đã tồn tại trong {out_label} hoặc là bản chốt, không được ghi đè. Hãy thêm hậu tố _2 hoặc tạo bản nháp mới."

        # Rào 3: Bảo vệ tệp nhật ký (chỉ cho phép nối thêm vào cuối / append-only)
        abs_path = os.path.normpath(os.path.join(cwd, os.path.expanduser(file_path)))
        real_path = os.path.realpath(abs_path)
        is_journal = (
            layout.is_channel_file(os.path.basename(file_path)) or
            layout.is_channel_file(os.path.basename(rel)) or
            layout.is_channel_file(os.path.basename(real_path)) or
            "journal-link" in file_path
        )

        if is_journal:
            journal_label = get_journal_label(file_path, rel)
            target_read_path = real_path if os.path.exists(real_path) else abs_path
            if not os.path.exists(target_read_path) and "journal-link" in file_path:
                cand = os.path.normpath(os.path.join(project_dir, layout.PROJECTS_DIR, "THU-SU-THAT", layout.CHANNEL_FILE))
                if os.path.exists(cand):
                    target_read_path = cand
                else:
                    cand_opc = os.path.normpath(os.path.join(project_dir, layout.OPC_PROJECTS_DIR, "THU-SU-THAT", layout.OPC_CHANNEL_FILE))
                    if os.path.exists(cand_opc):
                        target_read_path = cand_opc

            if tool_name == "Write":
                if os.path.exists(target_read_path):
                    try:
                        with open(target_read_path, "r", encoding="utf-8", errors="replace") as f:
                            old_content = f.read()
                    except Exception as e:
                        return f"Không thể đọc tệp {journal_label} ({e}), chặn để bảo đảm an toàn."

                    new_content = tool_input.get("content", "")
                    if not new_content.startswith(old_content):
                        return f"Ghi tệp {journal_label} phải bảo toàn nội dung cũ và chỉ nối thêm vào cuối (append-only)."
            elif tool_name == "Edit":
                old_string = tool_input.get("old_string", "")
                new_string = tool_input.get("new_string", "")
                if not old_string or not new_string.startswith(old_string):
                    return f"Sửa tệp {journal_label} phải bảo toàn đoạn cũ và chỉ thêm vào sau (append-only)."
                if os.path.exists(target_read_path):
                    try:
                        with open(target_read_path, "r", encoding="utf-8", errors="replace") as f:
                            old_content = f.read()
                    except Exception as e:
                        return f"Không thể đọc tệp {journal_label} ({e}), chặn để bảo đảm an toàn."
                    if not old_content.endswith(old_string):
                        return f"Sửa tệp {journal_label} chỉ được phép nối vào cuối tệp hiện có, không được chèn vào giữa (append-only)."
            elif tool_name == "MultiEdit":
                edits = tool_input.get("edits", [])
                cur_content = None
                if os.path.exists(target_read_path):
                    try:
                        with open(target_read_path, "r", encoding="utf-8", errors="replace") as f:
                            cur_content = f.read()
                    except Exception as e:
                        return f"Không thể đọc tệp {journal_label} ({e}), chặn để bảo đảm an toàn."
                for ed in edits:
                    old_string = ed.get("old_string", "")
                    new_string = ed.get("new_string", "")
                    if not old_string or not new_string.startswith(old_string):
                        return f"Sửa tệp {journal_label} phải bảo toàn đoạn cũ và chỉ thêm vào sau (append-only)."
                    if cur_content is not None:
                        if not cur_content.endswith(old_string):
                            return f"Sửa tệp {journal_label} chỉ được phép nối vào cuối tệp hiện có, không được chèn vào giữa (append-only)."
                        cur_content = cur_content[:-len(old_string)] + new_string

        # Rào 4: Bảo vệ tệp khung liệt kê trong MANIFEST.md (+ chính MANIFEST.md)
        fw_match = match_framework_file((logical_rel, rel), framework_files)
        if fw_match:
            return _framework_msg(fw_match)

    # 2. Kiểm tra lệnh Bash
    elif tool_name == "Bash":
        cmd = tool_input.get("command", "")
        if not cmd or not cmd.strip():
            return ""

        commands, symlinks = bash_parser.parse_bash_script(cmd, cwd)
        real_proj_root = os.path.realpath(os.path.expanduser(project_dir))

        for sc in commands:
            exe = sc.executable
            words = sc.words
            sc_symlinks = getattr(sc, 'symlinks', symlinks)

            # A. Kiểm tra xoá hoặc can thiệp vào DU-AN-MAU-SU-THAT / _sample-ground-truth
            if exe in ('rm', 'unlink', 'rmdir'):
                for w in words[1:]:
                    if w.startswith('-'):
                        continue
                    rel = bash_parser.canonical_path(w, sc.cwd, project_dir, sc_symlinks)
                    logical_rel = bash_parser.logical_rel_path(w, sc.cwd, project_dir)
                    for cand in (rel, logical_rel):
                        if bash_parser.is_in_du_an_mau(cand):
                            _, sample_short = get_sample_labels(cand)
                            return f"Hành vi xoá hoặc di chuyển thư mục mẫu {sample_short} bị chặn."
            elif exe == 'find':
                has_delete = '-delete' in words or any(w in ('-exec', '-execdir') for w in words)
                if has_delete:
                    for w in words[1:]:
                        if w.startswith('-'):
                            break
                        rel = bash_parser.canonical_path(w, sc.cwd, project_dir, sc_symlinks)
                        logical_rel = bash_parser.logical_rel_path(w, sc.cwd, project_dir)
                        for cand in (rel, logical_rel):
                            if bash_parser.is_in_du_an_mau(cand):
                                _, sample_short = get_sample_labels(cand)
                                return f"Hành vi xoá hoặc di chuyển thư mục mẫu {sample_short} bị chặn."

            # B. Kiểm tra tất cả write targets (cộng trash, curl -o, patch)
            targets = list(bash_parser.extract_write_targets(sc, sc_symlinks)) + _extract_extra_targets_b2(sc)
            is_move_cmd = (exe == 'mv' or (exe == 'git' and 'mv' in words))
            mv_sources = []
            mv_dest = ""
            if exe == 'mv':
                mv_args = [w.strip("'\"") for w in words[1:] if not w.startswith('-') and w.strip("'\"")]
                if len(mv_args) >= 2:
                    mv_sources = mv_args[:-1]
                    mv_dest = mv_args[-1]

            for target_path, reason in targets:
                rel = bash_parser.canonical_path(target_path, sc.cwd, project_dir, sc_symlinks)
                logical_rel = bash_parser.logical_rel_path(target_path, sc.cwd, project_dir)

                # Guard against disabling hooks in .claude/settings(.local).json via Bash
                if _is_settings_target((logical_rel, rel)) and "disableAllHooks" in cmd:
                    return DISABLE_HOOKS_MSG

                for cand in (logical_rel, rel):
                    # Rào 0 (mục 12): Dời cả thư mục gốc dự án hoặc thư mục dự án có ngăn kết quả / bản chốt
                    if is_move_cmd or reason.startswith('mv ') or reason.startswith('git mv '):
                        parts = [p for p in cand.replace('\\', '/').split('/') if p and p != '.']
                        if len(parts) == 1 and layout.is_projects_root(parts[0]):
                            return f"Hành vi dời toàn bộ thư mục gốc dự án ({parts[0]}) bị chặn để bảo vệ các đầu ra đã chốt."
                        if len(parts) == 2 and layout.is_projects_root(parts[0]):
                            proj_abs = os.path.join(real_proj_root, parts[0], parts[1])
                            if project_has_outputs_or_final(proj_abs):
                                return f"Hành vi dời thư mục dự án ({parts[0]}/{parts[1]}) đang có ngăn kết quả hoặc bản chốt bị chặn."

                    # Rào 1: Ghi hoặc tạo liên kết vào DU-AN-MAU-SU-THAT / _sample-ground-truth
                    if bash_parser.is_in_du_an_mau(cand):
                        sample_full, _ = get_sample_labels(cand)
                        return f"Lệnh ghi/sửa vào {sample_full} bị chặn. Thư mục mẫu chỉ được đọc."

                    # Rào 2: Ghi đè, xoá hoặc tạo liên kết vào DAU-RA / outputs hoặc _final
                    if bash_parser.is_dau_ra_or_final(cand):
                        out_label, _ = get_outputs_labels(cand)
                        abs_t = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(target_path)))
                        if sc_symlinks and cand == rel:
                            for l_k, t_v in sc_symlinks.items():
                                abs_lk = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(l_k)))
                                abs_tv = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(t_v)))
                                if abs_t == abs_lk:
                                    abs_t = abs_tv
                                    break
                                elif abs_t.startswith(abs_lk + '/'):
                                    abs_t = abs_tv + abs_t[len(abs_lk):]
                                    break

                        real_t = os.path.realpath(abs_t)
                        is_delete_or_link_op = (
                            exe in ('unlink', 'rmdir', 'rm', 'ln') or
                            reason.startswith('rm ') or
                            reason.startswith('git rm') or
                            reason.startswith('git mv') or
                            reason.startswith('unlink') or
                            reason.startswith('rmdir') or
                            reason.startswith('ln ') or
                            reason == 'cp hardlink source' or
                            'os.unlink' in reason or
                            'os.remove' in reason or
                            'os.rmdir' in reason or
                            'Path.unlink' in reason or
                            'Path.rmdir' in reason
                        )
                        if is_delete_or_link_op or os.path.exists(real_t) or os.path.lexists(abs_t):
                            return f"Lệnh ghi đè hoặc tạo liên kết lên tệp ({os.path.basename(target_path)}) trong {out_label} bị chặn. Đầu ra đã chốt là bất biến."

                    # Rào 3: Bảo vệ tệp nhật ký (nhat-ky.md / CHANNEL.md) qua Bash — chỉ cho phép nối thêm (>>, tee -a/--append)
                    abs_j = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(target_path)))
                    if sc_symlinks and cand == rel:
                        for l_k, t_v in sc_symlinks.items():
                            abs_lk = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(l_k)))
                            abs_tv = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(t_v)))
                            if abs_j == abs_lk:
                                abs_j = abs_tv
                                break
                            elif abs_j.startswith(abs_lk + '/'):
                                abs_j = abs_tv + abs_j[len(abs_lk):]
                                break
                    real_j = os.path.realpath(abs_j)
                    is_journal_target = (
                        layout.is_channel_file(os.path.basename(target_path)) or
                        layout.is_channel_file(os.path.basename(cand)) or
                        layout.is_channel_file(os.path.basename(real_j)) or
                        "journal-link" in target_path
                    )
                    if is_journal_target:
                        is_append_only = (
                            bool(re.match(r'^redirection \d*>>$', reason)) or
                            reason in ("tee append target", "sponge append target")
                        )
                        if not is_append_only:
                            journal_label = get_journal_label(target_path, cand)
                            return f"Tệp nhật ký ({journal_label}) chỉ được phép nối thêm vào cuối (>>, exec N>>, tee -a hoặc sponge -a), không được xoá, dời hay ghi đè qua Bash."

                # Rào 4: Bảo vệ tệp khung theo MANIFEST.md (+ chính MANIFEST.md, không phân biệt hoa thường) và thư mục chứa tệp khung
                fw_candidates = [logical_rel, rel]
                if reason == "mv source or destination" and mv_sources:
                    abs_mv = os.path.normpath(os.path.join(sc.cwd, os.path.expanduser(target_path)))
                    if target_path.endswith('/') or os.path.isdir(abs_mv):
                        for src in mv_sources:
                            joined = os.path.join(target_path, os.path.basename(src.rstrip('/')))
                            fw_candidates.append(bash_parser.logical_rel_path(joined, sc.cwd, project_dir))
                            fw_candidates.append(bash_parser.canonical_path(joined, sc.cwd, project_dir, sc_symlinks))
                fw_match = match_framework_file(fw_candidates, framework_files)
                if fw_match:
                    return _framework_msg(fw_match)

                # Block deleting or moving an ancestor directory containing framework files (e.g., mv .claude, trash scripts).
                is_dir_move_or_del = (
                    reason in ("trash target", "rm target", "rmdir target", "unlink target", "git rm target")
                    or (reason == "mv source or destination" and (not mv_sources or target_path in mv_sources))
                    or reason.startswith("git mv")
                )
                if is_dir_move_or_del:
                    dir_match = match_framework_dir((logical_rel, rel), framework_dirs)
                    if dir_match:
                        return _framework_msg(dir_match)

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

        violation = check_protection(tool_name, tool_input, cwd, project_dir)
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
