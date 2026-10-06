#!/bin/bash
# automation/mac/uninstall_launchd.sh — Gỡ bỏ lịch chạy ngầm launchd của opc-business-harness
# Tương thích /bin/bash 3.2 macOS.

set -u

LABEL="com.opc-business-harness.daily-check"
PLIST_FILE="$HOME/Library/LaunchAgents/${LABEL}.plist"

echo "=== GỠ BỎ LỊCH CHẠY NGẦM LAUNCHD ==="

UID_NUM="$(id -u)"
if launchctl print "gui/$UID_NUM/$LABEL" >/dev/null 2>&1; then
    echo "Đang dừng dịch vụ qua launchctl bootout..."
    launchctl bootout "gui/$UID_NUM/$LABEL" 2>/dev/null || true
fi

if [ -f "$PLIST_FILE" ]; then
    rm -f "$PLIST_FILE"
    echo "✅ Đã xoá tệp cấu hình: $PLIST_FILE"
else
    echo "ℹ️  Tệp cấu hình không tồn tại: $PLIST_FILE"
fi

echo "========================================="
echo "✅ Đã gỡ bỏ dịch vụ chạy ngầm thành công."
