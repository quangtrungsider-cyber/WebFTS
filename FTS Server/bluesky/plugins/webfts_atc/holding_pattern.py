"""Máy trạng thái VÒNG CHỜ (racetrack) của M3 tầng 3.

Tách khỏi `holding_stack.py` theo ràng buộc "mỗi mô-đun < 500 dòng": ở đó là
**quản lý tài nguyên tầng chờ** (chọn điểm, cấp tầng, step-down, tràn sang khu
chờ ACC), còn ở đây là **cách bay một vòng chờ**.

Chỉ dùng `HDG`, `DIRECT`, `ADDWPT` — đều nằm trong `khoa_cung.lenh_duoc_phep`;
engine không có lệnh HOLD::

    VAO   : bám điểm chờ bằng LNAV/`DIRECT`. Qua điểm (< 1,5 NM) → QUAY.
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

from dataclasses import dataclass
from typing import Any

from .airport_model import cu_ly_nm

#: Đoạn bay ra tiêu chuẩn của vòng chờ (giây).
GIAY_DOAN_RA = 60.0

#: Bán kính coi là "đã qua điểm chờ".
BAN_KINH_QUA_FIX_NM = 1.5

#: Dung sai coi là "đã bắt được hướng".
DUNG_SAI_HUONG_DEG = 20.0

#: Giãn cách tối thiểu giữa hai lệnh `DIRECT` về cùng một điểm chờ (giây).
GIAN_CACH_DIRECT_S = 30.0

#: Số lần `DIRECT` lại tối đa trong một vòng. Hết hạn mức thì bỏ khu chờ và trả
#: tàu bay về LNAV — van an toàn chống bão lệnh (đã đo 289 lệnh một lượt chạy).
SO_DIRECT_LAI_TOI_DA = 3

#: Tốc độ dùng khi phải NẠP điểm chờ vào mạch bay. Lấy mốc 210 kt "rời khu chờ"
#: của biên dạng V4.1 — phải truyền tốc độ cho mọi `ADDWPT`, nếu không engine
#: tăng tới VMO (bẫy 4.3 của HUONG_DAN_TAO_KICH_BAN.md).
TOC_DO_KHU_CHO_MAC_DINH_KT = 210.0

PHA_VAO = "VAO"
PHA_QUAY = "QUAY"
PHA_RA = "RA"


@dataclass(frozen=True)
class HanhDong:
    """Một huấn lệnh mà máy trạng thái vòng chờ đề nghị phát."""

    lenh: str
    tham_so: str
    ly_do: str
    #: Lệnh cứu nguy của vòng chờ — bỏ qua cooldown 12 s, nếu không tàu bay sẽ
    #: bay vượt qua điểm chờ rồi mất cả vòng.
    khan: bool = False
    #: Pha mới, chỉ áp dụng sau khi lệnh ĐÃ phát (xem :meth:`HoldingStack.xac_nhan`).
    pha_moi: str = ""
    tang_vong: bool = False
    dat_t_direct: bool = False
    dat_da_nap_diem: bool = False


@dataclass
class ChoTauBay:
    """Trạng thái vòng chờ của một tàu bay."""

    callsign: str
    diem: str
    muc_ft: int
    don_vi: str = "TMC"  # 'TMC' | 'ACC'
    pha: str = PHA_VAO
    t_moc_s: float = 0.0
    huong_vao_deg: float = 0.0
    vong_trai: bool = True
    so_vong: int = 0
    da_nap_diem: bool = False
    t_direct_s: float = -1.0e9
    so_direct_lai: int = 0
    can_xac_nhan: bool = False
    ly_do_can_xac_nhan: str = ""

    @property
    def huong_ra_deg(self) -> float:
        return (self.huong_vao_deg + 180.0) % 360.0

    def huong_quay_deg(self) -> float:
        """Hướng nửa vòng đầu: vào ± 90° theo đúng chiều vòng công bố."""
        delta = -90.0 if self.vong_trai else 90.0
        return (self.huong_vao_deg + delta) % 360.0

    def tom_tat(self) -> str:
        return (
            f"{self.callsign} chờ {self.diem} {self.muc_ft} ft "
            f"({'TRÁI' if self.vong_trai else 'PHẢI'}, {self.don_vi}) "
            f"pha={self.pha} vòng={self.so_vong}"
        )


def buoc(
cho: ChoTauBay, tb: Any, t_sim: float, lo_diem: Any
) -> HanhDong | None:
    """Huấn lệnh kế tiếp của máy trạng thái. **KHÔNG đổi trạng thái.**

    Chuyển pha chỉ xảy ra khi người gọi xác nhận lệnh đã phát, qua
    :meth:`xac_nhan`. Bản đầu đổi pha ngay trong hàm này và đã trả giá hai
    lần: lệnh bị cooldown chặn thì pha vẫn nhảy, nên (1) tàu bay bỏ lỡ cú rẽ
    tại điểm chờ rồi bay thẳng qua, (2) sau đoạn ra 60 s, lệnh `DIRECT` quay
    lại điểm chờ không đi được mà pha đã về VAO với ``da_direct = True`` —
    tàu bay giữ hướng ra 046° và bay thẳng **276 NM** ra khỏi vùng trời.
    """
    p = lo_diem(cho.diem)
    if p is None:
        return None
    d = cu_ly_nm(tb.lat, tb.lon, p.lat, p.lon)

    if cho.pha == PHA_VAO:
        # Điểm chờ KHÔNG có trên mạch bay (ca tràn sang khu chờ ACC: chuyến
        # từ AGSIS vào qua TEGAR nhưng bị đẩy sang UNVOR) → phải nạp điểm vào
        # mạch trước, nếu không `DIRECT` không tra được tên. Đã đo: 1/7 chuyến
        # được cấp tầng ACC 13000 ft rồi bay thẳng qua ngưỡng ở 13000 ft tới
        # lộ điểm cuối và bị engine xoá.
        if tb.chi_so_lo_diem(cho.diem) < 0 and not cho.da_nap_diem:
            return HanhDong(
                "ADDWPT",
                f"{cho.diem} {cho.muc_ft} {TOC_DO_KHU_CHO_MAC_DINH_KT:.0f}",
                f"M3-T3 nạp điểm chờ {cho.diem} @{cho.muc_ft} ft vào mạch bay "
                "(điểm chờ không nằm trên STAR của chuyến này)",
                khan=True,
                dat_da_nap_diem=True,
            )
        if d <= BAN_KINH_QUA_FIX_NM:
            cho.so_direct_lai = 0
            return HanhDong(
                "HDG",
                f"{cho.huong_quay_deg():.0f}",
                f"M3-T3 vòng chờ {cho.diem} {cho.muc_ft}ft: nửa vòng "
                f"{'TRÁI' if cho.vong_trai else 'PHẢI'} (vòng {cho.so_vong + 1})",
                khan=True,
                pha_moi=PHA_QUAY,
                tang_vong=True,
            )
        # Điều kiện phát `DIRECT` là "tàu bay có ĐANG bám điểm chờ không",
        # không phải "đã phát lệnh chưa". Dùng cờ "đã phát" thì pha VAO thành
        # ngõ cụt: đã đo một chuyến kẹt ở pha VAO với LNAV tắt, `buoc` trả
        # None mãi, và nó bay thẳng hướng 073° ra xa TEGAR **213 NM**. Đổi
        # lại, phát theo điều kiện thật mà không chặn nhịp thì thành bão lệnh
        # (354 lệnh/lượt) — nên có thêm giãn cách tối thiểu.
        bam_dung = getattr(tb, "lnav", True) and (
            tb.chi_so_lo_diem(cho.diem) == tb.iactwp
        )
        if (
            not bam_dung
            and cho.so_direct_lai < SO_DIRECT_LAI_TOI_DA
            and (t_sim - cho.t_direct_s) >= GIAN_CACH_DIRECT_S
        ):
            return HanhDong(
                "DIRECT",
                cho.diem,
                f"M3-T3 nhập khu chờ {cho.diem}: bám lại điểm chờ "
                f"(còn {d:.1f} NM, LNAV={int(getattr(tb, 'lnav', True))})",
                khan=True,
                dat_t_direct=True,
            )
        return None

    if cho.pha == PHA_QUAY:
        lech = abs(((tb.trk_deg - cho.huong_quay_deg() + 180.0) % 360.0) - 180.0)
        if lech > DUNG_SAI_HUONG_DEG and (t_sim - cho.t_moc_s) < 90.0:
            return None
        return HanhDong(
            "HDG",
            f"{cho.huong_ra_deg:.0f}",
            f"M3-T3 vòng chờ {cho.diem}: đoạn ra {GIAY_DOAN_RA:.0f} s",
            khan=True,
            pha_moi=PHA_RA,
        )

    if cho.pha == PHA_RA:
        if (t_sim - cho.t_moc_s) < GIAY_DOAN_RA:
            return None
        return HanhDong(
            "DIRECT",
            cho.diem,
            f"M3-T3 vòng chờ {cho.diem}: hết đoạn ra, nhập lại điểm chờ",
            khan=True,
            pha_moi=PHA_VAO,
            dat_t_direct=True,
        )
    return None

def xac_nhan(cho: ChoTauBay, hd: HanhDong, t_sim: float) -> None:
    """Áp dụng chuyển pha SAU KHI huấn lệnh đã thực sự được phát."""
    if hd.dat_da_nap_diem:
        cho.da_nap_diem = True
    if hd.dat_t_direct:
        cho.t_direct_s = t_sim
        cho.so_direct_lai += 1
    if hd.tang_vong:
        cho.so_vong += 1
    if hd.pha_moi:
        cho.pha = hd.pha_moi
        cho.t_moc_s = t_sim

