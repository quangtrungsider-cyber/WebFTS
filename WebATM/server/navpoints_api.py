"""Tim kiem diem dan duong toan cuc — san bay, lo diem duong bay, diem phuong thuc.

Truoc 28/12/2026 o tren thanh tieu de chi tim duoc SAN BAY theo ma ICAO/IATA,
va danh sach san bay do go cung trong `frontend/src/ui/map/VietnameseAirports.ts`.
Nguoi dung yeu cau tim duoc ca lo diem duong bay va diem phuong thuc bay.

BA NGUON, deu DA CO trong repo — khong mo duong du lieu song song:

  1. `aixm/**/normalized/designated_points.json` — lo diem en-route (~990 diem)
  2. `vatm_kmz/navaids.geojson`                  — dai dan duong (41 dai)
  3. `PROCEDURE_REGISTRY` cua `scenarios_api`    — diem phuong thuc SID/STAR,
     dung CHINH nguon ma `/api/airports/<icao>/waypoints` dang dung
  + `vatm_kmz/vatm_aerodromes.geojson`           — san bay (23), cung nguon
     ma lop ban do dang ve

MOT DIEM CO THE O NHIEU NGUON (vi du lo diem vua trong AIXM vua duoc phuong
thuc tham chieu). Gop theo TEN va giu lai danh sach nguon, de nguoi dung biet
diem do den tu dau thay vi thay hai dong trung ten.

VI SAO NAVAID LAY TU KMZ CHU KHONG TU AIXM: ban AIXM
`aixm/**/normalized/navaids.json` CHI co designator/id/name, KHONG co toa do
— da do 28/12/2026, tra TSH va NOB deu ra ban ghi rong vi tri. Ban KMZ thi co
du toa do. Diem nao van thieu toa do se duoc tra ve kem `co_toa_do: false` de
giao dien bao ro thay vi im lang bo qua.
"""
from __future__ import annotations

import glob
import json
import os
from functools import lru_cache

from flask import jsonify, request

from .auth_manager import require_permission

#: So ket qua toi da tra ve. Du de chon, khong du de treo trinh duyet.
GIOI_HAN = 50

GOC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "..", ".."))


def _doc_json(duong: str):
    try:
        with open(duong, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def _danh_sach(j):
    if isinstance(j, list):
        return j
    if isinstance(j, dict):
        return next((v for v in j.values() if isinstance(v, list)), [])
    return []


@lru_cache(maxsize=1)
def _kho_diem() -> list[dict]:
    """{ten -> ban ghi} gop tu ba nguon. Nap mot lan, giu trong bo nho.

    Khoa `lru_cache` co chu dich: ba tep nguon la du lieu tinh trong repo,
    khong doi trong mot lan chay. Doi du lieu thi khoi dong lai dich vu —
    cung cach moi tep du lieu khac cua bo nay hoat dong.
    """
    kho: dict[str, dict] = {}

    def them(ten: str, lat, lon, loai: str, phu: str = ""):
        ten = str(ten or "").strip().upper()
        if not ten:
            return
        r = kho.setdefault(ten, {"ten": ten, "lat": None, "lon": None,
                                 "loai": [], "thuoc": []})
        if loai not in r["loai"]:
            r["loai"].append(loai)
        if phu and phu not in r["thuoc"]:
            r["thuoc"].append(phu)
        # Toa do: giu cai DAU TIEN doc duoc. Khong ghi de — hai nguon lech
        # nhau vai met thi doi qua doi lai chi lam ket qua khong tai lap duoc.
        if r["lat"] is None and lat is not None and lon is not None:
            try:
                r["lat"], r["lon"] = float(lat), float(lon)
            except (TypeError, ValueError):
                pass

    # --- 1. Lo diem en-route tu AIXM --------------------------------------
    for p in glob.glob(os.path.join(GOC, "FTS Server", "data", "aixm",
                                    "**", "normalized", "designated_points.json"),
                       recursive=True):
        for a in _danh_sach(_doc_json(p)):
            if isinstance(a, dict):
                them(a.get("designator") or a.get("name"),
                     a.get("lat") or a.get("latitude"),
                     a.get("lon") or a.get("longitude"), "lo_diem")

    # --- 2. Dai dan duong: lay tu KMZ, KHONG tu AIXM ----------------------
    # `aixm/**/normalized/navaids.json` chi co designator/id/name, KHONG co
    # toa do — da do 28/12/2026, tim TSH va NOB deu ra ban ghi rong vi tri.
    # `vatm_kmz/navaids.geojson` thi co du toa do (41 dai).
    j = _doc_json(os.path.join(GOC, "WebATM", "static", "data", "vatm_kmz",
                               "navaids.geojson"))
    for f in (j or {}).get("features", []):
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        toa_do = g.get("coordinates") or []
        if len(toa_do) < 2:
            continue
        # Ten trong KMZ dang "Navaid LKH VOR" -> lay ma giua de tim duoc
        # bang "LKH", dong thoi giu nguyen ten day du de hien thi.
        ten_day_du = str((f.get("properties") or {}).get("name") or "")
        phan = ten_day_du.replace("Navaid", "").strip().split()
        if phan:
            them(phan[0], toa_do[1], toa_do[0], "dai_dan_duong", ten_day_du)

    # --- 3. Diem phuong thuc SID/STAR -------------------------------------
    try:
        from .scenarios_api import PROCEDURE_REGISTRY, get_procedures
        for icao in PROCEDURE_REGISTRY:
            try:
                procs = get_procedures(icao)
            except Exception:
                continue
            for ten, (lat, lon) in (procs.waypoints or {}).items():
                them(ten, lat, lon, "diem_phuong_thuc", procs.icao)
    except Exception:
        # Thieu phan phuong thuc thi van tim duoc lo diem AIXM — kem hon
        # nhung khong hong ca tinh nang.
        pass

    return sorted(kho.values(), key=lambda r: r["ten"])


def _diem_san_bay() -> list[dict]:
    """San bay doc tu GeoJSON ma lop ban do dang dung — cung mot nguon."""
    ra = []
    p = os.path.join(GOC, "WebATM", "static", "data", "vatm_kmz",
                     "vatm_aerodromes.geojson")
    j = _doc_json(p)
    for f in (j or {}).get("features", []):
        pr = f.get("properties") or {}
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        ten = str(pr.get("icao") or pr.get("name") or "").strip().upper()
        toa_do = g.get("coordinates") or []
        if ten and len(toa_do) >= 2:
            ra.append({"ten": ten, "lat": toa_do[1], "lon": toa_do[0],
                       "loai": ["san_bay"], "thuoc": [],
                       "ten_day_du": pr.get("name") or ""})
    return ra


def _khop(r: dict, q: str) -> int:
    """Diem xep hang: cang nho cang khop. -1 = khong khop."""
    ten = r["ten"]
    if ten == q:
        return 0
    if ten.startswith(q):
        return 1
    if q in ten:
        return 2
    if q in str(r.get("ten_day_du", "")).upper():
        return 3
    return -1


def register_navpoints_routes(app):
    @app.route("/api/navpoints/search", methods=["GET"])
    @require_permission("scenarios.read")
    def tim_diem_dan_duong():
        q = str(request.args.get("q", "")).strip().upper()
        if len(q) < 2:
            return jsonify({"q": q, "ket_qua": [],
                            "thong_bao": "Nhap it nhat 2 ky tu"})

        tat_ca = _diem_san_bay() + _kho_diem()
        cham = []
        for r in tat_ca:
            d = _khop(r, q)
            if d >= 0:
                cham.append((d, r["ten"], r))
        cham.sort(key=lambda x: (x[0], x[1]))

        ket_qua = []
        for _d, _t, r in cham[:GIOI_HAN]:
            ket_qua.append({
                "ten": r["ten"],
                "ten_day_du": r.get("ten_day_du") or "",
                "lat": r["lat"], "lon": r["lon"],
                "loai": r["loai"],
                "thuoc": r.get("thuoc") or [],
                # Noi RO khi khong nhay den duoc, thay vi tra ve diem lat/lon
                # rong de giao dien tu doan.
                "co_toa_do": r["lat"] is not None and r["lon"] is not None,
            })
        return jsonify({"q": q, "tong": len(cham), "ket_qua": ket_qua})
