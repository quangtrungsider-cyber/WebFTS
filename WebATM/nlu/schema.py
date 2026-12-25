"""Lược đồ dữ liệu dùng chung cho cả bốn tầng của lớp huấn lệnh NLU.

Mọi tầng (grammar → llm → validator → readback) chỉ trao đổi với nhau qua các
kiểu khai báo ở đây, nên có thể thay từng tầng mà không đụng tới tầng khác.

Ghi chú về danh sách trắng: `ALLOWED_VERBS` là tập **ý định** DUY NHẤT nguyên
mẫu này được phép sinh ra, còn `ALLOWED_ENGINE_HEADS` là tập **từ đầu tiên** hợp
lệ của chuỗi lệnh engine. Hai tập cố ý khác nhau ở hai điểm:

* `COM` (chuyển tần số) là ý định hợp lệ nhưng KHÔNG sinh chuỗi lệnh nào —
  engine không có khái niệm tần số (đã rà cả 206 lệnh của engine).
* `AT` không phải ý định: nó là lớp vỏ của huấn lệnh ĐIỀU KIỆN, bọc quanh một
  chuỗi lệnh đã được kiểm chứng (`AT <acid> <điểm> DO <lệnh gốc>`).

`FORBIDDEN_COMMANDS` không phải để "lọc thêm cho chắc" mà là hàng rào thứ hai:
nếu một thay đổi tương lai vô tình nới `ALLOWED_VERBS`, lớp kiểm chứng vẫn chặn
được các lệnh đã biết là nguy hiểm/có bẫy trong dự án này.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

# ---------------------------------------------------------------------------
# Tập lệnh
# ---------------------------------------------------------------------------


class Verb(StrEnum):
    """Các loại ý định huấn lệnh nguyên mẫu được phép sinh."""

    HDG = "HDG"
    ALT = "ALT"
    SPD = "SPD"
    DCT = "DCT"
    #: Tốc độ lên/xuống — engine `VS acid <ft/phút>`.
    VS = "VS"
    #: Chuyển tần số / liên lạc — KHÔNG có lệnh engine tương ứng, chỉ GHI NHẬN.
    COM = "COM"

    # --- Nhóm tại sân / mặt đất ------------------------------------------
    # Mười hai lệnh dưới đây đều KHÔNG có lệnh engine tương ứng; cơ sở đo đạc
    # và lý do nằm ở `ground.py`. Tập lệnh chọn theo tần suất ĐẾM ĐƯỢC trên
    # 1.799 lượt phát thật của kiểm soát viên, xem
    # `FTS Server/data/huan_lenh_thuc_te.json`.
    CLEARED_TAKEOFF = "CLEARED_TAKEOFF"
    CANCEL_TAKEOFF = "CANCEL_TAKEOFF"
    CLEARED_LAND = "CLEARED_LAND"
    GO_AROUND = "GO_AROUND"
    LINE_UP = "LINE_UP"
    BACKTRACK = "BACKTRACK"
    CROSS_RWY = "CROSS_RWY"
    VACATE = "VACATE"
    HOLD_SHORT = "HOLD_SHORT"
    TAXI = "TAXI"
    START_UP = "START_UP"
    CONTINUE_APPROACH = "CONTINUE_APPROACH"


ALLOWED_VERBS: frozenset[str] = frozenset(v.value for v in Verb)

#: Tập lệnh tầng 2 (LLM) được phép xuất — CỐ Ý hẹp hơn `ALLOWED_VERBS`.
#: Nhóm tại sân/mặt đất có ngữ pháp cực kỳ khuôn mẫu nên tầng 1 phủ 100%; đưa
#: thêm 12 lệnh vào lược đồ của mô hình chỉ tạo thêm chỗ để nó đoán sai, mà
#: những lệnh ấy lại không có tác dụng gì lên engine để bù lại.
LLM_VERBS: frozenset[str] = frozenset(
    {Verb.HDG.value, Verb.ALT.value, Verb.SPD.value, Verb.DCT.value,
     Verb.VS.value, Verb.COM.value}
)

#: Ý định không sinh chuỗi lệnh engine nào (lệnh "ghi nhận").
ADVISORY_VERBS: frozenset[str] = frozenset(
    {Verb.COM.value}
    | {
        v.value
        for v in (
            Verb.CLEARED_TAKEOFF, Verb.CANCEL_TAKEOFF, Verb.CLEARED_LAND,
            Verb.GO_AROUND, Verb.LINE_UP, Verb.BACKTRACK, Verb.CROSS_RWY,
            Verb.VACATE, Verb.HOLD_SHORT, Verb.TAXI, Verb.START_UP,
            Verb.CONTINUE_APPROACH,
        )
    }
)

#: Tiền tố hợp lệ của chuỗi lệnh engine. `AT` có mặt vì huấn lệnh điều kiện bọc
#: lệnh gốc lại; `COM` vắng mặt vì nó không sinh chuỗi lệnh nào.
ALLOWED_ENGINE_HEADS: frozenset[str] = (ALLOWED_VERBS - ADVISORY_VERBS) | {"AT"}

#: Lệnh engine bị cấm tuyệt đối — hoặc nguy hiểm (xoá tàu, nạp lại kịch bản),
#: hoặc đã có bẫy được ghi nhận trong HUONG_DAN_TAO_KICH_BAN.md.
FORBIDDEN_COMMANDS: frozenset[str] = frozenset(
    {
        "MOVE",  # nhịp MOVE + khoảng trống bay tự do
        "DELRTE",  # VNAV chết lặng sau DELRTE
        "DEL",
        "DELETE",
        "IC",  # treo do tiền tố kép
        "RESET",
        "CRE",
        "CREATE",
        "ADDWPT",
        "DEST",
        "ORIG",
        "OP",
        "HOLD",
        "QUIT",
        "SAVEIC",
        "BATCH",
        "PCALL",
        "SCHEDULE",
        "SEED",
        "DT",
        "FF",
        "FASTFORWARD",
        "ASAS",
        "CDMETHOD",
        "RESOMETHOD",
        # `TAXI` của engine là công tắc TOÀN CỤC của plugin AREA (`TAXI ON/OFF`,
        # kiểu tham số bool), KHÔNG phải huấn lệnh lăn — xem `ground.py`. Để ở
        # đây làm hàng rào thứ hai: nếu mai này ai đó nới `ALLOWED_VERBS` cho
        # nhóm mặt đất, chuỗi lệnh vẫn không thể chạm vào công tắc chung ấy.
        "TAXI",
        "TAXION",
        "TAXIOFF",
        "TAXIROUTE",
    }
)


class Status(StrEnum):
    """Kết quả tổng của một lượt phân tích."""

    OK = "ok"  # hiểu được, hợp lệ, chờ người xác nhận
    AMBIGUOUS = "ambiguous"  # hiểu một phần, cần người làm rõ
    REJECTED = "rejected"  # hiểu được nhưng lớp kiểm chứng từ chối
    UNPARSED = "unparsed"  # không tầng nào hiểu được


class Source(StrEnum):
    """Tầng nào đã sinh ra ý định này."""

    GRAMMAR = "grammar"
    LLM = "llm"


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


# ---------------------------------------------------------------------------
# Kiểu dữ liệu
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Issue:
    """Một lý do đọc được vì sao câu lệnh bị từ chối / cần lưu ý.

    `message` luôn là tiếng Việt và luôn nêu rõ *nguyên nhân*, không chỉ
    "không hợp lệ" — đây là yêu cầu bắt buộc của lớp kiểm chứng.
    """

    code: str
    message: str
    severity: Severity = Severity.ERROR
    field: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "severity": self.severity.value,
            "field": self.field,
        }


def error(code: str, message: str, field: str | None = None) -> Issue:
    return Issue(code=code, message=message, severity=Severity.ERROR, field=field)


def warning(code: str, message: str, field: str | None = None) -> Issue:
    return Issue(code=code, message=message, severity=Severity.WARNING, field=field)


@dataclass
class Intent:
    """Ý định đã trích được từ câu nói — CHƯA phải lệnh engine.

    Tham số theo từng `verb`:
      HDG: heading_deg:int, turn:"left"|"right"|None
      ALT: flight_level:int|None, altitude_ft:int|None,
           vertical:"climb"|"descend"|"maintain"|None,
           vertical_speed_fpm:int|None (tốc độ lên/xuống kèm theo mực bay)
      SPD: speed_kt:int, adjust:"reduce"|"increase"|"maintain"|None
      DCT: fix:str
      VS:  vertical_speed_fpm:int, direction:"climb"|"descend"|None
      COM: facility:str|None, frequency_mhz:float|None  (chỉ GHI NHẬN)

    Tham số dùng chung cho HDG/ALT/SPD/DCT:
      at_fix:str|None — huấn lệnh ĐIỀU KIỆN "sau khi qua <điểm> thì …", dựng
      thành `AT <acid> <điểm> DO <lệnh gốc>`.
    """

    verb: Verb
    callsign: str
    params: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""
    source: Source = Source.GRAMMAR
    confidence: float = 1.0
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "verb": self.verb.value,
            "callsign": self.callsign,
            "params": dict(self.params),
            "raw_text": self.raw_text,
            "source": self.source.value,
            "confidence": self.confidence,
            "notes": list(self.notes),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Intent:
        """Dựng lại Intent từ JSON client gửi về ở bước xác nhận.

        Ném ValueError nếu `verb` không nằm trong danh sách trắng — client
        KHÔNG được phép bịa ra lệnh mới ở bước này.
        """
        if not isinstance(data, dict):
            raise ValueError("Ý định phải là một đối tượng JSON.")
        raw_verb = str(data.get("verb", "")).upper()
        if raw_verb not in ALLOWED_VERBS:
            raise ValueError(f"Lệnh '{raw_verb}' không nằm trong danh sách cho phép.")
        callsign = str(data.get("callsign", "")).upper().strip()
        if not callsign:
            raise ValueError("Thiếu số hiệu tàu bay.")
        params = data.get("params") or {}
        if not isinstance(params, dict):
            raise ValueError("Trường 'params' phải là một đối tượng JSON.")
        try:
            source = Source(str(data.get("source", "grammar")))
        except ValueError:
            source = Source.GRAMMAR
        notes = data.get("notes") or []
        return cls(
            verb=Verb(raw_verb),
            callsign=callsign,
            params=params,
            raw_text=str(data.get("raw_text", "")),
            source=source,
            confidence=float(data.get("confidence", 1.0)),
            notes=[str(n) for n in notes],
        )


@dataclass
class ValidatedCommand:
    """Ý định sau khi đi qua lớp kiểm chứng.

    `advisory = True` nghĩa là huấn lệnh hợp lệ nhưng **cố ý không có chuỗi lệnh
    engine** — hiện chỉ dùng cho `COM` (chuyển tần số), thứ engine không có khái
    niệm. Phải tách khỏi `engine_command = None` vì lý do từ chối: một đằng là
    "đã kiểm chứng xong, không có gì để gửi", một đằng là "bị chặn". Lẫn hai thứ
    này thì bước `confirm` sẽ gửi chuỗi rỗng xuống engine.
    """

    intent: Intent
    engine_command: str | None
    issues: list[Issue] = field(default_factory=list)
    advisory: bool = False

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity is Severity.ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity is Severity.WARNING]

    @property
    def ok(self) -> bool:
        if self.errors:
            return False
        return self.engine_command is not None or self.advisory

    def to_dict(self) -> dict[str, Any]:
        return {
            "intent": self.intent.to_dict(),
            "engine_command": self.engine_command,
            "ok": self.ok,
            "advisory": self.advisory,
            "issues": [i.to_dict() for i in self.issues],
        }


@dataclass
class Readback:
    """Câu đọc lại để người dùng xác nhận trước khi gửi lệnh đi.

    `text` là thoại tiếng Anh theo Annex 10 — thứ kiểm soát viên đọc lại.
    `warnings` là giải thích hậu quả bằng tiếng Việt — thứ kiểm soát viên đọc
    để hiểu, không phải để phát lên tần số. Hai loại văn bản này khác nhau về
    mục đích nên cố ý để khác ngôn ngữ.
    """

    text: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"text": self.text, "warnings": list(self.warnings)}


@dataclass
class ParseOutcome:
    """Kết quả một lượt `POST /api/nlu/parse`. KHÔNG kèm việc gửi lệnh."""

    status: Status
    text: str
    commands: list[ValidatedCommand] = field(default_factory=list)
    readback: Readback | None = None
    issues: list[Issue] = field(default_factory=list)
    source: Source | None = None

    @property
    def requires_confirmation(self) -> bool:
        return self.status is Status.OK and bool(self.commands)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "text": self.text,
            "source": self.source.value if self.source else None,
            "requires_confirmation": self.requires_confirmation,
            "commands": [c.to_dict() for c in self.commands],
            "readback": self.readback.to_dict() if self.readback else None,
            "issues": [i.to_dict() for i in self.issues],
        }
