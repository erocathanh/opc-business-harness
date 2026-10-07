#!/usr/bin/env python3
"""Công cụ lưu khoá Page Token vào thư mục cấu hình an toàn trên máy cá nhân.

Người chủ tự chạy lệnh này trực tiếp trong ứng dụng Terminal.
AI agent bị cấm chạy lệnh này.
"""

import sys
import os
import getpass
import secrets
import warnings
import errno
import stat
import time

def token_shape_problem(s: str) -> str:
    """Kiểm tra hình dạng chuỗi token, trả về câu lỗi nếu chắc chắn sai, rỗng nếu nhận."""
    if not s:
        return "Chưa dán gì cả."
    if any(c in s for c in " \t\r\n"):
        return "Chuỗi vừa dán có khoảng trắng hoặc xuống dòng ở giữa. Chép lại cho trọn một dòng."
    if any(ord(c) < 33 or ord(c) > 126 for c in s):
        return "Chuỗi vừa dán có ký tự lạ. Chép lại đúng chuỗi ở Graph API Explorer."
    if "'" in s or '"' in s:
        return "Bỏ dấu nháy quanh chuỗi rồi dán lại."
    if "://" in s:
        return "Đây là đường dẫn, không phải Page Token."
    if len(s) < 30:
        return "Chuỗi vừa dán quá ngắn, không giống Page Token."
    return ""

def check_existing_salt(salt_file: str) -> tuple:
    """Kiểm tra tệp muối có sẵn trên fd an toàn."""
    try:
        sfd = os.open(salt_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as e:
        if getattr(e, 'errno', None) == errno.ELOOP:
            return False, "tệp là lối tắt"
        return False, f"lỗi mở tệp ({type(e).__name__})"

    try:
        try:
            st = os.fstat(sfd)
            if not stat.S_ISREG(st.st_mode):
                return False, "không phải tệp thường"
            if hasattr(os, "getuid") and st.st_uid != os.getuid():
                return False, "không thuộc người dùng hiện tại"
            for _ in range(3):
                if st.st_nlink <= 1:
                    break
                time.sleep(0.2)
                st = os.fstat(sfd)
            if st.st_nlink > 1:
                return False, "tệp muối có nhiều tên liên kết"
            if (st.st_mode & 0o077) != 0:
                try:
                    os.fchmod(sfd, 0o600)
                except OSError:
                    return False, "quyền tệp chưa an toàn"
                st = os.fstat(sfd)
                if (st.st_mode & 0o077) != 0:
                    return False, "quyền tệp chưa an toàn"
                print("Đã siết quyền tệp muối về 600.")
            with os.fdopen(sfd, "rb", closefd=False) as sf:
                existing_salt = sf.read(33)
            if len(existing_salt) < 32:
                return False, f"quá ngắn ({len(existing_salt)} byte, yêu cầu đúng 32 byte)"
            if len(existing_salt) > 32:
                return False, "dài hơn 32 byte (yêu cầu đúng 32 byte)"
            return True, ""
        except Exception as e:
            return False, f"lỗi kiểm tra tệp ({type(e).__name__})"
    finally:
        try:
            os.close(sfd)
        except OSError:
            pass

def main():
    # Cấm chạy tự động qua ống dẫn hoặc chuyển hướng
    if not sys.stdin.isatty():
        print("Chạy lệnh này trong ứng dụng Terminal và tự gõ chìa; không đổ chìa qua ống lệnh, không nhờ AI chạy.")
        sys.exit(1)

    print("=== LƯU PAGE TOKEN CHO HỆ THỐNG ĐỌC HỘP THƯ ===")
    print("Lưu ý: Chìa sẽ được lưu vào ~/.config/opc-business-harness/meta-page-token với quyền 600.")
    print("Khoá không bao giờ được commit vào git hay hiển thị trong nhật ký.\n")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            user_key = getpass.getpass("Dán Page Token (chữ gõ sẽ được ẩn): ").strip()
    except Exception as e:
        print("Lỗi khi nhập chìa:", type(e).__name__)
        sys.exit(1)

    prob = token_shape_problem(user_key)
    if prob:
        print(prob)
        sys.exit(1)

    # Thư mục lưu trữ an toàn ~/.config/opc-business-harness
    config_dir = os.path.expanduser("~/.config/opc-business-harness")
    if os.path.islink(config_dir):
        print("Thư mục cấu hình đang là lối tắt; không lưu chìa vào đó.")
        sys.exit(1)

    os.makedirs(config_dir, mode=0o700, exist_ok=True)
    os.chmod(config_dir, 0o700)

    token_file = os.path.join(config_dir, "meta-page-token")
    salt_file = os.path.join(config_dir, "hash-salt")

    # Kiểm tra tệp chìa cũ hoặc tệp muối cũ nếu là lối tắt trước khi ghi bất cứ thứ gì
    if os.path.islink(token_file):
        print("Tệp chìa đang là lối tắt; không dùng.")
        sys.exit(1)
    if os.path.islink(salt_file):
        print("Tệp muối đang là lối tắt; không dùng.")
        sys.exit(1)

    # 1. Xử lý tệp muối trước: chỉ công bố chìa khi muối (mới sinh hoặc có sẵn) đã kiểm đạt
    used_existing_salt = False
    if os.path.exists(salt_file):
        ok, reason = check_existing_salt(salt_file)
        if not ok:
            if reason == "tệp muối có nhiều tên liên kết":
                print("Tệp muối đang có nhiều tên liên kết (có thể một lượt lưu khác chưa dọn xong). Chưa lưu chìa. Đợi một lúc rồi chạy lại; không đổi tên tệp muối.")
            else:
                print(f"Tệp muối có sẵn không hợp lệ: {reason}. Chưa lưu chìa. Đổi tên tệp muối hỏng rồi chạy lại.")
            sys.exit(1)
        used_existing_salt = True
    else:
        random_salt = secrets.token_bytes(32)
        tmp_salt = f"{salt_file}.tmp.{os.getpid()}"
        sfd = None
        try:
            sfd = os.open(tmp_salt, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                os.fchmod(sfd, 0o600)
                with os.fdopen(sfd, "wb") as sf:
                    sfd = None
                    sf.write(random_salt)
            finally:
                if sfd is not None:
                    try:
                        os.close(sfd)
                    except OSError:
                        pass
            try:
                os.link(tmp_salt, salt_file)
            except FileExistsError:
                # Cuộc đua: tiến trình khác đã tạo muối trước
                if os.path.exists(tmp_salt):
                    try:
                        os.remove(tmp_salt)
                    except Exception:
                        pass
                ok, reason = check_existing_salt(salt_file)
                if not ok:
                    if reason == "tệp muối có nhiều tên liên kết":
                        print("Tệp muối đang có nhiều tên liên kết (có thể một lượt lưu khác chưa dọn xong). Chưa lưu chìa. Đợi một lúc rồi chạy lại; không đổi tên tệp muối.")
                    else:
                        print(f"Tệp muối có sẵn không hợp lệ: {reason}. Chưa lưu chìa. Đổi tên tệp muối hỏng rồi chạy lại.")
                    sys.exit(1)
                used_existing_salt = True
            except OSError as e:
                print(f"Không lưu được muối ({type(e).__name__}). Chạy lại lệnh.")
                sys.exit(1)
        finally:
            if os.path.exists(tmp_salt):
                try:
                    os.remove(tmp_salt)
                except Exception:
                    pass

    # 2. Lưu token qua tệp tạm rồi replace chỉ sau khi muối đã đạt chuẩn
    tmp_token = f"{token_file}.tmp.{os.getpid()}"
    fd = None
    try:
        fd = os.open(tmp_token, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                fd = None
                f.write(user_key)
        finally:
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
        os.replace(tmp_token, token_file)
    except Exception:
        if os.path.exists(tmp_token):
            try:
                os.remove(tmp_token)
            except Exception:
                pass
        raise

    if used_existing_salt:
        print("✅ Đã lưu Page Token thành công (dùng muối có sẵn).")
    else:
        print("✅ Đã lưu Page Token và muối băm thành công.")
    print("Thư mục lưu trữ:", config_dir)
    print("Bây giờ anh chị có thể chạy bộ đọc tin nhắn bằng:")
    print("  python3 tools/inbox-reader/fetch_page_messages.py --du-an THU-SU-THAT")

if __name__ == "__main__":
    main()
