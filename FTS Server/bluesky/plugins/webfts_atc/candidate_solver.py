"""Sinh TẬP PHƯƠNG ÁN AN TOÀN cho AI chọn.

Đây là nửa đầu của mô hình Safety-by-Design: bộ giải tất định dựng sẵn vài cách
xử lý **đều hợp lệ**, AI chỉ việc xếp hạng. Nhờ vậy mô hình ngôn ngữ không bao
giờ chạm tới cú pháp lệnh — thứ mà dự án đã đo được là chỗ nó hay sai lặng lẽ
nhất (xem `ai_supervisor/safety_guardrail.py`).

NGUYÊN TẮC DỰNG PHƯƠNG ÁN

* Mỗi phương án phải **tự nó** an toàn. Không có phương án "để AI sửa thêm".
* Luôn có phương án **KHÔNG LÀM GÌ** (`PA_GIU_NGUYEN`). Thiếu nó thì AI bị ép
  phải can thiệp kể cả khi tình huống tự giãn ra — mà can thiệp thừa cũng là
  một dạng sai, nó phá nhịp của engine quy tắc.
* Phương án xếp theo **mức can thiệp tăng dần**: giữ nguyên → giảm tốc →
  vector → vòng chờ. Thứ tự này khớp ba tầng M3 sẵn có, nên AI chọn tầng nào
  thì engine quy tắc vẫn hiểu được.
* Trị số lấy từ `control_params` chứ không đặt tay tại chỗ, để mọi ngưỡng chỉ
  có một nguồn duy nhất.

GIỚI HẠN ĐÃ BIẾT: bộ giải này chưa mô phỏng trước hậu quả của từng phương án.
`phan_cach_du_bao_nm` hiện là ước lượng hình học đơn giản, KHÔNG phải kết quả
chạy engine. Lớp chặn an toàn vẫn kiểm lại bằng dự báo 120 s trước khi phát,
nên sai số ở đây không thành rủi ro — nhưng nó làm AI xếp hạng kém chính xác
hơn. Ghi lại để sau này thay bằng dự báo thật.
"""

import math

from . import control_params as cp
from .ai_supervisor.base_ai import PhuongAn

#: Các bậc giảm tốc đem ra cho AI chọn, kt. Lấy theo biên dạng tốc độ V4.1.
BAC_GIAM_TOC_KT = (250.0, 230.0, 210.0, 180.0)

#: Hai hướng vector tinh chỉnh, lệch về phía Nam trục CHC Long Thành.
#: Dùng đúng dải góc của M3 tầng 2 để không đẻ ra tham số mới.
GOC_VECTOR_DEG = (cp.VECTOR_GOC_MIN_DEG, cp.VECTOR_GOC_MAX_DEG)


def _id(tien_to: str, n: int) -> str:
    return f"{tien_to}{n:02d}"


def phuong_an_giu_nguyen(ly_do: str = "tình huống tự giãn, không cần can thiệp"):
    """Luôn phải có. Xem ghi chú ở đầu mô-đun."""
    return PhuongAn(
        id="PA_GIU_NGUYEN",
        mo_ta="Giữ nguyên, không phát huấn lệnh",
        lenh=(),
        do_tre_them_s=0.0,
        ghi_chu={"muc_can_thiep": 0, "ly_do": ly_do},
    )


def phuong_an_giam_toc(
    callsign: str,
    spd_hien_tai_kt: float,
    dai_bada: tuple[float, float] | None = None,
) -> list[PhuongAn]:
    """Các bậc `SPD` hợp lệ, thấp hơn tốc độ hiện tại và nằm trong dải BADA."""
    ra: list[PhuongAn] = []
    lo, hi = dai_bada or (0.0, 1.0e9)
    for i, kt in enumerate(BAC_GIAM_TOC_KT, start=1):
        if kt >= spd_hien_tai_kt - cp.HYSTERESIS_SPD_KT:
            continue                     # không phải là giảm, hoặc dưới hysteresis
        if not (lo <= kt <= hi):
            continue                     # ngoài dải tính năng -> không dựng
        ra.append(
            PhuongAn(
                id=_id("PA_SPD", i),
                mo_ta=f"{callsign} giảm tốc còn {kt:.0f} kt",
                lenh=((callsign, "SPD", f"{kt:.0f}", "giãn cách bằng tốc độ"),),
                do_tre_them_s=_tre_do_giam_toc_s(spd_hien_tai_kt, kt),
                ghi_chu={"muc_can_thiep": 1, "spd_kt": kt},
            )
        )
    return ra


def _tre_do_giam_toc_s(tu_kt: float, ve_kt: float, cu_ly_nm: float = 30.0) -> float:
    """Ước lượng độ trễ thêm khi bay nốt `cu_ly_nm` ở tốc độ thấp hơn.

    Chỉ là ƯỚC LƯỢNG để AI xếp hạng — xem phần giới hạn ở đầu mô-đun.
    """
    if tu_kt <= 0.0 or ve_kt <= 0.0:
        return 0.0
    return max(0.0, cu_ly_nm * 3600.0 * (1.0 / ve_kt - 1.0 / tu_kt))


def phuong_an_vector(
    callsign: str,
    hdg_hien_tai_deg: float,
    ve_phia_nam: bool = True,
) -> list[PhuongAn]:
    """Vector tinh chỉnh ngắn. CHỈ lệch về phía Nam trục CHC Long Thành (TC-20).

    `ve_phia_nam=False` nghĩa là tàu bay đã ở vị trí không cho phép lệch thêm;
    khi đó KHÔNG dựng phương án vector nào — thà thiếu phương án còn hơn đưa ra
    một lựa chọn mà lớp chặn sẽ bác.
    """
    if not ve_phia_nam:
        return []
    ra: list[PhuongAn] = []
    for i, goc in enumerate(GOC_VECTOR_DEG, start=1):
        hdg = (hdg_hien_tai_deg - goc) % 360.0      # âm = lệch sang Nam trục
        ra.append(
            PhuongAn(
                id=_id("PA_VEC", i),
                mo_ta=f"{callsign} vector {goc:.0f}° về phía Nam, hướng {hdg:.0f}°",
                lenh=((callsign, "HDG", f"{hdg:.0f}", "vector tinh chỉnh phía Nam"),),
                do_tre_them_s=_tre_do_vector_s(goc),
                ghi_chu={"muc_can_thiep": 2, "goc_lech_deg": goc},
            )
        )
    return ra


def _tre_do_vector_s(goc_deg: float, cu_ly_nm: float = 20.0, spd_kt: float = 230.0) -> float:
    """Kéo dài đường bay do bay lệch rồi cắt lại — ước lượng hình học."""
    if spd_kt <= 0.0:
        return 0.0
    them_nm = cu_ly_nm * (1.0 / max(1e-6, math.cos(math.radians(goc_deg))) - 1.0)
    return them_nm * 3600.0 / spd_kt


def phuong_an_vong_cho(
    callsign: str,
    khu_cho: str,
    tang_ft: float,
    chieu_vong: str,
) -> list[PhuongAn]:
    """Đưa vào khu chờ. Mức can thiệp cao nhất, chỉ dùng khi trễ > 4 phút."""
    if not khu_cho:
        return []
    return [
        PhuongAn(
            id="PA_HOLD01",
            mo_ta=(
                f"{callsign} vào khu chờ {khu_cho} tầng {tang_ft:.0f} ft, "
                f"vòng {chieu_vong}"
            ),
            lenh=(
                (callsign, "ALT", f"{tang_ft:.0f}", f"xuống tầng chờ {khu_cho}"),
                (callsign, "DIRECT", khu_cho, "nhập khu chờ"),
            ),
            do_tre_them_s=cp.TRE_TANG3_S,
            ghi_chu={
                "muc_can_thiep": 3,
                "khu_cho": khu_cho,
                "tang_ft": tang_ft,
                "chieu_vong": chieu_vong,
            },
        )
    ]


def dung_tap_phuong_an(
    callsign: str,
    spd_hien_tai_kt: float,
    hdg_hien_tai_deg: float,
    dai_bada: tuple[float, float] | None = None,
    ve_phia_nam: bool = True,
    khu_cho: str = "",
    tang_cho_ft: float = 0.0,
    chieu_vong: str = "",
) -> tuple[PhuongAn, ...]:
    """Tập phương án đầy đủ, xếp theo mức can thiệp tăng dần.

    Luôn có `PA_GIU_NGUYEN` ở đầu. Nếu không dựng được phương án nào khác thì
    tập chỉ còn đúng nó — AI vẫn chọn được, và kết quả là không can thiệp.
    """
    ds: list[PhuongAn] = [phuong_an_giu_nguyen()]
    ds += phuong_an_giam_toc(callsign, spd_hien_tai_kt, dai_bada)
    ds += phuong_an_vector(callsign, hdg_hien_tai_deg, ve_phia_nam)
    if khu_cho and tang_cho_ft > 0.0:
        ds += phuong_an_vong_cho(callsign, khu_cho, tang_cho_ft, chieu_vong)
    return tuple(ds)
