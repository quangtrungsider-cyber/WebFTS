"""Chinh sach bien co du tru (Phase 7) + dung diem cua PTB (WebATM/server/ptb_targets.py)."""
import copy
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO))
from WebATM.server import ptb_targets as T  # noqa: E402


def alt(t, lo=None, hi=None, raw=""):
    return {"type": t, "lower_ft": lo, "upper_ft": hi, "src": {}, "raw": raw}


def test_hang_so_chinh_sach():
    assert T.CHINH_SACH == "bien_co_du_tru" and T.CHINH_SACH_GOC == "bien_it_thay_doi_nhat"
    assert T.THAM_SO == {"du_tru_ft": 300, "du_tru_bien_duoi_truoc_xuong_ft": 500}
    assert "300 ft" in T.CHINH_SACH_MO_TA and "500 ft" in T.CHINH_SACH_MO_TA


def test_huong_bay():
    assert T.huong_bay("SID", "common") == "len"
    assert T.huong_bay("STAR", None) == "xuong"
    assert T.huong_bay("IAP", "initial") == "xuong"
    assert T.huong_bay("IAP", "missed") == "len"


@pytest.mark.parametrize("a,huong,ft,bien,du", [
    (alt("AT", 2592, 2592), "xuong", 2592, "AT", 0),
    (alt("AT_OR_ABOVE", 13000, None), "xuong", 13300, "lower", 300),
    (alt("AT_OR_ABOVE", 13000, None), "len", 13300, "lower", 300),
    (alt("AT_OR_BELOW", None, 8038), "len", 7738, "upper", 300),
    (alt("BETWEEN", 7054, 8038), "len", 7354, "lower", 300),      # cua so 984 ft >= 600: lui vao 300
    (alt("BETWEEN", 7054, 8038), "xuong", 7738, "upper", 300),
    (alt("BETWEEN", 1000, 1476), "xuong", 1238, "giua", 238),     # cua so 476 ft < 600: trung diem
])
def test_muc_tieu_do_cao(a, huong, ft, bien, du):
    m = T.muc_tieu_do_cao(a, huong)
    assert (m["alt_ft"], m["bien"], m["type"], m["du_tru_ft"]) == (ft, bien, a["type"], du)
    assert m["lower_ft"] == a["lower_ft"] and m["upper_ft"] == a["upper_ft"]


def test_muc_tieu_do_cao_du_tru_tuy_chon():
    assert T.muc_tieu_do_cao(alt("AT_OR_ABOVE", 13000), "xuong", du_tru=0)["alt_ft"] == 13000   # = chinh sach Phase 5
    assert T.muc_tieu_do_cao(alt("AT_OR_BELOW", None, 8038), "xuong", du_tru=500)["alt_ft"] == 7538


def test_muc_tieu_do_cao_khong_bia():
    assert T.muc_tieu_do_cao(None, "len") is None
    assert T.muc_tieu_do_cao(alt("RAW"), "len") is None
    assert T.muc_tieu_do_cao(alt("AT_OR_ABOVE", None, None), "len") is None  # khong co bien -> None
    assert T.muc_tieu_do_cao(alt("BETWEEN", 1000, None), "len") is None


def test_muc_tieu_toc_do():
    assert T.muc_tieu_toc_do({"type": "AT_OR_BELOW", "kt": 251}) == {"spd_kt": 251, "type": "AT_OR_BELOW"}
    assert T.muc_tieu_toc_do(None) is None
    assert T.muc_tieu_toc_do({"type": "AT_OR_BELOW", "kt": None}) is None


def diem(huong, t=None, lo=None, hi=None, spd=None):
    return {"huong": huong, "alt_type": t, "lower_ft": lo, "upper_ft": hi, "spd_kt": spd}


def test_ap_dung_chinh_sach_do_cao_du_tru_500_truoc_doan_xuong():
    # STAR: LINDA +FL120 roi KONGA -1850 m (6070 ft): bien duoi dang xuong, fix ke tiep thap hon -> 500 ft
    ch = [diem("xuong", "AT_OR_ABOVE", 12000), diem("xuong"), diem("xuong", "AT_OR_BELOW", None, 6070)]
    T.ap_dung_chinh_sach(ch)
    assert [(d["alt_ft"], d["alt_bien"], d["du_tru_ft"]) for d in ch] == [(12500, "lower", 500), (None, None, None), (5770, "upper", 300)]
    # bien duoi dang xuong nhung fix ke tiep CAO hon (bay bang / len lai) -> 300 ft
    ch = [diem("xuong", "AT_OR_ABOVE", 12000), diem("xuong", "AT_OR_ABOVE", 13000)]
    T.ap_dung_chinh_sach(ch)
    assert [d["alt_ft"] for d in ch] == [12300, 13300]
    # bien duoi cuoi chuoi (khong con rang buoc sau) -> 300; dang LEN (SID) -> 300 du fix sau thap hon
    ch = [diem("len", "AT_OR_ABOVE", 5000), diem("len", "AT_OR_BELOW", None, 4000)]
    T.ap_dung_chinh_sach(ch)
    assert [d["alt_ft"] for d in ch] == [5300, 3700]
    # AT khong doi
    ch = [diem("xuong", "AT", 2592, 2592), diem("xuong", "AT_OR_BELOW", None, 1476)]
    T.ap_dung_chinh_sach(ch)
    assert [(d["alt_ft"], d["du_tru_ft"]) for d in ch] == [(2592, 0), (1176, 300)]


def test_ap_dung_chinh_sach_toc_do_giam_som_va_giu():
    # STAR vao 280 kt; gioi han 251 tai fix 2, 230 tai fix 4; fix 5 khong ghi
    ch = [diem("xuong"), diem("xuong", spd=251), diem("xuong"), diem("xuong", spd=230), diem("xuong")]
    T.ap_dung_chinh_sach(ch, spd_xuat_hien=280)
    assert [(d["spd_kt"], d["spd_nguon"]) for d in ch] == [
        (251, "giam_toc_som"), (251, "AIP"), (230, "giam_toc_som"), (230, "AIP"), (230, "giu_toc_do")]
    assert [d["spd_aip_kt"] for d in ch] == [None, 251, None, 230, None]
    # toc do vao giu tren cac diem truoc gioi han dau tien; khong co toc do vao -> None (khong bia)
    ch = [diem("xuong"), diem("xuong"), diem("xuong", spd=251)]
    T.ap_dung_chinh_sach(ch, spd_xuat_hien=280)
    assert [(d["spd_kt"], d["spd_nguon"]) for d in ch] == [(280, "xuat_hien"), (251, "giam_toc_som"), (251, "AIP")]
    T.ap_dung_chinh_sach([x := diem("xuong"), diem("xuong")])
    assert x["spd_kt"] is None and x["spd_nguon"] is None
    # gioi han ke tiep cao hon gioi han dang giu -> giu cai thap hon (min)
    ch = [diem("xuong", spd=210), diem("xuong"), diem("xuong", spd=250)]
    T.ap_dung_chinh_sach(ch)
    assert [(d["spd_kt"], d["spd_nguon"]) for d in ch] == [(210, "AIP"), (210, "giu_toc_do"), (250, "AIP")]


def test_ap_dung_chinh_sach_idempotent():
    ch = [diem("xuong", "AT_OR_ABOVE", 12000), diem("xuong", spd=251), diem("xuong", "AT_OR_BELOW", None, 6070), diem("xuong")]
    T.ap_dung_chinh_sach(ch, spd_xuat_hien=280)
    lan1 = copy.deepcopy(ch)
    T.ap_dung_chinh_sach(ch, spd_xuat_hien=280)
    assert ch == lan1
    # ap lai tren chuoi noi dai (STAR -> IAP): phan STAR giu nguyen tru diem cuoi nhan "giam toc som" cho IAP
    noi = ch + [diem("xuong", "AT", 1000, 1000, spd=180)]
    T.ap_dung_chinh_sach(noi, spd_xuat_hien=280)
    assert [d["spd_kt"] for d in noi] == [251, 251, 251, 180, 180] and noi[3]["spd_nguon"] == "giam_toc_som"


def test_muc_tieu_chuoi_legs():
    legs = [({"alt": alt("AT_OR_ABOVE", 3937), "speed": None}, "xuong"),
            ({"alt": alt("BETWEEN", 7054, 8038), "speed": {"type": "AT_OR_BELOW", "kt": 251}}, "xuong"),
            ({"alt": None, "speed": None}, "xuong")]
    mt = T.muc_tieu_chuoi_legs(legs)
    assert [(m["alt_ft"], m["alt_bien"], m["spd_kt"], m["spd_nguon"]) for m in mt] == [
        (4237, "lower", 251, "giam_toc_som"), (7738, "upper", 251, "AIP"), (None, None, 251, "giu_toc_do")]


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
    assert kq["chinh_sach"] == "bien_co_du_tru" and kq["tham_so"] == T.THAM_SO
    d = {x["ten"]: x for x in kq["diem"]}
    assert [x["ten"] for x in kq["diem"]] == ["TAWAN", "DN351", "RW35L", "DN353", "KONGA"]
    assert len(kq["bo_qua"]) == 1 and kq["bo_qua"][0]["path_terminator"] == "CA"
    # TAWAN: bien duoi dang xuong, fix ke tiep (DN351, 1238) thap hon -> 3937 + 500
    assert (d["TAWAN"]["alt_ft"], d["TAWAN"]["alt_bien"], d["TAWAN"]["du_tru_ft"]) == (4437, "lower", 500)
    assert d["TAWAN"]["lower_ft"] == 3937 and d["TAWAN"]["upper_ft"] is None and d["TAWAN"]["alt_type"] == "AT_OR_ABOVE"
    assert d["DN351"]["huong"] == "xuong" and d["DN351"]["alt_ft"] == 1238 and d["DN351"]["alt_bien"] == "giua"   # cua so hep
    assert d["RW35L"]["huong"] == "xuong" and d["RW35L"]["alt_ft"] == 75 and d["RW35L"]["toa_do_nguon"] == "nguong_chc"
    assert d["RW35L"]["can_xac_nhan"] is True
    assert d["DN353"]["huong"] == "len" and d["DN353"]["alt_ft"] == 3300 and d["DN353"]["alt_bien"] == "lower"
    assert d["DN353"]["toa_do_nguon"] == "hien_thi" and d["DN353"]["can_xac_nhan"] is True
    # toc do: 230 tai KONGA (AIP) va giam toc som o DN353; khong co toc do vao -> cac diem truoc None
    assert (d["KONGA"]["spd_kt"], d["KONGA"]["spd_nguon"], d["KONGA"]["spd_aip_kt"]) == (230, "AIP", 230)
    assert (d["DN353"]["spd_kt"], d["DN353"]["spd_nguon"], d["DN353"]["spd_aip_kt"]) == (230, "giam_toc_som", None)
    assert d["TAWAN"]["spd_kt"] is None and d["RW35L"]["spd_kt"] is None
    assert d["KONGA"]["toa_do_nguon"] == "AIP" and d["KONGA"]["can_xac_nhan"] is False
    assert kq["thong_ke"] == {"diem": 5, "bo_qua": 1, "co_toa_do": 5, "toa_do_AIP": 3, "co_alt": 5, "co_spd": 1,
                              "co_spd_engine": 2, "can_xac_nhan": 2}


def test_diem_cua_ptb_toc_do_xuat_hien():
    d = {x["ten"]: x for x in T.diem_cua_ptb(PROC, WPS, spd_xuat_hien=210)["diem"]}
    assert (d["TAWAN"]["spd_kt"], d["TAWAN"]["spd_nguon"]) == (210, "xuat_hien")
    assert (d["RW35L"]["spd_kt"], d["RW35L"]["spd_nguon"]) == (210, "xuat_hien")
    assert (d["DN353"]["spd_kt"], d["DN353"]["spd_nguon"]) == (210, "xuat_hien")    # 210 < 230: giu cai thap hon


def test_diem_khong_toa_do_khong_bia():
    kq = T.diem_cua_ptb(PROC, {})
    d = {x["ten"]: x for x in kq["diem"]}
    assert d["TAWAN"]["lat"] is None and d["TAWAN"]["can_xac_nhan"] and "khong co toa do" in d["TAWAN"]["ly_do"]


def test_khong_che_kich_ban():
    kq = T.diem_cua_ptb(PROC, WPS)
    d = {x["ten"]: x for x in kq["diem"]}
    assert T.khong_che_kich_ban(d["TAWAN"]) == {"alt_ft": 4437, "loai": "toi_thieu", "alt_ft_duoi": 3937, "du_tru_ft": 500, "alt_raw": ""}
    kc = T.khong_che_kich_ban(d["DN351"])
    assert kc["loai"] == "khoang" and kc["alt_ft"] == 1238 and (kc["alt_ft_duoi"], kc["alt_ft_tren"], kc["du_tru_ft"]) == (1000, 1476, 238)
    assert T.khong_che_kich_ban(d["RW35L"]) == {"alt_ft": 75, "loai": "bang", "du_tru_ft": 0, "alt_raw": ""}
    k = T.khong_che_kich_ban(d["KONGA"])
    assert (k["spd_kt"], k["spd_loai"], k["spd_nguon"], k["spd_kt_aip"]) == (230, "toi_da", "AIP", 230)
    k = T.khong_che_kich_ban(d["DN353"])
    assert (k["spd_kt"], k["spd_loai"], k["spd_nguon"]) == (230, "toi_da", "giam_toc_som") and "spd_kt_aip" not in k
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
