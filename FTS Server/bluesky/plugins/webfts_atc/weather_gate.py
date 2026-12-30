"""CT2 + CT3 — xử lý khi mây CB phủ CỬA VÀO (khu chờ) của một chuyến đến.

MỘT PHÉP PHÁT HIỆN, HAI NHÁNH XỬ LÝ
------------------------------------
Hai chiến thuật này hỏi **cùng một câu**: *"cửa vào mà chuyến này đang nhắm có
bị mây phủ không"*. Khác nhau ở cách trả lời:

    CT2 — có khu chờ thay thế còn thoáng  -> ĐỔI CỬA VÀO
    CT3 — không còn cửa nào thoáng        -> VÒNG CHỜ tại chỗ an toàn

Gộp vào một mô-đun vì tách ra sẽ có hai nơi cùng hỏi sổ vùng rồi tự quyết, và
hai nơi đó sẽ lệch nhau ngay lần sửa đầu tiên.

MÔ-ĐUN NÀY CHỈ QUYẾT ĐỊNH, KHÔNG THI HÀNH
------------------------------------------
Giống `weather_swing` (CT4): không phát lệnh, không chạm engine. Nhờ vậy kiểm
được bằng dữ liệu giả trong vài phần trăm giây thay vì 10 phút mỗi lượt.

BẢNG THAY THẾ LÀ SUY DIỄN — ĐÃ ĐÁNH DẤU
----------------------------------------
Đề bài nêu ba STAR chuyển tiếp cho ca thời tiết (`TEGAR 9S → DUKEK`,
`AKVUK 9T → DUKEK`, `MOXEB 9R → GUTAX`). Đối chiếu kho ngày 30/12/2026:
``9S``/``9T``/``9R`` xuất hiện **0 lần**. Không có nguồn.

Thứ CÓ là ``khu_cho.thay_the_fua`` (nguồn: *Bảng 30 + Bảng 32 + TC-06*):

    TEGAR -> UNVOR   khi KV466C hoạt động
    AKVUK -> XOBAV   khi KV88 hoạt động
    MOXEB -> GUTAX   khi MOXEB không dùng được
    VAVLA -> MEPUS   khi VVR19 hoạt động

Bảng đó viết cho ca **khu vực quân sự hoạt động**, không phải ca thời tiết.
Dùng lại cho mây là một **suy diễn**: khu chờ thay thế là chỗ khác để chờ, bất
kể vì sao chỗ cũ không dùng được — hợp lý về khai thác, nhưng điều kiện kích
hoạt và quy trình hiệp đồng có thể khác.

Người dùng chốt 30/12/2026: dùng tạm, **đánh dấu ``can_xac_nhan``**. Mọi quyết
định CT2 vì vậy mang cờ :attr:`QuyetDinhCua.can_xac_nhan` và câu lý do nói rõ
nguồn là bảng FUA — để ai đọc nhật ký cũng biết đây chưa phải quy định cho
thời tiết. Riêng ``MOXEB -> GUTAX`` thì điều kiện gốc đã là *"MOXEB không dùng
được"*, không gắn với vùng quân sự nào, nên nó KHÔNG mang cờ.
"""
from __future__ import annotations

from dataclasses import dataclass

#: Nhãn nhật ký. Khớp `WEATHER_DEVIATION` của `atwi_analyzer`; `[CB_AVOID]`
#: thì KHÔNG khớp mã nào — đã đo, xem `atwi-6-chi-so-thieu-nguon-engine`.
NHAN = "WX_AVOID"

#: Từ khoá BẮT BUỘC trong câu lý do, để bên tiêu thụ ghép `lenh + tham_so` mà
#: bỏ nhãn thì vẫn còn dấu vết thời tiết.
TU_KHOA_ATWI = "WX"

#: Điều kiện gốc của mục này KHÔNG gắn với vùng quân sự, nên dùng cho thời tiết
#: không phải suy diễn.
THAY_THE_KHONG_CAN_XAC_NHAN = frozenset({"MOXEB"})


@dataclass(frozen=True)
class QuyetDinhCua:
    """Kết quả xét một chuyến. `hanh_dong` là một trong ba giá trị dưới."""

    hanh_dong: str            # "KHONG" | "DOI_CUA" | "VONG_CHO"
    cua_moi: str = ""
    ly_do: str = ""
    can_xac_nhan: bool = False
    nhan: str = NHAN

    @property
    def phai_lam_gi(self) -> bool:
        return self.hanh_dong != "KHONG"


def ly_do_wx(diem: str, phan_con_lai: str) -> str:
    """Câu lý do bảo đảm chứa :data:`TU_KHOA_ATWI`."""
    return f"tránh {TU_KHOA_ATWI} {diem} — {phan_con_lai}"


class BoDoiCuaVIThoiTiet:
    """Xét đổi cửa vào / vòng chờ khi mây phủ khu chờ. Không tác dụng phụ.

    Bên gọi cung cấp:
      `cua_bi_phu(ten)   -> bool`   — khu chờ đó có bị mây phủ không
      `bang_thay_the()   -> dict`   — ``{điểm: {"thay_bang": ..., "khi": ...}}``

    Nhận hàm thay vì nhận sổ vùng và cấu hình: kiểm được bằng hàm giả, không
    phải dựng mô hình sân bay. Cùng lối với `weather_swing`.
    """

    def __init__(self, cua_bi_phu, bang_thay_the) -> None:
        self._phu = cua_bi_phu
        self._bang = bang_thay_the

    def _thay_the_cua(self, ten: str) -> tuple[str, str, bool]:
        """`(điểm thay thế, điều kiện gốc, có cần xác nhận)`. Rỗng nếu không có."""
        m = (self._bang() or {}).get(ten) or {}
        moi = str(m.get("thay_bang") or "").strip().upper()
        if not moi:
            return "", "", False
        return moi, str(m.get("khi") or ""), ten not in THAY_THE_KHONG_CAN_XAC_NHAN

    def xet(self, ten_cua: str, da_biet_bi_phu: bool = False) -> QuyetDinhCua:
        """Xét MỘT chuyến đang nhắm tới khu chờ `ten_cua`.

        `da_biet_bi_phu=True` nghĩa là **bên gọi đã ĐO được** điểm này nằm
        trong ổ mây, khỏi tra lại. Bắt buộc phải có lối này: `cua_bi_phu` tra
        toạ độ THEO TÊN trong kho khu chờ/lộ điểm, mà lộ điểm riêng của kịch
        bản thì không có trong kho — nó trả False ("không có toạ độ thì KHÔNG
        kết luận") và cả quyết định hoá ra "cửa đang thoáng". Đo trên
        `VVLT-WX-GATE-B`: `LT754` nằm giữa ổ mây `CB-B` mà `xet("LT754")` vẫn
        trả KHONG, nên 4 chuyến bay xuyên lõi trong im lặng.
        """
        ten = (ten_cua or "").strip().upper()
        if not ten:
            return QuyetDinhCua("KHONG", ly_do="chuyến chưa gán cửa vào")
        if not (da_biet_bi_phu or self._phu(ten)):
            return QuyetDinhCua("KHONG", ly_do=f"cửa vào {ten} đang thoáng")

        moi, dieu_kien, can_xn = self._thay_the_cua(ten)
        if not moi:
            # CT3 — không có khu chờ thay thế nào được công bố cho điểm này.
            return QuyetDinhCua(
                "VONG_CHO",
                ly_do=ly_do_wx(ten, "mây phủ cửa vào, không có khu chờ thay thế "
                                    "công bố → vòng chờ tại chỗ an toàn"),
            )
        if self._phu(moi):
            # CT3 — có khu chờ thay thế nhưng nó CŨNG bị phủ.
            return QuyetDinhCua(
                "VONG_CHO",
                ly_do=ly_do_wx(ten, f"mây phủ cả {ten} lẫn khu chờ thay thế "
                                    f"{moi} → vòng chờ tại chỗ an toàn"),
            )

        # CT2 — đổi sang cửa thay thế còn thoáng.
        ghi_chu = (f" [SUY DIỄN: bảng thay thế viết cho ca \"{dieu_kien}\", "
                   f"chưa có quy định cho thời tiết]") if can_xn else ""
        return QuyetDinhCua(
            "DOI_CUA", moi,
            ly_do=ly_do_wx(ten, f"mây phủ cửa vào → đổi sang {moi}{ghi_chu}"),
            can_xac_nhan=can_xn,
        )
