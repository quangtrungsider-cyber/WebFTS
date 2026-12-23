"""Lược đồ dữ liệu dùng chung cho cả bốn tầng của lớp huấn lệnh NLU.

Mọi tầng (grammar → llm → validator → readback) chỉ trao đổi với nhau qua các
kiểu khai báo ở đây, nên có thể thay từng tầng mà không đụng tới tầng khác.

Ghi chú về danh sách trắng: `ALLOWED_VERBS` là tập lệnh DUY NHẤT nguyên mẫu này
được phép sinh ra. `FORBIDDEN_COMMANDS` không phải để "lọc thêm cho chắc" mà là
hàng rào thứ hai: nếu một thay đổi tương lai vô tình nới `ALLOWED_VERBS`, lớp
kiểm chứng vẫn chặn được các lệnh đã biết là nguy hiểm/có bẫy trong dự án này.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

# ---------------------------------------------------------------------------
# Tập lệnh
# ---------------------------------------------------------------------------


class Verb(StrEnum):
    """Bốn lệnh engine duy nhất nguyên mẫu được phép sinh."""

    HDG = "HDG"
    ALT = "ALT"
    SPD = "SPD"
    DCT = "DCT"


ALLOWED_VERBS: frozenset[str] = frozenset(v.value for v in Verb)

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


class Language(StrEnum):
    VI = "vi"
    EN = "en"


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
           vertical:"climb"|"descend"|"maintain"|None
      SPD: speed_kt:int, adjust:"reduce"|"increase"|"maintain"|None
      DCT: fix:str
    """

    verb: Verb
    callsign: str
    params: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""
    language: Language = Language.EN
    source: Source = Source.GRAMMAR
    confidence: float = 1.0
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "verb": self.verb.value,
            "callsign": self.callsign,
            "params": dict(self.params),
            "raw_text": self.raw_text,
            "language": self.language.value,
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
            language = Language(str(data.get("language", "en")))
        except ValueError:
            language = Language.EN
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
            language=language,
            source=source,
            confidence=float(data.get("confidence", 1.0)),
            notes=[str(n) for n in notes],
        )


@dataclass
class ValidatedCommand:
    """Ý định sau khi đi qua lớp kiểm chứng."""

    intent: Intent
    engine_command: str | None
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity is Severity.ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity is Severity.WARNING]

    @property
    def ok(self) -> bool:
        return self.engine_command is not None and not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "intent": self.intent.to_dict(),
            "engine_command": self.engine_command,
            "ok": self.ok,
            "issues": [i.to_dict() for i in self.issues],
        }


@dataclass
class Readback:
    """Câu đọc lại để người dùng xác nhận trước khi gửi lệnh đi."""

    vi: str
    en: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"vi": self.vi, "en": self.en, "warnings": list(self.warnings)}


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


# ---------------------------------------------------------------------------
# Lược đồ JSON mà tầng 2 (LLM) BẮT BUỘC phải tuân theo
# ---------------------------------------------------------------------------

#: Lược đồ nghiêm ngặt cho đầu ra của LLM. Cố ý "phẳng" (mọi tham số nằm cùng
#: một mức, giá trị không dùng thì để null) vì lược đồ hợp lệ cho structured
#: output không hỗ trợ ràng buộc theo nhánh (if/then) — ràng buộc theo verb
#: được kiểm bằng mã ở `llm.py`, không giao cho mô hình tự giữ.
#: LLM chỉ được xuất ý định; TUYỆT ĐỐI không xuất chuỗi lệnh engine.
LLM_INTENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "understood": {
            "type": "boolean",
            "description": "true nếu câu nói là một huấn lệnh thuộc 4 lệnh cho phép.",
        },
        "reason": {
            "type": "string",
            "description": "Nếu understood=false: lý do ngắn gọn, tiếng Việt.",
        },
        "language": {"type": "string", "enum": ["vi", "en"]},
        "commands": {
            "type": "array",
            "description": "Danh sách ý định trích được; rỗng nếu understood=false.",
            "items": {
                "type": "object",
                "properties": {
                    "verb": {"type": "string", "enum": ["HDG", "ALT", "SPD", "DCT"]},
                    "callsign": {
                        "type": "string",
                        "description": "Số hiệu tàu bay viết hoa, ví dụ VJC890.",
                    },
                    "heading_deg": {
                        "anyOf": [{"type": "integer"}, {"type": "null"}],
                        "description": "Chỉ cho HDG.",
                    },
                    "turn": {
                        "anyOf": [
                            {"type": "string", "enum": ["left", "right"]},
                            {"type": "null"},
                        ]
                    },
                    "flight_level": {
                        "anyOf": [{"type": "integer"}, {"type": "null"}],
                        "description": "Chỉ cho ALT, đơn vị mực bay (FL).",
                    },
                    "altitude_ft": {
                        "anyOf": [{"type": "integer"}, {"type": "null"}],
                        "description": "Chỉ cho ALT, đơn vị bộ (ft).",
                    },
                    "vertical": {
                        "anyOf": [
                            {
                                "type": "string",
                                "enum": ["climb", "descend", "maintain"],
                            },
                            {"type": "null"},
                        ]
                    },
                    "speed_kt": {
                        "anyOf": [{"type": "integer"}, {"type": "null"}],
                        "description": "Chỉ cho SPD, đơn vị knot.",
                    },
                    "adjust": {
                        "anyOf": [
                            {
                                "type": "string",
                                "enum": ["reduce", "increase", "maintain"],
                            },
                            {"type": "null"},
                        ]
                    },
                    "fix": {
                        "anyOf": [{"type": "string"}, {"type": "null"}],
                        "description": "Chỉ cho DCT: tên điểm trọng yếu.",
                    },
                },
                "required": [
                    "verb",
                    "callsign",
                    "heading_deg",
                    "turn",
                    "flight_level",
                    "altitude_ft",
                    "vertical",
                    "speed_kt",
                    "adjust",
                    "fix",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["understood", "reason", "language", "commands"],
    "additionalProperties": False,
}
