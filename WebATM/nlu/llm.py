"""Tầng 2 — LLM chỉ xử lý PHẦN DƯ mà tầng 1 không khớp.

Ba nguyên tắc của tầng này:

1. **Chỉ chạy khi tầng 1 bó tay.** Câu đúng mẫu ICAO không bao giờ đi qua đây,
   nên độ trễ và chi phí chỉ phát sinh với câu lạ.
2. **Nhà cung cấp cắm thay được.** `LLMProvider` là giao diện trừu tượng;
   mặc định của gói là `NullProvider` (tắt hẳn tầng 2). Có sẵn
   `AnthropicProvider` (Claude qua API Anthropic) và `LocalHTTPProvider`
   (mô hình chạy tại chỗ).

   ⚠️ **Môi trường VATM nên trỏ về mô hình nội bộ.** Dữ liệu khai thác
   (số hiệu chuyến bay thật, huấn lệnh thật) KHÔNG được ra khỏi hệ thống.
   `AnthropicProvider` chỉ dành cho máy phát triển / dữ liệu giả lập.
3. **LLM chỉ xuất JSON theo lược đồ, không xuất lệnh engine thô.** Mô hình
   không biết cú pháp engine và không cần biết: nó trả về *ý định*, còn việc
   dựng chuỗi lệnh là của `validator.py`. Payload trả về luôn được kiểm lại
   bằng mã ở `_validate_payload()` — không tin vào việc mô hình "tự giữ" lược đồ.
"""

from __future__ import annotations

import json
import os
import re
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from .llm_schema import LLM_INTENT_SCHEMA, SYSTEM_PROMPT
from .schema import (
    FORBIDDEN_COMMANDS,
    LLM_VERBS,
    Intent,
    Issue,
    Source,
    Verb,
    error,
)

__all__ = [
    "LLM_INTENT_SCHEMA",
    "SYSTEM_PROMPT",
    "AnthropicProvider",
    "LLMProvider",
    "LLMResult",
    "LLMUnavailable",
    "LocalHTTPProvider",
    "NullProvider",
    "get_provider",
    "parse",
    "set_provider",
]

#: Độ tin cậy gán cho ý định do LLM trích. Luôn < 1.0 để phân biệt với tầng 1
#: trên giao diện — nhưng dù là 1.0 hay 0.6 thì vẫn phải người xác nhận.
LLM_CONFIDENCE = 0.7

#: Trần số lệnh nhận từ một câu, chặn trường hợp mô hình "xả" ra một danh sách dài.
MAX_COMMANDS = 4

_CALLSIGN_RE = re.compile(r"^[A-Z]{2,3}\d{1,4}[A-Z]?$")
_FIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")


class LLMUnavailable(RuntimeError):
    """Tầng 2 không dùng được (chưa cấu hình, thiếu khoá, lỗi mạng...)."""


# ---------------------------------------------------------------------------
# Giao diện nhà cung cấp
# ---------------------------------------------------------------------------


class LLMProvider(ABC):
    """Giao diện trừu tượng cho một mô hình ngôn ngữ.

    Cài đặt mới chỉ cần trả về `dict` đúng `LLM_INTENT_SCHEMA`; mọi việc kiểm
    tra, dựng lệnh và readback do các tầng khác lo.
    """

    name: str = "abstract"

    @abstractmethod
    def extract(
        self, text: str, *, known_callsigns: Sequence[str] = ()
    ) -> dict[str, Any]:
        """Trả về payload JSON theo `LLM_INTENT_SCHEMA`.

        Ném `LLMUnavailable` nếu không gọi được mô hình.
        """

    @staticmethod
    def build_user_message(text: str, known_callsigns: Sequence[str]) -> str:
        roster = ", ".join(sorted(known_callsigns)) or "(không có dữ liệu)"
        return (
            f"Tàu bay đang có trong phiên: {roster}\n"
            f"Câu huấn lệnh cần phân tích:\n{text}"
        )


class NullProvider(LLMProvider):
    """Mặc định của gói: tầng 2 bị tắt.

    Nhờ vậy nguyên mẫu chạy được ngay mà không cần khoá API nào, và không có
    chuyện vô tình gửi dữ liệu khai thác ra ngoài do quên cấu hình.
    """

    name = "none"

    def extract(
        self, text: str, *, known_callsigns: Sequence[str] = ()
    ) -> dict[str, Any]:
        raise LLMUnavailable(
            "Tầng 2 (LLM) chưa được bật. Đặt WEBFTS_NLU_LLM_PROVIDER=local "
            "(khuyến nghị cho môi trường VATM) hoặc =anthropic (chỉ máy phát triển)."
        )


class AnthropicProvider(LLMProvider):
    """Claude qua API Anthropic — CHỈ dùng cho máy phát triển / dữ liệu giả lập.

    Khoá API đọc từ biến môi trường `ANTHROPIC_API_KEY` (SDK tự đọc); mã nguồn
    không bao giờ chứa khoá.
    """

    name = "anthropic"

    def __init__(self, model: str | None = None, max_tokens: int = 2048) -> None:
        self.model = model or os.environ.get(
            "WEBFTS_NLU_LLM_MODEL", "claude-sonnet-5"
        )
        self.max_tokens = max_tokens
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                import anthropic
            except ImportError as exc:  # pragma: no cover - phụ thuộc tuỳ chọn
                raise LLMUnavailable("Chưa cài gói 'anthropic'.") from exc
            try:
                self._client = anthropic.Anthropic()
            except Exception as exc:  # pragma: no cover - thiếu khoá/cấu hình
                raise LLMUnavailable(f"Không khởi tạo được client Anthropic: {exc}") from exc
        return self._client

    def extract(
        self, text: str, *, known_callsigns: Sequence[str] = ()
    ) -> dict[str, Any]:
        client = self._get_client()
        try:
            response = client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": self.build_user_message(text, known_callsigns),
                    }
                ],
                # Trích xuất một câu ngắn: tắt thinking + effort thấp để giữ
                # độ trễ ở mức dùng được trong buồng tập.
                thinking={"type": "disabled"},
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": LLM_INTENT_SCHEMA},
                },
            )
        except Exception as exc:  # pragma: no cover - lỗi mạng/API
            raise LLMUnavailable(f"Gọi API Anthropic thất bại: {exc}") from exc

        if getattr(response, "stop_reason", None) == "refusal":
            raise LLMUnavailable("Mô hình từ chối xử lý câu này.")
        for block in response.content:
            if getattr(block, "type", None) == "text":
                try:
                    return json.loads(block.text)
                except json.JSONDecodeError as exc:
                    raise LLMUnavailable(f"Mô hình trả về JSON hỏng: {exc}") from exc
        raise LLMUnavailable("Mô hình không trả về nội dung văn bản nào.")


class LocalHTTPProvider(LLMProvider):
    """Mô hình chạy TẠI CHỖ qua một điểm cuối HTTP trong mạng nội bộ.

    Đây là lựa chọn khuyến nghị cho môi trường VATM. Giao kèo cố ý tối giản để
    cắm được vào bất kỳ dịch vụ suy luận nội bộ nào (xem README):

      POST <base_url>
      {"model": ..., "system": ..., "utterance": ..., "schema": {...},
       "known_callsigns": [...]}
      -> 200 {<payload đúng LLM_INTENT_SCHEMA>}   (hoặc {"json": {...}})
    """

    name = "local"

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = base_url or os.environ.get("WEBFTS_NLU_LOCAL_URL", "")
        self.model = model or os.environ.get("WEBFTS_NLU_LOCAL_MODEL", "local")
        self.timeout = timeout or float(
            os.environ.get("WEBFTS_NLU_LOCAL_TIMEOUT", "20")
        )

    def extract(
        self, text: str, *, known_callsigns: Sequence[str] = ()
    ) -> dict[str, Any]:
        if not self.base_url:
            raise LLMUnavailable("Chưa đặt WEBFTS_NLU_LOCAL_URL cho mô hình nội bộ.")
        try:
            import requests
        except ImportError as exc:  # pragma: no cover
            raise LLMUnavailable("Chưa cài gói 'requests'.") from exc
        try:
            resp = requests.post(
                self.base_url,
                json={
                    "model": self.model,
                    "system": SYSTEM_PROMPT,
                    "utterance": text,
                    "schema": LLM_INTENT_SCHEMA,
                    "known_callsigns": list(known_callsigns),
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:  # pragma: no cover - lỗi mạng
            raise LLMUnavailable(f"Gọi mô hình nội bộ thất bại: {exc}") from exc
        if isinstance(payload, dict) and "json" in payload:
            payload = payload["json"]
        if not isinstance(payload, dict):
            raise LLMUnavailable("Mô hình nội bộ trả về dữ liệu không phải JSON object.")
        return payload


# ---------------------------------------------------------------------------
# Đăng ký nhà cung cấp
# ---------------------------------------------------------------------------

_PROVIDERS: dict[str, type[LLMProvider]] = {
    "none": NullProvider,
    "anthropic": AnthropicProvider,
    "local": LocalHTTPProvider,
}

_active_provider: LLMProvider | None = None


def set_provider(provider: LLMProvider | None) -> None:
    """Cắm một nhà cung cấp khác (dùng cho test và cho mô hình nội bộ)."""
    global _active_provider
    _active_provider = provider


def get_provider() -> LLMProvider:
    """Nhà cung cấp đang hoạt động, theo `WEBFTS_NLU_LLM_PROVIDER`."""
    global _active_provider
    if _active_provider is None:
        key = os.environ.get("WEBFTS_NLU_LLM_PROVIDER", "none").strip().lower()
        _active_provider = _PROVIDERS.get(key, NullProvider)()
    return _active_provider


# ---------------------------------------------------------------------------
# Kiểm lược đồ bằng mã (không tin mô hình tự giữ)
# ---------------------------------------------------------------------------


@dataclass
class LLMResult:
    intents: list[Intent] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    available: bool = True


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int | float):
        return float(value)
    return None


def _fix_name(value: Any, label: str) -> str:
    name = str(value or "").upper().strip()
    if not _FIX_RE.match(name):
        raise ValueError(f"{label} '{name}' không đúng dạng tên điểm.")
    if name in FORBIDDEN_COMMANDS:
        raise ValueError(f"{label} '{name}' trùng tên một lệnh bị cấm.")
    return name


def _command_from_payload(item: Any, text: str) -> Intent:
    """Dựng Intent từ một phần tử `commands`; ném ValueError nếu sai lược đồ."""
    if not isinstance(item, dict):
        raise ValueError("Phần tử trong 'commands' không phải đối tượng JSON.")
    verb_raw = str(item.get("verb", "")).upper()
    # Kiểm theo `LLM_VERBS` chứ KHÔNG theo `ALLOWED_VERBS`: nhóm huấn lệnh tại
    # sân/mặt đất cố ý vắng mặt trong lược đồ của mô hình (ngữ pháp khuôn mẫu
    # nên tầng 1 phủ hết), nên nếu mô hình vẫn tự ý xuất một lệnh nhóm đó thì
    # đó là dấu hiệu nó đang đoán — phải từ chối, không nhận bừa.
    if verb_raw not in LLM_VERBS:
        raise ValueError(f"Lệnh '{verb_raw}' không nằm trong danh sách cho phép.")
    verb = Verb(verb_raw)

    callsign = str(item.get("callsign") or "").upper().replace(" ", "")
    if not _CALLSIGN_RE.match(callsign):
        raise ValueError(f"Số hiệu tàu bay '{callsign}' không đúng dạng.")

    params: dict[str, Any]
    if verb is Verb.VS:
        rate = _as_int(item.get("vertical_speed_fpm"))
        if rate is None:
            raise ValueError("Lệnh VS thiếu vertical_speed_fpm.")
        direction = item.get("direction")
        params = {
            "vertical_speed_fpm": abs(rate),
            "direction": direction if direction in ("climb", "descend") else None,
        }
    elif verb is Verb.COM:
        freq = _as_float(item.get("frequency_mhz"))
        facility = str(item.get("facility") or "").upper().strip() or None
        if freq is None and facility is None:
            raise ValueError("Lệnh COM phải có tần số hoặc tên cơ sở liên lạc.")
        params = {"frequency_mhz": freq, "facility": facility}
    elif verb is Verb.HDG:
        heading = _as_int(item.get("heading_deg"))
        if heading is None:
            raise ValueError("Lệnh HDG thiếu heading_deg.")
        turn = item.get("turn")
        params = {
            "heading_deg": heading,
            "turn": turn if turn in ("left", "right") else None,
        }
    elif verb is Verb.ALT:
        fl = _as_int(item.get("flight_level"))
        ft = _as_int(item.get("altitude_ft"))
        if (fl is None) == (ft is None):
            raise ValueError(
                "Lệnh ALT phải có đúng một trong hai: flight_level hoặc altitude_ft."
            )
        vertical = item.get("vertical")
        rate = _as_int(item.get("vertical_speed_fpm"))
        params = {
            "flight_level": fl,
            "altitude_ft": ft,
            "vertical": vertical
            if vertical in ("climb", "descend", "maintain")
            else None,
            "vertical_speed_fpm": abs(rate) if rate is not None else None,
        }
    elif verb is Verb.SPD:
        speed = _as_int(item.get("speed_kt"))
        if speed is None:
            raise ValueError("Lệnh SPD thiếu speed_kt.")
        adjust = item.get("adjust")
        params = {
            "speed_kt": speed,
            "adjust": adjust
            if adjust in ("reduce", "increase", "maintain")
            else None,
        }
    else:  # Verb.DCT
        params = {"fix": _fix_name(item.get("fix"), "Tên điểm")}

    # Huấn lệnh điều kiện: chỉ bốn lệnh có tác dụng lên tàu bay mới trì hoãn
    # được. `COM` không có lệnh engine nên không có gì để trì hoãn, còn `VS`
    # bị chặn vì không thể biết trước trạng thái lên/xuống ở thời điểm qua điểm
    # (xem `rules_advanced._check_conditional`).
    if item.get("at_fix") is not None:
        params["at_fix"] = _fix_name(item.get("at_fix"), "Điểm điều kiện")

    return Intent(
        verb=verb,
        callsign=callsign,
        params=params,
        raw_text=text,
        source=Source.LLM,
        confidence=LLM_CONFIDENCE,
        notes=["Trích bởi mô hình ngôn ngữ (tầng 2) — bắt buộc người xác nhận."],
    )


def _validate_payload(payload: dict[str, Any], text: str) -> LLMResult:
    result = LLMResult()
    if not isinstance(payload, dict):
        result.issues.append(
            error("llm_bad_payload", "Mô hình trả về dữ liệu không đúng lược đồ.")
        )
        return result

    if not payload.get("understood"):
        reason = str(payload.get("reason") or "").strip()
        result.issues.append(
            error(
                "llm_not_understood",
                reason or "Mô hình không hiểu được câu huấn lệnh này.",
            )
        )
        return result

    commands = payload.get("commands")
    if not isinstance(commands, list) or not commands:
        result.issues.append(
            error(
                "llm_bad_payload",
                "Mô hình báo đã hiểu nhưng không trả về lệnh nào.",
            )
        )
        return result
    if len(commands) > MAX_COMMANDS:
        result.issues.append(
            error(
                "llm_too_many_commands",
                f"Mô hình trả về {len(commands)} lệnh trong một câu"
                f" (trần cho phép là {MAX_COMMANDS}).",
            )
        )
        return result

    for item in commands:
        try:
            result.intents.append(_command_from_payload(item, text))
        except ValueError as exc:
            result.issues.append(error("llm_schema_violation", str(exc)))
            return LLMResult(issues=result.issues)
    return result


def parse(
    text: str,
    *,
    provider: LLMProvider | None = None,
    known_callsigns: Sequence[str] = (),
) -> LLMResult:
    """Chạy tầng 2 cho một câu mà tầng 1 không khớp."""
    provider = provider or get_provider()
    try:
        payload = provider.extract(text, known_callsigns=known_callsigns)
    except LLMUnavailable as exc:
        return LLMResult(
            issues=[error("llm_unavailable", str(exc))],
            available=False,
        )
    except Exception as exc:  # pragma: no cover - nhà cung cấp lỗi bất thường
        return LLMResult(
            issues=[error("llm_error", f"Tầng 2 gặp lỗi: {exc}")],
            available=False,
        )
    return _validate_payload(payload, text)
