"""Lớp huấn lệnh bằng ngôn ngữ tự nhiên cho WebFTS — NGUYÊN MẪU.

Đường ống bốn tầng (xem `README.md` trong cùng thư mục):

    văn bản
      -> tầng 1  grammar.py    bộ phân tích TẤT ĐỊNH (regex/văn phạm, không LLM)
      -> tầng 2  llm.py        LLM chỉ cho phần dư, nhà cung cấp cắm thay được
      -> tầng 3  validator.py  danh sách trắng + kiểm tham số + chặn bẫy engine
      -> tầng 4  readback.py   câu đọc lại chờ NGƯỜI xác nhận
      -> (chỉ sau khi xác nhận) mới gửi lệnh qua proxy

`NluPipeline` là mặt tiền ghép bốn tầng lại; route Flask ở
`WebATM/server/nlu_api.py` chỉ gọi mặt tiền này chứ không tự ghép tầng.
"""

from __future__ import annotations

from collections.abc import Sequence

from . import grammar, llm, readback, validator
from .context import (
    AirwayNavigationData,
    NavigationData,
    StaticNavigationData,
    TrafficSnapshot,
)
from .llm import (
    AnthropicProvider,
    LLMProvider,
    LLMUnavailable,
    LocalHTTPProvider,
    NullProvider,
    get_provider,
    set_provider,
)
from .schema import (
    ALLOWED_VERBS,
    FORBIDDEN_COMMANDS,
    Intent,
    Issue,
    Language,
    ParseOutcome,
    Readback,
    Severity,
    Source,
    Status,
    ValidatedCommand,
    Verb,
)
from .validator import render_engine_command

__all__ = [
    "ALLOWED_VERBS",
    "FORBIDDEN_COMMANDS",
    "AirwayNavigationData",
    "AnthropicProvider",
    "Intent",
    "Issue",
    "LLMProvider",
    "LLMUnavailable",
    "Language",
    "LocalHTTPProvider",
    "NavigationData",
    "NluPipeline",
    "NullProvider",
    "ParseOutcome",
    "Readback",
    "Severity",
    "Source",
    "StaticNavigationData",
    "Status",
    "TrafficSnapshot",
    "ValidatedCommand",
    "Verb",
    "get_provider",
    "grammar",
    "llm",
    "readback",
    "render_engine_command",
    "set_provider",
    "validator",
]


class NluPipeline:
    """Ghép bốn tầng thành một lượt phân tích.

    Mọi phụ thuộc bên ngoài (ảnh chụp phiên mô phỏng, cơ sở dữ liệu dẫn đường,
    nhà cung cấp LLM) đều tiêm từ ngoài vào, nên gói này test được mà không cần
    engine, không cần mạng, không cần khoá API.
    """

    def __init__(
        self,
        traffic: TrafficSnapshot | None = None,
        navdata: NavigationData | None = None,
        provider: LLMProvider | None = None,
        use_llm: bool = True,
    ) -> None:
        self.traffic = traffic or TrafficSnapshot.empty()
        self.navdata = navdata or AirwayNavigationData()
        self.provider = provider
        self.use_llm = use_llm

    # -- nội bộ -----------------------------------------------------------
    def _finish(self, text: str, intents: Sequence[Intent], source: Source) -> ParseOutcome:
        commands = validator.validate_all(
            intents, traffic=self.traffic, navdata=self.navdata
        )
        rejected = [i for c in commands for i in c.errors]
        if rejected:
            return ParseOutcome(
                status=Status.REJECTED,
                text=text,
                commands=commands,
                readback=None,
                issues=rejected,
                source=source,
            )
        return ParseOutcome(
            status=Status.OK,
            text=text,
            commands=commands,
            readback=readback.build(commands),
            issues=[],
            source=source,
        )

    # -- API ----------------------------------------------------------------
    def parse(self, text: str) -> ParseOutcome:
        """Phân tích một câu. KHÔNG gửi lệnh nào đi."""
        tier1 = grammar.parse(text)
        if tier1.intents:
            return self._finish(text, tier1.intents, Source.GRAMMAR)
        if tier1.issues:
            # Hiểu một phần nhưng mơ hồ: dừng tại đây. Đẩy sang LLM lúc này chỉ
            # tạo cơ hội cho mô hình đoán thay kiểm soát viên.
            return ParseOutcome(
                status=Status.AMBIGUOUS,
                text=text,
                issues=tier1.issues,
                source=Source.GRAMMAR,
            )

        if not self.use_llm:
            return ParseOutcome(status=Status.UNPARSED, text=text)

        tier2 = llm.parse(
            text,
            provider=self.provider,
            known_callsigns=sorted(self.traffic.callsigns),
        )
        if tier2.intents:
            return self._finish(text, tier2.intents, Source.LLM)
        status = Status.AMBIGUOUS if tier2.available else Status.UNPARSED
        return ParseOutcome(
            status=status,
            text=text,
            issues=tier2.issues,
            source=Source.LLM if tier2.available else None,
        )

    def validate_intent(self, intent: Intent) -> ValidatedCommand:
        """Kiểm chứng LẠI một ý định ở bước xác nhận.

        Bước `confirm` không bao giờ tin chuỗi lệnh do client gửi lên: nó nhận
        lại *ý định*, chạy lại toàn bộ tầng 3 trên trạng thái phiên HIỆN TẠI,
        rồi mới dựng chuỗi lệnh. Nhờ vậy một tàu bay đã biến mất giữa lúc đọc
        readback và lúc bấm xác nhận vẫn bị chặn.
        """
        return validator.validate(intent, traffic=self.traffic, navdata=self.navdata)
