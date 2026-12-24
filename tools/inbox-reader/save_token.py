#!/usr/bin/env python3
"""Lưu chìa của Trang (Page Token) vào thư mục cấu hình an toàn trên máy cá nhân.

python3 tools/inbox-reader/save_token.py --cua-so
    AI chạy lệnh này khi chủ nhờ. Máy Mac mở một cửa sổ nhỏ, chủ tự dán chìa vào đó, chữ được che.
    Chìa đi thẳng từ cửa sổ vào tệp cấu hình. Lệnh chỉ in kết quả, không in chìa, nên AI không thấy chìa.
Không có --cua-so thì chỉ người ngồi trước máy tự gõ được; đổ chìa qua ống lệnh thì bị từ chối.
"""

import sys
import os
import getpass
import secrets
import warnings
import errno
import stat
import subprocess
import time

WINDOW_FLAG = "--cua-so"
OSASCRIPT = "/usr/bin/osascript"
WINDOW_SECONDS = 90  # all windows together; with 10 s for a slow window and 10 s for the clipboard this ends before an AI's two-minute limit
WINDOW_TRIES = 3
WINDOW_NOTE = (
    "Dán chìa của Trang (Page Token) vào ô dưới rồi bấm Lưu.\n"
    "Chữ được che. AI không nhìn thấy chìa này. Không dán chìa vào ô chat."
)
WINDOW_REPLACE = "\nMáy đang lưu một chìa cũ. Bấm Lưu thì chìa mới thay chìa cũ."
# The text arrives as an argument, never inside the script, so nothing in it can run as code.
WINDOW_SCRIPT = """on run argv
	try
		activate
	end try
	try
		set theAnswer to display dialog (item 1 of argv) default answer "" with hidden answer with title "Lưu chìa của Trang" buttons {"Thôi", "Lưu"} default button "Lưu" cancel button "Thôi" with icon note giving up after ((item 2 of argv) as integer)
	on error number -128
		return "CANCEL"
	end try
	if gave up of theAnswer then return "TIMEOUT"
	return "KEY:" & (text returned of theAnswer)
end run
"""


def ask_window(text: str, seconds: int) -> tuple:
    """Show one hidden-answer window. Returns (status, value); value is filled only when status is "key"."""
    try:
        done = subprocess.run(
            [OSASCRIPT, "-e", WINDOW_SCRIPT, text, str(seconds)],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=seconds + 10,
        )
    except subprocess.TimeoutExpired:
        return "timeout", ""
    except OSError:
        return "error", ""
    answer = done.stdout.decode("utf-8", "replace").rstrip("\r\n")
    if done.returncode != 0:
        return "error", ""
    if answer.startswith("KEY:"):
        return "key", answer[4:]
    return {"CANCEL": "cancel", "TIMEOUT": "timeout"}.get(answer, "error"), ""


def key_from_window(replacing: bool = False) -> tuple:
    """Ask for the key in a window, up to three times. Returns (key, reason); one of the two is empty."""
    if sys.platform != "darwin" or not os.path.exists(OSASCRIPT):
        return "", "Cửa sổ nhập chìa chỉ có trên máy Mac. Chưa lưu gì."
    end = time.monotonic() + WINDOW_SECONDS
    problem = ""
    for _ in range(WINDOW_TRIES):
        left = int(end - time.monotonic())
        if left < 5:
            break
        status, value = ask_window((problem + "\n\n" if problem else "") + WINDOW_NOTE + (WINDOW_REPLACE if replacing else ""), left)
        if status == "cancel":
            return "", "Chủ đã bấm Thôi. Chưa lưu gì."
        if status == "timeout":
            break
        if status != "key":
            return "", "Không mở được cửa sổ nhập chìa. Chưa lưu gì."
        value = value.strip()
        problem = token_shape_problem(value)
        if not problem:
            return value, ""
    else:
        return "", f"Ba lần dán đều chưa đúng. Lần cuối: {problem} Chưa lưu gì."
    return "", "Hết giờ chờ. Chưa lưu gì. Chép sẵn chìa rồi chạy lại lệnh này để mở cửa sổ mới."


def clear_clipboard_if(key: str) -> str:
    """Empty the clipboard only when it still holds this key. Returns "cleared", "other" (something else is there and stays) or "failed".
    Reading and emptying are two steps a few hundredths of a second apart: text copied exactly in between would be lost. Accepted."""
    try:
        held = subprocess.run(["/usr/bin/pbpaste"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
        if held.returncode != 0:
            return "failed"
        if held.stdout.strip() != key.encode("utf-8"):
            return "other"
        done = subprocess.run(["/usr/bin/pbcopy"], input=b"", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        return "cleared" if done.returncode == 0 else "failed"
    except (OSError, subprocess.SubprocessError):
        return "failed"


def link_problem(config_dir: str, token_file: str, salt_file: str) -> str:
    """The key never goes through a shortcut: that could point outside the private folder."""
    if os.path.islink(config_dir):
        return "Thư mục cấu hình đang là lối tắt; không lưu chìa vào đó."
    if os.path.islink(token_file):
        return "Tệp chìa đang là lối tắt; không dùng."
    if os.path.islink(salt_file):
        return "Tệp muối đang là lối tắt; không dùng."
    return ""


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

def main(argv=()):
    args = list(argv)
    if args not in ([], [WINDOW_FLAG]):
        print(f"Lệnh này chỉ nhận đúng một lựa chọn: {WINDOW_FLAG}. Chưa hỏi chìa, chưa lưu gì.")
        sys.exit(1)
    window = args == [WINDOW_FLAG]
    # Without the window, only a person at the keyboard may type the key: refuse pipes and redirects
    if not window and not sys.stdin.isatty():
        print("Lệnh này chờ người chủ tự gõ chìa, không nhận chìa qua ống lệnh. Nhờ AI thì chạy: python3 tools/inbox-reader/save_token.py --cua-so")
        sys.exit(1)

    print("=== LƯU PAGE TOKEN CHO HỆ THỐNG ĐỌC HỘP THƯ ===")
    print("Lưu ý: Chìa sẽ được lưu vào ~/.config/opc-business-harness/meta-page-token với quyền 600.")
    print("Khoá không bao giờ được commit vào git hay hiển thị trong nhật ký.\n")

    # Thư mục lưu trữ an toàn ~/.config/opc-business-harness
    config_dir = os.path.expanduser("~/.config/opc-business-harness")
    token_file = os.path.join(config_dir, "meta-page-token")
    salt_file = os.path.join(config_dir, "hash-salt")
    prob = link_problem(config_dir, token_file, salt_file)
    if prob:
        print(prob)
        sys.exit(1)

    if window:
        user_key, reason = key_from_window(replacing=os.path.exists(token_file))
        if not user_key:
            print(reason)
            sys.exit(1)
    else:
        if os.path.exists(token_file):
            print("Máy đang lưu một chìa cũ. Dán chìa mới vào đây thì chìa mới thay chìa cũ.")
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

    try:
        store(user_key, config_dir, token_file, salt_file)
    finally:
        if window:  # saved or not, the key must not stay in the clipboard
            clipboard = clear_clipboard_if(user_key)
            if clipboard == "cleared":
                print("Đã xoá chìa khỏi bộ nhớ tạm (clipboard).")
            elif clipboard == "failed":
                print("Chưa xoá được bộ nhớ tạm (clipboard), chìa có thể còn trong đó. Nhờ chủ chép một dòng chữ bất kỳ để thay nó.")
    print("Bước tiếp, đọc tin về dự án của chủ:")
    print("  python3 tools/inbox-reader/fetch_page_messages.py --du-an <tên dự án>")


def store(user_key: str, config_dir: str, token_file: str, salt_file: str) -> None:
    """Write the salt, then the key. Every failure ends in one plain sentence and exit code 1; an older key stays as it was."""
    prob = link_problem(config_dir, token_file, salt_file)
    if not prob:
        try:
            os.makedirs(config_dir, mode=0o700, exist_ok=True)
            os.chmod(config_dir, 0o700)
        except OSError as e:
            prob = f"Không tạo được thư mục cấu hình ({type(e).__name__}). Chưa lưu chìa."
    if prob:
        print(prob)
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
        except OSError as e:
            print(f"Không lưu được muối ({type(e).__name__}). Chưa lưu chìa. Kiểm tra ổ đĩa còn chỗ trống rồi chạy lại lệnh.")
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
    except BaseException as e:
        left_over = ""
        if os.path.exists(tmp_token):
            try:
                os.remove(tmp_token)
            except OSError:
                left_over = tmp_token
        if left_over:
            print("Còn sót một tệp tạm có chìa bên trong, xoá tệp này:", left_over)
        if not isinstance(e, OSError):
            raise
        print(f"Không lưu được chìa ({type(e).__name__}). Chìa cũ, nếu có, còn nguyên. Kiểm tra ổ đĩa còn chỗ trống rồi chạy lại lệnh.")
        sys.exit(1)

    if used_existing_salt:
        print("✅ Đã lưu Page Token thành công (dùng muối có sẵn).")
    else:
        print("✅ Đã lưu Page Token và muối băm thành công.")
    print("Thư mục lưu trữ:", config_dir)


if __name__ == "__main__":
    main(sys.argv[1:])
