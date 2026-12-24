"""Sinh kich ban VVLT-2CAP-LT754-23R23L — 2 CAP cat/ha phu thuoc tai Long Thanh.

Cau hinh LT2_C2_23R_ARR_23L_DEP (ConOps V4):
  ha canh 23R (duong ngoai/Bac)  |  cat canh 23L (duong trong/Nam, sat T1)

  Cap 1: HVN1230 (ARR1, A359) ha 23R -> ben 2 | HVN1231 (DEP1) ben 3 -> cat 23L
  Cap 2: HVN1232 (ARR2, A359) ha 23R -> ben 6 | HVN1233 (DEP2) ben 4 -> cat 23L

KHONG go tay toa do nao: moi diem doc tu routing_network.json (mang dinh tuyen
lan VVLT), vatm_procedures_VVLT.geojson (SID/STAR/IAP) va BADA .OPF.

Pha lan dung MOVE THICH UNG (_move_thich_ung.py): 322 lenh thay cho 1.277 lenh
nhip deu 0,5 s ma lech tim duong lan van 3,98 m — xem bang do trong module do.

CUNG BO CUA (23/12/2026, _bo_cua_lan.py): tuyen lan khong con bam dinh gay cua
mang dinh tuyen. Moi dinh >= 4 do duoc thay bang cung tron tiep tuyen, ban kinh
suy tu GIA TOC NGANG do duoc o cac cung bo cua CO THAT cua VVLT (End-Around TWY
R = 60 m @ 15 kt; loi ra RET R = 537 m @ 45 kt — ca hai cho 0,10 g). Do duoc tren
chuoi lenh: toc do doi huong lon nhat 180,0 do/s -> 8,0 do/s. Hai viec di kem:
 *  huong mui luc CRE lay theo huong DI CHUYEN cua lenh MOVE dau (truoc day lay
    `day_lui_huong_mui` nen lat 175,8 do ngay o lenh dau);
 *  ban giao bay -> lan phat DUNG tai moc cham banh (truoc day +0,5 s nen lenh
    MOVE dau KEO TAU LUI 19,0 m, tuc huong di chuyen lat 180 do).

Khoa lien dong (tinh tu moc DO DUOC, khong chot cung giay tinh):
  DK1  DEP lineup 23L   <- ngay sau khi ARR cung cap qua nguong 23R
  DK2  DEP chay da      <- ARR cham CANG CHINH + 30 s
  DK3  ARR cat ngang 23L<- sau khi DEP BAY QUA DIEM CAT A2 (TX08, A2->B10)
  DK4  ARR bien mat     <- 20 s sau khi dung han tai ben

Chay:  .venv/Scripts/python.exe "FTS Server/scenario/_gen_vvlt_2cap_23R23L.py"
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

from WebATM.server.taxi_kinematics import integrate_path  # noqa: E402
import _gen_vvlt_2chuyen as G  # noqa: E402
import _calib_vvlt_2cap as C  # noqa: E402
import _move_thich_ung as M  # noqa: E402
import _bo_cua_lan as BC  # noqa: E402

TEN = "VVLT-2CAP-LT754-23R23L"
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
CALIB = os.path.join(HERE, f"{TEN}.calib.json")
PLAN = os.path.join(HERE, f"{TEN}.plan.json")

GIAN_CACH_S = 150.0        # 2,5 phut giua hai cap
TRE_CHAY_DA_S = 30.0       # DK2: sau khi duoi ARR thoat ly han 23R
CHO_TAI_BEN_S = 20.0       # DK4: bien mat sau khi dung han
LE_LINEUP_S = 2.0          # DK1: do tre cap huan lenh
LE_CAT_NGANG_S = 2.0       # DK3
NUA_THAN_A359_M = 33.4     # nua chieu dai A359 (66,8 m) -- tinh moc "duoi tau"
RONG_CHC_M = 45.0          # runways.geojson: "RWY 05R/23L Pavement (4000 x 45 m)"
# DK5 (them 22/12 theo quan sat cua nguoi dung): DEP khong duoc chay da khi tau
# DEN cua CAP TRUOC con dang cat ngang 23L. Truoc day khong he co rang buoc nay
# — do duoc HVN1230 roi khoi 23L luc 794,0 s con HVN1233 chay da luc 797,25 s,
# le vo n ven 3,25 s va hoan toan do NGAU NHIEN ve thoi diem.
# LE_CHC_SACH_S la bien an toan do SUY DIEN, CAN DON VI KHAI THAC XAC NHAN.
LE_CHC_SACH_S = 5.0
DAI_A359_M = 66.8
PHAN_CACH_HANG_CHO_M = 30.0
# Diem dung cho tren duong CHC 23L — toa do do nguoi dung chi dinh 22/12
# (cach nut N_B1_23L cua mang dinh tuyen 25,7 m, van tren tim duong CHC).
DIEM_LINEUP = (10.794876, 107.055500)
HDG_LINEUP = 234.0

CAP = [
    {"arr": "HVN1230", "dep": "HVN1231", "ben_arr": "2", "ben_dep": "3"},
    {"arr": "HVN1232", "dep": "HVN1233", "ben_arr": "6", "ben_dep": "4"},
]
LOAI = "A359"


def nut(net, nid, stands):
    """(lat, lon) — CHU Y: G.toa_do_nut tra [lon, lat], dao lai o day cho
    thong nhat voi moi cho khac trong file nay (CRE, integrate_path deu
    dung lat truoc)."""
    p = G.toa_do_nut(net, nid, stands)
    return (p[1], p[0])


def chuoi_arr_toi_ben(r, net, ben):
    """Chuoi nut lan vao cua tau DEN, doi duoi cho dung bai lan vao cua tung ben.

    Chuoi mau trong bo quy tac di toi ben 2 qua lan D29. Ben 6 dung lan D26
    (truong `vet_lan_vao` trong routing_network.json) nen phai doi doan duoi:
    di tiep tren TWY D tu D29 ve D26 roi re vao TXL cua ben do.
    """
    goc = list(r["lan_mat_dat"]["den_23R"]["ghep_tuyen"]["chuoi_nut_ket_qua"])
    lan = net["stands"][ben]["vet_lan_vao"]          # vd 'D29' / 'D26'
    nd = net["nodes"]
    # Cat chuoi mau tai N_B_B10 (diem vao TWY B sau khi cat ngang 23L) roi
    # TU DO di doc TWY B toi dung loi lan cua ben dich.
    #
    # Ban dau ham nay cat tai N_D_D29 roi noi nguoc D28-D27-D26 -> tau ve ben 6
    # DI QUA toi D29 roi QUAY LAI, nguoi dung bao loi 22/12. Thuc te do tu mang
    # dinh tuyen: tu N_B_B10 thi N_B_D26 chi cach 81 m, con N_B_D29 toi 322 m —
    # ben 6 phai re ngay tai D26.
    i = goc.index("N_B_B10")
    dau = goc[: i + 1]
    b10 = nd["N_B_B10"]

    def cach_b10(nid):
        v = nd[nid]
        dy = (v["lat"] - b10["lat"]) * 111132.0
        dx = (v["lon"] - b10["lon"]) * 111320.0 * math.cos(math.radians(b10["lat"]))
        return math.hypot(dx, dy)

    dich = f"N_B_{lan}"
    if dich not in nd:
        raise SystemExit(f"[LOI] khong co nut {dich} cho ben {ben}")
    # moi nut N_B_D* nam GIUA B10 va loi lan dich, theo dung thu tu di chuyen
    giua = sorted((k for k in nd if k.startswith("N_B_D")
                   and 0 < cach_b10(k) <= cach_b10(dich)), key=cach_b10)
    return dau + giua + [f"N_D_{lan}", f"N_TXL_{lan}_M", f"N_TXL_{lan}_E",
                         f"STAND_{ben}"]


def chuoi_dep_tu_ben(r, net, ben):
    """Chuoi nut lan ra cua tau DI, bat dau tu bai lan ra cua tung ben."""
    goc = list(r["lan_mat_dat"]["di_23L"]["ghep_tuyen"]["chuoi_nut_ket_qua"])
    lan = net["stands"][ben]["vet_lan_ra"]            # vd 'D28'
    nd = net["nodes"]
    if goc[0].startswith("STAND_"):
        goc = goc[1:]
    i = goc.index(f"N_D_{lan}") if f"N_D_{lan}" in goc else None
    if i is None:
        raise SystemExit(f"[LOI] chuoi mau khong co N_D_{lan} cho ben {ben}")

    # Chon nut bai lan (TXL) theo VI TRI THAT, khong ep di qua dau Dong (_E).
    # Ban dau ham nay luon chen N_TXL_<lan>_E roi moi toi _M: ben 4 nam GIUA
    # hai nut do nen tau day lui chay sang dong 250 m roi quay nguoc lai —
    # nguoi dung bao loi 22/12. Nay chi giu nut nam TREN duong tu ben toi
    # N_D_<lan>, tuc gan dich hon chinh cai ben.
    s = net["stands"][ben]
    dich = nd[f"N_D_{lan}"]

    def kc(a, b):
        dy = (b["lat"] - a["lat"]) * 111132.0
        dx = (b["lon"] - a["lon"]) * 111320.0 * math.cos(math.radians(a["lat"]))
        return math.hypot(dx, dy)

    d_ben = kc(s, dich)
    txl = [k for k in nd if k.startswith(f"N_TXL_{lan}_") and kc(nd[k], dich) < d_ben]
    txl.sort(key=lambda k: kc(nd[k], dich), reverse=True)
    return [f"STAND_{ben}"] + txl + goc[i:]


def tach_tai(chuoi, moc):
    """Tach chuoi nut tai `moc`: tra (phan truoc ke ca moc, phan sau ke ca moc)."""
    i = chuoi.index(moc)
    return chuoi[: i + 1], chuoi[i:]


def chan_vuong_goc_bai_lan(net, stands, ben, s, truong_lan):
    """Chan vuong goc tu vi tri do `s` (lat, lon) xuong BAI LAN cua ben.

    Bai lan la doan noi hai dau _M va _E cua TXL tuong ung. Tra None neu chan
    roi ra NGOAI doan (khi do noi thang la dung).
    """
    lan = stands[ben][truong_lan]
    dau = [k for k in (f"N_TXL_{lan}_M", f"N_TXL_{lan}_E") if k in net["nodes"]]
    if len(dau) != 2:
        return None
    a1 = (net["nodes"][dau[0]]["lat"], net["nodes"][dau[0]]["lon"])
    a2 = (net["nodes"][dau[1]]["lat"], net["nodes"][dau[1]]["lon"])
    co = math.cos(math.radians(s[0]))
    ay, ax = (a1[0] - s[0]) * 111132.0, (a1[1] - s[1]) * 111320.0 * co
    by, bx = (a2[0] - s[0]) * 111132.0, (a2[1] - s[1]) * 111320.0 * co
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 <= 1.0:
        return None
    t = -(ax * dx + ay * dy) / L2
    if not (0.0 <= t <= 1.0):
        return None
    fy, fx = ay + t * dy, ax + t * dx
    return (s[0] + fy / 111132.0, s[1] + fx / (111320.0 * co))


def duong_di_chi_tiet(net, chuoi, bang, stands):
    """[(lat, lon, spd_kt)] bam DUNG HINH HOC canh, khong noi thang nut-nut.

    14/78 canh cua mang dinh tuyen VVLT mang hinh CONG trong `coords_so_do`
    (toi 40 dinh). G.chuoi_lan chi lay toa do hai NUT dau-cuoi nen tuyen bi
    nan thang, cat qua dao co o cac cung bo cua va o loi ra bai do — nguoi
    dung bao loi 22/12 (day lui cat cheo sang D28; vao ben 6 cat qua co).
    Ham nay di theo tung canh va lay TRON polyline cua no, dao chieu khi can.
    """
    canh = {}
    for e in net["edges"]:
        co = e.get("coords_so_do") or []
        if len(co) >= 2:
            canh[(e["tu"], e["den"])] = [(c[1], c[0]) for c in co]
    # Tau DAY LUI phai lui THANG RA (huong Nam ~180 do) toi bai lan roi moi re,
    # khong duoc cat cheo tu vi tri do thang sang nut bai lan — nguoi dung bao
    # loi 22/12 (do duoc huong 250/242 do). Chen diem CHIEU VUONG GOC cua ben
    # xuong bai lan lam diem lui dau tien.
    them_dau = None
    if chuoi[0].startswith("STAND_") and len(chuoi) >= 3:
        s = nut(net, chuoi[0], stands)
        # Chieu len CHINH BAI LAN (hai dau _M va _E cua TXL), khong phai len
        # doan di ra TWY D — bai lan la duong chay ngang ben duoi day ben do.
        lan = stands[chuoi[0][6:]]["vet_lan_ra"]
        dau_bai = [k for k in (f"N_TXL_{lan}_M", f"N_TXL_{lan}_E")
                   if k in net["nodes"]]
        if len(dau_bai) == 2:
            a1, a2 = nut(net, dau_bai[0], stands), nut(net, dau_bai[1], stands)
        else:
            a1, a2 = nut(net, chuoi[1], stands), nut(net, chuoi[2], stands)
        ay = (a1[0] - s[0]) * 111132.0
        ax = (a1[1] - s[1]) * 111320.0 * math.cos(math.radians(s[0]))
        by = (a2[0] - s[0]) * 111132.0
        bx = (a2[1] - s[1]) * 111320.0 * math.cos(math.radians(s[0]))
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        if L2 > 1.0:
            t = -(ax * dx + ay * dy) / L2
            if 0.0 <= t <= 1.0:               # chi dung khi chan vuong goc nam
                fy, fx = ay + t * dy, ax + t * dx   # TRONG doan bai lan
                them_dau = (s[0] + fy / 111132.0,
                            s[1] + fx / (111320.0 * math.cos(math.radians(s[0]))))

    ra = []
    if them_dau is not None:
        ra.append((nut(net, chuoi[0], stands)[0], nut(net, chuoi[0], stands)[1],
                   max(G.toc_do_nut(net, chuoi[0], bang), 5.0)))
        ra.append((them_dau[0], them_dau[1], bang["Pushback"]))
    for i in range(len(chuoi) - 1):
        a, b = chuoi[i], chuoi[i + 1]
        v = max(G.toc_do_nut(net, b, bang), 5.0)
        hinh = canh.get((a, b))
        if hinh is None and (b, a) in canh:
            hinh = list(reversed(canh[(b, a)]))
        if hinh is None:                       # khong co canh -> noi thang
            p = nut(net, b, stands)
            hinh = [nut(net, a, stands), p]
            # Mang dinh tuyen KHONG co canh nao noi vao ben do (do duoc 22/12:
            # 0/78 canh co dau la STAND_*), ma doan cuoi dai toi 215-221 m. Noi
            # thang se cat cheo vao ben — nguoi dung bao loi. Chen diem CHIEU
            # VUONG GOC cua ben xuong bai lan lam diem RE, giong het cach da lam
            # cho pha day lui: di doc bai lan toi ngang ben roi moi quay vao.
            if b.startswith("STAND_"):
                chan = chan_vuong_goc_bai_lan(net, stands, b[6:], p, "vet_lan_vao")
                if chan is not None and G.haversine([chan[1], chan[0]],
                                                    [p[1], p[0]]) > 5.0:
                    hinh = [hinh[0], chan, p]
        if not ra:
            ra.append((hinh[0][0], hinh[0][1], max(G.toc_do_nut(net, a, bang), 5.0)))
        for p in hinh[1:]:
            ra.append((p[0], p[1], v))
    # bo diem trung nhau (cung mot dinh xuat hien o hai canh ke nhau)
    gon = [ra[0]]
    for p in ra[1:]:
        if G.haversine([gon[-1][1], gon[-1][0]], [p[1], p[0]]) >= 1.0:
            gon.append(p)
    # CUNG BO CUA (23/12/2026) — xem _bo_cua_lan.py. Dat o DAY chu khong o tung
    # bo sinh: ca VVLT-2CAP va VVLT-48CHUYEN deu goi ham nay nen hai kich ban
    # dung CHUNG mot hinh hoc bo cua.
    return lam_muot_tuyen(net, bang, gon)


# ---- cung bo cua: gia toc ngang do tu du lieu THAT, tinh mot lan roi nho ----
_A_NGANG: dict[int, dict] = {}
BAO_CAO_BO_CUA: list[dict] = []
# Tran toc do doi huong. Dat o day de CA HAI bo sinh (2 cap va 48 chuyen) nap
# duoc tri tu HO SO LUAT (lan_mat_dat.bo_cua.tran_toc_do_doi_huong_do_s) thay vi
# dung mac dinh cua module — `duong_di_chi_tiet` khong nhan ho so luat lam tham so.
W_TOI_DA_DO_S = BC.W_TOI_DA_DO_S


def nap_tran_toc_goc(r):
    """Nap tran toc do doi huong tu ho so luat (neu ho so co khai bao)."""
    global W_TOI_DA_DO_S
    v = (r.get("lan_mat_dat", {}).get("bo_cua", {})
         .get("tran_toc_do_doi_huong_do_s"))
    if v is not None:
        W_TOI_DA_DO_S = float(v)
    return W_TOI_DA_DO_S


def gia_toc_ngang(net, bang):
    """Gia toc ngang thiet ke, do tu cac cung bo cua CO THAT cua VVLT."""
    k = id(net)
    if k not in _A_NGANG:
        _A_NGANG[k] = BC.gia_toc_ngang_tu_du_lieu(net, bang)
    return _A_NGANG[k]


def lam_muot_tuyen(net, bang, wp):
    """Bo dinh lat nguoc + chen cung bo cua tiep tuyen cho mot polyline tuyen lan."""
    g = gia_toc_ngang(net, bang)
    nguoc, cua = [], []
    wp = BC.bo_dinh_lat_nguoc(wp, bao_cao=nguoc)
    wp = BC.bo_cua(wp, g["gia_toc_ngang_mps2"], w_toi_da_do_s=W_TOI_DA_DO_S,
                   bao_cao=cua)
    BAO_CAO_BO_CUA.append({"dinh_lat_nguoc_da_bo": nguoc, "cung_bo_cua": cua})
    return wp


def mau_lan(net, chuoi, bang, stands, v0, dec):
    """Chuoi mau (t, lat, lon, hdg, spd) DA RUT GON theo nhip thich ung.

    Neu chuoi ket thuc tai BEN DO thi ep toc do muc tieu o diem cuoi xuong
    muc san (5 kt) de tau GIAM TOC DAN truoc khi vao vi tri. Mac dinh
    `toc_do_nut` tra ve bang["Apron"] = 10 kt cho nut STAND_*, nen quy dao
    chuan ket thuc o 10 kt va tau lao thang vao nha ga roi moi dung phat —
    nguoi dung bao loi 22/12 ("tang toc de dam vao nha ga").
    """
    wp = duong_di_chi_tiet(net, chuoi, bang, stands)
    if chuoi[-1].startswith("STAND_"):
        wp[-1] = (wp[-1][0], wp[-1][1], 5.0)
        if len(wp) >= 3:                 # ham phanh som hon mot nut nua
            wp[-2] = (wp[-2][0], wp[-2][1], min(wp[-2][2], 8.0))
    day = integrate_path(wp, v0_kt=v0, dt=0.5, max_dec_mps2=dec)
    return M.rut_gon(day), wp


def main():
    r = G.doc(G.RULES)
    net = G.doc(G.NET)
    proc = G.doc(G.PROC)
    stands = net["stands"]
    bang = r["lan_mat_dat"]["bang_toc_do_kt"]
    nap_tran_toc_goc(r)
    if not os.path.exists(CALIB):
        raise SystemExit("[LOI] chua co calib -- chay _calib_vvlt_2cap.py truoc")
    cal = G.doc(CALIB)

    # Cao do san bay giai doan LT-2 = 61,6 m (202 ft), BANG cao do nguong 23R
    # (61,617 m) -- Bang 5 cua "2026.12.23 Thuyet minh PTB VT cum LT-TSN_V4.1",
    # goc la du lieu duong CHC so 2 do ACV cung cap 06/8/2026.
    #
    # Ban truoc dung 50,0 m (164 ft). Do la gia tri z MAC DINH ma KML quy hoach
    # gan cho MOI nguong "Master Plan", khong phai cao do khao sat -- ho so luat
    # da gan `can_xac_nhan` dung cho do. Bang 5 cho tri cong bo nen tri 164 ft
    # khong con dung o bat ky cho nao.
    cao_san_bay_ft = round(r["duong_chc"]["23R"]["nguong_elev_m"] * 3.280839895)
    assert cao_san_bay_ft == 202, f"cao do san bay phai 202 ft, dang {cao_san_bay_ft}"
    # Pha MAT DAT dung 0 ft, giong moi kich ban TSN. Hai ly do, ca hai deu la
    # rang buoc chu khong phai tham my:
    #   * engine: `performance.py::phases()` chi vao pha GND khi alt <= 1 ft; o
    #     cao do khac tau dung yen bi xep vao pha AP/LD va TU TANG TOC;
    #   * giao dien: nhan tren ban do chi an khi altitude == 0
    #     (DataProcessor.ts: `altitude > 0`), de 202 ft thi tau dang LAN van
    #     hien "FL002" -- nguoi dung bao loi 22/12.
    # Dat 0 cho CA diem cham banh/chay xa lan pha MOVE nen khong co buoc tut cao
    # do khi chuyen giao (do chinh la ly do truoc day tranh so 0).
    cao_ft = 0
    thr23r = (r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"])
    der23l = (r["duong_chc"]["23L"]["der_lat"], r["duong_chc"]["23L"]["der_lon"])
    hdg_chc = G.brg([r["duong_chc"]["23L"]["nguong_lon"], r["duong_chc"]["23L"]["nguong_lat"]],
                    [der23l[1], der23l[0]])

    # chuoi_tu_LT754 da ha hai diem cuoi ve 0 ft (xem ghi chu trong module
    # hieu chuan) nen bo sinh va bo hieu chuan dung CHUNG mot hinh thai ha.
    bay_den = C.chuoi_tu_LT754(proc, r)
    bay_di = G.chuoi_di(proc, r)
    v_cat = G.vstall_to(LOAI) * 1.2 + 5.0

    # --- do thoi gian lan cua tung chuyen (tat dinh, tu hinh hoc that) -------
    lich = []
    for k, cap in enumerate(CAP):
        c_dep = chuoi_dep_tu_ben(r, net, cap["ben_dep"])
        G.kiem_lien_tuc(net, c_dep)
        d1, d2 = tach_tai(c_dep, "N_B1_HOLD")
        m_ra, _ = mau_lan(net, d1, bang, stands, bang["Pushback"], G.DEC_TAXI)
        # Noi them DIEM_LINEUP vao cuoi tuyen len CHC roi moi tich phan: neu
        # chi phat mot lenh MOVE nhay thang toi do thi tau DICH 25,7 m trong
        # mot buoc (do duoc 24,3 m -- vuot nguong 15 m). Phai lan toi, khong
        # phai nhay toi.
        wp_lu = duong_di_chi_tiet(net, d2, bang, stands)
        wp_lu.append((DIEM_LINEUP[0], DIEM_LINEUP[1], 5.0))
        # Bo cua LAI sau khi noi DIEM_LINEUP: diem nay duoc them SAU khi
        # `duong_di_chi_tiet` da bo cua, nen cu re vao truc CHC chua duoc bo.
        # `bo_cua` khong dong vao dinh da bo (goc con lai 2 do < nguong 4 do).
        wp_lu = lam_muot_tuyen(net, bang, wp_lu)
        m_lineup = M.rut_gon(integrate_path(wp_lu, v0_kt=5.0, dt=0.5,
                                            max_dec_mps2=G.DEC_TAXI))

        c_arr = chuoi_arr_toi_ben(r, net, cap["ben_arr"])
        G.kiem_lien_tuc(net, c_arr)
        a1, a2 = tach_tai(c_arr, "N_A2_HOLD_N")
        # chay xa tu diem cham banh that (calib) vao dau RET
        p_cham = (cal["lat_cham_banh"], cal["lon_cham_banh"])
        p_ret = nut(net, a1[0], stands)
        wp_roll = [(p_cham[0], p_cham[1], cal["gs_cham_banh_kt"]),
                   (p_ret[0], p_ret[1], bang["RET"])]
        # Chen mau t = 0 DUNG tai diem cham banh do duoc (y nhu bo 48 chuyen).
        # `integrate_path` tra mau dau tien o t = 0,5 s, nen phat chuoi tu do thi
        # lenh MOVE dau tien mo ta vi tri SAU 0,5 s di chuyen trong khi tau da
        # di duoc 0,5 s nua -> lenh KEO TAU LUI. Do duoc 23/12 bang muc kiem 12
        # moi: HVN1232 lui 19,02 m tai t = 758,25 s, tuc huong DI CHUYEN lat
        # dung 180 do. Muc 3 (nhay vi tri) KHONG bat duoc vi no chi do phan
        # VUOT so voi quang duong ky vong, buoc LUI cho tri am.
        m_roll = [(0.0, p_cham[0], p_cham[1], cal["hdg_cham_banh"],
                   cal["gs_cham_banh_kt"])] + list(
            M.rut_gon(integrate_path(wp_roll, v0_kt=cal["gs_cham_banh_kt"],
                                     dt=0.5, max_dec_mps2=G.DEC_ROLLOUT)))
        m_vao, _ = mau_lan(net, a1, bang, stands, bang["RET"], G.DEC_TAXI)
        m_cat, _ = mau_lan(net, a2, bang, stands, bang["Crossing"], G.DEC_TAXI)
        lich.append({"cap": k, **cap, "c_dep": c_dep, "c_arr": c_arr,
                     "m_ra": m_ra, "m_lineup": m_lineup, "m_roll": m_roll,
                     "m_vao": m_vao, "m_cat": m_cat,
                     "T_ra": m_ra[-1][0], "T_lineup": m_lineup[-1][0],
                     "T_roll": m_roll[-1][0], "T_vao": m_vao[-1][0],
                     "T_cat": m_cat[-1][0]})

    T_ra = lich[0]["T_ra"]
    # Tau DEN bay LT754 -> cham banh het `t_cham`; qua nguong truoc do `dt_thr`
    t_cham = cal["t_cham_banh_s"]
    dt_thr = cal["cu_ly_ngang_toi_nguong_m"] / (cal["gs_cham_banh_kt"] * 0.514444)

    # DEP1 roi ben luc 0; ARR1 tha sao cho qua nguong NGAY SAU khi DEP1 toi B1
    t_dep0 = 0.0
    t_arr0 = max(0.0, t_dep0 + T_ra + LE_LINEUP_S - (t_cham - dt_thr))

    L, A = [], None
    A = L.append
    A("# @meta-start")
    A(f"# @title: VVLT 2 cap — ha 23R tu LT754 / cat 23L (ConOps V4, TX08)")
    A("# @tags: VVLT, 23R-23L, LT754, TX08, 2cap, MOVE-thich-ung")
    A(f"# @desc: 2 cap cat/ha phu thuoc tai Long Thanh. ARR tha tai LT754 "
      f"(10,50 NM truoc nguong 23R), gian cach {GIAN_CACH_S:.0f} s. DK1 lineup sau khi "
      f"ARR qua nguong; DK2 chay da sau khi duoi ARR thoat ly 23R +{TRE_CHAY_DA_S:.0f} s; "
      f"DK3 cat ngang 23L qua A2->B10 sau khi DEP vuot DER; DK4 bien mat sau "
      f"{CHO_TAI_BEN_S:.0f} s tai ben. MOVE thich ung.")
    A("# @meta-end")
    A("00:00:00.00>DTMULT 1")
    A("00:00:00.00>CDMETHOD STATEBASED")
    A("00:00:00.00>RESO OFF")

    plan = {"ten": TEN, "gian_cach_s": GIAN_CACH_S, "cao_do_ft": cao_ft,
            "t_cham_banh_tu_LT754_s": t_cham, "cap": []}

    t_23L_sach_truoc = None          # DK5: moc tau DEN cap truoc roi han 23L
    for k, x in enumerate(lich):
        t_dep = t_dep0 + k * GIAN_CACH_S
        t_arr = t_arr0 + k * GIAN_CACH_S
        dep, arr = x["dep"], x["arr"]
        p0 = nut(net, x["c_dep"][0], stands)
        # Huong mui luc CRE = huong DI CHUYEN cua doan day lui dau tien, khong
        # phai `day_lui_huong_mui` cua ben. Ly do (do duoc 23/12): mo hinh MOVE
        # keo tau DI TOI doc polyline nen huong mui luon la huong di chuyen; lay
        # `day_lui_huong_mui` (huong mui SAU khi day lui xong) lam huong CRE tao
        # ra buoc nhay 90-176 do ngay o lenh MOVE dau tien — do chinh la cu lat
        # 175,8 do do duoc o HVN1231 tai t = 0,55 s.
        hdg_day = x["m_ra"][0][3]

        # ---------- DEP: day lui + lan ra toi B1 ----------
        A(f"{G.fmt_t(t_dep)}>CRE {dep},{LOAI},{p0[0]:.7f},{p0[1]:.7f},"
          f"{hdg_day:.1f},{cao_ft},0")
        A(f"{G.fmt_t(t_dep + 0.5)}>SPD {dep} {bang['Pushback']}")
        L.extend(M.lenh_move(dep, x["m_ra"], t_dep, cao_ft, G.fmt_t))
        t_b1 = t_dep + x["T_ra"]
        L.extend(M.lenh_dung(dep, x["m_ra"][-1], t_b1 + 0.5, cao_ft, G.fmt_t))

        # ---------- ARR: bay LT754 -> cham banh ----------
        t0, lon0, lat0, alt0, spd0, _ = bay_den[0]
        hdg0 = G.brg([lon0, lat0], [bay_den[1][1], bay_den[1][2]])
        A(f"{G.fmt_t(t_arr)}>CRE {arr},{LOAI},{lat0:.7f},{lon0:.7f},"
          f"{hdg0:.1f},{alt0:.0f},{spd0 or 210:.0f}")
        for ten, lon, lat, a, s, _src in bay_den[1:]:
            nm = f"{lat:.7f},{lon:.7f}"
            if a is not None and s is not None:
                A(f"{G.fmt_t(t_arr + 1)}>ADDWPT {arr} {nm} {a:.0f} {s:.0f}")
            elif a is not None:
                A(f"{G.fmt_t(t_arr + 1)}>ADDWPT {arr} {nm} {a:.0f}")
            else:
                A(f"{G.fmt_t(t_arr + 1)}>ADDWPT {arr} {nm}")
        A(f"{G.fmt_t(t_arr + 1)}>LNAV {arr} ON")
        A(f"{G.fmt_t(t_arr + 1)}>VNAV {arr} ON")

        t_thr = t_arr + t_cham - dt_thr          # moc qua nguong 23R
        t_td = t_arr + t_cham                    # cham banh

        # ---------- DK1: DEP lineup 23L ----------
        # Nguoi dung dinh chinh 22/12 (cung quy tac da ap cho VVTS-48F va
        # TSN-2CAP-25LR hom 21/12): tau cat canh KHONG phai cho tau ha canh
        # vuot them moi duoc len duong CHC. Truoc day t_lineup ghim vao
        # t_thr + LE_LINEUP_S nen DEP toi diem cho roi DUNG IM 25 s — dung
        # hien tuong nguoi dung thay tren ban do. Chi con rang buoc vat ly:
        # len CHC ngay khi lan toi diem cho. Viec chay da van bi DK2 khoa.
        t_lineup = t_b1 + 1.0
        L.extend(M.lenh_move(dep, x["m_lineup"], t_lineup, cao_ft, G.fmt_t))
        t_tren_chc = t_lineup + x["T_lineup"]
        # Dung cho tai DUNG toa do nguoi dung chi dinh (22/12), mui 234 do =
        # truc CHC 23L. Diem nay da nam cuoi tuyen len CHC (noi o tren) nen
        # tau LAN toi chu khong nhay toi; lenh nay chi ghim mui + dung han.
        L.append(f"{G.fmt_t(t_tren_chc + 0.5)}>MOVE {dep},{DIEM_LINEUP[0]:.7f},"
                 f"{DIEM_LINEUP[1]:.7f},{cao_ft:.0f},{HDG_LINEUP:.1f},0.0")

        # ---------- ARR: chay xa + thoat ly RET2 + vao cho A2 ----------
        # Ban giao DUNG tai moc cham banh (khong phai +0,5 s): mau t = 0 cua
        # `m_roll` nam dung tai diem cham banh do duoc nen lenh MOVE dau tien
        # khong keo tau di dau ca (xem ghi chu o cho dung m_roll).
        A(f"{G.fmt_t(t_td)}>DELRTE {arr}")
        L.extend(M.lenh_move(arr, x["m_roll"], t_td, cao_ft, G.fmt_t))
        t_ret = t_td + x["T_roll"]
        L.extend(M.lenh_move(arr, x["m_vao"], t_ret, cao_ft, G.fmt_t))
        t_a2 = t_ret + x["T_vao"]
        L.extend(M.lenh_dung(arr, x["m_vao"][-1], t_a2 + 0.5, cao_ft, G.fmt_t))
        # duoi tau vuot han ranh gioi 23R: cong nua than tau o toc do RET
        t_vacated = t_ret + NUA_THAN_A359_M / (bang["RET"] * 0.514444)

        # ---------- DK2: DEP chay da ----------
        # Nguoi dung dinh chinh 22/12: moc dem 30 s tinh tu luc tau DEN
        # CHAM CANG CHINH, khong phai tu luc duoi tau thoat ly 23R (nhu dac
        # ta ban dau). Giong DK2 cua TSN-2CAP-25LR.
        t_roll_dep = max(t_td + TRE_CHAY_DA_S, t_tren_chc + 2.0)
        # DK5: va phai doi tau DEN cua CAP TRUOC roi han mat duong 23L.
        if t_23L_sach_truoc is not None:
            t_roll_dep = max(t_roll_dep, t_23L_sach_truoc + LE_CHC_SACH_S)
        A(f"{G.fmt_t(t_roll_dep)}>ADDWPT {dep} FLYOVER")
        for ten, lon, lat, a, s, _src in bay_di:
            nm = f"{lat:.7f},{lon:.7f}"
            if a is not None and s is not None:
                A(f"{G.fmt_t(t_roll_dep)}>ADDWPT {dep} {nm} {a:.0f} {s:.0f}")
            else:
                A(f"{G.fmt_t(t_roll_dep)}>ADDWPT {dep} {nm}")
        A(f"{G.fmt_t(t_roll_dep)}>ADDWPT {dep} FLYBY")
        A(f"{G.fmt_t(t_roll_dep)}>LNAV {dep} ON")
        A(f"{G.fmt_t(t_roll_dep)}>VNAV {dep} ON")
        A(f"{G.fmt_t(t_roll_dep)}>SPD {dep} {v_cat:.0f}")
        # Tra quyen cho VNAV sau khi da lan: SPD dat swvnavspd=False nen neu
        # khong phat lai, tau leo o toc do toi thieu BADA (bai hoc VVTS-48F).
        A(f"{G.fmt_t(t_roll_dep + 20.0)}>VNAV {dep} ON")
        # Moc DEP di qua DIEM CAT A2 (N_A2_23L_CROSS) — KHONG phai qua DER 23L.
        # Nguoi dung dinh chinh 22/12: tau DEN duoc lan tiep ngay sau khi tau
        # cat canh BAY CAT QUA duong A2, ma diem do cach DER toi 641 m nen lay
        # DER lam moc bat tau DEN cho lau hon can thiet.
        #
        # Tinh tu hinh hoc + tinh nang, khong dat tay:
        #   doan chay da 0 -> v_cat tren `chay_da_m` (gia toc deu)  : t = 2d/v
        #   doan con lai toi A2, da roi dat, bay o ~v_cat           : t = d/v
        d_a2 = G.haversine([DIEM_LINEUP[1], DIEM_LINEUP[0]],
                           [net["nodes"]["N_A2_23L_CROSS"]["lon"],
                            net["nodes"]["N_A2_23L_CROSS"]["lat"]])
        d_lift = float(r["lan_mat_dat"]["chay_da_m"]) if "chay_da_m" in r["lan_mat_dat"] else 2600.0
        v_mps = v_cat * 0.514444
        t_qua_a2 = (2.0 * min(d_lift, d_a2) / v_mps
                    + max(0.0, d_a2 - d_lift) / v_mps)
        t_der = t_roll_dep + t_qua_a2

        # ---------- DK3: ARR cat ngang 23L qua A2->B10 ----------
        t_cross = max(t_der + LE_CAT_NGANG_S, t_a2 + 1.0)
        L.extend(M.lenh_move(arr, x["m_cat"], t_cross, cao_ft, G.fmt_t))
        t_ben = t_cross + x["T_cat"]
        L.extend(M.lenh_dung(arr, x["m_cat"][-1], t_ben + 0.5, cao_ft, G.fmt_t))

        # Moc "23L SACH" cho cap SAU (DK5). Tinh tu hinh hoc that, khong dat
        # tay: chieu toa do tung mau cat ngang len truc 23L, tau con chiem
        # dung khi |lech ngang| <= nua be rong mat duong + nua than tau.
        nua = RONG_CHC_M / 2.0 + NUA_THAN_A359_M
        th23l = math.radians(HDG_LINEUP)
        ux, uy = math.sin(th23l), math.cos(th23l)
        lat0 = r["duong_chc"]["23L"]["nguong_lat"]
        lon0 = r["duong_chc"]["23L"]["nguong_lon"]
        cosl = math.cos(math.radians(lat0))
        t_23L_sach_truoc = None
        for s in x["m_cat"]:
            dy = (s[1] - lat0) * 111132.0
            dx = (s[2] - lon0) * 111320.0 * cosl
            doc = dx * ux + dy * uy
            ngang = abs(-dx * uy + dy * ux)
            if -nua <= doc <= 4000.0 + nua and ngang <= nua:
                t_23L_sach_truoc = t_cross + s[0]

        # ---------- DK4: bien mat sau 20 s tai ben ----------
        A(f"{G.fmt_t(t_ben + 0.5 + CHO_TAI_BEN_S)}>DEL {arr}")

        plan["cap"].append({
            "cap": k + 1, "arr": arr, "dep": dep,
            "ben_arr": x["ben_arr"], "ben_dep": x["ben_dep"],
            "t_dep_roi_ben_s": round(t_dep, 1),
            "t_dep_toi_B1_s": round(t_b1, 1),
            "t_arr_spawn_LT754_s": round(t_arr, 1),
            "t_arr_qua_nguong_23R_s": round(t_thr, 1),
            "t_dep_lineup_23L_s": round(t_lineup, 1),
            "t_dep_tren_CHC_s": round(t_tren_chc, 1),
            "t_arr_cham_banh_s": round(t_td, 1),
            "t_arr_thoat_ly_23R_s": round(t_vacated, 1),
            "t_dep_chay_da_s": round(t_roll_dep, 1),
            "t_dep_qua_diem_cat_A2_s": round(t_der, 1),
            "t_arr_cat_ngang_s": round(t_cross, 1),
            "t_arr_roi_han_23L_s": (None if t_23L_sach_truoc is None
                                    else round(t_23L_sach_truoc, 1)),
            "le_chc_sach_s": LE_CHC_SACH_S,
            "le_chc_sach_can_xac_nhan": True,
            "le_chc_sach_ly_do": "Bien an toan giua luc tau DEN roi han mat "
                                 "duong 23L va luc tau DI chay da. SUY DIEN — "
                                 "bo du lieu khong co tri so nay, can don vi "
                                 "khai thac xac nhan.",
            "t_arr_toi_ben_s": round(t_ben, 1),
            "t_arr_bien_mat_s": round(t_ben + 0.5 + CHO_TAI_BEN_S, 1),
            "so_nut_arr": len(x["c_arr"]), "so_nut_dep": len(x["c_dep"]),
        })

    # QUAY MUI TAI CHO tai cac moc ban giao giua hai chuoi MOVE (xem
    # _bo_cua_lan.chen_quay_tai_cho). Phai lam SAU khi da co du lenh.
    quay = []
    L = BC.chen_quay_tai_cho(L, G.fmt_t, bao_cao=quay)

    # sap xep theo thoi gian (lenh trong .scn phai tang dan)
    def gio(ln):
        h, m, s = ln.split(">", 1)[0].split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    dau = [ln for ln in L if ln.startswith("#")]
    than = sorted([ln for ln in L if not ln.startswith("#")], key=gio)
    open(SCN, "w", encoding="utf-8", newline="\n").write("\n".join(dau + than) + "\n")

    so_move = sum(1 for ln in than if ">MOVE " in ln)
    plan["so_lenh"] = len(than)
    plan["so_lenh_move"] = so_move
    plan["bo_cua"] = {
        "gia_toc_ngang": gia_toc_ngang(net, bang),
        "w_toi_da_do_s": W_TOI_DA_DO_S,
        "quay_tai_cho": quay,
        "so_tuyen_da_bo_cua": len(BAO_CAO_BO_CUA),
        "dinh_qua_chat": [d for b in BAO_CAO_BO_CUA
                          for d in b["cung_bo_cua"] if d["qua_chat"]],
        "so_cung_da_chen": sum(len(b["cung_bo_cua"]) for b in BAO_CAO_BO_CUA),
        "so_dinh_lat_nguoc_da_bo": sum(len(b["dinh_lat_nguoc_da_bo"])
                                       for b in BAO_CAO_BO_CUA),
    }
    json.dump(plan, open(PLAN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"{TEN}.scn: {len(than)} lenh ({so_move} MOVE), "
          f"{os.path.getsize(SCN):,} byte")
    for c in plan["cap"]:
        print(f"  Cap {c['cap']}: {c['arr']}(ben {c['ben_arr']}) / "
              f"{c['dep']}(ben {c['ben_dep']})")
        print(f"     DEP roi ben {G.fmt_t(c['t_dep_roi_ben_s'])} -> B1 "
              f"{G.fmt_t(c['t_dep_toi_B1_s'])} -> lineup {G.fmt_t(c['t_dep_lineup_23L_s'])} "
              f"-> chay da {G.fmt_t(c['t_dep_chay_da_s'])}")
        print(f"     ARR tha {G.fmt_t(c['t_arr_spawn_LT754_s'])} -> nguong "
              f"{G.fmt_t(c['t_arr_qua_nguong_23R_s'])} -> cham "
              f"{G.fmt_t(c['t_arr_cham_banh_s'])} -> cat ngang "
              f"{G.fmt_t(c['t_arr_cat_ngang_s'])} -> ben "
              f"{G.fmt_t(c['t_arr_toi_ben_s'])} -> DEL "
              f"{G.fmt_t(c['t_arr_bien_mat_s'])}")


if __name__ == "__main__":
    main()
