"""Dựng lại đường bay khi đổi hướng đường CHC — mạch IAF→IF + đoạn chót.

Tách khỏi `runway_swing.py` theo ràng buộc "mỗi mô-đun < 500 dòng": ở đó là **máy
trạng thái** và các hàng rào an toàn, ở đây là **phần dựng chuỗi huấn lệnh**.

Chuỗi trả về là danh sách ``(lệnh, tham_số, ghi_chú)`` để `runway_swing` phát
từng bước một qua cổng phát lệnh duy nhất. Thứ tự bắt buộc::

    DELRTE → ADDWPT (mạch IAF→IF) → ADDWPT (đoạn chót) → LNAV ON → VNAV ON → SPD

`SPD` phải nằm CUỐI: `DELRTE` làm tốc độ của `VNAV` rỗng, tàu bay đứng im vĩnh
viễn nếu không ép lại tốc độ mốc đầu (bẫy 4.1 của HUONG_DAN_TAO_KICH_BAN.md).
"""

from __future__ import annotations

import math
from typing import Any

from . import traffic_view as tv
from .control_params import SPD_BASE_KT, SPD_CHOT_KT, SPD_ROI_KHU_CHO_KT

#: Cao độ qua ngưỡng = cao độ ngưỡng + TCH 50 ft.
TCH_FT = 50.0

#: Số điểm nội suy trên đoạn chót khi dựng lại chặng cuối.
SO_DIEM_GLIDE = 6


class BoDungMach:
    """Dựng chuỗi huấn lệnh chuyển một tàu bay sang đầu CHC mới."""

    def __init__(self, ctl: Any, cfg_moi: str) -> None:
        self.ctl = ctl
        self.cfg_moi = cfg_moi

    def _lap_ke_hoach(self, tb: tv.TauBay) -> list[tuple[str, str, str]]:
        """Chuỗi huấn lệnh dựng lại mạch IAF→IF + đoạn chót của đầu CHC mới."""
        ctl = self.ctl
        model = ctl.atc.model
        ha_moi, _ = model.chc_dang_dung(self.cfg_moi)
        ten_if = ctl.ten_if_cua_cfg(self.cfg_moi)
        diem = self._mach_iaf_if(ha_moi, ten_if, tb)
        chot = self._doan_chot(ha_moi)
        ds: list[tuple[str, str, str]] = [
            ("DELRTE", "", "xoá mạch cũ của đầu CHC cũ"),
        ]
        for ten, alt, spd in diem:
            ds.append(
                (
                    "ADDWPT",
                    f"{ctl.tham_chieu(ten)} {alt:.0f} {spd:.0f}",
                    f"mạch IAF→IF {ha_moi} (Bảng 42a): {ten} @{alt:.0f} ft",
                )
            )
        for lat, lon, alt, spd in chot:
            ds.append(
                (
                    "ADDWPT",
                    f"{lat:.7f},{lon:.7f} {alt:.0f} {spd:.0f}",
                    f"đoạn tiếp cận chót {ha_moi} @{alt:.0f} ft",
                )
            )
        ds.append(("LNAV", "ON", "bật lại dẫn đường ngang theo mạch mới"))
        ds.append(("VNAV", "ON", "bật lại biên dạng hạ độ cao"))
        # Bẫy 4.1: sau `DELRTE`, `VNAV` không lấy được tốc độ → tàu bay đứng im.
        # Phải ép `SPD` bằng tốc độ mốc đầu ngay sau `VNAV ON`.
        spd_dau = diem[0][2] if diem else SPD_ROI_KHU_CHO_KT
        ds.append(
            (
                "SPD",
                f"{spd_dau:.0f}",
                "ép tốc độ mốc đầu (sau DELRTE, VNAV không tự lấy được tốc độ)",
            )
        )
        return ds

    def _mach_iaf_if(
        self, ha_moi: str, ten_if: str, tb: tv.TauBay
    ) -> list[tuple[str, float, float]]:
        """Các lộ điểm của mạch IAF→IF đầu mới, bỏ những điểm tàu bay đã qua."""
        ctl = self.ctl
        model = ctl.atc.model
        ds_mach = [
            m for m in model.mach_iaf_if(ha_moi) if not m.get("do_cao_la_toi_thieu")
        ]
        if not ds_mach:
            return []
        khu = ctl.cho.chon_diem(tb, ctl.atc.trang_thai_fua)
        ten_iaf = khu.diem if khu is not None else ""
        chon = next((m for m in ds_mach if m.get("iaf") == ten_iaf), None)
        if chon is None:
            chon = min(ds_mach, key=lambda m: float(m.get("cu_ly_nm", 1e9)))
        ra: list[tuple[str, float, float]] = []
        for q in chon.get("qua", ()):
            ten = str(q.get("diem", "")).upper()
            alt = q.get("do_cao_ft", q.get("do_cao_toi_thieu_ft"))
            if alt is None:
                continue  # không có cao độ công bố → KHÔNG bịa
            ra.append((ten, float(alt), float(q.get("toc_do_toi_da_kt") or SPD_ROI_KHU_CHO_KT)))
        ts = (ctl.atc.cau_hinh or {}).get("tham_so_thiet_ke", {})
        ra.append(
            (
                ten_if,
                float(ts.get("do_cao_if_ft", {}).get("gia_tri", 3000)),
                SPD_BASE_KT,
            )
        )
        return ra

    def _doan_chot(self, ha_moi: str) -> list[tuple[float, float, float, float]]:
        """Đoạn FAP → ngưỡng → chạy xả, dựng từ hình học ngưỡng và Bảng 41."""
        ctl = self.ctl
        n = ctl.atc.model.nguong(ha_moi)
        if n is None:
            return []
        ts = (ctl.atc.cau_hinh or {}).get("tham_so_thiet_ke", {})
        d_chot = ctl.cu_ly_chot_cua(ha_moi)
        alt_fap = float(ts.get("do_cao_fap_ft", {}).get("gia_tri", 2000))
        alt_thr = n.cao_do_m * 3.280839895 + TCH_FT
        truc_ra = (n.huong_thuc_deg + 180.0) % 360.0
        ra: list[tuple[float, float, float, float]] = []
        fap = _diem_sau((n.lat, n.lon), truc_ra, d_chot)
        ra.append((fap[0], fap[1], alt_fap, SPD_BASE_KT))
        for k in range(1, SO_DIEM_GLIDE + 1):
            frac = k / (SO_DIEM_GLIDE + 1)
            p = _diem_sau((n.lat, n.lon), truc_ra, d_chot * (1.0 - frac))
            ra.append(
                (p[0], p[1], alt_thr + (alt_fap - alt_thr) * (1.0 - frac), SPD_CHOT_KT)
            )
        ra.append((n.lat, n.lon, alt_thr, SPD_CHOT_KT))
        # Điểm chạy xả SAU ngưỡng, ghim 0 ft: tàu bay phải tiếp đất và dừng hẳn,
        # và lộ điểm cuối phải nằm xa hơn sự kiện cuối cùng cần đo (bẫy 4.1).
        for d, v in ((0.15, SPD_CHOT_KT - 20.0), (0.60, 60.0)):
            p = _diem_sau((n.lat, n.lon), n.huong_thuc_deg, d)
            ra.append((p[0], p[1], 0.0, v))
        return ra

    # ------------------------------------------------------------------


def _diem_sau(
    goc: tuple[float, float], brg_deg: float, d_nm: float
) -> tuple[float, float]:
    """Điểm cách ``goc`` một cự ly ``d_nm`` theo phương vị ``brg_deg``."""
    r = 3440.065
    p1, l1 = math.radians(goc[0]), math.radians(goc[1])
    th, dr = math.radians(brg_deg), d_nm / r
    p2 = math.asin(
        math.sin(p1) * math.cos(dr) + math.cos(p1) * math.sin(dr) * math.cos(th)
    )
    l2 = l1 + math.atan2(
        math.sin(th) * math.sin(dr) * math.cos(p1),
        math.cos(dr) - math.sin(p1) * math.sin(p2),
    )
    return math.degrees(p2), math.degrees(l2)
