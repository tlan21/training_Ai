"""AI-40: read digits in Vietnamese ASR labels as the words a speaker says ("53" → "NĂM MƯƠI BA", "1-0" → "MỘT KHÔNG").

CTC labels with digits ("U22", "2-0") cannot align with spoken words, so the model learned to sprinkle digits inside words ("T8M").
Fixed rules (TASKS §AI-40); output is upper case like the training transcripts. Text without digits/°/$ is returned unchanged.
"""
import re
import unicodedata

DIGITS = ('KHÔNG', 'MỘT', 'HAI', 'BA', 'BỐN', 'NĂM', 'SÁU', 'BẢY', 'TÁM', 'CHÍN')
UNITS = ('', 'NGHÌN', 'TRIỆU', 'TỶ')


def _three(h, t, u, full):
    words = [DIGITS[h], 'TRĂM'] if h or full else []
    if t == 0:
        if u:
            words += ['LINH', DIGITS[u]] if words else [DIGITS[u]]
    elif t == 1:
        words += ['MƯỜI'] + ([('LĂM' if u == 5 else DIGITS[u])] if u else [])
    else:
        words += [DIGITS[t], 'MƯƠI'] + ([{1: 'MỐT', 4: 'TƯ', 5: 'LĂM'}.get(u, DIGITS[u])] if u else [])
    return words


def read_number(digits):
    """Cardinal reading of a digit string; leading zero or > 12 digits → digit by digit (phone numbers, codes)."""
    if (len(digits) > 1 and digits[0] == '0') or len(digits) > 12:
        return ' '.join(DIGITS[int(d)] for d in digits)
    n = int(digits)
    if n == 0:
        return DIGITS[0]
    groups = []
    while n:
        n, g = divmod(n, 1000)
        groups.append(g)
    words = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            h, rest = divmod(groups[i], 100)
            words += _three(h, *divmod(rest, 10), full=bool(words)) + ([UNITS[i]] if UNITS[i] else [])
    return ' '.join(words)


def verbalize(text):
    s = unicodedata.normalize('NFC', text)
    if not re.search(r'[\d°²³]', s):
        return text
    s = re.sub(r'\$\s?(\d[\d.,]*)', r'\1 ĐÔ LA', s)
    s = re.sub(r'(\d)\s?%', r'\1 PHẦN TRĂM', s)
    s = s.replace('°', ' ĐỘ ').replace('²', ' VUÔNG ').replace('³', ' KHỐI ')
    s = re.sub(r'\d{1,3}(?:\.\d{3})+(?![\d.,]*\d)|\d{1,3}(?:,\d{3}){2,}', lambda m: re.sub(r'[.,]', '', m.group()), s)
    s = re.sub(r'(\d+)[.,](\d+)', r'\1 PHẨY \2', s)
    s = re.sub(r'(?<=\d)\s*[-–/:]\s*(?=\d)', ' ', s)
    s = re.sub(r'(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])', ' ', s)
    s = re.sub(r'\b(?i:thứ)\s+1\b', 'THỨ NHẤT', s)
    s = re.sub(r'\b(?i:thứ)\s+4\b', 'THỨ TƯ', s)
    s = re.sub(r'\d+', lambda m: f' {read_number(m.group())} ', s)
    return re.sub(r' {2,}', ' ', s).strip()
