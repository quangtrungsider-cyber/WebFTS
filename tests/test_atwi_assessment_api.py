"""Route `/api/atwi/assessment/thang11` — man hinh Danh gia ATWI nhieu ngay.

Route nay KHONG tinh gi ca: no doc `bao_cao_atwi_thang11.tinh()`, tuc DUNG ham
da sinh ra ban bao cao Word giao Tong giam doc, roi chieu ra JSON. Vi vay bai
test khong kiem cong thuc ma kiem ba thu de hong nhat cua mot lop chieu:

  1. Con so ra dung bang con so cua bo bao cao (khong lam tron lai, khong doi
     don vi).
  2. Co so KHONG DO DUOC van co dong, o so la `None` chu khong phai 0, va co
     ly do kem theo. Day la kieu hong kho phat hien nhat — ba don vi
     VVCI/VVRG/VVVD tung bien mat khoi bang ma khong ai thay.
  3. Dong GOP `<ICAO>` cua san bay co tach nhanh duoc danh dau rieng
     (`co_nhanh`), de giao dien khong cong trung no voi hai nhanh TWR/APP.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))

from WebATM.server import atwi_assessment_api as API  # noqa: E402

KQ = API.KQ_THANG11
co_ket_qua = pytest.mark.skipif(
    not KQ.is_dir() or not list(KQ.glob("*/atwi_summary_all_units.csv")),
    reason="Chua co ket qua ATWI nhieu ngay trong results/atwi_thang11/",
)


# ---------------------------------------------------------------- chieu don vi
def _don_vi_gia(**ghi_de) -> dict:
    goc = {
        "ma": "VVRG", "ten": "Rạch Giá — PLC (VVRG)", "loai": "san_bay",
        "ksvkl": 2, "mean": None, "p95": None, "max": None,
        "muc": "KHONG DO DUOC", "ly_do_khong_do_duoc": "khong mau nao duoi tran",
        "tai_gio": None, "so_tau_bay": 0, "ksvkl_can_thiet": None,
        "thieu_hut_vi_tri": None, "dinh_tung_gio": {}, "ty_le_vuot_tung_gio": {},
        "mean_theo_ngay": {}, "dinh_theo_ngay": {},
    }
    goc.update(ghi_de)
    return goc


def test_co_so_khong_do_duoc_van_co_dong_va_o_so_de_trong():
    """O so phai la `None`, KHONG duoc quy ve 0, va phai kem ly do."""
    r = API._mot_don_vi(_don_vi_gia(), ["2026-11-01", "2026-11-02"], set())

    assert r["ma"] == "VVRG"
    assert r["ten"] == "Rạch Giá — PLC (VVRG)"
    for cot in ("mean", "p95", "max", "tai_gio", "ksvkl_can_thiet",
                "thieu_hut_vi_tri"):
        assert r[cot] is None, f"{cot} phai de trong, khong duoc quy ve 0"
    assert r["ly_do_khong_do_duoc"] == "khong mau nao duoi tran"
    # Bien che van phai hien: co so co nguoi truc, chi la khong do duoc tai.
    assert r["ksvkl"] == 2


def test_gio_khong_co_du_lieu_la_none_chu_khong_phai_khong():
    """Mang 24 gio: gio vang du lieu de `None`, gio do duoc bang 0 van la 0."""
    r = API._mot_don_vi(
        _don_vi_gia(dinh_tung_gio={0: 0.0, 9: 42.5}),
        ["2026-11-01"], set())
    assert len(r["dinh_tung_gio"]) == 24
    assert r["dinh_tung_gio"][0] == 0.0          # do duoc, bang khong
    assert r["dinh_tung_gio"][9] == 42.5
    assert r["dinh_tung_gio"][13] is None        # khong co du lieu


def test_khoa_int_va_khoa_str_deu_doc_duoc():
    """`tinh()` tra khoa kieu int; sau mot vong JSON thi thanh str. Phai chiu ca hai."""
    a = API._mot_don_vi(_don_vi_gia(dinh_tung_gio={18: 128.56}), [], set())
    b = API._mot_don_vi(_don_vi_gia(dinh_tung_gio={"18": 128.56}), [], set())
    assert a["dinh_tung_gio"][18] == b["dinh_tung_gio"][18] == 128.56


def test_nhanh_va_dong_gop_duoc_danh_dau():
    """`<ICAO>-TWR` biet cha cua no; `<ICAO>` biet minh la dong gop."""
    nhanh = API._mot_don_vi(_don_vi_gia(ma="VVTS-TWR", loai="san_bay_twr"),
                            [], {"VVTS"})
    assert nhanh["nhanh"] == "TWR"
    assert nhanh["nhanh_cua"] == "VVTS"
    assert nhanh["co_nhanh"] is False

    gop = API._mot_don_vi(_don_vi_gia(ma="VVTS"), [], {"VVTS"})
    assert gop["nhanh"] is None and gop["nhanh_cua"] is None
    assert gop["co_nhanh"] is True, "dong gop phai duoc danh dau de khong cong trung"

    # Phan khu ACC co dau gach noi nhung KHONG phai nhanh vi tri truc.
    pk = API._mot_don_vi(_don_vi_gia(ma="VVHN-4", loai="acc_phan_khu"), [], set())
    assert pk["nhanh"] is None and pk["nhanh_cua"] is None


def test_chuoi_theo_ngay_xep_dung_thu_tu_cua_meta():
    ds = ["2026-11-01", "2026-11-02", "2026-11-03"]
    r = API._mot_don_vi(
        _don_vi_gia(mean_theo_ngay={"2026-11-03": 3.0, "2026-11-01": 1.0}),
        ds, set())
    # Ngay khong co so lieu de `None` DUNG VI TRI cua no, de bieu do ngat duong
    # thay vi noi thang qua — noi qua se ve ra mot ngay khong he ton tai.
    assert r["mean_theo_ngay"] == [1.0, None, 3.0]


# ------------------------------------------------------- doi chieu voi bo tinh
@co_ket_qua
def test_payload_trung_khit_voi_bo_sinh_bao_cao():
    """Tung con so trong payload phai bang dung con so cua `tinh()`."""
    B = API._nap_bo_bao_cao()
    D = B.tinh()
    P = API.lay_danh_gia_nhieu_ngay()

    assert len(P["don_vi"]) == len(D["don_vi"])
    theo_ma = {u["ma"]: u for u in P["don_vi"]}
    assert set(theo_ma) == set(D["don_vi"])

    for ma, goc in D["don_vi"].items():
        ra = theo_ma[ma]
        assert ra["ten"] == goc["ten"], ma
        assert ra["loai"] == goc["loai"], ma
        assert ra["ksvkl"] == goc["ksvkl"], ma
        for cot in ("mean", "p95", "max"):
            assert ra[cot] == pytest.approx(goc[cot], abs=1e-9), f"{ma}.{cot}"
        assert ra["so_tau_bay"] == goc["so_tau_bay"], ma
        assert ra["muc"] == goc["muc"], ma
        assert ra["dinh_don_le"] is bool(goc["dinh_don_le"]), ma
        # Lam tron CHI duoc o chu so thu hai, khong duoc doi gia tri.
        assert ra["tai_gio"] == pytest.approx(goc["tai_gio"], abs=0.05), ma
        for b in ("normal", "watch", "high", "critical"):
            assert ra["ty_le"][b] == pytest.approx(goc[f"ty_le_{b}"], abs=1e-9), f"{ma}.{b}"


@co_ket_qua
def test_meta_va_co_cau_46_co_so():
    P = API.lay_danh_gia_nhieu_ngay()
    m = P["meta"]

    dem = {}
    for u in P["don_vi"]:
        dem[u["loai"]] = dem.get(u["loai"], 0) + 1
    assert dem == {"san_bay": 21, "acc": 2, "acc_phan_khu": 11,
                   "san_bay_twr": 6, "san_bay_app": 6}, dem

    assert m["so_don_vi"] == 46
    # 46 tru 6 dong gop cua san bay co tach nhanh. Ban bao cao goi day la
    # "40 co so" ("11/40 co so co it nhat mot cua so o muc Nguy cap").
    assert m["so_don_vi_la"] == 40
    assert m["cua_so_trong_ngay"] == 288
    assert m["mau_so_lich"] == 288 * m["so_ngay"]
    assert m["lech_gio_vn"] == 7
    assert set(m["nguong"]) >= {"normalMax", "watchMax", "highMax"}

    co_nhanh = {u["ma"] for u in P["don_vi"] if u["co_nhanh"]}
    cha_cua_nhanh = {u["nhanh_cua"] for u in P["don_vi"] if u["nhanh"]}
    assert co_nhanh == cha_cua_nhanh, "co_nhanh phai khop dung tap cha cua cac nhanh"


@co_ket_qua
def test_xep_theo_mean_chu_khong_theo_max():
    """Xep hang theo `mean`; co so khong do duoc xuong cuoi."""
    P = API.lay_danh_gia_nhieu_ngay()
    ds = P["don_vi"]
    do_duoc = [u for u in ds if u["mean"] is not None]
    assert [u["ma"] for u in ds[:len(do_duoc)]] == [u["ma"] for u in do_duoc], \
        "co so khong do duoc phai nam cuoi danh sach"
    means = [u["mean"] for u in do_duoc]
    assert means == sorted(means, reverse=True)

    # Va KHONG duoc tinh co xep theo max: tren bo so that, hai thu tu khac nhau.
    maxs = [u["max"] for u in do_duoc]
    assert maxs != sorted(maxs, reverse=True), (
        "xep theo mean va xep theo max dang trung nhau — bai test nay mat tac "
        "dung, kiem lai du lieu")


@co_ket_qua
def test_cache_het_han_khi_ket_qua_doi():
    """Chay lai bo tinh phai lam cache het han, khong can khoi dong lai may chu."""
    a = API.lay_danh_gia_nhieu_ngay()
    assert API.lay_danh_gia_nhieu_ngay() is a, "lan goi thu hai phai lay tu cache"
    API._khoa_cache = ("dau-van-tay-khac",)
    b = API.lay_danh_gia_nhieu_ngay()
    assert b is not a, "dau van tay doi ma cache khong het han"
