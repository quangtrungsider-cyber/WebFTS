"""Ảnh chụp giao thông CHỈ-ĐỌC và hình học dùng chung cho lớp điều hành.

VÌ SAO TÁCH RIÊNG MÔ-ĐUN NÀY
----------------------------
 - `aman_sequencer` (M2) và `app_controller` (M1/M3/M4/M5) cần **cùng một** phép
   đo: cự ly còn lại trên mạch bay tới IF, và độ lệch so với trục tim CHC kéo
   dài. Nhân đôi hai phép đo ở hai nơi là cách chắc chắn nhất để chúng lệch
   nhau rồi cãi nhau giữa lúc chạy.
 - Mô-đun này **chỉ đọc** `bs.traf`. Nó cố ý KHÔNG import `bluesky.stack`, nên
   không thể phát lệnh; và nó không gán vào bất kỳ mảng nào của engine, nên
   hàng rào "KHÔNG BAO GIỜ ghi thẳng lat/lon/alt/hdg" ở đây được bảo đảm bằng
   **cấu trúc**, không phải bằng kỷ luật của người viết.
 - Ràng buộc dự án: mỗi mô-đun < 500 dòng. Gộp ba phần này vào
   `app_controller.py` thì vượt.

QUY ƯỚC DẤU "PHÍA NAM" (luật cứng TC-20)
----------------------------------------
Trục tim CHC kéo dài được mô tả bằng :class:`TrucCHC`. Độ lệch dương = **phía
Nam** trục, với mọi đầu CHC, kể cả 05L (hướng ngược 23R). Dấu được suy ra từ
hình học chứ không gán tay: pháp tuyến "Nam" là cái trong hai pháp tuyến
``truc_ra ± 90°`` có thành phần hướng Bắc âm.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .airport_model import cu_ly_nm, phuong_vi_deg

M_SANG_FT = 3.280839895
MS_SANG_KT = 1.0 / 0.514444
M_SANG_NM = 1.0 / 1852.0

#: Dưới ngưỡng này coi là đã chạm bánh / đang lăn, KHÔNG tính vào phân cách trên
#: không (bẫy đo đạc 4.4 của HUONG_DAN_TAO_KICH_BAN.md: coi tàu đã hạ cánh là
#: "đang tiếp cận" từng báo sai 49 cặp xung đột).
CAO_DO_COI_LA_MAT_DAT_FT = 10.0

#: Ngưỡng MTOW phân hạng nhiễu động, ICAO Doc 4444 mục 4.9.1 (kg).
MTOW_LIGHT_KG = 7_000.0
MTOW_HEAVY_KG = 136_000.0

#: Dung sai khi so chênh cao với mốc 1000 ft. BẮT BUỘC, không phải nới lỏng.
#: Hai nguồn sai số cộng lại:
#:  1. Engine lưu độ cao bằng MÉT; 1000 ft = 304,8 m, và 4267.2 − 3962.4 cho ra
#:     304.79999999999995 → đổi sang ft được 999.9999999999998.
#:  2. Bộ giữ độ cao của engine dao động quanh `selalt` vài feet.
#: Đo thật trên kịch bản ứng suất: một cặp ĐÚNG 1000 ft hiển thị **989,7 ft**.
#: Với dung sai 10 ft, cặp đó vẫn bị tính là xung đột → M5 phát `ALT +1000` cho
#: chiếc dưới, đẩy nó LÊN đúng mực của chiếc trên; lượt chạy đầu sinh 1216 "LOS"
#: giả ngay từ giây 2. 50 ft cho dư 5× biên sai số đo được.
DUNG_SAI_CHENH_CAO_FT = 50.0

#: Hạng "Super"/J không định nghĩa theo MTOW mà theo danh mục loại tàu bay.
LOAI_HANG_J = frozenset({"A388", "A225", "A124"})


def lech_goc(a: float, b: float) -> float:
    """Độ lệch hướng tuyệt đối giữa hai hướng (0–180°)."""
    return abs(((a - b + 180.0) % 360.0) - 180.0)


@dataclass(frozen=True)
class TauBay:
    """Ảnh chụp một tàu bay tại một tick. Bất biến — không trả về mảng engine."""

    callsign: str
    idx: int
    loai_tb: str
    lat: float
    lon: float
    alt_ft: float
    hdg_deg: float
    trk_deg: float
    cas_kt: float
    tas_kt: float
    gs_kt: float
    vs_fpm: float
    mtow_kg: float
    lnav: bool
    vnav: bool
    lo_diem: tuple[tuple[str, float, float, float, float], ...] = ()
    iactwp: int = -1

    @property
    def tren_mat_dat(self) -> bool:
        return self.alt_ft < CAO_DO_COI_LA_MAT_DAT_FT

    @property
    def hang_nhieu_dong(self) -> str:
        """Hạng nhiễu động J/H/M/L theo MTOW đọc từ BADA (ICAO Doc 4444 4.9.1).

        Lấy từ MTOW thật trong bộ hệ số BADA của dự án chứ không từ bảng gõ tay:
        bảng gõ tay là một nguồn số liệu nữa phải bảo trì, và sẽ lặng lẽ sai khi
        kịch bản dùng loại tàu bay chưa có trong bảng.
        """
        if self.loai_tb.upper() in LOAI_HANG_J:
            return "J"
        if self.mtow_kg <= 0.0:
            return ""
        if self.mtow_kg < MTOW_LIGHT_KG:
            return "L"
        if self.mtow_kg >= MTOW_HEAVY_KG:
            return "H"
        return "M"

    def ten_lo_diem(self) -> tuple[str, ...]:
        return tuple(w[0] for w in self.lo_diem)

    def chi_so_lo_diem(self, ten: str) -> int:
        """Chỉ số lộ điểm theo tên trên mạch bay, hoặc -1."""
        t = (ten or "").strip().upper()
        for i, w in enumerate(self.lo_diem):
            if w[0] == t:
                return i
        return -1

    def cu_ly_con_lai_nm(self, den_ten: str = "") -> float | None:
        """Cự ly còn lại **dọc theo mạch bay** tới lộ điểm ``den_ten``.

        ``den_ten`` rỗng = tới lộ điểm cuối. Trả None nếu không có mạch bay,
        hoặc lộ điểm đã nằm phía sau tàu bay.
        """
        if not self.lo_diem:
            return None
        i_dau = max(0, self.iactwp)
        if i_dau >= len(self.lo_diem):
            return None
        i_cuoi = len(self.lo_diem) - 1 if not den_ten else self.chi_so_lo_diem(den_ten)
        if i_cuoi < i_dau:
            return None
        tong = cu_ly_nm(self.lat, self.lon, self.lo_diem[i_dau][1], self.lo_diem[i_dau][2])
        for i in range(i_dau, i_cuoi):
            a, b = self.lo_diem[i], self.lo_diem[i + 1]
            tong += cu_ly_nm(a[1], a[2], b[1], b[2])
        return tong

    def da_qua(self, ten: str) -> bool:
        """True nếu lộ điểm ``ten`` có trên mạch nhưng đã nằm phía sau."""
        i = self.chi_so_lo_diem(ten)
        return i >= 0 and self.iactwp > i


@dataclass(frozen=True)
class TrucCHC:
    """Trục tim một đầu đường CHC kéo dài, kèm quy ước dấu "phía Nam"."""

    ten: str
    lat: float
    lon: float
    huong_vao_deg: float  # hướng tàu bay bay trên đoạn chót (vd 234,07 cho 23R)

    @property
    def truc_ra_deg(self) -> float:
        """Hướng trục KÉO DÀI tính từ ngưỡng ra phía tàu bay đến."""
        return (self.huong_vao_deg + 180.0) % 360.0

    @property
    def dau_nam(self) -> int:
        """+1 nếu bên PHẢI của trục kéo dài là phía Nam, -1 nếu bên trái."""
        return 1 if math.cos(math.radians(self.truc_ra_deg + 90.0)) < 0.0 else -1

    def lech_nam_nm(self, lat: float, lon: float) -> float:
        """Độ lệch so với trục kéo dài; **dương = phía Nam**, âm = phía Bắc."""
        d = cu_ly_nm(self.lat, self.lon, lat, lon)
        brg = phuong_vi_deg(self.lat, self.lon, lat, lon)
        return self.dau_nam * d * math.sin(math.radians(brg - self.truc_ra_deg))

    def toc_do_lech_nam(self, hdg_deg: float, gs_kt: float) -> float:
        """Tốc độ dịch về phía Nam (NM/h) khi bay theo hướng ``hdg_deg``."""
        return self.dau_nam * gs_kt * math.sin(math.radians(hdg_deg - self.truc_ra_deg))

    def du_bao_lech_nam_nm(
        self, lat: float, lon: float, hdg_deg: float, gs_kt: float, t_s: float
    ) -> float:
        """Độ lệch Nam dự báo sau ``t_s`` giây nếu giữ nguyên hướng."""
        return self.lech_nam_nm(lat, lon) + self.toc_do_lech_nam(hdg_deg, gs_kt) * (
            t_s / 3600.0
        )

    def huong_lech_ve_nam(self, hdg_goc_deg: float, goc_deg: float) -> float:
        """Hướng lệch ``goc_deg`` khỏi ``hdg_goc_deg`` **ra xa trục, về phía Nam**.

        Chọn trong hai ứng viên ``hdg ± goc`` cái làm độ lệch Nam TĂNG. Nhờ vậy
        quy tắc "chỉ vector về phía Nam" đúng cho cả 23R lẫn 05L mà không phải
        viết hai nhánh.

        CHÚ Ý: dấu của ``goc_deg`` KHÔNG đảo chiều chọn — hàm luôn lấy phía Nam.
        Muốn quay về trục thì gọi :meth:`huong_ve_truc`. Lần đầu hiện thực đã
        dùng ``goc_deg`` âm ở đây để "cắt lại vào mạch" và đo được hậu quả: tàu
        bay bị đẩy thêm 30° ra phía Nam mỗi lần, 5/7 chuyến không bao giờ quay
        lại được IF.
        """
        a = (hdg_goc_deg + goc_deg) % 360.0
        b = (hdg_goc_deg - goc_deg) % 360.0
        return a if self.toc_do_lech_nam(a, 1.0) >= self.toc_do_lech_nam(b, 1.0) else b

    def huong_ve_truc(self, hdg_goc_deg: float, goc_deg: float) -> float:
        """Hướng lệch ``goc_deg`` khỏi ``hdg_goc_deg`` **về phía trục** (cắt lại).

        Ngược lại với :meth:`huong_lech_ve_nam`: lấy ứng viên làm độ lệch Nam
        GIẢM. Vẫn phải qua phép kiểm luật cứng TC-20 trước khi phát, vì hướng này
        về bản chất là hướng tiến về (và có thể vượt qua) trục tim.
        """
        a = (hdg_goc_deg + goc_deg) % 360.0
        b = (hdg_goc_deg - goc_deg) % 360.0
        return a if self.toc_do_lech_nam(a, 1.0) <= self.toc_do_lech_nam(b, 1.0) else b

    def cu_ly_toi_nguong_nm(self, lat: float, lon: float) -> float:
        return cu_ly_nm(self.lat, self.lon, lat, lon)


def truc_tu_nguong(nguong: Any) -> TrucCHC:
    """Dựng :class:`TrucCHC` từ một :class:`airport_model.NguongCHC`."""
    return TrucCHC(
        ten=nguong.ten,
        lat=nguong.lat,
        lon=nguong.lon,
        huong_vao_deg=float(nguong.huong_thuc_deg),
    )


# ---------------------------------------------------------------------------
# chụp ảnh traf
# ---------------------------------------------------------------------------


def _mang(doi_tuong: Any, ten: str, idx: int, mac_dinh: float = 0.0) -> float:
    """Đọc một phần tử mảng của engine, không bao giờ ném."""
    try:
        m = getattr(doi_tuong, ten, None)
        if m is None:
            return mac_dinh
        return float(m[idx])
    except (IndexError, TypeError, ValueError):
        return mac_dinh


def _co(doi_tuong: Any, ten: str, idx: int) -> bool:
    try:
        return bool(getattr(doi_tuong, ten)[idx])
    except (AttributeError, IndexError, TypeError):
        return False


def _mach_bay(ap: Any, callsign: str, idx: int) -> tuple[tuple, int]:
    """(danh sách lộ điểm, chỉ số lộ điểm đang bay tới) của một tàu bay.

    Lộ điểm trả về dạng ``(tên, lat, lon, alt_ft, spd_kt)``; alt/spd = -1 khi
    engine ghi "không khống chế" (giá trị âm trong `Route`).
    """
    rte = None
    try:
        rte = ap.route[idx]
    except (AttributeError, IndexError, TypeError):
        rte = None
    if rte is None:
        try:
            from bluesky.traffic.route import Route

            rte = Route._routes.get(callsign)
        except Exception:  # noqa: BLE001 - thiếu mạch bay không được làm sập tick
            rte = None
    if rte is None or not getattr(rte, "wplat", None):
        return (), -1
    ds = []
    for i in range(len(rte.wplat)):
        alt = float(rte.wpalt[i])
        spd = float(rte.wpspd[i])
        ds.append(
            (
                str(rte.wpname[i]).upper(),
                float(rte.wplat[i]),
                float(rte.wplon[i]),
                alt * M_SANG_FT if alt >= 0.0 else -1.0,
                spd * MS_SANG_KT if spd >= 0.0 else -1.0,
            )
        )
    return tuple(ds), int(getattr(rte, "iactwp", -1))


def chup(traf: Any) -> dict[str, TauBay]:
    """Ảnh chụp toàn bộ tàu bay đang có. Khoá = callsign viết hoa."""
    ra: dict[str, TauBay] = {}
    if traf is None:
        return ra
    ds_id = list(getattr(traf, "id", ()) or ())
    ap = getattr(traf, "ap", None)
    perf = getattr(traf, "perf", None)
    for i, cs in enumerate(ds_id):
        cs = str(cs).upper()
        lo_diem, iactwp = _mach_bay(ap, cs, i) if ap is not None else ((), -1)
        try:
            loai = str(traf.type[i]).upper()
        except (AttributeError, IndexError, TypeError):
            loai = ""
        ra[cs] = TauBay(
            callsign=cs,
            idx=i,
            loai_tb=loai,
            lat=_mang(traf, "lat", i),
            lon=_mang(traf, "lon", i),
            alt_ft=_mang(traf, "alt", i) * M_SANG_FT,
            hdg_deg=_mang(traf, "hdg", i),
            trk_deg=_mang(traf, "trk", i),
            cas_kt=_mang(traf, "cas", i) * MS_SANG_KT,
            tas_kt=_mang(traf, "tas", i) * MS_SANG_KT,
            gs_kt=_mang(traf, "gs", i) * MS_SANG_KT,
            vs_fpm=_mang(traf, "vs", i) * M_SANG_FT * 60.0,
            mtow_kg=_mang(perf, "mmax", i) if perf is not None else 0.0,
            lnav=_co(traf, "swlnav", i),
            vnav=_co(traf, "swvnav", i),
            lo_diem=lo_diem,
            iactwp=iactwp,
        )
    return ra


def _chenh_cao_nho_nhat_ft(a: TauBay, b: TauBay, du_bao_s: float) -> float:
    """Chênh cao NHỎ NHẤT của một cặp trong khoảng ``[0, du_bao_s]`` giây.

    ``du_bao_s = 0`` trả về chênh cao hiện tại. Với ``du_bao_s > 0``, ngoại suy
    tuyến tính theo tốc độ lên/xuống: nếu hai hiệu số đầu–cuối trái dấu thì hai
    tàu bay cắt mực nhau trong khoảng đó, chênh cao nhỏ nhất bằng 0.
    """
    d0 = a.alt_ft - b.alt_ft
    if du_bao_s <= 0.0:
        return abs(d0)
    d1 = d0 + (a.vs_fpm - b.vs_fpm) * (du_bao_s / 60.0)
    if d0 * d1 < 0.0:
        return 0.0
    return min(abs(d0), abs(d1))


def cap_gan_nhau(
    anh: dict[str, TauBay],
    cu_ly_toi_da_nm: float,
    chenh_cao_toi_da_ft: float,
    chi_tren_khong: bool = True,
    du_bao_s: float = 0.0,
) -> list[tuple[str, str, float, float]]:
    """Các cặp tàu bay trong tầm ``cu_ly_toi_da_nm`` và ``chenh_cao_toi_da_ft``.

    Trả về ``(callsign_a, callsign_b, cự_ly_nm, chênh_cao_ft)`` sắp theo cự ly
    tăng dần. ``chi_tren_khong`` loại tàu bay đã chạm bánh — bẫy đo đạc 4.4.
    Mốc chênh cao được nới :data:`DUNG_SAI_CHENH_CAO_FT` (xem giải thích ở đó).

    ``du_bao_s > 0`` chuyển phép so chênh cao sang **dự báo**: cặp nào đang khép
    mực và sẽ xuống dưới mốc trong ``du_bao_s`` giây cũng được trả về. Cần cho M1:
    điều kiện nguyên văn "< 6 NM VÀ < 1000 ft" chỉ đúng vào lúc phân cách đã mất
    rồi — đã đo, cặp cách nhau 0,45 NM khép mực từ 1000 ft xuống 759 ft trước khi
    M1 kịp phát `ALT`.
    """
    ds = [
        t
        for t in anh.values()
        if not (chi_tren_khong and t.tren_mat_dat)
    ]
    ds.sort(key=lambda t: t.callsign)
    nguong_cao = chenh_cao_toi_da_ft - DUNG_SAI_CHENH_CAO_FT
    ra: list[tuple[str, str, float, float]] = []
    for i in range(len(ds)):
        for j in range(i + 1, len(ds)):
            a, b = ds[i], ds[j]
            dh = _chenh_cao_nho_nhat_ft(a, b, du_bao_s)
            if dh >= nguong_cao:
                continue
            d = cu_ly_nm(a.lat, a.lon, b.lat, b.lon)
            if d < cu_ly_toi_da_nm:
                ra.append((a.callsign, b.callsign, d, dh))
    ra.sort(key=lambda x: x[2])
    return ra
