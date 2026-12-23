#!/bin/bash
# scripts/update.sh — Cập nhật phiên bản mới của bộ khung từ kho từ xa
# Tương thích /bin/bash 3.2. Không dùng reset --hard, bảo vệ dữ liệu người dùng.

set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$ROOT"

echo "=== CẬP NHẬT KHUNG VẬN HÀNH (opc-business-harness) ==="

PYTHON="/usr/bin/python3"
if [ ! -x "$PYTHON" ]; then
    PYTHON="python3"
fi

# 1. Check for locally modified framework files
# Framework files = all git-tracked files except MANIFEST.md
if ! "$PYTHON" - << 'PYEOF'
import os
import shutil
import subprocess
import sys
from datetime import datetime

proc = subprocess.run(
    ["git", "-c", "core.quotepath=false", "status", "--porcelain", "-z"],
    capture_output=True,
)
if proc.returncode != 0:
    err_msg = proc.stderr.decode("utf-8", errors="replace").strip()
    print(f"❌ Không kiểm tra được trạng thái git: {err_msg}")
    sys.exit(1)

raw = proc.stdout
if not raw:
    sys.exit(0)

tokens = raw.split(b"\x00")
modified = []
deleted = []
other = []

i = 0
while i < len(tokens):
    tok = tokens[i]
    if not tok:
        i += 1
        continue
    if len(tok) < 4 or tok[2:3] != b" ":
        other.append(tok.decode("utf-8", errors="replace"))
        i += 1
        continue

    xy = tok[:2].decode("ascii", errors="replace")
    x = xy[0]
    rel_path = tok[3:].decode("utf-8", errors="replace")

    if x in ("R", "C"):
        # Rename and copy entries emit two NUL-delimited paths: new\0orig\0
        orig_path = tokens[i + 1].decode("utf-8", errors="replace") if i + 1 < len(tokens) else ""
        i += 2
        other.append(f"{xy} {orig_path} -> {rel_path}")
        continue

    i += 1
    if xy in ("??", "!!"):
        continue
    if rel_path == "MANIFEST.md":
        continue

    if xy in (" M", "M ", "MM"):
        modified.append(rel_path)
    elif xy in (" D", "D "):
        deleted.append(rel_path)
    else:
        other.append(f"{xy} {rel_path}")

if not (modified or deleted or other):
    sys.exit(0)

if other:
    print("❌ PHÁT HIỆN TỆP KHUNG CÓ THAY ĐỔI CHƯA RÕ:")
    for rel_path in modified:
        print(f"   M  {rel_path}")
    for rel_path in deleted:
        print(f"   D  {rel_path}")
    for item in other:
        print(f"   {item}")
    print("Anh chị chụp màn hình này gửi vào nhóm lớp để được giúp.")
    sys.exit(1)

def sh_single_quote(path):
    return "'" + path.replace("'", "'\\''") + "'"

all_changed = modified + deleted
backup_dir_rel = None

if modified:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir_rel = f"CLAUDE-MASTER/LUU-TRU/ban-sua-tep-khung-{stamp}"
    for rel_path in modified:
        dst = os.path.join(backup_dir_rel, rel_path)
        try:
            parent = os.path.dirname(dst)
            if parent:
                os.makedirs(parent, exist_ok=True)
            if os.path.islink(rel_path):
                link_target = os.readlink(rel_path)
                os.symlink(link_target, dst)
            else:
                shutil.copy2(rel_path, dst)
        except OSError as exc:
            print(f"❌ Không thể cất bản sửa {rel_path} vào {backup_dir_rel}/: {exc}")
            sys.exit(1)

print("❌ TỆP KHUNG ĐÃ BỊ SỬA, chưa cập nhật gì:")
for rel_path in all_changed:
    print(f"   {rel_path}")
if backup_dir_rel:
    print(f"✅ Đã cất bản anh chị sửa vào: {backup_dir_rel}/")

print()
print("Làm tiếp hai lệnh, xong lệnh trước mới chạy lệnh sau:")
print("1. Trả tệp khung về bản gốc:")
for rel_path in all_changed:
    print(f"   git checkout HEAD -- {sh_single_quote(rel_path)}")
print("2. Cập nhật:")
print("   /bin/bash scripts/update.sh")

if backup_dir_rel:
    print()
    print("Cập nhật xong, mở Claude Code và dán câu này để giữ luật riêng của anh chị:")
    print(f"   Đọc các tệp trong {backup_dir_rel}/, so với tệp khung hiện tại, chép phần luật riêng của tôi sang CLAUDE-MASTER/BO-NHO.md. Không sửa tệp khung.")

sys.exit(1)
PYEOF
then
    exit 1
fi

# 2. Kiểm tra cấu hình remote
if ! git remote get-url origin >/dev/null 2>&1; then
    echo "ℹ️  Repo hiện đang ở chế độ cục bộ (chưa cấu hình upstream remote origin)."
    echo "   Bỏ qua bước kéo mã từ xa. Tiến hành kiểm tra tính toàn vẹn hệ thống..."
else
    echo "--- Đang kéo cập nhật từ xa (git pull --ff-only) ---"
    if ! git pull --ff-only; then
        echo "❌ Không thể cập nhật tự động (không fast-forward được)."
        echo "   Nhánh cục bộ có commit xung đột với nhánh chính từ xa."
        echo "   Hãy kiểm tra lịch sử git hoặc liên hệ hỗ trợ."
        exit 1
    fi
    echo "✅ Kéo mã mới thành công."
fi

# 3. Chạy kiểm tra manifest và hook an toàn sau khi cập nhật
echo "--- Kiểm tra tính toàn vẹn (check_manifest) ---"
if [ -f "$ROOT/scripts/check_manifest.sh" ]; then
    /bin/bash "$ROOT/scripts/check_manifest.sh" || {
        echo "❌ Kiểm tra manifest không đạt sau khi cập nhật."
        exit 1
    }
fi

echo "--- Kiểm tra bộ hook an toàn (test_hooks) ---"
if [ -f "$ROOT/scripts/test_hooks.sh" ]; then
    /bin/bash "$ROOT/scripts/test_hooks.sh" || {
        echo "❌ Kiểm tra hook an toàn không đạt sau khi cập nhật."
        exit 1
    }
fi

echo "========================================="
echo "✅ Cập nhật và kiểm tra toàn bộ hệ thống hoàn tất!"

# Remind when trial project DAU-VAO has no non-.gitkeep files (do not invoke setup.sh automatically)
THU_DAU_VAO_DIR="$ROOT/CAC-DU-AN/THU-SU-THAT/DAU-VAO"
THU_DAU_VAO_FILES=0
if [ -d "$THU_DAU_VAO_DIR" ]; then
    THU_DAU_VAO_FILES="$(find "$THU_DAU_VAO_DIR" -type f ! -name '.gitkeep' 2>/dev/null | wc -l | tr -d ' ')"
fi
if [ "$THU_DAU_VAO_FILES" -eq 0 ]; then
    echo "Dự án mẫu THU-SU-THAT đang trống. Chạy /bin/bash scripts/setup.sh để có dữ liệu mẫu, tệp của anh chị giữ nguyên."
fi
