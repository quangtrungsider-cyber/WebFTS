"""Kiem chung DOC LAP ket qua ATWI cua TSN va Long Thanh (kich ban 48 chuyen).

Doc file ket qua + bang tac vu goc, roi TU TINH LAI tai va phan tram tu dau --
khong goi lai bat ky ham nao cua `_atwi_tsn_lt_48chuyen.py`. Neu bo phan tich
doi cong thuc ma quen cap nhat, cac test nay se hong.

Chay: .venv/Scripts/python.exe -m pytest tests/test_atwi_tsn_lt_48chuyen.py -q
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

DATA = Path("FTS Server/data")
KQ = Path("FTS Server/scenario/atwi_tsn_lt")
FILES = {"VVTS": KQ / "atwi_vvts_48chuyen.json",
         "VVLT": KQ / "atwi_vvlt_48chuyen.json"}

# Tac vu suy ra tu hanh vi bay, khong phai huan lenh KSVKL xac nhan
PROXY = {"VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL"}


@pytest.fixture(scope="module")
def base() -> dict[str, float]:
    tv = json.loads((DATA / "atwi_task_index.json").read_text(encoding="utf-8"))
    return {t["code"]: float(t["baseEffortSec"]) for t in tv}


@pytest.fixture(scope="module", params=sorted(FILES))
def kq(request) -> dict:
    f = FILES[request.param]
    if not f.exists():
        pytest.skip(f"chua chay bo phan tich: thieu {f}")
    d = json.loads(f.read_text(encoding="utf-8"))
    d["_icao"] = request.param
    return d


def test_dung_48_chuyen(kq):
    assert kq["so_tau_bay"] == 48, \
        f"{kq['_icao']}: kich ban phai co dung 48 chuyen"


def test_he_so_dia_phuong_hoa_bang_1(kq):
    """Ca hai kich ban deu la dieu kien binh thuong: 4 muc do boi canh = 0.

    Neu he so khac 1,00 nghia la co yeu to boi canh duoc ap -- luc do ket qua
    SE phu thuoc vao loi 'tinh nhi phan thay vi theo muc do' trong
    atwi_analyzer.py va khong con dung nua.
    """
    assert kq["he_so_dia_phuong_hoa"] == pytest.approx(1.0, abs=1e-9)


def test_tai_bang_tong_base_nhan_so_dem(kq, base):
    """Tu tinh lai tai tu bang base goc -- khong tin con so san co."""
    for pid, r in kq["vi_tri"].items():
        for w in r["cua_so"]:
            tu_tinh = sum(base[c] * n for c, n in w["dem_tac_vu"].items())
            assert w["tai_giay"] == pytest.approx(tu_tinh, abs=0.02), (
                f"{kq['_icao']} {pid} cua so {w['tu_giay']}: tai ghi "
                f"{w['tai_giay']} nhung tu tinh ra {tu_tinh}"
            )


def test_phan_tram_bang_tai_chia_suc(kq):
    for pid, r in kq["vi_tri"].items():
        for w in r["cua_so"]:
            mong = w["tai_giay"] / w["suc_giay"] * 100.0
            assert w["atwi_phan_tram"] == pytest.approx(mong, abs=0.02), \
                f"{kq['_icao']} {pid} cua so {w['tu_giay']}"


def test_suc_bang_so_ksvkl_nhan_thoi_luong(kq):
    """Mau so = so_KSVKL x 3600 x (thoi luong cua so / 3600)."""
    for pid, r in kq["vi_tri"].items():
        n = r["so_ksvkl"]
        for w in r["cua_so"]:
            mong = (w["den_giay"] - w["tu_giay"]) / 3600.0 * n * 3600.0
            assert w["suc_giay"] == pytest.approx(mong, abs=0.02), \
                f"{kq['_icao']} {pid} cua so {w['tu_giay']}"


def test_tai_that_cong_proxy_bang_tong(kq):
    for pid, r in kq["vi_tri"].items():
        for w in r["cua_so"]:
            assert w["tai_that_giay"] + w["tai_proxy_giay"] == \
                pytest.approx(w["tai_giay"], abs=0.02), \
                f"{kq['_icao']} {pid} cua so {w['tu_giay']}"


def test_tai_proxy_chi_gom_tac_vu_proxy(kq, base):
    """Tu tinh lai phan proxy de chac chan khong lan sang tac vu do THAT."""
    for pid, r in kq["vi_tri"].items():
        for w in r["cua_so"]:
            tu_tinh = sum(base[c] * n for c, n in w["dem_tac_vu"].items()
                          if c in PROXY)
            assert w["tai_proxy_giay"] == pytest.approx(tu_tinh, abs=0.02), \
                f"{kq['_icao']} {pid} cua so {w['tu_giay']}"


def test_dinh_dung_la_cua_so_lon_nhat(kq):
    for pid, r in kq["vi_tri"].items():
        lon_nhat = max(w["atwi_phan_tram"] for w in r["cua_so"])
        assert r["atwi_dinh_phan_tram"] == pytest.approx(lon_nhat, abs=0.02), \
            f"{kq['_icao']} {pid}: dinh ghi khong phai cua so lon nhat"


def test_so_tau_khong_vuot_48(kq):
    for pid, r in kq["vi_tri"].items():
        for w in r["cua_so"]:
            assert 0 <= w["so_tau"] <= 48, \
                f"{kq['_icao']} {pid} cua so {w['tu_giay']}: {w['so_tau']} tau"


def test_moi_tac_vu_deu_co_can_cu(kq, base):
    """Moi ma tac vu phai noi ro do THAT hay suy PROXY hay luon bang 0."""
    cc = kq["can_cu_tac_vu"]
    for c in base:
        assert c in cc, f"{kq['_icao']}: thieu can cu cho tac vu {c}"
        assert cc[c].startswith(("THAT", "PROXY", "KHONG")), \
            f"{kq['_icao']} {c}: can cu khong phan loai duoc: {cc[c]!r}"


def test_tac_vu_khong_co_trong_kich_ban_phai_bang_0(kq):
    """Khong duoc bia tai cho thoi tiet/quan su/suy giam/mat dat."""
    luon_0 = {"WEATHER_DEVIATION", "MILITARY_COORD", "SYSTEM_DEGRADED",
              "AIRPORT_SURFACE_FEEDBACK"}
    for pid, r in kq["vi_tri"].items():
        for w in r["cua_so"]:
            for c in luon_0 & set(w["dem_tac_vu"]):
                assert w["dem_tac_vu"][c] == 0, \
                    f"{kq['_icao']} {pid} cua so {w['tu_giay']}: {c} != 0"


def test_vi_tri_dung_chung_vung_phai_canh_bao(kq):
    """ARR TSN va TMC TSN do tren cung vung 40 NM -> phai ghi ro la CAN TREN.

    Khong ghi thi nguoi doc se cong hai con so lai va ket luan sai ve tong tai
    cua APP Tan Son Nhat.
    """
    if kq["_icao"] != "VVTS":
        pytest.skip("chi ap dung cho VVTS")
    # MA VI TRI DOI 27/12/2026: `pos-vvts-{arr,tmc}-*` -> `pos-vvts-app-{arr,tmc}-*`
    # cho khop atwi_positions.json. Bat buoc chua '-app' vi `la_vi_tri_app()`
    # (tools/tinh_atwi_moi_co_so.py) nhan dien vi tri APP bang chuoi do; dat ten
    # khac se lam toan bo tai vung tiep can bien mat khoi cum VVTS-APP.
    for pid in ("pos-vvts-app-arr-ec", "pos-vvts-app-tmc-ec",
                "pos-vvts-app-arr-plc", "pos-vvts-app-tmc-plc"):
        r = kq["vi_tri"][pid]
        assert "CAN TREN" in (r.get("ghi_chu") or ""), \
            f"{pid} thieu canh bao can tren"


def test_arr_va_tmc_do_tren_cung_vung(kq):
    """Bang chung cho canh bao tren: hai vi tri thuc su co cung vung va cung so."""
    if kq["_icao"] != "VVTS":
        pytest.skip("chi ap dung cho VVTS")
    a = kq["vi_tri"]["pos-vvts-app-arr-ec"]
    t = kq["vi_tri"]["pos-vvts-app-tmc-ec"]
    assert a["vung"] == t["vung"]
    assert a["atwi_dinh_phan_tram"] == t["atwi_dinh_phan_tram"]


def test_gcu_bang_0_vi_chua_mo_phong_pha_lan(kq):
    """GCU chi co tac vu mat dat, ma kich ban chua mo phong lan -> dung bang 0.

    Day KHONG phai loi du lieu: can cu da ghi ro. Test nay chot lai de nguoi doc
    bao cao khong hieu nham la quen anh xa tac vu.
    """
    if kq["_icao"] != "VVTS":
        pytest.skip("chi ap dung cho VVTS")
    # `pos-vvts-gcu` CHU KHONG phai `pos-vvts-gcu1-ec`/`pos-vvts-gcu2-ec`: ho so
    # vi tri da gop nam ma (gcu1/gcu2 x EC/PLC + delivery) thanh MOT.
    #
    # Bai nay van do bang ma CU ma khong he do, vi tep ket qua da luu cung sinh
    # TRUOC lan gop — hai san pham cu khop nhau nen phep kiem im lang. No chi lo
    # ra khi sinh lai ket qua (31/12/2026, sau khi `baseEffortSec` co tri so do
    # duoc tu ban chep ghi am). BAI HOC: phep kiem doi chieu HAI san pham ma ca
    # hai cung sinh lai duoc thi no khong chot duoc gi khi ca hai cung cu.
    assert kq["vi_tri"]["pos-vvts-gcu"]["atwi_dinh_phan_tram"] == 0.0
    assert kq["can_cu_tac_vu"]["AIRPORT_SURFACE_FEEDBACK"].startswith("KHONG")
