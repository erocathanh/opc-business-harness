#!/bin/bash
# scripts/backup.sh — Sao lưu an toàn dữ liệu vận hành CAC-DU-AN/ và CLAUDE-MASTER/
# Tương thích /bin/bash 3.2 macOS. Tuân thủ §11.

set -u
umask 077

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
BK="${OPC_BACKUP_ROOT:-$HOME/opc-business-harness-backups}"

mkdir -p "$BK"
chmod 700 "$BK"

NOW_STR="$(date "+%Y%m%d-%H%M%S")"
DEST_DIR="$BK/$NOW_STR"

if [ -e "$DEST_DIR" ]; then
    echo "Lỗi: Thư mục sao lưu $DEST_DIR đã tồn tại."
    exit 1
fi

mkdir -p "$DEST_DIR"

# Chép CLAUDE-MASTER/ và CAC-DU-AN/ bằng cp -Rp (không rsync)
if [ -d "$ROOT/CLAUDE-MASTER" ]; then
    cp -Rp "$ROOT/CLAUDE-MASTER" "$DEST_DIR/"
fi

if [ -d "$ROOT/CAC-DU-AN" ]; then
    cp -Rp "$ROOT/CAC-DU-AN" "$DEST_DIR/"
fi

echo "✅ Đã sao lưu dữ liệu vào: $DEST_DIR"

# Giữ tối đa 14 bản sao lưu gần nhất theo khuôn ngày giờ §11
if [ -n "$BK" ] && [ -d "$BK" ]; then
    OLD_BACKUPS=$(find "$BK" -mindepth 1 -maxdepth 1 -type d -name '20[0-9][0-9][01][0-9][0-3][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]' | sort -r | tail -n +15)
    if [ -n "$OLD_BACKUPS" ]; then
        echo "$OLD_BACKUPS" | while IFS= read -r old_dir; do
            case "$old_dir" in
                "$BK"/20*)
                    rm -rf "$old_dir"
                    ;;
            esac
        done
    fi
fi

exit 0
