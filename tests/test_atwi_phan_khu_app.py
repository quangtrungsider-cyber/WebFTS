"""Khoa cach gan the phan khu TMC/ARR cho APP Noi Bai va APP Tan Son Nhat.

Nguon quy tac: `FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json`
(tai lieu: `docs/APP_TMC_ARR_RULES_VVTS_VVNB.md`).

VI SAO CAN KHOA: hai co so nay co co che KHAC HAN nhau, va su khac do rat de
bi "don gian hoa" nham khi ai do doc luot:

  Tan Son Nhat — moi phan khu MOT EC + MOT PLC rieng (4 nguoi).
  Noi Bai      — hai EC rieng nhung CHI MOT PLC DUNG CHUNG cho ca hai phan
                 khu (3 nguoi). Day la quyet dinh cua nguoi dung 28/12/2026:
                 KHONG chia deu 50/50, KHONG cong gop PLC vao mau so voi EC —
                 moi vi tri truc la 01 con nguoi doc lap co nguong tai rieng.

Va mot diem nua rat de lam sai: trong khung gop 17:00-22:00 UTC o Noi Bai,
CHI hai vi tri EC gop lai; vi tri PLC dung chung GIU NGUYEN. Gop ca PLC vao
la sai mo hinh nhan su.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
VI_TRI = GOC / "FTS Server" / "data" / "atwi_positions.json"
QUY_TAC = GOC / "FTS Server" / "data" / "app_tmc_arr_rules_vvts_vvnb.json"


@pytest.fixture(scope="module")
def ds() -> list[dict]:
    j = json.loads(VI_TRI.read_text(encoding="utf-8"))
    if isinstance(j, list):
        return j
    return j.get("positions") or next(v for v in j.values() if isinstance(v, list))


@pytest.fixture(scope="module")
def qt() -> dict:
    return json.loads(QUY_TAC.read_text(encoding="utf-8"))


def _gan(ds: list[dict]) -> dict[str, dict]:
    return {v["id"]: v for v in ds if v.get("phan_khu_atwi")}


def test_du_bay_vi_tri_duoc_gan_the(ds):
    g = _gan(ds)
    assert len(g) == 7, (
        f"Phai co dung 7 vi tri mang `phan_khu_atwi` (4 TSN + 3 Noi Bai), "
        f"dang co {len(g)}: {sorted(g)}"
    )


def test_tan_son_nhat_moi_phan_khu_mot_EC_mot_PLC(ds):
    g = _gan(ds)
    for pk in ("VVTS_TMC", "VVTS_ARR"):
        vai = sorted(v["vai_atwi"] for v in g.values() if v["phan_khu_atwi"] == pk)
        assert vai == ["EC", "PLC"], (
            f"{pk} phai co dung 01 EC + 01 PLC theo MANOPS PB 04/2025, dang co: {vai}"
        )


def test_noi_bai_hai_EC_rieng_va_MOT_PLC_dung_chung(ds):
    g = _gan(ds)
    ec = [k for k, v in g.items() if v["phan_khu_atwi"] in ("VVNB_TMC_EC", "VVNB_ARR_EC")]
    plc = [k for k, v in g.items() if v["phan_khu_atwi"] == "VVNB_APP_PLC"]
    assert len(ec) == 2, f"Noi Bai phai co dung 2 vi tri EC rieng, dang co: {ec}"
    assert len(plc) == 1, (
        f"Noi Bai phai co DUNG MOT vi tri PLC dung chung cho ca hai phan khu "
        f"(khong phai moi phan khu mot PLC nhu TSN), dang co: {plc}"
    )


def test_khung_gop_noi_bai_chi_gop_EC_khong_gop_PLC(ds, qt):
    g = _gan(ds)
    gop = {k: v["gop_khung_gio"] for k, v in g.items() if v.get("gop_khung_gio")}
    assert len(gop) == 2, (
        f"Chi hai vi tri EC cua Noi Bai duoc gop theo khung gio, dang co: {sorted(gop)}"
    )
    for k, v in gop.items():
        assert g[k]["vai_atwi"] == "EC", f"{k} khong phai EC ma lai co `gop_khung_gio`"
        assert g[k]["phan_khu_atwi"] != "VVNB_APP_PLC"

    # Khung gio phai khop quy tac goc, khong go tay lech di.
    nhap = qt["VVNB"]["nhap_phan_khu"]
    tu, den = nhap["khung_gio_co_dinh_UTC"]
    for k, v in gop.items():
        assert (v["tu_UTC"], v["den_UTC"]) == (tu, den), (
            f"{k}: khung gop {v['tu_UTC']}-{v['den_UTC']} lech quy tac goc {tu}-{den}"
        )


def test_gan_the_KHONG_lam_doi_bien_che(ds):
    """Gan the la viec dan nhan, tuyet doi khong duoc dong vao so nguoi."""
    tong = sum(int(v.get("atcoCount") or 0) for v in ds)
    assert tong == 88, (
        f"Tong KSVKL phai van la 88 sau khi gan the, dang la {tong}. "
        f"Gan the chi dan nhan phan khu, khong duoc them/bot nguoi."
    )
    for v in _gan(ds).values():
        assert int(v["atcoCount"]) == 1, (
            f"{v['id']}: moi vi tri truc duoc gan the phai la DUNG 01 nguoi "
            f"(mau so rieng), dang la {v['atcoCount']}"
        )


def test_ma_phan_khu_khop_tai_lieu_quy_tac(ds, qt):
    g = _gan(ds)
    khai = set(k for k in qt["VVNB"]["vi_tri_bao_cao"]
               if not k.startswith("_") and k != "che_do_gop_17_22_UTC")
    dung = {v["phan_khu_atwi"] for v in g.values() if v["phan_khu_atwi"].startswith("VVNB")}
    assert dung == khai, (
        f"Ma phan khu Noi Bai trong atwi_positions.json ({sorted(dung)}) "
        f"khong khop danh sach vi tri bao cao trong quy tac ({sorted(khai)})"
    )


def test_moi_the_deu_chi_ve_tep_quy_tac(ds):
    """Truy vet duoc nguon: moi the phai ghi ro lay quy tac tu dau."""
    for v in _gan(ds).values():
        assert v.get("nguon_quy_tac", "").endswith("app_tmc_arr_rules_vvts_vvnb.json"), (
            f"{v['id']} thieu `nguon_quy_tac` tro ve tep quy tac"
        )
