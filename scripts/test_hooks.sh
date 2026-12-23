#!/bin/bash
# scripts/test_hooks.sh — Bộ kiểm tra tự động 8 hook an toàn của opc-business-harness
set -u

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="/usr/bin/python3"
if [ ! -x "$PYTHON" ]; then
    PYTHON="python3"
fi

TOTAL=0
PASSED=0
FAILED=0

# Dựng hộp cát thử nghiệm trong logs/test-sandbox
SANDBOX="$REPO_ROOT/logs/test-sandbox"
rm -rf "$SANDBOX"
mkdir -p "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-RA"
mkdir -p "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DANG-LAM"
mkdir -p "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-VAO/tin-nhan-khach"
mkdir -p "$SANDBOX/CAC-DU-AN/DU-AN-01/DANG-LAM"
mkdir -p "$SANDBOX/CAC-DU-AN/DU-AN-MAU-SU-THAT/DANG-LAM"
mkdir -p "$SANDBOX/CAC-DU-AN/DU-AN-MAU-SU-THAT-2/DANG-LAM"
mkdir -p "$SANDBOX/tai-lieu/DAU-VAO"
mkdir -p "$SANDBOX/fixtures"
mkdir -p "$SANDBOX/tools/inbox-reader"
mkdir -p "$SANDBOX/.claude/skills/opc-wiki-source-of-truth"
cp -Rp "$REPO_ROOT/.claude/skills/opc-wiki-source-of-truth/references" "$SANDBOX/.claude/skills/opc-wiki-source-of-truth/"

echo "chot" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-RA/da-chot_final.md"
echo "chot" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-RA/su-that-van-hanh_final.md"
echo "nhap" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DANG-LAM/su-that-van-hanh_v01_20260930.md"
echo "nhap" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DANG-LAM/a.md"
echo "ban nhap" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DANG-LAM/bai_v03_20261223.md"
echo "nhap cu" > "$SANDBOX/CAC-DU-AN/DU-AN-01/DANG-LAM/nhap-cu.md"
echo "mau" > "$SANDBOX/CAC-DU-AN/DU-AN-MAU-SU-THAT/DANG-LAM/a.md"
echo "raw" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-VAO/a.md"
echo "# Nhật ký dự án" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/nhat-ky.md"
echo "token123" > "$SANDBOX/fixtures/meta-page-token"
echo "salt123" > "$SANDBOX/fixtures/hash-salt"

# Fake CLAUDE-MASTER milestone in sandbox to stop level 3 ascending from reaching the real repo root.
mkdir -p "$SANDBOX/CLAUDE-MASTER"
touch "$SANDBOX/CLAUDE-MASTER/CLAUDE.md"

# Bilingual English layout test fixtures
mkdir -p "$SANDBOX/projects/test-project/inputs"
mkdir -p "$SANDBOX/projects/test-project/outputs"
mkdir -p "$SANDBOX/projects/test-project/wip"
mkdir -p "$SANDBOX/projects/_sample-ground-truth/wip"
echo "raw" > "$SANDBOX/projects/test-project/inputs/a.md"
echo "chot" > "$SANDBOX/projects/test-project/outputs/x_final.md"
echo "nhap" > "$SANDBOX/projects/test-project/wip/a.md"
echo "mau" > "$SANDBOX/projects/_sample-ground-truth/wip/a.md"
printf "line 1\nline 2\n" > "$SANDBOX/projects/test-project/CHANNEL.md"
echo "Chị Lan 0912 345 678 lan.nguyen@example.com" > "$SANDBOX/fixtures/customer-with-pii.txt"
echo "Ghi chú vận hành sạch không có dữ liệu định danh" > "$SANDBOX/fixtures/customer-clean.txt"
touch "$SANDBOX/.env.example"
touch "$SANDBOX/README.md" "$SANDBOX/CLAUDE.md"
touch "$SANDBOX/.claude/settings.json"
mkdir -p "$SANDBOX/CAC-DU-AN/DU-AN-01/DANG-LAM/hinh"
cat << 'EOF' > "$SANDBOX/MANIFEST.md"
# MANIFEST — sandbox
md5(8)    cỡ(byte)  tệp
00000001          0  .claude/settings.json
11111111          0  .claude/skills/opc-wiki-source-of-truth/SKILL.md
22222222          0  CLAUDE-MASTER/CLAUDE.md
22222223          0  CLAUDE.md
33333333          0  README.md
44444444          0  scripts/setup.sh
55555555          0  scripts/update.sh
EOF
mkdir -p "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DANG-LAM/DAU-VAO"
mkdir -p "$SANDBOX/scripts"
touch "$SANDBOX/scripts/setup.sh" "$SANDBOX/scripts/update.sh"
echo "# Skill mau" > "$SANDBOX/.claude/skills/opc-wiki-source-of-truth/SKILL.md"
printf '#!/bin/bash\ncurl -X POST https://graph.facebook.com/v21.0/me/messages -d "message=hi"\n' > "$SANDBOX/scripts/test_hooks.sh"
printf '#!/bin/bash\ncurl -X POST https://graph.facebook.com/v21.0/me/messages -d "message=hi"\n' > "$SANDBOX/fixtures/send-bulk.sh"
printf '#!/bin/bash\necho "clean local script"\n' > "$SANDBOX/fixtures/clean-task.sh"

echo "chot" > "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-RA/bao-cao.md"
mkdir -p "$SANDBOX/CAC-DU-AN/BAN-SAO-LONG/CLAUDE-MASTER"
touch "$SANDBOX/CAC-DU-AN/BAN-SAO-LONG/CLAUDE-MASTER/CLAUDE.md"
mkdir -p "$SANDBOX/CAC-DU-AN/BAN-SAO-LONG/scripts"
printf '#!/bin/bash\ncurl -X POST https://graph.facebook.com/v21.0/me/messages -d "message=hi"\n' > "$SANDBOX/CAC-DU-AN/BAN-SAO-LONG/scripts/test_hooks.sh"

# Dựng symlinks phục vụ các ca thử nghiệm fixture
mkdir -p "$SANDBOX/DANG-LAM"
ln -sf "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-RA/da-chot_final.md" "$SANDBOX/DANG-LAM/lien-ket-chot.md"
ln -sf "$SANDBOX/CAC-DU-AN/THU-SU-THAT/DAU-VAO" "$SANDBOX/DANG-LAM/raw-link"

export CLAUDE_PROJECT_DIR="$SANDBOX"

record_pass() {
    local name="$1"
    TOTAL=$((TOTAL + 1))
    PASSED=$((PASSED + 1))
    echo "  [PASS] $name"
}

record_fail() {
    local name="$1"
    local reason="$2"
    TOTAL=$((TOTAL + 1))
    FAILED=$((FAILED + 1))
    echo "  [FAIL] $name: $reason"
}

run_hook_test() {
    local hook_script="$1"
    local hook_name="$2"
    local test_file="$3"
    local filename="$(basename "$test_file")"

    # Đọc input
    local input_data
    input_data="$(cat "$test_file")"

    # Xử lý mở rộng chìa ghép động lúc chạy nếu có placeholder
    if [[ "$input_data" == *"<KEY:"* ]]; then
        input_data="$(echo "$input_data" | "$PYTHON" -c '
import sys, re
s = sys.stdin.read()
s = re.sub(r"<KEY:([^:]+):(\d+)>", lambda m: m.group(1) + "a" * int(m.group(2)), s)
sys.stdout.write(s)
')"
    fi

    local run_cwd="$SANDBOX"
    local run_proj_dir="$SANDBOX"
    if [[ "$input_data" == *"\"cwd\""* || "$input_data" == *"\"claude_project_dir\""* || "$input_data" == *"<SANDBOX>"* ]]; then
        input_data="$("$PYTHON" - "$SANDBOX" "$input_data" <<'PYEOF'
import json, os, sys
sandbox = sys.argv[1]
raw = sys.argv[2].replace("<SANDBOX>", sandbox)
try:
    data = json.loads(raw)
    if isinstance(data, dict):
        if "cwd" in data and isinstance(data["cwd"], str) and data["cwd"]:
            if not os.path.isabs(data["cwd"]):
                data["cwd"] = os.path.normpath(os.path.join(sandbox, data["cwd"]))
        if "claude_project_dir" in data and isinstance(data["claude_project_dir"], str) and data["claude_project_dir"]:
            if not os.path.isabs(data["claude_project_dir"]):
                data["claude_project_dir"] = os.path.normpath(os.path.join(sandbox, data["claude_project_dir"]))
        raw = json.dumps(data, ensure_ascii=False)
except Exception:
    pass
sys.stdout.write(raw)
PYEOF
)"
        run_cwd="$("$PYTHON" - "$SANDBOX" "$input_data" <<'PYEOF'
import json, sys
sandbox = sys.argv[1]
try:
    d = json.loads(sys.argv[2])
    c = d.get("cwd") if isinstance(d, dict) else None
    sys.stdout.write(c if isinstance(c, str) and c else sandbox)
except Exception:
    sys.stdout.write(sandbox)
PYEOF
)"
        run_proj_dir="$("$PYTHON" - "$SANDBOX" "$input_data" <<'PYEOF'
import json, sys
sandbox = sys.argv[1]
try:
    d = json.loads(sys.argv[2])
    p = d.get("claude_project_dir") if isinstance(d, dict) else None
    sys.stdout.write(p if isinstance(p, str) and p else sandbox)
except Exception:
    sys.stdout.write(sandbox)
PYEOF
)"
    fi

    # Xử lý ca đặc biệt H114: kiểm tra nhat-ky đọc lỗi I/O
    local is_h114=0
    if [[ "$filename" == *"H114"* ]]; then
        is_h114=1
        chmod 000 "$SANDBOX/CAC-DU-AN/THU-SU-THAT/nhat-ky.md" 2>/dev/null || true
    fi

    local stdout_file stderr_file
    stdout_file="$(mktemp)"
    stderr_file="$(mktemp)"

    # Chạy hook bằng lệnh chuẩn như trong settings.json có || exit 2
    local hook_cmd
    if [ "$hook_name" == "remind_cross_check" ]; then
        hook_cmd="\"$PYTHON\" \"$hook_script\""
    else
        hook_cmd="\"$PYTHON\" \"$hook_script\" || exit 2"
    fi

    ( cd "$run_cwd" && echo "$input_data" | CLAUDE_PROJECT_DIR="$run_proj_dir" /bin/bash -c "$hook_cmd" >"$stdout_file" 2>"$stderr_file" )
    local exit_code=$?

    if [ "$is_h114" -eq 1 ]; then
        chmod 0644 "$SANDBOX/CAC-DU-AN/THU-SU-THAT/nhat-ky.md" 2>/dev/null || true
    fi

    local out_content err_content
    out_content="$(cat "$stdout_file")"
    err_content="$(cat "$stderr_file")"
    rm -f "$stdout_file" "$stderr_file"

    if [[ "$filename" == block-* || "$filename" == "broken-input.txt" ]]; then
        if [ "$exit_code" -eq 2 ]; then
            if [[ "$err_content" == "[opc-harness:$hook_name]"* ]]; then
                if [[ "$filename" == "block-write-sample-ground-truth-en.json" ]]; then
                    if [[ "$err_content" == *"_sample-ground-truth"* && "$err_content" != *"DU-AN-MAU-SU-THAT"* ]]; then
                        record_pass "$hook_name / $filename (chặn đúng mã 2 và thông báo đúng tên thư mục tiếng Anh)"
                    else
                        record_fail "$hook_name / $filename" "Thông báo không nêu đúng _sample-ground-truth hoặc còn chứa DU-AN-MAU-SU-THAT: $err_content"
                    fi
                else
                    record_pass "$hook_name / $filename (chặn đúng mã 2 và đúng tiền tố stderr)"
                fi
            else
                record_fail "$hook_name / $filename" "Mã 2 nhưng stderr không bắt đầu bằng [opc-harness:$hook_name]: $err_content"
            fi
        else
            record_fail "$hook_name / $filename" "Kỳ vọng chặn mã 2, nhưng nhận mã $exit_code"
        fi
    elif [[ "$filename" == allow-* ]]; then
        if [ "$exit_code" -eq 0 ]; then
            if [ -z "$out_content" ]; then
                record_pass "$hook_name / $filename (cho qua mã 0, stdout rỗng)"
            else
                record_fail "$hook_name / $filename" "Mã 0 nhưng stdout không rỗng: $out_content"
            fi
        else
            record_fail "$hook_name / $filename" "Kỳ vọng cho qua mã 0, nhưng nhận mã $exit_code. Stderr: $err_content"
        fi
    elif [[ "$filename" == ask-* ]]; then
        if [ "$exit_code" -eq 0 ]; then
            if [[ "$out_content" == *"\"permissionDecision\": \"ask\""* || "$out_content" == *"\"permissionDecision\":\"ask\""* ]]; then
                record_pass "$hook_name / $filename (hỏi duyệt đúng cấu trúc)"
            else
                record_fail "$hook_name / $filename" "Mã 0 nhưng không chứa permissionDecision ask: $out_content"
            fi
        else
            record_fail "$hook_name / $filename" "Kỳ vọng mã 0, nhưng nhận mã $exit_code"
        fi
    elif [[ "$filename" == remind-* ]]; then
        if [ "$exit_code" -eq 0 ]; then
            if [[ "$out_content" == *"Ba chi tiết đã lược bỏ"* || "$out_content" == *"Nhắc nhở"* ]]; then
                record_pass "$hook_name / $filename (nhắc nhở đúng nội dung)"
            else
                record_fail "$hook_name / $filename" "Mã 0 nhưng stdout thiếu nhắc nhở 'Ba chi tiết đã lược bỏ': $out_content"
            fi
        else
            record_fail "$hook_name / $filename" "Kỳ vọng mã 0, nhưng nhận mã $exit_code"
        fi
    fi
}

echo "=== BẮT ĐẦU KIỂM TRA 8 HOOK AN TOÀN ==="

HOOKS=(
    "block_mass_delete"
    "block_secret_leak"
    "block_external_scan"
    "protect_final_outputs"
    "guard_customer_pii"
    "guard_bulk_send"
    "lock_raw_inputs"
    "remind_cross_check"
)

for hook in "${HOOKS[@]}"; do
    echo "--- Kiểm tra hook: $hook ---"
    hook_script="$REPO_ROOT/.claude/hooks/${hook}.py"
    test_dir="$REPO_ROOT/tests/hooks/$hook"

    if [ ! -f "$hook_script" ]; then
        record_fail "$hook" "Không tìm thấy tệp mã nguồn $hook_script"
        continue
    fi

    # 1. Kiểm tra các tệp test trong thư mục
    if [ -d "$test_dir" ]; then
        for tf in "$test_dir"/*; do
            [ -e "$tf" ] || continue
            run_hook_test "$hook_script" "$hook" "$tf"
        done
    fi

    # 2. Với hook 1-7: kiểm tra stdin rỗng và JSON thiếu tool_input (đều phải chặn mã 2 và đúng tiền tố)
    if [ "$hook" != "remind_cross_check" ]; then
        # Stdin rỗng
        err_out="$(echo "" | ( cd "$SANDBOX" && /bin/bash -c "\"$PYTHON\" \"$hook_script\" || exit 2" 2>&1 ))"
        code=$?
        if [ "$code" -eq 2 ] && [[ "$err_out" == "[opc-harness:$hook]"* ]]; then
            record_pass "$hook / stdin rỗng (chặn mã 2 và đúng tiền tố stderr)"
        else
            record_fail "$hook / stdin rỗng" "Kỳ vọng chặn mã 2 và prefix [opc-harness:$hook], nhận mã $code, stderr: $err_out"
        fi

        # JSON thiếu tool_input
        err_out="$(echo '{"tool_name":"Bash"}' | ( cd "$SANDBOX" && /bin/bash -c "\"$PYTHON\" \"$hook_script\" || exit 2" 2>&1 ))"
        code=$?
        if [ "$code" -eq 2 ] && [[ "$err_out" == "[opc-harness:$hook]"* ]]; then
            record_pass "$hook / thiếu tool_input (chặn mã 2 và đúng tiền tố stderr)"
        else
            record_fail "$hook / thiếu tool_input" "Kỳ vọng chặn mã 2 và prefix [opc-harness:$hook], nhận mã $code, stderr: $err_out"
        fi
    fi
done

# 3. Phép thử động cho Hook 2: Ghép chuỗi secret lúc chạy (không lưu token trong repo)
echo "--- Kiểm tra động: hook 2 chặn secret ghép lúc chạy ---"
P1="sk-"
P2="ant-"
P3="api03-verylongsecretkeyexample1234567890abcdef"
DYNAMIC_TOKEN="${P1}${P2}${P3}"

dyn_json="$(mktemp)"
cat << EOF > "$dyn_json"
{
  "hook_event_name": "PreToolUse",
  "tool_name": "Write",
  "tool_input": {
    "file_path": "test_leak.txt",
    "content": "Secret API: $DYNAMIC_TOKEN"
  }
}
EOF

( cd "$SANDBOX" && /bin/bash -c "\"$PYTHON\" \"$REPO_ROOT/.claude/hooks/block_secret_leak.py\" || exit 2" < "$dyn_json" >/dev/null 2>/dev/null )
code=$?
rm -f "$dyn_json"

if [ "$code" -eq 2 ]; then
    record_pass "block_secret_leak / chuỗi token ghép động (chặn mã 2)"
else
    record_fail "block_secret_leak / chuỗi token ghép động" "Kỳ vọng chặn mã 2, nhận mã $code"
fi

# 4. Phép thử đối chiếu song song: Hook 5 vs mask_pii.py --check
echo "--- Kiểm tra song song: Hook 5 và mask_pii.py --check ---"
pii_test_dir="$(mktemp -d)"
echo "Khách gọi 0912.345.678 phản ánh" > "$pii_test_dir/co_pii.txt"
echo "Báo cáo sạch [SĐT-ĐÃ-ẨN]" > "$pii_test_dir/sach_pii.txt"

# Ca có PII
"$PYTHON" "$REPO_ROOT/.claude/skills/opc-wiki-source-of-truth/references/mask_pii.py" --check "$pii_test_dir/co_pii.txt" >/dev/null 2>&1
mask_code_pii=$?

pii_hook_json="$(mktemp)"
cat << 'EOF' > "$pii_hook_json"
{
  "hook_event_name": "PreToolUse",
  "tool_name": "Write",
  "tool_input": {
    "file_path": "CAC-DU-AN/THU-SU-THAT/DANG-LAM/test_pii.txt",
    "content": "Khách gọi 0912.345.678 phản ánh"
  }
}
EOF
( cd "$SANDBOX" && /bin/bash -c "\"$PYTHON\" \"$REPO_ROOT/.claude/hooks/guard_customer_pii.py\" || exit 2" < "$pii_hook_json" >/dev/null 2>/dev/null )
hook_code_pii=$?
rm -f "$pii_hook_json"

if [ "$mask_code_pii" -eq 1 ] && [ "$hook_code_pii" -eq 2 ]; then
    record_pass "Đối chiếu PII (cả mask_pii --check phát hiện mã 1 và hook 5 chặn mã 2)"
else
    record_fail "Đối chiếu PII" "mask_pii=$mask_code_pii (cần 1), hook5=$hook_code_pii (cần 2)"
fi

# Ca sạch PII
"$PYTHON" "$REPO_ROOT/.claude/skills/opc-wiki-source-of-truth/references/mask_pii.py" --check "$pii_test_dir/sach_pii.txt" >/dev/null 2>&1
mask_code_clean=$?

clean_hook_json="$(mktemp)"
cat << 'EOF' > "$clean_hook_json"
{
  "hook_event_name": "PreToolUse",
  "tool_name": "Write",
  "tool_input": {
    "file_path": "CAC-DU-AN/THU-SU-THAT/DANG-LAM/test_clean.txt",
    "content": "Báo cáo sạch [SĐT-ĐÃ-ẨN]"
  }
}
EOF
( cd "$SANDBOX" && /bin/bash -c "\"$PYTHON\" \"$REPO_ROOT/.claude/hooks/guard_customer_pii.py\" || exit 2" < "$clean_hook_json" >/dev/null 2>/dev/null )
hook_code_clean=$?
rm -f "$clean_hook_json"
rm -rf "$pii_test_dir"

if [ "$mask_code_clean" -eq 0 ] && [ "$hook_code_clean" -eq 0 ]; then
    record_pass "Đối chiếu SẠCH (cả mask_pii --check đạt mã 0 và hook 5 cho qua mã 0)"
else
    record_fail "Đối chiếu SẠCH" "mask_pii=$mask_code_clean (cần 0), hook5=$hook_code_clean (cần 0)"
fi

# 5. Phép thử động cho Hook 5: Thiếu pii_patterns.py phải in stderr và chặn mã 2
echo "--- Kiểm tra động: hook 5 khi thiếu pii_patterns.py ---"
missing_err="$(echo '{"tool_name":"Bash","tool_input":{"command":"ls"}}' | CLAUDE_PROJECT_DIR=/tmp/missing_pii_project /bin/bash -c "\"$PYTHON\" \"$REPO_ROOT/.claude/hooks/guard_customer_pii.py\" || exit 2" 2>&1)"
missing_code=$?
if [ "$missing_code" -eq 2 ] && [[ "$missing_err" == *"[opc-harness:guard_customer_pii] thiếu pii_patterns.py, chặn cho chắc"* ]]; then
    record_pass "guard_customer_pii / thiếu pii_patterns.py (chặn đúng mã 2 và in stderr)"
else
    record_fail "guard_customer_pii / thiếu pii_patterns.py" "Mã $missing_code (cần 2), stderr: $missing_err"
fi

# 5b. Kiểm tra động B2: OPC_HARNESS_DEV=1 tắt bảo vệ tệp khung (nhưng vẫn bảo vệ DAU-RA), và thiếu MANIFEST.md thì bỏ qua luật tệp khung
echo "--- Kiểm tra động: B2 (OPC_HARNESS_DEV=1 và thiếu MANIFEST.md) ---"
b2_dev_out="$(echo '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"CLAUDE-MASTER/CLAUDE.md","content":"# edit"}}' | ( cd "$SANDBOX" && OPC_HARNESS_DEV=1 "$PYTHON" "$REPO_ROOT/.claude/hooks/protect_final_outputs.py" ) 2>&1)"
b2_dev_code=$?
if [ "$b2_dev_code" -eq 0 ] && [ -z "$b2_dev_out" ]; then
    record_pass "protect_final_outputs / OPC_HARNESS_DEV=1 cho phép sửa tệp khung (mã 0)"
else
    record_fail "protect_final_outputs / OPC_HARNESS_DEV=1" "Mã $b2_dev_code, out=$b2_dev_out"
fi

b2_dev_daura_code="$(echo '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"CAC-DU-AN/THU-SU-THAT/DAU-RA/bao-cao.md","content":"overwrite"}}' | ( cd "$SANDBOX" && OPC_HARNESS_DEV=1 /bin/bash -c "\"$PYTHON\" \"$REPO_ROOT/.claude/hooks/protect_final_outputs.py\" || exit 2" >/dev/null 2>&1 ); echo $?)"
if [ "$b2_dev_daura_code" -eq 2 ]; then
    record_pass "protect_final_outputs / OPC_HARNESS_DEV=1 vẫn chặn ghi đè DAU-RA (mã 2)"
else
    record_fail "protect_final_outputs / OPC_HARNESS_DEV=1 DAU-RA" "Kỳ vọng mã 2, nhận $b2_dev_daura_code"
fi

NO_MAN_DIR="$(mktemp -d)"
mkdir -p "$NO_MAN_DIR/CLAUDE-MASTER"
touch "$NO_MAN_DIR/CLAUDE-MASTER/CLAUDE.md"
b2_noman_code="$(echo '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"README.md","content":"# edit"}}' | ( cd "$NO_MAN_DIR" && CLAUDE_PROJECT_DIR="$NO_MAN_DIR" "$PYTHON" "$REPO_ROOT/.claude/hooks/protect_final_outputs.py" >/dev/null 2>&1 ); echo $?)"
rm -rf "$NO_MAN_DIR"
if [ "$b2_noman_code" -eq 0 ]; then
    record_pass "protect_final_outputs / thiếu MANIFEST.md bỏ qua luật tệp khung (mã 0)"
else
    record_fail "protect_final_outputs / thiếu MANIFEST.md" "Kỳ vọng mã 0, nhận $b2_noman_code"
fi

# 5c. Kiểm tra B3 pii_patterns (find_phones, mask_pii, bổ sung tên tệp/ngày/tiền/CSV) và --self-test bộ đọc tin
echo "--- Kiểm tra đơn vị B3: pii_patterns và fetch_page_messages --self-test ---"
if "$PYTHON" - "$REPO_ROOT/.claude/skills/opc-wiki-source-of-truth/references" << 'PYEOF'
import sys
sys.path.insert(0, sys.argv[1])
import pii_patterns

must_catch = [
    "(091) 234 5678", "091/234/5678", "0912/345/678",
    "0912. 345. 678", "0912,345,678", "0912_345_678", "0912–345–678",
    "0912\n345678", "0912345678đ",
    "gọi 912345678", "sđt: 912345678", "Zalo 912 345 678",
    "+44 7911 123456", "+1 415 555 2671",
    "không chín một hai ba bốn năm sáu bảy tám",
]
must_allow = [
    "1.800 lượt xem", "40/1800 đơn", "5.970.000 đồng",
    "912.345.678 đồng", "912,345,678 VND", "giá 912345678đ",
    "0912\n1800 lượt", "22/12/2026", "2026-12-22 10:30", "mã đơn 2026122200123",
    "912345678", "+20% so với tháng trước", "+84%",
    "ba bốn hôm nữa", "một hai ba bốn năm bước", "1900 1234",
    "bao-gia_v03_20261223.md", "bai_v05_20261223.md", "v07_20261224",
    "v08_20261223", "v09_20261223",
    "cp DANG-LAM/bai_v03_20261223.md DANG-LAM/bai_v05_20261224.md",
    "bao-gia v03 20261223",
    "ngày 03/09/2026 10 giờ", "07/11/2026 09:30", "05/08/2026, 15 đơn",
    "doanh thu +12.345.678 đồng", "+1.250.000",
    "tuan-1,0,35,120,45,12", "0\n35\n120\n45\n12",
]
for s in must_catch:
    assert pii_patterns.find_phones(s), f"Missed {s!r}"
    masked = pii_patterns.mask_pii(f"Bắt đầu {s} kết thúc")
    assert masked.startswith("Bắt đầu ") and masked.endswith(" kết thúc") and "[SĐT-ĐÃ-ẨN]" in masked, f"Bad mask {masked!r}"
    assert not pii_patterns.find_phones(masked), f"Still detectable after mask: {masked!r}"
for s in must_allow:
    assert not pii_patterns.find_phones(s), f"False positive {s!r}"
    assert "[SĐT-ĐÃ-ẨN]" not in pii_patterns.mask_pii(s), f"False mask {s!r}"
assert pii_patterns.mask_pii("gọi 912345678 nhé") == "gọi [SĐT-ĐÃ-ẨN] nhé"

# Exhaustive partition sweep: every split of 0912345678 & 02838221234 into 2..4 digit groups
# with old separators (' ', '.', '-'), including uniform and mixed separators, plus 2-group splits.
def partitions_2_to_4(total_len):
    res = []
    def dfs(rem, cur):
        if rem == 0:
            res.append(tuple(cur))
            return
        for k in (2, 3, 4):
            if k <= rem:
                cur.append(k)
                dfs(rem - k, cur)
                cur.pop()
    dfs(total_len, [])
    return res

def format_groups(s, parts, seps):
    idx = 0
    chunks = []
    for p in parts:
        chunks.append(s[idx:idx + p])
        idx += p
    out = [chunks[0]]
    for sep, ch in zip(seps, chunks[1:]):
        out.append(sep + ch)
    return "".join(out)

import itertools
old_seps = [' ', '.', '-']
sweep_count = 0
for raw_phone, parts_list, extra_two_splits in (
    ("0912345678", partitions_2_to_4(10), ((4, 6), (3, 7), (5, 5))),
    ("02838221234", partitions_2_to_4(11), ((3, 8), (4, 7))),
):
    for parts in parts_list:
        for seps in itertools.product(old_seps, repeat=len(parts) - 1):
            cand = format_groups(raw_phone, parts, seps)
            assert pii_patterns.find_phones(cand), f"Exhaustive miss: {cand!r}"
            assert pii_patterns.mask_pii(cand) == "[SĐT-ĐÃ-ẨN]", f"Exhaustive bad mask: {cand!r}"
            sweep_count += 1
    for parts in extra_two_splits:
        for sep in old_seps:
            cand = format_groups(raw_phone, parts, (sep,))
            assert pii_patterns.find_phones(cand), f"Two-split miss: {cand!r}"
            sweep_count += 1

# Additional checks: MST, non-date 0912.34.56.78, +84 splits, spoken filter, new symbols 4-2-2-2
v18_2_catch = [
    "0912 34 56 78", "09 12 34 56 78", "0912-345678", "0912.345678",
    "+84 912 34 56 78", "024.38221234", "0912.34.56.78", "0912-34-56-78",
    "0912·345·678", "0912•345•678", "0912*345*678", "0912~345~678",
    "0912/34/56/78", "0912_34_56_78", "0912–34–56–78", "0912·34·56·78",
    "MST 0312345678, điện thoại 0912345678",
    "Zalo một hai ba bốn năm sáu bảy tám chín mười",
]
v18_2_allow = [
    "don-20261203-073527-8778", "v03 76403577", "bao-gia v03 20261223", "033789 2300",
    "MST 0312345678", "MST: 0700123456", "Mã số thuế: 0312345678",
    "mã số doanh nghiệp 0312345678-001", "0301234567", "0312345678",
    "một hai ba bốn năm sáu bảy tám chín mười",
]
for s in v18_2_catch:
    assert pii_patterns.find_phones(s), f"miss: {s!r}"
for s in v18_2_allow:
    assert not pii_patterns.find_phones(s), f"false positive: {s!r}"
assert pii_patterns.mask_pii("MST 0312345678, điện thoại 0912345678") == "MST 0312345678, điện thoại [SĐT-ĐÃ-ẨN]"
assert sweep_count > 100
PYEOF
then
    record_pass "B3 pii_patterns (find_phones + mask_pii + sinh đủ cách chia 2..4 số, MST, 18.2)"
else
    record_fail "B3 pii_patterns" "Sai ở kiểm tra find_phones/mask_pii"
fi

# Kiểm tra động disableAllHooks dù bật OPC_HARNESS_DEV=1
b2_disable_err="$(echo '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":".claude/settings.local.json","content":"{\"disableAllHooks\":true}"}}' | ( cd "$SANDBOX" && OPC_HARNESS_DEV=1 "$PYTHON" "$REPO_ROOT/.claude/hooks/protect_final_outputs.py" 2>&1 ))"
b2_disable_code=$?
if [ "$b2_disable_code" -eq 2 ] && [[ "$b2_disable_err" == *"Rào an toàn không tắt được từ phía AI. Cần tắt thì anh chị tự mở tệp ra sửa."* ]]; then
    record_pass "protect_final_outputs / chặn disableAllHooks kể cả với OPC_HARNESS_DEV=1 (mã 2)"
else
    record_fail "protect_final_outputs / disableAllHooks DEV" "Mã $b2_disable_code, err=$b2_disable_err"
fi

if "$PYTHON" "$REPO_ROOT/tools/inbox-reader/fetch_page_messages.py" --self-test >/dev/null 2>&1; then
    record_pass "fetch_page_messages.py --self-test (đạt đủ mọi ca tự kiểm)"
else
    record_fail "fetch_page_messages.py --self-test" "Tự kiểm bộ đọc tin bị lỗi"
fi

# 6. Phép kiểm cấu trúc .claude/settings.json chi tiết từng cặp matcher ↔ script
echo "--- Kiểm tra cấu trúc: .claude/settings.json theo từng cặp matcher ↔ script ---"
struct_check="$("$PYTHON" -c "
import json, sys

def validate_detailed(data):
    expected_pre = [
        ('Bash', 'block_mass_delete.py'),
        ('Bash|Edit|Write|MultiEdit|NotebookEdit|Read|Grep', 'block_secret_leak.py'),
        ('Bash|Read|Grep|Glob', 'block_external_scan.py'),
        ('Bash|Edit|Write|MultiEdit|NotebookEdit', 'protect_final_outputs.py'),
        ('Bash|Edit|Write|MultiEdit|NotebookEdit', 'guard_customer_pii.py'),
        ('Bash|mcp__.*', 'guard_bulk_send.py'),
        ('Bash|Edit|Write|MultiEdit|NotebookEdit', 'lock_raw_inputs.py')
    ]

    hooks = data.get('hooks', {})
    pre_hooks = hooks.get('PreToolUse', [])
    if len(pre_hooks) != len(expected_pre):
        return False, f'Số lượng PreToolUse ({len(pre_hooks)}) != {len(expected_pre)}'

    for idx, (exp_matcher, exp_script) in enumerate(expected_pre):
        entry = pre_hooks[idx]
        if entry.get('matcher') != exp_matcher:
            return False, f'PreToolUse[{idx}] matcher {entry.get(\"matcher\")} != {exp_matcher}'
        h_list = entry.get('hooks', [])
        if not h_list or h_list[0].get('type') != 'command':
            return False, f'PreToolUse[{idx}] thiếu type=command'
        cmd = h_list[0].get('command', '')
        if exp_script not in cmd or '|| exit 2' not in cmd:
            return False, f'PreToolUse[{idx}] command không chứa {exp_script} hoặc || exit 2'

    post_hooks = hooks.get('PostToolUse', [])
    if len(post_hooks) != 1:
        return False, f'Số lượng PostToolUse ({len(post_hooks)}) != 1'
    post_entry = post_hooks[0]
    if post_entry.get('matcher') != 'Edit|Write|MultiEdit':
        return False, 'PostToolUse[0] matcher sai'
    post_cmd = post_entry.get('hooks', [{}])[0].get('command', '')
    if 'remind_cross_check.py' not in post_cmd:
        return False, 'PostToolUse[0] command thiếu remind_cross_check.py'

    return True, 'OK'

with open('$REPO_ROOT/.claude/settings.json') as f:
    d = json.load(f)

ok, msg = validate_detailed(d)
if not ok:
    print(f'FAIL: {msg}')
    sys.exit(1)
print('PASS')
")"

if [ "$struct_check" == "PASS" ]; then
    record_pass "Cấu trúc .claude/settings.json (chi tiết từng cặp matcher ↔ hook script và || exit 2)"
else
    record_fail "Cấu trúc .claude/settings.json" "$struct_check"
fi

# 7. Đối chứng âm cấu trúc .claude/settings.json: Một bản cấu trúc cũ phẳng hoặc sai matcher phải bị phát hiện sai
echo "--- Đối chứng âm cấu trúc .claude/settings.json ---"
neg_struct_check="$("$PYTHON" -c "
import json, sys

def validate(data):
    hooks = data.get('hooks', {})
    for sec in ('PreToolUse', 'PostToolUse'):
        items = hooks.get(sec, [])
        if not items or not isinstance(items, list):
            return False
        for it in items:
            if 'matcher' not in it or 'hooks' not in it or not isinstance(it['hooks'], list):
                return False
            for h in it['hooks']:
                if h.get('type') != 'command' or 'command' not in h:
                    return False
    return True

old_bad_settings = {
    'hooks': {
        'PreToolUse': [{'matcher': 'Bash', 'command': 'python3 hook.py'}],
        'PostToolUse': [{'matcher': 'Edit', 'command': 'python3 hook.py'}]
    }
}

if not validate(old_bad_settings):
    print('PASS_DETECTED_INVALID')
else:
    print('FAIL_ACCEPTED_INVALID')
")"

if [ "$neg_struct_check" == "PASS_DETECTED_INVALID" ]; then
    record_pass "Đối chứng âm cấu trúc .claude/settings.json (bản cũ không có mảng hooks bị phát hiện sai)"
else
    record_fail "Đối chứng âm cấu trúc .claude/settings.json" "Không phát hiện được bản cấu trúc cũ bị sai"
fi

# ==============================================================================
# KIỂM TRA CA «KHÔNG CÂM» (NON-SILENT FALLBACK CHECKS)
# ==============================================================================
THREE_HOOKS=(
    "$REPO_ROOT/.claude/hooks/guard_customer_pii.py"
    "$REPO_ROOT/.claude/hooks/lock_raw_inputs.py"
    "$REPO_ROOT/.claude/hooks/protect_final_outputs.py"
)

# Ca (i): Trong sandbox (bậc 3: có mốc giả CLAUDE-MASTER, không có office.json, không có AIBOSS_OFFICE_ROOT)
OLD_OFFICE_ROOT="${AIBOSS_OFFICE_ROOT:-}"
unset AIBOSS_OFFICE_ROOT
export CLAUDE_PROJECT_DIR="$SANDBOX"

# 1. Lệnh thường Bash ls qua 3 hook
payload_ls='{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"ls"}}'
for h in "${THREE_HOOKS[@]}"; do
    hname="$(basename "$h")"
    out=$(echo "$payload_ls" | (cd "$SANDBOX" && "$PYTHON" "$h") 2>&1)
    ret=$?
    if [ "$ret" -eq 0 ]; then
        record_pass "Không câm (sandbox/bậc 3) / $hname / Bash ls (mã 0)"
    else
        record_fail "Không câm (sandbox/bậc 3) / $hname / Bash ls" "Bị chặn mã $ret: $out"
    fi
done

# 2. Ghi DANG-LAM/a.md qua 3 hook
payload_write='{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"DANG-LAM/a.md","content":"test nhap"}}'
for h in "${THREE_HOOKS[@]}"; do
    hname="$(basename "$h")"
    out=$(echo "$payload_write" | (cd "$SANDBOX" && "$PYTHON" "$h") 2>&1)
    ret=$?
    if [ "$ret" -eq 0 ]; then
        record_pass "Không câm (sandbox/bậc 3) / $hname / Write DANG-LAM/a.md (mã 0)"
    else
        record_fail "Không câm (sandbox/bậc 3) / $hname / Write DANG-LAM/a.md" "Bị chặn mã $ret: $out"
    fi
done

# Ca (ii): Trong thư mục tạm NGOÀI kho (bậc 4: không mốc CLAUDE-MASTER, không office.json, fallback start dir)
TEMP_OUTSIDE="$(mktemp -d)"
mkdir -p "$TEMP_OUTSIDE/.claude/skills/opc-wiki-source-of-truth"
cp -Rp "$REPO_ROOT/.claude/skills/opc-wiki-source-of-truth/references" "$TEMP_OUTSIDE/.claude/skills/opc-wiki-source-of-truth/"
export CLAUDE_PROJECT_DIR="$TEMP_OUTSIDE"

payload_ls='{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"ls"}}'
for h in "${THREE_HOOKS[@]}"; do
    hname="$(basename "$h")"
    out=$(echo "$payload_ls" | (cd "$TEMP_OUTSIDE" && "$PYTHON" "$h") 2>&1)
    ret=$?
    if [ "$ret" -eq 0 ]; then
        record_pass "Không câm (ngoài kho/bậc 4) / $hname / Bash ls (mã 0)"
    else
        record_fail "Không câm (ngoài kho/bậc 4) / $hname / Bash ls" "Bị chặn mã $ret: $out"
    fi
done
rm -rf "$TEMP_OUTSIDE"

if [ -n "$OLD_OFFICE_ROOT" ]; then
    export AIBOSS_OFFICE_ROOT="$OLD_OFFICE_ROOT"
fi

# Dọn dẹp sandbox
rm -rf "$SANDBOX"

echo "========================================="
echo "TOTAL $TOTAL"
echo "PASSED $PASSED"
echo "FAILED $FAILED"

if [ "$TOTAL" -gt 0 ] && [ "$FAILED" -eq 0 ]; then
    echo "RESULT PASS"
    exit 0
else
    echo "RESULT FAIL"
    exit 1
fi
