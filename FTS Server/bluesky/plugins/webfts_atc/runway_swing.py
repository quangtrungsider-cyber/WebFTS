"""Đổi hướng/cấu hình đường CHC giữa chừng — C2 (hạ 23R) ↔ C1 (hạ 05L).

MÁY TRẠNG THÁI::

    NORMAL ──VATC_SWING_RWY──► DRAINING_OLD_RWY ──hết Last ARR──► TRANSITION_GAP
                                                   ──trống đủ lâu──► ACTIVE_NEW_RWY
                                                   ──hết chuyến cũ──► NORMAL

ĐẶC ĐIỂM V4.1 ĐƯỢC TẬN DỤNG
---------------------------
STAR và khu chờ cửa vào **giữ nguyên** khi đổi hướng: cả bốn cấu hình C1–C4 đều
dùng chung ba cửa vào TEGAR/DUKEK/AKVUK ở 7000 ft – FL120 (Bảng 38), và STAR dẫn
tới chính các cửa đó. Chỉ có **mạch IAF → IF** (Bảng 42a), **đoạn tiếp cận
giữa/chót** và **SID** là đổi. Nên việc đổi hướng không phải dựng lại cả đường
bay từ đầu: giữ nguyên phần STAR đã bay, chỉ nối lại từ mạch IAF→IF trở đi.

HAI RỦI RO LỚN NHẤT VÀ CÁCH CHẶN
--------------------------------
1. **Xung đột đối đầu.** Hai đầu CHC ngược hướng nhau 180°, nên trong lúc chuyển
   tiếp sẽ có tàu bay đang tiếp cận 23R (từ Đông Bắc, hướng 234°) và tàu bay đang
   dựng mạch về 05L (từ Tây Nam, hướng 054°). Ba lớp chặn:
   - **Last ARR**: chuyến đã vào trong :data:`LAST_ARR_NM` được coi là **đã cam
     kết**, tiếp tục hạ đầu cũ, KHÔNG đổi. Đổi mạch cho một chuyến đang ở 8 NM
     chính là tạo ra cú quay đầu ngay trên trục tiếp cận.
   - Mạch IAF→IF của 05L (Bảng 42a R14: TEGAR → LT461 → LT460 → LT453) đi vòng
     **phía Nam** sân bay, trong khi chặng chót 23R nằm phía Đông Bắc — hai luồng
     không chồng nhau về hình học.
   - **TRANSITION_GAP**: sau khi Last ARR cuối cùng chạm bánh còn phải trống
     :data:`GIAY_TRONG_S` giây nữa mới kích hoạt đầu mới.
2. **Tàu bay mất đường bay giữa chừng.** `DELRTE` xoá sạch mạch; nếu chuỗi
   `ADDWPT` chưa kịp nạp xong mà engine tới lộ điểm cuối thì tàu bay bị xoá. Vì
   vậy chuỗi dựng lại phát bằng lệnh **khẩn** (bỏ qua cooldown 12 s, chỉ còn giãn
   cách 5 s của hàng rào lớp nền) và `DELRTE` là bước ĐẦU TIÊN ngay trước
   `ADDWPT` đầu tiên, không để trống lâu.
"""

from __future__ import annotations

from typing import Any

from . import traffic_view as tv
from .airport_model import cu_ly_nm
from .flight_state import Pha
from .swing_route import BoDungMach

PHA_NORMAL = "NORMAL"
PHA_DRAINING = "DRAINING_OLD_RWY"
PHA_GAP = "TRANSITION_GAP"
PHA_ACTIVE_NEW = "ACTIVE_NEW_RWY"

#: Trong cự ly này, chuyến đến coi như **đã cam kết** đầu CHC cũ (Last ARR).
LAST_ARR_NM = 15.0

#: Vùng còn chuyển được sang đầu mới (NM). Trên mức này cũng chuyển được, chỉ là
#: dư địa còn nhiều hơn; dưới 15 NM là Last ARR.
VUNG_CHUYEN_NM = 45.0

#: Thời gian trống bắt buộc sau khi Last ARR cuối cùng chạm bánh (giây).
#: KHÔNG có trong hồ sơ V4.1 — tham số kỹ thuật, chọn 60 s bằng đúng một đoạn bay
#: ra của vòng chờ, đủ để tàu bay cuối thoát ly đường CHC và để chuỗi `ADDWPT`
#: của nhóm chuyển đầu kịp nạp xong.
GIAY_TRONG_S = 60.0

#: Bán kính HÀNH LANG ĐỐI ĐẦU quanh mỗi ngưỡng (NM).
#:
#: Đây là hàng rào chống rủi ro lớn nhất của cả mô-đun. Tại VVLT, **23R và 05L là
#: hai đầu CỦA CÙNG MỘT dải**: đo từ Bảng 5, hai ngưỡng cách nhau 2,162 NM và
#: hướng thực ngược nhau (234,07° / 54,06°). Một chuyến tiếp cận chót 23R và một
#: chuyến tiếp cận chót 05L **bay thẳng vào nhau trên cùng một trục** — không
#: phải "hợp luồng theo góc" mà đối đầu 180°, nên không có phân cách ngang nào
#: cứu được. Phân tách duy nhất còn hiệu lực là **không bao giờ cho hai hành lang
#: cùng có tàu bay**. Lấy bằng :data:`LAST_ARR_NM`: đúng bằng vùng mà một chuyến
#: đã cam kết chiếm giữ.
HANH_LANG_DOI_DAU_NM = LAST_ARR_NM


class BoDoiChieuCHC:
    """Đổi hướng đường CHC động. Dựng với tham chiếu ngược tới bộ điều hành."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl
        self.pha: str = PHA_NORMAL
        self.cfg_cu: str = ""
        self.cfg_moi: str = ""
        self.emergency: bool = False
        self.t_yeu_cau_s: float = 0.0
        self.t_het_last_arr_s: float | None = None
        #: Chuyến đã cam kết đầu CHC cũ.
        self.last_arr: set[str] = set()
        #: Chuyến phải dựng lại mạch về đầu mới → bước đang làm.
        self.dang_chuyen: dict[str, int] = {}
        #: Chuyến đã dựng XONG mạch đầu mới — không còn là nguy cơ đối đầu.
        self.da_chuyen: set[str] = set()
        self._ke_hoach: dict[str, list[tuple[str, str, str]]] = {}
        #: Chuyến đã nhận lệnh giữ mực vì hành lang đối đầu còn tàu bay.
        self._da_chan: set[str] = set()
        #: Lý do chặn lật cấu hình đã ghi nhật ký gần nhất (chống spam mỗi tick).
        self._ly_do_chan: str | None = None

    # ------------------------------------------------------------------
    # vòng đời
    # ------------------------------------------------------------------

    def xoa_sach(self) -> None:
        self.pha = PHA_NORMAL
        self.cfg_cu = self.cfg_moi = ""
        self.emergency = False
        self.last_arr.clear()
        self.dang_chuyen.clear()
        self.da_chuyen.clear()
        self._ke_hoach.clear()
        self._da_chan.clear()
        self.t_het_last_arr_s = None
        self._ly_do_chan = None

    @property
    def dang_doi_chieu(self) -> bool:
        return self.pha in (PHA_DRAINING, PHA_GAP)

    # ------------------------------------------------------------------
    # lệnh VATC_SWING_RWY
    # ------------------------------------------------------------------

    def yeu_cau(
        self, ma_cfg: str, emergency: bool, t_sim: float, anh: dict[str, tv.TauBay]
    ) -> tuple[bool, str]:
        """Nhận yêu cầu đổi cấu hình. Trả về ``(thành công, thông điệp)``."""
        ctl = self.ctl
        model = ctl.atc.model
        if model is None:
            return False, "Chưa nạp được mô hình sân bay"
        moi = (ma_cfg or "").strip().upper()
        if model.cau_hinh_chc(moi) is None:
            return False, (
                f"Cấu hình {moi!r} không có. Hợp lệ: "
                + ", ".join(model.danh_sach_cau_hinh)
            )
        cu = ctl.atc.cau_hinh_chc
        if moi == cu:
            return False, f"Đang khai thác {cu} rồi, không có gì để đổi"
        if self.dang_doi_chieu:
            return False, f"Đang trong giai đoạn {self.pha}, chờ hoàn tất rồi hãy đổi"

        truc_cu = ctl.truc_cua_cfg(cu)
        if truc_cu is None:
            return False, f"Không dựng được trục đầu CHC của cấu hình {cu}"

        self.cfg_cu, self.cfg_moi = cu, moi
        self.emergency = bool(emergency)
        self.t_yeu_cau_s = t_sim
        self.t_het_last_arr_s = None
        self.last_arr.clear()
        self.dang_chuyen.clear()
        self._ke_hoach.clear()
        self._da_chan.clear()

        arr = ctl.chon_arr_cua(anh, ctl.ten_if_cua_cfg(cu))
        for cs, tb in arr.items():
            d = truc_cu.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
            if d < LAST_ARR_NM and not self.emergency:
                self.last_arr.add(cs)
            else:
                self.dang_chuyen[cs] = 0
        self.pha = PHA_DRAINING

        ha_cu, _ = model.chc_dang_dung(cu)
        ha_moi, cat_moi = model.chc_dang_dung(moi)
        dong = [
            f"[webfts_atc] ĐỔI ĐẦU CHC {cu} → {moi}: hạ {ha_cu} → {ha_moi}, "
            f"cất → {cat_moi or '?'}. Giai đoạn {PHA_DRAINING}.",
            f"Last ARR (< {LAST_ARR_NM:g} NM, tiếp tục hạ {ha_cu}): "
            + (", ".join(sorted(self.last_arr)) or "không có"),
            f"Chuyển sang mạch IAF→IF của {ha_moi}: "
            + (", ".join(sorted(self.dang_chuyen)) or "không có"),
            "STAR và khu chờ cửa vào GIỮ NGUYÊN (Bảng 38 dùng chung cho C1–C4); "
            "chỉ đổi mạch IAF→IF, đoạn tiếp cận giữa/chót và SID.",
        ]
        if self.emergency:
            dong.append(
                "emergency=1: KHÔNG giữ Last ARR — mọi chuyến đang tiếp cận đầu cũ "
                "đều phải đi tiếp cận hụt công bố rồi xếp lại theo đầu mới."
            )
        if self.emergency:
            for cs in list(self.dang_chuyen):
                st_fl = ctl.atc.flights.lay(cs)
                tb = arr.get(cs)
                if st_fl is None or tb is None:
                    continue
                if truc_cu.cu_ly_toi_nguong_nm(tb.lat, tb.lon) < LAST_ARR_NM:
                    st_fl.chuyen_pha(Pha.TIEP_CAN_HUT, t_sim)
        return True, "\n".join(dong)

    # ------------------------------------------------------------------
    # phân nhóm theo đầu CHC
    # ------------------------------------------------------------------

    def phan_nhom(
        self, anh: dict[str, tv.TauBay]
    ) -> list[tuple[tv.TrucCHC, str, dict[str, tv.TauBay]]]:
        """Chia tàu bay thành các nhóm, mỗi nhóm một đầu CHC.

        Ngoài giai đoạn chuyển tiếp chỉ có **một** nhóm. Trong giai đoạn chuyển
        tiếp có hai: Last ARR theo đầu cũ, phần còn lại theo đầu mới. Nhờ vậy
        M3/M4 của mỗi nhóm làm việc với đúng trục và đúng IF của nó, còn M1/M5
        vẫn quét trên TOÀN BỘ tàu bay (xung đột không phân biệt nhóm).
        """
        ctl = self.ctl
        if not self.dang_doi_chieu:
            truc = ctl.truc()
            ten_if = ctl.ten_if()
            if truc is None or not ten_if:
                return []
            return [(truc, ten_if, ctl.chon_arr_cua(anh, ten_if))]

        ra: list[tuple[tv.TrucCHC, str, dict[str, tv.TauBay]]] = []
        for ma_cfg, thuoc_nhom in (
            (self.cfg_cu, lambda cs: cs in self.last_arr),
            (self.cfg_moi, lambda cs: cs not in self.last_arr),
        ):
            truc = ctl.truc_cua_cfg(ma_cfg)
            ten_if = ctl.ten_if_cua_cfg(ma_cfg)
            if truc is None or not ten_if:
                continue
            nhom = {
                cs: tb
                for cs, tb in ctl.chon_arr_cua(anh, ten_if).items()
                if thuoc_nhom(cs)
            }
            if nhom:
                ra.append((truc, ten_if, nhom))
        return ra

    # ------------------------------------------------------------------
    # tick
    # ------------------------------------------------------------------

    def tick(
        self, t_sim: float, anh: dict[str, tv.TauBay], da_xu_ly: set[str]
    ) -> None:
        if self.pha == PHA_NORMAL:
            return
        # Last ARR được coi là "đã xong" khi CHẠM BÁNH, không phải khi biến mất
        # khỏi ảnh chụp: engine giữ tàu bay trong `bs.traf` cả sau khi hạ cánh,
        # nên lọc theo `set(anh)` thì bảng Last ARR KHÔNG BAO GIỜ rỗng và máy
        # trạng thái kẹt vĩnh viễn ở DRAINING — đã đo: 4 chuyến hạ xong từ giây
        # 490 mà tới giây 951 vẫn báo "còn 2 Last ARR".
        self.last_arr = {
            cs
            for cs in self.last_arr
            if cs in anh and not anh[cs].tren_mat_dat
        }
        for cs in list(self.dang_chuyen):
            if cs not in anh:
                self.dang_chuyen.pop(cs, None)
                self._ke_hoach.pop(cs, None)
        self.da_chuyen &= set(anh)
        if self.pha == PHA_DRAINING:
            # Dựng lại mạch TRƯỚC hàng rào chặn đối đầu. Hàng rào đưa tàu bay vào
            # `da_xu_ly`, nên nếu chạy trước thì nó bỏ đói chính chuỗi `ADDWPT`
            # đang dựng dở — đã đo: một chuyến mới nạp 5/16 bước thì bị hàng rào
            # chiếm suất lệnh suốt 620 giây, mạch kết thúc giữa đoạn chót và
            # engine xoá nó ở giây 955.
            self._dung_lai_mach(t_sim, anh, da_xu_ly)
            self._chan_doi_dau(t_sim, anh, da_xu_ly)
            if not self.last_arr:
                self.pha = PHA_GAP
                self.t_het_last_arr_s = t_sim
                self.ctl.ghi_su_kien(
                    t_sim, "", "SWING", PHA_GAP,
                    f"Last ARR cuối cùng đã rời đầu {self.cfg_cu}; chờ trống "
                    f"{GIAY_TRONG_S:.0f} s trước khi kích hoạt {self.cfg_moi}",
                )
        elif self.pha == PHA_GAP:
            self._dung_lai_mach(t_sim, anh, da_xu_ly)
            self._chan_doi_dau(t_sim, anh, da_xu_ly)
            if t_sim - (self.t_het_last_arr_s or t_sim) < GIAY_TRONG_S:
                return
            rong, ai = self._hanh_lang_rong(anh)
            if not rong:
                # Hàng rào ĐỘC LẬP với Last ARR: dù bảng Last ARR đã rỗng (tàu bay
                # có thể biến mất khỏi bảng vì nhiều lý do khác ngoài chạm bánh),
                # vẫn không lật cấu hình khi hành lang còn tàu bay.
                self._bao_cho_hanh_lang(t_sim, ai)
                return
            self._kich_hoat_dau_moi(t_sim)
        elif self.pha == PHA_ACTIVE_NEW and not self.dang_chuyen:
            self.pha = PHA_NORMAL
            self.ctl.ghi_su_kien(
                t_sim, "", "SWING", PHA_NORMAL,
                f"Mọi chuyến đã chuyển xong sang {self.cfg_moi}; về trạng thái bình thường",
            )

    def _kich_hoat_dau_moi(self, t_sim: float) -> None:
        self.ctl.atc.cau_hinh_chc = self.cfg_moi
        self.pha = PHA_ACTIVE_NEW
        ha, cat = self.ctl.atc.model.chc_dang_dung(self.cfg_moi)
        self.ctl.ghi_su_kien(
            t_sim, "", "SWING", PHA_ACTIVE_NEW,
            f"Kích hoạt cấu hình {self.cfg_moi}: hạ {ha}, cất {cat}",
        )

    # ------------------------------------------------------------------
    # chặn xung đột ĐỐI ĐẦU — rủi ro lớn nhất của giai đoạn chuyển tiếp
    # ------------------------------------------------------------------

    def _nguong_hai_dau(self) -> list[tuple[str, float, float]]:
        """(tên, lat, lon) của ngưỡng hạ cánh ở cả cấu hình cũ và cấu hình mới."""
        model = self.ctl.atc.model
        if model is None:
            return []
        ra: list[tuple[str, float, float]] = []
        for ma in (self.cfg_cu, self.cfg_moi):
            ha, _ = model.chc_dang_dung(ma)
            n = model.nguong(ha or "")
            if n is not None:
                ra.append((n.ten, n.lat, n.lon))
        return ra

    def _hanh_lang_rong(self, anh: dict[str, tv.TauBay]) -> tuple[bool, list[str]]:
        """Hành lang quanh CẢ HAI ngưỡng có rỗng tàu bay trên không không?

        Hàng rào ĐỘC LẬP với bảng Last ARR: bảng đó có thể rỗng vì tàu bay biến
        mất khỏi mô phỏng chứ không phải vì đã hạ cánh, nên không được tin nó một
        mình. Phép kiểm này đo thẳng từ vị trí.

        **Chỉ đếm tàu bay CÒN THUỘC ĐẦU CŨ.** Chuyến đã (hoặc đang) chuyển mạch
        sang đầu mới thì bay CÙNG CHIỀU với đầu mới, nên nó không phải nguy cơ đối
        đầu — nó chính là luồng mà cấu hình mới phục vụ. Bản đầu đếm tất cả và đã
        đo được hậu quả: nhóm chuyển đầu tiến vào hành lang 15 NM của chính 05L
        rồi **tự chặn lệnh lật cấu hình của mình**, nên máy trạng thái kẹt ở
        TRANSITION_GAP suốt cả lượt chạy — 8/8 chuyến vẫn hạ đúng đầu của mình
        (vì mạch bay đã dựng lại xong) nhưng `cau_hinh_chc` không bao giờ được
        cập nhật sang C1.
        """
        diem = self._nguong_hai_dau()
        ai = sorted(
            cs
            for cs, tb in anh.items()
            if not tb.tren_mat_dat
            and cs not in self.dang_chuyen
            and cs not in self.da_chuyen
            and any(
                cu_ly_nm(tb.lat, tb.lon, lat, lon) <= HANH_LANG_DOI_DAU_NM
                for _, lat, lon in diem
            )
        )
        return (not ai), ai

    def _bao_cho_hanh_lang(self, t_sim: float, ai: list[str]) -> None:
        """Ghi nhật ký MỘT LẦN mỗi khi lý do chặn đổi, tránh spam mỗi tick."""
        khoa = ",".join(ai)
        if khoa == getattr(self, "_ly_do_chan", None):
            return
        self._ly_do_chan = khoa
        self.ctl.ghi_su_kien(
            t_sim, "", "SWING", "CHO_HANH_LANG",
            f"Chưa lật sang {self.cfg_moi}: hành lang {HANH_LANG_DOI_DAU_NM:g} NM "
            f"quanh hai ngưỡng còn tàu bay ({khoa}) — hai đầu CHC ngược hướng nhau "
            "180° trên cùng một dải nên tuyệt đối không cho chồng lấn",
        )

    def _chan_doi_dau(
        self, t_sim: float, anh: dict[str, tv.TauBay], da_xu_ly: set[str]
    ) -> None:
        """Giữ nhóm chuyển đầu NGOÀI hành lang khi đầu cũ còn tàu bay.

        Nhóm chuyển đầu đã được `phan_nhom` giao cho M3/M4 theo trục đầu MỚI, nên
        nếu không chặn thì M3 sẽ dẫn nó thẳng vào đoạn tiếp cận chót đầu mới —
        đúng lúc Last ARR còn đang trên đoạn chót đầu cũ, tức là đối đầu trên cùng
        một dải. Hành động chặn là **giữ nguyên mực đang bay** (`ALT` mực hiện
        tại): nó thôi hạ độ cao, nên không thể xuống tới cao độ của đoạn chót, và
        phân cách đứng với Last ARR (đang hạ dần) được bảo toàn.
        """
        ctl = self.ctl
        if not self.last_arr:
            self._da_chan.clear()
            return
        diem = self._nguong_hai_dau()
        if not diem:
            return
        for cs in sorted(self.dang_chuyen):
            tb = anh.get(cs)
            if tb is None or cs in da_xu_ly or tb.tren_mat_dat:
                continue
            d = min(cu_ly_nm(tb.lat, tb.lon, lat, lon) for _, lat, lon in diem)
            if d > HANH_LANG_DOI_DAU_NM:
                continue
            if cs in self._da_chan:
                continue  # đã giữ mực rồi, không phát lại (tránh bão lệnh `ALT`)
            muc = round(tb.alt_ft / 1000.0) * 1000.0
            st = ctl.tt(cs)
            st.alt_ft = None
            if ctl.dat_alt(
                t_sim, cs, muc,
                f"SWING chặn đối đầu: còn {len(self.last_arr)} Last ARR trên đoạn "
                f"chót đầu cũ mà chuyến này đã vào {d:.1f} NM hành lang — GIỮ "
                f"{muc:.0f} ft, không hạ tiếp cho tới khi hành lang rỗng",
                khan=True,
            ):
                self._da_chan.add(cs)
                da_xu_ly.add(cs)

    # ------------------------------------------------------------------
    # dựng lại mạch về đầu CHC mới
    # ------------------------------------------------------------------

    def _dung_lai_mach(
        self, t_sim: float, anh: dict[str, tv.TauBay], da_xu_ly: set[str]
    ) -> None:
        ctl = self.ctl
        for cs, buoc in list(self.dang_chuyen.items()):
            if cs in da_xu_ly or cs not in anh:
                continue
            ds = self._ke_hoach.get(cs)
            if ds is None:
                ds = self._ke_hoach[cs] = BoDungMach(
                    ctl, self.cfg_moi
                )._lap_ke_hoach(anh[cs])
            if buoc >= len(ds):
                self.dang_chuyen.pop(cs, None)
                self.da_chuyen.add(cs)
                self._da_chan.discard(cs)
                continue
            lenh, tham_so, ghi_chu = ds[buoc]
            if ctl.phat(
                t_sim,
                cs,
                lenh,
                tham_so,
                f"SWING {self.cfg_cu}→{self.cfg_moi} ({buoc + 1}/{len(ds)}): {ghi_chu}",
                khan=True,
            ):
                self.dang_chuyen[cs] = buoc + 1
                st = ctl.tt(cs)
                st.hdg_deg = None
                st.alt_ft = None
                st.spd_kt = None
                st.dang_vector = False
                st.khoa_ha_do_cao = False
                st.muc_khoa_ft = None
                da_xu_ly.add(cs)

    def tom_tat(self) -> str:
        if self.pha == PHA_NORMAL:
            return f"Đổi đầu CHC: {PHA_NORMAL}"
        return (
            f"Đổi đầu CHC {self.cfg_cu}→{self.cfg_moi} · {self.pha}"
            + (f" · Last ARR {sorted(self.last_arr)}" if self.last_arr else "")
            + (f" · đang chuyển {sorted(self.dang_chuyen)}" if self.dang_chuyen else "")
            + (" · emergency" if self.emergency else "")
        )


__all__ = [
    "GIAY_TRONG_S",
    "HANH_LANG_DOI_DAU_NM",
    "LAST_ARR_NM",
    "PHA_ACTIVE_NEW",
    "PHA_DRAINING",
    "PHA_GAP",
    "PHA_NORMAL",
    "VUNG_CHUYEN_NM",
    "BoDoiChieuCHC",
    "cu_ly_nm",
]
