"""M4 Final Monitor & Go-Around, M5 Tactical Safety Net.

**M4** theo dõi đoạn IF → FAP → ngưỡng. Nếu ở short final (< 4 NM) phân cách tụt
dưới mức tối thiểu mà `SPD` đã ở sàn thì phát **tiếp cận hụt CÔNG BỐ** (Bảng 42;
LT 23L/R: ``DF LT780 → TF AKVUK @5000 → HM AKVUK``), rồi khi đạt độ cao công bố
thì trả tàu bay về hàng AMAN.

Tiếp cận hụt được phát **theo từng bước, lệnh cứu nguy trước**: hàng rào lớp nền
ép tối thiểu 5 s giữa hai huấn lệnh của cùng một tàu bay, nên không thể bắn một
chùm 4 lệnh trong cùng một tick. Thứ tự: `ALT` (bỏ hạ độ cao — đây mới là hành
động cứu nguy) → `ADDWPT` từng điểm công bố → `DIRECT` điểm đầu. Trong lúc dựng
mạch, tàu bay vẫn bay thẳng trên trục chót và đang lên cao, đúng như một lần đi
lại thật.

**M5** bốn lớp theo cự ly ngang, chỉ xét cặp còn **chênh cao < 1000 ft** và cả
hai còn **trên không** (bẫy đo đạc 4.4: coi tàu đã chạm bánh là "đang tiếp cận"
từng báo sai 49 cặp xung đột)::

    8,0 NM  cảnh báo sớm (chỉ ghi nhật ký)
    5,0 NM  nới phân cách của AMAN thêm 0,5 NM
    3,5 NM  can thiệp `[SAFETY_NET]`: `SPD` → `ALT +1000` → `HDG ±30°`
  < 3,0 NM  ghi nhận sự kiện LOS (kèm điều kiện chênh cao < 1000 ft)
"""

from __future__ import annotations

from typing import Any

from . import traffic_view as tv
from .airport_model import cu_ly_nm
from .control_params import (
    KHONG_VECTOR_TRONG_NM,
    M5_AMAN_NM,
    M5_CAN_THIEP_NM,
    M5_CANH_BAO_NM,
    M5_DEM_BO_SUNG_NM,
    M5_DU_BAO_S,
    M5_LOS_FT,
    M5_LOS_NM,
    M5_VECTOR_GOC_DEG,
    SHORT_FINAL_NM,
    SPD_CHOT_KT,
    SPD_ROI_KHU_CHO_KT,
)
from .flight_state import Pha

#: Khoảng lặp tối thiểu giữa hai bản ghi cảnh báo của cùng một tàu bay (giây).
GIAN_CACH_CANH_BAO_S = 30.0

#: Sai số chấp nhận khi xác nhận đã đạt độ cao tiếp cận hụt công bố (ft).
DUNG_SAI_MVA_FT = 200.0

#: Tới trong cự ly này của điểm cuối chuỗi tiếp cận lại thì `DIRECT` về IF gốc.
BAN_KINH_NHAP_LAI_IF_NM = 4.0


class GiamSatChot:
    """M4 — giám sát đoạn chót và phát tiếp cận hụt công bố."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl

    def chay(
        self,
        t_sim: float,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        ten_if: str,
        da_xu_ly: set[str],
    ) -> None:
        ctl = self.ctl
        theo_d = sorted(
            arr.values(), key=lambda t: truc.cu_ly_toi_nguong_nm(t.lat, t.lon)
        )
        for i, tb in enumerate(theo_d):
            cs = tb.callsign
            st_fl = ctl.atc.flights.lay(cs)
            if st_fl is not None and st_fl.pha is Pha.TIEP_CAN_HUT:
                self._sau_hut(t_sim, cs, tb, ten_if, da_xu_ly)
                continue
            if i == 0 or cs in da_xu_ly:
                continue
            d = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
            if d > SHORT_FINAL_NM:
                continue
            truoc = theo_d[i - 1]
            if abs(truoc.alt_ft - tb.alt_ft) >= M5_LOS_FT - tv.DUNG_SAI_CHENH_CAO_FT:
                continue
            sep = cu_ly_nm(tb.lat, tb.lon, truoc.lat, truoc.lon)
            yeu_cau = ctl.ma_tran.phan_cach_nm(
                truoc.hang_nhieu_dong, tb.hang_nhieu_dong
            )
            het_cach = (ctl.tt(cs).spd_kt or 9999.0) <= SPD_CHOT_KT + 1.0
            if sep < min(yeu_cau, M5_LOS_NM) and het_cach:
                self._phat_tiep_can_hut(t_sim, cs, tb, truc, sep, yeu_cau, da_xu_ly)

    def _phuong_thuc(self) -> dict[str, Any] | None:
        ctl = self.ctl
        if ctl.atc.model is None:
            return None
        ha, _ = ctl.atc.model.chc_dang_dung(ctl.atc.cau_hinh_chc)
        return ctl.atc.model.tiep_can_hut(ha or "")

    def _phat_tiep_can_hut(
        self,
        t_sim: float,
        cs: str,
        tb: tv.TauBay,
        truc: tv.TrucCHC,
        sep: float,
        yeu_cau: float,
        da_xu_ly: set[str],
    ) -> None:
        ctl = self.ctl
        pt = self._phuong_thuc()
        if not pt:
            return
        st_fl = ctl.atc.flights.lay(cs)
        if st_fl is not None:
            st_fl.chuyen_pha(Pha.TIEP_CAN_HUT, t_sim)
        ctl.aman.mo_dong_bang(cs)
        muc = float(pt.get("do_cao_cho_ft", 5000))
        st = ctl.tt(cs)
        st.hut_buoc = 0
        st.ghi_chu["hut"] = {
            "chuoi": [str(x).upper() for x in pt.get("chuoi_diem", ())],
            "do_cao_ft": muc,
            "cong_bo": pt.get("cong_bo", ""),
            "tiep_can_lai": pt.get("tiep_can_lai", ""),
        }
        st.alt_ft = None
        if ctl.dat_alt(
            t_sim,
            cs,
            muc,
            f"M4 TIẾP CẬN HỤT: phân cách {sep:.1f} NM < {yeu_cau:.1f} NM ở "
            f"{truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon):.1f} NM, đã ở tốc độ sàn — "
            f"phương thức công bố: {pt.get('cong_bo', '')}",
            khan=True,
        ):
            da_xu_ly.add(cs)

    def _mach_tiep_can_lai(self, ten_if: str) -> list[tuple[str, float, float]]:
        """Mạch TIẾP CẬN LẠI sau tiếp cận hụt, đọc từ Bảng 42a (không gõ tay).

        Lấy dòng có ``do_cao_la_toi_thieu: true`` (R20 cho 23L/R: AKVUK +5000 →
        LT482 → LT760 → IF). Bảng 42a không in cao độ/tốc độ cho các điểm ``qua``
        ở dòng đó, nên mỗi điểm được tra lại trong CÁC DÒNG KHÁC của cùng đầu
        CHC — đó là nơi hồ sơ có in (LT482 @5000, LT760 ≥4000 ≤210 kt).
        """
        ctl = self.ctl
        if ctl.atc.model is None:
            return []
        ha, _ = ctl.atc.model.chc_dang_dung(ctl.atc.cau_hinh_chc)
        ds_mach = ctl.atc.model.mach_iaf_if(ha or "")
        if not ds_mach:
            return []
        khong_che: dict[str, tuple[float | None, float | None]] = {}
        for m in ds_mach:
            for q in m.get("qua", ()):
                ten = str(q.get("diem", "")).upper()
                alt = q.get("do_cao_ft", q.get("do_cao_toi_thieu_ft"))
                spd = q.get("toc_do_toi_da_kt")
                cu = khong_che.get(ten, (None, None))
                khong_che[ten] = (cu[0] or alt, cu[1] or spd)
        lai = next((m for m in ds_mach if m.get("do_cao_la_toi_thieu")), None)
        if lai is None:
            return []
        ra: list[tuple[str, float, float]] = []
        for q in lai.get("qua", ()):
            ten = str(q.get("diem", "")).upper()
            alt, spd = khong_che.get(ten, (None, None))
            if alt is None:
                continue  # không có cao độ công bố → KHÔNG bịa, bỏ qua điểm
            ra.append((ten, float(alt), float(spd or SPD_ROI_KHU_CHO_KT)))
        # CỐ Ý không nối thêm IF vào cuối: `ADDWPT` nối vào ĐUÔI mạch, nên mạch
        # sẽ kết thúc ở IF và engine XOÁ tàu bay khi nó tới đó — đã đo 2/7 chuyến
        # biến mất ngay trên LT754 ở 3131 ft. Thay vào đó, khi bay hết chuỗi tiếp
        # cận lại thì phát `DIRECT <IF>`: lệnh này nhảy về bản ghi IF **gốc** (chỉ
        # số nhỏ hơn) nên toàn bộ đoạn tiếp cận giữa/chót/chạy xả của mạch ban đầu
        # được dùng lại nguyên vẹn.
        return ra

    def _sap_het_chuoi_lai(self, tb: tv.TauBay, diem_cuoi: str) -> bool:
        """Đã tới (hoặc đã qua) điểm cuối của chuỗi tiếp cận lại chưa?"""
        if tb.da_qua(diem_cuoi):
            return True
        p = self.ctl.atc.model.lo_diem(diem_cuoi) if self.ctl.atc.model else None
        if p is None:
            return False
        return cu_ly_nm(tb.lat, tb.lon, p.lat, p.lon) <= BAN_KINH_NHAP_LAI_IF_NM

    def _sau_hut(
        self, t_sim: float, cs: str, tb: tv.TauBay, ten_if: str, da_xu_ly: set[str]
    ) -> None:
        """Dựng dần mạch tiếp cận hụt, rồi nối mạch tiếp cận lại và trả về AMAN."""
        ctl = self.ctl
        st = ctl.tt(cs)
        ct = st.ghi_chu.get("hut") or {}
        chuoi = list(ct.get("chuoi", ()))
        muc = float(ct.get("do_cao_ft", 5000.0))
        if st.hut_buoc < 0 or not chuoi:
            return
        lai = ct.get("lai")
        if lai is None:
            lai = self._mach_tiep_can_lai(ten_if)
            ct["lai"] = lai
        # Giai đoạn 1: các điểm của phương thức tiếp cận hụt công bố.
        if st.hut_buoc < len(chuoi):
            ten = chuoi[st.hut_buoc]
            if ctl.phat(
                t_sim,
                cs,
                "ADDWPT",
                f"{ctl.tham_chieu(ten)} {muc:.0f} {SPD_ROI_KHU_CHO_KT:.0f}",
                f"M4 dựng mạch tiếp cận hụt công bố: {ten} @{muc:.0f} ft",
            ):
                st.hut_buoc += 1
                da_xu_ly.add(cs)
            return
        # Giai đoạn 2: nối NGAY mạch tiếp cận lại. BẮT BUỘC — nếu để mạch kết
        # thúc ở điểm chờ thì engine XOÁ tàu bay khi nó tới đó (bẫy 4.1: "tàu bay
        # bị xoá khi tới waypoint cuối"); đã đo: chuyến đi tiếp cận hụt biến mất
        # ở giây 1794 ngay trên AKVUK.
        buoc_lai = st.hut_buoc - len(chuoi)
        if buoc_lai < len(lai):
            ten, alt, spd = lai[buoc_lai]
            if ctl.phat(
                t_sim,
                cs,
                "ADDWPT",
                f"{ctl.tham_chieu(ten)} {alt:.0f} {spd:.0f}",
                f"M4 nối mạch tiếp cận lại (Bảng 42a): {ten} @{alt:.0f} ft "
                f"{spd:.0f} kt",
            ):
                st.hut_buoc += 1
                da_xu_ly.add(cs)
            return
        # Giai đoạn 3: bắt đầu bay mạch tiếp cận hụt.
        if buoc_lai == len(lai):
            if ctl.phat(
                t_sim,
                cs,
                "DIRECT",
                ctl.tham_chieu(chuoi[0]),
                f"M4 bay tiếp cận hụt: DIRECT {chuoi[0]}",
            ):
                st.hut_buoc += 1
                da_xu_ly.add(cs)
            return
        # Giai đoạn 4: bay hết chuỗi tiếp cận lại thì `DIRECT` về IF gốc để dùng
        # lại đoạn tiếp cận giữa/chót của mạch ban đầu.
        if lai and self._sap_het_chuoi_lai(tb, lai[-1][0]):
            if ctl.phat(
                t_sim, cs, "DIRECT", ten_if,
                f"M4 hết chuỗi tiếp cận lại → DIRECT {ten_if} (dùng lại đoạn tiếp "
                "cận giữa/chót của mạch gốc)",
            ):
                st.hut_buoc = -1
                st_fl = ctl.atc.flights.lay(cs)
                if st_fl is not None:
                    st_fl.chuyen_pha(Pha.MACH_IAF_IF, t_sim)
                da_xu_ly.add(cs)
            return
        if tb.alt_ft >= muc - DUNG_SAI_MVA_FT and not st.ghi_chu.get("hut_da_bao"):
            st.ghi_chu["hut_da_bao"] = True
            ctl.aman.mo_dong_bang(cs)
            ctl.ghi_su_kien(
                t_sim,
                cs,
                "AMAN",
                "XEP_LAI",
                f"M4 đạt {muc:.0f} ft (độ cao tiếp cận hụt công bố) → trả về hàng "
                f"AMAN; tiếp cận lại theo công bố: {ct.get('tiep_can_lai', '')} "
                f"— đã nối {len(lai)} điểm từ Bảng 42a",
            )


class LuoiAnToan:
    """M5 — lưới an toàn chiến thuật bốn lớp."""

    def __init__(self, ctl: Any) -> None:
        self.ctl = ctl

    def chay(
        self,
        t_sim: float,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        da_xu_ly: set[str],
    ) -> None:
        # `du_bao_s`: cặp nào ĐANG khép mực và sẽ xuống dưới 1000 ft trong 30 s
        # cũng được coi là xung đột. Không dự báo thì lưới chỉ phản ứng khi hai
        # tàu bay đã cắt mực nhau — đã đo hai đợt 4 giây dưới 3,0 NM với chênh
        # cao đi qua mốc 1000 ft, lưới vào cuộc muộn đúng một nhịp cooldown.
        for a, b, d, dh in tv.cap_gan_nhau(
            arr, M5_CANH_BAO_NM, M5_LOS_FT, du_bao_s=M5_DU_BAO_S
        ):
            ta, tbb = arr.get(a), arr.get(b)
            if ta is None or tbb is None:
                continue
            da = truc.cu_ly_toi_nguong_nm(ta.lat, ta.lon)
            db = truc.cu_ly_toi_nguong_nm(tbb.lat, tbb.lon)
            truoc, sau = (a, b) if da <= db else (b, a)
            if d < M5_LOS_NM:
                self._los(t_sim, truoc, sau, d, dh)
            if d < M5_CAN_THIEP_NM:
                self._can_thiep(t_sim, sau, arr, truc, truoc, d, dh, da_xu_ly)
            elif d < M5_AMAN_NM:
                self.ctl.aman.them_dem(sau, M5_DEM_BO_SUNG_NM)
                self._giam_ve_san(t_sim, sau, arr, truc, truoc, d, da_xu_ly)
            else:
                self._canh_bao(
                    t_sim, sau, f"M5 lớp 8 NM: cảnh báo sớm — {d:.2f} NM sau {truoc}"
                )

    def _giam_ve_san(
        self,
        t_sim: float,
        cs: str,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        truoc: str,
        d: float,
        da_xu_ly: set[str],
    ) -> None:
        """Lớp 5 NM: nới phân cách AMAN **và** giảm ngay về sàn dải tốc độ.

        Chỉ nới phân cách của AMAN là chưa đủ: AMAN chỉ đổi STA, còn tốc độ thì
        tầng 1 mới đặt, mà tầng 1 lại chạy SAU trong cùng tick và có thể bị
        cooldown chặn. Giảm thẳng về sàn ở đây là hành động duy nhất có hiệu lực
        ngay trong lớp cảnh báo này.
        """
        ctl = self.ctl
        tb = arr.get(cs)
        if tb is None or cs in da_xu_ly:
            return
        _, san = ctl.dai_toc_do(tb, truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon))
        if ctl.dat_spd(
            t_sim,
            cs,
            san,
            f"M5 lớp {M5_AMAN_NM:g} NM: {d:.2f} NM sau {truoc} → nới phân cách "
            f"AMAN +{M5_DEM_BO_SUNG_NM:g} NM và giảm về sàn {san:.0f} kt",
        ):
            da_xu_ly.add(cs)

    def _canh_bao(self, t_sim: float, cs: str, ly_do: str) -> None:
        st = self.ctl.tt(cs)
        if (t_sim - st.t_canh_bao_s) < GIAN_CACH_CANH_BAO_S:
            return
        st.t_canh_bao_s = t_sim
        self.ctl.ghi_su_kien(t_sim, cs, "SAFETY_NET", "", ly_do)

    def _los(self, t_sim: float, truoc: str, sau: str, d: float, dh: float) -> None:
        if dh >= M5_LOS_FT - tv.DUNG_SAI_CHENH_CAO_FT:
            return
        self.ctl.su_kien_los.append(
            {
                "t_sim": round(t_sim, 2),
                "truoc": truoc,
                "sau": sau,
                "cu_ly_nm": round(d, 3),
                "chenh_cao_ft": round(dh, 1),
            }
        )
        self.ctl.ghi_su_kien(
            t_sim,
            sau,
            "LOS",
            f"{d:.2f}NM/{dh:.0f}ft",
            f"M5 lớp 4: MẤT PHÂN CÁCH với {truoc} — {d:.2f} NM & {dh:.0f} ft",
        )

    def _can_thiep(
        self,
        t_sim: float,
        cs: str,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        truoc: str,
        d: float,
        dh: float,
        da_xu_ly: set[str],
    ) -> None:
        """Lớp 3,5 NM: `SPD` → `ALT +1000` → `HDG ±30°` (chỉ về phía Nam)."""
        ctl = self.ctl
        tb = arr.get(cs)
        if tb is None or cs in da_xu_ly:
            return
        st = ctl.tt(cs)
        nhan = f"[SAFETY_NET] {d:.2f} NM & {dh:.0f} ft sau {truoc}"
        d_thr = truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon)
        _, san = ctl.dai_toc_do(tb, d_thr)
        if (st.spd_kt or 9999.0) > san + 1.0:
            if ctl.dat_spd(
                t_sim, cs, san, f"{nhan} → giảm về sàn {san:.0f} kt", khan=True
            ):
                da_xu_ly.add(cs)
                return
        if d_thr > KHONG_VECTOR_TRONG_NM:
            muc = min(round(tb.alt_ft / 1000.0) * 1000.0 + 1000.0, ctl.tran_tmc_ft)
            # KHÔNG được leo vào đúng mực của chiếc đang xung đột. Bản đầu không
            # kiểm điều này và đã phát `ALT 16000` cho chiếc ở 15000 trong khi
            # chiếc kia đang giữ đúng 16000 — biến một cặp đã phân cách đứng
            # thành một cặp chồng mực.
            tb_truoc = arr.get(truoc)
            an_toan_dung = (
                tb_truoc is None
                or abs(muc - tb_truoc.alt_ft) >= M5_LOS_FT - tv.DUNG_SAI_CHENH_CAO_FT
            )
            st.alt_ft = None
            if an_toan_dung and muc > tb.alt_ft + 200.0 and ctl.dat_alt(
                t_sim, cs, muc, f"{nhan} → tách đứng ALT {muc:.0f} ft", khan=True
            ):
                st.khoa_ha_do_cao = True
                st.muc_khoa_ft = muc
                da_xu_ly.add(cs)
                return
            h = truc.huong_lech_ve_nam(tb.trk_deg, M5_VECTOR_GOC_DEG)
            if ctl.huong_an_toan(truc, tb, h):
                st.hdg_deg = None
                if ctl.dat_hdg(
                    t_sim,
                    cs,
                    h,
                    f"{nhan} → vector {M5_VECTOR_GOC_DEG:.0f}° phía Nam",
                    khan=True,
                ):
                    st.dang_vector = True
                    da_xu_ly.add(cs)
                    return
        self._canh_bao(
            t_sim, cs, f"{nhan} → đã hết dư địa trên đoạn chót, chuyển M4 xử lý"
        )
