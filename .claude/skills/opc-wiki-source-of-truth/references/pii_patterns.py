r"""Module chứa quy tắc nhận diện và xử lý PII (thông tin định danh cá nhân).

Dùng chung giữa:
- hook 5 (guard_customer_pii.py)
- mask_pii.py (công cụ che PII)
- inbox-reader (fetch_page_messages.py)

Cập nhật theo BỔ SUNG-01:
- Chuẩn hoá NFKC rồi NFC, xoá ký tự zero-width, gộp khoảng trắng liên tiếp.
- Quét thêm các biến thể giải mã urllib.parse.unquote và html.unescape.
- Mẫu SĐT di động chuẩn hoá giữ 84912345678, nhận diện đầu ngoặc (+84), 0084, dấu gạch nối.
- Mẫu SĐT bàn (mới): bắt buộc có 0 hoặc 84 ở đầu + 2\d + 8 chữ số.
- Mẫu Email: tên miền [\w-], TLD toàn chữ dài >= 2 ký tự.
- Loại bỏ chuỗi ảnh/tài nguyên (@2x.png, .jpg, .css, v.v.), chuỗi git@<host>:.
- Mẫu STK: cho phép 0-3 từ đứng giữa từ khoá và số tài khoản, nhận dấu '-' trong số.
- Bộ lọc bỏ qua: số tiền (nhóm nghìn, đ, đồng, VND), ngày tháng (dd-mm-yyyy).
"""

import re
import unicodedata
import urllib.parse
import html
import shlex
from typing import List, Tuple, Optional

# Separator allowed inside phone numbers (spaces, tabs, punctuation, new markers · • * ~, or single newline).
_PHONE_OPT_SEP = r'(?:[ \t]*[.,_/\-\u2013\u2014\u2212\u00b7\u2022*~][ \t]*|[ \t]+|\r?\n[ \t]*)?'

# Vietnamese mobile phone numbers: candidate regexes filtered by strict group shape & context checks.
PHONE_MOBILE_REGEX = re.compile(
    rf'(?<![\d+])(?:'
    rf'(?:\(\+?84\)|(?:\+|00)?84){_PHONE_OPT_SEP}(?:\(0\){_PHONE_OPT_SEP})?[35789](?:{_PHONE_OPT_SEP}\d){{8}}'
    rf'|\(0[35789]\d\){_PHONE_OPT_SEP}(?:\d{_PHONE_OPT_SEP}){{6}}\d'
    rf'|\(0[35789]\d{{2}}\){_PHONE_OPT_SEP}(?:\d{_PHONE_OPT_SEP}){{5}}\d'
    rf'|0[35789](?:{_PHONE_OPT_SEP}\d){{8}}'
    rf')(?!\d)'
)

# Vietnamese landline phone numbers: required 0 or +84/0084 + 2\d + 8 digits
PHONE_LANDLINE_REGEX = re.compile(
    rf'(?<![\d+])(?:'
    rf'(?:\+|00)84{_PHONE_OPT_SEP}(?:\(0\){_PHONE_OPT_SEP})?2(?:{_PHONE_OPT_SEP}\d){{9}}'
    rf'|\(02\d\){_PHONE_OPT_SEP}(?:\d{_PHONE_OPT_SEP}){{7}}\d'
    rf'|\(02\d{{2}}\){_PHONE_OPT_SEP}(?:\d{_PHONE_OPT_SEP}){{6}}\d'
    rf'|02(?:{_PHONE_OPT_SEP}\d){{9}}'
    rf')(?!\d)'
)

# 9-digit mobile without leading 0, matched only when a phone clue word appears within 20 chars before start.
PHONE_CLUE_CANDIDATE_REGEX = re.compile(
    rf'(?<![\d.+\-])([35789](?:{_PHONE_OPT_SEP}\d){{8}})(?!\d)'
)
PHONE_CLUE_LOOKBACK_REGEX = re.compile(
    r'(?<![^\W\d_])(?:'
    r'sđt|sdt|đt|dt|số\s*đt|so\s*dt|số\s*điện\s*thoại|so\s*dien\s*thoai|'
    r'điện\s*thoại|dien\s*thoai|số\s*máy|so\s*may|di\s*động|di\s*dong|'
    r'gọi|goi|call|liên\s*hệ|lien\s*he|liên\s*lạc|lien\s*lac|lh|'
    r'hotline|phone|tel|mob|mobile|zalo|zl|viber|whatsapp|telegram|'
    r'nhắn|nhan|alô|alo'
    r')(?![^\W\d_])',
    re.IGNORECASE,
)

# International phone numbers with explicit '+' and country calling code (9-15 digits total).
PHONE_INTL_REGEX = re.compile(
    rf'(?<![\w])(?:\(\+[1-9]\d{{0,2}}\)|\+[1-9]\d{{0,2}})'
    rf'(?:[ \t.,_/\-\u2013\u2014\u2212]*(?:\(\d{{1,4}}\)|\d)){{1,14}}(?!\d)'
)

# Nine or more consecutive Vietnamese spoken digit words.
_SPOKEN_DIGIT = (
    r'(?:không|khong|linh|một|mot|mốt|hai|ba|bốn|bon|tư|tu|'
    r'năm|nam|lăm|lam|sáu|sau|bảy|bay|bẩy|tám|tam|chín|chin)'
)
SPOKEN_PHONE_REGEX = re.compile(
    rf'(?<![^\W\d_]){_SPOKEN_DIGIT}(?:[ \t\r\n,.\-\u2013\u2014]+{_SPOKEN_DIGIT}){{8,}}(?![^\W\d_])',
    re.IGNORECASE,
)

# Tax code prefix lookback (keyword followed within 15 non-digit chars immediately before number start).
MST_PREFIX_LOOKBACK_REGEX = re.compile(
    r'(?<![^\W\d_])(?:mst|mã\s*số\s*thuế|ma\s*so\s*thue|mã\s*số\s*doanh\s*nghiệp|ma\s*so\s*doanh\s*nghiep)'
    r'[ \t:.\-\u2013\u2014]{0,15}$',
    re.IGNORECASE,
)

# Biểu thức email
EMAIL_REGEX = re.compile(
    r'(?<![\w.-])([A-Za-z0-9._%+-]+@(?:[\w-]+\.)+[A-Za-z]{2,})(?![\w.-])'
)

# Danh sách tên miền email được phép bỏ qua (whitelist)
EMAIL_WHITELIST_SUFFIXES = (
    'example.com',
    'example.org',
    'example.net',
    '.invalid',
    'users.noreply.github.com',
)

# Biểu thức số tài khoản ngân hàng có ngữ cảnh (cho phép 0-3 từ chen giữa trên cùng một dòng)
BANK_ACCOUNT_REGEX = re.compile(
    r'(?i)(stk|số tài khoản|so tai khoan|tài khoản|tai khoan|tk)[ \t]*[:.\-]?(?:[ \t]*[^\d\s]+){0,3}[ \t]*(\d[\d .\-]{8,16}\d)'
)

# Biểu thức ngày tháng dạng d/m/yyyy, dd-mm-yyyy, yyyy-mm-dd (kiểm năm/tháng/ngày thật trong is_date_overlap)
DATE_PATTERN = re.compile(
    r'\b(?:'
    r'(?P<d1>\d{1,2})[.\-/](?P<m1>\d{1,2})[.\-/](?P<y1>\d{4})'
    r'|(?P<y2>\d{4})[.\-/](?P<m2>\d{1,2})[.\-/](?P<d2>\d{1,2})'
    r')\b'
)

# Biểu thức số tiền định dạng nhóm nghìn
THOUSAND_GROUP_REGEX = re.compile(r'^\+?\d{1,3}(?:[.,]\d{3})+$')


def clean_text(text: str) -> str:
    """Chuẩn hoá chuỗi văn bản: NFKC, NFC, xoá ký tự ẩn, gộp khoảng trắng."""
    if not text:
        return ""
    t = unicodedata.normalize('NFKC', text)
    t = unicodedata.normalize('NFC', t)
    for ch in ('\u200b', '\u200c', '\u200d', '\ufeff'):
        t = t.replace(ch, '')
    t = re.sub(r'[ \t]+', ' ', t)
    return t


def generate_text_variants(text: str) -> List[str]:
    """Sinh các biến thể văn bản đã chuẩn hoá, giải mã URL/HTML và gỡ nháy shell."""
    if not text:
        return []
    variants = set()

    c1 = clean_text(text)
    variants.add(c1)

    # Giải mã URL escape
    try:
        u_dec = urllib.parse.unquote(text)
        if u_dec != text:
            variants.add(clean_text(u_dec))
    except Exception:
        pass

    # Giải mã HTML entities
    try:
        h_dec = html.unescape(text)
        if h_dec != text:
            variants.add(clean_text(h_dec))
    except Exception:
        pass

    # Giải mã kết hợp URL + HTML
    try:
        uh_dec = urllib.parse.unquote(html.unescape(text))
        if uh_dec != text:
            variants.add(clean_text(uh_dec))
    except Exception:
        pass

    # Giải mã escape hex/octal và shlex gỡ nháy (với lệnh shell)
    try:
        if '\\x' in text or '\\0' in text:
            b_dec = bytes(text, 'utf-8').decode('unicode_escape', errors='ignore')
            variants.add(clean_text(b_dec))
    except Exception:
        pass

    try:
        if "'" in text or '"' in text:
            tokens = shlex.split(text)
            unquoted = ' '.join(tokens)
            variants.add(clean_text(unquoted))
    except Exception:
        pass

    return list(variants)


def is_whitelisted_email(email: str) -> bool:
    """Kiểm tra email có thuộc danh sách tên miền mẫu được phép không."""
    email_lower = email.lower()
    for suffix in EMAIL_WHITELIST_SUFFIXES:
        if suffix.startswith('.'):
            if email_lower.endswith(suffix):
                return True
        else:
            if email_lower.endswith('@' + suffix) or email_lower.endswith('.' + suffix):
                return True
    return False


def is_excluded_email(email: str, context: str = "") -> bool:
    """Kiểm tra xem chuỗi có phải là email bị loại bỏ không (ảnh @2x, css, js, git@host)."""
    em_lower = email.lower()
    # Loại bỏ ảnh/tài nguyên @2x.png, v.v.
    if re.search(r'@\d+x\.', em_lower):
        return True
    if re.search(r'\.(?:png|jpg|jpeg|webp|svg|gif|js|css)$', em_lower):
        return True
    # Loại bỏ git@<host>:
    if em_lower.startswith('git@') and (f'{email}:' in context or f'{em_lower}:' in context.lower()):
        return True
    return False


def _starts_with_leading_zero(number_str: str) -> bool:
    """Return True if candidate begins with literal leading 0 (not currency/percentages)."""
    return bool(re.match(r'^\(?0', number_str.strip()))


def _is_toll_free_hotline(digits: str) -> bool:
    """Return True for Vietnamese 1800/1900 business hotlines (not customer PII)."""
    return digits.startswith(('1800', '1900')) or (digits.startswith('84') and digits[2:].startswith(('1800', '1900')))


def _has_currency_suffix(end_pos: int, text: str) -> bool:
    suffix = text[end_pos:end_pos + 20].lstrip()
    return bool(re.match(r'^(?:đ|đồng|vnd|vnđ)(?![^\W\d_])', suffix, re.IGNORECASE))


def is_money_value(number_str: str, end_pos: int, text: str, allow_clue_thousand_group: bool = False) -> bool:
    """Kiểm tra xem chuỗi số có phải là số tiền (nhóm nghìn hoặc có hậu tố tiền tệ đ/đồng/VND)."""
    num_clean = number_str.strip()
    if _starts_with_leading_zero(num_clean):
        return False

    if _has_currency_suffix(end_pos, text):
        return True

    if not allow_clue_thousand_group and THOUSAND_GROUP_REGEX.match(num_clean):
        return True

    return False


def is_date_overlap(start_pos: int, end_pos: int, text: str) -> bool:
    """Kiểm tra vị trí khớp có trùng với ngày thật (năm 1900-2099, tháng 01-12, ngày 01-31) hay không."""
    for dm in DATE_PATTERN.finditer(text):
        if not (end_pos <= dm.start() or start_pos >= dm.end()):
            if dm.group('y1') is not None:
                y, m, d = int(dm.group('y1')), int(dm.group('m1')), int(dm.group('d1'))
            else:
                y, m, d = int(dm.group('y2')), int(dm.group('m2')), int(dm.group('d2'))
            if 1900 <= y <= 2099 and 1 <= m <= 12 and 1 <= d <= 31:
                return True
    return False


def _extract_groups_and_seps(s: str) -> Tuple[Tuple[int, ...], Tuple[str, ...]]:
    """Split a candidate string into digit-group lengths and normalized separators."""
    tokens = re.findall(r'\d+|[^\d()]+', s)
    group_lens = []
    seps = []
    expect_sep = False
    for tok in tokens:
        if tok.isdigit():
            group_lens.append(len(tok))
            expect_sep = True
        elif expect_sep:
            seps.append(tok)
            expect_sep = False
    return tuple(group_lens), tuple(seps)


def _normalize_sep(sep: str) -> str:
    """Canonicalize separator token for uniformity check ('. ' -> '.', '  ' -> ' ')."""
    if '\n' in sep:
        return '\n'
    stripped = sep.strip(' \t')
    return stripped if stripped else ' '


def _is_valid_yyyymmdd(eight_digits: str) -> bool:
    """Return True if 8 digits form a plausible calendar YYYYMMDD date."""
    if len(eight_digits) != 8 or not eight_digits.isdigit():
        return False
    from datetime import datetime
    year = int(eight_digits[:4])
    if not (1990 <= year <= 2099):
        return False
    try:
        datetime.strptime(eight_digits, '%Y%m%d')
        return True
    except ValueError:
        return False


def _is_version_date_token(text: str, start: int, digits: str) -> bool:
    """Reject harness filename/label tokens like v03_20261223 or bao-gia v03 20261223."""
    if len(digits) == 10 and _is_valid_yyyymmdd(digits[2:]):
        if start > 0 and text[start - 1].lower() == 'v':
            if start == 1 or not text[start - 2].isalnum():
                return True
    return False


_OLD_SEPS = {' ', '.', '-'}
_NEW_UNIFORM_SEPS = {'/', '_', '\u2013', '\u2014', '\u2212', '\u00b7', '\u2022', '*', '~'}


def _has_mst_prefix(text: str, start: int) -> bool:
    """Return True if candidate sits right after MST / mã số thuế / mã số doanh nghiệp within 15 chars."""
    window = text[max(0, start - 40):start]
    return bool(MST_PREFIX_LOOKBACK_REGEX.search(window))


def _is_non_mobile_tax_prefix(val: str, digits: str, is_landline: bool) -> bool:
    """030 and 031 are enterprise tax code prefixes, never Vietnamese mobile numbers."""
    if is_landline:
        return False
    s = val.strip()
    if s.startswith('('):
        m = re.match(r'^\((?:\+?84|0)(\d+)', s)
        if m:
            inner = m.group(1)
            if s.startswith('(+84'):
                return inner.startswith(('30', '31'))
            return ('0' + inner).startswith(('030', '031'))
    if re.match(r'^(?:\+|00)?84', s) and not s.startswith('0'):
        body_digits = digits[4:] if s.startswith('0084') else digits[2:]
        if body_digits.startswith('0'):
            return body_digits.startswith(('030', '031'))
        return body_digits.startswith(('30', '31'))
    return digits.startswith(('030', '031'))


def _valid_sep_and_groups(group_lens: Tuple[int, ...], norm_seps: List[str], is_landline: bool) -> bool:
    """Apply old-sep flexible rules vs new-sep/comma/newline restricted rules cleanly."""
    expected_len = 11 if is_landline else 10
    if sum(group_lens) != expected_len:
        return False
    if len(group_lens) == 1:
        return True

    # Newline-only 2-group split (keep legacy 0912\n345678 behavior while rejecting multi-line tables)
    if all(x == '\n' for x in norm_seps):
        if len(group_lens) == 2:
            if is_landline:
                return group_lens in ((3, 8), (4, 7))
            return group_lens in ((4, 6), (3, 7), (5, 5))
        return False

    # Comma-only (legacy B3 3-group shapes; reject CSV rows like 0,35,120,45,12)
    if all(x == ',' for x in norm_seps):
        if len(group_lens) == 3:
            if is_landline:
                return group_lens in ((3, 4, 4), (4, 3, 4), (3, 3, 5), (4, 4, 3))
            return group_lens in ((4, 3, 3), (3, 3, 4), (3, 4, 3))
        return False

    # Old separators (' ', '.', '-'), including mixed usage
    if all(x in _OLD_SEPS for x in norm_seps):
        if len(group_lens) == 2:
            if is_landline:
                return group_lens in ((3, 8), (4, 7))
            return group_lens in ((4, 6), (3, 7), (5, 5))
        return all(2 <= g <= 4 for g in group_lens)

    # New uniform separators (/, _, –, —, −, ·, •, *, ~)
    if len(set(norm_seps)) == 1 and norm_seps[0] in _NEW_UNIFORM_SEPS:
        if is_landline:
            return group_lens in ((3, 4, 4), (4, 3, 4), (3, 3, 5), (4, 4, 3))
        return group_lens in ((4, 3, 3), (3, 3, 4), (3, 4, 3), (4, 2, 2, 2))

    return False


def _valid_vn_local_shape(val: str, is_landline: bool = False) -> bool:
    """Validate Vietnamese local & +84/0084/84 shapes separating old separators vs new/comma/newline rules."""
    s = val.strip()
    if s.startswith('(') and not re.match(r'^\(\+?84\)', s):
        m = re.match(r'^\((0\d+)\)(.*)$', s, flags=re.DOTALL)
        if not m:
            return False
        head, rest = m.group(1), m.group(2)
        body_groups, body_seps = _extract_groups_and_seps(rest.lstrip())
        if len(body_seps) != max(0, len(body_groups) - 1):
            return False
        norm_seps = [_normalize_sep(x) for x in body_seps]
        eff_groups = (len(head),) + body_groups
        # If separator immediately followed ')', prepend its normalized space/hyphen when rest starts cleanly
        return _valid_sep_and_groups(eff_groups, norm_seps or [' '], is_landline)

    # Strip leading +84 / (+84) / 0084 / 84 (plus optional (0)) when checking +84 VN shapes
    intl_m = re.match(
        r'^(?:\(\+?84\)|(?:\+|00)?84)[ \t.,_/\-\u2013\u2014\u2212\u00b7\u2022*~]*(?:\(0\)[ \t.,_/\-\u2013\u2014\u2212\u00b7\u2022*~]*)?(.+)$',
        s,
        flags=re.DOTALL,
    )
    if intl_m and not s.startswith('0'):
        body = intl_m.group(1)
        body_groups, seps = _extract_groups_and_seps(body)
        if len(seps) != max(0, len(body_groups) - 1):
            return False
        norm_seps = [_normalize_sep(x) for x in seps]
        if any('\n' in x for x in norm_seps):
            return False
        if not body_groups:
            return False
        if body.startswith('0'):
            return _valid_sep_and_groups(body_groups, norm_seps, is_landline)
        # No explicit 0 after +84 -> virtual '0' adds 1 digit to first group for unified shape check
        eff_groups = (body_groups[0] + 1,) + body_groups[1:]
        return _valid_sep_and_groups(eff_groups, norm_seps, is_landline)

    group_lens, seps = _extract_groups_and_seps(s)
    if len(seps) != max(0, len(group_lens) - 1):
        return False
    norm_seps = [_normalize_sep(x) for x in seps]
    return _valid_sep_and_groups(group_lens, norm_seps, is_landline)


def _valid_clue_phone_shape(val: str) -> bool:
    """Validate 9-digit shape for clue-preceded missing-zero numbers cleanly."""
    group_lens, seps = _extract_groups_and_seps(val.strip())
    if len(seps) != max(0, len(group_lens) - 1):
        return False
    norm_seps = [_normalize_sep(x) for x in seps]
    if any(x == '\n' for x in norm_seps):
        return False
    eff_groups = (group_lens[0] + 1,) + group_lens[1:]
    return _valid_sep_and_groups(eff_groups, norm_seps, is_landline=False)


def _valid_intl_phone_shape(val: str) -> bool:
    """Reject thousand-grouped currency numbers like +12.345.678 or +123.456.789 while allowing real +CC numbers."""
    s = val.strip()
    if THOUSAND_GROUP_REGEX.match(s):
        return False
    if '\n' in s:
        return False
    # Disallow mixed punctuation + spaces if > 4 groups
    group_lens, seps = _extract_groups_and_seps(s.lstrip('+()'))
    if len(group_lens) > 4:
        return False
    return True


def iter_phone_matches(t: str) -> List[Tuple[int, int, str]]:
    """Collect deduplicated, non-overlapping phone match spans (start, end, matched_text) in order."""
    candidates: List[Tuple[int, int, str]] = []

    # 1. Standard mobile & landline patterns
    for rx, is_landline in ((PHONE_MOBILE_REGEX, False), (PHONE_LANDLINE_REGEX, True)):
        for m in rx.finditer(t):
            val = m.group(0)
            digits = re.sub(r'\D', '', val)
            if _has_mst_prefix(t, m.start()):
                continue
            if _is_non_mobile_tax_prefix(val, digits, is_landline):
                continue
            if _is_version_date_token(t, m.start(), digits):
                continue
            if not _valid_vn_local_shape(val, is_landline=is_landline):
                continue
            if _is_toll_free_hotline(digits):
                continue
            if is_money_value(val, m.end(), t):
                continue
            if is_date_overlap(m.start(), m.end(), t):
                continue
            candidates.append((m.start(), m.end(), val))

    # 2. International '+' numbers with country code (9-15 digits, not percentage/money/date/tax-030-031)
    for m in PHONE_INTL_REGEX.finditer(t):
        val = m.group(0)
        digits = re.sub(r'\D', '', val)
        if not (9 <= len(digits) <= 15):
            continue
        if _has_mst_prefix(t, m.start()):
            continue
        if _is_non_mobile_tax_prefix(val, digits, is_landline=False):
            continue
        if not _valid_intl_phone_shape(val):
            continue
        if _is_toll_free_hotline(digits):
            continue
        if t[m.end():m.end() + 5].lstrip().startswith('%'):
            continue
        if is_money_value(val, m.end(), t):
            continue
        if is_date_overlap(m.start(), m.end(), t):
            continue
        candidates.append((m.start(), m.end(), val))

    # 3. 9-digit numbers missing leading 0 with clue word within 20 chars before start
    for m in PHONE_CLUE_CANDIDATE_REGEX.finditer(t):
        val = m.group(1)
        start, end = m.start(1), m.end(1)
        if _has_mst_prefix(t, start):
            continue
        if val.lstrip().startswith(('30', '31')):
            continue
        if not _valid_clue_phone_shape(val):
            continue
        lookback = t[max(0, start - 20):start]
        if not PHONE_CLUE_LOOKBACK_REGEX.search(lookback):
            continue
        if _has_currency_suffix(end, t):
            continue
        if is_date_overlap(start, end, t):
            continue
        candidates.append((start, end, val))

    # 4. Spoken Vietnamese digit words (>= 9 words) ONLY if starting with "không"/"khong" OR preceded by phone clue word
    for m in SPOKEN_PHONE_REGEX.finditer(t):
        matched_words = m.group(0)
        first_word = re.split(r'[\s,.\-\u2013\u2014]+', matched_words.strip())[0].lower()
        if first_word not in ('không', 'khong'):
            lookback = t[max(0, m.start() - 20):m.start()]
            if not PHONE_CLUE_LOOKBACK_REGEX.search(lookback):
                continue
        candidates.append((m.start(), m.end(), matched_words))

    # Sort longest match first at each start position and keep non-overlapping spans
    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    filtered: List[Tuple[int, int, str]] = []
    last_end = -1
    for start, end, val in candidates:
        if start < last_end:
            continue
        filtered.append((start, end, val))
        last_end = end
    return filtered


def find_phones_in_string(t: str) -> List[str]:
    """Tìm số điện thoại di động, bàn, quốc tế, thiếu số 0 có gợi ý và đọc bằng chữ."""
    return [val for _, _, val in iter_phone_matches(t)]


def find_emails_in_string(t: str) -> List[str]:
    """Tìm email khách trong một chuỗi đã chuẩn hoá."""
    emails = []
    for m in EMAIL_REGEX.finditer(t):
        val = m.group(1)
        if is_whitelisted_email(val):
            continue
        if is_excluded_email(val, t):
            continue
        emails.append(val)
    return emails


def find_bank_accounts_in_string(t: str) -> List[str]:
    """Tìm số tài khoản ngân hàng trong một chuỗi đã chuẩn hoá."""
    accounts = []
    for m in BANK_ACCOUNT_REGEX.finditer(t):
        num_str = m.group(2)
        # Bỏ qua nếu là số tiền hoặc ngày tháng
        if is_money_value(num_str, m.end(), t):
            continue
        if is_date_overlap(m.start(), m.end(), t):
            continue
        accounts.append(m.group(0))
    return accounts


def find_phones(text: str) -> List[str]:
    """Tìm tất cả số điện thoại trong chuỗi qua các biến thể."""
    results = set()
    for variant in generate_text_variants(text):
        for p in find_phones_in_string(variant):
            results.add(p)
    return list(results)


def find_emails(text: str) -> List[str]:
    """Tìm tất cả email trong chuỗi qua các biến thể."""
    results = set()
    for variant in generate_text_variants(text):
        for e in find_emails_in_string(variant):
            results.add(e)
    return list(results)


def find_bank_accounts(text: str) -> List[str]:
    """Tìm các số tài khoản ngân hàng qua các biến thể."""
    results = set()
    for variant in generate_text_variants(text):
        for b in find_bank_accounts_in_string(variant):
            results.add(b)
    return list(results)


def scan_pii(text: str) -> Tuple[bool, List[str]]:
    """Quét chuỗi tìm PII qua tất cả các biến thể đã chuẩn hoá.

    Trả về (has_pii, danh_sach_mo_ta_loi).
    """
    reasons = []

    phones = find_phones(text)
    if phones:
        reasons.append(f"phát hiện {len(phones)} số điện thoại")

    emails = find_emails(text)
    if emails:
        reasons.append(f"phát hiện {len(emails)} email khách")

    bank_accs = find_bank_accounts(text)
    if bank_accs:
        reasons.append(f"phát hiện {len(bank_accs)} số tài khoản ngân hàng")

    return (len(reasons) > 0, reasons)


def mask_pii(text: str, names: Optional[List[str]] = None) -> str:
    """Che toàn bộ SĐT, email, STK và tên khách hàng (nếu có danh sách)."""
    # Chuẩn hoá cơ bản NFC để đảm bảo xử lý đồng nhất
    masked = unicodedata.normalize('NFC', text)

    # 1. Che STK có ngữ cảnh trước (chỉ che khi không phải số tiền)
    def _mask_bank(match):
        raw = match.group(0)
        prefix = match.group(1)
        num_str = match.group(2)
        if is_money_value(num_str, match.end(), masked):
            return raw
        return f"{prefix}: [STK-ĐÃ-ẨN]"

    masked = BANK_ACCOUNT_REGEX.sub(_mask_bank, masked)

    # 2. Replace all phones using the exact same span detector as find_phones (never consumes adjacent chars).
    phone_spans = iter_phone_matches(masked)
    if phone_spans:
        parts = []
        cursor = 0
        for start, end, _ in phone_spans:
            parts.append(masked[cursor:start])
            parts.append("[SĐT-ĐÃ-ẨN]")
            cursor = end
        parts.append(masked[cursor:])
        masked = "".join(parts)

    # 3. Che Email (không che whitelist hay file ảnh/css/js/git)
    def _mask_email(match):
        em = match.group(1)
        if is_whitelisted_email(em) or is_excluded_email(em, masked):
            return match.group(0)
        return match.group(0).replace(em, "[EMAIL-ĐÃ-ẨN]")

    masked = EMAIL_REGEX.sub(_mask_email, masked)

    # 5. Che tên thật theo danh sách (nếu có)
    if names:
        sorted_names = sorted([n.strip() for n in names if n.strip()], key=len, reverse=True)
        for i, name in enumerate(sorted_names, 1):
            pattern = re.compile(re.escape(name), re.IGNORECASE)
            masked = pattern.sub(f"[Khách #{i:02d}]", masked)

    return masked
