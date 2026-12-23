"""Từ vựng và chuẩn hoá văn bản cho bộ phân tích tất định (tầng 1).

Tách riêng khỏi `grammar.py` để phần "dữ liệu từ vựng" (bảng chữ cái ICAO, số
đọc rời, từ khoá động từ tiếng Việt/tiếng Anh) không lẫn với phần "luật văn
phạm", và để bổ sung từ vựng không phải sửa bộ phân tích.

Mọi biểu thức chính quy trong `grammar.py` chạy trên văn bản ĐÃ chuẩn hoá:
viết hoa, bỏ dấu tiếng Việt, bỏ dấu câu, số đọc rời đã gộp thành chữ số.
"""

from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------------------
# Bảng chữ cái đánh vần ICAO (Annex 10 Vol II) — dùng khi số hiệu được đọc rời
# ---------------------------------------------------------------------------

ICAO_ALPHABET: dict[str, str] = {
    "ALFA": "A",
    "ALPHA": "A",
    "BRAVO": "B",
    "CHARLIE": "C",
    "DELTA": "D",
    "ECHO": "E",
    "FOXTROT": "F",
    "GOLF": "G",
    "HOTEL": "H",
    "INDIA": "I",
    "JULIETT": "J",
    "JULIET": "J",
    "KILO": "K",
    "LIMA": "L",
    "MIKE": "M",
    "NOVEMBER": "N",
    "OSCAR": "O",
    "PAPA": "P",
    "QUEBEC": "Q",
    "ROMEO": "R",
    "SIERRA": "S",
    "TANGO": "T",
    "UNIFORM": "U",
    "VICTOR": "V",
    "WHISKEY": "W",
    "WHISKY": "W",
    "XRAY": "X",
    "YANKEE": "Y",
    "ZULU": "Z",
}

# ---------------------------------------------------------------------------
# Số đọc rời
# ---------------------------------------------------------------------------

#: Từ chỉ chữ số KHÔNG trùng nghĩa với từ khác trong ngữ cảnh huấn lệnh —
#: được phép đứng một mình.
UNAMBIGUOUS_DIGITS: dict[str, str] = {
    # tiếng Anh (gồm cả biến thể phát âm hàng không: niner / tree / fife)
    "ZERO": "0",
    "ONE": "1",
    "TWO": "2",
    "THREE": "3",
    "TREE": "3",
    "FOUR": "4",
    "FOWER": "4",
    "FIVE": "5",
    "FIFE": "5",
    "SIX": "6",
    "SEVEN": "7",
    "EIGHT": "8",
    "NINE": "9",
    "NINER": "9",
    # tiếng Việt (đã bỏ dấu)
    "KHONG": "0",
    "MOT": "1",
    "HAI": "2",
    "CHIN": "9",
    "TAM": "8",
    "SAU": "6",
}

#: Từ chỉ chữ số CÓ trùng nghĩa với từ khác ("bay" = fly, "năm" = year,
#: "tư/từ" = from, "ba" = cũng là tên gọi khác...). Chỉ được hiểu là chữ số khi
#: nằm trong một dãy từ-số dài từ 2 trở lên. Đây là lý do `collapse_spoken_digits`
#: yêu cầu dãy >= 2 từ: an toàn hơn là đoán sai số hiệu tàu bay.
AMBIGUOUS_DIGITS: dict[str, str] = {
    "BA": "3",
    "BON": "4",
    "TU": "4",
    "NAM": "5",
    "LAM": "5",
    "BAY": "7",
    "OH": "0",
    "O": "0",
}

_ALL_DIGIT_WORDS: dict[str, str] = {**AMBIGUOUS_DIGITS, **UNAMBIGUOUS_DIGITS}

#: Cặp từ ghép trong đó một "từ-số" thật ra là một phần của thuật ngữ, không
#: phải chữ số: "mực BAY" (flight level, không phải số 7), "HAI lý" (hải lý,
#: không phải số 2). Thiếu bảng này thì "mực bay chín không" bị đọc thành 790.
_GLUE_AFTER: frozenset[tuple[str, str]] = frozenset({("MUC", "BAY")})
_GLUE_BEFORE: frozenset[tuple[str, str]] = frozenset({("HAI", "LY")})


def _is_digit_word(tokens: list[str], i: int) -> bool:
    """Token thứ i có được hiểu là chữ số đọc rời hay không (xét ngữ cảnh)."""
    word = tokens[i]
    if word not in _ALL_DIGIT_WORDS:
        return False
    if i > 0 and (tokens[i - 1], word) in _GLUE_AFTER:
        return False
    if i + 1 < len(tokens) and (word, tokens[i + 1]) in _GLUE_BEFORE:
        return False
    return True

# ---------------------------------------------------------------------------
# Từ khoá nhận diện ngôn ngữ (dạng đã bỏ dấu)
# ---------------------------------------------------------------------------

VI_MARKERS: tuple[str, ...] = (
    "HUONG",
    "MUC BAY",
    "TOC DO",
    "GIAM TOC",
    "TANG TOC",
    "RE TRAI",
    "RE PHAI",
    "BAY THANG",
    "TRUC CHI",
    "DI THANG",
    "HA XUONG",
    "LEN MUC",
    "DUY TRI",
    "GIU MUC",
    "HAI LY",
)

# ---------------------------------------------------------------------------
# Chuẩn hoá
# ---------------------------------------------------------------------------

_PUNCT_RE = re.compile(r"[,.;:!?\"'()\[\]]+")
_SLASH_RE = re.compile(r"[/\\]+")
_WS_RE = re.compile(r"\s+")


def strip_diacritics(text: str) -> str:
    """Bỏ dấu tiếng Việt, giữ nguyên chữ cái Latin.

    'rẽ trái hướng' -> 're trai huong'. Nhờ vậy bộ phân tích chấp nhận cả câu
    gõ có dấu lẫn không dấu mà không cần hai bộ mẫu.
    """
    text = text.replace("Đ", "D").replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def detect_language(folded_upper: str) -> str:
    """'vi' nếu thấy từ khoá tiếng Việt, ngược lại 'en'."""
    return "vi" if any(m in folded_upper for m in VI_MARKERS) else "en"


def collapse_spoken_digits(tokens: list[str]) -> list[str]:
    """Gộp dãy từ-số đọc rời thành một chuỗi chữ số.

    ['TWO','THREE','FOUR'] -> ['234']
    ['KHONG','CHIN','KHONG'] -> ['090']

    Dãy chỉ gồm MỘT từ-số nhập nhằng sẽ được giữ nguyên là chữ (xem
    AMBIGUOUS_DIGITS), vì 'BAY HUONG 180' phải đọc là "bay hướng 180" chứ
    không phải "7 hướng 180".
    """
    out: list[str] = []
    i = 0
    n = len(tokens)
    while i < n:
        if _is_digit_word(tokens, i):
            j = i
            while j < n and _is_digit_word(tokens, j):
                j += 1
            run = tokens[i:j]
            if len(run) >= 2 or run[0] in UNAMBIGUOUS_DIGITS:
                out.append("".join(_ALL_DIGIT_WORDS[t] for t in run))
            else:
                out.extend(run)
            i = j
        else:
            out.append(tokens[i])
            i += 1
    return out


def normalize(text: str) -> tuple[str, str]:
    """Chuẩn hoá câu nói, trả về (văn bản đã chuẩn hoá, mã ngôn ngữ).

    Các bước: bỏ dấu → viết hoa → bỏ dấu câu → tách từ → gộp số đọc rời.
    """
    folded = strip_diacritics(text).upper()
    language = detect_language(folded)
    folded = _SLASH_RE.sub(" ", folded)
    folded = _PUNCT_RE.sub(" ", folded)
    folded = folded.replace("-", " ")
    tokens = [t for t in _WS_RE.split(folded) if t]
    tokens = collapse_spoken_digits(tokens)
    return " ".join(tokens), language


def spell_letters(tokens: list[str]) -> str | None:
    """Đọc một dãy từ bảng chữ cái ICAO thành chuỗi chữ cái.

    Trả về None nếu có bất kỳ từ nào không nằm trong bảng.
    """
    letters = []
    for tok in tokens:
        letter = ICAO_ALPHABET.get(tok)
        if letter is None:
            return None
        letters.append(letter)
    return "".join(letters) if letters else None


def digits_to_words(digits: str, language: str = "en") -> str:
    """Đọc rời từng chữ số cho câu readback ('234' -> 'two three four')."""
    table = _EN_DIGIT_WORDS if language == "en" else _VI_DIGIT_WORDS
    return " ".join(table.get(ch, ch) for ch in digits)


_EN_DIGIT_WORDS = {
    "0": "zero",
    "1": "one",
    "2": "two",
    "3": "three",
    "4": "four",
    "5": "five",
    "6": "six",
    "7": "seven",
    "8": "eight",
    "9": "niner",
}

_VI_DIGIT_WORDS = {
    "0": "không",
    "1": "một",
    "2": "hai",
    "3": "ba",
    "4": "bốn",
    "5": "năm",
    "6": "sáu",
    "7": "bảy",
    "8": "tám",
    "9": "chín",
}
