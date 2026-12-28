"""Giới hạn tần suất cho các route GỌI RA NGOÀI MẠNG và TỐN TIỀN.

Quyền trả lời câu hỏi "ai được gọi"; nó không trả lời "được gọi bao nhiêu lần".
Ba route trong `WebATM/server/` gửi yêu cầu tính phí tới nhà cung cấp AI bằng
khoá lưu trên máy chủ, nên một người dùng hợp lệ — hoặc một vòng lặp trong mã
giao diện, hoặc một ngón tay bấm liên tục — vẫn đốt được hoá đơn mà không vi
phạm bất kỳ phép kiểm quyền nào.

VÌ SAO ĐẾM TRONG BỘ NHỚ LÀ ĐỦ, KHÔNG PHẢI GIẢI PHÁP TẠM: ứng dụng này luôn chạy
**một tiến trình duy nhất**. `WebATM/main.py` dùng `socketio.run()`, còn
`script/wsgi.py` ghi rõ lệnh triển khai là `gunicorn --worker-class eventlet -w 1`
— Flask-SocketIO với eventlet bắt buộc một worker. Nên không có chuyện mỗi worker
giữ một bộ đếm riêng. Nếu mai này ai đó nâng `-w` lên, bộ đếm này sẽ đếm rời rạc
theo từng worker và phải chuyển sang Redis; `tests/test_rate_limit.py` có một bài
canh đúng dòng `-w 1` ấy để không ai đổi mà không biết hệ quả.

HAI TẦNG CHẶN, vì hai kiểu tiêu tiền khác nhau:

* `cach_nhau_giay` — khoảng cách tối thiểu giữa hai lượt. Chặn bấm liên tục,
  bấm đúp, và vòng lặp chặt trong mã giao diện.
* `moi_gio` — trần số lượt mỗi giờ. Chặn kiểu rỉ rả đều đặn, thứ mà chặn khoảng
  cách không bắt được: cứ 11 giây một lượt thì qua được tầng trên nhưng vẫn là
  hơn 300 lượt mỗi giờ.

Đếm theo TỪNG NGƯỜI DÙNG (lấy từ `request.user` mà `require_permission` đã gắn),
không theo toàn cục: một người gõ nhầm không được phép khoá cả phòng. Chưa đăng
nhập thì không bao giờ tới được đây — hàng rào quyền đứng NGOÀI hàng rào này.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps
from typing import Any

from flask import jsonify, request

__all__ = [
    "GIOI_HAN_AI_TEST",
    "GIOI_HAN_PHAN_TICH",
    "GIOI_HAN_SINH_KICH_BAN",
    "GioiHan",
    "rate_limit",
    "xoa_lich_su",
]

#: Cửa sổ của trần theo giờ, tính bằng giây.
_CUA_SO_GIAY = 3600.0


@dataclass(frozen=True)
class GioiHan:
    """Một bộ giới hạn. Đặt thành hằng số để chỉnh là sửa một dòng."""

    cach_nhau_giay: float
    moi_gio: int


#: Nút "Kiểm tra khoá API" — thuần chẩn đoán. Bấm một lần là biết khoá còn sống
#: hay không, nên không ai cần nhiều hơn. Siết chặt nhất trong ba bộ.
GIOI_HAN_AI_TEST = GioiHan(cach_nhau_giay=10.0, moi_gio=20)

#: Sinh kịch bản bằng AI — việc chuyên môn, người dùng có thể lặp vài lượt liên
#: tiếp để chỉnh đề bài. Trần rộng hơn, nhưng vẫn chặn vòng lặp.
GIOI_HAN_SINH_KICH_BAN = GioiHan(cach_nhau_giay=10.0, moi_gio=60)

#: Phân tích báo cáo Word bằng AI — mỗi lượt kèm một tệp tải lên.
GIOI_HAN_PHAN_TICH = GioiHan(cach_nhau_giay=10.0, moi_gio=30)


# ---------------------------------------------------------------------------
# Sổ theo dõi
# ---------------------------------------------------------------------------

#: (tên route, danh tính) -> thời điểm các lượt gần đây, cũ nhất đứng trước.
_lich_su: dict[tuple[str, str], deque[float]] = {}
_khoa = threading.Lock()


def xoa_lich_su() -> None:
    """Xoá toàn bộ sổ theo dõi. CHỈ dùng trong kiểm thử.

    Không có công tắc "tắt giới hạn": một công tắc như vậy rồi sẽ có ngày bị bật
    nhầm ở máy chạy thật. Kiểm thử thì gọi hàm này giữa các bài.
    """
    with _khoa:
        _lich_su.clear()


def _danh_tinh() -> str:
    """Ai đang gọi. Ưu tiên người dùng đã xác thực, không phải địa chỉ IP.

    `require_permission`/`require_auth` gắn payload vào `request.user` TRƯỚC khi
    gọi vào đây (xem thứ tự decorator ở phần dưới), nên ở route đã có quyền thì
    luôn tra được người dùng. Lùi về IP chỉ để hàm không bao giờ ném lỗi — nhiều
    người sau một NAT sẽ dùng chung hạn mức, nhưng đó là trường hợp không xảy ra
    trên các route đang dùng bộ này.
    """
    payload: Any = getattr(request, "user", None)
    if isinstance(payload, dict):
        ai = payload.get("sub") or payload.get("username")
        if ai:
            return f"nguoi:{ai}"
    return f"ip:{request.remote_addr or 'khong-ro'}"


def _tu_choi(ly_do: str, cho_giay: float):
    giay = max(1, math.ceil(cho_giay))
    phan_hoi = jsonify(
        {
            "error": "Too Many Requests",
            "ly_do": ly_do,
            "thu_lai_sau_giay": giay,
        }
    )
    phan_hoi.status_code = 429
    # `Retry-After` là header chuẩn; đặt để trình duyệt/công cụ gọi API biết chờ
    # bao lâu thay vì thử lại ngay rồi ăn thêm một lượt từ chối.
    phan_hoi.headers["Retry-After"] = str(giay)
    return phan_hoi


def rate_limit(ten: str, gioi_han: GioiHan) -> Callable:
    """Chặn tần suất cho một route.

    Đặt NGAY DƯỚI decorator quyền, tức là trong cùng:

        @app.route(...)
        @require_permission("...")
        @rate_limit("ten", GIOI_HAN_...)
        def ham(): ...

    Thứ tự đó có chủ ý. Decorator áp từ dưới lên, nên khi có yêu cầu thì
    `require_permission` chạy TRƯỚC: người lạ bị chặn ở 401 mà không tiêu một
    lượt nào của hạn mức, và `request.user` đã sẵn sàng để đếm theo người.
    Đảo lại thì người lạ bắn liên tục sẽ làm cạn hạn mức của người thật.

    Một lượt BỊ TÍNH ngay cả khi nhà cung cấp trả lỗi: thứ cần chặn là số yêu
    cầu gửi đi, mà yêu cầu hỏng vẫn là yêu cầu đã gửi.
    """

    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def duoc_boc(*args: Any, **kwargs: Any):
            khoa_so = (ten, _danh_tinh())
            bay_gio = time.monotonic()
            with _khoa:
                moc = _lich_su.setdefault(khoa_so, deque())
                while moc and bay_gio - moc[0] > _CUA_SO_GIAY:
                    moc.popleft()

                if moc:
                    da_qua = bay_gio - moc[-1]
                    if da_qua < gioi_han.cach_nhau_giay:
                        cho = gioi_han.cach_nhau_giay - da_qua
                        return _tu_choi(
                            f"Hai lượt phải cách nhau ít nhất"
                            f" {gioi_han.cach_nhau_giay:.0f} giây. Lệnh này gọi ra"
                            f" dịch vụ AI bên ngoài và mỗi lượt đều tính phí.",
                            cho,
                        )

                if len(moc) >= gioi_han.moi_gio:
                    cho = _CUA_SO_GIAY - (bay_gio - moc[0])
                    return _tu_choi(
                        f"Đã dùng hết {gioi_han.moi_gio} lượt trong một giờ."
                        f" Lệnh này gọi ra dịch vụ AI bên ngoài và mỗi lượt đều"
                        f" tính phí, nên hạn mức tính theo từng người dùng.",
                        cho,
                    )

                moc.append(bay_gio)
                # Dọn các sổ đã rỗng để từ điển không phình theo số người dùng
                # đã từng gọi. Chỉ quét khi sổ hiện tại vừa đổi, không quét mỗi
                # yêu cầu.
                if len(_lich_su) > 256:
                    for k in [k for k, v in _lich_su.items() if not v]:
                        del _lich_su[k]

            return f(*args, **kwargs)

        return duoc_boc

    return decorator
