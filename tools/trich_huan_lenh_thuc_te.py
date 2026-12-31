#!/usr/bin/env python3
"""Trích tập huấn lệnh THẬT từ các bản chép ghi âm thoại vô tuyến.

Nguồn là hồ sơ điều tra sự cố — KHÔNG nằm trong kho mã và KHÔNG được sao chép
vào kho mã. Script này chỉ lấy ra hai thứ:

  * **mẫu câu thoại** đã chuẩn hoá (viết hoa, chỉ ký tự ASCII thoại vô tuyến), và
  * **thống kê tần suất** của từng mẫu.

Mọi dòng tiếng Việt bị loại ngay từ đầu: đó là phần hiệp đồng nội bộ / lời dẫn
của báo cáo, nơi tên người xuất hiện. Phần giữ lại là thoại tiếng Anh theo
Annex 10 — thứ duy nhất lớp NLU cần.

Chạy:

    python tools/trich_huan_lenh_thuc_te.py \
        --nguon "<thư mục hồ sơ>" \
        --ra "FTS Server/data/huan_lenh_thuc_te.json"

Thêm `--dump <đường dẫn>` để ghi toàn bộ lượt thoại ra một tệp NGOÀI kho mã
phục vụ rà soát thủ công. Mặc định không ghi.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Any

# Console Windows mặc định cp1252 sẽ làm vỡ mọi dòng log tiếng Việt (cùng lỗi đã
# vá cho `WebATM/logger.py`). Ép UTF-8 ngay, trước khi in dòng đầu tiên.
for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):  # luồng đã bị thay bằng đối tượng khác
        pass

# ---------------------------------------------------------------------------
# Nhận dạng tệp nguồn
# ---------------------------------------------------------------------------

#: Từ khoá trong TÊN tệp (đã bỏ dấu, viết thường, gạch/gạch dưới -> cách).
TU_KHOA_TEN: tuple[str, ...] = (
    "chep ghi am",
    "ban chep",
    "chep am",
    "trich luc ghi am",
    "trich luc thoai",
    "ghi am",
    "nghe ghi am",
    "chep thoai",
    "thoai dieu hanh",
    "noi dung ghi am",
)

DUOI_HO_TRO: frozenset[str] = frozenset({".docx", ".pdf"})
DUOI_CHUA_DOC_DUOC: frozenset[str] = frozenset({".doc"})


def bo_dau(s: str) -> str:
    """Bỏ dấu tiếng Việt, trả về chữ thường."""
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "d").lower()


def _ten_chuan(ten: str) -> str:
    t = bo_dau(ten)
    for k in "_-.":
        t = t.replace(k, " ")
    return " ".join(t.split())


# ---------------------------------------------------------------------------
# Lọc ngôn ngữ — hàng rào bảo mật thứ nhất
# ---------------------------------------------------------------------------

#: Hư từ tiếng Việt không bao giờ xuất hiện trong thoại vô tuyến tiếng Anh.
_HU_TU_VIET: frozenset[str] = frozenset(
    """cua va la khong duoc cho voi nhe oi dang thi nay nhung tai tren duoi
    anh em chi ban toi ta chung minh rang neu vi nen boi tu den ve ra vao
    nguoi ten ngay thang nam gio phut giay bao cao sau truoc trong ngoai
    hay roi da se dan vien truong pho giam doc cong ty don vi""".split()
)

#: Thoại vô tuyến sau chuẩn hoá chỉ được chứa bấy nhiêu ký tự.
_KY_TU_THOAI = re.compile(r"^[A-Z0-9 ./+-]*$")


def co_dau_tieng_viet(s: str) -> bool:
    return any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", s))


def la_tieng_viet(s: str) -> bool:
    """Dòng có phải tiếng Việt không (-> loại bỏ hoàn toàn, kể cả khỏi thống kê)."""
    if co_dau_tieng_viet(s):
        return True
    tu = set(bo_dau(s).replace(",", " ").replace(".", " ").split())
    return len(tu & _HU_TU_VIET) >= 2


# ---------------------------------------------------------------------------
# Chuẩn hoá nội dung thoại
# ---------------------------------------------------------------------------

_THAY_THE = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", " ": " ",
}


def chuan_hoa_thoai(s: str) -> str:
    """Đưa một lượt thoại về dạng so sánh được: viết hoa, bỏ dấu câu thừa.

    Giữ lại dấu thập phân giữa hai chữ số (tần số 118.25) và dấu gạch trong
    tên đường lăn / mực bay viết rời.
    """
    for a, b in _THAY_THE.items():
        s = s.replace(a, b)
    s = s.upper()
    s = re.sub(r"(?<!\d)\.(?!\d)", " ", s)  # dấu chấm không phải thập phân
    s = re.sub(r"[,;:!?()\[\]\"'*]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def chi_ky_tu_thoai(s: str) -> bool:
    return bool(_KY_TU_THOAI.fullmatch(s))


# ---------------------------------------------------------------------------
# Người nói
# ---------------------------------------------------------------------------

#: Vị trí kiểm soát -> mã chuẩn. Khoá đã viết hoa, bỏ dấu, bỏ số tần số.
VI_TRI_KIEM_SOAT: dict[str, str] = {
    "TWR": "TWR", "TW": "TWR", "TOWER": "TWR", "DN TWR": "TWR", "CR TWR": "TWR",
    "APP": "APP", "APPROACH": "APP", "APP CTL": "APP", "CTL APP": "APP",
    "GCU": "GCU", "GND": "GCU", "GROUND": "GCU", "GMC": "GCU", "GCU1": "GCU",
    "GCU2": "GCU", "SMC": "GCU",
    "ACC": "ACC", "CTL": "ACC", "CONTROL": "ACC", "C": "ACC",
    "EC": "ACC", "EC1": "ACC", "EC2": "ACC", "EC3": "ACC", "EC4": "ACC",
    "EC5": "ACC", "EC6": "ACC", "PC": "ACC",
    "DEL": "DEL", "CLR": "DEL", "CLRD": "DEL", "DELIVERY": "DEL",
    "ATC": "ATC", "KSV": "ATC", "KSVKL": "ATC", "TWC": "TWR",
    "ATIS": "ATIS", "FIC": "FIC",
}

#: Viết tắt chỉ TỔ BAY nói chung (không rõ số hiệu).
TO_BAY_CHUNG: frozenset[str] = frozenset({"P", "PIL", "PILOT", "CREW", "TB"})

#: Phân khu / hiệp đồng nội bộ — KHÔNG phải thoại không-địa, loại khỏi tập.
HIEP_DONG: frozenset[str] = frozenset(
    {"PK1", "PK2", "PK3", "PK4", "PK5", "PK6", "HF", "HOTLINE", "DT", "DTH"}
)

_RE_SO_HIEU = re.compile(r"^[A-Z]{2,5}\d{1,4}[A-Z]?$")
_RE_DANG_KY = re.compile(r"^[A-Z0-9]{3,7}$")

#: Một số bản chép ghi người nói bằng tiếng Việt ("Kiểm soát viên nữ", "Phi công
#: Vietjet 524") hoặc bằng tên hãng viết đủ. Hai nhóm dưới đây quy chúng về vai
#: trò; nhận ra được 371/619 lượt trước đây rơi vào "không rõ".
_NHAN_KIEM_SOAT: tuple[str, ...] = (
    "kiem soat vien", "ksv", "kiemsoatvien", "dong nghiep", "dongnghiep",
    "khong luu", "truc ban",
)
_NHAN_TO_BAY: tuple[str, ...] = (
    "phi cong", "phicong", "to bay", "tobay", "to lai", "co truong",
)
#: Tên hãng viết đủ chữ trong cột người nói — luôn là tổ bay.
_TEN_HANG: tuple[str, ...] = (
    "vietjet", "vietnam airlines", "vietnamairlines", "bamboo", "pacific",
    "air china", "airchina", "eva air", "evaair", "jetstar", "airfly",
    "vasco", "korean air", "koreanair", "asiana", "cathay", "lao airlines",
)


@dataclass
class NguoiNoi:
    ma: str  #: mã đã chuẩn hoá (TWR/APP/.../số hiệu tàu bay)
    vai_tro: str  #: "kiem_soat" | "to_bay" | "hiep_dong" | "khong_ro"


def phan_loai_nguoi_noi(raw: str) -> NguoiNoi:
    # Nhãn tiếng Việt / tên hãng viết đủ phải xét TRƯỚC khi nén khoảng trắng,
    # nếu không "Kiểm soát viên nữ" thành một khối chữ không tra được.
    tho = bo_dau(raw)
    if any(k in tho for k in _NHAN_KIEM_SOAT):
        return NguoiNoi("ATC", "kiem_soat")
    if any(k in tho for k in _NHAN_TO_BAY) or any(k in tho for k in _TEN_HANG):
        return NguoiNoi("PIL", "to_bay")

    t = chuan_hoa_thoai(bo_dau(raw).upper())
    # bỏ tần số bám theo tên vị trí: "GCU 121.6" -> "GCU"
    t = re.sub(r"\s*1[12]\d(?:\.\d+)?\s*(?:MHZ)?$", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    if not t:
        return NguoiNoi("", "khong_ro")
    if t in VI_TRI_KIEM_SOAT:
        return NguoiNoi(VI_TRI_KIEM_SOAT[t], "kiem_soat")
    if t in TO_BAY_CHUNG:
        return NguoiNoi("PIL", "to_bay")
    if t in HIEP_DONG:
        return NguoiNoi(t, "hiep_dong")
    # vị trí kiểm soát có tiền tố sân bay: "DAN APP", "CR GCU", "TSN TWR"
    phan = t.split()
    if len(phan) >= 2 and phan[-1] in VI_TRI_KIEM_SOAT:
        return NguoiNoi(VI_TRI_KIEM_SOAT[phan[-1]], "kiem_soat")
    t_lien = t.replace(" ", "")
    if _RE_SO_HIEU.fullmatch(t_lien):
        return NguoiNoi(t_lien, "to_bay")
    if _RE_DANG_KY.fullmatch(t_lien) and any(c.isalpha() for c in t_lien):
        return NguoiNoi(t_lien, "to_bay")
    return NguoiNoi(t_lien[:20], "khong_ro")


# ---------------------------------------------------------------------------
# Thời gian
# ---------------------------------------------------------------------------

_RE_GIO = (
    re.compile(r"^(\d{1,2})[:.'h-](\d{2})[:.\"-](\d{2})\s*Z?$"),
    re.compile(r"^(\d{2})(\d{2})(\d{2})\s*Z?$"),
    re.compile(r"^(\d{1,2})[:.'h-](\d{2})\s*Z?$"),
    re.compile(r"^(\d{2})(\d{2})\s*Z?$"),
)


def doc_gio(raw: str) -> str | None:
    t = re.sub(r"\s+", "", (raw or "").strip())
    if not t:
        return None
    for rx in _RE_GIO:
        m = rx.fullmatch(t)
        if not m:
            continue
        g = m.groups()
        h, p = int(g[0]), int(g[1])
        s = int(g[2]) if len(g) > 2 else 0
        if h > 23 or p > 59 or s > 59:
            return None
        return f"{h:02d}:{p:02d}:{s:02d}"
    return None


#: Hai mẫu ĐẦU của :data:`_RE_GIO` có trường giây; hai mẫu sau thì không.
_RE_GIO_CO_GIAY = _RE_GIO[:2]


def gio_co_giay(raw: str) -> bool:
    """Mốc giờ thô này có ghi tới GIÂY không?

    :func:`doc_gio` chuẩn hoá mọi mốc về ``HH:MM:SS`` và ĐỆM giây bằng 0, nên
    sau khi chuẩn hoá thì ``10:23`` (chỉ tới phút) không phân biệt được với
    ``10:23:00`` (đúng giây). Phân biệt đó bắt buộc phải có khi đo THỜI LƯỢNG:
    một huấn lệnh dài 8–20 s thì mốc chỉ tới phút đo được gì.
    """
    t = re.sub(r"\s+", "", (raw or "").strip())
    return any(rx.fullmatch(t) for rx in _RE_GIO_CO_GIAY)


# ---------------------------------------------------------------------------
# Lượt thoại
# ---------------------------------------------------------------------------


@dataclass
class Luot:
    gio: str | None
    nguoi_noi: NguoiNoi
    noi_dung: str  #: đã chuẩn hoá
    tep: str  #: nhãn nguồn đã làm sạch
    phan_doan: str | None = None  #: "TWR 118.2" nếu bản chép chia theo tần số
    #: Mốc giờ gốc có ghi tới GIÂY không. Mặc định False = coi như chỉ tới phút,
    #: tức KHÔNG dùng được để đo thời lượng. Xem :func:`gio_co_giay`.
    gio_co_giay: bool = False


# ---------------------------------------------------------------------------
# Đọc .docx
# ---------------------------------------------------------------------------

_HEADER_TOKENS = {
    "thoi gian", "time", "time utc", "time (utc)", "gio", "utc",
    "co quan", "unit", "position", "vi tri", "nguoi noi",
    "noi dung", "content", "text", "ghi chu", "note", "stt",
}


def _o_duy_nhat(row: Any) -> list[str]:
    """Văn bản các ô, đã gộp ô bị trộn (python-docx lặp lại cùng một ô)."""
    ra: list[str] = []
    truoc = None
    for cell in row.cells:
        tc = cell._tc
        if tc is truoc:
            continue
        truoc = tc
        ra.append(" ".join(cell.text.split()))
    return ra


def _la_dong_tieu_de(o: list[str]) -> bool:
    if not o:
        return True
    chuan = [bo_dau(x).strip() for x in o]
    return sum(1 for x in chuan if x in _HEADER_TOKENS) >= 2


def doc_docx(duong_dan: str, nhan: str) -> tuple[list[Luot], list[str]]:
    from docx import Document

    loi: list[str] = []
    try:
        doc = Document(duong_dan)
    except Exception as e:  # noqa: BLE001
        return [], [f"{nhan}: không mở được ({type(e).__name__})"]

    luot: list[Luot] = []
    phan_doan: str | None = None
    for bang in doc.tables:
        for row in bang.rows:
            o = _o_duy_nhat(row)
            if not any(o):
                continue
            if len(o) == 1:
                # dòng trộn toàn hàng: tiêu đề bản chép hoặc mốc tần số
                nd = o[0]
                if re.search(r"\b1[12]\d(?:\.\d+)?\b", nd) and len(nd) <= 40:
                    phan_doan = chuan_hoa_thoai(bo_dau(nd).upper())
                continue
            if _la_dong_tieu_de(o):
                continue
            if len(o) >= 3:
                raw_gio, raw_ai, raw_nd = o[0], o[1], o[2]
            else:
                raw_gio, raw_ai, raw_nd = "", o[0], o[1]
            if not raw_nd.strip():
                continue
            luot.append(
                Luot(
                    gio=doc_gio(raw_gio),
                    nguoi_noi=phan_loai_nguoi_noi(raw_ai),
                    noi_dung=chuan_hoa_thoai(raw_nd),
                    tep=nhan,
                    phan_doan=phan_doan,
                    gio_co_giay=gio_co_giay(raw_gio),
                )
            )

    if not luot:
        luot.extend(_doc_doan_van(doc, nhan))
    if not luot:
        loi.append(f"{nhan}: không tìm thấy lượt thoại nào")
    return luot, loi


_RE_TIEN_TO_NGUOI_NOI = re.compile(r"^([A-Z][A-Z0-9 /]{1,14})\s*[:\-]\s*(.+)$")


def _doc_doan_van(doc: Any, nhan: str) -> list[Luot]:
    """Bản chép dạng đoạn văn: dòng giờ đứng riêng, rồi các lượt thoại."""
    luot: list[Luot] = []
    gio: str | None = None
    # PHẢI khởi tạo TRƯỚC vòng lặp: bản chép nào có lượt thoại đứng trước dòng
    # giờ đầu tiên thì nhánh dưới đọc biến chưa gán và nổ `NameError`.
    gio_giay = False
    for p in doc.paragraphs:
        t = " ".join(p.text.split())
        if not t:
            continue
        g = doc_gio(t)
        if g:
            gio = g
            gio_giay = gio_co_giay(t)
            continue
        m = _RE_TIEN_TO_NGUOI_NOI.match(t.upper())
        if m:
            luot.append(
                Luot(gio, phan_loai_nguoi_noi(m.group(1)),
                     chuan_hoa_thoai(m.group(2)), nhan, gio_co_giay=gio_giay)
            )
        else:
            luot.append(Luot(gio, NguoiNoi("", "khong_ro"), chuan_hoa_thoai(t),
                             nhan, gio_co_giay=gio_giay))
    return luot


# ---------------------------------------------------------------------------
# Đọc .pdf
# ---------------------------------------------------------------------------


def doc_pdf(duong_dan: str, nhan: str) -> tuple[list[Luot], list[str]]:
    try:
        import pdfplumber
    except ImportError:
        return [], [f"{nhan}: thiếu pdfplumber"]

    luot: list[Luot] = []
    try:
        with pdfplumber.open(duong_dan) as pdf:
            for trang in pdf.pages:
                for bang in trang.extract_tables() or []:
                    for hang in bang:
                        o = [" ".join((x or "").split()) for x in hang]
                        o = [x for x in o if x != ""]
                        if len(o) < 2 or _la_dong_tieu_de(o):
                            continue
                        if len(o) >= 3:
                            raw_gio, raw_ai, raw_nd = o[0], o[1], o[2]
                        else:
                            raw_gio, raw_ai, raw_nd = "", o[0], o[1]
                        luot.append(
                            Luot(
                                gio=doc_gio(raw_gio),
                                nguoi_noi=phan_loai_nguoi_noi(raw_ai),
                                noi_dung=chuan_hoa_thoai(raw_nd),
                                tep=nhan,
                                gio_co_giay=gio_co_giay(raw_gio),
                            )
                        )
    except Exception as e:  # noqa: BLE001
        return [], [f"{nhan}: lỗi đọc PDF ({type(e).__name__})"]
    if not luot:
        return [], [f"{nhan}: PDF không có bảng nhận dạng được"]
    return luot, []


# ---------------------------------------------------------------------------
# Nhãn nguồn — hàng rào bảo mật thứ hai
# ---------------------------------------------------------------------------

_RE_NGOAC = re.compile(r"\([^)]*\)")


def lam_sach_nhan(goc: str, ten: str) -> str:
    """Nhãn nguồn: <thư mục hồ sơ>/<tên tệp>, đã bỏ mọi cụm trong ngoặc.

    Cụm trong ngoặc ở tên tệp thường là tên người chép ("(Thắng TCTS)"), nên
    bỏ hết — thông tin định vị hồ sơ vẫn còn nguyên ở phần còn lại.
    """
    phan = [p for p in goc.replace("\\", "/").split("/") if p not in (".", "")]
    ho_so = "/".join(phan[:2]) if phan else ""
    nhan = f"{ho_so}/{ten}" if ho_so else ten
    nhan = _RE_NGOAC.sub("", nhan)
    return " ".join(nhan.split())


# ---------------------------------------------------------------------------
# Quét nguồn
# ---------------------------------------------------------------------------


def quet(goc: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Trả về [(đường_dẫn, đuôi, nhãn)] và danh sách tệp CHƯA đọc được."""
    ung_vien: list[tuple[str, str, str]] = []
    chua_doc: list[str] = []
    for thu_muc, _d, ten_list in os.walk(goc):
        for ten in ten_list:
            if ten.startswith("~$"):
                continue
            duoi = os.path.splitext(ten)[1].lower()
            if duoi not in DUOI_HO_TRO and duoi not in DUOI_CHUA_DOC_DUOC:
                continue
            tc = _ten_chuan(ten)
            if not any(k in tc for k in TU_KHOA_TEN):
                continue
            nhan = lam_sach_nhan(os.path.relpath(thu_muc, goc), ten)
            if duoi in DUOI_CHUA_DOC_DUOC:
                chua_doc.append(nhan)
                continue
            ung_vien.append((os.path.join(thu_muc, ten), duoi, nhan))
    ung_vien.sort(key=lambda x: x[2])
    return ung_vien, sorted(set(chua_doc))


def doc_het(ung_vien: list[tuple[str, str, str]]) -> tuple[list[Luot], list[str]]:
    luot: list[Luot] = []
    loi: list[str] = []
    for dd, duoi, nhan in ung_vien:
        them, canh_bao = doc_docx(dd, nhan) if duoi == ".docx" else doc_pdf(dd, nhan)
        luot.extend(them)
        loi.extend(canh_bao)
    return luot, loi


# ---------------------------------------------------------------------------
# Phân loại huấn lệnh / đọc lại
# ---------------------------------------------------------------------------

_TU_BO_QUA = frozenset(
    "THE A AN TO AND OR OF ON AT IS ARE FOR YOUR YOU WE I THAT THIS IT".split()
)


def _tu_chinh(s: str) -> set[str]:
    return {t for t in s.split() if t not in _TU_BO_QUA and len(t) > 1}


def trung_khop(a: str, b: str) -> float:
    """Tỉ lệ từ của `b` (lượt sau) nằm trong `a` (lượt trước)."""
    ta, tb = _tu_chinh(a), _tu_chinh(b)
    if not tb:
        return 0.0
    return len(ta & tb) / len(tb)


#: Lượt của tổ bay có bấy nhiêu phần từ trùng với huấn lệnh ngay trước thì coi
#: là câu đọc lại. 0,5 chọn theo phân bố đo được, không phải số tròn tiện tay.
NGUONG_DOC_LAI = 0.5


def gan_loai(luot: list[Luot]) -> list[dict[str, Any]]:
    """Gắn `loai` cho từng lượt: huan_lenh / doc_lai / bao_cao."""
    ra: list[dict[str, Any]] = []
    huan_lenh_truoc: str | None = None
    tep_truoc: str | None = None
    for lt in luot:
        if lt.tep != tep_truoc:
            huan_lenh_truoc, tep_truoc = None, lt.tep
        if lt.nguoi_noi.vai_tro == "kiem_soat":
            loai = "huan_lenh"
            huan_lenh_truoc = lt.noi_dung
        elif lt.nguoi_noi.vai_tro == "to_bay":
            if huan_lenh_truoc and trung_khop(huan_lenh_truoc, lt.noi_dung) >= NGUONG_DOC_LAI:
                loai = "doc_lai"
            else:
                loai = "bao_cao"
        else:
            loai = "khong_ro"
        ra.append(
            {
                "gio": lt.gio,
                "nguoi_noi": lt.nguoi_noi.ma,
                "vai_tro": lt.nguoi_noi.vai_tro,
                "loai": loai,
                "noi_dung": lt.noi_dung,
                "nguon": lt.tep,
                "phan_doan": lt.phan_doan,
            }
        )
    return ra


# ---------------------------------------------------------------------------
# Sân bay / ngày suy từ nhãn nguồn
# ---------------------------------------------------------------------------

_SAN_BAY_TU_NHAN: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:VVDN|DN|DAN|DANANG|DA NANG)\b"), "VVDN"),
    (re.compile(r"\b(?:VVTS|TSN|TAN SON NHAT)\b"), "VVTS"),
    (re.compile(r"\b(?:VVNB|NB|NOI BAI)\b"), "VVNB"),
    (re.compile(r"\b(?:VVCR|CR|CAM RANH)\b"), "VVCR"),
    (re.compile(r"\b(?:VVPK|PLK|PK|PLEIKU)\b"), "VVPK"),
    (re.compile(r"\b(?:VVCL|CL|CLA|CHU LAI)\b"), "VVCL"),
    (re.compile(r"\b(?:VVDH|DH|DOH|DONG HOI)\b"), "VVDH"),
    (re.compile(r"\b(?:VVPC|PC|PHU CAT)\b"), "VVPC"),
    (re.compile(r"\b(?:VVVH|VINH)\b"), "VVVH"),
    (re.compile(r"\b(?:VVCI|CBI|CAT BI)\b"), "VVCI"),
    (re.compile(r"\b(?:VVTH|TUH|TUY HOA)\b"), "VVTH"),
    (re.compile(r"\b(?:VVCS|CON SON)\b"), "VVCS"),
    (re.compile(r"\b(?:VVRG|RACH GIA|RG)\b"), "VVRG"),
    (re.compile(r"\bACC HCM\b"), "ACC HCM"),
    (re.compile(r"\bACC HN\b"), "ACC HN"),
)


def suy_san_bay(nhan: str) -> str | None:
    t = chuan_hoa_thoai(bo_dau(nhan).upper())
    for rx, ma in _SAN_BAY_TU_NHAN:
        if rx.search(t):
            return ma
    return None


def suy_nam(nhan: str) -> int | None:
    m = re.match(r"^(\d{4})", nhan.strip())
    if m and 2000 <= int(m.group(1)) <= 2100:
        return int(m.group(1))
    m = re.search(r"\b(20\d{2})\b", nhan)
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# Họ huấn lệnh
# ---------------------------------------------------------------------------
#
# Danh mục này được PHÁT HIỆN từ chính tập dữ liệu (đếm n-gram trên 1.739 lượt
# của kiểm soát viên rồi gom nhóm), không chép từ sách thoại. Thứ tự có ý nghĩa:
# họ đặc trưng hơn đứng trước, mỗi lượt thoại chỉ được tính vào họ ĐẦU TIÊN khớp
# ở mỗi nhóm chức năng, nhưng một lượt có thể thuộc nhiều nhóm (thoại thật hay
# ghép 2-3 huấn lệnh trong một lượt phát).

_RWY = r"(?:RWY|RUNWAY)\s*\d{2}[LRC]?"
_DUONG_LAN = r"[A-Z]\d{0,2}"

HO_HUAN_LENH: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    # --- đã có trong lớp NLU -------------------------------------------------
    ("ALT", "Mực bay / độ cao", re.compile(
        r"\b(?:DESCEND|DESCENT|CLIMB|MAINTAIN)\b(?!\s+(?:OWN|VISUAL|RUNWAY))"
        r"|\bFL\s?\d{2,3}\b|\b\d{3,5}\s?(?:FT|FEET)\b")),
    ("HDG", "Hướng bay", re.compile(
        r"\b(?:TURN\s+(?:LEFT|RIGHT)|FLY\s+HEADING|HEADING)\b")),
    ("SPD", "Tốc độ", re.compile(
        r"\b(?:REDUCE|INCREASE|MAINTAIN|ADJUST)?\s*SPEED\b|\b\d{3}\s?(?:KT|KTS|KNOTS)\b")),
    ("DCT", "Bay thẳng tới điểm", re.compile(r"\bDIRECT(?:\s+TO)?\b|\bRECLEAR(?:ED)?\s+DIRECT\b")),
    ("VS", "Tốc độ lên/xuống", re.compile(
        r"\bRATE\s+OF\s+(?:CLIMB|DESCENT|DESCEND)\b|\bEXPEDITE\b"
        r"|\b\d{3,5}\s*(?:FPM|FEET\s+PER\s+MINUTE)\b")),
    ("COM", "Chuyển tần số / liên lạc", re.compile(
        r"\b(?:CONTACT|MONITOR)\b|\bFREQUENCY\s+1[12]\d")),
    # --- CHƯA có: tại sân, mặt đất ------------------------------------------
    ("CANCEL_TAKEOFF", "Huỷ huấn lệnh cất cánh", re.compile(
        r"\b(?:CANCEL|HOLD)\s+TAKE\s?-?OFF\b|\bSTOP\s+IMMEDIATELY\b")),
    ("CLEARED_TAKEOFF", "Huấn lệnh cất cánh", re.compile(
        rf"(?<!CANCEL )\bCLEAR(?:ED)?\s+(?:FOR\s+)?TAKE\s?-?OFF\b"
        rf"|\bCLEAR(?:ED)?\s+{_RWY}\s+FOR\s+TAKE")),
    ("CLEARED_LAND", "Huấn lệnh hạ cánh", re.compile(
        r"\bCLEAR(?:ED)?\s+(?:TO\s+)?LAND\b")),
    ("LINE_UP", "Vào vị trí chờ trên đường CHC", re.compile(
        r"\bLINE\s?-?\s?UP\b|\bLINEUP\b")),
    ("BACKTRACK", "Chạy ngược đường CHC", re.compile(r"\bBACK\s?-?TRACK\b")),
    ("TAXI", "Lăn", re.compile(
        rf"\bTAXI\b|\bCONTINUE\s+TAXI\b|\bVIA\s+{_DUONG_LAN}\s+(?:AND|TAXIWAY)\b")),
    ("HOLD_SHORT", "Chờ tại vị trí / chờ ngoài đường CHC", re.compile(
        r"\bHOLD\s+SHORT\b|\bHOLD\s+POS+I?TION\b|\bHOLDING\s+POINT\b|\bHOLD\s+AT\b")),
    ("VACATE", "Thoát ly đường CHC", re.compile(r"\bVACATE\b")),
    ("CROSS_RWY", "Cắt qua đường CHC", re.compile(
        rf"\bCROSS\s+(?:{_RWY}|TO\b|AND\b)|\bCROSSING\s+{_RWY}")),
    ("START_UP", "Nổ máy / đẩy lùi", re.compile(
        r"\bSTART\s?-?UP\b|\bPUSH\s?-?BACK\b|\bPUSH\s+AND\s+START\b")),
    ("STAND_ASSIGN", "Chỉ định vị trí đỗ", re.compile(
        r"\bSTAND\s+(?:NUMBER\s+)?\d+[A-Z]?\b|\bPARKING\s+STAND\b"
        r"|\bFOLLOW\s+(?:THE\s+)?FOLLOW\s?ME\b")),
    # --- CHƯA có: tiếp cận ---------------------------------------------------
    ("CONTINUE_APPROACH", "Tiếp tục tiếp cận", re.compile(
        r"\bCONTINUE\s+APP(?:ROACH|R)?\b")),
    ("CLEARED_APPROACH", "Huấn lệnh tiếp cận", re.compile(
        r"\bCLEAR(?:ED)?\s+(?:FOR\s+)?(?:THE\s+)?"
        r"(?:ILS|RNP|VOR|NDB|VISUAL|RNAV)[A-Z]?\s*(?:Z|W|X|Y)?\s*APP")),
    ("GO_AROUND", "Bay lại", re.compile(r"\bGO\s?-?AROUND\b|\bGOING\s+AROUND\b")),
    ("HOLDING_PATTERN", "Vòng chờ", re.compile(
        r"\bHOLDING\s+(?:PAT+E?RN|PARTTERN)\b|\bJOIN\s+(?:THE\s+)?HOLDING\b"
        r"|\bENTER\s+(?:THE\s+)?HOLD\b")),
    ("SEQUENCE", "Thứ tự tiếp cận / tiếp theo", re.compile(
        r"\b(?:YOU\s+(?:ARE|RE)|YOU\s+ARE)\s+NUMBER\s+\d\b|\bNUMBER\s+\d\s+(?:FOR|TO)\b"
        r"|\bFOLLOW\s+(?:THE\s+)?(?:PRECEDING|COMPANY|TRAFFIC)\b")),
    ("SID_STAR", "Bám phương thức SID/STAR", re.compile(
        r"\bFOLLOW\s+(?:SID|STAR|[A-Z]{4,5}\s?\d[A-Z])\b|\bVIA\s+STAR\b"
        r"|\bDESCEND\s+VIA\b|\bCLIMB\s+VIA\b|\bCANCEL\s+SID\b")),
    # --- CHƯA có: quản lý liên lạc / giám sát --------------------------------
    ("SQUAWK", "Mã máy phát đáp", re.compile(r"\bSQUAWK\b|\bSQU\s?\d{4}\b")),
    ("REPORT", "Yêu cầu báo cáo", re.compile(r"\bREPORT\b")),
    # TÁCH LÀM HAI, 29/12/2026. Bản đầu gộp cả "stand by" lẫn "radio check" vào
    # một họ rồi ánh xạ sang `SYSTEM_DEGRADED` (đơn giá 25 s). Đo trên thoại
    # thật: **79/126 lượt (63 %) là "stand by" TRẦN** — ở TWR tới 78 %, GCU 86 %.
    # "Stand by" là câu hoãn lại thường gặp nhất trong thoại không-địa, không
    # phải suy giảm hệ thống; gộp vào làm tải ACC phình gấp hơn hai lần.
    ("STANDBY", "Chờ / hoãn lại (không phải sự cố)", re.compile(
        r"\bSTAND\s?BY\b")),
    ("RADIO_DEGRADED", "Liên lạc suy giảm / phải nhắc lại", re.compile(
        r"\bSAY\s+AGAIN\b|\bRADIO\s+CHECK\b|\bHOW\s+DO\s+YOU\s+READ\b"
        r"|\bUNREADABLE\b|\bBROKEN\b|\bREADING\s+YOU\b|\bNOT\s+RECEIV\w+\b")),
    ("WEATHER", "Thông báo khí tượng / QNH", re.compile(
        r"\bWIND\s+\d{3}\b|\bQNH\s?\d{3,4}\b|\bVIS\s?\d|\bCAVOK\b|\bDEW\b|\bTEMP\b")),
    ("TRAFFIC_INFO", "Thông báo hoạt động bay", re.compile(
        r"\bTRAFFIC\b|\bDUE\s+(?:TO\s+)?(?:TRAFFIC|TERRAIN|WEATHER|SEPARATION)\b")),
    ("ATC_CLEARANCE", "Huấn lệnh đường dài (ATC clearance)", re.compile(
        r"\bATC\s+CLEAR(?:ED|ANCE)?\b|\bCLEAR(?:ED)?\s+TO\s+[A-Z]{3,4}\s+(?:AIRPORT|VIA)\b")),
    ("CONFIRM", "Yêu cầu xác nhận", re.compile(r"\bCONFIRM\b|\bVERIFY\s+YOUR\b")),
    ("APPROVED", "Chấp thuận đề nghị", re.compile(
        r"\bAPPROVED?\b|\bREQUEST\s+APPROVED\b|\bUNABLE\b")),
    ("EXPECT", "Thông báo dự kiến", re.compile(r"\bEXPECT\b")),
    ("ACKNOWLEDGE", "Tiếp thu / xác nhận ngắn", re.compile(
        r"\b(?:ROGER|AFFIRM(?:ATIVE)?|NEGATIVE|COPIED|THAT\s+(?:IS\s+)?CORRECT"
        r"|GO\s+AHEAD|WILCO)\b")),
)

#: Họ đã có bộ phân tích trong `WebATM/nlu/patterns.py` tại thời điểm trích.
HO_DA_CO_NLU: frozenset[str] = frozenset({"ALT", "HDG", "SPD", "DCT", "VS", "COM"})

# ---------------------------------------------------------------------------
# Cầu nối sang mã tác vụ ATWI
# ---------------------------------------------------------------------------
#
# `WebATM/server/atwi_analyzer.py:299` nhận diện tác vụ bằng regex trên VĂN BẢN
# LỆNH ENGINE. Sáu tác vụ vì thế luôn ra 0: engine không có khái niệm tần số,
# thời tiết, hiệp đồng quân sự, suy giảm hệ thống, và `TAXI` của engine là công
# tắc bool toàn cục của plugin AREA chứ không phải huấn lệnh lăn. Riêng
# `CROSS_SECTOR_COORD` thì KHÔNG CÓ MẶT trong `window_counts` (dòng 377).
#
# Đo trên `atwi_positions.json`: 56/88 vị trí trực khai `CROSS_SECTOR_COORD`,
# 56 khai `HANDOFF_COORD`, 57 khai `WEATHER_DEVIATION`, 56 khai `MILITARY_COORD`,
# 56 khai `SYSTEM_DEGRADED`, 5 khai `AIRPORT_SURFACE_FEEDBACK` — tất cả đang góp
# ~0 vào chỉ số.
#
# Bảng dưới là cầu nối THOẠI THẬT -> mã tác vụ ATWI. Nguồn đếm là bản chép ghi
# âm chứ không phải lệnh engine, nên nó cấp được đúng sáu tác vụ engine mù.
# `None` = họ thoại không ứng tác vụ ATWI nào (xã giao, tiếp thu, xác nhận).
MA_ATWI: dict[str, str | None] = {
    # --- sáu tác vụ engine KHÔNG cấp được -----------------------------------
    "COM": "HANDOFF_COORD",
    "WEATHER": "WEATHER_DEVIATION",
    # "stand by" KHÔNG ứng tác vụ nào: đó là câu hoãn lại, phần việc kéo theo đã
    # nằm trong chính huấn lệnh phát sau đó. Chỉ dấu hiệu LIÊN LẠC SUY GIẢM mới
    # ứng `SYSTEM_DEGRADED` — xem chú thích ở `HO_HUAN_LENH`.
    "STANDBY": None,
    "RADIO_DEGRADED": "SYSTEM_DEGRADED",
    "TAXI": "AIRPORT_SURFACE_FEEDBACK",
    "HOLD_SHORT": "AIRPORT_SURFACE_FEEDBACK",
    "VACATE": "AIRPORT_SURFACE_FEEDBACK",
    "START_UP": "AIRPORT_SURFACE_FEEDBACK",
    "STAND_ASSIGN": "AIRPORT_SURFACE_FEEDBACK",
    "CROSS_RWY": "AIRPORT_SURFACE_FEEDBACK",
    "BACKTRACK": "AIRPORT_SURFACE_FEEDBACK",
    # --- tác vụ engine đã cấp được, giữ để đối chiếu chéo -------------------
    "HDG": "VECTOR_OR_DIRECT",
    "DCT": "VECTOR_OR_DIRECT",
    "SID_STAR": "VECTOR_OR_DIRECT",
    "ATC_CLEARANCE": "VECTOR_OR_DIRECT",
    "ALT": "ALTITUDE_CHANGE",
    "VS": "ALTITUDE_CHANGE",
    "SPD": "SPEED_CONTROL",
    "CLEARED_TAKEOFF": "RUNWAY_SEQUENCE",
    "CLEARED_LAND": "RUNWAY_SEQUENCE",
    "LINE_UP": "RUNWAY_SEQUENCE",
    "CANCEL_TAKEOFF": "RUNWAY_SEQUENCE",
    "CONTINUE_APPROACH": "RUNWAY_SEQUENCE",
    "CLEARED_APPROACH": "RUNWAY_SEQUENCE",
    "GO_AROUND": "RUNWAY_SEQUENCE",
    "HOLDING_PATTERN": "RUNWAY_SEQUENCE",
    "SEQUENCE": "RUNWAY_SEQUENCE",
    "TRAFFIC_INFO": "CONFLICT_CHECK",
    "SQUAWK": "SURV_SCAN",
    "REPORT": "TRAFFIC_COUNT_MONITOR",
    "EXPECT": "TRAFFIC_COUNT_MONITOR",
    # --- không ứng tác vụ nào -----------------------------------------------
    "CONFIRM": None,
    "APPROVED": None,
    "ACKNOWLEDGE": None,
}

# ---------------------------------------------------------------------------
# Hiệp đồng — CHỈ ĐẾM, KHÔNG LƯU VĂN BẢN
# ---------------------------------------------------------------------------
#
# Hiệp đồng giữa các cơ sở / phân khu diễn ra bằng TIẾNG VIỆT qua hotline, và
# đó đúng là chỗ tên người xuất hiện. Đợt trích đầu loại sạch 1.393 dòng tiếng
# Việt rồi báo đó là thành tích bảo mật — thực ra đã vứt luôn bằng chứng DUY
# NHẤT cho `CROSS_SECTOR_COORD` và `MILITARY_COORD`.
#
# Cách gỡ: ATWI nhân `baseEffortSec` với SỐ LẦN, nó không cần văn bản. Nên ở
# đây chỉ phân loại rồi đếm; tuyệt đối không đưa nguyên văn dòng tiếng Việt vào
# kho mã hay vào tệp kết quả. Một con số thì không rò rỉ được tên ai.
#
# Khớp trên `bo_dau(noi_dung)` (chữ thường, bỏ dấu) nên bản chép có dấu hay
# không đều nhận được.
# CẢNH BÁO VỀ `bo_dau`: hàm này đưa đ -> d, nên MỌI từ "đồng/động/đóng" đều
# thành `dong`. Bản nháp đầu dùng `\bdong\b` cho "dông" (mây dông) và ĐO ĐƯỢC
# 85/97 dòng khớp là "hiệp đồng / hoạt động / đồng ý" — tức tác vụ thời tiết bị
# thổi lên gấp tám lần. Đừng đặt lại token trần nào trùng dạng bỏ dấu với từ
# thông dụng; luôn kèm từ định tính ("may dong", "o dong").
HO_HIEP_DONG: tuple[tuple[str, str, str | None, re.Pattern[str]], ...] = (
    ("HD_QUAN_SU", "Hiệp đồng quân sự / vùng hạn chế", "MILITARY_COORD", re.compile(
        r"quan su|bay quan|khu (?:cam|nguy hiem|han che)|vung (?:cam|han che)"
        r"|truong bay|su doan|trung doan|\bsan bay quan\b"
        r"|\bmi\s?-?\s?(?:8|17|171|172)\b|\bsu\s?-?\s?(?:22|27|30)\b|\byak\b"
        r"|\bl\s?-?39\b|\bkhong quan\b|\btrc\b")),
    ("HD_SUY_GIAM", "Sự cố thiết bị / suy giảm hệ thống", "SYSTEM_DEGRADED", re.compile(
        r"mat (?:song|lien lac|tin hieu|radar|dien)|hong (?:may|thiet bi)"
        r"|\bsu co\b|khong (?:bat duoc|lien lac duoc|hien thi)|\bnhieu song\b"
        r"|\bmay ghi am\b|\bloi thiet bi\b|\bmat muc tieu\b")),
    ("HD_THOI_TIET", "Hiệp đồng / thông báo thời tiết", "WEATHER_DEVIATION", re.compile(
        r"thoi tiet|\bmay (?:dong|vu tich|o dong)\b|\bo dong\b|\bmua (?:to|lon|rao)\b"
        r"|gio (?:giat|manh)|tam nhin|\bvong tranh\b|tranh (?:may|thoi tiet)"
        r"|\bgio dut\b|\bbang gia\b")),
    ("HD_MUC_BAY", "Xin / cho mực bay qua ranh giới", "CROSS_SECTOR_COORD", re.compile(
        r"xin (?:muc|do cao|fl|qua|cat)|cho (?:muc|fl)\b|thoa thuan"
        r"|\bmuc bay\b|\bchuyen muc\b|\bqua ranh\b|\bdiem chuyen giao\b")),
    ("HD_THU_TU", "Điều phối thứ tự / giãn cách liên phân khu", "CROSS_SECTOR_COORD",
     re.compile(
        r"\bthu tu\b|so (?:mot|hai|ba) vao|\bcho no truoc\b|\bnhuong\b|\bxep sau\b"
        r"|\buu tien\b|\bgian cach\b|\bkeo gian\b")),
    ("HD_CHUYEN_GIAO", "Chuyển giao kiểm soát", "HANDOFF_COORD", re.compile(
        r"chuyen giao|ban giao|nhan (?:cua|tu) (?:acc|app|twr|dai)|\btha cho\b"
        r"|\bnhan lien lac\b|\bchuyen cho\b")),
    # --- ba họ dưới đây LỘ RA TỪ CHÍNH DỮ LIỆU, không có trong dự kiến ban đầu
    # Họ này định nghĩa bằng ĐỐI TƯỢNG/PHƯƠNG TIỆN trên khu bay, KHÔNG bằng từ
    # xưng hô. Bản nháp có `\bdai chi huy\b` và ăn 77 dòng — nhưng "đài chỉ huy"
    # chính là đài TWR, nó cho biết AI đang nói chứ không cho biết có tác vụ mặt
    # đất nào; đúng kiểu sai như `dong` ở trên.
    ("HD_MAT_DAT", "Hiệp đồng mặt đất (xe dẫn / signalman / bảo trì khu bay)",
     "AIRPORT_SURFACE_FEEDBACK", re.compile(
        r"follow\s?-?me|\bsignal\s?man\b|\bxe dan\b|\bxe thang\b|\bxe keo\b"
        r"|\bbao tri\b|\bkiem tra duong\b|\bquet duong\b|\bvat ngoai lai\b"
        r"|\bxe cuu hoa\b|\bduoi chim\b|\bcat co\b|\bthi cong\b")),
    ("HD_TRUC_PHU", "Hiệp đồng trực chính / trực phụ trong kíp", None, re.compile(
        r"\btruc phu\b|\btruc chinh\b|\bdai pho\b|\bkip truc\b|\bgiao ca\b"
        r"|\bdoi ca\b|\bthay ca\b")),
    ("HD_CO_QUAN", "Hiệp đồng cơ quan ngoài (cảng vụ / TKCN / an ninh)", None,
     re.compile(
        r"\bcang vu\b|\btkcn\b|\btim kiem cuu nan\b|\ban ninh\b|\bhai quan\b"
        r"|\bkhi tuong\b|\bthong bao tin tuc\b|\bnotam\b|\bhang khong\b.{0,12}\bvu\b")),
)

#: Thứ tự ưu tiên khi một dòng khớp nhiều họ: quân sự / suy giảm đứng trước, vì
#: chúng đặc trưng hơn và `baseEffortSec` cao hơn — xếp nhầm xuống nhóm chung sẽ
#: tính THIẾU tải. (Tuple trên đã sắp đúng thứ tự này.)
HIEP_DONG_UU_TIEN: tuple[str, ...] = tuple(ma for ma, _t, _a, _r in HO_HIEP_DONG)

#: Khung mẫu văn bản của chính bản báo cáo, KHÔNG phải lượt thoại. Đếm chúng vào
#: mẫu số sẽ làm tỷ lệ "xếp được họ" thấp giả tạo.
_RE_KHUNG_BAO_CAO = re.compile(
    r"cong hoa xa hoi|doc lap - tu do|trich luc ghi am|noi dung cuoc|"
    r"tong cong ty quan ly bay|^- (?:tieng anh|so hieu|kiem tra|khong ro)|"
    r"^- (?:thoi gian|dia diem|nguoi)|bien ban|^kinh gui|^nguoi (?:lap|chep)"
)


def la_khung_bao_cao(noi_dung: str) -> bool:
    """Dòng là khung mẫu của bản báo cáo chứ không phải lượt thoại."""
    return bool(_RE_KHUNG_BAO_CAO.search(bo_dau(noi_dung)))


def xep_ho_hiep_dong(noi_dung: str) -> list[str]:
    """Phân loại một dòng hiệp đồng tiếng Việt.

    Trả về DANH SÁCH MÃ HỌ, không bao giờ trả lại văn bản. Đây là ranh giới bảo
    mật: mọi thứ đi ra khỏi hàm này đều là mã cố định trong `HO_HIEP_DONG`.
    """
    tho = bo_dau(noi_dung)
    return [ma for ma, _ten, _atwi, rx in HO_HIEP_DONG if rx.search(tho)]


_RE_SO_HIEU_TRONG_CAU = re.compile(r"\b[A-Z]{2,5}\d{1,4}[A-Z]?\b")


def _bo_so_hieu(s: str) -> str:
    return " ".join(_RE_SO_HIEU_TRONG_CAU.sub(" ", s).split())


def xep_ho(noi_dung: str) -> list[str]:
    return [ma for ma, _ten, rx in HO_HUAN_LENH if rx.search(noi_dung)]


def thong_ke(giu: list[dict[str, Any]]) -> dict[str, Any]:
    """Đếm tần suất từng họ huấn lệnh trên các lượt của KIỂM SOÁT VIÊN."""
    hl = [b for b in giu if b["loai"] == "huan_lenh"]
    dem: dict[str, int] = {ma: 0 for ma, _t, _r in HO_HUAN_LENH}
    vi_du: dict[str, list[dict[str, str]]] = {ma: [] for ma, _t, _r in HO_HUAN_LENH}
    da_thay: dict[str, set[str]] = {ma: set() for ma, _t, _r in HO_HUAN_LENH}
    chua_phu: list[dict[str, str]] = []

    for b in hl:
        hos = xep_ho(b["noi_dung"])
        if not hos:
            chua_phu.append(b)
            continue
        for ma in hos:
            dem[ma] += 1
            khung = _bo_so_hieu(b["noi_dung"])
            if len(vi_du[ma]) < 6 and khung not in da_thay[ma] and 8 <= len(khung) <= 110:
                da_thay[ma].add(khung)
                vi_du[ma].append({"nguyen_van": b["noi_dung"], "nguon": b["nguon"]})

    tong = len(hl) or 1
    ho_ra = []
    for ma, ten, _rx in HO_HUAN_LENH:
        ho_ra.append(
            {
                "ma": ma,
                "ten": ten,
                "so_lan": dem[ma],
                "ty_le_tren_huan_lenh": round(100.0 * dem[ma] / tong, 2),
                "da_co_trong_nlu": ma in HO_DA_CO_NLU,
                "ma_atwi": MA_ATWI.get(ma),
                "mau_cau": vi_du[ma],
            }
        )
    ho_ra.sort(key=lambda x: -x["so_lan"])

    cum_chua_phu: Counter[str] = Counter()
    for b in chua_phu:
        t = _bo_so_hieu(b["noi_dung"]).split()
        if len(t) >= 2:
            cum_chua_phu[" ".join(t[:2])] += 1

    return {
        "so_luot_huan_lenh": len(hl),
        "ho": ho_ra,
        "chua_phu": {
            "so_luot": len(chua_phu),
            "ty_le_tren_huan_lenh": round(100.0 * len(chua_phu) / tong, 2),
            "cum_mo_dau_hay_gap": dict(cum_chua_phu.most_common(25)),
        },
    }


#: Nhãn người nói chỉ cho biết "là kiểm soát viên" mà KHÔNG cho biết bàn trực
#: nào. Bản chép hay ghi "KSV", "Kiểm soát viên nữ" — 273/1.746 lượt rơi vào đây.
_VI_TRI_KHONG_RO_BAN: frozenset[str] = frozenset({"ATC", "", "KHONG_RO"})


def vi_tri_chu_dao(ban_ghi: list[dict[str, Any]]) -> dict[str, str]:
    """Vị trí trực chủ đạo của từng tệp.

    Ưu tiên vị trí CỤ THỂ (TWR/APP/GCU/ACC/DEL); chỉ khi cả tệp không có vị trí
    cụ thể nào mới trả về nhãn chung ("ATC"). Dùng để phân giải những lượt chỉ
    ghi "KSV": một bản chép của đài Đà Nẵng mà có cả dòng "TWR" thì những dòng
    "KSV" trong đó gần như chắc chắn cũng là TWR.
    """
    cu_the: dict[str, Counter[str]] = {}
    chung: dict[str, Counter[str]] = {}
    for b in ban_ghi:
        if b["vai_tro"] != "kiem_soat" or not b["nguoi_noi"]:
            continue
        kho = chung if b["nguoi_noi"] in _VI_TRI_KHONG_RO_BAN else cu_the
        kho.setdefault(b["nguon"], Counter())[b["nguoi_noi"]] += 1
    ra: dict[str, str] = {}
    for tep in set(cu_the) | set(chung):
        c = cu_the.get(tep) or chung.get(tep)
        if c:
            ra[tep] = c.most_common(1)[0][0]
    return ra


def vi_tri_cua_luot(b: dict[str, Any], chu_dao: dict[str, str]) -> str:
    """Vị trí trực của một lượt phát, đã phân giải nhãn chung theo tệp."""
    vt = b["nguoi_noi"] or ""
    if vt in _VI_TRI_KHONG_RO_BAN:
        return chu_dao.get(b["nguon"], vt or "KHONG_RO")
    return vt


def thong_ke_hiep_dong(
    ban_ghi: list[dict[str, Any]], chu_dao: dict[str, str] | None = None
) -> dict[str, Any]:
    """Đếm các lượt HIỆP ĐỒNG tiếng Việt — chạy TRƯỚC hàng rào lọc tiếng Việt.

    Trả về CHỈ CON SỐ. Không có trường nào chứa nguyên văn, không có `mau_cau`.
    Đây là lý do hàm nhận `ban_ghi` (chưa lọc) chứ không nhận `giu`: dòng hiệp
    đồng theo định nghĩa là dòng sẽ bị loại khỏi kho mã.

    Hai phép quy về vị trí, giữ cả hai vì chúng trả lời hai câu khác nhau:

    * `theo_vi_tri_kiem_soat` — CHẶT: chỉ tính dòng do chính kiểm soát viên tại
      vị trí đó phát. Đo được 52/207 lượt, tức bỏ sót 3/4. Đây là CẬN DƯỚI.
    * `theo_vi_tri_quy_theo_tep` — tính cả dòng do đầu bên kia phát, quy về vị
      trí trực CHỦ ĐẠO của tệp đó. Căn cứ: hiệp đồng là việc HAI CHIỀU — hotline
      réo thì kiểm soát viên tại chỗ vẫn phải nghe và trả lời, đó là tải thật.
      Đây là phép dùng cho bảng suất ATWI; nó là ước lượng, không phải phép đo
      trực tiếp, nên tên trường nói rõ "quy theo tệp".
    """
    dem_vi_tri: dict[str, Counter[str]] = {}
    dem_theo_tep: dict[str, Counter[str]] = {}
    dem_doi_tac: Counter[str] = Counter()
    dem_ho: Counter[str] = Counter()
    luot_hd_vi_tri: Counter[str] = Counter()
    luot_hd_theo_tep: Counter[str] = Counter()
    tong_dong_viet = 0
    dong_khung_bao_cao = 0
    dong_viet_xep_duoc = 0

    if chu_dao is None:
        chu_dao = vi_tri_chu_dao(ban_ghi)

    for b in ban_ghi:
        nd = b["noi_dung"]
        if not nd or not la_tieng_viet(nd):
            continue
        if la_khung_bao_cao(nd):
            dong_khung_bao_cao += 1
            continue
        tong_dong_viet += 1
        hos = xep_ho_hiep_dong(nd)
        if not hos:
            continue
        dong_viet_xep_duoc += 1
        for ma in hos:
            dem_ho[ma] += 1
        if b["vai_tro"] == "kiem_soat":
            vt = vi_tri_cua_luot(b, chu_dao)
            dem_vi_tri.setdefault(vt, Counter())
            luot_hd_vi_tri[vt] += 1
            for ma in hos:
                dem_vi_tri[vt][ma] += 1
        else:
            for ma in hos:
                dem_doi_tac[ma] += 1
        vt_tep = chu_dao.get(b["nguon"])
        if vt_tep:
            dem_theo_tep.setdefault(vt_tep, Counter())
            luot_hd_theo_tep[vt_tep] += 1
            for ma in hos:
                dem_theo_tep[vt_tep][ma] += 1

    ho_ra = [
        {
            "ma": ma,
            "ten": ten,
            "ma_atwi": atwi,
            "so_lan": dem_ho.get(ma, 0),
        }
        for ma, ten, atwi, _rx in HO_HIEP_DONG
    ]
    ho_ra.sort(key=lambda x: -x["so_lan"])

    return {
        "ghi_chu_bao_mat": (
            "Chỉ lưu SỐ LẦN. Không lưu nguyên văn dòng tiếng Việt, vì hiệp đồng"
            " nội bộ là nơi tên người xuất hiện. ATWI chỉ cần số lần để nhân với"
            " baseEffortSec nên không cần văn bản."
        ),
        "so_dong_tieng_viet": tong_dong_viet,
        "so_dong_khung_bao_cao_da_loai": dong_khung_bao_cao,
        "so_dong_xep_duoc_ho": dong_viet_xep_duoc,
        "ty_le_xep_duoc": round(100.0 * dong_viet_xep_duoc / (tong_dong_viet or 1), 2),
        "ho_chua_co_ma_atwi": sorted(
            {ma for ma, _t, atwi, _r in HO_HIEP_DONG if atwi is None}
        ),
        "ho": ho_ra,
        "theo_vi_tri_kiem_soat": {
            vt: {"so_luot": luot_hd_vi_tri[vt], "theo_ho": dict(c.most_common())}
            for vt, c in sorted(dem_vi_tri.items(), key=lambda kv: -luot_hd_vi_tri[kv[0]])
        },
        "theo_vi_tri_quy_theo_tep": {
            vt: {"so_luot": luot_hd_theo_tep[vt], "theo_ho": dict(c.most_common())}
            for vt, c in sorted(
                dem_theo_tep.items(), key=lambda kv: -luot_hd_theo_tep[kv[0]]
            )
        },
        "doi_tac_khong_quy_duoc_vi_tri": dict(dem_doi_tac.most_common()),
    }


#: Vị trí trực được quy về bốn loại hình mà `atwi_positions.json` thực sự phân
#: biệt. DEL/ATIS/FIC/ATC gộp vào nhóm riêng vì chúng không có vị trí tương ứng
#: trong bộ 88 vị trí (ATC = người nói không ghi rõ vị trí).
LOAI_VI_TRI: dict[str, str] = {
    "TWR": "TWR", "APP": "APP", "GCU": "GCU", "ACC": "ACC",
    "DEL": "DEL", "ATIS": "KHAC", "FIC": "KHAC", "ATC": "KHONG_RO_VI_TRI",
}


def bang_atwi_theo_vi_tri(
    giu: list[dict[str, Any]],
    hd: dict[str, Any],
    chu_dao: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Suất tác vụ ATWI đo được theo từng loại vị trí trực.

    Đây là thứ `atwi_analyzer` thiếu. Bộ phân tích đã biết `aircraft_count` mỗi
    cửa sổ; cái nó KHÔNG biết là mỗi tàu bay thì một vị trí phải làm bao nhiêu
    lần hiệp đồng / huấn lệnh mặt đất / xử lý thời tiết. Bảng này cấp đúng tỷ số
    đó, đo từ thoại thật.

    Mẫu số `so_tau_bay`: số hiệu tàu bay PHÂN BIỆT xuất hiện trong các tệp mà vị
    trí ấy có phát. Tệp có nhiều vị trí cùng làm việc nên mẫu số này là CẬN
    TRÊN — suất tính ra là CẬN DƯỚI. Đã ghi rõ trong trường `han_che`.
    """
    if chu_dao is None:
        chu_dao = vi_tri_chu_dao(giu)

    # tệp mà mỗi loại vị trí có mặt + số tàu bay phân biệt trong từng tệp
    tep_cua_loai: dict[str, set[str]] = {}
    luot_cua_loai: Counter[str] = Counter()
    tau_bay_theo_tep: dict[str, set[str]] = {}
    for b in giu:
        if b["vai_tro"] == "to_bay" and _RE_SO_HIEU.fullmatch(b["nguoi_noi"] or ""):
            tau_bay_theo_tep.setdefault(b["nguon"], set()).add(b["nguoi_noi"])
        if b["vai_tro"] != "kiem_soat" or b["loai"] != "huan_lenh":
            continue
        loai = LOAI_VI_TRI.get(vi_tri_cua_luot(b, chu_dao), "KHAC")
        tep_cua_loai.setdefault(loai, set()).add(b["nguon"])
        luot_cua_loai[loai] += 1

    # đếm tác vụ ATWI từ huấn lệnh tiếng Anh, theo loại vị trí
    dem: dict[str, Counter[str]] = {}
    for b in giu:
        if b["vai_tro"] != "kiem_soat" or b["loai"] != "huan_lenh":
            continue
        loai = LOAI_VI_TRI.get(vi_tri_cua_luot(b, chu_dao), "KHAC")
        dem.setdefault(loai, Counter())
        for ho in xep_ho(b["noi_dung"]):
            ma_atwi = MA_ATWI.get(ho)
            if ma_atwi:
                dem[loai][ma_atwi] += 1

    # cộng thêm tác vụ từ hiệp đồng tiếng Việt (chỉ có số lần).
    # Ba họ `HD_MAT_DAT`/`HD_TRUC_PHU`/`HD_CO_QUAN` lộ ra từ chính dữ liệu; hai
    # họ sau KHÔNG có mã ATWI nào ứng được nên gom riêng vào
    # `ngoai_bo_ma_atwi` thay vì ép vào một mã gần đúng.
    hd_atwi: dict[str, Counter[str]] = {}
    hd_ngoai: dict[str, Counter[str]] = {}
    atwi_cua_ho_hd = {ma: atwi for ma, _t, atwi, _r in HO_HIEP_DONG}
    # Dùng phép quy THEO TỆP (phủ cả 207 lượt) chứ không dùng phép chặt (chỉ 52
    # lượt). Phép chặt vẫn nằm trong `hiep_dong.theo_vi_tri_kiem_soat` để đối
    # chiếu — xem giải thích ở `thong_ke_hiep_dong`.
    for vt, goi in hd["theo_vi_tri_quy_theo_tep"].items():
        loai = LOAI_VI_TRI.get(vt, "KHAC")
        hd_atwi.setdefault(loai, Counter())
        hd_ngoai.setdefault(loai, Counter())
        for ho, n in goi["theo_ho"].items():
            ma_atwi = atwi_cua_ho_hd[ho]
            if ma_atwi is None:
                hd_ngoai[loai][ho] += n
            else:
                hd_atwi[loai][ma_atwi] += n

    ra: dict[str, Any] = {}
    for loai in sorted(set(dem) | set(hd_atwi), key=lambda k: -luot_cua_loai[k]):
        teps = tep_cua_loai.get(loai, set())
        so_tau_bay = len({cs for t in teps for cs in tau_bay_theo_tep.get(t, set())})
        tac_vu: dict[str, Any] = {}
        for ma_atwi in sorted(set(dem.get(loai, {})) | set(hd_atwi.get(loai, {}))):
            tu_hl = dem.get(loai, Counter()).get(ma_atwi, 0)
            tu_hd = hd_atwi.get(loai, Counter()).get(ma_atwi, 0)
            tac_vu[ma_atwi] = {
                "tu_huan_lenh_tieng_anh": tu_hl,
                "tu_hiep_dong_tieng_viet": tu_hd,
                "so_lan": tu_hl + tu_hd,
                "tren_1_tau_bay": round((tu_hl + tu_hd) / (so_tau_bay or 1), 3),
            }
        ra[loai] = {
            "so_luot_phat_cua_ksv": luot_cua_loai[loai],
            "so_tep": len(teps),
            "so_tau_bay": so_tau_bay,
            "tac_vu": tac_vu,
            "ngoai_bo_ma_atwi": dict(hd_ngoai.get(loai, Counter()).most_common()),
        }
    # Một lượt thoại khớp nhiều họ thì được cộng vào TẤT CẢ các mã tương ứng.
    # Đó không hẳn sai — ATWI tính đơn giá theo TÁC VỤ chứ không theo lượt phát,
    # và "CLEARED TO LAND RWY 25, WIND 270/10" đúng là vừa quyết định thứ tự vừa
    # chuyển tin khí tượng. Nhưng hệ quả phải nói ra bằng số, vì tổng đơn giá
    # (18 + 20 = 38 s) lớn hơn nhiều thời lượng thật của một lượt phát (~6 s).
    dem_so_ma: Counter[int] = Counter()
    cap_ma: Counter[str] = Counter()
    luot_co_ma = 0
    tong_lan_tac_vu = 0
    hl = [b for b in giu
          if b["vai_tro"] == "kiem_soat" and b["loai"] == "huan_lenh"]
    for b in hl:
        mas = sorted({MA_ATWI[h] for h in xep_ho(b["noi_dung"]) if MA_ATWI.get(h)})
        dem_so_ma[len(mas)] += 1
        if mas:
            luot_co_ma += 1
            tong_lan_tac_vu += len(mas)
        for i, x in enumerate(mas):
            for y in mas[i + 1:]:
                cap_ma[f"{x} + {y}"] += 1

    return {
        "cach_dung": (
            "`tren_1_tau_bay` nhân với `aircraft_count` của mỗi cửa sổ trong"
            " atwi_analyzer sẽ ra số lần tác vụ ước lượng cho cửa sổ đó, dùng cho"
            " các mã mà lệnh engine không sinh ra được."
        ),
        "mot_luot_tinh_nhieu_ma": {
            "y_nghia": (
                "Một lượt thoại khớp nhiều họ thì cộng vào TẤT CẢ mã tương ứng."
                " Đơn giá ATWI tính theo TÁC VỤ chứ không theo lượt phát nên điều"
                " này không hẳn sai, nhưng nó phóng đại tổng số lần — chia cho"
                " `he_so_phong_dai` nếu muốn con số theo LƯỢT PHÁT."
            ),
            "so_luot_theo_so_ma": {str(k): dem_so_ma[k] for k in sorted(dem_so_ma)},
            "so_luot_tu_2_ma_tro_len": sum(v for k, v in dem_so_ma.items() if k >= 2),
            "ty_le_tu_2_ma_tro_len": round(
                100.0 * sum(v for k, v in dem_so_ma.items() if k >= 2)
                / (len(hl) or 1), 1
            ),
            "he_so_phong_dai": round(tong_lan_tac_vu / (luot_co_ma or 1), 2),
            "cap_ma_hay_di_cung": dict(cap_ma.most_common(10)),
        },
        "moc_doi_phuong_phap": {
            "canh_bao": (
                "ĐÂY LÀ MỐC ĐỔI PHƯƠNG PHÁP ĐO. Trước mốc này, sáu mã"
                " HANDOFF_COORD / CROSS_SECTOR_COORD / WEATHER_DEVIATION /"
                " MILITARY_COORD / SYSTEM_DEGRADED / AIRPORT_SURFACE_FEEDBACK"
                " luôn đếm 0 vì atwi_analyzer chỉ soi văn bản lệnh engine. Mọi"
                " con số ATWI tính SAU khi đấu nguồn này vào KHÔNG so sánh trực"
                " tiếp được với số công bố trước đó — tải sẽ tăng vì phép đo rộng"
                " ra, không phải vì công việc nặng lên."
            ),
            "so_sanh_voi": (
                "Báo cáo ATWI tháng 11/2026 đã công bố kèm ghi chú '27/33 nhóm"
                " tác vụ PLC chưa có mã — con số là CẬN DƯỚI'. Đặt hai bảng cạnh"
                " nhau mà không nói mốc này là sẽ kết luận sai."
            ),
            "chua_dau_vao_analyzer": True,
        },
        "han_che": [
            "Hồ sơ sự cố KHÔNG phải mẫu ngẫu nhiên của khai thác bình thường:"
            " chúng được chọn vì có bất thường, nên SYSTEM_DEGRADED và"
            " WEATHER_DEVIATION nhiều khả năng cao hơn ngày thường.",
            "Mẫu số `so_tau_bay` đếm trên toàn tệp chứ không tách theo vị trí"
            " (bản chép không ghi tổ bay đang nói với vị trí nào), nên là cận"
            " trên; `tren_1_tau_bay` do đó là cận dưới.",
            "Cột `tu_hiep_dong_tieng_viet` quy theo VỊ TRÍ CHỦ ĐẠO của tệp, vì"
            " phần lớn lượt hiệp đồng do đầu bên kia phát nên không quy trực"
            " tiếp được. Đây là ước lượng; con số quy chặt nằm ở"
            " `hiep_dong.theo_vi_tri_kiem_soat` để đối chiếu.",
            "Lượt chỉ ghi \"KSV\" (không nói rõ bàn trực) được phân giải theo vị"
            " trí cụ thể chủ đạo của chính tệp đó; tệp nào không có vị trí cụ thể"
            " nào thì mới nằm lại ở KHONG_RO_VI_TRI.",
            "Bản chép chỉ có giờ phát, không có thời lượng mỗi lượt, nên KHÔNG"
            " hiệu chỉnh được `baseEffortSec` — những đơn giá đó vẫn là giả định.",
            "CROSS_SECTOR_COORD hiện KHÔNG có khoá trong `window_counts` của"
            " atwi_analyzer (dòng 377): có suất rồi vẫn phải thêm khoá thì mới"
            " tính vào.",
        ],
        "theo_loai_vi_tri": ra,
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--nguon", required=True, help="Thư mục hồ sơ nguồn")
    ap.add_argument("--ra", required=True, help="Tệp JSON kết quả")
    ap.add_argument("--dump", default=None, help="Ghi toàn bộ lượt thoại (NGOÀI kho mã)")
    a = ap.parse_args(argv)

    ung_vien, chua_doc = quet(a.nguon)
    print(f"ứng viên đọc được: {len(ung_vien)}  |  .doc chưa đọc được: {len(chua_doc)}")
    luot, loi = doc_het(ung_vien)
    print(f"tổng lượt thoại thô: {len(luot)}  |  cảnh báo: {len(loi)}")

    ban_ghi = gan_loai(luot)

    # Tính một lần trên TOÀN BỘ bản ghi rồi dùng chung cho cả hai nửa, để nửa
    # tiếng Anh và nửa hiệp đồng không phân giải "KSV" ra hai vị trí khác nhau.
    chu_dao = vi_tri_chu_dao(ban_ghi)

    # Hiệp đồng phải đếm TRƯỚC hàng rào lọc, vì chính những dòng sắp bị loại mới
    # là dòng hiệp đồng. Hàm này chỉ trả về con số, không trả văn bản.
    hd = thong_ke_hiep_dong(ban_ghi, chu_dao)

    # --- hai hàng rào bảo mật: bỏ tiếng Việt, bỏ ký tự lạ ------------------
    giu: list[dict[str, Any]] = []
    bo_tieng_viet = 0
    bo_ky_tu = 0
    for b in ban_ghi:
        nd = b["noi_dung"]
        if not nd:
            continue
        if la_tieng_viet(nd):
            bo_tieng_viet += 1
            continue
        if not chi_ky_tu_thoai(nd):
            bo_ky_tu += 1
            continue
        b["san_bay"] = suy_san_bay(b["nguon"])
        b["nam"] = suy_nam(b["nguon"])
        giu.append(b)
    print(
        f"giữ lại: {len(giu)}  |  loại vì tiếng Việt: {bo_tieng_viet}"
        f"  |  loại vì ký tự ngoài bảng thoại: {bo_ky_tu}"
    )

    if a.dump:
        with open(a.dump, "w", encoding="utf-8") as f:
            json.dump(giu, f, ensure_ascii=False, indent=1)
        print("đã ghi dump:", a.dump)

    tk = thong_ke(giu)
    print(f"lượt của kiểm soát viên: {tk['so_luot_huan_lenh']}")
    print(f"chưa xếp được họ nào: {tk['chua_phu']['so_luot']}"
          f" ({tk['chua_phu']['ty_le_tren_huan_lenh']}%)")
    for h in tk["ho"]:
        if h["so_lan"]:
            co = "có" if h["da_co_trong_nlu"] else "THIẾU"
            print(f"  {h['so_lan']:5d}  {h['ma']:<18} [{co}] {h['ten']}")

    print(f"\ndòng tiếng Việt: {hd['so_dong_tieng_viet']}"
          f"  |  xếp được họ hiệp đồng: {hd['so_dong_xep_duoc_ho']}"
          f" ({hd['ty_le_xep_duoc']}%)")
    for h in hd["ho"]:
        if h["so_lan"]:
            atwi = h["ma_atwi"] or "(chưa có mã ATWI)"
            print(f"  {h['so_lan']:5d}  {h['ma']:<16} -> {atwi:<24} {h['ten']}")

    bang = bang_atwi_theo_vi_tri(giu, hd, chu_dao)
    print("\nsuất tác vụ ATWI theo loại vị trí trực (số lần / tàu bay):")
    for loai, g in bang["theo_loai_vi_tri"].items():
        print(f"  {loai}  —  {g['so_luot_phat_cua_ksv']} lượt phát,"
              f" {g['so_tep']} tệp, {g['so_tau_bay']} tàu bay")
        for ma_atwi, v in sorted(g["tac_vu"].items(), key=lambda kv: -kv[1]["so_lan"]):
            print(f"      {ma_atwi:<26} {v['so_lan']:5d}"
                  f"   {v['tren_1_tau_bay']:>7.3f}/tàu bay")

    ket_qua = {
        "mo_ta": (
            "Tập huấn lệnh THẬT trích từ các bản chép ghi âm thoại vô tuyến trong"
            " hồ sơ điều tra sự cố. Mẫu câu NGUYÊN VĂN chỉ lấy từ thoại vô tuyến"
            " tiếng Anh. Phần hiệp đồng nội bộ (tiếng Việt, qua hotline) chỉ được"
            " ĐẾM theo họ — không lưu một dòng nguyên văn nào, vì đó là nơi tên"
            " người xuất hiện. Không chứa kết luận điều tra."
            " `atwi_theo_vi_tri` là suất tác vụ ATWI đo được theo loại vị trí"
            " trực, dùng cho các mã mà lệnh engine không sinh ra được."
        ),
        "sinh_boi": "tools/trich_huan_lenh_thuc_te.py",
        "khao_sat": {
            "so_tep_doc_duoc": len(ung_vien),
            "so_tep_co_luot_thoai": len({b["nguon"] for b in giu}),
            "so_tep_chua_doc_duoc": len(chua_doc),
            "tep_chua_doc_duoc": chua_doc,
            "canh_bao": loi,
            "so_luot_tho": len(luot),
            "so_luot_giu": len(giu),
            "loai_bo": {
                "tieng_viet": bo_tieng_viet,
                "ky_tu_ngoai_bang_thoai": bo_ky_tu,
            },
        },
        "phan_bo": {
            "theo_vai_tro": dict(Counter(b["vai_tro"] for b in giu).most_common()),
            "theo_loai": dict(Counter(b["loai"] for b in giu).most_common()),
            "theo_vi_tri_kiem_soat": dict(
                Counter(
                    b["nguoi_noi"] for b in giu if b["vai_tro"] == "kiem_soat"
                ).most_common()
            ),
            "theo_san_bay": dict(
                Counter(b["san_bay"] for b in giu if b["san_bay"]).most_common()
            ),
            "theo_nam": dict(
                sorted(Counter(b["nam"] for b in giu if b["nam"]).items())
            ),
        },
        "ho_huan_lenh": tk["ho"],
        "chua_phu": tk["chua_phu"],
        "hiep_dong": hd,
        "atwi_theo_vi_tri": bang,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(ket_qua, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("đã ghi:", a.ra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
