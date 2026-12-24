"""Máy trạng thái (FSM) cho chuyến bay đến (ARR) và đi (DEP).

Mục đích: cho lớp điều hành ở Milestone 2 một chỗ duy nhất để biết "tàu bay này
đang ở pha nào" mà không phải suy lại từ toạ độ mỗi tick.

Nguyên tắc thiết kế quan trọng:

 - **FSM không phát lệnh.** Nó chỉ mô tả trạng thái. Ngay cả khi lớp trên có lỗi
   logic, mô-đun này không thể đụng tới engine — nó không import `bluesky`.
 - **Chuyển pha có kiểm soát.** :meth:`FlightState.chuyen_pha` từ chối bước nhảy
   không nằm trong :data:`CHUYEN_PHA_HOP_LE`, trả về False thay vì ném ngoại lệ
   (một tàu bay lạ không được phép làm hỏng cả tick).
 - **Ghi nhận huấn lệnh đã cấp**, để lớp trên không phát trùng và để
   `clearance_logger` dựng lại được dòng thời gian.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Loai(StrEnum):
    """Loại chuyến bay."""

    ARR = "ARR"
    DEP = "DEP"
    KHONG_RO = "KHONG_RO"


class Pha(StrEnum):
    """Pha của chuyến bay.

    ARR: ``MOI`` → ``DUONG_DAI`` → ``VAO_TMC`` → (``KHU_CHO``) → ``MACH_IAF_IF``
    → ``TIEP_CAN_GIUA`` → ``TIEP_CAN_CHOT`` → ``HA_CANH`` → ``KET_THUC``;
    bất kỳ lúc nào trong tiếp cận có thể rẽ sang ``TIEP_CAN_HUT`` rồi quay lại
    ``MACH_IAF_IF``.

    DEP: ``MOI`` → ``CHO_CAT_CANH`` → ``CAT_CANH`` → ``LEN_CAO`` → ``RA_CUA``
    → ``KET_THUC``.
    """

    MOI = "MOI"
    # ARR
    DUONG_DAI = "DUONG_DAI"
    VAO_TMC = "VAO_TMC"
    KHU_CHO = "KHU_CHO"
    MACH_IAF_IF = "MACH_IAF_IF"
    TIEP_CAN_GIUA = "TIEP_CAN_GIUA"
    TIEP_CAN_CHOT = "TIEP_CAN_CHOT"
    TIEP_CAN_HUT = "TIEP_CAN_HUT"
    HA_CANH = "HA_CANH"
    # DEP
    CHO_CAT_CANH = "CHO_CAT_CANH"
    CAT_CANH = "CAT_CANH"
    LEN_CAO = "LEN_CAO"
    RA_CUA = "RA_CUA"
    # chung
    KET_THUC = "KET_THUC"


#: Các bước chuyển pha được phép. Mọi bước khác bị từ chối.
CHUYEN_PHA_HOP_LE: dict[Pha, frozenset[Pha]] = {
    Pha.MOI: frozenset({Pha.DUONG_DAI, Pha.VAO_TMC, Pha.CHO_CAT_CANH, Pha.KET_THUC}),
    # -- ARR --
    Pha.DUONG_DAI: frozenset({Pha.VAO_TMC, Pha.KET_THUC}),
    Pha.VAO_TMC: frozenset({Pha.KHU_CHO, Pha.MACH_IAF_IF, Pha.KET_THUC}),
    Pha.KHU_CHO: frozenset({Pha.MACH_IAF_IF, Pha.KET_THUC}),
    Pha.MACH_IAF_IF: frozenset({Pha.TIEP_CAN_GIUA, Pha.KHU_CHO, Pha.KET_THUC}),
    Pha.TIEP_CAN_GIUA: frozenset({Pha.TIEP_CAN_CHOT, Pha.TIEP_CAN_HUT, Pha.KET_THUC}),
    Pha.TIEP_CAN_CHOT: frozenset({Pha.HA_CANH, Pha.TIEP_CAN_HUT, Pha.KET_THUC}),
    # Tiếp cận hụt quay lại mạch IAF→IF hoặc vào khu chờ tiếp cận hụt
    # (AKVUK +5000 / TS500 +2000 — Bảng 42).
    Pha.TIEP_CAN_HUT: frozenset({Pha.KHU_CHO, Pha.MACH_IAF_IF, Pha.KET_THUC}),
    Pha.HA_CANH: frozenset({Pha.KET_THUC}),
    # -- DEP --
    Pha.CHO_CAT_CANH: frozenset({Pha.CAT_CANH, Pha.KET_THUC}),
    Pha.CAT_CANH: frozenset({Pha.LEN_CAO, Pha.KET_THUC}),
    Pha.LEN_CAO: frozenset({Pha.RA_CUA, Pha.KET_THUC}),
    Pha.RA_CUA: frozenset({Pha.KET_THUC}),
    Pha.KET_THUC: frozenset(),
}

PHA_ARR = frozenset(
    {
        Pha.DUONG_DAI,
        Pha.VAO_TMC,
        Pha.KHU_CHO,
        Pha.MACH_IAF_IF,
        Pha.TIEP_CAN_GIUA,
        Pha.TIEP_CAN_CHOT,
        Pha.TIEP_CAN_HUT,
        Pha.HA_CANH,
    }
)
PHA_DEP = frozenset({Pha.CHO_CAT_CANH, Pha.CAT_CANH, Pha.LEN_CAO, Pha.RA_CUA})


@dataclass
class HuanLenhDaCap:
    """Một huấn lệnh đã cấp cho tàu bay (hoặc đã dự kiến, ở chế độ SHADOW)."""

    t_sim: float
    lenh: str
    tham_so: str = ""
    da_phat: bool = False  # False ở chế độ SHADOW
    ghi_chu: str = ""


@dataclass
class FlightState:
    """Trạng thái một chuyến bay do KSVKL ảo theo dõi."""

    callsign: str
    loai: Loai = Loai.KHONG_RO
    pha: Pha = Pha.MOI
    san_bay: str = ""
    chc: str = ""
    khu_cho_gan: str = ""
    iaf: str = ""
    thu_tu_ha_canh: int | None = None
    hang_nhieu_dong: str = ""  # 'J' | 'H' | 'M' | 'L' | ''
    t_tao_s: float = 0.0
    t_doi_pha_s: float = 0.0
    t_huan_lenh_cuoi_s: float | None = None
    lich_su_pha: list[tuple[float, Pha]] = field(default_factory=list)
    huan_lenh: list[HuanLenhDaCap] = field(default_factory=list)
    ghi_chu: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.callsign = self.callsign.upper()
        if not self.lich_su_pha:
            self.lich_su_pha.append((self.t_tao_s, self.pha))

    # -- chuyển pha --------------------------------------------------------

    def co_the_chuyen(self, pha_moi: Pha) -> bool:
        return pha_moi in CHUYEN_PHA_HOP_LE.get(self.pha, frozenset())

    def chuyen_pha(self, pha_moi: Pha, t_sim: float) -> bool:
        """Chuyển sang ``pha_moi``. Trả về False (không ném) nếu bước không hợp lệ.

        Chuyển sang chính pha hiện tại được coi là không-làm-gì và trả về True,
        để lớp trên gọi lặp mỗi tick mà không phải tự kiểm tra.
        """
        if pha_moi is self.pha:
            return True
        if not self.co_the_chuyen(pha_moi):
            return False
        self.pha = pha_moi
        self.t_doi_pha_s = t_sim
        self.lich_su_pha.append((t_sim, pha_moi))
        return True

    # -- huấn lệnh ---------------------------------------------------------

    def ghi_huan_lenh(
        self,
        t_sim: float,
        lenh: str,
        tham_so: str = "",
        da_phat: bool = False,
        ghi_chu: str = "",
    ) -> HuanLenhDaCap:
        """Ghi một huấn lệnh vào lịch sử của tàu bay.

        ``da_phat=False`` nghĩa là chỉ dự kiến (chế độ SHADOW) — không cập nhật
        ``t_huan_lenh_cuoi_s`` vì không có gì thực sự đến tai phi công, nên
        không cần tính giãn cách tối thiểu giữa hai lần phát.
        """
        hl = HuanLenhDaCap(
            t_sim=t_sim,
            lenh=lenh.upper(),
            tham_so=tham_so,
            da_phat=da_phat,
            ghi_chu=ghi_chu,
        )
        self.huan_lenh.append(hl)
        if da_phat:
            self.t_huan_lenh_cuoi_s = t_sim
        return hl

    def du_gian_cach_huan_lenh(self, t_sim: float, toi_thieu_s: float) -> bool:
        """True nếu đã đủ ``toi_thieu_s`` kể từ huấn lệnh ĐÃ PHÁT gần nhất."""
        if self.t_huan_lenh_cuoi_s is None:
            return True
        return (t_sim - self.t_huan_lenh_cuoi_s) >= toi_thieu_s

    @property
    def la_arr(self) -> bool:
        return self.loai is Loai.ARR or self.pha in PHA_ARR

    @property
    def la_dep(self) -> bool:
        return self.loai is Loai.DEP or self.pha in PHA_DEP

    @property
    def da_ket_thuc(self) -> bool:
        return self.pha is Pha.KET_THUC

    def tom_tat(self) -> str:
        return (
            f"{self.callsign} {self.loai.value}/{self.pha.value}"
            + (f" {self.san_bay}" if self.san_bay else "")
            + (f" {self.chc}" if self.chc else "")
            + (f" #{self.thu_tu_ha_canh}" if self.thu_tu_ha_canh is not None else "")
        )


class FlightStateStore:
    """Bảng trạng thái mọi chuyến bay đang theo dõi.

    `RESET`/`IC` phải gọi :meth:`xoa_sach` — plugin ép điều đó qua hook reset.
    """

    def __init__(self) -> None:
        self._bang: dict[str, FlightState] = {}

    def __len__(self) -> int:
        return len(self._bang)

    def __contains__(self, callsign: object) -> bool:
        return isinstance(callsign, str) and callsign.upper() in self._bang

    def __iter__(self) -> Iterator[FlightState]:
        return iter(self._bang.values())

    def lay(self, callsign: str) -> FlightState | None:
        return self._bang.get((callsign or "").strip().upper())

    def lay_hoac_tao(self, callsign: str, t_sim: float = 0.0, **kw: Any) -> FlightState:
        key = (callsign or "").strip().upper()
        st = self._bang.get(key)
        if st is None:
            st = FlightState(callsign=key, t_tao_s=t_sim, t_doi_pha_s=t_sim, **kw)
            self._bang[key] = st
        return st

    def xoa(self, callsign: str) -> bool:
        return self._bang.pop((callsign or "").strip().upper(), None) is not None

    def xoa_sach(self) -> int:
        """Xoá toàn bộ state. Trả về số bản ghi đã xoá."""
        n = len(self._bang)
        self._bang.clear()
        return n

    def dong_bo_voi(self, callsign_dang_co: set[str]) -> tuple[str, ...]:
        """Gỡ các tàu bay không còn trong mô phỏng. Trả về danh sách đã gỡ.

        Cần gọi mỗi tick: engine xoá tàu bay khi nó tới lộ điểm cuối, nên state
        sẽ rò rỉ nếu chỉ dựa vào `KET_THUC`.
        """
        dang_co = {c.upper() for c in callsign_dang_co}
        bo = tuple(sorted(set(self._bang) - dang_co))
        for c in bo:
            del self._bang[c]
        return bo

    def theo_pha(self, pha: Pha) -> tuple[FlightState, ...]:
        return tuple(st for st in self._bang.values() if st.pha is pha)

    def arr(self) -> tuple[FlightState, ...]:
        return tuple(st for st in self._bang.values() if st.la_arr)

    def dep(self) -> tuple[FlightState, ...]:
        return tuple(st for st in self._bang.values() if st.la_dep)

    def dem_theo_pha(self) -> dict[str, int]:
        ra: dict[str, int] = {}
        for st in self._bang.values():
            ra[st.pha.value] = ra.get(st.pha.value, 0) + 1
        return ra
