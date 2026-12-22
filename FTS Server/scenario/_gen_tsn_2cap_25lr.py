"""Sinh TSN-2CAP-25LR.scn -- 2 cap cat/ha 25L/25R voi huan lenh dieu kien.

Dac ta nguyen van: tsn_2cap_25lr_spec.md. Quy tac: tsn_2cap_25lr_rules.json.
Chuoi SID: tsn_2cap_25lr_chains.json. Moc do that: TSN-2CAP-25LR.calib.json
(chay _calib_tsn_2cap_25lr.py truoc).

Cac dieu kien DK1-DK4 duoc quy ve LICH HEN GIO TUYET DOI tu calib (tranh bay
ATDIST/DELAY); pha lan dung MOVE nhip 2 s, lenh cuoi 0 kt (guide 4.1/4.2).
Tat dinh 100%: cung dau vao -> cung file.
"""
from __future__ import annotations
import json, math, os, shutil, sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_rules.json"), encoding="utf-8"))
CH = json.load(open(os.path.join(HERE, "tsn_2cap_25lr_chains.json"), encoding="utf-8"))
CAL = json.load(open(os.path.join(HERE, R["san_pham"]["calib"]), encoding="utf-8"))
D = R["diem"]
NHIP = R["lan"]["nhip_move_s"]
# Le an toan: tau DI ke tiep chi VAO duong CHC 25L sau khi tau DI truoc da
# vuot cuoi duong CHC chung nay giay (mot duong CHC khong the co hai tau cung
# luc). Day la rang buoc thay cho dieu kien cu "cho ARR vuot them 25R" -- xem
# ghi chu tai DK1 trong main().
LE_VAO_CHC_S = 10.0
KT = 0.514444  # kt -> m/s


def dis_m(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return math.hypot(dx, dy)


def bearing(p, q):
    dy = (q[0] - p[0]) * 111132.0
    dx = (q[1] - p[1]) * 111320.0 * math.cos(math.radians(p[0]))
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def noi_suy(p, q, f):
    return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]


def diem_theo_hdg(p, hdg, d_m):
    la = p[0] + d_m * math.cos(math.radians(hdg)) / 111132.0
    lo = p[1] + d_m * math.sin(math.radians(hdg)) / (111320.0 * math.cos(math.radians(p[0])))
    return [la, lo]


def in_gio(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def chuoi_move(acid, t0, path, v_vao_kt, v_chay_kt, v_cuoi_kt=0.0,
               decel_ms2=1.2, cat_ngan_cuoi_m=0.0):
    """Phat MOVE moi NHIP giay doc path [(lat,lon),...]:
    vao o v_vao_kt, giam/giu v_chay_kt (re cham hon xu ly boi caller tach doan),
    cuoi doan giam ve v_cuoi_kt va GHIM 0 kt. cat_ngan_cuoi_m: dung som (hang cho).
    Tra ve (lenh[], t_ket_thuc, bang_s_t: [(t, s_m, v_ms)])."""
    # 21/12: BO diem trung/qua gan (<3 m). Vi du that: sau_cat_a cach P5_cho
    # 0,7 m va nam LECH VE PHIA SAU -> doan dau mang huong 18 do, nguoc 154
    # do voi huong dung cho 172 do, lam tau "quay ngoat" dung mot nhip roi
    # moi di tiep (nguoi dung phat hien tren ARR1/ARR2).
    loc = [path[0]]
    for p in path[1:]:
        if dis_m(loc[-1], p) >= 3.0:
            loc.append(p)
    if len(loc) < 2:
        loc = [path[0], path[-1]]
    path = loc
    seg = [dis_m(path[i], path[i + 1]) for i in range(len(path) - 1)]
    S = sum(seg) - cat_ngan_cuoi_m
    v0, vc, ve = v_vao_kt * KT, v_chay_kt * KT, v_cuoi_kt * KT
    lenh, bang = [], []
    t, s, v = 0.0, 0.0, v0
    while s < S - 0.05:
        # quang duong phanh can de ve ve
        d_phanh = max(0.0, (v * v - ve * ve) / (2 * decel_ms2))
        if S - s <= d_phanh + v * NHIP:
            v_moi = max(ve, math.sqrt(max(0.0, v * v - 2 * decel_ms2 * v * NHIP)))
        elif v > vc:
            v_moi = max(vc, v - decel_ms2 * NHIP)
        else:
            v_moi = min(vc, v + 0.8 * NHIP)
        s = min(S, s + (v + v_moi) / 2 * NHIP)
        v = v_moi
        t += NHIP
        # vi tri tai s
        du, idx = s, 0
        while idx < len(seg) - 1 and du > seg[idx]:
            du -= seg[idx]; idx += 1
        f = min(1.0, du / seg[idx]) if seg[idx] > 0 else 1.0
        pos = noi_suy(path[idx], path[idx + 1], f)
        hdg = bearing(path[idx], path[idx + 1])
        # Toc do THAT trong lenh MOVE: engine da va (traffic.move nhan toc do
        # mat dat, het "ho Mach" 0,1-2 m/s) -> datablock hien toc do lan.
        lenh.append((t0 + t, f"MOVE {acid},{pos[0]:.7f},{pos[1]:.7f},0,{hdg:.1f},{v / KT:.1f}"))
        bang.append((t0 + t, s, v))
        if v <= ve + 0.01 and s >= S - 0.05:
            break
    # ghim dung yen tuyet doi
    cuoi = lenh[-1][1].rsplit(",", 1)[0] + ",0.0"
    lenh.append((t0 + t + NHIP, cuoi))
    return lenh, t0 + t + NHIP, bang


def t_qua_diem(bang, path, diem, t0_path_start, them_m=0.0):
    """Thoi diem di qua (s_doc_path cua diem + them_m) theo bang (t,s,v)."""
    # s cua diem tren path
    s_d, s_acc = None, 0.0
    for i in range(len(path) - 1):
        L = dis_m(path[i], path[i + 1])
        d = dis_m(path[i], diem) + dis_m(diem, path[i + 1])
        if abs(d - L) < 3.0:   # diem nam tren doan nay (sai so 3 m)
            s_d = s_acc + dis_m(path[i], diem); break
        s_acc += L
    if s_d is None:
        raise ValueError("diem khong nam tren path")
    muc = s_d + them_m
    for t, s, v in bang:
        if s >= muc:
            return t
    raise ValueError("chua toi diem trong bang")


def main():
    lenh = []  # (t, text)
    def em(t, txt): lenh.append((t, txt))

    # ----- thiet lap + DEFWPT -----
    for x in ("DTMULT 1", "CDMETHOD STATEBASED", "ZONER 3", "ZONEDH 1000",
              "DTLOOK 300", "TRAILS ON"):
        em(0.0, x)
    for w in ("TS424", "TS25R", "TSTD"):
        em(0.0, f"DEFWPT {w},{D[w][0]},{D[w][1]}")
    # Cong 5NM theo quy dinh 3.10.2: tren truc final, 1600ft (3 do), 158kt
    gate5 = diem_theo_hdg(D["TS25R"], bearing(D["TS25R"], D["TS424"]), 5 * 1852.0)
    em(0.0, f"DEFWPT GATE5NM,{gate5[0]:.7f},{gate5[1]:.7f}")
    for w, (la, lo) in CH["defwpt"].items():
        em(0.0, f"DEFWPT {w},{la},{lo}")

    tau = {t["acid"]: t for t in R["tau_bay"]}
    L_M = R["lan"]["chieu_dai_tau_m"]
    plan_ev = {}

    # ========== HA CANH ==========
    duong_cat_qua = [D["P5_cho"], D["sau_cat_a"], D["S8"], D["S8_b"],
                     D["V_cuoi"], R["nguon"]["ben_do"]["stand80"]]
    arr_bang = {}
    for i, acid in enumerate(("ARR1", "ARR2")):
        t0 = tau[acid]["t_cre_s"]
        v = tau[acid]["toc_do_tiep_can"]
        em(t0, f"CRE {acid},{tau[acid]['type']},{D['TS426'][0]},{D['TS426'][1]},249,2825,{v['g10']}")
        em(t0 + 1, f"ADDWPT {acid} TS424 2025 {v['giua']}")
        em(t0 + 1, f"ADDWPT {acid} GATE5NM 1600 {v['g5']}")
        em(t0 + 1, f"ADDWPT {acid} TS25R 50 {v['thr']}")
        em(t0 + 1, f"ADDWPT {acid} TSTD 0 140")
        em(t0 + 1, f"LNAV {acid} ON")
        em(t0 + 1, f"VNAV {acid} ON")
        # ban giao MOVE ngay khi cham dat (truoc waypoint cuoi -> khong bi xoa;
        # van DELRTE cho chac)
        t_cham = t0 + CAL[acid.lower()]["t_cham_s"]
        em(t_cham, f"DELRTE {acid}")
        # 21/12 (sua lan 2 theo nguoi dung): xa da ve 50 kt truoc diem vacate;
        # tu 20 m TRUOC P5_a giam DAN LIEN TUC 50 kt -> 0 kt tai P5_cho
        # (quang ~443 m => decel ~0,75 m/s2, em nhu thuc te).
        cham = CAL[acid.lower()]["cham"]
        L_ab = dis_m([cham["lat"], cham["lon"]], D["P5_a"])
        p20 = noi_suy([cham["lat"], cham["lon"]], D["P5_a"], (L_ab - 20.0) / L_ab)
        mv_a, t_a, _ = chuoi_move(acid, t_cham,
                                  [[cham["lat"], cham["lon"]], p20],
                                  cham["gs_kt"], 50.0, 50.0, decel_ms2=1.6)
        S_b = 20.0 + dis_m(D["P5_a"], D["P5_b"]) + dis_m(D["P5_b"], D["P5_c"]) \
              + dis_m(D["P5_c"], D["P5_cho"])
        decel_b = (50.0 * KT) ** 2 / (2 * S_b)   # giam dan suot quang ve 0
        mv_b, t_het, _ = chuoi_move(acid, t_a,
                                    [p20, D["P5_a"], D["P5_b"], D["P5_c"], D["P5_cho"]],
                                    50.0, 50.0, 0.0, decel_ms2=decel_b)
        for t, x in mv_a[:-1] + mv_b: em(t, x)
        arr_bang[acid] = {"t_cham": t_cham, "t_cho_P5": t_het,
                          "t_thr": t0 + CAL[acid.lower()]["t_thr_s"]}

    # ========== CAT CANH: lan ra + xep hang ==========
    stand14 = R["nguon"]["ben_do"]["stand14"]
    duong_lan_ra = [stand14, D["dau_N"], D["giao_N_S1"], D["S1_truoc_cho"],
                    D["S1_cho_25L"]]
    dep_cho = {}
    for i, acid in enumerate(("DEP1", "DEP2")):
        t0 = tau[acid]["t_lan_ra_s"]
        hdg0 = bearing(stand14, D["dau_N"])
        em(t0, f"CRE {acid},{tau[acid]['type']},{stand14[0]},{stand14[1]},{hdg0:.1f},0,0")
        cat_ngan = 0.0
        if i == 1:
            # DK4: neu DEP1 con o diem cho khi DEP2 toi -> dung cach 30 m + nua
            # than hai tau (muc tieu khong de len nhau)
            mv_thu, t_thu, _ = chuoi_move(acid, t0 + 2, duong_lan_ra, 0, 20.0, 0.0)
            if t_thu > dep_cho["DEP1"]["t_roi_cho"]:
                pass  # DEP1 da roi cho -> toi thang diem cho
            else:
                cat_ngan = R["lan"]["phan_cach_hang_cho_m"] + \
                    (L_M[tau["DEP1"]["type"]] + L_M[tau[acid]["type"]]) / 2
        mv, t_het, bang = chuoi_move(acid, t0 + 2, duong_lan_ra, 0, 20.0, 0.0,
                                     cat_ngan_cuoi_m=cat_ngan)
        for t, x in mv: em(t, x)
        # Ghim mui 326 do tai diem cho S1 theo dac ta nguoi dung
        if cat_ngan == 0:
            em(t_het + NHIP, f"MOVE {acid},{D['S1_cho_25L'][0]},{D['S1_cho_25L'][1]},0,{R['lan']['hdg_cho_S1']},0.0")

        arr_acid = "ARR1" if i == 0 else "ARR2"
        ab = arr_bang[arr_acid]
        # DK1 (sua 22/12 -- nguoi dung dinh chinh dac ta): len dau 25L va dung
        # cho mui 249 NGAY KHI toi diem cho. KHONG cho ARR vuot them 25R: dac
        # ta ban dau buoc cho la SAI vi 25L va 25R la HAI duong CHC rieng (tim
        # cach 365 m) -- tau vao 25L khong xung dot voi tau ha 25R; phu thuoc
        # giua hai duong CHC la ve TIEP CAN SONG SONG, khong phai ve viec vao
        # vi tri cho. Rang buoc that su bat buoc: mot duong CHC khong the co
        # hai tau cung luc -> DEP2 chi vao khi DEP1 da vuot cuoi duong CHC.
        t_dk1 = t_het + NHIP
        if i == 1 and "t_vuot_cuoi" in dep_cho.get("DEP1", {}):
            t_dk1 = max(t_dk1, dep_cho["DEP1"]["t_vuot_cuoi"] + LE_VAO_CHC_S)
        if cat_ngan > 0:
            # Xuat phat tu DIEM DUNG THAT (cach S1_cho cat_ngan m) -> khong giat vi tri
            seg_cuoi = [D["S1_truoc_cho"], D["S1_cho_25L"]]
            L_cuoi = dis_m(*seg_cuoi)
            f = max(0.0, (L_cuoi - cat_ngan) / L_cuoi)
            diem_dung = noi_suy(seg_cuoi[0], seg_cuoi[1], f)
            mv2, t2, _ = chuoi_move(acid, t_dk1, [diem_dung, D["S1_cho_25L"], D["dau_25L"]], 0, 15.0, 0.0)
        else:
            mv2, t2, _ = chuoi_move(acid, t_dk1, [D["S1_cho_25L"], D["dau_25L"]], 0, 15.0, 0.0)
        for t, x in mv2: em(t, x)
        em(t2 + NHIP, f"MOVE {acid},{D['dau_25L'][0]},{D['dau_25L'][1]},0,{R['lan']['hdg_dau_25L']},0.0")

        # DK2 (sua 18/12): 30 s sau khi CANG CHINH cham 25R -> chay da
        t_roll = max(ab["t_cham"] + 30.0, t2 + 2 * NHIP)
        run_m = R["lan"]["chay_da_m"]["HEAVY" if tau[acid]["type"] == "B78X" else "MEDIUM"]
        lift = diem_theo_hdg(D["dau_25L"], R["lan"]["hdg_dau_25L"], run_m)
        sid = tau[acid]["sid"]
        spd_roll = 180 if tau[acid]["type"] == "B78X" else 160   # HEAVY can > Vr
        # Giu truc CHC: diem boc + diem cuoi 25L deu FLYOVER -> chi re ve fix
        # SID dau tien SAU khi qua het duong CHC (TS638 lech 90° khoi truc,
        # fly-by se nghieng canh ngay luc boc — nguoi dung bao 18/12).
        em(t_roll, f"ADDWPT {acid} FLYOVER")
        em(t_roll, f"ADDWPT {acid} {lift[0]:.7f},{lift[1]:.7f} 35 {spd_roll}")
        # 21/12: BO diem cuoi-CHC (toa do lech ~3 do khoi truc -> re phai 8 do
        # ngay diem boc); P5PCA/TS616 deu tren truc 249 nen bay thang tu lift.
        em(t_roll, f"ADDWPT {acid} FLYBY")
        for leg in CH[sid]["route"]:
            w, alt, spd = leg.split(",")
            if w == "P5PCA":   # CA-end 11,6 NM: FLYOVER de khong re truoc diem
                em(t_roll, f"ADDWPT {acid} FLYOVER")
                em(t_roll, f"ADDWPT {acid} {w} {alt} {spd}")
                em(t_roll, f"ADDWPT {acid} FLYBY")
                continue
            em(t_roll, f"ADDWPT {acid} {w} {alt} {spd}")
        em(t_roll, f"LNAV {acid} ON")
        em(t_roll, f"VNAV {acid} ON")
        # Tau DUNG YEN 0 kt bat buoc can SPD moi lan banh, nhung SPD dat
        # swvnavspd=False (autopilot.selspdcmd) -> VNAV mat quyen quan ly toc
        # do, tau kep o toc do toi thieu sach canh cua BADA suot pha leo
        # (do duoc A320 183 kt) thay vi bam khong che SID. Phat LAI VNAV ON
        # sau khi da lan de tra quyen -- do duoc 230 kt tai 6.000 ft, dung SID.
        em(t_roll, f"SPD {acid} {spd_roll}")
        em(t_roll + 20.0, f"VNAV {acid} ON")
        t_vuot_cuoi = t_roll + CAL["dep_vuot_cuoi_25L_s"][tau[acid]["type"]]
        dep_cho[acid] = {"t_toi_cho": t_het, "t_roi_cho": t_dk1,
                         "t_roll": t_roll, "t_vuot_cuoi": t_vuot_cuoi}
        plan_ev[acid] = dep_cho[acid]

        # DK3: ARR cat qua 25L ve stand 80
        t_cross = max(t_vuot_cuoi, ab["t_cho_P5"]) + NHIP
        mv3, t3, _ = chuoi_move(arr_acid, t_cross, duong_cat_qua, 0, 20.0, 0.0)
        for t, x in mv3: em(t, x)
        # Vao ben 80: xoay mui huong do 161 do, bien mat sau 10 s (18/12)
        sb80 = R["nguon"]["ben_do"]["stand80"]
        em(t3 + NHIP, f"MOVE {arr_acid},{sb80[0]},{sb80[1]},0,161.0,0.0")
        em(t3 + NHIP + 10.0, f"DEL {arr_acid}")
        plan_ev[arr_acid] = {**{k: round(v, 1) for k, v in ab.items()
                                if isinstance(v, float)},
                             "t_cat_qua": round(t_cross, 1),
                             "t_ve_ben80": round(t3, 1)}

    # ----- xuat file -----
    lenh.sort(key=lambda x: x[0])
    out = os.path.join(HERE, R["san_pham"]["scn"])
    if os.path.exists(out):
        bk = os.path.join(HERE, "Backup", f"TSN-2CAP-25LR_{datetime.now():%Y%m%d_%H%M%S}.scn")
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(out, bk)
    dong = ["# @meta-start",
            "# @title: 2 cap cat/ha 25L-25R — huan lenh dieu kien (DK1-DK4)",
            "# @tags: TSN, 25L-25R, ILS-25R, taxi, dieu-kien, 2.5-phut",
            "# @desc: Ha ILS 25R tu TS426 (2 chuyen, gian cach 150 s); cat 25L B78X/PATMA 5P + A321/NIXIV 5A; lan dung tuyen nguoi dung ve (N-S1, P5-S8-V); DK1 vuot them -> len CHC, DK2 duoi qua P5+30s -> chay da, DK3 qua cuoi CHC -> cat qua ve ben 80, DK4 hang cho cach 30 m.",
            "# @desc: Dieu kien quy ve lich hen gio sau hieu chuan (calib.json); kiem chung doc lap tung DK bang vet. Decision-support / Non-operational.",
            "# @meta-end",
            f"# {R['kich_ban']} -- sinh boi _gen_tsn_2cap_25lr.py (tat dinh)"]
    for t, x in lenh:
        dong.append(f"{in_gio(t)}>{x}")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(dong) + "\n")
    json.dump({"kich_ban": R["kich_ban"], "su_kien": plan_ev},
              open(os.path.join(HERE, R["san_pham"]["plan"]), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=lambda o: round(o, 2))
    print(f"Da sinh {R['san_pham']['scn']}: {len(dong)} dong")
    for k, v in plan_ev.items():
        print(" ", k, json.dumps(v, ensure_ascii=False, default=lambda o: round(o, 1))[:150])


if __name__ == "__main__":
    main()
