#!/bin/bash
# scripts/setup.sh — Khởi tạo môi trường làm việc từ các khuôn mẫu
# Tương thích /bin/bash 3.2, chỉ dùng công cụ chuẩn.

set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
echo "=== KHỞI TẠO KHUNG VẬN HÀNH DOANH NGHIỆP (opc-business-harness) ==="

# 1. Khởi tạo các tệp thật trong CLAUDE-MASTER từ khuôn mẫu
echo "--- Khởi tạo tệp vận hành trong CLAUDE-MASTER/ ---"
mkdir -p "$ROOT/CLAUDE-MASTER/LUU-TRU"
mkdir -p "$ROOT/logs"

if [ ! -f "$ROOT/CLAUDE-MASTER/BO-NHO.md" ]; then
    if [ -f "$ROOT/CLAUDE-MASTER/BO-NHO.template.md" ]; then
        cp "$ROOT/CLAUDE-MASTER/BO-NHO.template.md" "$ROOT/CLAUDE-MASTER/BO-NHO.md"
        echo "✅ Đã tạo CLAUDE-MASTER/BO-NHO.md từ khuôn mẫu"
    fi
else
    echo "ℹ️  CLAUDE-MASTER/BO-NHO.md đã tồn tại (giữ nguyên, không đè)"
fi

if [ ! -f "$ROOT/CLAUDE-MASTER/BANG-DIEU-KHIEN.md" ]; then
    if [ -f "$ROOT/CLAUDE-MASTER/BANG-DIEU-KHIEN.template.md" ]; then
        TODAY="$(date +%Y-%m-%d)"
        sed "s/\[YYYY-MM-DD\]/$TODAY/g" "$ROOT/CLAUDE-MASTER/BANG-DIEU-KHIEN.template.md" > "$ROOT/CLAUDE-MASTER/BANG-DIEU-KHIEN.md"
        echo "✅ Đã tạo CLAUDE-MASTER/BANG-DIEU-KHIEN.md từ khuôn mẫu"
    fi
else
    echo "ℹ️  CLAUDE-MASTER/BANG-DIEU-KHIEN.md đã tồn tại (giữ nguyên, không đè)"
fi

# 2. Khởi tạo dự án THU-SU-THAT từ mẫu
echo "--- Khởi tạo dự án THU-SU-THAT/ ---"
THU_DIR="$ROOT/CAC-DU-AN/THU-SU-THAT"
MAU_DIR="$ROOT/CAC-DU-AN/DU-AN-MAU-SU-THAT"

mkdir -p "$THU_DIR/DAU-VAO"
mkdir -p "$THU_DIR/DANG-LAM"
mkdir -p "$THU_DIR/DAU-RA"
mkdir -p "$THU_DIR/THAM-KHAO"
mkdir -p "$THU_DIR/BAN-MAU"

# Populate sample DAU-VAO files only when destination has zero non-.gitkeep files
THU_DAU_VAO_COUNT="$(find "$THU_DIR/DAU-VAO" -type f ! -name '.gitkeep' 2>/dev/null | wc -l | tr -d ' ')"
if [ "$THU_DAU_VAO_COUNT" -eq 0 ] && [ -d "$MAU_DIR/DAU-VAO" ]; then
    # Copy sample files byte-for-byte preserving relative directories and spaces in paths
    while IFS= read -r -d '' src_file; do
        rel_path="${src_file#"$MAU_DIR/DAU-VAO/"}"
        dest_file="$THU_DIR/DAU-VAO/$rel_path"
        mkdir -p "$(dirname "$dest_file")"
        cp -p "$src_file" "$dest_file"
    done < <(find "$MAU_DIR/DAU-VAO" -type f ! -name '.gitkeep' -print0)
    COPIED_COUNT="$(find "$THU_DIR/DAU-VAO" -type f ! -name '.gitkeep' 2>/dev/null | wc -l | tr -d ' ')"
    echo "✅ Đã chép $COPIED_COUNT tệp dữ liệu mẫu vào CAC-DU-AN/THU-SU-THAT/DAU-VAO"
else
    echo "ℹ️ THU-SU-THAT đã có dữ liệu, giữ nguyên"
fi

if [ -d "$MAU_DIR" ]; then
    # Copy remaining top-level project files from template without overwriting or copying .gitkeep
    for item in "$MAU_DIR"/*; do
        [ -e "$item" ] || continue
        base="$(basename "$item")"
        [ "$base" = ".gitkeep" ] && continue
        [ "$base" = "DAU-VAO" ] && continue
        [ "$base" = "DU-AN.md" ] && continue
        [ "$base" = "nhat-ky.md" ] && continue
        if [ ! -e "$THU_DIR/$base" ]; then
            cp -R "$item" "$THU_DIR/$base"
        fi
    done
fi

if [ ! -f "$THU_DIR/DU-AN.md" ]; then
    cat << 'EOF' > "$THU_DIR/DU-AN.md"
# Dự án: THU-SU-THAT — Thử nghiệm bộ khung sự thật vận hành

> Dự án này để chạy thử, sửa hay xoá thoải mái. Bản mẫu gốc nằm ở CAC-DU-AN/DU-AN-MAU-SU-THAT, đừng sửa bản đó.

## Mục tiêu
Dự án đầu tiên để thử nghiệm đối soát sự thật vận hành, đọc tin nhắn khách hàng và che PII an toàn.

## Quyết định
- 2026-09-30: Khởi tạo dự án thử nghiệm đầu tiên trên máy cá nhân.

## Việc cần làm
- [ ] Chạy kỹ năng sự thật vận hành trên dữ liệu mẫu
- [ ] Đối soát doanh thu và tỷ lệ hoàn tiền
EOF
    echo "✅ Đã khởi tạo CAC-DU-AN/THU-SU-THAT/DU-AN.md"
fi

if [ ! -f "$THU_DIR/nhat-ky.md" ]; then
    TODAY_TIME="$(date "+%Y-%m-%d %H:%M")"
    cat << EOF > "$THU_DIR/nhat-ky.md"
# Nhật ký dự án THU-SU-THAT

- [$TODAY_TIME] BƯỚC 0 · xong · DU-AN.md · Khởi tạo dự án từ setup.sh
EOF
    echo "✅ Đã khởi tạo CAC-DU-AN/THU-SU-THAT/nhat-ky.md"
fi

# 3. Khởi tạo dự án thực tế đầu tiên: DU-AN-01
echo "--- Khởi tạo khung dự án thực tế: DU-AN-01/ ---"
DA1_DIR="$ROOT/CAC-DU-AN/DU-AN-01"
mkdir -p "$DA1_DIR/DAU-VAO"
mkdir -p "$DA1_DIR/DANG-LAM"
mkdir -p "$DA1_DIR/DAU-RA"
mkdir -p "$DA1_DIR/THAM-KHAO"
mkdir -p "$DA1_DIR/BAN-MAU"

if [ ! -f "$DA1_DIR/DU-AN.md" ]; then
    cat << 'EOF' > "$DA1_DIR/DU-AN.md"
# Dự án: DU-AN-01 — [Tên dự án thực tế của anh chị]

## Mục tiêu
[Mô tả mục tiêu cụ thể cần đạt được của dự án này]

## Deadline
[YYYY-MM-DD hoặc mốc thời gian quan trọng]

## Quyết định
- [YYYY-MM-DD]: [Quyết định quan trọng đầu tiên được chốt]

## Việc cần làm
- [ ] [Công việc 1]
- [ ] [Công việc 2]
EOF
    echo "✅ Đã khởi tạo CAC-DU-AN/DU-AN-01/DU-AN.md"
fi

if [ ! -f "$DA1_DIR/nhat-ky.md" ]; then
    TODAY_TIME="$(date "+%Y-%m-%d %H:%M")"
    cat << EOF > "$DA1_DIR/nhat-ky.md"
# Nhật ký dự án DU-AN-01

- [$TODAY_TIME] BƯỚC 0 · xong · DU-AN.md · Khởi tạo khung dự án từ setup.sh
EOF
    echo "✅ Đã khởi tạo CAC-DU-AN/DU-AN-01/nhat-ky.md"
fi

echo "========================================="
echo "✅ Cài đặt hoàn tất!"
echo "Bước tiếp theo:"
echo "1. Chạy kiểm tra môi trường: /bin/bash scripts/check_machine.sh"
echo "2. Mở phiên mới trong app Claude (thẻ Code), chọn đúng thư mục này: $ROOT"
if [ -f "$ROOT/CLAUDE-MASTER/BO-NHO.md" ] && grep -qF '[Lĩnh vực hoạt động của tôi]' "$ROOT/CLAUDE-MASTER/BO-NHO.md"; then
    echo "3. Điền bộ nhớ, làm một lần, khoảng năm phút. Trong phiên đó, dán câu này rồi trả lời từng câu:"
    if [ -f "$ROOT/CLAUDE-MASTER/cau-lenh-dien-bo-nho.txt" ]; then
        awk '{ print "   " $0 }' "$ROOT/CLAUDE-MASTER/cau-lenh-dien-bo-nho.txt"
    fi
fi
