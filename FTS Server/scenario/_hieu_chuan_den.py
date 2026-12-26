"""Buoc 3 — HIEU CHUAN moc qua nguong cua chuyen DEN bang mo phong that.

VI SAO CAN
----------
Pha lan chieu den dieu khien bang `MOVE`, ma "thoi diem chuyen sang MOVE phai
khop vi tri that" (muc 4.2): neu chuoi MOVE khoi dong khi tau chua toi noi thi
lenh dau tien KEO TAU DI — da do 11.669 m trong 1 giay. Uoc luong thoi gian bay
tu lich sai hang chuc giay (trung binh 52 s, lon nhat 85 s — muc 4.3), ma o toc
do cham banh 139 kt thi 2 s da la 143 m. Vi vay phai DO.

KHONG CAN CHAY NGUYEN NGAY
--------------------------
Thoi gian bay tu luc tha toi luc qua nguong chi phu thuoc (CHUOI PTB, LOAI TAU),
khong phu thuoc chuyen nao. So to hop it hon han so chuyen:
    VVDN  141 chuyen den ->  36 to hop
    VVNB  319 chuyen den ->  89 to hop
    VVTS  352 chuyen den ->  64 to hop
Nen chi can mot tau cho moi to hop. Tep hieu chuan sinh ra tu plan.json cua kich
ban that, tha cac tau cach nhau vai giay, chay headless mot lan.

Ket qua: mang_21122026/HIEUCHUAN-<ICAO>.json — moi to hop ghi `dt_s` (giay tu
luc CRE toi mau dau tien qua nguong tren mat duong CHC) kem toa do, huong va toc
do tai mau do. Bo sinh dung nguyen mau do lam DIEM DAU cua chuoi MOVE, nen do
lech khi chuyen giao bang 0 theo thiet ke chu khong phai theo may man.

Chay: .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_hieu_chuan_den.py" VVDN
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FTS = REPO / "FTS Server"
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

RA_DIR = HERE / "mang_21122026"
FT_M = 0.3048
KT_MS = 0.514444
NHIP_LAY_MAU_S = 0.5       # du min de noi suy moc qua nguong o 139 kt (36 m/mau)
GIAN_THA_S = 8.0           # cach nhau de nhat ky de doc; khong co y nghia phan cach


def hav_m(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


def fmt_t(t: float) -> str:
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def doc_scn_theo_tau(p: Path) -> dict[str, list[str]]:
    """{callsign: [dong lenh da bo moc thoi gian]} — giu nguyen thu tu."""
    ra: dict[str, list[str]] = {}
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ">" not in ln:
            continue
        cmd = ln.split(">", 1)[1].strip()
        if cmd.startswith("#") or not cmd:
            continue
        tk = cmd.split()
        if tk[0].upper() == "CRE":
            acid = cmd[4:].split(",")[0].strip().upper()
        elif tk[0].upper() == "MOVE":
            continue
        elif len(tk) >= 2:
            acid = tk[0].upper()
        else:
            continue
        ra.setdefault(acid, []).append(cmd)
    return ra


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("icao")
    ap.add_argument("--t-max", type=float, default=5400.0)
    ns = ap.parse_args()
    icao = ns.icao.upper()

    plan = json.loads((RA_DIR / f"MANG-{icao}-21122026.plan.json")
                      .read_text(encoding="utf-8"))
    lenh_tau = doc_scn_theo_tau(RA_DIR / f"MANG-{icao}-21122026.scn")

    # Mot tau dai dien cho moi to hop (chuoi PTB, loai tau)
    dai_dien: dict[tuple[str, str], str] = {}
    for c in plan["chuyen"]:
        if c["chieu"] != "ARR":
            continue
        dai_dien.setdefault((c["mo_ta_ptb"], c["loai"]), c["callsign"])
    print(f"{icao}: {len(dai_dien)} to hop (chuoi, loai tau) can hieu chuan")

    nguong = (RA_DIR / f"MANG-{icao}-21122026.plan.json")
    rwy = plan["duong_chc"]["arr"]
    ng = json.loads((FTS / "data/runway_geometry/nguong_chc_tu_aip.json")
                    .read_text(encoding="utf-8"))["san_bay"].get(icao, {})
    f = FTS / f"data/runway_geometry/{icao}.json"
    thr = None
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("geometryStatus") == "verified":
            for r in d.get("runways", []):
                if r["designator"] == rwy:
                    thr = (r["thresholdLat"], r["thresholdLon"])
    if thr is None and rwy in ng:
        thr = (ng[rwy]["lat"], ng[rwy]["lon"])
    if thr is None:
        raise SystemExit(f"[LOI] {icao}: khong co toa do nguong {rwy}")

    # --- tep hieu chuan: moi to hop mot tau, tha cach nhau GIAN_THA_S
    dong = ["00:00:00.000>DTMULT 1", "00:00:00.000>CDMETHOD STATEBASED",
            "00:00:00.000>RESO OFF",
            f"00:00:00.000># HIEUCHUAN-{icao}: {len(dai_dien)} to hop ARR"]
    moc_tha: dict[str, float] = {}
    for i, ((ptb, loai), acid) in enumerate(sorted(dai_dien.items())):
        t0 = i * GIAN_THA_S
        moc_tha[acid] = t0
        for k, cmd in enumerate(lenh_tau[acid]):
            dong.append(f"{fmt_t(t0 + (0.0 if k == 0 else 1.0))}>{cmd}")
    tep = RA_DIR / f"_HIEUCHUAN-{icao}.scn"
    tep.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    print(f"   -> {tep.name}: {len(dong)} lenh, tha tu 0 den "
          f"{(len(dai_dien) - 1) * GIAN_THA_S:.0f} s")

    # --- chay headless
    os.chdir(FTS)
    sys.path.insert(0, str(FTS))
    import bluesky as bs
    bs.init(mode="sim", detached=True)
    bs.stack.stack(f"IC mang_21122026/{tep.stem}")
    bs.sim.op()
    t_het = (len(dai_dien) - 1) * GIAN_THA_S + ns.t_max
    vet: dict[str, list] = {}
    nxt, co_tau = 0.0, False
    while bs.sim.simt < t_het:
        bs.sim.step()
        if bs.traf.ntraf:
            co_tau = True
        elif co_tau and bs.sim.simt > (len(dai_dien) - 1) * GIAN_THA_S + 120:
            break
        if bs.sim.simt < nxt:
            continue
        nxt += NHIP_LAY_MAU_S
        for i, acid in enumerate(bs.traf.id):
            vet.setdefault(acid, []).append(
                (round(float(bs.sim.simt), 2), float(bs.traf.lat[i]),
                 float(bs.traf.lon[i]), float(bs.traf.alt[i]) / FT_M,
                 float(bs.traf.hdg[i]), float(bs.traf.gs[i]) / KT_MS))

    # --- do moc qua nguong
    cao_san = plan["cao_do_san_bay_ft"]
    ra, thieu = {}, []
    for (ptb, loai), acid in sorted(dai_dien.items()):
        v = vet.get(acid)
        if not v:
            thieu.append((acid, "khong xuat hien"))
            continue
        # Mau DAU TIEN nam trong 60 m quanh nguong va da o tren mat duong CHC
        moc = None
        for m in v:
            if hav_m((m[1], m[2]), thr) <= 60.0 and m[3] - cao_san <= 80.0:
                moc = m
                break
        if moc is None:
            gan = min(v, key=lambda m: hav_m((m[1], m[2]), thr))
            thieu.append((acid, f"khong co mau nao trong 60 m quanh nguong; gan "
                                f"nhat {hav_m((gan[1], gan[2]), thr):.0f} m o "
                                f"{gan[3] - cao_san:.0f} ft"))
            continue
        ra[f"{ptb}||{loai}"] = {
            "chuoi": ptb, "loai": loai, "tau_dai_dien": acid,
            "dt_s": round(moc[0] - moc_tha[acid], 2),
            "lat": round(moc[1], 7), "lon": round(moc[2], 7),
            "alt_ft": round(moc[3], 1), "hdg_deg": round(moc[4], 1),
            "gs_kt": round(moc[5], 1),
            "cu_ly_toi_nguong_m": round(hav_m((moc[1], moc[2]), thr), 1),
        }

    (RA_DIR / f"HIEUCHUAN-{icao}.json").write_text(json.dumps({
        "icao": icao, "duong_chc_den": rwy, "nguong": thr,
        "nhip_lay_mau_s": NHIP_LAY_MAU_S, "so_to_hop": len(dai_dien),
        "so_hieu_chuan_duoc": len(ra), "thieu": thieu, "to_hop": ra,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    if ra:
        dt = sorted(x["dt_s"] for x in ra.values())
        gs = sorted(x["gs_kt"] for x in ra.values())
        print(f"   hieu chuan duoc {len(ra)}/{len(dai_dien)} to hop; "
              f"dt tu CRE toi nguong: {dt[0]:.0f}-{dt[-1]:.0f} s (trung vi "
              f"{dt[len(dt) // 2]:.0f} s); toc do qua nguong {gs[0]:.0f}-{gs[-1]:.0f} kt")
    for a, ly in thieu[:5]:
        print(f"   THIEU {a}: {ly}")
    print(f"   -> HIEUCHUAN-{icao}.json")


if __name__ == "__main__":
    main()
