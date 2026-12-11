"""REST API doc du lieu PTB chuan (`FTS Server/data/ptb`) qua resolver lop base + SUP.

    GET /api/ptb/airports                         san bay co du lieu + cac lop (base/SUP)
    GET /api/ptb/<icao>?date=YYYY-MM-DD           tap hieu luc tai ngay: danh sach PTB, holding, lop
    GET /api/ptb/<icao>/procedures/<kind>/<name>?date=  mot PTB day du + diem co toa do & muc tieu engine
    GET /api/ptb/<icao>/history/<kind>/<name>     PTB do o lop nao, trang thai gi, tu ngay nao
    GET /api/ptb/policy                           chinh sach dua rang buoc co dau vao engine

`date` mac dinh = hom nay (UTC). Quyen: `aixm.read` (du lieu hang khong, cung nhom voi AIXM).
Chi doc; khong ghi file. Loi du lieu lop (PtbDataError) -> 500 kem thong diep.
"""
from __future__ import annotations

import datetime as _dt
from pathlib import Path

from flask import Flask, jsonify, request

from .auth_manager import require_permission
from .ptb_resolver import (
    DATA_DIR,
    PtbDataError,
    lich_su,
    liet_ke_lop,
    san_bay_co_du_lieu,
    tap_hieu_luc,
)
from .ptb_targets import (
    CHINH_SACH,
    CHINH_SACH_MO_TA,
    THAM_SO,
    diem_cua_ptb,
    doc_diem_hien_thi,
)

GEOJSON_DIR = Path(__file__).resolve().parents[1] / "static" / "data" / "vatm_kmz" / "procedures_by_airport"


def _ngay() -> tuple[_dt.date | None, str | None]:
    s = request.args.get("date")
    if not s:
        return _dt.datetime.now(_dt.UTC).date(), None
    try:
        return _dt.date.fromisoformat(s), None
    except ValueError:
        return None, f"date khong hop le: {s!r} (YYYY-MM-DD)"


def _tom_tat_ptb(p: dict) -> dict:
    legs = [lg for s in p.get("segments", []) for lg in s.get("legs", [])]
    return {
        "id": p["id"], "kind": p["kind"], "name": p["name"], "runways": p.get("runways", []),
        "category": p.get("category"), "nav_spec": p.get("nav_spec"), "status": p.get("status"),
        "segments": len(p.get("segments", [])), "legs": len(legs),
        "legs_alt": sum(1 for lg in legs if lg.get("alt")), "legs_speed": sum(1 for lg in legs if lg.get("speed")),
        "can_xac_nhan": bool(p.get("can_xac_nhan")) or any(lg.get("can_xac_nhan") for lg in legs),
        "source": p.get("source"), "lineage": p.get("lineage"),
    }


def _toa_do_fix_vong_cho(holdings: list[dict], waypoints: dict, geojson_path: Path) -> dict:
    """fix vong cho -> {lat, lon, src}: tu waypoint list AIP, khong co thi tu hinh hoc hien thi
    (src "hien_thi", can_xac_nhan); khong co o dau thi bo qua (khong bia toa do)."""
    ket_qua: dict[str, dict] = {}
    diem_phu: dict | None = None
    for h in holdings:
        fix = h.get("fix")
        if not fix or fix in ket_qua:
            continue
        w = waypoints.get(fix)
        if w and w.get("lat") is not None:
            ket_qua[fix] = {"lat": w["lat"], "lon": w["lon"], "src": "AIP", "can_xac_nhan": False}
            continue
        if diem_phu is None:
            diem_phu = doc_diem_hien_thi(geojson_path)
        if fix in diem_phu:
            lat, lon = diem_phu[fix]
            ket_qua[fix] = {"lat": lat, "lon": lon, "src": "hien_thi", "can_xac_nhan": True}
    return ket_qua


def _lop_json(lop) -> dict:
    return {
        "kind": lop.kind, "id": lop.id, "effective_from": lop.effective_from.isoformat(),
        "effective_to": lop.effective_to.isoformat() if lop.effective_to else None,
        "supersedes": list(lop.supersedes), "icaos": list(lop.icaos),
    }


def register_ptb_routes(app: Flask, data_dir: Path = DATA_DIR, geojson_dir: Path = GEOJSON_DIR) -> None:
    @app.route("/api/ptb/policy", methods=["GET"])
    @require_permission("aixm.read")
    def ptb_policy():
        return jsonify({"chinh_sach": CHINH_SACH, "mo_ta": CHINH_SACH_MO_TA, "tham_so": THAM_SO})

    @app.route("/api/ptb/airports", methods=["GET"])
    @require_permission("aixm.read")
    def ptb_airports():
        try:
            lops = liet_ke_lop(data_dir)
            icaos = san_bay_co_du_lieu(data_dir)
        except PtbDataError as e:
            return jsonify({"error": str(e)}), 500
        return jsonify({
            "airports": [{"icao": i, "layers": [lop.id for lop in lops if i in lop.icaos]} for i in icaos],
            "layers": [_lop_json(lop) for lop in lops],
        })

    @app.route("/api/ptb/<icao>", methods=["GET"])
    @require_permission("aixm.read")
    def ptb_airport(icao: str):
        ngay, err = _ngay()
        if err:
            return jsonify({"error": err}), 400
        try:
            t = tap_hieu_luc(icao, ngay, data_dir)
        except PtbDataError as e:
            return jsonify({"error": str(e)}), 500
        if t.base is None and not t.sups:
            return jsonify({"error": f"khong co du lieu PTB cho {icao.upper()} tai {ngay.isoformat()}"}), 404
        return jsonify({
            "icao": t.icao, "date": t.ngay.isoformat(), "layers": t.lop,
            "procedures": [_tom_tat_ptb(p) for p in t.procedures],
            "withdrawn": [_tom_tat_ptb(p) for p in t.rut],
            "holdings": t.holdings, "waypoints": len(t.waypoints),
            # Toa do cac fix vong cho (trang Tuyen bay SID/STAR ve vi tri vong cho). Them sau,
            # khong doi `waypoints` (van la so dem) de giu tuong thich voi client cu.
            "holding_fixes": _toa_do_fix_vong_cho(t.holdings, t.waypoints,
                                                  geojson_dir / f"vatm_procedures_{t.icao}.geojson"),
        })

    @app.route("/api/ptb/<icao>/procedures/<kind>/<path:name>", methods=["GET"])
    @require_permission("aixm.read")
    def ptb_procedure(icao: str, kind: str, name: str):
        ngay, err = _ngay()
        if err:
            return jsonify({"error": err}), 400
        try:
            t = tap_hieu_luc(icao, ngay, data_dir)
        except PtbDataError as e:
            return jsonify({"error": str(e)}), 500
        pid = f"{icao.upper()}/{kind.upper()}/{name.upper()}"
        p = t.ptb(pid)
        if p is None:
            return jsonify({"error": f"khong co {pid} tai {ngay.isoformat()}", "withdrawn": any(r["id"] == pid for r in t.rut)}), 404
        diem_phu = doc_diem_hien_thi(geojson_dir / f"vatm_procedures_{icao.upper()}.geojson")
        return jsonify({"date": t.ngay.isoformat(), "layers": t.lop, "procedure": p,
                        "targets": diem_cua_ptb(p, t.waypoints, diem_phu)})

    @app.route("/api/ptb/<icao>/history/<kind>/<path:name>", methods=["GET"])
    @require_permission("aixm.read")
    def ptb_history(icao: str, kind: str, name: str):
        pid = f"{icao.upper()}/{kind.upper()}/{name.upper()}"
        try:
            hs = lich_su(icao, pid, data_dir)
        except PtbDataError as e:
            return jsonify({"error": str(e)}), 500
        return jsonify({"id": pid, "history": hs})
