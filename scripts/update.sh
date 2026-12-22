#!/bin/bash
# scripts/update.sh — Cập nhật phiên bản mới của bộ khung từ kho từ xa
# Tương thích /bin/bash 3.2. Không dùng reset --hard, bảo vệ dữ liệu người dùng.

set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$ROOT"

echo "=== CẬP NHẬT KHUNG VẬN HÀNH (opc-business-harness) ==="

# 1. Kiểm tra các tệp khung bị sửa đổi cục bộ
# Tệp khung = mọi tệp được git theo dõi trừ MANIFEST.md
MODIFIED_FRAMEWORK_FILES=$(git status --porcelain | grep -v '^??' | grep -v 'MANIFEST.md' || true)

if [ -n "$MODIFIED_FRAMEWORK_FILES" ]; then
    echo "❌ PHÁT HIỆN TỆP KHUNG ĐÃ BỊ SỬA ĐỔI CỤC BỘ:"
    echo "$MODIFIED_FRAMEWORK_FILES"
    echo
    echo "Để bảo vệ các tuỳ chỉnh của anh chị khỏi bị ghi đè:"
    echo "1. Chép các nội dung anh chị đã sửa sang tệp: CLAUDE-MASTER/BO-NHO.md"
    echo "2. Hoàn nguyên tệp khung về trạng thái ban đầu"
    echo "3. Sau đó chạy lại /bin/bash scripts/update.sh"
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
