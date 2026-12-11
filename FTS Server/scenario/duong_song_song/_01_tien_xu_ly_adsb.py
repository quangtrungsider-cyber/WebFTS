"""
Bước 1 -- Tiền xử lý ADS-B ngày 05/06/2026 cho bài toán 4 đường HK song song.

Đọc toàn bộ r72_tracks_20260605.csv (4,13 triệu điểm), làm sạch, tách chặng,
suy cặp sân bay từ điểm đầu/cuối quỹ đạo, tra loại tàu bay theo callsign từ lịch
bay 22/02/2026, phân loại chuyến đang dùng trục Q1/Q2 (diện tái phân bổ) hay
chuyến nền, và thống kê mật độ theo cửa sổ 15 phút để chọn 1-2 giờ cao điểm.

Mọi tham số đọc từ rules.json (mục "tien_xu_ly"); không có phần tử ngẫu nhiên
nên cùng dữ liệu vào cho cùng kết quả ra.

Đầu ra (thư mục out/):
  chang_bay_20260605.csv       một dòng mỗi chặng bay (sân bay, loại, RFL, phân loại...)
  quy_dao_20260605.npz         điểm quỹ đạo đã làm sạch (dùng lại ở Bước 2/3)
  mat_do_cua_so.json           mật độ trục Q1/Q2 theo cửa sổ 15 phút + top cửa sổ 60/120 phút
  bao_cao_tien_xu_ly.json      số liệu kiểm soát chất lượng và danh mục can_xac_nhan

Chạy:  python _01_tien_xu_ly_adsb.py [--csv <đường dẫn khác>]
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
import time
from array import array
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
ROOT = FTS.parent
OUT = HERE / "out"
RULES = json.load(open(HERE / "rules.json", encoding="utf-8"))
P = RULES["tien_xu_ly"]

MS_TO_KT = 1.943844
NM_KM = 1.852
NGAY_GOC = 4  # ngày 04/06 là mốc 0 của trục thời gian (file bắt đầu 04/06 19:41Z)

# Loại tàu bay điển hình theo hãng Việt Nam, chỉ dùng khi callsign không có trong
# lịch bay 22/02 -- gắn cờ can_xac_nhan ở từng dòng. Hãng nước ngoài -> "UNKN".
LOAI_THEO_HANG = {"VJC": "A321", "HVN": "A321", "BAV": "A320", "VAG": "A321", "PIC": "A320"}


# ----------------------------------------------------------------------------
# Dữ liệu tham chiếu
# ----------------------------------------------------------------------------
def nap_san_bay() -> dict[str, tuple[float, float, str]]:
    sb = {}
    for line in open(ROOT / "FTS Server/bluesky/resources/navdata/airports.dat", encoding="utf-8", errors="ignore"):
        if not line.startswith("VV"):
            continue
        f = [x.strip() for x in line.split(",")]
        try:
            sb[f[0]] = (float(f[2]), float(f[3]), "airports.dat")
        except (ValueError, IndexError):
            continue
    g = json.load(open(ROOT / "WebATM/static/data/vatm_kmz/procedures_all_nominal_tracks.geojson", encoding="utf-8"))
    for ic in RULES["nguon"]["san_bay"]["san_bay_bo_sung_tu_iap"]:
        if ic in sb:
            continue
        pts = []
        for f in g["features"]:
            pr = f["properties"]
            if pr.get("airport_icao") != ic or pr.get("procedure_type") != "IAP":
                continue
            c = f["geometry"]["coordinates"]
            if f["geometry"]["type"] == "LineString":
                pts.append(c[-1])
            elif f["geometry"]["type"] == "MultiLineString":
                pts.append(c[-1][-1])
        if pts:
            sb[ic] = (statistics.median(p[1] for p in pts), statistics.median(p[0] for p in pts), "trung_vi_cuoi_IAP_KMZ(can_xac_nhan)")
    return sb


def nap_duong_q1_q2() -> dict[str, list[np.ndarray]]:
    """Mỗi đường là danh sách polyline (lon, lat) từ KMZ; đoạn 101 điểm là đoạn đã làm dày."""
    g = json.load(open(ROOT / RULES["nguon"]["duong_hk_hien_huu"]["file"], encoding="utf-8"))
    out = defaultdict(list)
    for f in g["features"]:
        nm = f["properties"].get("name")
        if nm in ("Q1", "Q2") and f["geometry"]["type"] == "LineString":
            out[nm].append(np.asarray(f["geometry"]["coordinates"], dtype=float)[:, :2])
    return out


def nap_lich_bay() -> dict[str, dict]:
    lb = defaultdict(lambda: {"loai": Counter(), "cap": Counter()})
    with open(ROOT / RULES["nguon"]["lich_bay"]["file"], encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            cs = (r.get("callsign") or "").strip().upper()
            if not cs:
                continue
            if r.get("aircraft_type"):
                lb[cs]["loai"][r["aircraft_type"].strip().upper()] += 1
            if r.get("dep") and r.get("arr"):
                lb[cs]["cap"][f"{r['dep'].strip().upper()}-{r['arr'].strip().upper()}"] += 1
    return lb


# ----------------------------------------------------------------------------
# Hình học phẳng cục bộ (đủ chính xác cho 8-25N / 102-112E)
# ----------------------------------------------------------------------------
LAT0 = 16.0
KX = 111.32 * math.cos(math.radians(LAT0))
KY = 110.57


def xy_km(lon, lat):
    return (np.asarray(lon) - 106.0) * KX, (np.asarray(lat) - LAT0) * KY


def khoang_cach_den_polyline_km(px, py, poly_lonlat: np.ndarray) -> np.ndarray:
    ax, ay = xy_km(poly_lonlat[:-1, 0], poly_lonlat[:-1, 1])
    bx, by = xy_km(poly_lonlat[1:, 0], poly_lonlat[1:, 1])
    dx, dy = bx - ax, by - ay
    L2 = np.maximum(dx * dx + dy * dy, 1e-9)
    best = np.full(px.shape, np.inf)
    for i in range(len(ax)):
        t = np.clip(((px - ax[i]) * dx[i] + (py - ay[i]) * dy[i]) / L2[i], 0.0, 1.0)
        d = np.hypot(px - (ax[i] + t * dx[i]), py - (ay[i] + t * dy[i]))
        np.minimum(best, d, out=best)
    return best


def khoang_cach_den_duong_km(px, py, polylines) -> np.ndarray:
    best = np.full(px.shape, np.inf)
    for pl in polylines:
        np.minimum(best, khoang_cach_den_polyline_km(px, py, pl), out=best)
    return best


def haversine_nm(lat1, lon1, lat2, lon2):
    r = 3440.065
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ----------------------------------------------------------------------------
# Đọc CSV
# ----------------------------------------------------------------------------
def giay_tu_iso(s: str) -> float:
    # "2026-06-05T05:55:14.293431Z" -> giây kể từ 00:00Z ngày 04/06
    return ((int(s[8:10]) - NGAY_GOC) * 24 + int(s[11:13])) * 3600 + int(s[14:16]) * 60 + float(s[17:26])


def doc_csv(path: Path):
    t0 = time.time()
    T, LA, LO, FL, GS, HD = (array("d") for _ in range(6))
    FI = array("i")
    ids: dict[str, int] = {}
    meta: list[tuple[str, str]] = []  # (callsign, mode_s)
    loai_bo = Counter()
    with open(path, encoding="utf-8", newline="") as f:
        rd = csv.reader(f)
        hdr = next(rd)
        ix = {k: i for i, k in enumerate(hdr)}
        c_fid, c_cs, c_ms = ix["flight_id"], ix["callsign"], ix["mode_s"]
        c_la, c_lo, c_fl, c_gs, c_hd, c_t = (ix[k] for k in ("lat", "lon", "flight_level", "ground_speed_kt", "heading_deg", "received_at_utc"))
        for n, r in enumerate(rd, 1):
            if n % 1_000_000 == 0:
                print(f"  ... {n:,} dòng, {time.time() - t0:.0f}s", flush=True)
            try:
                la, lo, fl = float(r[c_la]), float(r[c_lo]), float(r[c_fl])
                t = giay_tu_iso(r[c_t])
            except (ValueError, IndexError):
                loai_bo["dong_hong"] += 1
                continue
            if not (-90 <= la <= 90 and -180 <= lo <= 180) or fl > P["fl_toi_da_hop_le"]:
                loai_bo["toa_do_hoac_fl_vo_ly"] += 1
                continue
            fid = r[c_fid]
            k = ids.get(fid)
            if k is None:
                k = ids[fid] = len(meta)
                meta.append((r[c_cs], r[c_ms]))
            FI.append(k); T.append(t); LA.append(la); LO.append(lo); FL.append(fl)
            GS.append(float(r[c_gs]) * MS_TO_KT if r[c_gs] else float("nan"))
            HD.append(float(r[c_hd]) if r[c_hd] else float("nan"))
    print(f"Đọc xong {len(T):,} điểm, {len(meta):,} flight_id trong {time.time() - t0:.0f}s; loại bỏ {dict(loai_bo)}")
    arr = {k: np.frombuffer(v, dtype=float) for k, v in dict(t=T, lat=LA, lon=LO, fl=FL, gs=GS, hdg=HD).items()}
    arr["fi"] = np.frombuffer(FI, dtype=np.int32)
    return arr, list(ids.keys()), meta, loai_bo


# ----------------------------------------------------------------------------
# Làm sạch và tách chặng
# ----------------------------------------------------------------------------
def tach_chang(arr, fids, meta, qc: Counter):
    order = np.lexsort((arr["t"], arr["fi"]))
    a = {k: v[order] for k, v in arr.items()}
    fi = a["fi"]
    bounds = np.flatnonzero(np.diff(fi)) + 1
    starts = np.concatenate([[0], bounds])
    ends = np.concatenate([bounds, [len(fi)]])
    chang = []  # dict với slice chỉ số đã lọc
    keep_idx = []
    for s, e in zip(starts, ends):
        t, la, lo = a["t"][s:e], a["lat"][s:e], a["lon"][s:e]
        # 1. bỏ trùng thời gian
        m = np.concatenate([[True], np.diff(t) > 0])
        qc["diem_trung_thoi_gian"] += int((~m).sum())
        idx = np.arange(s, e)[m]
        # 2a. điểm lặp gần như cùng thời điểm (< khoang_lap_s, nhiều đầu thu báo lại) -> bỏ điểm sau
        if len(idx) > 2:
            tt = a["t"][idx]
            dup = np.concatenate([[False], np.diff(tt) < P["khoang_lap_s"]])
            qc["diem_lap_gan_cung_thoi_diem"] += int(dup.sum())
            idx = idx[~dup]
        # 2b. điểm nhảy vô lý: quãng đường > v_max*dt + dung sai (dung sai hấp thụ nhiễu vị trí đa đầu thu)
        if len(idx) > 2:
            tt, ll, oo = a["t"][idx], a["lat"][idx], a["lon"][idx]
            dkm = np.hypot((oo[1:] - oo[:-1]) * KX, (ll[1:] - ll[:-1]) * KY)
            gioi_han = P["toc_do_ngam_toi_da_kt"] * NM_KM / 3600 * (tt[1:] - tt[:-1]) + P["dung_sai_vi_tri_km"]
            bad = np.concatenate([[False], dkm > gioi_han])
            qc["diem_nhay_vo_ly"] += int(bad.sum())
            idx = idx[~bad]
        # 3. tách chặng theo khoảng trống
        if len(idx) == 0:
            continue
        tt = a["t"][idx]
        cuts = np.flatnonzero(np.diff(tt) > P["khoang_trong_tach_chang_s"]) + 1
        for k, seg in enumerate(np.split(idx, cuts)):
            dur = a["t"][seg[-1]] - a["t"][seg[0]]
            if len(seg) < P["so_diem_toi_thieu_moi_chang"] or dur < P["thoi_gian_toi_thieu_moi_chang_s"]:
                qc["chang_qua_ngan_bo"] += 1
                continue
            chang.append({"fid": fids[fi[s]], "chang": k, "callsign": meta[fi[s]][0], "mode_s": meta[fi[s]][1], "seg": seg})
            keep_idx.append(seg)
    return a, chang, keep_idx


# ----------------------------------------------------------------------------
# Thuộc tính từng chặng
# ----------------------------------------------------------------------------
def rfl_cua(fl: np.ndarray, t: np.ndarray) -> int:
    """Mực bay bằng cao nhất được duy trì tối thiểu rfl_thoi_gian_bay_bang_toi_thieu_s."""
    fl10 = np.round(fl / 10) * 10
    dt = np.diff(t, append=t[-1])
    dur = defaultdict(float)
    for v, d in zip(fl10, dt):
        dur[int(v)] += float(d)
    ok = [v for v, d in dur.items() if d >= P["rfl_thoi_gian_bay_bang_toi_thieu_s"]]
    return max(ok) if ok else int(fl10.max())


def san_bay_gan(lat, lon, fl, sb) -> tuple[str, float]:
    if fl > P["fl_toi_da_tai_san_bay"]:
        return "EXT", float("nan")
    best, bd = None, 1e9
    for ic, (sla, slo, _) in sb.items():
        d = haversine_nm(lat, lon, sla, slo)
        if d < bd:
            best, bd = ic, d
    if bd <= P["ban_kinh_nhan_dien_san_bay_nm"]:
        return best, bd
    return "UNK_LOW", bd


def khoang_mat_du_lieu(t: np.ndarray, buoc_s: int = 300) -> list[dict]:
    """Các khoảng 5 phút có số điểm < 25 % trung vị -> nguồn ADS-B gián đoạn."""
    h, edges = np.histogram(t, bins=np.arange(math.floor(t.min() / buoc_s) * buoc_s, t.max() + buoc_s, buoc_s))
    med = float(np.median(h))
    runs: list[list[float]] = []
    for i, c in enumerate(h):
        if c < 0.25 * med:
            if runs and abs(runs[-1][1] - (edges[i] - buoc_s)) < 1:
                runs[-1][1] = float(edges[i])
            else:
                runs.append([float(edges[i]), float(edges[i])])
    def lab(s):
        d = int(s // 86400) + NGAY_GOC; s = s % 86400
        return f"{d:02d}/06 {int(s // 3600):02d}:{int(s % 3600 // 60):02d}Z"
    return [{"tu": lab(a0), "den": lab(e0 + buoc_s), "t_tu_s": a0, "t_den_s": e0 + buoc_s} for a0, e0 in runs]


def main():
    csv_path = Path(RULES["nguon"]["adsb"]["duong_dan"])
    if "--csv" in sys.argv:
        csv_path = Path(sys.argv[sys.argv.index("--csv") + 1])
    OUT.mkdir(exist_ok=True)
    sb = nap_san_bay()
    q = nap_duong_q1_q2()
    lich = nap_lich_bay()
    print(f"Sân bay: {len(sb)} (bổ sung từ IAP: {[k for k, v in sb.items() if 'IAP' in v[2]]}); Q1 {len(q['Q1'])} đoạn, Q2 {len(q['Q2'])} đoạn; lịch bay {len(lich)} callsign")

    arr, fids, meta, loai_bo = doc_csv(csv_path)
    qc = Counter(loai_bo)
    a, chang, keep_idx = tach_chang(arr, fids, meta, qc)
    print(f"Chặng bay sau tách: {len(chang):,}; QC {dict(qc)}")

    # Khoảng cách tới Q1/Q2 cho các điểm ở mực đường dài (tính một lượt, theo lô)
    all_idx = np.concatenate(keep_idx)
    fl_all = a["fl"][all_idx]
    en = all_idx[fl_all >= P["fl_duong_dai"]]
    px, py = xy_km(a["lon"][en], a["lat"][en])
    d_q = {}
    for nm in ("Q1", "Q2"):
        d = np.empty(len(en))
        for s in range(0, len(en), 200_000):
            d[s:s + 200_000] = khoang_cach_den_duong_km(px[s:s + 200_000], py[s:s + 200_000], q[nm])
        d_q[nm] = d
    pos = {int(i): k for k, i in enumerate(en)}  # chỉ số điểm -> vị trí trong mảng en
    hanh_lang_km = P["hanh_lang_q1_q2_nm"] * NM_KM

    rows = []
    for c in chang:
        seg = c["seg"]
        t, la, lo, fl = a["t"][seg], a["lat"][seg], a["lon"][seg], a["fl"][seg]
        adep, d0 = san_bay_gan(la[0], lo[0], fl[0], sb)
        ades, d1 = san_bay_gan(la[-1], lo[-1], fl[-1], sb)
        cs = c["callsign"].strip().upper()
        lb = lich.get(cs)
        # Đầu mút không nhận diện được (track bắt đầu/kết thúc giữa trời vì mất dữ liệu)
        # -> lấy từ lịch bay 22/02 nếu đầu mút còn lại khớp lịch; gắn cờ can_xac_nhan.
        od_src = "quy_dao"
        if lb and lb["cap"] and (adep in ("EXT", "UNK_LOW")) != (ades in ("EXT", "UNK_LOW")):
            dep_l, arr_l = lb["cap"].most_common(1)[0][0].split("-")
            if adep in ("EXT", "UNK_LOW") and ades == arr_l and dep_l.startswith("VV"):
                adep, od_src = dep_l, "adep_tu_lich(can_xac_nhan)"
            elif ades in ("EXT", "UNK_LOW") and adep == dep_l and arr_l.startswith("VV"):
                ades, od_src = arr_l, "ades_tu_lich(can_xac_nhan)"
        if lb and lb["loai"]:
            loai, loai_src = lb["loai"].most_common(1)[0][0], "lich_bay_22_02"
        else:
            loai = LOAI_THEO_HANG.get(cs[:3], "UNKN")
            loai_src = "theo_hang(can_xac_nhan)" if loai != "UNKN" else "khong_ro"
        cap_fpl = lb["cap"].most_common(1)[0][0] if lb and lb["cap"] else ""
        # phần đường dài
        en_mask = fl >= P["fl_duong_dai"]
        n_en = int(en_mask.sum())
        share = {"Q1": 0.0, "Q2": 0.0}
        huong = ""
        if n_en:
            ii = [pos[int(i)] for i in seg[en_mask]]
            for nm in ("Q1", "Q2"):
                share[nm] = float((d_q[nm][ii] <= hanh_lang_km).mean())
            la_en = la[en_mask]
            huong = "N->B" if la_en[-1] > la_en[0] else "B->N"
        duong = max(share, key=share.get)
        if n_en and share[duong] >= P["ty_le_diem_trong_hanh_lang_toi_thieu"]:
            phan_loai = f"TRUC_{duong}"
        else:
            phan_loai = "NEN"
        rows.append({
            "id_chang": f"{c['fid']}#{c['chang']}", "callsign": cs, "mode_s": c["mode_s"],
            "loai_tau_bay": loai, "nguon_loai": loai_src,
            "adep": adep, "ades": ades, "nguon_cap": od_src, "cap_san_bay_lich_22_02": cap_fpl,
            "khop_lich": "" if not cap_fpl else ("khop" if cap_fpl == f"{adep}-{ades}" else "lech"),
            "t_dau_s": round(float(t[0]), 1), "t_cuoi_s": round(float(t[-1]), 1),
            "utc_dau": f"{int(t[0] // 86400) + NGAY_GOC:02d}/06 {int(t[0] % 86400 // 3600):02d}:{int(t[0] % 3600 // 60):02d}Z",
            "so_diem": len(seg), "fl_dau": int(fl[0]), "fl_cuoi": int(fl[-1]), "rfl": rfl_cua(fl, t),
            "so_diem_duong_dai": n_en, "ty_le_Q1": round(share["Q1"], 3), "ty_le_Q2": round(share["Q2"], 3),
            "huong_duong_dai": huong, "phan_loai": phan_loai,
            "can_xac_nhan": ";".join(x for x in [
                "loai_theo_hang" if "can_xac_nhan" in loai_src else "",
                "san_bay_iap" if any("IAP" in sb[x][2] for x in (adep, ades) if x in sb) else "",
                "cap_lech_lich" if cap_fpl and cap_fpl != f"{adep}-{ades}" else "",
                "dau_mut_tu_lich" if "can_xac_nhan" in od_src else "",
            ] if x),
        })

    # Ghi CSV chặng
    rows.sort(key=lambda r: (r["t_dau_s"], r["id_chang"]))
    with open(OUT / "chang_bay_20260605.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    # Ghi quỹ đạo sạch (npz) -- chỉ số chặng theo thứ tự rows
    id_to_k = {r["id_chang"]: k for k, r in enumerate(rows)}
    seg_of = {f"{c['fid']}#{c['chang']}": c["seg"] for c in chang}
    segs = [seg_of[r["id_chang"]] for r in rows]
    lens = np.array([len(s) for s in segs]); offs = np.concatenate([[0], np.cumsum(lens)])
    allk = np.concatenate(segs)
    np.savez_compressed(OUT / "quy_dao_20260605.npz", offset=offs, t=a["t"][allk], lat=a["lat"][allk], lon=a["lon"][allk],
                        fl=a["fl"][allk].astype(np.int16), gs_kt=a["gs"][allk].astype(np.float32), hdg=a["hdg"][allk].astype(np.float32),
                        id_chang=np.array([r["id_chang"] for r in rows]))

    # Mật độ theo cửa sổ 15 phút: số chặng TRUC_* có điểm đường dài trong cửa sổ
    buoc = P["buoc_cua_so_cao_diem_min"] * 60
    t_min, t_max = min(r["t_dau_s"] for r in rows), max(r["t_cuoi_s"] for r in rows)
    bins = np.arange(math.floor(t_min / buoc) * buoc, t_max + buoc, buoc)
    dem = {k: np.zeros(len(bins) - 1, dtype=int) for k in ("TRUC_Q1", "TRUC_Q2", "TRUC", "TAT_CA_DUONG_DAI")}
    for r, seg in zip(rows, segs):
        fl = a["fl"][seg]; t = a["t"][seg]
        te = t[fl >= P["fl_duong_dai"]]
        if len(te) == 0:
            continue
        b = np.unique(np.digitize(te, bins) - 1)
        b = b[(b >= 0) & (b < len(bins) - 1)]
        dem["TAT_CA_DUONG_DAI"][b] += 1
        if r["phan_loai"].startswith("TRUC"):
            dem["TRUC"][b] += 1; dem[r["phan_loai"]][b] += 1
    def nhan(ts):
        h = ts % 86400; d = int(ts // 86400) + NGAY_GOC
        hl = (h / 3600 + P["mui_gio_dia_phuong_h"]) % 24
        return f"{d:02d}/06 {int(h // 3600):02d}:{int(h % 3600 // 60):02d}Z (≈{int(hl):02d}:{int(hl % 1 * 60):02d} giờ VN)"
    top = {}
    for L in P["do_dai_cua_so_cao_diem_min"]:
        nb = L * 60 // buoc
        cand = []
        for i in range(len(bins) - nb):
            # số chặng TRỤC khác nhau có mặt trong cửa sổ (không cộng dồn bin để tránh đếm trùng)
            cand.append((i, int(dem["TRUC"][i:i + nb].max()), int(dem["TRUC"][i:i + nb].sum())))
        # xếp theo tổng bin-chặng (tải tích lũy) rồi theo đỉnh
        cand.sort(key=lambda x: (-x[2], -x[1], x[0]))
        top[f"{L}_phut"] = [{"bat_dau": nhan(bins[i]), "t_bat_dau_s": float(bins[i]), "dinh_15phut": pk, "tong_bin_chang": tot} for i, pk, tot in cand[:5]]
    json.dump({
        "buoc_phut": P["buoc_cua_so_cao_diem_min"],
        "bins_bat_dau_s": bins[:-1].tolist(),
        "nhan_bins": [nhan(b) for b in bins[:-1]],
        "dem": {k: v.tolist() for k, v in dem.items()},
        "top_cua_so": top,
    }, open(OUT / "mat_do_cua_so.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # Báo cáo QC
    pl = Counter(r["phan_loai"] for r in rows)
    od = Counter(f"{r['adep']}-{r['ades']}" for r in rows if r["phan_loai"] != "NEN")
    bc = {
        "nguon_csv": str(csv_path), "so_diem_sach": int(len(allk)), "so_chang": len(rows), "qc": dict(qc),
        "phan_loai": dict(pl),
        "nguon_loai_tau_bay": dict(Counter(r["nguon_loai"] for r in rows)),
        "nguon_loai_tau_bay_truc": dict(Counter(r["nguon_loai"] for r in rows if r["phan_loai"] != "NEN")),
        "khop_lich_truc": dict(Counter(r["khop_lich"] or "khong_co_lich" for r in rows if r["phan_loai"] != "NEN")),
        "cap_san_bay_truc_top": od.most_common(40),
        "san_bay_tham_chieu": {k: {"lat": v[0], "lon": v[1], "nguon": v[2]} for k, v in sorted(sb.items())},
        "can_xac_nhan": {
            "san_bay_bo_sung_tu_iap": [k for k, v in sb.items() if "IAP" in v[2]],
            "so_chang_loai_theo_hang": sum(1 for r in rows if "loai_theo_hang" in r["can_xac_nhan"]),
            "so_chang_cap_lech_lich": sum(1 for r in rows if "cap_lech_lich" in r["can_xac_nhan"]),
            "so_chang_dau_mut_tu_lich": sum(1 for r in rows if "dau_mut_tu_lich" in r["can_xac_nhan"]),
            "khoang_mat_du_lieu": khoang_mat_du_lieu(a["t"][allk]),
            "ghi_chu": RULES["nguon"]["adsb"]["ghi_chu"],
        },
        "top_cua_so": top,
    }
    json.dump(bc, open(OUT / "bao_cao_tien_xu_ly.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: bc[k] for k in ("so_diem_sach", "so_chang", "phan_loai", "nguon_loai_tau_bay_truc", "khop_lich_truc")}, ensure_ascii=False))
    print("Top cửa sổ:", json.dumps(top, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
