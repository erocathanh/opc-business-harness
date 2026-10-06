#!/usr/bin/env python3
"""Công cụ che PII và kiểm tra còn sót PII trong tài liệu.

Sử dụng:
  python3 mask_pii.py <tệp_nguồn> [--out <tệp_đích>]
  python3 mask_pii.py --check <thư_mục_hoặc_tệp>
"""

import sys
import os
import argparse
from pathlib import Path

# Nạp module pii_patterns dùng chung
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import pii_patterns

def load_names(project_dir: str):
    """Đọc danh sách tên thật từ CLAUDE-MASTER/ten-that.txt nếu có."""
    ten_that_file = os.path.join(project_dir, "CLAUDE-MASTER", "ten-that.txt")
    if os.path.exists(ten_that_file):
        try:
            with open(ten_that_file, "r", encoding="utf-8") as f:
                lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
                return lines
        except Exception:
            pass
    return []

def check_path(target_path: str) -> int:
    """Quét thư mục hoặc tệp kiểm tra PII còn sót. In số lượng và trả về mã thoát (0 nếu sạch, 1 nếu còn)."""
    p = Path(target_path)
    if not p.exists():
        print(f"Không tìm thấy đường dẫn: {target_path}")
        return 1

    total_phones = 0
    total_emails = 0
    total_banks = 0
    files_with_pii = 0

    files_to_check = [p] if p.is_file() else list(p.rglob("*"))

    for f in files_to_check:
        if f.is_file() and not f.name.startswith("."):
            try:
                content = f.read_text(encoding="utf-8", errors="replace")
                phones = pii_patterns.find_phones(content)
                emails = pii_patterns.find_emails(content)
                banks = pii_patterns.find_bank_accounts(content)

                if phones or emails or banks:
                    files_with_pii += 1
                    total_phones += len(phones)
                    total_emails += len(emails)
                    total_banks += len(banks)
                    print(f"[CẢNH BÁO] {f}: {len(phones)} SĐT, {len(emails)} email, {len(banks)} STK")
            except Exception as e:
                pass

    if files_with_pii > 0:
        print(f"PHÁT HIỆN PII: {files_with_pii} tệp chứa {total_phones} SĐT, {total_emails} email, {total_banks} STK.")
        return 1
    else:
        print("SẠCH PII: Không phát hiện SĐT, email khách hoặc STK.")
        return 0

def mask_file(src_path: str, out_path: str = None, project_dir: str = "."):
    """Che PII trong tệp và lưu sang tệp mới."""
    src = Path(src_path)
    if not src.exists() or not src.is_file():
        print(f"Tệp không tồn tại: {src_path}")
        return 1

    names = load_names(project_dir)
    if not names:
        print("Lưu ý: Không tìm thấy CLAUDE-MASTER/ten-that.txt — tên người CHƯA được che.")

    content = src.read_text(encoding="utf-8", errors="replace")
    masked = pii_patterns.mask_pii(content, names=names)

    if not out_path:
        # Mặc định ghi vào DANG-LAM/an-danh/
        out_dir = Path("DANG-LAM/an-danh")
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / src.name
    else:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)

    out.write_text(masked, encoding="utf-8")
    print(f"Đã che PII và lưu tại: {out}")
    return 0

def main():
    parser = argparse.ArgumentParser(description="Che và kiểm tra PII khách hàng")
    parser.add_argument("--check", help="Kiểm tra PII trong thư mục hoặc tệp")
    parser.add_argument("source", nargs="?", help="Tệp cần che PII")
    parser.add_argument("--out", help="Đường dẫn tệp đầu ra")

    args = parser.parse_args()

    if args.check:
        sys.exit(check_path(args.check))

    if args.source:
        sys.exit(mask_file(args.source, args.out))

    parser.print_help()
    sys.exit(1)

if __name__ == "__main__":
    main()
