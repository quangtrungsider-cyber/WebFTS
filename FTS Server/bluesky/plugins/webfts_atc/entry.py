"""Thực thể (Entity) và các lệnh stack của plugin KSVKL ảo `webfts_atc`.

VÌ SAO LỚP NÀY KHÔNG NẰM TRONG `__init__.py`
---------------------------------------------
Bộ dò plugin của engine (`bluesky/core/plugin.py`, `Plugin.find_plugins`) quét
`plugins/**/*.py`, nên với một plugin dạng gói nó đăng ký tên module là
``bluesky.plugins.webfts_atc.__init__``. Python **thực thi `__init__.py` hai
lần** khi import tên đó: một lần làm gói ``bluesky.plugins.webfts_atc``, một lần
làm module ``...webfts_atc.__init__`` (đã đo thật, hai đối tượng lớp khác nhau).

Hậu quả nếu đặt lớp trong `__init__.py`: lớp được định nghĩa hai lần → hai
singleton khác nhau. `Command.addcommand` giữ **đối tượng lệnh ĐẦU TIÊN** (chỉ
in "Attempt to reimplement ..."), nên `VATC_ON` sẽ trỏ vào singleton mồ côi,
trong khi `init_plugin()` lại dựng singleton thứ hai — vòng lặp 1 Hz chạy trên
một đối tượng, còn lệnh stack sửa đối tượng kia.

Đặt lớp ở đây thì `from .entry import ...` được `sys.modules` lưu đệm, nên dù
`__init__.py` chạy hai lần vẫn chỉ có MỘT lớp, MỘT singleton, MỘT bộ lệnh stack.

HÀNG RÀO AN TOÀN
----------------
 - Mặc định `enabled = False`. Dòng đầu :meth:`WebftsAtc.update` là
   ``if not self.enabled: return``.
 - Toàn bộ `update()` bọc trong `try/except Exception`: lỗi → ghi traceback, tự
   `enabled = False`, không bao giờ để ngoại lệ thoát ra engine.
 - Lớp nền này KHÔNG phát huấn lệnh nào. :meth:`WebftsAtc.phat_huan_lenh` là
   cổng DUY NHẤT để phần sau phát lệnh, và nó ép: chế độ phải được phép phát,
   lệnh phải nằm trong danh sách cho phép, có giãn cách tối thiểu, có hạn mức
   mỗi tick, và mọi lệnh đi qua ``bs.stack.stack(...)``.
 - KHÔNG bao giờ ghi `traf.lat` / `traf.lon` (hay bất kỳ thuộc tính nào trong
   ``khoa_cung.cam_ghi_truc_tiep_thuoc_tinh``).
"""

# KHÔNG dùng `from __future__ import annotations` trong tệp này.
# PEP 563 biến chú thích `arg: 'txt'` thành chuỗi `"'txt'"` (còn nguyên dấu nháy),
# nên `argparsers.get("'txt'")` trả None → `Parameter.valid` = False → engine
# LẶNG LẼ BỎ QUA tham số đó khi phân tích dòng lệnh. Đã đo thật: với future
# import, `VATC_ON VVLT,SHADOW` mất cả hai tham số mà không báo lỗi.
# Mọi chú thích kiểu hiện đại (`X | None`, `dict[str, Any]`) đều chạy tốt trên
# Python 3.13 mà không cần future import.

import math
import traceback
from pathlib import Path
from typing import Any

import bluesky as bs
from bluesky import core, stack

from . import config as cfg
from . import traffic_view as tv
from .airport_model import AirportModel
from .app_controller import AppController
from .clearance_logger import ClearanceLogger
from .flight_state import FlightStateStore
from .hazard_manager import LOAI_CB

TEN_PLUGIN = "WEBFTS_ATC"

#: Thư mục nhật ký: FTS Server/output/vatc (cùng gốc với `log_path` ở settings.cfg).
THU_MUC_NHAT_KY = cfg.THU_MUC_PLUGIN.parents[2] / "output" / "vatc"

#: Cấu hình đường CHC mặc định khi `VATC_ON` không nêu.
#: C2 là cấu hình danh định chiếm ≈ 75% thời gian (Bảng 26 R2, Thuyết minh V4.1).
CAU_HINH_CHC_MAC_DINH = "C2"

SAN_BAY_MAC_DINH = "VVLT"


class WebftsAtc(core.Entity):
    """KSVKL ảo cho cụm Long Thành – Tân Sơn Nhất (lớp nền, Milestone 1)."""

    def __init__(self) -> None:
        super().__init__()

        # --- hàng rào an toàn: TẮT khi khởi động ---
        self.enabled: bool = False
        self.che_do: str = "OFF"

        self.san_bay: str = SAN_BAY_MAC_DINH
        self.cau_hinh_chc: str = CAU_HINH_CHC_MAC_DINH
        self.phan_cach_nm: float = 0.0

        self.cau_hinh: dict[str, Any] = {}
        self.khoa_cung: dict[str, Any] = {}
        self.model: AirportModel | None = None
        self.flights = FlightStateStore()
        self.logger = ClearanceLogger(THU_MUC_NHAT_KY)
        # Đẩy quyết định CÓ NHÃN lên giao diện. Đi nhờ đường `ECHO` sẵn có của
        # engine (engine -> cổng 11001 -> BlueSkyProxy -> Socket.IO 'echo' ->
        # trình duyệt) nên KHÔNG phải sửa lõi BlueSky và cũng không cần mở thêm
        # cổng nào. Tiền tố `VATC_LOG ` để phía giao diện lọc ra khỏi dòng
        # ECHO thường mà không phải đoán.
        self.logger.dat_bo_phat(self._day_len_giao_dien)

        self.trang_thai_fua: dict[str, str] = {}

        #: Lớp điều hành (M1–M5). Dựng sau khi đã nạp cấu hình.
        self.controller: AppController | None = None

        self.so_tick: int = 0
        self.so_loi: int = 0
        self.loi_cuoi: str = ""
        self._lenh_tick_nay: int = 0

        # Nạp cấu hình ngay để `VATC_STATUS` báo được lỗi cấu hình khi còn TẮT.
        self._nap_cau_hinh_an_toan()

    # ------------------------------------------------------------------
    # nạp cấu hình
    # ------------------------------------------------------------------

    def _nap_cau_hinh_an_toan(self) -> str:
        """Nạp cấu hình, nuốt lỗi và ghi lại. Trả về thông điệp trạng thái."""
        try:
            self.cau_hinh = cfg.nap_cau_hinh()
            self.khoa_cung = dict(self.cau_hinh.get("khoa_cung", {}))
            self.model = AirportModel.tu_cau_hinh(self.cau_hinh, self.san_bay)
            self.phan_cach_nm = float(
                self.cau_hinh.get("phan_cach", {})
                .get("giam_sat", {})
                .get("trong_arr_nm", 3.0)
            )
            return (
                f"Đã nạp cấu hình: {self.model.so_lo_diem()} lộ điểm, "
                f"{len(self.model.danh_sach_chc)} ngưỡng CHC, "
                f"{len(self.model.danh_sach_khu_cho())} khu chờ."
            )
        except Exception as e:  # noqa: BLE001 - nạp cấu hình không được làm sập
            self.cau_hinh = {}
            self.khoa_cung = {}
            self.model = None
            self.so_loi += 1
            self.loi_cuoi = f"nạp cấu hình: {e}"
            return f"LỖI nạp cấu hình: {e}"

    # ------------------------------------------------------------------
    # vòng lặp 1 Hz — khung + fail-safe
    # ------------------------------------------------------------------

    @core.timed_function(name="webfts_atc", dt=1.0)
    def update(self) -> None:
        """Vòng lặp định kỳ 1 Hz.

        Thứ tự: đồng bộ bảng trạng thái → chụp ảnh giao thông (chỉ đọc) → giao
        cho :class:`app_controller.AppController` chạy M1–M5. Toàn bộ bọc trong
        `try/except`: lỗi của lớp điều hành làm plugin TỰ TẮT, không bao giờ làm
        sập engine.
        """
        # Nhịp tim trạng thái — ĐẶT TRƯỚC cổng `enabled` CÓ CHỦ Ý.
        #
        # Thứ giao diện cần biết nhất lại đúng là lúc plugin đang TẮT. Đặt sau
        # cổng thì khi plugin tự tắt vì lỗi, nó im luôn, và giao diện vẫn hiện
        # "ĐANG PHÁT LỆNH" mãi mãi — chính cảnh đã làm mất cả ngày 30-31/12.
        self._nhip_trang_thai()

        if not self.enabled:
            return
        try:
            self._lenh_tick_nay = 0
            self.so_tick += 1
            t_sim = float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0)
            self._dong_bo_traffic(t_sim)
            if self.controller is not None:
                self.controller.tick(t_sim, tv.chup(getattr(bs, "traf", None)))
        except Exception:  # noqa: BLE001 - fail-safe: KHÔNG BAO GIỜ làm sập server
            self._tu_tat_vi_loi()

    def _dong_bo_traffic(self, t_sim: float = 0.0) -> None:
        """Gỡ khỏi bảng trạng thái những tàu bay engine đã xoá."""
        traf = getattr(bs, "traf", None)
        dang_co = set(getattr(traf, "id", ()) or ())
        da_bo = self.flights.dong_bo_voi(dang_co)
        if da_bo and self.controller is not None:
            for cs in da_bo:
                self.controller.quen_tau_bay(cs, t_sim)

    def _tu_tat_vi_loi(self) -> None:
        """Ghi traceback và TỰ TẮT. Không ném lại ngoại lệ."""
        self.so_loi += 1
        tb = traceback.format_exc()
        self.loi_cuoi = tb.strip().splitlines()[-1] if tb else "không rõ"
        self.enabled = False
        self.che_do = "OFF"
        print(f"[webfts_atc] LỖI trong vòng lặp 1 Hz — tự TẮT plugin:\n{tb}")
        try:
            stack.stack("ECHO [webfts_atc] Lỗi trong vòng lặp — plugin đã TỰ TẮT.")
        except Exception:  # noqa: BLE001 - ngay cả ECHO cũng không được làm sập
            pass

    # ------------------------------------------------------------------
    # RESET / IC — xoá sạch state
    # ------------------------------------------------------------------

    @core.timed_function(name="webfts_atc.reset", hook="reset")
    def on_reset(self) -> None:
        """Hook `reset` của engine — chạy khi `RESET` và khi `IC` nạp kịch bản mới."""
        try:
            self.enabled = False
            self.che_do = "OFF"
            self.flights.xoa_sach()
            self.logger.xoa_sach()
            self.trang_thai_fua.clear()
            if self.controller is not None:
                self.controller.xoa_sach()
            self.so_tick = 0
            self._lenh_tick_nay = 0
        except Exception:  # noqa: BLE001
            print(
                f"[webfts_atc] Lỗi khi xoá state lúc RESET:\n{traceback.format_exc()}"
            )

    # ------------------------------------------------------------------
    # cổng phát huấn lệnh DUY NHẤT
    # ------------------------------------------------------------------

    def phat_huan_lenh(
        self, callsign: str, lenh: str, tham_so: str = "", ly_do: str = "",
        nhan: str = ""
    ) -> bool:
        """Cổng DUY NHẤT để phát huấn lệnh. Trả về True nếu đã thực sự phát.

        Ép đủ năm điều kiện, bất kỳ điều nào trượt cũng chỉ ghi nhật ký với
        ``da_phat=False``:

        1. Plugin đang bật.
        2. Chế độ được phép phát (``RULE_ONLY``/``HYBRID_AI``; ``SHADOW`` thì
           không).
        3. ``lenh`` nằm trong ``khoa_cung.lenh_duoc_phep`` **và** trong
           :data:`config.LENH_DUOC_PHEP_TOI_DA`.
        4. Chưa vượt hạn mức lệnh của tick.
        5. Đủ giãn cách tối thiểu kể từ huấn lệnh trước của chính tàu bay đó.
        """
        lenh = (lenh or "").strip().upper()
        callsign = (callsign or "").strip().upper()
        t_sim = float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0)
        st = self.flights.lay(callsign)

        def _tu_choi(vi_sao: str) -> bool:
            self.logger.ghi(
                t_sim=t_sim,
                callsign=callsign,
                lenh=lenh,
                tham_so=tham_so,
                che_do=self.che_do,
                da_phat=False,
                nhan=nhan,
                pha=st.pha.value if st else "",
                ly_do=f"{ly_do} | từ chối: {vi_sao}" if ly_do else f"từ chối: {vi_sao}",
            )
            if st is not None:
                st.ghi_huan_lenh(t_sim, lenh, tham_so, da_phat=False, ghi_chu=vi_sao)
            return False

        if not self.enabled:
            return _tu_choi("plugin đang TẮT")

        duoc_phep = set(self.khoa_cung.get("lenh_duoc_phep", ()))
        if lenh not in duoc_phep or lenh not in cfg.LENH_DUOC_PHEP_TOI_DA:
            return _tu_choi(f"lệnh {lenh!r} không nằm trong danh sách cho phép")

        if not cfg.che_do_duoc_phat_lenh(self.che_do):
            return _tu_choi(f"chế độ {self.che_do} không phát lệnh")

        han_muc = int(self.khoa_cung.get("so_lenh_toi_da_moi_tick", 8))
        if self._lenh_tick_nay >= han_muc:
            return _tu_choi(f"đã đạt hạn mức {han_muc} lệnh/tick")

        gian_cach = float(
            self.khoa_cung.get("giay_toi_thieu_giua_hai_huan_lenh_cung_tau", 5.0)
        )
        if st is not None and not st.du_gian_cach_huan_lenh(t_sim, gian_cach):
            return _tu_choi(f"chưa đủ giãn cách {gian_cach:g} s")

        chuoi = f"{lenh} {callsign} {tham_so}".strip()
        bs.stack.stack(chuoi)
        self._lenh_tick_nay += 1
        self.logger.ghi(
            t_sim=t_sim,
            callsign=callsign,
            lenh=lenh,
            tham_so=tham_so,
            che_do=self.che_do,
            da_phat=True,
            pha=st.pha.value if st else "",
            ly_do=ly_do,
            nhan=nhan,
        )
        if st is not None:
            st.ghi_huan_lenh(t_sim, lenh, tham_so, da_phat=True, ghi_chu=ly_do)
        return True

    # ------------------------------------------------------------------
    # vùng nguy hiểm (P/R/D)
    # ------------------------------------------------------------------

    #: Tệp P/R/D dùng cho bộ điều hành. CỐ Ý lấy bản phục vụ giao diện chứ
    #: không phải bản trong `FTS Server/data`: đây là tệp DUY NHẤT nằm trong
    #: git, nên một bản sao sạch của kho cũng chạy được. Hai tệp có lược đồ
    #: khác nhau (bản này dồn thuộc tính vào chuỗi `description` phẳng) —
    #: `prd_limits._goc_cua()` đọc được cả hai.
    TEP_PRD = ("WebATM", "static", "data", "vatm_kmz", "vatm_prd_airspace.geojson")

    #: Vùng có tên trong ma trận FUA V4.1 nhưng KHÔNG có đa giác trong kho.
    #: Đối chiếu 28/12/2026: cả bốn nhóm đều vắng mặt. Chúng vào sổ riêng để
    #: TẦNG 1 (đổi phương thức theo tên vùng) dùng được, còn tầng 2 (tránh hình
    #: học) thì biết mà bỏ qua thay vì im lặng không làm gì.
    VUNG_CHI_CO_TEN = ("KV80", "KV81", "KV82", "KV83", "KV84", "KV85",
                       "KV86", "KV87", "KV88", "KV466C", "DQ BV", "HL BV")

    def _nap_vung_prd(self) -> dict:
        """Nạp vùng P/R/D vào sổ của bộ điều hành. MỌI vùng vào ở trạng thái TẮT.

        Gọi khi `VATC_ON` dựng lại `AppController`. Nạp ở đây chứ không ở
        `AppController.__init__` vì đường dẫn tệp là việc của lớp nền (`entry`),
        còn `app_controller` thì cố ý không biết gì về hệ tệp.

        TẮT HẾT KHI NẠP là có chủ ý: bật một vùng cấm nghĩa là thay đổi luồng
        bay thật, phải do người dùng quyết qua `VATC_FUA` hoặc bảng SUA/FUA,
        không được tự bật vì "có trong dữ liệu".
        """
        try:
            so = self.controller.vung_nguy_hiem
            tk = so.nap_prd(cfg.GOC_KHO.joinpath(*self.TEP_PRD),
                            self.VUNG_CHI_CO_TEN)
        except Exception as e:  # noqa: BLE001
            # Không có vùng cấm thì bộ điều hành vẫn phải chạy được — thiếu dữ
            # liệu P/R/D làm MẤT khả năng tránh, nhưng không được làm sập cả
            # lớp điều hành bay.
            return {"loi": f"{type(e).__name__}: {e}"}
        return tk

    def _dong_vung_prd(self) -> list[str]:
        """Dòng tóm tắt vùng P/R/D, dùng CHUNG cho `VATC_ON` và `VATC_STATUS`.

        Trước đây chỉ `VATC_ON` in dòng này nên `VATC_STATUS` không hề nhắc tới
        vùng nguy hiểm — bật `VVD32` xong gõ `VATC_STATUS` thì không thấy gì,
        tưởng chưa bật. Gom về một chỗ để hai lệnh không bao giờ lệch nhau.

        Dòng thứ hai chỉ hiện khi có vùng được ĐÈ TAY dải cao: số người dùng gõ
        phải nhìn thấy được, nếu không thì không ai kiểm lại được vì sao một
        vùng hết chắn mực bay nào đó.
        """
        tk = getattr(self, "thong_ke_prd", None)
        if not tk:
            return []
        if tk.get("loi"):
            return [f"Vùng P/R/D: KHÔNG nạp được — {tk['loi']}"]
        so = self.controller.vung_nguy_hiem if self.controller else None
        if so is None:
            return []
        tt = so.trang_thai()
        ra = [
            f"Vùng P/R/D: {tk['so_vung']} có hình học "
            f"({tk['so_tranh_ngang']} phải tránh ngang vì thiếu cao độ), "
            f"{tk['so_chi_co_ten']} chỉ có tên; "
            f"đang bật: {', '.join(tt.get('dang_bat') or ['(không)'])}"
        ]
        de_tay = [
            v for v in so.vung_bat()
            if v.gioi_han.nguon == so.NGUON_NGUOI_DUNG
        ]
        for v in sorted(de_tay, key=lambda x: x.ma):
            tran = ("vô hạn" if v.gioi_han.tran_ft == math.inf
                    else f"{v.gioi_han.tran_ft:.0f} ft")
            ra.append(
                f"   {v.ma}: dải cao ĐÈ TAY {v.gioi_han.san_ft:.0f} ft – {tran}, "
                f"biên đệm {v.buffer_nm:.1f} NM (không phải số của kho)"
            )
        return ra

    # ------------------------------------------------------------------
    # đẩy quyết định lên giao diện
    # ------------------------------------------------------------------

    #: Tiền tố để phía giao diện lọc dòng nhật ký ra khỏi ECHO thường.
    TIEN_TO_NHAT_KY = "VATC_LOG "

    def _day_len_giao_dien(self, ban_ghi: dict) -> None:
        """Đẩy MỘT bản ghi có nhãn lên giao diện qua đường ``ECHO`` của engine.

        VÌ SAO ĐI NHỜ ``ECHO`` CHỨ KHÔNG MỞ KÊNH RIÊNG: plugin chạy trong tiến
        trình engine, còn giao diện nối vào WebATM — hai tiến trình khác nhau,
        nối với nhau qua cổng 11000/11001. Đường ``ECHO`` đã đi trọn tuyến đó
        (engine → 11001 → ``BlueSkyProxy`` → Socket.IO ``echo`` → trình duyệt)
        và giao diện đã có sẵn bộ xử lý. Mở kênh mới nghĩa là sửa lõi BlueSky —
        đúng điều đề bài cấm.

        GIỚI HẠN ĐÃ BIẾT: ``ECHO`` là kênh văn bản dùng chung, không bảo đảm
        thứ tự so với các dòng ECHO khác và có thể bị cắt nếu quá dài. Vì vậy
        chỉ đẩy các trường cần cho việc hiển thị; **tệp JSONL vẫn là bản gốc
        đầy đủ**, không được coi dòng ECHO là nguồn giải trình.

        CỐ Ý KHÔNG BẮT NGOẠI LỆ Ở ĐÂY: `ClearanceLogger._phat` đã bọc lời gọi
        này trong try/except, đếm vào `so_loi_phat` và báo đúng một lần. Bắt
        thêm ở đây nghĩa là hai nơi cùng nuốt lỗi, và nơi nào nuốt trước thì
        nơi kia không bao giờ đếm được — kiểu hỏng chỉ lộ ra khi đã mất số liệu.
        """
        import json as _json

        gon = {k: ban_ghi[k] for k in
               ("t_sim", "callsign", "lenh", "tham_so", "nhan", "da_phat")
               if k in ban_ghi}
        if ban_ghi.get("ly_do"):
            gon["ly_do"] = str(ban_ghi["ly_do"])[:160]
        chuoi = _json.dumps(gon, ensure_ascii=False, separators=(",", ":"))
        bs.stack.stack(f"ECHO {self.TIEN_TO_NHAT_KY}{chuoi}")

    #: Tiền tố dòng ECHO mang TRẠNG THÁI plugin. Khác tiền tố nhật ký huấn lệnh
    #: để giao diện tách được hai loại mà không phải phân tích nội dung.
    TIEN_TO_TRANG_THAI = "VATC_STATE "

    #: Bao nhiêu tick thì đẩy trạng thái một lần. `update()` chạy 1 Hz, nên 2 =
    #: hai giây. Đủ nhanh để người dùng thấy ngay sau khi bấm nút, đủ thưa để
    #: không lấp kênh ECHO vốn dùng chung với mọi thông báo khác của engine.
    TICK_MOI_LAN_DAY_TRANG_THAI = 2

    def _nhip_trang_thai(self) -> None:
        """Đẩy trạng thái THẬT của plugin lên giao diện, kể cả khi đang TẮT.

        VÌ SAO CẦN (31/12/2026). Hàng ⚙️ KSVKL ảo trên giao diện trước đây chỉ
        hiện ĐIỀU ĐÃ GỬI, vì không có đường nào để engine nói ngược lại. Hệ quả
        gặp liên tiếp trong hai ngày: khởi động lại engine xong, giao diện vẫn
        xanh "ĐANG PHÁT LỆNH" trong khi plugin đã tắt sạch — người dùng vẽ mây,
        bật vùng, chạy kịch bản, và không hiểu vì sao không có gì xảy ra. Mỗi
        lần chẩn ra đều phải đi đọc `FTS Server/output/vatc/*.jsonl` bằng tay.

        BẮT MỌI NGOẠI LỆ, KHÁC HẲN :meth:`_day_len_giao_dien`. Hàm kia được
        `ClearanceLogger._phat` bọc sẵn nên cố ý không bắt. Hàm này thì
        `update()` gọi thẳng, mà `update()` xử lý ngoại lệ bằng cách TỰ TẮT
        plugin. Không bắt ở đây nghĩa là một lỗi trong chính bộ báo trạng thái
        sẽ tắt cả KSVKL ảo — đúng loại hỏng mà nó sinh ra để phát hiện.
        """
        try:
            self._tick_trang_thai = getattr(self, "_tick_trang_thai", 0) + 1
            if self._tick_trang_thai % self.TICK_MOI_LAN_DAY_TRANG_THAI:
                return

            so = None
            if self.controller is not None:
                so = getattr(self.controller, "vung_nguy_hiem", None)
            vung_bat = []
            if so is not None:
                try:
                    vung_bat = list(so.vung_bat())
                except Exception:  # noqa: BLE001 - sổ vùng hỏng không được chặn nhịp tim
                    vung_bat = []
            so_may = sum(1 for v in vung_bat if getattr(v, "loai", "") == "CB")

            gon = {
                "bat": bool(self.enabled),
                "che_do": self.che_do,
                "san": self.san_bay,
                "chc": self.cau_hinh_chc,
                "tick": self.so_tick,
                "vung": len(vung_bat),
                "may": so_may,
                "loi": self.so_loi,
            }
            if self.loi_cuoi:
                gon["loi_cuoi"] = str(self.loi_cuoi)[:140]

            import json as _json
            chuoi = _json.dumps(gon, ensure_ascii=False, separators=(",", ":"))
            bs.stack.stack(f"ECHO {self.TIEN_TO_TRANG_THAI}{chuoi}")
        except Exception:  # noqa: BLE001 - xem lý do ở docstring
            pass

    # ------------------------------------------------------------------
    # lệnh stack
    # ------------------------------------------------------------------

    @stack.command(name="VATC_ON")
    def vatc_on(
        self,
        airport: "txt" = SAN_BAY_MAC_DINH,  # noqa: F821
        mode: "txt" = "SHADOW",  # noqa: F821
        sep: float = -1.0,
        cfgcode: "txt" = "",  # noqa: F821
    ):
        """VATC_ON airport,mode,[sep],[cfg] — bật KSVKL ảo.

        airport : VVLT | VVTS
        mode    : OFF | SHADOW | RULE_ONLY | HYBRID_AI
        sep     : phân cách giám sát tối thiểu (NM); bỏ qua = lấy từ cấu hình
        cfg     : cấu hình đường CHC C1..C4; bỏ qua = C2 (danh định ≈ 75%)
        """
        try:
            che_do = cfg.chuan_hoa_che_do(mode)
        except cfg.LoiCauHinh as e:
            return False, str(e)

        icao = (airport or "").strip().upper()
        ds_san_bay = list(self.cau_hinh.get("san_bay", {}))
        if not self.cau_hinh:
            thong_diep = self._nap_cau_hinh_an_toan()
            if self.model is None:
                return False, f"Không bật được: {thong_diep}"
            ds_san_bay = list(self.cau_hinh.get("san_bay", {}))
        if icao not in ds_san_bay:
            return False, (
                f"Sân bay {icao!r} không có trong cấu hình. "
                f"Hợp lệ: {', '.join(sorted(ds_san_bay))}"
            )

        ma_cfg = (cfgcode or CAU_HINH_CHC_MAC_DINH).strip().upper()

        try:
            model = AirportModel.tu_cau_hinh(self.cau_hinh, icao)
        except Exception as e:  # noqa: BLE001
            return False, f"Không dựng được mô hình sân bay {icao}: {e}"

        if model.cau_hinh_chc(ma_cfg) is None:
            return False, (
                f"Cấu hình đường CHC {ma_cfg!r} không có. "
                f"Hợp lệ: {', '.join(model.danh_sach_cau_hinh)}"
            )

        self.model = model
        self.san_bay = icao
        self.cau_hinh_chc = ma_cfg
        self.che_do = che_do
        # Lớp điều hành phải dựng LẠI: nó giữ tham chiếu tới mô hình sân bay và
        # tới ma trận phân cách đọc từ cấu hình, cả hai vừa đổi.
        self.controller = AppController(self)
        self.thong_ke_prd = self._nap_vung_prd()
        if sep is not None and sep > 0:
            self.phan_cach_nm = float(sep)
        self.enabled = che_do != "OFF"
        self.so_loi = 0
        self.loi_cuoi = ""
        # Bật lại = bắt đầu hạn mức lệnh mới. Nếu không đặt lại, hạn mức còn sót
        # từ tick trước sẽ chặn hết lệnh cho tới khi `update()` chạy lượt kế.
        self._lenh_tick_nay = 0

        if self.enabled and not self.logger.dang_mo:
            self.logger.bat_dau(nhan=f"{icao}_{che_do}")

        ha, cat = model.chc_dang_dung(ma_cfg)
        dong = [
            f"[webfts_atc] BẬT — {icao}, chế độ {che_do}, cấu hình {ma_cfg} "
            f"(hạ {ha or '?'} / cất {cat or '?'}), phân cách {self.phan_cach_nm:g} NM.",
            f"Lộ điểm {model.so_lo_diem()} · ngưỡng CHC {len(model.danh_sach_chc)} "
            f"· khu chờ {len(model.danh_sach_khu_cho())}.",
        ]
        if che_do == "SHADOW":
            dong.append("SHADOW: chỉ ghi nhật ký huấn lệnh dự kiến, KHÔNG phát lệnh.")
        if che_do == "HYBRID_AI":
            dong.append(cfg.tom_tat_env())
        dong.extend(self._dong_vung_prd())
        if self.logger.duong_dan is not None:
            dong.append(f"Nhật ký: {self.logger.duong_dan}")
        truc = self.controller.truc()
        mo_ta_truc = (
            f"{truc.ten} {truc.huong_vao_deg:.2f}° (phía Nam = "
            f"{'phải' if truc.dau_nam > 0 else 'trái'} trục kéo dài)"
            if truc is not None
            else "KHÔNG dựng được"
        )
        dong.append(
            f"Lớp điều hành M1–M5: IF {self.controller.ten_if() or '?'} · trục "
            f"{mo_ta_truc}. runway_swing và lớp AI thuộc phần sau."
        )
        for c in model.canh_bao():
            dong.append(f"CẢNH BÁO {c}")
        return True, "\n".join(dong)

    @stack.command(name="VATC_OFF")
    def vatc_off(self):
        """VATC_OFF — tắt KSVKL ảo và đóng nhật ký."""
        da_bat = self.enabled
        self.enabled = False
        self.che_do = "OFF"
        self.logger.dong()
        return True, (
            "[webfts_atc] ĐÃ TẮT."
            if da_bat
            else "[webfts_atc] Vốn đã tắt (không làm gì)."
        )

    @stack.command(name="VATC_STATUS")
    def vatc_status(self):
        """VATC_STATUS — báo trạng thái KSVKL ảo."""
        dong = [
            f"[webfts_atc] enabled={self.enabled} · chế độ={self.che_do} "
            f"· sân bay={self.san_bay} · cấu hình CHC={self.cau_hinh_chc} "
            f"· phân cách={self.phan_cach_nm:g} NM",
            f"Tick 1 Hz đã chạy: {self.so_tick} · lỗi: {self.so_loi}"
            + (f" · lỗi cuối: {self.loi_cuoi}" if self.loi_cuoi else ""),
        ]
        if self.model is None:
            dong.append("Cấu hình: CHƯA NẠP ĐƯỢC.")
        else:
            dong.append(
                f"Cấu hình: {self.model.so_lo_diem()} lộ điểm · "
                f"ngưỡng CHC {', '.join(self.model.danh_sach_chc)} · "
                f"khu chờ {len(self.model.danh_sach_khu_cho())} "
                f"(cửa vào TMC {len(self.model.danh_sach_khu_cho('cua_vao_tmc'))})"
            )
        dong.append(
            f"Chuyến bay đang theo dõi: {len(self.flights)} {self.flights.dem_theo_pha()}"
        )
        dong.append(
            f"Nhật ký: {self.logger.so_luong()} bản ghi "
            f"({self.logger.so_luong(chi_da_phat=True)} đã phát) · "
            f"tệp={self.logger.duong_dan or '—'}"
        )
        if self.trang_thai_fua:
            dong.append(f"FUA: {self.trang_thai_fua}")
        dong.extend(self._dong_vung_prd())
        if self.controller is not None:
            dong.extend(self.controller.tom_tat())
        if self.che_do == "HYBRID_AI":
            dong.append(cfg.tom_tat_env())
        return True, "\n".join(dong)

    @stack.command(name="VATC_FUA")
    def vatc_fua(
        self,
        zone: "txt" = "",  # noqa: F821
        state: "txt" = "",  # noqa: F821
        lower: float = -1.0,
        upper: float = -1.0,
        buffer: float = -1.0,
    ):
        """VATC_FUA zone,state,[lower_ft],[upper_ft],[buffer_nm] — trạng thái FUA.

        zone      : VVR19 | KV466C | KV88 | VVD32 | ... (Bảng 32 Thuyết minh V4.1)
        state     : ON | OFF  (Xanh = OFF/không hoạt động; Vàng-Đỏ = ON/hoạt động)
        lower_ft  : sàn vùng, ft AMSL. Bỏ qua (hoặc -1) = giữ nguyên của kho.
        upper_ft  : trần vùng, ft AMSL. Bỏ qua (hoặc -1) = giữ nguyên. Đặt MỖI
                    sàn trên một vùng `tranh_ngang` thì trần thành VÔ HẠN — đó
                    là cách nói "vùng này cao vô tận nhưng sàn thì tôi biết".
        buffer_nm : biên đệm quanh vùng, NM. Bỏ qua = giữ nguyên (P/R/D: 3 NM).

        Ba tham số sau là **số của NGƯỜI DÙNG**, không phải của kho: dùng khi
        NOTAM / văn bản hiệp đồng cho dải cao thật mà nguồn AIXM không có. Đặt
        dải cao sẽ GỠ cờ `tranh_ngang` của vùng (22/74 vùng đang mang cờ đó và
        vì thế chắn mọi mực bay) — xem `hazard_manager.dat_trang_thai`.

        `VATC_ON` nạp lại sổ vùng từ kho nên MỌI đè tay bị xoá; đặt lại sau khi
        bật lớp điều hành, hoặc ghi vào `.scn` sau dòng `VATC_ON`.
        """
        if not zone:
            if not self.trang_thai_fua:
                return True, "[webfts_atc] Chưa đặt trạng thái FUA nào (mặc định: OFF)."
            return True, "[webfts_atc] FUA: " + ", ".join(
                f"{k}={v}" for k, v in sorted(self.trang_thai_fua.items())
            )

        z = zone.strip().upper()
        s = (state or "").strip().upper()
        if s in ("XANH",):
            s = "OFF"
        elif s in ("VANG", "DO", "VÀNG", "ĐỎ"):
            s = "ON"
        # `AVOID` = bật VÀ ép tầng 2 tránh hình học, bất kể hạng P/R/D. Dành cho
        # NOTAM nói một vùng hạn chế lần này KHÔNG hiệp đồng được. Làm bằng một
        # trạng thái thứ ba thay vì thêm tham số thứ sáu: nó thuộc về cùng một
        # câu hỏi ("vùng này đang thế nào"), và đọc trong `.scn` cũng rõ nghĩa.
        ep_tranh: bool | None = None
        if s in ("AVOID", "TRANH"):
            s, ep_tranh = "ON", True
        if s not in ("ON", "OFF"):
            return False, (
                f"Trạng thái {state!r} không hợp lệ. Dùng ON, OFF hoặc AVOID "
                "(AVOID = bật và ÉP tránh hình học kể cả với vùng hạn chế)."
            )

        # Quy ước "bỏ qua" của lệnh stack: -1 (giống `sep` của `VATC_ON`). Dùng
        # None ở tầng trong để phân biệt "không đặt" với "đặt bằng 0" — sàn 0 ft
        # (mặt đất) là trị số HỢP LỆ và rất hay gặp, nên không được gộp hai thứ.
        san = None if lower is None or float(lower) < 0.0 else float(lower)
        tran = None if upper is None or float(upper) < 0.0 else float(upper)
        bien = None if buffer is None or float(buffer) < 0.0 else float(buffer)
        if san is not None and tran is not None and san > tran:
            return False, (
                f"Sàn {san:.0f} ft cao hơn trần {tran:.0f} ft. KHÔNG tự hoán đổi — "
                "hãy kiểm lại NOTAM rồi gõ đúng thứ tự lower,upper."
            )

        # Ghi `trang_thai_fua` SAU khi sổ vùng đã nhận, và hoàn nguyên nếu sổ từ
        # chối: hai nguồn trạng thái này phải cùng đúng hoặc cùng không đổi. Bản
        # trước ghi dict ngay tại đây nên một lệnh bị từ chối vì dải cao mâu
        # thuẫn vẫn kịp đổi `trang_thai_fua` — tức lệnh báo LỖI mà vẫn đổi được
        # phương thức khu chờ ở tầng 1.
        fua_cu = self.trang_thai_fua.get(z)

        def _hoan_nguyen() -> None:
            if fua_cu is None:
                self.trang_thai_fua.pop(z, None)
            else:
                self.trang_thai_fua[z] = fua_cu

        self.trang_thai_fua[z] = s
        dong = [f"[webfts_atc] FUA {z} = {s}."]

        # NỐI VÀO SỔ VÙNG NGUY HIỂM (P2). Trước đây lệnh này CHỈ ghi vào
        # `trang_thai_fua` — một dict phẳng mà duy nhất phần thay thế khu chờ
        # đọc tới. Hệ quả đã đo 29/12/2026: `VATC_FUA VVD32,ON` trả True trong
        # khi sổ vùng vẫn rỗng, tức bật một vùng cấm mà không gì tránh nó cả.
        #
        # Giữ NGUYÊN `trang_thai_fua` thay vì thay thế: phần thay thế khu chờ
        # (Bảng 30/32) vẫn đọc nó, và nó nhận cả tên vùng không có trong sổ.
        if self.controller is not None:
            so = self.controller.vung_nguy_hiem
            if z in so:
                truoc = so.lay(z)
                da_dat = so.dat_trang_thai(
                    z, s == "ON",
                    t_sim=float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0),
                    buffer_nm=bien, san_ft=san, tran_ft=tran,
                    tranh_hinh_hoc=ep_tranh,
                )
                if not da_dat:
                    # `dat_trang_thai` chỉ trả False ở đây khi dải cao tự mâu
                    # thuẫn SAU khi ghép với số sẵn có của vùng (ví dụ chỉ đặt
                    # trần thấp hơn sàn đang có). Phải báo, không nuốt.
                    _hoan_nguyen()
                    return False, (
                        f"Không đặt được dải cao cho {z}: sàn/trần mâu thuẫn với "
                        f"trị số hiện có ({truoc.gioi_han.san_ft:.0f}–"
                        f"{truoc.gioi_han.tran_ft:.0f} ft). Đặt CẢ hai đầu cùng lúc."
                        if truoc else f"Không đặt được trạng thái cho {z}."
                    )
                v = so.lay(z)
                if v is None:
                    dong.append(
                        f"   Vùng {z} chỉ có TÊN trong ma trận FUA, không có đa "
                        f"giác trong kho → chỉ đổi phương thức, KHÔNG tránh hình học."
                    )
                    if san is not None or tran is not None or bien is not None:
                        dong.append(
                            "   Dải cao / biên đệm BỊ BỎ QUA: không có hình học "
                            "thì không có gì để áp chúng lên."
                        )
                elif v.gioi_han.tranh_ngang:
                    dong.append(
                        f"   {z}: tránh NGANG bất kể độ cao — {v.gioi_han.ly_do}"
                    )
                    dong.append(
                        f"   Có số thật trong NOTAM? Gỡ tránh-ngang bằng "
                        f"`VATC_FUA {z},{s},<sàn_ft>,<trần_ft>`."
                    )
                else:
                    tran_txt = ("vô hạn" if v.gioi_han.tran_ft == float("inf")
                                else f"{v.gioi_han.tran_ft:.0f} ft")
                    dong.append(
                        f"   {z}: {v.gioi_han.san_ft:.0f} ft – {tran_txt}, "
                        f"biên đệm {v.buffer_nm:.1f} NM"
                    )
                # Số người dùng gõ KHÁC số đã đối chiếu tài liệu — nói rõ mỗi lần,
                # vì nhật ký và báo cáo sau này đều đọc lại dòng này.
                if v is not None and v.gioi_han.nguon == so.NGUON_NGUOI_DUNG:
                    dong.append(f"   Nguồn dải cao: {so.NGUON_NGUOI_DUNG}.")
                if v is not None and truoc is not None \
                        and truoc.gioi_han.tranh_ngang and not v.gioi_han.tranh_ngang:
                    dong.append(
                        f"   ĐÃ GỠ cờ tránh-ngang: {z} nay chỉ chắn dải cao trên, "
                        "các mực bay ngoài dải sẽ KHÔNG còn phải vòng tránh."
                    )
                # "ON" một mình KHÔNG đủ nghĩa: vùng hạn chế bật lên thì tầng 2
                # vẫn không bẻ hướng. Nói thẳng ra, nếu không người trực tưởng
                # đã có phép tránh mà thực tế không có.
                if v is not None and s == "ON":
                    h = so.hang(z)
                    ten_hang = {"P": "CẤM bay", "R": "HẠN CHẾ (hiệp đồng)",
                                "D": "NGUY HIỂM"}.get(h, "không rõ hạng")
                    if v.tranh_hinh_hoc:
                        dong.append(
                            f"   Hạng {h or '?'} — {ten_hang}: tầng 2 SẼ vòng tránh."
                        )
                    else:
                        dong.append(
                            f"   Hạng {h or '?'} — {ten_hang}: tầng 2 KHÔNG vòng "
                            f"tránh (đo trên vết thật: 18/45 chuyến bay xuyên "
                            f"VVR19 khi vùng hoạt động). Chỉ đổi phương thức. "
                            f"NOTAM cấm hẳn thì dùng `VATC_FUA {z},AVOID`."
                        )
            else:
                dong.append(
                    f"   CẢNH BÁO: {z} không có trong sổ vùng nguy hiểm — "
                    f"trạng thái được ghi nhận nhưng KHÔNG có phép tránh nào."
                )

        # Khu chờ thay thế khi khu vực quân sự hoạt động (Bảng 30/32, TC-06).
        thay_the = {"KV466C": "TEGAR", "KV88": "AKVUK", "VVR19": "VAVLA"}
        diem = thay_the.get(z)
        if diem and self.model is not None:
            moi = self.model.thay_the_fua(diem)
            if moi:
                dong.append(
                    f"Khu chờ {diem} "
                    + (
                        f"KHÔNG dùng được → chuyển {moi}."
                        if s == "ON"
                        else f"dùng được trở lại (thay vì {moi})."
                    )
                )
        dong.append(
            "Trạng thái này được `holding_stack.chon_diem` dùng ngay: cửa vào có "
            "khu vực quân sự ĐANG hoạt động bị loại khỏi danh sách khu chờ."
        )
        return True, "\n".join(dong)

    # ------------------------------------------------------------------
    # ổ mây đối lưu (CB) — P3
    # ------------------------------------------------------------------

    @stack.command(name="VATC_CB_ADD")
    def vatc_cb_add(self, cbid: "txt" = "", lat: float = 0.0, lon: float = 0.0,  # noqa: F821
                    radius: float = 0.0, topfl: float = 380.0, baseft: float = 2000.0,
                    buffer: float = 5.0, severity: "txt" = "SEVERE"):  # noqa: F821
        """VATC_CB_ADD id,lat,lon,bán_kính_NM,[trần_FL],[sàn_ft],[đệm_NM],[mức]

        Thêm hoặc CẬP NHẬT một ổ mây đối lưu. Ổ mây bật ngay khi tạo — khác
        vùng P/R/D (có sẵn trong kho, mặc định tắt): ổ mây chỉ tồn tại khi
        người dùng chủ động đặt ra.

        Đi vào CÙNG MỘT SỔ với vùng P/R/D (`hazard_manager`), nên khe hẹp giữa
        một ổ mây và một vùng cấm kề bên tự động bị coi là bịt.
        """
        if self.controller is None:
            return False, "[webfts_atc] Chưa bật (VATC_ON) nên chưa có sổ vùng."
        ma = (cbid or "").strip().upper()
        if not ma:
            return False, "Thiếu mã ổ mây. Ví dụ: VATC_CB_ADD CB-01,10.82,107.13,8"
        if radius <= 0:
            return False, f"Bán kính phải dương, nhận {radius!r}."
        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
            return False, f"Toạ độ ngoài dải hợp lệ: {lat}, {lon}."
        t_sim = float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0)
        v = self.controller.vung_nguy_hiem.them_cb(
            ma, lat, lon, radius, tran_fl=topfl, san_ft=baseft,
            buffer_nm=buffer, muc_do=(severity or "SEVERE").strip().upper(),
            t_sim=t_sim,
        )
        return True, (
            f"[webfts_atc] Ổ mây {ma}: tâm {lat:.4f},{lon:.4f} bán kính "
            f"{radius:.1f} NM + đệm {v.buffer_nm:.1f} NM, "
            f"{v.gioi_han.san_ft:.0f}–{v.gioi_han.tran_ft:.0f} ft, {v.ten}."
        )

    @stack.command(name="VATC_CB_MOVE")
    def vatc_cb_move(self, cbid: "txt" = "", lat: float = 0.0, lon: float = 0.0,  # noqa: F821
                     radius: float = 0.0):
        """VATC_CB_MOVE id,lat,lon,[bán_kính_NM] — dời ổ mây đang có.

        Giữ nguyên trần/sàn/đệm/mức độ của ổ cũ; chỉ đổi vị trí và (nếu nêu)
        bán kính. Bán kính 0 = giữ nguyên.
        """
        if self.controller is None:
            return False, "[webfts_atc] Chưa bật (VATC_ON) nên chưa có sổ vùng."
        ma = (cbid or "").strip().upper()
        so = self.controller.vung_nguy_hiem
        cu = so.lay(ma)
        if cu is None:
            return False, f"[webfts_atc] Không có ổ mây {ma!r}."
        t_sim = float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0)
        # PHẢI truyền `loai=cu.loai`: `them_cb` dựng LẠI vùng từ đầu và mặc định
        # `loai="CB"`, nên dời một vùng hình tròn loại `PRD` sẽ âm thầm biến nó
        # thành ổ mây — nhãn lật từ `MIL_AVOID` sang `WX_AVOID` và ATWI đếm sang
        # mã khác. Đúng kiểu hỏng mà lớp nhãn theo loại vừa sinh ra để chặn
        # ("tròn ≠ mây"); chỗ này sót lại vì `VATC_CB_MOVE` dựng lại chứ không
        # sửa tại chỗ.
        so.them_cb(
            ma, lat, lon, radius if radius > 0 else cu.ban_kinh_nm,
            tran_fl=cu.gioi_han.tran_ft / 100.0, san_ft=cu.gioi_han.san_ft,
            buffer_nm=cu.buffer_nm, muc_do=cu.ten, t_sim=t_sim,
            loai=cu.loai,
            # Giữ luôn GIÓ TRÔI, cùng lý do với `loai`: `them_cb` dựng lại vùng
            # từ đầu nên MỌI trường không truyền đều về mặc định. Thiếu hai dòng
            # này thì dời một ổ mây đang trôi là nó đứng im luôn — và mốc trôi
            # tự đặt lại về vị trí mới, đúng điều cần khi dời.
            troi_huong_deg=cu.troi_huong_deg, troi_kt=cu.troi_kt,
        )
        return True, f"[webfts_atc] Đã dời {ma} tới {lat:.4f},{lon:.4f}."

    @stack.command(name="VATC_CB_DEL")
    def vatc_cb_del(self, cbid: "txt" = ""):  # noqa: F821
        """VATC_CB_DEL id|ALL — xoá một ổ mây, hoặc MỌI ổ mây.

        `ALL` chỉ xoá ổ mây, KHÔNG đụng vùng P/R/D — hai loại ở chung một sổ
        nên phải phân biệt rõ, nếu không một lệnh dọn mây sẽ tắt luôn vùng cấm.
        """
        if self.controller is None:
            return False, "[webfts_atc] Chưa bật (VATC_ON) nên chưa có sổ vùng."
        ma = (cbid or "").strip().upper()
        if not ma:
            return False, "Thiếu mã. Dùng VATC_CB_DEL <id> hoặc VATC_CB_DEL ALL."
        so = self.controller.vung_nguy_hiem
        truoc = len(so.vung_bat("CB"))
        if not so.xoa(ma):
            return False, f"[webfts_atc] Không có ổ mây {ma!r}."
        con = len(so.vung_bat("CB"))
        return True, f"[webfts_atc] Đã xoá {truoc - con} ổ mây, còn {con}."

    @stack.command(name="VATC_CB_WIND")
    def vatc_cb_wind(self, cbid: "txt" = "", heading: float = -1.0,  # noqa: F821
                     speed: float = -1.0):
        """VATC_CB_WIND id|ALL,hướng_độ,tốc_kt — cho ổ mây TRÔI theo gió.

        id      : mã một ổ mây, hoặc `ALL` cho mọi ổ mây đang có
        hướng_độ: hướng ổ mây ĐI TỚI (không phải hướng gió thổi từ đâu)
        tốc_kt  : tốc độ trôi; `0` = đứng yên

        Vị trí tính theo DẠNG ĐÓNG từ mốc (`tâm_gốc + vận_tốc × Δt_sim`), nên
        không phụ thuộc số lần cập nhật hay `DTMULT`, và giao diện tính lại bằng
        đúng công thức đó sẽ luôn khớp.

        Đặt gió sẽ ĐẶT LẠI mốc về vị trí hiện tại — giữ mốc cũ thì quãng đã đi
        bị tính lại bằng vận tốc mới và ổ mây nhảy sang chỗ khác.
        """
        if self.controller is None:
            return False, "[webfts_atc] Chưa bật (VATC_ON) nên chưa có sổ vùng."
        ma = (cbid or "").strip().upper()
        if not ma:
            return False, "Thiếu mã. Ví dụ: VATC_CB_WIND CB-01,270,25"
        if heading < 0.0 or speed < 0.0:
            return False, (
                "Thiếu hướng hoặc tốc độ. Ví dụ: VATC_CB_WIND ALL,270,25 "
                "(trôi về hướng 270° với 25 kt). Tốc độ 0 = đứng yên."
            )
        so = self.controller.vung_nguy_hiem
        t_sim = float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0)
        ds = [v.ma for v in so.vung_bat(LOAI_CB)] if ma == "ALL" else [ma]
        n = sum(1 for m in ds if so.dat_gio(m, heading, speed, t_sim))
        if n == 0:
            return False, f"[webfts_atc] Không có ổ mây nào khớp {ma!r}."
        if speed <= 0.0:
            return True, f"[webfts_atc] {n} ổ mây ĐỨNG YÊN (tốc độ trôi 0)."
        return True, (
            f"[webfts_atc] {n} ổ mây trôi về hướng {heading % 360.0:.0f}° "
            f"với {speed:.0f} kt (≈{speed / 60.0:.2f} NM mỗi phút sim)."
        )

    @stack.command(name="VATC_SWING_RWY")
    def vatc_swing_rwy(self, cfgcode: "txt" = "", emergency: int = 0):  # noqa: F821
        """VATC_SWING_RWY target_cfg,[emergency] — đổi hướng đường CHC giữa chừng.

        target_cfg : C1 (hạ 05L / cất 05R) | C2 (hạ 23R / cất 23L)
        emergency  : 0 = giữ Last ARR cho đầu cũ (mặc định); 1 = ép tiếp cận hụt
        """
        if not self.enabled or self.controller is None:
            return False, "[webfts_atc] Chưa bật (VATC_ON) nên không đổi đầu CHC được."
        t_sim = float(getattr(getattr(bs, "sim", None), "simt", 0.0) or 0.0)
        try:
            anh = tv.chup(getattr(bs, "traf", None))
            return self.controller.swing.yeu_cau(cfgcode, bool(emergency), t_sim, anh)
        except Exception as e:  # noqa: BLE001 - lệnh stack không được làm sập engine
            self.so_loi += 1
            self.loi_cuoi = f"VATC_SWING_RWY: {e}"
            return False, f"[webfts_atc] Lỗi khi đổi đầu CHC: {e}"

    @stack.command(name="VATC_ASK")
    def vatc_ask(self, cauhoi: "string" = ""):  # noqa: F821
        """VATC_ASK <câu hỏi> — hỏi KSVKL ảo bằng ngôn ngữ tự nhiên (CHƯA hiện thực)."""
        return False, (
            "[webfts_atc] VATC_ASK chưa hiện thực (cần chế độ HYBRID_AI và lớp "
            "đối thoại). Lớp nền chỉ đăng ký sẵn tên lệnh."
        )


def tao_cau_hinh_plugin() -> dict[str, str]:
    """Dict cấu hình mà `init_plugin()` phải trả về."""
    return {"plugin_name": TEN_PLUGIN, "plugin_type": "sim"}


def thu_muc_nhat_ky() -> Path:
    return THU_MUC_NHAT_KY
