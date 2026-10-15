#!/usr/bin/env python3
"""find_root.py — Hàm tìm thư mục gốc cho các hook an toàn với cơ chế bậc lùi.

Cơ chế 4 bậc lùi bắt buộc:
1. Đi lên tối đa 8 tầng từ CLAUDE_PROJECT_DIR (hoặc thư mục hiện hành) tìm config/office.json.
2. Kiểm tra biến môi trường AIBOSS_OFFICE_ROOT có config/office.json.
3. Đi lên tối đa 8 tầng tìm tầng có CLAUDE-MASTER/CLAUDE.md (gốc kho OPC).
4. Dự phòng an toàn: CLAUDE_PROJECT_DIR hoặc thư mục hiện hành (như harness gốc).

Không bao giờ thoát mã 2 vì thiếu cấu hình — đảm bảo không gây chặn lệnh nhầm khi chạy ngoài môi trường office.
"""

import os
import sys
from typing import Optional


def find_root(start_dir: Optional[str] = None) -> str:
    """Tìm thư mục gốc theo đúng thứ tự 4 bậc lùi."""
    start = start_dir or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    current = os.path.abspath(start)

    # Bậc 1: Đi ngược lên tối đa 8 tầng tìm config/office.json
    p = current
    for _ in range(9):  # current + 8 tầng cha = 9 lượt kiểm tra
        config_file = os.path.join(p, "config", "office.json")
        if os.path.isfile(config_file):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            break
        p = parent

    # Bậc 2: Kiểm tra AIBOSS_OFFICE_ROOT có config/office.json
    env_root = os.environ.get("AIBOSS_OFFICE_ROOT")
    if env_root:
        env_config = os.path.join(env_root, "config", "office.json")
        if os.path.isfile(env_config):
            return os.path.abspath(env_root)

    # Bậc 3: Đi ngược lên tối đa 8 tầng tìm tầng có CLAUDE-MASTER/CLAUDE.md (gốc kho OPC)
    p = current
    for _ in range(9):
        opc_marker = os.path.join(p, "CLAUDE-MASTER", "CLAUDE.md")
        if os.path.isfile(opc_marker):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            break
        p = parent

    # Bậc 4: Dự phòng an toàn (CLAUDE_PROJECT_DIR hoặc start/thư mục hiện hành)
    fallback = os.environ.get("CLAUDE_PROJECT_DIR")
    if fallback:
        return os.path.abspath(fallback)
    return current


# Alias tương thích
find_office_root = find_root


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    print(find_root(arg))
