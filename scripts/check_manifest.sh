#!/usr/bin/env bash
# scripts/check_manifest.sh — Kiểm tra hoặc tái tạo MANIFEST.md của opc-business-harness
# Tương thích /bin/bash 3.2 macOS và Git Bash.
set -uo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TARGET_ROOT="$REPO_DIR"
USE_ROOT_DIR=0
WRITE_MODE=0

# Xử lý tham số
while [ $# -gt 0 ]; do
  case "$1" in
    --write)
      WRITE_MODE=1
      shift
      ;;
    --root)
      if [ -n "${2:-}" ]; then
        TARGET_ROOT="$2"
        USE_ROOT_DIR=1
        shift 2
      else
        echo "Lỗi: --root cần đường dẫn thư mục"
        exit 2
      fi
      ;;
    *)
      echo "Sử dụng: check_manifest.sh [--write] [--root <dir>]"
      exit 2
      ;;
  esac
done

cd "$TARGET_ROOT"
MAN="MANIFEST.md"

md5_of() {
  if command -v md5 >/dev/null 2>&1; then
    md5 -q
  else
    cut -c1-32
  fi
}

use_git=0
if [ "$USE_ROOT_DIR" -eq 0 ]; then
  if command -v git >/dev/null 2>&1 && git rev-parse --verify -q HEAD >/dev/null 2>&1 \
     && [ -z "$(git rev-parse --show-prefix 2>/dev/null | tr -d '\r')" ]; then
    use_git=1
  fi
fi

hash_file() {
  local f="$1"
  if [ "$use_git" -eq 1 ]; then
    git show "HEAD:$f" | md5_of
  else
    md5_of < "$f"
  fi
}

size_file() {
  local f="$1"
  if [ "$use_git" -eq 1 ]; then
    git cat-file -s "HEAD:$f"
  else
    wc -c < "$f" | tr -d ' \r'
  fi
}

# Is this file name in the list read from MANIFEST.md?
# Not "printf | grep -q": grep stops at the first match, printf then dies on the closed pipe,
# and with pipefail a listed file was reported as missing.
is_listed() {
  case "$listed
" in
    *"
$1
"*) return 0 ;;
  esac
  return 1
}

# Chế độ ghi lại MANIFEST (--write)
if [ "$WRITE_MODE" -eq 1 ]; then
  if [ "$use_git" -ne 1 ]; then
    echo "Lỗi: --write cần chạy trong git clone đã có ít nhất một commit"
    exit 2
  fi
  commit_hash="$(git rev-parse --short HEAD)"
  tmp="$MAN.tmp"
  {
    echo "# MANIFEST — opc-business-harness ($(TZ=Europe/London date '+%Y-%m-%d %H:%M') London)"
    echo
    echo "Băm từ commit \`$commit_hash\` — commit ngay trước commit ghi tệp này (tệp này tự nó không nằm trong danh sách). Kiểm lại: \`bash scripts/check_manifest.sh\`"
    echo
    echo "md5(8)    cỡ(byte)  tệp"
    git ls-files | while IFS= read -r f; do
      [ "$f" = "$MAN" ] && continue
      printf '%s %10s  %s\n' "$(hash_file "$f" | cut -c1-8)" "$(size_file "$f")" "$f"
    done
  } > "$tmp" && mv "$tmp" "$MAN"
  echo "Đã ghi $MAN ($(grep -c '^[0-9a-f]\{8\} ' "$MAN") tệp)"
  exit 0
fi

# Chế độ kiểm tra
if [ ! -r "$MAN" ]; then
  echo "FAIL không thấy $MAN"
  exit 1
fi

ok=0
bad=0
listed=""

while IFS= read -r line; do
  line="${line%$'\r'}"
  case "$line" in
    [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]\ *)
      ;;
    *)
      continue
      ;;
  esac
  want="${line%% *}"
  f="$(printf '%s\n' "$line" | sed 's/^[0-9a-f]\{8\} *[0-9]* *//')"
  listed="$listed
$f"

  if [ "$use_git" -eq 1 ]; then
    if ! git cat-file -e "HEAD:$f" 2>/dev/null; then
      echo "FAIL thiếu: $f"
      bad=$((bad + 1))
      continue
    fi
  else
    if [ ! -e "$f" ]; then
      echo "FAIL thiếu: $f"
      bad=$((bad + 1))
      continue
    fi
  fi

  got="$(hash_file "$f" | cut -c1-8)"
  if [ "$got" = "$want" ]; then
    ok=$((ok + 1))
  else
    echo "FAIL khác md5: $f (danh sách $want, thật $got)"
    bad=$((bad + 1))
  fi
done < "$MAN"

if [ "$use_git" -eq 1 ]; then
  extra=$(git ls-files | while IFS= read -r f; do
    [ "$f" = "$MAN" ] && continue
    is_listed "$f" || echo "$f"
  done)
  if [ -n "$extra" ]; then
    printf '%s\n' "$extra" | sed 's/^/FAIL có trong kho nhưng không có trong MANIFEST: /'
    bad=$((bad + $(printf '%s\n' "$extra" | wc -l | tr -d ' ')))
  fi
fi

src="tệp trên đĩa"
[ "$use_git" -eq 1 ] && src="nội dung đã commit"
echo "Khớp $ok tệp · lệch $bad (so bằng $src)"

if [ "$bad" -eq 0 ]; then
  echo "RESULT PASS"
  exit 0
else
  echo "RESULT FAIL"
  exit 1
fi
