"""Trừu tượng hoá sân bay cho KSVKL ảo — tra cứu lộ điểm, ngưỡng CHC, khu chờ.

Thiết kế cho VVLT trước, nhưng mọi thứ đọc từ `configs/lt_tsn_v41_rules.json`
nên VVTS (và sân bay khác) chỉ cần thêm mục trong tệp cấu hình, không sửa mã.

Mô-đun này KHÔNG phụ thuộc `bluesky`: nó chỉ đọc dữ liệu. Nhờ vậy test tra cứu
chạy được mà không phải dựng engine, và lớp này không thể vô tình phát lệnh.

Cảnh báo về dữ liệu đã nạp sẵn (xem `_canh_bao_lech_noi_bo` trong rules):
 - Ngưỡng CHC **VVLT** đối chiếu khớp với Phụ lục A trong phạm vi 0,08 m.
 - Ngưỡng CHC **VVTS** mâu thuẫn tới **69,18 m** tại RW07R giữa Bảng 7 và Phụ
   lục A của cùng một tài liệu. :meth:`AirportModel.canh_bao` trả về các cảnh
   báo đó để lớp trên quyết định có dùng hay không.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

BAN_KINH_TRAI_DAT_NM = 3440.065


@dataclass(frozen=True)
class LoDiem:
    """Một lộ điểm WGS-84."""

    ten: str
    lat: float
    lon: float
    nhom: str = ""
    stt_phu_luc_A: int | None = None


@dataclass(frozen=True)
class NguongCHC:
    """Ngưỡng một đầu đường CHC."""

    ten: str
    san_bay: str
    lat: float
    lon: float
    cao_do_m: float
    huong_thuc_deg: float
    huong_tu_deg: float | None
    dai_m: float | None
    rong_m: float | None
    can_xac_nhan: bool = False
    ly_do_can_xac_nhan: str = ""


@dataclass(frozen=True)
class KhuCho:
    """Khu chờ (vòng chờ) — cửa vào TMC, đường dài ACC, hoặc tiếp cận hụt."""

    diem: str
    loai: str  # 'cua_vao_tmc' | 'duong_dai_acc' | 'tiep_can_hut'
    san_bay: str = ""
    cua_vao: str = ""
    huong_vao_deg: float | None = None
    phia_cho: str = ""  # 'TRAI' | 'PHAI' | ''
    do_cao_tu_ft: int | None = None
    do_cao_den: str = ""
    toc_do_toi_da_kt_ias: int | None = None
    don_vi_kiem_soat: str = ""
    lat: float | None = None
    lon: float | None = None
    can_xac_nhan: bool = False
    ly_do_can_xac_nhan: str = ""
    nguon: str = ""


@dataclass(frozen=True)
class CauHinhCHC:
    """Một cấu hình khai thác đường CHC của cả cụm (C1–C4)."""

    ma: str
    ten: str
    danh_dinh: bool
    ha_canh: dict[str, str] = field(default_factory=dict)  # ICAO -> đường CHC
    cat_canh: dict[str, str] = field(default_factory=dict)
    suy_luan: bool = False
    suy_tu: str = ""
    nguon: str = ""


def cu_ly_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Cự ly vòng lớn (NM) theo công thức haversine."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * BAN_KINH_TRAI_DAT_NM * math.asin(min(1.0, math.sqrt(a)))


def phuong_vi_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Phương vị thực ban đầu (độ, 0–360) từ điểm 1 tới điểm 2."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360.0


class AirportModel:
    """Tra cứu dữ liệu sân bay từ bộ quy tắc đã nạp.

    Dựng bằng :meth:`tu_cau_hinh`, truyền vào dict mà
    :func:`config.nap_cau_hinh` trả về.
    """

    def __init__(self, icao: str, cau_hinh: dict[str, Any]) -> None:
        self.icao = icao.upper()
        self._cau_hinh = cau_hinh
        self._san_bay: dict[str, Any] = cau_hinh.get("san_bay", {}).get(self.icao, {})
        if not self._san_bay:
            raise KeyError(f"Bộ quy tắc không có sân bay {self.icao!r}")

        self._lo_diem: dict[str, LoDiem] = {}
        for ten, p in cau_hinh.get("lo_diem", {}).items():
            try:
                self._lo_diem[ten.upper()] = LoDiem(
                    ten=ten.upper(),
                    lat=float(p["lat"]),
                    lon=float(p["lon"]),
                    nhom=str(p.get("nhom", "")),
                    stt_phu_luc_A=p.get("stt_phu_luc_A"),
                )
            except (KeyError, TypeError, ValueError) as e:
                raise ValueError(f"Lộ điểm {ten!r} sai định dạng: {e}") from e

        self._nguong = self._dung_nguong()
        self._khu_cho = self._dung_khu_cho()
        self._cau_hinh_chc = self._dung_cau_hinh_chc()

    # -- dựng --------------------------------------------------------------

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: dict[str, Any], icao: str = "VVLT") -> AirportModel:
        return cls(icao, cau_hinh)

    def _dung_nguong(self) -> dict[str, NguongCHC]:
        ra: dict[str, NguongCHC] = {}
        for ten, n in self._san_bay.get("nguong_chc", {}).items():
            if ten.startswith("_"):
                continue
            kt = n.get("kich_thuoc_m") or [None, None]
            ra[ten.upper()] = NguongCHC(
                ten=ten.upper(),
                san_bay=self.icao,
                lat=float(n["lat"]),
                lon=float(n["lon"]),
                cao_do_m=float(n["cao_do_m"]),
                huong_thuc_deg=float(n["huong_thuc_deg"]),
                huong_tu_deg=(
                    float(n["huong_tu_deg"])
                    if n.get("huong_tu_deg") is not None
                    else None
                ),
                dai_m=kt[0],
                rong_m=kt[1] if len(kt) > 1 else None,
                can_xac_nhan=bool(n.get("can_xac_nhan", False)),
                ly_do_can_xac_nhan=str(n.get("ly_do", "")),
            )
        return ra

    def _dung_khu_cho(self) -> dict[str, KhuCho]:
        """Gom cả ba loại khu chờ, lọc theo sân bay khi mục có ghi sân bay.

        Khoá là ``<DIEM>`` cho khu chờ cửa vào/ACC. Khu chờ tiếp cận hụt dùng
        cùng điểm với khu chờ cửa vào (AKVUK) nên được gắn hậu tố
        ``#tiep_can_hut`` để không ghi đè nhau.
        """
        goc = self._cau_hinh.get("khu_cho", {})
        ra: dict[str, KhuCho] = {}

        for diem, h in goc.get("cua_vao_tmc", {}).items():
            if diem.startswith("_"):
                continue
            if h.get("san_bay", "").upper() != self.icao:
                continue
            ra[diem.upper()] = KhuCho(
                diem=diem.upper(),
                loai="cua_vao_tmc",
                san_bay=self.icao,
                cua_vao=str(h.get("cua_vao", "")),
                huong_vao_deg=h.get("huong_vao_deg"),
                phia_cho=str(h.get("phia_cho", "")),
                do_cao_tu_ft=h.get("do_cao_tu_ft"),
                do_cao_den=str(h.get("do_cao_den", "")),
                toc_do_toi_da_kt_ias=h.get("toc_do_toi_da_kt_ias"),
                don_vi_kiem_soat="TMC",
                nguon=str(h.get("nguon", "")),
                **self._toa_do_neu_co(diem),
            )

        acc = goc.get("duong_dai_acc", {})
        hinh_hoc_thieu = acc.get("_hinh_hoc_can_xac_nhan", {})
        for diem, h in acc.items():
            if diem.startswith("_") or not h.get("co_khu_cho"):
                continue
            ra[diem.upper()] = KhuCho(
                diem=diem.upper(),
                loai="duong_dai_acc",
                do_cao_den=str(h.get("do_cao_tu", "")),
                don_vi_kiem_soat=str(acc.get("_don_vi_kiem_soat", "ACC")),
                can_xac_nhan=bool(hinh_hoc_thieu.get("can_xac_nhan", False)),
                ly_do_can_xac_nhan=str(hinh_hoc_thieu.get("ly_do", "")),
                nguon=str(h.get("nguon", "")),
                **self._toa_do_neu_co(diem),
            )

        for diem, h in goc.get("tiep_can_hut", {}).items():
            if diem.startswith("_"):
                continue
            if h.get("san_bay", "").upper() != self.icao:
                continue
            ra[f"{diem.upper()}#tiep_can_hut"] = KhuCho(
                diem=diem.upper(),
                loai="tiep_can_hut",
                san_bay=self.icao,
                phia_cho=str(h.get("phia_cho", "")),
                do_cao_tu_ft=h.get("do_cao_ft"),
                toc_do_toi_da_kt_ias=h.get("toc_do_toi_da_kt"),
                nguon=str(h.get("nguon", "")),
                **self._toa_do_neu_co(diem),
            )
        return ra

    def _toa_do_neu_co(self, ten: str) -> dict[str, float | None]:
        p = self._lo_diem.get(ten.upper())
        return {"lat": p.lat, "lon": p.lon} if p else {"lat": None, "lon": None}

    def _dung_cau_hinh_chc(self) -> dict[str, CauHinhCHC]:
        ra: dict[str, CauHinhCHC] = {}
        for ma, c in self._cau_hinh.get("cau_hinh_chc", {}).items():
            if ma.startswith("_"):
                continue
            ha, cat = {}, {}
            for icao in ("VVLT", "VVTS"):
                if icao in c:
                    if c[icao].get("ha_canh"):
                        ha[icao] = c[icao]["ha_canh"]
                    if c[icao].get("cat_canh"):
                        cat[icao] = c[icao]["cat_canh"]
            ra[ma.upper()] = CauHinhCHC(
                ma=ma.upper(),
                ten=str(c.get("ten", ma)),
                danh_dinh=bool(c.get("danh_dinh", False)),
                ha_canh=ha,
                cat_canh=cat,
                suy_luan=bool(c.get("suy_luan", False)),
                suy_tu=str(c.get("suy_tu", "")),
                nguon=str(c.get("nguon", "")),
            )
        return ra

    # -- tra cứu -----------------------------------------------------------

    @property
    def ten_lo_diem(self) -> frozenset[str]:
        return frozenset(self._lo_diem)

    def so_lo_diem(self) -> int:
        return len(self._lo_diem)

    def lo_diem(self, ten: str) -> LoDiem | None:
        """Lộ điểm theo tên, hoặc None. KHÔNG đoán tên gần đúng."""
        return self._lo_diem.get((ten or "").strip().upper())

    def nguong(self, chc: str) -> NguongCHC | None:
        return self._nguong.get((chc or "").strip().upper())

    @property
    def danh_sach_chc(self) -> tuple[str, ...]:
        return tuple(sorted(self._nguong))

    def khu_cho(self, diem: str, loai: str = "") -> KhuCho | None:
        """Khu chờ tại ``diem``. ``loai='tiep_can_hut'`` lấy khu chờ tiếp cận hụt."""
        key = (diem or "").strip().upper()
        if loai == "tiep_can_hut":
            key += "#tiep_can_hut"
        return self._khu_cho.get(key)

    def danh_sach_khu_cho(self, loai: str = "") -> tuple[KhuCho, ...]:
        ds = tuple(self._khu_cho.values())
        if loai:
            ds = tuple(h for h in ds if h.loai == loai)
        return tuple(sorted(ds, key=lambda h: (h.loai, h.diem)))

    def cau_hinh_chc(self, ma: str) -> CauHinhCHC | None:
        return self._cau_hinh_chc.get((ma or "").strip().upper())

    @property
    def danh_sach_cau_hinh(self) -> tuple[str, ...]:
        return tuple(sorted(self._cau_hinh_chc))

    def chc_dang_dung(self, ma_cau_hinh: str) -> tuple[str | None, str | None]:
        """(đường CHC hạ cánh, đường CHC cất cánh) của sân bay này trong cấu hình."""
        c = self.cau_hinh_chc(ma_cau_hinh)
        if c is None:
            return None, None
        return c.ha_canh.get(self.icao), c.cat_canh.get(self.icao)

    def mach_iaf_if(self, chc: str) -> tuple[dict[str, Any], ...]:
        """Các mạch IAF→IF công bố cho đầu đường CHC (Bảng 42a)."""
        goc = self._cau_hinh.get("mach_iaf_if", {}).get(self.icao, {})
        chc = (chc or "").strip().upper()
        for khoa, muc in goc.items():
            if khoa.startswith("_"):
                continue
            if chc in khoa.split("_"):
                return tuple(muc.get("mach", ()))
        return ()

    def tiep_can_hut(self, chc: str) -> dict[str, Any] | None:
        """Phương thức tiếp cận hụt công bố cho đầu đường CHC (Bảng 42)."""
        goc = self._cau_hinh.get("tiep_can_hut_cong_bo", {}).get(self.icao, {})
        chc = (chc or "").strip().upper()
        for khoa, muc in goc.items():
            if khoa.startswith("_"):
                continue
            if chc in khoa.split("_"):
                return muc
        return None

    def thay_the_fua(self, diem: str) -> str | None:
        """Khu chờ thay thế khi khu vực quân sự hoạt động (Bảng 30/32, TC-06)."""
        muc = self._cau_hinh.get("khu_cho", {}).get("thay_the_fua", {})
        h = muc.get((diem or "").strip().upper())
        return h.get("thay_bang") if isinstance(h, dict) else None

    # -- hình học ----------------------------------------------------------

    def cu_ly_toi_nm(self, ten_a: str, ten_b: str) -> float | None:
        a, b = self.lo_diem(ten_a), self.lo_diem(ten_b)
        if a is None or b is None:
            return None
        return cu_ly_nm(a.lat, a.lon, b.lat, b.lon)

    def phuong_vi_toi_deg(self, ten_a: str, ten_b: str) -> float | None:
        a, b = self.lo_diem(ten_a), self.lo_diem(ten_b)
        if a is None or b is None:
            return None
        return phuong_vi_deg(a.lat, a.lon, b.lat, b.lon)

    # -- minh bạch dữ liệu -------------------------------------------------

    def canh_bao(self) -> tuple[str, ...]:
        """Mọi cảnh báo `can_xac_nhan` chạm tới sân bay này.

        Lớp trên PHẢI xem đây trước khi dùng số liệu cho phép đo phân cách.
        """
        ra: list[str] = []
        phap_ly = self._cau_hinh.get("trang_thai_phap_ly", {})
        if phap_ly.get("can_xac_nhan"):
            ra.append(f"[hồ sơ] {phap_ly.get('ghi_chu', '')}")

        lech = self._san_bay.get("nguong_chc", {}).get("_canh_bao_lech_noi_bo")
        if isinstance(lech, dict) and lech.get("can_xac_nhan"):
            ra.append(f"[ngưỡng CHC {self.icao}] {lech.get('noi_dung', '')}")

        for n in self._nguong.values():
            if n.can_xac_nhan:
                ra.append(f"[ngưỡng {n.ten}] {n.ly_do_can_xac_nhan}")

        nd = self._cau_hinh.get("phan_cach", {}).get("nhieu_dong_vmc", {})
        if nd.get("_can_xac_nhan"):
            ra.append(f"[phân cách nhiễu động] {nd.get('_ly_do', '')}")

        for h in self._khu_cho.values():
            if h.can_xac_nhan:
                ra.append(f"[khu chờ {h.diem}] {h.ly_do_can_xac_nhan}")

        for c in self._cau_hinh_chc.values():
            if c.suy_luan:
                ra.append(f"[cấu hình {c.ma}] suy luận: {c.suy_tu}")
        return tuple(ra)

    def thieu_lo_diem(self, ten: Iterable[str]) -> tuple[str, ...]:
        """Những tên trong ``ten`` KHÔNG có trong bộ lộ điểm."""
        return tuple(sorted(t.upper() for t in ten if t.upper() not in self._lo_diem))

    def __repr__(self) -> str:
        return (
            f"AirportModel({self.icao!r}: {len(self._lo_diem)} lộ điểm, "
            f"{len(self._nguong)} ngưỡng CHC, {len(self._khu_cho)} khu chờ)"
        )
