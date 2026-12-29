"""Cổng phát huấn lệnh của bộ điều hành — cooldown, hysteresis, luật cứng TC-20.

Tách khỏi `app_controller.py` theo ràng buộc "mỗi mô-đun < 500 dòng". Đây là
phần **cắt ngang**: M1–M5 và `runway_swing` đều gọi vào, nên nó được đưa vào
`AppController` bằng **lớp trộn (mixin)** chứ không bằng hợp thành — hợp thành
sẽ buộc đổi toàn bộ `ctl.phat(...)` thành `ctl.cong.phat(...)` ở năm mô-đun, mà
không thêm được tính tách bạch nào: cổng này vốn là một phần hành vi của chính bộ
điều hành, không phải một dịch vụ độc lập.

BỐN HÀNG RÀO, theo đúng thứ tự áp dụng:
 1. **Cooldown 12 s** mỗi tàu bay cho lệnh THƯỜNG (`control_params.COOLDOWN_S`).
    Lệnh KHẨN (`khan=True`) bỏ qua mốc này và chỉ còn chịu giãn cách 5 s của hàng
    rào lớp nền (`khoa_cung.giay_toi_thieu_giua_hai_huan_lenh_cung_tau`).
 2. **Hysteresis** 5 kt / 5° / 400 ft — không phát lại cùng một trị số.
 3. **Lượng tử hoá** tốc độ về bậc 10 kt (KSVKL nói tốc độ theo bậc 10 kt).
 4. **Luật cứng TC-20** cho mọi lệnh `HDG`: xem :meth:`CongPhatLenh.huong_an_toan`.

Chế độ `SHADOW`: `phat` vẫn trả True (đã QUYẾT ĐỊNH phát) nhưng lệnh không xuống
engine — nếu trả False thì mỗi tick sẽ lặp lại đúng một quyết định và nhật ký
SHADOW trở thành vô dụng.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import config as cfg
from . import traffic_view as tv
from .control_params import (
    BIEN_PHIA_NAM_NM,
    COOLDOWN_S,
    DU_BAO_LECH_S,
    GS_TOI_THIEU_KT,
    HYSTERESIS_ALT_FT,
    HYSTERESIS_HDG_DEG,
    HYSTERESIS_SPD_KT,
    KHONG_VECTOR_TRONG_NM,
)


@dataclass
class TrangThaiDieuHanh:
    """Những gì KSVKL ảo đã cấp cho một tàu bay — cho cooldown và hysteresis."""

    spd_kt: float | None = None
    hdg_deg: float | None = None
    alt_ft: float | None = None
    t_lenh_cuoi_s: float = -1.0e9
    khoa_ha_do_cao: bool = False
    muc_khoa_ft: float | None = None
    dang_vector: bool = False
    t_vector_s: float = -1.0e9
    hut_buoc: int = -1
    t_canh_bao_s: float = -1.0e9
    ghi_chu: dict[str, Any] = field(default_factory=dict)


class CongPhatLenh:
    """Cổng phát huấn lệnh. Trộn vào `AppController`, không dùng độc lập."""

    atc: Any
    so_lenh_da_phat: int
    _tt: dict[str, TrangThaiDieuHanh]

    def tt(self, callsign: str) -> TrangThaiDieuHanh:
        cs = (callsign or "").upper()
        st = self._tt.get(cs)
        if st is None:
            st = self._tt[cs] = TrangThaiDieuHanh()
        return st

    # ------------------------------------------------------------------
    # hình học đường CHC đang dùng
    # ------------------------------------------------------------------

    def _phat_duoc(self) -> bool:
        try:
            return cfg.che_do_duoc_phat_lenh(self.atc.che_do)
        except cfg.LoiCauHinh:
            return False

    def phat(
        self,
        t_sim: float,
        cs: str,
        lenh: str,
        tham_so: str,
        ly_do: str,
        khan: bool = False,
        nhan: str = "",
    ) -> bool:
        """Phát một huấn lệnh. True = đã QUYẾT ĐỊNH phát (kể cả ở SHADOW).

        `nhan` phân loại quyết định (ORBIT, HOLD, CB_AVOID...). Bản ghi CÓ nhãn
        được đẩy lên giao diện; xem `clearance_logger.dat_bo_phat`.
        """
        st = self.tt(cs)
        if not khan and (t_sim - st.t_lenh_cuoi_s) < COOLDOWN_S:
            return False
        da_phat = self.atc.phat_huan_lenh(cs, lenh, tham_so, ly_do, nhan)
        st.t_lenh_cuoi_s = t_sim
        if da_phat:
            self.so_lenh_da_phat += 1
            return True
        # SHADOW: lệnh không xuống engine nhưng quyết định là có thật — phải ghi
        # nhận, nếu không mỗi tick sẽ lặp lại đúng một quyết định.
        return not self._phat_duoc()

    def dat_spd(
        self, t_sim: float, cs: str, kt: float, ly_do: str, khan: bool = False,
        nhan: str = ""
    ) -> bool:
        st = self.tt(cs)
        # ATC nói tốc độ theo bậc 10 kt; lượng tử hoá ở đây cộng với
        # hysteresis 5 kt làm giảm hẳn số lệnh lặp khi độ trễ trôi nhẹ.
        kt = round(kt / 10.0) * 10.0
        if st.spd_kt is not None and abs(kt - st.spd_kt) < HYSTERESIS_SPD_KT:
            return False
        if self.phat(t_sim, cs, "SPD", f"{kt:.0f}", ly_do, khan, nhan):
            st.spd_kt = kt
            return True
        return False

    def dat_hdg(
        self, t_sim: float, cs: str, deg: float, ly_do: str, khan: bool = False,
        nhan: str = ""
    ) -> bool:
        st = self.tt(cs)
        deg = round(deg) % 360.0
        if st.hdg_deg is not None and tv.lech_goc(deg, st.hdg_deg) < HYSTERESIS_HDG_DEG:
            return False
        if self.phat(t_sim, cs, "HDG", f"{deg:.0f}", ly_do, khan, nhan):
            st.hdg_deg = deg
            return True
        return False

    def dat_alt(
        self, t_sim: float, cs: str, ft: float, ly_do: str, khan: bool = False,
        nhan: str = ""
    ) -> bool:
        st = self.tt(cs)
        if st.alt_ft is not None and abs(ft - st.alt_ft) < HYSTERESIS_ALT_FT:
            return False
        if self.phat(t_sim, cs, "ALT", f"{ft:.0f}", ly_do, khan, nhan):
            st.alt_ft = ft
            return True
        return False

    def dong_bo_co_waypoint_cuoi(self) -> int:
        """Đồng bộ `actwp.swlastwp` với lộ trình thật. VÁ QUANH LỖI LÕI BLUESKY.

        Gọi MỖI TICK, trả về số tàu bay đã phải sửa cờ.

        LỖI GỐC (đo 29/12/2026): `Route.direct()` — `bluesky/traffic/route.py`
        dòng 1040 — đặt `acrte.iactwp = wpidx` và cập nhật 12 trường của
        `bs.traf.actwp`, nhưng **không** đặt lại `bs.traf.actwp.swlastwp`. Cờ
        đó là bộ nhớ đệm, chỉ được `getnextwp()` ghi lại khi tàu bay đi qua một
        waypoint.

        Hậu quả: `autopilot.py` dòng 154 quyết định bằng
        ``if not bs.traf.actwp.swlastwp[i]`` chứ không hỏi lại lộ trình. Tàu
        bay nào đã từng chạm waypoint cuối (cờ bật) rồi nhận `DIRECT` nhảy
        NGƯỢC chỉ số sẽ rơi vào nhánh "đã là waypoint cuối" ngay khi tới điểm
        đó — tắt LNAV/VNAV rồi **bị xoá** vì còn trên 10 ft.

        ĐÃ ĐO trên `VVLT-ORBIT-SEQ`, chuyến `HVN1903`::

            t=2472  M4 DIRECT LT754 -> iactwp nhảy 16 -> 2
            t=2598  iactwp=2/17  swlastwp=True  lnav=True  alt=3008 ft
            t=2599  BỊ XOÁ

        Lộ trình lành lặn, còn 14 điểm phía trước, cả LNAV lẫn VNAV đang bật.
        Việc xoá do engine tự làm nên **không sinh bản ghi nào** trong nhật ký
        huấn lệnh — đừng tìm nguyên nhân ở đó.

        VÌ SAO ĐỒNG BỘ MỖI TICK, KHÔNG VÁ NGAY SAU KHI PHÁT `DIRECT`:
        `bs.stack.stack()` chỉ **xếp hàng** lệnh; nó thi hành ở `bs.sim.step()`
        kế tiếp. Bản vá đầu đặt cờ ngay trong `phat()` nên chạy TRƯỚC khi
        `DIRECT` thực sự đổi `iactwp` — nó đọc chỉ số CŨ (đang là cuối) rồi ghi
        lại đúng giá trị sai. Đã đo: vá kiểu đó không đổi gì, `swlastwp` vẫn
        `True` ở t=2598 và tàu bay vẫn bị xoá.

        Đồng bộ theo tick thì không phụ thuộc thời điểm lệnh thi hành, và tự
        chữa mọi nguồn gây lệch khác chứ không riêng `DIRECT`.

        VÌ SAO Ở ĐÂY: đề bài cấm sửa `bluesky/traffic/`. Đây là ghi vào mảng
        trạng thái của engine từ phía plugin, không đụng tệp lõi nào.

        ĐÂY LÀ VÁ QUANH, KHÔNG PHẢI SỬA GỐC. Khi nâng cấp BlueSky, kiểm xem
        `Route.direct()` đã tự đặt `swlastwp` chưa; nếu rồi thì gỡ hàm này.
        """
        try:
            import bluesky as bs
            from bluesky.traffic.route import Route
        except Exception:  # noqa: BLE001
            return 0
        sua = 0
        try:
            for idx, cs in enumerate(bs.traf.id):
                rte = Route._routes.get(cs)
                if rte is None or rte.nwp <= 0:
                    continue
                dung = bool(rte.iactwp == rte.nwp - 1)
                if bool(bs.traf.actwp.swlastwp[idx]) != dung:
                    bs.traf.actwp.swlastwp[idx] = dung
                    sua += 1
        except Exception as e:  # noqa: BLE001
            # Bắt rộng có chủ ý: vá quanh này dựa vào NỘI TẠI của engine, nên
            # một phiên bản BlueSky khác có thể đổi tên trường. Vá hỏng thì
            # quay về hành vi cũ (tàu bay có thể bị xoá) — chấp nhận được, còn
            # ném lỗi ở đây sẽ làm sập cả vòng điều hành.
            self.atc.ghi_chu_loi_va = f"{type(e).__name__}: {e}"
        return sua

    def gui_direct_lnav(self, t_sim: float, cs: str, ten_diem: str, ly_do: str,
                        nhan: str = "") -> bool:
        """`DIRECT <điểm>` rồi `LNAV ON`. Trả True nếu `DIRECT` đã đi ra.

        PHẢI CÓ CẢ HAI. Chỉ `DIRECT` thì tàu bay tới điểm đó rồi giữ nguyên
        hướng bay thẳng ra khỏi mạch, vì `LNAV` đã bị chính lệnh `HDG` trước đó
        tắt đi — bẫy đã ghi trong `HUONG_DAN_TAO_KICH_BAN.md`.

        `LNAV ON` đi với `khan=True`: nó phải ra NGAY sau `DIRECT` trong cùng
        tick, không được chờ hết cooldown 12 s — khoảng trống giữa hai lệnh
        chính là lúc tàu bay bay tự do ra khỏi mạch.

        Xoá `st.hdg_deg` để lần sau cấp `HDG` không bị hysteresis chặn nhầm:
        hướng cũ đã không còn hiệu lực sau khi LNAV bật lại.
        """
        if not self.phat(t_sim, cs, "DIRECT", ten_diem, ly_do, nhan=nhan):
            return False
        st = self.tt(cs)
        st.hdg_deg = None
        st.dang_vector = False
        self.phat(t_sim, cs, "LNAV", "ON",
                  f"Kèm DIRECT {ten_diem}: bật lại LNAV để tàu bay bám mạch",
                  khan=True, nhan=nhan)
        return True

    def huong_an_toan(self, truc: tv.TrucCHC, tb: tv.TauBay, hdg: float) -> bool:
        """Luật cứng TC-20: hướng này có giữ tàu bay ở phía NAM trục không?"""
        if truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon) <= KHONG_VECTOR_TRONG_NM:
            return False  # trong IF: bám trục tim, không vector
        du_bao = truc.du_bao_lech_nam_nm(
            tb.lat, tb.lon, hdg, max(tb.gs_kt, GS_TOI_THIEU_KT), DU_BAO_LECH_S
        )
        if du_bao >= BIEN_PHIA_NAM_NM:
            return True
        # Đang ở phía Bắc (bất thường): chỉ cho hướng ĐƯA VỀ phía Nam.
        hien_tai = truc.lech_nam_nm(tb.lat, tb.lon)
        return hien_tai < BIEN_PHIA_NAM_NM and du_bao > hien_tai

    def ghi_su_kien(self, t_sim: float, cs: str, lenh: str, tham_so: str, ly_do: str) -> None:
        """Ghi một sự kiện KHÔNG phải huấn lệnh vào nhật ký (``da_phat=False``)."""
        st_fl = self.atc.flights.lay(cs)
        self.atc.logger.ghi(
            t_sim=t_sim,
            callsign=cs,
            lenh=lenh,
            tham_so=tham_so,
            che_do=self.atc.che_do,
            da_phat=False,
            pha=st_fl.pha.value if st_fl else "",
            ly_do=ly_do,
        )

    # ------------------------------------------------------------------
    # tick
    # ------------------------------------------------------------------

