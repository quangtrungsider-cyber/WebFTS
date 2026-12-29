"""Hieu chuan MOC CHAM BANH cua TSNLT-25-23-CHIA48 (buoc 4/7).

VAN DE
------
`_probe_tsnlt_chia48.py` do thoi gian bay cua MOT tau bay chay RIENG LE: tha dung
tai diem vao STAR luc t = 0, khong co tau nao khac, khong co pha mat dat. Trong
kich ban DAY DU thi mot vai phan tram sai khac van con: do duoc 1,5-2,5 s cho
nhanh TSN. Tai moc cham banh tau dang chay ~145 kt nen 2 s thanh ~150 m, va buoc
nhay vi tri khi chuyen tu bay sang lan dung bang chung ay (xem muc 32 cua bo
kiem chung).

Bo sinh khong the "kich hoat MOVE theo vi tri": kich ban BlueSky la chuoi lenh
THEO THOI GIAN, khong co lenh dieu kien. Vi the phai hieu chuan: DO sai lech tren
chinh vet mo phong roi cong vao `t_td`.

CACH DO -- KHONG dung toc do tuc thoi cua engine
------------------------------------------------
Voi moi chuyen den, do thoi diem tau bay TOI dich cua lenh MOVE dau tien. Chi xet
doan vet TRUOC khi MOVE tac dong -- sau do vi tri trong vet la do MOVE dat, do
vao do la do chinh cai minh vua ghi.

Tren doan ay tau bay THUONG CHUA toi noi (do duoc con 110-175 m), nen phai NGOAI
SUY chu khong phai noi suy -- xem khoi chu thich cua `thoi_diem_toi_dich`. Toc do
khep dich lay tu CHINH DICH CHUYEN cua hai mau cuoi, khong dung toc do tuc thoi
cua engine (huong dan muc 4.4). Sai lech = t_toi_dich - t_DELRTE, luon DUONG.

PHAM VI
-------
Chi hieu chuan cac chuyen ma BO SINH NAY dieu khien moc cham banh:
  * 14 chuyen den cua VVTS  -> cong vao `t_td`
  * HVN307                  -> doi `t_spawn` (lo trinh da duoc keo dai toi AGSIS)
9 chuyen den con lai cua VVLT duoc nhap NGUYEN VAN tu
VVLT-48CHUYEN-LT754-23R23L.scn (quyet dinh 28/12/2026: chi sua HVN307) nen chi
DO va GHI LAI, khong sua.

Dau vao : Kich_ban_TSN-LT_NEW/TSNLT-25-23-CHIA48.scn + TSNLT-25-23-CHIA48.track.json
Dau ra  : TSNLT-25-23-CHIA48.calib.json
Chay lai: sinh -> kiem chung (co mo phong) -> hieu chuan -> sinh lai -> kiem chung
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "TSNLT-25-23-CHIA48"
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
TRACK = os.path.join(HERE, f"{TEN}.track.json")
RULES = os.path.join(HERE, "tsnlt_chia48_25_23_rules.json")
OUT = os.path.join(HERE, f"{TEN}.calib.json")

RE_GIO = re.compile(r"^(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)>(.*)$")
NGUONG_DUNG_S = 0.05        # duoi tri nay coi nhu da khop, khong hieu chuan nua

# Chuyen duoc hieu chinh bang `t_spawn` thay vi `t_td` -- rieng HVN307 cua nhanh
# CHIA48, chuyen duy nhat co lo trinh tren khong duoc dung lai (tha tai AGSIS).
#
# PHAI de thanh THAM SO chu khong ghi cung ten: `_calib_tsnlt_48x2.py` dung lai
# tep nay, ma nhanh VVLT cua kich ban 96 chuyen GIU NGUYEN callsign khong hau to
# 'T' -- tuc o do CO MOT chuyen cung ten HVN307, nhung la chuyen cua Long Thanh,
# nhap nguyen van, tuyet doi khong duoc dong vao. Bo 48X2 dat bang nay thanh rong.
ACID_HIEU_CHINH_SPAWN = {"HVN307"}


def vincenty(a, b):
    """Cu ly WGS-84 giua hai diem [lat, lon], met."""
    f = 1.0 / 298.257223563
    A, B = 6378137.0, 6356752.314245
    L = math.radians(b[1] - a[1])
    U1 = math.atan((1 - f) * math.tan(math.radians(a[0])))
    U2 = math.atan((1 - f) * math.tan(math.radians(b[0])))
    sU1, cU1, sU2, cU2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam, it = L, 0
    while it < 200:
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.sqrt((cU2 * sl) ** 2 + (cU1 * sU2 - sU1 * cU2 * cl) ** 2)
        if ss == 0.0:
            return 0.0
        cs = sU1 * sU2 + cU1 * cU2 * cl
        sig = math.atan2(ss, cs)
        sa = cU1 * cU2 * sl / ss
        c2 = 1.0 - sa * sa
        c2m = cs - 2.0 * sU1 * sU2 / c2 if c2 != 0.0 else 0.0
        C = f / 16.0 * c2 * (4.0 + f * (4.0 - 3.0 * c2))
        lam0 = lam
        lam = L + (1.0 - C) * f * sa * (
            sig + C * ss * (c2m + C * cs * (-1.0 + 2.0 * c2m ** 2)))
        if abs(lam - lam0) < 1e-12:
            break
        it += 1
    u2 = c2 * (A * A - B * B) / (B * B)
    Ac = 1.0 + u2 / 16384.0 * (4096.0 + u2 * (-768.0 + u2 * (320.0 - 175.0 * u2)))
    Bc = u2 / 1024.0 * (256.0 + u2 * (-128.0 + u2 * (74.0 - 47.0 * u2)))
    dsig = Bc * ss * (c2m + Bc / 4.0 * (
        cs * (-1.0 + 2.0 * c2m ** 2)
        - Bc / 6.0 * c2m * (-3.0 + 4.0 * ss ** 2) * (-3.0 + 4.0 * c2m ** 2)))
    return B * Ac * (sig - dsig)


def thoi_diem_toi_dich(mau, muc_tieu):
    """Thoi diem tau bay TOI `muc_tieu`, suy tu doan vet TRUOC do.

    BAY DA TRA GIA (28/12/2026, ngay trong chinh tep nay): lan dau viet ham nay
    di tim CUC TIEU cua d^2 tren doan vet -- nhung tai thoi diem DELRTE tau bay
    VAN CHUA toi noi (do duoc 110-175 m con lai), nen d^2 giam DON DIEU va cuc
    tieu luon roi vao MAU CUOI. Ket qua la sai lech do duoc mang dau AM (-0,04
    den -0,96 s) trong khi thuc te phai la DUONG: tau toi noi MUON hon moc.
    Phai NGOAI SUY, khong phai noi suy.

    Toc do tiep can dich lay tu CHINH DICH CHUYEN cua hai mau cuoi, KHONG dung
    toc do tuc thoi cua engine (huong dan muc 4.4).

    `mau` = [[t, lat, lon, ...]]. Tra (t_toi_dich, cu_ly_con_lai_m, v_m_tren_s).
    """
    if len(mau) < 3:
        return None, None, None
    d = [vincenty((m[1], m[2]), muc_tieu) for m in mau]
    i = min(range(len(d)), key=lambda k: d[k])
    if 0 < i < len(d) - 1:
        # Da di qua dich ngay trong doan vet -> noi suy parabol tren d^2
        t0, t1, t2 = mau[i - 1][0], mau[i][0], mau[i + 1][0]
        y0, y1, y2 = d[i - 1] ** 2, d[i] ** 2, d[i + 1] ** 2
        h1, h2 = t1 - t0, t2 - t1
        a = ((y2 - y1) / h2 - (y1 - y0) / h1) / (h2 + h1)
        if a > 0.0:
            b = (y1 - y0) / h1 - a * (2.0 * t0 + h1)
            return float(min(max(-b / (2.0 * a), t0), t2)), d[i], None
        return mau[i][0], d[i], None
    # CHUA toi dich -> ngoai suy tuyen tinh tren cu ly con lai
    j = len(mau) - 1
    dt = mau[j][0] - mau[j - 1][0]
    if dt <= 0.0:
        return mau[j][0], d[j], None
    v = (d[j - 1] - d[j]) / dt              # m/s dang KHEP LAI dich
    if v <= 0.1:
        return None, d[j], v
    return mau[j][0] + d[j] / v, d[j], v


def doc_scn():
    """(delrte: {acid: t}, move1: {acid: (t, lat, lon)}, cre: {acid: t})."""
    delrte, move1, cre = {}, {}, {}
    for d in open(SCN, encoding="utf-8"):
        m = RE_GIO.match(d.strip())
        if not m:
            continue
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        c = m.group(4).strip()
        u = c.upper()
        if u.startswith("DELRTE "):
            a = c.split()[1]
            if a not in delrte:
                delrte[a] = t
        elif u.startswith("MOVE "):
            p = c.split(None, 1)[1].split(",")
            a = p[0].strip()
            if a in delrte and a not in move1:
                move1[a] = (t, float(p[1]), float(p[2]))
        elif u.startswith("CRE "):
            cre[c.split(None, 1)[1].split(",")[0].strip()] = t
    return delrte, move1, cre


def main():
    if not os.path.exists(TRACK):
        raise SystemExit(f"[LOI] chua co {os.path.basename(TRACK)} -- chay "
                         f"_verify_tsnlt_chia48.py (co mo phong) truoc")
    tr = json.load(open(TRACK, encoding="utf-8"))["mau"]
    r = json.load(open(RULES, encoding="utf-8"))
    arr_ts = {c["callsign"] for c in r["chuyen_bay_vvts"] if c["loai"] == "ARR"}
    delrte, move1, _cre = doc_scn()
    truoc_do = {}
    if os.path.exists(OUT):
        truoc_do = json.load(open(OUT, encoding="utf-8")).get("hieu_chinh", {})

    sua, chi_do = {}, {}
    for a, t_dr in sorted(delrte.items(), key=lambda kv: kv[1]):
        if a not in tr or a not in move1:
            continue
        _t_mv, la, lo = move1[a]
        # CHI doan vet TRUOC khi MOVE tac dong -- sau do vi tri la do MOVE dat.
        truoc = [m for m in tr[a] if m[0] <= t_dr]
        if len(truoc) < 3:
            continue
        t_toi, d_con, v = thoi_diem_toi_dich(truoc, (la, lo))
        if t_toi is None:
            continue
        lech = t_toi - t_dr
        ghi = {"t_DELRTE_s": round(t_dr, 2), "t_tau_toi_dich_s": round(t_toi, 2),
               "lech_s": round(lech, 3), "cu_ly_con_lai_m": round(d_con, 1),
               "toc_do_khep_dich_m_tren_s": (round(v, 2) if v is not None else None)}
        chi_do[a] = ghi
        # CONG DON. Vet nay la vet cua lan sinh TRUOC, da mang san hieu chinh cu;
        # `lech` do duoc la phan DU. Neu ghi de bang `lech` thi vong lap se bat
        # ve 0 va buoc nhay quay lai nhu cu -- da gap dung bay nay 28/12/2026.
        cu = float((truoc_do.get(a) or {}).get("cong_them_s", 0.0))
        if a in arr_ts:
            # `t_td` LA moc DELRTE: tau toi muon => DOI DELRTE muon theo (+).
            sua[a] = {"doi_tuong": "t_td", "cong_them_s": round(cu + lech, 3),
                      "hieu_chinh_truoc_s": round(cu, 3), "phan_du_s": round(lech, 3),
                      **ghi}
        elif a in ACID_HIEU_CHINH_SPAWN:
            # `t_spawn` la luc THA tau: tau toi muon => THA SOM hon (-). DAU
            # NGUOC voi t_td, de nham la lan sau cang lech.
            sua[a] = {"doi_tuong": "t_spawn", "cong_them_s": round(cu - lech, 3),
                      "hieu_chinh_truoc_s": round(cu, 3), "phan_du_s": round(lech, 3),
                      **ghi}
        if a in sua and abs(sua[a]["cong_them_s"]) < NGUONG_DUNG_S:
            del sua[a]

    ngoai = sorted(set(chi_do) - set(sua))
    out = {
        "ten": TEN, "buoc": "4/7 hieu chuan moc cham banh",
        "nguon": {"scn": os.path.basename(SCN), "track": os.path.basename(TRACK)},
        "phuong_phap": ("thoi diem vet o gan dich cua MOVE dau tien nhat, noi suy "
                        "PARABOL tren d^2, CHI xet doan vet truoc khi MOVE tac dong"),
        "nguong_dung_s": NGUONG_DUNG_S,
        "pham_vi": ("chi hieu chuan 14 chuyen den VVTS (doi t_td) va HVN307 (doi "
                    "t_spawn); 9 chuyen den VVLT con lai nhap nguyen van nen chi DO"),
        "hieu_chinh": sua,
        "do_duoc_toan_bo": chi_do,
        "khong_hieu_chinh": ngoai,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    v = [x["lech_s"] for x in chi_do.values()]
    print(f"Do {len(chi_do)} chuyen den: lech {min(v):+.3f} .. {max(v):+.3f} s")
    # KHONG ghi cung so chuyen vao day: tep nay con duoc _calib_tsnlt_48x2.py
    # dung lai cho kich ban 96 chuyen (24 ARR VVTS, khong co HVN307).
    print(f"Hieu chinh {len(sua)} chuyen (ARR cua VVTS, + t_spawn neu co); "
          f"giu nguyen {len(ngoai)} chuyen nhap nguyen van")
    for a, x in sorted(sua.items(), key=lambda kv: kv[1]["t_DELRTE_s"]):
        print(f"  {a:9s} {x['doi_tuong']:8s} {x['hieu_chinh_truoc_s']:+7.3f} "
              f"{x['phan_du_s']:+7.3f} du -> {x['cong_them_s']:+7.3f} s "
              f"(con {x['cu_ly_con_lai_m']:6.1f} m toi dich)")
    print(f"Da ghi {os.path.basename(OUT)}")


if __name__ == "__main__":
    main()
