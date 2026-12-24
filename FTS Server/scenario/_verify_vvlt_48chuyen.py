"""Kiem chung DOC LAP kich ban VVLT-48CHUYEN-LT754-23R23L (24 ha 23R / 24 cat 23L).

Buoc 5/7. Bo kiem nay TU CHAY mo phong headless (bs.init(detached)), lay mau
0,25 s va TU TINH moi so lieu tu vet bay. KHONG goi lai bat ky ham nao cua
_gen_vvlt_48chuyen_23R23L.py. Cac tep .plan.json / .calib.json / rules chi dung
lam KY VONG de doi chieu; moi dai luong deu duoc recompute tu dau tu:
  - vet bay (lat/lon/alt/gs/cas/hdg)
  - hinh hoc san bay THAT: runways.geojson, pavements.geojson,
    taxiway_centerlines.geojson, runway_centerlines.geojson, gates.geojson,
    routing_network.json (chi lay toa do nut, khong lay lich)
  - phuong thuc CONG BO: vatm_procedures_VVLT.geojson (SID/STAR/IAP)

=====================  CAC BAY DO LUONG DA XU LY  =====================
(1) "BUOC NHAY VI TRI" khong duoc do bang quang duong giua hai mau. Tau cham
    banh o 146 kt = 75 m/s nen o nhip 1 Hz, 75 m moi giay la CHUYEN DONG THAT.
    Phai do phan VUOT so voi quang duong ky vong theo toc do: thuc - gs*dt.
    (Do sai -> bao 75,4 m; do dung -> 4,6 m o kich ban 2 cap.)

(2) MOC XOA 20 s khong do duoc o nhip 1 Hz (sai so +-1 s nuot mat dung sai
    +-0,5 s). Phai lay mau <= 0,25 s. (Do sai -> 19,0 s; do dung -> 19,9 s.)

(3) PHAN CACH MAT DAT phai loc tau "dang o mat dat" bang alt <= 1 ft, KHONG
    phai alt <= 200 ft nhu khuon mau 2 cap. Pha mat dat cua kich ban nay ghim
    dung 0 ft, nen nguong 200 ft keo ca tau DANG CAT CANH vao phep do: do lan
    dau bat KAL470 (B77W, dang leo qua 172 ft tren truc 23L) "vi pham phan
    cach 1,6 m" voi HVN123 dang DUNG CHO tai N_A2_HOLD_N ben duoi. Hai tau o
    hai cao do khac nhau, khong he co xung dot mat dat.

(4) DK5 / chiem dung 23L: phai rang buoc tau dang tang toc CHINH TREN 23L.
    Thieu dieu kien nay thi phep do bat ca tau HA CANH dang chay xa tren 23R.

(5) BAY MOI PHAT HIEN O BO 48 CHUYEN — CONG 10 NM cua quy dinh 3.10.2 phai do
    TREN DOAN TIEP CAN CHOT, tuc chi xet mau SAU thoi diem qua LT754. Ly do:
    cu ly duong thang toi nguong 23R KHONG don dieu doc theo lo trinh cua ba
    transition AKVUK/DUKEK. Vi du NIXIV 9P: LT482 cach nguong 13,1 NM, diem
    trung gian ke tiep chi con 9,2 NM, roi LT760 lai vong ra 11,7 NM, sau do
    LT754 10,5 NM moi vao chot. Lay "mau gan cong 10 NM nhat" tren TOAN vet se
    bat trung diem 9,2 NM o doan hanh trinh — noi tau con bay 204-242 kt — va
    bao 7/24 chuyen VI PHAM mot cach oan. Do dung (sau LT754): ca 24 chuyen
    deu 165-170 kt, nam tron trong dai 160-180 kt.

(6) GIAN CACH TAI LT754 phai lay "thoi diem cu ly toi LT754 CUC TIEU", khong
    phai "thoi diem bay xuyen tam LT754". Cac chuyen qua transition AKVUK/
    DUKEK re gan 90 do tai LT754 nen fly-by CAT GOC, chi di cach tam fix
    860-980 m. Doi bay xuyen tam se bao 8/24 chuyen khong qua fix.

(7) DK1 KHONG do duoc bang "thoi diem tam tau vao mat duong CHC tru thoi diem
    toi diem cho". Diem cho N_B1_HOLD cach loi vao 23L 90 m, tau lan 9-12 kt
    nen RIENG quang duong vat ly da ngon 12-20 s; do kieu ay bao 24/24 cap
    "lineup cham 20,3-20,8 s" trong khi tau khong he dung cho.
    >> VA TIEU CHI DWELL <= 3 s CUNG SAI — da go bo 23/12. Do dwell tai diem
    cho roi doi hoi no gan 0 tuc la ep tau phai lineup NGAY khi lan toi, ma
    dinh chinh cua nguoi dung 22/12 chi bac bo mot rang buoc ("khong phai cho
    tau HA CANH vuot them 23R"), KHONG he yeu cau lineup tuc thi. Hau qua cua
    tieu chi cu: tau DI nao toi diem cho som (vd chuyen dau, day lui tai t = 0
    theo yeu cau 23/12) buoc phai DUNG TREN MAT 23L suot 559 s. Tieu chi dung
    phai do (i) moc roi diem cho co gan vao SLOT CHAY DA khong va co doc lap
    voi moc tau den vuot them 23R khong, (ii) thoi gian chiem dung mat 23L.
    Xem DK1_TAN_MAN_S / DK1_TREN_23L_TOI_DA_S.

(8) BAM PHUONG THUC (muc 13) phai bo qua cac fix NAM NGOAI DOAN DA BAY, ca
    hai dau: (a) HVN307 duoc THA NGAY TAI LT754 (thiet ke: chuyen mo dau luong
    T_base) nen khong he bay AGSIS va TEGAR; (b) 5 chuyen DI cuoi con dang leo
    tren SID luc t=T_END nen chua toi fix cuoi. Chi tinh VI PHAM khi mot fix
    bi bo qua MA ca fix truoc lan fix sau deu da bay qua.

(9) KHONG LAN CAT DAO CO (muc 14) khong ket luan duoc chi bang lop da giac
    pavements.geojson: lop nay THIEU toan bo bai lan san do (TXL D24-D29) va
    san bao duong. Bang chung: 5/28 BEN CONG BO (133, 1H-4H) cung nam ngoai
    da giac. Do thuan da giac bao 21,4 % mau mat dat "ngoai mat duong", xa
    canh toi 119 m — toan bo nam tai cac nut TXL D24-D29 cua routing_network.
    Nen phep do chinh thuc la HOP: trong da giac HOAC trong hanh lang tim
    duong lan/taxilane cong bo (<= 45 m, cung nguong voi muc 9).

Chay: .venv/Scripts/python.exe "FTS Server/scenario/_verify_vvlt_48chuyen.py" [--reuse]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(FTS, ".."))
VVLT = os.path.join(FTS, "data", "aerodrome_layout", "datasets", "vietnam_kml_layout",
                    "normalized", "airports", "VVLT")
PROC = os.path.join(ROOT, "WebATM", "static", "data", "vatm_kmz",
                    "procedures_by_airport", "vatm_procedures_VVLT.geojson")
TEN = "VVLT-48CHUYEN-LT754-23R23L"
SCN_IC = f"Kich_ban_TSN-LT_NEW/{TEN}"

T_END = 5260.0            # lenh cuoi cua .scn o 5170,7 s
DT_MAU = 0.25             # bay (2)
NGUONG_NHAY_M = 15.0
NGUONG_TUT_FT = 50.0
PHAN_CACH_THEM_M = 30.0
CHO_BEN_S = 20.0
DUNG_SAI_BEN_S = 0.5
GIAN_CACH_S = 150.0
DUNG_SAI_GIAN_CACH_S = 2.0
LECH_TIM_M = 45.0
# DK1 — TIEU CHI DA DOI 23/12. Ban dau chan dwell tai HP CAT I B1 <= 3,0 s,
# tuc ep tau DI phai lineup NGAY khi lan toi diem cho. Tieu chi do SAI: dinh
# chinh cua nguoi dung ngay 22/12 la "tau cat canh KHONG phai cho tau HA CANH
# vuot them 23R moi duoc len duong CHC" — do la bac bo MOT RANG BUOC, khong
# phai ap dat "luon lineup ngay lap tuc". Tau cho tai diem cho vi CHUA TOI
# LUOT cat canh la dung thuc te khai thac; chinh tieu chi cu lai ep tau phai
# DUNG TREN MAT 23L suot thoi gian cho (do duoc 559 s voi chuyen dau).
# Tieu chi moi, do doc lap tu vet:
#   (i)  moc tau DI ROI DIEM CHO phai gan vao SLOT CHAY DA — lech so voi
#        t_chay_da gan nhu hang so (<= DK1_TAN_MAN_S) — VA KHONG gan vao moc
#        tau den vuot them 23R: phai co >= 1 cap roi diem cho TRUOC moc do.
#   (ii) thoi gian tau DI dung TREN MAT DUONG 23L truoc khi chay da <= 60 s.
DK1_TAN_MAN_S = 2.0
DK1_TREN_23L_TOI_DA_S = 60.0
DK2_TRE_S = 30.0
GOC_RE_TOI_DA_DO = 120.0  # nguong nghiem thu cua GHI_CHU_VVLT_RE_VAO_BEN.md
# Muc 19 (them 23/12): tran TOC DO DOI HUONG khi lan. 10 do/s la nguong nghiem
# thu do nguoi dung dat. De doi chieu: cung bo cua CO THAT cua VVLT (End-Around
# TWY, ban kinh tim duong 60,0-60,8 m do tu routing_network.json) o gioi han toc
# do cong bo 15 kt cho w = v/R = 7,3 do/s — tuc chinh ho so thiet ke cua san bay
# chap nhan 7,3 do/s cho mot cu re 90 do tren duong lan. Bo sinh dat muc tieu
# 7,5 do/s (_bo_cua_lan.W_TOI_DA_DO_S) nen 10 do/s con ~25 % du tru cho sai so
# lam tron khi lay mau.
TOC_GOC_TOI_DA_DO_S = 10.0
# Mot BUOC TICH PHAN cua engine (settings.cfg: `simdt = 0.05`). Can cho phep do
# doi chieu huong o muc 19: `Simulation.step()` goi `simstack.process()` TRUOC
# `simtime.step()` (bluesky/simulation/simulation.py), nen mau ghi lai sau mot
# buoc tai simt = t_s chi phan anh cac lenh co moc gio <= t_s - simdt. Xem
# docstring `toc_do_doi_huong`.
DT_ENGINE_S = 0.05
CUA_SO_HUONG_M = 8.0      # cua so dich chuyen de suy huong di (muc 18)
R_BEN_M = 25.0            # ban kinh coi la "dang do tai ben"
R_HANG_CHO_M = 400.0      # ban kinh dem hang cho
TOL_WP_NM = 2.0           # dung sai bam waypoint cong bo (fly-by, xem muc 13)
TOL_WP_NGUONG_NM = 0.15   # rieng fix nguong duong CHC (RW23R / RW23L)

KQ: list[tuple[str, bool, str]] = []
LAT0 = 10.78
COSL = math.cos(math.radians(LAT0))
MY = 111132.0
MX = 111320.0 * COSL


def kq(ten: str, dat: bool, ct: str) -> None:
    KQ.append((ten, dat, ct))
    print(f"[{'DAT' if dat else 'KHONG DAT':9s}] {ten}: {ct}")


def xy(lat, lon):
    return ((np.asarray(lon) - 107.0) * MX, (np.asarray(lat) - LAT0) * MY)


def kc_m(a, b):
    return math.hypot((b[1] - a[1]) * MX, (b[0] - a[0]) * MY)


def gio(s: str) -> float:
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def phan_cach_mat_dat(id_tim_a: str, id_tim_b: str, doc_m: float, ngang_m: float) -> str:
    """Phan loai mot cap tau cung o mat dat: 'NOI_DUOI' hay 'GAP_NGANG'.

    VI SAO PHAI TACH LAM HAI LUAT (23/12/2026)
    ------------------------------------------
    Muc 5 ban dau ap MOT luat cho moi cap: tam-tam >= chieu dai than lon hon
    trong cap + 30 m. Luat ay la luat NOI DUOI: no lay tu quy tac cua plugin
    tranh va cham mat dat (`bluesky/plugins/surfacetaxi.py`, muc 4.2 cua
    HUONG_DAN_TAO_KICH_BAN.md — "nua chieu dai hai tau + 20 m", kem quy tac uu
    tien "tau con quang duong toi dich ngan hon duoc di truoc"). Ca cong thuc
    lan quy tac uu tien deu chi co nghia khi hai tau DI TREN CUNG MOT TUYEN:
    no do khoang cach DOC TRUC giua mui tau sau va duoi tau truoc.

    Ap nguyen luat do cho hai tau DI NGUOC CHIEU TREN HAI DUONG LAN SONG SONG
    la ap sai mien. So lieu do duoc tren VVLT-48CHUYEN (cap HVN123/VFC8093,
    t=1767,75 s):
      * HVN123 bam canh `E_TXL_D26_IN2` (vai tro ARR_23R), lech tim 0,01 m;
        VFC8093 bam canh `E_TXL_D27_OUT1` (vai tro DEP_23L), lech tim 0,02 m
        (routing_network.json cua VVLT). Tuc CA HAI deu bam DUNG tim duong cua
        minh — khong tau nao di sai cho.
      * Cu ly tam-tam 73,3 m DUNG BANG cu ly thiet ke giua hai tim duong do.
        Khi ca hai bam tim thi theo DINH NGHIA da dat chuan thiet ke cua san
        bay; khong lich bay nao thay doi duoc tri nay.
      * [D26, D27] la MOT TRONG TAM CAP DUONG LAN SONG SONG CONG BO:
        operating_rules.json > `cap_duong_lan_codeF` (nguon: AIP SUP 61/26 muc
        2.20, CAAV phe duyet 12 NOV 2026) liet ke D16/D17 ... D26/D27 ...
        D30/D31, va luat cong bo la "Code F tren mot duong trong cap -> cam
        khai thac dong thoi duong con lai". Tuc van ban cong bo CHO PHEP khai
        thac dong thoi hai duong trong cap khi KHONG co tau Code F.
      * Ho dau canh THAT cua cap nay: 73,3 - (35,8 + 27,05)/2 = 41,9 m.
      * Ba cu ly tam-tam nho nhat cua CA kich ban la 72,9 / 73,3 / 73,6 m va
        deu la cung mot hien tuong gap ngang nay. Dat hay khong vi the chi phu
        thuoc LOAI TAU NAO TINH CO gap nhau o do: A320 (than 37,57 m) -> yeu
        cau 67,6 m, dat; A321 (than 44,51 m) -> yeu cau 74,5 m, thieu 1,2 m.
        Truoc khi them cung bo cua muc nay "dat" voi du +5,48 m, nhung cuc tieu
        khi ay cung la 73,0 m — tuc cung nam dung tren san cau truc ay, chi
        khac la cap gap nhau tinh co la hai A320. Mot tieu chi ma ket qua do
        bang may thi khong do duoc dieu gi.

    TIEU CHI PHAN LOAI — DO TU VET, KHONG DOAN
    ------------------------------------------
    Chieu vi tri hai tau len TIM DUONG MA MOI TAU DANG BAM (tim gan nhat trong
    taxiway_centerlines.geojson + runway_centerlines.geojson), roi tach vector
    noi hai tau thanh hai thanh phan theo tiep tuyen tim duong cua tau A:
      * `doc_m`   = |thanh phan DOC TRUC|  (noi duoi thi lon)
      * `ngang_m` = |thanh phan NGANG truc| (gap ngang thi lon)
    Ket luan 'GAP_NGANG' khi VA CHI KHI ca hai dieu kien:
      (1) hai tau bam HAI POLYLINE TIM KHAC NHAU (`id_tim_a != id_tim_b`), va
      (2) `ngang_m >= doc_m` — tuc cap tach nhau chu yeu theo phuong NGANG
          (gap abeam), khong phai theo phuong doc.
    Moi truong hop con lai — ke ca hai tau o hai polyline khac nhau nhung tach
    nhau chu yeu theo phuong DOC (vi du hai doan noi tiep cua cung mot tuyen) —
    deu tra 've NOI_DUOI va GIU NGUYEN luat chat. Nguong duy nhat o day la phep
    so `ngang >= doc`, khong co tri so tu dat.

    LUAT AP CHO TUNG TINH HUONG
    ---------------------------
    * NOI_DUOI  : tam-tam >= max(chieu dai than) + 30 m. GIU NGUYEN, KHONG NOI.
    * GAP_NGANG : cham theo nhung gi CO VAN BAN —
        (i)  moi tau phai bam tim duong cua minh, lech <= `LECH_TIM_M` (45 m,
             chinh nguong cua muc 9); khi ca hai bam tim thi cu ly tam-tam bang
             dung cu ly thiet ke giua hai tim duong;
        (ii) khoa Code F cua cap duong lan song song (`cap_duong_lan_codeF`,
             AIP SUP 61/26 muc 2.20): co tau Code F thi cam khai thac dong thoi.
             Ap CHAT HON van ban mot bac: bat ky cap gap ngang nao co tau Code F
             deu tinh vi pham, khong can tra xem cap duong co duoc liet ke
             khong — vi ten duong trong KML KHONG dang tin (ca hai nhanh o day
             deu mang nhan "TXL D25" trong taxiway_centerlines.geojson trong
             khi routing_network.json ghi D26/D27), nen khong duoc phan loai
             theo TEN.
      Khoang ho dau canh thi CHI BAO SO LIEU, khong cham DAT/KHONG DAT: da tim
      toan repo va KHONG CO nguong ho dau canh toi thieu trich tu van ban nao
      (operating_rules.json chi co khoa Code F va cu ly vach LVP; routing_*.json
      chi co `Requires_TWR_Clearance`; khong ton tai
      VVLT_FTS_Ground_Routing_Rules_v2.json). Day dung la cach du an DA chon
      cho tinh huong y het tren VVDN: `vvdn_35l_2cap_rules.json` ghi "Chua co
      nguong khoang ho dau canh toi thieu trich tu van ban (Annex 14 / MANOP /
      quy dinh khai thac san). Kiem chung chi BAO SO LIEU ... chu khong cham
      DAT/KHONG DAT cho truong hop nay", va muc B11 cua
      BaoCao_KiemChung_VVDN_35L_2Cap_DRoute.md bao 26,3 m theo dung tinh than
      do. Khi co nguong trich duoc tu van ban, them vao ho so luat va chuyen
      phan nay thanh muc cham diem.
    """
    return "GAP_NGANG" if (id_tim_a != id_tim_b and ngang_m >= doc_m) else "NOI_DUOI"


def toc_do_doi_huong(than, mau, nguong=None):
    """(w_max, vi_pham, so_buoc, lech_hdg_max, so_buoc_doi_huong, top, so_doi_chieu).

    BAY DO LUONG — ba cach do SAI da thu va loai (23/12/2026):

    (1) Lay `traf.hdg` cua HAI BUOC ENGINE lien tiep roi chia cho 0,05 s.
        `traf.move()` dat `hdg` VA `ap.trk` TUC THOI (traffic.py 545-547) nen
        huong la ham BAC THANG: moi buoc doi huong deu "xay ra" trong dung mot
        buoc tich phan. Phep chia ay cho 1.800-3.600 do/s voi BAT KY kich ban
        MOVE nao — cung ho voi cach do sai lam ra "1.021 kt" cho mot tau dich
        6,2 m/s (muc 4.4 cua HUONG_DAN_TAO_KICH_BAN.md).

    (2) Suy huong tu DICH CHUYEN tren cua so 8 m (nhu muc 18) roi chia cho thoi
        gian di het cua so. Cua so 8 m NGAN HON khoang cach hai lenh MOVE o toc
        do thap: tren cung loi ra RET, hai lenh cach nhau 1,5 s / 6,5 m va doi
        huong 3,1 do (= 2,1 do/s), nhung cua so 8 m om GON ca buoc gay do trong
        0,5 s -> bao 11,15 do/s. Da do duoc dung tren HVN1232 cua VVLT-2CAP.

    (3) Doi chieu huong cua MAU DAU TIEN sau moi lenh (bang `vet[j][0] > t`).
        Day la bay DA LAM MUC 19 BAO SAI ngay 23/12: bao "engine lech 8,00 do so
        voi huong duoc lenh" tren mot kich ban ma engine bam huong CHINH XAC.
        `Simulation.step()` (bluesky/simulation/simulation.py) goi
        `simstack.process()` TRUOC `simtime.step()`, nen trong mot buoc, stack
        duoc xu ly khi `simt` VAN CON gia tri cua buoc truoc; mau ghi lai sau
        buoc do o `simt = t_s` chi phan anh cac lenh co moc gio <= t_s - simdt.
        Mau nam trong khoang (t, t + simdt) vi the con mang huong cua lenh
        TRUOC DO, va phep so cho ra dung MOT BUOC DOI HUONG — trung khit voi
        `w_max`, nen rat de tuong la loi kich ban.

        So lieu chung minh (VVLT-48CHUYEN, 10.446 phep so): toan bo 696 truong
        hop lech deu roi vao khoang cach mau-lenh 0,02 / 0,03 / 0,04 s, KHONG co
        truong hop nao o 0,05 s tro len (9.490 phep so, lech 0,00). Trong ca 696
        ca: mau khop huong cua LENH TRUOC DO trong 0,05 do (696/696) va mau KE
        TIEP khop dung huong duoc lenh (696/696). VVLT-2CAP cung ham do nay bao
        0,00 chi vi moc gio cac lenh MOVE cua no roi vao pha khac: khoang cach
        mau-lenh chi co 0,09 s va 0,25 s, khong bao gio duoi mot buoc engine.

    Cach do DUNG: huong tau bang dung huong DUOC LENH va giu nguyen den lenh
    sau, nen toc do doi huong = buoc doi huong giua hai LENH lien tiep chia cho
    khoang cach gio giua chung. Doc truc tiep tu than .scn (la SAN PHAM, khong
    phai ham cua bo sinh — y nhu muc 6 va 8 dang lam), roi DOI CHIEU VOI VET MO
    PHONG de chung minh engine that su bam huong do: lay mau dau tien CACH LENH
    IT NHAT MOT BUOC TICH PHAN (`DT_ENGINE_S`) va so `traf.hdg` voi tri duoc
    lenh. Mau hop le voi lenh N khi `t_N + simdt <= t_mau < t_(N+1) + simdt`;
    ngoai khoang do thi mau mang huong cua lenh khac. Lech > 2 do tinh la VI
    PHAM. Tra kem `so_doi_chieu` de phep doi chieu nay khong bao gio "dat" mot
    cach rong tuech (0 phep so cung cho lech 0,00).

    `CRE` duoc tinh la lenh dau cua chuoi CHI KHI toc do tao bang 0 (tau dung
    tai ben) — voi tau DEN, `CRE` o tren khong cach lenh MOVE dau hang tram giay.
    """
    nguong = TOC_GOC_TOI_DA_DO_S if nguong is None else nguong
    lenh: dict[str, list[tuple[float, float]]] = {}
    for ln in than:
        t = gio(ln.split(">", 1)[0])
        if ">MOVE " in ln:
            arg = ln.split(">MOVE ", 1)[1].split(",")
            if len(arg) >= 6:
                lenh.setdefault(arg[0], []).append((t, float(arg[4])))
        elif ">CRE " in ln:
            arg = ln.split(">CRE ", 1)[1].split(",")
            if len(arg) >= 7 and float(arg[6]) == 0.0:
                lenh.setdefault(arg[0], []).append((t, float(arg[4])))
    w, vp, n_doi, lech_max, n_dc = [], [], 0, 0.0, 0
    for a, v in lenh.items():
        v.sort()
        for i in range(1, len(v)):
            dt = v[i][0] - v[i - 1][0]
            if dt <= 1e-9:
                continue
            dh_ = abs((v[i][1] - v[i - 1][1] + 180.0) % 360.0 - 180.0)
            if dh_ > 0.05:
                n_doi += 1
            x = (dh_ / dt, a, v[i][0], round(dh_, 2), round(dt, 2))
            w.append(x)
            if x[0] > nguong:
                vp.append(x)
        vet = sorted(mau.get(a, []))
        if not vet or len(vet[0]) < 7:
            continue
        j = 0
        for i, (t, h) in enumerate(v):
            t_sau = v[i + 1][0] if i + 1 < len(v) else float("inf")
            # Mau hop le voi lenh N: t_N + simdt <= t_mau < t_(N+1) + simdt.
            # Bo qua mau nam trong vong MOT buoc tich phan sau lenh — luc do
            # stack chua xu ly lenh nen mau con mang huong cua lenh truoc (bay
            # do luong (3) o docstring).
            while j < len(vet) and vet[j][0] < t + DT_ENGINE_S - 1e-6:
                j += 1
            if j >= len(vet) or vet[j][0] >= t_sau + DT_ENGINE_S - 1e-6:
                continue              # co lenh khac chen vao truoc mau hop le
            lech_max = max(lech_max, abs((vet[j][6] - h + 180.0) % 360.0 - 180.0))
            n_dc += 1
    w.sort(reverse=True)
    vp.sort(reverse=True)
    if lech_max > 2.0:
        vp.append((lech_max, "LECH-HDG-ENGINE", 0.0, 0.0, 0.0))
    return ((w[0][0] if w else 0.0), vp, len(w), lech_max, n_doi, w[:10], n_dc)


# --------------------------------------------------------------- mo phong
def chay_sim(track: str) -> None:
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        f"bs.stack.stack('IC {SCN_IC}')\n"
        "bs.sim.op()\n"
        "mau, nl = {}, 0.0\n"
        f"while bs.sim.simt < {T_END}:\n"
        "    bs.sim.step()\n"
        "    t = float(bs.sim.simt)\n"
        "    if t >= nl:\n"
        f"        nl += {DT_MAU}\n"
        "        for i, a in enumerate(bs.traf.id):\n"
        "            mau.setdefault(a, []).append((round(t,2),\n"
        "                round(float(bs.traf.lat[i]),7), round(float(bs.traf.lon[i]),7),\n"
        "                round(float(bs.traf.alt[i])*3.280839895,1),\n"
        "                round(float(bs.traf.gs[i])/0.514444,2),\n"
        "                round(float(bs.traf.cas[i])/0.514444,2),\n"
        "                round(float(bs.traf.hdg[i]),1)))\n"
        "json.dump(mau, open(os.environ['TRACK'], 'w'))\n"
    )
    env = {**os.environ, "FTS_DIR": FTS, "TRACK": track,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=FTS, env=env,
                       capture_output=True, text=True, timeout=5400,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-1500:])
        sys.exit(1)


# --------------------------------------------------- hinh hoc duong CHC
class Runway:
    def __init__(self, thr, brg, dai=4000.0, rong=45.0):
        self.thr = thr
        self.ux = math.sin(math.radians(brg))
        self.uy = math.cos(math.radians(brg))
        self.dai = dai
        self.nua = rong / 2.0

    def chieu(self, lat, lon):
        """Tra (s doc tim tu nguong, |lech ngang|) theo met."""
        dy = (np.asarray(lat) - self.thr[0]) * MY
        dx = (np.asarray(lon) - self.thr[1]) * MX
        return dx * self.ux + dy * self.uy, np.abs(-dx * self.uy + dy * self.ux)

    def tren(self, lat, lon, nua_than=0.0):
        s, e = self.chieu(lat, lon)
        return (s >= -nua_than) & (s <= self.dai + nua_than) & (e <= self.nua + nua_than)


# ------------------------------------------------ phuong thuc cong bo
def nap_phuong_thuc():
    g = json.load(open(PROC, encoding="utf-8"))

    def pts(gm):
        c = gm["coordinates"]
        while isinstance(c[0][0], list):
            c = [p for sub in c for p in sub]
            break
        return c

    legs = []
    for f in g["features"]:
        p = f["properties"]
        c = pts(f["geometry"])
        legs.append({
            "type": p["procedure_type"], "name": p["procedure_name"],
            "serial": p.get("serial", "999"), "seg": p.get("segment") or "",
            "end_fix": p.get("end_fix"),
            "dau": (c[0][1], c[0][0]), "cuoi": (c[-1][1], c[-1][0]),
        })
    return legs


def fix_star(legs, ten):
    ls = sorted([x for x in legs if x["type"] == "STAR" and x["name"] == ten],
                key=lambda x: x["serial"])
    if not ls:
        return []
    out = [("IN", ls[0]["dau"])]
    for x in ls:
        out.append((x["end_fix"], x["cuoi"]))
    return out


def fix_iap(legs, iap, trans):
    ls = [x for x in legs if x["type"] == "IAP" and x["name"] == iap]
    tr = sorted([x for x in ls if trans in x["seg"]], key=lambda x: x["serial"])
    fa = sorted([x for x in ls if "Final approach" in x["seg"]], key=lambda x: x["serial"])
    return [(x["end_fix"], x["cuoi"]) for x in tr] + [(x["end_fix"], x["cuoi"]) for x in fa]


def fix_sid(legs, ten, rwy="RWY 23L"):
    ls = [x for x in legs if x["type"] == "SID" and x["name"] == ten]
    dau = sorted([x for x in ls if rwy in x["seg"]], key=lambda x: x["serial"])
    con = sorted([x for x in ls if rwy not in x["seg"]], key=lambda x: x["serial"])
    return [(x["end_fix"], x["cuoi"]) for x in dau + con]


def gop(seq):
    out = []
    for ten, p in seq:
        if out and kc_m(out[-1][1], p) < 1.0:
            continue
        out.append((ten, p))
    return out


# ============================================================== MAIN
def main() -> None:                                        # noqa: C901, PLR0912, PLR0915
    track = os.path.join(tempfile.gettempdir(), f"{TEN}.track.json")
    if "--reuse" not in sys.argv or not os.path.exists(track):
        print(f"Chay mo phong doc lap toi {T_END:.0f} s (lay mau {DT_MAU} s)...")
        chay_sim(track)
    mau = json.load(open(track, encoding="utf-8"))
    plan = json.load(open(os.path.join(HERE, f"{TEN}.plan.json"), encoding="utf-8"))
    rules = json.load(open(os.path.join(HERE, "vvlt_48chuyen_rules.json"), encoding="utf-8"))
    scn = open(os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn"),
               encoding="utf-8").read().splitlines()
    than = [ln for ln in scn if not ln.startswith("#") and ln.strip()]

    caps = plan["cap"]
    arrs = [c["arr"] for c in caps]
    deps = [c["dep"] for c in caps]
    loai = {c["arr"]: c["loai_arr"] for c in caps} | {c["dep"]: c["loai_dep"] for c in caps}
    DAI = {k: v["chieu_dai_than_m"] for k, v in rules["loai_tau_bay"]["bang"].items()}
    # Sai canh + ma chu cai ICAO: doc tu HO SO LUAT (`nguon_sai_canh` =
    # ICAO_DIMENSIONS trong frontend/src/data/aircraftDimensions.ts, sinh tu
    # openap.prop.aircraft; rieng AT76 lay tu tai lieu nha san xuat ATR qua
    # vvdn_35l_60min_4p3phut_rules.json). Ma chu cai SUY TU SAI CANH theo dai
    # ICAO Annex 14 Vol I Bang 1-1 — chinh ho so luat da ghi nhan day la suy
    # dien (`ma_icao_ly_do_suy_dien`), dung de ap khoa Code F cua cap duong lan
    # song song (operating_rules.json > cap_duong_lan_codeF).
    SAI_CANH = {k: v["sai_canh_m"] for k, v in rules["loai_tau_bay"]["bang"].items()}
    MA_ICAO = {k: v["ma_icao_suy_tu_sai_canh"]
               for k, v in rules["loai_tau_bay"]["bang"].items()}
    LT754 = (rules["fix_hoi_tu"]["lat"], rules["fix_hoi_tu"]["lon"])
    r23R = Runway((rules["duong_chc"]["23R"]["nguong_lat"],
                   rules["duong_chc"]["23R"]["nguong_lon"]), rules["duong_chc"]["23R"]["true_brg"])
    r23L = Runway((rules["duong_chc"]["23L"]["nguong_lat"],
                   rules["duong_chc"]["23L"]["nguong_lon"]), rules["duong_chc"]["23L"]["true_brg"])
    nut = {k: (v["lat"], v["lon"]) for k, v in json.load(
        open(os.path.join(VVLT, "routing_network.json"), encoding="utf-8"))["nodes"].items()}
    gates = {f["properties"]["Stand_ID"]: (f["geometry"]["coordinates"][1],
                                           f["geometry"]["coordinates"][0])
             for f in json.load(open(os.path.join(VVLT, "gates.geojson"),
                                     encoding="utf-8"))["features"]}

    # ma tran vet dung chung (numpy) --------------------------------------
    A = {a: np.asarray(v, dtype=float) for a, v in mau.items()}   # [t,lat,lon,alt,gs,cas,hdg]

    # ------------------------------------------------------------- [1]
    thieu = [a for a in arrs + deps if a not in A]
    kq("1. Du 48 tau bay xuat hien", not thieu and len(A) == 48,
       f"{len(A)}/48 tau co vet ({len(arrs)} ARR + {len(deps)} DEP)"
       + (f"; thieu {thieu}" if thieu else ""))

    # ------------------------------------------------------------- [2]
    # Bay (6): moc LT754 = thoi diem CU LY TOI LT754 CUC TIEU.
    t754, d754 = {}, {}
    for a in arrs:
        v = A[a]
        d = np.hypot((v[:, 2] - LT754[1]) * MX, (v[:, 1] - LT754[0]) * MY)
        i = int(np.argmin(d))
        t754[a], d754[a] = float(v[i, 0]), float(d[i])
    thu_tu = sorted(arrs, key=lambda a: t754[a])
    gc = [round(t754[thu_tu[i]] - t754[thu_tu[i - 1]], 2) for i in range(1, len(thu_tu))]
    xau = [(thu_tu[i + 1], g) for i, g in enumerate(gc) if abs(g - GIAN_CACH_S) > DUNG_SAI_GIAN_CACH_S]
    kq(f"2. Gian cach tai LT754 = {GIAN_CACH_S:.0f} s (+-{DUNG_SAI_GIAN_CACH_S:.1f} s)", not xau,
       f"24/24 ARR; gian cach {min(gc):.2f}-{max(gc):.2f} s, sai so lon nhat "
       f"{max(abs(g - GIAN_CACH_S) for g in gc):.2f} s; cu ly cuc tieu toi tam LT754 "
       f"{min(d754.values()):.1f}-{max(d754.values()):.1f} m (fly-by cat goc)"
       + (f"; VI PHAM {xau}" if xau else ""))

    # ------------------------------------------------------------- [3]
    # Bay (1): do phan VUOT so voi gs*dt.
    nhay = []
    for a, v in A.items():
        dt = v[1:, 0] - v[:-1, 0]
        ok = (dt > 0) & (dt <= 1.0)
        thuc = np.hypot((v[1:, 2] - v[:-1, 2]) * MX, (v[1:, 1] - v[:-1, 1]) * MY)
        ky = np.maximum(v[1:, 4], v[:-1, 4]) * 0.514444 * dt
        du = np.where(ok, thuc - ky, 0.0)
        i = int(np.argmax(du))
        nhay.append((float(du[i]), a, float(v[i + 1, 0]), float(v[i + 1, 3])))
    nhay.sort(reverse=True)
    vp3 = [x for x in nhay if x[0] > NGUONG_NHAY_M]
    kq(f"3. Khong nhay vi tri > {NGUONG_NHAY_M:.0f} m (do phan VUOT ky vong)", not vp3,
       f"lon nhat {nhay[0][0]:.2f} m ({nhay[0][1]} t={nhay[0][2]:.2f}s); "
       f"{len(vp3)}/48 tau vuot nguong"
       + (f"; 5 lon nhat {[(x[1], round(x[0], 1)) for x in nhay[:5]]}" if vp3 else ""))

    # ------------------------------------------------------------- [4]
    tut = []
    for a, v in A.items():
        dt = v[1:, 0] - v[:-1, 0]
        d = np.where(dt <= 1.0, v[:-1, 3] - v[1:, 3], 0.0)
        i = int(np.argmax(d))
        tut.append((float(d[i]), a, float(v[i + 1, 0])))
    tut.sort(reverse=True)
    vp4 = [x for x in tut if x[0] > NGUONG_TUT_FT]
    kq(f"4. Khong tut cao do dot ngot (<= {NGUONG_TUT_FT:.0f} ft moi buoc)", not vp4,
       f"buoc tut lon nhat {tut[0][0]:.1f} ft ({tut[0][1]} t={tut[0][2]:.2f}s)"
       + (f"; VI PHAM {[(x[1], round(x[0], 1)) for x in vp4[:5]]}" if vp4 else ""))

    # ---------------------------------------------- tim duong (dung chung 5/9/14)
    # Tap doan TIM DUONG, kem ID POLYLINE de muc 5 phan loai duoc "cung mot tim"
    # hay "hai tim khac nhau". Dat o day (truoc muc 5) de ca muc 5, 9 va 14 dung
    # CHUNG mot nguon hinh hoc duy nhat.
    doan, pid = [], []
    for fn in ("taxiway_centerlines.geojson", "runway_centerlines.geojson"):
        for fi, f in enumerate(json.load(open(os.path.join(VVLT, fn),
                                              encoding="utf-8"))["features"]):
            g = f["geometry"]
            if g["type"] != "LineString":
                continue
            cs = g["coordinates"]
            for k in range(len(cs) - 1):
                doan.append((cs[k][1], cs[k][0], cs[k + 1][1], cs[k + 1][0]))
                pid.append(f"{fn[0]}{fi}")        # ID cua CA polyline, khong phai doan
    D = np.asarray(doan, dtype=float)
    PID = np.asarray(pid)
    ay = (D[:, 0] - LAT0) * MY
    ax = (D[:, 1] - 107.0) * MX
    by = (D[:, 2] - LAT0) * MY
    bx = (D[:, 3] - 107.0) * MX
    sdx, sdy = bx - ax, by - ay
    L2 = np.maximum(sdx * sdx + sdy * sdy, 1e-9)

    def lech_tim(px, py):
        """Khoang cach nho nhat tu cac diem (px,py) toi tap doan tim."""
        out = np.empty(len(px))
        for i in range(len(px)):
            s = np.clip(((px[i] - ax) * sdx + (py[i] - ay) * sdy) / L2, 0.0, 1.0)
            out[i] = np.min(np.hypot(ax + s * sdx - px[i], ay + s * sdy - py[i]))
        return out

    def tim_bam(px, py):
        """(lech_m, id_polyline, (ux, uy)) cua tim duong ma diem dang BAM."""
        s = np.clip(((px - ax) * sdx + (py - ay) * sdy) / L2, 0.0, 1.0)
        dd = np.hypot(ax + s * sdx - px, ay + s * sdy - py)
        i = int(np.argmin(dd))
        n = math.hypot(sdx[i], sdy[i]) or 1.0
        return float(dd[i]), str(PID[i]), (sdx[i] / n, sdy[i] / n)

    # ------------------------------------------------------------- [5]
    # Bay (3): "o mat dat" = alt <= 1 ft (pha mat dat ghim 0 ft), KHONG 200 ft.
    gnd = {a: {round(float(x[0]), 2): x for x in v if x[3] <= 1.0} for a, v in A.items()}
    theo_t: dict[float, list[str]] = {}
    for a, d in gnd.items():
        for t in d:
            theo_t.setdefault(t, []).append(a)
    te, n_cap = [], 0
    for t, lst in theo_t.items():
        if len(lst) < 2:
            continue
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i], lst[j]
                d = kc_m((gnd[a][t][1], gnd[a][t][2]), (gnd[b][t][1], gnd[b][t][2]))
                req = max(DAI[loai[a]], DAI[loai[b]]) + PHAN_CACH_THEM_M
                n_cap += 1
                te.append((round(d - req, 2), round(d, 1), round(req, 1), a, b, t))
    te.sort()
    # Chi nhung cap TRUOT luat noi duoi moi can phan loai hinh hoc: cap da thoa
    # luat noi duoi thi thoa o ca hai tinh huong (luat noi duoi la luat chat hon
    # ve cu ly), nen khong can do them — vua dung vua re.
    gap_ngang, noi_duoi_vp = [], []
    for x in te:
        if x[0] >= 0:
            break
        du, d, req, a, b, t = x
        pa_, pb_ = gnd[a][t], gnd[b][t]
        xa_, ya_ = xy(pa_[1], pa_[2])
        xb_, yb_ = xy(pb_[1], pb_[2])
        la_, ida_, ua = tim_bam(float(xa_), float(ya_))
        lb_, idb_, _ = tim_bam(float(xb_), float(yb_))
        dvx, dvy = float(xb_ - xa_), float(yb_ - ya_)
        doc = abs(dvx * ua[0] + dvy * ua[1])               # thanh phan DOC TRUC
        ngang = math.hypot(dvx - doc * ua[0], dvy - doc * ua[1])
        if phan_cach_mat_dat(ida_, idb_, doc, ngang) == "GAP_NGANG":
            ho = d - (SAI_CANH[loai[a]] + SAI_CANH[loai[b]]) / 2.0
            gap_ngang.append((round(ho, 2), round(d, 1), round(max(la_, lb_), 2),
                              a, b, t, round(doc, 1), round(ngang, 1),
                              MA_ICAO[loai[a]], MA_ICAO[loai[b]]))
        else:
            noi_duoi_vp.append(x)
    # Gap ngang: cham theo nhung gi CO VAN BAN — bam tim duong cua minh (<=
    # LECH_TIM_M) va khoa Code F cua cap duong lan song song. Khoang ho dau canh
    # chi BAO SO LIEU (xem docstring `phan_cach_mat_dat`).
    vp_bam = [g for g in gap_ngang if g[2] > LECH_TIM_M]
    vp_codeF = [g for g in gap_ngang if "F" in (g[8], g[9])]
    vp5 = noi_duoi_vp + vp_bam + vp_codeF
    # Du NOI DUOI nho nhat = phan tu dau tien cua `te` KHONG phai cap gap ngang
    # (`te` da sap tang dan theo du, nen dung ngay khi gap phan tu dau hop le).
    bo_gap = {(g[3], g[4], g[5]) for g in gap_ngang}
    du_nd = next((x for x in te if (x[3], x[4], x[5]) not in bo_gap), te[0])
    kq(f"5. Phan cach mat dat (noi duoi >= than + {PHAN_CACH_THEM_M:.0f} m; "
       f"gap ngang: bam tim <= {LECH_TIM_M:.0f} m + khoa Code F)", not vp5,
       f"{n_cap} luot cap-mau cung o mat dat. NOI DUOI: du nho nhat "
       f"{du_nd[0]:+.2f} m ({du_nd[3]}/{du_nd[4]} t={du_nd[5]:.2f}s: {du_nd[1]:.1f} m "
       f"/ yeu cau {du_nd[2]:.1f} m)"
       + (f"; {len(noi_duoi_vp)} mau VI PHAM" if noi_duoi_vp else "")
       + f". GAP NGANG tren hai tim khac nhau: {len(gap_ngang)} mau-cap"
       + (f", ho dau canh nho nhat {min(g[0] for g in gap_ngang):.1f} m "
          f"(BAO SO LIEU, chua co nguong van ban), lech tim lon nhat "
          f"{max(g[2] for g in gap_ngang):.2f} m, ma ICAO "
          f"{sorted({g[8] for g in gap_ngang} | {g[9] for g in gap_ngang})}"
          if gap_ngang else "")
       + (f"; {len(vp_bam)} mau LECH TIM, {len(vp_codeF)} mau CODE F VI PHAM"
          if vp_bam or vp_codeF else ""))

    # ------------------------------------------------------------- [6]
    # Bay (2): nhip 0,25 s.
    vp6, do_duoc = [], []
    for a in arrs:
        t_del = next((gio(ln.split(">")[0]) for ln in than if ln.endswith(f">DEL {a}")), None)
        t_lenh = max((gio(ln.split(">")[0]) for ln in than
                      if f">MOVE {a}," in ln and ln.rstrip().endswith(",0.0")), default=None)
        v = mau[a]
        t_dung = next((x[0] for x in v if t_lenh and x[0] >= t_lenh - 1 and x[4] < 0.3), None)
        if t_del is None or t_dung is None:
            vp6.append((a, "khong do duoc"))
            continue
        d = t_del - t_dung
        do_duoc.append(round(d, 2))
        if abs(d - CHO_BEN_S) > DUNG_SAI_BEN_S:
            vp6.append((a, round(d, 2)))
    kq(f"6. ARR bien mat {CHO_BEN_S:.0f} s sau khi dung han tai ben (+-{DUNG_SAI_BEN_S})",
       not vp6 and len(do_duoc) == 24,
       f"{len(do_duoc)}/24 do duoc; khoang {min(do_duoc):.2f}-{max(do_duoc):.2f} s"
       + (f"; VI PHAM {vp6}" if vp6 else ""))

    # ------------------- moc thoi gian DO DUOC TU VET cho DK1/DK2/DK3/DK5
    moc = {}
    for c in caps:
        a, d = c["arr"], c["dep"]
        va, vd = A[a], A[d]
        # ARR: cham banh = mau dau tien alt <= 1 ft sau khi qua LT754
        m = (va[:, 0] >= t754[a]) & (va[:, 3] <= 1.0)
        t_td = float(va[m, 0][0]) if m.any() else None
        # ARR: vuot them 23R = lan CUOI s doc tim 23R doi dau tu am sang duong
        s_a, _e_a = r23R.chieu(va[:, 1], va[:, 2])
        qua_thr = np.where((s_a[1:] >= 0) & (s_a[:-1] < 0)
                           & (va[1:, 0] >= t754[a]))[0]
        t_thr23R = float(va[qua_thr[-1] + 1, 0]) if len(qua_thr) else None
        # ARR: cat ngang 23L = vao mat duong 23L (tam tau trong dai 45 m)
        on_l = r23L.tren(va[:, 1], va[:, 2], DAI[loai[a]] / 2.0) & (va[:, 3] <= 1.0)
        t_cross = float(va[on_l, 0][0]) if on_l.any() else None
        t_cross_het = float(va[on_l, 0][-1]) if on_l.any() else None
        # DEP: dung cho tai diem cho B1 (bay (7)) / len CHC / chay da / qua A2
        dhp = np.hypot((vd[:, 2] - nut["N_B1_HOLD"][1]) * MX,
                       (vd[:, 1] - nut["N_B1_HOLD"][0]) * MY)
        dung = np.where((dhp <= 10.0) & (vd[:, 4] < 0.5))[0]
        t_hp = t_roi_hp = None
        if len(dung):
            t_hp = float(vd[dung[0], 0])
            di = np.where((vd[:, 0] > t_hp) & (vd[:, 4] > 0.5))[0]
            t_roi_hp = float(vd[di[0], 0]) if len(di) else None
        else:                                    # khong he dung cho -> dwell 0
            near = np.where(dhp <= 10.0)[0]
            if len(near):
                t_hp = t_roi_hp = float(vd[near[0], 0])
        on_rwy = r23L.tren(vd[:, 1], vd[:, 2]) & (vd[:, 3] <= 1.0)
        t_line = float(vd[on_rwy, 0][0]) if on_rwy.any() else None
        # chay da: sau khi da dung han tren CHC, mau dau tien lai co gs > 0,5 kt
        t_roll = None
        if t_line is not None:
            idx = np.where((vd[:, 0] >= t_line) & (vd[:, 4] < 0.1))[0]
            if len(idx):
                sau = np.where((vd[:, 0] > vd[idx[-1], 0]) & (vd[:, 4] > 0.5))[0]
                if len(sau):
                    t_roll = float(vd[sau[0], 0])
        # qua diem cat A2 = s doc 23L vuot hinh chieu cua N_A2_23L_CROSS
        s_a2 = float(r23L.chieu(*nut["N_A2_23L_CROSS"])[0])
        s_dep, _ = r23L.chieu(vd[:, 1], vd[:, 2])
        qua = (s_dep >= s_a2) & (vd[:, 0] >= (t_roll or 0))
        t_a2 = float(vd[qua, 0][0]) if qua.any() else None
        moc[c["cap"]] = dict(arr=a, dep=d, t_td=t_td, t_thr23R=t_thr23R,
                             t_cross=t_cross,
                             t_cross_het=t_cross_het, t_hp=t_hp, t_roi_hp=t_roi_hp,
                             t_line=t_line, t_roll=t_roll, t_a2=t_a2, s_a2=s_a2)

    # ------------------------------------------------------------- [7]
    vp7, dk1, dk2, dk3, qua_do, tren23l, so_thr = [], [], [], [], [], [], []
    for k, m in moc.items():
        if None in (m["t_hp"], m["t_roi_hp"], m["t_line"], m["t_roll"], m["t_td"],
                    m["t_cross"], m["t_a2"], m["t_thr23R"]):
            vp7.append((k, "thieu moc", {x: m[x] for x in ("t_hp", "t_roi_hp", "t_line",
                                                           "t_roll", "t_td", "t_cross",
                                                           "t_a2", "t_thr23R")}))
            continue
        d1 = m["t_roi_hp"] - m["t_roll"]        # roi diem cho so voi SLOT chay da
        d2 = m["t_roll"] - m["t_td"]
        d3 = m["t_cross"] - m["t_a2"]
        dk1.append(round(d1, 2))
        dk2.append(round(d2, 2))
        dk3.append(round(d3, 2))
        qua_do.append(round(m["t_line"] - m["t_roi_hp"], 2))
        tren23l.append(round(m["t_roll"] - m["t_line"], 2))
        so_thr.append(round(m["t_roi_hp"] - m["t_thr23R"], 2))
        if m["t_roll"] - m["t_line"] > DK1_TREN_23L_TOI_DA_S:
            vp7.append((m["dep"], f"DK1 dung tren mat 23L "
                                  f"{m['t_roll'] - m['t_line']:.2f} s"))
        if d2 < DK2_TRE_S - 0.1:
            vp7.append((m["dep"], f"DK2 chay da chi {d2:.2f} s sau cham banh"))
        if d3 < 0:
            vp7.append((m["arr"], f"DK3 cat ngang truoc khi DEP qua A2 ({d3:.2f} s)"))
    tan_man = (max(dk1) - min(dk1)) if dk1 else 0.0
    if tan_man > DK1_TAN_MAN_S:
        vp7.append(("DK1", f"moc roi diem cho KHONG gan vao slot chay da "
                           f"(tan man {tan_man:.2f} s)"))
    if so_thr and min(so_thr) >= 0:
        vp7.append(("DK1", "khong cap nao roi diem cho TRUOC khi tau den vuot "
                           "them 23R -> khong loai tru duoc kha nang lineup "
                           "dang bi ghim vao moc do"))
    kq("7. Khoa lien dong DK1/DK2/DK3 dung thu tu (24 cap)", not vp7,
       f"DK1(i) roi diem cho so voi moc CHAY DA {min(dk1):.2f}..{max(dk1):.2f} s "
       f"(tan man {tan_man:.2f} <= {DK1_TAN_MAN_S:.0f} -> gan vao slot chay da); "
       f"so voi moc ARR vuot them 23R {min(so_thr):.2f}..{max(so_thr):.2f} s "
       f"({sum(1 for z in so_thr if z < 0)}/24 cap roi diem cho TRUOC moc do "
       f"-> khong bi ghim); DK1(ii) dung tren mat 23L "
       f"{min(tren23l):.2f}..{max(tren23l):.2f} s (<= {DK1_TREN_23L_TOI_DA_S:.0f}); "
       f"DK2 (chay da - cham banh) {min(dk2):.2f}..{max(dk2):.2f} s (>= {DK2_TRE_S:.0f}); "
       f"DK3 (cat ngang - DEP qua A2) {min(dk3):.2f}..{max(dk3):.2f} s (>= 0)"
       + (f"; {len(vp7)} VI PHAM {vp7[:8]}" if vp7 else ""))

    # ------------------------------------------------------------- [8]
    so_move = sum(1 for ln in than if ">MOVE " in ln)
    so_lenh = len(than)
    t_cuoi = max(gio(ln.split(">")[0]) for ln in than)
    # nhip deu 0,5 s: moi tau phat 1 lenh/0,5 s trong suot thoi gian lan cua no
    gio_lan = 0.0
    for a, v in A.items():
        g = v[v[:, 3] <= 1.0]
        if len(g):
            gio_lan += float(g[-1, 0] - g[0, 0])
    tuong_duong = int(gio_lan / 0.5)
    kq("8. MOVE thich ung giam so lenh so voi nhip deu 0,5 s", True,
       f"{so_move} lenh MOVE / {so_lenh} dong lenh; thoi gian lan cong don "
       f"{gio_lan:.0f} s -> nhip deu 0,5 s se can ~{tuong_duong} lenh "
       f"(giam {100 * (1 - so_move / max(tuong_duong, 1)):.1f} %)")

    # ------------------------------------------------------------- [9]
    lech_max, ai9 = 0.0, None
    for a, v in A.items():
        g = v[(v[:, 3] <= 1.0) & (v[:, 4] <= 40.0)][::4]      # 1 Hz la du cho phep kiem hinh hoc
        if not len(g):
            continue
        px, py = xy(g[:, 1], g[:, 2])
        d = lech_tim(px, py)
        i = int(np.argmax(d))
        if d[i] > lech_max:
            lech_max, ai9 = float(d[i]), (a, float(g[i, 0]))
    kq(f"9. Lan tren mat duong lan (lech tim <= {LECH_TIM_M:.0f} m)", lech_max <= LECH_TIM_M,
       f"lech lon nhat {lech_max:.2f} m ({ai9[0]} t={ai9[1]:.2f}s) — do voi "
       f"taxiway_centerlines.geojson + runway_centerlines.geojson ({len(D)} doan)")

    # ------------------------------------------------------------- [10]
    # Bay (5): chi xet mau SAU thoi diem qua LT754.
    CONG = ((10.0, 160.0, 180.0), (5.0, 150.0, 160.0))
    vp10, bang10 = [], {}
    for a in arrs:
        v = A[a]
        v = v[(v[:, 0] >= t754[a]) & (v[:, 3] > 50.0)]
        bang10[a] = []
        for cu, lo, hi in CONG:
            d = np.hypot((v[:, 2] - r23R.thr[1]) * MX, (v[:, 1] - r23R.thr[0]) * MY) / 1852.0
            i = int(np.argmin(np.abs(d - cu)))
            ias = float(v[i, 5])
            bang10[a].append((round(float(d[i]), 2), round(ias, 1)))
            if abs(float(d[i]) - cu) > 0.5:
                vp10.append((a, f"khong co mau gan cong {cu:.0f} NM"))
            elif not (lo <= ias <= hi):
                vp10.append((a, f"cong {cu:.0f} NM: {ias:.0f} kt ngoai dai {lo:.0f}-{hi:.0f}"))
    g10 = [bang10[a][0][1] for a in arrs]
    g5 = [bang10[a][1][1] for a in arrs]
    kq("10. Toc do tiep can quy dinh 3.10.2 (10 NM 160-180 kt, 5 NM 150-160 kt, do bang CAS)",
       not vp10,
       f"24/24 ARR: cong 10 NM {min(g10):.0f}-{max(g10):.0f} kt CAS, "
       f"cong 5 NM {min(g5):.0f}-{max(g5):.0f} kt CAS"
       + (f"; VI PHAM {vp10[:6]}" if vp10 else ""))

    # ---- chiem dung 23L (dung chung cho [11] va [12]) --------------------
    chiem: dict[str, np.ndarray] = {}
    lan: dict[str, list[tuple[float, float]]] = {}
    for a, v in A.items():
        m = r23L.tren(v[:, 1], v[:, 2], DAI[loai[a]] / 2.0) & (v[:, 3] <= 1.0)
        if not m.any():
            continue
        ts = v[m, 0]
        chiem[a] = ts
        seg, b = [], 0
        for i in range(1, len(ts)):
            if ts[i] - ts[i - 1] > 2.0:
                seg.append((float(ts[b]), float(ts[i - 1])))
                b = i
        seg.append((float(ts[b]), float(ts[-1])))
        lan[a] = seg
    # moc chay da tren CHINH 23L (bay (4))
    roll = {}
    for a, v in A.items():
        m = (v[:, 4] > 25.0) & (v[:, 3] <= 1.0) & r23L.tren(v[:, 1], v[:, 2])
        if m.any():
            roll[a] = float(v[m, 0][0])

    # ------------------------------------------------------------- [11]
    vp11, le_nho = [], None
    for a, tr in roll.items():
        for b, segs in lan.items():
            if b == a:
                continue
            for s0, s1 in segs:
                if s0 <= tr <= s1:
                    vp11.append((a, f"chay da t={tr:.2f}s khi {b} con tren 23L ({s0:.1f}-{s1:.1f})"))
                elif tr > s1 and (le_nho is None or tr - s1 < le_nho):
                    le_nho = tr - s1
    kq("11. Khong chay da khi 23L con tau khac chiem dung (DK5)", not vp11,
       f"{len(roll)} luot chay da tren 23L; le nho nhat giua 'roi han 23L' va "
       f"'chay da' = {le_nho:.2f} s" + (f"; VI PHAM {vp11[:4]}" if vp11 else ""))

    # ------------------------------------------------------------- [12]
    vp12, le12 = [], None
    for k, m in moc.items():
        if m["t_cross"] is None:
            continue
        c0, c1 = m["t_cross"], m["t_cross_het"]
        for b, tr in roll.items():
            if b == m["arr"]:
                continue
            # tau b dang chay da tren 23L trong khoang [tr, luc roi mat dat]
            vb = A[b]
            bay = vb[(vb[:, 0] >= tr) & (vb[:, 3] > 1.0)]
            t_het = float(bay[0, 0]) if len(bay) else tr + 60.0
            if not (c1 < tr or c0 > t_het):
                vp12.append((m["arr"], f"cat ngang {c0:.1f}-{c1:.1f}s trung voi "
                                       f"{b} chay da {tr:.1f}-{t_het:.1f}s"))
            elif c0 > t_het and (le12 is None or c0 - t_het < le12):
                le12 = c0 - t_het
    kq("12. 0 vi pham cat ngang 23L khi dang co tau chay da", not vp12,
       f"24 luot cat ngang doi chieu voi {len(roll)} luot chay da; le nho nhat giua "
       f"'DEP roi mat dat' va 'ARR vao 23L' = {le12:.2f} s"
       + (f"; VI PHAM {vp12[:4]}" if vp12 else ""))

    # ------------------------------------------------------------- [13]
    legs = nap_phuong_thuc()
    vp13, chi_tiet13, max_lech = [], {}, 0.0
    truoc_tha, sau_cua_so = [], []

    def soat(cs, seq, v):
        """Bay (8): chi bat loi khi fix bi bo qua NAM GIUA hai fix da bay qua."""
        nonlocal max_lech
        px, py = v[:, 1], v[:, 2]
        trang = []
        for ten, p in seq:
            d = float(np.min(np.hypot((py - p[1]) * MX, (px - p[0]) * MY)) / 1852.0)
            tol = TOL_WP_NGUONG_NM if (ten or "").startswith("RW") else TOL_WP_NM
            trang.append((ten, round(d, 3), bool(d <= tol)))
        chi_tiet13[cs] = trang
        dat = [i for i, x in enumerate(trang) if x[2]]
        if not dat:
            vp13.append((cs, "khong bay qua fix cong bo nao"))
            return
        for i in range(dat[0], dat[-1] + 1):
            if not trang[i][2]:
                vp13.append((cs, f"bo qua {trang[i][0]} (cach {trang[i][1]:.2f} NM)"))
        for i in dat:
            max_lech = max(max_lech, trang[i][1])
        if dat[0] > 0:
            truoc_tha.append((cs, [trang[i][0] for i in range(dat[0])]))
        if dat[-1] < len(trang) - 1:
            sau_cua_so.append((cs, [trang[i][0] for i in range(dat[-1] + 1, len(trang))]))

    for c in caps:
        soat(c["arr"], gop(fix_star(legs, c["star"])
                           + fix_iap(legs, "RNP Z RWY23R", c["iap_transition"])), A[c["arr"]])
    for c in caps:
        soat(c["dep"], gop(fix_sid(legs, c["sid"])), A[c["dep"]])
    n_wp = sum(len(v) for v in chi_tiet13.values())
    n_ok = sum(1 for v in chi_tiet13.values() for x in v if x[2])
    kq(f"13. Bam SID/STAR cong bo (dung sai {TOL_WP_NM:.1f} NM fly-by, "
       f"{TOL_WP_NGUONG_NM:.2f} NM tai nguong CHC)", not vp13,
       f"{n_ok}/{n_wp} fix cong bo da bay qua, cu ly lon nhat {max_lech:.2f} NM; "
       f"fix truoc diem THA: {truoc_tha} (HVN307 duoc tha ngay tai LT754 theo thiet ke); "
       f"{len(sau_cua_so)} chuyen con fix cuoi SID ngoai cua so mo phong t={T_END:.0f} s"
       + (f"; VI PHAM {vp13[:4]}" if vp13 else ""))

    # ------------------------------------------------------------- [14]
    polys = []
    for fn in ("pavements.geojson", "runways.geojson"):
        for f in json.load(open(os.path.join(VVLT, fn), encoding="utf-8"))["features"]:
            if f["geometry"]["type"] == "Polygon":
                for ring in f["geometry"]["coordinates"]:
                    polys.append(np.asarray([(p[0], p[1]) for p in ring], dtype=float))

    def trong_mat_duong(lat, lon):
        """True neu diem nam trong it nhat mot da giac mat duong (ray casting)."""
        res = np.zeros(len(lat), dtype=bool)
        for ring in polys:
            x, y = ring[:, 0], ring[:, 1]
            inside = np.zeros(len(lat), dtype=bool)
            n = len(x) - 1
            for i in range(n):
                x1, y1, x2, y2 = x[i], y[i], x[i + 1], y[i + 1]
                cond = ((y1 > lat) != (y2 > lat))
                with np.errstate(divide="ignore", invalid="ignore"):
                    xin = x1 + (lat - y1) * (x2 - x1) / np.where(y2 == y1, np.nan, y2 - y1)
                inside ^= cond & (lon < xin)
            res |= inside
        return res

    # Bay (9): da giac THIEU bai lan san do -> phep do chinh thuc la HOP
    # (trong da giac) HOAC (trong hanh lang tim duong lan <= LECH_TIM_M).
    ngoai, n_mau14, n_ngoai_dg, xa_nhat = [], 0, 0, (0.0, None)
    for a, v in A.items():
        g = v[v[:, 3] <= 1.0][::4]
        if not len(g):
            continue
        n_mau14 += len(g)
        ok = trong_mat_duong(g[:, 1], g[:, 2])
        bad = g[~ok]
        n_ngoai_dg += len(bad)
        if not len(bad):
            continue
        px, py = xy(bad[:, 1], bad[:, 2])
        d = lech_tim(px, py)
        i = int(np.argmax(d))
        if d[i] > xa_nhat[0]:
            xa_nhat = (float(d[i]), (a, float(bad[i, 0])))
        if (d > LECH_TIM_M).any():
            k = int(np.argmax(d))
            ngoai.append((a, int((d > LECH_TIM_M).sum()), round(float(d[k]), 1),
                          float(bad[k, 0])))
    # kiem chung thieu du lieu: bao nhieu BEN CONG BO nam ngoai da giac?
    gl = np.asarray([p[0] for p in gates.values()])
    go = np.asarray([p[1] for p in gates.values()])
    ben_ngoai = int((~trong_mat_duong(gl, go)).sum())
    kq("14. Khong lan cat dao co (trong da giac mat duong HOAC trong hanh lang "
       f"tim duong lan <= {LECH_TIM_M:.0f} m)", not ngoai,
       f"{n_mau14} mau mat dat (1 Hz); {n_ngoai_dg} mau "
       f"({100 * n_ngoai_dg / n_mau14:.1f} %) nam ngoai {len(polys)} da giac nhung "
       f"deu trong hanh lang tim (xa tim nhat {xa_nhat[0]:.1f} m, "
       f"{xa_nhat[1][0]} t={xa_nhat[1][1]:.0f}s). THIEU DU LIEU NGUON: "
       f"pavements.geojson khong co da giac cho bai lan san do (TXL D24-D29) — "
       f"{ben_ngoai}/{len(gates)} BEN CONG BO cung nam ngoai da giac"
       + (f"; VI PHAM {ngoai[:3]}" if ngoai else ""))

    # ------------------------------------------------------------- [15]
    chiem_ben: dict[str, list[tuple[str, float, float]]] = {}
    for a, v in A.items():
        g = v[(v[:, 3] <= 1.0) & (v[:, 4] < 1.0)]
        if not len(g):
            continue
        for sid, p in gates.items():
            d = np.hypot((g[:, 2] - p[1]) * MX, (g[:, 1] - p[0]) * MY)
            m = d <= R_BEN_M
            if m.any():
                chiem_ben.setdefault(sid, []).append(
                    (a, float(g[m, 0][0]), float(g[m, 0][-1])))
    vp15 = []
    for sid, lst in chiem_ben.items():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, s0, s1 = lst[i]
                b, u0, u1 = lst[j]
                if not (s1 < u0 or u1 < s0):
                    vp15.append((sid, a, b, round(min(s1, u1) - max(s0, u0), 1)))
    kq(f"15. Khong hai tau chiem cung mot ben cung luc (R={R_BEN_M:.0f} m, gs<1 kt)",
       not vp15,
       f"{sum(len(v) for v in chiem_ben.values())} luot do tai {len(chiem_ben)} ben"
       + (f"; VI PHAM {vp15[:4]}" if vp15 else "; 0 cap chong lan"))

    # ------------------------------------------------------------- [16]
    moc_t = np.arange(0.0, T_END, 1.0)
    hang = {}
    for ten, nd in (("HP CAT I B1", nut["N_B1_HOLD"]), ("N_A2_HOLD_N", nut["N_A2_HOLD_N"])):
        dem = np.zeros(len(moc_t), dtype=int)
        for a, v in A.items():
            g = v[(v[:, 3] <= 1.0) & (v[:, 4] < 1.0)]
            if not len(g):
                continue
            d = np.hypot((g[:, 2] - nd[1]) * MX, (g[:, 1] - nd[0]) * MY)
            on_rwy = r23L.tren(g[:, 1], g[:, 2])
            g = g[(d <= R_HANG_CHO_M) & (~on_rwy)]
            if not len(g):
                continue
            idx = np.searchsorted(moc_t, g[:, 0])
            idx = idx[idx < len(moc_t)]
            dem[np.unique(idx)] += 1
        i = int(np.argmax(dem))
        hang[ten] = (int(dem[i]), float(moc_t[i]), float(dem.mean()))
    kq(f"16. Do dai hang cho (dung han, R={R_HANG_CHO_M:.0f} m, ngoai mat CHC)", True,
       "; ".join(f"{k}: toi da {v[0]} tau (t={v[1]:.0f}s), trung binh {v[2]:.2f}"
                 for k, v in hang.items()))

    # ------------------------------------------------------------- [17]
    su_kien = sorted([moc[k]["t_td"] for k in moc if moc[k]["t_td"] is not None]
                     + [moc[k]["t_roll"] for k in moc if moc[k]["t_roll"] is not None])
    span = su_kien[-1] - su_kien[0]
    tp = len(su_kien) / (span / 3600.0)
    sk = np.asarray(su_kien)
    dinh = max(int(((sk >= t) & (sk < t + 3600.0)).sum()) for t in np.arange(0, T_END, 10.0))
    kq("17. Thong luong thuc te", True,
       f"{len(su_kien)} luot (24 cham banh + 24 chay da) trong {span / 60.0:.1f} phut "
       f"-> {tp:.1f} chuyen/gio trung binh; cao diem truot 60 phut = {dinh} chuyen/gio")

    # ------------------------------------------------------------- [18]
    # Goc re tren tuyen lan — do DOC LAP tu vet: huong di tinh tu DICH CHUYEN
    # giua hai mau cach nhau >= 8 m (bay do luong: lay hdg tuc thoi cua engine
    # hoac hai mau qua gan nhau thi nhieu lam goc re gia tang hang chuc do).
    gocre = []
    for a, v in A.items():
        g = v[(v[:, 3] <= 1.0) & (v[:, 4] >= 1.0)]      # dang LAN tren mat dat
        if len(g) < 3:
            continue
        diem = [g[0]]
        for x in g[1:]:
            if kc_m((diem[-1][1], diem[-1][2]), (x[1], x[2])) >= 8.0:
                diem.append(x)
        mx, t_mx = 0.0, None
        for i in range(2, len(diem)):
            b1 = math.degrees(math.atan2((diem[i - 1][2] - diem[i - 2][2]) * MX,
                                         (diem[i - 1][1] - diem[i - 2][1]) * MY))
            b2 = math.degrees(math.atan2((diem[i][2] - diem[i - 1][2]) * MX,
                                         (diem[i][1] - diem[i - 1][1]) * MY))
            d = abs((b2 - b1 + 180.0) % 360.0 - 180.0)
            if d > mx:
                mx, t_mx = d, float(diem[i][0])
        gocre.append((mx, a, t_mx, "ARR" if a in arrs else "DEP"))
    gocre.sort(reverse=True)
    vp18 = [x for x in gocre if x[0] > GOC_RE_TOI_DA_DO]
    g_dep = max([x[0] for x in gocre if x[3] == "DEP"], default=0.0)
    g_arr = max([x[0] for x in gocre if x[3] == "ARR"], default=0.0)
    kq(f"18. Goc re tren tuyen lan <= {GOC_RE_TOI_DA_DO:.0f} do", not vp18,
       f"tau DI lon nhat {g_dep:.1f} do, tau DEN lon nhat {g_arr:.1f} do "
       f"({gocre[0][1]} t={gocre[0][2]:.0f}s); do tu vet, huong tinh tren buoc "
       f">= 8 m; {len(gocre)} tau co pha lan"
       + (f"; {len(vp18)} VI PHAM {[(x[1], round(x[0], 1)) for x in vp18[:6]]}"
          if vp18 else ""))

    # ------------------------------------------------------------- [19]
    w_max, vp19, n_lenh19, lech_hdg, n_doi, w_top, n_dc19 = toc_do_doi_huong(than, mau)
    kq(f"19. Toc do doi huong khi lan <= {TOC_GOC_TOI_DA_DO_S:.0f} do/s",
       not vp19,
       f"lon nhat {w_max:.2f} do/s tren {n_lenh19} buoc lenh ({n_doi} buoc co "
       f"doi huong, {len({x[1] for x in w_top})} tau); engine bam dung huong "
       f"duoc lenh, lech lon nhat {lech_hdg:.2f} do tren {n_dc19} phep doi "
       f"chieu voi vet (mau cach lenh >= {DT_ENGINE_S:.2f} s = mot buoc engine); "
       f"muc tieu thiet ke cua bo sinh 7,5 do/s = ban kinh 60 m o 15 kt cua "
       f"cung End-Around THAT"
       + (f"; {len(vp19)} VI PHAM "
          f"{[(x[1], round(x[0], 1)) for x in vp19[:6]]}" if vp19 else ""))

    # --------------------------------------------------------------- ghi
    hong = [t for t, d, _ in KQ if not d]
    print(f"\n==== TONG KET: {len(KQ)} muc, {len(KQ) - len(hong)} DAT, {len(hong)} KHONG DAT ====")
    out = {
        "ten": TEN, "buoc": "5/7 - kiem chung doc lap",
        "T_END_s": T_END, "dt_mau_s": DT_MAU,
        "tong": len(KQ), "dat": len(KQ) - len(hong),
        "muc": [{"ten": t, "dat": d, "chi_tiet": c} for t, d, c in KQ],
        "do_duoc": {
            "t_LT754_s": {a: round(t754[a], 2) for a in arrs},
            "cu_ly_cuc_tieu_LT754_m": {a: round(d754[a], 1) for a in arrs},
            "gian_cach_s": gc,
            "thu_tu_qua_LT754": thu_tu,
            "nhay_vi_tri_m": [(x[1], round(x[0], 2), x[2]) for x in nhay[:10]],
            "tut_cao_do_ft": [(x[1], round(x[0], 1), x[2]) for x in tut[:5]],
            "phan_cach_mat_dat_du_m": [(x[3], x[4], x[5], x[1], x[2]) for x in te[:5]],
            "phan_cach_mat_dat": {
                "noi_duoi": {
                    "luat": f"tam-tam >= max(chieu dai than) + {PHAN_CACH_THEM_M:.0f} m",
                    "nguon": "bluesky/plugins/surfacetaxi.py + muc 4.2 "
                             "HUONG_DAN_TAO_KICH_BAN.md (luat DOC TRUC)",
                    "du_nho_nhat_m": du_nd[0],
                    "tai": [du_nd[3], du_nd[4], du_nd[5]],
                    "so_mau_vi_pham": len(noi_duoi_vp),
                },
                "gap_ngang": {
                    "tieu_chi_phan_loai": "hai tau bam HAI polyline tim khac "
                                          "nhau VA thanh phan NGANG >= thanh "
                                          "phan DOC (gap abeam) — do tu vet",
                    "so_mau_cap": len(gap_ngang),
                    "cham_diem_theo": [
                        f"bam tim duong cua minh <= {LECH_TIM_M:.0f} m (nguong muc 9)",
                        "khoa Code F cua cap duong lan song song "
                        "(operating_rules.json > cap_duong_lan_codeF, "
                        "AIP SUP 61/26 muc 2.20, CAAV 12 NOV 2026)",
                    ],
                    "lech_tim_lon_nhat_m": (max(g[2] for g in gap_ngang)
                                            if gap_ngang else None),
                    "ma_icao": sorted({g[8] for g in gap_ngang}
                                      | {g[9] for g in gap_ngang}) if gap_ngang else [],
                    "so_mau_vi_pham_bam_tim": len(vp_bam),
                    "so_mau_vi_pham_code_F": len(vp_codeF),
                    "ho_dau_canh_m_BAO_SO_LIEU": {
                        "nho_nhat": (min(g[0] for g in gap_ngang)
                                     if gap_ngang else None),
                        "cong_thuc": "tam-tam - (sai canh A + sai canh B)/2",
                        "nguon_sai_canh": rules["loai_tau_bay"]["nguon_sai_canh"],
                        "khong_cham_diem": True,
                        "ly_do": "Da tim toan repo: KHONG co nguong ho dau canh "
                                 "toi thieu trich tu van ban (Annex 14 / MANOP / "
                                 "quy dinh khai thac san). Giu dung cach du an da "
                                 "chon cho tinh huong y het tren VVDN (muc B11, "
                                 "vvdn_35l_2cap_rules.json): chi BAO SO LIEU. Khi "
                                 "co nguong trich duoc tu van ban thi them vao ho "
                                 "so luat va chuyen thanh muc cham diem.",
                    },
                    "chi_tiet_10": [
                        {"cap": [g[3], g[4]], "t_s": g[5], "tam_tam_m": g[1],
                         "ho_dau_canh_m": g[0], "lech_tim_lon_nhat_m": g[2],
                         "doc_m": g[6], "ngang_m": g[7], "ma_icao": [g[8], g[9]]}
                        for g in sorted(gap_ngang)[:10]
                    ],
                },
            },
            "del_sau_dung_han_s": do_duoc,
            "DK1_roi_diem_cho_so_voi_chay_da_s": dk1,
            "DK1_roi_diem_cho_so_voi_vuot_them_23R_s": so_thr,
            "DK1_dung_tren_mat_23L_s": tren23l,
            "DK2_s": dk2, "DK3_s": dk3,
            "goc_re_lon_nhat_do": [(x[1], round(x[0], 1), x[3]) for x in gocre[:10]],
            "toc_do_doi_huong_do_s": {
                "lon_nhat": round(w_max, 2),
                "nguong": TOC_GOC_TOI_DA_DO_S,
                "so_buoc_lenh": n_lenh19,
                "so_buoc_co_doi_huong": n_doi,
                "lech_hdg_engine_so_voi_lenh_do": round(lech_hdg, 2),
                "so_phep_doi_chieu_hdg": n_dc19,
                "buoc_tich_phan_engine_s": DT_ENGINE_S,
                "lon_nhat_10": [(x[1], round(x[0], 2), x[2], x[3], x[4])
                                for x in w_top],
                "cach_do": "buoc doi huong giua hai LENH (CRE 0 kt + MOVE) lien "
                           "tiep chia cho khoang cach gio giua chung, doc tu "
                           "than .scn; doi chieu voi vet mo phong de chung minh "
                           "engine bam dung huong duoc lenh — mau doi chieu phai "
                           "cach lenh it nhat MOT buoc tich phan cua engine "
                           "(simstack.process() chay truoc simtime.step())",
            },
            "lan_tu_diem_cho_vao_23L_s": qua_do,
            "fix_truoc_diem_tha": truoc_tha, "fix_ngoai_cua_so": sau_cua_so,
            "mau_mat_dat_ngoai_da_giac": n_ngoai_dg,
            "ben_cong_bo_ngoai_da_giac": ben_ngoai,
            "cong_310_2": {a: bang10[a] for a in arrs},
            "hang_cho": {k: {"toi_da": v[0], "t_s": v[1], "tb": round(v[2], 3)}
                         for k, v in hang.items()},
            "thong_luong_chuyen_gio": round(tp, 2),
            "cao_diem_60_phut": dinh,
            "lech_tim_lon_nhat_m": round(lech_max, 2),
            "moc_cap": {k: {x: (round(v, 2) if isinstance(v, float) else v)
                            for x, v in m.items()} for k, m in moc.items()},
            "bam_phuong_thuc": chi_tiet13,
        },
        "lich_su_tieu_chi": {
            "muc_7_DK1_doi_23_12": (
                "Bo tieu chi 'dwell tai HP CAT I B1 <= 3,0 s'. Ly do: do dwell "
                "roi doi hoi no gan 0 chinh la ep tau DI lineup NGAY khi lan "
                "toi diem cho, trong khi dinh chinh cua nguoi dung 22/12 chi "
                "bac bo rang buoc 'phai cho tau HA CANH vuot them 23R'. Tieu "
                "chi cu bat tau DI nao toi som phai DUNG TREN MAT 23L suot "
                "thoi gian cho (do duoc 559 s voi chuyen dau, vi chuyen dau "
                "phai day lui tai t = 0 theo yeu cau 23/12). Thay bang: (i) "
                "moc roi diem cho gan vao SLOT CHAY DA va doc lap voi moc "
                "ARR vuot them 23R, (ii) thoi gian chiem dung mat 23L <= 60 s."
            ),
            "muc_5_tach_hai_luat_24_12": (
                "Tach muc 5 thanh HAI luat theo ban chat vat ly (quyet dinh cua "
                "nguoi dung 24/12, phuong an B). NOI DUOI (cung mot tim duong "
                "lan): GIU NGUYEN tam-tam >= than + 30 m, KHONG NOI mot chut nao "
                "— day moi la mien dung cua luat lay tu surfacetaxi.py. GAP NGANG "
                "(hai tim khac nhau, thanh phan ngang >= thanh phan doc): cham "
                "theo bam tim <= 45 m (nguong muc 9) + khoa Code F cua cap duong "
                "lan song song (operating_rules.json > cap_duong_lan_codeF, AIP "
                "SUP 61/26 muc 2.20, CAAV 12 NOV 2026, co liet ke cap D26/D27). "
                "Khoang ho dau canh CHI BAO SO LIEU vi khong tim duoc nguong toi "
                "thieu trong bat ky van ban nao cua repo — dung cach du an da "
                "chon o muc B11 cua VVDN. Xem docstring `phan_cach_mat_dat` de "
                "biet day du tieu chi phan loai va so lieu chung minh."
            ),
            "muc_5_goc_re_23_12_GIU_NGUYEN_TIEU_CHI": (
                "Ghi lai de lan sau khong chan doan lai tu dau. Sau khi them "
                "cung bo cua, muc 5 tut tu du +5,49 m xuong THIEU 1,20 m "
                "(HVN123/VFC8093 t=1767,75 s). Da soat: ba cu ly tam-tam nho "
                "nhat cua CA kich ban la 72,9 / 73,3 / 73,6 m va deu la MOT "
                "hien tuong — hai tau di NGUOC CHIEU gap nhau abeam tren cap "
                "duong lan san do SONG SONG 'TXL D25' (ca hai lech tim 0,0 m, "
                "cu ly hai tim duong 73,3 m, do tu taxiway_centerlines.geojson). "
                "O doan song song, cu ly tam-tam bang dung cu ly thiet ke cua "
                "hai tim duong nen KHONG phu thuoc lever: ham muc tieu co vung "
                "bang rong 138 s. Truoc bo cua muc nay dat chi vi cap gap nhau "
                "o do la hai tau NGAN (A320, yeu cau 67,6 m); sau bo cua la "
                "A321 (yeu cau 74,5 m) nen 73,3 m thanh thieu. TIEU CHI GIU "
                "NGUYEN (max chieu dai than + 30 m) — da chung minh van KHA THI "
                "va da sua o BO SINH: pha `go_lever` tra lai bien do cho cac "
                "lever thua (HVN307 146 -> 0 s, VJC1282 60 -> 0 s... ma diem so "
                "khong doi), roi descent thuong tim duoc phuong an 0 vi pham. "
                "Diem 'ket o cuc bo' truoc do la cuc bo cua KHONG GIAN DA BI "
                "THU HEP, khong phai cuc bo cua bai toan."
            ),
            "muc_19_sua_phep_do_23_12": (
                "Phep doi chieu phu LECH-HDG-ENGINE cua muc 19 bao 'engine lech "
                "8,00 do so voi huong duoc lenh' — day la LOI PHEP DO, khong "
                "phai loi kich ban. Goc: lay MAU DAU TIEN sau moi lenh, trong "
                "khi Simulation.step() goi simstack.process() TRUOC "
                "simtime.step(), nen mau ghi o simt = t_s chi phan anh cac lenh "
                "co moc <= t_s - simdt (0,05 s). Mau roi trong vong mot buoc "
                "tich phan sau lenh con mang huong cua lenh TRUOC, nen phep so "
                "cho ra dung MOT buoc doi huong — trung khit voi w_max 8,00 "
                "do/s. Chung minh: ca 696 ca lech deu o khoang cach mau-lenh "
                "0,02-0,04 s, 0 ca o >= 0,05 s (9.490 phep so); 696/696 mau "
                "khop huong lenh TRUOC DO va 696/696 mau KE TIEP khop dung "
                "huong duoc lenh. VVLT-2CAP bao 0,00 chi vi moc gio lenh MOVE "
                "cua no roi vao pha khac (khoang cach mau-lenh 0,09 s / 0,25 s). "
                "Sua: mau doi chieu phai thoa t_N + simdt <= t_mau < t_(N+1) + "
                "simdt. Tieu chi 2,0 do GIU NGUYEN; them so_phep_doi_chieu_hdg "
                "de phep doi chieu khong the 'dat' mot cach rong tuech."
            ),
            "muc_18_them_23_12": (
                "Them phep do goc re tren tuyen lan (<= 120 do, nguong nghiem "
                "thu cua GHI_CHU_VVLT_RE_VAO_BEN.md). Ly do: nguoi dung bat "
                "duoc QTR970 quay ngoac 180 do gan D27 — loai loi ma 17 muc "
                "truoc do khong he do."
            ),
        },
    }
    json.dump(out, open(os.path.join(HERE, f"{TEN}.kiemchung.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    if hong:
        print("Hong:", hong)
        sys.exit(1)


if __name__ == "__main__":
    main()
