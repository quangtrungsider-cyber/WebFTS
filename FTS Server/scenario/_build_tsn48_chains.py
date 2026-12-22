"""Dung chuoi waypoint CO THU TU cho 12 PTB cua kich ban VVTS-48F.

Nguon (KHONG bia so lieu):
  - Hinh hoc + thu tu : WebATM/static/data/vatm_kmz/procedures_by_airport/
                        vatm_procedures_VVTS.geojson (bo cong bo, loai V4).
  - Khong che alt/spd : vvts52v3nm.scn (uu tien) roi TSNLT-S0V-20261125.scn
                        (trung vi do duoc tu vet CAT062).

HAI PHAT HIEN QUAN TRONG ve bo KMZ (do duoc, khong phai gia dinh):
  1. Hinh hoc moi chang VE NGUOC CHIEU BAY. Chang ten "A-B" (bay A->B) co
     toa do di tu B ve A. Phai dao lai khi dung.
  2. Moi chang co the co 2 ban: ban THANG 2 diem + ban CUNG RE nhieu diem
     (cung nam o DAU chang theo chieu bay). Noi: thang + cung, roi dao.
  3. SOKAN (ten trong KMZ) = SULUK (ten trong cac kich ban cua du an):
     trung toa do 10.8703/106.9048 trong sai so 3 m -> gop alias.

Chay: .venv\\Scripts\\python.exe "FTS Server/scenario/_build_tsn48_chains.py"
"""
from __future__ import annotations

import collections
import json
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GJ = os.path.join(ROOT, "WebATM", "static", "data", "vatm_kmz",
                  "procedures_by_airport", "vatm_procedures_VVTS.geojson")
SCN_NGUON_ALT = [
    os.path.join(HERE, "vvts52v3nm.scn"),
    os.path.join(HERE, "Kich_ban_TSN-LT_NEW", "TSNLT-S0V-20261125.scn"),
]
RA = os.path.join(HERE, "tsn48_chains.json")

# PTH 5D khong co trong KMZ -> nguoi dung chot thay bang PTH 5E (21/12/2026)
THAY_THE = {"PTH 5D": "PTH 5E"}
# SOKAN (ten trong KMZ) = SULUK (ten trong cac kich ban cua du an): trung toa
# do trong 3 m. Truoc khi co alias nay, SOKAN khong tra duoc khong che nao ->
# ca doan 25,8 NM -> 14,5 NM khong co alt/spd -> engine tang toc toi VMO
# (bay 4.3 cua guide) va lao qua cong 10 NM o 290 kt.
ALIAS_TEN = {"SOKAN": "SULUK"}
CAN = ["DOVIN 5D", "NIXIV 5B", "PTH 5D", "SAPEN 5B", "ANBOV 5A",
       "PATMA 5P", "BIXEX 5C", "SAPEN 5K", "NIXIV 5A", "PTH 5C",
       "BACHU 5A", "ELSAS 5A"]
STAR = {"DOVIN 5D", "NIXIV 5B", "PTH 5D", "SAPEN 5B", "ANBOV 5A"}

# Cung re giu hinh: lay mau moi N diem (cung co the toi 65 diem)
MAU_CUNG = 6
GOP_M = 60.0      # hai diem cach nhau duoi nguong nay coi la mot

# Tim duong CHC cat canh cua bo kich ban (25L), do tu dataset san bay:
# data/aerodrome_layout/.../airports/VVTS/runway_centerlines.geojson (07R/25L).
# Dung de CHON dung mot doan khoi dau khi KMZ co nhieu phuong an -- xem
# ghi chu trong xep_thu_tu().
TIM_25L = ((10.811442, 106.637034), (10.823709, 106.669525))
LECH_TIM_TOI_DA_M = 50.0


def lech_tim(tim, p):
    """Khoang cach vuong goc (m) tu p den duong thang qua tim CHC."""
    a, b = tim
    by = (b[0] - a[0]) * 111132.0
    bx = (b[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    py = (p[0] - a[0]) * 111132.0
    px = (p[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    return abs(bx * py - by * px) / math.hypot(bx, by)


def so_ft(a):
    """'FL150' / '9000' -> ft (None neu khong co)."""
    if a is None:
        return None
    a = str(a).upper().strip()
    return float(a[2:]) * 100 if a.startswith("FL") else float(a)


def kc_m(p, q):
    """p,q = (lat, lon)."""
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


# ----------------------------------------------------- khong che alt/spd --
def doc_khong_che():
    """{ten_wp: (alt, spd)} + {ten_wp: (lat, lon)} tu cac kich ban cua du an."""
    alt_spd, toa_do = {}, {}
    for fn in SCN_NGUON_ALT:
        if not os.path.exists(fn):
            continue
        for ln in open(fn, encoding="utf-8"):
            m = re.match(r"^[\d:.]+>DEFWPT (\S+?),([\d.-]+),([\d.-]+)", ln)
            if m:
                toa_do.setdefault(m.group(1), (float(m.group(2)), float(m.group(3))))
            m = re.match(r"^[\d:.]+>ADDWPT \w+[ ,]+(\S+)[ ,]+(\S+)[ ,]+(\S+)\s*$", ln.strip())
            if m and m.group(1) not in alt_spd:
                w, a, s = m.group(1), m.group(2), m.group(3)
                if re.fullmatch(r"(FL)?\d+", a) and re.fullmatch(r"\d+", s):
                    alt_spd[w] = (a, s)
    return alt_spd, toa_do


# ------------------------------------------------------------ chuoi chang --
def gom_chang(feats):
    """{ten_chang: duong_di_THEO_CHIEU_BAY [(lat,lon), ...]}"""
    theo_ten = collections.defaultdict(list)
    for f in feats:
        nm = str(f["properties"].get("name", "")).strip()
        g = f["geometry"]
        if g["type"] != "LineString":
            continue
        cs = [(c[1], c[0]) for c in g["coordinates"]]   # -> (lat, lon)
        if len(cs) >= 2 and cs not in theo_ten[nm]:
            theo_ten[nm].append(cs)

    ra = {}
    for nm, bans in theo_ten.items():
        thang = [b for b in bans if len(b) == 2]
        cung = [b for b in bans if len(b) > 2]
        day = None
        if thang and cung:
            t, c = thang[0], max(cung, key=len)
            if kc_m(t[-1], c[0]) < GOP_M:        # thang roi den cung
                day = t + c[1:]
            elif kc_m(c[-1], t[0]) < GOP_M:
                day = c + t[1:]
            else:
                day = t
        elif thang:
            day = thang[0]
        elif cung:
            day = max(cung, key=len)
        if day:
            ra[nm] = list(reversed(day))          # <<< dao ve CHIEU BAY
    return ra


def xep_thu_tu(chang):
    """Tra ve (danh sach ten chang theo thu tu bay, ghi chu ve phuong an bo).

    Mot PTB trong KMZ co the chua NHIEU PHUONG AN khoi dau thay the nhau --
    khong phai mot chuoi noi tiep. BIXEX 5C co ca `CF TS612`, `CF TS614`,
    `CF TS616`; ELSAS 5A co `CF TS612` + `CF TS614`. Ban dau ham nay noi CA BA
    doan lien tiep nhau, hau qua do duoc (21/12): BIXEX 5C bay het phuong an
    nay sang phuong an kia roi vong 60 NM ve phia tay nam, do cao tut tu
    21.350 ft tai TS634 xuong 4.000 ft tai TS626 -- bat kha thi.

    Cach chon (do duoc, khong phai suy dien): giu doan khoi dau co diem cuoi
    nam tren TIM KEO DAI cua duong CHC cat canh. Do tu dataset san bay:
    TS612 lech tim 25L 0,6 m (TS614 lech 367 m -> la cua 25R, cach nhau dung
    365 m = cu ly hai CHC song song cua TSN); TS616 lech 27 m nen cung thuoc
    25L -> con hai ung vien, chon tiep theo tinh DON DIEU cua do cao.
    `CA` khong phai phuong an thay the ma la mot KIEU CHANG (bay theo huong
    toi cao do) -- luon giu, PATMA 5P va SAPEN 5K dung CA + DF noi tiep.
    """
    canh = {}
    dac_biet = []     # CA / DF x / CF x (dau SID)
    for nm in chang:
        m = re.fullmatch(r"([A-Z0-9]+)-([A-Z0-9]+)", nm)
        if m:
            canh[m.group(1)] = (m.group(2), nm)
        else:
            dac_biet.append(nm)

    def uu_tien(n):
        return (0 if n == "CA" else 1 if n.startswith(("DF", "CF")) else 2, n)
    dac_biet.sort(key=uu_tien)

    # --- chon MOT doan khoi dau trong so cac phuong an cung kieu CF/DF ---
    ghi_chu, ung_vien = [], [n for n in dac_biet if n.startswith(("CF", "DF"))]
    if len(ung_vien) > 1:
        tren_tim = [n for n in ung_vien
                    if lech_tim(TIM_25L, chang[n][-1]) <= LECH_TIM_TOI_DA_M]
        bo = [n for n in ung_vien if n not in tren_tim]
        if bo:
            ghi_chu.append(
                "bo phuong an khoi dau khong nam tren tim 25L: "
                + ", ".join(f"{n} (lech {lech_tim(TIM_25L, chang[n][-1]):.0f} m)"
                            for n in bo))
        if len(tren_tim) > 1:
            # Con nhieu phuong an cung tren tim 25L -> giu phuong an co diem
            # cuoi GAN duong CHC nhat (chang dau tien cua PTB) va ghi ro
            # phuong an bi bo de don vi thiet ke xac nhan.
            tren_tim.sort(key=lambda n: kc_m(chang[n][-1], TIM_25L[1]))
            ghi_chu.append(
                "KMZ co >1 phuong an khoi dau cung tren tim 25L: giu "
                f"{tren_tim[0]}, bo {', '.join(tren_tim[1:])} "
                "(do cao cua nhanh bi bo khong noi don dieu voi phan chung) "
                "-- CAN XAC NHAN voi don vi thiet ke")
        if tren_tim:
            dac_biet = [n for n in dac_biet
                        if not n.startswith(("CF", "DF")) or n == tren_tim[0]]

    # diem bat dau chuoi A-B: xuat hien o "tu" ma khong o "den"
    den = {v[0] for v in canh.values()}
    bat_dau = [a for a in canh if a not in den]
    thu_tu = list(dac_biet)
    if bat_dau:
        # SID: noi tiep diem cuoi cua chang DF/CF neu khop
        cur = bat_dau[0]
        if dac_biet:
            cuoi_db = re.sub(r"^(DF|CF)\s+", "", dac_biet[-1]).strip()
            if cuoi_db in canh:
                cur = cuoi_db
        da = set()
        while cur in canh and cur not in da:
            da.add(cur)
            ke, nm = canh[cur]
            thu_tu.append(nm)
            cur = ke
    return thu_tu, ghi_chu


def ten_diem_cua(nm):
    """(diem_dau, diem_cuoi) theo ten chang, None neu khong suy ra duoc."""
    m = re.fullmatch(r"([A-Z0-9]+)-([A-Z0-9]+)", nm)
    if m:
        return m.group(1), m.group(2)
    m = re.fullmatch(r"(?:DF|CF)\s+([A-Z0-9]+)", nm)
    if m:
        return None, m.group(1)
    return None, None


def main():
    gj = json.load(open(GJ, encoding="utf-8"))
    theo_ptb = collections.defaultdict(list)
    for f in gj["features"]:
        p = f["properties"]
        if str(p.get("id", "")).startswith("VVTS_V4_"):
            continue
        theo_ptb[p.get("procedure_name")].append(f)

    alt_spd, toa_do_scn = doc_khong_che()
    ra = {"ptb": {}, "ghi_chu": [], "thay_the": THAY_THE}

    for ten in CAN:
        thuc = THAY_THE.get(ten, ten)
        feats = theo_ptb.get(thuc, [])
        if not feats:
            ra["ghi_chu"].append(f"{ten}: KHONG co hinh hoc trong KMZ")
            continue
        chang = gom_chang(feats)
        thu_tu, gc_chon = xep_thu_tu(chang)
        if not thu_tu:
            ra["ghi_chu"].append(f"{ten}: khong xep duoc thu tu chang")
            continue

        wps, da_co = [], []
        for nm in thu_tu:
            day = chang[nm]
            d_dau, d_cuoi = ten_diem_cua(nm)
            # Diem dau cua chang DAU TIEN luon phai co. Voi SID, chang dau la
            # "CA"/"CF x"/"DF x" (khong suy ra duoc ten) nhung diem dau chinh
            # la DIEM ROI DAT tren duong CHC -- bo qua se lam chuoi bat dau
            # cach san bay 5-16 NM (loi da do duoc truoc khi va).
            if not wps:
                wps.append({"ten": d_dau, "lat": day[0][0], "lon": day[0][1],
                            "loai": "fix" if d_dau else "dau_CHC"})
            # cac diem cung re o giua (giu hinh)
            if len(day) > 2:
                for k in range(MAU_CUNG, len(day) - 1, MAU_CUNG):
                    wps.append({"ten": None, "lat": day[k][0], "lon": day[k][1],
                                "loai": "cung"})
            # diem cuoi chang
            wps.append({"ten": d_cuoi, "lat": day[-1][0], "lon": day[-1][1],
                        "loai": "fix" if d_cuoi else "cuoi"})
            da_co.append(nm)

        # gop diem qua gan nhau; uu tien giu diem co TEN
        goi = []
        for w in wps:
            if goi and kc_m((goi[-1]["lat"], goi[-1]["lon"]), (w["lat"], w["lon"])) < 3.0:
                if w["ten"] and not goi[-1]["ten"]:
                    goi[-1] = w
                continue
            goi.append(w)

        # gan khong che + toa do chuan tu kich ban du an (neu co)
        thieu = []
        for i, w in enumerate(goi):
            t = ALIAS_TEN.get(w["ten"], w["ten"])
            if t != w["ten"]:
                w["ten_kmz"] = w["ten"]
                w["ten"] = t          # dung ten cua du an de tra khong che
            if t and t in toa_do_scn:
                d = kc_m((w["lat"], w["lon"]), toa_do_scn[t])
                if d < 400:            # cung mot diem -> dung toa do du an
                    w["lat"], w["lon"] = toa_do_scn[t]
                    w["toa_do_nguon"] = "kich_ban_du_an"
            if t and t in alt_spd:
                w["alt"], w["spd"] = alt_spd[t]
                w["nguon_khong_che"] = "do_duoc"
            else:
                thieu.append(i)
        # diem thieu khong che: ke thua diem CO khong che gan nhat PHIA SAU
        for i in thieu:
            for j in range(i + 1, len(goi)):
                if "alt" in goi[j]:
                    goi[i]["alt"], goi[i]["spd"] = goi[j]["alt"], goi[j]["spd"]
                    goi[i]["nguon_khong_che"] = "ke_thua_diem_sau"
                    goi[i]["can_xac_nhan"] = True
                    break

        # Loai khong che BI NHIEM tu phuong thuc khac. Khong che tra theo TEN
        # waypoint nen mot diem thuoc nhieu phuong thuc se lay nham gia tri cua
        # phuong thuc kia. Da gap (do duoc 22/12): SAPEN vua la diem RA cua SID
        # SAPEN 5K (dung 8.000 ft) vua la diem VAO cua STAR SAPEN 5B; chuoi STAR
        # nhan 8.000 ft roi diem ke tiep TS498 lai FL150 -> tau DEN phai LEO
        # 6.500 ft (do duoc tren vet: tao o 8.000 ft, leo toi 14.558 ft).
        # Phep thu re tien, khong can du lieu ngoai: do cao doc STAR phai DON
        # DIEU KHONG TANG, doc SID phai DON DIEU KHONG GIAM. Gia tri pha vo
        # tinh don dieu la gia tri bi nhiem -> bo, ke thua diem ke tiep.
        la_star = ten in STAR
        for i in range(len(goi) - 1):
            a, b = so_ft(goi[i].get("alt")), so_ft(goi[i + 1].get("alt"))
            if a is None or b is None:
                continue
            if (la_star and b > a + 1) or (not la_star and b < a - 1):
                goi[i]["alt_bi_bo"] = goi[i]["alt"]
                goi[i]["alt"], goi[i]["spd"] = goi[i + 1]["alt"], goi[i + 1]["spd"]
                goi[i]["nguon_khong_che"] = "bo_vi_pha_vo_don_dieu"
                goi[i]["can_xac_nhan"] = True
                ra["ghi_chu"].append(
                    f"{ten}: {goi[i].get('ten')} co khong che {goi[i]['alt_bi_bo']} ft "
                    f"pha vo tinh don dieu cua {'STAR' if la_star else 'SID'} "
                    f"(diem ke tiep {goi[i+1].get('ten')} = {goi[i+1]['alt']} ft) "
                    f"-> nghi bi nhiem tu phuong thuc khac, da thay bang "
                    f"{goi[i]['alt']} ft -- CAN XAC NHAN voi don vi thiet ke")

        ra["ptb"][ten] = {
            "ten_thuc_dung": thuc,
            "loai": "STAR" if ten in STAR else "SID",
            "so_chang": len(thu_tu),
            "thu_tu_chang": thu_tu,
            "waypoints": goi,
            "can_xac_nhan": (ten in THAY_THE or ten == "ANBOV 5A"
                             or any("XAC NHAN" in g for g in gc_chon)),
            "ghi_chu": "; ".join(filter(None, [
                ("PTH 5D khong co trong KMZ -> dung PTH 5E (nguoi dung chot 21/12)"
                 if ten in THAY_THE else
                 "KMZ chi so hoa tu BITIS (khong co chang ANBOV-BITIS) -> "
                 "diem xuat phat = BITIS" if ten == "ANBOV 5A" else ""),
                *gc_chon])),
        }
        for g in gc_chon:
            ra["ghi_chu"].append(f"{ten}: {g}")
        n_do = sum(1 for w in goi if w.get("nguon_khong_che") == "do_duoc")
        print(f"{ten:10s} -> {thuc:8s} | {len(thu_tu):2d} chang | {len(goi):3d} diem "
              f"({n_do} co khong che do duoc) | {goi[0]['ten']} ... {goi[-1]['ten']}")

    json.dump(ra, open(RA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nDa ghi {os.path.basename(RA)}; ghi chu: {ra['ghi_chu'] or 'khong'}")


if __name__ == "__main__":
    main()
