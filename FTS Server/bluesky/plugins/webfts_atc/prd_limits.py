"""Quy đổi giới hạn cao của vùng P/R/D từ nguồn AIXM thô sang feet dùng được.

VÌ SAO CẦN MÔ-ĐUN RIÊNG
-----------------------
Dữ liệu P/R/D trong kho (`FTS Server/data/vungtroi_20261221/khu_vuc_prd.geojson`,
74 vùng) có hai trường `san_ft`/`tran_ft` **null ở cả 74/74**. Cao độ chỉ tồn tại
dưới dạng chuỗi thô trong `properties.goc`:

    VVD41:  UPPERLIMIT "6 700"  DISTVERT_1 "M"  DISTVERT_2 "ALT"
            LOWERLIMIT "SFC"
    VVD43:  UPPERLIMIT "3 000"  DISTVERT_1 "M"  DISTVERT_2 "ALT"
            LOWERLIMIT "200"    DISTVERT_3 "M"  DISTVERT_4 "HGT"
    VVD44:  UPPERLIMIT "UNL"                    LOWERLIMIT "SFC"

Bay tránh 3D cần số; nên phải quy đổi. Nhưng quy đổi ẩu thì tránh nhầm tầng, mà
tránh nhầm tầng nghĩa là tàu bay vẫn xuyên qua vùng cấm trong khi nhật ký báo
"đã tránh". Mô-đun này tách riêng để **kiểm được bằng test trên dữ liệu thật**.

CẶP `DISTVERT` ỨNG VỚI TRẦN HAY SÀN — ĐÃ ĐO, KHÔNG ĐOÁN
--------------------------------------------------------
Giả thuyết `DISTVERT_1/2` = đơn vị/mốc của **trần**, `DISTVERT_3/4` = của
**sàn**. Đối chiếu toàn bộ 74 vùng ngày 28/12/2026: đúng **73/74**. Ngoại lệ duy
nhất là VVD22 (`LOWERLIMIT "SFC"` nhưng vẫn có thừa `DISTVERT_3 "M"`) — vô hại,
vì `SFC` tự nó đã xác định sàn nên đơn vị thừa bị bỏ qua.

Thống kê cùng lần đo: đơn vị **chỉ có "M"** (mét), mốc **chỉ có "ALT"/"HGT"**.
Không có FL, không có FT. Nếu sau này nguồn xuất hiện đơn vị khác, `quy_doi()`
trả `tranh_ngang=True` kèm lý do chứ KHÔNG đoán bừa.

BA GIÁ TRỊ TRẦN PHI SỐ — KHÔNG ĐƯỢC GỘP
----------------------------------------
Nguồn có `UNL`, `UNSPECIFIED`, `TO BE SPECIFIED`. Chỉ `UNL` nghĩa là **không có
trần** (vùng cao vô hạn). Hai giá trị kia nghĩa là **chưa ai điền** — gộp chúng
thành `UNL` là bịa ra một khẳng định mạnh hơn nguồn. Ở đây:

    UNL                        -> tran_ft = math.inf   (biết: vô hạn)
    UNSPECIFIED / TO BE SPEC.  -> tranh_ngang = True    (không biết)

MỐC `HGT` — QUYẾT ĐỊNH CỦA NGƯỜI DÙNG 28/12/2026
-------------------------------------------------
`HGT` là cao độ so **mặt đất**, muốn đổi sang AMSL phải cộng cao độ địa hình tại
chỗ — WebFTS không có dữ liệu địa hình. Ba lựa chọn đã đặt ra, người dùng chọn
phương án an toàn nhất: **vùng ghi HGT thì tránh theo chiều ngang, bất kể độ
cao**. Đổi lại là tránh thừa ở tầng cao; chấp nhận được, vì hướng sai còn lại
(coi HGT ≈ AMSL) làm tránh **thiếu** đúng ở vùng miền núi — nơi nguy hiểm nhất.
"""
from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass
from typing import Any

#: 1 mét = bao nhiêu feet. Dùng hệ số quốc tế chính xác (1 ft = 0,3048 m).
FT_MOI_MET = 1.0 / 0.3048

#: Giá trị trần nghĩa là "không có trần".
TRAN_VO_HAN = frozenset({"UNL", "UNLIMITED"})

#: Giá trị trần nghĩa là "chưa điền" — KHÁC `UNL`, xem docstring đầu tệp.
TRAN_CHUA_BIET = frozenset({"UNSPECIFIED", "TO BE SPECIFIED", "TBS", "TBD"})

#: Giá trị sàn nghĩa là "từ mặt đất trở lên".
SAN_MAT_DAT = frozenset({"SFC", "GND", "SURFACE"})


@dataclass(frozen=True)
class GioiHanCao:
    """Giới hạn cao của một vùng, đã quy về feet AMSL khi quy đổi được.

    `tranh_ngang=True` nghĩa là **không được lọc theo độ cao** — phải coi vùng
    này chắn mọi mực bay. Lúc đó `san_ft`/`tran_ft` không có ý nghĩa và bên gọi
    phải bỏ qua chúng.
    """

    san_ft: float
    tran_ft: float
    tranh_ngang: bool
    ly_do: str
    nguon: str

    def chua_do_cao(self, alt_ft: float) -> bool:
        """Vùng có chắn mực bay `alt_ft` không?

        Khi `tranh_ngang` thì luôn trả True — đó chính là ý nghĩa của cờ này:
        không biết tầng nào bị chắn thì phải coi như chắn hết.
        """
        if self.tranh_ngang:
            return True
        return self.san_ft <= alt_ft <= self.tran_ft


def _so_met(txt: Any) -> float | None:
    """`"6 700"` -> 6700.0. Trả None nếu không phải một số.

    Nguồn dùng dấu cách làm dấu phân nghìn (`"6 700"`, `"12 000"`), nên phải bỏ
    mọi khoảng trắng trước khi đọc. Dấu phẩy cũng bỏ, phòng trường hợp nguồn đổi
    kiểu trình bày.
    """
    if txt is None:
        return None
    s = re.sub(r"[\s,]", "", str(txt))
    if not s or not re.fullmatch(r"\d+(?:\.\d+)?", s):
        return None
    return float(s)


#: Tập khoá AIXM xuất hiện trong chuỗi `description` phẳng. Thứ tự không quan
#: trọng; dùng để cắt chuỗi, vì GIÁ TRỊ có thể chứa dấu cách (`"6 700"`,
#: `"TO BE SPECIFIED"`) nên không tách theo khoảng trắng được.
KHOA_AIXM = (
    "REMARKS_TX", "NAME_TXT", "ICAO_TXT", "STATUS",
    "UPPERLIMIT", "DISTVERT_1", "DISTVERT_2",
    "LOWERLIMIT", "DISTVERT_3", "DISTVERT_4",
    "RADIUS_VAL", "RADIUS_UOM", "CLEAR",
)
_RE_KHOA = re.compile(r"\b(" + "|".join(KHOA_AIXM) + r")\b")


def _goc_tu_mo_ta(mo_ta: str) -> dict[str, Any]:
    """Tách chuỗi `description` phẳng thành dict khoá→giá trị.

    VÌ SAO CẦN: hai tệp P/R/D trong kho có lược đồ KHÁC NHAU.
    `FTS Server/data/vungtroi_20261221/khu_vuc_prd.geojson` giữ `goc` là dict,
    nhưng tệp đó **không nằm trong git**. Tệp CÓ trong git và thực sự được giao
    hàng là `WebATM/static/data/vatm_kmz/vatm_prd_airspace.geojson`, và nó dồn
    mọi thuộc tính vào một chuỗi `description` phẳng:

        "... ICAO_TXT VVD41 STATUS NEW UPPERLIMIT 6 700 DISTVERT_1 M
         DISTVERT_2 ALT LOWERLIMIT SFC ... CLEAR PHASE 1"

    Không đọc được dạng này thì từ một bản sao sạch của kho, cả 74 vùng đều ra
    "không quy đổi được" — tức tránh ngang toàn bộ, mà không ai biết vì sao.

    KHÔNG tách theo khoảng trắng: giá trị chứa dấu cách (`6 700`,
    `TO BE SPECIFIED`, và `CLEAR` có giá trị `PHASE 1`). Cắt theo vị trí các
    khoá đã biết thì giá trị dài mấy từ cũng lấy đúng.
    """
    moc = list(_RE_KHOA.finditer(mo_ta or ""))
    ra: dict[str, Any] = {}
    for i, m in enumerate(moc):
        het = moc[i + 1].start() if i + 1 < len(moc) else len(mo_ta)
        ra[m.group(1)] = mo_ta[m.end():het].strip()
    return ra


def _goc_cua(thuoc_tinh: dict[str, Any]) -> dict[str, Any]:
    """Lấy thuộc tính AIXM, chịu được CẢ BA kiểu lưu đang có trong kho.

    1. `goc` là object JSON        — bản trong `FTS Server/data`
    2. `goc` là chuỗi repr Python  — một số bản xuất cũ
    3. `description` chuỗi phẳng   — bản phục vụ giao diện, bản DUY NHẤT trong git

    Kiểu 2 đọc bằng `ast.literal_eval` chứ không phải `eval`: `literal_eval`
    chỉ dựng được hằng, không chạy được mã, nên tệp dữ liệu bị sửa đổi cũng
    không thành lỗ hổng thực thi mã.
    """
    g = thuoc_tinh.get("goc")
    if isinstance(g, dict) and g:
        return g
    if isinstance(g, str) and g.strip():
        try:
            doc = ast.literal_eval(g)
        except (ValueError, SyntaxError):
            doc = None
        if isinstance(doc, dict) and doc:
            return doc
    mo_ta = thuoc_tinh.get("description")
    if isinstance(mo_ta, str) and mo_ta.strip():
        return _goc_tu_mo_ta(mo_ta)
    return {}


def _ve_feet(tri: str, don_vi: str, moc: str, la_tran: bool) -> tuple[float | None, str]:
    """Quy một đầu (trần hoặc sàn) về feet AMSL. Trả `(gia_tri, ly_do_khong_quy_duoc)`."""
    t = (tri or "").strip().upper()
    dv = (don_vi or "").strip().upper()
    mc = (moc or "").strip().upper()

    if not la_tran and t in SAN_MAT_DAT:
        # Sàn là mặt đất: tàu bay luôn ở trên mặt đất nên coi như không có cận
        # dưới. Đây là định nghĩa của SFC, không phải một giả định.
        return 0.0, ""
    if la_tran and t in TRAN_VO_HAN:
        return math.inf, ""
    if la_tran and t in TRAN_CHUA_BIET:
        return None, f"trần ghi {t!r} — nguồn chưa điền, không suy ra được"

    so = _so_met(t)
    if so is None:
        return None, f"{'trần' if la_tran else 'sàn'} ghi {t!r} — không đọc được thành số"
    if dv != "M":
        return None, f"đơn vị {dv!r} chưa hỗ trợ (nguồn 28/12 chỉ có 'M')"
    if mc == "HGT":
        return None, "mốc HGT (so mặt đất) — thiếu cao độ địa hình để quy về AMSL"
    if mc != "ALT":
        return None, f"mốc {mc!r} không rõ là AMSL hay AGL"
    return so * FT_MOI_MET, ""


def quy_doi(thuoc_tinh: dict[str, Any]) -> GioiHanCao:
    """Đọc `properties` của một feature P/R/D, trả giới hạn cao đã quy đổi.

    Không bao giờ ném lỗi: dữ liệu khuyết luôn ra `tranh_ngang=True` kèm lý do
    đọc được. Một vùng biến mất im lặng khỏi phép tránh là kiểu hỏng khó phát
    hiện nhất — thà tránh thừa còn hơn tránh sót mà không ai biết.
    """
    g = _goc_cua(thuoc_tinh)
    nguon = (
        f"UPPER={g.get('UPPERLIMIT')!r}/{g.get('DISTVERT_1')!r}/{g.get('DISTVERT_2')!r} "
        f"LOWER={g.get('LOWERLIMIT')!r}/{g.get('DISTVERT_3')!r}/{g.get('DISTVERT_4')!r}"
    )

    tran, ly_do_tran = _ve_feet(
        g.get("UPPERLIMIT", ""), g.get("DISTVERT_1", ""), g.get("DISTVERT_2", ""),
        la_tran=True,
    )
    san, ly_do_san = _ve_feet(
        g.get("LOWERLIMIT", ""), g.get("DISTVERT_3", ""), g.get("DISTVERT_4", ""),
        la_tran=False,
    )

    ly_do = "; ".join(x for x in (ly_do_san, ly_do_tran) if x)
    if ly_do:
        return GioiHanCao(0.0, math.inf, True, ly_do, nguon)

    assert san is not None and tran is not None  # đã lọc hết nhánh None ở trên
    if san > tran:
        # Nguồn tự mâu thuẫn. Không tự ý hoán đổi: ghi rõ và tránh ngang.
        return GioiHanCao(
            0.0, math.inf, True,
            f"sàn {san:.0f} ft cao hơn trần {tran:.0f} ft — nguồn mâu thuẫn",
            nguon,
        )
    return GioiHanCao(san, tran, False, "", nguon)


#: Tiền tố mã vùng → hạng chế độ sử dụng vùng trời (ICAO Annex 15 / AIP ENR 5.1).
#:
#:   P (Prohibited) — CẤM bay, thường trực.
#:   R (Restricted) — HẠN CHẾ: bay được theo điều kiện, tức phải hiệp đồng.
#:   D (Danger)     — NGUY HIỂM: không cấm, nhưng có hoạt động nguy hiểm.
#:
#: Đếm trên kho 29/12/2026: `VVD` 49 · `VVR` 21 · `VVP` 4 = 74.
HANG_THEO_TIEN_TO = {"VVP": "P", "VVR": "R", "VVD": "D"}

#: Hạng nào được TẦNG 2 (tránh hình học) tính tới. Xem
#: `hazard_manager.VungNguyHiem.tranh_hinh_hoc` để biết vì sao `R` không.
HANG_TRANH_HINH_HOC = frozenset({"P", "D"})


def hang_han_che(ma: str) -> str:
    """Hạng `P`/`R`/`D` suy từ tiền tố mã vùng; `''` nếu không nhận ra.

    Suy từ MÃ chứ không từ một trường riêng, vì kho KHÔNG có trường nào ghi hạng
    — nhưng chính mã vùng đã mang nó theo quy ước ICAO, và cả 74/74 vùng trong
    kho đều khớp đúng một trong ba tiền tố (đã đếm 29/12/2026). Mã lạ (ví dụ
    `KV88`, `DQ BV` — nhóm chỉ có tên) trả `''`.
    """
    return HANG_THEO_TIEN_TO.get((ma or "").strip().upper()[:3], "")


def tranh_hinh_hoc_mac_dinh(ma: str) -> bool:
    """Vùng này có nên để tầng 2 tránh hình học theo MẶC ĐỊNH không?

    Mã không nhận ra hạng thì trả `True` — thà tránh thừa còn hơn bỏ sót một
    vùng cấm chỉ vì mã của nó không theo quy ước.
    """
    h = hang_han_che(ma)
    return h in HANG_TRANH_HINH_HOC or h == ""


def ma_vung(thuoc_tinh: dict[str, Any]) -> str:
    """Mã vùng (`VVD32`, `VVR19`...). Ưu tiên `goc.ICAO_TXT` vì đó là trường gốc.

    Hai tệp P/R/D trong kho có lược đồ khác nhau — bản phục vụ giao diện dùng
    `name`, bản trong `FTS Server/data` dùng `ten` — nhưng cả hai đều giữ
    `ICAO_TXT` trong `goc`. Lấy ở đó thì một hàm chạy được cho cả hai.
    """
    g = _goc_cua(thuoc_tinh)
    for k in ("ICAO_TXT",):
        v = g.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    for k in ("ten", "name", "ident"):
        v = thuoc_tinh.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""
