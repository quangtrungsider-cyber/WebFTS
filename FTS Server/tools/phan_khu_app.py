"""Cat vet bay thanh phan khu TMC / ARR cho APP Noi Bai va APP Tan Son Nhat.

Moi quy tac o day lay tu `FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json`
(xem `docs/APP_TMC_ARR_RULES_VVTS_VVNB.md`). KHONG go cung con so nao trong ma
nguon nay — doc het tu tep cau hinh, de sua quy tac khong phai sua ma.

VI SAO LA MO-DUN RIENG: rang buoc 0.3 cua dac ta — khong sua ma loi BlueSky,
va `tinh_atwi_moi_co_so.py` da 2.500 dong. Mo-dun nay chi NHAN vet bay va TRA
VE nhan phan khu cho tung mau; bo tinh goi vao, khong nguoc lai.

Hai co so hai co che khac han nhau:

  Noi Bai  — cat theo DIEM BAN GIAO (BISAX/SUBUP o >= 6.000 ft). Khong can da
             giac. Do duoc 28/12/2026: 91,6 % chuyen den di qua trong ban kinh
             3 NM; 8,4 % con lai dung quy tac du phong (giam qua 6.000 ft).
  Tan Son Nhat — cat theo DA GIAC DONG, chon bo da giac theo huong duong CHC
             dang dung, ma huong do phai SUY tu vet bay bang cua so truot co
             chong nhap nhay.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/phan_khu_app.py" --track <tep>.track.json
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent.parent
CAU_HINH = GOC / "FTS Server" / "data" / "app_tmc_arr_rules_vvts_vvnb.json"

#: Mau vet bay: (t, lat, lon, alt_ft, gs_kt, hdg_deg) — dung chung dinh dang
#: voi `tinh_atwi_moi_co_so.doc_track()`.
T, LAT, LON, ALT, GS, HDG = range(6)

NM_MOI_DO_VI_TUYEN = 60.0


def nap_quy_tac(duong: Path | None = None) -> dict:
    return json.loads((duong or CAU_HINH).read_text(encoding="utf-8"))


def nm(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Khoang cach hai diem, hai ly. Haversine — khong dung xap xi phang."""
    la1, lo1 = math.radians(a[0]), math.radians(a[1])
    la2, lo2 = math.radians(b[0]), math.radians(b[1])
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 3440.065 * 2 * math.asin(math.sqrt(h))


def lech_goc(a: float, b: float) -> float:
    """Lech huong nho nhat giua hai goc, 0..180."""
    return abs((a - b + 180) % 360 - 180)


def trong_da_giac(lat: float, lon: float, dinh: list[tuple[float, float]]) -> bool:
    """Ray casting. `dinh` la danh sach (lat, lon), co the dong hoac khong.

    Dung toa do goc truc tiep: cac da giac deu nho (< 100 NM) va o vi do thap
    nen sai so chieu kinh tuyen khong doi ket qua trong/ngoai.
    """
    n = len(dinh)
    trong = False
    j = n - 1
    for i in range(n):
        yi, xi = dinh[i]
        yj, xj = dinh[j]
        if (yi > lat) != (yj > lat):
            x = xi + (lat - yi) * (xj - xi) / (yj - yi)
            if lon < x:
                trong = not trong
        j = i
    return trong


# ===========================================================================
# NOI BAI — cat theo diem ban giao
# ===========================================================================
class PhanKhuVVNB:
    """Chia vet bay Noi Bai thanh TMC / ARR theo muc 5.7.1 TLKT PB 07.

    - Tau bay DI  : TMC toan bo (TWR giao cho TMC trong vong 2 NM sau roi dat).
    - Tau bay DEN : TMC cho toi khi qua BISAX/SUBUP o >= 6.000 ft, sau do ARR.
    - Du phong    : chuyen khong qua hai diem do thi cat tai luc GIAM QUA
                    6.000 ft. Dem so lan dung du phong de bao cao.
    """

    def __init__(self, qt: dict):
        v = qt["VVNB"]
        bg = v["chia_tai"]["TMC"]["ban_giao_sang_ARR"]
        self.diem = [(v["diem"][d]["lat"], v["diem"][d]["lon"]) for d in bg["diem"]]
        self.ten_diem = list(bg["diem"])
        self.cao_ft = float(bg["dieu_kien_cao_ft"])
        self.ban_kinh_nm = float(bg["ban_kinh_lan_can_NM"])
        self.dem = {"di": 0, "den_chinh": 0, "den_du_phong": 0, "den_khong_cat": 0}

    def _gan_diem(self, m) -> float:
        p = (m[LAT], m[LON])
        return min(nm(p, d) for d in self.diem)

    def cat(self, mau: list, la_chuyen_den: bool) -> list[str]:
        """Tra ve nhan 'TMC'/'ARR' cho TUNG mau cua mot chuyen bay."""
        if not la_chuyen_den:
            self.dem["di"] += 1
            return ["TMC"] * len(mau)

        # Quy tac chinh: mau DAU TIEN nam trong ban kinh va con >= 6.000 ft.
        moc = None
        for i, m in enumerate(mau):
            if m[ALT] >= self.cao_ft and self._gan_diem(m) <= self.ban_kinh_nm:
                moc = i
                break
        if moc is not None:
            self.dem["den_chinh"] += 1
        else:
            # Du phong: lan dau GIAM QUA nguong cao (dang ha, khong phai dang leo).
            for i in range(1, len(mau)):
                if mau[i - 1][ALT] >= self.cao_ft > mau[i][ALT]:
                    moc = i
                    break
            if moc is not None:
                self.dem["den_du_phong"] += 1
            else:
                # Khong cat duoc: toan bo chuyen nam duoi 6.000 ft trong TMA
                # (vi du bay vong ngan). De nguyen ARR — tau bay den o tang
                # thap la viec cua ARR theo muc 5.7.1.
                self.dem["den_khong_cat"] += 1
                return ["ARR"] * len(mau)
        return ["TMC"] * moc + ["ARR"] * (len(mau) - moc)

    def bao_cao(self) -> dict:
        d = self.dem
        n = d["den_chinh"] + d["den_du_phong"] + d["den_khong_cat"]
        return {
            **d,
            "tong_den": n,
            "ty_le_chinh_pc": round(d["den_chinh"] / n * 100, 2) if n else None,
            "ty_le_du_phong_pc": round(d["den_du_phong"] / n * 100, 2) if n else None,
            "ty_le_khong_cat_pc": round(d["den_khong_cat"] / n * 100, 2) if n else None,
        }


# ===========================================================================
# TAN SON NHAT — suy huong CHC roi cat theo da giac dong
# ===========================================================================
class SuyHuongCHC:
    """Suy huong duong CHC dang dung tai TSN theo cua so truot, co hysteresis.

    Khong suy roi rac tung chuyen: mot chuyen le huong nguoc (vi du bay vong
    lai, hoac tau bay quan su) se lat cau hinh ca TMA trong mot nhip. Quyet
    dinh cua nguoi dung 28/12/2026: chi doi cau hinh khi co DU 3 CHUYEN LIEN
    TIEP theo huong moi.
    """

    def __init__(self, qt: dict):
        s = qt["VVTS"]["suy_huong_duong_chc"]
        self.nguong = {k: (float(x["tam_do"]), float(x["dung_sai_do"]))
                       for k, x in s["nguong_huong"].items()}
        self.lien_tiep = int(s["chong_nhap_nhay"]["so_chuyen_lien_tiep_de_doi"])
        self.mac_dinh = s["mac_dinh_khi_khong_co_vet_bay"]["cau_hinh"]
        self.cua_so_phut = s["cua_so_phut"]

    def _huong_cua(self, hdg: float) -> str | None:
        for ten, (tam, ds) in self.nguong.items():
            if lech_goc(hdg, tam) <= ds:
                return ten
        return None

    def phieu(self, mau: list, arp: tuple[float, float], la_den: bool) -> tuple | None:
        """Mot la phieu (thoi diem, cau hinh) tu mot chuyen bay.

        Chuyen den: lay huong o doan tiep can chot — mau gan ARP nhat trong
        pham vi 10 NM. Chuyen di: lay huong ngay sau roi dat.
        """
        if la_den:
            ung = [m for m in mau if nm((m[LAT], m[LON]), arp) <= 10 and m[ALT] <= 4000]
            if not ung:
                return None
            m = min(ung, key=lambda x: nm((x[LAT], x[LON]), arp))
        else:
            ung = [m for m in mau if nm((m[LAT], m[LON]), arp) <= 10 and 200 <= m[ALT] <= 4000]
            if not ung:
                return None
            m = min(ung, key=lambda x: x[T])
        c = self._huong_cua(m[HDG])
        return (m[T], c) if c else None


def do_nhat_quan_theo_gio(phieu: list[tuple[float, str]]) -> dict:
    """Do xem du lieu CO mang thong tin huong duong CHC that khong.

    VI SAO PHAI DO (28/12/2026): bo du lieu thang 11 sinh tu FPL, khong co mo
    hinh cau hinh duong CHC — tau bay vao tu huong nao thi ha theo huong do.
    Do duoc tren ngay 01/11: ca 26 gio deu TRON hai huong xap xi 50/50, trong
    khi san that doi huong thi phai thay tung KHOI GIO lien tiep nghieng han
    ve mot ben.

    Neu cu suy huong tu du lieu kieu nay thi cau hinh lat 24 lan/ngay va da
    giac ARR nhay lien tuc — con so ra vo nghia. Nen o day DO TRUOC, roi de
    ham goi quyet dinh co dung ket qua suy hay roi ve mac dinh.

    Tra ve `ty_le_ap_dao_trung_vi`: trung vi cua ty le huong chiem uu the trong
    tung gio. ~0,5 nghia la tung gio deu 50/50 -> du lieu KHONG mang thong tin.
    """
    import statistics
    from collections import Counter, defaultdict
    theo_gio: dict[int, Counter] = defaultdict(Counter)
    for t, c in phieu:
        theo_gio[int(t // 3600)][c] += 1
    ty_le = []
    for g, d in theo_gio.items():
        n = sum(d.values())
        if n >= 4:                      # bo gio qua vang, khong du de ket luan
            ty_le.append(max(d.values()) / n)
    return {
        "so_gio_do_duoc": len(ty_le),
        "ty_le_ap_dao_trung_vi": round(statistics.median(ty_le), 4) if ty_le else None,
        "ty_le_ap_dao_nho_nhat": round(min(ty_le), 4) if ty_le else None,
    }


def moc_doi_huong(phieu: list[tuple[float, str]], lien_tiep: int,
                  mac_dinh: str) -> list[tuple[float, str]]:
    """Chuoi phieu -> bang moc (thoi diem, cau hinh) sau khi chong nhap nhay."""
    phieu = sorted(p for p in phieu if p)
    if not phieu:
        return [(0.0, mac_dinh)]
    hien = phieu[0][1]
    moc = [(0.0, hien)]
    cho, dem = None, 0
    for t, c in phieu:
        if c == hien:
            cho, dem = None, 0
            continue
        if c == cho:
            dem += 1
        else:
            cho, dem = c, 1
        if dem >= lien_tiep:
            hien = c
            moc.append((t, hien))
            cho, dem = None, 0
    return moc


def cau_hinh_tai(moc: list[tuple[float, str]], t: float) -> str:
    c = moc[0][1]
    for mt, mc in moc:
        if mt <= t:
            c = mc
        else:
            break
    return c


class PhanKhuVVTS:
    """Chia vet bay TSN thanh TMC / ARR theo da giac ARR dong."""

    def __init__(self, qt: dict):
        v = qt["VVTS"]
        diem = v["diem"]
        self.khoi: dict[str, list] = {}
        for ch in ("25L/R", "07L/R"):
            ds = []
            for k in v["hinh_hoc"]["ARR"][ch]:
                ds.append({
                    "cao_ft": tuple(k["cao_ft"]),
                    "dinh": [(diem[d]["lat"], diem[d]["lon"]) for d in k["dinh"]],
                })
            self.khoi[ch] = ds

    def la_arr(self, m, cau_hinh: str) -> bool:
        for k in self.khoi[cau_hinh]:
            lo, hi = k["cao_ft"]
            if lo <= m[ALT] <= hi and trong_da_giac(m[LAT], m[LON], k["dinh"]):
                return True
        return False

    def cat(self, mau: list, moc: list[tuple[float, str]]) -> list[str]:
        return ["ARR" if self.la_arr(m, cau_hinh_tai(moc, m[T])) else "TMC"
                for m in mau]


# ===========================================================================
# LUOT TIEN XU LY — nhan phan khu cho TUNG MAU cua ca ngay
# ===========================================================================
#: Nguon toa do diem quy chieu san bay (ARP) cho phep cat phan khu.
GLOB_ARP = "FTS Server/data/aixm/**/normalized/aerodromes.json"


class ThieuARP(RuntimeError):
    """Khong co toa do ARP cua VVTS/VVNB nen khong cat phan khu duoc.

    Tach ra thanh ngoai le RIENG de ben goi phan biet duoc "thieu du lieu dau
    vao" voi "tinh sai" — hai viec khac nhau va phai bao khac nhau. Truoc
    29/12/2026 cho nay nem `KeyError: 'VVTS'` tran, khong noi thieu tep gi va
    lay o dau; lat mac dinh `--tach-phan-khu-app` sang BAT lam no lo ra ngay.
    """


def _arp_tu_aixm() -> dict[str, tuple[float, float]]:
    import glob
    ra = {}
    for f in glob.glob(str(GOC / GLOB_ARP), recursive=True):
        for x in json.loads(Path(f).read_text(encoding="utf-8")):
            ma = x.get("icao") or x.get("designator")
            if ma in ("VVNB", "VVTS") and x.get("lat") is not None:
                ra[ma] = (float(x["lat"]), float(x["lon"]))
    return ra


def kiem_arp() -> list[str]:
    """ICAO nao THIEU toa do ARP. Rong = du dieu kien cat phan khu."""
    arp = _arp_tu_aixm()
    return [ma for ma in ("VVTS", "VVNB") if ma not in arp]


def nhan_phan_khu_ca_ngay(track: dict, qt: dict, *, goc_utc_gio: float = 0.0
                          ) -> tuple[dict, dict]:
    """`{acid: [nhan, ...]}` cho moi mau, + bao cao kiem chung.

    VI SAO LA LUOT RIENG: `_khoa_don_vi()` cua bo tinh chi nhan (lat, lon, alt)
    cua MOT mau. Noi Bai thi khong cat duoc tu mot mau — phai biet ca hanh
    trinh moi biet tau bay da qua BISAX/SUBUP chua. Nen tinh truoc o day roi
    bo tinh chi tra bang.

    `goc_utc_gio`: gio UTC ung voi t = 0 cua ban ghi. Can cho khung gop
    17:00-22:00 UTC cua Noi Bai.

    Nhan tra ve la don vi cua vi tri DIEU HANH (EC), da tinh ca che do gop:
        VVNB_TMC_EC | VVNB_ARR_EC | VVNB_APP_COMBINED_EC
        VVTS_TMC    | VVTS_ARR

    VI TRI HIEP DONG KHONG NAM TRONG BANG NHAN NAY — va day la cho de hieu
    nham nhat cua ca mo-dun:

      Tai cua PLC khong tach theo KHONG GIAN ma theo BO MA TAC VU. O Noi Bai
      chi co 01 PLC dung chung, nguoi do lam hiep dong + BPD + AMAN/DMAN cho
      CA HAI phan khu, tren CHINH nhung mau da gan cho TMC_EC va ARR_EC. Tuc
      mot mau vua nuoi EC vua nuoi PLC, chi khac bo ma.

      Ban dau ham nay tra ve mot nhan cho moi mau nen `VVNB_APP_PLC` nhan
      DUNG 0 mau — do duoc 28/12/2026. Sua bang cach tra ve them `plc`:
      bang {ma_don_vi_PLC: so mau} de bo tinh biet PLC an theo nhung mau nao.

      Tan Son Nhat thi moi phan khu co PLC rieng nen nhan khong gian da du —
      PLC cua TMC an theo mau TMC, PLC cua ARR an theo mau ARR.
    """
    arp = _arp_tu_aixm()
    thieu = [ma for ma in ("VVTS", "VVNB") if ma not in arp]
    if thieu:
        raise ThieuARP(
            f"khong co toa do ARP cua {', '.join(thieu)} nen khong cat duoc "
            f"phan khu TMC/ARR. Nguon: {GLOB_ARP} (khong nam trong git). Sinh "
            f"lai bo AIXM, hoac chay voi --khong-tach-phan-khu-app.")
    nb, ts, suy = PhanKhuVVNB(qt), PhanKhuVVTS(qt), SuyHuongCHC(qt)

    # --- Tan Son Nhat: chot cau hinh duong CHC cho ca ngay ----------------
    phieu = []
    for acid, mau in track.items():
        if len(mau) < 5:
            continue
        den, di = _la_den_di(mau, arp["VVTS"])
        if den or di:
            ph = suy.phieu(mau, arp["VVTS"], den)
            if ph:
                phieu.append(ph)
    nq = do_nhat_quan_theo_gio(phieu)
    tl = nq["ty_le_ap_dao_trung_vi"]
    suy_duoc = tl is not None and tl >= 0.70
    moc = (moc_doi_huong(phieu, suy.lien_tiep, suy.mac_dinh) if suy_duoc
           else [(0.0, suy.mac_dinh)])

    # --- Khung gop Noi Bai -------------------------------------------------
    gop = qt["VVNB"]["nhap_phan_khu"]["khung_gio_co_dinh_UTC"]
    gop_tu, gop_den = (float(x.split(":")[0]) for x in gop)

    def trong_khung_gop(t: float) -> bool:
        g = (goc_utc_gio + t / 3600.0) % 24
        return gop_tu <= g < gop_den

    # HAI bang nhan RIENG cho hai san, khong phai mot bang chung.
    #
    # LOI DA SUA (28/12/2026) — doc truoc khi gop lai lam mot: ban dau day la
    # `if ... elif ...` nen MOI CHUYEN chi mang nhan CUA MOT SAN. Mot chuyen
    # Ha Noi - TP.HCM cat canh o Noi Bai duoc gan nhan VVNB_* cho CA HANH
    # TRINH, nen khi no bay vao TMA Tan Son Nhat thi cho moc van nhet mau do
    # vao VVNB_TMC_EC. Do duoc: 112 chuyen, 7.656 mau lan tu TSN sang Noi Bai
    # — dung bang chenh lech da thay (VVNB +7.699 mau, VVTS -8.060).
    #
    # Chieu nguoc lai bang 0 dung vi `elif`: chuyen cham ca hai san luon roi
    # vao nhanh Noi Bai truoc.
    nhan_nb: dict[str, list[str | None]] = {}
    nhan_ts: dict[str, list[str | None]] = {}
    for acid, mau in track.items():
        if len(mau) < 5:
            nhan_nb[acid] = nhan_ts[acid] = [None] * len(mau)
            continue
        nb_den, _nb_di = _la_den_di(mau, arp["VVNB"])
        # Chuyen qua canh trong TMA Noi Bai cung la viec cua TMC (ARR chi lo
        # tau bay den), nen `cat(..., False)` tra ve toan TMC — dung.
        tho = nb.cat(mau, nb_den)
        nhan_nb[acid] = [
            ("VVNB_APP_COMBINED_EC" if trong_khung_gop(m[T])
             else ("VVNB_TMC_EC" if x == "TMC" else "VVNB_ARR_EC"))
            for x, m in zip(tho, mau)
        ]
        nhan_ts[acid] = ["VVTS_TMC" if x == "TMC" else "VVTS_ARR"
                         for x in ts.cat(mau, moc)]
    nhan = {"VVNB-APP": nhan_nb, "VVTS-APP": nhan_ts}

    # Vi tri hiep dong: an theo CHINH nhung mau da gan cho EC, khac bo ma.
    # Noi Bai 01 PLC dung chung cho ca hai phan khu; TSN moi phan khu mot PLC.
    n_nb = sum(1 for v in nhan_nb.values() for x in v if x)
    n_ts = {k: sum(1 for v in nhan_ts.values() for x in v if x == k)
            for k in ("VVTS_TMC", "VVTS_ARR")}
    plc = {"VVNB_APP_PLC": n_nb,
           "VVTS_TMC_PLC": n_ts["VVTS_TMC"],
           "VVTS_ARR_PLC": n_ts["VVTS_ARR"]}

    return nhan, {
        "vi_tri_hiep_dong_an_theo_mau": plc,
        "_ghi_chu_plc": ("PLC khong co nhan khong gian rieng. Noi Bai: 01 PLC "
                         "dung chung an theo TOAN BO mau cua ca hai phan khu. "
                         "TSN: moi phan khu mot PLC, an theo mau cua phan khu do."),
        "VVNB": nb.bao_cao(),
        "VVTS": {
            "so_la_phieu": len(phieu),
            **nq,
            "suy_duoc_huong_chc": suy_duoc,
            "cau_hinh_dung": ("suy tu vet bay" if suy_duoc
                              else f"MAC DINH {suy.mac_dinh} (GIA DINH)"),
            "so_moc_doi_cau_hinh": len(moc) - 1,
        },
        "khung_gop_vvnb_UTC": gop,
    }


def _la_den_di(mau: list, arp: tuple[float, float]) -> tuple[bool, bool]:
    """(la chuyen den, la chuyen di) so voi mot san bay."""
    c, d = mau[-1], mau[0]
    return (nm((c[LAT], c[LON]), arp) <= 5 and c[ALT] <= 3000,
            nm((d[LAT], d[LON]), arp) <= 5 and d[ALT] <= 3000)


# ===========================================================================
def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--track", required=True)
    p.add_argument("--quy-tac", dest="quy_tac", default=None)
    a = p.parse_args()

    qt = nap_quy_tac(Path(a.quy_tac) if a.quy_tac else None)
    j = json.loads(Path(a.track).read_text(encoding="utf-8"))

    import sys
    sys.path.insert(0, str(GOC / "FTS Server" / "tools"))

    # ARP hai san — doc tu AIXM, khong go tay.
    import glob
    arp = {}
    for f in glob.glob(str(GOC / "FTS Server/data/aixm/**/normalized/aerodromes.json"),
                       recursive=True):
        for x in json.loads(Path(f).read_text(encoding="utf-8")):
            ma = x.get("icao") or x.get("designator")
            if ma in ("VVNB", "VVTS") and x.get("lat") is not None:
                arp[ma] = (float(x["lat"]), float(x["lon"]))
    print(f"ARP doc tu AIXM: {arp}")

    nb = PhanKhuVVNB(qt)
    ts = PhanKhuVVTS(qt)
    suy = SuyHuongCHC(qt)

    # --- Noi Bai ---------------------------------------------------------
    for acid, mau in j.items():
        if len(mau) < 5:
            continue
        cuoi = mau[-1]
        den = nm((cuoi[LAT], cuoi[LON]), arp["VVNB"]) <= 5 and cuoi[ALT] <= 3000
        dau = mau[0]
        di = nm((dau[LAT], dau[LON]), arp["VVNB"]) <= 5 and dau[ALT] <= 3000
        if den or di:
            nb.cat(mau, den)
    print("\n=== NOI BAI ===")
    for k, v in nb.bao_cao().items():
        print(f"  {k:<22} {v}")

    # --- Tan Son Nhat ----------------------------------------------------
    phieu = []
    for acid, mau in j.items():
        if len(mau) < 5:
            continue
        cuoi, dau = mau[-1], mau[0]
        den = nm((cuoi[LAT], cuoi[LON]), arp["VVTS"]) <= 5 and cuoi[ALT] <= 3000
        di = nm((dau[LAT], dau[LON]), arp["VVTS"]) <= 5 and dau[ALT] <= 3000
        if den or di:
            ph = suy.phieu(mau, arp["VVTS"], den)
            if ph:
                phieu.append(ph)
    print("\n=== TAN SON NHAT ===")
    print(f"  So la phieu huong doc duoc : {len(phieu)}")
    nq = do_nhat_quan_theo_gio(phieu)
    for k, v in nq.items():
        print(f"  {k:<26} : {v}")

    # NGUONG 0,70: duoi muc nay thi tung gio da tron gan deu hai huong, nghia
    # la du lieu khong mang thong tin cau hinh duong CHC. Roi ve mac dinh theo
    # quyet dinh cua nguoi dung, VA NOI RO day la gia dinh.
    NGUONG = 0.70
    tl = nq["ty_le_ap_dao_trung_vi"]
    suy_duoc = tl is not None and tl >= NGUONG
    if suy_duoc:
        moc = moc_doi_huong(phieu, suy.lien_tiep, suy.mac_dinh)
        print(f"  => SUY DUOC tu vet bay ({len(moc) - 1} moc doi cau hinh)")
        for t, c in moc:
            print(f"       t = {t:>8.0f} s  ->  {c}")
    else:
        moc = [(0.0, suy.mac_dinh)]
        print(f"  => KHONG SUY DUOC (ap dao trung vi {tl} < nguong {NGUONG}).")
        print(f"     Du lieu khong mang thong tin cau hinh duong CHC.")
        print(f"     Roi ve MAC DINH {suy.mac_dinh} — PHAI ghi la GIA DINH trong bao cao.")

    # Chi dem mau NAM TRONG vung TMC Tan Son Nhat. Khong loc thi 770 k mau cua
    # ca nuoc deu bi dan nhan 'TMC' va ty le ARR ra vo nghia (da mac 28/12).
    tmc = qt["VVTS"]["hinh_hoc"]["TMC"]
    tam = (qt["VVTS"]["diem"][tmc["tam"]]["lat"], qt["VVTS"]["diem"][tmc["tam"]]["lon"])
    bk, lo_ft, hi_ft = tmc["ban_kinh_NM"], tmc["cao_tu_ft"], tmc["cao_den_ft"]
    dem = {"TMC": 0, "ARR": 0}
    for acid, mau in j.items():
        if len(mau) < 5:
            continue
        trong = [m for m in mau
                 if nm((m[LAT], m[LON]), tam) <= bk and lo_ft <= m[ALT] <= hi_ft]
        for n in ts.cat(trong, moc):
            dem[n] += 1
    tong = dem["TMC"] + dem["ARR"]
    print(f"  Mau TRONG vung TMC TSN: {tong:,}"
          f"  ->  TMC={dem['TMC']:,} ({dem['TMC']/tong*100:.1f} %)"
          f"  ARR={dem['ARR']:,} ({dem['ARR']/tong*100:.1f} %)" if tong else "  Khong co mau")


if __name__ == "__main__":
    main()
