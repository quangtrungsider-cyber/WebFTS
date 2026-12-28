"""Từ vựng và chuẩn hoá văn bản cho bộ phân tích tất định (tầng 1).

Chỉ phục vụ huấn lệnh **tiếng Anh** theo thoại vô tuyến ICAO. Thông báo lỗi và
cảnh báo gửi cho kiểm soát viên vẫn là tiếng Việt, nhưng đó là văn bản giải
thích chứ không phải thoại — xem `schema.Issue`.

Tách riêng khỏi `grammar.py` để phần "dữ liệu từ vựng" (bảng chữ cái ICAO, số
đọc rời) không lẫn với phần "luật văn phạm", và để bổ sung từ vựng không phải
sửa bộ phân tích.

Mọi biểu thức chính quy trong `grammar.py` chạy trên văn bản ĐÃ chuẩn hoá:
viết hoa, bỏ dấu câu, số đọc rời đã gộp thành chữ số.
"""

from __future__ import annotations

import re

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
#: được phép đứng một mình. Gồm cả biến thể phát âm hàng không theo Annex 10
#: (niner / tree / fife / fower).
UNAMBIGUOUS_DIGITS: dict[str, str] = {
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
}

#: Từ chỉ chữ số CÓ trùng nghĩa với từ/chữ cái khác ("oh"/"o" vừa là số không
#: vừa là chữ cái O). Chỉ được hiểu là chữ số khi nằm trong một dãy từ-số dài từ
#: 2 trở lên — an toàn hơn là đoán sai số hiệu tàu bay.
AMBIGUOUS_DIGITS: dict[str, str] = {
    "OH": "0",
    "O": "0",
}

_ALL_DIGIT_WORDS: dict[str, str] = {**AMBIGUOUS_DIGITS, **UNAMBIGUOUS_DIGITS}

# ---------------------------------------------------------------------------
# Chuẩn hoá
# ---------------------------------------------------------------------------

_PUNCT_RE = re.compile(r"[,.;:!?\"'()\[\]]+")
_SLASH_RE = re.compile(r"[/\\]+")
_WS_RE = re.compile(r"\s+")

#: Ký tự giữ chỗ cho dấu thập phân, dùng để dấu chấm sống sót qua bước bỏ dấu
#: câu. Chỉ tần số liên lạc cần tới nó ("125.5"); mọi trị số huấn lệnh khác đều
#: là số nguyên.
_DECIMAL_MARK = "\x00"
_DIGIT_DOT_RE = re.compile(r"(?<=\d)\.(?=\d)")
#: "one two five decimal five" -> "125.5". Chỉ đổi khi có chữ số ở CẢ HAI phía,
#: nếu không thì "point" trong một câu bình thường sẽ thành dấu chấm lạc lõng.
_SPOKEN_DOT_RE = re.compile(r"(?<=\d)\s+(?:DECIMAL|POINT)\s+(?=\d)")


def collapse_spoken_digits(tokens: list[str]) -> list[str]:
    """Gộp dãy từ-số đọc rời thành một chuỗi chữ số.

    ['TWO','THREE','FOUR'] -> ['234']
    ['ZERO','NINER','ZERO'] -> ['090']

    Dãy chỉ gồm MỘT từ-số nhập nhằng sẽ được giữ nguyên là chữ (xem
    AMBIGUOUS_DIGITS).
    """
    out: list[str] = []
    i = 0
    n = len(tokens)
    while i < n:
        if tokens[i] in _ALL_DIGIT_WORDS:
            j = i
            while j < n and tokens[j] in _ALL_DIGIT_WORDS:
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


def normalize(text: str) -> str:
    """Chuẩn hoá câu huấn lệnh.

    Các bước: viết hoa → giữ dấu thập phân → bỏ dấu câu → tách từ → gộp số đọc
    rời → khôi phục dấu thập phân.
    """
    folded = (text or "").upper()
    folded = _SLASH_RE.sub(" ", folded)
    folded = _DIGIT_DOT_RE.sub(_DECIMAL_MARK, folded)
    folded = _PUNCT_RE.sub(" ", folded)
    folded = folded.replace("-", " ")
    tokens = [t for t in _WS_RE.split(folded) if t]
    joined = " ".join(collapse_spoken_digits(tokens))
    return _SPOKEN_DOT_RE.sub(".", joined).replace(_DECIMAL_MARK, ".")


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


#: Cách đọc từng chữ số theo Annex 10, dùng cho câu readback
#: ('234' -> 'two three four').
_DIGIT_WORDS: dict[str, str] = {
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


def digits_to_words(digits: str) -> str:
    """Đọc rời từng chữ số cho câu readback ('234' -> 'two three four')."""
    return " ".join(_DIGIT_WORDS.get(ch, ch) for ch in digits)
