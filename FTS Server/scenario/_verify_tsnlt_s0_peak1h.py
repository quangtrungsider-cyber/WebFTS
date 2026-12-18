"""Kiem chung DOC LAP cho TSNLT-S0-PEAK1H.

Tu doc rules + nguon + san pham, tu tinh lai moi thu; KHONG goi ham cua
generator. Cua so cuc dai tinh bang two-pointer (generator dung quet O(n^2))
-- hai thuat toan khac nhau phai cho cung ket qua.

Chay:
  _verify_tsnlt_s0_peak1h.py --static   # 8 muc tinh (vai giay)
  _verify_tsnlt_s0_peak1h.py            # + chay mo phong headless (muc 9-12)
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
TIME_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?>(.*)$")
KQ: list[tuple[str, bool, str]] = []


def kq(ten: str, dat: bool, chi_tiet: str):
    KQ.append((ten, dat, chi_tiet))
    print(f"[{'DAT' if dat else 'KHONG DAT':9s}] {ten}: {chi_tiet}")


def giay(m: re.Match) -> float:
    return (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
            + (float(f"0.{m.group(4)}") if m.group(4) else 0.0))


def doc_file(path: str):
    """list[(t, body)] cho moi dong lenh; bo comment/trong."""
    out = []
    for ln in open(path, encoding="utf-8").read().splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        m = TIME_RE.match(ln)
        if m is None:
            raise ValueError(f"{os.path.basename(path)}: dong la: {ln[:80]}")
        out.append((giay(m), m.group(5)))
    return out


def acid_cua(body: str) -> str | None:
    tok = body.split(None, 1)
    cmd = tok[0].upper().rstrip(",")
    if cmd == "CRE":
        return tok[1].split(",")[0].strip()
    if cmd in ("ADDWPT", "LNAV", "VNAV", "SPD", "ALT", "HDG", "MOVE", "DEL",
               "DEST", "ORIG", "DELRTE", "DIRECT"):
        return re.split(r"[ ,]+", tok[1], maxsplit=1)[0].strip()
    return None   # lenh thiet lap


def main():
    static_only = "--static" in sys.argv
    rules = json.load(open(os.path.join(HERE, "tsnlt_s0_peak1h_rules.json"), encoding="utf-8"))
    nguon = doc_file(os.path.join(HERE, rules["nguon"]["kich_ban_goc"]))
    sp = doc_file(os.path.join(HERE, rules["san_pham"]["scn"]))
    plan = json.load(open(os.path.join(HERE, rules["san_pham"]["plan"]), encoding="utf-8"))

    # --- Tach nguon: setup / lenh theo tau; moc CRE ---------------------------
    ng_setup, ng_tau = [], {}
    for t, body in nguon:
        a = acid_cua(body)
        if a is None:
            ng_setup.append((t, body))
        else:
            ng_tau.setdefault(a, []).append((t, body))
    cre_ng = {a: cmds[0][0] for a, cmds in ng_tau.items()}

    # [1] Cua so cuc dai -- two-pointer + prefix-sum doc lap.
    # Loai cua so chua chuyen dau hieu VVR19 (diem ADDWPT dau = AC/MISAN).
    def co_vvr19(a):
        for _, body in ng_tau[a][1:]:
            tok = body.split()
            if tok[0].upper() == "ADDWPT" and len(tok) >= 3:
                return tok[2] in ("AC", "MISAN")
        return False
    moc_full = sorted((t, co_vvr19(a)) for a, t in cre_ng.items())
    moc = [t for t, _ in moc_full]
    pref = [0]
    for _, co in moc_full:
        pref.append(pref[-1] + (1 if co else 0))
    best_n, best_t0, j = 0, moc[0], 0
    for i, t0 in enumerate(moc):
        while j < len(moc) and moc[j] < t0 + 3600.0:
            j += 1
        if pref[j] - pref[i] > 0:    # co chuyen VVR19 trong cua so
            continue
        if j - i > best_n:
            best_n, best_t0 = j - i, t0
    kq("1. Cua so cao diem", abs(best_t0 - plan["t0_giay_sim_nguon"]) < 1e-6
       and best_n == plan["so_luot"],
       f"two-pointer: t0={best_t0:.2f}s, {best_n} luot | plan: "
       f"t0={plan['t0_giay_sim_nguon']:.2f}s, {plan['so_luot']} luot")

    t0 = plan["t0_giay_sim_nguon"]
    tap_dung = {a for a, t in cre_ng.items() if t0 <= t < t0 + 3600.0}

    # --- Tach san pham --------------------------------------------------------
    sp_setup, sp_tau = [], {}
    for t, body in sp:
        a = acid_cua(body)
        if a is None:
            sp_setup.append((t, body))
        else:
            sp_tau.setdefault(a, []).append((t, body))

    # [2] Dung va du tap tau
    thieu = tap_dung - set(sp_tau)
    thua = set(sp_tau) - tap_dung
    kq("2. Tap tau trich", not thieu and not thua,
       f"{len(sp_tau)}/{len(tap_dung)} tau; thieu={sorted(thieu)[:3]} thua={sorted(thua)[:3]}")

    # [3] Tung dong lenh: body nguyen van, thoi gian = goc - t0.
    # NGOAI LE duy nhat: cac khong che do cao da "hieu chinh kha thi" khai
    # bao trong plan.json (kep 300 ft/NM) -- chi duoc khac o truong do cao,
    # dung tau, dung waypoint, dung gia tri alt_moi.
    hc = {(td["acid"], td["wp"]): (td["alt_cu"], td["alt_moi"])
          for td in plan.get("hieu_chinh_kha_thi", {}).get("thay_doi", [])}
    hc_thay = 0

    def khac_hop_le(acid, bg, bm):
        nonlocal hc_thay
        tg, tm = bg.split(), bm.split()
        if tg and tm and tg[0].upper() == tm[0].upper() == "ADDWPT" \
                and len(tg) == len(tm) and tg[:3] == tm[:3] and tg[4:] == tm[4:]:
            key = (acid, tg[2])
            if key in hc and float(tg[3]) == hc[key][0] and float(tm[3]) == hc[key][1]:
                hc_thay += 1
                return True
        if bg.split(None, 1)[0].upper() == bm.split(None, 1)[0].upper() == "CRE":
            pg = bg.split(None, 1)[1].split(",")
            pm = bm.split(None, 1)[1].split(",")
            if len(pg) == len(pm) and pg[:5] == pm[:5] and pg[6:] == pm[6:]:
                key = (acid, "CRE")
                alt_g = float(pg[5].upper().replace("FL", "")) * (100 if "FL" in pg[5].upper() else 1)
                if key in hc and alt_g == hc[key][0] and float(pm[5]) == hc[key][1]:
                    hc_thay += 1
                    return True
        return False

    # Dong FLYOVER/FLYBY chen them (khai bao trong plan.vong_gap_flyover):
    # loc khoi phia san pham truoc khi so, va dem du so luong khai bao.
    vg = plan.get("vong_gap_flyover", [])
    so_vg_khai_bao = 2 * len(vg)   # moi diem 1 FLYOVER + 1 FLYBY
    so_vg_thay = 0

    loi_body, loi_time, so_dong = 0, 0, 0
    for a in tap_dung & set(sp_tau):
        goc = ng_tau[a]
        moi = []
        for t, b in sp_tau[a]:
            tok = b.split()
            if (tok[0].upper() == "ADDWPT" and len(tok) == 3
                    and tok[2].upper() in ("FLYOVER", "FLYBY")):
                so_vg_thay += 1
                continue
            if tok[0].upper() == "DEL":   # luoi an toan xoa sau ha canh
                continue
            moi.append((t, b))
        if len(goc) != len(moi):
            loi_body += 1
            continue
        for (tg, bg), (tm, bm) in zip(goc, moi):
            so_dong += 1
            if bg != bm and not khac_hop_le(a, bg, bm):
                loi_body += 1
            if abs((tg - t0) - tm) > 0.005:
                loi_time += 1
    kq("3. Nguyen van tung dong (tru hieu chinh khai bao)",
       loi_body == 0 and loi_time == 0 and hc_thay == len(hc)
       and so_vg_thay == so_vg_khai_bao,
       f"{so_dong} dong; sai body={loi_body}, sai gio={loi_time}; "
       f"hieu chinh alt {hc_thay}/{len(hc)}; FLYOVER/FLYBY {so_vg_thay}/{so_vg_khai_bao}")

    # [4] Setup giu nguyen van va du
    sb_ng = [b for _, b in ng_setup]
    sb_sp = [b for _, b in sp_setup]
    kq("4. Thiet lap giu nguyen", sb_ng == sb_sp,
       f"nguon {len(sb_ng)} dong, san pham {len(sb_sp)} dong, "
       f"{'khop thu tu + noi dung' if sb_ng == sb_sp else 'LECH'}")

    # [5] Moi waypoint TS*/TSTD trong ADDWPT phai co DEFWPT
    defwpt = {b.split()[1].split(",")[0] for _, b in sp_setup if b.upper().startswith("DEFWPT")}
    dung_ts = set()
    for a in sp_tau:
        for _, b in sp_tau[a]:
            if b.upper().startswith("ADDWPT"):
                w = b.split()[2]
                if w.upper().startswith("TS"):
                    dung_ts.add(w)
    thieu_w = dung_ts - defwpt
    kq("5. DEFWPT du cho diem TS*", not thieu_w,
       f"{len(dung_ts)} diem TS* duoc dung, thieu dinh nghia: {sorted(thieu_w)[:5]}")

    # [6] CRE dau tien tai ~0 va moi CRE trong [0, 3600)
    cre_sp = {a: cmds[0][0] for a, cmds in sp_tau.items()}
    kq("6. Moc CRE trong cua so", min(cre_sp.values()) < 1.0
       and max(cre_sp.values()) < 3600.0,
       f"CRE dau {min(cre_sp.values()):.2f}s, cuoi {max(cre_sp.values()):.2f}s")

    # [7] Dem ARR/DEP doc lap: DEN = co waypoint TSTD trong route
    arr = {a for a in sp_tau if any(" TSTD " in f" {b} " for _, b in sp_tau[a])}
    kq("7. Co cau HA/CAT", len(arr) == plan["ha"]
       and len(sp_tau) - len(arr) == plan["cat"],
       f"dem lai: {len(arr)} ha / {len(sp_tau) - len(arr)} cat | plan: "
       f"{plan['ha']} ha / {plan['cat']} cat")

    # [8] Khong co lenh ngoai SETUP + block tau; moi block bat dau bang CRE
    sai_block = [a for a in sp_tau if not sp_tau[a][0][1].upper().startswith("CRE")]
    kq("8. Cau truc block", not sai_block,
       f"{len(sp_tau)} block deu bat dau bang CRE" if not sai_block
       else f"block khong CRE dau: {sai_block[:3]}")

    if static_only:
        tong_ket(); return

    # --- Mo phong headless (TIEN TRINH RIENG) ---------------------------------
    # Chay sim trong subprocess voi cwd = "FTS Server" -- dung pattern da kiem
    # chung cua kiem_tra_moi_truong.py muc 9 va khuyen nghi 4.5 cua guide
    # (duong dan co dau tieng Viet -> truyen qua BIEN MOI TRUONG, PYTHONUTF8=1).
    # Chay in-process tu script nay bi treo tai simt=0 du da chdir.
    print("\nChay mo phong headless den 6000 s (tien trinh rieng, 10-20 phut)...")
    import subprocess, tempfile
    fts_dir = os.path.abspath(os.path.join(HERE, ".."))
    track_file = os.path.join(tempfile.gettempdir(), "tsnlt_s0_peak1h_track.json")
    ma = (
        "import os, sys, json\n"
        "sys.path.insert(0, os.environ['FTS_DIR'])\n"
        "import bluesky as bs\n"
        "bs.init(mode='sim', detached=True)\n"
        "bs.stack.stack('IC Kich_ban_TSN-LT_NEW/TSNLT-S0-PEAK1H')\n"
        "bs.sim.op()\n"
        "mau = {}\n"
        "next_log = 0.0\n"
        "stall, prev = 0, -1.0\n"
        "while bs.sim.simt < 6000.0:\n"
        "    bs.sim.step()\n"
        "    t = float(bs.sim.simt)\n"
        "    if t == prev:\n"
        "        stall += 1\n"
        "        if stall > 5000: break\n"
        "    else: stall, prev = 0, t\n"
        "    if t >= next_log:\n"
        "        next_log += 1.0\n"
        "        for i, acid in enumerate(bs.traf.id):\n"
        "            mau.setdefault(acid, []).append(\n"
        "                (t, float(bs.traf.alt[i]) / 0.3048,\n"
        "                 float(bs.traf.gs[i]) / 0.514444))\n"
        "json.dump({'simt': float(bs.sim.simt), 'mau': mau},\n"
        "          open(os.environ['TRACK_FILE'], 'w'))\n"
        "print('SIM_XONG', float(bs.sim.simt))\n"
    )
    env = {**os.environ, "FTS_DIR": fts_dir, "TRACK_FILE": track_file,
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", ma], cwd=fts_dir, env=env,
                       capture_output=True, text=True, timeout=2400,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0 or not os.path.exists(track_file):
        kq("9. Mo phong chay tron", False,
           "tien trinh sim loi: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
        tong_ket(); return
    kqs = json.load(open(track_file, encoding="utf-8"))
    simt_cuoi, mau = kqs["simt"], kqs["mau"]
    da_thay = set(mau)

    # [9] Mo phong tien trien het 6000 s
    kq("9. Mo phong chay tron", simt_cuoi >= 5999.0,
       f"dung tai simt={simt_cuoi:.1f}s (dich 6000 s)")

    # [10] Du 45 tau xuat hien
    kq("10. So tau xuat hien", da_thay >= set(sp_tau),
       f"{len(da_thay & set(sp_tau))}/{len(sp_tau)} tau cua kich ban da xuat hien"
       + (f"; thieu {sorted(set(sp_tau) - da_thay)[:3]}" if set(sp_tau) - da_thay else ""))

    # [11] Khong tau nao dung yen bat thuong khi con dang bay
    # (gs < 5 kt lien tuc > 120 s khi alt > 100 ft; loai tau da cham banh xong)
    ket = []
    for a, ds in mau.items():
        lien_tuc = 0
        for t, alt, gs in ds:
            if alt > 100 and gs < 5:
                lien_tuc += 1
                if lien_tuc > 120:
                    ket.append(a); break
            else:
                lien_tuc = 0
    kq("11. Khong tau ket tren khong", not ket, f"tau ket: {ket[:5]}" if ket else "0 tau")

    # [12] Tau DEN cham banh (xuong duoi 100 ft, gs giam) truoc khi bien mat
    arr_ok, arr_sai = 0, []
    for a in arr & set(mau):
        alts = [alt for _, alt, _ in mau[a]]
        if min(alts) < 150:
            arr_ok += 1
        else:
            arr_sai.append((a, round(min(alts))))
    kq("12. Tau DEN ve toi duong CHC", not arr_sai,
       f"{arr_ok}/{len(arr & set(mau))} tau xuong duoi 150 ft"
       + (f"; chua xuong: {arr_sai[:4]}" if arr_sai else ""))

    tong_ket()


def tong_ket():
    hong = [t for t, d, _ in KQ if not d]
    print(f"\n==== TONG KET: {len(KQ)} muc, {len(KQ) - len(hong)} DAT, "
          f"{len(hong)} KHONG DAT ====")
    if hong:
        print("Muc hong:", hong)
        sys.exit(1)


if __name__ == "__main__":
    main()
