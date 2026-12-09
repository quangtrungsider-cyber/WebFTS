"""Sinh kich ban VVDN-PTB-RNP-CUASO (Phase 6: kiem chung rang buoc PTB qua engine).

Moi PTB RNP cua VVDN dung duong CHC 35L duoc MOT tau bay A320 bay:
  - SID : tao tau tai diem roi dat tren tim 35L, bay het cac fix cua SID.
  - STAR: tao tau tai fix dau STAR, bay STAR roi noi vao RNP Z 35L (doan co fix
          dau trung fix cuoi STAR), toi MAPT (RW35L).
  - IAP : IAP khong co STAR nao noi vao (RNP Y 35L) duoc bay rieng tu IAF.

Muc tieu do cao / toc do cua tung diem lay tu WebATM/server/ptb_targets.py
(chinh sach "bien it thay doi nhat") -- day chinh la doi tuong duoc kiem chung.
Toa do fix lay tu du lieu PTB chuan (AIP), qua WebATM/server/ptb_resolver.py.

Tham so thu nghiem (dieu kien ban dau, dung sai) nam trong
vvdn_ptb_rnp_cuaso_rules.json, muc gia_dinh_kiem_chung.

Chay:
    .venv\\Scripts\\python.exe -X utf8 "FTS Server/scenario/_gen_vvdn_ptb_rnp_cuaso.py"
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

from WebATM.server.ptb_api import GEOJSON_DIR  # noqa: E402
from WebATM.server.ptb_resolver import tap_hieu_luc  # noqa: E402
from WebATM.server.ptb_targets import (  # noqa: E402
    CHINH_SACH,
    doc_diem_hien_thi,
    huong_bay,
    muc_tieu_do_cao,
    muc_tieu_toc_do,
)

RULES = json.loads((HERE / "vvdn_ptb_rnp_cuaso_rules.json").read_text(encoding="utf-8"))
BIEN_THE = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--bien-the=")), "")
TEN = RULES["ten_kich_ban"] + (f"-{BIEN_THE}" if BIEN_THE else "")
GD = RULES["gia_dinh_kiem_chung"]
BT = RULES["bien_the"].get(BIEN_THE) if BIEN_THE else None
if BIEN_THE and BT is None:
    raise SystemExit(f"Khong co bien the {BIEN_THE} trong rules")
R_EARTH_M = 6371008.8
NM_M = 1852.0


def hav_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R_EARTH_M * math.asin(math.sqrt(h))


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return math.degrees(math.atan2(y, x)) % 360


def dich(a: tuple[float, float], brg_deg: float, d_m: float) -> tuple[float, float]:
    la1, lo1, brg = math.radians(a[0]), math.radians(a[1]), math.radians(brg_deg)
    dr = d_m / R_EARTH_M
    la2 = math.asin(math.sin(la1) * math.cos(dr) + math.cos(la1) * math.sin(dr) * math.cos(brg))
    lo2 = lo1 + math.atan2(math.sin(brg) * math.sin(dr) * math.cos(la1), math.cos(dr) - math.sin(la1) * math.sin(la2))
    return round(math.degrees(la2), 6), round(math.degrees(lo2), 6)


def fmt_t(t: float) -> str:
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


# ---------------------------------------------------------------- diem cua PTB
DIEM_HIEN_THI: dict = {}


def diem_tu_legs(legs: list[dict], kind: str, role: str, wps: dict, pid: str) -> tuple[list[dict], list[dict]]:
    """Moi leg -> mot diem co toa do + muc tieu engine. Toa do: AIP; neu AIP khong co thi lay
    Point cung ten tren geojson hien thi (KMZ) va danh dau can_xac_nhan. Khong co ca hai -> bo_qua."""
    huong = huong_bay(kind, role)
    ra, bo_qua = [], []
    for lg in legs:
        fix = lg.get("fix")
        wp = wps.get(fix) if fix else None
        nguon = "AIP"
        if wp is None and fix in DIEM_HIEN_THI:
            wp = {"lat": DIEM_HIEN_THI[fix][0], "lon": DIEM_HIEN_THI[fix][1]}
            nguon = "hien_thi"
        alt = muc_tieu_do_cao(lg.get("alt"), huong)
        spd = muc_tieu_toc_do(lg.get("speed"))
        d = {
            "ptb": pid, "ten": fix, "path_terminator": lg["path_terminator"], "fix_role": lg.get("fix_role"),
            "flyover": bool(lg.get("flyover")), "huong": huong,
            "alt_ft": alt["alt_ft"] if alt else None, "alt_bien": alt["bien"] if alt else None,
            "alt_type": alt["type"] if alt else None,
            "lower_ft": alt["lower_ft"] if alt else None, "upper_ft": alt["upper_ft"] if alt else None,
            "alt_raw": (lg.get("alt") or {}).get("raw"),
            "spd_kt": spd["spd_kt"] if spd else None, "speed_type": spd["type"] if spd else None,
            "speed_raw": (lg.get("speed") or {}).get("raw"),
            "can_xac_nhan": bool(lg.get("can_xac_nhan")), "ly_do": lg.get("ly_do"),
        }
        if wp is None or lg["path_terminator"] == "HM":
            d["vi_sao_bo"] = "HM (vong cho, khong bay)" if lg["path_terminator"] == "HM" else "khong co toa do AIP"
            bo_qua.append(d)
            continue
        d["lat"], d["lon"], d["toa_do_nguon"] = wp["lat"], wp["lon"], nguon
        if nguon != "AIP":
            d["can_xac_nhan"] = True
            d["ly_do"] = ((d["ly_do"] + "; ") if d["ly_do"] else "") + "toa do lay tu geojson hien thi (KMZ), AIP khong co"
        ra.append(d)
    return ra, bo_qua


def chuoi_iap_tu(iap: dict, fix_vao: str, wps: dict) -> tuple[list[dict], list[dict], str]:
    """Doan IAP co fix dau == fix_vao, roi doan chua MAPT, cat tai MAPT."""
    segs = iap["segments"]
    seg_vao = [s for s in segs if s["legs"] and s["legs"][0]["fix"] == fix_vao]
    seg_mapt = [s for s in segs if any(lg.get("fix_role") == "MAPT" for lg in s["legs"])]
    if not seg_vao or not seg_mapt:
        raise SystemExit(f"{iap['id']}: khong tim duoc doan vao tu {fix_vao} hoac doan MAPT")
    legs = list(seg_vao[0]["legs"])
    if seg_vao[0] is not seg_mapt[0]:
        cuoi = legs[-1]["fix"]
        legs_mapt = seg_mapt[0]["legs"]
        if legs_mapt[0]["fix"] == cuoi:
            legs_mapt = legs_mapt[1:]
        legs += legs_mapt
    i_mapt = next(i for i, lg in enumerate(legs) if lg.get("fix_role") == "MAPT")
    legs = legs[: i_mapt + 1]
    diem, bo = diem_tu_legs(legs, "IAP", "common", wps, iap["id"])
    return diem, bo, f"{iap['name']} tu {fix_vao}"


def ha_cao_do_neu_qua_doc(alt0_ft: float, diem: list[dict]) -> tuple[float, str | None]:
    """Neu tu diem dau toi bien tren dau tien can doc hon gioi han -> ha cao do xuat hien."""
    gh = GD["STAR"]["do_doc_xuong_toi_da_ft_per_nm"]
    d_nm = 0.0
    for i in range(1, len(diem)):
        d_nm += hav_m((diem[i - 1]["lat"], diem[i - 1]["lon"]), (diem[i]["lat"], diem[i]["lon"])) / NM_M
        if diem[i]["upper_ft"] is not None:
            can = (alt0_ft - diem[i]["upper_ft"]) / d_nm if d_nm > 0 else 1e9
            if can > gh:
                moi = math.floor((diem[i]["upper_ft"] + gh * d_nm) / 100) * 100
                return moi, (f"ha tu {alt0_ft:.0f} xuong {moi} ft: toi {diem[i]['ten']} (bien tren "
                             f"{diem[i]['upper_ft']} ft, {d_nm:.1f} NM) can {can:.0f} ft/NM > {gh}")
            return alt0_ft, None
    return alt0_ft, None


# ------------------------------------------------------------------- bien the CS2
def ap_dung_bien_the(diem: list[dict], spd_xuat_hien: float | None) -> None:
    """CS2: bien co du tru, giam toc som mot chang, giu toc do (xem rules['bien_the']['CS2'])."""
    if BT is None:
        return
    du = BT["du_tru_do_cao_ft"]
    for d in diem:
        lo, hi, t = d["lower_ft"], d["upper_ft"], d["alt_type"]
        if t == "AT_OR_ABOVE":
            d["alt_ft"] = lo + du
        elif t == "AT_OR_BELOW":
            d["alt_ft"] = hi - du
        elif t == "BETWEEN":
            if hi - lo >= 2 * du:
                d["alt_ft"] = (lo + du) if d["huong"] == "len" else (hi - du)
            else:
                d["alt_ft"] = round((lo + hi) / 2)
        d["alt_bien"] = (d["alt_bien"] + "+du_tru") if d["alt_bien"] and t != "AT" else d["alt_bien"]
    goc = [d["spd_kt"] for d in diem]
    hien = spd_xuat_hien
    for i, d in enumerate(diem):
        ke = goc[i + 1] if i + 1 < len(diem) else None
        if goc[i] is not None:
            hien = goc[i]
        muc = hien
        if ke is not None:
            muc = ke if muc is None else min(muc, ke)
        d["spd_kt"] = muc
        if muc is not None and goc[i] is None:
            d["speed_type"] = "giam_toc_som" if ke is not None else "giu_toc_do"


# ------------------------------------------------------------------- lenh engine
def addwpt(acid: str, d: dict) -> str:
    s = f"{acid} ADDWPT {d['lat']:.6f},{d['lon']:.6f}"
    if d["alt_ft"] is not None and d["spd_kt"] is not None:
        s += f",{d['alt_ft']:.0f},{d['spd_kt']:.0f}"
    elif d["alt_ft"] is not None:
        s += f",{d['alt_ft']:.0f}"
    elif d["spd_kt"] is not None:
        s += f",,{d['spd_kt']:.0f}"
    return s


def lenh_chuyen(cb: dict, loai_tau: str) -> list[str]:
    xh = cb["xuat_hien"]
    L = [f"# {cb['acid']} {cb['mo_ta']}",
         f"CRE {cb['acid']},{loai_tau},{xh['lat']:.6f},{xh['lon']:.6f},{xh['hdg_deg']:.1f},{xh['alt_ft']:.0f},{xh['spd_kt']:.0f}"]
    L += [addwpt(cb["acid"], d) for d in cb["diem_bay"]]
    L += [f"{cb['acid']} LNAV ON", f"{cb['acid']} VNAV ON"]
    return L


def main() -> None:
    t = tap_hieu_luc(RULES["san_bay"], RULES["ngay_hieu_luc"])
    wps = t.waypoints
    DIEM_HIEN_THI.update(doc_diem_hien_thi(GEOJSON_DIR / f"vatm_procedures_{RULES['san_bay']}.geojson"))
    rw = RULES["duong_CHC"]
    thr = wps[rw["nguong_fix"]]
    thr = (thr["lat"], thr["lon"])
    chuyen: list[dict] = []

    # SID 35L
    roi_dat = dich(thr, rw["huong_that_deg"], GD["SID"]["cu_ly_roi_dat_m"])
    for i, p in enumerate(sorted(t.theo_loai("SID"), key=lambda p: p["name"]), 1):
        if rw["ten"] not in p["runways"]:
            continue
        legs = [lg for s in p["segments"] for lg in s["legs"]]
        diem, bo = diem_tu_legs(legs, "SID", p["segments"][0].get("role") or "common", wps, p["id"])
        ap_dung_bien_the(diem, None)
        chuyen.append({
            "acid": f"SID{i:02d}", "loai": "SID", "ptb": [p["id"]], "mo_ta": f"SID {p['name']} 35L",
            "can_xac_nhan_ptb": bool(p.get("can_xac_nhan")),
            "xuat_hien": {"lat": roi_dat[0], "lon": roi_dat[1], "hdg_deg": rw["huong_that_deg"],
                          "alt_ft": GD["SID"]["cao_do_xuat_hien_ft"], "spd_kt": GD["SID"]["toc_do_xuat_hien_kt"],
                          "ghi_chu": f"diem roi dat, {GD['SID']['cu_ly_roi_dat_m']} m tu nguong {rw['nguong_fix']}"},
            "diem_bay": diem, "bo_qua": bo, "fix_kiem_tra_tu": 0,
        })

    # STAR 35L (+ STAR khong ghi duong CHC) -> IAP RNP 35L
    iaps = [p for p in t.theo_loai("IAP") if rw["ten"] in p["runways"] and (p.get("nav_spec") or "").startswith("RNP")]
    for i, p in enumerate(sorted(t.theo_loai("STAR"), key=lambda p: p["name"]), 1):
        if p["runways"] and rw["ten"] not in p["runways"]:
            continue
        legs = [lg for s in p["segments"] for lg in s["legs"]]
        diem, bo = diem_tu_legs(legs, "STAR", p["segments"][0].get("role") or "common", wps, p["id"])
        cuoi = diem[-1]["ten"]
        noi = [q for q in iaps if any(s["legs"] and s["legs"][0]["fix"] == cuoi for s in q["segments"])]
        if not noi:
            raise SystemExit(f"{p['id']}: khong co IAP RNP {rw['ten']} nao bat dau tu {cuoi}")
        d_iap, bo_iap, mo_ta_iap = chuoi_iap_tu(noi[0], cuoi, wps)
        diem_bay = diem + d_iap[1:]           # fix noi chi them mot lan (giu rang buoc cua STAR)
        alt0, ghi = ha_cao_do_neu_qua_doc(GD["STAR"]["cao_do_xuat_hien_ft"], diem_bay)
        ap_dung_bien_the(diem_bay, GD["STAR"]["toc_do_xuat_hien_kt"])
        chuyen.append({
            "acid": f"STA{i:02d}", "loai": "STAR+IAP", "ptb": [p["id"], noi[0]["id"]],
            "mo_ta": f"STAR {p['name']} -> {mo_ta_iap}" + (" [STAR khong ghi duong CHC, can_xac_nhan]" if not p["runways"] else ""),
            "can_xac_nhan_ptb": bool(p.get("can_xac_nhan")) or not p["runways"],
            "xuat_hien": {"lat": diem_bay[0]["lat"], "lon": diem_bay[0]["lon"],
                          "hdg_deg": round(bearing_deg((diem_bay[0]["lat"], diem_bay[0]["lon"]),
                                                       (diem_bay[1]["lat"], diem_bay[1]["lon"])), 1),
                          "alt_ft": alt0, "spd_kt": GD["STAR"]["toc_do_xuat_hien_kt"],
                          "ghi_chu": f"tai {diem_bay[0]['ten']}" + (f"; {ghi}" if ghi else "")},
            "diem_bay": diem_bay[1:], "bo_qua": bo + bo_iap, "fix_xuat_hien": diem_bay[0],
            "fix_noi_iap": cuoi,
        })

    # IAP RNP 35L khong co STAR noi vao -> bay rieng tu IAF
    fix_noi = {c.get("fix_noi_iap") for c in chuyen}
    for i, q in enumerate(sorted(iaps, key=lambda p: p["name"]), 1):
        iaf = [s["legs"][0]["fix"] for s in q["segments"] if s["legs"]]
        if any(f in fix_noi for f in iaf):
            continue
        d_iap, bo_iap, mo_ta_iap = chuoi_iap_tu(q, iaf[0], wps)
        lo = d_iap[0]["lower_ft"]
        alt0 = (lo + 500) if lo is not None else 4500
        ap_dung_bien_the(d_iap, GD["IAP_doc_lap"]["toc_do_xuat_hien_kt"])
        chuyen.append({
            "acid": f"IAP{i:02d}", "loai": "IAP", "ptb": [q["id"]], "mo_ta": f"IAP {mo_ta_iap} (bay rieng)",
            "can_xac_nhan_ptb": bool(q.get("can_xac_nhan")),
            "xuat_hien": {"lat": d_iap[0]["lat"], "lon": d_iap[0]["lon"],
                          "hdg_deg": round(bearing_deg((d_iap[0]["lat"], d_iap[0]["lon"]), (d_iap[1]["lat"], d_iap[1]["lon"])), 1),
                          "alt_ft": alt0, "spd_kt": GD["IAP_doc_lap"]["toc_do_xuat_hien_kt"],
                          "ghi_chu": f"tai IAF {d_iap[0]['ten']}, bien duoi {lo} ft + 500"},
            "diem_bay": d_iap[1:], "bo_qua": bo_iap, "fix_xuat_hien": d_iap[0],
        })

    # .scn
    loai_tau = RULES["loai_tau_bay"]["ma"]
    dong = ["00:00:00.000>DTMULT 1", f"00:00:00.000># {TEN}: {len(chuyen)} tau, moi tau mot PTB RNP VVDN 35L; "
            f"chinh sach {CHINH_SACH}{' + bien the ' + BIEN_THE if BIEN_THE else ''}; lop du lieu {', '.join(t.lop)}"]
    for k, cb in enumerate(chuyen):
        t0 = k * 1.0                      # cach 1 s de nhat ky de doc; khong co y nghia phan cach
        dong += [f"{fmt_t(t0)}>{c}" for c in lenh_chuyen(cb, loai_tau)]
    t_max = GD["thoi_gian_mo_phong_toi_da_s"]
    dong += [f"{fmt_t(t_max)}>DEL {cb['acid']}" for cb in chuyen]

    tep = HERE / f"{TEN}.scn"
    if tep.exists():
        (HERE / "Backup").mkdir(exist_ok=True)
        (HERE / "Backup" / f"{tep.name}.bak").write_text(tep.read_text(encoding="utf-8"), encoding="utf-8")
    tep.write_text("\n".join(dong) + "\n", encoding="utf-8")
    plan = {
        "_nguon": "sinh boi _gen_vvdn_ptb_rnp_cuaso.py; toa do va rang buoc tu data/ptb (AIP), muc tieu tu ptb_targets",
        "ten_kich_ban": TEN, "san_bay": RULES["san_bay"], "ngay_hieu_luc": RULES["ngay_hieu_luc"],
        "chinh_sach": CHINH_SACH, "bien_the": BIEN_THE or None, "loai_tau_bay": loai_tau, "lop": list(t.lop),
        "chuyen": chuyen,
        "tong": {"tau": len(chuyen), "diem_bay": sum(len(c["diem_bay"]) for c in chuyen),
                 "bo_qua": sum(len(c["bo_qua"]) for c in chuyen),
                 "diem_co_alt": sum(1 for c in chuyen for d in c["diem_bay"] if d["alt_ft"] is not None),
                 "diem_co_spd": sum(1 for c in chuyen for d in c["diem_bay"] if d["spd_kt"] is not None),
                 "diem_toa_do_hien_thi": sum(1 for c in chuyen for d in c["diem_bay"] if d["toa_do_nguon"] != "AIP")},
    }
    (HERE / f"{TEN}.plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Da ghi {tep.name}: {len(dong)} dong; {json.dumps(plan['tong'])}")
    for cb in chuyen:
        xh = cb["xuat_hien"]
        print(f"  {cb['acid']} {cb['mo_ta']}: {len(cb['diem_bay'])} diem, xuat hien {xh['alt_ft']:.0f} ft "
              f"{xh['ghi_chu']}" + (f"; bo qua {[d['ten'] for d in cb['bo_qua']]}" if cb["bo_qua"] else ""))


if __name__ == "__main__":
    main()
