"""PHASE 3 — BO SINH KICH BAN VVLT-48CHUYEN-LT754-23R23L.

48 chuyen tai Long Thanh, cau hinh LT2_C2_23R_ARR_23L_DEP:
  24 chuyen HA CANH 23R  (STAR *9P + IAP RNP Z RWY23R, hoi tu LT754, gian cach
                          150,0 s) roi lan ve ben;
  24 chuyen CAT CANH 23L (day lui khoi ben, lan ra diem cho B1, cat canh theo
                          SID *9M).

Chay:
    .venv/Scripts/python.exe "FTS Server/scenario/_gen_vvlt_48chuyen_23R23L.py"
    ...  --do-lai-calib      do lai moc ha canh bang mo phong that (14 to hop)
    ...  --song-song 4       so tien trinh do song song
    ...  --cao-do that       pha mat dat bam cao do that (CHE DO KHAO SAT —
                             tau KHONG dung yen duoc, xem muc 3)

San pham:
    Kich_ban_TSN-LT_NEW/VVLT-48CHUYEN-LT754-23R23L.scn
    VVLT-48CHUYEN-LT754-23R23L.plan.json
    VVLT-48CHUYEN-LT754-23R23L.calib.json   (bo nho dem moc ha canh do duoc)


1. NGUON SO LIEU — KHONG GO TAY MOT TOA DO NAO
----------------------------------------------
*  `vvlt_48chuyen_rules.json`  — ho so luat buoc 1 (48 chuyen, loai tau bay,
   cao do, khoa lien dong DK1-DK5, chinh sach phan bo ben).
*  `VVLT-48CHUYEN-LT754-23R23L.probe.json` — buoc 2. `t_spawn`, `t_target_LT754`
   va THU TU luong den lay NGUYEN VAN, khong tinh lai (yeu cau de bai).
*  `vatm_procedures_VVLT.geojson` lop PTB-CONCEPT-V4 — SID/STAR/IAP.
*  `airports/VVLT/routing_network.json` — nut/canh/ben do/TUYEN MAU TUNG BEN.
*  BADA `.OPF` — Vstall(TO) de tinh toc do chay da tung loai tau bay.

Chuoi diem bay cua tau DEN dung LAI NGUYEN HAM `_probe_vvlt_48chuyen.chuoi_bay`
— bat buoc phai the, neu khong thi tri `dt_to_LT754` do o buoc 2 khong con ung
voi chuoi ma kich ban phat ra.


2. TUYEN LAN — KHAI TRIEN TU TUYEN MAU CUA TUNG BEN
---------------------------------------------------
Moi ben trong `routing_network.json` co san hai tuyen mau cua CHINH NO:
`stands[<id>].tuyen_tho.Route_23R_ARR_TX08` va `.Route_23L_DEP`. Day la nguon
co thuc quyen, KHONG phai do tim duong tu do tren do thi (bay da ghi trong
vvlt_2chuyen_rules.json: tim duong tu do sinh ra tau chay qua loi ra RET va cat
ngang CHC o A1).

Tuyen mau chi liet ke NUT MOC nen phai khai trien them nut trung gian:
*  Macro `TWY_A`      -> tim duong CHI tren canh co TWY_Name thuoc
   {RET-1, RET-2, RET-3, TWY A}.
*  Macro `TX08_CROSS` -> da co canh truc tiep E_TX08_A2_B10_CROSS, bo token.
*  Cap nut con lai khong co canh truc tiep (vd N_D_D28 -> N_D_D16, N_B_B10 ->
   N_B_D29, N_B_D16 -> N_B_B1) -> tim duong CHI tren canh co TWY_Name nam
   trong GIAO cua tap TWY_Name quanh hai nut moc. Voi moi cap thuc te o VVLT,
   giao nay chi co DUNG MOT phan tu ('TWY B' hoac 'TWY D'), nen duong di la duy
   nhat — khong co cho cho suy dien.
   >> SUY DIEN (can_xac_nhan): viec chen nut trung gian la dien giai; ho so luat
      muc lan_mat_dat.khai_trien_nut_trung_gian ghi ro "chi bo sung nut trung
      gian ma chuoi diem moc luoc di", va cach nay da duoc nghiem thu o
      VVLT-2CAP (11/11 muc). Toan bo cap da khai trien duoc liet ke trong
      plan.json > suy_dien.khai_trien_nut_trung_gian.

Loi ra RET cua tung ben KHONG phai suy dien: chinh tuyen mau ghi ro (ben 1 va
1H-4H dung RET-1, ben 15/1E dung RET-3, 21 ben con lai dung RET-2).

Hinh hoc chi tiet (polyline cong cua 14/78 canh, diem chan vuong goc xuong bai
lan khi day lui / vao ben) tai dung nguyen `_gen_vvlt_2cap_23R23L`:
`duong_di_chi_tiet`, `chan_vuong_goc_bai_lan`, `nut`, `tach_tai`.


3. CAO DO MAT DAT — KET QUA KHAO SAT, VA VI SAO PHA MAT DAT VAN LA 0 ft
------------------------------------------------------------------------
De bai buoc 3 yeu cau "dung cao do THAT, khong de 0 ft". Da dung DU truong cao
do that va DO THU bang mo phong — ket qua: ENGINE KHONG CHO PHEP.

    bluesky/traffic/performance/legacy/performance.py, `phases()` dong 118-119
        # phase GND: alt < 1 ft, i.e. as soon as on ground
        gd = np.array(alt <= ft) * 6
    bluesky/traffic/performance/bada/perfbada.py, `limits()` dong 566-567
        self.vmin = ... + (self.phase == 6) * -10.

Nghia la tau CHI duoc coi la "o mat dat" khi cao do <= 1 ft; o moi cao do khac
no bi xep vao phase AP/LD va `vmin` thanh `vmap`/`vmld`, tuc engine TU TANG TOC
tau dang dung yen len toc do tiep can. Do duoc tren chinh kich ban nay o che do
cao do that: HVN307 nhan lenh `MOVE ... ,162,182.0,0.0` dung tam ben 5 ma van tu
tang toc 16,8 -> 18,7 kt va TROI 92,8 m trong 20 s cho truoc khi DEL; ca 24
chuyen den deu lech tam ben 92-100 m. Engine KHONG co khai niem cao do san bay.

Vi vay:
 *  MAC DINH (`--cao-do 0`): pha MAT DAT (CRE + MOVE) phat 0 ft, va hai diem cuoi
    cua chuoi bay (cham banh + chay xa) cung duoc ha ve 0 ft de khong co buoc
    tut cao do nguong (202 ft tu 23/12 theo Bang 5 V4.1; truoc do 164 ft) luc
    ban giao — y het VVLT-2CAP. Day la ban duoc giao nop.
 *  `--cao-do that`: giu nguyen truong cao do that duoi day, de KHAO SAT /
    doi chieu khi engine duoc va. Kich ban sinh ra o che do nay NAP DUOC va du
    48 tau, nhung tau khong dung yen duoc tai ben va tai diem cho.

Truong cao do that (van dung cho DIEM ROI DAT cua SID o ca hai che do):
 (a) Diem nam TREN mat duong CHC (chieu doc trong [0, 4000] m, lech ngang
     <= 35 m): NOI SUY TUYEN TINH theo cu ly doc giua hai dau duong.
        23L: THR 60,162 m -> DER 46,785 m   (Bang 5 V4.1 / AIP SUP 61/26)
        23R: THR 61,617 m -> DER 46,805 m   (Bang 5 V4.1 / ACV 06/8/2026)
 (b) Diem con lai (duong lan, bai lan, ben do): NGHICH DAO BINH PHUONG CU LY
     (IDW, p = 2) tren 3 moc gan nhat trong tap 32 moc co so lieu that: 28 cao
     do ben do (`stands[].cao_do_m`, goc Elevation_m cua 04b, 45,6-57,3 m) + 4
     dau duong CHC. Chon IDW vi khu ben KHONG phang: 16 ben tiep xuc
     49,46-50,20 m, 7 ben xa 45,64-49,43 m, 4 ben bao duong 57,30-57,34 m, ben
     cach ly 1E 26,90 m. Do duoc doc tuyen lan: ben 50,1 m -> N_B_D16 50,1 m ->
     N_B_B1 59,1 m -> diem lineup 60,1 m (buoc doi cao do lon nhat giua hai lenh
     MOVE lien tiep: 12 ft).

 >> DA VA 23/12/2026: truoc do hai dau 23R ghi 50,0 m — GIA TRI MAC DINH cua KML
    quy hoach (moi nguong 'Master Plan' deu ghi tron 50,0 m, khong co thuoc tinh
    Elev_m), ho so luat da gan can_xac_nhan dung cho do. Bang 5 cua "2026.12.23
    Thuyet minh PTB VT cum LT-TSN_V4.1" cho tri CONG BO cho ca bon nguong, nen
    can_xac_nhan da duoc go. Cao do san bay: LT-1 60,0 m, LT-2 61,6 m (202 ft).
    Lech so voi ban cu tai nguong 23R: +11,617 m = +38,1 ft — toan bo ho so
    tiep can chot (duong 3,0 do, TCH 50 ft) da dung lai tren moc nay.
 >> Cach noi suy (tuyen tinh tren CHC, IDW ngoai CHC) la DIEN GIAI KY THUAT,
    khong phai so lieu cong bo — da ghi can_xac_nhan trong plan.json.
 >> Con mot he qua nua neu dung cao do that: `DataProcessor.ts` chi an nhan cao
    do khi `altitude == 0`, nen tau dang LAN se hien "FL002" tren ban do —
    nguoi dung da bao loi nay ngay 22/12 o kich ban VVLT-2CAP.


4. NHIP MOVE THICH UNG THEO PHA + CUNG BO CUA
---------------------------------------------------------------
CUNG BO CUA (23/12/2026 — `_bo_cua_lan.py`, dung chung voi VVLT-2CAP qua
`C2.duong_di_chi_tiet`): truoc day tuyen lan bam DUNG dinh gay cua mang dinh
tuyen nen huong mui doi 104,5 do trong 0,50 s (209,0 do/s — do tren chinh chuoi
lenh cua ban .scn, 309/9.949 buoc vuot 10 do/s). Nay moi dinh >= 4 do duoc thay
bang cung tron tiep tuyen; ban kinh suy tu GIA TOC NGANG do duoc o cac cung bo
cua CO THAT cua VVLT (End-Around TWY R = 60 m @ 15 kt, loi ra RET R = 537 m @
45 kt — ca hai cho 0,10 g), toc do trong cua ha theo `min(v_nut, sqrt(a R), w R)`.
Ket qua do lai: 8,0 do/s. Hai viec di kem: huong mui luc CRE lay theo huong DI
CHUYEN cua lenh MOVE dau tien (truoc day lay `day_lui_huong_mui` nen lat 175,8
do ngay o lenh dau), va `chen_quay_tai_cho` xu ly cac moc ban giao giua hai
chuoi MOVE.

Ham `rut_gon` cu (tran 2,0 s cung) van giu nguyen cho VVLT-2CAP. Ham moi:
    doan thang deu        : san 2,0 s / tran 5,0 s
    cung bo cua, tang/giam toc : san 1,0 s / tran 1,0 s
Phan loai bang do do goc (>= 0,5 do/s) va gia toc (>= 0,08 kt/s) tren chinh
chuoi mau day 0,5 s, khong phan loai doan bang tay. Pha dung cho chi phat DUNG
MOT lenh spd = 0,0 (da kiem chung o TSN-2CAP-25LR: sau lenh 0 kt tau dung yen
tuyet doi).


5. PHAN BO BEN — 23 VI TRI DO CHO 48 LUOT
------------------------------------------
Ho so luat ket luan KHONG DU neu moi chuyen mot ben rieng (24 chuyen den / 23
ben; 24 chuyen di / 21 ben). Bo phan bo o day la bo lap lich theo KHOANG THOI
GIAN CHIEM DUNG:
    tau DEN chiem [t_toi_ben, t_bien_mat]            (DK4: dung han + 20 s -> DEL)
    tau DI  chiem [t_roi_ben - CHIEM_TRUOC_S, t_roi_ben]
Duyet cac luot theo thu tu thoi diem bat dau chiem, cap ben trong o DAU TIEN
trong danh sach uu tien thoa:
    (1) ma_icao_max cua ben >= ma chu cai cua loai tau bay,
    (2) ben nam trong danh sach kha dung cho ARR / DEP cua ho so luat,
    (3) khong chong khoang chiem dung voi luot da cap.
Danh sach uu tien tach doi co chu dich de GIAM XUNG DOT LAN: tau DEN uu tien
ben vao qua bai lan D26/D25 (ben 5-16), tau DI uu tien ben ra qua bai lan
D28/D27 (ben 2-4, 133-136) — hai ho duong lan khac nhau.

 >> SUY DIEN (can_xac_nhan): CHIEM_TRUOC_S = 600 s la thoi gian tau do tai ben
    truoc khi duoc huan lenh day lui. Bo du lieu KHONG co lich do tau, cung
    khong co quy dinh ben nao phuc vu chuyen nao. Moi phuong an phan bo deu la
    suy dien (ho so luat muc phan_bo_ben.ket_luan_du_khong da ghi nhan).
 >> SUY DIEN (can_xac_nhan): cach GHEP CAP (chuyen di nao di voi chuyen den nao)
    — lay thu tu stt cua ho so luat cho 24 chuyen di, ghep lan luot voi thu tu
    luong den cua probe. Ho so luat ghi ro thu tu ghep "CHUA duoc chot".


6. KHOA LIEN DONG (ban da chot — khong doi)
-------------------------------------------
DK1  DEP lineup 23L   KHONG bi ghim vao moc ARR vuot them 23R. Tau DI cho tai
                       diem cho cho toi luot, len CHC truoc moc chay da 25 s
                       (xem muc 9 — mo hinh DK1 da duoc noi 23/12).
DK2  DEP chay da      = ARR CHAM CANG CHINH + 30 s. Moc cham banh lay la diem
                       NOI SUY cat cao do 1 ft (dung tieu chi phase GND cua
                       engine), cong bien luong tu hoa 0,5 s.
DK3  ARR cat ngang 23L= chi sau khi DEP qua DIEM CAT A2 (N_A2_23L_CROSS).
DK4  ARR dung han tai ben du 20 s -> DEL.
DK5  DEP khong chay da khi ARR cap TRUOC con chiem dung mat duong 23L
     (4.000 x 45 m + nua than tau), cong bien le_chc_sach_s = 5,0 s.
Phan cach hang cho mat dat: tam-tam >= chieu dai tau bay + 30 m, ap cho MOI cap
tau cung o mat dat (kiem bang bo soat o muc 8).


7. BAY CUA ENGINE DA XU LY TUONG MINH
-------------------------------------
 1. `IC` KHONG kem tien to 'scenario/' (settings.cfg da co scenario_path).
 2. MOI `ADDWPT` deu co CA cao do VA toc do — waypoint thieu toc do thi engine
    giu nguyen toc do vao / tang toi VMO (bay 4.3). Chuoi tau den dien nguoc toc
    do trong `_probe_vvlt_48chuyen.gan_toc_do`; chuoi tau di truyen xuoi o
    `chuoi_sid` duoi day.
 3. Waypoint cuoi: chuoi tau den keo QUA diem cham banh them 1.600 m (mau
    TSTD/TSRO cua VVTS-48F) de tau khong bi xoa truoc khi tiep dat; kich ban
    phat `DELRTE` ngay tai moc cham banh nen khong bao gio bay toi do.
 4. `SPD` chi phat cho tau DUNG YEN tren mat dat. Sau khi lan xong, phat lai
    `VNAV <acid> ON` sau 20 s — neu khong, tau leo o toc do toi thieu sach canh
    cua BADA chu khong bam khong che SID.
 5. `VNAV` chet sau `DELRTE`: tau den chuyen han sang `MOVE`, khong nap lai
    route sau `DELRTE`.
 6. `DEL <acid>` viet gon, KHONG kem tien to callsign.
 7. `MOVE` vo hieu hoa plugin tranh va cham mat dat -> moi phan cach deu do
    kich ban bao dam (muc 8), khong trong cho engine.
 8. Thoi diem chuyen sang `MOVE` khop vi tri THAT: chuoi chay xa bat dau tu toa
    do cham banh DO DUOC trong mo phong (calib), khong phai tu nguong.
 9. Duong dan repo co dau tieng Viet: tien trinh con nhan duong dan qua BIEN
    MOI TRUONG, PYTHONUTF8=1.
10. SID co HAI phuong an khoi dau (Initial climb RWY 23L / 23R) — chon 23L bang
    CA HAI dieu kien: truong `segment` ghi 'RWY 23L' VA diem dau trung DER 23L
    trong 5 m.


9. TAU DI DAU TIEN DAY LUI TAI t = 0 s — VA MO HINH DK1 DUOC NOI
-----------------------------------------------------------------
Yeu cau nguoi dung 23/12: tau cat canh dau tien phai day lui NGAY tai t = 0 va
LAN LIEN TUC ra diem cho, khong dung lai tai ben. Moc chay da thi bi DK2 ghim
vao "ARR cham cang chinh + 30 s" (tau den dau tien cham banh ~1.199 s) nen tau
di nhat thiet phai CHO — van de chi la cho O DAU.

Ban 23/12 (da bi nguoi dung bac): cho ngay tren bai lan cua ben, 573,9 s —
"pushback xong van cho o ben do 5-6 phut moi lan ra la sao".
Ban nay: cho tai DIEM CHO `HP CAT I B1`, dung cho khai thac.

De cho duoc tai diem cho, phai NOI mo hinh DK1. Doc lai dung nguyen van dinh
chinh cua nguoi dung ngay 22/12: "tau cat canh KHONG phai cho tau HA CANH vuot
them 23R moi duoc len duong CHC" — do la bac bo mot RANG BUOC, khong phai ap
dat "luon lineup ngay lap tuc". Cho tai diem cho vi CHUA TOI LUOT cat canh la
hop le va dung thuc te.

Mo hinh moi — NEO NGUOC tu moc chay da thay vi neo xuoi tu moc toi diem cho:
        t_chay_da   = ARR cham banh + 30 s (+ bien)      [DK2, DK5]
        t_tren_CHC  = t_chay_da - BIEN_TREN_CHC_S (25 s)
        t_lineup    = t_tren_CHC - thoi gian lan doan B1 (~15,6 s cho 90 m)
        t_toi_diem_cho = t_lineup - 1 s  (rieng chuyen dau: = thoi gian lan ra)
Ket qua: tau DI chi chiem mat 23L 25 s truoc khi chay da (thay vi hang chuc
phut neu de no lineup ngay khi toi noi), va thoi diem no ROI DIEM CHO nam
TRUOC luc tau den vuot them 23R — chung minh bang so lieu rang lineup khong he
gan vao moc cua tau ha canh.

=> Tieu chi DK1 cua bo kiem chung buoc 5 phai doi theo: tieu chi cu chan
   dwell tai HP CAT I B1 <= 3,0 s, nay SAI vi chinh no cam tau cho tai diem
   cho. Tieu chi moi: (i) moc roi diem cho phai gan vao SLOT CHAY DA (lech so
   voi t_chay_da gan nhu hang so) va KHONG gan vao moc vuot them 23R (co cap
   roi diem cho TRUOC khi tau den vuot them); (ii) thoi gian dung tren mat
   duong 23L truoc khi chay da <= 60 s.


8. BO SOAT PHAN CACH MAT DAT
----------------------------
Sau khi lap lich, dung lai quy dao mat dat DAY (0,5 s) cua ca 48 tau theo gio
TUYET DOI, lap vao luoi 1 s roi do cu ly tam-tam tung cap. Vi pham thi noi rong
bang HAI lever, buoc 10 s, toi da 420 s moi lever:
  *  tau DI : LUI SOM thoi diem day lui (no cho san o diem lineup den khi
     DK2/DK5 mo khoa nen lui som khong pha khoa nao);
  *  tau DEN: CHO THEM tai diem cho A2 truoc khi cat ngang 23L — DK3 chi dat
     CAN DUOI nen cho them la hop le, va day moi la lever quyet dinh (chi mot
     minh lever tau DI thi dao dong, con 18 mau-giay vi pham sau 61 vong).
Moc cua tau DEN tren khong (LT754, cham banh) thi TUYET DOI khong dich — probe
da ghim. Vi pham con lai (neu co) duoc liet ke trong plan.json va bao cao.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FTS = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

from WebATM.server.taxi_kinematics import integrate_path  # noqa: E402
import _gen_vvlt_2chuyen as G          # noqa: E402  ham doc du lieu thuan tuy
import _gen_vvlt_2cap_23R23L as C2     # noqa: E402  hinh hoc tuyen lan da nghiem thu
import _probe_vvlt_48chuyen as P       # noqa: E402  chuoi bay + Vincenty + chay sim
import _move_thich_ung as M            # noqa: E402
import _bo_cua_lan as BC               # noqa: E402  cung bo cua tuyen lan

TEN = "VVLT-48CHUYEN-LT754-23R23L"
RULES = os.path.join(HERE, "vvlt_48chuyen_rules.json")
PROBE = os.path.join(HERE, f"{TEN}.probe.json")
SCN = os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn")
PLAN = os.path.join(HERE, f"{TEN}.plan.json")
CALIB = os.path.join(HERE, f"{TEN}.calib.json")
BACKUP = os.path.join(HERE, "Backup")

SEED = 20261222
FT_PER_M = 1.0 / 0.3048

# ---- khoa lien dong (doc lai tu ho so luat o main(), day chi la mac dinh) ----
TRE_CHAY_DA_S = 30.0       # DK2
CHO_TAI_BEN_S = 20.0       # DK4
PHAN_CACH_HANG_CHO_M = 30.0
# Bien them KHI SOAT (khong phai khi khai bao quy tac): bo soat cua bo sinh lap
# mau vao luoi 1 s, con bo kiem chung doc lap do o 0,25 s — hinh hoc giua hai
# moc 1 s co the sat hon. Da do: bo soat bao "du +0,08 m" trong khi bo kiem
# chung bao "thieu 0,35 m" tren cung mot cap. 3,0 m la bien de hai phep do
# khong lech dau nhau.
BIEN_SOAT_PHAN_CACH_M = 3.0
RONG_CHC_M = 45.0

# ---- tham so lap lich (SUY DIEN — ghi vao plan.json) ------------------------
# Thoi gian tau DI dung TREN MAT 23L truoc khi chay da. 25 s chu khong phai
# 10 s: voi 10 s thi tau roi diem cho SAU luc tau den vuot them 23R, nhin vao
# so lieu khong phan biet duoc voi "cho tau ha canh vuot them" — dieu ma dinh
# chinh DK1 ngay 22/12 bac bo. Voi 25 s, tau roi diem cho TRUOC khi tau den
# vuot them, chung minh lineup chi gan vao SLOT CHAY DA.
BIEN_TREN_CHC_S = 25.0
CHIEM_TRUOC_S = 600.0      # tau DI chiem ben bao lau truoc khi day lui
BUOC_LUI_SOM_S = 10.0      # buoc lui som day lui khi giai xung dot mat dat
LUI_SOM_TOI_DA_S = 420.0
CHO_THEM_TOI_DA_S = 420.0  # tau DEN cho THEM toi da tai diem cho A2
BUOC_QUET_TINH_S = 2.0     # nhip quet TINH khi buoc 10 s da ket o cuc bo
# Day nhieu loan cho pha khoi dong lai: (so giay cong vao lever, so tau bi
# dong). CO DINH va TAT DINH — khong dung ngau nhien de moi may cho cung ket
# qua (nguyen tac 4 cua HUONG_DAN_TAO_KICH_BAN.md).
NHIEU_LOAN = ((30.0, 1), (70.0, 1), (130.0, 1), (30.0, 2), (90.0, 2),
              (190.0, 2), (50.0, 3), (150.0, 3))
# Moc CHAM BANH. Phai la 1,0 ft chu KHONG phai 25 ft nhu _calib_vvlt_2cap.py:
# engine chi vao phase GND khi `alt <= 1 ft` (performance.py dong 118-119), va
# bo kiem chung doc lap cung lay dung tieu chi do. Dung nguong 25 ft thi moc ke
# hoach den SOM hon moc THUC HIEN 0,70-1,25 s (do duoc tren ca 24/24 chuyen o
# ban truoc), lam DK2 chi con 29,00-29,50 s tren 5 cap co DK2 ke hoach bang
# chan 30,0 s. Thoi diem va vi tri cat moc duoc NOI SUY TUYEN TINH theo cao do
# giua hai mau 0,25 s nen sai so con duoi 0,05 s.
NGUONG_CHAM_FT_AGL = 1.0
# Bien luong tu hoa cho DK2: bo kiem chung lay mau 0,25 s va engine chay buoc
# 0,05 s, nen moc DO DUOC co the roi thap hon moc tinh toan toi 0,25 s. 0,5 s
# la bien de MOI cap deu con le duong, khong phai so lieu khai thac.
BIEN_DK2_S = 0.5

# Cu ly chay da (bay 4.3 cua huong dan): MEDIUM ~2.000 m, HEAVY ~2.600 m.
# AT76 duoc xep MEDIUM theo chinh ghi chu cua ho so luat
# (loai_tau_bay.AT76_hang_nhieu_dong_mau_thuan: aircraft_wake_categories.json
# xep LIGHT la SAI vi ATR 72-600 co MTOW ~23 t, ICAO Doc 4444 LIGHT <= 7 t).
CHAY_DA_M = {"MEDIUM": 2000.0, "HEAVY": 2600.0, "LIGHT": 2000.0}

MACRO_TWY_A = {"RET-1", "RET-2", "RET-3", "TWY A"}
NUA_RONG_CHC_M = 35.0      # be rong nua mat duong + le, de nhan diem "tren CHC"

# Ben bi LOAI vi hinh hoc cong bo bat tau quay nguoc > 120 do (nguong nghiem
# thu cua GHI_CHU_VVLT_RE_VAO_BEN.md). Bai lan D24 va D25 duoc mang dinh tuyen
# ta bang DUNG MOT nut (`N_TXL_D24_S` / `N_TXL_D25_S`) nam o DAU NAM cua bai
# lan, tuc KHONG nam giua ben va nut noi — do goc re ben->nut->nut_noi:
#     loi RA D24 : ben 11  13,6 do | 12  64,9 | 13 103,3 | 14 132,8 | 16 156,4
#     loi VAO D25: ben 14  81,4 do | 15 104,5 | 16 123,5
# Voi ben 13 con nang hon: `duong_di_chi_tiet` chen them chan vuong goc nen do
# duoc tu chinh chuoi lenh MOVE la 180,0 do. KHONG the sua bang hinh hoc neu
# khong BIA them vach dan: chan vuong goc cua ben 13-16 xuong truc bai lan lech
# ngang 123-208 m, tuc ben KHONG nam doc truc do. Dung ket luan cua
# GHI_CHU_VVLT_RE_VAO_BEN.md: cho du lieu vach dan that, khong suy dien.
# Vi the loai cac ben do khoi danh sach cap — van du ben de phan bo.
BEN_LOAI_GOC_RE = {"ARR": ["16"], "DEP": ["13", "14", "16"]}

# Uu tien cap ben. Tach doi co chu dich: tau DEN vao qua bai lan D26/D25,
# tau DI ra qua bai lan D28/D27 -> hai ho duong lan khac nhau, bot xung dot.
UU_TIEN_ARR = [b for b in
               ["5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15",
                "16", "130", "131", "132", "133", "134", "135", "136",
                "1", "2", "3", "4"] if b not in BEN_LOAI_GOC_RE["ARR"]]
UU_TIEN_DEP = [b for b in
               ["2", "3", "4", "136", "133", "134", "135", "130", "131", "132",
                "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "16"]
               if b not in BEN_LOAI_GOC_RE["DEP"]]


# =========================================================== cao do mat dat
class CaoDo:
    """Truong cao do mat dat VVLT — xem muc 3 cua docstring dau file."""

    def __init__(self, r, net, ghim_0=True):
        # ghim_0: pha MAT DAT (CRE / MOVE) phat 0 ft thay vi cao do that.
        # BAT BUOC o che do mac dinh — xem muc 3 cua docstring dau file.
        self.ghim_0 = ghim_0
        d = r["duong_chc"]
        self.chc = []
        for ten in ("23R", "23L"):
            x = d[ten]
            self.chc.append({
                "ten": ten,
                "thr": (x["nguong_lat"], x["nguong_lon"]),
                "der": (x["der_lat"], x["der_lon"]),
                "z_thr": float(x["nguong_elev_m"]),
                "z_der": float(x["der_elev_m"]),
                "dai": float(x["dai_m"]),
            })
        self.moc = [(s["lat"], s["lon"], float(s["cao_do_m"]))
                    for s in net["stands"].values()]
        for c in self.chc:
            self.moc.append((c["thr"][0], c["thr"][1], c["z_thr"]))
            self.moc.append((c["der"][0], c["der"][1], c["z_der"]))
        self._nho = {}

    @staticmethod
    def _xy(p, goc):
        co = math.cos(math.radians(goc[0]))
        return ((p[1] - goc[1]) * 111320.0 * co, (p[0] - goc[0]) * 111132.0)

    def _tren_chc(self, lat, lon):
        for c in self.chc:
            ax, ay = self._xy(c["der"], c["thr"])
            px, py = self._xy((lat, lon), c["thr"])
            L2 = ax * ax + ay * ay
            if L2 < 1.0:
                continue
            s = (px * ax + py * ay) / math.sqrt(L2)
            ngang = abs(px * ay - py * ax) / math.sqrt(L2)
            if 0.0 <= s <= c["dai"] and ngang <= NUA_RONG_CHC_M:
                return c["z_thr"] + (c["z_der"] - c["z_thr"]) * s / c["dai"]
        return None

    def m(self, lat, lon):
        khoa = (round(lat, 7), round(lon, 7))
        if khoa in self._nho:
            return self._nho[khoa]
        z = self._tren_chc(lat, lon)
        if z is None:
            co = math.cos(math.radians(lat))
            kc = sorted(
                ((math.hypot((a - lat) * 111132.0, (b - lon) * 111320.0 * co), c)
                 for a, b, c in self.moc), key=lambda t: t[0])[:3]
            if kc[0][0] < 0.5:
                z = kc[0][1]
            else:
                tong_w = sum(1.0 / (d * d) for d, _ in kc)
                z = sum(c / (d * d) for d, c in kc) / tong_w
        self._nho[khoa] = z
        return z

    def ft(self, lat, lon):
        """Cao do THAT (ft) — dung cho diem bay (vd diem roi dat cua SID)."""
        return self.m(lat, lon) * FT_PER_M

    def pha_ft(self, lat, lon):
        """Cao do dung cho pha MAT DAT (CRE / MOVE).

        `ghim_0 = True` -> 0 ft. Day KHONG phai lua chon tham my ma la RANG BUOC
        CUA ENGINE: `bluesky/traffic/performance/legacy/performance.py`,
        `phases()` dong 118-119 — "phase GND: alt < 1 ft" (`gd = alt <= ft`), va
        `perfbada.limits()` dong 566-567 chi dat `vmin = -10` cho phase 6. O moi
        cao do khac, tau bi xep vao phase AP/LD nen `vmin = vmap/vmld` va engine
        TANG TOC tau dang dung yen len toc do do. DO DUOC tren chinh kich ban
        nay o che do cao do that: HVN307 duoc lenh MOVE 0,0 kt tai tam ben 5
        (162 ft) van tu tang toc 16,8 -> 18,7 kt va troi 92,8 m trong 20 s cho
        truoc khi DEL. Engine KHONG co khai niem cao do san bay — chi 0 ft (hoac
        <= 1 ft) moi la "mat dat".
        """
        return 0.0 if self.ghim_0 else self.ft(lat, lon)


# ========================================================= khai trien tuyen
def _ke(net):
    """ke[nut] = {nut_ke: twy} theo chieu di duoc; twy_quanh[nut] = {TWY_Name}."""
    ke, quanh = {}, {}
    for e in net["edges"]:
        t, d, w = e["tu"], e["den"], e.get("twy")
        ke.setdefault(t, {}).setdefault(d, set()).add(w)
        quanh.setdefault(t, set()).add(w)
        quanh.setdefault(d, set()).add(w)
        if e["huong"] == "BI_DIR":
            ke.setdefault(d, {}).setdefault(t, set()).add(w)
    return ke, quanh


def _duong_han_che(ke, a, b, cho_phep):
    """BFS it buoc nhat tu a den b, CHI di tren canh co TWY_Name trong cho_phep."""
    from collections import deque
    q, da = deque([[a]], ), {a}
    while q:
        p = q.popleft()
        if p[-1] == b:
            return p
        for k, ws in ke.get(p[-1], {}).items():
            if k in da or not (ws & cho_phep):
                continue
            da.add(k)
            q.append(p + [k])
    return None


def khai_trien_tuyen(net, tho, ke, quanh, ghi_nhan):
    """Tuyen mau tho (co macro + chi nut moc) -> chuoi nut LIEN TUC tung canh."""
    # tach macro ra khoi chuoi nut
    nut, macro = [], {}
    for tk in tho:
        if tk in ("TWY_A", "TX08_CROSS"):
            macro[len(nut) - 1] = tk
            continue
        nut.append(tk)
    ra = [nut[0]]
    for i in range(len(nut) - 1):
        a, b = nut[i], nut[i + 1]
        if a.startswith("STAND_") or b.startswith("STAND_"):
            ra.append(b)
            continue
        if b in ke.get(a, {}):
            ra.append(b)
            continue
        mc = macro.get(i)
        if mc == "TWY_A":
            cho_phep = set(MACRO_TWY_A)
        else:
            cho_phep = quanh.get(a, set()) & quanh.get(b, set())
            if not cho_phep:
                raise SystemExit(f"[LOI] {a} -> {b}: khong co TWY_Name chung")
        p = _duong_han_che(ke, a, b, cho_phep)
        if p is None:
            raise SystemExit(f"[LOI] khong khai trien duoc {a} -> {b} "
                             f"tren {sorted(cho_phep)}")
        ghi_nhan.setdefault(f"{a} -> {b}", {
            "chen_them": p[1:-1], "twy_cho_phep": sorted(cho_phep),
            "so_nut_chen": len(p) - 2})
        ra.extend(p[1:])
    return ra


def loc_nut_bai_lan(net, stands, chuoi, ben, truong, ghi_nhan):
    """Bo nut bai lan nam NGOAI doan giua nut noi va ben -> het quay nguoc 180 do.

    GOC RE 180 DO — DO DUOC, KHONG PHAI SUY DOAN. Tuyen mau cua tung ben liet ke
    CA HAI nut cua bai lan (`_M` va `_E`), nhung ben nam GIUA hai nut do thi chi
    can nut o PHIA NUT NOI; ghe nut con lai la mot vong ra roi quay nguoc.

    Chieu moi diem len truc bai lan (`_M` -> `_E`), do tu hinh chieu cua nut noi
    `N_D_<lan>`:

        TXL D28 (loi RA cua ben 1-4, 136):  s(_M) = 275 m, s(_E) = 725 m
            ben 4   s = 464  -> tuyen mau bat di _E(725) roi quay ve _M(275):
                               chay THUA 261 m roi QUAY NGOAC 180 do
            ben 136 s = 371  -> thua 354 m   | ben 3 s = 557 -> thua 168 m
            ben 2   s = 643  -> thua  82 m
        TXL D29 (loi VAO cua ben 1-4, 136):  s(_M) = 293 m, s(_E) = 768 m
            ben 4   s = 524  -> vuot qua ben 244 m roi quay lai
            ben 2   s = 704  -> vuot 64 m (dung cu re 155 do da ghi trong
                               GHI_CHU_VVLT_RE_VAO_BEN.md)

    Nguoi dung bat duoc loi nay o QTR970 (ben 4, loi ra D28) ngay 23/12. Cung
    mot loai loi da sua o kich ban 2 cap phia tau DEN: "sap nut theo khoang
    cach thay vi hinh chieu" -> quay ngoac tai D26. Cach sua giu nguyen tinh
    than do: chon theo CHAN VUONG GOC, sap theo HINH CHIEU len truc tuyen.

    TXL D26/D27 (ben 5-13) da don dieu san nen ham nay khong dong vao.
    """
    lan = stands[ben][truong]
    a, b = net["nodes"].get(f"N_TXL_{lan}_M"), net["nodes"].get(f"N_TXL_{lan}_E")
    if a is None or b is None:
        return chuoi                      # bai lan chi co mot nut (D24/D25)
    goc = next((n for n in (f"N_D_{lan}", f"N_B_{lan}") if n in chuoi), None)
    if goc is None:
        return chuoi
    g = net["nodes"][goc]
    co = math.cos(math.radians(g["lat"]))

    def xy(lat, lon):
        return ((lon - g["lon"]) * 111320.0 * co, (lat - g["lat"]) * 111132.0)

    ax, ay = xy(a["lat"], a["lon"])
    bx, by = xy(b["lat"], b["lon"])
    ux, uy = bx - ax, by - ay
    L = math.hypot(ux, uy)
    if L < 1.0:
        return chuoi
    ux, uy = ux / L, uy / L

    def s_cua(lat, lon):
        px, py = xy(lat, lon)
        return px * ux + py * uy

    s_ben = s_cua(stands[ben]["lat"], stands[ben]["lon"])
    txl = [n for n in chuoi if n.startswith(f"N_TXL_{lan}_")]
    thua = [n for n in txl
            if s_cua(net["nodes"][n]["lat"], net["nodes"][n]["lon"]) > s_ben + 5.0]
    if len(thua) == len(txl):
        # Khong con nut nao -> giu nut GAN NUT NOI NHAT de chuoi van lien tuc
        # (truong hop ben 130-132: ca hai nut deu nam ngoai phia ben).
        thua = sorted(thua, key=lambda n: s_cua(net["nodes"][n]["lat"],
                                                net["nodes"][n]["lon"]))[1:]
    if thua:
        ghi_nhan.setdefault(f"{ben}/{truong}", {
            "bai_lan": lan, "bo_nut": thua, "s_ben_m": round(s_ben, 1),
            "s_nut_bo_m": [round(s_cua(net["nodes"][n]["lat"],
                                       net["nodes"][n]["lon"]), 1) for n in thua]})
    return [n for n in chuoi if n not in thua]


# ============================================================== chuoi SID
def cas_leo_bada(loai):
    """Toc do leo (CAS, kt) cua hang theo BADA `.APF` — khong dat tay.

    Dong `CD ... LO <cas_lo> <cas_hi> <mach> ...` cua file thu tuc khai thac.
    Dung lam TRAN toc do cho chang SID khong co speed_raw: tran 250 kt cua ICAO
    la SUY DIEN, con tri nay la so lieu hieu nang that (AT76 chi leo 170 kt —
    ep 250 kt thi vuot ca VMO 250 KCAS cua chinh no).
    """
    p = os.path.join(G.BADA, f"{loai}__.APF")
    with open(p, encoding="utf-8", errors="replace") as f:
        for ln in f:
            t = ln.split()
            if len(t) >= 6 and t[0] == "CD" and t[2] in ("LO", "AV", "HI"):
                return float(t[3])
    raise SystemExit(f"[LOI] khong doc duoc toc do leo BADA cua {loai}")


def chuoi_sid(proc, r, sid, loai, cao, v_cat):
    """Chuoi diem bay cua tau DI: diem roi dat + SID (phuong an khoi dau 23L).

    Tra [(ten, lon, lat, alt_ft, spd_kt, nguon), ...] — cung dinh dang
    `_gen_vvlt_2chuyen.chuoi_di`.
    """
    d23l = r["duong_chc"]["23L"]
    der = [d23l["der_lon"], d23l["der_lat"]]
    thr = [d23l["nguong_lon"], d23l["nguong_lat"]]
    chang = G.chang_cua(proc, sid)
    if not chang:
        raise SystemExit(f"[LOI] khong thay chang nao cua SID {sid}")

    # --- phuong an khoi dau: BAT BUOC ca hai dieu kien (bay 4.3 / muc 7.10)
    cf = [(pr, co) for pr, co in chang if str(pr.get("serial")) == "010"]
    hop = [(pr, co) for pr, co in cf
           if "23L" in str(pr.get("segment", ""))
           and G.haversine(co[0], der) <= 5.0]
    if len(hop) != 1:
        raise SystemExit(f"[LOI] SID {sid}: tim duoc {len(hop)} phuong an khoi "
                         f"dau 23L (phai dung 1)")
    con_lai = [(pr, co) for pr, co in chang if str(pr.get("serial")) != "010"]

    hang = r["loai_tau_bay"]["bang"][loai]["hang_nhieu_dong"]
    d_lift = CHAY_DA_M["MEDIUM" if loai == "AT76" else hang]
    hdg = G.brg(thr, der)
    lift = G.diem_xa(thr, d_lift, hdg)
    a_lift = round(cao.ft(lift[1], lift[0]) + 35.0, 0)
    ra = [("LT23LLO", lift[0], lift[1], a_lift, round(v_cat, 1),
           f"diem roi dat {d_lift:.0f} m (SUY DIEN, bay 4.3)")]

    # Tran toc do cho chang khong co speed_raw: nho hon trong hai tri
    #   250 kt duoi FL100 (ICAO Doc 4444 — SUY DIEN)
    #   toc do leo cua hang trong BADA .APF (so lieu hieu nang that)
    tran = min(250.0, cas_leo_bada(loai))
    v_1500 = 1.3 * (v_cat - 5.0) / 1.2 + 10.0   # leo qua 1.500 ft (bay 4.3)
    for i, (pr, co) in enumerate(hop + con_lai):
        a, src = G.alt_chang(pr, co)
        v = G.spd_kt(pr.get("speed_raw"))
        if v is None:
            v = min(tran, v_1500) if i == 0 else tran
        a = max(a, ra[-1][3])          # don dieu khong giam (phep kiem re tien)
        ra.append((pr["end_fix"], co[-1][0], co[-1][1], a, round(v, 0),
                   f"SID {src}"))
    return ra


# =============================================== do moc ha canh (mo phong that)
def do_moc_ha_canh(r, proc, to_hop, song_song, lam_lai, ghim_0):
    """Moc LT754 / qua nguong / cham banh cua tung to hop (STAR, loai tau bay).

    Do bang MO PHONG HEADLESS THAT, tai dung `_probe_vvlt_48chuyen.chay_mot`.
    Ket qua duoc dem vao <TEN>.calib.json; cac lan chay sau doc lai.
    """
    cu = {}
    if os.path.exists(CALIB) and not lam_lai:
        cu = G.doc(CALIB).get("to_hop", {})
    can = [k for k in to_hop if k not in cu]
    if not can:
        return cu

    lt754 = [r["fix_hoi_tu"]["lon"], r["fix_hoi_tu"]["lat"]]
    thr = [r["duong_chc"]["23R"]["nguong_lon"], r["duong_chc"]["23R"]["nguong_lat"]]
    # O che do ghim 0 ft, hai diem cuoi cua chuoi bay da duoc ha ve 0 ft (xem
    # phan dung `to_hop` trong `main`) nen AGL phai do so voi 0; neu van tru
    # cao do nguong thi AGL am dung bang tri do (202 ft) va moc cham banh bi
    # bat som (da do o VVLT-2CAP).
    thr_ft = 0.0 if ghim_0 else r["duong_chc"]["23R"]["nguong_elev_m"] * FT_PER_M
    print(f"Do moc ha canh bang mo phong that: {len(can)} to hop "
          f"({song_song} tien trinh song song)...")

    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(max_workers=max(1, song_song)) as ex:
        fut = {ex.submit(P.chay_mot, k, to_hop[k]["diem"], to_hop[k]["actype"],
                         lt754): k for k in can}
        for f in cf.as_completed(fut):
            k = fut[f]
            mau, loi = f.result()
            if loi or not mau:
                raise SystemExit(f"[LOI] do {k} that bai: {loi}")
            if to_hop[k]["tu_LT754"]:
                t754 = mau[0][0]
                d754 = P.vincenty([mau[0][2], mau[0][1]], lt754)
            else:
                t754, d754, _i, _c = P.thoi_diem_qua(mau, lt754)
            t_thr, _d, _i2, _c2 = P.thoi_diem_qua(mau, thr)
            # NOI SUY TUYEN TINH theo cao do qua moc NGUONG_CHAM_FT_AGL. Lay
            # "mau dau tien duoi nguong" (nhu ban truoc) thi moc tre toi
            # 0,25 s va vi tri lech toi 18 m o 145 kt — du de lam lenh MOVE
            # dau tien giat tau (muc kiem 3 cua bo kiem chung).
            j = next((i for i, m in enumerate(mau)
                      if m[3] - thr_ft <= NGUONG_CHAM_FT_AGL), None)
            if j is None:
                raise SystemExit(f"[LOI] {k}: tau khong xuong duoi "
                                 f"{NGUONG_CHAM_FT_AGL} ft AGL")
            if j == 0:
                cham = list(mau[0])
            else:
                a_, b_ = mau[j - 1], mau[j]
                da = (a_[3] - thr_ft) - NGUONG_CHAM_FT_AGL
                db = (b_[3] - thr_ft) - NGUONG_CHAM_FT_AGL
                f_ = 0.0 if abs(da - db) < 1e-9 else da / (da - db)
                f_ = min(1.0, max(0.0, f_))
                cham = [a_[i] + (b_[i] - a_[i]) * f_ for i in range(len(a_))]
            cu[k] = {
                "actype": to_hop[k]["actype"], "star": to_hop[k]["star"],
                "tu_LT754": to_hop[k]["tu_LT754"],
                "t_LT754_s": round(t754, 3),
                "cu_ly_cuc_tieu_LT754_m": round(d754, 1),
                "t_qua_nguong_23R_s": round(t_thr, 3),
                "t_cham_banh_s": round(cham[0], 3),
                "dt_LT754_den_nguong_s": round(t_thr - t754, 3),
                "dt_LT754_den_cham_banh_s": round(cham[0] - t754, 3),
                "lat_cham_banh": round(cham[1], 7),
                "lon_cham_banh": round(cham[2], 7),
                "alt_cham_banh_ft": round(cham[3], 2),
                "gs_cham_banh_kt": round(cham[6], 2),
                "hdg_cham_banh": round(cham[7], 2),
                "noi_suy_moc_cham_banh": True,
                "so_mau": len(mau),
            }
            print(f"  [{k}] LT754 t={t754:.1f}s -> nguong +"
                  f"{t_thr - t754:.1f}s -> cham banh (<= "
                  f"{NGUONG_CHAM_FT_AGL:.0f} ft) +{cham[0] - t754:.2f}s, "
                  f"gs {cham[6]:.0f} kt")
    json.dump({"ten": TEN, "nguon": "mo phong headless that bs.init(detached), "
               "lay mau 0,25 s; moc LT754 noi suy parabol tren d^2",
               "nguong_cham_ft_agl": NGUONG_CHAM_FT_AGL,
               "cao_do_mat_dat_ghim_0_ft": ghim_0,
               "to_hop": cu},
              open(CALIB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return cu


# ============================================================ phan bo ben
def phan_bo_ben(luot, net, r):
    """Cap ben cho tung luot theo khoang thoi gian chiem dung (muc 5).

    luot = [{'id','loai','actype','t0','t1'}] -> {'id': ben}
    """
    chi_tiet = r["phan_bo_ben"]["ben_kha_dung_cho_tau_den"]["chi_tiet"]
    ok_arr = set(r["phan_bo_ben"]["ben_kha_dung_cho_tau_den"]["danh_sach"])
    ok_dep = set(r["phan_bo_ben"]["ben_kha_dung_cho_tau_di"]["danh_sach"])
    ma_loai = {k: v["ma_icao_suy_tu_sai_canh"]
               for k, v in r["loai_tau_bay"]["bang"].items()}
    bac = {"C": 3, "D": 4, "E": 5, "F": 6}
    ban = {}                      # ben -> [(t0, t1, id), ...]
    ra = {}
    for x in sorted(luot, key=lambda z: (z["t0"], z["id"])):
        uu = UU_TIEN_ARR if x["loai"] == "ARR" else UU_TIEN_DEP
        cho = ok_arr if x["loai"] == "ARR" else ok_dep
        can = bac[ma_loai[x["actype"]]]
        # Thu tu chon: (1) NHOM ben — ben tiep xuc 1-16 truoc, ben xa 130-136
        # chi dung khi het ben tiep xuc; (2) ben IT DUOC DUNG NHAT trong nhom;
        # (3) thu tu uu tien.
        #   * (1) co ly do DO DUOC: mang dinh tuyen chi ta moi bai lan bang hai
        #     nut, va voi ben xa 130-134 chan vuong goc roi NGOAI doan nen doan
        #     noi vao ben thanh duong THANG dai 113-131 m -> lech tim bai lan
        #     thuc do duoc toi 63,0 m (VJC1378 tai ben 133). Dung ben tiep xuc
        #     thi lech lon nhat chi ~41 m, bang dung muc MAU THUAN SAN CO giua
        #     routing_network.json va taxiway_centerlines.geojson (xem
        #     GHI_CHU_VVLT_RE_VAO_BEN.md).
        #   * (2) neu chi lay "ben dau tien con trong" thi ca 24 chuyen den don
        #     vao MOT ben (khoang chiem dung cua tau den chi 20,5 s, cach nhau
        #     150 s nen mot ben la du ve ly thuyet nhung vo nghia ve khai thac).
        hop = [(0 if b.isdigit() and int(b) <= 16 else 1,
                len(ban.get(b, [])), i, b) for i, b in enumerate(uu)
               if b in cho and bac[chi_tiet[b]["ma_icao_max"]] >= can
               and not any(not (x["t1"] <= t0 or t1 <= x["t0"])
                           for t0, t1, _ in ban.get(b, []))]
        chon = min(hop)[3] if hop else None
        if chon is None:
            raise SystemExit(
                f"[LOI] KHONG DU BEN: {x['id']} ({x['loai']}, {x['actype']}, "
                f"ma {ma_loai[x['actype']]}) khong cap duoc ben trong "
                f"[{x['t0']:.0f}, {x['t1']:.0f}] s")
        ban.setdefault(chon, []).append((x["t0"], x["t1"], x["id"]))
        ra[x["id"]] = chon
    return ra, ban


# ====================================================== quy dao mat dat/pha
def mau_lan(net, chuoi, bang, stands, v0, dec, ve_ben=False):
    """Chuoi mau DAY (0,5 s) + chuoi mau da rut gon theo pha."""
    wp = C2.duong_di_chi_tiet(net, chuoi, bang, stands)
    if ve_ben and chuoi[-1].startswith("STAND_"):
        wp[-1] = (wp[-1][0], wp[-1][1], 5.0)
        if len(wp) >= 3:
            wp[-2] = (wp[-2][0], wp[-2][1], min(wp[-2][2], 8.0))
    day = integrate_path(wp, v0_kt=v0, dt=0.5, max_dec_mps2=dec)
    return day, M.rut_gon_pha(day)


# ======================================================= bo soat phan cach
def soat_phan_cach(tau, dai_m):
    """Do cu ly tam-tam tung cap tau cung o mat dat. Tra danh sach vi pham.

    tau[acid] = [(t_abs, lat, lon), ...] theo gio tuyet doi, buoc 0,5 s.
    """
    luoi = {}
    for acid, mau in tau.items():
        for t, la, lo in mau:
            ti = int(round(t))
            cu = luoi.setdefault(ti, {})
            if acid not in cu:
                cu[acid] = (la, lo)
    vi_pham = []
    for ti in sorted(luoi):
        ds = sorted(luoi[ti].items())
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, (la1, lo1) = ds[i]
                b, (la2, lo2) = ds[j]
                yeu_cau = (max(dai_m[a], dai_m[b]) + PHAN_CACH_HANG_CHO_M
                           + BIEN_SOAT_PHAN_CACH_M)
                co = math.cos(math.radians(la1))
                d = math.hypot((la2 - la1) * 111132.0,
                               (lo2 - lo1) * 111320.0 * co)
                if d < yeu_cau:
                    vi_pham.append({"t_s": ti, "a": a, "b": b,
                                    "cu_ly_m": round(d, 1),
                                    "yeu_cau_m": round(yeu_cau, 1)})
    return vi_pham


def _luoi_giay(mau):
    """[(t, lat, lon)] -> {giay_tron: (lat, lon)}, lay mau DAU TIEN moi giay.

    Dung het suc giong `soat_phan_cach` de hai phep do khong lech nhau.
    """
    cu = {}
    for t, la, lo in mau:
        ti = int(round(t))
        if ti not in cu:
            cu[ti] = (la, lo)
    return cu


def dich_thoat_cap(tau, a, b, yeu_cau, bien_s=260.0, buoc_s=2.0):
    """Luong DICH THOI GIAN quy dao cua `a` de cap (a, b) het vi pham phan cach.

    Tra danh sach [dt_am, dt_duong] — luong dich AM va DUONG NHO NHAT (giay,
    duong = `a` di TRE hon) lam cu ly tam-tam nho nhat cua cap >= `yeu_cau`.
    Huong nao khong thoat duoc trong +-`bien_s` thi khong co trong danh sach.

    VI SAO CAN HAM NAY (23/12/2026). Cap dinh vi pham sau khi them cung bo cua
    la HAI TAU DI NGUOC CHIEU TREN HAI DUONG LAN SONG SONG — do duoc:
    HVN123 bay 090,6 do tren mot nhanh TXL D25, VFC8093 bay 269,9 do tren nhanh
    kia, lech tim 0,0 m ca hai, cu ly tam-tam 73,3 m DUNG BANG cu ly thiet ke
    giua hai tim duong. O doan song song, cu ly ay KHONG phu thuoc vao lever:
    dich tau di dau thi chung van gap nhau abeam o dung 73 m, chi khac cho gap.
    Ham muc tieu vi the co mot VUNG BANG rat rong — do duoc 138 s (dich tuong
    doi tu -20 s den +118 s deu cho 70,0-74,3 m, trong khi yeu cau la 74,5 m);
    bien thoat gan nhat la -26 s va +122 s. Ca descent don (`quet`), quet doi
    (`quet_doi`) lan day nhieu loan co dinh (`nhieu_loan`) deu khong vuot noi
    vung do vi chung chi nhan nuoc di lam TOT LEN NGAY, con trong vung bang thi
    moi buoc 2 s hay 10 s deu khong doi diem so.

    Ham nay TINH TRUC TIEP bien cua vung bang tu chinh quy dao mat dat, de pha
    `nhay_thoat` nhay DUNG RA NGOAI thay vi do dam theo luoi.
    """
    la_, lb_ = _luoi_giay(tau[a]), _luoi_giay(tau[b])
    if not la_ or not lb_:
        return []

    def cu_ly_nho_nhat(k: int) -> float:
        """Cu ly nho nhat khi quy dao `a` dich di `k` giay."""
        nho = float("inf")
        for s, (la1, lo1) in la_.items():
            q = lb_.get(s + k)
            if q is None:
                continue
            co = math.cos(math.radians(la1))
            d = math.hypot((q[0] - la1) * 111132.0,
                           (q[1] - lo1) * 111320.0 * co)
            if d < nho:
                nho = d
        return nho

    ra = []
    for dau in (-1, 1):
        dt = buoc_s
        while dt <= bien_s + 1e-9:
            if cu_ly_nho_nhat(int(round(dau * dt))) >= yeu_cau:
                ra.append(dau * dt)
                break
            dt += buoc_s
    return ra


# ===================================================================== chinh
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--song-song", type=int, default=4)
    ap.add_argument("--do-lai-calib", action="store_true")
    ap.add_argument("--cao-do", choices=("0", "that"), default="0",
                    help="cao do pha MAT DAT: '0' = ghim 0 ft (MAC DINH, bat "
                         "buoc de engine vao phase GND); 'that' = bam cao do "
                         "that — tau KHONG dung yen duoc, chi de khao sat")
    args = ap.parse_args()
    ghim_0 = args.cao_do == "0"

    r = G.doc(RULES)
    pr_ = G.doc(PROBE)
    net = G.doc(G.NET)
    proc = G.doc(G.PROC)
    stands = net["stands"]
    bang = r["lan_mat_dat"]["bang_toc_do_kt"]
    C2.nap_tran_toc_goc(r)        # tran toc do doi huong lay tu HO SO LUAT
    assert r["seed"] == SEED, f"seed rules = {r['seed']}"
    assert pr_["SEED"] == SEED, f"seed probe = {pr_['SEED']}"

    dk = r["khoa_lien_dong"]
    tre_chay_da = float(dk["DK2"]["tre_s"])
    cho_tai_ben = float(dk["DK4"]["cho_tai_ben_s"])
    le_lineup = float(dk["DK1"]["le_s"])
    le_cat_ngang = float(dk["DK3"]["le_s"])
    le_chc_sach = float(dk["DK5"]["le_chc_sach_s"])
    diem_lineup = (float(dk["DK1"]["diem_lineup"]["lat"]),
                   float(dk["DK1"]["diem_lineup"]["lon"]))
    hdg_lineup = float(dk["DK1"]["diem_lineup"]["hdg_do"])
    assert abs(tre_chay_da - TRE_CHAY_DA_S) < 1e-9
    assert abs(cho_tai_ben - CHO_TAI_BEN_S) < 1e-9

    cao = CaoDo(r, net, ghim_0=ghim_0)
    ke, quanh = _ke(net)
    dai_than = {k: float(v["chieu_dai_than_m"])
                for k, v in r["loai_tau_bay"]["bang"].items()}

    # ---------------------------------------------------- danh sach chuyen
    arr_probe = pr_["chuyen"]
    assert len(arr_probe) == 24
    dep = [c for c in r["chuyen_bay"] if c["loai"] == "DEP"]
    dep.sort(key=lambda c: c["stt"])
    assert len(dep) == 24, f"phai co 24 chuyen di, dang {len(dep)}"

    # ---------------------------------- chuoi bay cua tau DEN (tai dung probe)
    to_hop = {}
    for x in arr_probe:
        diem, i754, iaf, end_fix, seg, _leo = P.chuoi_bay(
            proc, r, x["star"], x["aircraft_type"])
        if ghim_0:
            # Ha HAI DIEM CUOI (cham banh + chay xa) ve 0 ft cho KHOP voi pha
            # MOVE. Bat buoc lam o DAY chu khong chi khi viet .scn: neu hieu
            # chuan do tren chuoi ket thuc o cao do nguong (202 ft) con kich ban
            # bay ve 0 ft thi hinh thai ha thap doi, moc cham banh khong con dung
            # va tau bi TUT dung tri do ngay luc ban giao (do o VVLT-2CAP 22/12).
            for y in diem[-2:]:
                y["alt_ft"] = 0.0
        if x["thu_tu"] == 1:                 # tha NGAY tai LT754
            khoa = f"LT754-{x['khoa_to_hop']}"
            diem = diem[i754:]
            tu754 = True
        else:
            khoa = x["khoa_to_hop"]
            tu754 = False
        khoa += "-z0" if ghim_0 else "-zthat"
        x["_khoa"] = khoa
        if khoa not in to_hop:
            to_hop[khoa] = {"diem": diem, "actype": x["aircraft_type"],
                            "star": x["star"], "tu_LT754": tu754,
                            "iaf": iaf, "transition": seg}
    cal = do_moc_ha_canh(r, proc, to_hop, args.song_song,
                         args.do_lai_calib, ghim_0)

    # kiem lai tri dt cua probe (chi voi chuyen tha tai IAF)
    lech_probe = []
    for x in arr_probe:
        if x["thu_tu"] == 1:
            continue
        lech_probe.append(abs(cal[x["_khoa"]]["t_LT754_s"] - x["dt_to_LT754_s"]))
    if lech_probe and max(lech_probe) > 0.5:
        raise SystemExit(f"[LOI] moc LT754 do lai lech probe toi "
                         f"{max(lech_probe):.2f} s")

    # ------------------------------------------------- moc thoi gian tau DEN
    for x in arr_probe:
        c = cal[x["_khoa"]]
        x["_t_target"] = float(x["t_target_LT754_s"])
        x["_t_spawn"] = float(x["t_spawn_s"])
        x["_t_thr"] = x["_t_target"] + c["dt_LT754_den_nguong_s"]
        x["_t_td"] = x["_t_target"] + c["dt_LT754_den_cham_banh_s"]
        x["_p_cham"] = (c["lat_cham_banh"], c["lon_cham_banh"])
        x["_gs_cham"] = c["gs_cham_banh_kt"]
        x["_hdg_cham"] = c["hdg_cham_banh"]

    # ---------------------------------------------- ghep cap ARR <-> DEP
    cap = [{"k": i + 1, "arr": arr_probe[i], "dep": dep[i]} for i in range(24)]

    # ------------------------------------- phan bo ben (2 vong, tinh lai moc)
    khai_trien = {}

    bo_nut_thua = {}

    def tuyen_arr(ben):
        c = khai_trien_tuyen(
            net, stands[ben]["tuyen_tho"]["Route_23R_ARR_TX08"], ke, quanh,
            khai_trien)
        return loc_nut_bai_lan(net, stands, c, ben, "vet_lan_vao", bo_nut_thua)

    def tuyen_dep(ben):
        c = khai_trien_tuyen(
            net, stands[ben]["tuyen_tho"]["Route_23L_DEP"], ke, quanh,
            khai_trien)
        return loc_nut_bai_lan(net, stands, c, ben, "vet_lan_ra", bo_nut_thua)

    nho_pha = {}

    def pha_arr(ben, actype, p_cham, gs_cham, hdg_cham):
        khoa = ("ARR", ben, actype, round(p_cham[0], 6), round(p_cham[1], 6))
        if khoa in nho_pha:
            return nho_pha[khoa]
        c = tuyen_arr(ben)
        a1, a2 = C2.tach_tai(c, "N_A2_HOLD_N")
        p_ret = C2.nut(net, a1[0], stands)
        wp = [(p_cham[0], p_cham[1], gs_cham), (p_ret[0], p_ret[1], bang["RET"])]
        roll = integrate_path(wp, v0_kt=gs_cham, dt=0.5,
                              max_dec_mps2=G.DEC_ROLLOUT)
        # Chen mau t = 0 DUNG tai diem cham banh do duoc. `integrate_path` tra
        # mau dau tien o t = 0,5 s, nen neu phat chuoi tu do thi lenh MOVE dau
        # tien mo ta vi tri SAU 0,5 s di chuyen — lech so voi cho tau dang dung
        # toi 36 m o 145 kt va bi bo kiem chung tinh la "nhay vi tri".
        roll = [(0.0, p_cham[0], p_cham[1], hdg_cham, gs_cham)] + list(roll)
        vao_day, vao = mau_lan(net, a1, bang, stands, bang["RET"], G.DEC_TAXI)
        cat_day, cat = mau_lan(net, a2, bang, stands, bang["Crossing"],
                               G.DEC_TAXI, ve_ben=True)
        out = {"chuoi": c, "roll_day": roll, "roll": M.rut_gon_pha(roll),
               "vao_day": vao_day, "vao": vao, "cat_day": cat_day, "cat": cat,
               "T_roll": roll[-1][0], "T_vao": vao_day[-1][0],
               "T_cat": cat_day[-1][0]}
        nho_pha[khoa] = out
        return out

    def pha_dep(ben):
        """Pha mat dat cua tau DI: day lui + lan LIEN TUC ra diem cho + len CHC."""
        khoa = ("DEP", ben)
        if khoa in nho_pha:
            return nho_pha[khoa]
        c = tuyen_dep(ben)
        d1, d2 = C2.tach_tai(c, "N_B1_HOLD")
        ra_day, ra = mau_lan(net, d1, bang, stands, bang["Pushback"], G.DEC_TAXI)
        wp_lu = C2.duong_di_chi_tiet(net, d2, bang, stands)
        wp_lu.append((diem_lineup[0], diem_lineup[1], 5.0))
        # Bo cua LAI sau khi noi diem lineup — diem nay duoc them SAU khi
        # `duong_di_chi_tiet` da bo cua nen cu re vao truc 23L chua duoc bo.
        wp_lu = C2.lam_muot_tuyen(net, bang, wp_lu)
        lu_day = integrate_path(wp_lu, v0_kt=5.0, dt=0.5,
                                max_dec_mps2=G.DEC_TAXI)
        out = {"chuoi": c, "ra_day": ra_day, "ra": ra,
               "lu_day": lu_day, "lu": M.rut_gon_pha(lu_day),
               "T_ra": ra_day[-1][0], "T_lineup": lu_day[-1][0]}
        nho_pha[khoa] = out
        return out

    # vong 1: uoc thoi gian lan bang ben uu tien dau tien de xep lich so bo,
    # vong 2: tinh lai bang ben da cap. Hai vong la du — khoang chiem dung cua
    # tau DEN chi 20 s va cua tau DI 600 s, lech vai chuc giay khong doi ket qua.
    ben_arr, ben_dep = {}, {}
    for vong in (1, 2):
        luot = []
        for x in cap:
            a, d = x["arr"], x["dep"]
            ba = ben_arr.get(a["callsign"], UU_TIEN_ARR[0])
            bd = ben_dep.get(d["callsign"], UU_TIEN_DEP[0])
            pa = pha_arr(ba, a["aircraft_type"], a["_p_cham"],
                         a["_gs_cham"], a["_hdg_cham"])
            pd = pha_dep(bd)
            t_ben = (a["_t_td"] + pa["T_roll"] + pa["T_vao"]
                     + le_cat_ngang + pa["T_cat"])
            luot.append({"id": a["callsign"], "loai": "ARR",
                         "actype": a["aircraft_type"],
                         "t0": t_ben, "t1": t_ben + 0.5 + cho_tai_ben})
            t_b1 = (a["_t_td"] + tre_chay_da + BIEN_DK2_S
                    - BIEN_TREN_CHC_S - pd["T_lineup"] - le_lineup)
            t_roi = 0.0 if x["k"] == 1 else t_b1 - pd["T_ra"]
            luot.append({"id": d["callsign"], "loai": "DEP",
                         "actype": d["aircraft_type"],
                         "t0": t_roi - CHIEM_TRUOC_S, "t1": t_roi})
        gan, _ban = phan_bo_ben(luot, net, r)
        ben_arr = {x["arr"]["callsign"]: gan[x["arr"]["callsign"]] for x in cap}
        ben_dep = {x["dep"]["callsign"]: gan[x["dep"]["callsign"]] for x in cap}
        print(f"  vong {vong}: phan bo xong "
              f"({len(set(ben_arr.values()))} ben ARR, "
              f"{len(set(ben_dep.values()))} ben DEP)")

    # ------------------------------------------------------ lap lich tung cap
    for x in cap:
        a, d = x["arr"], x["dep"]
        x["ben_arr"] = ben_arr[a["callsign"]]
        x["ben_dep"] = ben_dep[d["callsign"]]
        x["pa"] = pha_arr(x["ben_arr"], a["aircraft_type"], a["_p_cham"],
                          a["_gs_cham"], a["_hdg_cham"])
        x["pd"] = pha_dep(x["ben_dep"])
        for ten, c in (("ARR", x["pa"]["chuoi"]), ("DEP", x["pd"]["chuoi"])):
            thieu = G.kiem_lien_tuc(net, c)
            if thieu:
                raise SystemExit(f"[LOI] tuyen {ten} cua cap {x['k']} thieu "
                                 f"canh co huong: {thieu}")
        x["v_cat"] = G.vstall_to(d["aircraft_type"]) * 1.2 + 5.0
        x["lui_som_s"] = 0.0        # tau DI: lui SOM thoi diem day lui
        x["cho_them_a2_s"] = 0.0    # tau DEN: cho THEM tai diem cho A2

    d_a2 = G.haversine([diem_lineup[1], diem_lineup[0]],
                       [net["nodes"]["N_A2_23L_CROSS"]["lon"],
                        net["nodes"]["N_A2_23L_CROSS"]["lat"]])
    th23l = math.radians(hdg_lineup)
    ux, uy = math.sin(th23l), math.cos(th23l)
    lat0 = r["duong_chc"]["23L"]["nguong_lat"]
    lon0 = r["duong_chc"]["23L"]["nguong_lon"]
    cosl = math.cos(math.radians(lat0))

    def lap_lich():
        t_sach_truoc = None
        for x in cap:
            a, d, pa, pd = x["arr"], x["dep"], x["pa"], x["pd"]
            t_td = a["_t_td"]
            # NEO NGUOC TU MOC CHAY DA. Ban truoc neo XUOI tu "toi diem cho
            # + 1 s" nen day lui som bao nhieu thi tau DUNG TREN MAT 23L bay
            # nhieu. Nay: chay da -> len CHC truoc do BIEN_TREN_CHC_S -> roi
            # diem cho truoc do dung thoi gian lan 90 m cua doan B1.
            t_roll = t_td + tre_chay_da + BIEN_DK2_S
            if t_sach_truoc is not None:
                t_roll = max(t_roll, t_sach_truoc + le_chc_sach)
            x["t_roll_dep"] = t_roll
            x["t_tren_chc"] = t_roll - BIEN_TREN_CHC_S
            x["t_lineup"] = x["t_tren_chc"] - pd["T_lineup"]
            if x["k"] == 1:
                # Tau DI DAU TIEN: day lui DUNG tai t = 0 roi lan LIEN TUC ra
                # diem cho (yeu cau nguoi dung 23/12). Thoi gian du ra duoc
                # nghi tai DIEM CHO — dung cho khai thac, khong phai tai ben.
                x["t_dep_roi_ben"] = 0.0
                x["t_b1"] = pd["T_ra"]
            else:
                x["t_b1"] = x["t_lineup"] - le_lineup - x["lui_som_s"]
                x["t_dep_roi_ben"] = x["t_b1"] - pd["T_ra"]
            x["t_cho_diem_cho"] = x["t_lineup"] - x["t_b1"]
            v_mps = x["v_cat"] * 0.514444
            hang = r["loai_tau_bay"]["bang"][d["aircraft_type"]]["hang_nhieu_dong"]
            d_lift = CHAY_DA_M["MEDIUM" if d["aircraft_type"] == "AT76" else hang]
            x["t_qua_a2"] = t_roll + (2.0 * min(d_lift, d_a2) / v_mps
                                      + max(0.0, d_a2 - d_lift) / v_mps)
            x["t_ret"] = t_td + pa["T_roll"]
            x["t_a2"] = x["t_ret"] + pa["T_vao"]
            # DK3 chi dat CAN DUOI; cho them tai A2 la lever giai xung dot lan
            # (doi duong lan quang dang) — khong vi pham khoa nao.
            x["t_cross"] = (max(x["t_qua_a2"] + le_cat_ngang, x["t_a2"] + 1.0)
                            + x["cho_them_a2_s"])
            x["t_ben"] = x["t_cross"] + pa["T_cat"]
            x["t_del"] = x["t_ben"] + 0.5 + cho_tai_ben
            # DK5: moc tau DEN roi han mat duong 23L (tinh tu hinh hoc that)
            nua = RONG_CHC_M / 2.0 + dai_than[a["aircraft_type"]] / 2.0
            t_sach = None
            for s in x["pa"]["cat_day"]:
                dy = (s[1] - lat0) * 111132.0
                dx = (s[2] - lon0) * 111320.0 * cosl
                if (-nua <= dx * ux + dy * uy <= 4000.0 + nua
                        and abs(-dx * uy + dy * ux) <= nua):
                    t_sach = x["t_cross"] + s[0]
            x["t_23L_sach"] = t_sach
            t_sach_truoc = t_sach

    def quy_dao_mat_dat():
        """{acid: [(t_abs, lat, lon)]} day 0,5 s, da dien cac pha dung cho."""
        ra = {}
        for x in cap:
            a, d, pa, pd = x["arr"], x["dep"], x["pa"], x["pd"]
            dsa = [(x["t_ret"] - pa["T_roll"] + s[0], s[1], s[2])
                   for s in pa["roll_day"]]   # = t_td + s[0]
            dsa += [(x["t_ret"] + s[0], s[1], s[2]) for s in pa["vao_day"]]
            # dung cho tai N_A2_HOLD_N
            p = pa["vao_day"][-1]
            t = x["t_a2"]
            while t < x["t_cross"]:
                dsa.append((t, p[1], p[2]))
                t += 0.5
            dsa += [(x["t_cross"] + s[0], s[1], s[2]) for s in pa["cat_day"]]
            p = pa["cat_day"][-1]
            t = x["t_ben"]
            while t <= x["t_del"]:
                dsa.append((t, p[1], p[2]))
                t += 0.5
            ra[a["callsign"]] = dsa

            dsd = [(x["t_dep_roi_ben"] + s[0], s[1], s[2]) for s in pd["ra_day"]]
            p = pd["ra_day"][-1]
            t = x["t_b1"]
            while t < x["t_lineup"]:
                dsd.append((t, p[1], p[2]))
                t += 0.5
            dsd += [(x["t_lineup"] + s[0], s[1], s[2]) for s in pd["lu_day"]]
            t = x["t_tren_chc"]
            while t <= x["t_roll_dep"]:
                dsd.append((t, diem_lineup[0], diem_lineup[1]))
                t += 0.5
            ra[d["callsign"]] = dsd
        return ra

    dai_acid = {}
    for x in cap:
        dai_acid[x["arr"]["callsign"]] = dai_than[x["arr"]["aircraft_type"]]
        dai_acid[x["dep"]["callsign"]] = dai_than[x["dep"]["aircraft_type"]]

    lap_lich()
    dep_cs = {x["dep"]["callsign"]: x for x in cap}
    arr_cs = {x["arr"]["callsign"]: x for x in cap}
    vong_giai, tot_nhat = 0, None
    while vong_giai <= 150:
        vp = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
        if tot_nhat is None or len(vp) < tot_nhat[0]:
            tot_nhat = (len(vp),
                        {cs: x["lui_som_s"] for cs, x in dep_cs.items()},
                        {cs: x["cho_them_a2_s"] for cs, x in arr_cs.items()})
        if vong_giai == 0:
            print(f"  phan cach truoc khi giai: {len(vp)} mau-giay vi pham")
        if not vp:
            break
        # Lui SOM thoi diem day lui cua MOI tau DI co lien quan (tau DEN bi
        # probe ghim cung nen khong duoc dich; tau DI cung khong lui MUON duoc
        # vi han chay da da bi DK2 ghim — chi con huong lui SOM). Moi vong 10 s.
        # Noi rong: moi vong dong lever cua MOI tau co lien quan — lever cua
        # tau DEN (cho them tai A2) truoc, lever cua tau DI (lui som day lui)
        # chi dung khi tau DEN da kich tran. Da thu bien the "moi cap chi dong
        # mot lever": hoi tu te hon (24 mau-giay vi pham thay vi 6).
        doi = False
        for cs in sorted({c for v in vp for c in (v["a"], v["b"])}):
            x = arr_cs.get(cs)
            if x is not None and x["cho_them_a2_s"] < CHO_THEM_TOI_DA_S:
                x["cho_them_a2_s"] += BUOC_LUI_SOM_S
                doi = True
                continue
            x = dep_cs.get(cs)
            if x is not None and x["lui_som_s"] < LUI_SOM_TOI_DA_S:
                x["lui_som_s"] += BUOC_LUI_SOM_S
                doi = True
        if not doi:
            break
        lap_lich()
        vong_giai += 1
    # giu phuong an it vi pham nhat trong cac vong da thu
    for cs, v in tot_nhat[1].items():
        dep_cs[cs]["lui_som_s"] = v
    for cs, v in tot_nhat[2].items():
        arr_cs[cs]["cho_them_a2_s"] = v
    lap_lich()

    # ---- VA CUC BO: vong lap dong deu o tren hoi tu ve 6 mau-giay vi pham roi
    # dung (mot cap: tau DEN cap 1 voi tau DI cap 6, thieu 11,0 m). Pha nay quet
    # TOAN DAI lever cua rieng tung tau con dinh vi pham — re vi moi lan thu chi
    # ton mot lan lap lich + mot lan soat.
    # >> BUOC QUET TINH (them 23/12 cung voi cung bo cua): quet TOAN DAI o buoc
    #    10 s co the dung o mot cuc bo, va do CHINH LA dieu da xay ra khi cung
    #    bo cua lam thoi gian lan doi vai giay: HVN1346/HVN307 ket o 8 mau-giay
    #    (thieu 8,0 m). Nen sau khi het cai thien o buoc 10 s, quet lai o buoc
    #    `BUOC_QUET_TINH_S` (2 s) quanh TOAN DAI cho DUNG nhung tau con dinh vi
    #    pham. Chi doi NHIP quet, khong doi bat ky tieu chi nao.
    # Diem cua mot phuong an: (so mau-giay vi pham, TONG CU LY THIEU). Thanh
    # phan thu hai la BAT BUOC — neu chi dem so mau-giay thi ham muc tieu bang
    # phang tren tung mang lon, coordinate descent ket ngay o cuc bo (do duoc
    # 23/12: ket o 5 mau-giay thieu 2,2-5,7 m du da quet toan dai o buoc 2 s).
    # Tong cu ly thieu cho huong di ngay ca khi so mau-giay khong doi.
    def diem_vp(vp):
        return (len(vp), round(sum(v["yeu_cau_m"] - v["cu_ly_m"] for v in vp), 4))

    def quet(buoc_s: float, so_vong: int, cam=frozenset()) -> bool:
        """Coordinate descent tren tung lever. `cam` = cac tau KHONG duoc dong
        (dung sau pha `go_cap` de descent khong keo nguoc lai dung diem cu)."""
        da_doi = False
        for _ in range(so_vong):
            vp = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
            if not vp:
                return True
            s_dau = diem_vp(vp)
            dem = collections.Counter(c for v in vp for c in (v["a"], v["b"]))
            da_tot = False
            for cs, _n in dem.most_common():
                if cs in cam:
                    continue
                la_arr = cs in arr_cs
                x = arr_cs.get(cs) or dep_cs.get(cs)
                if x is None:
                    continue
                khoa = "cho_them_a2_s" if la_arr else "lui_som_s"
                tran = CHO_THEM_TOI_DA_S if la_arr else LUI_SOM_TOI_DA_S
                tot_s, tot_v = s_dau, x[khoa]
                v = 0.0
                while v <= tran + 1e-9:
                    x[khoa] = v
                    lap_lich()
                    s = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
                    if s < tot_s:
                        tot_s, tot_v = s, v
                    if s[0] == 0:
                        break
                    v += buoc_s
                x[khoa] = tot_v
                lap_lich()
                if tot_s < s_dau:
                    da_tot = da_doi = True
                    print(f"  va cuc bo (buoc {buoc_s:.0f} s): {cs} {khoa} = "
                          f"{tot_v:.0f} s -> {tot_s[0]} mau-giay vi pham, "
                          f"tong thieu {tot_s[1]:.1f} m")
                    break
            if not da_tot:
                break
        return da_doi

    # >> QUET DOI (them 23/12): khi quet tung lever MOT da het cai thien ma van
    #    con vi pham thi diem dang ket la CUC BO cua coordinate descent — hai
    #    lever cua cung mot cap phai doi DONG THOI moi thoat. Da do: dung o 5
    #    mau-giay / tong thieu 13,5 m voi quet don, quet doi giai het. Chi quet
    #    doi cho DUNG hai tau dinh vi pham nhieu nhat nen chi phi co han
    #    (43 x 43 lan lap lich, ~0,08 s moi lan).
    def quet_doi(buoc_s: float) -> bool:
        vp = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
        if not vp:
            return True
        dem = collections.Counter(c for v in vp for c in (v["a"], v["b"]))
        cap_cs = [cs for cs, _ in dem.most_common()
                  if cs in arr_cs or cs in dep_cs][:2]
        if len(cap_cs) < 2:
            return False
        ox = []
        for cs in cap_cs:
            la_arr = cs in arr_cs
            ox.append((arr_cs.get(cs) or dep_cs.get(cs),
                       "cho_them_a2_s" if la_arr else "lui_som_s",
                       CHO_THEM_TOI_DA_S if la_arr else LUI_SOM_TOI_DA_S))
        s_dau = diem_vp(vp)
        tot_s, tot_v = s_dau, tuple(x[0][x[1]] for x in ox)
        v0 = 0.0
        while v0 <= ox[0][2] + 1e-9:
            ox[0][0][ox[0][1]] = v0
            v1 = 0.0
            while v1 <= ox[1][2] + 1e-9:
                ox[1][0][ox[1][1]] = v1
                lap_lich()
                s = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
                if s < tot_s:
                    tot_s, tot_v = s, (v0, v1)
                if s[0] == 0:
                    break
                v1 += buoc_s
            if tot_s[0] == 0:
                break
            v0 += buoc_s
        for x, v in zip(ox, tot_v, strict=True):
            x[0][x[1]] = v
        lap_lich()
        print(f"  quet doi (buoc {buoc_s:.0f} s) tren {cap_cs}: tot nhat "
              + ", ".join(f"{cs} {x[1]} = {v:.0f} s"
                          for cs, x, v in zip(cap_cs, ox, tot_v, strict=True))
              + f" -> {tot_s[0]} mau-giay vi pham, tong thieu {tot_s[1]:.1f} m"
              + ("" if tot_s < s_dau else "  (KHONG cai thien)"))
        return tot_s < s_dau

    # >> KHOI DONG LAI CO HE THONG — basin hopping TAT DINH (them 23/12).
    #    Ca descent don lan quet doi deu chi nhan nuoc di LAM TOT LEN NGAY nen
    #    khong vuot duoc cao nguyen: do duoc, quet doi TOAN DAI 0..420 x 0..420
    #    cua HVN123/VFC8093 khong tim ra diem nao duoi (5 mau-giay, 13,5 m).
    #    Pha nay NHIEU LOAN co chu dich lever cua tau dinh vi pham nhieu nhat
    #    roi chay lai descent, va chi GIU neu diem toan cuc tot hon. Day so
    #    nhieu loan co dinh -> khong co ngau nhien, moi may cho cung ket qua.
    def chup():
        return ({cs: x["lui_som_s"] for cs, x in dep_cs.items()},
                {cs: x["cho_them_a2_s"] for cs, x in arr_cs.items()})

    def phuc_hoi(snap):
        for cs, v in snap[0].items():
            dep_cs[cs]["lui_som_s"] = v
        for cs, v in snap[1].items():
            arr_cs[cs]["cho_them_a2_s"] = v
        lap_lich()

    def nhieu_loan(buoc_nhieu: float, so_tau: int) -> None:
        """Cong `buoc_nhieu` vao lever cua `so_tau` tau dinh vi pham nhieu nhat."""
        vp = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
        dem = collections.Counter(c for v in vp for c in (v["a"], v["b"]))
        n = 0
        for cs, _ in dem.most_common():
            la_arr = cs in arr_cs
            x = arr_cs.get(cs) or dep_cs.get(cs)
            if x is None:
                continue
            khoa = "cho_them_a2_s" if la_arr else "lui_som_s"
            tran = CHO_THEM_TOI_DA_S if la_arr else LUI_SOM_TOI_DA_S
            x[khoa] = (x[khoa] + buoc_nhieu) % (tran + buoc_nhieu)
            n += 1
            if n >= so_tau:
                break
        lap_lich()

    def quet_rong(buoc_s: float) -> bool:
        """Quet lever cua TAT CA 48 tau, khong chi cac tau DANG vi pham.

        `quet` / `quet_doi` / `nhieu_loan` deu lay ung vien tu
        `dem.most_common()`, tuc chi cac tau DANG nam trong tap vi pham. Khi
        diem ket chi con MOT cap thi tap ay chi co hai tau, va descent bi nhot
        trong mot khong gian 2 chieu — ke ca khi nut that nam o lever cua mot
        tau thu ba dang khong vi pham gi.

        Pha nay quet TOAN BO 48 lever o buoc tho, de tra loi dut diem cau hoi
        "ket vi tim kiem yeu hay vi lan can mot-lever da can kiet": neu khong
        mot nuoc di don nao tren bat ky lever nao cai thien duoc diem so thi
        diem ket la cuc bo THAT cua lan can mot-lever, khong phai hau qua cua
        viec thu hep tap ung vien.
        """
        vp = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
        if not vp:
            return True
        tot_s, tot = diem_vp(vp), None
        for cs in sorted(set(arr_cs) | set(dep_cs)):
            la_arr = cs in arr_cs
            x = arr_cs.get(cs) or dep_cs.get(cs)
            khoa = "cho_them_a2_s" if la_arr else "lui_som_s"
            tran = CHO_THEM_TOI_DA_S if la_arr else LUI_SOM_TOI_DA_S
            cu = x[khoa]
            v = 0.0
            while v <= tran + 1e-9:
                x[khoa] = v
                lap_lich()
                s = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
                if s < tot_s:
                    tot_s, tot = s, (cs, khoa, v)
                if s[0] == 0:
                    break
                v += buoc_s
            x[khoa] = cu
            lap_lich()
            if tot_s[0] == 0:
                break
        if tot is None:
            print(f"  quet rong (buoc {buoc_s:.0f} s): da thu ca 48 lever, "
                  f"KHONG nuoc di don nao cai thien")
            return False
        x = arr_cs.get(tot[0]) or dep_cs.get(tot[0])
        x[tot[1]] = tot[2]
        lap_lich()
        print(f"  quet rong (buoc {buoc_s:.0f} s): {tot[0]} {tot[1]} = "
              f"{tot[2]:.0f} s -> {tot_s[0]} mau-giay / {tot_s[1]:.1f} m")
        return True

    # >> GO LEVER (them 23/12 cung voi cung bo cua) — pha RE NHAT va cung la
    #    pha da go dung diem ket. Xem docstring ngay duoi.
    def go_lever() -> bool:
        """Ha nhung lever KHONG CON CAN xuong thap, giu neu diem so khong XAU di.

        VI SAO BAT BUOC PHAI CO. `quet` / `quet_doi` / `nhieu_loan` deu chi dong
        lever cua cac tau DANG nam trong tap vi pham. Cac vong truoc do (vong
        dong deu o dau, quet doi, nhieu loan) de lai nhung do tre LON tren
        nhung tau GIO DA HET vi pham — va dung vi da het vi pham nen khong pha
        nao xet lai chung nua. Do tre thua ay bop chet khong gian tim kiem:
        descent "ket o cuc bo" thuc ra la ket o cuc bo cua mot KHONG GIAN DA BI
        THU HEP, khong phai cuc bo cua bai toan.

        Do duoc 23/12 tren dung diem ket sau khi them cung bo cua (5 mau-giay /
        13,5 m, cap HVN123/VFC8093 — hai tau di nguoc chieu tren hai duong lan
        song song, xem `dich_thoat_cap`): HVN307 dang giu 146 s, VJC1282 60 s,
        VJC863 20 s, CSN373 10 s. Ha HET ve 0 thi diem so KHONG DOI (van 5
        mau-giay / 13,5 m) — tuc chung hoan toan thua. Ngay sau do descent
        thuong o buoc 10 s tim ra VFC8093 = 50 s cho DUNG 0 vi pham.

        Nhan `s <= s0` (BANG cung nhan) la co y: muc dich khong phai ha diem so
        ma la TRA LAI BIEN DO cho cac lever de descent co cho ma di.
        """
        s0 = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
        doi = False
        for cs in sorted(set(arr_cs) | set(dep_cs)):
            la_arr = cs in arr_cs
            x = arr_cs.get(cs) or dep_cs.get(cs)
            khoa = "cho_them_a2_s" if la_arr else "lui_som_s"
            cu = x[khoa]
            if cu <= 0.0:
                continue
            for v in (0.0, cu / 3.0, cu / 2.0, 2.0 * cu / 3.0):
                x[khoa] = v
                lap_lich()
                s = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
                if s <= s0:
                    print(f"  go lever: {cs} {khoa} {cu:.0f} -> {v:.0f} s "
                          f"(diem so {s[0]} mau-giay / {s[1]:.1f} m)")
                    s0, doi = s, True
                    break
                x[khoa] = cu
            else:
                lap_lich()          # khong nhan tri nao: dung lai lich cu
        return doi

    # >> NHAY THOAT VUNG BANG (them 23/12 cung voi cung bo cua). Xem docstring
    #    `dich_thoat_cap`: cap con ket la hai tau di NGUOC CHIEU tren hai duong
    #    lan SONG SONG, cu ly abeam bang dung cu ly hai tim duong nen ham muc
    #    tieu bang phang suot 138 s. Pha nay tinh bien vung bang roi NHAY DUNG
    #    ra ngoai, sau do chay descent de va cac vi pham moi phat sinh; chi GIU
    #    khi diem TOAN CUC tot hon (khong bao gio lam xau di).
    #    HAI CHI TIET BAT BUOC, deu do duoc o lan thu dau:
    #     1. Phai GHIM (`cam`) lever vua nhay trong luc va. Khong ghim thi
    #        `quet` quet lai dung lever ay — tau nay van con trong tap vi pham
    #        (voi mot tau KHAC) nen descent keo no ve dung diem cu, va cu 4 nuoc
    #        nhay deu bi hoan tac: do duoc HVN123 54 -> 80 -> descent tra ve 52,
    #        VFC8093 18 -> 44 -> descent tra ve 46, ca hai lai ra 5 mau-giay /
    #        13,5 m. Ghim roi thi descent buoc phai va bang lever cua TAU KHAC.
    #     2. Phai nhay VUOT bien mot doan. Ngay tai bien, cu ly chi vua cham
    #        yeu cau (do duoc 78,6 m / yeu cau 77,5 m); vuot them 4-20 s thi vao
    #        vung 80,9-84,6 m, du cho descent xe dich cac tau khac.
    def nhay_thoat() -> bool:
        vp = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
        if not vp:
            return False
        v0 = max(vp, key=lambda v: v["yeu_cau_m"] - v["cu_ly_m"])
        tau = quy_dao_mat_dat()
        s_dau, nen = diem_vp(vp), chup()
        tot_s, tot_snap = s_dau, nen
        for cs, kia in ((v0["a"], v0["b"]), (v0["b"], v0["a"])):
            la_arr = cs in arr_cs
            x = arr_cs.get(cs) or dep_cs.get(cs)
            if x is None:
                continue
            khoa = "cho_them_a2_s" if la_arr else "lui_som_s"
            tran = CHO_THEM_TOI_DA_S if la_arr else LUI_SOM_TOI_DA_S
            # ARR: cong vao `cho_them_a2_s` => cat_day TRE di dung chung ay giay.
            # DEP: cong vao `lui_som_s`     => ra_day  SOM  di dung chung ay giay.
            huong = 1.0 if la_arr else -1.0
            for d_tr in dich_thoat_cap(tau, cs, kia, v0["yeu_cau_m"]):
                for them in (0.0, 10.0):
                    v = x[khoa] + (d_tr + math.copysign(them, d_tr)) * huong
                    if v < -1e-9 or v > tran + 1e-9:
                        continue
                    phuc_hoi(nen)
                    x[khoa] = v
                    lap_lich()
                    # Chi va o buoc THO (10 s): pha nay la LUOI AN TOAN, chay
                    # sau `go_lever`. Da do 23/12 rang va o buoc 2 s cho moi
                    # nuoc nhay ton >13 phut CPU ma khong go duoc diem ket —
                    # viec go duoc la cua `go_lever`, khong phai cua pha nay.
                    quet(BUOC_LUI_SOM_S, 2, cam=frozenset({cs}))
                    s = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
                    print(f"  nhay thoat: {cs} {khoa} {x[khoa]:.0f} s "
                          f"(dich quy dao {d_tr + math.copysign(them, d_tr):+.0f} "
                          f"s, ghim trong luc va) -> {s[0]} mau-giay / "
                          f"{s[1]:.1f} m" + ("  GIU" if s < tot_s else "  BO"))
                    if s < tot_s:
                        tot_s, tot_snap = s, chup()
                    if tot_s[0] == 0:
                        break
                if tot_s[0] == 0:
                    break
            if tot_s[0] == 0:
                break
        phuc_hoi(tot_snap)
        return tot_s < s_dau

    quet(BUOC_LUI_SOM_S, 4)
    if soat_phan_cach(quy_dao_mat_dat(), dai_acid):
        quet(BUOC_QUET_TINH_S, 24)
    # GO LEVER roi descent lai — tra bien do cho cac lever thua truoc khi ket
    # luan la "ket o cuc bo" (xem docstring `go_lever`).
    for _ in range(3):
        if not soat_phan_cach(quy_dao_mat_dat(), dai_acid):
            break
        if not go_lever():
            break
        quet(BUOC_LUI_SOM_S, 4)
        if soat_phan_cach(quy_dao_mat_dat(), dai_acid):
            quet(BUOC_QUET_TINH_S, 8)
    # QUET RONG: mo tap ung vien ra ca 48 lever (xem docstring `quet_rong`).
    for _ in range(8):
        if not soat_phan_cach(quy_dao_mat_dat(), dai_acid):
            break
        if not quet_rong(BUOC_LUI_SOM_S):
            break
        quet(BUOC_QUET_TINH_S, 4)
    for _ in range(3):
        if not soat_phan_cach(quy_dao_mat_dat(), dai_acid):
            break
        if not quet_doi(BUOC_LUI_SOM_S):
            break
        quet(BUOC_QUET_TINH_S, 8)
    for _ in range(2):
        if not soat_phan_cach(quy_dao_mat_dat(), dai_acid):
            break
        if not nhay_thoat():
            break
    tot_tc = (diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid)), chup())
    for buoc_nhieu, so_tau in NHIEU_LOAN:
        if tot_tc[0][0] == 0:
            break
        phuc_hoi(tot_tc[1])
        nhieu_loan(buoc_nhieu, so_tau)
        quet(BUOC_LUI_SOM_S, 4)
        quet(BUOC_QUET_TINH_S, 8)
        s = diem_vp(soat_phan_cach(quy_dao_mat_dat(), dai_acid))
        giu = s < tot_tc[0]
        print(f"  khoi dong lai (+{buoc_nhieu:.0f} s cho {so_tau} tau): "
              f"{s[0]} mau-giay / {s[1]:.1f} m"
              + ("  GIU" if giu else f"  BO (giu {tot_tc[0][0]} / "
                                     f"{tot_tc[0][1]:.1f} m)"))
        if giu:
            tot_tc = (s, chup())
    phuc_hoi(tot_tc[1])

    vi_pham = soat_phan_cach(quy_dao_mat_dat(), dai_acid)
    print(f"  bo soat phan cach: {vong_giai} vong giai, "
          f"{len(vi_pham)} mau-giay con vi pham")

    # ------------------------------------------------------------- viet .scn
    L = []
    A = L.append
    A("# @meta-start")
    A("# @title: VVLT 48 chuyen — 24 ha 23R (LT754, 150 s) / 24 cat 23L")
    A("# @tags: VVLT, 23R-23L, LT754, TX08, 48chuyen, SID-9M, STAR-9P, "
      "MOVE-thich-ung, cao-do-that")
    A(f"# @desc: 24 chuyen den qua LT754 gian cach "
      f"{pr_['gian_cach_tai_LT754_s']:.0f} s (T_base {pr_['T_base']:.0f} s, "
      f"thu tu va t_spawn lay nguyen tu buoc 2 — .probe.json), 24 chuyen di "
      f"cat canh 23L theo SID *9M. Khoa lien dong DK1-DK5. Pha mat dat "
      + ("ghim 0 ft (bat buoc: engine chi vao phase GND khi alt <= 1 ft)."
         if ghim_0 else
         "bam cao do that (23L 60,2->46,8 m; 28 ben 45,6-57,3 m) — CHE DO KHAO "
         "SAT, tau khong dung yen duoc tai ben."))
    A("# @desc: Cau hinh LT2_C2_23R_ARR_23L_DEP (ConOps V4). CHC 23R thuoc pha "
      "quy hoach 2CHC_BAC — chua xay. Doan ha cuoi IAP, cao do hai dau 23R, "
      "phan bo ben va cach ghep cap la GIA TRI SUY DIEN (xem can_xac_nhan "
      "trong vvlt_48chuyen_rules.json va .plan.json). "
      "Decision-support / Non-operational.")
    A("# @meta-end")
    A(f"# {TEN} — sinh boi _gen_vvlt_48chuyen_23R23L.py (tat dinh, seed {SEED})")
    A("00:00:00.00>DTMULT 1")
    A("00:00:00.00>CDMETHOD STATEBASED")
    A("00:00:00.00>RESO OFF")

    plan_cap = []
    for x in cap:
        a, d, pa, pd = x["arr"], x["dep"], x["pa"], x["pd"]
        acid_a, acid_d = a["callsign"], d["callsign"]
        loai_a, loai_d = a["aircraft_type"], d["aircraft_type"]
        diem = to_hop[a["_khoa"]]["diem"]

        # ---------------- tau DEN: tha tai IAF (hoac LT754) + bay IAP ---------
        tha = a["trang_thai_tha"]
        A(f"{G.fmt_t(a['_t_spawn'])}>CRE {acid_a},{loai_a},{tha['lat']:.7f},"
          f"{tha['lon']:.7f},{tha['hdg_do']:.1f},{tha['alt_ft']:.0f},"
          f"{tha['ias_kt']:.0f}")
        # ADDWPT/LNAV/VNAV phat CUNG MOC GIO voi CRE — dung y nhu bo do
        # buoc 2 va bo hieu chuan (`_probe_vvlt_48chuyen.viet_scn`). Ban truoc
        # phat o +1,0 s: tau bay 1 s khong co LNAV/VNAV, va voi STAR NIXIV 9P
        # (co kep cao do tha, hinh thai xuong do ToD quyet dinh) do tre do
        # KHONG duoc hap thu — do duoc ca 5 tau NIXIV 9P qua LT754 cham dung
        # 1,00 s so voi tri `dt` da hieu chuan, keo theo lenh MOVE dau tien
        # giat tau 37-45 m. Cac lenh cung moc gio chay theo thu tu trong file,
        # va `sorted` cua Python la on dinh nen CRE van di truoc.
        for y in diem[1:]:
            A(f"{G.fmt_t(a['_t_spawn'])}>ADDWPT {acid_a} "
              f"{y['lat']:.7f},{y['lon']:.7f} {y['alt_ft']:.0f} "
              f"{y['spd_kt']:.0f}")
        A(f"{G.fmt_t(a['_t_spawn'])}>LNAV {acid_a} ON")
        A(f"{G.fmt_t(a['_t_spawn'])}>VNAV {acid_a} ON")

        # ---------------- tau DI: day lui + lan ra toi diem cho B1 ------------
        p0 = C2.nut(net, pd["chuoi"][0], stands)
        # Huong mui luc CRE = huong DI CHUYEN cua lenh MOVE dau tien, khong phai
        # `day_lui_huong_mui` cua ben. Mo hinh MOVE keo tau DI TOI doc polyline
        # nen huong mui luon la huong di chuyen; lay huong mui SAU khi day lui
        # xong lam huong CRE tao ra buoc nhay 90-176 do ngay o lenh MOVE dau
        # tien (do duoc 23/12: HVN1231 lat 175,8 do tai t = 0,55 s).
        hdg_day = pd["ra"][0][3]
        A(f"{G.fmt_t(x['t_dep_roi_ben'])}>CRE {acid_d},{loai_d},{p0[0]:.7f},"
          f"{p0[1]:.7f},{hdg_day:.1f},{cao.pha_ft(p0[0], p0[1]):.0f},0")
        A(f"{G.fmt_t(x['t_dep_roi_ben'] + 0.5)}>SPD {acid_d} "
          f"{bang['Pushback']}")
        L.extend(M.lenh_move_cao(acid_d, pd["ra"], x["t_dep_roi_ben"],
                                 cao.pha_ft, G.fmt_t))
        L.extend(M.lenh_dung_cao(acid_d, pd["ra"][-1], x["t_b1"] + 0.5,
                                 cao.pha_ft, G.fmt_t))

        # ---------------- DK1: lineup 23L ------------------------------------
        L.extend(M.lenh_move_cao(acid_d, pd["lu"], x["t_lineup"],
                                 cao.pha_ft, G.fmt_t))
        A(f"{G.fmt_t(x['t_tren_chc'] + 0.5)}>MOVE {acid_d},"
          f"{diem_lineup[0]:.7f},{diem_lineup[1]:.7f},"
          f"{cao.pha_ft(*diem_lineup):.0f},{hdg_lineup:.1f},0.0")

        # ---------------- tau DEN: chay xa + thoat ly + vao cho A2 ------------
        A(f"{G.fmt_t(a['_t_td'])}>DELRTE {acid_a}")
        L.extend(M.lenh_move_cao(acid_a, pa["roll"], a["_t_td"],
                                 cao.pha_ft, G.fmt_t))
        L.extend(M.lenh_move_cao(acid_a, pa["vao"], x["t_ret"],
                                 cao.pha_ft, G.fmt_t))
        L.extend(M.lenh_dung_cao(acid_a, pa["vao"][-1], x["t_a2"] + 0.5,
                                 cao.pha_ft, G.fmt_t))

        # ---------------- DK2 + DK5: tau DI chay da theo SID -------------------
        bay_di = chuoi_sid(proc, r, d["phuong_thuc_vvlt"], loai_d, cao,
                           x["v_cat"])
        t_roll = x["t_roll_dep"]
        A(f"{G.fmt_t(t_roll)}>ADDWPT {acid_d} FLYOVER")
        for ten, lon, lat, alt, spd, _src in bay_di:
            A(f"{G.fmt_t(t_roll)}>ADDWPT {acid_d} {lat:.7f},{lon:.7f} "
              f"{alt:.0f} {spd:.0f}")
        A(f"{G.fmt_t(t_roll)}>ADDWPT {acid_d} FLYBY")
        A(f"{G.fmt_t(t_roll)}>LNAV {acid_d} ON")
        A(f"{G.fmt_t(t_roll)}>VNAV {acid_d} ON")
        A(f"{G.fmt_t(t_roll)}>SPD {acid_d} {x['v_cat']:.0f}")
        A(f"{G.fmt_t(t_roll + 20.0)}>VNAV {acid_d} ON")

        # ---------------- DK3: tau DEN cat ngang 23L --------------------------
        L.extend(M.lenh_move_cao(acid_a, pa["cat"], x["t_cross"],
                                 cao.pha_ft, G.fmt_t))
        L.extend(M.lenh_dung_cao(acid_a, pa["cat"][-1], x["t_ben"] + 0.5,
                                 cao.pha_ft, G.fmt_t))
        # ---------------- DK4 -------------------------------------------------
        A(f"{G.fmt_t(x['t_del'])}>DEL {acid_a}")

        plan_cap.append({
            "cap": x["k"], "arr": acid_a, "dep": acid_d,
            "loai_arr": loai_a, "loai_dep": loai_d,
            "star": a["star"], "iap_transition": a["transition"],
            "sid": d["phuong_thuc_vvlt"],
            "ben_arr": x["ben_arr"], "ben_dep": x["ben_dep"],
            "t_dep_roi_ben_s": round(x["t_dep_roi_ben"], 1),
            "t_dep_cho_tai_diem_cho_s": round(x["t_cho_diem_cho"], 1),
            "t_dep_tren_mat_23L_truoc_chay_da_s": BIEN_TREN_CHC_S,
            "t_dep_toi_B1_s": round(x["t_b1"], 1),
            "t_arr_spawn_s": round(a["_t_spawn"], 1),
            "t_arr_qua_LT754_s": round(a["_t_target"], 1),
            "t_arr_qua_nguong_23R_s": round(a["_t_thr"], 1),
            "t_dep_lineup_23L_s": round(x["t_lineup"], 1),
            "t_dep_tren_CHC_s": round(x["t_tren_chc"], 1),
            "t_arr_cham_banh_s": round(a["_t_td"], 1),
            "t_dep_chay_da_s": round(x["t_roll_dep"], 1),
            "t_dep_qua_diem_cat_A2_s": round(x["t_qua_a2"], 1),
            "t_arr_cat_ngang_s": round(x["t_cross"], 1),
            "t_arr_roi_han_23L_s": (None if x["t_23L_sach"] is None
                                    else round(x["t_23L_sach"], 1)),
            "t_arr_toi_ben_s": round(x["t_ben"], 1),
            "t_arr_bien_mat_s": round(x["t_del"], 1),
            "diem_tha_arr": a["diem_tha"],
            "lui_som_day_lui_s": x["lui_som_s"],
            "cho_them_tai_A2_s": x["cho_them_a2_s"],
            "so_nut_arr": len(pa["chuoi"]), "so_nut_dep": len(pd["chuoi"]),
            "cao_do_ben_arr_ft": round(cao.ft(stands[x["ben_arr"]]["lat"],
                                              stands[x["ben_arr"]]["lon"]), 1),
            "cao_do_ben_dep_ft": round(cao.ft(stands[x["ben_dep"]]["lat"],
                                              stands[x["ben_dep"]]["lon"]), 1),
        })

    def gio(ln):
        h, m, s = ln.split(">", 1)[0].split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)

    # QUAY MUI TAI CHO tai cac moc ban giao giua hai chuoi MOVE — xem
    # _bo_cua_lan.chen_quay_tai_cho. Phai lam SAU khi da co du lenh.
    quay_tai_cho = []
    L = BC.chen_quay_tai_cho(L, G.fmt_t, bao_cao=quay_tai_cho)

    dau = [ln for ln in L if ln.startswith("#")]
    than = sorted([ln for ln in L if not ln.startswith("#")], key=gio)
    os.makedirs(os.path.dirname(SCN), exist_ok=True)
    if os.path.exists(SCN):
        os.makedirs(BACKUP, exist_ok=True)
        os.replace(SCN, os.path.join(BACKUP, f"{TEN}.scn"))
        print(f"  da backup ban cu vao Backup/{TEN}.scn")
    open(SCN, "w", encoding="utf-8", newline="\n").write(
        "\n".join(dau + than) + "\n")

    so_move = sum(1 for ln in than if ">MOVE " in ln)
    t_cuoi = max(gio(ln) for ln in than)
    plan = {
        "ten": TEN,
        "buoc": "3/7 — bo sinh (generator). Buoc 4 (hieu chuan rieng), 5 (kiem "
                "chung doc lap), 6 (chay headless day du), 7 (bao cao) CHUA lam.",
        "seed": SEED,
        "cau_hinh": r["cau_hinh"]["id"],
        "gian_cach_tai_LT754_s": pr_["gian_cach_tai_LT754_s"],
        "T_base_s": pr_["T_base"],
        "nguon_t_spawn": f"{os.path.basename(PROBE)} (buoc 2) — lay NGUYEN VAN",
        "so_chuyen": {"ARR": 24, "DEP": 24, "tong": 48},
        "so_lenh": len(than), "so_lenh_move": so_move,
        "so_lenh_nhip_deu_0_5s_tuong_duong": sum(
            len(x["pa"]["roll_day"]) + len(x["pa"]["vao_day"])
            + len(x["pa"]["cat_day"]) + len(x["pd"]["ra_day"])
            + len(x["pd"]["lu_day"]) for x in cap),
        "t_lenh_cuoi_s": round(t_cuoi, 1),
        "khoa_lien_dong": {"DK1_le_s": le_lineup, "DK2_tre_s": tre_chay_da,
                           "DK2_bien_luong_tu_hoa_s": BIEN_DK2_S,
                           "DK2_moc_cham_banh": "noi suy diem cat cao do "
                                                f"{NGUONG_CHAM_FT_AGL:.0f} ft "
                                                "(= nguong phase GND cua engine)",
                           "DK3_le_s": le_cat_ngang,
                           "DK4_cho_tai_ben_s": cho_tai_ben,
                           "DK5_le_chc_sach_s": le_chc_sach,
                           "phan_cach_hang_cho_m": PHAN_CACH_HANG_CHO_M},
        "cao_do_mat_dat": {
            "che_do": "0" if ghim_0 else "that",
            "phuong_phap": "tren mat duong CHC: noi suy tuyen tinh theo cu ly "
                           "doc giua hai dau (23L 60,162 -> 46,785 m; 23R "
                           "61,617 -> 46,805 m); ngoai duong CHC: IDW p=2 tren 3 moc gan "
                           "nhat trong 32 moc (28 cao do ben do + 4 dau CHC)",
            "vi_sao_pha_mat_dat_van_0_ft": (
                "RANG BUOC CUA ENGINE, khong phai lua chon: "
                "bluesky/traffic/performance/legacy/performance.py phases() "
                "dong 118-119 chi vao phase GND khi alt <= 1 ft, va "
                "perfbada.limits() dong 566-567 chi dat vmin = -10 cho phase 6. "
                "DO DUOC o che do cao do that: ca 24 chuyen den nhan lenh MOVE "
                "0,0 kt tai tam ben van tu tang toc len 16-19 kt va troi "
                "92-100 m trong 20 s cho truoc khi DEL."),
            "ghim_0_ft": ghim_0,
            "he_qua_giao_dien": "DataProcessor.ts chi an nhan cao do khi "
                                "altitude == 0 -> tau dang lan se hien FLxxx",
            "nguon_cao_do_nguong": "Bang 5 — 2026.12.23 Thuyet minh PTB VT cum "
                                   "LT-TSN_V4.1.docx (AIP SUP 61/26 + QD 1097/"
                                   "QD-CHK cho 05R/23L; ACV 06/8/2026 cho 05L/23R)",
            "can_xac_nhan": True,
            "ly_do_suy_dien": "Cao do bon nguong nay da la SO LIEU CONG BO "
                              "(Bang 5, 23/12/2026) — khong con suy dien. Con "
                              "lai: cach noi suy (tuyen tinh tren CHC, IDW "
                              "ngoai CHC) la dien giai ky thuat, khong phai so "
                              "lieu cong bo.",
        },
        "phan_bo_ben": {
            "ben_arr_da_dung": sorted(set(ben_arr.values()), key=lambda b: (len(b), b)),
            "ben_dep_da_dung": sorted(set(ben_dep.values()), key=lambda b: (len(b), b)),
            "so_ben_arr": len(set(ben_arr.values())),
            "so_ben_dep": len(set(ben_dep.values())),
            "so_ben_tong": len(set(ben_arr.values()) | set(ben_dep.values())),
            "chiem_truoc_s": CHIEM_TRUOC_S,
            "chinh_sach": "duyet theo thoi diem bat dau chiem dung, cap ben "
                          "dau tien trong danh sach uu tien thoa ma ICAO + "
                          "khong chong khoang chiem dung",
            "can_xac_nhan": True,
            "ly_do_suy_dien": "Bo du lieu khong co lich do tau; CHIEM_TRUOC_S "
                              "va danh sach uu tien deu la quyet dinh lap lich "
                              "cua bo sinh.",
        },
        "bo_cua": {
            "gia_toc_ngang": C2.gia_toc_ngang(net, bang),
            "w_toi_da_do_s": C2.W_TOI_DA_DO_S,
            "buoc_cung_do": BC.BUOC_CUNG_DO,
            "so_tuyen_da_bo_cua": len(C2.BAO_CAO_BO_CUA),
            "so_cung_da_chen": sum(len(b["cung_bo_cua"]) for b in C2.BAO_CAO_BO_CUA),
            "so_dinh_lat_nguoc_da_bo": sum(len(b["dinh_lat_nguoc_da_bo"])
                                           for b in C2.BAO_CAO_BO_CUA),
            "dinh_qua_chat": [d for b in C2.BAO_CAO_BO_CUA
                              for d in b["cung_bo_cua"] if d["qua_chat"]],
            "quay_tai_cho": quay_tai_cho,
        },
        "phan_cach_mat_dat": {
            "cong_thuc": "tam-tam >= chieu dai tau bay lon hon trong cap + "
                         f"{PHAN_CACH_HANG_CHO_M:.0f} m",
            "so_vong_giai_xung_dot": vong_giai,
            "so_mau_giay_con_vi_pham": len(vi_pham),
            "vi_pham": vi_pham[:40],
        },
        "suy_dien": {
            "ghep_cap_ARR_DEP": {
                "cach_lam": "24 chuyen di theo thu tu stt cua ho so luat ghep "
                            "lan luot voi 24 chuyen den theo thu tu luong den "
                            "cua probe",
                "can_xac_nhan": True,
                "ly_do": "Ho so luat ghi thu tu ghep CHUA duoc chot.",
            },
            "khai_trien_nut_trung_gian": khai_trien,
            "bo_nut_bai_lan_thua": {
                "cach_lam": "chieu ben va cac nut bai lan len truc bai lan "
                            "(_M -> _E) do tu nut noi N_D_<lan>; bo nut nam "
                            "NGOAI phia ben -> het vong ra roi quay nguoc",
                "da_bo": bo_nut_thua,
                "can_xac_nhan": False,
            },
            "ben_loai_vi_goc_re": {
                "danh_sach": BEN_LOAI_GOC_RE,
                "ly_do": "bai lan D24/D25 chi co MOT nut mo ta, nam o dau nam "
                         "bai lan nen ben phai quay nguoc 123-180 do; chan "
                         "vuong goc cua ben xuong truc bai lan lech ngang "
                         "123-208 m nen khong sua duoc bang hinh hoc neu khong "
                         "bia vach dan",
                "can_xac_nhan": True,
            },
            "bien_tren_chc_s": {
                "tri": BIEN_TREN_CHC_S,
                "can_xac_nhan": True,
                "ly_do": "Thoi gian tau DI dung tren CHC truoc moc chay da du "
                         "kien — bien lap lich, khong co trong du lieu.",
            },
            "cu_ly_chay_da_m": {
                "tri": CHAY_DA_M,
                "can_xac_nhan": True,
                "ly_do": "MEDIUM 2.000 m / HEAVY 2.600 m lay tu bay 4.3 cua "
                         "huong dan, khong phai so lieu cong bo cua VVLT. "
                         "AT76 xep MEDIUM theo chinh ghi chu mau thuan hang "
                         "nhieu dong trong ho so luat.",
            },
            "toc_do_SID_khong_co_speed_raw": {
                "cach_lam": "giu gioi han gan nhat, kep tran 250 kt",
                "ap_dung_cho": ["DADEM 9M", "NIXIV 9M", "ANHOA 9M"],
                "can_xac_nhan": True,
                "ly_do": "Tran 250 kt duoi FL100 la tri tieu chuan ICAO Doc "
                         "4444, khong phai so lieu cong bo cua VVLT.",
            },
            "loi_ra_RET": {
                "cach_lam": "lay NGUYEN tuyen mau cua tung ben "
                            "(Route_23R_ARR_TX08) — khong suy dien",
                "can_xac_nhan": False,
            },
        },
        "cap": plan_cap,
    }
    json.dump(plan, open(PLAN, "w", encoding="utf-8"), ensure_ascii=False,
              indent=1)

    print(f"\n{TEN}.scn: {len(than)} lenh ({so_move} MOVE), "
          f"{os.path.getsize(SCN):,} byte, lenh cuoi {G.fmt_t(t_cuoi)}")
    print(f"  ben ARR ({len(set(ben_arr.values()))}): "
          f"{sorted(set(ben_arr.values()), key=lambda b: (len(b), b))}")
    print(f"  ben DEP ({len(set(ben_dep.values()))}): "
          f"{sorted(set(ben_dep.values()), key=lambda b: (len(b), b))}")
    for c in plan_cap[:3] + plan_cap[-2:]:
        print(f"  Cap {c['cap']:>2}: {c['arr']}({c['loai_arr']}, ben "
              f"{c['ben_arr']}) / {c['dep']}({c['loai_dep']}, ben "
              f"{c['ben_dep']})")
        print(f"      ARR tha {G.fmt_t(c['t_arr_spawn_s'])} -> LT754 "
              f"{G.fmt_t(c['t_arr_qua_LT754_s'])} -> cham "
              f"{G.fmt_t(c['t_arr_cham_banh_s'])} -> cat ngang "
              f"{G.fmt_t(c['t_arr_cat_ngang_s'])} -> ben "
              f"{G.fmt_t(c['t_arr_toi_ben_s'])} -> DEL "
              f"{G.fmt_t(c['t_arr_bien_mat_s'])}")
        print(f"      DEP roi ben {G.fmt_t(c['t_dep_roi_ben_s'])} -> B1 "
              f"{G.fmt_t(c['t_dep_toi_B1_s'])} -> lineup "
              f"{G.fmt_t(c['t_dep_lineup_23L_s'])} -> chay da "
              f"{G.fmt_t(c['t_dep_chay_da_s'])}")


if __name__ == "__main__":
    main()
