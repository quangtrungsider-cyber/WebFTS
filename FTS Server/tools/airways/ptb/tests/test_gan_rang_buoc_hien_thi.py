"""Gan rang buoc PTB chuan vao geojson hien thi (gan_rang_buoc_hien_thi.py) tren du lieu tong hop."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gan_rang_buoc_hien_thi as G  # noqa: E402


def _alt(t, lo=None, hi=None, raw="", unit="m", lo_m=None, hi_m=None):
    src = {"lower": {"value": lo_m, "unit": unit} if lo_m is not None else None,
           "upper": {"value": hi_m, "unit": unit} if hi_m is not None else None}
    return {"type": t, "lower_ft": lo, "upper_ft": hi, "src": src, "raw": raw}


def _leg(seq, pt, fix, a=None, s=None, role=None, cxn=False):
    return {"seq": seq, "path_terminator": pt, "fix": fix, "fix_role": role, "flyover": False,
            "alt": a, "speed": s, "can_xac_nhan": cxn}


def _line(kind, proc, name):
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[108, 15], [108.1, 15.1]]},
            "properties": {"id": f"f_{name}", "name": name, "procedure_type": kind, "procedure_name": proc, "airport_icao": "VVXX"}}


def _setup(tmp_path):
    base = tmp_path / "ptb" / "base" / "AIRAC-2026-10-29"
    base.mkdir(parents=True)
    f = {
        "schema_version": "1.0", "icao": "VVXX",
        "layer": {"kind": "base", "id": "AIRAC-2026-10-29", "effective_from": "2026-10-29", "effective_to": None},
        "waypoints": {},
        "procedures": [
            {"id": "VVXX/STAR/HUE 1K", "kind": "STAR", "name": "HUE 1K", "runways": ["35L"], "category": "RNP", "status": "published",
             "source": {"doc": "t", "method": "table", "pages": ["AD2-VVXX-11-1"], "chart_date": "1 JAN 2026"},
             "segments": [{"name": None, "role": "common", "legs": [
                 _leg(10, "IF", "TAWAN", _alt("AT_OR_ABOVE", 3937, None, "+1200", lo_m=1200)),
                 _leg(20, "TF", "DN351", _alt("BETWEEN", 7054, 8038, "-2450 +2150", lo_m=2150, hi_m=2450),
                      {"type": "AT_OR_BELOW", "kt": 251, "src": {"value": 465, "unit": "km/h"}, "raw": "-465"}),
                 _leg(30, "TF", "CADAS"),
                 _leg(40, "CF", "DOTEN", _alt("AT", 6070, 6070, "@1850", lo_m=1850, hi_m=1850), cxn=True),
             ]}]},
            {"id": "VVXX/IAP/RNP Z 35L", "kind": "IAP", "name": "RNP Z 35L", "runways": ["35L"], "category": "RNP", "status": "published",
             "source": {"doc": "t", "method": "table", "pages": ["AD2-VVXX-13-1"], "chart_date": None},
             "segments": [
                 {"name": None, "role": "initial", "legs": [
                     _leg(10, "IF", "CADAS", _alt("AT_OR_ABOVE", 2592, None, "+790", lo_m=790)),
                     _leg(20, "TF", "DN352", _alt("AT_OR_BELOW", None, 1476, "-450", hi_m=450)),
                     _leg(30, "TF", "RW35L", _alt("AT", 75, 75, "@23", lo_m=23, hi_m=23), role="MAPT"),
                 ]},
                 {"name": "MISSED APPROACH", "role": "missed", "legs": [
                     _leg(40, "CA", None, _alt("AT_OR_ABOVE", 1312, None, "+400", lo_m=400)),
                     _leg(50, "DF", "KONGA", _alt("BETWEEN", 3000, 4000, "-1220 +915", lo_m=915, hi_m=1220)),
                 ]},
             ]},
        ],
        "holdings": [
            {"id": "VVXX/HOLDING/KONGA", "fix": "KONGA", "alt": _alt("AT_OR_ABOVE", 3937, None, "+1200", lo_m=1200),
             "speed": [{"type": "AT_OR_BELOW", "kt": 230, "src": {"value": 425, "unit": "km/h"}, "raw": "-425 <= FL140", "when": {"fl_op": "<=", "fl": 140}},
                       {"type": "AT_OR_BELOW", "kt": 240, "src": {"value": 445, "unit": "km/h"}, "raw": "-445 > FL140", "when": {"fl_op": ">", "fl": 140}}]},
        ],
    }
    (base / "VVXX.json").write_text(json.dumps(f), encoding="utf-8")
    geo = tmp_path / "geo"
    geo.mkdir()
    g = {"type": "FeatureCollection", "features": [
        _line("STAR", "HUE 1K", "TAWAN-DN351"),      # start_* tu IF TAWAN, end tu TF DN351 (BETWEEN + speed)
        _line("STAR", "HUE 1K", "DN351-CADAS"),      # TF CADAS khong rang buoc -> fallback IF CADAS? (IF o PTB khac -> khong)
        _line("STAR", "HUE 1K", "CF DOTEN"),         # CF + fix, can_xac_nhan
        _line("STAR", "HUE 1K", "Area"),             # khong hieu -> bo qua
        _line("IAP", "RNP 35LZ", "CADAS-DN352-#1"),  # ten dao 'RNP 35LZ' -> 'RNP Z 35L'; hau to -#1
        _line("IAP", "RNP 35LZ", "DN352-THR"),       # THR -> RW35L
        _line("IAP", "RNP 35LZ", "CA"),              # path khong fix, alt +400 (missed) -> target bien duoi
        _line("IAP", "RNP 35LZ", "DF KONGA"),        # BETWEEN sau MAPT -> target bien duoi
        {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[108, 15], [108.1, 15.1]]},
         "properties": {"id": "h", "name": "Holding KONGA", "procedure_type": "HOLDING", "procedure_name": "Holding KONGA", "airport_icao": "VVXX",
                        "alt_ft": 1, "perf_src": "cu"}},   # thuoc tinh cu phai bi xoa roi gan lai
        _line("SID", "KHONG CO", "A-B"),
    ]}
    (geo / "vatm_procedures_VVXX.geojson").write_text(json.dumps(g), encoding="utf-8")
    return tmp_path / "ptb", geo


def test_gan_mot_san_bay(tmp_path):
    data_dir, geo = _setup(tmp_path)
    g, bc = G.gan_mot_san_bay("VVXX", "2026-12-09", {"alias": {}}, geojson_dir=geo, data_dir=data_dir)
    pr = {f["properties"]["name"]: f["properties"] for f in g["features"]}
    assert bc["ptb_aip"] == 2 and bc["ptb_khop"] == 2 and bc["ptb_khong_khop"] == []
    assert bc["lop"] == ["AIRAC-2026-10-29"]
    p = pr["TAWAN-DN351"]
    assert (p["start_fix"], p["start_alt_ft"], p["start_alt_m"], p["start_alt_type"]) == ("TAWAN", 3937, 1200, "AT_OR_ABOVE")
    assert (p["end_fix"], p["alt_type"], p["alt_ft"], p["alt_lower_ft"], p["alt_upper_ft"], p["alt_m"]) == ("DN351", "BETWEEN", 7054, 7054, 8038, 2150)
    assert (p["speed_kt"], p["speed_kmh"], p["speed_type"]) == (251, 465, "AT_OR_BELOW")
    # STAR: xuong -> bien tren - 300 (chinh sach bien co du tru, Phase 7)
    assert (p["target_alt_ft"], p["target_alt_bound"], p["target_alt_reserve_ft"], p["perf_policy"]) == (7738, "upper", 300, "bien_co_du_tru")
    assert (p["target_spd_kt"], p["target_spd_src"]) == (251, "AIP")
    assert p["perf_src"] == "AIRAC-2026-10-29 AD2-VVXX-11-1, 1 JAN 2026"
    assert "end_fix" not in pr["DN351-CADAS"]          # CADAS khong rang buoc trong HUE 1K
    assert pr["CF DOTEN"]["alt_ft"] == 6070 and pr["CF DOTEN"]["target_alt_bound"] == "AT" and pr["CF DOTEN"]["perf_can_xac_nhan"] is True
    assert (pr["CF DOTEN"]["target_alt_ft"], pr["CF DOTEN"]["target_alt_reserve_ft"]) == (6070, 0)
    assert (pr["CF DOTEN"]["target_spd_kt"], pr["CF DOTEN"]["target_spd_src"]) == (251, "giu_toc_do")   # giu 251 tu DN351
    assert "end_fix" not in pr["Area"]
    q = pr["CADAS-DN352-#1"]
    assert (q["start_fix"], q["start_alt_ft"]) == ("CADAS", 2592)
    assert (q["end_fix"], q["alt_type"], q["alt_ft"], q["target_alt_ft"], q["target_alt_bound"]) == ("DN352", "AT_OR_BELOW", 1476, 1176, "upper")
    assert "target_spd_kt" not in q                    # RNP Z 35L khong co gioi han toc do nao -> khong bia
    assert (pr["DN352-THR"]["end_fix"], pr["DN352-THR"]["alt_ft"]) == ("RW35L", 75)
    assert (pr["CA"]["alt_ft"], pr["CA"]["target_alt_ft"], pr["CA"]["target_alt_bound"]) == (1312, 1612, "lower")
    assert (pr["DF KONGA"]["alt_type"], pr["DF KONGA"]["target_alt_ft"], pr["DF KONGA"]["target_alt_bound"]) == ("BETWEEN", 3300, "lower")
    h = pr["Holding KONGA"]
    assert (h["alt_ft"], h["alt_type"], h["speed_raw"]) == (3937, "AT_OR_ABOVE", "-425 <= FL140 | -445 > FL140")
    assert "speed_kt" not in h and h["perf_src"] == "AIRAC-2026-10-29 holding VVXX/HOLDING/KONGA"
    assert "end_fix" not in pr["A-B"]
    assert bc["chang_gan"] == 6 and bc["chang_dau_gan"] == 2 and bc["holding_gan"] == 1 and bc["mo_ho"] == []
    assert bc["rang_buoc_khong_gan"] == []


def test_chay_lai_cho_cung_ket_qua(tmp_path):
    data_dir, geo = _setup(tmp_path)
    g1, _ = G.gan_mot_san_bay("VVXX", "2026-12-09", {"alias": {}}, geojson_dir=geo, data_dir=data_dir)
    G.ghi_geojson(geo / "vatm_procedures_VVXX.geojson", g1)
    g2, _ = G.gan_mot_san_bay("VVXX", "2026-12-09", {"alias": {}}, geojson_dir=geo, data_dir=data_dir)
    assert g1 == g2


def test_feature_key_va_fix_tuong_duong():
    assert G.feature_key("BM411-BM412") == (None, "BM412")
    assert G.feature_key("CF BM411") == ("CF", "BM411")
    assert G.feature_key("VI") == ("VI", None)
    assert G.feature_key("THX-IF13-#2") == (None, "IF13")
    assert G.feature_key("Area") == ("?", None)
    legs = [(_leg(1, "TF", "RW11"), "xuong", None), (_leg(2, "TF", "DH401"), "xuong", None)]
    assert G.fix_tuong_duong("THR", legs) == "RW11"
    assert G.fix_tuong_duong("RWY11", legs) == "RW11"
    assert G.fix_tuong_duong("DH401", legs) == "DH401"
    legs2 = legs + [(_leg(3, "TF", "RW29"), "xuong", None)]
    assert G.fix_tuong_duong("THR", legs2) == "THR"       # hai nguong -> khong doan
    assert G.fix_tuong_duong("RWY29", legs2) == "RW29"
    assert G.bien_the_iap("RNP 26Z") == "RNP Z 26" and G.bien_the_iap("RNP 08ZY") is None and G.bien_the_iap("ILS Y 28") is None
