"""Tai ATWI phai chia theo CHIEU BAY o phan khu TMC/ARR.

    python -m pytest tests/test_atwi_chia_tai_theo_chieu.py -q

Khoa lai cho da sua 30/12/2026 trong `WebATM/server/atwi_analyzer.py`:
`aircraft_count` truoc day tinh MOT LAN moi cua so roi dung chung cho MOI vi
tri truc, nen hai phan khu APP (TMC va ARR) — von mang bo ma tac vu Y HET
NHAU — cho ra hai con so trung khit. Do duoc trong bao cao thang 11/2026 da
trinh Tong giam doc: `pos-vvts-app-arr-ec` va `pos-vvts-app-tmc-ec` deu
50,18 / 223,47; hai vi tri hiep dong deu 21,64 / 64,9.

LUAT PHAN VAI DOC TU HO SO, KHONG SUY TU TEN VI TRI. Mot phien truoc da bia
luat tu ten (`tmc` -> chi luot cat) o commit `f8a4e92` va tinh THIEU MOT NUA
tai cua TMC. Nguon duy nhat:
`FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json`.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parent


def _nap_analyzer():
    """Nap `atwi_analyzer` tu CHINH cay ma cua tep kiem nay.

    Bat buoc ep `sys.path` roi hoan nguyen: pytest trong git worktree dat
    rootdir o cay chinh, nen `import WebATM` tran ra lay ma cua CAY KHAC —
    bai kiem bao DAT ma khong he cham vao ma vua sua. Xem
    `test_atwi_muc_do_0_3.py::_nap_atwi_api`.
    """
    cu_path = list(sys.path)
    cu_mod = dict(sys.modules)
    cu_cwd = os.getcwd()
    try:
        sys.path.insert(0, str(_REPO))
        os.chdir(_REPO)
        from WebATM.server import atwi_analyzer
        assert Path(atwi_analyzer.__file__).resolve().is_relative_to(_REPO), (
            f"nap nham cay ma: {atwi_analyzer.__file__}")
        return atwi_analyzer
    finally:
        sys.path[:] = cu_path
        for k in set(sys.modules) - set(cu_mod):
            sys.modules.pop(k, None)
        os.chdir(cu_cwd)


@pytest.fixture(scope="module")
def az():
    return _nap_analyzer()


@pytest.fixture(scope="module")
def luat(az) -> dict:
    cu = os.getcwd()
    try:
        os.chdir(_REPO)
        return az.nap_luat_tmc_arr()
    finally:
        os.chdir(cu)


@pytest.fixture(scope="module")
def vi_tri() -> list[dict]:
    p = _REPO / "FTS Server" / "data" / "atwi_positions.json"
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------- luat phan vai
def test_ho_so_luat_doc_duoc(luat):
    """Thieu ho so thi ca phep chia nay vo nghia — phai bao ngay, khong im."""
    assert luat, (
        "Khong doc duoc app_tmc_arr_rules_vvts_vvnb.json. Day la NGUON DUY NHAT "
        "cua luat phan vai TMC/ARR; thieu no thi dung suy tu ten vi tri.")
    assert {"VVTS", "VVNB"} <= set(luat), sorted(luat)


def test_TMC_ca_hai_chieu_ARR_chi_luong_den(az, luat):
    """Nguyen van ho so: TMC `luong_di_phan_tram = 100` + luong den vong ngoai;
    ARR `luong = den`."""
    for icao in ("VVTS", "VVNB"):
        tmc = az.chieu_phu_trach(f"{icao}_TMC", luat)
        arr = az.chieu_phu_trach(f"{icao}_ARR", luat)
        assert az.CHIEU_DEN in tmc and az.CHIEU_DI in tmc, \
            f"{icao}_TMC phai phu trach CA HAI chieu, dang: {sorted(tmc)}"
        assert arr == frozenset({az.CHIEU_DEN}), \
            f"{icao}_ARR chi phu trach luong DEN, dang: {sorted(arr)}"
        assert arr != tmc, f"{icao}: ARR va TMC khong duoc giong nhau"


def test_doc_duoc_CA_HAI_luoc_do_dat_ten_phan_khu(az, luat):
    """`VVTS_ARR` (2 doan) va `VVNB_ARR_EC` (3 doan, co vai tro) deu phai doc ra.

    Ban dau tach bang `partition("_")` nen `VVNB_ARR_EC` ra phan khu "ARR_EC",
    khong khop ho so, va CA HAI vi tri EC Noi Bai cung roi ve CA_HAI_CHIEU —
    tai lap dung trieu chung dang phai sua. Hai luoc do deu CO Y, khoa boi
    `tests/test_atwi_phan_khu_app.py`.
    """
    assert az.chieu_phu_trach("VVNB_ARR_EC", luat) == frozenset({az.CHIEU_DEN})
    assert az.chieu_phu_trach("VVTS_ARR", luat) == frozenset({az.CHIEU_DEN})
    assert az.CHIEU_DI in az.chieu_phu_trach("VVNB_TMC_EC", luat)


def test_plc_dung_chung_cua_noi_bai_nhin_ca_hai_luong(az, luat):
    """MANOP Noi Bai PB 04 muc 2.2.1: 01 hiep dong DUNG CHUNG ca TMC lan ARR.

    Nguoi do nhin CA HAI luong, nen `VVNB_APP_PLC` ra `CA_HAI_CHIEU` la DUNG,
    khong phai lot luoi. Dung "chuan hoa" cho giong Tan Son Nhat.
    """
    assert az.chieu_phu_trach("VVNB_APP_PLC", luat) == az.CA_HAI_CHIEU


def test_phan_khu_khong_khai_thi_ca_hai_chieu(az, luat):
    """Mo rong ve phia AN TOAN: khong co luat thi khong cat bot tai ai ca."""
    for pk in (None, "", "VVDN_APP", "VVTS_KHONG_CO_PHAN_KHU", "khong_gach_duoi"):
        assert az.chieu_phu_trach(pk, luat) == az.CA_HAI_CHIEU, pk


def test_khong_suy_tu_ten_vi_tri(az):
    """Ten vi tri chua chu 'tmc'/'arr' KHONG duoc quyet dinh gi khi ho so rong.

    Day la bai chan tai phat commit `f8a4e92` — bia luat tu ten vi tri.
    """
    for pk in ("VVTS_TMC", "VVTS_ARR"):
        assert az.chieu_phu_trach(pk, {}) == az.CA_HAI_CHIEU, (
            f"{pk}: ho so luat RONG ma van ra ket luan -> dang suy tu ten")


# ------------------------------------------------------- suy chieu tung chuyen
def _mau(cs: str, vs_list, alt0: float = 10000.0):
    alt = alt0
    ra = []
    for i, vs in enumerate(vs_list):
        alt += vs / 60.0 * 10.0          # 10 s moi mau
        ra.append({"t": float(i * 10), "callsign": cs,
                   "verticalSpeedFpm": vs, "altitudeFt": alt})
    return ra


def test_chieu_tung_chuyen_phan_biet_len_xuong(az):
    mau = (_mau("DEN1", [-800.0] * 6) + _mau("DI1", [900.0] * 6)
           + _mau("QUA1", [0.0] * 6))
    ra = az.chieu_tung_chuyen(mau)
    assert ra["DEN1"] == az.CHIEU_DEN
    assert ra["DI1"] == az.CHIEU_DI
    assert ra["QUA1"] == az.CHIEU_QUA


def test_duoi_nguong_khong_tinh_la_leo_hay_ha(az):
    """200 ft/ph la nhieu do, khong phai leo/ha. Nguong 300 lay tu
    `--nguong-leo-ha-fpm` cua bo tinh theo vet de hai duong cung quy uoc."""
    ra = az.chieu_tung_chuyen(_mau("BANG", [200.0, -200.0] * 4))
    assert ra["BANG"] == az.CHIEU_QUA
    assert az.NGUONG_LEO_HA_FPM == 300.0


def test_hoa_so_mau_thi_chot_bang_chenh_do_cao(az):
    """Bang nhau so mau leo/ha -> doc chenh lech dau-cuoi, khong tra bua."""
    mau = _mau("X", [-2000.0, 2000.0])          # 1 leo, 1 ha
    mau[-1]["altitudeFt"] = 2000.0              # ket thuc THAP hon nhieu
    mau[0]["altitudeFt"] = 20000.0
    assert az.chieu_tung_chuyen(mau)["X"] == az.CHIEU_DEN


def test_thieu_truong_khong_nga(az):
    """Ban ghi thieu `verticalSpeedFpm`/`altitudeFt` khong duoc lam nga ham."""
    mau = [{"t": 0.0, "callsign": "A"},
           {"t": 10.0, "callsign": "A", "verticalSpeedFpm": None,
            "altitudeFt": "khong phai so"},
           {"t": 20.0, "callsign": None, "verticalSpeedFpm": -900.0}]
    assert az.chieu_tung_chuyen(mau).get("A") in (
        az.CHIEU_QUA, az.CHIEU_DEN, az.CHIEU_DI)


# ------------------------------------------------------- phep tinh tai
def _breakdown(aircraft_count: int, he_so: float):
    """Bang tac vu toi gian: hai ma theo so tau bay + mot ma theo so lenh."""
    return [
        {"taskCode": "SURV_SCAN", "count": aircraft_count,
         "totalSeconds": 5.0 * he_so * aircraft_count},
        {"taskCode": "TRAFFIC_COUNT_MONITOR", "count": aircraft_count,
         "totalSeconds": 7.0 * he_so * aircraft_count},
        {"taskCode": "VECTOR_OR_DIRECT", "count": 4,
         "totalSeconds": 11.0 * he_so * 4},
    ]


_TD = [{"code": "SURV_SCAN", "baseEffortSec": 5.0},
       {"code": "TRAFFIC_COUNT_MONITOR", "baseEffortSec": 7.0},
       {"code": "VECTOR_OR_DIRECT", "baseEffortSec": 11.0}]
_MA = ["SURV_SCAN", "TRAFFIC_COUNT_MONITOR", "VECTOR_OR_DIRECT"]


def test_khong_chia_phan_khu_thi_so_khong_doi(az):
    """BAT BIEN QUAN TRONG NHAT: vi tri phu trach ca hai chieu ra so Y HET cu.

    Neu bai nay do thi moi co so khong chia phan khu (23/25 co so) deu bi doi
    so — tuc mot ban va nham vao dung cho da trinh bao cao.
    """
    muc = dict(weather=0, military=0, airport=0, degraded=0, coordination=0)
    for n in (0, 1, 7, 23, 40):
        hs = az.he_so_dia_phuong_hoa({}, muc, min(3.0, n / 10.0))
        bd = _breakdown(n, hs)
        cu = sum(tb["totalSeconds"] for tb in bd if tb["taskCode"] in _MA)
        moi = az._tai_vi_tri(bd, _MA, n, n, {}, muc, _TD)
        assert abs(moi - cu) < 1e-6, f"n={n}: {moi} != {cu}"


def test_it_tau_bay_hon_thi_tai_thap_hon(az):
    """ARR nhin it tau bay hon TMC => tai phai THAP hon, khong bang."""
    muc = dict(weather=0, military=0, airport=0, degraded=0, coordination=0)
    hs = az.he_so_dia_phuong_hoa({}, muc, min(3.0, 20 / 10.0))
    bd = _breakdown(20, hs)
    tmc = az._tai_vi_tri(bd, _MA, 20, 20, {}, muc, _TD)
    arr = az._tai_vi_tri(bd, _MA, 20, 8, {}, muc, _TD)
    assert arr < tmc, f"arr={arr} khong thap hon tmc={tmc}"


def test_do_phuc_tap_cung_tinh_theo_so_tau_bay_cua_vi_tri(az):
    """`complexity_factor` anh huong MOI tac vu, khong rieng hai ma giam sat.

    Bo sot cho nay thi `VECTOR_OR_DIRECT` cua ARR van mang he so cua ca co so.
    """
    muc = dict(weather=0, military=0, airport=0, degraded=0, coordination=0)
    hs30 = az.he_so_dia_phuong_hoa({}, muc, 3.0)
    bd = _breakdown(30, hs30)
    arr = az._tai_vi_tri(bd, ["VECTOR_OR_DIRECT"], 30, 5, {}, muc, _TD)
    hs5 = az.he_so_dia_phuong_hoa({}, muc, 0.5)
    assert abs(arr - 11.0 * hs5 * 4) < 1e-6, (
        f"VECTOR_OR_DIRECT cua ARR phai dung he so cua 5 tau bay: {arr}")


# ------------------------------------------- khong duoc loc hai lan
def test_co_bien_chan_loc_hai_lan_trong_ma_nguon(az):
    """Ban ghi `loai = "app_phan_khu"` phai TAT phep chia theo chieu.

    `tinh_atwi_moi_co_so.py --tach-phan-khu-app` da cat mau theo HINH HOC phan
    khu, nen tap mau cua `VVTS_ARR` dung la vung trach nhiem ARR roi. Loc them
    theo chieu bay o do se bo not cac chuyen DI bay xuyen vung ARR -- ma KSVKL
    ARR van phai nhin chung tren man hinh. "ARR = chi luong den" noi ve TRACH
    NHIEM dan dat, khong phai ve thu hien tren man hinh.

    Do ngay 01/11: bo qua phep chan nay thi `VVTS_ARR` bi tru them 3-14 %
    (arr-ec 14,66 -> 13,92; arr-plc 10,07 -> 9,22).

    Kiem tren MA NGUON vi dung phep chan can mot ban ghi that (vai chuc MB) va
    mot luot chay bo tinh ~4 phut; bai nay chi khang dinh cho chan CON DO.
    """
    import inspect
    src = inspect.getsource(az.analyze_recording_atwi)
    assert "app_phan_khu" in src, (
        "Mat phep chan loc hai lan: khong con kiem `loai == 'app_phan_khu'` "
        "trong analyze_recording_atwi")
    assert "da_cat_theo_phan_khu" in src


# ------------------------------------------------------- rang buoc du lieu
def test_hai_phan_khu_app_phai_khai_phan_khu_atwi(vi_tri):
    """Khong khai `phan_khu_atwi` thi phep chia am tham khong chay."""
    thieu = [p["id"] for p in vi_tri
             if p["icao"] in ("VVTS", "VVNB") and "-app" in p["id"]
             and not p.get("phan_khu_atwi")]
    assert not thieu, f"vi tri APP TSN/NB thieu `phan_khu_atwi`: {thieu}"


def test_arr_va_tmc_khong_duoc_ra_cung_mot_chieu(az, luat, vi_tri):
    """Khep vong: tu DU LIEU vi tri that di thang toi ket luan.

    Khong cap EC nao cua hai phan khu APP duoc phu trach cung tap chieu bay —
    day chinh la trieu chung `app-arr` = `app-tmc` cua bao cao thang 11.
    """
    for icao in ("VVTS", "VVNB"):
        theo_pk = {}
        for p in vi_tri:
            if p["icao"] != icao or "-app" not in p["id"]:
                continue
            if not p["id"].endswith("-ec"):
                continue
            theo_pk[p["id"]] = az.chieu_phu_trach(p.get("phan_khu_atwi"), luat)
        assert len(theo_pk) >= 2, f"{icao}: thieu vi tri EC APP, co {theo_pk}"
        assert len(set(theo_pk.values())) == len(theo_pk), (
            f"{icao}: hai vi tri EC APP phu trach CUNG tap chieu bay -> se ra "
            f"so trung khit nhu bao cao T11: "
            f"{ {k: sorted(v) for k, v in theo_pk.items()} }")
