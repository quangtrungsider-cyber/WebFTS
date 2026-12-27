"""Tầng 1 — bộ phân tích huấn lệnh TẤT ĐỊNH (không gọi LLM).

Ngữ pháp huấn lệnh ICAO rất hẹp và đều, nên phần lớn câu thật có thể xử lý
bằng biểu thức chính quy: độ chính xác 100% trên các mẫu đã phủ, độ trễ ~0,
và quan trọng nhất là KHÔNG có chuyện cùng một câu cho ra hai kết quả khác
nhau ở hai lần gọi. Tầng 2 (LLM) chỉ nhận phần dư mà tầng này không khớp.

Chỉ phục vụ huấn lệnh **tiếng Anh** theo thoại vô tuyến ICAO: thoại ATC dùng
tiếng Anh theo quy định, nên giữ thêm ngữ pháp tiếng Việt chỉ làm bộ phân tích
phức tạp mà không dùng tới. Thông báo lỗi trả về cho kiểm soát viên vẫn là
tiếng Việt — đó là văn bản giải thích, không phải thoại.

Bộ phân tích chạy trên văn bản đã chuẩn hoá bởi `lexicon.normalize()` nên một
bộ mẫu phục vụ được cả số đọc rời ("two three four") lẫn số viết thẳng. Bảng mẫu
nằm riêng ở `patterns.py`; tệp này chỉ lo phần lắp ráp:

* dò số hiệu tàu bay trên phần văn bản CÒN LẠI sau khi che các đoạn đã khớp,
* gộp nhiều mệnh đề của cùng một tàu bay thành nhiều ý định,
* gộp "mực bay + tốc độ lên/xuống" thành MỘT lệnh ALT,
* gắn mệnh đề điều kiện "sau khi qua X" vào đúng những mệnh đề đứng SAU nó,
* chặn hai cách nói triệt tiêu lẫn nhau trong cùng một câu,
* nhận ra huấn lệnh engine KHÔNG hỗ trợ (vòng chờ) để từ chối kèm lý do.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .lexicon import ICAO_ALPHABET, normalize, spell_letters
from .patterns import BARE_KEYWORDS, CONDITION_RE, HOLDING_RE, PATTERNS
from .schema import Intent, Issue, Source, Verb, error

# ---------------------------------------------------------------------------
# Số hiệu tàu bay
# ---------------------------------------------------------------------------

#: Cụm 2-3 chữ cái KHÔNG bao giờ là tiền tố hãng bay trong ngữ cảnh huấn lệnh.
#: Đây chỉ là hàng rào thứ hai: hàng rào chính là việc `parse()` cắt bỏ các đoạn
#: đã khớp mẫu động từ TRƯỚC khi dò số hiệu, nên "TO 180" hay "FL 090" không
#: còn cơ hội bị đọc nhầm thành số hiệu tàu bay.
_NOT_AIRLINE_PREFIX: frozenset[str] = frozenset(
    {
        "FL", "FT", "KT", "KTS", "NM", "KM", "UTC", "FPM",
        "TO", "AT", "ON", "IN", "BY", "OF", "AND", "THE",
        "HDG", "ALT", "SPD", "DCT", "VS", "COM",
        # Nhóm huấn lệnh tại sân sinh ra những cụm trông y hệt số hiệu tàu bay:
        # "RWY35R" tách ra là tiền tố RWY + "35R", "CAT I" thành CAT + số. Hàng
        # rào chính vẫn là việc mẫu động từ được che trước khi dò số hiệu; đây là
        # hàng rào thứ hai cho những câu mà mẫu không khớp trọn vẹn.
        "RWY", "RUNWAY", "CAT", "TWY", "TAXIWAY", "QNH", "SQ", "DME",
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
# Kết quả
# ---------------------------------------------------------------------------


@dataclass
class GrammarResult:
    """Kết quả tầng 1.

    - `intents` rỗng và `issues`/`unsupported` rỗng → không khớp gì, chuyển sang
      tầng 2.
    - `intents` rỗng và có `issues` → hiểu một phần nhưng mơ hồ, KHÔNG chuyển
      sang tầng 2 (đẩy sang LLM lúc này chỉ tạo cơ hội đoán sai).
    - `unsupported` khác rỗng → hiểu RÕ nhưng engine không làm được. Khác hẳn
      "mơ hồ": người dùng nói đúng chuẩn, nhắc lại cũng không giúp gì, nên phải
      trả về trạng thái "bị từ chối" kèm lý do chứ không phải "nói lại đi".
    """

    intents: list[Intent] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    unsupported: list[Issue] = field(default_factory=list)
    normalized: str = ""

    @property
    def matched(self) -> bool:
        return bool(self.intents) or bool(self.issues) or bool(self.unsupported)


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
    for verb, pattern, build in PATTERNS:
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


# ---------------------------------------------------------------------------
# Vòng chờ — engine không hỗ trợ
# ---------------------------------------------------------------------------

#: Lý do từ chối vòng chờ, kèm SỐ ĐO (xem `tests/test_nlu_headless.py`).
HOLDING_REJECTION = (
    "Engine Vatm-Engine KHÔNG có huấn lệnh vòng chờ. Lệnh `HOLD` của engine là"
    " lệnh TẠM DỪNG MÔ PHỎNG, không phải vòng chờ: đo headless cho thấy `HOLD`"
    " trần đưa mô phỏng từ trạng thái OP sang HOLD và thời gian mô phỏng đứng"
    " yên ở 12,45 s suốt 200 bước — phát nhầm là cả buồng tập đóng băng. Còn"
    " `HOLD <tàu bay> <điểm> LEFT` thì bị từ chối vì thừa tham số: mô phỏng vẫn"
    " chạy nhưng tàu bay KHÔNG vào vòng chờ nào cả. Vòng chờ racetrack phải dựng"
    " bằng chuỗi HDG/DIRECT theo thời gian (xem"
    " `FTS Server/bluesky/plugins/webfts_atc/holding_pattern.py`), tức là một bộ"
    " điều khiển vòng kín chạy liên tục — không thể là một huấn lệnh đơn lẻ mà"
    " kiểm soát viên xác nhận một lần."
)


def _reject_holding(match: re.Match[str], result: GrammarResult) -> None:
    fix = match.groupdict().get("fix")
    where = f" tại {fix}" if fix else ""
    result.unsupported.append(
        error(
            "holding_not_supported",
            f"Nhận ra huấn lệnh vào vòng chờ{where}. {HOLDING_REJECTION}",
            field="holding",
        )
    )


# ---------------------------------------------------------------------------
# Gộp mệnh đề
# ---------------------------------------------------------------------------


def _merge_rate_into_altitude(
    matches: list[tuple[Verb, _Span, dict[str, Any]]],
) -> list[tuple[Verb, _Span, dict[str, Any]]]:
    """"descend FL200 rate of descent 1500" → MỘT lệnh `ALT cs FL200 1500`.

    Vì sao phải gộp chứ không phát hai lệnh ALT rồi VS: engine nhận tốc độ
    lên/xuống như tham số thứ ba của chính lệnh `ALT` (`ALT acid alt [vspd]`,
    xem `autopilot.py::selaltcmd`). Gộp lại thì chỉ có một lệnh phải xác nhận,
    và quan trọng hơn là không còn phụ thuộc vào THỨ TỰ gửi: `VS` phát trước
    `ALT` sẽ bị chính `ALT` xoá mất (nhánh `oppositevs`).
    """
    alts = [m for m in matches if m[0] is Verb.ALT]
    rates = [m for m in matches if m[0] is Verb.VS]
    if len(alts) != 1 or len(rates) != 1:
        return matches
    alt_verb, alt_span, alt_params = alts[0]
    rate_params = rates[0][2]
    direction = rate_params.get("direction")
    vertical = alt_params.get("vertical")
    # "climb FL350 rate of descent 1500" là câu tự mâu thuẫn — để nguyên hai
    # mệnh đề, lớp kiểm chứng sẽ từ chối với lý do rõ ràng.
    if direction and vertical and direction != vertical:
        return matches
    merged = dict(alt_params)
    merged["vertical_speed_fpm"] = rate_params["vertical_speed_fpm"]
    return [
        (alt_verb, alt_span, merged) if item[0] is Verb.ALT else item
        for item in matches
        if item[0] is not Verb.VS
    ]


def _attach_condition(
    matches: list[tuple[Verb, _Span, dict[str, Any]]],
    conditions: list[re.Match[str]],
) -> Issue | None:
    """Gắn `at_fix` cho những mệnh đề đứng SAU mệnh đề điều kiện.

    So vị trí chứ không gắn cho tất cả: "descend FL200 after passing DOVIN speed
    250" chỉ trì hoãn phần tốc độ, còn độ cao có hiệu lực ngay. Gắn bừa cho cả
    câu là đổi nghĩa huấn lệnh.
    """
    if not conditions:
        return None
    if len(conditions) > 1:
        return error(
            "multiple_conditions",
            "Câu có nhiều mệnh đề điều kiện ("
            + ", ".join(m.group("fix") for m in conditions)
            + "); nguyên mẫu chỉ nhận một điều kiện mỗi lần.",
            field="at_fix",
        )
    cond = conditions[0]
    governed = [m for m in matches if m[1].start >= cond.end()]
    if not governed:
        return error(
            "condition_without_clause",
            f"Có mệnh đề điều kiện 'sau khi qua {cond.group('fix')}' nhưng không"
            f" có huấn lệnh nào đứng sau nó để trì hoãn.",
            field="at_fix",
        )
    for _verb, _span, params in governed:
        params["at_fix"] = cond.group("fix")
    return None


#: Hai cách nói triệt tiêu lẫn nhau trong cùng một câu. Cơ sở là SỐ ĐO chứ không
#: phải suy luận: `HDG` đặt `swlnav = False` còn `DIRECT` đặt `swlnav = True`
#: (`route.py` dòng 1134), nên lệnh nào gửi sau sẽ xoá hiệu lực lệnh kia —
#: thứ tự gửi quyết định kết quả, mà thứ tự ấy không phải điều kiểm soát viên
#: đọc lại. Thà từ chối còn hơn để may rủi.
_CONTRADICTORY_PAIRS: tuple[tuple[Verb, Verb, str], ...] = (
    (
        Verb.HDG,
        Verb.DCT,
        "Lệnh dẫn hướng (HDG) tắt dẫn đường ngang còn lệnh bay thẳng tới điểm"
        " (DIRECT) bật lại; hai lệnh này trong cùng một câu sẽ triệt tiêu nhau"
        " tuỳ thứ tự gửi. Xin tách thành hai huấn lệnh.",
    ),
    (
        Verb.ALT,
        Verb.VS,
        "Mực bay và tốc độ lên/xuống phải nằm trong CÙNG một lệnh ALT; ở đây hai"
        " mệnh đề mâu thuẫn chiều lên/xuống nên không gộp được.",
    ),
)


def _check_contradictions(verbs: set[Verb], result: GrammarResult) -> None:
    for first, second, message in _CONTRADICTORY_PAIRS:
        if first in verbs and second in verbs:
            result.issues.append(
                error("contradictory_clauses", message, field=first.value)
            )


def _check_conflicting_values(
    matches: list[tuple[Verb, _Span, dict[str, Any]]], result: GrammarResult
) -> None:
    """Cùng một động từ mà hai trị số khác nhau -> mơ hồ, không tự chọn hộ."""
    by_verb: dict[Verb, list[dict[str, Any]]] = {}
    for verb, _span, params in matches:
        by_verb.setdefault(verb, []).append(params)
    for verb, param_list in by_verb.items():
        distinct = {
            tuple(sorted((k, repr(v)) for k, v in p.items())) for p in param_list
        }
        if len(distinct) > 1:
            result.issues.append(
                error(
                    "conflicting_values",
                    f"Lệnh {verb.value} xuất hiện nhiều lần với trị số khác nhau"
                    f" trong cùng một câu.",
                    field=verb.value,
                )
            )


def parse(text: str) -> GrammarResult:
    """Phân tích tất định một câu huấn lệnh.

    Không bao giờ ném ngoại lệ ra ngoài: mọi trường hợp không hiểu được đều
    trả về qua `GrammarResult`.
    """
    normalized = normalize(text or "")
    result = GrammarResult(normalized=normalized)
    if not normalized:
        return result

    # Thứ tự quan trọng: khớp mẫu động từ TRƯỚC, rồi mới dò số hiệu trên phần
    # còn lại. Làm ngược lại thì "reduce speed 180" sẽ bị cắt mất vì một cụm
    # "<2-3 chữ cái> <số>" bất kỳ trông y hệt một số hiệu tàu bay.
    matches = _collect_matches(normalized)
    body = _mask(normalized, [span for _, span, _ in matches])

    # Vòng chờ và mệnh đề điều kiện cũng MANG TÊN ĐIỂM, mà tên điểm thật của dự
    # án có dạng chữ-rồi-số (LT754, TS912, RW23R) — y hệt một số hiệu tàu bay.
    # Phải che chúng trước khi dò số hiệu, nếu không "after passing LT754" bị
    # đọc thành "tàu bay LT754" rồi cả câu hỏng.
    holding = HOLDING_RE.search(body)
    conditions = list(CONDITION_RE.finditer(body))
    masked_body = _mask(
        body,
        [
            _Span(m.start(), m.end())
            for m in ([holding] if holding else []) + conditions
        ],
    )
    callsigns = extract_callsigns(masked_body)
    remainder = _mask(masked_body, [span for _, span in callsigns])

    # Vòng chờ chặn TRƯỚC mọi thứ khác: câu "hold at DOVIN and descend FL200"
    # mà chỉ thực hiện vế độ cao thì còn nguy hiểm hơn là không làm gì.
    if holding:
        _reject_holding(holding, result)
        return result

    # Thiếu trị số: có từ khoá nhưng không có mẫu đầy đủ nào cho động từ đó.
    matched_verbs = {verb for verb, _, _ in matches}
    for verb, pattern in BARE_KEYWORDS:
        if verb not in matched_verbs and pattern.search(remainder):
            result.issues.append(
                error(
                    "missing_value",
                    f"Nhận ra ý định lệnh {verb.value} nhưng thiếu trị số"
                    f" (hướng/mực bay/tốc độ/điểm/tần số). Xin nhắc lại đầy đủ.",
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

    matches = _merge_rate_into_altitude(matches)
    condition_issue = _attach_condition(matches, conditions)
    if condition_issue is not None:
        result.issues.append(condition_issue)
        return result

    _check_conflicting_values(matches, result)
    _check_contradictions({verb for verb, _, _ in matches}, result)
    if result.issues:
        return result

    seen: set[Verb] = set()
    for verb, _span, params in matches:
        if verb in seen:
            continue
        seen.add(verb)
        result.intents.append(
            Intent(
                verb=verb,
                callsign=callsign,
                params=params,
                raw_text=text,
                source=Source.GRAMMAR,
                confidence=1.0,
            )
        )
    return result
