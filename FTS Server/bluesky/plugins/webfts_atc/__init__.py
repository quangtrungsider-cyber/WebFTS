"""KSVKL ảo cho cụm Long Thành – Tân Sơn Nhất (webfts_atc).

Plugin mô phỏng kiểm soát viên không lưu ảo cho vùng trời cụm LT–TSN theo bộ hồ
sơ thiết kế PTB V4.1. **Mặc định TẮT** — bật bằng `VATC_ON`.

Lệnh stack
----------
``VATC_ON airport,mode,[sep],[cfg]``
    Bật. ``airport`` = VVLT|VVTS; ``mode`` = OFF|SHADOW|RULE_ONLY|HYBRID_AI;
    ``sep`` = phân cách giám sát (NM); ``cfg`` = cấu hình đường CHC C1..C4.
``VATC_OFF``      Tắt và đóng nhật ký.
``VATC_STATUS``   Báo trạng thái, cấu hình đã nạp, số chuyến đang theo dõi.
``VATC_FUA zone,state``   Đặt trạng thái khu vực quân sự (VVR19, KV466C, KV88...).
``VATC_SWING_RWY``  (chưa hiện thực — thuộc `runway_swing`)
``VATC_ASK``        (chưa hiện thực — thuộc lớp đối thoại HYBRID_AI)

Trạng thái: **Milestone 1, phần 2/3.** Vòng lặp 1 Hz đã chạy lớp điều hành
M1–M5: `app_controller` (điều phối + cổng phát lệnh), `entry_deconfliction` (M1),
`aman_sequencer` (M2), `delay_tiers` (M3), `safety_net` (M4+M5),
`holding_stack`/`holding_pattern` (hạ tầng vòng chờ), dùng chung `traffic_view`
và `control_params`. `runway_swing` và lớp AI thuộc phần sau.

Hàng rào an toàn (xem `entry.py` để biết chi tiết cách ép):
 - Khởi động ở trạng thái TẮT; vòng lặp thoát ngay ở dòng đầu khi chưa bật.
 - Toàn bộ `update()` bọc `try/except`: lỗi → ghi traceback và TỰ TẮT.
 - Không bao giờ ghi `lat`/`lon` tàu bay; mọi huấn lệnh đi qua
   `bs.stack.stack(...)` và phải nằm trong danh sách lệnh cho phép.
 - `RESET`/`IC` xoá sạch state qua hook `reset` của engine.
 - Khoá API đọc từ `.env`, không bao giờ ghi vào log.

Ghi chú về cấu trúc gói: lớp Entity và các lệnh stack nằm ở `entry.py`, KHÔNG
nằm trong tệp này. Bộ dò plugin của engine import gói này dưới tên
``bluesky.plugins.webfts_atc.__init__``, khiến `__init__.py` chạy HAI lần; nếu
lớp nằm ở đây sẽ có hai singleton và lệnh stack trỏ nhầm đối tượng. Lý do đầy đủ
ở đầu `entry.py`.
"""

from .airport_model import AirportModel
from .aman_sequencer import AmanSequencer, DauVaoAman, MaTranNhieuDong
from .app_controller import AppController
from .clearance_logger import ClearanceLogger
from .config import nap_cau_hinh
from .entry import TEN_PLUGIN, WebftsAtc
from .entry_deconfliction import TachTangVao
from .flight_state import FlightState, FlightStateStore, Loai, Pha
from .holding_stack import HoldingStack

__all__ = [
    "AirportModel",
    "AmanSequencer",
    "AppController",
    "ClearanceLogger",
    "DauVaoAman",
    "FlightState",
    "FlightStateStore",
    "HoldingStack",
    "Loai",
    "MaTranNhieuDong",
    "Pha",
    "TEN_PLUGIN",
    "TachTangVao",
    "WebftsAtc",
    "init_plugin",
    "nap_cau_hinh",
]


def init_plugin():
    """Hàm khởi tạo plugin — engine nhận diện tệp này là plugin nhờ nó.

    Dựng singleton (mặc định TẮT) rồi trả về dict cấu hình. Không đăng ký
    ``update``/``reset`` qua dict: hai hàm đó đã dùng ``@core.timed_function``
    trong `entry.py`, khai báo thêm ở đây sẽ gọi trùng.
    """
    WebftsAtc()

    # Bo phat hien xung dot co LOC BAO GIA (tau bay mat dat, pheu tiep can
    # chot, CHC song song). Dang ky qua co che `replaceable` cua BlueSky nen
    # KHONG dung vao mot tep loi nao — xem dau `safety_net_cd.py`.
    #
    # Boc try/except va KHONG de loi lan ra: mot truc trac o day khong duoc
    # phep chan ca plugin, va cang khong duoc chan engine. Hong thi lui ve
    # `StateBased` goc — bao gia tro lai nhung he thong van chay.
    # `bs` nhap TRONG ham: tep nay chua nhap bluesky o pham vi module, va goi
    # ten chua nhap trong khoi `except` thi chinh khoi do lai no ra NameError
    # — loi se lan ra dung cho ma try/except dinh chan.
    import bluesky as bs
    try:
        from .safety_net_cd import _dang_ky
        lop = _dang_ky()
        bs.stack.stack(f"ECHO [webfts_atc] Safety Net: dung {lop.__name__} "
                       f"(loc bao gia tau bay mat dat).")
    except Exception as e:                                   # noqa: BLE001
        bs.stack.stack(f"ECHO [webfts_atc] KHONG bat duoc Safety Net ({e}); "
                       f"giu bo phat hien xung dot goc.")

    config = {
        "plugin_name": "WEBFTS_ATC",
        "plugin_type": "sim",
    }
    return config
