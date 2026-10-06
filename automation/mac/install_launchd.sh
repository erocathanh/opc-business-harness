#!/bin/bash
# automation/mac/install_launchd.sh — Cài đặt lịch chạy ngầm launchd lúc 07:00 hàng ngày
# Tương thích /bin/bash 3.2 macOS. Sử dụng python3 + plistlib để sinh tệp plist an toàn.

set -u

ROOT="$(cd "$(dirname "$0")/../.." && pwd -P)"
LABEL="com.opc-business-harness.daily-check"
PLIST_FILE="$HOME/Library/LaunchAgents/${LABEL}.plist"

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN=1
fi

echo "=== CÀI ĐẶT LỊCH CHẠY NGẦM LAUNCHD (07:00 HÀNG NGÀY) ==="

# 1. Kiểm tra vị trí thư mục (từ chối cài nếu nằm trong vùng quản lý TCC / iCloud)
case "$ROOT" in
    "$HOME/Desktop"*|"$HOME/Documents"*|"$HOME/Downloads"*|"$HOME/Library/Mobile Documents"*|"$HOME/Library/CloudStorage"*)
        echo "❌ TỪ CHỐI CÀI ĐẶT:"
        echo "Thư mục dự án đang nằm trong vùng quản lý bảo mật TCC hoặc iCloud:"
        echo "  $ROOT"
        echo "launchd không được cấp quyền truy cập các thư mục này khi chạy nền."
        echo "Hãy chuyển dự án sang thư mục như ~/opc-business-harness trước khi cài đặt lịch chạy ngầm."
        exit 1
        ;;
    *)
        echo "✅ Vị trí thư mục hợp lệ: $ROOT"
        ;;
esac

mkdir -p "$ROOT/logs"
mkdir -p "$HOME/Library/LaunchAgents"

TARGET_PLIST="$PLIST_FILE"
if [ "$DRY_RUN" -eq 1 ]; then
    TARGET_PLIST="$(mktemp /tmp/${LABEL}.XXXXXX.plist)"
    echo "ℹ️  Chế độ thử nghiệm (--dry-run): Sinh tệp tại $TARGET_PLIST"
fi

# 2. Sinh tệp plist bằng Python plistlib chuẩn
/usr/bin/python3 - << EOF
import plistlib
import os

root_dir = "$ROOT"
home_dir = "$HOME"
target_file = "$TARGET_PLIST"

plist_data = {
    "Label": "$LABEL",
    "ProgramArguments": ["/bin/bash", os.path.join(root_dir, "scripts", "daily_check.sh")],
    "WorkingDirectory": root_dir,
    "StartCalendarInterval": {
        "Hour": 7,
        "Minute": 0
    },
    "StandardOutPath": os.path.join(root_dir, "logs", "launchd.stdout.log"),
    "StandardErrorPath": os.path.join(root_dir, "logs", "launchd.stderr.log"),
    "EnvironmentVariables": {
        "PATH": f"{home_dir}/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    }
}

with open(target_file, "wb") as f:
    plistlib.dump(plist_data, f)
EOF

if [ $? -ne 0 ]; then
    echo "❌ Lỗi khi sinh tệp plist."
    exit 1
fi

chmod 644 "$TARGET_PLIST"

# 3. Kiểm tra cú pháp plist bằng plutil
if ! plutil -lint "$TARGET_PLIST" >/dev/null 2>&1; then
    echo "❌ Tệp plist không hợp lệ theo plutil."
    rm -f "$TARGET_PLIST"
    exit 1
fi
echo "✅ Tệp plist hợp lệ (plutil -lint đạt)."

if [ "$DRY_RUN" -eq 1 ]; then
    echo "✅ [DRY-RUN THÀNH CÔNG] Nội dung plist:"
    cat "$TARGET_PLIST"
    rm -f "$TARGET_PLIST"
    exit 0
fi

# 4. Đăng ký với hệ điều hành macOS qua launchctl (chỉ khi không dry-run)
UID_NUM="$(id -u)"
launchctl bootout "gui/$UID_NUM/$LABEL" 2>/dev/null || true

echo "Đang nạp dịch vụ vào launchctl (gui/$UID_NUM)..."
if ! launchctl bootstrap "gui/$UID_NUM" "$PLIST_FILE"; then
    echo "❌ Lỗi khi nạp dịch vụ qua launchctl bootstrap."
    exit 1
fi

launchctl kickstart -p "gui/$UID_NUM/$LABEL" 2>/dev/null || true

echo "========================================="
echo "✅ CÀI ĐẶT THÀNH CÔNG!"
echo "Dịch vụ sẽ tự động chạy lúc 07:00 sáng mỗi ngày."
echo "Lưu ý bật: Cài đặt hệ thống → Cài đặt chung → Mục đăng nhập & Tiện ích mở rộng → Cho phép chạy nền."
