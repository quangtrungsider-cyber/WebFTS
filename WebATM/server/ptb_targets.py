"""Chinh sach dua rang buoc PTB (schema chuan `FTS Server/data/ptb`) vao engine, va dung
danh sach diem (waypoint) co toa do + muc tieu do cao/toc do cho mot phuong thuc.

Engine Vatm-Engine (`ADDWPT acid,lat,lon,[alt],[spd]`) chi nhan MOT do cao va MOT toc do
tai moi diem (ngu nghia AT). Rang buoc AIP co dau (AT_OR_ABOVE, AT_OR_BELOW, BETWEEN) phai
quy ve mot gia tri. Chinh sach da chot voi nguoi dung (2026-12-09): **bien it thay doi nhat**

    AT            -> gia tri do
    AT_OR_ABOVE   -> bien duoi
    AT_OR_BELOW   -> bien tren
    BETWEEN       -> bien duoi khi dang LEN (SID, doan missed approach),
                     bien tren khi dang XUONG (STAR, IAP)
    toc do AT_OR_BELOW -> bien tren (gia tri in)

Loai rang buoc goc va ca hai bien van di kem moi diem (`alt_type`, `lower_ft`, `upper_ft`),
de Phase 6 kiem tra CA CUA SO sau mo phong, khong chi kiem tra gia tri muc tieu.

Khong bao gio bia gia tri: leg khong co rang buoc -> `alt_ft`/`spd_kt` = None; fix khong co
toa do AIP -> lay tu nguon phu (hinh hoc hien thi, nguong duong CHC) va gan `can_xac_nhan`.

Chi dung thu vien chuan; khong phu thuoc Flask.
"""
from __future__ import annotations

import json
from pathlib import Path

CHINH_SACH = "bien_it_thay_doi_nhat"
CHINH_SACH_MO_TA = (
    "AT_OR_ABOVE -> bien duoi; AT_OR_BELOW -> bien tren; BETWEEN -> bien duoi khi len "
    "(SID, missed approach), bien tren khi xuong (STAR, IAP); toc do AT_OR_BELOW -> bien tren"
)
# Diem cuoi khong phai fix co ten (doan bay theo huong/do cao): khong co toa do de ADDWPT.
PATH_KHONG_FIX = ("CA", "VA", "FA", "FM", "VM", "VI", "VD", "VR", "CD", "CR", "CI", "PI")
M2FT = 3.28084
# Anh xa sang `khong_che.loai` cua *_rules.json kich ban (README data/ptb muc 7).
LOAI_KHONG_CHE = {"AT": "bang", "AT_OR_ABOVE": "toi_thieu", "AT_OR_BELOW": "toi_da", "BETWEEN": "khoang"}


# ---------------------------------------------------------------- chinh sach

def huong_bay(kind: str, segment_role: str | None) -> str:
    """'len' hay 'xuong' cho mot doan: SID va doan missed approach bay len, con lai bay xuong."""
    if kind == "SID" or (segment_role or "").lower() == "missed":
        return "len"
    return "xuong"


def muc_tieu_do_cao(alt: dict | None, huong: str) -> dict | None:
    """Rang buoc do cao canonical -> muc tieu mot gia tri cho engine.

    Tra {"alt_ft", "bien" ("AT"|"lower"|"upper"), "type", "lower_ft", "upper_ft"} hoac None
    khi AIP khong ghi (alt None) hoac khong co bien nao doc duoc.
    """
    if not alt:
        return None
    t = alt.get("type")
    lo, hi = alt.get("lower_ft"), alt.get("upper_ft")
    if t == "AT":
        v, bien = (lo if lo is not None else hi), "AT"
    elif t == "AT_OR_ABOVE":
        v, bien = lo, "lower"
    elif t == "AT_OR_BELOW":
        v, bien = hi, "upper"
    elif t == "BETWEEN":
        if huong == "len":
            v, bien = lo, "lower"
        else:
            v, bien = hi, "upper"
    else:
        return None
    if v is None:
        return None
    return {"alt_ft": int(v), "bien": bien, "type": t, "lower_ft": lo, "upper_ft": hi}


def muc_tieu_toc_do(speed: dict | None) -> dict | None:
    """Rang buoc toc do canonical (mot dict, khong phai danh sach holding) -> muc tieu."""
    if not speed or speed.get("kt") is None:
        return None
    return {"spd_kt": int(speed["kt"]), "type": speed.get("type")}


# ---------------------------------------------------------------- toa do

def doc_diem_hien_thi(path: Path) -> dict[str, tuple[float, float]]:
    """Diem co ten trong geojson hien thi (Point 'WP CAHEO' / 'CAHEO') -> {ten: (lat, lon)}.

    Cung ten ma hai toa do cach nhau > 30 m -> bo ten do (mo ho), khong doan.
    """
    if not path.exists():
        return {}
    g = json.loads(path.read_text(encoding="utf-8"))
    tam: dict[str, list[tuple[float, float]]] = {}
    for f in g.get("features", []):
        geom = f.get("geometry") or {}
        if geom.get("type") != "Point":
            continue
        ten = ten_diem(str((f.get("properties") or {}).get("name", "")))
        if not ten:
            continue
        lon, lat = geom["coordinates"][:2]
        tam.setdefault(ten, []).append((float(lat), float(lon)))
    out: dict[str, tuple[float, float]] = {}
    for ten, ds in tam.items():
        lat0, lon0 = ds[0]
        if all(_khoang_cach_m(lat0, lon0, la, lo) <= 30 for la, lo in ds[1:]):
            out[ten] = (lat0, lon0)
    return out


def ten_diem(ten: str) -> str | None:
    """'WP CAHEO' -> 'CAHEO'; 'DN452' -> 'DN452'; 'Area', 'Holding X', 'A-B' -> None."""
    t = ten.replace("​", "").strip()
    if t.upper().startswith("WP "):
        t = t[3:].strip()
    if not t or " " in t or "-" in t or t != t.upper():
        return None
    if 2 <= len(t) <= 5 and t.isalnum():
        return t
    return None


def _khoang_cach_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    import math

    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ---------------------------------------------------------------- diem cua PTB

def diem_cua_ptb(
    proc: dict,
    waypoints: dict[str, dict],
    diem_phu: dict[str, tuple[float, float]] | None = None,
    nguong: dict[str, tuple[float, float]] | None = None,
) -> dict:
    """Danh sach diem theo thu tu bay cua mot PTB, moi diem co toa do, muc tieu engine va cua so goc.

    `waypoints`: `TapHieuLuc.waypoints` (toa do AIP). `diem_phu`: toa do tu hinh hoc hien thi
    (nguon phu, gan can_xac_nhan). `nguong`: toa do nguong duong CHC cho fix RWxx.
    Tra {"id", "kind", "chinh_sach", "diem": [...], "bo_qua": [...], "thong_ke": {...}}.
    """
    kind = proc["kind"]
    diem: list[dict] = []
    bo_qua: list[dict] = []
    sau_mapt = False   # IAP: moi chang sau diem MAPT la missed approach (bay len), ke ca khi bang khong ghi ten doan
    for seg in proc.get("segments", []):
        for leg in seg.get("legs", []):
            fix = leg.get("fix")
            pt = leg.get("path_terminator")
            huong = "len" if (kind == "IAP" and sau_mapt) else huong_bay(kind, seg.get("role"))
            if kind == "IAP" and (leg.get("fix_role") == "MAPT" or (seg.get("role") or "").lower() == "missed"):
                sau_mapt = True
            if not fix:
                bo_qua.append({"seq": leg.get("seq"), "path_terminator": pt, "doan": seg.get("name"),
                               "ly_do": "chang khong co fix (bay theo huong/do cao), khong ADDWPT duoc"})
                continue
            lat = lon = None
            nguon = None
            cxn, ly_do = bool(leg.get("can_xac_nhan")), []
            if leg.get("ly_do"):
                ly_do.append(str(leg["ly_do"]))
            w = waypoints.get(fix)
            if w and w.get("lat") is not None:
                lat, lon, nguon = w["lat"], w["lon"], "AIP"
            elif nguong and fix in nguong:
                lat, lon = nguong[fix]
                nguon, cxn = "nguong_chc", True
                ly_do.append("toa do nguong duong CHC lay tu bang nguong cua kich ban/san bay, khong tu AIP")
            elif diem_phu and fix in diem_phu:
                lat, lon = diem_phu[fix]
                nguon, cxn = "hien_thi", True
                ly_do.append("toa do lay tu hinh hoc hien thi (geojson), khong co trong waypoint list AIP")
            else:
                cxn = True
                ly_do.append("khong co toa do o nguon nao")
            mt_alt = muc_tieu_do_cao(leg.get("alt"), huong)
            mt_spd = muc_tieu_toc_do(leg.get("speed"))
            diem.append({
                "seq": leg.get("seq"), "doan": seg.get("name"), "vai_tro_doan": seg.get("role"), "huong": huong,
                "ten": fix, "fix_role": leg.get("fix_role"), "path_terminator": pt, "flyover": bool(leg.get("flyover")),
                "lat": lat, "lon": lon, "toa_do_nguon": nguon,
                "alt_ft": mt_alt["alt_ft"] if mt_alt else None,
                "alt_bien": mt_alt["bien"] if mt_alt else None,
                "alt_type": mt_alt["type"] if mt_alt else None,
                "lower_ft": mt_alt["lower_ft"] if mt_alt else None,
                "upper_ft": mt_alt["upper_ft"] if mt_alt else None,
                "alt_raw": (leg.get("alt") or {}).get("raw"),
                "spd_kt": mt_spd["spd_kt"] if mt_spd else None,
                "speed_type": mt_spd["type"] if mt_spd else None,
                "speed_raw": (leg.get("speed") or {}).get("raw"),
                "can_xac_nhan": cxn, "ly_do": "; ".join(ly_do) if ly_do else None,
            })
    tk = {
        "diem": len(diem), "bo_qua": len(bo_qua),
        "co_toa_do": sum(1 for d in diem if d["lat"] is not None),
        "toa_do_AIP": sum(1 for d in diem if d["toa_do_nguon"] == "AIP"),
        "co_alt": sum(1 for d in diem if d["alt_ft"] is not None),
        "co_spd": sum(1 for d in diem if d["spd_kt"] is not None),
        "can_xac_nhan": sum(1 for d in diem if d["can_xac_nhan"]),
    }
    return {"id": proc["id"], "kind": kind, "chinh_sach": CHINH_SACH, "diem": diem, "bo_qua": bo_qua, "thong_ke": tk}


def khong_che_kich_ban(d: dict) -> dict | None:
    """Mot diem -> `khong_che` cho *_rules.json cua bo sinh kich ban (README data/ptb muc 7).

    {"alt_ft", "loai": bang|toi_thieu|toi_da|khoang, ["alt_ft_duoi", "alt_ft_tren"], ["spd_kt"]}
    None khi diem khong co rang buoc nao.
    """
    if d.get("alt_ft") is None and d.get("spd_kt") is None:
        return None
    kc: dict = {}
    if d.get("alt_ft") is not None:
        kc["alt_ft"] = d["alt_ft"]
        kc["loai"] = LOAI_KHONG_CHE.get(d.get("alt_type") or "", "bang")
        if d.get("alt_type") == "BETWEEN":
            kc["alt_ft_duoi"], kc["alt_ft_tren"] = d.get("lower_ft"), d.get("upper_ft")
        kc["alt_raw"] = d.get("alt_raw")
    if d.get("spd_kt") is not None:
        kc["spd_kt"] = d["spd_kt"]
        kc["spd_loai"] = "toi_da" if d.get("speed_type") == "AT_OR_BELOW" else "bang"
    return kc
