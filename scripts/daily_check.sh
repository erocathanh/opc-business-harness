#!/bin/bash
# scripts/daily_check.sh — Tự động kiểm tra máy và sao lưu hàng ngày lúc 07:00
# Tuyệt đối KHÔNG gọi Claude Code trong script này.

set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
mkdir -p "$ROOT/logs"

LOG_FILE="$ROOT/logs/daily_check.log"
NOW="$(date "+%Y-%m-%d %H:%M:%S")"

echo "=== BẮT ĐẦU KIỂM TRA ĐỊNH KỲ: $NOW ===" >> "$LOG_FILE"

# 1. Kiểm tra môi trường máy
echo "--- Chạy check_machine.sh ---" >> "$LOG_FILE"
/bin/bash "$ROOT/scripts/check_machine.sh" >> "$LOG_FILE" 2>&1
CHECK_STATUS=$?
echo "Trạng thái check_machine: $CHECK_STATUS" >> "$LOG_FILE"

# 2. Thực hiện sao lưu tự động
echo "--- Chạy backup.sh ---" >> "$LOG_FILE"
/bin/bash "$ROOT/scripts/backup.sh" >> "$LOG_FILE" 2>&1
BACKUP_STATUS=$?
echo "Trạng thái backup: $BACKUP_STATUS" >> "$LOG_FILE"

echo "=== HOÀN TẤT KIỂM TRA ĐỊNH KỲ: $(date "+%Y-%m-%d %H:%M:%S") ===" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"

if [ "$CHECK_STATUS" -le 2 ] && [ "$BACKUP_STATUS" -eq 0 ]; then
    exit 0
else
    exit 1
fi
