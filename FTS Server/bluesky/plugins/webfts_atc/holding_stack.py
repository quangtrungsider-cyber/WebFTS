"""M3 tầng 3 — Holding Stack đa tầng (vòng chờ) cho KSVKL ảo.

Tách khỏi `app_controller.py` vì hai lý do, không phải vì thẩm mỹ:
 - Ràng buộc dự án "mỗi mô-đun < 500 dòng": M1 + M3 (hai tầng đầu) + M4 + M5 đã
   lấp gần kín `app_controller.py`.
 - Phần này là **quản lý tài nguyên tầng chờ** (cấp phát, step-down, tràn sang
   khu chờ ACC) cộng một máy trạng thái vòng chờ. Nó không phát lệnh: mỗi bước
   trả về một :class:`HanhDong` để `app_controller` phát qua cổng
   `WebftsAtc.phat_huan_lenh` duy nhất.

MÁY TRẠNG THÁI VÒNG CHỜ — xem `holding_pattern.py`
--------------------------------------------------
Chỉ dùng `HDG` và `DIRECT` (nằm trong `lenh_duoc_phep`), không có lệnh HOLD của
engine::

    VAO   : bay về điểm chờ bằng LNAV/DIRECT. Qua điểm (< 1,5 NM) → QUAY.
    QUAY  : `HDG` = hướng vào ± 90° theo ĐÚNG chiều vòng của Bảng 38 (TEGAR/
            DUKEK vòng TRÁI, AKVUK vòng PHẢI). Vì ± 90° là rẽ ngắn nhất, engine
            không thể tự chọn nhầm chiều — phát thẳng 180° thì chiều rẽ là
            không xác định.
    RA    : `HDG` = hướng ra (vào + 180°), giữ 60 s (đoạn ra tiêu chuẩn).
            Hết 60 s → `DIRECT` điểm chờ, quay lại VAO = hết một vòng.

Nhánh VAO cố ý dùng `DIRECT` thay vì hai lần rẽ 180° bằng `HDG`: chỉ `DIRECT`
mới bảo đảm tàu bay **về đúng điểm chờ**; hai lần rẽ 180° lệch đi đúng hai lần
bán kính lượn và tàu bay sẽ trôi khỏi vùng bảo vệ sau vài vòng.
"""

from __future__ import annotations

from typing import Any

from .airport_model import cu_ly_nm, phuong_vi_deg
from .holding_pattern import (
    BAN_KINH_QUA_FIX_NM,
    PHA_VAO,
    SO_DIRECT_LAI_TOI_DA,
    ChoTauBay,
    HanhDong,
)
from .holding_pattern import buoc as buoc_vong_cho
from .holding_pattern import xac_nhan as xac_nhan_vong_cho

#: Dải khu chờ tại cửa vào TMC theo hồ sơ: **7000 ft – FL120** (Bảng 38, mục 8.3.1).
MUC_SAN_CONG_BO_FT = 7000
MUC_TRAN_TMC_FT = 12000

#: Tầng THẤP NHẤT thực sự cấp cho tàu bay chờ = 8000 ft, tức **để trống 7000 ft**.
#:
#: Vì sao lệch khỏi đáy công bố: 7000 ft đồng thời là độ cao IAF của mạch
#: IAF→IF (Bảng 42a — mọi dòng đều ghi ``do_cao_iaf_ft: 7000``), tức là độ cao mà
#: tàu bay **đi thẳng qua cửa vào** đang bay. Nếu cấp 7000 ft cho tàu bay chờ thì
#: nó lượn vòng ngay trên mực của luồng đi thẳng, và hướng ra của vòng chờ (046°
#: tại TEGAR) ngược chiều luồng vào (226°) → đối đầu. Đã đo: cặp HVN1811/BAV1816
#: khép từ 2,98 NM xuống 2,10 NM trong 7 giây (tốc độ tiếp cận 453 kt) ở chênh
#: cao 40 ft, ngay trên TEGAR.
#: Hệ quả vẫn nằm trong dải công bố: tàu bay rời khu chờ từ 8000 ft phải mất
#: 5000 ft trong 26,2 NM tới IF = 191 ft/NM, dư so với mốc 300 ft/NM của engine.
MUC_DAY_TMC_FT = MUC_SAN_CONG_BO_FT + 1000

#: Khu chờ đường dài của ACC bắt đầu từ FL130 (Bảng 39).
MUC_DAY_ACC_FT = 13000
MUC_TRAN_ACC_FT = 18000

BUOC_TANG_FT = 1000

class HoldingStack:
    """Cấp phát tầng chờ và điều hành vòng chờ cho một sân bay."""

    def __init__(self, model: Any, cau_hinh: dict[str, Any]) -> None:
        self.model = model
        self.cau_hinh = cau_hinh or {}
        self._tau: dict[str, ChoTauBay] = {}
        self._tran_acc: dict[str, str] = self._dung_bang_tran()

    # -- tra cứu cấu hình --------------------------------------------------

    def _dung_bang_tran(self) -> dict[str, str]:
        """Bảng "cửa vào TMC → khu chờ ACC thay thế khi hết tầng".

        Lấy từ cấu hình chứ không gõ tay: `khu_cho.thay_the_fua` cho TEGAR và
        AKVUK, phần còn lại dò tên khu chờ ACC xuất hiện trong trường
        ``phu_thuoc_fua`` của chính cửa vào đó (DUKEK → ELSAS).
        """
        goc = self.cau_hinh.get("khu_cho", {})
        acc = {
            k.upper()
            for k, v in goc.get("duong_dai_acc", {}).items()
            if not k.startswith("_") and v.get("co_khu_cho")
        }
        ra: dict[str, str] = {}
        for diem, h in goc.get("thay_the_fua", {}).items():
            if diem.startswith("_"):
                continue
            thay = str(h.get("thay_bang", "")).upper()
            if thay in acc:
                ra[diem.upper()] = thay
        for diem, h in goc.get("cua_vao_tmc", {}).items():
            if diem.startswith("_") or diem.upper() in ra:
                continue
            van_ban = str(h.get("phu_thuoc_fua", "")).upper()
            for ten in acc:
                if ten in van_ban:
                    ra[diem.upper()] = ten
                    break
        return ra

    def chon_diem(self, tb: Any, fua: dict[str, str] | None = None, truc: Any = None,
                  so: Any = None) -> Any:
        """Cửa vào TMC để giữ tàu bay này, hoặc **None** nếu không có cửa nào hợp lệ.

        Hợp lệ = cửa vào CÓ TRÊN MẠCH BAY của chính chuyến đó **và** tàu bay chưa
        bay qua nó **và** chặng tới nó không cắt vùng nguy hiểm đang bật. Không
        có thì trả None, và M3 rơi xuống tầng 2 (vector) hoặc tầng 1 (`SPD`).

        `so` là sổ vùng nguy hiểm, truyền vào như `fua` chứ KHÔNG lấy qua tham
        chiếu bộ điều hành: lớp này cố ý không biết gì về engine hay hệ tệp.
        Thiếu `so` thì không lọc theo vùng — mọi chỗ gọi cũ giữ nguyên hành vi.

        Hai lần đầu hiện thực đều nới điều kiện này và đều hỏng:
         - Chỉ xét ``iactwp``: cấp nhầm DUKEK (cách ngưỡng 11 NM) cho chuyến còn ở
           73 NM, vì vector đã tắt LNAV và ``iactwp`` nhảy lung tung.
         - Cho phép lùi về "cửa gần nhất" khi không có cửa trên mạch: tàu bay nhận
           khu chờ DUKEK không nằm trên STAR, phải `ADDWPT` thêm vào cuối mạch;
           `DIRECT` không tra được tên nên phát lại mỗi 30 s (375 lệnh/lượt) và
           3/7 chuyến bay thẳng ra xa 218–225 NM.

        "Chưa bay qua" đo bằng **cự ly tới ngưỡng**, không bằng ``iactwp``.
        """
        if self.model is None:
            return None
        fua = fua or {}
        ds = [
            h
            for h in self.model.danh_sach_khu_cho("cua_vao_tmc")
            if not (fua.get(h.diem) == "ON" and self.model.thay_the_fua(h.diem))
        ]
        # LOẠI CỬA BỊ VÙNG CHẮN NGAY TỪ KHÂU CHỌN. Sửa sau thì đã muộn: khi tàu
        # bay đã vào hệ khu chờ, `delay_tiers._tranh_sua` TỰ MIỄN TRỪ nó
        # (`if ctl.cho.dang_cho(cs): return False`) nên không còn tầng nào canh
        # chặng vào/ra khu chờ. Đã đo trên `VVLT-WX-GATE-B`: VJC1902 vào khu chờ
        # UNVOR rồi bay thẳng vào mây từ t=970 (10,33 → 4,07 NM) mà KHÔNG MỘT
        # LỆNH NÀO từ t=961 tới t=1277.
        #
        # Đây là LỌC, không phải THAY THẾ — khác với bảng `thay_the_fua` ở trên.
        # Giữ nguyên thứ tự "quân sự trước, thời tiết sau" của `delay_tiers`:
        # CT2 vẫn là nơi duy nhất ĐỔI cửa và ghi `GATE_REROUTE`, còn ở đây chỉ
        # bỏ ra khỏi danh sách ứng viên những cửa không dùng được.
        #
        # Hết sạch ứng viên thì trả None — đó là hành vi đã định nghĩa sẵn
        # (rơi xuống tầng 2/tầng 1), an toàn hơn là gán một cửa nằm sau ổ mây.
        if so is not None:
            ds = [h for h in ds if self._cua_thong(so, tb, h)]
        d_tau = (
            truc.cu_ly_toi_nguong_nm(tb.lat, tb.lon) if truc is not None else None
        )

        def _con_phia_truoc(h: Any) -> bool:
            if d_tau is None or h.lat is None or truc is None:
                return True
            return d_tau > truc.cu_ly_toi_nguong_nm(h.lat, h.lon) - BAN_KINH_QUA_FIX_NM

        tren_mach = [
            (tb.chi_so_lo_diem(h.diem), h)
            for h in ds
            if tb.chi_so_lo_diem(h.diem) >= 0 and _con_phia_truoc(h)
        ]
        if not tren_mach:
            return None
        tren_mach.sort(key=lambda x: x[0])
        return tren_mach[0][1]

    @staticmethod
    def _cua_thong(so: Any, tb: Any, h: Any) -> bool:
        """Chặng thẳng từ tàu bay tới cửa vào `h` có thoát mọi vùng đang bật?

        Dùng chính `vung_cat_doan` mà ba chỗ phát lệnh bên `delay_tiers`
        (`_nhap_lai_mach`, `_lai_ve_cua`, nhánh `DIRECT` tầng 3) đang dùng —
        lệch định nghĩa "bị chặn" thì chọn cửa một kiểu mà lái lại kiểu khác.

        Thiếu toạ độ hoặc sổ vùng lỗi thì trả True: KHÔNG loại một cửa chỉ vì
        mình không đủ dữ liệu để đánh giá nó. Mất khả năng tránh còn đỡ hơn
        bỏ sạch ứng viên rồi rơi xuống tầng 1 mà không ai hiểu vì sao.
        """
        if getattr(h, "lat", None) is None or getattr(h, "lon", None) is None:
            return True
        try:
            return not so.vung_cat_doan(
                tb.lat, tb.lon, h.lat, h.lon, getattr(tb, "alt_ft", None)
            )
        except Exception:  # noqa: BLE001
            return True

    # -- cấp phát tầng -----------------------------------------------------

    def _muc_dang_dung(self, diem: str, tru: str = "") -> set[int]:
        return {
            c.muc_ft
            for c in self._tau.values()
            if c.diem == diem and c.callsign != tru
        }

    def _muc_trong(
        self, diem: str, tru: str = "", muc_mong_muon: int | None = None
    ) -> tuple[int, str]:
        """(mức trống, đơn vị). ``muc = -1`` nếu hết cả TMC lẫn ACC.

        ``muc_mong_muon`` = "giữ tại mực hiện tại": khi tàu bay đang bị M1 khoá
        tầng, cấp cho nó ĐÚNG mực đang bay nếu mực đó còn trống. Nếu ép nó xuống
        tầng đáy thì nó phải cắt qua mực của những chiếc trong cùng cụm — đã đo:
        chuyến ở 16000 ft nhận tầng 8000 ft trong khi chiếc ở 15000 ft chỉ cách
        0,8 NM, phân cách đứng tụt từ 1000 ft xuống 759 ft.
        """
        dung = self._muc_dang_dung(diem, tru)
        if muc_mong_muon is not None:
            xin = max(
                int(round(muc_mong_muon / BUOC_TANG_FT) * BUOC_TANG_FT),
                MUC_DAY_TMC_FT,
            )
            # Thử đúng mực đang bay trước, rồi mới tới các mực CAO HƠN. Tuyệt đối
            # không cấp mực thấp hơn khi còn chỗ phía trên: hạ xuống là cắt qua
            # mực của những chiếc đang lượn vòng bên dưới — đã đo: chuyến ở
            # 15000 ft nhận tầng 9000 ft và khép mực với cả cụm trên đường xuống.
            for m in range(xin, MUC_TRAN_ACC_FT + 1, BUOC_TANG_FT):
                if m not in dung:
                    return m, ("TMC" if m <= MUC_TRAN_TMC_FT else "ACC")
        for m in range(MUC_DAY_TMC_FT, MUC_TRAN_TMC_FT + 1, BUOC_TANG_FT):
            if m not in dung:
                return m, "TMC"
        for m in range(MUC_DAY_ACC_FT, MUC_TRAN_ACC_FT + 1, BUOC_TANG_FT):
            if m not in dung:
                return m, "ACC"
        return -1, ""

    def nhan(
        self,
        callsign: str,
        khu_cho: Any,
        tb: Any,
        t_sim: float,
        muc_mong_muon: int | None = None,
    ) -> ChoTauBay | None:
        """Nhận tàu bay vào vòng chờ và cấp tầng."""
        cs = (callsign or "").upper()
        if cs in self._tau:
            return self._tau[cs]
        if khu_cho is None:
            return None
        diem = khu_cho.diem
        muc, don_vi = self._muc_trong(diem, muc_mong_muon=muc_mong_muon)
        if muc < 0:
            return None
        # Ghi chú đã ĐO: chỉ chặn việc đổi điểm chờ khi dải TMC thật sự hết mực
        # (biến `het_tang_tmc`) thì tàu bay giữ nguyên mực cao tại TEGAR và phải
        # hạ dần xuống dải TMC ngay trên đầu chồng chờ — số mẫu LOS tăng từ 27 lên
        # 169. Giữ cách hiện tại: mực nằm trong dải ACC thì chuyển hẳn sang điểm
        # chờ ACC (nếu điểm đó còn phía trước trên mạch), vì ở đó không có luồng
        # đi thẳng nào cắt qua.
        dang_dung = self._muc_dang_dung(diem, cs)
        het_tang_tmc = all(
            m in dang_dung
            for m in range(MUC_DAY_TMC_FT, MUC_TRAN_TMC_FT + 1, BUOC_TANG_FT)
        )
        can_xac_nhan = False
        ly_do = ""
        if don_vi == "ACC":
            diem_acc = self._tran_acc.get(diem, diem)
            can_xac_nhan = True
            # Chỉ chuyển sang điểm ACC khi điểm đó CÓ trên mạch bay của chuyến
            # này. Nếu không, giữ nguyên cửa vào TMC và chỉ dùng DẢI ĐỘ CAO của
            # ACC (FL130+). Đã đo: một chuyến từ AGSIS (mạch AGSIS→TEGAR, không
            # có UNVOR) bị đẩy sang chờ tại UNVOR, phải `ADDWPT` thêm UNVOR vào
            # cuối mạch rồi biến mất khỏi mô phỏng ở giây 2736.
            if (
                diem_acc != diem
                and tb.chi_so_lo_diem(diem_acc) >= 0
                and not tb.da_qua(diem_acc)
            ):
                ly_do = (
                    f"Hết tầng chờ TMC tại {diem} → tràn sang khu chờ ACC "
                    f"{diem_acc} (Bảng 39). Hồ sơ V4.1 KHÔNG in hướng vào/chiều "
                    "vòng/tốc độ cho khu chờ ACC; hình học dưới đây suy từ hướng "
                    "bay thực tới điểm và chiều vòng của cửa vào tương ứng."
                )
                diem = diem_acc
            else:
                ly_do = (
                    f"Giữ tại {diem} ở mực {muc} ft, nằm trong dải độ cao ACC (từ "
                    f"FL130, Bảng 39) chứ không trong dải 7000 ft–FL120 của khu "
                    f"chờ cửa vào TMC (Bảng 38)."
                    + (
                        f" Lý do: hết tầng TMC và khu chờ ACC {diem_acc} không nằm "
                        "phía trước trên mạch bay của chuyến này."
                        if het_tang_tmc
                        else " Lý do: giữ nguyên mực đang bay để không cắt qua mực "
                        "của tàu bay bên dưới; sẽ step-down vào dải TMC khi trống."
                    )
                )
        huong_vao = self._huong_vao(khu_cho, diem, tb)
        vong_trai = str(getattr(khu_cho, "phia_cho", "")).upper() != "PHAI"
        cho = ChoTauBay(
            callsign=cs,
            diem=diem,
            muc_ft=muc,
            don_vi=don_vi,
            pha=PHA_VAO,
            t_moc_s=t_sim,
            huong_vao_deg=huong_vao,
            vong_trai=vong_trai,
            can_xac_nhan=can_xac_nhan,
            ly_do_can_xac_nhan=ly_do,
        )
        self._tau[cs] = cho
        return cho

    def _huong_vao(self, khu_cho: Any, diem: str, tb: Any) -> float:
        """Hướng vào vòng chờ: lấy Bảng 38 nếu có, nếu không thì đo từ mạch bay."""
        h = getattr(khu_cho, "huong_vao_deg", None)
        if h is not None and khu_cho.diem == diem:
            return float(h)
        p = self.model.lo_diem(diem) if self.model is not None else None
        if p is None:
            return float(getattr(tb, "trk_deg", 0.0))
        return phuong_vi_deg(tb.lat, tb.lon, p.lat, p.lon)

    def tra(self, callsign: str) -> None:
        """Trả tầng khi tàu bay rời khu chờ. **Chỉ gỡ**, không dồn chồng.

        Việc dồn chồng do :meth:`don_chong` lo, chạy mỗi tick và có kiểm tra an
        toàn với TOÀN BỘ giao thông (xem `AppController._don_chong_cho`). Bản
        trước dồn ngay trong hàm này, nơi chỉ nhìn thấy các tàu bay ĐANG chờ, và
        đã phát `ALT 14000` cho một chiếc ở 15000 ft trong khi một chiếc KHÔNG
        chờ đang giữ đúng 14000 ft cách đó 0,45 NM — phân cách đứng tụt về 0.
        """
        self._tau.pop((callsign or "").upper(), None)

    def don_chong(self) -> list[tuple[str, int]]:
        """ĐỀ NGHỊ dồn chồng chờ xuống một bậc. **Không đổi trạng thái.**

        Phải gọi MỖI TICK, không chỉ khi có tàu bay rời chồng: lỗ hổng sinh ra
        bằng nhiều đường khác (hạ cánh xong, đi tiếp cận hụt, M1 gỡ khoá rồi bay
        tiếp) — đã đo hai chuyến kẹt ở 9000 và 11000 ft tới hết lượt chạy trong
        khi 8000 ft trống, vì điều kiện rời khu chờ đòi phải ở tầng đáy.

        Người gọi phải kiểm tra an toàn với toàn bộ giao thông rồi mới
        :meth:`dat_muc` để chốt.
        """
        doi: list[tuple[str, int]] = []
        diem_ds = {c.diem for c in self._tau.values()}
        for diem in sorted(diem_ds):
            truoc = MUC_DAY_TMC_FT - BUOC_TANG_FT
            for c in sorted(
                (x for x in self._tau.values() if x.diem == diem),
                key=lambda x: x.muc_ft,
            ):
                moi = max(
                    MUC_DAY_TMC_FT, truoc + BUOC_TANG_FT, c.muc_ft - BUOC_TANG_FT
                )
                moi = min(moi, c.muc_ft)
                if moi < c.muc_ft:
                    doi.append((c.callsign, moi))
                truoc = moi
        return doi

    def dat_muc(self, callsign: str, muc_ft: int) -> None:
        """Chốt tầng mới sau khi lệnh `ALT` đã thực sự phát."""
        c = self._tau.get((callsign or "").upper())
        if c is None:
            return
        c.muc_ft = int(muc_ft)
        c.don_vi = "TMC" if c.muc_ft <= MUC_TRAN_TMC_FT else "ACC"

    # -- máy trạng thái ----------------------------------------------------

    def ds_callsign(self) -> tuple[str, ...]:
        """Callsign của mọi tàu bay đang giữ một tầng chờ."""
        return tuple(self._tau)

    def trang_thai(self, callsign: str) -> ChoTauBay | None:
        return self._tau.get((callsign or "").upper())

    def dang_cho(self, callsign: str) -> bool:
        return (callsign or "").upper() in self._tau

    def het_han_direct(self, callsign: str) -> bool:
        """True nếu tàu bay đã dùng hết hạn mức `DIRECT` lại về điểm chờ."""
        c = self._tau.get((callsign or "").upper())
        return c is not None and c.so_direct_lai >= SO_DIRECT_LAI_TOI_DA

    def co_tau_tai(self, diem: str) -> bool:
        """Có tàu bay nào đang chờ tại điểm này không?"""
        d = (diem or "").upper()
        return any(c.diem == d for c in self._tau.values())

    def dinh_chong_ft(self, diem: str) -> int | None:
        """Tầng CAO NHẤT đang dùng tại điểm chờ, hoặc None nếu chồng rỗng."""
        ds = [c.muc_ft for c in self._tau.values() if c.diem == (diem or "").upper()]
        return max(ds) if ds else None

    def buoc(self, cho: ChoTauBay, tb: Any, t_sim: float) -> HanhDong | None:
        """Uỷ thác cho máy trạng thái vòng chờ ở `holding_pattern`."""
        return buoc_vong_cho(cho, tb, t_sim, self._tra_lo_diem)

    def xac_nhan(self, cho: ChoTauBay, hd: HanhDong, t_sim: float) -> None:
        """Áp dụng chuyển pha SAU KHI huấn lệnh đã thực sự được phát."""
        xac_nhan_vong_cho(cho, hd, t_sim)

    def _tra_lo_diem(self, ten: str) -> Any:
        return self.model.lo_diem(ten) if self.model is not None else None

    def san_sang_roi(self, cho: ChoTauBay, tb: Any) -> bool:
        """True khi tàu bay được phép rời khu chờ ở tick này.

        Ba điều kiện, đủ cả ba mới ra:
         - đang ở pha VAO (đang bay về điểm chờ, không phải giữa vòng lượn),
         - sắp qua điểm chờ,
         - **đang ở tầng ĐÁY** của chồng tại điểm đó.

        Điều kiện thứ ba không phải để cho đẹp: tàu bay rời từ tầng 11000 ft phải
        mất 8000 ft trong 26 NM tới IF = 307 ft/NM, vượt mốc 300 ft/NM mà
        `autopilot` dùng để tính ToD, nên nó sẽ tới IF còn cao. Ra từ tầng đáy
        7000 ft thì chỉ còn 4000 ft trong 26 NM = 154 ft/NM, dư sức.
        """
        if cho.pha != PHA_VAO:
            return False
        day = min(
            (c.muc_ft for c in self._tau.values() if c.diem == cho.diem),
            default=cho.muc_ft,
        )
        if cho.muc_ft > day:
            return False
        p = self.model.lo_diem(cho.diem) if self.model is not None else None
        if p is None:
            return True
        return cu_ly_nm(tb.lat, tb.lon, p.lat, p.lon) <= BAN_KINH_QUA_FIX_NM

    def xoa_sach(self) -> None:
        self._tau.clear()

    def __len__(self) -> int:
        return len(self._tau)

    def tom_tat(self) -> str:
        if not self._tau:
            return "Vòng chờ: trống"
        return "Vòng chờ: " + " | ".join(
            c.tom_tat() for c in sorted(self._tau.values(), key=lambda c: c.muc_ft)
        )
