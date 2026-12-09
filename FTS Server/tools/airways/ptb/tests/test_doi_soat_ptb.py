"""Test ham thuan cua doi_soat_ptb.py: chuan hoa ten, khop alias, khoang cach, ten diem."""

import doi_soat_ptb as ds


def test_khop_dung_chi_khac_hoa_thuong_khoang_trang():
    aip = {"RNP Z 10L"}
    assert ds.khop_ten("rnp  z 10l", aip) == ("khop", "RNP Z 10L", [])


def test_bo_rwy_tach_roi_va_dinh_lien():
    aip = {"RNP Z 10L", "RNP Y 11"}
    st, ten, rules = ds.khop_ten("RNP Z RWY10L", aip)
    assert (st, ten) == ("alias", "RNP Z 10L") and rules == ["R6"]
    assert ds.khop_ten("RNP Z RWY 10L", aip)[1] == "RNP Z 10L"
    assert ds.khop_ten("RNP Y RW11", aip)[1] == "RNP Y 11"


def test_bo_tien_to_va_ky_tu_an():
    aip = {"TUCHA 1D", "ILS W 07"}
    assert ds.khop_ten("SID TUCHA 1D", aip)[2] == ["R4"]
    assert ds.khop_ten("\u200bTUCHA 1D", aip)[2] == ["R2"]
    assert ds.khop_ten("IAP ILS W 07", aip)[1] == "ILS W 07"


def test_bo_so_duong_chc_sau_tien_to_chi_khi_khop_dung():
    aip = {"CATBA 1C"}
    assert ds.khop_ten("SID 03 CATBA 1C", aip)[1] == "CATBA 1C"
    assert ds.khop_ten("SID 03 KHAC 1C", aip)[0] == "khong"


def test_hau_to_n_va_gach_duoi():
    aip = {"BIPHU 1A", "RNP Z 15"}
    assert ds.khop_ten("BIPHU 1A (2)", aip)[1] == "BIPHU 1A"
    assert ds.khop_ten("RNP_Z_RWY_15", aip)[1] == "RNP Z 15"


def test_tach_chu_so_dinh_lien():
    assert ds.khop_ten("ANKIN1A", {"ANKIN 1A"})[1] == "ANKIN 1A"


def test_khac_airac_khong_alias():
    # AC 7A (cu) va AC 1P la hai PTB khac nhau
    assert ds.khop_ten("AC 7A", {"AC 1P"})[0] == "khong"
    # hau to '_N' khong nam trong quy tac
    assert ds.khop_ten("ILS W 25L_N", {"ILS W 25L"})[0] == "khong"


def test_runway_dau_chi_khi_duy_nhat():
    assert ds.tim_runway_dau("29L ILS", {"ILS X 29L", "RNP Z 29L"}) == "ILS X 29L"
    # hai bien the -> khong duy nhat -> khong nhan
    assert ds.tim_runway_dau("11L ILS", {"ILS W 11L", "ILS X 11L"}) is None
    assert ds.tim_runway_dau("ILS X 11L", {"ILS X 11L"}) is None


def test_haversine():
    assert ds.haversine_m(10.0, 100.0, 10.0, 100.0) == 0
    # 1 do kinh tuyen o xich dao ~ 111.2 km
    assert abs(ds.haversine_m(0, 0, 0, 1) - 111195) < 100
    # doi xung
    a = ds.haversine_m(16.0, 108.0, 16.001, 108.002)
    assert a == ds.haversine_m(16.001, 108.002, 16.0, 108.0)


def test_ten_diem():
    assert ds.ten_diem("WP CAHEO") == "CAHEO"
    assert ds.ten_diem("Navaid HUE VOR") == "HUE"
    assert ds.ten_diem("Point TAMLA") == "TAMLA"
    assert ds.ten_diem("WP BOMSU +4000ft -5000ft") == "BOMSU"
    assert ds.ten_diem("WP TS500 @2000ft") == "TS500"
    assert ds.ten_diem("Point") is None
    assert ds.ten_diem("FAF") is None


def _proc(kind, legs):
    return {
        "id": f"VVXX/{kind}/T 1A",
        "kind": kind,
        "segments": [{"name": None, "role": "common", "legs": legs}],
    }


def _leg(seq, fix, lo, hi):
    alt = (
        None
        if lo is None and hi is None
        else {"lower_ft": lo, "upper_ft": hi, "raw": "r"}
    )
    return {"seq": seq, "fix": fix, "alt": alt}


def test_nghi_van_do_cao_sid_ha_la_manh():
    p = _proc("SID", [_leg(1, "A", 5000, 5000), _leg(2, "B", 3000, 3000)])
    r = ds.nghi_van_do_cao(p)
    assert len(r) == 1 and r[0]["muc"] == "manh"


def test_nghi_van_do_cao_sid_tang_khong_bao():
    p = _proc("SID", [_leg(1, "A", 3000, None), _leg(2, "B", 5000, 5000)])
    assert ds.nghi_van_do_cao(p) == []


def test_nghi_van_do_cao_star_tang_la_manh():
    p = _proc("STAR", [_leg(1, "A", None, 3000), _leg(2, "B", 5000, None)])
    assert ds.nghi_van_do_cao(p)[0]["muc"] == "manh"


def test_nghi_van_bo_qua_doan_missed():
    p = {
        "id": "VVXX/IAP/T",
        "kind": "IAP",
        "segments": [
            {"name": None, "role": "common", "legs": [_leg(1, "A", 3000, 3000)]},
            {"name": "M", "role": "missed", "legs": [_leg(1, "A", 6000, 6000)]},
        ],
    }
    assert ds.nghi_van_do_cao(p) == []


def test_nghi_van_dung_sau_mapt():
    legs = [
        _leg(1, "A", 3000, 3000),
        dict(_leg(2, "RW09", 500, 500), fix_role="MAPT"),
        _leg(3, "B", 2500, 2500),  # bay hut: tang hop le
    ]
    assert ds.nghi_van_do_cao(_proc("IAP", legs)) == []
