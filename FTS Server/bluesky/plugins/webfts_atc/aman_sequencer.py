"""M2 — Bộ xếp thứ tự hạ cánh động (Dynamic AMAN) cho KSVKL ảo.

Nhiệm vụ: với mỗi tàu bay đến, tính **ETA_free** (giờ qua ngưỡng nếu không ai
can thiệp, theo đúng đường bay còn lại tới IF rồi tới ngưỡng), xếp thứ tự, rồi
gán **STA** sao cho mọi cặp liên tiếp đủ phân cách nhiễu động. Hiệu số
``STA − ETA_free`` chính là **độ trễ phải hấp thụ**, là đầu vào duy nhất cho ba
tầng điều hành của :mod:`app_controller` (M3).

BA ĐIỀU QUAN TRỌNG
------------------
1. **Không phát lệnh.** Mô-đun này không import `bluesky`; nó chỉ tính. Mọi huấn
   lệnh đều do `app_controller` phát qua cổng `WebftsAtc.phat_huan_lenh`.
2. **Ma trận nhiễu động đọc từ cấu hình, không hardcode.** Trị số trong
   `configs/lt_tsn_v41_rules.json` mục ``phan_cach.nhieu_dong_vmc`` mang cờ
   ``_can_xac_nhan: true`` — KHÔNG tìm thấy trong hồ sơ V4.1, là số người dùng
   cung cấp. :meth:`MaTranNhieuDong.canh_bao` trả lại nguyên văn lý do đó để lớp
   trên bắt buộc phải nhìn thấy; mã này không được phép "chữa" cờ.
3. **Đóng băng thứ tự.** Khi một tàu bay còn dưới
   :data:`NGUONG_DONG_BANG_NM` trước IF thì thứ tự của nó không đổi nữa, kể cả
   khi có tàu bay khác về sau mà ETA sớm hơn. Đây là ràng buộc khai thác (không
   đảo thứ tự tàu bay đã vào tiếp cận), đồng thời là cách duy nhất để chuỗi
   huấn lệnh hội tụ thay vì dao động.
"""

from __future__ import annotations

from dataclasses import dataclass, field

#: Cự ly trước IF mà từ đó thứ tự hạ cánh được ĐÓNG BĂNG (NM).
NGUONG_DONG_BANG_NM = 20.0

#: Chặn chia cho 0 khi tàu bay vừa sinh ra và `gs` chưa kịp cập nhật.
GS_TOI_THIEU_KT = 100.0

#: Tốc độ đối đất mặc định trên đoạn IF→ngưỡng khi lớp trên không truyền vào.
GS_CHOT_MAC_DINH_KT = 150.0

#: Ô lượng tử hoá ETA khi xếp hàng (giây) — xem ghi chú trong :meth:`cap_nhat`.
BUOC_XEP_HANG_S = 60.0


@dataclass(frozen=True)
class MaTranNhieuDong:
    """Ma trận phân cách nhiễu động đọc từ cấu hình.

    ``ma_tran`` dùng khoá ``"<hạng trước>_<hạng sau>"`` (vd ``"H_M"`` = tàu bay
    HEAVY đi trước, MEDIUM theo sau). Cặp không có trong ma trận lấy phân cách
    giám sát tối thiểu (``phan_cach.giam_sat.trong_arr_nm``, dẫn ICAO Doc 4444
    qua TC-12) — đúng với quy định: chỉ các cặp có nguy cơ nhiễu động mới phải
    tăng phân cách.
    """

    ma_tran: dict[str, float] = field(default_factory=dict)
    dem_nm: float = 0.0
    lvp_toi_thieu_nm: float = 0.0
    giam_sat_nm: float = 3.0
    can_xac_nhan: bool = False
    ly_do_can_xac_nhan: str = ""

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: dict) -> MaTranNhieuDong:
        pc = cau_hinh.get("phan_cach", {}) if cau_hinh else {}
        nd = pc.get("nhieu_dong_vmc", {})
        ma_tran = {
            str(k).upper(): float(v)
            for k, v in (nd.get("ma_tran") or {}).items()
            if not str(k).startswith("_")
        }
        return cls(
            ma_tran=ma_tran,
            dem_nm=float(nd.get("dem_nm", 0.0) or 0.0),
            lvp_toi_thieu_nm=float(nd.get("lvp_toi_thieu_nm", 0.0) or 0.0),
            giam_sat_nm=float(pc.get("giam_sat", {}).get("trong_arr_nm", 3.0)),
            can_xac_nhan=bool(nd.get("_can_xac_nhan", False)),
            ly_do_can_xac_nhan=str(nd.get("_ly_do", "")),
        )

    def phan_cach_nm(self, hang_truoc: str, hang_sau: str, lvp: bool = False) -> float:
        """Phân cách yêu cầu giữa hai tàu bay liên tiếp (NM), đã cộng đệm."""
        khoa = f"{(hang_truoc or '').upper()}_{(hang_sau or '').upper()}"
        co_ban = self.ma_tran.get(khoa, self.giam_sat_nm)
        yeu_cau = co_ban + self.dem_nm
        if lvp and self.lvp_toi_thieu_nm > 0.0:
            yeu_cau = max(yeu_cau, self.lvp_toi_thieu_nm)
        return yeu_cau

    def canh_bao(self) -> str:
        """Cảnh báo nguồn số liệu, rỗng nếu ma trận đã được xác minh."""
        if not self.can_xac_nhan:
            return ""
        return f"[phân cách nhiễu động] {self.ly_do_can_xac_nhan}"


@dataclass(frozen=True)
class DauVaoAman:
    """Số đo của một tàu bay tại tick hiện tại, do `app_controller` chụp."""

    callsign: str
    hang: str
    cu_ly_toi_if_nm: float
    cu_ly_if_nguong_nm: float
    gs_kt: float
    alt_ft: float = 0.0
    gs_chot_kt: float = GS_CHOT_MAC_DINH_KT
    dang_cho: bool = False

    def eta_free_s(self, t_sim: float) -> float:
        """Giờ dự kiến qua ngưỡng nếu KHÔNG ai can thiệp (giây mô phỏng).

        Dùng tốc độ đối đất hiện tại cho đoạn còn lại tới IF, và tốc độ đoạn
        chót cho đoạn IF→ngưỡng. Cố ý KHÔNG dựng biên dạng tốc độ chi tiết: mỗi
        tick tính lại nên sai số hội tụ dần, còn một mô hình phức tạp hơn chỉ
        thêm chỗ để sai mà không đổi thứ tự xếp hàng.
        """
        gs = max(self.gs_kt, GS_TOI_THIEU_KT)
        gs_chot = max(self.gs_chot_kt, GS_TOI_THIEU_KT)
        t_toi_if = max(0.0, self.cu_ly_toi_if_nm) / gs * 3600.0
        t_chot = max(0.0, self.cu_ly_if_nguong_nm) / gs_chot * 3600.0
        return t_sim + t_toi_if + t_chot


@dataclass
class ViTriHang:
    """Một vị trí trong hàng đợi hạ cánh."""

    callsign: str
    thu_tu: int
    hang: str
    eta_free_s: float
    sta_s: float
    dong_bang: bool = False
    truoc: str = ""
    phan_cach_truoc_nm: float = 0.0
    cu_ly_toi_if_nm: float = 0.0

    @property
    def tre_s(self) -> float:
        """Độ trễ phải hấp thụ (giây). ≤ 0 nghĩa là không phải chờ ai."""
        return self.sta_s - self.eta_free_s

    def tom_tat(self) -> str:
        return (
            f"#{self.thu_tu} {self.callsign}/{self.hang or '?'} "
            f"trễ {self.tre_s:+.0f}s"
            + (" [ĐÓNG BĂNG]" if self.dong_bang else "")
            + (f" sau {self.truoc} {self.phan_cach_truoc_nm:.1f}NM" if self.truoc else "")
        )


class AmanSequencer:
    """Hàng đợi hạ cánh động cho MỘT đường CHC.

    Gọi :meth:`cap_nhat` mỗi tick với số đo mới; đọc kết quả qua :meth:`lay`,
    :meth:`hang_doi`, :meth:`tre_s`.
    """

    def __init__(
        self,
        ma_tran: MaTranNhieuDong,
        nguong_dong_bang_nm: float = NGUONG_DONG_BANG_NM,
        lvp: bool = False,
    ) -> None:
        self.ma_tran = ma_tran
        self.nguong_dong_bang_nm = float(nguong_dong_bang_nm)
        self.lvp = bool(lvp)
        self._hang: dict[str, ViTriHang] = {}
        self._dong_bang: set[str] = set()
        #: Phân cách cộng thêm do lớp an toàn chiến thuật (M5 lớp 5 NM) yêu cầu.
        self._dem_bo_sung_nm: dict[str, float] = {}

    # -- vòng đời ----------------------------------------------------------

    def xoa_sach(self) -> None:
        self._hang.clear()
        self._dong_bang.clear()
        self._dem_bo_sung_nm.clear()

    def quen(self, callsign: str) -> None:
        cs = (callsign or "").upper()
        self._hang.pop(cs, None)
        self._dong_bang.discard(cs)
        self._dem_bo_sung_nm.pop(cs, None)

    def mo_dong_bang(self, callsign: str) -> None:
        """Gỡ đóng băng — dùng khi tàu bay đi tiếp cận hụt và phải xếp lại (M4)."""
        cs = (callsign or "").upper()
        self._dong_bang.discard(cs)
        self._hang.pop(cs, None)

    def them_dem(self, callsign: str, dem_nm: float) -> None:
        """Yêu cầu nới phân cách TRƯỚC tàu bay này (M5 lớp 5 NM gọi vào đây)."""
        cs = (callsign or "").upper()
        self._dem_bo_sung_nm[cs] = max(self._dem_bo_sung_nm.get(cs, 0.0), float(dem_nm))

    # -- cập nhật ----------------------------------------------------------

    def cap_nhat(self, t_sim: float, dau_vao: list[DauVaoAman]) -> dict[str, ViTriHang]:
        """Tính lại ETA/STA và thứ tự. Trả về bảng vị trí theo callsign."""
        dang_co = {d.callsign.upper() for d in dau_vao}
        for cs in list(self._hang):
            if cs not in dang_co:
                self.quen(cs)

        eta = {d.callsign.upper(): d.eta_free_s(t_sim) for d in dau_vao}
        for d in dau_vao:
            if d.cu_ly_toi_if_nm < self.nguong_dong_bang_nm:
                self._dong_bang.add(d.callsign.upper())

        da_bang = [d for d in dau_vao if d.callsign.upper() in self._dong_bang]
        chua_bang = [d for d in dau_vao if d.callsign.upper() not in self._dong_bang]

        # Tàu bay đã đóng băng giữ nguyên thứ tự tương đối đã gán; tàu bay mới
        # chỉ được xếp PHÍA SAU nhóm đã đóng băng.
        def _khoa_bang(d: DauVaoAman) -> tuple[float, float, str]:
            vt = self._hang.get(d.callsign.upper())
            return (
                float(vt.thu_tu) if vt is not None else 1e6,
                d.cu_ly_toi_if_nm,
                d.callsign,
            )

        da_bang.sort(key=_khoa_bang)
        # ETA được lượng tử hoá theo BUOC_XEP_HANG_S trước khi so, rồi mới tới
        # độ cao. Lý do: tàu bay cùng xuất hiện trên một điểm chỉ khác nhau ETA
        # vài chục giây do TAS tăng theo độ cao — xếp theo ETA thô thì chiếc CAO
        # NHẤT luôn đứng đầu hàng, tức là chiếc phải hạ độ cao nhiều nhất lại
        # phải hạ cánh sớm nhất. Đã đo trên kịch bản ứng suất: thang tách tầng
        # của M1 chạy ngược chiều hàng đợi, chuyến ở 17000 ft xếp #1 còn chuyến
        # ở 13000 ft xếp #5. Trong cùng một ô ETA, xếp chiếc THẤP trước.
        chua_bang.sort(
            key=lambda d: (
                round(eta[d.callsign.upper()] / BUOC_XEP_HANG_S),
                d.alt_ft,
                d.callsign,
            )
        )
        trinh_tu = da_bang + chua_bang

        moi: dict[str, ViTriHang] = {}
        sta_truoc = 0.0
        hang_truoc = ""
        cs_truoc = ""
        for i, d in enumerate(trinh_tu):
            cs = d.callsign.upper()
            e = eta[cs]
            if i == 0:
                sta = e
                sep = 0.0
            else:
                sep = self.ma_tran.phan_cach_nm(
                    hang_truoc, d.hang, lvp=self.lvp
                ) + self._dem_bo_sung_nm.get(cs, 0.0)
                gs_chot = max(d.gs_chot_kt, GS_TOI_THIEU_KT)
                sta = max(e, sta_truoc + sep / gs_chot * 3600.0)
            moi[cs] = ViTriHang(
                callsign=cs,
                thu_tu=i + 1,
                hang=d.hang,
                eta_free_s=e,
                sta_s=sta,
                dong_bang=cs in self._dong_bang,
                truoc=cs_truoc,
                phan_cach_truoc_nm=sep,
                cu_ly_toi_if_nm=d.cu_ly_toi_if_nm,
            )
            sta_truoc, hang_truoc, cs_truoc = sta, d.hang, cs

        self._hang = moi
        return moi

    # -- đọc kết quả -------------------------------------------------------

    def lay(self, callsign: str) -> ViTriHang | None:
        return self._hang.get((callsign or "").upper())

    def tre_s(self, callsign: str) -> float:
        vt = self.lay(callsign)
        return vt.tre_s if vt is not None else 0.0

    def hang_doi(self) -> tuple[ViTriHang, ...]:
        return tuple(sorted(self._hang.values(), key=lambda v: v.thu_tu))

    def thu_tu(self, callsign: str) -> int | None:
        vt = self.lay(callsign)
        return vt.thu_tu if vt is not None else None

    def da_dong_bang(self, callsign: str) -> bool:
        return (callsign or "").upper() in self._dong_bang

    def tom_tat(self) -> str:
        if not self._hang:
            return "AMAN: hàng đợi rỗng"
        return "AMAN: " + " | ".join(v.tom_tat() for v in self.hang_doi())

    def __len__(self) -> int:
        return len(self._hang)

    def __repr__(self) -> str:
        return (
            f"AmanSequencer({len(self._hang)} chuyến, "
            f"đóng băng {len(self._dong_bang)}, LVP={self.lvp})"
        )
