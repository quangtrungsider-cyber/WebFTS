"""
Bước 4b -- Xuất kịch bản .scn giờ cao điểm 07:00-08:00Z (đệm 5 phút trước) cho ba cột B0, B0', S1
và chạy headless, để (1) engine tự phát hiện vi phạm phân cách (bộ CD STATEBASED, vùng 5 NM / 1000 ft)
như một phép đo độc lập với Bước 3, (2) có kịch bản phát lại được trên WebFTS.

Cơ chế: tái hiện quỹ đạo bằng CRE + LNAV/VNAV OFF + MOVE đều 10 s/lệnh (theo HUONG_DAN_TAO_KICH_BAN.md 4.2:
phát theo nhịp thời gian đều; tốc độ ghi là CAS quy đổi từ GS bằng windkit.gs_to_cas_kt), DEL khi chặng kết thúc.
Loại tàu bay: chuyến trục lấy từ chuyen_truc.csv (UNKN -> A320, ghi chú); chuyến nền không có loại -> A320
(MOVE bỏ qua mô hình hiệu năng nên không ảnh hưởng vị trí/thời gian).

Chạy:  python _05_xuat_scn.py            # xuất 3 file FTS Server/scenario/DSS-*.scn
       python _05_xuat_scn.py --run      # xuất rồi chạy headless 3 cột, ghi track + LoS của engine
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
ROOT = FTS.parent
sys.path.insert(0, str(FTS))
from windkit import gs_to_cas_kt  # noqa: E402

RULES = json.load(open(HERE / "rules.json", encoding="utf-8"))
KB = HERE / "out" / "kich_ban_0630_0830Z"
SCN_DIR = HERE / "scn"            # track/engine json
SCN_ROOT = HERE.parent            # file .scn đặt ở thư mục gốc scenario/ để trình chọn kịch bản trên web liệt kê được
T0, T1 = 111600.0 - 300.0, 115200.0   # 06:55Z .. 08:00Z (giây từ 04/06 00:00Z, gốc của Bước 1)
BUOC = 10.0
DEFAULT_TYPE = "A320"
COT = {"B0": "DSS-B0-0700-0800Z", "B0p": "DSS-B0P-0700-0800Z", "S1": "DSS-S1-0700-0800Z"}
NG = RULES["nguong_kpi"]


def fmt_t(s):
    h = int(s // 3600); m = int(s % 3600 // 60); x = s - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{x:05.2f}"


def xuat(ten, z, loai_map):
    ids = [str(i) for i in z["id_chang"]]; off = z["offset"]
    lines = []; n_cre = n_move = 0; acid_dung = Counter(); loai_dem = Counter(); bo_qua = 0
    for k, i in enumerate(ids):
        a, b = off[k], off[k + 1]
        t = z["t"][a:b].astype(float)
        if t[-1] < T0 or t[0] > T1 or len(t) < 2:
            continue
        if z["fl"][a:b].max() < 10:   # mục tiêu mặt đất / thử nghiệm (TEST*, xe), không bao giờ lên quá 1000 ft
            bo_qua += 1; continue
        g = np.arange(math.ceil(max(t[0], T0) / BUOC) * BUOC, min(t[-1], T1) + 1e-6, BUOC)
        if len(g) < 2:
            continue
        la = np.interp(g, t, z["lat"][a:b]); lo = np.interp(g, t, z["lon"][a:b]); alt = np.maximum(np.interp(g, t, z["fl"][a:b].astype(float)) * 100, 0.0)
        gs = z["gs_kt"][a:b].astype(float)
        if np.isnan(gs).any():
            okg = ~np.isnan(gs); gs = np.interp(np.arange(len(gs)), np.flatnonzero(okg), gs[okg]) if okg.any() else np.full(len(gs), 400.0)
        gs = np.clip(np.interp(g, t, gs), 60, 620)
        # hướng từ dịch chuyển giữa hai mẫu (mẫu cuối giữ hướng trước đó)
        dlon = np.radians(np.diff(lo)); la_r = np.radians(la)
        brg = np.degrees(np.arctan2(np.sin(dlon) * np.cos(la_r[1:]), np.cos(la_r[:-1]) * np.sin(la_r[1:]) - np.sin(la_r[:-1]) * np.cos(la_r[1:]) * np.cos(dlon))) % 360
        hdg = np.concatenate([brg, brg[-1:]])
        vs = np.concatenate([np.diff(alt) / (BUOC / 60.0), [0.0]])
        cas = gs_to_cas_kt(gs, alt)
        cs = i.split("-")[0]
        acid = cs if acid_dung[cs] == 0 else f"{cs}X{acid_dung[cs]}"
        acid_dung[cs] += 1
        loai = loai_map.get(i, DEFAULT_TYPE); loai_dem[loai] += 1
        rel = g - T0
        lines.append((rel[0], 0, f"CRE {acid},{loai},{la[0]:.6f},{lo[0]:.6f},{hdg[0]:.1f},{alt[0]:.0f},{cas[0]:.1f}"))
        lines.append((rel[0], 1, f"LNAV {acid} OFF")); lines.append((rel[0], 1, f"VNAV {acid} OFF")); n_cre += 1
        for j in range(1, len(g)):
            lines.append((rel[j], 2, f"MOVE {acid},{la[j]:.6f},{lo[j]:.6f},{alt[j]:.0f},{hdg[j]:.1f},{cas[j]:.1f},{vs[j]:.0f}")); n_move += 1
        if t[-1] <= T1:
            lines.append((rel[-1] + BUOC, 3, f"DEL {acid}"))
    lines.sort(key=lambda x: (x[0], x[1]))
    SCN_DIR.mkdir(exist_ok=True)
    p = SCN_ROOT / f"{COT[ten]}.scn"
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# Kịch bản 4 đường HK song song -- cột {ten}, 05/06/2026 06:55-08:00Z (đệm 5 phút trước giờ cao điểm 07:00-08:00Z)\n")
        f.write(f"# Sinh bởi _05_xuat_scn.py từ {ten}.npz (Bước 2); {n_cre} tàu bay, {n_move} lệnh MOVE nhịp {BUOC:.0f} s; bỏ {bo_qua} mục tiêu không bao giờ bay quá FL010; loại tàu bay: {dict(loai_dem)}\n")
        f.write("# Phát hiện xung đột của engine: STATEBASED, vùng bảo vệ 5 NM / 1000 ft, không giải quyết (RESO OFF)\n")
        f.write("00:00:00.00>ASAS ON\n00:00:00.00>RESO OFF\n")
        f.write(f"00:00:00.00>ZONER {NG['xung_dot_ngang_nm']}\n00:00:00.00>ZONEDH {NG['xung_dot_cao_ft']}\n00:00:00.00>DTLOOK 60\n")
        for rel, _, cmd in lines:
            f.write(f"{fmt_t(rel)}>{cmd}\n")
    print(f"[{ten}] {p.name}: {n_cre} tàu bay, {n_move} MOVE, bỏ {bo_qua} mục tiêu mặt đất, loại {dict(loai_dem)}")
    return p, n_cre


def chay_headless(ten, t_end, dt_log=10.0):
    os.chdir(FTS)
    import bluesky as bs
    bs.init(mode="sim", detached=True)
    bs.stack.stack(f"IC {COT[ten]}")   # scenario_path đã là scenario/, không thêm tiền tố (HUONG_DAN 4.1)
    bs.sim.op()
    cd = bs.traf.cd
    track = {}; next_log = 0.0; los_log = []; seen = set()
    while bs.sim.simt < t_end:
        bs.sim.step()
        for pair in cd.lospairs_unique:
            key = (frozenset(pair), int(bs.sim.simt // 60))
            if frozenset(pair) not in seen:
                seen.add(frozenset(pair)); los_log.append({"t": round(float(bs.sim.simt), 1), "cap": sorted(pair)})
        if bs.sim.simt >= next_log:
            for i, acid in enumerate(bs.traf.id):
                track.setdefault(acid, []).append((round(float(bs.sim.simt), 1), float(bs.traf.lat[i]), float(bs.traf.lon[i]), float(bs.traf.alt[i]) / 0.3048, float(bs.traf.gs[i]) / 0.514444))
            next_log += dt_log
    kq = {"cot": ten, "t_end": t_end, "so_tau_co_track": len(track), "los_pairs_unique_engine": len(seen), "los": los_log,
          "conf_pairs_all_engine": len(cd.confpairs_all), "los_pairs_all_engine": len(cd.lospairs_all)}
    json.dump(track, open(SCN_DIR / f"{COT[ten]}.track.json", "w"), separators=(",", ":"))
    json.dump(kq, open(SCN_DIR / f"{COT[ten]}.engine.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[{ten}] engine: {len(track)} tàu, LoS cặp duy nhất {len(seen)}, confpairs_all {len(cd.confpairs_all)}, lospairs_all {len(cd.lospairs_all)}")
    return kq


def main():
    truc = list(csv.DictReader(open(KB / "chuyen_truc.csv", encoding="utf-8")))
    loai_map = {r["id_chang"]: (r["loai_tau_bay"] if r["loai_tau_bay"] not in ("", "UNKN") else DEFAULT_TYPE) for r in truc}
    if "--run" in sys.argv:
        ten = sys.argv[sys.argv.index("--run") + 1] if len(sys.argv) > sys.argv.index("--run") + 1 else None
        for c in ([ten] if ten else COT):
            chay_headless(c, T1 - T0 + 1)
        return
    for c in COT:
        with np.load(KB / f"{c}.npz", allow_pickle=False) as zz:
            z = {k: zz[k] for k in zz.files}
        xuat(c, z, loai_map)


if __name__ == "__main__":
    main()
