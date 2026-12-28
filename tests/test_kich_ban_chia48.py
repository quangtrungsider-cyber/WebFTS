"""Khoá bất biến của kịch bản TSNLT-25-23-CHIA48 — chia 48 lần chuyến ra hai sân bay.

Bất biến số một: **TỔNG VẪN LÀ 48 LẦN CHUYẾN**, không phải 96. Rất dễ hỏng khi ai
đó sửa bảng phân chia, thêm chuyến, hoặc nhầm kịch bản này với
TSNLT-25-23-48X2 (96 chuyến = 48 TSN + 48 LT chạy song song, là MỘT KỊCH BẢN
KHÁC và phải còn nguyên).

Bộ test này đọc THẲNG tệp `.scn` và hồ sơ luật — không gọi bộ sinh, không chạy mô
phỏng (nhanh, chạy được trong CI). Kiểm chứng đầy đủ 28 mục nằm ở
`FTS Server/scenario/_verify_tsnlt_chia48.py`.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
KB = GOC / "FTS Server" / "scenario"
SCN = KB / "Kich_ban_TSN-LT_NEW" / "TSNLT-25-23-CHIA48.scn"
RULES = KB / "tsnlt_chia48_25_23_rules.json"
KHAO_SAT = KB / "tsnlt_chia48_rules.json"
SCN_96 = KB / "Kich_ban_TSN-LT_NEW" / "TSNLT-25-23-48X2.scn"

TONG = 48
TSN = 33
LT = 15
# Ngưỡng CHC công bố (AIP AD 2 VVTS / vvlt_48chuyen_rules.json > duong_chc)
THR_25R = (10.824856, 106.663176)
THR_23R = (10.7980091, 107.0536339)
RE_CRE = re.compile(r"^\d{2}:\d{2}:\d{2}(?:\.\d+)?>CRE\s+(.+)$", re.IGNORECASE)
RE_LENH = re.compile(
    r"^\d{2}:\d{2}:\d{2}(?:\.\d+)?>(CRE|MOVE|ADDWPT|DEL|DELRTE|LNAV|VNAV|SPD)\s+(\S+)",
    re.IGNORECASE)


def _kc_nm(a, b) -> float:
    """Cự ly xấp xỉ [NM] — đủ để phân biệt hai sân bay cách nhau 20+ NM."""
    dy = (b[0] - a[0]) * 60.0
    dx = (b[1] - a[1]) * 60.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


@pytest.fixture(scope="module")
def scn() -> list[str]:
    if not SCN.exists():
        pytest.skip(f"chưa sinh {SCN.name} — chạy _gen_tsnlt_chia48.py")
    return SCN.read_text(encoding="utf-8").splitlines()


@pytest.fixture(scope="module")
def rules() -> dict:
    if not RULES.exists():
        pytest.skip(f"chưa có {RULES.name} — chạy _build_tsnlt_chia48_rules.py")
    return json.loads(RULES.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def vi_tri(scn) -> dict[str, list[tuple[float, float]]]:
    """ACID -> mọi toạ độ xuất hiện trong .scn (CRE / ADDWPT / MOVE)."""
    ra: dict[str, list[tuple[float, float]]] = {}
    for ln in scn:
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        m = RE_LENH.match(s)
        if not m:
            continue
        verb = m.group(1).upper()
        arg = s.split(">", 1)[1].split(None, 1)[1]
        if verb in ("CRE", "MOVE"):
            p = arg.split(",")
            ra.setdefault(p[0].strip(), []).append((float(p[2]), float(p[3])))
        elif verb == "ADDWPT":
            p = arg.split()
            if len(p) >= 2 and "," in p[1]:
                la, lo = p[1].split(",")
                ra.setdefault(p[0], []).append((float(la), float(lo)))
            else:
                ra.setdefault(p[0], [])
        else:
            ra.setdefault(arg.split(",")[0].split()[0], [])
    return ra


# ----------------------------------------------------------- bất biến số một
def test_scn_dung_48_lan_chuyen(scn):
    """TỔNG = 48. Không 96, không 47, không 49."""
    acid = [RE_CRE.match(ln.strip()).group(1).split(",")[0].strip()
            for ln in scn if RE_CRE.match(ln.strip())]
    assert len(acid) == TONG, f"có {len(acid)} lệnh CRE, phải đúng {TONG}"
    assert len(set(acid)) == TONG, (
        f"{len(acid) - len(set(acid))} callsign bị tạo nhiều lần: "
        f"{sorted(a for a in set(acid) if acid.count(a) > 1)}")


def test_ho_so_luat_dung_48_lan_chuyen(rules):
    pc = rules["phan_chia_48"]
    assert pc["tong_lan_chuyen"] == TONG
    assert len(pc["bang_48"]) == TONG
    assert pc["con_tai_TSN"] + pc["chuyen_sang_LT"] == TONG
    assert len(rules["chuyen_bay_vvts"]) + len(rules["chuyen_bay_vvlt"]) == TONG


def test_chia_dung_33_tsn_va_15_lt(rules, vi_tri):
    """Phân nhánh đo BẰNG HÌNH HỌC từ .scn phải ra đúng 33 / 15."""
    dem = {"VVTS": 0, "VVLT": 0}
    for a, pts in vi_tri.items():
        assert pts, f"{a} không có toạ độ nào trong .scn"
        d_ts = min(_kc_nm(p, THR_25R) for p in pts)
        d_lt = min(_kc_nm(p, THR_23R) for p in pts)
        dem["VVTS" if d_ts < d_lt else "VVLT"] += 1
        assert abs(d_ts - d_lt) > 5.0, (
            f"{a} không phân biệt được sân bay: {d_ts:.1f} / {d_lt:.1f} NM")
    assert dem == {"VVTS": TSN, "VVLT": LT}, dem
    assert dem["VVTS"] == rules["phan_chia_48"]["con_tai_TSN"]
    assert dem["VVLT"] == rules["phan_chia_48"]["chuyen_sang_LT"]


def test_moi_callsign_chi_khai_thac_tai_mot_san(rules):
    """Không còn hậu tố 'T' — mỗi callsign xuất hiện đúng một lần."""
    ts = {c["callsign"] for c in rules["chuyen_bay_vvts"]}
    lt = {c["callsign"] for c in rules["chuyen_bay_vvlt"]}
    assert not (ts & lt), f"callsign trùng hai nhánh: {sorted(ts & lt)}"
    assert not any(a.endswith("T") and a[:-1] in (ts | lt) for a in ts | lt)


# ----------------------------------------- 9 chuyến quy ước PHẢI có can_xac_nhan
def test_9_chuyen_quy_uoc_deu_can_xac_nhan(rules):
    ks = json.loads(KHAO_SAT.read_text(encoding="utf-8"))
    chin = {c["callsign"]
            for c in ks["3_phan_chia_48_chuyen"]["chua_xac_dinh"]["chuyen"]}
    assert len(chin) == 9
    bang = {c["callsign"]: c for c in rules["phan_chia_48"]["bang_48"]}
    for cs in sorted(chin):
        b = bang[cs]
        assert b["can_cu"] == "quy_uoc_nguoi_dung_phuong_an_2", cs
        assert b["can_xac_nhan"] is True, f"{cs} thiếu can_xac_nhan"
        ly_do = b.get("ly_do_can_xac_nhan", "")
        assert "quy ước quốc tịch hãng" in ly_do, cs
        assert "6 bộ kế hoạch bay" in ly_do, cs
    # 39 chuyến còn lại KHÔNG được mang cờ quy ước
    for cs, b in bang.items():
        if cs not in chin:
            assert b["can_cu"] == "du_lieu_that", cs


def test_quy_uoc_9_chuyen_dung_bang_nguoi_dung_duyet(rules):
    bang = {c["callsign"]: c["san_bay_sau_phan_chia"]
            for c in rules["phan_chia_48"]["bang_48"]}
    for cs in ("VJC890", "VJC354", "VJC1144", "BAV170", "BAV254", "PIC6221",
               "BAV1123"):
        assert bang[cs] == "VVTS", f"{cs} phải ở lại TSN theo quy ước"
    for cs in ("TGW306", "QDA6189"):
        assert bang[cs] == "VVLT", f"{cs} phải sang Long Thành theo quy ước"


# ------------------------------------------------- kịch bản 96 chuyến CÒN NGUYÊN
def test_kich_ban_96_chuyen_con_nguyen():
    """TSNLT-25-23-48X2 là kịch bản KHÁC và không được xoá/ghi đè."""
    assert SCN_96.exists(), "kịch bản 96 chuyến đã bị xoá"
    assert SCN_96.resolve() != SCN.resolve()
    acid = {RE_CRE.match(ln.strip()).group(1).split(",")[0].strip()
            for ln in SCN_96.read_text(encoding="utf-8").splitlines()
            if RE_CRE.match(ln.strip())}
    assert len(acid) == 96, f"kịch bản 96 chuyến còn {len(acid)} ACID"
    assert len([a for a in acid if a.endswith("T")]) == 48
    for p in ("tsnlt_48x2_25_23_rules.json", "TSNLT-25-23-48X2.plan.json",
              "_verify_tsnlt_48x2.py", "BaoCao_TSNLT_25_23_48x2.md"):
        assert (KB / p).exists(), f"thiếu {p} của kịch bản 96 chuyến"
