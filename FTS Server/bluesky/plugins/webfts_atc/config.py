"""Nạp cấu hình cho plugin KSVKL ảo `webfts_atc`.

Hai nguồn cấu hình, tách bạch:

1. **Tệp JSON** trong `configs/` — số liệu nghiệp vụ (lộ điểm, khu chờ, cấu hình
   đường CHC, phân cách). Nạp bằng :func:`nap_cau_hinh`.
2. **`.env`** ở gốc kho — khoá API cho chế độ `HYBRID_AI`. Nạp bằng
   :func:`doc_env`.

QUY TẮC KHOÁ API — không có ngoại lệ:
 - Khoá KHÔNG BAO GIỜ được ghi ra log, ra `ECHO`, ra chuỗi `repr`, hay lọt vào
   traceback. :func:`co_khoa_api` chỉ trả về bool; :func:`lay_khoa_api` trả giá
   trị thật và CHỈ ĐƯỢC gọi ngay tại chỗ dựng client HTTP.
 - `.env` đã nằm trong `.gitignore` (dòng 126). `.env.example` ở gốc kho liệt kê
   TÊN biến, không chứa giá trị.

Mô-đun này cố tình KHÔNG phụ thuộc `bluesky`, để test nạp được cấu hình mà
không cần dựng engine.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

# Thư mục chứa plugin: .../FTS Server/bluesky/plugins/webfts_atc
THU_MUC_PLUGIN = Path(__file__).resolve().parent
THU_MUC_CONFIG = THU_MUC_PLUGIN / "configs"

# Gốc kho: .../webfts_atc -> plugins -> bluesky -> FTS Server -> <gốc kho>
GOC_KHO = THU_MUC_PLUGIN.parents[3]

TEN_TEP_QUY_TAC = "lt_tsn_v41_rules.json"
TEN_TEP_LO_DIEM = "lt_tsn_v41_waypoints.json"

#: Tên biến môi trường chứa khoá API Anthropic (chế độ HYBRID_AI).
BIEN_KHOA_API = "ANTHROPIC_API_KEY"

CHE_DO_HOP_LE = ("OFF", "SHADOW", "RULE_ONLY", "HYBRID_AI")

#: Các chế độ ĐƯỢC PHÉP phát huấn lệnh xuống engine.
CHE_DO_PHAT_LENH = frozenset({"RULE_ONLY", "HYBRID_AI"})

#: Tập lệnh TỐI ĐA mà plugin được phép phát, dù cấu hình nói gì.
#: Trùng với hàng rào an toàn của Milestone 1 — chỉ lệnh huấn lệnh chuẩn của
#: engine, không có lệnh nào ghi thẳng trạng thái tàu bay (MOVE, CRE, DEL...).
#:
#: `DELWPT` thêm 31/12/2026 — xoá ĐÚNG MỘT lộ điểm khỏi lộ trình.
#:
#: Vì sao nới hàng rào, và vì sao nó không thật sự nới: `DELRTE` (xoá SẠCH lộ
#: trình) vốn đã nằm trong tập, nên phẫu thuật lộ trình đã ở trong phạm vi cho
#: phép từ đầu; `DELWPT` hẹp hơn hẳn và tránh được đúng cái bẫy đã trả giá —
#: `VNAV` chết sau `DELRTE`. Bản thân `Route.delwpt` cũng lành: lộ điểm bị xoá
#: mà đang hoạt động thì nó tự `direct()` sang điểm KẾ TIẾP (tiến, không lùi),
#: tự chỉnh `iactwp`, và chỉ tắt `LNAV/VNAV` khi mạch rỗng hẳn.
#:
#: Vì sao cần: ổ mây trùm đúng một lộ điểm trên mạch thì vector chiến thuật
#: không gỡ được — bộ giải phải kết thúc vòng tránh TẠI lộ điểm đó nên mọi đỉnh
#: đều hỏng ở chặng cuối. Mà chỉ `DIRECT` sang điểm sau thì CHƯA ĐỦ: lộ điểm
#: vẫn nằm trong `wpname`, nên `holding_stack.chon_diem` chọn lại nó làm cửa
#: chờ rồi kéo tàu bay quay về — đo trên `VVLT-WX-GATE-B`, hai chuyến hỏng đúng
#: kiểu đó. Xoá hẳn mới đóng được vòng lặp ấy.
LENH_DUOC_PHEP_TOI_DA = frozenset(
    {"ALT", "SPD", "HDG", "DIRECT", "LNAV", "VNAV", "DELRTE", "ADDWPT",
     "DELWPT"}
)


class LoiCauHinh(Exception):
    """Cấu hình thiếu, sai định dạng, hoặc vi phạm khoá cứng."""


def _doc_json(duong_dan: Path) -> dict[str, Any]:
    if not duong_dan.is_file():
        raise LoiCauHinh(f"Không tìm thấy tệp cấu hình: {duong_dan}")
    try:
        with duong_dan.open(encoding="utf-8") as f:
            noi_dung = json.load(f)
    except json.JSONDecodeError as e:
        raise LoiCauHinh(f"Tệp cấu hình hỏng ({duong_dan.name}): {e}") from e
    if not isinstance(noi_dung, dict):
        raise LoiCauHinh(f"Tệp cấu hình phải là đối tượng JSON: {duong_dan.name}")
    return noi_dung


def nap_cau_hinh(
    ten_tep: str = TEN_TEP_QUY_TAC,
    ten_tep_lo_diem: str = TEN_TEP_LO_DIEM,
    thu_muc: Path | None = None,
) -> dict[str, Any]:
    """Nạp bộ quy tắc + bộ lộ điểm, trả về một dict gộp.

    Kết quả có thêm khoá ``lo_diem`` (bảng tên → toạ độ) và ``_meta_lo_diem``.
    Ném :class:`LoiCauHinh` nếu thiếu tệp hoặc thiếu mục bắt buộc — gọi hàm này
    KHÔNG BAO GIỜ trả về cấu hình nửa vời.
    """
    thu_muc = thu_muc or THU_MUC_CONFIG
    quy_tac = _doc_json(thu_muc / ten_tep)
    lo_diem_doc = _doc_json(thu_muc / ten_tep_lo_diem)

    for muc in ("khoa_cung", "che_do", "san_bay", "cau_hinh_chc", "khu_cho"):
        if muc not in quy_tac:
            raise LoiCauHinh(f"Bộ quy tắc thiếu mục bắt buộc: {muc!r}")

    lo_diem = lo_diem_doc.get("lo_diem")
    if not isinstance(lo_diem, dict) or not lo_diem:
        raise LoiCauHinh("Bộ lộ điểm rỗng hoặc sai định dạng")

    so_luong_khai = lo_diem_doc.get("so_luong")
    if so_luong_khai is not None and so_luong_khai != len(lo_diem):
        raise LoiCauHinh(
            f"Bộ lộ điểm tự mâu thuẫn: so_luong={so_luong_khai} "
            f"nhưng đếm được {len(lo_diem)} điểm"
        )

    _kiem_khoa_cung(quy_tac["khoa_cung"])

    gop = dict(quy_tac)
    gop["lo_diem"] = lo_diem
    gop["_meta_lo_diem"] = {k: v for k, v in lo_diem_doc.items() if k != "lo_diem"}
    return gop


def _kiem_khoa_cung(khoa_cung: dict[str, Any]) -> None:
    """Chặn cấu hình nới lỏng hàng rào an toàn.

    Khoá cứng là hàng rào, không phải tuỳ chọn: cấu hình KHÔNG được bật plugin
    theo mặc định, không được tắt tự-ngắt-khi-lỗi, và không được thêm lệnh lạ
    vào danh sách cho phép.
    """
    if khoa_cung.get("mac_dinh_tat") is not True:
        raise LoiCauHinh("khoa_cung.mac_dinh_tat phải là true")
    if khoa_cung.get("tu_tat_khi_loi") is not True:
        raise LoiCauHinh("khoa_cung.tu_tat_khi_loi phải là true")
    if khoa_cung.get("xoa_state_khi_reset") is not True:
        raise LoiCauHinh("khoa_cung.xoa_state_khi_reset phải là true")

    duoc_phep = khoa_cung.get("lenh_duoc_phep")
    if not isinstance(duoc_phep, list) or not duoc_phep:
        raise LoiCauHinh("khoa_cung.lenh_duoc_phep phải là danh sách không rỗng")
    la = set(duoc_phep) - LENH_DUOC_PHEP_TOI_DA
    if la:
        raise LoiCauHinh(
            "khoa_cung.lenh_duoc_phep chứa lệnh ngoài tập tối đa cho phép: "
            + ", ".join(sorted(la))
        )


def so_dau(txt: Any, mac_dinh: float) -> float:
    """Số đầu tiên trong một trường cấu hình có thể là chuỗi.

    Hồ sơ V4.1 in vài cự ly dạng dải (``"5,6–5,7"`` cho đoạn chót 05L/R). Lấy
    trị số đầu là lấy **cận dưới** — phía an toàn khi dùng để định mốc giảm tốc.
    """
    if isinstance(txt, (int, float)):
        return float(txt)
    so = ""
    for ch in str(txt or ""):
        if ch.isdigit() or (ch in ".," and so):
            so += "." if ch == "," else ch
        elif so:
            break
    try:
        return float(so)
    except ValueError:
        return mac_dinh


def muc_bay_ft(txt: Any, mac_dinh: float) -> float:
    """``"FL180"`` → 18000.0; số → chính nó."""
    s = str(txt or "").strip().upper()
    if s.startswith("FL"):
        try:
            return float(s[2:]) * 100.0
        except ValueError:
            return mac_dinh
    return so_dau(s, mac_dinh)


def chuan_hoa_che_do(che_do: str) -> str:
    """Chuẩn hoá và kiểm tra tên chế độ. Ném :class:`LoiCauHinh` nếu sai."""
    ch = (che_do or "").strip().upper()
    if ch not in CHE_DO_HOP_LE:
        raise LoiCauHinh(
            f"Chế độ không hợp lệ: {che_do!r}. Hợp lệ: {', '.join(CHE_DO_HOP_LE)}"
        )
    return ch


def che_do_duoc_phat_lenh(che_do: str) -> bool:
    """True nếu chế độ này được phép phát huấn lệnh xuống engine."""
    return chuan_hoa_che_do(che_do) in CHE_DO_PHAT_LENH


# ---------------------------------------------------------------------------
# .env — KHÔNG BAO GIỜ log giá trị
# ---------------------------------------------------------------------------


def doc_env(duong_dan: Path | None = None) -> dict[str, str]:
    """Đọc `.env` thành dict. Không đụng vào `os.environ`.

    Bỏ qua dòng trống, dòng chú thích, và dòng không có dấu `=`. Gỡ nháy bao
    quanh giá trị. KHÔNG log nội dung.
    """
    duong_dan = duong_dan or (GOC_KHO / ".env")
    ket_qua: dict[str, str] = {}
    if not duong_dan.is_file():
        return ket_qua
    try:
        noi_dung = duong_dan.read_text(encoding="utf-8")
    except OSError:
        # Không đọc được .env không phải lý do làm sập plugin.
        return ket_qua
    for dong in noi_dung.splitlines():
        dong = dong.strip()
        if not dong or dong.startswith("#") or "=" not in dong:
            continue
        ten, _, gia_tri = dong.partition("=")
        ten = ten.strip()
        if ten.startswith("export "):
            ten = ten[len("export ") :].strip()
        gia_tri = gia_tri.strip().strip("'\"")
        if ten:
            ket_qua[ten] = gia_tri
    return ket_qua


def lay_khoa_api(
    ten_bien: str = BIEN_KHOA_API, duong_dan_env: Path | None = None
) -> str | None:
    """Trả khoá API thật, hoặc None nếu không có.

    Thứ tự ưu tiên: biến môi trường tiến trình → `.env`.

    CHỈ gọi ngay tại chỗ dựng client HTTP. KHÔNG gán vào thuộc tính đối tượng,
    KHÔNG đưa vào thông điệp lỗi, KHÔNG in ra.
    """
    gia_tri = os.environ.get(ten_bien)
    if gia_tri:
        return gia_tri
    gia_tri = doc_env(duong_dan_env).get(ten_bien)
    return gia_tri or None


def co_khoa_api(
    ten_bien: str = BIEN_KHOA_API, duong_dan_env: Path | None = None
) -> bool:
    """True nếu tìm thấy khoá API. An toàn để đưa vào log và `VATC_STATUS`."""
    return lay_khoa_api(ten_bien, duong_dan_env) is not None


def tom_tat_env(duong_dan_env: Path | None = None) -> str:
    """Mô tả trạng thái khoá API, an toàn để log — chỉ có/không, không giá trị."""
    return f"{BIEN_KHOA_API}: " + (
        "đã cấu hình" if co_khoa_api(duong_dan_env=duong_dan_env) else "CHƯA có"
    )
