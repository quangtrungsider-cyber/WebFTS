"""CT4 — quyết định đổi đầu đường CHC khi mây CB chắn trục tiếp cận cuối.

MÔ-ĐUN NÀY CHỈ QUYẾT ĐỊNH, KHÔNG THI HÀNH
------------------------------------------
Không gọi `swing.yeu_cau()`, không phát lệnh, không chạm engine. Nó trả lời
đúng một câu: *"lúc này có nên đổi đầu CHC vì thời tiết không, và vì sao"*.
Phần thi hành để `app_controller` nối vào sau.

Tách ra vì CT4 là chiến thuật **rủi ro nhất** trong bốn chiến thuật thời tiết:
nó đổi cấu hình đường CHC của cả sân, kéo theo mọi chuyến đang tiếp cận. Một
quyết định sai ở đây tốn hơn nhiều so với một lần vector tránh sai. Logic thuần
thì kiểm được trọn vẹn bằng đồng hồ giả, không cần dựng mô phỏng.

CHỐNG DAO ĐỘNG LÀ LÝ DO CHÍNH MÔ-ĐUN NÀY TỒN TẠI
-------------------------------------------------
Người dùng nêu rõ tình huống phải chặn (28/12/2026): *"tránh trường hợp bạn chỉ
kéo lướt ổ mây ngang qua đường băng để đặt sang chỗ khác mà hệ thống đã vội đảo
đầu CHC"*. Ổ mây là thứ người trực **kéo bằng chuột**; trên đường kéo nó quét
qua đủ thứ. Phản ứng tức thì với trạng thái tức thì là sai về bản chất.

Ba hàng rào, theo thứ tự:

 1. **Chắn LIÊN TỤC ≥ `GIAY_CHAN_TOI_THIEU`** — một lần ngắt là đồng hồ về 0.
    Đây là hàng rào chính, chặn đúng ca kéo lướt.
 2. **Đầu đối diện phải THÔNG** — đổi sang một đầu cũng bị chắn là vô nghĩa.
 3. **Nguội `GIAY_NGUOI_SAU_DOI`** sau mỗi lần đổi — chặn đảo qua đảo lại khi
    ổ mây nằm vắt giữa hai trục.

ĐỒNG HỒ LÀ THỜI GIAN SIM, KHÔNG PHẢI THỜI GIAN THẬT
----------------------------------------------------
Mọi mốc tính theo `t_sim`. Ở `DTMULT 20` thì 10 giây sim trôi qua trong nửa
giây thật — nếu đếm bằng đồng hồ thật thì ngưỡng chống dao động sẽ chặt gấp 20
lần ở chế độ chạy nhanh và lỏng gấp 20 lần khi chạy chậm.
"""
from __future__ import annotations

from dataclasses import dataclass, field

#: Mây phải chắn trục tiếp cận cuối LIÊN TỤC bao nhiêu giây sim thì mới đổi.
#: Đề bài Milestone 2 chốt 10 giây.
GIAY_CHAN_TOI_THIEU = 10.0

#: Sau một lần đổi, không xét đổi tiếp trong bao lâu (giây sim).
#:
#: Không lấy nhỏ hơn: một lần đổi đầu CHC kéo theo `DELRTE`/`ADDWPT` cho mọi
#: chuyến đang tiếp cận, và `runway_swing` còn có pha TRANSITION_GAP. Đảo lại
#: trước khi pha đó xong là trộn hai nhóm vào nhau.
GIAY_NGUOI_SAU_DOI = 120.0

#: Nhãn nhật ký. `WX_AVOID` khớp `WEATHER_DEVIATION` của `atwi_analyzer`;
#: `[CB_AVOID]` thì KHÔNG khớp mã nào — đã đo, xem `atwi-6-chi-so-thieu-nguon-engine`.
NHAN = "WX_AVOID"


@dataclass
class _DongHoChan:
    """Theo dõi một trục bị chắn liên tục bao lâu."""

    t_bat_dau_s: float | None = None
    t_moi_nhat_s: float = 0.0

    def cap_nhat(self, t_sim: float, dang_chan: bool) -> float:
        """Trả về số giây đã chắn LIÊN TỤC. 0 nếu đang thông."""
        if not dang_chan:
            self.t_bat_dau_s = None
            return 0.0
        if self.t_bat_dau_s is None:
            self.t_bat_dau_s = t_sim
        self.t_moi_nhat_s = t_sim
        return max(0.0, t_sim - self.t_bat_dau_s)


@dataclass(frozen=True)
class QuyetDinh:
    """Kết quả một lượt xét. `nen_doi=False` luôn kèm `ly_do` đọc được."""

    nen_doi: bool
    cfg_moi: str = ""
    ly_do: str = ""
    giay_da_chan: float = 0.0
    nhan: str = NHAN


class BoDoiDauVIThoiTiet:
    """Xét đổi đầu CHC vì thời tiết. Gọi mỗi tick; không có tác dụng phụ.

    Bên gọi cung cấp hai hàm kiểm:
      `truc_thong(cfg) -> bool`  — trục tiếp cận cuối của cấu hình đó có thông
      `co_may()       -> bool`  — hiện có ổ mây nào đang bật không

    Nhận hàm thay vì nhận sổ vùng: phép kiểm "trục có thông" cần hình học của
    cấu hình CHC, mà thứ đó nằm ở `app_controller`. Truyền hàm vào thì mô-đun
    này kiểm được bằng hàm giả, không phải dựng cả mô hình sân bay.
    """

    def __init__(self, giay_chan_toi_thieu: float = GIAY_CHAN_TOI_THIEU,
                 giay_nguoi: float = GIAY_NGUOI_SAU_DOI) -> None:
        self.giay_chan_toi_thieu = float(giay_chan_toi_thieu)
        self.giay_nguoi = float(giay_nguoi)
        self._dong_ho: dict[str, _DongHoChan] = {}
        self.t_doi_gan_nhat_s: float | None = None
        #: Lý do lần từ chối gần nhất — để `VATC_STATUS` giải trình được.
        self.ly_do_cuoi: str = ""

    def dat_lai(self) -> None:
        """Xoá mọi đồng hồ. Gọi khi `RESET` hoặc khi đổi sân bay."""
        self._dong_ho.clear()
        self.t_doi_gan_nhat_s = None
        self.ly_do_cuoi = ""

    def giay_da_chan(self, cfg: str) -> float:
        d = self._dong_ho.get(cfg)
        return 0.0 if d is None or d.t_bat_dau_s is None else \
            max(0.0, d.t_moi_nhat_s - d.t_bat_dau_s)

    def xet(self, t_sim: float, cfg_hien_tai: str, cfg_doi_dien: str,
            truc_thong, co_may) -> QuyetDinh:
        """Một lượt xét. Trả `QuyetDinh`, KHÔNG thi hành gì."""
        d = self._dong_ho.setdefault(cfg_hien_tai, _DongHoChan())
        dang_chan = not truc_thong(cfg_hien_tai)
        giay = d.cap_nhat(t_sim, dang_chan)

        # Trục đối diện cũng phải có đồng hồ riêng: nếu sau này nó bị chắn thì
        # ta cần biết đã bao lâu, chứ không bắt đầu đếm lại từ đầu.
        self._dong_ho.setdefault(cfg_doi_dien, _DongHoChan()).cap_nhat(
            t_sim, not truc_thong(cfg_doi_dien)
        )

        def _khong(ly_do: str) -> QuyetDinh:
            self.ly_do_cuoi = ly_do
            return QuyetDinh(False, "", ly_do, giay)

        if not dang_chan:
            return _khong("trục tiếp cận cuối đang thông")
        if not co_may():
            # Trục bị chắn nhưng KHÔNG phải do mây (ví dụ một vùng cấm vừa bật)
            # thì đổi đầu CHC không phải cách xử lý — đó là việc của lớp tránh
            # vùng cấm. CT4 chỉ nói về thời tiết.
            return _khong("trục bị chắn nhưng không có ổ mây nào — không phải việc của CT4")
        if giay < self.giay_chan_toi_thieu:
            return _khong(
                f"mới chắn {giay:.0f}s < {self.giay_chan_toi_thieu:.0f}s — "
                f"có thể chỉ là ổ mây đang được kéo ngang"
            )
        if self.t_doi_gan_nhat_s is not None and \
                (t_sim - self.t_doi_gan_nhat_s) < self.giay_nguoi:
            con = self.giay_nguoi - (t_sim - self.t_doi_gan_nhat_s)
            return _khong(f"vừa đổi đầu, còn nguội {con:.0f}s")
        if not truc_thong(cfg_doi_dien):
            return _khong(
                f"đầu đối diện {cfg_doi_dien} cũng bị chắn — đổi sang cũng vô ích"
            )

        self.ly_do_cuoi = ""
        return QuyetDinh(
            True, cfg_doi_dien,
            f"mây chắn trục {cfg_hien_tai} liên tục {giay:.0f}s "
            f"(≥ {self.giay_chan_toi_thieu:.0f}s), đầu {cfg_doi_dien} thông",
            giay,
        )

    def da_doi(self, t_sim: float) -> None:
        """Bên gọi báo lại SAU KHI đổi thành công, để bắt đầu đếm nguội.

        Tách khỏi `xet()` có chủ ý: `xet()` không được có tác dụng phụ, nếu
        không thì mỗi lần hỏi "có nên đổi không" đã tự coi như đã đổi — và
        `VATC_STATUS` gọi để báo cáo cũng sẽ làm hỏng trạng thái.
        """
        self.t_doi_gan_nhat_s = float(t_sim)
        self._dong_ho.clear()
