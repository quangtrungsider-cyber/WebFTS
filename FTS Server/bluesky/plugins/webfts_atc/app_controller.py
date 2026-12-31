"""Bộ điều hành tiếp cận của KSVKL ảo — điều phối M1–M5 và cổng phát huấn lệnh.

PHÂN CHIA MÔ-ĐUN (ràng buộc dự án: mỗi mô-đun < 500 dòng, kiểu hợp thành như
gói `proxy/` của WebATM)::

    app_controller.py   điều phối + máy trạng thái pha chuyến bay
    command_gate.py     cổng phát huấn lệnh (cooldown/hysteresis/TC-20)
    entry_deconfliction.py  M1 Entry Deconfliction
    aman_sequencer.py   M2 Dynamic AMAN (ETA_free / STA / đóng băng thứ tự)
    delay_tiers.py      M3 ba tầng điều hành theo độ trễ
    safety_net.py       M4 Final Monitor & Go-Around, M5 Tactical Safety Net
    runway_swing.py     đổi hướng đường CHC động C1 ↔ C2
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

from typing import Any

from . import config as cfg
from . import traffic_view as tv
from .aman_sequencer import (
    AmanSequencer,
    DauVaoAman,
    MaTranNhieuDong,
)
from .command_gate import CongPhatLenh, TrangThaiDieuHanh
from .control_params import (
    GS_CHOT_DANH_DINH_KT,
    GS_TOI_THIEU_KT,
    M1_CHENH_CAO_FT,
    M1_CU_LY_NM,
)
from .delay_tiers import TangDieuHanh
from .entry_deconfliction import TachTangVao
from .flight_state import Loai, Pha
from .hazard_manager import SoVungNguyHiem
from .holding_stack import HoldingStack
from .orbit import BoOrbit
from .reroute_solver import BoGiaiDinhTuyen
from .runway_swing import BoDoiChieuCHC
from .safety_net import GiamSatChot, LuoiAnToan
from .transit_avoid import BoTranhVungNgoaiLuongDen
from .weather_gate import BoDoiCuaVIThoiTiet
from .weather_swing import BoDoiDauVIThoiTiet

CHUOI_PHA_ARR = (
    Pha.DUONG_DAI,
    Pha.VAO_TMC,
    Pha.MACH_IAF_IF,
    Pha.TIEP_CAN_GIUA,
    Pha.TIEP_CAN_CHOT,
    Pha.HA_CANH,
)


class AppController(CongPhatLenh):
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
        self.swing = BoDoiChieuCHC(self)
        #: Sổ vùng nguy hiểm DÙNG CHUNG cho P/R/D và ổ mây CB. Dựng rỗng ở đây;
        #: `entry` nạp dữ liệu P/R/D khi bật, và mọi vùng mặc định TẮT — bật
        #: tắt là việc của người dùng qua `VATC_FUA` / bảng SUA-FUA.
        self.vung_nguy_hiem = SoVungNguyHiem()
        #: M3 tầng 3 — Orbit 360°. Đặt SAU `vung_nguy_hiem` vì nó hỏi sổ này
        #: để biết đường tròn có chạm vùng cấm hay ổ mây nào không.
        self.orbit = BoOrbit(self)
        #: CT4 — xét đổi đầu CHC khi mây chắn trục tiếp cận cuối. Chỉ QUYẾT
        #: ĐỊNH; phần thi hành nằm ở `_ct4_xet_doi_dau` dưới đây.
        self.doi_dau_may = BoDoiDauVIThoiTiet()
        #: CT2/CT3 — xét đổi cửa vào hoặc vòng chờ khi mây phủ khu chờ.
        #: Hai hàm kiểm nối vào sổ vùng và hồ sơ luật; mô-đun tự nó không biết
        #: gì về hệ tệp hay engine (xem docstring `weather_gate`).
        self.cua_may = BoDoiCuaVIThoiTiet(
            cua_bi_phu=self._cua_vao_bi_may_phu,
            bang_thay_the=self._bang_thay_the_khu_cho,
        )
        #: Tránh SUA/FUA hai tầng. Cũng đặt SAU `vung_nguy_hiem` — tầng 2 hỏi
        #: sổ này cho từng đoạn bay, tầng 1 hỏi nó xem vùng nào đang bật.
        self.tranh_sua = BoGiaiDinhTuyen(self)
        #: Tránh vùng cho tàu bay ĐI / QUÁ CẢNH. Vòng M1–M5 chỉ quét tập do
        #: `chon_arr_cua` lọc ra (phải có IF trên mạch), nên trước 30/12/2026 tàu
        #: ĐI và tàu quá cảnh không hề được xét tránh ổ mây hay vùng P/R/D.
        #: Đặt SAU `tranh_sua` — nó dùng lại đúng bộ giải hình học đó.
        self.tranh_di = BoTranhVungNgoaiLuongDen(self)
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
        self.swing.xoa_sach()
        self.tranh_di.xoa_sach()
        self._tt.clear()
        self._da_ha_canh.clear()
        self.su_kien_los.clear()
        self.so_lenh_da_phat = 0

    def quen_tau_bay(self, callsign: str, t_sim: float = 0.0) -> None:
        """Tàu bay đã rời mô phỏng: trả tầng chờ (kèm step-down) và xoá state."""
        cs = (callsign or "").upper()
        self.cho.tra(cs)
        self.aman.quen(cs)
        self.tranh_di.quen(cs)
        self._tt.pop(cs, None)

    def truc(self) -> tv.TrucCHC | None:
        """Trục tim kéo dài của đầu CHC đang hạ cánh trong cấu hình hiện tại."""
        return self.truc_cua_cfg(self.atc.cau_hinh_chc)

    def truc_cua_cfg(self, ma_cfg: str) -> tv.TrucCHC | None:
        """Trục tim kéo dài của đầu CHC hạ cánh trong MỘT cấu hình bất kỳ.

        Phải tham số hoá theo cấu hình: trong giai đoạn đổi hướng có hai nhóm tàu
        bay làm việc với hai đầu CHC khác nhau cùng lúc.
        """
        model = self.atc.model
        if model is None:
            return None
        ha, _ = model.chc_dang_dung(ma_cfg)
        n = model.nguong(ha) if ha else None
        return tv.truc_tu_nguong(n) if n is not None else None

    def diem_mach(self, truong: str, chc: str = "") -> str:
        """Lộ điểm ở trường ``truong`` (hiện dùng ``"if"``) của một đầu CHC, Bảng 42a.

        Khoá bảng có dạng ``"23L_23R"`` và danh sách có dạng
        ``["LT753", "LT754"]`` — vị trí trong khoá ứng với vị trí trong danh
        sách, nên 23R → LT754 và 05L → LT453 đúng như Bảng 42a.

        ``chc`` rỗng = đầu CHC **đang hạ cánh** của cấu hình hiện tại. `runway_swing`
        truyền tên đầu CHC khác vào để dựng trước mạch của cấu hình đích.
        """
        model = self.atc.model
        if model is None:
            return ""
        ten = (chc or "").strip().upper()
        if not ten:
            ha, _ = model.chc_dang_dung(self.atc.cau_hinh_chc)
            ten = (ha or "").upper()
        if not ten:
            return ""
        goc = (self.atc.cau_hinh.get("mach_iaf_if", {}) or {}).get(self.atc.san_bay, {})
        for khoa, muc in goc.items():
            if khoa.startswith("_"):
                continue
            # Bỏ mọi mục KHÔNG phải ánh xạ. Hồ sơ Bảng 42a mang thêm khoá siêu
            # dữ liệu (`nguon`, …) có giá trị là CHUỖI, mà lọc cũ chỉ bỏ khoá
            # bắt đầu bằng `_` nên chuỗi lọt xuống `muc.get(...)` →
            # ``AttributeError: 'str' object has no attribute 'get'``.
            #
            # VÌ SAO NGHIÊM TRỌNG HƠN VẺ NGOÀI (đo 30/12/2026): hàm này chạy
            # MỖI TICK qua `_ct4_xet_doi_dau`, và `update()` bắt mọi ngoại lệ
            # bằng cách đặt `enabled = False`. Nên một khoá siêu dữ liệu trong
            # hồ sơ VVTS làm CẢ lớp KSVKL ảo tự tắt ngay tick đầu:
            # `so_tick=1, enabled=False, che_do=OFF`, 0 bản ghi, 0 lệnh — nhìn
            # từ ngoài y hệt "bật rồi mà engine không làm gì". VVLT không có
            # khoá đó nên chạy bình thường, càng khó ngờ.
            if not isinstance(muc, dict):
                continue
            dau = khoa.split("_")
            ds = list(muc.get(truong, ()))
            if ten in dau and len(ds) == len(dau):
                return str(ds[dau.index(ten)]).upper()
        return ""

    def ten_if(self) -> str:
        """Lộ điểm IF của đầu CHC đang hạ cánh (Bảng 42a)."""
        return self.ten_if_cua_cfg(self.atc.cau_hinh_chc)

    def ten_if_cua_cfg(self, ma_cfg: str) -> str:
        """Lộ điểm IF của đầu CHC hạ cánh trong MỘT cấu hình bất kỳ.

        PHẢI tra theo ``ma_cfg``, không được dùng cấu hình đang hoạt động: trong
        giai đoạn đổi hướng, `phan_nhom` gọi hàm này cho cả cấu hình cũ lẫn cấu
        hình mới trong cùng một tick, và nếu cả hai cùng trả IF của đầu cũ thì
        nhóm chuyển đầu sẽ được dẫn về đúng cái đầu CHC vừa bị bỏ.
        """
        model = self.atc.model
        if model is None:
            return ""
        ha, _ = model.chc_dang_dung(ma_cfg)
        return self.diem_mach("if", ha or "")

    def cu_ly_chot_nm(self) -> float:
        """Cự ly đoạn tiếp cận chót FAP→ngưỡng của đầu đang dùng (Bảng 41)."""
        ha, _ = self.atc.model.chc_dang_dung(self.atc.cau_hinh_chc)
        return self.cu_ly_chot_cua(ha or "")

    def cu_ly_chot_cua(self, chc: str) -> float:
        """Cự ly đoạn tiếp cận chót FAP→ngưỡng của MỘT đầu CHC (Bảng 41)."""
        khoa = f"{self.atc.san_bay}_{(chc or '')[:2]}"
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

    # ------------------------------------------------------------------
    # CT2/CT3 — mây phủ cửa vào
    # ------------------------------------------------------------------

    def _cua_vao_bi_may_phu(self, ten: str) -> bool:
        """Khu chờ `ten` có bị ổ mây CB phủ không?

        CHỈ hỏi ổ mây (`loai="CB"`), KHÔNG hỏi vùng cấm: cửa vào bị vùng quân
        sự chiếm là việc của `chon_diem` (bảng `thay_the_fua`, tầng 1) và nó đã
        xử lý TRƯỚC khi tới đây. Hỏi cả hai thì một cửa vừa bị đổi vì quân sự
        lại bị đổi tiếp vì "bị chắn", và không ai lần ra cửa cuối đến từ đâu.
        """
        so = getattr(self, "vung_nguy_hiem", None)
        model = self.atc.model
        if so is None or model is None or not ten:
            return False
        kc = model.khu_cho(ten)
        lat = getattr(kc, "lat", None)
        lon = getattr(kc, "lon", None)
        if lat is None or lon is None:
            p = model.lo_diem(ten)
            lat, lon = getattr(p, "lat", None), getattr(p, "lon", None)
        if lat is None or lon is None:
            return False                 # thiếu toạ độ thì KHÔNG kết luận
        return bool(so.vung_chua_diem(lat, lon, None, loai="CB"))

    def _bang_thay_the_khu_cho(self) -> dict:
        """`khu_cho.thay_the_fua` từ hồ sơ luật. Rỗng nếu không có."""
        kho = (self.atc.cau_hinh or {}).get("khu_cho") or {}
        b = kho.get("thay_the_fua") or {}
        return {k: v for k, v in b.items() if not str(k).startswith("_")}

    # ------------------------------------------------------------------
    # CT4 — đổi đầu CHC khi mây chắn trục tiếp cận cuối
    # ------------------------------------------------------------------

    def _truc_cuoi_thong(self, ma_cfg: str) -> bool:
        """Trục `IF → ngưỡng` của cấu hình đó có thông không?

        Đo trên chính đoạn IF→ngưỡng chứ không phải quanh sân: CT4 nói về
        **trục tiếp cận cuối**, còn mây nằm chệch ra ngoài thì đã có lớp tránh
        ngang lo. Hỏi sổ vùng dùng chung nên vùng cấm cũng tính — một trục bị
        vùng cấm chắn thì đúng là không hạ được, dù cách xử lý là việc khác.
        """
        so = getattr(self, "vung_nguy_hiem", None)
        if so is None:
            return True
        truc = self.truc_cua_cfg(ma_cfg)
        ten_if = self.ten_if_cua_cfg(ma_cfg)
        model = self.atc.model
        if truc is None or not ten_if or model is None:
            return True                      # thiếu hình học thì KHÔNG kết luận
        p = model.lo_diem(ten_if)
        if p is None:
            return True
        return so.duong_thong(p.lat, p.lon, truc.lat, truc.lon, None)

    def _ct4_xet_doi_dau(self, t_sim: float, anh: dict[str, tv.TauBay]) -> None:
        """Một lượt xét CT4. Chỉ đổi khi `weather_swing` cho phép.

        VÌ SAO KHÔNG TỰ ĐỊNH NGHĨA "ĐẦU ĐỐI DIỆN": ghép cứng C1↔C2 là bịa —
        VVLT có tới C1..C4 và hồ sơ luật không nêu phép ghép nào. Thay vào đó
        thử MỌI cấu hình khác và lấy cái đầu tiên có trục thông; nếu không có
        cái nào thì `weather_swing` tự từ chối với lý do "đầu đối diện cũng bị
        chắn".
        """
        atc = self.atc
        model = atc.model
        if model is None or self.swing.dang_doi_chieu:
            return
        hien = atc.cau_hinh_chc
        khac = [c for c in (model.danh_sach_cau_hinh or ()) if c != hien]
        if not khac:
            return
        ung = next((c for c in khac if self._truc_cuoi_thong(c)), khac[0])

        so = getattr(self, "vung_nguy_hiem", None)
        q = self.doi_dau_may.xet(
            t_sim, hien, ung,
            truc_thong=self._truc_cuoi_thong,
            co_may=lambda: bool(so is not None and so.vung_bat("CB")),
        )
        if not q.nen_doi:
            return
        ok, thong_diep = self.swing.yeu_cau(q.cfg_moi, False, t_sim, anh)
        self.ghi_su_kien(
            t_sim, "", "RWY_SWING", q.cfg_moi,
            f"CT4 {q.ly_do} → {'đã yêu cầu đổi' if ok else 'bị từ chối'}: {thong_diep}",
        )
        if ok:
            # `da_doi` CHỈ gọi khi `swing` nhận — nếu không, đồng hồ nguội sẽ
            # chặn mọi lần thử sau trong 120 s dù chưa đổi được gì.
            self.doi_dau_may.da_doi(t_sim)

    def tick(self, t_sim: float, anh: dict[str, tv.TauBay]) -> None:
        """Một lượt điều hành. Thứ tự ưu tiên: M5 → SWING → M4 → M1 → M3.

        Bình thường chỉ có MỘT nhóm tàu bay (một đầu CHC đang hạ cánh). Trong
        giai đoạn đổi hướng có HAI nhóm, mỗi nhóm một trục và một IF riêng:
        M3/M4 chạy **theo nhóm** để Last ARR vẫn được dẫn về đầu cũ trong khi
        nhóm kia đã được dẫn theo đầu mới; còn M1/M5 và lưới dự phòng quét
        **toàn bộ** vì xung đột không phân biệt nhóm.

        ĐẦU MỖI TICK: đồng bộ cờ `actwp.swlastwp` — vá quanh lỗi lõi BlueSky
        làm tàu bay bị xoá giữa đường sau một lệnh `DIRECT` nhảy ngược chỉ số.
        Phải chạy TRƯỚC M4/M3 vì chính hai khối đó phát `DIRECT`.
        Xem `command_gate.dong_bo_co_waypoint_cuoi`.
        """
        self.dong_bo_co_waypoint_cuoi()
        # Dời ổ mây theo gió TRƯỚC mọi chiến thuật: tất cả đều hỏi hình học vùng
        # (`vung_cat_doan`), nên trôi sau thì trọn tick xét trên vị trí CŨ. Tính
        # theo dạng đóng từ mốc nên gọi mấy lần cũng ra đúng một chỗ.
        self.vung_nguy_hiem.cap_nhat_troi(t_sim)
        # Huỷ mực bay còn treo của chuyến VỪA chạm bánh. PHẢI đứng trước
        # `swing.phan_nhom` — chính nó gọi `chon_arr_cua`, nơi nạp `_da_ha_canh`,
        # nên chạy sau thì không còn bắt được lát cắt chuyển bay→đất.
        self.huy_clearance_sau_ha_canh(t_sim, anh)
        self._ct4_xet_doi_dau(t_sim, anh)
        nhom = self.swing.phan_nhom(anh)
        if not nhom:
            # Không dựng được nhóm ARR nào (mô hình sân chưa có đầu CHC đang
            # dùng) thì M1–M5 không chạy được — nhưng tàu ĐI và tàu QUÁ CẢNH
            # vẫn phải tránh vùng. Thoát sớm ở đây mà bỏ luôn lớp kia là đúng
            # cái lỗi "chỉ tàu đến mới được tránh" đang sửa.
            self.tranh_di.chay(t_sim, anh, set(), set())
            return
        tat_ca = {cs: tb for _, _, g in nhom for cs, tb in g.items()}
        truc_chinh = nhom[0][0]
        self._tra_tang_cho_bo_roi(t_sim, tat_ca)
        self._don_chong_cho(t_sim, tat_ca)
        for truc, _ten_if, g in nhom:
            self._cap_nhat_pha(t_sim, g, truc)
        self._m2(t_sim, nhom)
        da_xu_ly: set[str] = set()
        self._nav_du_phong(t_sim, tat_ca, da_xu_ly)
        self.m5.chay(t_sim, tat_ca, truc_chinh, da_xu_ly)
        self.swing.tick(t_sim, anh, da_xu_ly)
        for truc, ten_if, g in nhom:
            self.m4.chay(t_sim, g, truc, ten_if, da_xu_ly)
        self.m1.chay(t_sim, tat_ca, truc_chinh, da_xu_ly)
        for truc, ten_if, g in nhom:
            self.m3.chay(t_sim, g, truc, ten_if, da_xu_ly)
        # TRÁNH VÙNG CHO TÀU ĐI / QUÁ CẢNH — chạy SAU toàn bộ M1–M5 có chủ ý.
        # `tat_ca` là tập luồng ĐẾN; lớp này bỏ qua trọn vẹn những chiếc đó, nên
        # không một quyết định nào của luồng đến đổi vì nó. Chạy cuối cũng có
        # nghĩa `da_xu_ly` đã đầy đủ: chiếc nào vừa ăn lệnh của M1–M5 thì tick
        # này không bị chen thêm một `HDG` tránh vùng.
        self.tranh_di.chay(t_sim, anh, set(tat_ca), da_xu_ly)

    def _nav_du_phong(
        self, t_sim: float, arr: dict[str, tv.TauBay], da_xu_ly: set[str]
    ) -> None:
        """Hàng rào cuối: trả LNAV/VNAV cho tàu bay không còn ai đang dẫn.

        `HDG` tắt LNAV, `ALT` tắt VNAV. Nếu vì bất kỳ lý do gì mà tàu bay không
        còn trong vòng chờ, không còn bị M1 khoá tầng, không trong một đợt vector
        và không đang bay tiếp cận hụt, thì nó phải đang bám mạch bay của chính
        nó — cả ngang lẫn đứng.

        Hai hỏng hóc đã ĐO ĐƯỢC mà lớp này bịt:
         - LNAV tắt, không ai dẫn: tàu bay giữ nguyên hướng và bay thẳng ra khỏi
           vùng trời, xa nhất **276 NM**.
         - VNAV tắt sau khi RỜI VÒNG CHỜ: `_roi_vong_cho` chỉ phát `DIRECT <IF>`,
           mà `selalt` vẫn là tầng chờ và `swvnav` vẫn False (do lệnh `ALT` lúc
           vào khu chờ), nên tàu bay **bay bằng ở tầng chờ qua cả ngưỡng** — đo
           được 8937 ft khi còn 3,69 NM và 8000 ft khi còn 9,76 NM, đúng hai cặp
           sinh ra toàn bộ 27 mẫu LOS còn lại.
        """
        for cs, tb in arr.items():
            if cs in da_xu_ly:
                continue
            st = self.tt(cs)
            if self.cho.dang_cho(cs) or st.dang_vector or st.khoa_ha_do_cao:
                continue
            if cs in self.swing.dang_chuyen:
                continue  # đang dựng lại mạch cho đầu CHC mới, để SWING lo
            st_fl = self.atc.flights.lay(cs)
            if st_fl is not None and st_fl.pha is Pha.TIEP_CAN_HUT:
                continue
            if not tb.lnav:
                if self.phat(
                    t_sim, cs, "LNAV", "ON",
                    "Dự phòng: LNAV đang TẮT mà không có vector/vòng chờ nào đang "
                    "chạy — trả tàu bay về mạch bay của chính nó",
                ):
                    st.hdg_deg = None
                    da_xu_ly.add(cs)
            elif not tb.vnav:
                if self.phat(
                    t_sim, cs, "VNAV", "ON",
                    "Dự phòng: VNAV đang TẮT mà không còn khoá tầng nào — trả lại "
                    "biên dạng hạ độ cao của mạch bay",
                ):
                    st.alt_ft = None
                    da_xu_ly.add(cs)

    def huy_clearance_sau_ha_canh(
        self, t_sim: float, anh: dict[str, tv.TauBay]
    ) -> list[str]:
        """Huỷ huấn lệnh độ cao còn treo của tàu bay VỪA chạm bánh.

        VÌ SAO CẦN — ĐÃ ĐO 30/12/2026 trên kịch bản nghiệm thu `VVLT-ORBIT-SEQ`:
        HVN1903 nhận `ALT 5000` lúc t=1433 vì M4 cho tiếp cận hụt (phân cách
        2,7 NM < 3,5 NM, đã ở tốc độ sàn — quyết định ĐÚNG). Nó bay lại vòng
        tiếp cận và **chạm bánh lúc t=2838** (−2,3 ft, 136 kt). Nhưng lệnh
        `ALT 5000` kia **không ai huỷ**: chừng nào mấy lộ điểm cuối (cao độ 0,
        tốc độ 60) còn ghìm thì nó nằm yên, qua khỏi lộ điểm cuối là hết thứ
        ghìm và nó **leo thẳng lên đúng 5.000 ft rồi bay bằng** — khớp y trị số
        còn treo, nên đây là bằng chứng chứ không phải suy đoán.

        `_da_ha_canh` (xem `chon_arr_cua`) đã chặn việc bộ điều hành PHÁT THÊM
        lệnh cho chuyến đã hạ, nhưng nó không gỡ được trị số ĐÃ nằm trong lái tự
        động. Bỏ quản lý ≠ huỷ huấn lệnh.

        Chạy TRƯỚC `swing.phan_nhom` trong cùng một tick: `_da_ha_canh` lúc đó
        chưa chứa chuyến vừa tiếp đất, nên đây đúng là lát cắt bắt được *chuyển
        trạng thái* bay→đất, và mỗi chuyến chỉ bị xử lý một lần.

        Trả danh sách callsign đã huỷ, để bài kiểm đếm được.
        """
        ra: list[str] = []
        for cs, tb in anh.items():
            if not tb.tren_mat_dat or cs in self._da_ha_canh:
                continue
            st = self.tt(cs)
            # 1) Mực bay còn treo ở trên cao -> huỷ, nếu không nó leo lại.
            #    Chuyến hạ bình thường không có gì để huỷ, không nên ăn thêm lệnh.
            if st.alt_ft is not None and st.alt_ft > 0.0:
                if self.dat_alt(
                    t_sim, cs, 0.0,
                    f"Đã chạm bánh: HUỶ mực bay còn treo {st.alt_ft:.0f} ft "
                    "(huấn lệnh tiếp cận hụt cũ) để không leo lại sau khi hết mạch",
                    khan=True,
                ):
                    ra.append(cs)
        return ra

    # ĐÃ THỬ VÀ BỎ — `DELRTE` lúc chạm bánh (30/12/2026).
    #
    # Ý tưởng: HVN1903 tiếp đất lúc t=2835 nhưng tới t=3600 vẫn `iactwp=14/17`,
    # lộ điểm đang bám là `AKVUK`, còn `LT482`/`LT760` phía sau — đúng chuỗi tiếp
    # cận hụt M4 `ADDWPT` vào mà không ai dọn. Nó trượt trên mặt đất ở 210 kt về
    # phía AKVUK. Nên thử xoá mạch còn lại lúc chạm bánh.
    #
    # ĐO XONG THÌ TỆ HƠN, nên đã gỡ:
    #   trước: 5 chuyến thường dừng hẳn (gs 0), HVN1903 trượt 210 kt
    #   sau  : 5 chuyến thường kẹt ở gs 60, HVN1903 VẪN 210 kt
    # Xoá mạch lấy mất luôn mấy lộ điểm cuối (cao độ 0, tốc độ 60) vốn là thứ
    # hãm tàu bay về 0 — hỏng đúng những chuyến đang chạy ĐÚNG, mà chuyến hỏng
    # thì không chữa được. Gốc bệnh nằm ở M4: lúc quay lại tiếp cận
    # (`M4 hết chuỗi tiếp cận lại → DIRECT LT754`, t=2472) nó không dọn mấy lộ
    # điểm tiếp cận hụt nằm SAU cụm hạ cánh. Phải chữa ở đó, không phải ở đây.

    def chon_arr_cua(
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

        Trong lúc đang đổi hướng đường CHC thì KHÔNG dồn chồng: cả đoàn bị giữ
        tại khu chờ và phân cách ĐỨNG 1000 ft là thứ duy nhất còn giữ được, vì
        chiếc đang dựng lại mạch bay trôi thẳng không theo vòng chờ nào. Dồn
        xuống lúc đó là tự nguyện bỏ đi phép phân cách duy nhất còn hiệu lực.
        """
        for cs, muc in self.cho.don_chong():
            tb = arr.get(cs)
            if tb is None or not self._muc_trong_an_toan(cs, tb, arr, float(muc)):
                continue
            if self.swing.dang_doi_chieu:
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
        self,
        t_sim: float,
        nhom: list[tuple[tv.TrucCHC, str, dict[str, tv.TauBay]]],
    ) -> None:
        """Nạp số đo của MỌI nhóm vào cùng một hàng đợi AMAN.

        Dùng chung một hàng đợi cho cả hai đầu CHC trong giai đoạn chuyển tiếp là
        xấp xỉ **nghiêng về phía an toàn**: nó đòi giãn cách cả giữa những cặp
        thực ra hạ hai đầu khác nhau. Giai đoạn đó chỉ kéo dài vài phút.
        """
        d_if_thr = self.cu_ly_if_nm()
        dau_vao: list[DauVaoAman] = []
        for truc, ten_if, arr in nhom:
            dau_vao.extend(self._dau_vao_aman(arr, truc, ten_if, d_if_thr))
        self.aman.cap_nhat(t_sim, dau_vao)

    def _dau_vao_aman(
        self,
        arr: dict[str, tv.TauBay],
        truc: tv.TrucCHC,
        ten_if: str,
        d_if_thr: float,
    ) -> list[DauVaoAman]:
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
        return dau_vao

    def tom_tat(self) -> list[str]:
        dong = [self.aman.tom_tat(), self.cho.tom_tat(), self.swing.tom_tat()]
        cb = self.ma_tran.canh_bao()
        if cb:
            dong.append("CẢNH BÁO " + cb)
        dong.append(
            f"Huấn lệnh đã phát: {self.so_lenh_da_phat} · sự kiện LOS: "
            f"{len(self.su_kien_los)}"
        )
        # Thay đổi phương thức do vùng quân sự. Đọc trạng thái FUA từ lớp nền
        # (`entry.trang_thai_fua`) CHỨ KHÔNG giữ bản sao ở đây — hai nguồn trạng
        # thái song song đúng là lỗ hổng đã vá 29/12/2026.
        dong.extend(self.tranh_sua.tom_tat(getattr(self.atc, "trang_thai_fua", None)))
        dong.extend(self.tranh_di.tom_tat())
        return dong
