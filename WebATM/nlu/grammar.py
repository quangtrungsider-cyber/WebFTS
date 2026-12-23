"""Tầng 1 — bộ phân tích huấn lệnh TẤT ĐỊNH (không gọi LLM).

Ngữ pháp huấn lệnh ICAO rất hẹp và đều, nên phần lớn câu thật có thể xử lý
bằng biểu thức chính quy: độ chính xác 100% trên các mẫu đã phủ, độ trễ ~0,
và quan trọng nhất là KHÔNG có chuyện cùng một câu cho ra hai kết quả khác
nhau ở hai lần gọi. Tầng 2 (LLM) chỉ nhận phần dư mà tầng này không khớp.

Bộ phân tích chạy trên văn bản đã chuẩn hoá bởi `lexicon.normalize()` nên một
bộ mẫu phục vụ được cả câu có dấu lẫn không dấu, và cả số đọc rời
("two three four" / "không chín không") lẫn số viết thẳng.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .lexicon import ICAO_ALPHABET, normalize, spell_letters
from .schema import Intent, Issue, Language, Source, Verb, error

# ---------------------------------------------------------------------------
# Số hiệu tàu bay
# ---------------------------------------------------------------------------

#: Cụm 2-3 chữ cái KHÔNG bao giờ là tiền tố hãng bay trong ngữ cảnh huấn lệnh.
#: Đây chỉ là hàng rào thứ hai: hàng rào chính là việc `parse()` cắt bỏ các đoạn
#: đã khớp mẫu động từ TRƯỚC khi dò số hiệu, nên "TOC 250" hay "BAY 090" không
#: còn cơ hội bị đọc nhầm thành số hiệu tàu bay.
_NOT_AIRLINE_PREFIX: frozenset[str] = frozenset(
    {
        "FL", "FT", "KT", "KTS", "NM", "KM", "UTC", "FPM",
        "TO", "AT", "ON", "IN", "BY", "OF", "AND", "THE",
        "VE", "TOI", "DEN", "VA", "QUA", "LEN", "RA", "VAO", "BO",
        "HDG", "ALT", "SPD", "DCT", "SPT",
        "TOC", "DO", "BAY", "LY", "GIO", "MUC", "HA", "RE", "VS",
    }
)

_CALLSIGN_RE = re.compile(r"\b([A-Z]{2,3})\s?(\d{2,4}[A-Z]?)\b")


@dataclass(frozen=True)
class _Span:
    start: int
    end: int


def _find_written_callsigns(text: str) -> list[tuple[str, _Span]]:
    """Số hiệu viết thẳng: VJC890, HVN 307, QTR970A."""
    found: list[tuple[str, _Span]] = []
    for m in _CALLSIGN_RE.finditer(text):
        prefix = m.group(1)
        if prefix in _NOT_AIRLINE_PREFIX:
            continue
        found.append((prefix + m.group(2), _Span(m.start(), m.end())))
    return found


def _find_spoken_callsigns(text: str) -> list[tuple[str, _Span]]:
    """Số hiệu đọc theo bảng chữ cái ICAO: 'victor juliett charlie 890'.

    Chữ số đã được `lexicon.collapse_spoken_digits` gộp sẵn thành một token,
    nên ở đây chỉ còn việc ghép dãy chữ cái ICAO với token chữ số liền sau.
    """
    found: list[tuple[str, _Span]] = []
    tokens = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    i = 0
    while i < len(tokens):
        if tokens[i][0] not in ICAO_ALPHABET:
            i += 1
            continue
        j = i
        while j < len(tokens) and tokens[j][0] in ICAO_ALPHABET:
            j += 1
        letters = spell_letters([t[0] for t in tokens[i:j]])
        if letters and 2 <= len(letters) <= 3 and j < len(tokens):
            digits = tokens[j][0]
            if re.fullmatch(r"\d{2,4}[A-Z]?", digits):
                found.append((letters + digits, _Span(tokens[i][1], tokens[j][2])))
                i = j + 1
                continue
        i = j
    return found


def extract_callsigns(text: str) -> list[tuple[str, _Span]]:
    """Tất cả số hiệu tìm được, theo thứ tự xuất hiện."""
    found = _find_written_callsigns(text) + _find_spoken_callsigns(text)
    return sorted(found, key=lambda item: item[1].start)


# ---------------------------------------------------------------------------
# Mẫu động từ
# ---------------------------------------------------------------------------

_TURN = {"LEFT": "left", "TRAI": "left", "RIGHT": "right", "PHAI": "right"}
_VERTICAL = {
    "DESCEND": "descend",
    "DESCENT": "descend",
    "HA": "descend",
    "HA XUONG": "descend",
    "GIAM DO CAO": "descend",
    "CLIMB": "climb",
    "LEN": "climb",
    "TANG": "climb",
    "MAINTAIN": "maintain",
    "GIU": "maintain",
    "DUY TRI": "maintain",
}
_ADJUST = {
    "REDUCE": "reduce",
    "GIAM": "reduce",
    "INCREASE": "increase",
    "TANG": "increase",
    "MAINTAIN": "maintain",
    "ADJUST": "maintain",
    "GIU": "maintain",
    "DUY TRI": "maintain",
}


def _norm_key(value: str | None) -> str | None:
    return re.sub(r"\s+", " ", value).strip() if value else None


def _hdg_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "heading_deg": int(m.group("val")),
        "turn": _TURN.get(_norm_key(m.groupdict().get("turn")) or ""),
    }


def _alt_fl_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "flight_level": int(m.group("fl")),
        "altitude_ft": None,
        "vertical": _VERTICAL.get(_norm_key(m.groupdict().get("vert")) or ""),
    }


def _alt_ft_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "flight_level": None,
        "altitude_ft": int(m.group("ft")),
        "vertical": _VERTICAL.get(_norm_key(m.groupdict().get("vert")) or ""),
    }


def _spd_params(m: re.Match[str]) -> dict[str, Any]:
    return {
        "speed_kt": int(m.group("val")),
        "adjust": _ADJUST.get(_norm_key(m.groupdict().get("adj")) or ""),
    }


def _dct_params(m: re.Match[str]) -> dict[str, Any]:
    return {"fix": m.group("fix")}


#: (verb, mẫu, hàm dựng tham số). Thứ tự có ý nghĩa: mẫu đặc trưng hơn đứng
#: trước để không bị mẫu tổng quát nuốt mất.
_PATTERNS: tuple[tuple[Verb, re.Pattern[str], Any], ...] = (
    # --- HDG -------------------------------------------------------------
    (
        Verb.HDG,
        re.compile(
            r"\b(?:TURN\s+)?(?:(?P<turn>LEFT|RIGHT)\s+)?(?:TURN\s+)?(?:FLY\s+)?"
            r"(?:HEADING|HDG)\s+(?P<val>\d{1,3})\b"
        ),
        _hdg_params,
    ),
    (
        Verb.HDG,
        re.compile(
            r"\b(?:RE|QUAY|CHUYEN|VONG)?\s*(?:(?P<turn>TRAI|PHAI)\s+)?(?:BAY\s+)?"
            r"HUONG\s+(?P<val>\d{1,3})\b"
        ),
        _hdg_params,
    ),
    # --- ALT --------------------------------------------------------------
    (
        Verb.ALT,
        re.compile(
            r"\b(?:(?P<vert>DESCEND|DESCENT|CLIMB|MAINTAIN)\s+)?"
            r"(?:AND\s+MAINTAIN\s+)?(?:TO\s+)?"
            r"(?:FLIGHT\s+LEVEL|FLIGHTLEVEL|FL)\s*(?P<fl>\d{2,3})\b"
        ),
        _alt_fl_params,
    ),
    (
        Verb.ALT,
        re.compile(
            r"\b(?:(?P<vert>HA\s+XUONG|GIAM\s+DO\s+CAO|HA|LEN|TANG|GIU|DUY\s+TRI)\s+)?"
            r"(?:TOI\s+|DEN\s+)?(?:MUC\s+BAY|FL)\s*(?P<fl>\d{2,3})\b"
        ),
        _alt_fl_params,
    ),
    (
        Verb.ALT,
        re.compile(
            r"\b(?P<vert>DESCEND|DESCENT|CLIMB|MAINTAIN)\s+(?:AND\s+MAINTAIN\s+)?"
            r"(?:TO\s+)?(?P<ft>\d{3,5})\s*(?:FEET|FT)\b"
        ),
        _alt_ft_params,
    ),
    (
        Verb.ALT,
        re.compile(
            r"\b(?P<vert>HA\s+XUONG|HA|LEN|TANG|GIU|DUY\s+TRI)\s+(?:TOI\s+|DEN\s+)?"
            r"(?P<ft>\d{3,5})\s*(?:BO|FEET|FT)\b"
        ),
        _alt_ft_params,
    ),
    # --- SPD --------------------------------------------------------------
    (
        Verb.SPD,
        re.compile(
            r"\b(?:(?P<adj>REDUCE|INCREASE|MAINTAIN|ADJUST)\s+)?SPEED\s+(?:TO\s+)?"
            r"(?P<val>\d{2,3})\s*(?:KNOTS|KNOT|KTS|KT)?\b"
        ),
        _spd_params,
    ),
    (
        Verb.SPD,
        re.compile(
            r"\b(?P<adj>REDUCE|INCREASE)\s+(?:SPEED\s+)?(?:TO\s+)?"
            r"(?P<val>\d{2,3})\s*(?:KNOTS|KNOT|KTS|KT)\b"
        ),
        _spd_params,
    ),
    (
        Verb.SPD,
        re.compile(
            r"\b(?:(?P<adj>GIAM|TANG|GIU|DUY\s+TRI)\s+)?TOC\s*DO\s+"
            r"(?:TOI\s+|VE\s+|XUONG\s+|LEN\s+)?(?P<val>\d{2,3})\b"
        ),
        _spd_params,
    ),
    (
        Verb.SPD,
        re.compile(
            r"\b(?P<adj>GIAM|TANG)\s+TOC\s+(?:VE\s+|XUONG\s+)?(?P<val>\d{2,3})\b"
        ),
        _spd_params,
    ),
    # --- DCT --------------------------------------------------------------
    (
        Verb.DCT,
        re.compile(
            r"\b(?:PROCEED\s+|CLEARED\s+|ROUTE\s+)?DIRECT(?:\s+TO)?\s+"
            r"(?P<fix>[A-Z][A-Z0-9]{1,5})\b"
        ),
        _dct_params,
    ),
    (
        Verb.DCT,
        re.compile(
            r"\b(?:BAY\s+THANG|DI\s+THANG|THANG\s+DEN|THANG\s+TOI|TRUC\s+CHI|"
            r"BAY\s+TRUC\s+TIEP)(?:\s+(?:TOI|DEN|VE|VAO))?\s+"
            r"(?P<fix>[A-Z][A-Z0-9]{1,5})\b"
        ),
        _dct_params,
    ),
)

#: Từ khoá "trần" — có mặt nghĩa là người dùng ĐỊNH ra lệnh đó nhưng thiếu trị
#: số. Dùng để trả về "mơ hồ / thiếu giá trị" thay vì đẩy sang LLM đoán mò.
_BARE_KEYWORDS: tuple[tuple[Verb, re.Pattern[str]], ...] = (
    (Verb.HDG, re.compile(r"\b(?:HEADING|HDG|HUONG)\b")),
    (
        Verb.ALT,
        re.compile(
            r"\b(?:FLIGHT\s+LEVEL|FL|MUC\s+BAY|DESCEND|DESCENT|CLIMB|HA\s+XUONG)\b"
        ),
    ),
    (Verb.SPD, re.compile(r"\b(?:SPEED|TOC\s*DO|GIAM\s+TOC|TANG\s+TOC)\b")),
    (Verb.DCT, re.compile(r"\b(?:DIRECT|TRUC\s+CHI|BAY\s+THANG|DI\s+THANG)\b")),
)


# ---------------------------------------------------------------------------
# Kết quả
# ---------------------------------------------------------------------------


@dataclass
class GrammarResult:
    """Kết quả tầng 1.

    - `intents` rỗng và `issues` rỗng  → không khớp gì, chuyển sang tầng 2.
    - `intents` rỗng và có `issues`    → hiểu một phần nhưng mơ hồ, KHÔNG
      chuyển sang tầng 2 (đẩy sang LLM lúc này chỉ tạo cơ hội đoán sai).
    """

    intents: list[Intent] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    language: Language = Language.EN
    normalized: str = ""

    @property
    def matched(self) -> bool:
        return bool(self.intents) or bool(self.issues)


def _mask(text: str, spans: list[_Span]) -> str:
    """Xoá các đoạn số hiệu khỏi câu (thay bằng khoảng trắng) để mẫu động từ
    không nhận nhầm chữ số của số hiệu thành trị số lệnh."""
    chars = list(text)
    for span in spans:
        for i in range(span.start, min(span.end, len(chars))):
            chars[i] = " "
    return "".join(chars)


def _collect_matches(text: str) -> list[tuple[Verb, _Span, dict[str, Any]]]:
    """Mọi khớp động từ, đã loại các khớp chồng lấn (giữ khớp dài hơn)."""
    raw: list[tuple[Verb, _Span, dict[str, Any]]] = []
    for verb, pattern, build in _PATTERNS:
        for m in pattern.finditer(text):
            try:
                params = build(m)
            except (ValueError, KeyError):
                continue
            raw.append((verb, _Span(m.start(), m.end()), params))

    raw.sort(key=lambda item: (item[1].start, -(item[1].end - item[1].start)))
    kept: list[tuple[Verb, _Span, dict[str, Any]]] = []
    for item in raw:
        if any(
            item[1].start < k[1].end and k[1].start < item[1].end for k in kept
        ):
            continue
        kept.append(item)
    return kept


def parse(text: str) -> GrammarResult:
    """Phân tích tất định một câu huấn lệnh.

    Không bao giờ ném ngoại lệ ra ngoài: mọi trường hợp không hiểu được đều
    trả về qua `GrammarResult`.
    """
    normalized, lang_code = normalize(text or "")
    language = Language(lang_code)
    result = GrammarResult(language=language, normalized=normalized)
    if not normalized:
        return result

    # Thứ tự quan trọng: khớp mẫu động từ TRƯỚC, rồi mới dò số hiệu trên phần
    # còn lại. Làm ngược lại thì "giảm tốc độ 180" sẽ bị cắt mất vì "DO 180"
    # trông y hệt một số hiệu tàu bay.
    matches = _collect_matches(normalized)
    body = _mask(normalized, [span for _, span, _ in matches])
    callsigns = extract_callsigns(body)
    remainder = _mask(body, [span for _, span in callsigns])

    # Thiếu trị số: có từ khoá nhưng không có mẫu đầy đủ nào cho động từ đó.
    matched_verbs = {verb for verb, _, _ in matches}
    for verb, pattern in _BARE_KEYWORDS:
        if verb not in matched_verbs and pattern.search(remainder):
            result.issues.append(
                error(
                    "missing_value",
                    f"Nhận ra ý định lệnh {verb.value} nhưng thiếu trị số"
                    f" (hướng/mực bay/tốc độ/điểm). Xin nhắc lại đầy đủ.",
                    field=verb.value,
                )
            )
    if result.issues:
        return result

    if not matches:
        return result  # không khớp gì -> để tầng 2 thử

    unique_callsigns = sorted({cs for cs, _ in callsigns})
    if not unique_callsigns:
        result.issues.append(
            error(
                "missing_callsign",
                "Không xác định được số hiệu tàu bay trong câu huấn lệnh.",
                field="callsign",
            )
        )
        return result
    if len(unique_callsigns) > 1:
        result.issues.append(
            error(
                "multiple_callsigns",
                "Câu có nhiều số hiệu tàu bay ("
                + ", ".join(unique_callsigns)
                + "); nguyên mẫu chỉ nhận một tàu bay mỗi lần.",
                field="callsign",
            )
        )
        return result

    callsign = unique_callsigns[0]

    # Cùng một động từ mà hai trị số khác nhau -> mơ hồ, không tự chọn hộ.
    by_verb: dict[Verb, list[dict[str, Any]]] = {}
    for verb, _, params in matches:
        by_verb.setdefault(verb, []).append(params)
    for verb, param_list in by_verb.items():
        distinct = {tuple(sorted(p.items(), key=lambda kv: kv[0])) for p in param_list}
        if len(distinct) > 1:
            result.issues.append(
                error(
                    "conflicting_values",
                    f"Lệnh {verb.value} xuất hiện nhiều lần với trị số khác nhau"
                    f" trong cùng một câu.",
                    field=verb.value,
                )
            )
    if result.issues:
        return result

    seen: set[Verb] = set()
    for verb, _, params in matches:
        if verb in seen:
            continue
        seen.add(verb)
        result.intents.append(
            Intent(
                verb=verb,
                callsign=callsign,
                params=params,
                raw_text=text,
                language=language,
                source=Source.GRAMMAR,
                confidence=1.0,
            )
        )
    return result
