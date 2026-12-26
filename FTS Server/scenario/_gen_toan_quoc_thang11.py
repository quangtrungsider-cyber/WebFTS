"""Sinh kich ban `.scn` TOAN QUOC tu bang chuyen bay da chuan bi (thang 11/2026).

Dau vao : `FTS Server/data/kich_ban_toan_quoc_<YYYYMMDD>.json`
            (san pham cua `FTS Server/tools/chuan_bi_kich_ban_toan_quoc.py`)
Dau ra  : `FTS Server/scenario/thang11_atwi/TOANQUOC-<LOAI>-<YYYYMMDD>.scn`
          `FTS Server/scenario/thang11_atwi/TOANQUOC-<LOAI>-<YYYYMMDD>.plan.json`

MOT tep `.scn` duy nhat cho moi ngay — khong tach vung, khong tach khung gio.
Can cu: `docs/ENGINE_CAPACITY_PROBE.md` muc 8.1 (tran 1.900 tau bay dong thoi,
dinh that 280).

Chay:
    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/_gen_toan_quoc_thang11.py" --ngay 2026-11-29

Seed co dinh: khong co thanh phan ngau nhien nao. Cung dau vao -> cung tep ra,
tung byte (da kiem bang `--kiem-tai-lap`).


BAY CUA ENGINE DA TRANH (HUONG_DAN_TAO_KICH_BAN.md muc 4.1/4.3/4.5)
-------------------------------------------------------------------
1. `IC` tu them tien to  -> ten tep trong `.scn` KHONG co `scenario/`;
   nguoi chay goi `IC thang11_atwi/<TEN>`.
2. `DTMULT` dat dung moc `00:00:00.00`.
3. Waypoint khong co toc do -> engine tang toi VMO: MOI `ADDWPT` deu co ca
   do cao lan toc do. Toc do suy theo chinh sach `WebATM/server/ptb_targets.py`
   (`ap_dung_chinh_sach`) voi `spd_xuat_hien` = CAS hanh trinh doc tu BADA PTF.
4. `SPD` phat cho tau DANG BAY khoa quyen cua VNAV -> kich ban nay KHONG phat
   `SPD` cho bat ky tau nao. Tau duoc `CRE` da o trang thai bay (toc do ban dau
   truyen qua tham so cua `CRE`), nen VNAV giu nguyen quyen dieu khien toc do.
5. Chuoi SID bat dau ngoai duong CHC -> tau truot tren mat dat: tau DI duoc tao
   o do cao man che 35 ft (tri so cua chinh huong dan, muc 4.3) voi CAS cat canh
   `1,2 x Vstall(TO) + 5 kt` doc tu `.OPF` cua BADA, va diem khong rang buoc
   trong pha LEO duoc dien NGUOC tu rang buoc ke tiep (luon co muc tieu de leo).
   Khong mo phong chang chay da: bo du lieu KHONG co nguong CHC cho 21 san bay
   (chi VVDN/VVNB/VVTS co hinh hoc) va moi chuyen deu mang co `DUONG_CHC_GIA_DINH`.
6. Xoa chiec tau bay CUOI CUNG lam `bs.sim.step()` vang `ValueError`: kich ban
   luon co MOT tau neo (`SENTINEL`) tao tai `00:00:00.00`, dat ngoai moi vung
   troi Viet Nam, `LNAV`/`VNAV OFF` va KHONG co lo trinh -> khong bao gio toi
   waypoint cuoi, khong bao gio bi xoa. Nho vay `ntraf` khong bao gio ve 0.
7. Kich ban DAI HON 24 GIO: `readscn()` doc gio bang `int(ttxt[0]) * 3600`, nen
   moc `31:39:06.00` hop le. Khong cat o 86.400 s.


SUA CHUOI DIEM — mot loi thu tu cua KHAU CHUAN BI, da do duoc
-------------------------------------------------------------
Trong bang chuyen bay, khoi diem `chuyen_tiep` cua **STAR** bi noi vao CUOI
chuoi, sau than STAR, thay vi dat TRUOC than STAR (transition la doan DAN VAO
STAR). Hau qua do duoc: 530 chuyen co `chuyen_tiep` co ty le
duong-bay/truc-tiep trung vi **1,596** so voi **1,012** cua cac chuyen con lai;
ca biet HVN99 bay 433 NM cho mot chang 60 NM.

Bang chung khoi transition thuoc ve phia TRUOC than STAR: diem CUOI cua khoi
transition **trung ten** voi diem DAU cua than STAR o 291/292 chuyen (Peak) va
253/254 (Typical) — do la fix noi (`DALAP`, `TATEM`, `PHUVA`...). Vi vay script
chuyen khoi transition ve dung cho va noi tai fix do. Moi lan chuyen deu duoc
ghi vao `.plan.json` (`sua_chuoi`). Chuyen khong chung minh duoc thi GIU NGUYEN
va mang co `chuoi_nghi_van` — khong sua am tham.

Tat sua bang `--khong-sua-chuoi` de do lai anh huong.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # FTS Server/scenario
FTS = HERE.parent                               # FTS Server
GOC = FTS.parent                                # repo root
RA = HERE / "thang11_atwi"
BADA = FTS / "bluesky" / "resources" / "performance" / "BADA"

sys.path.insert(0, str(FTS))
sys.path.insert(0, str(GOC))
from bluesky.tools.aero import ft, kts, vtas2cas            # noqa: E402
from WebATM.server.ptb_targets import (                     # noqa: E402
    CHINH_SACH, THAM_SO, ap_dung_chinh_sach,
)

# ----------------------------------------------------------------- hang so --
# Do cao man che cat canh — tri so cua HUONG_DAN_TAO_KICH_BAN.md muc 4.3.
ALT_MAN_CHE_FT = 35
# Lich toc do cat canh/ha canh cua jet, cung muc 4.3: `1,2 x Vstall(TO) + 5 kt`.
HE_SO_VTO, CONG_VTO = 1.2, 5.0
HE_SO_VREF, CONG_VREF = 1.3, 10.0
# Tau neo chong bay `ntraf -> 0` (muc 4.1). Dat o Nam An Do Duong.
NEO = {"acid": "SENTINEL", "loai": "A320", "lat": -45.0, "lon": 80.0,
       "hdg": 270.0, "alt_ft": 30000, "cas_kt": 250}
DO_TRE_LENH_S = 1.0     # ADDWPT/LNAV/VNAV phat 1 s sau CRE

NGAY_LOAI = {"2026-11-29": "PEAK", "2026-11-19": "TYPICAL"}


# ------------------------------------------------------------------- BADA --
def doc_opf_vstall(tep: Path) -> dict[str, float]:
    """`.OPF` -> {pha: Vstall(KCAS)}. Pha: CR/IC/TO/AP/LD.

    Dong co dang: `CD 3 TO   1+F     .11210E+03 ...` (muc 'Configuration
    characteristics'). Doc de lay toc do cat/ha tu BADA thay vi dat tay —
    huong dan muc 4.3 da do duoc lech toi 41 kt khi dat tay.
    """
    ra = {}
    for line in tep.read_text(encoding="latin-1").splitlines():
        m = re.match(r"^CD\s+\d+\s+(CR|IC|TO|AP|LD)\s+\S+\s+([.\d]+E[+\-]\d+)", line)
        if m:
            ra[m.group(1)] = float(m.group(2))
    return ra


def doc_ptf_cruise(tep: Path) -> dict[int, float]:
    """`.PTF` -> {FL: TAS hanh trinh (kt)}. Cot CRUISE/TAS cua bang.

    `chuan_bi_kich_ban_toan_quoc.doc_ptf` chi lay cot CLIMB/DESCENT nen phai
    doc rieng o day. Bang CRUISE bat dau tu FL30 tro len.
    """
    ra = {}
    for line in tep.read_text(encoding="latin-1").splitlines():
        if "|" not in line:
            continue
        p = [x.strip() for x in line.split("|")]
        if len(p) < 3 or not re.fullmatch(r"\d+", p[0]):
            continue
        c = p[1].split()
        if c:
            try:
                ra[int(p[0])] = float(c[0])
            except ValueError:
                pass
    return ra


def doc_synonym() -> dict[str, str]:
    """`SYNONYM.NEW` -> {ma ICAO: ten tep BADA}.

    VI SAO BAT BUOC: `CRE` nhan MA ICAO (`A21N`), khong nhan ten tep BADA
    (`A21N__`). Dua ten tep vao thi engine KHONG bao loi ma AM THAM dung
    hieu nang mac dinh **B747-400** — da do duoc: `CRE T2,A21N__` cho khoi
    luong 285.697 kg thay vi 82.999 kg va VMO 365 kt thay vi 350 kt, chi kem
    MOT dong `Aircraft is using default B747-400 performance.` cho ca lo.
    """
    ra = {}
    tep = BADA / "SYNONYM.NEW"
    for line in tep.read_text(encoding="latin-1").splitlines():
        m = re.match(r"^CD\s+[*\-]\s+(\S+)\s+.*?\s(\S{6})\s+[YN]\s*/", line)
        if m:
            ra[m.group(1)] = m.group(2)
    return ra


class HieuNang:
    """Tra toc do cat canh / Vref / CAS hanh trinh theo loai BADA."""

    def __init__(self):
        self._opf: dict[str, dict] = {}
        self._ptf: dict[str, dict] = {}
        self.thieu: set[str] = set()
        self.synonym = doc_synonym()

    def _nap(self, loai: str):
        if loai in self._opf:
            return
        o, p = BADA / f"{loai}.OPF", BADA / f"{loai}.PTF"
        self._opf[loai] = doc_opf_vstall(o) if o.exists() else {}
        self._ptf[loai] = doc_ptf_cruise(p) if p.exists() else {}
        if not self._opf[loai] or not self._ptf[loai]:
            self.thieu.add(loai)

    def cas_cat_canh(self, loai: str) -> float | None:
        self._nap(loai)
        v = self._opf[loai].get("TO")
        return round(HE_SO_VTO * v + CONG_VTO, 1) if v else None

    def vref(self, loai: str) -> float | None:
        self._nap(loai)
        v = self._opf[loai].get("LD")
        return round(HE_SO_VREF * v + CONG_VREF, 1) if v else None

    def cas_hanh_trinh(self, loai: str, alt_ft: float) -> float | None:
        """TAS hanh trinh cua PTF tai FL gan nhat -> CAS (dung `aero` cua engine)."""
        self._nap(loai)
        bang = self._ptf[loai]
        if not bang:
            return None
        fl = alt_ft / 100.0
        kfl = min(bang, key=lambda k: abs(k - fl))
        return round(vtas2cas(bang[kfl] * kts, alt_ft * ft) / kts, 1)


# --------------------------------------------------------------- hinh hoc --
def phuong_vi(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dlo = math.radians(b[1] - a[1])
    y = math.sin(dlo) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def cu_ly_nm(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 3440.065 * 2 * math.asin(math.sqrt(h))


def moc_gio(t: float) -> str:
    """Giay -> `HH:MM:SS.ss`. KHONG cat o 24 gio (`readscn` nhan gio > 23)."""
    h, r = divmod(t, 3600.0)
    m, s = divmod(r, 60.0)
    return f"{int(h):02d}:{int(m):02d}:{s:05.2f}"


# ---------------------------------------------------- sua thu tu transition --
def khoi_lien_tiep(idx: list[int]) -> list[list[int]]:
    blocks, cur = [], [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            blocks.append(cur)
            cur = [i]
    blocks.append(cur)
    return blocks


def sua_thu_tu_transition(pts: list[dict], pm: dict | None) -> tuple[list[dict], dict | None]:
    """Dua khoi transition cua STAR ve TRUOC than STAR, noi tai fix trung ten.

    Tra (chuoi moi, ghi chu) — ghi chu None neu khong dong gi.
    """
    if not pm or not (pm.get("star") or {}).get("chuyen_tiep"):
        return pts, None
    roles = [p["vai_tro"] for p in pts]
    idx = [i for i, r in enumerate(roles) if r == "chuyen_tiep"]
    if not idx:
        return pts, None
    blk = khoi_lien_tiep(idx)[-1]           # khoi transition cua STAR = khoi cuoi
    ten_noi = pts[blk[-1]]["ten"]
    truoc = [i for i in range(blk[0]) if roles[i] == "phuong_thuc"
             and pts[i]["ten"] == ten_noi]
    if not truoc:
        return pts, {"da_sua": False, "ly_do": "khong_tim_duoc_fix_noi",
                     "fix_noi": ten_noi}
    j = truoc[-1]                            # dau than STAR
    kh = [dict(pts[i], _star_tr=True) for i in blk]
    # Bo diem cuoi cua transition (trung fix noi) de khong sinh cap trung toa do.
    if kh and kh[-1]["ten"] == ten_noi:
        kh = kh[:-1]
    con = [p for k, p in enumerate(pts) if k not in set(blk)]
    # `j` van la chi so dung trong `con` vi moi diem bi bo deu nam sau `j`.
    moi = con[:j] + kh + con[j:]
    return moi, {"da_sua": True, "fix_noi": ten_noi, "so_diem_chuyen": len(kh),
                 "chen_truoc_chi_so": j}


# ------------------------------------------------------- dung chuoi diem --
def chia_pha(pts: list[dict], pm: dict | None) -> list[str]:
    """Moi diem -> 'len' hay 'xuong'.

    Moc chia la diem DAU cua phan STAR: khoi transition cua STAR neu co (da
    duoc dua ve dung cho va danh dau `_star_tr`), neu khong thi fix goc cua
    STAR (tra duoc o 1.103/1.104 chuyen Peak). Khong co san bay di -> tat ca
    'xuong'; khong co san bay den -> tat ca 'len'.

    Vi sao phai tinh ca khoi transition: diem transition la doan DAN VAO STAR,
    tuc da thuoc pha XUONG. Neu lay fix goc STAR lam moc thi transition roi
    nham vao pha LEO va duoc gan muc tieu RFL — tau leo nguoc giua cho.
    """
    roles = [p["vai_tro"] for p in pts]
    co_di = "san_bay_cat" in roles
    co_den = "san_bay_ha" in roles
    if not co_di:
        return ["xuong"] * len(pts)
    if not co_den:
        return ["len"] * len(pts)
    goc = ((pm or {}).get("star") or {}).get("ten", "")
    goc = goc.split()[0] if goc else None
    moc = next((i for i, p in enumerate(pts) if goc and p["ten"] == goc), None)
    tr = next((i for i, p in enumerate(pts) if p.get("_star_tr")), None)
    if tr is not None:
        moc = tr if moc is None else min(moc, tr)
    if moc is None:
        # Du phong: chia tai diem co rang buoc do cao cao nhat.
        cao = [(p.get("alt_duoi_ft") or p.get("alt_tren_ft") or -1, i)
               for i, p in enumerate(pts)]
        moc = max(cao)[1] if max(cao)[0] > 0 else len(pts) // 2
    return ["len"] * moc + ["xuong"] * (len(pts) - moc)


def dung_chuoi(c: dict, hn: HieuNang, sua: bool) -> dict:
    """Mot chuyen trong bang -> ke hoach phat lenh cho engine."""
    pts = [dict(p) for p in c["chuoi_diem"]]
    pm = c.get("phuong_thuc")
    ghi = {"sua_chuoi": None, "chuoi_nghi_van": False, "canh_bao": []}

    if sua:
        pts, note = sua_thu_tu_transition(pts, pm)
        ghi["sua_chuoi"] = note
        if note and not note["da_sua"]:
            ghi["chuoi_nghi_van"] = True

    pha = chia_pha(pts, pm)
    rfl = float(c["rfl_ft"])
    loai = c["loai_bada"]            # ten tep BADA — CHI de doc `.OPF`/`.PTF`
    ma_cre = c["loai_nguon"]         # ma ICAO — thu engine nhan cho `CRE`
    if hn.synonym.get(ma_cre) != loai:
        ghi["canh_bao"].append(
            f"MA_LOAI_KHONG_KHOP_SYNONYM:{ma_cre}->{hn.synonym.get(ma_cre)}!={loai}")
    cas_ht = hn.cas_hanh_trinh(loai, rfl)
    if cas_ht is None:
        ghi["canh_bao"].append(f"THIEU_BADA_PTF:{loai}")

    # --- 1. muc tieu do cao/toc do theo chinh sach `bien_co_du_tru` ----------
    diem = []
    for p, h in zip(pts, pha):
        diem.append({
            "ten": p["ten"], "lat": p["lat"], "lon": p["lon"],
            "vai_tro": p["vai_tro"], "huong": h,
            "alt_type": p.get("alt_kieu"),
            "lower_ft": p.get("alt_duoi_ft"), "upper_ft": p.get("alt_tren_ft"),
            "spd_kt": p.get("toc_do_kt"),
        })
    ap_dung_chinh_sach(diem, spd_xuat_hien=cas_ht)

    # --- 2. do cao cho diem KHONG rang buoc ---------------------------------
    # Hanh trinh (vao/ra FIR, duong dai) -> RFL.
    for d in diem:
        if d["alt_ft"] is None and d["vai_tro"] in ("vao_fir", "ra_fir", "duong_dai"):
            d["alt_ft"], d["alt_nguon"] = int(rfl), "RFL"
    # San bay -> 0 ft (de tau tiep dat that, tranh bay 4.1 "bay bang qua CHC").
    for d in diem:
        if d["vai_tro"] in ("san_bay_cat", "san_bay_ha"):
            d["alt_ft"], d["alt_nguon"] = 0, "san_bay"
    # Pha LEO: diem khong rang buoc -> dien NGUOC tu rang buoc ke tiep NHUNG
    # CHI trong pham vi pha leo; het pha leo thi lay RFL. Tau luon co muc tieu
    # de leo (tranh bay 4.3: VNAV giu tau o 0 ft va tau truot tren mat dat).
    #
    # Hai bien the sai da do duoc tren SPQ1955 VVTS->VVPQ (RFL 22.000):
    #   - dien nguoc KHONG gioi han pha: lay nham rang buoc XUONG cua STAR
    #     (4.921 ft) lam dich leo -> tau chi len 10.691 ft roi xuong, KHONG
    #     bao gio toi RFL;
    #   - gan thang RFL cho moi diem khong rang buoc: TS616 (truoc TS618 co
    #     rang buoc 10.691 ft) duoc 22.000 -> tau leo vuot rang buoc roi tut
    #     xuong, do cao rang cua 22.000/10.691/22.000.
    # Dien nguoc trong pha leo cho ca hai: 10.691 / 10.691 / 22.000 — don dieu.
    n_len = sum(1 for d in diem if d["huong"] == "len")
    for i, d in enumerate(diem):
        if d["alt_ft"] is not None or d["huong"] != "len":
            continue
        ke = next((x["alt_ft"] for x in diem[i + 1:n_len]
                   if x["alt_ft"] is not None), None)
        d["alt_ft"] = int(min(ke, rfl) if ke is not None else rfl)
        d["alt_nguon"] = "dien_nguoc_trong_pha_leo" if ke is not None else "RFL_pha_leo"
    # Pha XUONG: giu muc truoc do (tau bay bang roi xuong tai rang buoc ke tiep).
    giu = int(rfl)
    for d in diem:
        if d["alt_ft"] is None:
            d["alt_ft"], d["alt_nguon"] = giu, "giu_muc_truoc"
        else:
            giu = d["alt_ft"]
            d.setdefault("alt_nguon", "AIP")

    # --- 3. toc do cho diem con thieu + toc do tiep dat ----------------------
    vref = hn.vref(loai)
    for d in diem:
        if d["vai_tro"] == "san_bay_ha" and vref:
            d["spd_kt"], d["spd_nguon"] = int(vref), "BADA_Vref"
        if d["spd_kt"] is None:
            if cas_ht is None:
                ghi["canh_bao"].append(f"THIEU_TOC_DO:{d['ten']}")
            else:
                d["spd_kt"], d["spd_nguon"] = int(cas_ht), "BADA_hanh_trinh"

    # --- 3b. lo trinh phai co IT NHAT HAI waypoint ---------------------------
    # BAY DA DO DUOC (26/12/2026): lo trinh chi co MOT `ADDWPT` thi engine
    # KHONG BAO GIO xoa tau o cuoi lo trinh. Do truc tiep tren ba chuyen cung
    # ket thuc tai `ra_fir`:
    #     HVN532    4 ADDWPT -> bi xoa o t = 1.026,7 s   (dung)
    #     VJC895    2 ADDWPT -> bi xoa o t =   830,5 s   (dung)
    #     CXA8687X1 1 ADDWPT -> KHONG bao gio bi xoa; `swlnav` tat ngay tu dau
    #                           va tau bay thang mai o 36.000 ft
    # Nguyen nhan nam o nhanh `swlastwp` cua `autopilot.py` (dong 168-190):
    # voi mot waypoint duy nhat, engine khong bao gio vao nhanh "da la waypoint
    # cuoi" nen khong chay toi lenh xoa. Hau qua o quy mo ngay: 523/2.844 chuyen
    # Peak co dung 2 diem -> 523 "tau ma" tich luy, lam `ntraf` phinh va chi phi
    # phat hien xung dot O(N^2) tang vot.
    #
    # KHONG va engine (ma dung chung, rui ro cao). Thay vao do CHEN diem giua
    # chang cuoi: diem nam DUNG tren duong noi hai diem da co, do cao noi suy
    # tuyen tinh, toc do lay cua diem cuoi -> hinh hoc khong doi, nhung FMS co
    # hai chang nen vao dung nhanh xoa.
    chen_giua = None
    if len(diem) == 2:
        a, b = diem[0], diem[1]
        la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
        bx = math.cos(la2) * math.cos(lo2 - lo1)
        by = math.cos(la2) * math.sin(lo2 - lo1)
        lat_g = math.atan2(math.sin(la1) + math.sin(la2),
                           math.sqrt((math.cos(la1) + bx) ** 2 + by ** 2))
        lon_g = lo1 + math.atan2(by, math.cos(la1) + bx)
        a_alt = a["alt_ft"] if a["alt_ft"] is not None else b["alt_ft"]
        diem.insert(1, {
            "ten": f"{a['ten']}_{b['ten']}_GIUA", "lat": round(math.degrees(lat_g), 6),
            "lon": round(math.degrees(lon_g), 6), "vai_tro": "chen_ky_thuat",
            "huong": b["huong"], "alt_ft": int(round((a_alt + b["alt_ft"]) / 2)),
            "alt_bien": None, "alt_nguon": "noi_suy_diem_chen_ky_thuat",
            "spd_kt": b["spd_kt"], "spd_nguon": "diem_chen_ky_thuat",
            "alt_type": None, "lower_ft": None, "upper_ft": None,
        })
        chen_giua = {"ly_do": "lo_trinh_1_waypoint_engine_khong_xoa_tau",
                     "ten": diem[1]["ten"], "lat": diem[1]["lat"],
                     "lon": diem[1]["lon"], "alt_ft": diem[1]["alt_ft"]}

    # --- 4. diem tao tau ----------------------------------------------------
    d0 = diem[0]
    if d0["vai_tro"] == "san_bay_cat":
        cas0 = hn.cas_cat_canh(loai) or cas_ht
        alt0 = ALT_MAN_CHE_FT
        nguon0 = "man_che_35ft_BADA_Vto"
        if cas0 is None:
            ghi["canh_bao"].append(f"THIEU_BADA_OPF:{loai}")
    else:
        cas0, alt0, nguon0 = cas_ht, int(rfl), "RFL_CAS_hanh_trinh_BADA"
    if len(diem) < 2:
        ghi["canh_bao"].append("CHUOI_DUOI_2_DIEM")
        hdg0 = 0.0
    else:
        hdg0 = round(phuong_vi((d0["lat"], d0["lon"]), (diem[1]["lat"], diem[1]["lon"])), 1)

    tong_nm = sum(cu_ly_nm((diem[i]["lat"], diem[i]["lon"]),
                           (diem[i + 1]["lat"], diem[i + 1]["lon"]))
                  for i in range(len(diem) - 1))
    return {
        "id": c["id"], "acid": c["callsign"], "loai_bada": loai,
        "ma_cre": ma_cre,
        "loai_nguon": c["loai_nguon"], "hang_nhieu_dong": c["hang_nhieu_dong"],
        "adep": c["adep"], "ades": c["ades"], "kieu_chuyen": c["kieu_chuyen"],
        "nguon_ban_ghi": c["nguon_ban_ghi"], "rfl_ft": int(rfl),
        "rfl_suy_dien": c["rfl_suy_dien"], "thoi_diem_tao_s": c["thoi_diem_tao_s"],
        "cre": {"lat": d0["lat"], "lon": d0["lon"], "hdg_deg": hdg0,
                "alt_ft": alt0, "cas_kt": cas0, "nguon": nguon0,
                "ten_diem": d0["ten"], "vai_tro": d0["vai_tro"]},
        "cas_hanh_trinh_kt": cas_ht, "vref_kt": vref,
        "so_diem": len(diem), "cu_ly_chuoi_nm": round(tong_nm, 1),
        "diem": [{k: d.get(k) for k in
                  ("ten", "lat", "lon", "vai_tro", "huong", "alt_ft", "alt_bien",
                   "alt_nguon", "spd_kt", "spd_nguon", "alt_type",
                   "lower_ft", "upper_ft")} for d in diem],
        "ket_thuc_du_kien": ("ha_canh" if diem[-1]["vai_tro"] == "san_bay_ha"
                             else "roi_fir" if diem[-1]["vai_tro"] == "ra_fir"
                             else "het_lo_trinh"),
        "chen_diem_ky_thuat": chen_giua,
        "can_xac_nhan": c["can_xac_nhan"], "ly_do_xac_nhan": c["ly_do_xac_nhan"],
        **ghi,
    }


# ------------------------------------------------------------------ xuat --
def xuat_scn(ke: list[dict], ngay: str, loai_ngay: str, meta: dict,
             cd: str) -> list[str]:
    L = [
        f"# TOANQUOC-{loai_ngay}-{ngay.replace('-', '')} — kich ban toan quoc ngay {ngay}",
        f"# {len(ke)} chuyen bay + 1 tau neo. Sinh boi `_gen_toan_quoc_thang11.py`.",
        f"# Nguon: FTS Server/data/kich_ban_toan_quoc_{ngay.replace('-', '')}.json",
        "#",
        "# MOT tep duy nhat cho ca ngay (ENGINE_CAPACITY_PROBE.md muc 8.1).",
        f"# Kich ban DAI HON 24 GIO: moc muon nhat {moc_gio(meta['t_cuoi_s'])}.",
        "# Goi bang:  IC thang11_atwi/<TEN>   (KHONG co tien to `scenario/`).",
        "#",
        "# `SENTINEL` la tau NEO chong bay `ntraf -> 0` lam `step()` vang ValueError",
        "# (HUONG_DAN_TAO_KICH_BAN.md muc 4.1). Dat o Nam An Do Duong, khong lo trinh,",
        "# LNAV/VNAV OFF -> khong bao gio bi xoa. LOAI KHOI moi phep do.",
        "#",
        "# Moi ADDWPT deu co ca do cao va toc do (bay 'waypoint khong co toc do",
        "# -> engine tang toi VMO', muc 4.3). KHONG phat `SPD` cho tau nao: tau",
        "# duoc tao o trang thai dang bay nen VNAV giu quyen dieu khien toc do.",
        f"00:00:00.00>DTMULT 1",
        f"00:00:00.00>CDMETHOD {cd}",
        "00:00:00.00>RESO OFF",
        (f"00:00:00.00>CRE {NEO['acid']},{NEO['loai']},{NEO['lat']:.6f},"
         f"{NEO['lon']:.6f},{NEO['hdg']:.1f},{NEO['alt_ft']},{NEO['cas_kt']}"),
        f"00:00:00.50>LNAV {NEO['acid']} OFF",
        f"00:00:00.50>VNAV {NEO['acid']} OFF",
    ]
    for k in ke:
        t0 = float(k["thoi_diem_tao_s"])
        t1 = t0 + DO_TRE_LENH_S
        a, cre = k["acid"], k["cre"]
        L.append(f"{moc_gio(t0)}>CRE {a},{k['ma_cre']},{cre['lat']:.6f},"
                 f"{cre['lon']:.6f},{cre['hdg_deg']:.1f},{int(cre['alt_ft'])},"
                 f"{cre['cas_kt']:g}")
        for d in k["diem"][1:]:
            L.append(f"{moc_gio(t1)}>ADDWPT {a} {d['lat']:.6f},{d['lon']:.6f} "
                     f"{int(d['alt_ft'])} {int(d['spd_kt'])}")
        L.append(f"{moc_gio(t1)}>LNAV {a} ON")
        L.append(f"{moc_gio(t1)}>VNAV {a} ON")
    return L


def bam(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------ chay --
def sinh(ngay: str, sua: bool, cd: str) -> dict:
    ma = ngay.replace("-", "")
    src = FTS / "data" / f"kich_ban_toan_quoc_{ma}.json"
    if not src.exists():
        raise SystemExit(f"KHONG CO dau vao: {src}")
    d = json.loads(src.read_text(encoding="utf-8"))
    # Ngay ngoai peak/typical lay nhan "DAY" — ngay da nam trong ten tep nen
    # van duy nhat. KHONG dung `loai_ngay` cua nguon ("khac") lam ten.
    loai_ngay = NGAY_LOAI.get(ngay, "DAY")
    ten = f"TOANQUOC-{loai_ngay}-{ma}"
    RA.mkdir(parents=True, exist_ok=True)

    hn = HieuNang()
    # Thu tu on dinh: theo thoi diem tao roi theo id -> tai lap duoc tung byte.
    cb = sorted(d["chuyen_bay"], key=lambda c: (c["thoi_diem_tao_s"], c["id"]))
    ke = [dung_chuoi(c, hn, sua) for c in cb]

    # --- trung ho hieu: engine dinh danh theo acid, trung thi lenh di nham tau --
    thay, dem = {}, {}
    for k in ke:
        g = k["acid"]
        dem[g] = dem.get(g, 0) + 1
        if dem[g] > 1:
            moi = f"{g}X{dem[g] - 1}"
            thay.setdefault(g, []).append({"id": k["id"], "acid_moi": moi})
            k["acid_goc"], k["acid"] = g, moi

    t_cuoi = max(k["thoi_diem_tao_s"] for k in ke) + DO_TRE_LENH_S
    meta = {"t_cuoi_s": t_cuoi}
    dong = xuat_scn(ke, ngay, loai_ngay, meta, cd)
    p_scn = RA / f"{ten}.scn"
    p_scn.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")

    sua_n = sum(1 for k in ke if (k["sua_chuoi"] or {}).get("da_sua"))
    plan = {
        "sinh_boi": "FTS Server/scenario/_gen_toan_quoc_thang11.py",
        "nguon": str(src.relative_to(GOC)).replace("\\", "/"),
        "nguon_sha256": bam(src),
        "ngay": ngay, "loai_ngay": loai_ngay, "ten_kich_ban": ten,
        "goi_bang": f"IC thang11_atwi/{ten}",
        "cdmethod": cd,
        "chinh_sach_do_cao_toc_do": {"ten": CHINH_SACH, "tham_so": THAM_SO,
                                     "module": "WebATM/server/ptb_targets.py"},
        "quy_uoc": {
            "thoi_diem_tao_s": "giay ke tu 00:00 UTC cua `ngay`; CO moc > 86.400",
            "cre": "tau tao o trang thai DANG BAY; KHONG phat SPD (bay 4.1)",
            "tau_di": f"tao o {ALT_MAN_CHE_FT} ft, CAS = {HE_SO_VTO} x Vstall(TO) "
                      f"+ {CONG_VTO} kt tu `.OPF`",
            "tau_den_qua_canh": "tao o RFL, CAS = TAS hanh trinh `.PTF` -> CAS",
            "addwpt": "MOI diem deu co do cao VA toc do (bay VMO, muc 4.3)",
            "tau_neo": NEO,
            "sua_chuoi_transition": ("khoi transition cua STAR duoc dua ve TRUOC "
                                     "than STAR, noi tai fix trung ten"),
        },
        "thong_ke": {
            "so_chuyen": len(ke),
            "so_dong_scn": len(dong),
            "so_lenh_cre": len(ke) + 1,
            "so_lenh_addwpt": sum(k["so_diem"] - 1 for k in ke),
            "thoi_diem_tao_som_nhat_s": min(k["thoi_diem_tao_s"] for k in ke),
            "thoi_diem_tao_muon_nhat_s": max(k["thoi_diem_tao_s"] for k in ke),
            "so_chuyen_tao_sau_86400s": sum(1 for k in ke
                                            if k["thoi_diem_tao_s"] > 86400),
            "sua_chuoi_transition": sua_n,
            "chen_diem_ky_thuat": sum(1 for k in ke if k["chen_diem_ky_thuat"]),
            "so_diem_it_nhat": min(k["so_diem"] for k in ke),
            "chuoi_nghi_van": sum(1 for k in ke if k["chuoi_nghi_van"]),
            "canh_bao": sum(len(k["canh_bao"]) for k in ke),
            "loai_thieu_bada": sorted(hn.thieu),
            "ho_hieu_trung_da_doi_ten": thay,
            "ket_thuc_du_kien": {x: sum(1 for k in ke if k["ket_thuc_du_kien"] == x)
                                 for x in ("ha_canh", "roi_fir", "het_lo_trinh")},
        },
        "chuyen_bay": ke,
    }
    p_plan = RA / f"{ten}.plan.json"
    p_plan.write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")),
                      encoding="utf-8", newline="\n")
    return {"ten": ten, "scn": p_scn, "plan": p_plan, "thong_ke": plan["thong_ke"],
            "scn_sha256": bam(p_scn), "plan_sha256": bam(p_plan),
            "scn_byte": p_scn.stat().st_size, "plan_byte": p_plan.stat().st_size}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ngay", action="append",
                    help="YYYY-MM-DD; lap lai duoc. `tat-ca` = moi ngay co tep "
                         "`kich_ban_toan_quoc_*.json`. Mac dinh: peak + typical.")
    ap.add_argument("--khong-sua-chuoi", action="store_true",
                    help="GIU NGUYEN thu tu diem cua nguon (de do anh huong cua loi thu tu).")
    ap.add_argument("--cdmethod", default="STATEBASED", choices=["STATEBASED", "OFF"],
                    help="Phat hien xung dot cua engine. OFF cat phan dat nhat "
                         "(ENGINE_CAPACITY_PROBE.md muc 4.2) — bo tinh ATWI tu "
                         "tinh CPA nen khong can.")
    ap.add_argument("--kiem-tai-lap", action="store_true",
                    help="Sinh hai lan va so SHA-256 de chung minh tai lap duoc.")
    a = ap.parse_args()

    if a.ngay == ["tat-ca"]:
        ngays = sorted(f"{p.stem[-8:-4]}-{p.stem[-4:-2]}-{p.stem[-2:]}"
                       for p in (FTS / "data").glob("kich_ban_toan_quoc_*.json"))
    else:
        ngays = a.ngay or list(NGAY_LOAI)
    tong = {"scn_byte": 0, "chuyen": 0, "addwpt": 0}
    for ngay in ngays:
        r = sinh(ngay, not a.khong_sua_chuoi, a.cdmethod)
        t = r["thong_ke"]
        tong["scn_byte"] += r["scn_byte"]
        tong["chuyen"] += t["so_chuyen"]
        tong["addwpt"] += t["so_lenh_addwpt"]
        if len(ngays) > 4:          # che do ca thang — in gon mot dong/ngay
            print(f"{r['ten']:28s} chuyen {t['so_chuyen']:5,} · ADDWPT "
                  f"{t['so_lenh_addwpt']:6,} · moc cuoi "
                  f"{t['thoi_diem_tao_muon_nhat_s']:7,}s · sua tr "
                  f"{t['sua_chuoi_transition']:3d} · nghi van "
                  f"{t['chuoi_nghi_van']:2d} · canh bao {t['canh_bao']:2d} · "
                  f"{r['scn_sha256'][:12]}")
            continue
        print(f"[{r['ten']}]")
        print(f"  .scn       {r['scn']}  ({r['scn_byte']:,} byte)")
        print(f"  .plan.json {r['plan']}  ({r['plan_byte']:,} byte)")
        print(f"  chuyen {t['so_chuyen']:,} · dong {t['so_dong_scn']:,} · "
              f"ADDWPT {t['so_lenh_addwpt']:,}")
        print(f"  moc tao {t['thoi_diem_tao_som_nhat_s']:,}..{t['thoi_diem_tao_muon_nhat_s']:,} s"
              f" · sau 86.400 s: {t['so_chuyen_tao_sau_86400s']}")
        print(f"  sua thu tu transition: {t['sua_chuoi_transition']} · "
              f"chuoi nghi van: {t['chuoi_nghi_van']} · canh bao: {t['canh_bao']}")
        print(f"  ket thuc du kien: {t['ket_thuc_du_kien']}")
        if t["loai_thieu_bada"]:
            print(f"  THIEU BADA: {t['loai_thieu_bada']}")
        if t["ho_hieu_trung_da_doi_ten"]:
            print(f"  ho hieu trung da doi ten: {len(t['ho_hieu_trung_da_doi_ten'])} ho hieu")
        print(f"  sha256 .scn {r['scn_sha256'][:16]}")
        if a.kiem_tai_lap:
            r2 = sinh(ngay, not a.khong_sua_chuoi, a.cdmethod)
            ok = r2["scn_sha256"] == r["scn_sha256"] and r2["plan_sha256"] == r["plan_sha256"]
            print(f"  TAI LAP: {'DAT — hai lan sinh giong het' if ok else 'KHONG DAT'}")

    if len(ngays) > 1:
        print(f"\nTONG {len(ngays)} ngay: {tong['chuyen']:,} chuyen · "
              f"{tong['addwpt']:,} ADDWPT · "
              f"{tong['scn_byte'] / 1048576:.1f} MB tep .scn")


if __name__ == "__main__":
    main()
