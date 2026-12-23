#!/bin/bash
# scripts/check_machine.sh — Kiểm tra môi trường máy Mac trước khi vận hành
# Tương thích /bin/bash 3.2, chỉ dùng công cụ BSD chuẩn trên macOS.

set -u

# 1. Kiểm tra đầu tiên: Command Line Tools
if ! xcode-select -p >/dev/null 2>&1; then
    echo "❌ Thiếu Command Line Tools (git, python3 và các hook an toàn chưa chạy được)"
    echo "CÀI: xcode-select --install"
    exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
CURRENT_DIR="$(pwd -P)"

HAS_REQUIRED_ERROR=0
HAS_OPTIONAL_WARNING=0

echo "=== KIỂM TRA MÔI TRƯỜNG MÁY (opc-business-harness) ==="

# 2. Kiểm tra bắt buộc: Đứng ở gốc repo
if [ "$ROOT" != "$CURRENT_DIR" ]; then
    echo "❌ Không đứng ở gốc thư mục dự án"
    echo "   Thư mục hiện tại: $CURRENT_DIR"
    echo "   Gốc repo: $ROOT"
    echo "   HÃY CHẠY: cd \"$ROOT\""
    HAS_REQUIRED_ERROR=1
else
    echo "✅ Thư mục làm việc: Gốc dự án ($ROOT)"
fi

# 3. Kiểm tra bắt buộc: macOS >= 13
OS_VER="$(sw_vers -productVersion 2>/dev/null || echo "0.0")"
MAJOR_VER="$(echo "$OS_VER" | cut -d. -f1)"
if [ "$MAJOR_VER" -lt 13 ]; then
    echo "❌ Phiên bản macOS ($OS_VER) quá cũ. Yêu cầu macOS 13 (Ventura) trở lên."
    HAS_REQUIRED_ERROR=1
else
    echo "✅ Hệ điều hành: macOS $OS_VER (>= 13)"
fi

# 4. Kiểm tra bắt buộc: /usr/bin/python3 >= 3.9
if [ ! -x "/usr/bin/python3" ]; then
    echo "❌ Không tìm thấy /usr/bin/python3"
    HAS_REQUIRED_ERROR=1
else
    PY_VER="$(/usr/bin/python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null || echo "0.0")"
    PY_MAJOR="$(echo "$PY_VER" | cut -d. -f1)"
    PY_MINOR="$(echo "$PY_VER" | cut -d. -f2)"
    if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 9 ]; }; then
        echo "❌ /usr/bin/python3 phiên bản $PY_VER < 3.9. Cần Python >= 3.9."
        HAS_REQUIRED_ERROR=1
    else
        echo "✅ Trình thông dịch: /usr/bin/python3 ($PY_VER >= 3.9)"
    fi
fi

# 5. Kiểm tra bắt buộc: .claude/settings.json hợp lệ
SETTINGS_FILE="$ROOT/.claude/settings.json"
if [ ! -f "$SETTINGS_FILE" ]; then
    echo "❌ Thiếu tệp cấu hình .claude/settings.json"
    HAS_REQUIRED_ERROR=1
else
    if /usr/bin/python3 -c "
import json, sys
with open('$SETTINGS_FILE') as f:
    d = json.load(f)
hooks = d.get('hooks', {})
for sec in ('PreToolUse', 'PostToolUse'):
    items = hooks.get(sec, [])
    assert items and isinstance(items, list)
    for it in items:
        assert 'matcher' in it and isinstance(it.get('hooks'), list) and it['hooks']
        for h in it['hooks']:
            assert h.get('type') == 'command' and 'command' in h
" >/dev/null 2>&1; then
        echo "✅ Tệp cấu hình: .claude/settings.json hợp lệ (cú pháp JSON và cấu trúc hook Claude Code)"
    else
        echo "❌ .claude/settings.json lỗi cú pháp JSON hoặc sai cấu trúc mảng hooks Claude Code"
        HAS_REQUIRED_ERROR=1
    fi
fi

# 6. Kiểm tra bắt buộc: 8 hook an toàn đạt kết quả test
if [ -x "$ROOT/scripts/test_hooks.sh" ]; then
    HOOK_RES="$("$ROOT/scripts/test_hooks.sh" 2>&1)"
    if echo "$HOOK_RES" | grep -q "RESULT PASS"; then
        echo "✅ Bộ 8 hook an toàn: Đạt toàn bộ phép thử (RESULT PASS)"
    else
        echo "❌ Bộ hook an toàn không đạt phép thử:"
        echo "$HOOK_RES" | tail -n 5
        HAS_REQUIRED_ERROR=1
    fi
else
    echo "❌ Không tìm thấy hoặc thiếu quyền thực thi scripts/test_hooks.sh"
    HAS_REQUIRED_ERROR=1
fi

echo "--- Kiểm tra các mục tuỳ chọn ---"

# 7. Tuỳ chọn: claude CLI trên PATH
if which claude >/dev/null 2>&1; then
    echo "✅ Công cụ Claude Code: $(which claude)"
else
    if [ -x "$HOME/.local/bin/claude" ]; then
        echo "⚠️ Claude Code đã cài tại ~/.local/bin/claude nhưng chưa có trong PATH"
        echo "   CÀI: echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc"
        HAS_OPTIONAL_WARNING=1
    else
        echo "⚠️ Chưa tìm thấy lệnh claude trên PATH. Cần cài Claude Code để chạy."
        HAS_OPTIONAL_WARNING=1
    fi
fi

# 8. Tuỳ chọn: 3 tệp CLAUDE-MASTER
MASTER_OK=1
for f in "CLAUDE.md" "BO-NHO.md" "BANG-DIEU-KHIEN.md"; do
    if [ ! -f "$ROOT/CLAUDE-MASTER/$f" ]; then
        MASTER_OK=0
    fi
done
if [ "$MASTER_OK" -eq 1 ]; then
    echo "✅ 3 tệp CLAUDE-MASTER: Đầy đủ (CLAUDE.md, BO-NHO.md, BANG-DIEU-KHIEN.md)"
else
    echo "⚠️ CLAUDE-MASTER/ chưa đủ 3 tệp thật (chạy /bin/bash scripts/setup.sh để khởi tạo từ khuôn)"
    HAS_OPTIONAL_WARNING=1
fi
if [ -f "$ROOT/CLAUDE-MASTER/BO-NHO.md" ] && grep -qF '[Lĩnh vực hoạt động của tôi]' "$ROOT/CLAUDE-MASTER/BO-NHO.md"; then
    echo "ℹ️  Tệp bộ nhớ CLAUDE-MASTER/BO-NHO.md còn là mẫu trống. Câu nhờ AI điền: CLAUDE-MASTER/cau-lenh-dien-bo-nho.txt"
fi

# 9. Tuỳ chọn: Vị trí thư mục tránh vùng TCC / iCloud
case "$ROOT" in
    "$HOME/Desktop"*|"$HOME/Documents"*|"$HOME/Downloads"*|"$HOME/Library/Mobile Documents"*|"$HOME/Library/CloudStorage"*)
        echo "⚠️ Thư mục dự án đang nằm trong vùng quản lý TCC/iCloud đồng bộ:"
        echo "   $ROOT"
        echo "   Khuyến nghị: Chuyển dự án sang thư mục gốc cá nhân (ví dụ ~/opc-business-harness) để tránh bị macOS giới hạn quyền chạy ngầm."
        HAS_OPTIONAL_WARNING=1
        ;;
    *)
        echo "✅ Vị trí thư mục: Nằm ngoài vùng TCC/iCloud nhạy cảm"
        ;;
esac

# 10. Tuỳ chọn: Thư mục sao lưu backups (nếu có) quyền 700
# Match backup.sh OPC_BACKUP_ROOT default path
BACKUP_DIR="${OPC_BACKUP_ROOT:-$HOME/opc-business-harness-backups}"
if [ -d "$BACKUP_DIR" ]; then
    PERMS="$(stat -f "%Lp" "$BACKUP_DIR" 2>/dev/null || echo "777")"
    if [ "$PERMS" != "700" ]; then
        echo "⚠️ Thư mục backups ($BACKUP_DIR) có quyền $PERMS (rộng hơn 700)"
        echo "   HÃY CHẠY: chmod 700 \"$BACKUP_DIR\""
        HAS_OPTIONAL_WARNING=1
    else
        echo "✅ Thư mục sao lưu: Quyền 700 an toàn"
    fi
fi

echo "========================================="
if [ "$HAS_REQUIRED_ERROR" -eq 1 ]; then
    echo "KẾT LUẬN: ❌ THIẾU YÊU CẦU BẮT BUỘC. Hãy xử lý các mục ❌ ở trên."
    exit 1
elif [ "$HAS_OPTIONAL_WARNING" -eq 1 ]; then
    echo "KẾT LUẬN: ⚠️ MÔI TRƯỜNG ĐỦ CHẠY CƠ BẢN, NHƯNG CẦN LƯU Ý CÁC MỤC ⚠️."
    exit 2
else
    echo "KẾT LUẬN: ✅ MÔI TRƯỜNG HOÀN TOÀN ĐẠT CHUẨN."
    exit 0
fi
