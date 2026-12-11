"""
Bước 4a -- Kiểm chứng ĐỘC LẬP kết quả Bước 2 (quỹ đạo B0'/S1) và Bước 3 (KPI).

Nguyên tắc: không import _02_sinh_quy_dao, _03_kpi hay WebATM.server.trajectory_kpi. Mọi phép đo tính lại
từ đầu bằng numpy + haversine + shapely (thư viện KPI dùng phép chiếu phẳng cố định và matplotlib.Path),
đọc trực tiếp rules.json, airways_rnav2_draft.json, chuyen_truc.csv, {B0,B0p,S1}.npz rồi so với
plan.json / kpi_tong_hop.json / hieu_qua_chuyen.csv.

Chạy:  python _04_kiem_chung_doc_lap.py     -> in bảng ĐẠT/KHÔNG ĐẠT, ghi out/.../kpi/_04_kiem_chung.json
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.prepared import prep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
RULES = json.load(open(HERE / "rules.json", encoding="utf-8"))
CS = RULES["cua_so_cao_diem"]; NG = RULES["nguong_kpi"]; PB = RULES["phan_bo_duong"]
KB = HERE / "out" / "kich_ban_0630_0830Z"; KPI = KB / "kpi"
R_NM = 3440.065
KQ = []


def kiem(ma, ten, dat, so_lieu, cach):
    KQ.append({"ma": ma, "ten": ten, "ket_qua": "ĐẠT" if dat else "KHÔNG ĐẠT", "so_lieu": so_lieu, "cach_do": cach})
    print(f"{'ĐẠT     ' if dat else 'KHÔNG ĐẠT'} {ma} {ten}: {so_lieu}")


def hav_nm(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2); dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R_NM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def kc_diem_doan_nm(lat, lon, la1, lo1, la2, lo2):
    """Khoảng cách điểm tới đoạn thẳng (chiếu phẳng cục bộ quanh đoạn, cos tại vĩ độ trung bình đoạn) và tham số t."""
    c = math.cos(math.radians((la1 + la2) / 2))
    ax, ay = 0.0, 0.0; bx, by = (lo2 - lo1) * c * 60, (la2 - la1) * 60
    px, py = (lon - lo1) * c * 60, (lat - la1) * 60
    L2 = max(bx * bx + by * by, 1e-12)
    t = np.clip((px * bx + py * by) / L2, 0, 1)
    return np.hypot(px - t * bx, py - t * by), t


def nap_npz(ten):
    with np.load(KB / f"{ten}.npz", allow_pickle=False) as zz:
        return {k: zz[k] for k in zz.files}


def chang(z, k):
    a, b = z["offset"][k], z["offset"][k + 1]
    return {kk: z[kk][a:b] for kk in ("t", "lat", "lon", "fl", "gs_kt", "pha")}


def main():
    plan = json.load(open(KB / "plan.json", encoding="utf-8"))
    kpi = json.load(open(KPI / "kpi_tong_hop.json", encoding="utf-8"))
    truc = list(csv.DictReader(open(KB / "chuyen_truc.csv", encoding="utf-8")))
    hq = {r["id_chang"]: r for r in csv.DictReader(open(KPI / "hieu_qua_chuyen.csv", encoding="utf-8"))}
    Z = {c: nap_npz(c) for c in ("B0", "B0p", "S1")}
    IDS = {c: [str(i) for i in Z[c]["id_chang"]] for c in Z}
    POS = {c: {i: k for k, i in enumerate(IDS[c])} for c in Z}
    truc_ids = [r["id_chang"] for r in truc]
    PHA = plan["ma_pha"]
    aw = {a["code"]: a["waypoints"] for a in json.load(open(ROOT / RULES["nguon"]["duong_hk_moi"]["file"], encoding="utf-8"))["airways"]}
    w0, w1 = CS["t_bat_dau_s"], CS["t_ket_thuc_s"]

    # K1 -- dấu vân tay đầu vào
    md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
    ok1 = all(md5(KB / f"{c}.npz") == kpi["md5_dau_vao"][f"{c}.npz"] for c in Z) and md5(KB / "chuyen_truc.csv") == kpi["md5_dau_vao"]["chuyen_truc.csv"]
    kiem("K1", "KPI được tính đúng trên bộ npz/csv hiện có", ok1, "md5 npz + chuyen_truc.csv khớp kpi_tong_hop.json", "md5")

    # K2 -- tập chặng và chặng nền giống hệt ở ba cột
    same_ids = IDS["B0"] == IDS["B0p"] == IDS["S1"]
    nen = [i for i in IDS["B0"] if i not in set(truc_ids)]
    khac = 0
    for i in nen:
        a = chang(Z["B0"], POS["B0"][i]); b = chang(Z["S1"], POS["S1"][i]); c = chang(Z["B0p"], POS["B0p"][i])
        if not (np.array_equal(a["t"], b["t"]) and np.array_equal(a["lat"], b["lat"]) and np.array_equal(a["lon"], b["lon"]) and np.array_equal(a["fl"], b["fl"])
                and np.array_equal(a["t"], c["t"]) and np.array_equal(a["lat"], c["lat"])):
            khac += 1
    kiem("K2", "Cùng 747 chặng, 664 chặng nền giống hệt từng mẫu ở B0/B0'/S1", same_ids and khac == 0 and len(IDS["B0"]) == 747 and len(nen) == 664,
         f"{len(IDS['B0'])} chặng, {len(nen)} nền, {khac} nền khác nhau", "so sánh mảng t/lat/lon/fl")

    # K3 -- pha ENROUTE_NEW bám đúng đường được gán, đi đúng chiều, mỗi chuyến S1 có pha này
    toi_da = 0.0; sai_chieu = []; thieu = []; n_pts = 0
    for r in truc:
        c = chang(Z["S1"], POS["S1"][r["id_chang"]]); sel = c["pha"] == PHA["ENROUTE_NEW"]
        if sel.sum() < 2:
            thieu.append(r["callsign"]); continue
        wp = aw[r["duong_S1"]]; la, lo = c["lat"][sel], c["lon"][sel]
        best = np.full(len(la), 1e9); s_best = np.zeros(len(la))
        s_cum = 0.0
        for a, b in zip(wp[:-1], wp[1:]):
            d, t = kc_diem_doan_nm(la, lo, a["lat"], a["lon"], b["lat"], b["lon"])
            L = float(hav_nm(a["lat"], a["lon"], b["lat"], b["lon"]))
            m = d < best; best[m] = d[m]; s_best[m] = s_cum + t[m] * L; s_cum += L
        toi_da = max(toi_da, float(best.max())); n_pts += len(la)
        if np.any(np.diff(s_best) < -0.5):
            sai_chieu.append(r["callsign"])
    kiem("K3", "S1: mọi mẫu pha trên đường cách tim đường gán < 0,3 NM và tiến đúng chiều một chiều", toi_da < 0.3 and not sai_chieu and not thieu,
         f"{n_pts} mẫu, lệch lớn nhất {toi_da:.3f} NM, sai chiều {sai_chieu}, thiếu pha {thieu}", "haversine điểm-đoạn theo airways_rnav2_draft.json")

    # K4 -- mực bay trên đường: đúng khung chẵn/lẻ của đường, không vượt RFL thật, bằng fl_S1 trong CSV
    DUONG = [m for m in ("Q16", "Q21", "Q17", "Q20") if m in PB]
    khung = {m: PB[m]["khung_muc_bay"] for m in DUONG}
    loi = []
    for r in truc:
        c = chang(Z["S1"], POS["S1"][r["id_chang"]]); sel = c["pha"] == PHA["ENROUTE_NEW"]
        if sel.sum() < 2:
            continue
        fl = c["fl"][sel].astype(int); fl_max = int(fl.max())
        can_le = khung[r["duong_S1"]].lower().startswith("l")
        # mọi mực giữ >= 60 s (>= 6 mẫu 10 s) trên đường từ FL200 phải đúng khung; mực cao nhất = fl_S1 và <= RFL
        lv, cnt = np.unique(fl, return_counts=True)
        sai_khung = [int(a) for a, b in zip(lv, cnt) if b >= 6 and a >= 200 and ((a // 10) % 2 == 1) != can_le]
        if fl_max > int(r["rfl"]) or fl_max != int(r["fl_S1"]) or sai_khung:
            loi.append((r["callsign"], r["duong_S1"], fl_max, r["rfl"], r["fl_S1"], sai_khung))
    kiem("K4", "S1: mọi mực giữ ≥60 s trên đường đúng khung chẵn/lẻ; mực cao nhất = fl_S1 và ≤ RFL thật", not loi, f"{len(loi)} lỗi {loi[:5]}", "unique FL của mẫu pha trên đường")

    # K5 -- động học phần GIẢ LẬP: thời gian tăng chặt, tốc độ suy ra 100-650 kt (mẫu pha >= TRANSITION và hai mối nối),
    #        góc đổi hướng <= 95°; cú nhảy vị trí trong phần thật được giữ lại (có sẵn trong B0) chỉ thống kê
    v_xau = []; goc_max = 0.0; t_xau = []; nhay_that = set()
    for cot in ("B0p", "S1"):
        for r in truc:
            c = chang(Z[cot], POS[cot][r["id_chang"]]); t = c["t"].astype(float)
            if np.any(np.diff(t) <= 0):
                t_xau.append((cot, r["callsign"]))
            d = hav_nm(c["lat"][:-1], c["lon"][:-1], c["lat"][1:], c["lon"][1:]); v = d / np.diff(t) * 3600
            gia = (c["pha"][:-1] >= PHA["TRANSITION"]) | (c["pha"][1:] >= PHA["TRANSITION"])
            cao = gia & (c["fl"][1:] >= 100) & (np.diff(t) >= 5)
            if cao.any() and (v[cao].max() > 650 or v[cao].min() < 100):
                v_xau.append((cot, r["callsign"], round(float(v[cao].max())), round(float(v[cao].min()))))
            that = (~gia) & (np.diff(t) >= 5) & (v > 650)
            if that.any():
                nhay_that.add(r["callsign"])
            if gia.sum() > 3:
                la, lo = np.radians(c["lat"]), np.radians(c["lon"])
                brg = np.degrees(np.arctan2(np.sin(np.diff(lo)) * np.cos(la[1:]), np.cos(la[:-1]) * np.sin(la[1:]) - np.sin(la[:-1]) * np.cos(la[1:]) * np.cos(np.diff(lo))))
                dh = np.abs((np.diff(brg) + 180) % 360 - 180)
                mask = (c["pha"][1:-1] >= PHA["TRANSITION"]) & (d[:-1] > 0.3) & (d[1:] > 0.3)
                if mask.any():
                    goc_max = max(goc_max, float(dh[mask].max()))
    kiem("K5", "B0'/S1: thời gian tăng chặt; phần giả lập có tốc độ suy ra 100–650 kt và góc đổi hướng ≤ 95°", not t_xau and not v_xau and goc_max <= 95,
         f"t xấu {t_xau[:3]}, v xấu {v_xau[:3]}, góc lớn nhất {goc_max:.1f}°; cú nhảy >650 kt trong phần ADS-B thật giữ lại (có sẵn ở B0): {sorted(nhay_that)}",
         "haversine giữa mẫu liên tiếp")

    # K6 -- bảo toàn: điểm đầu (ATOT, vị trí) và các mẫu TMA_PROXY khởi hành giống B0; phần hạ cánh giữ nguyên hình học
    loi6 = []
    for r in truc:
        a = chang(Z["B0"], POS["B0"][r["id_chang"]])
        for cot in ("B0p", "S1"):
            b = chang(Z[cot], POS[cot][r["id_chang"]])
            if abs(float(a["t"][0] - b["t"][0])) > 1e-6 or abs(float(a["lat"][0] - b["lat"][0])) > 1e-9:
                loi6.append((cot, r["callsign"], "điểm đầu")); continue
            # phần đuôi: n mẫu cuối có pha TMA_PROXY/REAL phải trùng vị trí với n mẫu cuối của B0
            tail = np.flatnonzero(b["pha"] >= PHA["TRANSITION"])
            if len(tail) == 0:
                continue
            n_tail = len(b["pha"]) - tail[-1] - 1
            if n_tail > 2 and not (np.allclose(b["lat"][-n_tail:], a["lat"][-n_tail:]) and np.allclose(b["lon"][-n_tail:], a["lon"][-n_tail:])):
                loi6.append((cot, r["callsign"], "đuôi hạ cánh"))
    kiem("K6", "Giữ nguyên callsign/ATOT/điểm xuất phát và hình học phần hạ cánh thật", not loi6, f"{len(loi6)} lỗi {loi6[:4]}", "so mẫu đầu và đuôi với B0")

    # K7 -- gán đường theo quy tắc người dùng: tái suy từ rules.json (phan_bo_duong.<đường>.uu_tien, theo chiều)
    nhom = PB["nhom_san_bay"]
    def khop_ve(ve: str, sb: str, huong: str):
        ve = ve.strip()
        if ve == "BAC":                       # "đi Bắc": mọi điểm đến của chuyến N->B (rules không định nghĩa nhóm BAC)
            return huong == "N->B"
        if ve.startswith("{"):
            for tok in ve.strip("{}").split(","):
                tok = tok.strip()
                if tok == sb or sb in nhom.get(tok, []):
                    return True
            return False
        return ve == sb
    def gan_doc_lap(huong, dep, arr):
        for ma in DUONG:
            if PB[ma]["chieu"] != huong:
                continue
            for mau in PB[ma]["uu_tien"]:
                a, b = mau.split("->")
                if khop_ve(a, dep, huong) and khop_ve(b, arr, huong):
                    return ma, mau
        return None, None
    sai7 = []; n7 = 0; khong_khop_quy_tac = 0
    for r in truc:
        if r["can_xac_nhan_quy_tac"] == "True":
            # chuyến suy diễn: quy tắc người dùng KHÔNG được khớp (nếu khớp thì generator đã bỏ sót quy tắc)
            ma, _ = gan_doc_lap(r["huong"], r["adep"], r["ades"])
            if ma is not None:
                khong_khop_quy_tac += 1; sai7.append((r["callsign"], r["adep"], r["ades"], "suy diễn nhưng khớp", ma))
            continue
        n7 += 1
        ma, mau = gan_doc_lap(r["huong"], r["adep"], r["ades"])
        if ma != r["duong_S1"]:
            sai7.append((r["callsign"], r["adep"], r["ades"], r["duong_S1"], ma, mau))
    kiem("K7", "Gán đường tái suy độc lập từ rules.json khớp CSV (chuyến theo quy tắc người dùng), chuyến suy diễn không khớp quy tắc nào",
         not sai7 and n7 == len(truc) - plan["so_quy_tac_can_xac_nhan"], f"{n7} chuyến theo quy tắc, {len(sai7)} lệch {sai7[:4]}", "duyệt uu_tien theo thứ tự Q16, Q21, Q17, Q20 cùng chiều")

    # K8 -- đếm lại xung đột đường dài (cả hai ≥FL200) cho ba cột bằng duyệt cặp thô trên lưới 10 s
    dem8 = {}
    for cot in Z:
        z = Z[cot]; g = np.arange(w0, w1 + 1, 10.0); n_step = len(g)
        buf = {k: [] for k in ("step", "fid", "lat", "lon", "fl")}
        for k in range(len(IDS[cot])):
            c = chang(z, k); t = c["t"].astype(float)
            ok = (g >= t[0]) & (g <= t[-1])
            if ok.sum() < 2:
                continue
            fl = np.interp(g[ok], t, c["fl"].astype(float))
            # làm tròn mẫu bay bằng như rules.nguong_kpi.xu_ly_nhieu_do_cao (sai phân ±30 s)
            fp = np.interp(np.minimum(g[ok] + 30, t[-1]), t, c["fl"]); fm = np.interp(np.maximum(g[ok] - 30, t[0]), t, c["fl"])
            vs = (fp - fm) * 100 / np.maximum(np.minimum(g[ok] + 30, t[-1]) - np.maximum(g[ok] - 30, t[0]), 1) * 60
            fl = np.where(np.abs(vs) <= 300, np.round(fl / 10) * 10, fl)
            buf["step"].append(np.flatnonzero(ok)); buf["fid"].append(np.full(ok.sum(), k)); buf["lat"].append(np.interp(g[ok], t, c["lat"])); buf["lon"].append(np.interp(g[ok], t, c["lon"])); buf["fl"].append(fl)
        B = {k: np.concatenate(v) for k, v in buf.items()}
        order = np.argsort(B["step"], kind="stable"); cuts = np.flatnonzero(np.diff(B["step"][order])) + 1
        hits = set(); last = {}
        n_ev = 0
        for s, e in zip(np.r_[0, cuts], np.r_[cuts, len(order)]):
            ii = order[s:e]; sel = B["fl"][ii] >= 200
            ii = ii[sel]
            if len(ii) < 2:
                continue
            la, lo, fl, f = B["lat"][ii], B["lon"][ii], B["fl"][ii], B["fid"][ii]
            d = hav_nm(la[:, None], lo[:, None], la[None, :], lo[None, :]); dz = np.abs(fl[:, None] - fl[None, :])
            hit = (d < NG["xung_dot_ngang_nm"]) & (dz < NG["xung_dot_cao_ft"] / 100); hit[np.tril_indices(len(ii))] = False
            st = int(B["step"][ii[0]])
            for a, b in zip(*np.nonzero(hit)):
                key = (int(min(f[a], f[b])), int(max(f[a], f[b])))
                if key not in last or st - last[key] > 2:
                    n_ev += 1
                last[key] = st
        dem8[cot] = n_ev
    tham_chieu = {c: kpi["an_toan"][c]["xung_dot_5nm_1000ft"]["duong_dai_FL200"]["so_su_kien"] for c in Z}
    kiem("K8", "Đếm lại xung đột đường dài (cả hai ≥FL200) bằng haversine, duyệt cặp thô", dem8 == tham_chieu, f"độc lập {dem8} / KPI {tham_chieu}", "lưới 10 s, gộp mốc cách ≤ 2 bước")

    # K9 -- biên giới: haversine từ điểm làm dày trên tim đường tới đỉnh biên giới Lào/Campuchia
    bgj = json.load(open(HERE / "data/bien_gioi_natural_earth_10m.geojson", encoding="utf-8"))
    V = np.array([p for f in bgj["features"] if f["properties"]["ADM0_A3"] in ("LAO", "KHM") for poly in f["geometry"]["coordinates"] for p in poly[0]])
    kc9 = {}
    for ma in RULES["nguon"]["duong_hk_moi"]["ma"]:
        wp = aw[ma]; best = 1e9
        for a, b in zip(wp[:-1], wp[1:]):
            n = max(2, int(hav_nm(a["lat"], a["lon"], b["lat"], b["lon"]) * 1.852 / 0.5))
            for u in np.linspace(0, 1, n):
                la, lo = a["lat"] + u * (b["lat"] - a["lat"]), a["lon"] + u * (b["lon"] - a["lon"])
                best = min(best, float(hav_nm(la, lo, V[:, 1], V[:, 0]).min() * 1.852))
        kc9[ma] = round(best, 2)
    ref9 = {ma: kpi["an_toan"]["bien_gioi_lao_campuchia"]["duong_danh_nghia_km"][ma]["min_km"] for ma in kc9}
    ok9 = all(abs(kc9[m] - ref9[m]) < 0.3 for m in kc9) and all((kc9[m] >= NG["bien_gioi_toi_thieu_km"]) == kpi["an_toan"]["bien_gioi_lao_campuchia"]["duong_danh_nghia_km"][m]["dat_nguong"] for m in kc9)
    kiem("K9", "Khoảng cách tim đường tới biên giới Lào/Campuchia (sai khác < 0,3 km, cùng kết luận ngưỡng 13,7 km)", ok9, f"độc lập {kc9} / KPI {ref9}", "haversine tới đỉnh đường biên, điểm làm dày 0,5 km")

    # K10 -- số chuyến trục trên từng đường S1 (có pha trên đường trong cửa sổ)
    dem10 = {}
    for r in truc:
        c = chang(Z["S1"], POS["S1"][r["id_chang"]]); sel = (c["pha"] == PHA["ENROUTE_NEW"]) & (c["t"] >= w0) & (c["t"] <= w1) & (c["fl"] >= 200)
        if sel.any():
            dem10[r["duong_S1"]] = dem10.get(r["duong_S1"], 0) + 1
    ref10 = {k: v["so_chuyen_cua_so_2h"] for k, v in kpi["nang_luc_tai"]["mat_do_duong"]["S1"].items()}
    kiem("K10", "Số chuyến trục trên từng đường S1 trong cửa sổ", dem10 == ref10, f"độc lập {dem10} / KPI {ref10}", "đếm chuyến có mẫu pha trên đường ≥FL200 trong cửa sổ")

    # K11 -- chênh thời gian bay S1−B0 từ npz == CSV Bước 2 và trung bình == KPI
    dt = []; lech = 0
    for r in truc:
        a = chang(Z["B0"], POS["B0"][r["id_chang"]]); b = chang(Z["S1"], POS["S1"][r["id_chang"]])
        d = float((b["t"][-1] - b["t"][0]) - (a["t"][-1] - a["t"][0])); dt.append(d)
        if abs(d - float(r["S1_chenh_thoi_gian_den_s"])) > 1.0:
            lech += 1
    tb = kpi["hieu_qua"]["tat_ca_chuyen_truc"]["thoi_gian_s"]["S1_tru_B0"]["trung_binh"]
    kiem("K11", "Chênh thời gian bay S1−B0 từng chuyến khớp Bước 2 (±1 s), trung bình khớp Bước 3", lech == 0 and abs(np.mean(dt) - tb) < 0.5,
         f"{lech} chuyến lệch, trung bình độc lập {np.mean(dt):.2f} s / KPI {tb} s", "t cuối − t đầu từ npz")

    # K12 -- nhiên liệu: tự đọc bảng PTF A321 và tích phân cho mọi chuyến A321, so với hieu_qua_chuyen.csv
    ptf = open(ROOT / "FTS Server/bluesky/data/performance/bada/A321__.PTF", encoding="latin1").read().splitlines()
    tab = []
    for line in ptf:
        p = line.split("|")
        if len(p) == 4 and p[0].strip().isdigit():
            c_, u_, d_ = p[1].split(), p[2].split(), p[3].split()
            tab.append((float(p[0]), float(c_[2]) if len(c_) >= 4 else np.nan, float(u_[4]), float(d_[2])))
    tab = np.array(tab); okc = ~np.isnan(tab[:, 1])
    lech12 = []; n12 = 0
    for r in truc:
        if r["loai_tau_bay"] != "A321":
            continue
        for cot in Z:
            c = chang(Z[cot], POS[cot][r["id_chang"]]); t = c["t"].astype(float); fl = c["fl"].astype(float)
            fp = np.interp(np.minimum(t + 30, t[-1]), t, fl); fm = np.interp(np.maximum(t - 30, t[0]), t, fl)
            vs = (fp - fm) * 100 / np.maximum(np.minimum(t + 30, t[-1]) - np.maximum(t - 30, t[0]), 1) * 60
            kg = np.where(vs > 300, np.interp(fl, tab[:, 0], tab[:, 2]), np.where(vs < -300, np.interp(fl, tab[:, 0], tab[:, 3]), np.interp(fl, tab[okc, 0], tab[okc, 1])))
            F = float(np.sum(0.5 * (kg[1:] + kg[:-1]) * np.diff(t) / 60)); n12 += 1
            ref = float(hq[r["id_chang"]][f"{cot}_nhien_lieu_kg"])
            if abs(F - ref) > 0.02 * ref:
                lech12.append((cot, r["callsign"], round(F), ref))
    kiem("K12", "Nhiên liệu BADA cho mọi chuyến A321 (ba cột) tự tích phân khớp Bước 3 (±2 %)", not lech12 and n12 > 0, f"{n12} phép tính, {len(lech12)} lệch {lech12[:3]}", "đọc PTF riêng, hình thang theo thời gian")

    # K13 -- PIAC ≥FL200 của HAN PK3 (KMZ) và HCM PK1 (ENR 2.1 kèm dải mực) bằng shapely
    g1 = json.load(open(ROOT / "WebATM/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson", encoding="utf-8"))
    han3 = prep(Polygon([tuple(p[:2]) for p in next(f for f in g1["features"] if f["properties"]["id"] == "VATM_000589")["geometry"]["coordinates"][0]]))
    g2 = json.load(open(ROOT / "WebATM/static/data/vietnam_acc_sector_boundaries.geojson", encoding="utf-8"))
    hcm1 = []
    for f in g2["features"]:
        nm = f["properties"]["name"]
        if nm.startswith("HCM ACC Sector 1") and f["geometry"]["type"] == "Polygon":
            m = re.search(r"<=FL(\d+)$", nm); lo_, hi_ = (0, int(m.group(1))) if m else tuple(int(x) for x in re.search(r"FL(\d+)-FL(\d+)$", nm).groups())
            hcm1.append((lo_, hi_, prep(Polygon([tuple(p[:2]) for p in f["geometry"]["coordinates"][0]]))))
    piac = {}
    for cot in Z:
        g = np.arange(w0, w1 + 1, 10.0); n3 = np.zeros(len(g), int); n1 = np.zeros(len(g), int)
        for k in range(len(IDS[cot])):
            c = chang(Z[cot], k); t = c["t"].astype(float); ok = (g >= t[0]) & (g <= t[-1])
            if ok.sum() < 2:
                continue
            la = np.interp(g[ok], t, c["lat"]); lo = np.interp(g[ok], t, c["lon"]); fl = np.interp(g[ok], t, c["fl"].astype(float)); idx = np.flatnonzero(ok)
            for j in range(len(idx)):
                if fl[j] < 200:
                    continue
                p = Point(lo[j], la[j])
                if han3.contains(p):
                    n3[idx[j]] += 1
                if any(lo_ <= fl[j] <= hi_ and pp.contains(p) for lo_, hi_, pp in hcm1):
                    n1[idx[j]] += 1
        piac[cot] = {"HAN PK3": int(n3.max()), "HCM PK1": int(n1.max())}
    ref13 = {cot: {pk: kpi["nang_luc_tai"]["phan_khu"][cot][pk]["piac_FL200"] for pk in ("HAN PK3", "HCM PK1")} for cot in Z}
    kiem("K13", "PIAC ≥FL200 của HAN PK3 và HCM PK1 (shapely, nội suy riêng)", piac == ref13, f"độc lập {piac} / KPI {ref13}", "point-in-polygon shapely trên lưới 10 s")

    n_dat = sum(1 for k in KQ if k["ket_qua"] == "ĐẠT")
    print(f"\nTổng: {n_dat}/{len(KQ)} ĐẠT")
    json.dump({"tong": f"{n_dat}/{len(KQ)}", "kiem_tra": KQ}, open(KPI / "_04_kiem_chung.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
