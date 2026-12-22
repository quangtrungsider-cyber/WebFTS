"""Sinh VVTS-48F-TS426.scn -- 48 chuyen theo SID/STAR, hoi tu TS426 150 s.

Dau vao : vvts_48f_rules.json, tsn48_chains.json, VVTS-48F-TS426.calib.json
Dau ra  : Kich_ban_TSN-LT_NEW/VVTS-48F-TS426.scn + .plan.json

Nguyen tac:
  - Truoc TS426: lich duoc tinh NGUOC tu hieu chuan de moi chuyen qua TS426
    dung moc (i-1)*150 s (Che do A: tha giua duong luc T=0 neu can).
  - Sau TS426 : KHONG ep thoi gian/toc do -- tau bay tu do theo BADA.
  - DEP       : cat canh tu 25L theo lich 150 s, bay dung SID.
Tat dinh 100%.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _tsn48_common import (DAU_25L, HDG_25L, HERE, MA_PTB, bearing, chuoi_day_du,
                           chuoi_move, diem_theo_hdg, doc_du_lieu, doc_mat_dat,
                           dong_addwpt, dong_defwpt, in_gio, kc_m, so_alt)


BADA_TO = json.load(open(os.path.join(HERE, "tsn48_bada_toc_do_cat_canh.json"),
                        encoding="utf-8"))


def main():
    rules, chains = doc_du_lieu()
    calib = json.load(open(os.path.join(HERE, rules["san_pham"]["calib"]), encoding="utf-8"))
    tp = rules["tham_so"]
    lenh, da_co, plan = [], set(), {"arr": [], "dep": []}

    def em(t, txt):
        lenh.append((t, txt))

    for x in ("DTMULT 1", "CDMETHOD STATEBASED", "RESO OFF", "ZONER 3",
              "ZONEDH 1000", "DTLOOK 300", "TRAILS ON"):
        em(0.0, x)

    # ---------- DEFWPT cho moi PTB duoc dung ----------
    chuoi = {}
    # ARR: moi chuyen co chuoi RIENG vi toc do tiep can khac nhau (3.10.2)
    for a in rules["arr"]:
        w = chuoi_day_du(a["star"], chains, a.get("toc_do_tiep_can"))
        ma = MA_PTB[a["star"]]
        for x in w:                       # ten DEFWPT rieng tung chuyen
            x["ten_scn"] = f"A{a['thu_tu']:02d}{x['ten_scn'][len(ma):] if x['ten_scn'].startswith(ma) else x['ten_scn']}"[:8]
        chuoi[("ARR", a["callsign"])] = w
        for d in dong_defwpt(w, da_co):
            em(0.0, d)
    for d_ in rules["dep"]:
        if ("DEP", d_["sid"]) not in chuoi:
            w = chuoi_day_du(d_["sid"], chains)
            chuoi[("DEP", d_["sid"])] = w
            for d in dong_defwpt(w, da_co):
                em(0.0, d)

    # ---------- Hinh hoc mat dat (dung chung voi TSN-2CAP-25LR) ----------
    D, LAN, BEN = doc_mat_dat()
    NHIP = float(LAN["nhip_move_s"])
    # Le an toan: tau DI ke tiep chi toi vi tri dung cho S1 sau khi tau truoc
    # da ra khoi S1 (len duong CHC) it nhat chung nay giay. Chi co MOT vi tri
    # dung cho nen day la rang buoc cung.
    LE_VAO_CHO_S = 10.0
    # Le an toan: tau DI ke tiep chi VAO duong CHC 25L sau khi tau DI truoc da
    # vuot cuoi duong CHC chung nay giay. Day la rang buoc bat buoc (mot duong
    # CHC khong the co hai tau cung luc), thay cho dieu kien cu "cho tau DEN
    # vuot them 25R" von khong dung ve khai thac.
    LE_VAO_CHC_S = 10.0
    duong_lan_ra = [tuple(BEN["stand14"]), tuple(D["dau_N"]), tuple(D["giao_N_S1"]),
                    tuple(D["S1_truoc_cho"]), tuple(D["S1_cho_25L"])]
    duong_len_chc = [tuple(D["S1_cho_25L"]), tuple(D["dau_25L"])]
    duong_cat_qua = [tuple(D["P5_cho"]), tuple(D["sau_cat_a"]), tuple(D["S8"]),
                     tuple(D["S8_b"]), tuple(D["V_cuoi"]), tuple(BEN["stand80"])]
    lift = diem_theo_hdg(DAU_25L, HDG_25L, float(tp["chay_da_m"]))
    cap_dep = {d["thu_tu"]: d for d in rules["dep"]}
    moc = {}            # thu_tu -> cac moc thoi gian cua cap

    # ---------- LUONG DEN ----------
    for a in rules["arr"]:
        acid, wps = a["callsign"], chuoi[("ARR", a["callsign"])]
        c = calib["chuyen"].get(acid)
        if not c:
            print(f"  !! {acid}: thieu hieu chuan, bo qua"); continue
        if c["che_do"] == "diem_dau_STAR":
            t0 = c["t_spawn_s"]
            w0 = wps[0]
            hdg = bearing((w0["lat"], w0["lon"]), (wps[1]["lat"], wps[1]["lon"]))
            alt0, spd0 = so_alt(w0["alt"]) or 20000, w0["spd"] or "280"
            em(t0, f"CRE {acid},{a['type']},{w0['lat']:.6f},{w0['lon']:.6f},"
                   f"{hdg:.1f},{alt0:.0f},{spd0}")
            con = wps[1:]
            diem_tha = w0["ten_goc"] or w0["ten_scn"]
        else:
            t0, v = 0.0, c["vi_tri"]
            em(t0, f"CRE {acid},{a['type']},{v['lat']:.6f},{v['lon']:.6f},"
                   f"{v['hdg']:.1f},{v['alt_ft']:.0f},{v['cas_kt']:.0f}")
            con = wps[c["wp_bat_dau"]:]
            spd0 = v["cas_kt"]
            diem_tha = f"giua STAR (sau {c['tau_tren_vet_s']:.0f} s)"
        for d in dong_addwpt(acid, con):
            em(t0 + 1, d)
        em(t0 + 1, f"LNAV {acid} ON")
        em(t0 + 1, f"VNAV {acid} ON")
        # KHONG phat SPD cho tau dang bay (xem ghi chu trong _calib_vvts48f.py)

        # ----- PHA MAT DAT (giong TSN-2CAP-25LR) -----
        cham = calib["cap"].get(acid, {}).get("cham")
        if cham:
            t_td = a["T_target_TS426_s"] + cham["dt_tu_TS426_s"]
            em(t_td, f"DELRTE {acid}")
            # Xa da: ve 50 kt truoc diem vacate, tu 20 m truoc P5_a giam DAN ve 0
            p_cham = (cham["lat"], cham["lon"])
            L_ab = kc_m(p_cham, tuple(D["P5_a"]))
            f20 = max(0.0, (L_ab - 20.0) / L_ab)
            p20 = (p_cham[0] + (D["P5_a"][0] - p_cham[0]) * f20,
                   p_cham[1] + (D["P5_a"][1] - p_cham[1]) * f20)
            mv_a, t_a = chuoi_move(acid, t_td, [p_cham, p20], cham["gs_kt"],
                                   50.0, 50.0, decel_ms2=1.6, nhip=NHIP)
            duong_vao = [p20, tuple(D["P5_a"]), tuple(D["P5_b"]),
                         tuple(D["P5_c"]), tuple(D["P5_cho"])]
            S_b = sum(kc_m(duong_vao[i], duong_vao[i + 1]) for i in range(len(duong_vao) - 1))
            mv_b, t_cho = chuoi_move(acid, t_a, duong_vao, 50.0, 50.0, 0.0,
                                     decel_ms2=(50.0 * 0.514444) ** 2 / (2 * S_b),
                                     nhip=NHIP)
            for t, x in mv_a[:-1] + mv_b:
                em(t, x)
            moc[a["thu_tu"]] = {"t_td": t_td, "t_thr": t_td - 4.5, "t_cho_P5": t_cho,
                                "acid_arr": acid}
        plan["arr"].append({"callsign": acid, "type": a["type"], "star": a["star"],
                            "diem_tha": diem_tha, "t_spawn_s": round(t0, 1),
                            "ete_s": c["ete_s"], "t_target_TS426_s": a["T_target_TS426_s"],
                            "che_do": c["che_do"],
                            "t_cham_banh_s": round(moc.get(a["thu_tu"], {}).get("t_td", 0), 1)})

    # ---------- LUONG DI: lan tu ben 14 -> cho S1 -> vao CHC -> chay da ----------
    # Cap i: DEP(i) di cung nhip voi ARR(i).
    #   DK1 (sua 22/12): vao duong CHC 25L va dung cho MUI 249 ngay khi duong
    #       CHC trong -- KHONG cho tau DEN vuot them 25R. Dac ta ban dau buoc
    #       cho tau DEN vuot them la SAI (nguoi dung dinh chinh): 25L va 25R la
    #       HAI duong CHC rieng (tim cach 365 m), tau vao 25L khong xung dot voi
    #       tau ha 25R. Rang buoc that su bat buoc la khong duoc co HAI tau cung
    #       luc tren 25L -> chi vao khi tau DI truoc da vuot cuoi duong CHC.
    #   DK2: chay da sau khi ARR cung cap cham banh +30 s (giu nguyen).
    #   DK3: ARR cat qua 25L sau khi DEP vuot cuoi CHC (giu nguyen).
    t_ra_truoc = t_tren_chc_truoc = t_vuot_cuoi_truoc = None
    for d in rules["dep"]:
        acid, wps = d["callsign"], chuoi[("DEP", d["sid"])]
        i = d["thu_tu"]
        m = moc.get(i)
        # Toc do cat canh theo BADA 3: 1,2 x VstallTO + 5 kt (trich tu file
        # .OPF, xem tsn48_bada_toc_do_cat_canh.json). Truoc day dat tay
        # 160/180 kt -- lech toi 41 kt so voi BADA (A333 139 vs 180).
        spd_roll = BADA_TO.get(d["type"], {}).get("v_cat_canh_kt", 150)
        # thu lan ra de biet mat bao lau tu ben 14 den diem cho
        _thu, t_thu = chuoi_move(acid, 0.0, duong_lan_ra, 0, float(LAN["v_thang_kt"]),
                                 0.0, nhip=NHIP)
        T_ra = t_thu
        _thu2, T_len = chuoi_move(acid, 0.0, duong_len_chc, 0,
                                  float(LAN["v_len_chc_kt"]), 0.0, nhip=NHIP)
        T_len = T_len
        # Moc chay da theo DK2 -- dinh thoi diem phai co mat tren duong CHC.
        t_chay_da_can = (m["t_td"] + 30.0) if m else d["t_cat_canh_s"]
        # Moc MUON NHAT roi ben: con kip lan ra + vao duong CHC truoc khi chay
        # da. Truoc 22/12 moc nay tinh theo thoi diem tau DEN vuot them 25R
        # (DK1 cu) -- da bo vi dac ta do khong dung.
        t_muon_nhat = max(0.0, t_chay_da_can - 2 * NHIP - T_len - T_ra - 2.0)
        # Truoc 21/12 lay dung moc nay -> tau khong cho giay nao tai S1, va vi
        # tong hanh trinh mat dat (162 s) DAI HON nhip 150 s nen tau sau chi
        # hien ra SAU khi tau truoc da len duong CHC 2,5-6,5 s: nhin tren ban
        # do thay moi luc chi co mot tau, khong giong thuc te.
        # Nay (nguoi dung chot 21/12): tau sau ROI BEN ngay khi tau truoc da
        # len duong CHC, cong le an toan -- luon co 1 tau dang lan + 1 tau tren
        # CHC. Day la muc som toi da ma van chi can MOT vi tri dung cho: neu
        # som hon nua thi hai tau cung o S1 (duong lan chua mo hinh hang cho).
        t_bat_dau = t_muon_nhat
        if t_tren_chc_truoc is not None:
            t_bat_dau = min(t_muon_nhat,
                            max(0.0, t_tren_chc_truoc + LE_VAO_CHO_S - T_ra))
            t_bat_dau = max(t_bat_dau, t_ra_truoc + NHIP)   # giu thu tu roi ben
        t_ra_truoc = t_bat_dau

        hdg0 = bearing(tuple(BEN["stand14"]), tuple(D["dau_N"]))
        em(t_bat_dau, f"CRE {acid},{d['type']},{BEN['stand14'][0]},{BEN['stand14'][1]},"
                      f"{hdg0:.1f},0,0")
        mv, t_toi_cho = chuoi_move(acid, t_bat_dau + 2.0, duong_lan_ra, 0,
                                   float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        for t, x in mv:
            em(t, x)
        em(t_toi_cho + NHIP, f"MOVE {acid},{D['S1_cho_25L'][0]},{D['S1_cho_25L'][1]},"
                             f"0,{LAN['hdg_cho_S1']},0.0")
        # DK1 (sua 22/12): vao duong CHC ngay khi toi diem cho, chi phai doi
        # neu tau DI TRUOC chua vuot cuoi duong CHC (khong duoc co hai tau cung
        # luc tren 25L). Khong con phu thuoc tau DEN.
        t_len = t_toi_cho
        if t_vuot_cuoi_truoc is not None:
            t_len = max(t_len, t_vuot_cuoi_truoc + LE_VAO_CHC_S)
        t_len += NHIP
        mv2, t_tren_chc = chuoi_move(acid, t_len, duong_len_chc, 0,
                                     float(LAN["v_len_chc_kt"]), 0.0, nhip=NHIP)
        for t, x in mv2:
            em(t, x)
        em(t_tren_chc + NHIP, f"MOVE {acid},{DAU_25L[0]},{DAU_25L[1]},0,{HDG_25L},0.0")
        # DK2: chay da 30 s sau khi ARR cham banh
        t_roll = max((m["t_td"] + 30.0) if m else d["t_cat_canh_s"],
                     t_tren_chc + 2 * NHIP)
        em(t_roll, f"ADDWPT {acid} FLYOVER")
        em(t_roll, f"ADDWPT {acid} {lift[0]:.7f},{lift[1]:.7f} 35 {spd_roll}")
        em(t_roll, f"ADDWPT {acid} FLYBY")
        for x in dong_addwpt(acid, wps[1:]):     # bo diem DER, bay thang tu lift
            em(t_roll, x)
        em(t_roll, f"LNAV {acid} ON")
        em(t_roll, f"VNAV {acid} ON")
        # Tau dang DUNG YEN 0 kt bat buoc can SPD moi lan banh (thi nghiem bo
        # SPD: tau khong nhuc nhich). Nhung SPD dat swvnavspd=False
        # (autopilot.selspdcmd) nen VNAV mat quyen quan ly toc do: do duoc tau
        # kep o toc do toi thieu sach canh cua BADA suot pha leo (A320 183 kt)
        # thay vi bam khong che SID. Phat LAI VNAV ON sau khi da lan de tra
        # quyen cho VNAV -- do duoc 230 kt tai 6.000 ft, dung khong che SID.
        em(t_roll, f"SPD {acid} {spd_roll}")
        em(t_roll + 20.0, f"VNAV {acid} ON")
        t_vuot_cuoi = t_roll + float(calib.get("chay_da", {}).get(d["type"], 62.0))
        if m:
            m["t_vuot_cuoi"] = t_vuot_cuoi
        t_tren_chc_truoc, t_vuot_cuoi_truoc = t_tren_chc, t_vuot_cuoi
        plan["dep"].append({"callsign": acid, "type": d["type"], "sid": d["sid"],
                            "t_lan_ra_s": round(t_bat_dau, 1),
                            "t_toi_cho_s": round(t_toi_cho, 1),
                            "t_len_chc_s": round(t_tren_chc, 1),
                            "t_chay_da_s": round(t_roll, 1),
                            "t_cho_tai_S1_s": round(t_len - t_toi_cho, 1)})

    # ---------- DK3: ARR cat qua 25L -> ben 80 -> xoay 161 -> DEL sau 10 s ----------
    for a in rules["arr"]:
        m = moc.get(a["thu_tu"])
        if not m:
            continue
        acid = m["acid_arr"]
        t_cross = max(m.get("t_vuot_cuoi", m["t_cho_P5"]), m["t_cho_P5"]) + NHIP
        mv3, t_ben = chuoi_move(acid, t_cross, duong_cat_qua, 0,
                                float(LAN["v_thang_kt"]), 0.0, nhip=NHIP)
        for t, x in mv3:
            em(t, x)
        em(t_ben + NHIP, f"MOVE {acid},{BEN['stand80'][0]},{BEN['stand80'][1]},0,161.0,0.0")
        em(t_ben + NHIP + 10.0, f"DEL {acid}")
        for p in plan["arr"]:
            if p["callsign"] == acid:
                p["t_cat_qua_s"] = round(t_cross, 1)
                p["t_ve_ben80_s"] = round(t_ben, 1)

    # ---------- xuat ----------
    lenh.sort(key=lambda x: x[0])
    out = os.path.join(HERE, rules["san_pham"]["scn"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        bk = os.path.join(HERE, "Backup",
                          f"VVTS-48F-TS426_{datetime.now():%Y%m%d_%H%M%S}.scn")
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(out, bk)
    n_a = sum(1 for p in plan["arr"] if p["che_do"].startswith("A_"))
    dong = [
        "# @meta-start",
        "# @title: 48 chuyen VVTS theo SID/STAR — hoi tu TS426 gian cach 2,5 phut",
        "# @tags: VVTS, 48-chuyen, TS426, SID-STAR, BADA, 150s",
        f"# @desc: 24 ARR + 24 DEP tu Bang_SID_STAR.docx. Luong den qua TS426 dung moc "
        f"(i-1)x150 s nho lich tinh nguoc tu hieu chuan BADA; {n_a} chuyen tha giua duong "
        f"luc T=0 (Che do A), {len(plan['arr'])-n_a} chuyen tha tai diem dau STAR.",
        "# @desc: Sau TS426 tau bay tu do theo tinh nang BADA (khong ep thoi gian/toc do). "
        "DEP cat canh 25L moi 150 s theo SID cong bo. PTH 5D dung hinh hoc PTH 5E "
        "(nguoi dung chot 21/12, can_xac_nhan). Decision-support / Non-operational.",
        "# @meta-end",
        f"# {rules['kich_ban']} -- sinh boi _gen_vvts48f.py (tat dinh)",
    ]
    for t, x in lenh:
        dong.append(f"{in_gio(t)}>{x}")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(dong) + "\n")
    json.dump(plan, open(os.path.join(HERE, rules["san_pham"]["plan"]), "w",
                         encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"Da sinh {rules['san_pham']['scn']}: {len(dong)} dong | "
          f"{len(plan['arr'])} ARR ({n_a} che do A) + {len(plan['dep'])} DEP")
    for p in plan["arr"][:4]:
        print(f"  {p['callsign']:8s} {p['type']:5s} {p['star']:9s} tha {p['t_spawn_s']:7.1f}s "
              f"| ETE {p['ete_s']:6.1f}s -> TS426 @{p['t_target_TS426_s']:6.0f}s | {p['che_do']}")


if __name__ == "__main__":
    main()
