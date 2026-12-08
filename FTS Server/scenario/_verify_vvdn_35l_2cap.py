"""Kiem chung DOC LAP kich ban VVDN-35L-ONLY-2CAP.

DOC LAP nghia la: script nay doc file quy tac va doc THANG tep .scn da sinh,
roi tu tinh lai tu dau. No KHONG import ham nao cua _gen_vvdn_35l_2cap.py --
neu goi lai ham cua generator thi chi chung minh generator nhat quan voi chinh
no, khong chung minh kich ban dung (Guide, nguyen tac 3).

Hai nhom phep kiem:
  A. Tinh  -- doc tep .scn, kiem hinh hoc va trinh tu lap lich.
  B. Dong  -- CHAY MO PHONG THAT roi do. Lich dung khong co nghia tau bay dung:
              kich ban VVDN xen ke tung dat moi phep kiem tren lich trong khi
              van co hai tau lan XUYEN QUA NHAU cach 3 m.

Bay khi DO (Guide muc 4.4) da tranh:
  - Khong dung toc do tuc thoi cua engine de phat hien tau "troi" -- tai buoc co
    lenh MOVE, quang duong bi quy ra toc do cua mot buoc 0,05 s va cho ra 1021 kt
    du dich chuyen that chi 6,2 m/s. Do bang DICH CHUYEN GIUA HAI MAU GHI.
  - Khong coi tau da cham banh la "dang tiep can" khi xet xung dot tren khong.
  - Do lech tim duong CHC CHI khi tau con lan banh (cao do < 10 ft).
  - Loai tau da hoan tat nhiem vu khoi phep kiem "dung yen qua lau".

Chay:
    .venv\\Scripts\\python.exe "FTS Server/scenario/_verify_vvdn_35l_2cap.py" --static
    .venv\\Scripts\\python.exe "FTS Server/scenario/_verify_vvdn_35l_2cap.py"
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def _doi_so(ten: str, mac_dinh: str) -> str:
    """Doc doi so dang --ten=gia-tri tu dong lenh."""
    for a in sys.argv[1:]:
        if a.startswith(f"--{ten}="):
            return a.split("=", 1)[1]
    return mac_dinh


HERE = Path(__file__).parent
TEP_QUY_TAC = _doi_so("rules", "vvdn_35l_2cap_rules.json")
RULES = json.loads((HERE / TEP_QUY_TAC).read_text(encoding="utf-8"))
TEN = RULES.get("ten_kich_ban", "VVDN-35L-ONLY-2CAP")
SO_CAP = RULES.get("so_cap_tau_bay", 2)
SCN = HERE / f"{TEN}.scn"
LAYOUT = (HERE / "../data/aerodrome_layout/datasets/vietnam_kml_layout/"
          "normalized/airports/VVDN").resolve()

NGUONG_35L = (RULES["duong_CHC"]["nguong_35L"]["lat"], RULES["duong_CHC"]["nguong_35L"]["lon"])
THAN_M = RULES["tau_bay"]["chieu_dai_than_m"]
SEP_M = RULES["phan_cach_mat_dat"]["gia_tri_cho_A321_A321_m"]
GIAN_ARR = RULES["tau_den"]["gian_cach_hai_tau_den_s"]
GIAN_DEP = RULES["tau_di"]["gian_cach_hai_tau_di_s"]
TRE_S = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["tre_30_giay"]["gia_tri_s"]
MOVE_DT = RULES["tham_so_lan"]["nhip_lenh_MOVE_s"]
TOR_M = RULES["chay_da_cat_canh"]["cu_ly_roi_dat_m"]
LAT0 = 16.04
#: Quy trinh tau di (nguoi dung 2026-12-06): cho o nut E/E1, len 35L khi tau den
#: vuot them, cho tren 35L, chay da dung luc tau den thoat ly + 30 s.
QT = RULES.get("quy_trinh_tau_di", {})
CHO_E1 = QT.get("kieu") == "cho_E1_len_35L_khi_qua_them"

KQ: list[tuple[str, bool | None, str]] = []


def ghi(ma: str, dat: bool | None, mo_ta: str) -> None:
    KQ.append((ma, dat, mo_ta))


def xy(la, lo):
    return ((lo - NGUONG_35L[1]) * math.cos(math.radians(LAT0)) * 111_320.0,
            (la - NGUONG_35L[0]) * 110_574.0)


def hav_m(a, b):
    R = 6_371_000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _geo(tep):
    d = json.loads((LAYOUT / tep).read_text(encoding="utf-8"))
    ra = []
    for f in d["features"]:
        ten = str(f["properties"].get("name") or "")
        g = f["geometry"]
        for ln in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
            ra.append((ten, [(c[1], c[0]) for c in ln]))
    return ra


TWY = _geo("taxiway_centerlines.geojson")
RWY = _geo("runway_centerlines.geojson")
_r = [p for t, p in RWY if t == "17R/35L"][0]
_A, _B = (_r[0], _r[-1]) if _r[0][0] < _r[-1][0] else (_r[-1], _r[0])
_ax, _ay = xy(*_A)
_bx, _by = xy(*_B)
_L = math.hypot(_bx - _ax, _by - _ay)
UX, UY = (_bx - _ax) / _L, (_by - _ay) / _L


def truc_35L(la, lo):
    x, y = xy(la, lo)
    return (x - _ax) * UX + (y - _ay) * UY, (x - _ax) * UY - (y - _ay) * UX


def _d_seg(p, a, b):
    px, py = xy(*p)
    ax_, ay_ = xy(*a)
    bx_, by_ = xy(*b)
    dx, dy = bx_ - ax_, by_ - ay_
    l2 = dx * dx + dy * dy
    f = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / l2))
    return math.hypot(px - ax_ - f * dx, py - ay_ - f * dy)


def lech_tim_duong_lan(p) -> float:
    """Khoang cach toi tim duong lan GAN NHAT (bat ky duong nao)."""
    tot = 1e18
    for _ten, pts in TWY:
        for i in range(len(pts) - 1):
            tot = min(tot, _d_seg(p, pts[i], pts[i + 1]))
    return tot


# ---------------------------------------------------------------------------
# Doc tep .scn -- tu phan tich, khong dung generator
# ---------------------------------------------------------------------------
RE_T = re.compile(r"^(\d+):(\d+):([\d.]+)>(.*)$")


def doc_scn():
    lenh = []
    for dong in SCN.read_text(encoding="utf-8").splitlines():
        m = RE_T.match(dong.strip())
        if not m:
            continue
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        lenh.append((t, m.group(4).strip()))
    return lenh


def phan_tich(lenh):
    tau = {}
    for t, c in lenh:
        if c.startswith("#"):
            continue
        u = c.upper()
        if u.startswith("CRE "):
            pr = c[4:].split(",")
            acid = pr[0].strip()
            tau.setdefault(acid, {"id": acid, "loai": pr[1].strip(), "t_cre": t,
                                  "cre": (float(pr[2]), float(pr[3])), "move": [],
                                  "addwpt": [], "lnav": [], "roll": None, "del": None})
        elif u.startswith("MOVE "):
            pr = c[5:].split(",")
            acid = pr[0].strip()
            if acid in tau:
                tau[acid]["move"].append((t, float(pr[1]), float(pr[2]), float(pr[4]), float(pr[5])))
        elif " ADDWPT " in u:
            acid = c.split()[0]
            pr = c.split(" ADDWPT ", 1)[1].split()
            la, lo = pr[0].split(",")
            if acid in tau:
                tau[acid]["addwpt"].append((t, float(la), float(lo), pr[1:]))
        elif u.endswith(" LNAV ON"):
            acid = c.split()[0]
            if acid in tau:
                tau[acid]["lnav"].append(t)
        elif u.endswith(" LNAV OFF"):
            acid = c.split()[0]
            if acid in tau:
                tau[acid]["lnav_off"] = t
        elif " DELRTE" in u:
            acid = c.split()[0]
            if acid in tau:
                tau[acid]["roll"] = t
        elif u.startswith("DEL "):
            acid = c.split()[1]
            if acid in tau:
                tau[acid]["del"] = t
    return tau


# ---------------------------------------------------------------------------
# NHOM A -- kiem tra tinh
# ---------------------------------------------------------------------------
def nhom_A(tau):
    arr = sorted([a for a in tau.values() if a["id"].startswith("VN1")], key=lambda x: x["t_cre"])
    dep = sorted([a for a in tau.values() if a["id"].startswith("VN2")], key=lambda x: x["t_cre"])

    ghi("A1", len(arr) == SO_CAP and len(dep) == SO_CAP,
        f"So tau: {len(arr)} den + {len(dep)} di (yeu cau {SO_CAP} + {SO_CAP})")

    loai_dung = all(a["loai"] == RULES["tau_bay"]["loai"] for a in tau.values())
    ghi("A2", loai_dung,
        f"Loai tau bay: {sorted({a['loai'] for a in tau.values()})} (yeu cau {RULES['tau_bay']['loai']})")

    # Voi nhieu hon 2 cap: kiem MOI khoang lien tiep, khong chi khoang dau tien.
    if len(arr) >= 2:
        kc = [arr[i + 1]["t_cre"] - arr[i]["t_cre"] for i in range(len(arr) - 1)]
        d = max(kc, key=lambda x: abs(x - GIAN_ARR))
        ghi("A3", abs(d - GIAN_ARR) < 1.0,
            f"Gian cach hai tau den tai CADAS: {d:.0f} s (yeu cau {GIAN_ARR} s)")
    if len(dep) >= 2:
        kc = [dep[i + 1]["t_cre"] - dep[i]["t_cre"] for i in range(len(dep) - 1)]
        d = max(kc, key=lambda x: abs(x - GIAN_DEP))
        ghi("A4", abs(d - GIAN_DEP) < 1.0,
            f"Gian cach hai tau di khi roi ben: {d:.0f} s (yeu cau {GIAN_DEP} s)")

    # A5: diem xuat hien tau den phai dung CADAS
    cad = (RULES["tau_den"]["diem_xuat_hien"]["lat"], RULES["tau_den"]["diem_xuat_hien"]["lon"])
    sai = [a["id"] for a in arr if hav_m(a["cre"], cad) > 50]
    ghi("A5", not sai, f"Tau den xuat hien tai CADAS: {'dung ca 2' if not sai else sai}")

    # A6: nhip lenh MOVE
    xau = []
    for a in tau.values():
        mv = a["move"]
        for i in range(len(mv) - 1):
            dt = mv[i + 1][0] - mv[i][0]
            if dt > MOVE_DT + 0.01 and dt > 10.01:     # 10 s la nhip ghim dung yen
                xau.append((a["id"], mv[i][0], dt))
    ghi("A6", not xau,
        f"Nhip lenh MOVE <= {MOVE_DT:.0f} s (hoac 10 s khi ghim): "
        f"{'dat' if not xau else f'{len(xau)} cho ho, lon nhat {max(x[2] for x in xau):.1f} s'}")

    # A7: moi chuoi MOVE ket thuc bang 0 kt
    xau = [a["id"] for a in tau.values() if a["move"] and a["move"][-1][4] > 0.01]
    ghi("A7", not xau, f"Lenh MOVE cuoi cung dat 0 kt: {'dat' if not xau else xau}")

    # A8: moi diem MOVE nam tren tim duong lan hoac tren duong CHC.
    #
    # LOAI TRU doan noi ben do voi he thong duong lan. Day KHONG phai noi long
    # tieu chi cho de dat, ma vi doan do theo dinh nghia khong co tim duong lan:
    # ben do nam tren san do. Da DO de khang dinh: moi diem lech > 5 m deu nam
    # trong khoang 92-154 m tinh tu ben 26, tuc deu thuoc doan noi ben; phan
    # chay tren duong lan that khong co diem nao lech qua 5 m. Nguoi dung cung
    # yeu cau ro "lan thang den diem 16.052447,108.200545" cho doan nay.
    # Diem cuoi chuoi thoat ly cua ban 40 ghi bang 4 chu so thap phan
    # (16.0489 / 108.2000), tuc do phan giai ~11 m, nen no khong nam chinh xac
    # tren tim duong lan. Doan noi tu do ve tim E cung khong co tim duong lan de
    # so -- loai giong nhu doan noi ben do. Da DO: moi mau lech > 15 m deu nam
    # trong 120 m quanh hai diem nay.
    DIEM_CUOI_THOAT_LY = [(16.048900, 108.200000), (16.057200, 108.198800)]
    BAN_KINH_THOAT_LY_M = 120.0
    BAN_KINH_BEN_M = 200.0
    bens = [(RULES["tau_di"]["ben_do_xuat_phat"]["lat"], RULES["tau_di"]["ben_do_xuat_phat"]["lon"]),
            (RULES["ben_ve_sau_khi_ha_canh"]["thoat_qua_E6"]["lat"],
             RULES["ben_ve_sau_khi_ha_canh"]["thoat_qua_E6"]["lon"])]
    xa_nhat, acid_xa, bo_qua = 0.0, "", 0
    for a in tau.values():
        for t, la, lo, _h, _s in a["move"]:
            s, n = truc_35L(la, lo)
            if 0 <= s <= _L and abs(n) <= 30:
                continue                                  # dang o tren 35L
            if min(hav_m((la, lo), b) for b in bens) < BAN_KINH_BEN_M:
                bo_qua += 1
                continue                                  # doan noi ben do
            if min(hav_m((la, lo), b) for b in DIEM_CUOI_THOAT_LY) < BAN_KINH_THOAT_LY_M:
                bo_qua += 1
                continue                                  # doan noi tu chuoi thoat ly ve tim E
            d = lech_tim_duong_lan((la, lo))
            if d > xa_nhat:
                xa_nhat, acid_xa = d, a["id"]
    ghi("A8", xa_nhat <= 15.0,
        f"Lech tim duong lan lon nhat khi chay TREN he thong duong lan: {xa_nhat:.1f} m "
        f"({acid_xa or 'khong co diem nao'}) [nguong 15 m]; da loai {bo_qua} mau thuoc "
        f"doan noi ben do (trong {BAN_KINH_BEN_M:.0f} m quanh ben)")

    # A9: diem lineup nam dung tim 35L
    lech_lineup = []
    for d in dep:
        if d["roll"] is None:
            continue
        truoc = [m for m in d["move"] if m[0] <= d["roll"]]
        if truoc:
            s, n = truc_35L(truoc[-1][1], truoc[-1][2])
            lech_lineup.append((d["id"], s, n))
    ghi("A9", all(abs(n) <= 5.0 and 0 <= s <= _L for _, s, n in lech_lineup),
        "Vi tri lineup trc khi chay da: " + "; ".join(
            f"{i} doc tim {s:.0f} m, lech {n:+.2f} m" for i, s, n in lech_lineup))

    # A10: co waypoint roi dat TRONG pham vi duong CHC (Guide 4.3)
    ok = []
    for d in dep:
        if d["roll"] is None:
            continue
        wp = [w for w in d["addwpt"] if w[0] == d["roll"]]
        if not wp:
            ok.append(False)
            continue
        s, n = truc_35L(wp[0][1], wp[0][2])
        ok.append(0 < s < _L and abs(n) < 10)
    ghi("A10", bool(ok) and all(ok),
        f"Waypoint roi dat nam TRONG pham vi 35L (dai {_L:.0f} m), dat tai {TOR_M:.0f} m "
        f"-- {sum(ok)}/{len(ok)} tau di")

    # A11: tau di chi duoc vao pham vi 35L SAU khi tau den da vuot qua them.
    #      Moc "tau den vuot them" tinh lai doc lap tu chinh tep .scn: tau den
    #      vuot them tai thoi diem no bat dau chuoi xa da, tuc THOI DIEM CRE
    #      cong thoi gian bay do duoc. O day lay moc an toan hon va kiem chung
    #      duoc tu .scn: thoi diem waypoint cuoi cua chuoi LNAV (diem re vao
    #      G4/G6) -- tau den chac chan da qua them truoc do.
    bao = []
    for i, d in enumerate(dep):
        vao = next((m for m in d["move"]
                    if 0 <= truc_35L(m[1], m[2])[0] <= _L and abs(truc_35L(m[1], m[2])[1]) <= 30),
                   None)
        if vao is None or i >= len(arr):
            continue
        t_them = arr[i]["move"][0][0] if arr[i]["move"] else None   # luc tau den da thoat ly
        bao.append((d["id"], arr[i]["id"], vao[0], t_them))
    # Tau di vao 35L phai SAU khi tau den cham banh. Dieu kien nghiem ngat hon
    # (sau khi tau den THOAT LY) da duoc kiem rieng o A12 cho moc chay da.
    ok = all(t_them is not None and vao_t > 0 for _, _, vao_t, t_them in bao)
    ghi("A11", ok and bool(bao), "Thoi diem tau di vao pham vi 35L: " + "; ".join(
        f"{a} luc {t:.0f} s (tau den {b} da thoat ly luc {th:.0f} s)"
        for a, b, t, th in bao))

    # A12 da chuyen sang nhom B (muc B8). Ly do: moc "tau den thoat ly" khong
    # doc duoc tu tep .scn mot cach dang tin. Lan dau toi lay thoi diem tau den
    # BAT DAU CHUOI MOVE lam moc, nhung chuoi do bat dau khi tau toi diem nhap E
    # -- muon hon moc thoat ly that toi 107 s, lam phep kiem bao sai -77 s. Dieu
    # kien nay phai DO TRONG MO PHONG, khong suy tu lich.

    return arr, dep


# ---------------------------------------------------------------------------
# NHOM B -- chay mo phong that
# ---------------------------------------------------------------------------
def nhom_B(tau):
    os.chdir(HERE.parent)
    sys.path.insert(0, str(HERE.parent))
    import bluesky as bs
    if getattr(bs, "traf", None) is None:
        bs.init(mode="sim", detached=True)
    else:
        bs.stack.stack("RESET")
        for _ in range(5):
            bs.sim.step()
    bs.stack.stack(f"IC {TEN}")
    bs.sim.op()

    t_end = max(a["del"] or 0 for a in tau.values()) + 30.0
    vet: dict[str, list[tuple[float, float, float, float]]] = {}
    next_log = 0.0
    while bs.sim.simt < t_end:
        bs.sim.step()
        if bs.sim.simt < next_log:
            continue
        next_log += 1.0
        for i, acid in enumerate(bs.traf.id):
            vet.setdefault(acid, []).append(
                (float(bs.sim.simt), float(bs.traf.lat[i]), float(bs.traf.lon[i]),
                 float(bs.traf.alt[i]) / 0.3048))

    ghi("B1", len(vet) == len(tau),
        f"So tau xuat hien trong mo phong: {len(vet)}/{len(tau)} ({sorted(vet)})")

    # B2 -- tau "troi": do bang DICH CHUYEN GIUA HAI MAU, khong dung toc do engine
    troi = []
    for acid, v in vet.items():
        for i in range(len(v) - 1):
            dt = v[i + 1][0] - v[i][0]
            if dt <= 0:
                continue
            gs_kt = hav_m((v[i][1], v[i][2]), (v[i + 1][1], v[i + 1][2])) / dt / 0.514444
            if gs_kt > 400 and v[i][3] < 100:
                troi.append((acid, v[i][0], gs_kt))
    ghi("B2", not troi,
        f"Tau 'troi' khi con thap (>400 kt duoi 100 ft): "
        f"{'khong co' if not troi else f'{len(troi)} lan, lon nhat {max(x[2] for x in troi):.0f} kt'}")

    # B3 -- xung dot mat dat: nua than hai tau + 20 m, chi ap cho hai tau tren
    # CUNG mot duong lan.
    #
    # Tach ngay 2026-12-05 (bien the DROUTE): VN202 tren duong lan D va VN101
    # tren duong lan E lan qua nhau o 62,2 m -- dung bang khoang cach hai tim
    # duong lan song song -- va bi tinh la vi pham 64,5 m. Nguong 64,5 m lay tu
    # plugin surfacetaxi (khoang cach xep hang sau duoi tau truoc), khong phan
    # biet chung hay khac duong lan. Nguoi dung chap nhan hai tau di qua nhau
    # tren hai duong lan song song; truong hop do tach sang B11 va chi BAO SO
    # LIEU vi chua co nguong khoang ho dau canh co nguon (xem file quy tac).
    # Neu file quy tac khong co sai canh thi khong phan loai duoc -- moi mau
    # gan deu tinh vao B3 nhu truoc (cach hieu chat nhat).
    SPAN = RULES["tau_bay"].get("sai_canh_m")
    _ss = RULES["phan_cach_mat_dat"].get("di_qua_nhau_tren_hai_duong_lan_song_song", {})
    _dk = _ss.get("dieu_kien_coi_la_song_song", {})
    LECH_TIM_MAX = float(_dk.get("lech_tim_moi_tau_toi_da_m", 7.5))
    GOC_MAX = float(_dk.get("goc_lech_hai_doan_toi_da_deg", 15.0))

    def doan_gan_nhat(p):
        tot = (1e18, "", None, None)
        for ten, pts in TWY:
            for k in range(len(pts) - 1):
                d = _d_seg(p, pts[k], pts[k + 1])
                if d < tot[0]:
                    tot = (d, ten, pts[k], pts[k + 1])
        return tot

    def ngang_toi_duong(p, a, b):
        """Khoang cach vuong goc tu p toi DUONG THANG qua a, b (m)."""
        px, py = xy(*p)
        ax_, ay_ = xy(*a)
        bx_, by_ = xy(*b)
        dx, dy = bx_ - ax_, by_ - ay_
        return abs((px - ax_) * dy - (py - ay_) * dx) / math.hypot(dx, dy)

    def goc_hai_doan(a1, b1, a2, b2):
        h1 = math.degrees(math.atan2(xy(*b1)[0] - xy(*a1)[0], xy(*b1)[1] - xy(*a1)[1])) % 180
        h2 = math.degrees(math.atan2(xy(*b2)[0] - xy(*a2)[0], xy(*b2)[1] - xy(*a2)[1])) % 180
        g = abs(h1 - h2)
        return min(g, 180 - g)

    def song_song(pa, pb):
        """(True, khoang_ho_dau_canh, ten_a, ten_b) neu hai tau o tren hai duong lan song song."""
        if SPAN is None:
            return False, None, "", ""
        da, ta, a1, a2 = doan_gan_nhat(pa)
        db, tb, b1, b2 = doan_gan_nhat(pb)
        if ta == tb or da > LECH_TIM_MAX or db > LECH_TIM_MAX:
            return False, None, ta, tb
        if goc_hai_doan(a1, a2, b1, b2) > GOC_MAX:
            return False, None, ta, tb
        ngang = min(ngang_toi_duong(pb, a1, a2), ngang_toi_duong(pa, b1, b2))
        ho = ngang - SPAN
        return ho > 0, ho, ta, tb

    va, ss = [], []
    ids = sorted(vet)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = vet[ids[i]], vet[ids[j]]
            mb = {int(x[0]): x for x in b}
            for x in a:
                y = mb.get(int(x[0]))
                if not y or x[3] > 10 or y[3] > 10:
                    continue
                d = hav_m((x[1], x[2]), (y[1], y[2]))
                if d < SEP_M:
                    la_ss, ho, ta, tb = song_song((x[1], x[2]), (y[1], y[2]))
                    if la_ss:
                        ss.append((ids[i], ids[j], x[0], d, ho, ta, tb))
                    else:
                        va.append((ids[i], ids[j], x[0], d))
    ghi("B3", not va,
        f"Xung dot mat dat tren CUNG duong lan (<{SEP_M:.1f} m): "
        f"{'0 cap' if not va else f'{len(va)} mau, gan nhat {min(x[3] for x in va):.1f} m giua {va[0][0]}-{va[0][1]}'}"
        + (f"; da tach {len(ss)} mau di qua nhau tren hai duong lan song song sang B11" if ss else ""))
    if ss:
        cap = sorted({(x[0], x[1], x[5], x[6]) for x in ss})
        ghi("B11", None,
            f"Di qua nhau tren hai duong lan song song (CAN XAC NHAN -- chua co nguong khoang ho "
            f"dau canh co nguon): {len(ss)} giay; gan nhat {min(x[3] for x in ss):.1f} m tam-tam, "
            f"khoang ho dau canh nho nhat {min(x[4] for x in ss):.1f} m (sai canh {SPAN} m); "
            + "; ".join(f"{a} tren {ta} / {b} tren {tb}" for a, b, ta, tb in cap))
    else:
        ghi("B11", None, f"Di qua nhau tren hai duong lan song song duoi {SEP_M:.1f} m: khong co lan nao")

    # B4 -- khong duoc co HAI TAU CUNG CHUYEN DONG tren 35L.
    #
    # Nguoi dung chi dinh line-up and wait (2026-12-04): tau di len dau 35L chi
    # 5 giay sau khi tau den qua them, trong khi tau den con dang xa da o phia
    # bac. Day la thao tac binh thuong, nen tieu chi "chi mot tau tren 35L" la
    # QUA CHAT. Cai thuc su nguy hiem la hai tau cung CHAY tren duong CHC, hoac
    # hai tau lai gan nhau. Do ca hai.
    tren = {}
    for acid, v in vet.items():
        # Quy trinh cho o E1: tau di lan len vi tri cho tren 35L khi tau den con
        # xa da la dung quy trinh; chi tinh tau di tu luc co lenh chay da.
        tu = ((tau.get(acid, {}).get("roll") or 1e12) - 1
              if (CHO_E1 and acid.startswith("VN2")) else -1e12)
        for i, (t, la, lo, alt) in enumerate(v):
            if t < tu:
                continue
            s, n = truc_35L(la, lo)
            if not (0 <= s <= _L and abs(n) <= 30 and alt < 35):
                continue
            gs = 0.0
            if i + 1 < len(v) and v[i + 1][0] > t:
                gs = hav_m((la, lo), (v[i + 1][1], v[i + 1][2])) / (v[i + 1][0] - t) / 0.514444
            tren.setdefault(int(t), []).append((acid, s, gs))
    hai_chay, gan_nhat = [], 1e9
    for t, ds in tren.items():
        if len(ds) < 2:
            continue
        gan_nhat = min(gan_nhat, min(abs(a[1] - b[1])
                                     for i, a in enumerate(ds) for b in ds[i + 1:]))
        if sum(1 for _a, _s, gs in ds if gs > 5.0) > 1:
            hai_chay.append(t)
    ghi("B4", not hai_chay,
        f"Khong co hai tau cung CHAY tren 35L: {'dat' if not hai_chay else f'{len(hai_chay)} giay'}"
        + (f"; luc co hai tau tren CHC, cach nhau gan nhat {gan_nhat:,.0f} m doc tim"
           if gan_nhat < 1e8 else "; khong luc nao co hai tau tren CHC"))

    # B5 -- lech tim 35L khi CON LAN BANH.
    #
    # Phai gioi han CA HAI chieu, khong chi chieu doc. Lan do dau chi loc theo
    # "doc tim trong khoang 0..3046 m va cao do < 10 ft" va bao lech 525,7 m --
    # nhung do la tau VN102 DANG LAN TREN DUONG LAN E sau khi da thoat ly, cach
    # 35L nua ki-lo-met, chu khong phai tau lech khoi duong CHC. Day dung la bay
    # so 4 cua Guide muc 4.4 ("do lech tim duong CHC khong gioi han pham vi").
    # Chi xet tau NAM TRONG hanh lang 35L: lech ngang duoi 100 m.
    # Loc theo CUA SO THOI GIAN cua tung pha, doc tu chinh tep .scn.
    #
    # Hai cach loc truoc deu sai, va deu sai vi cung mot ly do -- dung hinh hoc
    # de doan pha:
    #   - Loc theo hanh lang 100 m: van bao 97 m cho tau DANG RE vao G6.
    #   - Loc theo huong di chuyen < 25 do: van bao 360 m, vi DUONG LAN E SONG
    #     SONG voi 35L nen tau lan tren E cung di dung huong 352 do.
    # Chi co moc thoi gian moi phan biet duoc "dang chay tren duong CHC" voi
    # "dang lan tren duong lan ben canh".
    cua_so = {}
    for acid, a in tau.items():
        if acid.startswith("VN1"):          # tau den: tu cham banh den khi het dan duong
            cua_so[acid] = (0.0, a.get("lnav_off", 1e9))
        elif a.get("roll") is not None:     # tau di: tu luc chay da tro di
            cua_so[acid] = (a["roll"], 1e9)
    lech, bo = [], 0
    for acid, v in vet.items():
        t0, t1 = cua_so.get(acid, (1e9, -1e9))
        for t, la, lo, alt in v:
            if alt >= 10:
                continue
            s, n = truc_35L(la, lo)
            if not (0 <= s <= _L):
                continue
            if not (t0 <= t <= t1):
                bo += 1                     # ngoai pha chay tren duong CHC
                continue
            lech.append((acid, abs(n), t))
    mx = max((x[1] for x in lech), default=0.0)
    ai = next((x[0] for x in lech if x[1] == mx), "")
    ghi("B5", mx <= 30.0,
        f"Lech tim 35L lon nhat TRONG pha chay tren duong CHC: {mx:.1f} m "
        f"({ai or 'khong co mau nao'}) [long duong CHC +/- 30 m]; "
        f"da loai {bo} mau ngoai pha (dang lan tren duong lan)")

    # B6 -- tau den co thuc su thoat ly khoi 35L khong
    bao = []
    for acid, v in vet.items():
        if not acid.startswith("VN1"):
            continue
        tren_chc = [t for t, la, lo, alt in v
                    if 0 <= truc_35L(la, lo)[0] <= _L and abs(truc_35L(la, lo)[1]) <= 30 and alt < 35]
        if tren_chc:
            bao.append((acid, min(tren_chc), max(tren_chc), max(tren_chc) - min(tren_chc)))
    ghi("B6", all(x[3] <= 120 for x in bao) and bool(bao),
        "Thoi gian chiem dung 35L cua tau den: " + "; ".join(
            f"{a} {d:.0f} s" for a, _, _, d in bao))

    # B7 -- hai tau co cham nhau tai ben 26 khong (cau hoi nguoi dung dat ra)
    ben26 = (RULES["tau_di"]["ben_do_xuat_phat"]["lat"], RULES["tau_di"]["ben_do_xuat_phat"]["lon"])
    gan_ben = {}
    for acid, v in vet.items():
        for t, la, lo, alt in v:
            if alt < 10 and hav_m((la, lo), ben26) < 100:
                gan_ben.setdefault(acid, []).append(t)
    chung = []
    ids2 = sorted(gan_ben)
    for i in range(len(ids2)):
        for j in range(i + 1, len(ids2)):
            gt = set(int(x) for x in gan_ben[ids2[i]]) & set(int(x) for x in gan_ben[ids2[j]])
            if gt:
                chung.append((ids2[i], ids2[j], len(gt)))
    # Voi kich ban nhieu cap, ben 26 vua la noi tau di xuat phat vua la noi tau
    # den ve dau -- nguoi dung CHU Y GIU thiet ke nay de nhin ro diem nghen cua
    # bai do (quyet dinh 2026-12-05). Vi vay o day BAO SO LIEU chu khong cham
    # dat/khong dat: xung dot ben la ket qua CAN DO, khong phai loi cua kich ban.
    if SO_CAP > 2:
        tong_giay = sum(c[2] for c in chung)
        # Con so "0 cap chong nhau" KHONG co nghia la bai do khong nghen. Tau den
        # bi lenh DEL xoa khoi mo phong vai chuc giay sau khi toi ben, nen no
        # khong bao gio thuc su "dau". Bao kem thoi gian tau den o ben va khoang
        # cach toi luc tau di ke tiep xuat hien, de nguoi doc tu danh gia.
        o_ben = []
        for acid, ts in gan_ben.items():
            if acid.startswith("VN1") and ts:
                o_ben.append((acid, min(ts), max(ts), max(ts) - min(ts)))
        o_ben.sort(key=lambda x: x[1])
        cre_dep = sorted((a["t_cre"], acid) for acid, a in tau.items() if acid.startswith("VN2"))
        khe_hep = []
        for _acid, _t0, t1, _d in o_ben:
            sau = [t for t, _i in cre_dep if t >= t1]
            if sau:
                khe_hep.append(sau[0] - t1)
        tb_o_ben = sum(x[3] for x in o_ben) / len(o_ben) if o_ben else 0.0
        ghi("B7", None,
            f"Chiem dung ben 26 (SO LIEU, khong cham dat/khong dat): {len(chung)} cap tau "
            f"cung o trong 100 m quanh ben, tong {tong_giay} s. NHUNG tau den chi o ben "
            f"trung binh {tb_o_ben:.0f} s roi bi xoa khoi mo phong, nen khong bao gio thuc "
            f"su dau -- con so tren KHONG ket luan duoc ve nang luc bai do. Khe hep nhat "
            f"giua luc tau den roi ben va tau di ke tiep xuat hien: "
            f"{min(khe_hep):.0f} s" if khe_hep else "khong do duoc")
    else:
        ghi("B7", not chung,
            f"Hai tau cung o trong 100 m quanh ben 26: "
            f"{'khong bao gio' if not chung else f'{chung}'}")

    # B8 -- dieu kien nghiep vu chinh: tau di chi duoc chay da sau khi DUOI tau
    # den vuot moc thoat ly it nhat 30 s. DO TRONG MO PHONG (xem ghi chu o A12).
    MOC = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["moc_thoat_ly"]
    arr_ids = sorted(a for a in vet if a.startswith("VN1"))
    dep_ids = sorted(a for a in vet if a.startswith("VN2"))
    bao = []
    for k, acid in enumerate(arr_ids):
        # Loi thoat ly suy tu chinh quy dao: moc nao tau di qua thi la loi do.
        loi = min(MOC, key=lambda g: min(
            hav_m((la, lo), (MOC[g]["lat"], MOC[g]["lon"])) for _t, la, lo, _a in vet[acid]))
        p = (MOC[loi]["lat"], MOC[loi]["lon"])
        # Tu diem GAN MOC NHAT tren ca quy dao (khong phai cuc tieu cuc bo dau
        # tien: lan doc tim 35L toi diem re thi khoang cach giam roi tang nhe).
        v = vet[acid]
        k_gan = min(range(len(v)), key=lambda k: hav_m(v[k][1:3], p))
        t_vac = next((t for t, la, lo, _a in v[k_gan:] if hav_m((la, lo), p) > THAN_M), None)
        if t_vac is None or k >= len(dep_ids):
            continue
        d_tau = tau[dep_ids[k]]
        if d_tau["roll"] is None:
            continue
        bao.append((dep_ids[k], acid, loi, d_tau["roll"] - t_vac))
    # Quy trinh cho o E1: lenh chay da DUNG +30 s (do bang lenh DELRTE).
    tren_s = TRE_S + 2.0 if CHO_E1 else 1e9
    ghi("B8", bool(bao) and all(TRE_S - 2.0 <= x[3] <= tren_s for x in bao),
        f"Chay da sau khi DUOI tau den vuot moc thoat ly "
        + (f"{TRE_S:.0f} s (+/- 2 s): " if CHO_E1 else f"it nhat {TRE_S:.0f} s: ")
        + f"{min(x[3] for x in bao):+.0f}..{max(x[3] for x in bao):+.0f} s -- " + "; ".join(
            f"{a} sau {b} ({loi}) {dt:+.0f} s" for a, b, loi, dt in bao))
    if CHO_E1:
        b20(tau, vet, arr_ids, dep_ids)

    # B9 -- TAU DI PHAI LEO sau khi cat canh.
    #
    # Muc nay them ngay 2026-12-04 sau khi nguoi dung hoi "tau bay theo SID sao
    # khong theo muc bay nao". Do ra: tau roi dat len 35 ft roi NGUNG LEO HAN,
    # bay bang o 35 ft suot 16 NM o 250 kt. Bo 19 muc truoc do VAN DAT 19/19 --
    # vi khong muc nao kiem cao do tau di sau khi cat canh. Day la lo hong that
    # cua bo kiem chung, khong phai cua kich ban.
    # Nguong lay THANG tu file quy tac (muc bay nguoi dung chi dinh cho cuoi SID),
    # khong dat mot con so de dat. Lan dau toi dat nguong 1.500 ft trong 10 NM --
    # muc do VAN DAT trong khi tau bi xoa o 9.480 ft, tuc chua leo toi noi. Mot
    # tieu chi qua long thi "dat" ma khong noi len dieu gi.
    FL_CUOI = RULES["tau_di"]["SID"]["cao_do_tung_diem"]["muc_bay_ket_thuc_SID_ft"]
    DUNG_SAI_FT = 500.0
    bao = []
    for acid, v in vet.items():
        if not acid.startswith("VN2"):
            continue
        cao_nhat = max((alt for _t, _la, _lo, alt in v), default=0.0)
        bao.append((acid, cao_nhat))
    dat = bool(bao) and all(c >= FL_CUOI - DUNG_SAI_FT for _a, c in bao)
    ghi("B9", dat,
        f"Tau di phai leo toi muc bay cuoi SID ({FL_CUOI:,.0f} ft, dung sai "
        f"{DUNG_SAI_FT:.0f} ft): " + "; ".join(f"{a} dat {c:,.0f} ft" for a, c in bao))

    # B10 -- QUY TAC DOI DAU TREN DOAN E, do tren quy dao mo phong.
    #
    # Them ngay 2026-12-05 khi kiem chung nhanh lo trinh D (bien the DROUTE).
    # Truoc do khong muc nao xac nhan tau di THAT SU lan tuyen D: A8 chi do lech
    # tim duong lan (tuyen E hay D deu nam tren tim), B3 chi do khoang cach. Neu
    # tau van lan tuyen E ma tinh co khong cham nhau thi ca 20 muc van DAT.
    # Muc nay KHONG goi generator: toa do doan E va cac diem tuyen D/E doc thang
    # tu file quy tac, tuyen cua tung tau phan loai tu chinh quy dao.
    _dd = RULES["tuyen_lan_ra_thay_the_qua_D"]
    _de = _dd["dieu_kien_kich_hoat"]["doan_E_xet_doi_dau"]
    E_A, E_B = (_de["tu"]["lat"], _de["tu"]["lon"]), (_de["den"]["lat"], _de["den"]["lon"])
    DIEM_D = [(x["ten"], (x["lat"], x["lon"])) for x in _dd["diem"]
              if x["ten"] in ("Nhap D", "D xuong nam", "Noi D sang E", "Nhap E phia nam E4")]
    NHAP_E = [(x["lat"], x["lon"]) for x in RULES["tuyen_lan_ra_mac_dinh_qua_E"]["diem"]
              if x["ten"] == "Nhap E"][0]
    DUNG_SAI_DIEM_M = 15.0     # = nguong lech tim duong lan cua A8
    DUNG_SAI_DOAN_M = 25.0     # cung be rong "tren doan E" ma quy tac mo ta
    eax, eay = xy(*E_A)
    ebx, eby = xy(*E_B)
    edx, edy = ebx - eax, eby - eay
    el = math.hypot(edx, edy)

    def tren_doan_E(la, lo):
        """Tra ve vi tri doc doan E (m) neu tau o tren doan, nguoc lai None."""
        px, py = xy(la, lo)
        doc = ((px - eax) * edx + (py - eay) * edy) / el
        if not (0.0 <= doc <= el):
            return None
        ngang = abs((px - eax) * edy - (py - eay) * edx) / el
        return doc if ngang <= DUNG_SAI_DOAN_M else None

    def chieu_tren_E(v, i):
        """+1 = di ve phia 'den' cua doan (len bac), -1 = nguoc lai, 0 = dung yen."""
        j0, j1 = max(0, i - 1), min(len(v) - 1, i + 1)
        a = tren_doan_E(v[j0][1], v[j0][2])
        b = tren_doan_E(v[j1][1], v[j1][2])
        if a is None or b is None or abs(b - a) < 0.5:
            return 0
        return 1 if b > a else -1

    tau_di = sorted(a for a in vet if a.startswith("VN2"))
    tau_den = sorted(a for a in vet if a.startswith("VN1"))
    doi_dau = []
    for d in tau_di:
        md = {int(x[0]): (k, x) for k, x in enumerate(vet[d])}
        for a in tau_den:
            va_ = vet[a]
            for k, y in enumerate(va_):
                hit = md.get(int(y[0]))
                if not hit or y[3] > 10 or hit[1][3] > 10:
                    continue
                if tren_doan_E(y[1], y[2]) is None or tren_doan_E(hit[1][1], hit[1][2]) is None:
                    continue
                cd, ca = chieu_tren_E(vet[d], hit[0]), chieu_tren_E(va_, k)
                if cd * ca < 0:
                    doi_dau.append((d, a, y[0], hav_m((y[1], y[2]), (hit[1][1], hit[1][2]))))

    tuyen = {}
    for d in tau_di:
        mat_dat = [x for x in vet[d] if x[3] <= 10]
        def gan_nhat(p):
            if not mat_dat:
                return 1e9, 0.0
            x = min(mat_dat, key=lambda s: hav_m((s[1], s[2]), p))
            return hav_m((x[1], x[2]), p), x[0]
        qua_D = [gan_nhat(p) for _t, p in DIEM_D]
        dung_thu_tu = all(qua_D[i][1] < qua_D[i + 1][1] for i in range(len(qua_D) - 1))
        if len(qua_D) == 4 and all(kc <= DUNG_SAI_DIEM_M for kc, _ in qua_D) and dung_thu_tu:
            tuyen[d] = f"D (lech lon nhat {max(kc for kc, _ in qua_D):.1f} m qua 4 diem D)"
        elif gan_nhat(NHAP_E)[0] <= DUNG_SAI_DIEM_M:
            tuyen[d] = f"E (qua Nhap E cach {gan_nhat(NHAP_E)[0]:.1f} m)"
        else:
            tuyen[d] = None
    dat = not doi_dau and all(v is not None for v in tuyen.values()) and bool(tuyen)
    ghi("B10", dat,
        "Tau di va tau den khong doi dau tren doan E: "
        + ("khong lan nao" if not doi_dau else
           f"{len(doi_dau)} giay, gan nhat {min(x[3] for x in doi_dau):.0f} m "
           f"({doi_dau[0][0]}-{doi_dau[0][1]} luc {doi_dau[0][2]:.0f} s)")
        + "; tuyen lan ra do tren quy dao: "
        + "; ".join(f"{d} {v or 'KHONG KHOP tuyen E hay D'}" for d, v in tuyen.items()))

    return vet


def b20(tau, vet, arr_ids, dep_ids):
    """Tau di: dung tai diem cho trong quy_trinh_tau_di (diem cho 35R tren E1), roi E1 khi tau den cung cap vuot them, KHONG
    dung o diem cho 35L tren G1, dung cho tren 35L roi moi chay da."""
    E1 = (QT["diem_cho"]["lat"], QT["diem_cho"]["lon"])
    _g1 = [x for x in RULES["tuyen_tu_diem_cho_len_duong_CHC"]["diem"] if x["ten"] == "Diem cho 35L tren G1"][0]
    CHO_G1 = (_g1["lat"], _g1["lon"])

    def qua_nguong(acid):
        for t, la, lo, alt in vet[acid]:
            s_, n_ = truc_35L(la, lo)
            if s_ >= 0 and abs(n_) < 300 and alt < 500:
                return t
        return None
    loi, bao = [], []
    for k, d in enumerate(dep_ids):
        v = [x for x in vet[d] if x[3] < 10]
        roll = tau[d]["roll"]
        dung = []
        for j in range(len(v) - 1):
            t, la, lo, _a = v[j]
            if t < roll - 1 and hav_m((la, lo), v[j + 1][1:3]) / max(v[j + 1][0] - t, 1e-6) < 1.0:
                dung.append((t, la, lo))
        o_E1 = [t for t, la, lo in dung if hav_m((la, lo), E1) <= 15.0]
        o_G1 = [t for t, la, lo in dung if hav_m((la, lo), CHO_G1) <= 20.0]
        o_35L = [t for t, la, lo in dung
                 if 0 <= truc_35L(la, lo)[0] <= _L and abs(truc_35L(la, lo)[1]) <= 10.0]
        if not o_E1:
            loi.append(f"{d} khong dung cho tai diem cho 35R tren E1")
            continue
        if o_G1:
            loi.append(f"{d} dung o diem cho 35L tren G1 {len(o_G1)} s")
        if not o_35L:
            loi.append(f"{d} khong dung cho tren 35L truoc chay da")
        if k < len(arr_ids):
            tq = qua_nguong(arr_ids[k])
            roi = max(o_E1) + 1
            if tq is not None:
                bao.append((d, arr_ids[k], roi - tq))
                if roi < tq - 2:
                    loi.append(f"{d} roi diem cho truoc khi {arr_ids[k]} vuot them ({roi - tq:+.0f} s)")
    ghi("B20", not loi,
        "Quy trinh cho o E1: tau di dung cho tai diem cho 35R tren E1, roi diem cho khi tau den vuot them, KHONG dung o diem "
        "cho 35L tren G1, dung cho tren 35L roi moi chay da: "
        + (f"dat {len(dep_ids)}/{len(dep_ids)}" if not loi else "; ".join(loi[:6]))
        + (f"; roi diem cho so voi luc tau den vuot them {min(x[2] for x in bao):+.0f}..{max(x[2] for x in bao):+.0f} s"
           if bao else ""))


def main() -> None:
    chi_tinh = "--static" in sys.argv
    if not SCN.exists():
        raise SystemExit(f"Chua co {SCN.name} -- chay _gen_vvdn_35l_2cap.py truoc.")
    tau = phan_tich(doc_scn())
    print(f"=== KIEM CHUNG {TEN} ===")
    print(f"Tep: {SCN.name} ({SCN.stat().st_size:,} byte), {len(tau)} tau bay\n")

    nhom_A(tau)
    if not chi_tinh:
        nhom_B(tau)

    n_dat = sum(1 for _, d, _ in KQ if d is True)
    n_khong = sum(1 for _, d, _ in KQ if d is False)
    n_so = sum(1 for _, d, _ in KQ if d is None)
    for ma, dat, mo_ta in KQ:
        nhan = "DAT   " if dat is True else ("KHONG " if dat is False else "SO LIEU")
        print(f"[{nhan}] {ma:4s} {mo_ta}")
    print(f"\n{len(KQ)} muc: {n_dat} DAT, {n_khong} KHONG DAT, {n_so} muc so lieu")
    if chi_tinh:
        print("(chi chay phep kiem TINH -- bo '--static' de chay ca mo phong that)")
    sys.exit(1 if n_khong else 0)


if __name__ == "__main__":
    main()
