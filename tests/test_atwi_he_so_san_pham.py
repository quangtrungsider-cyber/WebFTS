"""Khoa he so ATWI trong MA SAN PHAM — khong phai cong thuc chep lai.

VI SAO CAN TEP NAY: `tests/test_atwi_dac_ta_v21.py` tu dinh nghia lai cong thuc
ngay trong file test (ham `he_so()`), nen no chi chung minh cong thuc "dung tren
giay" — no KHONG goi bat ky ham nao cua `atwi_analyzer.py`/`atwi_api.py` va vi
the KHONG phat hien duoc rang ma san pham dang dung CO NHI PHAN. Tep nay goi
thang ham san pham nen lan sau co ai sua hong thi test do.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_he_so_san_pham.py -q
"""
from __future__ import annotations

import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from WebATM.server.atwi_analyzer import (  # noqa: E402
    MUC_DO_BOI_CANH_0,
    he_so_dia_phuong_hoa,
    muc_do_boi_canh,
)

# 13 dong mau cua dac ta v2.1, trang `Workload_Model`.
# (id, so_KSVKL, weather, military, airport_surface, degraded, base, loc, atwi%)
MAU = [
    ("W01", 2, 0, 0, 0, 0, 1512, 1512, 21.0),
    ("W02", 3, 2, 0, 3, 1, 2864, 5957, 55.2),
    ("W03", 3, 3, 0, 1, 1, 3556, 7041, 65.2),
    ("W04", 4, 3, 1, 1, 1, 4860, 10692, 74.3),
    ("W05", 3, 0, 3, 0, 1, 3390, 6644, 61.5),
    ("W06", 4, 3, 3, 0, 2, 5336, 14941, 103.8),
    ("W07", 4, 1, 0, 3, 2, 3897, 8573, 59.5),
    ("W08", 2, 1, 1, 0, 1, 3504, 5957, 82.7),
    ("W09", 3, 0, 2, 1, 1, 3010, 5659, 52.4),
    ("W10", 3, 1, 2, 0, 3, 3162, 7968, 73.8),
    ("W11", 3, 1, 0, 3, 1, 3236, 6148, 56.9),
    ("W12", 3, 1, 0, 2, 1, 3236, 5695, 52.7),
    ("W13", 4, 0, 0, 0, 3, 3600, 6840, 47.5),
]
DAC_TA = {"weatherCoeff": 0.18, "militaryCoeff": 0.22,
          "airportCoeff": 0.14, "degradedCoeff": 0.30}
MO_HINH = os.path.join(REPO, "FTS Server", "data", "atwi_models.json")
VI_TRI = os.path.join(REPO, "FTS Server", "data", "atwi_positions.json")


def muc(w, m, a, d):
    return muc_do_boi_canh({"weather": w, "military": m, "airport": a,
                            "degraded": d})


@pytest.mark.parametrize("dong", MAU, ids=[m[0] for m in MAU])
def test_ham_san_pham_khop_dac_ta(dong):
    """Ham THAT trong atwi_analyzer phai khop 13/13 dong mau cua dac ta."""
    _id, _n, w, m, a, d, base, loc, _atwi = dong
    # complexity_factor = 0: dac ta chi co 4 yeu to, khong co so hang do phuc tap
    hs = he_so_dia_phuong_hoa(DAC_TA, muc(w, m, a, d), 0.0)
    assert hs == pytest.approx(loc / base, abs=0.002)


def test_khong_con_nhi_phan_muc_2_phai_gap_doi_muc_1():
    """Bang chung truc tiep rang cho nhi_phan da bi go bo.

    Cach nhi phan cho muc 1 va muc 3 CUNG MOT he so. Neu ai do dua cach do
    quay lai, hai khang dinh duoi day se sai.
    """
    m1 = he_so_dia_phuong_hoa(DAC_TA, muc(1, 0, 0, 0), 0.0)
    m2 = he_so_dia_phuong_hoa(DAC_TA, muc(2, 0, 0, 0), 0.0)
    m3 = he_so_dia_phuong_hoa(DAC_TA, muc(3, 0, 0, 0), 0.0)
    assert m1 == pytest.approx(1.18, abs=1e-9)
    assert m2 == pytest.approx(1.36, abs=1e-9)
    assert m3 == pytest.approx(1.54, abs=1e-9)
    # Phan vuot tren 1,0 phai ty le THANG voi muc do
    assert (m2 - 1.0) == pytest.approx(2 * (m1 - 1.0), abs=1e-9)
    assert (m3 - 1.0) == pytest.approx(3 * (m1 - 1.0), abs=1e-9)


def test_W06_khong_con_bi_thieu_39_phan_tram():
    """W06 la dong lo ra loi nhi phan: dung 2,80 — nhi phan chi 1,70."""
    _id, _n, w, m, a, d, _base, loc, _atwi = MAU[5]
    assert he_so_dia_phuong_hoa(DAC_TA, muc(w, m, a, d), 0.0) == pytest.approx(2.80, abs=0.002)


def test_mac_dinh_moi_muc_do_bang_0():
    """Khong co du lieu boi canh thi he so phai dung bang 1,0 — khong doan.

    Kich ban sinh tu ke hoach bay khong mang thong tin thoi tiet / quan su /
    mat san / suy giam he thong. Dac ta ghi ro muc do la danh gia cua chuyen
    gia, khong suy ra duoc tu vet bay.
    """
    assert all(v == 0 for v in MUC_DO_BOI_CANH_0.values())
    assert he_so_dia_phuong_hoa(DAC_TA, muc_do_boi_canh(None), 0.0) == pytest.approx(1.0)
    assert he_so_dia_phuong_hoa(DAC_TA, muc_do_boi_canh({}), 0.0) == pytest.approx(1.0)


@pytest.mark.parametrize("vao,ra", [
    (-5, 0), (0, 0), (1, 1), (3, 3), (4, 3), (99, 3),
    ("2", 2), (2.4, 2), (2.6, 3), (None, 0), ("rac", 0),
])
def test_kep_muc_do_ve_khoang_0_3(vao, ra):
    assert muc_do_boi_canh({"weather": vao})["weather"] == ra


def test_tep_model_dung_he_so_dac_ta():
    """Tep du lieu phai khop dac ta — vi tep GHI DE mac dinh trong ma."""
    d = json.load(open(MO_HINH, encoding="utf-8"))
    ms = d if isinstance(d, list) else d.get("models", [])
    assert ms, "khong co model nao"
    for m in ms:
        c = m["coefficients"]
        assert c["weatherCoeff"] == pytest.approx(0.18), m["id"]
        assert c["militaryCoeff"] == pytest.approx(0.22), m["id"]
        assert c["airportCoeff"] == pytest.approx(0.14), m["id"]
        assert c["degradedCoeff"] == pytest.approx(0.30), m["id"]
        assert m["thresholds"]["highMax"] == 85, m["id"]


def test_cau_hinh_vi_tri_du_23_san_bay_va_2_acc():
    """Khoa ket qua P1b: thieu mot co so la khong ra duoc ATWI cua co so do.

    DOI SO 21 -> 23 ngay 27/12/2026: nguoi dung chot bien che cho hai co so con
    thieu -- VVLT (Long Thanh) va VVCM (Ca Mau). Dong thoi VVPR (Phan Rang) va
    VVKP (Kep) bi loai vi la san bay QUAN SU, xu ly giong VVVT/VVGL.
    """
    import collections
    ps = json.load(open(VI_TRI, encoding="utf-8"))
    nguoi = collections.Counter()
    for p in ps:
        nguoi[p["icao"]] += int(p.get("atcoCount", 1))
    # ACC: moi phan khu mot cap EC + PLC (nguoi dung chot 26/12/2026)
    assert nguoi["VVHN"] == 8, "ACC Ha Noi: 4 phan khu x 2 = 8 KSVKL"
    assert nguoi["VVHM"] == 14, "ACC Ho Chi Minh: 7 phan khu x 2 = 14 KSVKL"
    # San bay quan su — nguoi dung xac nhan khong danh gia
    for quan_su in ("VVVT", "VVGL", "VVPR", "VVKP"):
        assert quan_su not in nguoi, f"{quan_su} la san bay quan su, phai loai tru"
    # Hai co so bo sung 27/12/2026
    assert nguoi["VVLT"] == 2, "Long Thanh: TWR EC + PLC (TLKT.QLBMN-LT 2.8.2.1)"
    assert nguoi["VVCM"] == 2, "Ca Mau: CTR EC + PLC (TLKT Ca Mau PB04 2.8.2.1)"
    san_bay = {k for k in nguoi if k not in ("VVHN", "VVHM")}
    assert len(san_bay) == 23, f"phai du 23 san bay, dang co {len(san_bay)}"


def test_moi_vi_tri_truc_deu_co_cap_ec_plc():
    """MOI vi tri truc deu co EC va PLC — nguoi dung xac nhan 26/12/2026.

    TRUOC DO test nay khoa `nguoi[icao] == 1` cho 15 co so, tuc khoa dung CAI
    HIEU SAI: quy dinh 24/12 noi "o cac dai KSKL nho thi cong viec cua EC va PLC
    NHU NHAU" — nghia la CA HAI DEU CO, chi lam viec giong nhau — nhung da bi
    doc thanh "mot nguoi lam ca hai" nen dat `atcoCount: 1`.

    Hau qua do duoc: Lien Khuong (46 tau bay ca ngay) chia cho 1 nguoi, con Da
    Nang (263 tau bay) chia cho 5 — nen Lien Khuong xep TREN Da Nang trong bang
    xep hang. Nguoi dung bac bo ket qua do.
    """
    import collections
    ps = json.load(open(VI_TRI, encoding="utf-8"))
    nguoi = collections.Counter()
    hau_to = collections.defaultdict(set)
    for p in ps:
        nguoi[p["icao"]] += int(p.get("atcoCount", 1))
        hau_to[p["icao"]].add(p["id"].rsplit("-", 1)[-1])

    # 13 san le + Van Don: moi co so mot cap EC + PLC = 2 KSVKL.
    #
    # VVCI DA RA KHOI danh sach nay (nguoi dung xac nhan 27/12/2026): Cat Bi la
    # Trung tam tiep can tai san, vung troi gom CA Cat Bi lan Van Don, bien che
    # APP 2 + TWR 2 = 4 KSVKL. Van Don thi NGUOC LAI van la 2 — no chi co MOT vi
    # tri truc TWR, khong co vi tri tiep can rieng.
    for icao in ("VVVH", "VVTX", "VVDH", "VVPB", "VVCA", "VVPC", "VVPK",
                 "VVDL", "VVBM", "VVRG", "VVCS", "VVCT", "VVTH",
                 "VVVD"):
        assert nguoi[icao] == 2, (
            f"{icao} phai co EC + PLC = 2 KSVKL, dang co {nguoi[icao]}")
        assert {"ec", "plc"} <= hau_to[icao], (
            f"{icao} thieu vi tri EC hoac PLC: {sorted(hau_to[icao])}")

    # Cat Bi: APP 2 + TWR 2 = 4, va van du cap EC + PLC o ca hai nhom
    assert nguoi["VVCI"] == 4, (
        f"Cat Bi phai co APP 2 + TWR 2 = 4 KSVKL, dang co {nguoi['VVCI']}")
    assert {"ec", "plc"} <= hau_to["VVCI"]

    # ACC: moi phan khu mot cap EC + PLC
    assert nguoi["VVHN"] == 8, "ACC Ha Noi: 4 phan khu x 2"
    assert nguoi["VVHM"] == 14, "ACC Ho Chi Minh: 7 phan khu x 2"

    # KHONG co co so nao chi co dung 1 KSVKL
    mot = [k for k, v in nguoi.items() if v == 1]
    assert not mot, f"con co so chi co 01 KSVKL, thieu cap EC/PLC: {mot}"
