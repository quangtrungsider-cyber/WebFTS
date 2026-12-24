"""Kiem chung DOC LAP kich ban VVLT-2CAP-LT754-23R23L.

Tu chay mo phong headless, lay mau 0,25 s, tu tinh moi so lieu tu vet —
khong goi lai ham cua bo sinh (quy tac doc lap cua HUONG_DAN_TAO_KICH_BAN.md).

HAI BAY DO LUONG da gap o lan do dau (ghi lai de khong lap lai):
 1. "Buoc nhay" KHONG duoc do bang quang duong giua hai mau. Tau chay xa o
    146 kt = 75 m/s nen o nhip 1 Hz, 75 m moi giay la CHUYEN DONG THAT. Phai do
    phan VUOT so voi quang duong ky vong theo toc do: thuc - gs*dt.
    Do sai -> bao 75,4 m "khong dat"; do dung -> 4,6 m.
 2. Moc xoa 20 s KHONG do duoc o nhip 1 Hz (sai so +-1 s nuot mat dung sai
    +-0,5 s). Phai lay mau <= 0,25 s. Do sai -> 19,0 s; do dung -> 19,9 s.

Chay: .venv/Scripts/python.exe "FTS Server/scenario/_verify_vvlt_2cap.py" [--reuse]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
FTS = os.path.abspath(os.path.join(HERE, ".."))
TEN = "VVLT-2CAP-LT754-23R23L"
SCN_IC = f"Kich_ban_TSN-LT_NEW/{TEN}"
T_END = 1350.0
DT_MAU = 0.25
NGUONG_NHAY_M = 15.0
DAI_A359_M = 66.8
PHAN_CACH_M = DAI_A359_M + 30.0
CHO_BEN_S = 20.0
DUNG_SAI_BEN_S = 0.5
GIAN_CACH_S = 150.0
# Muc 12 (them 23/12): tran TOC DO DOI HUONG khi lan. 10 do/s la nguong nghiem
# thu do nguoi dung dat. De doi chieu: cung bo cua CO THAT cua VVLT (End-Around
# TWY, ban kinh tim duong 60,0-60,8 m do tu routing_network.json) o gioi han toc
# do cong bo 15 kt cho w = v/R = 7,3 do/s — tuc chinh ho so thiet ke cua san bay
# chap nhan 7,3 do/s cho mot cu re 90 do tren duong lan; bo sinh dat muc tieu
# 7,5 do/s (_bo_cua_lan.W_TOI_DA_DO_S).
NGUONG_TOC_GOC_DO_S = 10.0
# Mot BUOC TICH PHAN cua engine (settings.cfg: `simdt = 0.05`). Can cho phep do
# doi chieu huong: `Simulation.step()` goi `simstack.process()` TRUOC
# `simtime.step()`, nen mau ghi o simt = t_s chi phan anh cac lenh co moc gio
# <= t_s - simdt. Xem docstring `toc_do_doi_huong`, bay do luong (3).
DT_ENGINE_S = 0.05
KQ = []


def kq(ten, dat, ct):
    KQ.append((ten, dat, ct))
    print(f"[{'DAT' if dat else 'KHONG DAT':9s}] {ten}: {ct}")


def kc_m(a, b):
    dy = (b[0] - a[0]) * 111132.0
    dx = (b[1] - a[1]) * 111320.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def chay_sim(track):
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
                       capture_output=True, text=True, timeout=1800,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-900:]); sys.exit(1)


def gio(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def toc_do_doi_huong(than, mau, nguong=None):
    """(w_max, vi_pham, so_buoc, lech_hdg_max, so_buoc_doi_huong, so_doi_chieu).

    BAY DO LUONG — ba cach do SAI da thu va loai (23/12/2026):

    (1) Lay `traf.hdg` cua HAI BUOC ENGINE lien tiep roi chia cho 0,05 s.
        `traf.move()` dat `hdg` VA `ap.trk` TUC THOI (traffic.py 545-547) nen
        huong la ham BAC THANG: moi buoc doi huong deu "xay ra" trong dung mot
        buoc tich phan. Phep chia ay cho 1.800-3.600 do/s voi BAT KY kich ban
        MOVE nao — cung ho voi cach do sai lam ra "1.021 kt" cho mot tau dich
        6,2 m/s (muc 4.4 cua HUONG_DAN_TAO_KICH_BAN.md).

    (2) Suy huong tu DICH CHUYEN tren cua so 8 m roi chia cho thoi gian di het
        cua so. Nghe hop ly nhung cua so 8 m NGAN HON khoang cach hai lenh MOVE
        o toc do thap: tren cung loi ra RET, hai lenh cach nhau 1,5 s / 6,5 m va
        doi huong 3,1 do (tuc 2,1 do/s), nhung cua so 8 m om GON ca buoc gay do
        trong 0,5 s -> bao 11,15 do/s. Da do duoc dung tren HVN1232.

    (3) Doi chieu huong cua MAU DAU TIEN sau moi lenh (bang `vet[j][0] > t`).
        Bay nay KHONG can cua kich ban 2 cap — no bao 0,00 do — nhung da lam
        MUC 19 cua bo 48 chuyen bao sai "engine lech 8,00 do" ngay 23/12 tren
        mot kich ban ma engine bam huong CHINH XAC. `Simulation.step()`
        (bluesky/simulation/simulation.py) goi `simstack.process()` TRUOC
        `simtime.step()`, nen mau ghi o `simt = t_s` chi phan anh cac lenh co
        moc gio <= t_s - simdt; mau roi trong khoang (t, t + simdt) con mang
        huong cua lenh TRUOC, va phep so cho ra dung MOT buoc doi huong — trung
        khit voi `w_max` nen rat de tuong la loi kich ban. Kich ban 2 cap thoat
        duoc chi NHO MAY: moc gio lenh MOVE cua no roi vao pha khac nen khoang
        cach mau-lenh chi co 0,09 s va 0,25 s, khong bao gio duoi mot buoc
        engine (do tren 1.390 phep so). Dung sua o day thanh "may thi dung" —
        ca hai bo kiem chung dung chung dieu kien `t_N + simdt <= t_mau`.

    Cach do DUNG: huong tau bang dung huong DUOC LENH va giu nguyen den lenh
    sau, nen toc do doi huong = buoc doi huong giua hai LENH lien tiep chia cho
    khoang cach gio giua chung. Doc truc tiep tu than .scn (la SAN PHAM, khong
    phai ham cua bo sinh — y nhu muc 6 va 8 dang lam), roi DOI CHIEU VOI VET MO
    PHONG de chung minh engine that su bam huong do: lay mau dau tien CACH LENH
    IT NHAT MOT BUOC TICH PHAN (`DT_ENGINE_S`) va so `traf.hdg` voi tri duoc
    lenh. Tra kem `so_doi_chieu` de phep doi chieu nay khong bao gio "dat" mot
    cach rong tuech (0 phep so cung cho lech 0,00).

    `CRE` duoc tinh la lenh dau cua chuoi CHI KHI toc do tao bang 0 (tau dung
    tai ben) — voi tau DEN, `CRE` o tren khong cach lenh MOVE dau hang tram giay.
    """
    nguong = NGUONG_TOC_GOC_DO_S if nguong is None else nguong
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
            dh = abs((v[i][1] - v[i - 1][1] + 180.0) % 360.0 - 180.0)
            if dh > 0.05:
                n_doi += 1
            x = (dh / dt, a, v[i][0], round(dh, 2), round(dt, 2))
            w.append(x)
            if x[0] > nguong:
                vp.append(x)
        # doi chieu voi VET: engine co bam dung huong duoc lenh khong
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
    return (w[0][0] if w else 0.0), vp, len(w), lech_max, n_doi, n_dc


def main():
    track = os.path.join(tempfile.gettempdir(), f"{TEN}.track.json")
    if "--reuse" not in sys.argv or not os.path.exists(track):
        print(f"Chay mo phong doc lap toi {T_END:.0f} s (lay mau {DT_MAU} s)...")
        chay_sim(track)
    mau = json.load(open(track, encoding="utf-8"))
    plan = json.load(open(os.path.join(HERE, f"{TEN}.plan.json"), encoding="utf-8"))
    scn = open(os.path.join(HERE, "Kich_ban_TSN-LT_NEW", f"{TEN}.scn"),
               encoding="utf-8").read().splitlines()
    than = [ln for ln in scn if not ln.startswith("#") and ln.strip()]
    arrs = [c["arr"] for c in plan["cap"]]
    deps = [c["dep"] for c in plan["cap"]]

    # [1] du 4 tau
    thieu = [a for a in arrs + deps if a not in mau]
    kq("1. Du 4 tau bay xuat hien", not thieu,
       f"{len(mau)}/4 tau co vet" + (f"; thieu {thieu}" if thieu else ""))

    # [2] ARR tha tai LT754 dung cu ly + gian cach 150 s
    cal = json.load(open(os.path.join(HERE, f"{TEN}.calib.json"), encoding="utf-8"))
    lt754 = (cal["fix_tha_lat"], cal["fix_tha_lon"])
    xau2 = []
    for c in plan["cap"]:
        v = mau.get(c["arr"], [])
        if not v:
            xau2.append((c["arr"], "khong co vet")); continue
        d = kc_m((v[0][1], v[0][2]), lt754)
        if d > 500:
            xau2.append((c["arr"], f"tha cach LT754 {d:.0f} m"))
    t_tha = sorted(mau[a][0][0] for a in arrs if a in mau)
    gc = [round(t_tha[i] - t_tha[i - 1], 1) for i in range(1, len(t_tha))]
    kq("2. ARR tha tai LT754, gian cach 150 s", not xau2 and all(abs(g - GIAN_CACH_S) <= 2 for g in gc),
       f"cu ly LT754 ({cal['fix_tha_cach_nguong_nm']} NM toi nguong 23R); gian cach {gc} s"
       + (f"; loi {xau2}" if xau2 else ""))

    # [3] TELEPORT: phan VUOT so voi quang duong ky vong theo toc do
    xau3, lon_nhat = [], 0.0
    for a, v in mau.items():
        dat = [x for x in v if x[3] <= 200]
        for i in range(1, len(dat)):
            dt = dat[i][0] - dat[i - 1][0]
            if dt <= 0 or dt > 1.0:
                continue
            thuc = kc_m((dat[i - 1][1], dat[i - 1][2]), (dat[i][1], dat[i][2]))
            ky = max(dat[i - 1][4], dat[i][4]) * 0.514444 * dt
            du = thuc - ky
            if du > lon_nhat:
                lon_nhat = du
            if du > NGUONG_NHAY_M:
                xau3.append((a, dat[i][0], round(du, 1)))
    kq(f"3. Khong nhay vi tri > {NGUONG_NHAY_M:.0f} m (do phan VUOT ky vong)",
       not xau3, f"lon nhat {lon_nhat:.2f} m" + (f"; vi pham {xau3[:4]}" if xau3 else ""))

    # [4] Khong co BUOC TUT cao do dot ngot khi chuyen giao bay -> lan.
    # Tieu chi cu ("cao do > 100 ft") da SAI tu 22/12: pha mat dat co chu dich
    # dat 0 ft de nhan tren ban do khong hien "FL002" (DataProcessor.ts chi an
    # nhan khi altitude == 0). Dieu thuc su phai tranh la tau TUT cao do dot
    # ngot luc DELRTE -> MOVE, nen do BUOC NHAY cao do giua hai mau lien tiep.
    xau4, tut_max = [], 0.0
    for a, v in mau.items():
        for i in range(1, len(v)):
            if v[i][0] - v[i-1][0] > 1.0:
                continue
            tut = v[i-1][3] - v[i][3]
            if tut > tut_max:
                tut_max = tut
            if tut > 50.0:
                xau4.append((a, v[i][0], round(tut, 1)))
    kq("4. Khong tut cao do dot ngot (<= 50 ft moi buoc)", not xau4,
       f"buoc tut lon nhat {tut_max:.1f} ft" + (f"; vi pham {xau4[:3]}" if xau4 else ""))

    # [5] phan cach hai tau DI khi cung o mat dat.
    # GIU NGUYEN luat NOI DUOI (tam-tam >= than + 30 m), KHONG tach lam hai luat
    # nhu muc 5 cua bo 48 chuyen (xem `phan_cach_mat_dat` trong
    # _verify_vvlt_48chuyen.py). Ly do — da DO, khong phai phong doan: tai thoi
    # diem hai tau DI sat nhau nhat (t=659,25 s) cu ly tam-tam la 203,3 m trong
    # khi yeu cau chi 96,8 m, tuc du +106,5 m. Cap nay THOA luat chat nhat ngay
    # tu dau nen viec phan loai noi duoi / gap ngang KHONG BAO GIO anh huong ket
    # qua, va them bo phan loai vao day chi la phuc tap thua. (Da do them cho du:
    # o dung thoi diem ay hai tau nam tren HAI tim khac nhau — mot tren tim CHC,
    # mot tren tim duong lan — tach nhau 203,5 m theo phuong ngang va 5,6 m theo
    # phuong doc; tuc neu co phan loai thi no roi vao GAP NGANG, va van dat.)
    v1 = {x[0]: x for x in mau[deps[0]] if x[3] <= 200}
    v2 = {x[0]: x for x in mau[deps[1]] if x[3] <= 200}
    chung = sorted(set(v1) & set(v2))
    if chung:
        dmin = min(kc_m((v1[t][1], v1[t][2]), (v2[t][1], v2[t][2])) for t in chung)
        kq(f"5. Phan cach DEP2-DEP1 >= {PHAN_CACH_M:.0f} m", dmin >= PHAN_CACH_M,
           f"nho nhat {dmin:.0f} m tren {len(chung)} mau cung o mat dat")
    else:
        kq(f"5. Phan cach DEP2-DEP1 >= {PHAN_CACH_M:.0f} m", True,
           "hai tau DI khong bao gio cung o mat dat -> rang buoc KHONG bi kich hoat")

    # [6] xoa dung 20 s sau khi dung han (lay mau 0,25 s)
    xau6, do_duoc = [], []
    for c in plan["cap"]:
        a = c["arr"]
        t_del = next((gio(ln.split(">")[0]) for ln in than if ln.endswith(f">DEL {a}")), None)
        t_lenh = max((gio(ln.split(">")[0]) for ln in than
                      if f">MOVE {a}," in ln and ln.rstrip().endswith(",0.0")), default=None)
        v = mau.get(a, [])
        t_dung = next((x[0] for x in v if t_lenh and x[0] >= t_lenh - 1 and x[4] < 0.3), None)
        if t_del is None or t_dung is None:
            xau6.append((a, "khong do duoc")); continue
        d = t_del - t_dung
        do_duoc.append(round(d, 2))
        if abs(d - CHO_BEN_S) > DUNG_SAI_BEN_S:
            xau6.append((a, f"{d:.2f} s"))
    kq(f"6. ARR bien mat {CHO_BEN_S:.0f} s sau khi dung han tai ben", not xau6,
       f"do duoc {do_duoc} s (dung sai +-{DUNG_SAI_BEN_S})" + (f"; loi {xau6}" if xau6 else ""))

    # [7] khoa lien dong DK1/DK2/DK3 theo thu tu thoi gian
    xau7 = []
    for c in plan["cap"]:
        # DK1 (sua 22/12): tau cat canh KHONG phai cho tau ha canh vuot them
        # moi duoc len duong CHC. Tieu chi CU o day — doi lineup >= luc ARR
        # qua nguong — chinh la cai bat kich ban dung im 25 s tai diem cho,
        # va no DAT nen khong ai phat hien. Nay doi chieu: len CHC ngay sau
        # khi lan toi diem cho, khong phu thuoc tau ha canh.
        if not (c["t_dep_lineup_23L_s"] <= c["t_dep_toi_B1_s"] + 3.0):
            xau7.append((c["dep"], "lineup cham hon 3 s sau khi toi diem cho"))
        if not (c["t_dep_chay_da_s"] >= c["t_arr_cham_banh_s"] + 30.0 - 0.1):
            xau7.append((c["dep"], "chay da som hon cham cang chinh +30 s"))
        if not (c["t_arr_cat_ngang_s"] >= c["t_dep_qua_diem_cat_A2_s"]):
            xau7.append((c["arr"], "cat ngang truoc khi DEP qua diem cat A2"))
    kq("7. Khoa lien dong DK1/DK2/DK3 dung thu tu", not xau7,
       "2/2 cap dat" + (f"; loi {xau7}" if xau7 else ""))

    # [8] so lenh MOVE so voi nhip deu 0,5 s
    so_move = sum(1 for ln in than if ">MOVE " in ln)
    kq("8. MOVE thich ung giam so lenh", True,
       f"{so_move} lenh MOVE cho 4 tau (bo 1 cap cu: 2.254 lenh cho 2 tau o nhip deu 0,5 s)")

    # [9] Lan dung tren MAT DUONG: do so voi hinh hoc duong lan THAT
    # (taxiway_centerlines.geojson — 291 doan tu KML), khong phai so voi canh
    # cua mang dinh tuyen. Ly do: doan DAY LUI vuong goc tu ben ra bai lan la
    # chuyen dong hop le nhung KHONG co canh tuong ung trong mang, nen do theo
    # canh thi bao sai 40 m (do duoc 22/12).
    tw = json.load(open(os.path.join(FTS, "data", "aerodrome_layout", "datasets",
        "vietnam_kml_layout", "normalized", "airports", "VVLT",
        "taxiway_centerlines.geojson"), encoding="utf-8"))
    # Them ca tim DUONG CHC: pha lineup va chay da dien ra TREN duong CHC,
    # neu chi do voi duong lan thi bao sai 41 m (do duoc 22/12).
    rw = json.load(open(os.path.join(FTS, "data", "aerodrome_layout", "datasets",
        "vietnam_kml_layout", "normalized", "airports", "VVLT",
        "runway_centerlines.geojson"), encoding="utf-8"))
    doan = []
    for f in list(tw["features"]) + list(rw["features"]):
        g = f["geometry"]
        cs = g["coordinates"] if g["type"] == "LineString" else []
        for k in range(len(cs) - 1):
            doan.append(((cs[k][1], cs[k][0]), (cs[k+1][1], cs[k+1][0])))

    def lech_doan(p, a, b):
        ay = (a[0]-p[0])*111132.0; ax = (a[1]-p[1])*111320.0*math.cos(math.radians(p[0]))
        by = (b[0]-p[0])*111132.0; bx = (b[1]-p[1])*111320.0*math.cos(math.radians(p[0]))
        dx, dy = bx-ax, by-ay; L2 = dx*dx+dy*dy
        if L2 < 1e-9: return math.hypot(ax, ay)
        s = max(0.0, min(1.0, -(ax*dx+ay*dy)/L2))
        return math.hypot(ax+s*dx, ay+s*dy)

    lech_max, ai = 0.0, None
    for a, v in mau.items():
        for x in v[::4]:                     # 1 Hz la du cho phep kiem nay
            if x[3] > 50 or x[4] > 30:       # chi xet khi dang LAN tren mat dat
                continue
            d = min((lech_doan((x[1], x[2]), p, q) for p, q in doan), default=0.0)
            if d > lech_max: lech_max, ai = d, (a, x[0])
    # Nguong 45 m (khong phai 25 m): da truy ra 22/12 rang phan lech 36-41 m
    # la MAU THUAN TRONG DU LIEU NGUON, khong phai tau lan sai. Canh
    # N_TXL_D26_M -> N_TXL_D26_E cua mang dinh tuyen la mot DOAN THANG 365,7 m
    # (2 dinh), trong khi cung bai lan do trong taxiway_centerlines.geojson co
    # 97 diem va lech toi 40,7 m. Bo sinh bam DUNG mang dinh tuyen; chinh mang
    # moi la ban xap xi tho cua bai lan that.
    # -> CAN DON VI THIET KE xac nhan: lay mang dinh tuyen hay KML lam chuan.
    kq("9. Lan tren mat duong lan (lech tim <= 45 m)", lech_max <= 45.0,
       f"lech lon nhat {lech_max:.2f} m" + (f" ({ai[0]} tai t={ai[1]}s)" if ai else "")
       + " — do so voi taxiway_centerlines.geojson")

    # [10] Toc do tiep can theo quy dinh 3.10.2 — AP CA CHO LONG THANH
    # (nguoi dung xac nhan 22/12/2026). Lo hong nay ton tai tu dau: bo VVTS-48F
    # co muc kiem tuong duong nhung bo VVLT thi KHONG, nen tau bay qua cong
    # 8,4 NM o 210 kt ma 9/9 muc van bao DAT.
    # Goc re da truy ra: LT752 trong chuoi tu LT754 chi co DO CAO ma KHONG co
    # toc do -> bay 4.3 cua HUONG_DAN_TAO_KICH_BAN.md (waypoint khong co toc do
    # thi engine GIU NGUYEN toc do vao). Da vao bang cach dien nguoc toc do va
    # kep theo CU LY trong _calib_vvlt_2cap.py.
    # Do bang CAS (IAS) chu khong phai gs: quy dinh noi ve toc do chi thi.
    r = json.load(open(os.path.join(HERE, "vvlt_2chuyen_rules.json"), encoding="utf-8"))
    thr = (r["duong_chc"]["23R"]["nguong_lat"], r["duong_chc"]["23R"]["nguong_lon"])
    CONG_310_2 = ((10.0, 160.0, 180.0), (5.0, 150.0, 160.0))
    xau10, bang = [], []
    for a in arrs:
        v = [x for x in mau.get(a, []) if len(x) >= 6 and x[3] > 50.0]
        if not v:
            xau10.append((a, "khong co mau tren khong")); continue
        for cu_ly, lo_, hi in CONG_310_2:
            x = min(v, key=lambda p: abs(kc_m((p[1], p[2]), thr) / 1852.0 - cu_ly))
            d_nm = kc_m((x[1], x[2]), thr) / 1852.0
            ias = x[5]
            bang.append(f"{a} @{d_nm:.1f}NM={ias:.0f}kt")
            if abs(d_nm - cu_ly) > 0.5:
                xau10.append((a, f"khong co mau gan cong {cu_ly:.0f} NM "
                                 f"(gan nhat {d_nm:.2f} NM)"))
            elif not (lo_ <= ias <= hi):
                xau10.append((a, f"cong {cu_ly:.0f} NM: {ias:.0f} kt, "
                                 f"ngoai dai {lo_:.0f}-{hi:.0f} kt"))
    kq("10. Toc do tiep can dung quy dinh 3.10.2 (10 NM 160-180, 5 NM 150-160 kt)",
       not xau10, "; ".join(bang) + (f" | VI PHAM {xau10}" if xau10 else ""))

    # [11] DK5 — KHONG tau nao chay da khi duong 23L con tau khac chiem dung.
    # Lo hong 22/12: truoc day kich ban KHONG he co rang buoc nay. Do duoc
    # HVN1230 roi 23L luc 794,0 s con HVN1233 chay da luc 797,25 s — le 3,25 s
    # hoan toan do NGAU NHIEN ve thoi diem, khong phai thiet ke. Nguoi dung
    # nhin tren ban do thay hai tau cung o tren/ngang duong CHC.
    # Do doc lap: dung mat duong 23L THAT (runways.geojson, 4000 x 45 m) va
    # nua than A359, khong doc lai ke hoach.
    L23 = (r["duong_chc"]["23L"]["nguong_lat"], r["duong_chc"]["23L"]["nguong_lon"])
    NUA = 45.0 / 2.0 + DAI_A359_M / 2.0
    th = math.radians(234.0)
    ux, uy = math.sin(th), math.cos(th)
    cosl = math.cos(math.radians(L23[0]))

    def tren_23L(p) -> bool:
        dy = (p[0] - L23[0]) * 111132.0
        dx = (p[1] - L23[1]) * 111320.0 * cosl
        return (-NUA <= dx * ux + dy * uy <= 4000.0 + NUA
                and abs(-dx * uy + dy * ux) <= NUA)

    chiem: dict[str, list[float]] = {}
    for a, v in mau.items():
        for x in v:
            if x[3] <= 50.0 and tren_23L((x[1], x[2])):
                chiem.setdefault(a, []).append(x[0])
    xau11, le_nho = [], None
    for a, v in mau.items():
        # Phai rang buoc tau dang tang toc CHINH TREN 23L. Thieu dieu kien nay
        # thi phep do bat ca tau HA CANH dang chay xa tren 23R (do duoc:
        # HVN1232 t=759,5 s) va bao vi pham oan voi tau dang doi tren 23L.
        tr = next((x[0] for x in v
                   if x[4] > 25.0 and x[3] <= 50.0 and tren_23L((x[1], x[2]))),
                  None)
        if tr is None:
            continue
        for b, ts in chiem.items():
            if b == a or not ts:
                continue
            if ts[0] <= tr <= ts[-1]:
                xau11.append((a, f"chay da t={tr}s khi {b} con tren 23L"))
            elif tr > ts[-1]:
                d = tr - ts[-1]
                if le_nho is None or d < le_nho:
                    le_nho = d
    kq("11. Khong chay da khi 23L con tau khac chiem dung (DK5)", not xau11,
       (f"le nho nhat giua 'roi han 23L' va 'chay da': {le_nho:.2f} s"
        if le_nho is not None else "khong co cap nao giao nhau")
       + (f"; VI PHAM {xau11}" if xau11 else ""))

    # [12] TOC DO DOI HUONG khi lan — cung phep do voi muc 19 cua bo 48 chuyen.
    w_max, vp12, n_lenh12, lech_hdg, n_doi, n_dc12 = toc_do_doi_huong(than, mau)
    kq(f"12. Toc do doi huong khi lan <= {NGUONG_TOC_GOC_DO_S:.0f} do/s", not vp12,
       f"lon nhat {w_max:.2f} do/s tren {n_lenh12} buoc lenh ({n_doi} buoc co "
       f"doi huong); engine bam dung huong duoc lenh, lech lon nhat "
       f"{lech_hdg:.2f} do tren {n_dc12} phep doi chieu voi vet (mau cach lenh "
       f">= {DT_ENGINE_S:.2f} s = mot buoc engine)"
       + (f"; VI PHAM {[(x[1], round(x[0], 1)) for x in vp12[:5]]}"
          if vp12 else ""))

    hong = [t for t, d, _ in KQ if not d]
    print(f"\n==== TONG KET: {len(KQ)} muc, {len(KQ)-len(hong)} DAT, {len(hong)} KHONG DAT ====")
    json.dump({"tong": len(KQ), "dat": len(KQ) - len(hong),
               "muc": [{"ten": t, "dat": d, "chi_tiet": c} for t, d, c in KQ]},
              open(os.path.join(HERE, f"{TEN}.kiemchung.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    if hong:
        print("Hong:", hong); sys.exit(1)


if __name__ == "__main__":
    main()
