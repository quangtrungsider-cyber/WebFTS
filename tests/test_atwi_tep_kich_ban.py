"""Khoa hai ban sua cua duong danh gia ATWI tu "Tep kich ban".

1. Bo phan tich cu phap phai doc duoc CA BA dang lenh ma engine chap nhan, va
   phai tra ra waypoint theo TOA DO chu khong chi theo ten da `DEFWPT`.
2. He so boi canh phai tinh theo MUC DO 0-3 (dac ta v2.1), khong phai nhi phan.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_tep_kich_ban.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from WebATM.server.atwi_scenario import (  # noqa: E402
    chuan_hoa_muc, danh_gia_tep_kich_ban, doc_kich_ban, dung_quy_dao,
    he_so_dia_phuong_hoa, tach_lenh,
)

HE_SO = {"weatherCoeff": 0.18, "militaryCoeff": 0.22, "airportCoeff": 0.14,
         "degradedCoeff": 0.30, "complexityCoeff": 0.12}

MO_HINH = {"id": "m", "name": "thu", "atcoOnPosition": 1,
           "availableSecondsPerAtcoPerHour": 3600, "coefficients": HE_SO,
           "thresholds": {"normalMax": 60, "watchMax": 75, "highMax": 85},
           "metadata": {"version": "1", "status": "draft", "approvedForKpi": False}}

TAC_VU = [{"id": "t1", "code": "SURV_SCAN", "name": "Quet", "category": "surv",
           "baseEffortSec": 10.0},
          {"id": "t2", "code": "TRAFFIC_COUNT_MONITOR", "name": "Dem",
           "category": "surv", "baseEffortSec": 5.0},
          {"id": "t3", "code": "VECTOR_OR_DIRECT", "name": "Dan dat",
           "category": "ctl", "baseEffortSec": 8.0},
          {"id": "t4", "code": "HANDOFF_COORD", "name": "Chuyen giao",
           "category": "coord", "baseEffortSec": 12.0},
          {"id": "t5", "code": "RUNWAY_SEQUENCE", "name": "Thu tu CHC",
           "category": "ctl", "baseEffortSec": 15.0}]


# ------------------------------------------------------------ 1. cu phap
@pytest.mark.parametrize("dong,ten,dau", [
    ("CRE HVN1,A321,21.3,103.0,350,0,0", "CRE", "HVN1"),
    ("HVN1 ADDWPT 21.385503,103.004831,1661,139", "ADDWPT", "HVN1"),
    ("ADDWPT HVN1 21.385503,103.004831 1661 139", "ADDWPT", "HVN1"),
    ("ADDWPT HVN1,DOXIG,12000,250", "ADDWPT", "HVN1"),
    ("HVN1 LNAV ON", "LNAV", "HVN1"),
    ("HVN1 SPD 147", "SPD", "HVN1"),
    ("DTMULT 1", "DTMULT", "1"),
])
def test_tach_lenh_ba_dang(dong, ten, dau):
    t, args = tach_lenh(dong)
    assert t == ten
    assert args[0] == dau


def test_addwpt_theo_toa_do_khong_bi_bo():
    """Bo cu chi tra waypoint da `DEFWPT`; dang toa do bi bo SACH."""
    scn = "\n".join([
        "00:00:00.000># HVN1 ARR VVDB 35 | thu",
        "00:00:00.000>CRE HVN1,A321,21.215000,104.038056,279.6,12500,257",
        "00:00:01.000>HVN1 ADDWPT 21.302222,103.476667,12500,257",
        "00:00:01.000>HVN1 ADDWPT 21.385503,103.004831,1661,139",
        "00:00:01.000>HVN1 LNAV ON",
    ])
    kb = doc_kich_ban(scn)
    assert len(kb["aircraft"]["HVN1"]["waypoints"]) == 2
    assert kb["aircraft"]["HVN1"]["waypoints"][1]["lat"] == pytest.approx(21.385503)
    traj = dung_quy_dao(kb)["HVN1"]
    assert len(traj) == 3, "quy dao phai co ca hai waypoint, khong chi diem xuat hien"
    assert traj[-1][0] > traj[0][0], "tau phai ton tai mot khoang thoi gian"


def test_addwpt_dang_tien_to_cach_bang_dau_cach():
    scn = "\n".join([
        "00:00:00.000>CRE HVN2,A321,21.2,104.0,280,12000,250",
        "00:00:01.000>ADDWPT HVN2 21.3,103.5 12000 250",
    ])
    kb = doc_kich_ban(scn)
    assert len(kb["aircraft"]["HVN2"]["waypoints"]) == 1
    assert kb["aircraft"]["HVN2"]["waypoints"][0]["lon"] == pytest.approx(103.5)


def test_defwpt_van_con_dung():
    scn = "\n".join([
        "00:00:00.000>DEFWPT TEST1,21.3,103.5",
        "00:00:00.000>CRE HVN3,A321,21.2,104.0,280,12000,250",
        "00:00:01.000>ADDWPT HVN3,TEST1,12000,250",
    ])
    kb = doc_kich_ban(scn)
    assert kb["waypoints"]["TEST1"] == (21.3, 103.5)
    assert len(dung_quy_dao(kb)["HVN3"]) == 2


def test_tau_hien_dien_qua_NHIEU_cua_so():
    """Hau qua that cua loi cu: tau chi duoc dem trong DUNG MOT cua so."""
    scn = "\n".join([
        "00:00:00.000># HVN4 ARR VVDB 35 | thu",
        "00:00:00.000>CRE HVN4,A321,21.215000,104.038056,279.6,12500,250",
        "00:00:01.000>HVN4 ADDWPT 21.385503,103.004831,1661,139",
    ])
    r = danh_gia_tep_kich_ban(scn, MO_HINH, TAC_VU, [], "VVDB",
                              window_duration_sec=300.0, moc_goc_s=0.0)
    co_tau = [w for w in r["timeseries"] if w["activeAircraftCount"] > 0]
    assert len(co_tau) >= 2, "tau bay ~100 NM phai co mat o nhieu hon mot cua so"
    assert r["waypointCount"] == 1


# ------------------------------------------- 2. he so theo MUC DO 0-3
def test_he_so_theo_muc_do_khop_dac_ta_v21():
    """Dong W06 cua dac ta: thoi tiet 3, quan su 3, mat dat 0, suy giam 2."""
    assert he_so_dia_phuong_hoa(
        {"weather": 3, "military": 3, "airportSurface": 0, "degraded": 2},
        HE_SO) == pytest.approx(2.80, abs=0.001)


def test_he_so_nhi_phan_cu_lam_thieu_tai():
    muc = {"weather": 3, "military": 3, "airportSurface": 0, "degraded": 2}
    dung = he_so_dia_phuong_hoa(muc, HE_SO)
    nhi_phan = 1.0 + 0.18 + 0.22 + 0.30          # moi yeu to > 0 chi tinh 1 lan
    assert nhi_phan == pytest.approx(1.70, abs=0.001)
    assert (dung - nhi_phan) / dung == pytest.approx(0.393, abs=0.005)


def test_muc_do_bi_kep_ve_0_3():
    assert he_so_dia_phuong_hoa({"weather": 99}, HE_SO) == pytest.approx(1 + 0.18 * 3)
    assert he_so_dia_phuong_hoa({"weather": -5}, HE_SO) == pytest.approx(1.0)


def test_khong_truyen_muc_thi_bang_0_va_ghi_ro_nguon():
    muc, nguon = chuan_hoa_muc(None)
    assert muc == {"weather": 0, "military": 0, "airportSurface": 0, "degraded": 0}
    assert nguon == "mac_dinh_0"
    muc2, nguon2 = chuan_hoa_muc({"weather": 2})
    assert muc2["weather"] == 2 and nguon2 == "nguoi_dung_nhap"


def test_muc_boi_canh_lam_tang_tai_dung_ty_le():
    scn = "\n".join([
        "00:00:00.000># HVN5 ARR VVDB 35 | thu",
        "00:00:00.000>CRE HVN5,A321,21.215000,104.038056,279.6,12500,250",
        "00:00:01.000>HVN5 ADDWPT 21.385503,103.004831,1661,139",
    ])
    a = danh_gia_tep_kich_ban(scn, MO_HINH, TAC_VU, [], "VVDB", moc_goc_s=0.0)
    b = danh_gia_tep_kich_ban(scn, MO_HINH, TAC_VU, [], "VVDB", moc_goc_s=0.0,
                              muc_boi_canh={"weather": 3})
    assert a["mucBoiCanhNguon"] == "mac_dinh_0"
    assert b["mucBoiCanhNguon"] == "nguoi_dung_nhap"
    # Cung so tac vu, chi khac he so -> tai tang dung ty le he so
    assert b["totalLocalizedLoadSec"] / a["totalLocalizedLoadSec"] == pytest.approx(
        (1 + 0.18 * 3) / 1.0, rel=0.02)


# ------------------------------------------- 3. cua so deu nhau
def test_cua_so_cuoi_khong_bi_cat_ngan():
    """Cat ngan cua so cuoi lam ATWI% vot vo nghia (do duoc 114,6 % o VVDB)."""
    scn = "\n".join([
        "00:00:00.000># HVN6 ARR VVDB 35 | thu",
        "00:00:00.000>CRE HVN6,A321,21.215000,104.038056,279.6,12500,250",
        "00:00:01.000>HVN6 ADDWPT 21.385503,103.004831,1661,139",
    ])
    r = danh_gia_tep_kich_ban(scn, MO_HINH, TAC_VU, [], "VVDB",
                              window_duration_sec=600.0, moc_goc_s=0.0)
    suc = {w["availableCapacitySec"] for w in r["timeseries"]}
    assert len(suc) == 1, "moi cua so phai co cung suc lam viec thi moi so sanh duoc"
    assert r["peakAtwiPercent"] <= 150.0


def test_moc_goc_cho_cua_so_trung_dong_ho():
    scn = "\n".join([
        "07:45:00.000># HVN7 ARR VVDB 35 | thu",
        "07:45:00.000>CRE HVN7,A321,21.215000,104.038056,279.6,12500,250",
        "07:45:01.000>HVN7 ADDWPT 21.385503,103.004831,1661,139",
    ])
    r = danh_gia_tep_kich_ban(scn, MO_HINH, TAC_VU, [], "VVDB",
                              window_duration_sec=3600.0, moc_goc_s=0.0)
    assert r["timeseries"][0]["startTime"] == pytest.approx(7 * 3600.0)
    assert r["timeseries"][0]["timestampLabel"] == "07:00"
