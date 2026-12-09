"""Chinh sach bien it thay doi nhat + dung diem cua PTB (WebATM/server/ptb_targets.py)."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO))
from WebATM.server import ptb_targets as T  # noqa: E402


def alt(t, lo=None, hi=None, raw=""):
    return {"type": t, "lower_ft": lo, "upper_ft": hi, "src": {}, "raw": raw}


def test_huong_bay():
    assert T.huong_bay("SID", "common") == "len"
    assert T.huong_bay("STAR", None) == "xuong"
    assert T.huong_bay("IAP", "initial") == "xuong"
    assert T.huong_bay("IAP", "missed") == "len"


@pytest.mark.parametrize("a,huong,ft,bien", [
    (alt("AT", 2592, 2592), "xuong", 2592, "AT"),
    (alt("AT_OR_ABOVE", 13000, None), "xuong", 13000, "lower"),
    (alt("AT_OR_ABOVE", 13000, None), "len", 13000, "lower"),
    (alt("AT_OR_BELOW", None, 8038), "len", 8038, "upper"),
    (alt("BETWEEN", 7054, 8038), "len", 7054, "lower"),
    (alt("BETWEEN", 7054, 8038), "xuong", 8038, "upper"),
])
def test_muc_tieu_do_cao(a, huong, ft, bien):
    m = T.muc_tieu_do_cao(a, huong)
    assert (m["alt_ft"], m["bien"], m["type"]) == (ft, bien, a["type"])
    assert m["lower_ft"] == a["lower_ft"] and m["upper_ft"] == a["upper_ft"]


def test_muc_tieu_do_cao_khong_bia():
    assert T.muc_tieu_do_cao(None, "len") is None
    assert T.muc_tieu_do_cao(alt("RAW"), "len") is None
    assert T.muc_tieu_do_cao(alt("AT_OR_ABOVE", None, None), "len") is None  # khong co bien -> None


def test_muc_tieu_toc_do():
    assert T.muc_tieu_toc_do({"type": "AT_OR_BELOW", "kt": 251}) == {"spd_kt": 251, "type": "AT_OR_BELOW"}
    assert T.muc_tieu_toc_do(None) is None
    assert T.muc_tieu_toc_do({"type": "AT_OR_BELOW", "kt": None}) is None


def leg(seq, pt, fix, a=None, s=None, role=None):
    return {"seq": seq, "path_terminator": pt, "fix": fix, "fix_role": role, "flyover": False,
            "alt": a, "speed": s, "can_xac_nhan": False}


PROC = {
    "id": "VVXX/IAP/RNP Z 35L", "kind": "IAP", "name": "RNP Z 35L",
    "segments": [
        {"name": None, "role": "initial", "legs": [
            leg(10, "IF", "TAWAN", alt("AT_OR_ABOVE", 3937)),
            leg(20, "TF", "DN351", alt("BETWEEN", 1000, 1476)),
            leg(30, "TF", "RW35L", alt("AT", 75, 75), role="MAPT"),
            leg(40, "CA", None),                       # khong co fix -> bo qua
            leg(50, "TF", "DN353", alt("BETWEEN", 3000, 4000)),   # sau MAPT: bay len -> bien duoi
            leg(60, "HM", "KONGA", alt("AT_OR_ABOVE", 3937), {"type": "AT_OR_BELOW", "kt": 230}),
        ]},
    ],
}
WPS = {"TAWAN": {"lat": 15.85, "lon": 108.3}, "DN351": {"lat": 15.95, "lon": 108.2}, "KONGA": {"lat": 16.2, "lon": 108.3}}


def test_diem_cua_ptb_huong_sau_mapt_va_nguon_toa_do():
    kq = T.diem_cua_ptb(PROC, WPS, diem_phu={"DN353": (16.05, 108.19)}, nguong={"RW35L": (16.0106, 108.1844)})
    d = {x["ten"]: x for x in kq["diem"]}
    assert [x["ten"] for x in kq["diem"]] == ["TAWAN", "DN351", "RW35L", "DN353", "KONGA"]
    assert len(kq["bo_qua"]) == 1 and kq["bo_qua"][0]["path_terminator"] == "CA"
    assert d["DN351"]["huong"] == "xuong" and d["DN351"]["alt_ft"] == 1476 and d["DN351"]["alt_bien"] == "upper"
    assert d["RW35L"]["huong"] == "xuong" and d["RW35L"]["alt_ft"] == 75 and d["RW35L"]["toa_do_nguon"] == "nguong_chc"
    assert d["RW35L"]["can_xac_nhan"] is True
    assert d["DN353"]["huong"] == "len" and d["DN353"]["alt_ft"] == 3000 and d["DN353"]["alt_bien"] == "lower"
    assert d["DN353"]["toa_do_nguon"] == "hien_thi" and d["DN353"]["can_xac_nhan"] is True
    assert d["KONGA"]["spd_kt"] == 230 and d["KONGA"]["toa_do_nguon"] == "AIP" and d["KONGA"]["can_xac_nhan"] is False
    assert d["TAWAN"]["lower_ft"] == 3937 and d["TAWAN"]["upper_ft"] is None
    assert kq["thong_ke"] == {"diem": 5, "bo_qua": 1, "co_toa_do": 5, "toa_do_AIP": 3, "co_alt": 5, "co_spd": 1, "can_xac_nhan": 2}


def test_diem_khong_toa_do_khong_bia():
    kq = T.diem_cua_ptb(PROC, {})
    d = {x["ten"]: x for x in kq["diem"]}
    assert d["TAWAN"]["lat"] is None and d["TAWAN"]["can_xac_nhan"] and "khong co toa do" in d["TAWAN"]["ly_do"]


def test_khong_che_kich_ban():
    kq = T.diem_cua_ptb(PROC, WPS)
    d = {x["ten"]: x for x in kq["diem"]}
    assert T.khong_che_kich_ban(d["TAWAN"]) == {"alt_ft": 3937, "loai": "toi_thieu", "alt_raw": ""}
    kc = T.khong_che_kich_ban(d["DN351"])
    assert kc["loai"] == "khoang" and kc["alt_ft"] == 1476 and (kc["alt_ft_duoi"], kc["alt_ft_tren"]) == (1000, 1476)
    assert T.khong_che_kich_ban(d["RW35L"])["loai"] == "bang"
    assert T.khong_che_kich_ban(d["KONGA"])["spd_kt"] == 230 and T.khong_che_kich_ban(d["KONGA"])["spd_loai"] == "toi_da"
    assert T.khong_che_kich_ban({"alt_ft": None, "spd_kt": None}) is None


def test_doc_diem_hien_thi(tmp_path):
    g = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [108.3, 15.85]}, "properties": {"name": "WP TAWAN"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [108.2, 15.95]}, "properties": {"name": "DN351"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [108.9, 15.95]}, "properties": {"name": "DN351"}},  # mo ho
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [108.0, 15.0]}, "properties": {"name": "Holding X"}},
        {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[108, 15], [109, 16]]}, "properties": {"name": "A-B"}},
    ]}
    f = tmp_path / "g.geojson"
    f.write_text(json.dumps(g), encoding="utf-8")
    assert T.doc_diem_hien_thi(f) == {"TAWAN": (15.85, 108.3)}
    assert T.doc_diem_hien_thi(tmp_path / "khong_co.geojson") == {}


def test_ten_diem():
    assert T.ten_diem("WP CAHEO") == "CAHEO"
    assert T.ten_diem("​DN452") == "DN452"
    assert T.ten_diem("Area") is None and T.ten_diem("A-B") is None and T.ten_diem("Holding X") is None
