"""Chinh sach dua rang buoc PTB (schema chuan `FTS Server/data/ptb`) vao engine, va dung
danh sach diem (waypoint) co toa do + muc tieu do cao/toc do cho mot phuong thuc.

Engine Vatm-Engine (`ADDWPT acid,lat,lon,[alt],[spd]`) chi nhan MOT do cao va MOT toc do
tai moi diem (ngu nghia AT). Rang buoc AIP co dau (AT_OR_ABOVE, AT_OR_BELOW, BETWEEN) phai
quy ve mot gia tri.

Chinh sach hien hanh (Phase 7, chot voi nguoi dung 2026-12-09): **bien co du tru**
(`bien_co_du_tru`). Ke thua chinh sach Phase 5 "bien it thay doi nhat" (AT_OR_ABOVE -> bien
duoi, AT_OR_BELOW -> bien tren, BETWEEN -> bien duoi khi LEN (SID, missed approach) / bien tren
khi XUONG (STAR, IAP)) va them ba dieu do duoc o Phase 6
(`FTS Server/scenario/BaoCao_KiemChung_VVDN_PTB_RNP_CuaSo.md`, muc 5-6):

  1. Do cao: muc tieu lui vao TRONG cua so mot du tru (DU_TRU_FT = 300 ft): bien duoi + 300,
     bien tren - 300; BETWEEN hep hon 2 x du tru -> trung diem; AT giu nguyen (engine chinh xac
     <= 72 ft tai diem AT). Bien duoi dang XUONG ma fix co rang buoc ke tiep thap hon (tau se
     xuong tiep sau fix) -> du tru DU_TRU_BIEN_DUOI_TRUOC_XUONG_FT = 500 ft, vi engine roi do
     cao tu diem bat dau re fly-by, truoc khi qua fix (do duoc -212..-474 ft tai LINDA).
  2. Toc do: gioi han tai fix F duoc dat ca o fix lien truoc F (engine bat dau giam toc truoc fix
     mot cu ly tinh theo gia toc toi da, khong "dat tai fix"; vua xuong vua giam toc khong kip).
  3. Toc do duoc GIU tren moi diem sau do cho den khi gap gioi han moi (doan khong co moc toc do
     engine tang toi VMO, ke ca duoi 10 000 ft). Toc do vao (`spd_xuat_hien`, do bo sinh kich
     ban cung cap) duoc dat tren cac diem truoc gioi han dau tien; khong co thi de None.

(2) va (3) phu thuoc THU TU bay nen ap dung bang `ap_dung_chinh_sach(diem, spd_xuat_hien)` tren
ca chuoi diem: mot PTB (`diem_cua_ptb`, API) hoac chuoi STAR -> IAP do bo sinh kich ban noi.
Ham nay idempotent: goi lai tren chuoi da ap dung cho cung ket qua, vi muc tieu duoc tinh lai
tu `alt_type`/`lower_ft`/`upper_ft` va `spd_aip_kt` (gioi han AIP goc, giu rieng).

Loai rang buoc goc va ca hai bien van di kem moi diem (`alt_type`, `lower_ft`, `upper_ft`,
`spd_aip_kt`) de kiem chung CA CUA SO sau mo phong, khong chi gia tri muc tieu.

Khong bao gio bia gia tri: leg khong co rang buoc -> `alt_ft` = None; toc do chi duoc "giu" tu
mot gioi han AIP co that hoac toc do vao do nguoi goi cung cap; fix khong co toa do AIP -> lay
tu nguon phu (hinh hoc hien thi, nguong duong CHC) va gan `can_xac_nhan`.

Chi dung thu vien chuan; khong phu thuoc Flask.
"""
from __future__ import annotations

import json
from pathlib import Path

CHINH_SACH = "bien_co_du_tru"
CHINH_SACH_GOC = "bien_it_thay_doi_nhat"   # Phase 5 (2026-12-09), thay boi Phase 7 cung ngay; giu ten de tra cuu
DU_TRU_FT = 300
DU_TRU_BIEN_DUOI_TRUOC_XUONG_FT = 500
THAM_SO = {"du_tru_ft": DU_TRU_FT, "du_tru_bien_duoi_truoc_xuong_ft": DU_TRU_BIEN_DUOI_TRUOC_XUONG_FT}
CHINH_SACH_MO_TA = (
    "AT -> gia tri; AT_OR_ABOVE -> bien duoi + du tru; AT_OR_BELOW -> bien tren - du tru; "
    "BETWEEN -> bien duoi + du tru khi len (SID, missed approach), bien tren - du tru khi xuong (STAR, IAP), "
    f"trung diem neu cua so hep hon 2 x du tru. Du tru {DU_TRU_FT} ft; {DU_TRU_BIEN_DUOI_TRUOC_XUONG_FT} ft cho bien duoi "
    "dang xuong ma fix co rang buoc ke tiep thap hon. Toc do AT_OR_BELOW -> dat o fix do va o fix lien truoc, "
    "roi giu tren moi diem sau cho den gioi han moi."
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


def muc_tieu_do_cao(alt: dict | None, huong: str, du_tru: int = DU_TRU_FT) -> dict | None:
    """Rang buoc do cao canonical -> muc tieu mot gia tri cho engine, lui vao trong cua so `du_tru` ft.

    Tra {"alt_ft", "bien" ("AT"|"lower"|"upper"|"giua"), "type", "lower_ft", "upper_ft", "du_tru_ft"}
    hoac None khi AIP khong ghi (alt None) hoac khong co bien nao doc duoc. `du_tru_ft` la du tru
    thuc te da ap (0 voi AT; nua cua so voi BETWEEN hep). Quy tac 500 ft cho bien duoi truoc doan
    xuong can biet fix ke tiep nen nam o `ap_dung_chinh_sach`, khong o day.
    """
    if not alt:
        return None
    t = alt.get("type")
    lo, hi = alt.get("lower_ft"), alt.get("upper_ft")
    if t == "AT":
        v, bien, du = (lo if lo is not None else hi), "AT", 0
    elif t == "AT_OR_ABOVE":
        v, bien, du = (lo + du_tru if lo is not None else None), "lower", du_tru
    elif t == "AT_OR_BELOW":
        v, bien, du = (hi - du_tru if hi is not None else None), "upper", du_tru
    elif t == "BETWEEN":
        if lo is None or hi is None:
            return None
        if hi - lo >= 2 * du_tru:
            v, bien, du = ((lo + du_tru, "lower", du_tru) if huong == "len" else (hi - du_tru, "upper", du_tru))
        else:
            v, bien, du = round((lo + hi) / 2), "giua", round((hi - lo) / 2)
    else:
        return None
    if v is None:
        return None
    return {"alt_ft": int(v), "bien": bien, "type": t, "lower_ft": lo, "upper_ft": hi, "du_tru_ft": int(du)}


def muc_tieu_toc_do(speed: dict | None) -> dict | None:
    """Rang buoc toc do canonical (mot dict, khong phai danh sach holding) -> gioi han AIP tai fix."""
    if not speed or speed.get("kt") is None:
        return None
    return {"spd_kt": int(speed["kt"]), "type": speed.get("type")}


def ap_dung_chinh_sach(diem: list[dict], spd_xuat_hien: float | None = None) -> list[dict]:
    """Ap chinh sach `bien_co_du_tru` len mot chuoi diem theo thu tu bay (sua tai cho, tra lai chuoi).

    Moi diem can: `huong` ('len'|'xuong'), `alt_type`, `lower_ft`, `upper_ft`, va gioi han toc do AIP
    o `spd_aip_kt` (lan dau goi co the de o `spd_kt`; ham chep sang `spd_aip_kt`). Ghi ra:
    `alt_ft`, `alt_bien`, `du_tru_ft`, `spd_kt`, `spd_nguon` ('AIP' | 'giam_toc_som' | 'giu_toc_do' |
    'xuat_hien' | None). Idempotent.
    """
    # 1. do cao: du tru chuan
    for d in diem:
        alt = ({"type": d.get("alt_type"), "lower_ft": d.get("lower_ft"), "upper_ft": d.get("upper_ft")}
               if d.get("alt_type") else None)
        mt = muc_tieu_do_cao(alt, d.get("huong") or "xuong")
        d["alt_ft"] = mt["alt_ft"] if mt else None
        d["alt_bien"] = mt["bien"] if mt else None
        d["du_tru_ft"] = mt["du_tru_ft"] if mt else None
    # 1b. bien duoi dang xuong, fix rang buoc ke tiep thap hon -> tau xuong tiep ngay sau fix -> du tru lon hon
    for i, d in enumerate(diem):
        if d.get("alt_type") != "AT_OR_ABOVE" or d.get("huong") != "xuong" or d.get("lower_ft") is None:
            continue
        ke = next((x["alt_ft"] for x in diem[i + 1:] if x.get("alt_ft") is not None), None)
        if ke is not None and ke < d["lower_ft"]:
            d["alt_ft"] = int(d["lower_ft"] + DU_TRU_BIEN_DUOI_TRUOC_XUONG_FT)
            d["du_tru_ft"] = DU_TRU_BIEN_DUOI_TRUOC_XUONG_FT
    # 2 + 3. toc do: giam toc som mot chang, giu gioi han
    for d in diem:
        if "spd_aip_kt" not in d:
            d["spd_aip_kt"] = d.get("spd_kt")
    aip = [d["spd_aip_kt"] for d in diem]
    giu = spd_xuat_hien
    nguon_giu = "xuat_hien" if spd_xuat_hien is not None else None
    for i, d in enumerate(diem):
        if aip[i] is not None:
            giu, nguon_giu = aip[i], "AIP"
            nguon = "AIP"
        else:
            nguon = "giu_toc_do" if nguon_giu == "AIP" else nguon_giu
        muc = giu
        ke = aip[i + 1] if i + 1 < len(diem) else None
        if ke is not None and (muc is None or ke < muc):
            muc, nguon = ke, "giam_toc_som"
        d["spd_kt"] = int(muc) if muc is not None else None
        d["spd_nguon"] = nguon if muc is not None else None
    return diem


def muc_tieu_chuoi_legs(legs_huong: list[tuple[dict, str]]) -> list[dict]:
    """Chuoi (leg canonical, huong) cua MOT PTB -> muc tieu engine tung leg theo chinh sach (cung thu tu).

    Dung cho consumer khong can toa do (gan thuoc tinh len hinh hoc hien thi). Moi phan tu:
    {"alt_ft", "alt_bien", "du_tru_ft", "spd_kt", "spd_nguon", "spd_aip_kt", ...}; None khi khong co.
    """
    diem = []
    for lg, huong in legs_huong:
        alt = lg.get("alt") or {}
        sp = muc_tieu_toc_do(lg.get("speed"))
        diem.append({"huong": huong, "alt_type": alt.get("type"), "lower_ft": alt.get("lower_ft"),
                     "upper_ft": alt.get("upper_ft"), "spd_aip_kt": sp["spd_kt"] if sp else None,
                     "speed_type": sp["type"] if sp else None})
    return ap_dung_chinh_sach(diem)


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
    spd_xuat_hien: float | None = None,
) -> dict:
    """Danh sach diem theo thu tu bay cua mot PTB, moi diem co toa do, muc tieu engine va cua so goc.

    `waypoints`: `TapHieuLuc.waypoints` (toa do AIP). `diem_phu`: toa do tu hinh hoc hien thi
    (nguon phu, gan can_xac_nhan). `nguong`: toa do nguong duong CHC cho fix RWxx. `spd_xuat_hien`:
    toc do vao (kt) de giu tren cac diem truoc gioi han dau tien; None (mac dinh, API) = khong dat.
    Tra {"id", "kind", "chinh_sach", "tham_so", "diem": [...], "bo_qua": [...], "thong_ke": {...}}.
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
            alt = leg.get("alt") or {}
            mt_spd = muc_tieu_toc_do(leg.get("speed"))
            diem.append({
                "seq": leg.get("seq"), "doan": seg.get("name"), "vai_tro_doan": seg.get("role"), "huong": huong,
                "ten": fix, "fix_role": leg.get("fix_role"), "path_terminator": pt, "flyover": bool(leg.get("flyover")),
                "lat": lat, "lon": lon, "toa_do_nguon": nguon,
                "alt_type": alt.get("type"), "lower_ft": alt.get("lower_ft"), "upper_ft": alt.get("upper_ft"),
                "alt_raw": alt.get("raw"),
                "spd_aip_kt": mt_spd["spd_kt"] if mt_spd else None,
                "speed_type": mt_spd["type"] if mt_spd else None,
                "speed_raw": (leg.get("speed") or {}).get("raw"),
                "can_xac_nhan": cxn, "ly_do": "; ".join(ly_do) if ly_do else None,
            })
    ap_dung_chinh_sach(diem, spd_xuat_hien)
    tk = {
        "diem": len(diem), "bo_qua": len(bo_qua),
        "co_toa_do": sum(1 for d in diem if d["lat"] is not None),
        "toa_do_AIP": sum(1 for d in diem if d["toa_do_nguon"] == "AIP"),
        "co_alt": sum(1 for d in diem if d["alt_ft"] is not None),
        "co_spd": sum(1 for d in diem if d["spd_aip_kt"] is not None),
        "co_spd_engine": sum(1 for d in diem if d["spd_kt"] is not None),
        "can_xac_nhan": sum(1 for d in diem if d["can_xac_nhan"]),
    }
    return {"id": proc["id"], "kind": kind, "chinh_sach": CHINH_SACH, "tham_so": dict(THAM_SO),
            "diem": diem, "bo_qua": bo_qua, "thong_ke": tk}


def khong_che_kich_ban(d: dict) -> dict | None:
    """Mot diem -> `khong_che` cho *_rules.json cua bo sinh kich ban (README data/ptb muc 7).

    {"alt_ft" (muc tieu engine), "loai": bang|toi_thieu|toi_da|khoang, "alt_ft_duoi"/"alt_ft_tren" (bien AIP,
    khi co va loai != bang), "du_tru_ft", "alt_raw", "spd_kt" (muc tieu engine), "spd_loai", "spd_nguon",
    "spd_kt_aip" (gioi han AIP tai fix, khi co)}. None khi diem khong co rang buoc nao.
    """
    if d.get("alt_ft") is None and d.get("spd_kt") is None:
        return None
    kc: dict = {}
    if d.get("alt_ft") is not None:
        kc["alt_ft"] = d["alt_ft"]
        kc["loai"] = LOAI_KHONG_CHE.get(d.get("alt_type") or "", "bang")
        if kc["loai"] != "bang":
            if d.get("lower_ft") is not None:
                kc["alt_ft_duoi"] = d["lower_ft"]
            if d.get("upper_ft") is not None:
                kc["alt_ft_tren"] = d["upper_ft"]
        kc["du_tru_ft"] = d.get("du_tru_ft")
        kc["alt_raw"] = d.get("alt_raw")
    if d.get("spd_kt") is not None:
        kc["spd_kt"] = d["spd_kt"]
        kc["spd_loai"] = "bang" if (d.get("spd_nguon") == "AIP" and d.get("speed_type") == "AT") else "toi_da"
        kc["spd_nguon"] = d.get("spd_nguon")
        if d.get("spd_aip_kt") is not None:
            kc["spd_kt_aip"] = d["spd_aip_kt"]
    return kc
