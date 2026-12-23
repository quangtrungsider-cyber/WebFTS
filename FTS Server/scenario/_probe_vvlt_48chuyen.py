"""PHASE 2 — BADA PROBE cho kich ban VVLT-48CHUYEN-LT754-23R23L.

MUC TIEU
--------
Do THOI GIAN BAY THUC TE duoi mo hinh hieu nang BADA tu diem dau STAR (IAF) toi
diem hoi tu LT754 cho 24 chuyen HA CANH, roi TINH NGUOC thoi diem tha (t_spawn)
sao cho cac chuyen qua LT754 cach nhau dung 150,0 s.

    t_target_LT754[k] = T_base + (k-1) * 150,0
    t_spawn[1]        = T_base                       (ARR vi tri 1 tha NGAY tai LT754)
    t_spawn[k]        = t_target[k] - dt_to_LT754[k] (k = 2..24, tha tai IAF)
    T_base            = lam tron LEN boi 30 s cua max_{k=2..24}(dt[k] - (k-1)*150)

Ket qua -> VVLT-48CHUYEN-LT754-23R23L.probe.json

PHUONG PHAP DO
--------------
*  KHONG uoc luong. Moi tri so dt deu do bang MO PHONG HEADLESS THAT
   (`bs.init(mode='sim', detached=True)`, `performance_model = 'bada'`), moi
   chuyen mot TIEN TRINH RIENG -> khong con trang thai thua giua hai lan do.
   Guide muc 4.3: "Uoc luong thoi gian bay sai hang chuc giay" (do duoc trung
   binh 52 s, lon nhat 85 s).
*  Lay mau 0,25 s (yeu cau <= 0,25 s). Thoi diem qua LT754 lay bang NOI SUY
   PARABOL tren binh phuong cu ly (d^2 la ham BAC HAI chinh xac theo t khi
   chuyen dong gan thang) qua 3 mau quanh cuc tieu -> sai so << 0,5 s.
*  Cu ly do bang VINCENTY tren ellipsoid WGS-84, DUNG MOT CONG THUC o moi noi
   trong file nay. Kiem lai duoc ho so luat: LT754 cach nguong 23R 10,489 NM
   (assert ngay dau `main()`).
*  GOM NHOM: dt chi phu thuoc (STAR, loai tau bay) nen 24 chuyen chi can 14 lan
   chay. Cac lan chay doc lap nhau -> chay song song (mac dinh 4 tien trinh).

BAY CUA ENGINE DA XU LY TUONG MINH
----------------------------------
1. `IC` KHONG kem tien to 'scenario/' (settings.cfg da co scenario_path).
2. Waypoint cuoi: chuoi KEO QUA LT754 het ca doan tiep can cuoi + diem cham
   banh + diem chay xa 1.600 m. Neu dung ngay tai LT754 thi engine xoa tau tai
   do va khong con mau de noi suy cuc tieu.
3. TUYET DOI khong phat `SPD` cho tau dang bay (SPD dat swvnavspd=False va tau
   bo qua moi khong che). Toc do ban dau truyen qua tham so cua `CRE`, phan con
   lai de `VNAV` dieu khien.
4. MOI `ADDWPT` deu co CA cao do VA toc do — ca 6 STAR *9P va transition TEGAR
   deu KHONG co `speed_raw` nao (da kiem tung chang; xem
   vvlt_48chuyen_rules.json > phuong_thuc.toc_do_tren_STAR). Thieu toc do thi
   engine giu nguyen toc do vao / tang toi VMO (guide muc 4.3).
5. Khong dung `MOVE` tren khong — chi `LNAV ON` + `VNAV ON`.
6. Khong dung `ATDIST`/`DELAY`; moi lenh dat theo thoi gian tuyet doi.
7. Engine bat dau doi toc do TRUOC fix mot cu ly theo `distaccel`, nen chen
   them MOC TOC DO tai 25 NM va 15 NM truoc nguong 23R. Cac moc nay nam DUNG
   TREN polyline da cong bo, cao do lay dung cao do cua chinh duong 3D trong
   KMZ (da kiem: z cua KMZ noi suy TUYEN TINH giua hai dau chang, nen noi suy
   theo cu ly = doc thang gia tri cong bo, khong phai bia).
8. Duong dan repo co dau tieng Viet: ma cua tien trinh con la ASCII thuan,
   duong dan truyen qua BIEN MOI TRUONG, dat PYTHONUTF8=1 (guide muc 4.5).

GIA DINH PHAI DAT (deu ghi vao JSON ket qua voi co `can_xac_nhan`)
------------------------------------------------------------------
A. Toc do tren STAR: nguon KHONG co. Dung bac thang theo CU LY CON LAI DOC VET
   BAY toi nguong 23R (xem docstring cua `chuoi_bay` ve ly do khong dung cu ly
   duong chim bay): >= 25 NM -> 250 kt (tran toc do tieu chuan duoi FL100 cua
   ICAO Doc 4444, SUY DIEN); 25 NM / 10,489 NM / 5 NM / cham banh -> bang
   APPROACH_SPEEDS (dan xuat tu BADA Vstall) trong `_gen_kb5_1hour.py`; hai
   cong 10 NM va 5 NM bi KEP lai theo quy dinh 3.10.2 (160-180 kt va 150-160
   kt) dung nhu `_calib_vvlt_2cap.py` da lam. Giua cac moc: noi suy tuyen tinh.
B. Chang nao co `speed_raw` cong bo ('-210' tai LT760 va LT482) thi KEP them
   theo tri cong bo do.
C. Cao do tha tai IAF: lay `start_alt_raw` cong bo, nhung KEP khong duoi cao do
   cong bo cua fix KE TIEP. Ly do: NIXIV 9P ghi '+7000' tai NIXIV roi '+FL130'
   tai XOBAV — tha dung tri san se bat tau LEO 6.000 ft roi moi xuong. Ca hai
   deu la MUC TOI THIEU ('+' = at or above) nen chon tri rang buoc o ha luu.
D. Doan ha cuoi (@670 ft phang 1,5 NM cuoi): giu nguyen hinh hoc ngang cong bo,
   thay cao do bang duong ha 3,0 do toi 50 ft tren nguong — y het hai bo sinh
   VVLT da chay duoc. Tu 23/12/2026 moc nguong 23R la 61,617 m (202,16 ft,
   Bang 5 cua Thuyet minh PTB V4.1) thay cho 50,0 m, nen cao do vuot nguong la
   252 ft chu khong con 214 ft. Diem cham banh 400 m va diem chay xa 1.600 m
   sau nguong khong co trong nguon (ke thua mau TSTD/TSRO cua VVTS-48F); HAI
   DIEM NAY DUOC GHIM 0 ft giong bo sinh — xem ghi chu trong `main`.
   Ca ba muc nay nam SAU LT754 nen khong anh huong tri dt do duoc.

CHAY
----
    .venv/Scripts/python.exe "FTS Server/scenario/_probe_vvlt_48chuyen.py"
    ... --song-song 1     (chay tuan tu neu may yeu)
    ... --chi AGSIS9P-B789  (chi chay mot to hop, de go loi)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FTS = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

import _gen_vvlt_2chuyen as G  # noqa: E402  (chi dung ham doc du lieu thuan tuy)

TEN = "VVLT-48CHUYEN-LT754-23R23L"
RULES = os.path.join(HERE, "vvlt_48chuyen_rules.json")
PROC = os.path.join(REPO, "WebATM", "static", "data", "vatm_kmz",
                    "procedures_by_airport", "vatm_procedures_VVLT.geojson")
OUT = os.path.join(HERE, f"{TEN}.probe.json")

SEED = 20261222          # = vvlt_48chuyen_rules.json > seed (tai lap tren moi may)
GIAN_CACH_S = 150.0      # rules > gian_cach_s.tai_LT754_s
BOI_T_BASE_S = 30.0      # T_base lam tron len boi 30 s
DT_MAU = 0.25            # buoc lay mau (yeu cau <= 0,25 s)
T_END_S = 3600.0         # tran thoi gian mo phong moi lan chay
FT_PER_M = 1.0 / 0.3048
NM_M = 1852.0
IAP = "RNP Z RWY23R"

# Moc toc do chen them tren vet cong bo (CU LY CON LAI doc vet toi nguong, NM).
# Ly do: guide "dat gioi han toc do o CA fix lien truoc" — transition TEGAR chi
# co DUNG MOT chang dai 26,16 NM nen khong co fix nao de dat moc.
MOC_CU_LY_NM = (25.0, 15.0)
MOC_TOI_THIEU_NM = 1.0   # bo qua moc neu trung fix san co trong vong 1 NM

# STAR ket thuc o fix nao -> doan transition nao cua IAP RNP Z RWY23R.
# 'Transition AKVUK (@7000)' la lua chon da ghi trong rules >
# phuong_thuc.iap.chon_transition_AKVUK (can_xac_nhan = true): hai STAR ket thuc
# tai AKVUK deu ban giao o @7000, khop diem dau cua bien the nay.
TRANSITION = {
    "TEGAR": "Transition TEGAR",
    "DUKEK": "Transition DUKEK",
    "AKVUK": "Transition AKVUK (@7000)",
}

# Lich toc do tiep can (toc do@25NM, @10NM, @5NM, cham banh) — nguyen van
# APPROACH_SPEEDS trong FTS Server/scenario/_gen_kb5_1hour.py (dan xuat tu BADA
# Vstall). Chi giu 5 loai tau bay co trong 24 chuyen den cua ho so luat.
TOC_DO_TIEP_CAN = {
    "A320": (205, 165, 150, 130),
    "A321": (205, 165, 155, 135),
    "E190": (200, 160, 150, 120),
    "A359": (215, 170, 155, 145),
    "B789": (215, 170, 155, 145),
}
TOC_DO_CAO_NM = 250.0    # SUY DIEN: tran 250 kt duoi FL100 cua ICAO Doc 4444
# Quy dinh 3.10.2 (nguoi dung xac nhan 22/12 la AP DUNG cho Long Thanh):
#   cong 10 NM: 160-180 kt  |  cong 5 NM: 150-160 kt
# Lay giua dai de con du tru cho bay `distaccel`, y nguyen _calib_vvlt_2cap.py.
KEP_CONG_10 = (165.0, 178.0)
KEP_CONG_5 = (155.0, 158.0)


# ----------------------------------------------------------------- hinh hoc
def vincenty(a, b):
    """Cu ly WGS-84 giua hai diem [lon, lat], met. Mot cong thuc duy nhat dung
    cho MOI phep do cu ly trong file nay (yeu cau 'nhat quan')."""
    f = 1.0 / 298.257223563
    A, B = 6378137.0, 6356752.314245
    L = math.radians(b[0] - a[0])
    U1 = math.atan((1 - f) * math.tan(math.radians(a[1])))
    U2 = math.atan((1 - f) * math.tan(math.radians(b[1])))
    sU1, cU1, sU2, cU2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam, lam0 = L, 2 * math.pi
    it = 0
    while abs(lam - lam0) > 1e-12 and it < 200:
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.sqrt((cU2 * sl) ** 2 + (cU1 * sU2 - sU1 * cU2 * cl) ** 2)
        if ss == 0.0:
            return 0.0
        cs = sU1 * sU2 + cU1 * cU2 * cl
        sig = math.atan2(ss, cs)
        sa = cU1 * cU2 * sl / ss
        c2 = 1 - sa * sa
        c2m = cs - 2 * sU1 * sU2 / c2 if c2 != 0 else 0.0
        C = f / 16 * c2 * (4 + f * (4 - 3 * c2))
        lam0 = lam
        lam = L + (1 - C) * f * sa * (
            sig + C * ss * (c2m + C * cs * (-1 + 2 * c2m * c2m)))
        it += 1
    u2 = c2 * (A * A - B * B) / (B * B)
    Ac = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    Bc = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    dsig = Bc * ss * (c2m + Bc / 4 * (cs * (-1 + 2 * c2m * c2m) - Bc / 6 * c2m
                      * (-3 + 4 * ss * ss) * (-3 + 4 * c2m * c2m)))
    return B * Ac * (sig - dsig)


# ----------------------------------------------------------- chuoi diem bay
def _alt_chang(pr, co, lay_dau=False):
    """Cao do mot dau chang: uu tien bang ma hoa, neu khong co thi lay z cua
    chinh duong 3D trong KMZ (van la so lieu cong bo)."""
    raw = pr.get("start_alt_raw") if lay_dau else pr.get("alt_raw")
    a = G.alt_ft(raw)
    if a is not None:
        return a, f"bang ma hoa ({raw})"
    p = co[0] if lay_dau else co[-1]
    if len(p) >= 3 and p[2] is not None:
        return round(p[2] * FT_PER_M, 0), "duong 3D KMZ"
    raise SystemExit(f"[LOI] chang {pr.get('name')} khong co cao do o ca hai nguon")


def chuoi_bay(proc, r, star, actype):
    """Chuoi diem bay IAF -> LT754 -> cham banh -> chay xa.

    Tra (diem, i_lt754, ...) voi diem = [{ten, lon, lat, alt_ft, spd_kt, nguon,
    d_thr_nm, rem_nm}, ...] va i_lt754 = chi so cua LT754 trong danh sach.

    `rem_nm` = CU LY CON LAI DOC THEO VET BAY toi nguong 23R (khong phai cu ly
    duong chim bay). Bac thang toc do phai dung tri nay: STAR SAPEN 9P co chang
    LT600-DUKEK dai 24,13 NM nhung LUON vao sat nguong toi 7,9 NM o giua chang
    roi lui ra 11,13 NM tai DUKEK — neu xep toc do theo cu ly duong chim bay thi
    bac thang khong don dieu va tau bi ep xuong toc do cong 10 NM khi con cach
    nguong 24 NM duong bay. Cu ly doc vet con khop DUNG nghia cong 10 NM / 5 NM
    cua quy dinh 3.10.2: LT754 cho rem = 10,49 NM = 5,00 + 5,49 NM cong bo.
    """
    thr = [r["duong_chc"]["23R"]["nguong_lon"], r["duong_chc"]["23R"]["nguong_lat"]]
    thr_ft = r["duong_chc"]["23R"]["nguong_elev_m"] * FT_PER_M
    ds = r["phuong_thuc"]["star"][star]
    iaf = ds["fix_vao"]
    end_fix = ds["fix_ket_thuc"]

    # `vet` = toan bo dinh polyline tu IAF toi RW23R (dung de tinh rem_nm va de
    # chen moc toc do); `diem` chi giu cac diem se phat thanh ADDWPT.
    vet = []

    def noi_vet(poly):
        """Noi polyline mot chang vao vet, bo dinh trung voi dinh cuoi hien co."""
        for p in poly:
            if vet and vincenty(vet[-1], p) < 1.0:
                continue
            vet.append([p[0], p[1]])
        return len(vet) - 1

    # ---- STAR: diem dau + diem cuoi tung chang
    legs = G.chang_cua(proc, star)
    if not legs:
        raise SystemExit(f"[LOI] khong thay chang nao cua STAR {star}")
    a0, src0 = _alt_chang(legs[0][0], legs[0][1], lay_dau=True)
    vet.append([legs[0][1][0][0], legs[0][1][0][1]])
    diem = [{"ten": iaf, "lon": vet[0][0], "lat": vet[0][1],
             "alt_ft": a0, "spd_kt": None, "nguon": f"STAR IAF {src0}",
             "ivet": 0}]
    for pr, co in legs:
        a, src = _alt_chang(pr, co)
        iv = noi_vet(co)
        diem.append({"ten": pr["end_fix"], "lon": co[-1][0], "lat": co[-1][1],
                     "alt_ft": a, "spd_kt": G.spd_kt(pr.get("speed_raw")),
                     "nguon": f"STAR {src}", "ivet": iv})

    # GIA DINH C: khong de tau LEO o chang dau (NIXIV 9P: +7000 roi +FL130).
    leo = None
    if diem[0]["alt_ft"] < diem[1]["alt_ft"]:
        leo = (diem[0]["alt_ft"], diem[1]["alt_ft"])
        diem[0]["alt_ft"] = diem[1]["alt_ft"]
        diem[0]["nguon"] += f" (KEP len {diem[1]['alt_ft']:.0f} ft, tranh leo)"

    # ---- IAP transition toi LT754
    seg = TRANSITION[end_fix]
    tr = G.chang_cua(proc, IAP, seg)
    if not tr:
        raise SystemExit(f"[LOI] khong thay transition '{seg}' cua {IAP}")
    for pr, co in tr:
        a, src = _alt_chang(pr, co)
        iv = noi_vet(co)
        diem.append({"ten": pr["end_fix"], "lon": co[-1][0], "lat": co[-1][1],
                     "alt_ft": a, "spd_kt": G.spd_kt(pr.get("speed_raw")),
                     "nguon": f"IAP {seg} {src}", "ivet": iv})
    if diem[-1]["ten"] != "LT754":
        raise SystemExit(f"[LOI] transition '{seg}' khong ket thuc tai LT754 "
                         f"(ket thuc {diem[-1]['ten']})")
    i_lt754 = len(diem) - 1

    # ---- doan tiep can cuoi (GIU hinh hoc ngang cong bo)
    fin = G.chang_cua(proc, IAP, "Final approach")
    pr0, co0 = fin[0]                                   # LT754 -> LT752
    a, src = _alt_chang(pr0, co0)
    iv = noi_vet(co0)
    diem.append({"ten": pr0["end_fix"], "lon": co0[-1][0], "lat": co0[-1][1],
                 "alt_ft": a, "spd_kt": G.spd_kt(pr0.get("speed_raw")),
                 "nguon": f"IAP final {src}", "ivet": iv})
    pr1, co1 = fin[1]                                   # LT752 -> RW23R (@670 phang)
    tch = float(r["phuong_thuc"]["iap"]["doan_ha_cuoi"]["tch_ft"])
    goc = math.radians(float(r["phuong_thuc"]["iap"]["doan_ha_cuoi"]["goc_ha_do"]))
    for p in co1[1:]:
        iv = noi_vet([p])
        d = vincenty(p, thr)
        diem.append({"ten": "RW23R" if d < 1.0 else None, "lon": p[0], "lat": p[1],
                     "alt_ft": round(thr_ft + tch + d * math.tan(goc) * FT_PER_M, 0),
                     "spd_kt": None, "nguon": "IAP final (cao do 3,0 do SUY DIEN)",
                     "ivet": iv})
    # diem cham banh + diem chay xa (guide muc 4.1 — waypoint cuoi phai xa hon
    # su kien cuoi can do). Ca hai nam SAU LT754 nen khong anh huong tri dt.
    der = [r["duong_chc"]["23R"]["der_lon"], r["duong_chc"]["23R"]["der_lat"]]
    hdg_chc = G.brg(thr, der)
    for ten, dd in (("LT23RTD", 400.0), ("LT23RRO", 1600.0)):
        q = G.diem_xa(thr, dd, hdg_chc)
        diem.append({"ten": ten, "lon": q[0], "lat": q[1],
                     "alt_ft": round(thr_ft, 0), "spd_kt": None,
                     "nguon": "diem sau nguong (SUY DIEN, mau TSTD/TSRO)",
                     "ivet": None})

    # ---- cu ly tich luy doc vet -> cu ly CON LAI toi nguong (rem_nm)
    cum = [0.0]
    for j in range(1, len(vet)):
        cum.append(cum[-1] + vincenty(vet[j - 1], vet[j]))
    tong = cum[-1]                                   # vet ket thuc tai RW23R
    rem_vet = [(tong - c) / NM_M for c in cum]
    for x in diem:
        x["d_thr_nm"] = vincenty([x["lon"], x["lat"]], thr) / NM_M
        x["rem_nm"] = (rem_vet[x["ivet"]] if x["ivet"] is not None
                       else -x["d_thr_nm"])

    # ---- chen MOC TOC DO tai MOC_CU_LY_NM (cu ly con lai doc vet)
    diem, i_lt754 = chen_moc(diem, i_lt754, vet, cum, rem_vet, thr)

    # ---- bac thang toc do
    gan_toc_do(diem, i_lt754, actype)
    return diem, i_lt754, iaf, end_fix, seg, leo


def chen_moc(diem, i_lt754, vet, cum, rem_vet, thr):
    """Chen diem tai cac moc MOC_CU_LY_NM cu ly con lai, NAM TREN vet cong bo.

    Cao do lay bang noi suy theo cu ly tich luy doc chang = DUNG gia tri z cua
    duong 3D trong KMZ (da kiem: z cua KMZ chinh la noi suy tuyen tinh giua hai
    dau chang, xem docstring dau file).
    """
    ra, shift = [diem[0]], 0
    for i in range(1, len(diem)):
        x, truoc = diem[i], diem[i - 1]
        if (i <= i_lt754 and x["ivet"] is not None
                and truoc["ivet"] is not None):
            ia, ib = truoc["ivet"], x["ivet"]
            for moc in sorted(MOC_CU_LY_NM, reverse=True):
                if not (x["rem_nm"] < moc < truoc["rem_nm"]):
                    continue
                if (abs(truoc["rem_nm"] - moc) < MOC_TOI_THIEU_NM
                        or abs(x["rem_nm"] - moc) < MOC_TOI_THIEU_NM):
                    continue
                cand = range(ia + 1, ib)
                if not cand:
                    continue
                j = min(cand, key=lambda q: abs(rem_vet[q] - moc))
                fr = ((cum[j] - cum[ia]) / (cum[ib] - cum[ia])
                      if cum[ib] > cum[ia] else 0.0)
                alt = truoc["alt_ft"] + (x["alt_ft"] - truoc["alt_ft"]) * fr
                ra.append({"ten": None, "lon": vet[j][0], "lat": vet[j][1],
                           "alt_ft": round(alt, 0), "spd_kt": None,
                           "nguon": f"moc toc do {moc:.0f} NM (cu ly con lai) "
                                    f"tren vet cong bo",
                           "ivet": j, "rem_nm": rem_vet[j],
                           "d_thr_nm": vincenty(vet[j], thr) / NM_M})
                shift += 1
        ra.append(x)
    return ra, i_lt754 + shift


def toc_do_theo_cu_ly(d_nm, actype):
    """Bac thang toc do theo CU LY CON LAI doc vet (GIA DINH A, xem docstring)."""
    v25, v10, v5, vtd = TOC_DO_TIEP_CAN[actype]
    v10c = min(max(float(v10), KEP_CONG_10[0]), KEP_CONG_10[1])
    v5c = min(max(float(v5), KEP_CONG_5[0]), KEP_CONG_5[1])
    moc = [(0.0, float(vtd)), (5.0, v5c), (10.489, v10c), (25.0, float(v25))]
    if d_nm >= 25.0:
        return TOC_DO_CAO_NM
    for (d0, s0), (d1, s1) in zip(moc, moc[1:], strict=False):
        if d0 <= d_nm <= d1:
            return s0 + (s1 - s0) * (d_nm - d0) / (d1 - d0)
    return float(vtd)


def gan_toc_do(diem, i_lt754, actype):
    """Moi diem co DU ca cao do va toc do (bay 4.3)."""
    _v25, _v10, _v5, vtd = TOC_DO_TIEP_CAN[actype]
    i_rw = next((i for i, x in enumerate(diem) if x["ten"] == "RW23R"), len(diem) - 3)
    for i, x in enumerate(diem):
        cong_bo = x["spd_kt"]
        if i > i_rw:
            v = float(vtd) if x["ten"] == "LT23RTD" else 60.0
        else:
            v = toc_do_theo_cu_ly(x["rem_nm"], actype)
            if cong_bo is not None:          # GIA DINH B: kep theo tri cong bo
                v = min(v, cong_bo)
        x["spd_kt"] = round(v, 0)
        x["spd_cong_bo"] = cong_bo


# ------------------------------------------------------------ mo phong that
# Ma cua tien trinh con: ASCII THUAN, duong dan truyen qua bien moi truong
# (guide muc 4.5 — Windows ma hoa doi so theo cp1252 va lam vo chu co dau).
# KHONG dung ngat som theo cu ly: cho tau bay het chuoi roi bi engine xoa tai
# waypoint cuoi. Mot lan chay chi ~15-50 s thuc nen khong can toi uu, ma ngat
# som theo cu ly co nguy co cat nham o cac transition vong cung (AKVUK/DUKEK
# di sat nguong 23R roi moi lui ra).
MA_CHAY = r'''
import os, sys, json
sys.path.insert(0, os.environ["FTS_DIR"])
import bluesky as bs
bs.init(mode="sim", detached=True)
bs.stack.stack("IC " + os.environ["SCN_NAME"])
bs.sim.op()
DT = float(os.environ["DT_MAU"]); TE = float(os.environ["T_END"])
mau = []
nl = 0.0
while bs.sim.simt < TE:
    bs.sim.step()
    t = float(bs.sim.simt)
    if len(bs.traf.id) == 0:
        if mau:
            break
        continue
    if t + 1e-9 < nl:
        continue
    nl = t + DT
    mau.append((round(t, 4), float(bs.traf.lat[0]), float(bs.traf.lon[0]),
                round(float(bs.traf.alt[0]) * 3.280839895, 2),
                round(float(bs.traf.cas[0]) / 0.514444, 3),
                round(float(bs.traf.tas[0]) / 0.514444, 3),
                round(float(bs.traf.gs[0]) / 0.514444, 3),
                round(float(bs.traf.hdg[0]), 2)))
json.dump(mau, open(os.environ["TRACK"], "w"))
'''


def hdg_tha(diem):
    """Huong mui luc tha = phuong vi tu IAF toi diem bay ke tiep."""
    return G.brg([diem[0]["lon"], diem[0]["lat"]],
                 [diem[1]["lon"], diem[1]["lat"]])


def viet_scn(diem, actype, ten_file):
    """Sinh .scn mot tau: CRE tai IAF + ADDWPT ca chuoi + LNAV/VNAV."""
    acid = "PROBE"
    d0 = diem[0]
    hdg0 = hdg_tha(diem)
    ln = ["00:00:00.00>DTMULT 1",
          "00:00:00.00>CDMETHOD STATEBASED",
          "00:00:00.00>RESO OFF",
          f"00:00:00.00>CRE {acid},{actype},{d0['lat']:.7f},{d0['lon']:.7f},"
          f"{hdg0:.1f},{d0['alt_ft']:.0f},{d0['spd_kt']:.0f}"]
    for x in diem[1:]:
        ln.append(f"00:00:00.00>ADDWPT {acid} {x['lat']:.7f},{x['lon']:.7f} "
                  f"{x['alt_ft']:.0f} {x['spd_kt']:.0f}")
    ln.append(f"00:00:00.00>LNAV {acid} ON")
    ln.append(f"00:00:00.00>VNAV {acid} ON")
    p = os.path.join(HERE, f"{ten_file}.scn")
    open(p, "w", encoding="utf-8", newline="\n").write("\n".join(ln) + "\n")
    return p


def chay_mot(khoa, diem, actype, lt754):
    """Chay mo phong mot to hop (STAR, loai) -> danh sach mau."""
    ten_file = f"_PROBE_{khoa}"
    scn = viet_scn(diem, actype, ten_file)
    track = os.path.join(tempfile.gettempdir(), f"probe_vvlt_{khoa}.json")
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track, "SCN_NAME": ten_file,
           "DT_MAU": repr(DT_MAU), "T_END": repr(T_END_S),
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, "-c", MA_CHAY], cwd=FTS, env=env,
                           capture_output=True, text=True, timeout=3600,
                           encoding="utf-8", errors="replace")
    finally:
        if os.path.exists(scn):
            os.remove(scn)
    if r.returncode != 0:
        return None, f"tien trinh loi (rc={r.returncode}): {r.stderr[-500:]}"
    if not os.path.exists(track):
        return None, "khong co file track"
    mau = json.load(open(track))
    os.remove(track)
    if not mau:
        return None, "khong co mau — tau khong duoc tao?"
    print(f"  [{khoa}] {len(mau)} mau, t={mau[-1][0]:.1f} s, "
          f"chay {time.time() - t0:.0f} s thuc")
    return mau, None


def thoi_diem_qua(mau, lt754):
    """Noi suy thoi diem cu ly toi LT754 dat CUC TIEU.

    Fit parabol tren d^2 (ham bac hai CHINH XAC theo t khi chuyen dong gan
    thang) qua 3 mau quanh cuc tieu roi lay dinh. Tra (t, d_min_m, i).
    """
    d2 = [vincenty([m[2], m[1]], lt754) ** 2 for m in mau]
    i = min(range(len(d2)), key=lambda j: d2[j])
    if i == 0 or i == len(d2) - 1:
        return mau[i][0], math.sqrt(d2[i]), i, "cuc tieu o BIEN mau"
    t0, t1, t2 = mau[i - 1][0], mau[i][0], mau[i + 1][0]
    y0, y1, y2 = d2[i - 1], d2[i], d2[i + 1]
    den = (t0 - t1) * (t0 - t2) * (t1 - t2)
    if abs(den) < 1e-12:
        return t1, math.sqrt(y1), i, "mau trung thoi diem"
    A = (t2 * (y1 - y0) + t1 * (y0 - y2) + t0 * (y2 - y1)) / den
    B = (t2 * t2 * (y0 - y1) + t1 * t1 * (y2 - y0) + t0 * t0 * (y1 - y2)) / den
    if A <= 0:
        return t1, math.sqrt(y1), i, "parabol khong loi"
    t = -B / (2 * A)
    if not (t0 <= t <= t2):
        return t1, math.sqrt(y1), i, "dinh parabol ngoai khoang"
    return t, math.sqrt(max(0.0, y1 - A * (t1 - t) ** 2)), i, ""


def noi_suy_mau(mau, i, t, cot):
    """Noi suy tuyen tinh gia tri cot `cot` tai thoi diem t quanh chi so i."""
    j = i if mau[i][0] <= t or i == 0 else i - 1
    if j + 1 >= len(mau):
        return mau[j][cot]
    t0, t1 = mau[j][0], mau[j + 1][0]
    if t1 <= t0:
        return mau[j][cot]
    f = (t - t0) / (t1 - t0)
    return mau[j][cot] + (mau[j + 1][cot] - mau[j][cot]) * f


# ------------------------------------------------------------------- chinh
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song-song", type=int, default=4)
    ap.add_argument("--chi", default=None, help="chi chay mot khoa STAR-LOAI")
    args = ap.parse_args()

    r = G.doc(RULES)
    proc = G.doc(PROC)
    assert r["seed"] == SEED, f"seed trong rules = {r['seed']}, trong probe = {SEED}"
    assert abs(r["gian_cach_s"]["tai_LT754_s"] - GIAN_CACH_S) < 1e-9

    lt754 = [r["fix_hoi_tu"]["lon"], r["fix_hoi_tu"]["lat"]]
    thr = [r["duong_chc"]["23R"]["nguong_lon"], r["duong_chc"]["23R"]["nguong_lat"]]
    d_ref = vincenty(lt754, thr) / NM_M
    cho = r["fix_hoi_tu"]["cu_ly_den_nguong_23R"]["vincenty_wgs84_nm"]
    assert abs(d_ref - cho) < 0.002, (
        f"Vincenty cua probe cho {d_ref:.4f} NM, ho so luat ghi {cho} NM")
    print(f"LT754 cach nguong 23R {d_ref:.4f} NM (Vincenty, khop ho so luat)\n")

    arr = [c for c in r["chuyen_bay"] if c["loai"] == "ARR"]
    arr.sort(key=lambda c: c["stt"])
    assert len(arr) == 24, f"phai co 24 chuyen den, dang {len(arr)}"

    # ---- thu tu luong den: giu chuyen DAU, xao tron 23 chuyen con lai
    rnd = random.Random(SEED)
    con_lai = arr[1:]
    rnd.shuffle(con_lai)
    thu_tu = [arr[0]] + con_lai

    # ---- dung chuoi bay cho moi to hop (STAR, loai tau bay)
    to_hop, ho_so = {}, {}
    for c in arr:
        khoa = f"{c['phuong_thuc_vvlt'].replace(' ', '')}-{c['aircraft_type']}"
        ho_so[c["callsign"]] = khoa
        if khoa in to_hop:
            continue
        diem, i754, iaf, end_fix, seg, leo = chuoi_bay(
            proc, r, c["phuong_thuc_vvlt"], c["aircraft_type"])
        # HA HAI DIEM CUOI (cham banh + chay xa) VE 0 ft — giong het buoc dung
        # `to_hop` cua `_gen_vvlt_48chuyen_23R23L.main`. Hai ly do:
        #
        #  1. Do CUNG MOT chuoi. Bo sinh tu do lai moc ha canh tren chuoi ghim
        #     0 ft roi DOI CHIEU `t_LT754_s` voi `dt_to_LT754_s` cua probe va
        #     bao loi neu lech. Hai ben phai bay y het nhau thi phep doi chieu
        #     do moi co nghia.
        #  2. Tranh mot bay cua engine. Tu 23/12 cao do nguong 23R la 61,617 m
        #     (202 ft, Bang 5 V4.1) thay cho 50,0 m. Neu de hai diem cuoi o dung
        #     cao do nguong thi tau KHONG BAO GIO xuong duoi 1 ft, nen khong vao
        #     duoc pha GND: no bay bang 202 ft qua het duong CHC, toi waypoint
        #     cuoi va bi engine XOA. Dung buoc engine xoa chiec cuoi cung,
        #     `asas/statebased.py` dong 96 goi `np.max(tcpa * swconfl, 1)` tren
        #     mang 0x0 va `bs.sim.step()` VANG NGOAI LE — do duoc 23/12 tren
        #     DOVIN9P-A320 va NIXIV9P-E190 (2/19 to hop). Vong lay mau co kiem
        #     `len(bs.traf.id) == 0` nhung khong do duoc gi vi ngoai le nem ra
        #     tu BEN TRONG `step()`. Ghim 0 ft thi tau tiep dat va DUNG HAN nen
        #     khong bao gio toi waypoint cuoi.
        #
        # Ca hai diem nay nam SAU LT754 nen tri `dt` do duoc KHONG doi — da
        # kiem lai: 17/17 to hop chay duoc truoc day cho dung tri dt cu.
        for y in diem[-2:]:
            y["alt_ft"] = 0.0
        to_hop[khoa] = {"khoa": khoa, "star": c["phuong_thuc_vvlt"],
                        "actype": c["aircraft_type"], "diem": diem,
                        "i754": i754, "iaf": iaf, "end_fix": end_fix,
                        "transition": seg, "leo": leo}
    print(f"{len(arr)} chuyen den -> {len(to_hop)} to hop (STAR, loai) can do:")
    for k, v in to_hop.items():
        print(f"  {k:<16s} {v['iaf']:>6s} -> {v['end_fix']:<6s} -> LT754 | "
              f"{len(v['diem'])} wp (LT754 la wp thu {v['i754'] + 1}), "
              f"tha {v['diem'][0]['alt_ft']:.0f} ft / {v['diem'][0]['spd_kt']:.0f} kt"
              + (f"  [KEP cao do tha {v['leo'][0]:.0f}->{v['leo'][1]:.0f} ft]"
                 if v["leo"] else ""))
    print()

    muc = list(to_hop.values())
    if args.chi:
        muc = [m for m in muc if m["khoa"] == args.chi]
        if not muc:
            raise SystemExit(f"[LOI] khong co to hop '{args.chi}'")

    print(f"Chay {len(muc)} mo phong headless ({args.song_song} tien trinh song song)...")
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=max(1, args.song_song)) as ex:
        fut = {ex.submit(chay_mot, m["khoa"], m["diem"], m["actype"], lt754): m
               for m in muc}
        for f in cf.as_completed(fut):
            m = fut[f]
            m["mau"], m["loi"] = f.result()
    print(f"  xong sau {time.time() - t0:.0f} s thuc\n")

    # ---- rut tri do duoc
    for m in muc:
        if m.get("loi") or not m.get("mau"):
            m["dt"] = None
            continue
        t, dmin, i, canh = thoi_diem_qua(m["mau"], lt754)
        m["dt"] = t
        m["d_min_m"] = dmin
        m["canh_bao"] = canh
        m["alt754"] = noi_suy_mau(m["mau"], i, t, 3)
        m["ias754"] = noi_suy_mau(m["mau"], i, t, 4)
        m["gs754"] = noi_suy_mau(m["mau"], i, t, 6)
        m["t_cuoi"] = m["mau"][-1][0]
        m["so_mau"] = len(m["mau"])

    thieu = [m["khoa"] for m in muc if m["dt"] is None]
    if thieu:
        print("[CANH BAO] khong do duoc: " + ", ".join(thieu))
        for m in muc:
            if m["dt"] is None:
                print(f"   {m['khoa']}: {m.get('loi')}")

    if args.chi:
        for m in muc:
            print(json.dumps({k: v for k, v in m.items()
                              if k not in ("diem", "mau")},
                             ensure_ascii=False, indent=1, default=str))
        return

    # ---- T_base: lam tron LEN boi 30 s cua max(dt[k] - (k-1)*150), >= 0
    vt = {}
    for k, c in enumerate(thu_tu, start=1):
        m = to_hop[ho_so[c["callsign"]]]
        vt[c["callsign"]] = (k, m)
    can = [m["dt"] - (k - 1) * GIAN_CACH_S
           for cs, (k, m) in vt.items() if k >= 2 and m["dt"] is not None]
    if not can:
        raise SystemExit("[LOI] khong do duoc chuyen nao — khong tinh duoc T_base")
    T_base = max(0.0, math.ceil(max(can) / BOI_T_BASE_S) * BOI_T_BASE_S)

    ra = []
    for k, c in enumerate(thu_tu, start=1):
        m = to_hop[ho_so[c["callsign"]]]
        t_target = T_base + (k - 1) * GIAN_CACH_S
        if k == 1:
            # Tha NGAY tai LT754, huong 234 do (truc tiep can cuoi 23R, khop
            # course_true 234,1 cua chang LT754-LT752), cao do/toc do theo
            # profile tiep can cua chinh chuoi bay.
            x = m["diem"][m["i754"]]
            dt_dung = 0.0
            t_spawn = T_base
            alt754, ias754 = float(x["alt_ft"]), float(x["spd_kt"])
            tha = {"lat": x["lat"], "lon": x["lon"], "alt_ft": float(x["alt_ft"]),
                   "ias_kt": float(x["spd_kt"]), "hdg_do": 234.0}
        else:
            dt_dung = m["dt"]
            t_spawn = None if dt_dung is None else t_target - dt_dung
            alt754 = m.get("alt754")
            ias754 = m.get("ias754")
            x = m["diem"][0]
            tha = {"lat": x["lat"], "lon": x["lon"], "alt_ft": float(x["alt_ft"]),
                   "ias_kt": float(x["spd_kt"]),
                   "hdg_do": round(hdg_tha(m["diem"]), 1)}
        ra.append({
            "thu_tu": k,
            "callsign": c["callsign"],
            "aircraft_type": c["aircraft_type"],
            "star": c["phuong_thuc_vvlt"],
            "iaf": m["iaf"],
            "transition": m["transition"],
            "so_waypoint": len(m["diem"]),
            "so_waypoint_toi_LT754": m["i754"] + 1,
            "dt_to_LT754_s": None if dt_dung is None else round(dt_dung, 2),
            "t_spawn_s": None if t_spawn is None else round(t_spawn, 2),
            "t_target_LT754_s": round(t_target, 2),
            "alt_tai_LT754_ft": None if alt754 is None else round(alt754, 1),
            "ias_tai_LT754_kt": None if ias754 is None else round(ias754, 1),
            "diem_tha": "LT754" if k == 1 else m["iaf"],
            "trang_thai_tha": tha,
            "dt_tu_IAF_do_duoc_s": None if m["dt"] is None else round(m["dt"], 2),
            "cu_ly_cuc_tieu_toi_LT754_m": (None if m["dt"] is None
                                           else round(m["d_min_m"], 1)),
            "khoa_to_hop": m["khoa"],
            "loi_do": m.get("loi"),
        })

    out = {
        "ten": f"{TEN}.probe",
        "buoc": "Phase 2 — BADA probe (do dt tu IAF toi LT754 bang mo phong that)",
        "ngay_do": time.strftime("%Y-%m-%d"),
        "SEED": SEED,
        "T_base": T_base,
        "T_base_cach_tinh": (
            f"lam tron LEN boi {BOI_T_BASE_S:.0f} s cua "
            f"max_(k=2..24)(dt[k] - (k-1)*{GIAN_CACH_S:.0f}), ket qua thoa "
            f"moi t_spawn >= 0"),
        "gian_cach_tai_LT754_s": GIAN_CACH_S,
        "tong_thoi_gian_luong_den_s": round(T_base + 23 * GIAN_CACH_S, 1),
        "nguon_dt": ("mo phong headless that bs.init(mode='sim', detached=True), "
                     f"performance_model='bada', lay mau {DT_MAU} s, thoi diem qua "
                     "LT754 noi suy parabol tren d^2"),
        "cu_ly_LT754_toi_nguong_23R_nm": round(d_ref, 4),
        "cong_thuc_cu_ly": "Vincenty WGS-84 (dung o moi phep do)",
        "so_to_hop_da_do": len(to_hop),
        "thu_tu": [x["callsign"] for x in ra],
        "thu_tu_cach_tao": (
            f"giu chuyen dau theo thu tu stt cua ho so luat ({arr[0]['callsign']}) "
            f"lam vi tri 1, xao tron 23 chuyen con lai bang random.Random({SEED}).shuffle"),
        "gia_dinh": {
            "A_toc_do_tren_STAR": {
                "noi_dung": (f"d >= 25 NM -> {TOC_DO_CAO_NM:.0f} kt; cac moc 25 / "
                             "10,489 / 5 NM / cham banh lay tu APPROACH_SPEEDS "
                             "(_gen_kb5_1hour.py, dan xuat BADA Vstall); giua cac "
                             "moc noi suy tuyen tinh theo cu ly"),
                "kep_quy_dinh_3_10_2": {"cong_10NM_kt": list(KEP_CONG_10),
                                        "cong_5NM_kt": list(KEP_CONG_5)},
                "can_xac_nhan": True,
                "ly_do_suy_dien": ("Ca 6 STAR *9P va transition TEGAR KHONG co "
                                   "speed_raw nao. Tran 250 kt la tri tieu chuan "
                                   "ICAO Doc 4444 duoi FL100, khong phai so lieu "
                                   "cong bo cua VVLT."),
            },
            "B_toc_do_cong_bo": {
                "noi_dung": "Chang co speed_raw ('-210' tai LT760 va LT482) duoc KEP theo tri do",
                "can_xac_nhan": False,
            },
            "C_cao_do_tha_tai_IAF": {
                "noi_dung": ("start_alt_raw cong bo, KEP khong duoi cao do cong bo "
                             "cua fix ke tiep"),
                "ap_dung_cho": [m["khoa"] for m in to_hop.values() if m["leo"]],
                "can_xac_nhan": True,
                "ly_do_suy_dien": ("NIXIV 9P ghi '+7000' tai NIXIV roi '+FL130' tai "
                                   "XOBAV; tha dung tri san se bat tau LEO 6.000 ft. "
                                   "Ca hai la muc TOI THIEU nen chon tri rang buoc "
                                   "o ha luu."),
            },
            "D_doan_sau_LT754": {
                "noi_dung": ("doan ha cuoi 3,0 do / TCH 50 ft, diem cham banh 400 m "
                             "va diem chay xa 1.600 m sau nguong 23R"),
                "anh_huong_den_dt": "KHONG (deu nam sau LT754)",
                "can_xac_nhan": True,
            },
            "E_moc_toc_do_chen_them": {
                "noi_dung": (f"chen diem tai {list(MOC_CU_LY_NM)} NM cu ly CON LAI "
                             "doc vet, nam DUNG tren vet cong bo, cao do = z cua "
                             "duong 3D KMZ (noi suy tuyen tinh theo cu ly tich luy)"),
                "ly_do": ("guide: engine bat dau doi toc do TRUOC fix mot cu ly theo "
                          "distaccel; transition TEGAR chi co 1 chang dai 26,16 NM"),
                "can_xac_nhan": True,
            },
        },
        "ghi_chu_do": {
            "moc_qua_LT754": (
                "Lay la THOI DIEM CU LY TOI LT754 DAT CUC TIEU. Cac chuyen di "
                "transition TEGAR bay gan nhu DUNG qua LT754 (cu ly cuc tieu "
                "9-10 m) vi goc doi huong tai do chi 12 do; cac chuyen di "
                "transition AKVUK / DUKEK doi huong 323,9 -> 234,1 do (gan 90 do) "
                "nen engine CAT GOC fly-by va chi di cach LT754 860-980 m. "
                "Script kiem chung o buoc 5 phai dung DUNG tieu chi nay cho ca "
                "24 chuyen, neu khong se bao sai gian cach."),
            "do_chinh_xac_da_kiem": (
                "Do lai hai to hop voi buoc lay mau 0,05 s cho ket qua lech 0,1 ms "
                "so voi 0,25 s — dat xa yeu cau <= 0,5 s."),
            "doc_xuong_can_luu_y": (
                "XOBAV (+FL130) -> AKVUK (@7000): 6.000 ft tren 15,16 NM = 396 ft/NM, "
                "doc hon muc 300 ft/NM ma engine dung de tinh ToD (autopilot.py). Hai "
                "STAR NIXIV 9P va ANHOA 9P deu co doan nay. DO THUC TE tren NIXIV 9P / "
                "A321: engine mo ToD TRUOC XOBAV nen qua XOBAV o 12.710 ft, tuc THAP "
                "HON bien duoi +FL130 khoang 290 ft — dung bay 'muc tieu bang bien duoi "
                "roi xuong tiep' cua guide (da do 200-470 ft o VVDN). Bu lai, AKVUK dat "
                "DUNG 7.000 ft, LT482 5.000 ft, LT760 4.000 ft, LT754 3.000 ft. Neu buoc "
                "5 kiem cao do tai XOBAV thi phai hoac them du tru 300-500 ft, hoac ghi "
                "nhan day la he qua da biet cua engine."),
            "toc_do_vuot_lenh_khi_xuong": (
                "DO THUC TE tren NIXIV 9P / A321: CAS do duoc tai XOBAV 261,3 kt trong "
                "khi lenh 250 kt (vuot 11 kt) vi tau dang xuong. Tai cac moc duoi: "
                "LT482 250,0 | moc 25 NM 205,4 (lenh 204) | LT760 181,5 (lenh 179) | "
                "LT754 167,0 (lenh 165). Deu nam trong dai 160-180 kt cua quy dinh "
                "3.10.2 tai cong 10 NM."),
        },
        "chuyen": ra,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---- bang tom tat
    print(f"T_base = {T_base:.0f} s | tong luong den "
          f"{T_base + 23 * GIAN_CACH_S:.0f} s\n")
    def o(v, w, nd=1):
        return ("-" if v is None else f"{v:.{nd}f}").rjust(w)

    print(f"{'#':>2} {'callsign':<9}{'type':<6}{'STAR':<10}{'IAF':<7}"
          f"{'dt(s)':>8}{'t_spawn':>9}{'t_tgt':>8}{'altLT754':>9}{'IAS':>7}{'dmin m':>8}")
    for x in ra:
        print(f"{x['thu_tu']:>2} {x['callsign']:<9}{x['aircraft_type']:<6}"
              f"{x['star']:<10}{x['iaf']:<7}"
              + o(x["dt_to_LT754_s"], 8)
              + o(x["t_spawn_s"], 9)
              + o(x["t_target_LT754_s"], 8, 0)
              + o(x["alt_tai_LT754_ft"], 9, 0)
              + o(x["ias_tai_LT754_kt"], 7, 0)
              + o(x["cu_ly_cuc_tieu_toi_LT754_m"], 8, 0))
    print(f"\nda ghi {os.path.basename(OUT)}")


if __name__ == "__main__":
    main()
