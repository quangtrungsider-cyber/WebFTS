"""Bộ điều hành tiếp cận của KSVKL ảo — điều phối M1–M5 và cổng phát huấn lệnh.

PHÂN CHIA MÔ-ĐUN (ràng buộc dự án: mỗi mô-đun < 500 dòng, kiểu hợp thành như
gói `proxy/` của WebATM)::

    app_controller.py   điều phối + cổng phát lệnh + máy trạng thái pha
    entry_deconfliction.py  M1 Entry Deconfliction
    aman_sequencer.py   M2 Dynamic AMAN (ETA_free / STA / đóng băng thứ tự)
    delay_tiers.py      M3 ba tầng điều hành theo độ trễ
    safety_net.py       M4 Final Monitor & Go-Around, M5 Tactical Safety Net
    holding_stack.py    hạ tầng tầng chờ của M3 tầng 3
    traffic_view.py     ảnh chụp traf chỉ-đọc + hình học dùng chung
    control_params.py   mọi ngưỡng điều hành, ghi rõ nguồn từng trị số

HAI NGUYÊN TẮC KHÔNG ĐƯỢC VI PHẠM
---------------------------------
1. **Không ghi trạng thái tàu bay.** Không mô-đun nào trong nhóm này gán vào
   mảng của engine. Mọi huấn lệnh đi qua đúng một cổng: :meth:`AppController.phat`
   → `WebftsAtc.phat_huan_lenh`, nơi đã ép danh sách lệnh cho phép, chế độ, hạn
   mức mỗi tick và giãn cách tối thiểu.
2. **Luật cứng TC-20 — chỉ vector về phía NAM trục tim CHC LT kéo dài.** Mọi
   lệnh `HDG` phải qua :meth:`AppController.huong_an_toan`. Phép kiểm dùng **vị
   trí dự báo** sau :data:`DU_BAO_LECH_S` giây, KHÔNG phải chiều lệch tức thời:
   đoạn bay ra của vòng chờ TEGAR (hướng ra 046°) hợp lệ vẫn trôi nhẹ về phía
   Bắc, nên cấm theo chiều lệch sẽ chặn nhầm cả phương thức công bố.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import config as cfg
from . import traffic_view as tv
from .aman_sequencer import (
    AmanSequencer,
    DauVaoAman,
    MaTranNhieuDong,
)
from .control_params import (
    BIEN_PHIA_NAM_NM,
    COOLDOWN_S,
    DU_BAO_LECH_S,
    GS_CHOT_DANH_DINH_KT,
    GS_TOI_THIEU_KT,
    HYSTERESIS_ALT_FT,
    HYSTERESIS_HDG_DEG,
    HYSTERESIS_SPD_KT,
    KHONG_VECTOR_TRONG_NM,
    M1_CHENH_CAO_FT,
    M1_CU_LY_NM,
)
from .delay_tiers import TangDieuHanh
from .entry_deconfliction import TachTangVao
from .flight_state import Loai, Pha
from .holding_stack import HoldingStack
from .safety_net import GiamSatChot, LuoiAnToan

CHUOI_PHA_ARR = (
    Pha.DUONG_DAI,
    Pha.VAO_TMC,
    Pha.MACH_IAF_IF,
    Pha.TIEP_CAN_GIUA,
    Pha.TIEP_CAN_CHOT,
    Pha.HA_CANH,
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


class AppController:
    """Điều hành tiếp cận. Gọi :meth:`tick` mỗi giây từ vòng lặp 1 Hz của plugin."""

    def __init__(self, atc: Any) -> None:
        self.atc = atc
        self.ma_tran = MaTranNhieuDong.tu_cau_hinh(atc.cau_hinh)
        self.aman = AmanSequencer(self.ma_tran)
        self.cho = HoldingStack(atc.model, atc.cau_hinh)
        self.m1 = TachTangVao(self)
        self.m3 = TangDieuHanh(self)
        self.m4 = GiamSatChot(self)
        self.m5 = LuoiAnToan(self)
        self._tt: dict[str, TrangThaiDieuHanh] = {}
        #: Callsign đã chạm bánh — loại VĨNH VIỄN khỏi danh sách đến.
        self._da_ha_canh: set[str] = set()
        self.su_kien_los: list[dict[str, Any]] = []
        self.so_lenh_da_phat = 0
        ch = atc.cau_hinh or {}
        self.tran_tmc_ft = cfg.muc_bay_ft(
            ch.get("tang_vung_troi", {}).get("muc_bay_ifr_cao_nhat_tmc"), 18000.0
        )
        ts = ch.get("tham_so_thiet_ke", {})
        self.d_giua_nm = cfg.so_dau(ts.get("doan_tiep_can_giua", {}).get("cu_ly_nm"), 5.0)
        self._chot = ts.get("doan_tiep_can_chot", {})

    # ------------------------------------------------------------------
    # vòng đời
    # ------------------------------------------------------------------

    def xoa_sach(self) -> None:
        self.aman.xoa_sach()
        self.cho.xoa_sach()
        self._tt.clear()
        self._da_ha_canh.clear()
        self.su_kien_los.clear()
        self.so_lenh_da_phat = 0

    def quen_tau_bay(self, callsign: str, t_sim: float = 0.0) -> None:
        """Tàu bay đã rời mô phỏng: trả tầng chờ (kèm step-down) và xoá state."""
        cs = (callsign or "").upper()
        self.cho.tra(cs)
        self.aman.quen(cs)
        self._tt.pop(cs, None)

    def tt(self, callsign: str) -> TrangThaiDieuHanh:
        cs = (callsign or "").upper()
        st = self._tt.get(cs)
        if st is None:
            st = self._tt[cs] = TrangThaiDieuHanh()
        return st

    # ------------------------------------------------------------------
    # hình học đường CHC đang dùng
    # ------------------------------------------------------------------

    def truc(self) -> tv.TrucCHC | None:
        """Trục tim kéo dài của đầu CHC đang hạ cánh trong cấu hình hiện tại."""
        model = self.atc.model
        if model is None:
            return None
        ha, _ = model.chc_dang_dung(self.atc.cau_hinh_chc)
        n = model.nguong(ha) if ha else None
        return tv.truc_tu_nguong(n) if n is not None else None

    def ten_if(self) -> str:
        """Lộ điểm IF của đầu CHC đang hạ cánh (Bảng 42a).

        Khoá bảng có dạng ``"23L_23R"`` và danh sách ``if`` có dạng
        ``["LT753", "LT754"]`` — vị trí trong khoá ứng với vị trí trong danh
        sách, nên 23R → LT754 và 05L → LT453 đúng như Bảng 42a.
        """
        model = self.atc.model
        if model is None:
            return ""
        ha, _ = model.chc_dang_dung(self.atc.cau_hinh_chc)
        if not ha:
            return ""
        goc = (self.atc.cau_hinh.get("mach_iaf_if", {}) or {}).get(self.atc.san_bay, {})
        for khoa, muc in goc.items():
            if khoa.startswith("_"):
                continue
            dau = khoa.split("_")
            ds_if = list(muc.get("if", ()))
            if ha in dau and len(ds_if) == len(dau):
                return str(ds_if[dau.index(ha)]).upper()
        return ""

    def cu_ly_chot_nm(self) -> float:
        """Cự ly đoạn tiếp cận chót FAP→ngưỡng (Bảng 41)."""
        ha, _ = self.atc.model.chc_dang_dung(self.atc.cau_hinh_chc)
        khoa = f"{self.atc.san_bay}_{(ha or '')[:2]}"
        return cfg.so_dau(self._chot.get(khoa, {}).get("cu_ly_nm"), 5.5)

    def cu_ly_if_nm(self) -> float:
        """Cự ly IF→ngưỡng = đoạn giữa + đoạn chót (Bảng 41)."""
        return self.d_giua_nm + self.cu_ly_chot_nm()

    def dai_toc_do(self, tb: tv.TauBay, d_thr: float) -> tuple[float, float]:
        """(trần, sàn) tốc độ theo biên dạng V4.1 — uỷ thác cho M3."""
        return self.m3.dai_toc_do(tb, d_thr)

    def tham_chieu(self, ten: str) -> str:
        """Tên lộ điểm nếu engine biết, nếu không thì ``lat,lon`` từ 97 điểm."""
        try:
            import bluesky as bs

            if ten in getattr(bs.navdb, "wpid", ()):
                return ten
        except Exception:  # noqa: BLE001 - tra navdb không được làm sập tick
            pass
        p = self.atc.model.lo_diem(ten) if self.atc.model else None
        return f"{p.lat:.7f},{p.lon:.7f}" if p is not None else ten

    # ------------------------------------------------------------------
    # cổng phát lệnh: cooldown + hysteresis + luật cứng TC-20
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
    ) -> bool:
        """Phát một huấn lệnh. True = đã QUYẾT ĐỊNH phát (kể cả ở SHADOW)."""
        st = self.tt(cs)
        if not khan and (t_sim - st.t_lenh_cuoi_s) < COOLDOWN_S:
            return False
        da_phat = self.atc.phat_huan_lenh(cs, lenh, tham_so, ly_do)
        st.t_lenh_cuoi_s = t_sim
        if da_phat:
            self.so_lenh_da_phat += 1
            return True
        # SHADOW: lệnh không xuống engine nhưng quyết định là có thật — phải ghi
        # nhận, nếu không mỗi tick sẽ lặp lại đúng một quyết định.
        return not self._phat_duoc()

    def dat_spd(
        self, t_sim: float, cs: str, kt: float, ly_do: str, khan: bool = False
    ) -> bool:
        st = self.tt(cs)
        # ATC nói tốc độ theo bậc 10 kt; lượng tử hoá ở đây cộng với
        # hysteresis 5 kt làm giảm hẳn số lệnh lặp khi độ trễ trôi nhẹ.
        kt = round(kt / 10.0) * 10.0
        if st.spd_kt is not None and abs(kt - st.spd_kt) < HYSTERESIS_SPD_KT:
            return False
        if self.phat(t_sim, cs, "SPD", f"{kt:.0f}", ly_do, khan):
            st.spd_kt = kt
            return True
        return False

    def dat_hdg(
        self, t_sim: float, cs: str, deg: float, ly_do: str, khan: bool = False
    ) -> bool:
        st = self.tt(cs)
        deg = round(deg) % 360.0
        if st.hdg_deg is not None and tv.lech_goc(deg, st.hdg_deg) < HYSTERESIS_HDG_DEG:
            return False
        if self.phat(t_sim, cs, "HDG", f"{deg:.0f}", ly_do, khan):
            st.hdg_deg = deg
            return True
        return False

    def dat_alt(
        self, t_sim: float, cs: str, ft: float, ly_do: str, khan: bool = False
    ) -> bool:
        st = self.tt(cs)
        if st.alt_ft is not None and abs(ft - st.alt_ft) < HYSTERESIS_ALT_FT:
            return False
        if self.phat(t_sim, cs, "ALT", f"{ft:.0f}", ly_do, khan):
            st.alt_ft = ft
            return True
        return False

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

    def tick(self, t_sim: float, anh: dict[str, tv.TauBay]) -> None:
        """Một lượt điều hành. Thứ tự ưu tiên: M5 → M4 → M1 → M3."""
        truc = self.truc()
        ten_if = self.ten_if()
        if truc is None or not ten_if:
            return
        arr = self._chon_arr(anh, ten_if)
        self._tra_tang_cho_bo_roi(t_sim, arr)
        self._don_chong_cho(t_sim, arr)
        self._cap_nhat_pha(t_sim, arr, truc)
        self._m2(t_sim, arr, truc, ten_if)
        da_xu_ly: set[str] = set()
        self._lnav_du_phong(t_sim, arr, da_xu_ly)
        self.m5.chay(t_sim, arr, truc, da_xu_ly)
        self.m4.chay(t_sim, arr, truc, ten_if, da_xu_ly)
        self.m1.chay(t_sim, arr, truc, da_xu_ly)
        self.m3.chay(t_sim, arr, truc, ten_if, da_xu_ly)

    def _lnav_du_phong(
        self, t_sim: float, arr: dict[str, tv.TauBay], da_xu_ly: set[str]
    ) -> None:
        """Hàng rào cuối: tàu bay không bám mạch mà cũng không ai đang dẫn nó.

        `HDG` tắt LNAV. Nếu vì bất kỳ lý do gì mà tàu bay không còn ở trong vòng
        chờ và cũng không còn trong một đợt vector, nó sẽ giữ nguyên hướng và bay
        thẳng ra khỏi vùng trời — đã đo nhiều lần trong quá trình hiệu chỉnh, xa
        nhất là **276 NM**. Lớp này trả nó về LNAV, không cần biết lỗi ở đâu.
        """
        for cs, tb in arr.items():
            if tb.lnav or cs in da_xu_ly:
                continue
            if self.cho.dang_cho(cs) or self.tt(cs).dang_vector:
                continue
            st_fl = self.atc.flights.lay(cs)
            if st_fl is not None and st_fl.pha is Pha.TIEP_CAN_HUT:
                continue
            if self.phat(
                t_sim, cs, "LNAV", "ON",
                "Dự phòng: LNAV đang TẮT mà không có vector/vòng chờ nào đang "
                "chạy — trả tàu bay về mạch bay của chính nó",
            ):
                self.tt(cs).hdg_deg = None
                da_xu_ly.add(cs)

    def _chon_arr(
        self, anh: dict[str, tv.TauBay], ten_if: str
    ) -> dict[str, tv.TauBay]:
        """Tàu bay ĐẾN còn trên không, có IF của đường CHC đang dùng trên mạch bay.

        Chuyến đã chạm bánh bị loại **vĩnh viễn**, không chỉ ở tick nó đang dưới
        10 ft. Lý do: sau khi tiếp đất, tàu bay có thể nhảy lên trên 10 ft một
        hai tick (dao động của bộ giữ độ cao), đủ để nó quay lại danh sách đến và
        ăn một lệnh `DIRECT <IF>` — đã đo: một chuyến đã hạ cánh (−60 ft) bị dẫn
        ngược lên LT754 ở 3007 ft rồi biến mất khỏi mô phỏng.
        """
        for cs, tb in anh.items():
            if tb.tren_mat_dat:
                self._da_ha_canh.add(cs)
        return {
            cs: tb
            for cs, tb in anh.items()
            if not tb.tren_mat_dat
            and cs not in self._da_ha_canh
            and (tb.chi_so_lo_diem(ten_if) >= 0 or self.cho.dang_cho(cs))
        }

    def _tra_tang_cho_bo_roi(self, t_sim: float, arr: dict[str, tv.TauBay]) -> None:
        """Trả tầng chờ của tàu bay không còn trong danh sách đến.

        Tàu bay có thể rời vòng chờ bằng nhiều đường khác ngoài `_roi_vong_cho`:
        hạ cánh xong (bị loại vì `tren_mat_dat`), đi tiếp cận hụt, hoặc M1 gỡ
        khoá rồi nó bay tiếp theo mạch. Nếu không trả tầng, **tầng ĐÁY 7000 ft bị
        giữ vĩnh viễn** và mọi chiếc còn lại không bao giờ step-down xuống được
        để đủ điều kiện rời khu chờ — đã đo: một chuyến bay 16 vòng chờ liên tục
        ở 8000 ft trong khi 7000 ft bị một chuyến ĐÃ HẠ CÁNH chiếm chỗ.
        """
        for cs in self.cho.ds_callsign():
            if cs not in arr:
                self.cho.tra(cs)

    def _don_chong_cho(self, t_sim: float, arr: dict[str, tv.TauBay]) -> None:
        """Dồn chồng chờ xuống (step-down 1000 ft) khi bên dưới trống VÀ an toàn.

        Phép kiểm an toàn xét **toàn bộ** tàu bay đến, không chỉ những chiếc đang
        chờ: mực đích phải không có chiếc nào khác trong vòng
        :data:`M1_CU_LY_NM` theo phương ngang và 1000 ft theo phương đứng.
        """
        for cs, muc in self.cho.don_chong():
            tb = arr.get(cs)
            if tb is None or not self._muc_trong_an_toan(cs, tb, arr, float(muc)):
                continue
            self.tt(cs).alt_ft = None
            if self.dat_alt(
                t_sim,
                cs,
                float(muc),
                f"M3-T3 step-down 1000 ft: tầng dưới đã trống → xuống {muc} ft",
            ):
                self.cho.dat_muc(cs, int(muc))

    def _muc_trong_an_toan(
        self,
        cs: str,
        tb: tv.TauBay,
        arr: dict[str, tv.TauBay],
        muc_ft: float,
    ) -> bool:
        """Mực ``muc_ft`` có trống (≥ 1000 ft) so với giao thông quanh đây không?"""
        for khac, t2 in arr.items():
            if khac == cs or t2.tren_mat_dat:
                continue
            if tv.cu_ly_nm(tb.lat, tb.lon, t2.lat, t2.lon) >= M1_CU_LY_NM:
                continue
            if abs(t2.alt_ft - muc_ft) < M1_CHENH_CAO_FT - tv.DUNG_SAI_CHENH_CAO_FT:
                return False
        return True

    def _dat_pha(self, st: Any, pha_dich: Pha, t_sim: float) -> None:
        """Đi tới ``pha_dich`` qua các bước hợp lệ của FSM (không nhảy cóc)."""
        if st.pha is pha_dich:
            return
        if pha_dich not in CHUOI_PHA_ARR:
            st.chuyen_pha(pha_dich, t_sim)
            return
        for p in CHUOI_PHA_ARR[: CHUOI_PHA_ARR.index(pha_dich) + 1]:
            if st.pha is pha_dich:
                return
            st.chuyen_pha(p, t_sim)

    def _cap_nhat_pha(
        self, t_sim: float, arr: dict[str, tv.TauBay], truc: tv.TrucCHC
    ) -> None:
        d_if = self.cu_ly_if_nm()
        d_fap = self.cu_ly_chot_nm()
        for cs, tb in arr.items():
            st = self.atc.flights.lay_hoac_tao(cs, t_sim, loai=Loai.ARR)
            st.loai = Loai.ARR
            st.san_bay = self.atc.san_bay
            st.chc = truc.ten
            st.hang_nhieu_dong = tb.hang_nhieu_dong
            d = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
            if self.cho.dang_cho(cs):
                self._dat_pha(st, Pha.KHU_CHO, t_sim)
            elif st.pha is not Pha.TIEP_CAN_HUT:
                if d <= d_fap:
                    self._dat_pha(st, Pha.TIEP_CAN_CHOT, t_sim)
                elif d <= d_if:
                    self._dat_pha(st, Pha.TIEP_CAN_GIUA, t_sim)
                elif d <= 60.0:
                    self._dat_pha(st, Pha.MACH_IAF_IF, t_sim)
                else:
                    self._dat_pha(st, Pha.VAO_TMC, t_sim)
            vt = self.aman.lay(cs)
            st.thu_tu_ha_canh = vt.thu_tu if vt is not None else None

    # ------------------------------------------------------------------
    # M2 — cầu nối sang aman_sequencer
    # ------------------------------------------------------------------

    def _m2(
        self, t_sim: float, arr: dict[str, tv.TauBay], truc: tv.TrucCHC, ten_if: str
    ) -> None:
        d_if_thr = self.cu_ly_if_nm()
        dau_vao: list[DauVaoAman] = []
        for cs, tb in arr.items():
            theo_mach = tb.cu_ly_con_lai_nm(ten_if)
            if theo_mach is None:
                theo_mach = max(
                    0.0, truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon) - d_if_thr
                )
            if self.cho.dang_cho(cs):
                # Còn trong vòng chờ thì còn ít nhất một vòng ≈ 4 × 60 s (đoạn ra
                # + hai nửa vòng + đoạn vào); quy ra cự ly theo tốc độ hiện tại
                # để ETA_free không nhảy bậc khi vào/ra khu chờ.
                theo_mach += max(tb.gs_kt, GS_TOI_THIEU_KT) * (4.0 * 60.0 / 3600.0)
            dau_vao.append(
                DauVaoAman(
                    callsign=cs,
                    hang=tb.hang_nhieu_dong,
                    cu_ly_toi_if_nm=theo_mach,
                    cu_ly_if_nguong_nm=d_if_thr,
                    gs_kt=tb.gs_kt,
                    alt_ft=tb.alt_ft,
                    gs_chot_kt=GS_CHOT_DANH_DINH_KT,
                    dang_cho=self.cho.dang_cho(cs),
                )
            )
        self.aman.cap_nhat(t_sim, dau_vao)

    def tom_tat(self) -> list[str]:
        dong = [self.aman.tom_tat(), self.cho.tom_tat()]
        cb = self.ma_tran.canh_bao()
        if cb:
            dong.append("CẢNH BÁO " + cb)
        dong.append(
            f"Huấn lệnh đã phát: {self.so_lenh_da_phat} · sự kiện LOS: "
            f"{len(self.su_kien_los)}"
        )
        return dong
