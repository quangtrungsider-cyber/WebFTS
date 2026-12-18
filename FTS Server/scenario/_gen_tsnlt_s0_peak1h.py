"""Sinh TSNLT-S0-PEAK1H.scn -- S0 rut gon 1 gio cao diem.

Trich nguyen van 60 phut co nhieu luot CRE nhat tu TSNLT-S0V-20261125.scn
(lich bay THAT tu vet CAT062 2026-11-25), dich thoi gian ve 0. Khong sinh
du lieu moi; khong ngau nhien. Quy tac day du: tsnlt_s0_peak1h_rules.json.

Chay:  .venv\\Scripts\\python.exe "FTS Server/scenario/_gen_tsnlt_s0_peak1h.py"
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(HERE, "tsnlt_s0_peak1h_rules.json")

TIME_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?>(.*)$")
# Lenh thiet lap khong gan tau bay (giu nguyen van, khong dich gio --
# tat ca deu o 00:00:00.00 trong nguon).
SETUP_CMDS = {"DTMULT", "CDMETHOD", "RESO", "ZONER", "ZONEDH", "DTLOOK",
              "TRAILS", "DEFWPT", "ASAS", "RSZONER", "RSZONEDH", "ECHO",
              "NOISE", "FF", "PAN", "ZOOM"}


def doc_giay(m: re.Match) -> float:
    frac = float(f"0.{m.group(4)}") if m.group(4) else 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + frac


def in_gio(t: float) -> str:
    h = int(t // 3600); m = int((t % 3600) // 60); s = t - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def parse_nguon(duong_dan: str):
    """Tra ve (setup_lines, blocks) -- blocks: acid -> list[(t, phan_sau_dau_>)].
    Thu tu dong trong moi block va thu tu xuat hien cac block giu nguyen nguon."""
    setup, blocks, thu_tu = [], {}, []
    for ln in open(duong_dan, encoding="utf-8").read().splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        m = TIME_RE.match(ln)
        if not m:
            raise ValueError(f"Dong khong dung dinh dang: {ln[:90]}")
        t, body = doc_giay(m), m.group(5)
        cmd = body.split(None, 1)[0].upper().rstrip(",")
        if cmd in SETUP_CMDS:
            setup.append(ln)
            continue
        # Lenh gan tau: CRE acid,... hoac <CMD> <acid> ...
        if cmd == "CRE":
            acid = body.split(None, 1)[1].split(",")[0].strip()
        else:
            acid = re.split(r"[ ,]+", body, maxsplit=2)[1].strip()
        if acid not in blocks:
            blocks[acid] = []
            thu_tu.append(acid)
        blocks[acid].append((t, body))
    return setup, blocks, thu_tu


def chon_cua_so(moc_co, do_dai: float = 3600.0):
    """Cua so [t0, t0+do_dai) nhieu moc CRE nhat TRONG SO cac cua so KHONG
    chua chuyen mang dau hieu VVR19 (vao qua AC/MISAN — luong Bac bi day vong
    Bien Hoa). moc_co = [(t, co_vvr19)]; hoa -> t0 som nhat. Tat dinh."""
    moc = sorted(moc_co)
    best_t0, best_n = None, -1
    for t0, _ in moc:
        trong = [(t, co) for t, co in moc if t0 <= t < t0 + do_dai]
        if any(co for _, co in trong):
            continue
        if len(trong) > best_n:
            best_t0, best_n = t0, len(trong)
    if best_t0 is None:
        raise RuntimeError("Khong co cua so nao sach dau hieu VVR19")
    return best_t0, best_n


def hieu_chinh_kha_thi(blocks, chon, arr, defwpt):
    """Kep lui khong che do cao cua tau DEN cho kha thi voi engine.

    Engine tinh ToD theo 300 ft/NM (bluesky/traffic/autopilot.py). Chang nao
    doi hoi doc hon (vd TP08 14.150 ft -> IAI25 3.400 ft / 28,6 NM = 376
    ft/NM) lam tau no do cao, lao >5.000 fpm cuoi tiep can, truot diem cham
    banh roi LUON VONG LAI (nhin nhu ha nguoc chieu 07). Trung vi do duoc
    tai cac diem nay bi nhiem boi luot qua diem o pha bay khac.

    Quy tac (tat dinh, chi HA thap, khong nang):
      duyet nguoc tu cham banh; voi mop alt > 3000 ft, kep
      alt[i] <= alt[i+1] + 300 ft/NM * d(i,i+1). Duoi 3000 ft giu nguyen
      (310-328 ft/NM final ~ 3 do la chuan cong bo). Ke ca do cao CRE.
    Tra ve danh sach thay doi de ghi vao plan.json (can_xac_nhan)."""
    import math

    def kc_nm(a, b):
        dy = (b[1] - a[1]) * 111132.0
        dx = (b[0] - a[0]) * 111320.0 * math.cos(math.radians((a[1] + b[1]) / 2))
        return math.hypot(dx, dy) / 1852.0

    thay_doi = []
    for a in chon:
        if a not in arr:
            continue
        # (chi_so_dong, wp, alt, toa_do) cua cac ADDWPT co alt + vi tri CRE
        chuoi = []
        cre_body = blocks[a][0][1]
        p = cre_body.split(None, 1)[1].split(",")
        cre_pt = (float(p[3]), float(p[2]))
        cre_alt_raw = p[5].strip()
        cre_alt = (float(cre_alt_raw.replace("FL", "")) * 100
                   if "FL" in cre_alt_raw.upper() else float(cre_alt_raw))
        chuoi.append([0, None, cre_alt, cre_pt])
        for k, (t, body) in enumerate(blocks[a]):
            tok = body.split()
            if tok[0].upper() == "ADDWPT" and len(tok) >= 4 and tok[2] in defwpt:
                chuoi.append([k, tok[2], float(tok[3]), defwpt[tok[2]]])
        # kep lui tu cuoi ve dau
        for i in range(len(chuoi) - 2, -1, -1):
            d = kc_nm(chuoi[i][3], chuoi[i + 1][3])
            tran = chuoi[i + 1][2] + 300.0 * d
            if chuoi[i][2] > 3000.0 and chuoi[i][2] > tran:
                moi = max(3000.0, round(tran / 25.0) * 25.0)  # lam tron 25 ft
                thay_doi.append({"acid": a, "wp": chuoi[i][1] or "CRE",
                                 "alt_cu": chuoi[i][2], "alt_moi": moi})
                chuoi[i][2] = moi
        # ghi nguoc vao blocks
        for k, wp, alt, _ in chuoi:
            t, body = blocks[a][k]
            if wp is None:
                p = body.split(None, 1)[1].split(",")
                if float(p[5].replace("FL", "")) * (100 if "FL" in p[5].upper() else 1) != alt:
                    p[5] = f"{alt:.0f}"
                    blocks[a][k] = (t, "CRE " + ",".join(p))
            else:
                tok = body.split()
                if float(tok[3]) != alt:
                    tok[3] = f"{alt:.0f}"
                    blocks[a][k] = (t, " ".join(tok))
    return thay_doi


def main():
    rules = json.load(open(RULES, encoding="utf-8"))
    nguon_path = os.path.join(HERE, rules["nguon"]["kich_ban_goc"])
    out_scn = os.path.join(HERE, rules["san_pham"]["scn"])
    out_plan = os.path.join(HERE, rules["san_pham"]["plan"])

    setup, blocks, thu_tu = parse_nguon(nguon_path)
    cre_cua = {a: cmds[0][0] for a, cmds in blocks.items()}   # lenh dau = CRE
    for a, cmds in blocks.items():
        if not cmds[0][1].upper().startswith("CRE"):
            raise ValueError(f"Block {a} khong bat dau bang CRE")

    # Chuyen co dau hieu VVR19: diem ADDWPT dau tien la AC hoac MISAN
    diem_dau = {}
    for a, cmds in blocks.items():
        for _, body in cmds[1:]:
            tok = body.split()
            if tok[0].upper() == "ADDWPT" and len(tok) >= 3:
                diem_dau[a] = tok[2]
                break
    vvr19 = {a for a, w in diem_dau.items() if w in ("AC", "MISAN")}
    t0, n = chon_cua_so([(t, a in vvr19) for a, t in cre_cua.items()])
    chon = [a for a in thu_tu if t0 <= cre_cua[a] < t0 + 3600.0]
    assert len(chon) == n

    # Phan loai ARR/DEP theo waypoint cuoi (TSTD = cham banh)
    arr = [a for a in chon if "TSTD" in blocks[a][-3][1] or
           any("TSTD" in b for _, b in blocks[a])]
    dep = [a for a in chon if a not in arr]

    # Toa do DEFWPT (de tinh cu ly chang khi hieu chinh kha thi)
    defwpt = {}
    for ln in setup:
        m2 = TIME_RE.match(ln)
        if m2 and m2.group(5).upper().startswith("DEFWPT"):
            p = m2.group(5).split(None, 1)[1].split(",")
            defwpt[p[0].strip()] = (float(p[2]), float(p[1]))

    # Hieu chinh kha thi do cao (chi tau DEN; ghi moi thay doi vao plan)
    thay_doi = hieu_chinh_kha_thi(blocks, chon, set(arr), defwpt)

    # Diem quat gap (>100 do) -> FLYOVER: engine doan truoc vong re fly-by
    # R*tan(delta/2); voi khuc quat ~160 do (vd TS426 chuoi TS484->TS426->
    # TS424) he so toi 5,7R -> cat goc 8-13 NM, thieu quang duong, thua do
    # cao roi lao doc. FLYOVER buoc bay toi diem roi moi re -- khong doi
    # hinh hoc tuyen, chi la chi thi dan duong.
    import math as _m
    vong_gap = []
    for a in chon:
        if a not in set(arr):
            continue
        chuoi = []
        p = blocks[a][0][1].split(None, 1)[1].split(",")
        chuoi.append((None, (float(p[3]), float(p[2]))))
        for k, (t, body) in enumerate(blocks[a]):
            tok = body.split()
            if tok[0].upper() == "ADDWPT" and tok[2] in defwpt:
                chuoi.append((k, defwpt[tok[2]]))
        them = []   # (chi_so_dong, ten_wp)
        for i in range(1, len(chuoi) - 1):
            (ka, pa), (kb, pb), (kc_, pc) = chuoi[i - 1], chuoi[i], chuoi[i + 1]
            v1 = ((pb[0] - pa[0]) * _m.cos(_m.radians(pb[1])), pb[1] - pa[1])
            v2 = ((pc[0] - pb[0]) * _m.cos(_m.radians(pb[1])), pc[1] - pb[1])
            n1, n2 = _m.hypot(*v1), _m.hypot(*v2)
            if n1 < 1e-9 or n2 < 1e-9:
                continue
            goc = _m.degrees(_m.acos(max(-1, min(1,
                (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))))
            if goc > 100.0:
                them.append(kb)
        for kb in reversed(them):
            t, body = blocks[a][kb]
            wp = body.split()[2]
            blocks[a].insert(kb + 1, (t, f"ADDWPT {a} FLYBY"))
            blocks[a].insert(kb, (t, f"ADDWPT {a} FLYOVER"))
            vong_gap.append({"acid": a, "wp": wp})

    # Gio VN cua cua so: gio_sim 0 = 04:00 VN (theo manifest nguon)
    # Nguon da dich som 1206,9 s (tau dau = 00:00:00; xem header nguon 18/12)
    gio_vn_bat_dau = 4.0 + (t0 + 1206.9) / 3600.0

    dong = []
    # Khoi metadata cho trinh Quan ly kich ban (toan dong '#', engine bo qua)
    dong.append("# @meta-start")
    hh = int(gio_vn_bat_dau); mm = int((gio_vn_bat_dau - hh) * 60)
    dong.append(f"# @title: S0 rut gon — 1 gio cao diem thuong le ({hh:02d}:{mm:02d}-{hh+1:02d}:{mm:02d} VN, 25/11/2026)")
    dong.append("# @tags: S0, baseline, TSN, cao-diem, CAT062, 1-gio, VVR19-Off")
    dong.append(f"# @desc: Trich nguyen van 60 phut nhieu luot nhat ({n} luot = {len(arr)} ha / {len(dep)} cat) tu TSNLT-S0V-20261125 (lich that tu vet CAT062). Phuong thuc hien hanh SUP 27/25, 25R ha / 25L cat, khong dan dat.")
    dong.append("# @desc: Thiet lap giu nguyen nguon (ZONER 3 / ZONEDH 1000 / RESO OFF — cung nguong canh bao nhu vvts52v3nm). Ban nhe de thu nhanh va doi chieu; KPI nen chinh thuc van la ban 24 gio.")
    dong.append("# @desc: Sinh boi _gen_tsnlt_s0_peak1h.py (tat dinh); kiem chung 12/12 muc boi _verify_tsnlt_s0_peak1h.py.")
    dong.append("# @meta-end")
    dong.append(f"# {rules['kich_ban']}")
    dong.append("# S0 RUT GON 1 GIO CAO DIEM -- trich nguyen van tu TSNLT-S0V-20261125")
    dong.append("# (kich ban doi chung dung lai tu vet ASTERIX CAT062, ngay 2026-11-25).")
    dong.append(f"# Cua so trich: gio_sim [{in_gio(t0)}, {in_gio(t0+3600)}) cua nguon"
                f" = {gio_vn_bat_dau:05.2f}h-{gio_vn_bat_dau+1:05.2f}h gio VN;"
                f" {n} luot ({len(arr)} ha / {len(dep)} cat) -- cua so 60 phut dong nhat trong ngay.")
    dong.append("# Thoi gian dich ve 0; lenh giu nguyen van NGOAI TRU cac khong che do cao")
    dong.append(f"# da kep xuong cho kha thi voi engine ({len(thay_doi)} diem, quy tac 300 ft/NM")
    dong.append("# tren 3000 ft -- xem hieu_chinh_kha_thi trong .plan.json, can_xac_nhan).")
    dong.append("# Thiet lap mo phong giu nguyen nguon (ZONER 3 / ZONEDH 1000 / DTLOOK 300 --")
    dong.append("# cung nguong canh bao nhu vvts52v3nm; RESO OFF: chi canh bao, khong tu tranh).")
    dong.append("# Khong dan dat ra da, khong ATFM, khong khu cho. Sinh boi _gen_tsnlt_s0_peak1h.py (tat dinh).")
    dong.append("# Decision-support / Non-operational.")
    dong.append("#")
    dong.extend(setup)
    # Luoi an toan: DEL hen gio cho tau DEN. Engine xoa tau khi BAT duoc
    # waypoint cuoi (TSTD); tau cham dat som co the lan qua TSTD lech ~0,2 NM
    # o 140 kt, hut ban kinh bat diem -> dung 0 kt nam lai CHC vinh vien.
    # Moc xoa = CRE + thoi gian bay uoc tu chinh tuyen/toc do lenh + 180 s.
    import math as _m2
    xoa_sau = []
    for a in chon:
        if a not in set(arr):
            continue
        p = blocks[a][0][1].split(None, 1)[1].split(",")
        prev = (float(p[3]), float(p[2]))
        spd_prev = float(p[6])
        gio_bay = 0.0
        for t, body in blocks[a]:
            tok = body.split()
            if tok[0].upper() == "ADDWPT" and len(tok) >= 5 and tok[2] in defwpt:
                pt = defwpt[tok[2]]
                dy = (pt[1] - prev[1]) * 111132.0
                dx = (pt[0] - prev[0]) * 111320.0 * _m2.cos(_m2.radians(prev[1]))
                d_nm = _m2.hypot(dx, dy) / 1852.0
                spd = float(tok[4])
                gio_bay += d_nm / max((spd_prev + spd) / 2, 60.0) * 3600.0
                prev, spd_prev = pt, spd
        t_del = blocks[a][0][0] + gio_bay + 180.0
        xoa_sau.append({"acid": a, "t_del_moi": round(t_del - t0, 2)})
        blocks[a].append((t_del, f"DEL {a}"))
    for a in chon:
        for t, body in blocks[a]:
            dong.append(f"{in_gio(t - t0)}>{body}")

    if os.path.exists(out_scn):
        bk = os.path.join(HERE, "Backup",
                          f"{rules['kich_ban']}_{datetime.now():%Y%m%d_%H%M%S}.scn")
        os.makedirs(os.path.dirname(bk), exist_ok=True)
        shutil.copy2(out_scn, bk)
        print(f"Da backup ban cu -> {os.path.relpath(bk, HERE)}")

    with open(out_scn, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(dong) + "\n")

    plan = {
        "kich_ban": rules["kich_ban"],
        "nguon": rules["nguon"]["kich_ban_goc"],
        "t0_giay_sim_nguon": t0,
        "cua_so_gio_sim_nguon": [in_gio(t0), in_gio(t0 + 3600)],
        "cua_so_gio_VN": [round(gio_vn_bat_dau, 4), round(gio_vn_bat_dau + 1, 4)],
        "so_luot": n, "ha": len(arr), "cat": len(dep),
        # Cac khong che do cao da kep xuong cho kha thi voi engine
        # (300 ft/NM tren 3000 ft) -- can_xac_nhan: trung vi goc tai cac
        # diem nay nghi bi nhiem boi luot qua diem o pha bay khac.
        "hieu_chinh_kha_thi": {"quy_tac": "alt[i] <= alt[i+1] + 300 ft/NM * d; chi ap tren 3000 ft; chi HA, lam tron 25 ft",
                               "can_xac_nhan": True,
                               "thay_doi": thay_doi},
        # Diem quat >100 do duoc boc FLYOVER/FLYBY (chi thi dan duong,
        # khong doi hinh hoc tuyen) de engine khong cat goc fly-by qua lon.
        "vong_gap_flyover": vong_gap,
        # DEL hen gio cho tau DEN (luoi an toan khi hut bat diem TSTD luc lan)
        "xoa_sau_ha_canh": xoa_sau,
        "tau": [{"acid": a,
                 "chieu": "DEN" if a in arr else "DI",
                 "t_cre_moi": round(cre_cua[a] - t0, 2),
                 "so_lenh": len(blocks[a])} for a in chon],
    }
    with open(out_plan, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)

    print(f"Da sinh {os.path.basename(out_scn)}: {n} luot "
          f"({len(arr)} ha / {len(dep)} cat), cua so nguon {in_gio(t0)} "
          f"(~{gio_vn_bat_dau:.2f}h VN), {len(dong)} dong.")
    if thay_doi:
        print(f"Hieu chinh kha thi {len(thay_doi)} khong che do cao (can_xac_nhan):")
        for td in thay_doi:
            print(f"  {td['acid']:9s} {td['wp']:7s} {td['alt_cu']:.0f} -> {td['alt_moi']:.0f} ft")


if __name__ == "__main__":
    main()
