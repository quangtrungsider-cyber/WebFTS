"""Test ptb_resolver: ghep lop base + SUP theo ngay (README muc 6).

Nap module truc tiep tu file de khong keo theo WebATM/server/__init__ (Flask).
Du lieu tong hop trong thu muc tam; moi file duoc kiem tra qua kiem_tra_schema
de chac chan fixture dung schema that.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
sys.path.insert(0, str(HERE.parent))
import kiem_tra_schema  # noqa: E402

_spec = importlib.util.spec_from_file_location("ptb_resolver", REPO / "WebATM" / "server" / "ptb_resolver.py")
res = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
sys.modules["ptb_resolver"] = res  # dataclasses can module trong sys.modules
_spec.loader.exec_module(res)


def leg(seq: int, fix: str, alt_ft: int | None = None) -> dict:
    alt = None
    if alt_ft is not None:
        m = round(alt_ft / 3.28084)
        alt = {"type": "AT_OR_ABOVE", "lower_ft": round(m * 3.28084), "upper_ft": None,
               "src": {"lower": {"value": m, "unit": "m"}, "upper": None}, "raw": f"+{m}"}
    return {"seq": seq, "path_terminator": "TF", "fix": fix, "flyover": False, "alt": alt, "speed": None,
            "raw": {"fix": fix, "alt": alt["raw"] if alt else "-", "speed": "-"}}


def proc(icao: str, kind: str, name: str, fixes: list[str], status: str = "published", alt_ft: int | None = None) -> dict:
    segs = [] if status == "withdrawn" else [{"name": None, "role": "common", "legs": [leg(10 * (i + 1), f, alt_ft) for i, f in enumerate(fixes)]}]
    return {"id": f"{icao}/{kind}/{name}", "kind": kind, "name": name, "runways": ["35L"], "nav_spec": "RNP 1",
            "category": "RNP", "status": status, "source": {"doc": "test", "method": "table", "pages": ["p1"]},
            "segments": segs, "can_xac_nhan": False}


def holding(icao: str, fix: str, kt: int = 229) -> dict:
    return {"id": f"{icao}/HOLDING/{fix}", "fix": fix, "inbound_mag": 230, "turn": "R",
            "leg_time_min": [{"value": 1, "when": {"fl_op": "<=", "fl": 140}}], "leg_dist_km": [], "alt": None,
            "speed": [{"type": "AT_OR_BELOW", "kt": kt, "src": {"value": round(kt / 0.539957), "unit": "km/h"}, "raw": "-425"}],
            "source": {"doc": "test", "method": "table", "pages": ["p1"]}, "raw": {}, "can_xac_nhan": False}


def file_(icao: str, kind: str, lid: str, tu: str, den: str | None, procs: list[dict], holds: list[dict] | None = None,
          wps: dict | None = None, supersedes: list[str] | None = None) -> dict:
    lay = {"kind": kind, "id": lid, "source_doc": "test", "effective_from": tu, "effective_to": den}
    if supersedes:
        lay["supersedes"] = supersedes
    wps = wps or {}
    for p in procs:
        for s in p["segments"]:
            for lg in s["legs"]:
                wps.setdefault(lg["fix"], {"lat": 16.0, "lon": 108.0, "src": ["p1"]})
    return {"schema_version": "1.0", "icao": icao, "layer": lay,
            "generated": {"tool": "test", "at": "2026-12-08T00:00:00Z"},
            "waypoints": wps, "procedures": procs, "holdings": holds or []}


def ghi(root: Path, kind: str, lid: str, icao: str, data: dict) -> Path:
    d = root / kind / lid
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{icao}.json"
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return f


@pytest.fixture
def du_lieu(tmp_path: Path) -> Path:
    # base 1: AIRAC 2026-10-01 ; base 2: AIRAC 2026-10-29 (moi hon) ; VVDN co ca hai
    ghi(tmp_path, "base", "AIRAC-2026-10-01", "VVDN", file_("VVDN", "base", "AIRAC-2026-10-01", "2026-10-01", None,
        [proc("VVDN", "STAR", "HUE 2K", ["HUE", "HINTA"], alt_ft=9022), proc("VVDN", "SID", "CU 1A", ["A", "B"])],
        [holding("VVDN", "HUE")]))
    ghi(tmp_path, "base", "AIRAC-2026-10-29", "VVDN", file_("VVDN", "base", "AIRAC-2026-10-29", "2026-10-29", None,
        [proc("VVDN", "STAR", "HUE 2K", ["HUE", "HINTA", "DN369"], alt_ft=9022), proc("VVDN", "SID", "CU 1A", ["A", "B"]),
         proc("VVDN", "IAP", "RNP Z 35L", ["CADAS", "RW35L"])],
        [holding("VVDN", "HUE")]))
    # SUP A: 2026-11-15 .. 2027-01-15 -- sua HUE 2K (them chang), rut CU 1A, them holding moi
    ghi(tmp_path, "sup", "SUP-A12-2026", "VVDN", file_("VVDN", "sup", "SUP-A12-2026", "2026-11-15", "2027-01-15",
        [proc("VVDN", "STAR", "HUE 2K", ["HUE", "HINTA", "DN369", "DN370"], alt_ft=9022),
         proc("VVDN", "SID", "CU 1A", [], status="withdrawn")],
        [holding("VVDN", "HINTA", kt=240)]))
    # SUP B: 2026-12-01 .. 2026-12-20 -- chong len SUP A, sua HUE 2K lan nua (moi hon -> thang)
    ghi(tmp_path, "sup", "SUP-B03-2026", "VVDN", file_("VVDN", "sup", "SUP-B03-2026", "2026-12-01", "2026-12-20",
        [proc("VVDN", "STAR", "HUE 2K", ["HUE", "DN369"], alt_ft=9022)]))
    # VVLT: chi co SUP, khong co base
    ghi(tmp_path, "sup", "SUP-C01-2026", "VVLT", file_("VVLT", "sup", "SUP-C01-2026", "2026-06-01", None,
        [proc("VVLT", "SID", "LT 1A", ["X", "Y"])]))
    return tmp_path


def test_fixture_dung_schema(du_lieu: Path):
    schema = json.loads(kiem_tra_schema.SCHEMA.read_text(encoding="utf-8"))
    v = kiem_tra_schema.jsonschema.Draft202012Validator(schema, format_checker=kiem_tra_schema.jsonschema.FormatChecker())
    for f in du_lieu.rglob("*.json"):
        assert kiem_tra_schema.kiem_tra_file(f, v) == [], f


def test_liet_ke_lop(du_lieu: Path):
    lops = res.liet_ke_lop(du_lieu)
    assert [(x.kind, x.id, tuple(x.icaos)) for x in lops] == [
        ("base", "AIRAC-2026-10-01", ("VVDN",)), ("base", "AIRAC-2026-10-29", ("VVDN",)),
        ("sup", "SUP-A12-2026", ("VVDN",)), ("sup", "SUP-B03-2026", ("VVDN",)), ("sup", "SUP-C01-2026", ("VVLT",))]
    assert res.san_bay_co_du_lieu(du_lieu) == ["VVDN", "VVLT"]


def test_truoc_moi_lop(du_lieu: Path):
    t = res.tap_hieu_luc("VVDN", "2026-09-01", du_lieu)
    assert t.base is None and t.sups == [] and t.procedures == []


def test_base_cu_roi_base_moi(du_lieu: Path):
    t = res.tap_hieu_luc("vvdn", date(2026, 10, 15), du_lieu)
    assert t.base.id == "AIRAC-2026-10-01" and t.lop == ["AIRAC-2026-10-01"]
    assert len(t.ptb("VVDN/STAR/HUE 2K")["segments"][0]["legs"]) == 2
    t = res.tap_hieu_luc("VVDN", "2026-11-01", du_lieu)
    assert t.base.id == "AIRAC-2026-10-29"
    assert [p["id"] for p in t.procedures] == ["VVDN/SID/CU 1A", "VVDN/STAR/HUE 2K", "VVDN/IAP/RNP Z 35L"]
    assert all(p["lineage"] == {"layer_id": "AIRAC-2026-10-29", "kind": "base", "file": "base/AIRAC-2026-10-29/VVDN.json"} for p in t.procedures)


def test_sup_ghi_de_va_rut(du_lieu: Path):
    t = res.tap_hieu_luc("VVDN", "2026-11-20", du_lieu)
    assert t.lop == ["AIRAC-2026-10-29", "SUP-A12-2026"]
    hue = t.ptb("VVDN/STAR/HUE 2K")
    assert len(hue["segments"][0]["legs"]) == 4 and hue["lineage"]["layer_id"] == "SUP-A12-2026"
    assert t.ptb("VVDN/SID/CU 1A") is None
    assert [r["id"] for r in t.rut] == ["VVDN/SID/CU 1A"] and t.rut[0]["lineage"]["layer_id"] == "SUP-A12-2026"
    # PTB base khong bi SUP dong den van con, lineage base
    assert t.ptb("VVDN/IAP/RNP Z 35L")["lineage"]["kind"] == "base"
    # holding: base + SUP
    assert [h["id"] for h in t.holdings] == ["VVDN/HOLDING/HINTA", "VVDN/HOLDING/HUE"]
    assert t.holding("VVDN/HOLDING/HINTA")["speed"][0]["kt"] == 240
    # waypoint SUP them vao
    assert "DN370" in t.waypoints


def test_hai_sup_chong_nhau_moi_hon_thang(du_lieu: Path):
    t = res.tap_hieu_luc("VVDN", "2026-12-10", du_lieu)
    assert t.lop == ["AIRAC-2026-10-29", "SUP-A12-2026", "SUP-B03-2026"]
    hue = t.ptb("VVDN/STAR/HUE 2K")
    assert [lg["fix"] for lg in hue["segments"][0]["legs"]] == ["HUE", "DN369"]
    assert hue["lineage"]["layer_id"] == "SUP-B03-2026"
    assert t.ptb("VVDN/SID/CU 1A") is None  # SUP A van rut


def test_sup_het_han(du_lieu: Path):
    t = res.tap_hieu_luc("VVDN", "2026-12-20", du_lieu)  # effective_to la ngay dau tien KHONG con hieu luc
    assert t.lop == ["AIRAC-2026-10-29", "SUP-A12-2026"]
    t = res.tap_hieu_luc("VVDN", "2027-02-01", du_lieu)
    assert t.lop == ["AIRAC-2026-10-29"]
    assert t.ptb("VVDN/SID/CU 1A") is not None and t.rut == []


def test_san_bay_chi_co_sup(du_lieu: Path):
    t = res.tap_hieu_luc("VVLT", "2026-12-08", du_lieu)
    assert t.base is None and t.lop == ["SUP-C01-2026"]
    assert [p["id"] for p in t.procedures] == ["VVLT/SID/LT 1A"]
    assert res.tap_hieu_luc("VVLT", "2026-01-01", du_lieu).procedures == []


def test_supersedes(du_lieu: Path):
    ghi(du_lieu, "sup", "SUP-D01-2026", "VVDN", file_("VVDN", "sup", "SUP-D01-2026", "2026-12-05", None,
        [proc("VVDN", "STAR", "HUE 2K", ["HUE"], alt_ft=9022)], supersedes=["SUP-A12-2026"]))
    t = res.tap_hieu_luc("VVDN", "2026-12-10", du_lieu)
    assert t.lop == ["AIRAC-2026-10-29", "SUP-B03-2026", "SUP-D01-2026"]
    # SUP A bi thay the: lenh rut CU 1A cua no khong con
    assert t.ptb("VVDN/SID/CU 1A") is not None
    assert t.ptb("VVDN/STAR/HUE 2K")["lineage"]["layer_id"] == "SUP-D01-2026"


def test_lich_su(du_lieu: Path):
    ls = res.lich_su("VVDN", "VVDN/SID/CU 1A", du_lieu)
    assert [(x["layer_id"], x["status"]) for x in ls] == [
        ("AIRAC-2026-10-01", "published"), ("AIRAC-2026-10-29", "published"), ("SUP-A12-2026", "withdrawn")]


def test_lop_khong_nhat_quan(du_lieu: Path):
    d = file_("VVCR", "base", "AIRAC-2026-10-29", "2026-10-30", None, [proc("VVCR", "SID", "Z 1A", ["Q"])])
    ghi(du_lieu, "base", "AIRAC-2026-10-29", "VVCR", d)
    with pytest.raises(res.PtbDataError):
        res.liet_ke_lop(du_lieu)
