#!/usr/bin/env python3
# -*- coding: utf-8 -*-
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
    for i, rx in enumerate(_RE_GIO):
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
            o = [x for x in o]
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
    for p in doc.paragraphs:
        t = " ".join(p.text.split())
        if not t:
            continue
        g = doc_gio(t)
        if g:
            gio = g
            continue
        m = _RE_TIEN_TO_NGUOI_NOI.match(t.upper())
        if m:
            luot.append(
                Luot(gio, phan_loai_nguoi_noi(m.group(1)), chuan_hoa_thoai(m.group(2)), nhan)
            )
        else:
            luot.append(Luot(gio, NguoiNoi("", "khong_ro"), chuan_hoa_thoai(t), nhan))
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
        l, e = doc_docx(dd, nhan) if duoi == ".docx" else doc_pdf(dd, nhan)
        luot.extend(l)
        loi.extend(e)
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
    ("STANDBY", "Chờ / nhắc lại / kiểm tra liên lạc", re.compile(
        r"\bSTAND\s?BY\b|\bSAY\s+AGAIN\b|\bRADIO\s+CHECK\b|\bHOW\s+DO\s+YOU\s+READ\b")),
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

    ket_qua = {
        "mo_ta": (
            "Tập huấn lệnh THẬT trích từ các bản chép ghi âm thoại vô tuyến trong"
            " hồ sơ điều tra sự cố. Chỉ gồm mẫu câu thoại tiếng Anh và thống kê"
            " tần suất; mọi dòng tiếng Việt (hiệp đồng nội bộ, lời dẫn báo cáo)"
            " đã bị loại bỏ cùng với tên người. Không chứa kết luận điều tra."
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
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(ket_qua, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("đã ghi:", a.ra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
