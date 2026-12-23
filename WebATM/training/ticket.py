"""Phiếu xác nhận huấn lệnh (HMAC) cho module huấn luyện.

Cùng cơ chế với `WebATM/server/nlu_api.py`, nhưng cài lại ở đây chứ không import
sang. Lý do: yêu cầu kiến trúc là module huấn luyện phải chạy được mà nền tảng
fast-time **không bị ảnh hưởng gì** — kể cả khi route `/api/nlu/*` bị gỡ, đổi
TTL hay đổi cách ký. Mượn hàm riêng tư của module khác sẽ tạo đúng kiểu ràng
buộc ngầm mà quyết định tách module này sinh ra để tránh. Cái giá là ~40 dòng
trùng lặp; cái được là hai lối vào không bao giờ kéo nhau đổ.

Phiếu giải quyết đúng một vấn đề: bước xác nhận **không được tin** chuỗi lệnh
do trình duyệt gửi lên. Client chỉ gửi lại *ý định* mà máy chủ đã phân tích,
kèm phiếu; máy chủ ký lại để chắc ý định không bị sửa một chữ nào, rồi chạy lại
toàn bộ lớp kiểm chứng trên trạng thái phiên HIỆN TẠI trước khi phát lệnh.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any

#: Thời hạn phiếu. Readback trong buồng tập là thao tác tức thời; để lâu hơn
#: thì trạng thái phiên đã khác và lệnh không còn phù hợp.
TICKET_TTL_SECONDS = 120

#: Tách biệt miền ký khỏi phiếu của `/api/nlu/*`: cùng khoá bí mật nhưng khác
#: tiền tố, nên một phiếu cấp cho phiên huấn luyện không bao giờ dùng lại được
#: ở lối vào fast-time và ngược lại.
_DOMAIN = b"webfts-training-clearance-v1"


def _canonical(intents: list[dict[str, Any]]) -> str:
    """Dạng chuẩn hoá để ký — chỉ gồm các trường quyết định nội dung lệnh.

    Bỏ qua phần hiển thị (`raw_text`, `notes`, `confidence`): chúng không đổi
    lệnh engine sẽ phát, nên đưa vào chữ ký chỉ làm phiếu vỡ oan khi giao diện
    chỉnh cách hiện chữ.
    """
    reduced = [
        {
            "verb": str(i.get("verb", "")).upper(),
            "callsign": str(i.get("callsign", "")).upper(),
            "params": i.get("params") or {},
        }
        for i in intents
    ]
    return json.dumps(reduced, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sign(intents: list[dict[str, Any]], secret: str, expires_at: int) -> str:
    payload = b"%s.%d.%s" % (
        _DOMAIN,
        expires_at,
        _canonical(intents).encode("utf-8"),
    )
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return f"{expires_at}.{digest}"


def issue(intents: list[dict[str, Any]], secret: str) -> tuple[str, int]:
    """Cấp phiếu mới. Trả `(phiếu, thời điểm hết hạn)`."""
    expires_at = int(time.time()) + TICKET_TTL_SECONDS
    return sign(intents, secret, expires_at), expires_at


def verify(intents: list[dict[str, Any]], token: str, secret: str) -> str | None:
    """Trả None nếu phiếu hợp lệ, ngược lại trả lý do bằng tiếng Việt."""
    if not token or "." not in token:
        return "Thiếu phiếu xác nhận do bước phân tích cấp."
    expires_raw, _, _ = token.partition(".")
    try:
        expires_at = int(expires_raw)
    except ValueError:
        return "Phiếu xác nhận sai định dạng."
    if time.time() > expires_at:
        return (
            f"Phiếu xác nhận đã hết hạn ({TICKET_TTL_SECONDS}s);"
            " xin phân tích lại câu huấn lệnh."
        )
    if not hmac.compare_digest(sign(intents, secret, expires_at), token):
        return "Phiếu xác nhận không khớp với ý định được gửi lên."
    return None
