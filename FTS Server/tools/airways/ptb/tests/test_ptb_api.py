"""API /api/ptb/* (WebATM/server/ptb_api.py) va bo xuat khong_che kich ban, chay tren du lieu tong hop."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
flask = pytest.importorskip("flask")
import xuat_khong_che_kich_ban as X  # noqa: E402

from WebATM.server import ptb_api  # noqa: E402


def _alt(t, lo=None, hi=None, raw=""):
    return {"type": t, "lower_ft": lo, "upper_ft": hi, "src": {}, "raw": raw}


def _leg(seq, pt, fix, a=None, s=None, role=None):
    return {"seq": seq, "path_terminator": pt, "fix": fix, "fix_role": role, "flyover": False,
            "alt": a, "speed": s, "can_xac_nhan": False}


@pytest.fixture
def data_dir(tmp_path):
    base = tmp_path / "base" / "AIRAC-2026-10-29"
    base.mkdir(parents=True)
    f = {
        "schema_version": "1.0", "icao": "VVXX",
        "layer": {"kind": "base", "id": "AIRAC-2026-10-29", "effective_from": "2026-10-29", "effective_to": None},
        "waypoints": {"TAWAN": {"lat": 15.85, "lon": 108.3}, "DN351": {"lat": 15.95, "lon": 108.2}},
        "procedures": [
            {"id": "VVXX/STAR/HUE 1K", "kind": "STAR", "name": "HUE 1K", "runways": ["35L"], "category": "RNP",
             "status": "published", "source": {"doc": "t", "method": "table", "pages": ["AD2-VVXX-11-1"], "chart_date": "1 JAN 2026"},
             "segments": [{"name": None, "role": "common", "legs": [
                 _leg(10, "IF", "TAWAN", _alt("AT_OR_ABOVE", 3937, None, "+1200")),
                 _leg(20, "TF", "DN351", _alt("BETWEEN", 1000, 1476, "-450 +305"), {"type": "AT_OR_BELOW", "kt": 230, "raw": "-425"}),
                 _leg(30, "TF", "XXTHR", _alt("AT", 75, 75, "@23")),
             ]}]},
        ],
        "holdings": [
            {"id": "VVXX/HOLDING/TAWAN", "fix": "TAWAN", "inbound_mag": 180, "turn": "R", "leg_time_min": [], "leg_dist_km": [],
             "alt": None, "speed": [], "procedures": ["VVXX/STAR/HUE 1K"], "can_xac_nhan": False},
            {"id": "VVXX/HOLDING/NOWHR", "fix": "NOWHR", "inbound_mag": 90, "turn": "L", "leg_time_min": [], "leg_dist_km": [],
             "alt": None, "speed": [], "procedures": [], "can_xac_nhan": False},
        ],
    }
    (base / "VVXX.json").write_text(json.dumps(f), encoding="utf-8")
    sup = tmp_path / "sup" / "SUP-01-2027"
    sup.mkdir(parents=True)
    f2 = {**f, "layer": {"kind": "sup", "id": "SUP-01-2027", "effective_from": "2027-01-01", "effective_to": "2027-02-01", "supersedes": []},
          "waypoints": {}, "procedures": [{**f["procedures"][0], "status": "withdrawn", "segments": []}]}
    (sup / "VVXX.json").write_text(json.dumps(f2), encoding="utf-8")
    return tmp_path


@pytest.fixture
def client(data_dir, tmp_path, monkeypatch):
    monkeypatch.setattr(ptb_api, "require_permission", lambda perm: (lambda fn: fn))
    app = flask.Flask("t")
    ptb_api.register_ptb_routes(app, data_dir=data_dir, geojson_dir=tmp_path / "geo")
    return app.test_client()


def test_airports_va_lop(client):
    j = client.get("/api/ptb/airports").get_json()
    assert j["airports"] == [{"icao": "VVXX", "layers": ["AIRAC-2026-10-29", "SUP-01-2027"]}]
    assert [lop["id"] for lop in j["layers"]] == ["AIRAC-2026-10-29", "SUP-01-2027"]


def test_tap_hieu_luc_theo_ngay(client):
    j = client.get("/api/ptb/VVXX?date=2026-12-09").get_json()
    assert j["layers"] == ["AIRAC-2026-10-29"] and len(j["procedures"]) == 1 and j["withdrawn"] == []
    p = j["procedures"][0]
    assert (p["legs"], p["legs_alt"], p["legs_speed"]) == (3, 3, 1)
    # Toa do fix vong cho: TAWAN co trong waypoint list AIP; NOWHR khong co o dau -> bo qua, khong bia.
    assert j["waypoints"] == 2 and len(j["holdings"]) == 2
    assert j["holding_fixes"] == {"TAWAN": {"lat": 15.85, "lon": 108.3, "src": "AIP", "can_xac_nhan": False}}
    j = client.get("/api/ptb/VVXX?date=2027-01-15").get_json()
    assert j["layers"] == ["AIRAC-2026-10-29", "SUP-01-2027"] and j["procedures"] == [] and len(j["withdrawn"]) == 1
    r = client.get("/api/ptb/VVXX?date=2026-01-01")
    assert r.status_code == 404
    r = client.get("/api/ptb/VVXX?date=hom-nay")
    assert r.status_code == 400
    r = client.get("/api/ptb/VVYY?date=2026-12-09")
    assert r.status_code == 404


def test_procedure_targets_theo_chinh_sach(client):
    r = client.get("/api/ptb/VVXX/procedures/STAR/HUE 1K?date=2026-12-09")
    assert r.status_code == 200
    j = r.get_json()
    assert j["procedure"]["id"] == "VVXX/STAR/HUE 1K" and j["procedure"]["lineage"]["layer_id"] == "AIRAC-2026-10-29"
    d = {x["ten"]: x for x in j["targets"]["diem"]}
    assert j["targets"]["chinh_sach"] == "bien_co_du_tru" and j["targets"]["tham_so"]["du_tru_ft"] == 300
    # TAWAN: bien duoi dang xuong, fix ke tiep thap hon -> +500; DN351: cua so 476 ft < 600 -> trung diem
    assert (d["TAWAN"]["alt_ft"], d["TAWAN"]["alt_bien"], d["TAWAN"]["du_tru_ft"]) == (4437, "lower", 500)
    assert (d["DN351"]["alt_ft"], d["DN351"]["alt_bien"], d["DN351"]["spd_kt"], d["DN351"]["spd_nguon"]) == (1238, "giua", 230, "AIP")
    assert (d["TAWAN"]["spd_kt"], d["TAWAN"]["spd_nguon"]) == (230, "giam_toc_som")
    assert d["XXTHR"]["lat"] is None and d["XXTHR"]["can_xac_nhan"] is True
    r = client.get("/api/ptb/VVXX/procedures/STAR/HUE 1K?date=2027-01-15")
    assert r.status_code == 404 and r.get_json()["withdrawn"] is True
    r = client.get("/api/ptb/VVXX/procedures/SID/KHONG CO?date=2026-12-09")
    assert r.status_code == 404 and r.get_json()["withdrawn"] is False


def test_history_va_policy(client):
    j = client.get("/api/ptb/VVXX/history/STAR/HUE 1K").get_json()
    assert [(h["layer_id"], h["status"]) for h in j["history"]] == [("AIRAC-2026-10-29", "published"), ("SUP-01-2027", "withdrawn")]
    j = client.get("/api/ptb/policy").get_json()
    assert j["chinh_sach"] == "bien_co_du_tru" and j["tham_so"] == {"du_tru_ft": 300, "du_tru_bien_duoi_truoc_xuong_ft": 500}


def test_xuat_khong_che_kich_ban(data_dir, tmp_path):
    kq = X.xuat("VVXX", "2026-12-09", data_dir=data_dir, geojson_dir=tmp_path / "geo", nguong={"XXTHR": (16.0, 108.0)})
    assert kq["tong"] == {"ptb": 1, "diem": 3, "co_khong_che": 3, "can_xac_nhan": 1, "khong_toa_do": 0}
    p = kq["phuong_thuc"]["VVXX/STAR/HUE 1K"]
    assert p["lineage"]["layer_id"] == "AIRAC-2026-10-29" and p["chang_bo_qua"] == []
    d = {x["ten"]: x for x in p["diem"]}
    assert kq["_nguon"]["chinh_sach_bien"] == "bien_co_du_tru" and kq["_nguon"]["tham_so"]["du_tru_ft"] == 300
    assert d["TAWAN"]["khong_che"] == {"alt_ft": 4437, "loai": "toi_thieu", "alt_ft_duoi": 3937, "du_tru_ft": 500, "alt_raw": "+1200",
                                       "spd_kt": 230, "spd_loai": "toi_da", "spd_nguon": "giam_toc_som"}
    assert d["DN351"]["khong_che"] == {"alt_ft": 1238, "loai": "khoang", "alt_ft_duoi": 1000, "alt_ft_tren": 1476, "du_tru_ft": 238,
                                       "alt_raw": "-450 +305", "spd_kt": 230, "spd_loai": "toi_da", "spd_nguon": "AIP", "spd_kt_aip": 230}
    assert d["XXTHR"]["khong_che"] == {"alt_ft": 75, "loai": "bang", "du_tru_ft": 0, "alt_raw": "@23",
                                       "spd_kt": 230, "spd_loai": "toi_da", "spd_nguon": "giu_toc_do"}
    assert d["XXTHR"]["toa_do_nguon"] == "nguong_chc" and d["XXTHR"]["can_xac_nhan"] is True
    # loc theo loai/ten
    assert X.xuat("VVXX", "2026-12-09", kinds=["SID"], data_dir=data_dir, geojson_dir=tmp_path / "geo")["tong"]["ptb"] == 0
    assert X.xuat("VVXX", "2026-12-09", names=["hue 1k"], data_dir=data_dir, geojson_dir=tmp_path / "geo")["tong"]["ptb"] == 1
