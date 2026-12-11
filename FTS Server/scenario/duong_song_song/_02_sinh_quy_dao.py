"""
Bước 2 -- Sinh quỹ đạo B0' và S1 cho cửa sổ cao điểm (rules.json: cua_so_cao_diem).

B0  : quỹ đạo ADS-B thật của mọi chặng có mặt trong cửa sổ (nền + trục).
B0' : chặng trục được nối lại trên hình học Q1 (B->N) / Q2 (N->B) bằng đúng cơ chế
      nối quỹ đạo giả lập dùng cho S1 -- cột đối chứng công bằng cho an toàn/tải.
S1  : chặng trục được gán sang Q16 / Q21 / Q17 / Q20 theo quy tắc O-D trong rules.json,
      mực bay đưa về khung chẵn/lẻ của đường, không cao hơn RFL thật.
Chặng nền giữ nguyên quỹ đạo thật ở cả ba cột.

Cơ chế nối (rules.json: noi_quy_dao):
  khởi hành  giữ thật tới điểm đầu tiên đạt FL150 -> bay thẳng vào đường được gán tại điểm trên
             đường cách hình chiếu một đoạn bằng độ lệch ngang (góc cắt ~45°), rồi theo các đỉnh
  đường dài  theo các điểm của đường; hồ sơ FL/GS thật dùng lại theo tỷ lệ quãng đường,
             mực bay bằng thay bằng mực đúng khung
  hạ cánh    rời đường tại điểm cuối cùng trước hình chiếu của điểm đầu STAR mà chuyến thật
             đã qua -> bay thẳng về điểm đó -> giữ phần thật còn lại (dịch thời gian)
Mã pha từng điểm: 0 REAL (chặng nền), 1 TMA_PROXY (phần thật được giữ: khởi hành/hạ cánh,
hoặc phần ngoài hành lang trục với chuyến có đầu mút ngoài FIR), 2 TRANSITION, 3 ENROUTE_NEW.
Chuyến có đầu mút EXT/UNK_LOW: neo tại điểm thật đầu/cuối còn trong hành lang 10 NM của Q1/Q2 ở FL>=200.

Không có phần tử ngẫu nhiên. Chạy:  python _02_sinh_quy_dao.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
OUT = HERE / "out"
RULES = json.load(open(HERE / "rules.json", encoding="utf-8"))
CS = RULES["cua_so_cao_diem"]
NQ = RULES["noi_quy_dao"]
PB = RULES["phan_bo_duong"]
NM_KM = 1.852
LAT0, KX, KY = 16.0, 111.32 * math.cos(math.radians(16.0)), 110.57
PHA = {"REAL": 0, "TMA_PROXY": 1, "TRANSITION": 2, "ENROUTE_NEW": 3}
KB_DIR = OUT / "kich_ban_0630_0830Z"


def xy(lon, lat):
    return (np.asarray(lon, float) - 106.0) * KX, (np.asarray(lat, float) - LAT0) * KY


def nm(lat1, lon1, lat2, lon2):
    x1, y1 = xy(lon1, lat1); x2, y2 = xy(lon2, lat2)
    return float(np.hypot(x2 - x1, y2 - y1)) / NM_KM


# ----------------------------------------------------------------------------
# Đường HK
# ----------------------------------------------------------------------------
class Duong:
    def __init__(self, ma: str, ten_diem: list[str], lat: np.ndarray, lon: np.ndarray):
        self.ma, self.ten = ma, ten_diem
        self.lat, self.lon = np.asarray(lat, float), np.asarray(lon, float)
        self.x, self.y = xy(self.lon, self.lat)
        seg = np.hypot(np.diff(self.x), np.diff(self.y)) / NM_KM
        self.s = np.concatenate([[0.0], np.cumsum(seg)])  # NM dọc đường, theo chiều bay

    def diem_tai(self, s_nm: float):
        """Điểm (x, y) trên đường tại cung s_nm; kèm chỉ số đỉnh đứng trước."""
        k = int(np.clip(np.searchsorted(self.s, s_nm, side="right") - 1, 0, len(self.s) - 2))
        u = (s_nm - self.s[k]) / max(self.s[k + 1] - self.s[k], 1e-9)
        return self.x[k] + u * (self.x[k + 1] - self.x[k]), self.y[k] + u * (self.y[k + 1] - self.y[k]), k

    def chieu(self, px, py):
        """Hình chiếu của điểm lên đường: (s dọc đường NM, khoảng cách ngang NM)."""
        ax, ay, bx, by = self.x[:-1], self.y[:-1], self.x[1:], self.y[1:]
        dx, dy = bx - ax, by - ay
        L2 = np.maximum(dx * dx + dy * dy, 1e-9)
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1)
        d = np.hypot(px - (ax + t * dx), py - (ay + t * dy)) / NM_KM
        k = int(np.argmin(d))
        return float(self.s[k] + t[k] * (self.s[k + 1] - self.s[k])), float(d[k])


def nap_duong_moi() -> dict[str, Duong]:
    d = json.load(open(ROOT / RULES["nguon"]["duong_hk_moi"]["file"], encoding="utf-8"))
    out = {}
    for a in d["airways"]:
        if a["code"] in RULES["nguon"]["duong_hk_moi"]["ma"]:
            w = a["waypoints"]
            out[a["code"]] = Duong(a["code"], [x["name"] for x in w], [x["lat"] for x in w], [x["lon"] for x in w])
    return out


def nap_q1_q2() -> dict[str, Duong]:
    """Nối 17 đoạn KMZ của mỗi đường thành một chuỗi đỉnh; Q1 xếp B->N, Q2 xếp N->B."""
    g = json.load(open(ROOT / RULES["nguon"]["duong_hk_hien_huu"]["file"], encoding="utf-8"))
    out = {}
    for ma, bac_truoc in (("Q1", True), ("Q2", False)):
        segs = [np.asarray(f["geometry"]["coordinates"], float)[[0, -1], :2] for f in g["features"]
                if f["properties"].get("name") == ma and f["geometry"]["type"] == "LineString"]
        # đồ thị đỉnh (làm tròn 1e-4 độ ~ 10 m)
        key = lambda p: (round(p[0], 4), round(p[1], 4))
        adj = defaultdict(list)
        for s in segs:
            adj[key(s[0])].append(key(s[1])); adj[key(s[1])].append(key(s[0]))
        ends = [k for k, v in adj.items() if len(v) == 1]
        start = max(ends, key=lambda k: k[1]) if bac_truoc else min(ends, key=lambda k: k[1])
        chain, prev, cur = [start], None, start
        while True:
            nxt = [k for k in adj[cur] if k != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            chain.append(cur)
        lon = [c[0] for c in chain]; lat = [c[1] for c in chain]
        out[ma] = Duong(ma, [f"{ma}_{i:02d}" for i in range(len(chain))], lat, lon)
    return out


# ----------------------------------------------------------------------------
# Quy tắc gán đường S1 và mực bay
# ----------------------------------------------------------------------------
N = PB["nhom_san_bay"]


def gan_duong_s1(huong: str, adep: str, ades: str) -> tuple[str, str, bool]:
    """-> (đường, quy tắc áp dụng, can_xac_nhan). Quy tắc ngoài danh mục người dùng -> can_xac_nhan."""
    if huong == "N->B":
        if ades in ("VVCI", "VVVD"):
            return "Q20", "Nam/Đông Nam -> VVCI/VVVD", False
        if adep in N["VE_TINH_DONG"]:
            return "Q20", "vệ tinh Đông đi Bắc", False
        if adep == "VVTS" and ades in ("VVNB", "VVDN"):
            return "Q16", "VVTS -> VVNB/VVDN", False
        if adep in N["TAY_NAM"] and ades == "VVNB":
            return "Q16", "Tây/Tây Nam -> VVNB", False
        if adep == "VVDN":
            return "Q20", "VVDN đi Bắc (suy diễn: DAN nằm trên Q20)", True
        if adep in ("VVTS",) or adep in N["TAY_NAM"]:
            return "Q16", "VVTS/Tây Nam đi Bắc khác (suy diễn)", True
        return "Q20", "mặc định N->B khác (suy diễn)", True
    else:
        if adep == "VVNB" and (ades == "VVTS" or ades in N["TAY_NAM"]):
            return "Q21", "VVNB -> VVTS/Tây Nam", False
        if adep == "VVDN" and ades == "VVTS":
            return "Q21", "VVDN -> VVTS", False
        if adep == "VVNB" and (ades == "VVDN" or ades in N["VE_TINH"]):
            return "Q17", "VVNB -> VVDN/vệ tinh", False
        if adep in ("VVCI", "VVVD") or adep in N["BAC_TRUNG"]:
            return "Q17", "VVCI/VVVD/Bắc Trung đi Nam", False
        if ades == "VVTS":
            return "Q21", "khác -> VVTS (suy diễn)", True
        if adep == "VVNB":
            return "Q21", "VVNB -> khác (suy diễn)", True
        return "Q17", "mặc định B->N khác (suy diễn)", True


def muc_bay_theo_khung(rfl: int, khung: str) -> int:
    """FL (đơn vị 100 ft) gần nhất đúng khung, không cao hơn rfl. Khung chẵn: FL300, 320...; lẻ: 290, 310..."""
    fl = int(round(rfl / 10) * 10)
    le = (fl // 10) % 2 == 1
    if (khung == "le") != le:
        fl -= 10
    return fl


# ----------------------------------------------------------------------------
# Nối quỹ đạo
# ----------------------------------------------------------------------------
def gs_hieu_dung(t, la, lo, gs):
    """GS kt; chỗ thiếu lấy từ vị trí liên tiếp; làm trơn trung vị 5 điểm; kẹp 120-600."""
    x, y = xy(lo, la)
    v = np.hypot(np.diff(x), np.diff(y)) / np.maximum(np.diff(t), 1e-3) * 3600 / NM_KM
    v = np.concatenate([[v[0]], v])
    g = np.where(np.isnan(gs), v, gs)
    if len(g) >= 5:
        g = np.array([np.median(g[max(0, i - 2):i + 3]) for i in range(len(g))])
    return np.clip(g, 120, 600)


def diem_star(tr, ades, i_exit):
    """-> (chỉ số điểm neo hạ cánh, nhãn). Ưu tiên điểm đầu STAR mà chuyến thật đã qua."""
    la, lo, fl = tr["lat"], tr["lon"], tr["fl"]
    cands = NQ["diem_dau_star_hien_huu"].get(ades, {})
    best = None
    for ten, p in cands.items():
        x0, y0 = xy(p["lon"], p["lat"]); x, y = xy(lo, la)
        d = np.hypot(x - x0, y - y0) / NM_KM
        d[: i_exit + 1] = np.inf
        k = int(np.argmin(d))
        if d[k] <= NQ["ban_kinh_khop_diem_star_nm"] and (best is None or d[k] < best[1]):
            best = (k, float(d[k]), ten)
    if best:
        return best[0], f"STAR:{best[2]}"
    # ranh TMA proxy: điểm thật đầu tiên xuống dưới FL thoát TMA trong pha giảm cuối
    tren = np.flatnonzero(fl >= NQ["fl_thoat_tma_khoi_hanh"])
    if len(tren) and tren[-1] < len(fl) - 1 and tren[-1] > i_exit:
        return int(tren[-1] + 1), "TMA_PROXY_FL150"
    return len(fl) - 1, "DIEM_CUOI"


def mut_trong_hanh_lang(tr: dict, duong_cu: Duong, adep: str, ades: str):
    """Với đầu mút ngoài FIR / mất dữ liệu (EXT, UNK_LOW): neo tại điểm thật đầu tiên / cuối cùng
    còn nằm trong hành lang đường trục hiện hữu ở mực đường dài, để đoạn bay thẳng giả lập không
    kéo tới tận biên FIR. -> (i_exit_min hoặc None, i_star_max hoặc None)."""
    x, y = xy(tr["lon"], tr["lat"]); fl = tr["fl"]
    d = np.array([duong_cu.chieu(xx, yy)[1] for xx, yy in zip(x, y)])
    trong = np.flatnonzero((d <= RULES["tien_xu_ly"]["hanh_lang_q1_q2_nm"]) & (fl >= NQ["fl_bat_dau_duong_moi"]))
    if len(trong) == 0:
        return None, None
    i0 = int(trong[0]) if adep in ("EXT", "UNK_LOW") else None
    i1 = int(trong[-1]) if ades in ("EXT", "UNK_LOW") else None
    return i0, i1


def tong_hop(tr: dict, duong: Duong, fl_bay_bang: int, ades: str, i_exit_min=None, i_star_max=None):
    """Trả về (quỹ đạo mới dict, meta) hoặc (None, lý do)."""
    t, la, lo, fl = tr["t"], tr["lat"], tr["lon"], tr["fl"].astype(float)
    gs = gs_hieu_dung(t, la, lo, tr["gs"])
    tren = np.flatnonzero(fl >= NQ["fl_thoat_tma_khoi_hanh"])
    if len(tren) == 0:
        return None, "khong_dat_FL150"
    i_exit = int(tren[0])
    if i_exit_min is not None:
        i_exit = max(i_exit, i_exit_min)
    if i_star_max is not None:
        i_star, nhan_star = i_star_max, "ROI_HANH_LANG"
    else:
        i_star, nhan_star = diem_star(tr, ades, i_exit)
    if i_star <= i_exit + 2:
        return None, "doan_duong_dai_qua_ngan"
    # hình chiếu hai mút lên đường
    xe, ye = xy(lo[i_exit], la[i_exit]); xs, ys = xy(lo[i_star], la[i_star])
    s_exit, d_exit = duong.chieu(xe, ye)
    s_star, d_star = duong.chieu(xs, ys)
    if s_star <= s_exit:
        return None, "nguoc_chieu_duong"
    # Nhập/rời đường tại điểm trên đường cách hình chiếu một đoạn bằng độ lệch ngang (góc cắt ~45°),
    # không bắt buộc đúng điểm báo cáo; giữa hai điểm đó đi theo các đỉnh của đường.
    s_in = s_exit + max(d_exit, 2.0)
    s_out = s_star - max(d_star, 2.0)
    px, py, pha = [xe], [ye], []
    diem_vao = diem_ra = ""
    if s_in < s_out:
        xi, yi, ki = duong.diem_tai(s_in)
        xo, yo, ko = duong.diem_tai(s_out)
        giua = list(range(ki + 1, ko + 1))            # các đỉnh nằm giữa hai điểm nhập/rời
        px += [xi] + [duong.x[k] for k in giua] + [xo]
        py += [yi] + [duong.y[k] for k in giua] + [yo]
        pha = [PHA["TRANSITION"]] + [PHA["ENROUTE_NEW"]] * (len(giua) + 1) + [PHA["TRANSITION"]]
        diem_vao = f"{duong.ten[ki]}-{duong.ten[ki + 1]}@{s_in - duong.s[ki]:.0f}NM"
        diem_ra = f"{duong.ten[ko]}-{duong.ten[ko + 1]}@{s_out - duong.s[ko]:.0f}NM"
    else:
        pha = [PHA["TRANSITION"]]
    px.append(xs); py.append(ys)
    px, py = np.array(px), np.array(py)
    leg = np.hypot(np.diff(px), np.diff(py)) / NM_KM
    cum = np.concatenate([[0.0], np.cumsum(leg)])
    L_new = float(cum[-1])
    # hồ sơ thật theo tỷ lệ quãng đường trên đoạn i_exit..i_star
    xr, yr = xy(lo[i_exit:i_star + 1], la[i_exit:i_star + 1])
    dr = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(xr), np.diff(yr)) / NM_KM)])
    L_real = float(dr[-1])
    if L_real < 1.0:
        return None, "doan_that_qua_ngan"
    f_real = dr / L_real
    fl_real = fl[i_exit:i_star + 1]; gs_real = gs[i_exit:i_star + 1]
    if len(fl_real) >= 5:               # lọc trung vị 5 điểm: bỏ nhiễu FL đơn lẻ của ADS-B trước khi dùng lại hồ sơ
        fl_real = np.array([np.median(fl_real[max(0, i - 2):i + 3]) for i in range(len(fl_real))])
    # mực bay bằng trung gian (lên tầng dần) đưa về mực chẵn trăm: ADS-B báo FL359/FL309 cho tàu đang giữ FL360/FL310
    LM = NQ.get("lam_tron_muc_bay_bang_tren_duong", {"nguong_bay_bang_ft_min": 300, "nua_cua_so_s": 30, "tu_fl": 200})
    t_r = t[i_exit:i_star + 1].astype(float)
    if len(t_r) >= 3:
        fp = np.interp(np.minimum(t_r + LM["nua_cua_so_s"], t_r[-1]), t_r, fl_real); fm = np.interp(np.maximum(t_r - LM["nua_cua_so_s"], t_r[0]), t_r, fl_real)
        vs = (fp - fm) * 100.0 / np.maximum(np.minimum(t_r + LM["nua_cua_so_s"], t_r[-1]) - np.maximum(t_r - LM["nua_cua_so_s"], t_r[0]), 1.0) * 60.0
        bang = (np.abs(vs) <= LM["nguong_bay_bang_ft_min"]) & (fl_real >= LM["tu_fl"])
        fl_real = np.where(bang, np.round(fl_real / 10.0) * 10.0, fl_real)
    rfl_that = fl_real.max()
    # lấy mẫu mỗi buoc s dọc đường mới
    buoc = NQ["buoc_lay_mau_tong_hop_s"]
    out_t, out_la, out_lo, out_fl, out_gs, out_ph = [], [], [], [], [], []
    s, tt = 0.0, float(t[i_exit])
    while True:
        f = min(s / L_new, 1.0)
        g = float(np.interp(f, f_real, gs_real))
        h = float(np.interp(f, f_real, fl_real))
        if h >= rfl_that - 5:          # pha bay bằng thật -> mực đúng khung
            h = float(fl_bay_bang)
        h = min(h, float(fl_bay_bang))
        k = min(int(np.searchsorted(cum, s, side="right")) - 1, len(leg) - 1)
        u = (s - cum[k]) / max(leg[k], 1e-9)
        x = px[k] + u * (px[k + 1] - px[k]); y = py[k] + u * (py[k + 1] - py[k])
        out_t.append(tt); out_lo.append(x / KX + 106.0); out_la.append(y / KY + LAT0)
        out_fl.append(h); out_gs.append(g); out_ph.append(pha[k])
        if s >= L_new:
            break
        ds = g * buoc / 3600.0
        if s + ds > L_new:              # bước cuối rơi đúng P_star
            tt += (L_new - s) / g * 3600.0; s = L_new
        else:
            tt += buoc; s += ds
    t_star_moi = out_t[-1]
    delta_t = t_star_moi - float(t[i_star])
    # ghép: khởi hành thật | tổng hợp | hạ cánh thật dịch delta_t
    T = np.concatenate([t[:i_exit], out_t, t[i_star + 1:] + delta_t])
    LA = np.concatenate([la[:i_exit], out_la, la[i_star + 1:]])
    LO = np.concatenate([lo[:i_exit], out_lo, lo[i_star + 1:]])
    FL = np.concatenate([fl[:i_exit], out_fl, fl[i_star + 1:]])
    GS = np.concatenate([gs[:i_exit], out_gs, gs[i_star + 1:]])
    PH = np.concatenate([np.full(i_exit, PHA["TMA_PROXY"]), out_ph, np.full(len(t) - i_star - 1, PHA["TMA_PROXY"])])
    # quãng đường toàn tuyến
    xa, ya = xy(lo, la); L_that = float(np.sum(np.hypot(np.diff(xa), np.diff(ya))) / NM_KM)
    xb, yb = xy(LO, LA); L_moi = float(np.sum(np.hypot(np.diff(xb), np.diff(yb))) / NM_KM)
    meta = {
        "neo_hat_canh": nhan_star, "diem_vao": diem_vao, "diem_ra": diem_ra,
        "fl_tai_thoat_tma": int(fl[i_exit]), "rfl_that": int(rfl_that), "fl_bay_bang_moi": int(fl_bay_bang),
        "do_lech_ngang_vao_nm": round(d_exit, 1), "do_lech_ngang_ra_nm": round(d_star, 1),
        "quang_duong_dai_that_nm": round(L_real, 1), "quang_duong_dai_moi_nm": round(L_new, 1),
        "quang_toan_tuyen_that_nm": round(L_that, 1), "quang_toan_tuyen_moi_nm": round(L_moi, 1),
        "chenh_thoi_gian_den_s": round(delta_t, 1),
        "truc_tiep_khong_vao_duong": not diem_vao,
    }
    return {"t": T, "lat": LA, "lon": LO, "fl": FL, "gs": GS, "pha": PH}, meta


# ----------------------------------------------------------------------------
def main():
    KB_DIR.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(OUT / "chang_bay_20260605.csv", encoding="utf-8")))
    with np.load(OUT / "quy_dao_20260605.npz", allow_pickle=False) as zz:
        z = {k: zz[k] for k in ("offset", "id_chang", "t", "lat", "lon", "fl", "gs_kt")}  # nạp một lần (npz giải nén lại mỗi lần truy cập)
    off = z["offset"]; ids = list(z["id_chang"])
    pos = {i: k for k, i in enumerate(ids)}
    def track(id_chang):
        k = pos[id_chang]; a, b = off[k], off[k + 1]
        return {"t": z["t"][a:b], "lat": z["lat"][a:b], "lon": z["lon"][a:b], "fl": z["fl"][a:b].astype(float), "gs": z["gs_kt"][a:b].astype(float)}
    w0, w1 = CS["t_bat_dau_s"], CS["t_ket_thuc_s"]
    chon = [r for r in rows if float(r["t_dau_s"]) <= w1 and float(r["t_cuoi_s"]) >= w0]
    chon.sort(key=lambda r: (float(r["t_dau_s"]), r["id_chang"]))
    duong_moi = nap_duong_moi(); q12 = nap_q1_q2()
    print(f"Cửa sổ {CS['utc']}: {len(chon)} chặng, trong đó trục {sum(1 for r in chon if r['phan_loai'] != 'NEN')}")
    for d in list(q12.values()) + list(duong_moi.values()):
        print(f"  {d.ma}: {len(d.ten)} điểm, {d.s[-1]:.0f} NM, {d.ten[0]} -> {d.ten[-1]}")

    cot = {"B0": [], "B0p": [], "S1": []}
    bang = []; ly_do_bo = Counter()
    for r in chon:
        tr = track(r["id_chang"])
        goc = {**tr, "pha": np.zeros(len(tr["t"]), np.int8)}
        cot["B0"].append((r["id_chang"], goc))
        if r["phan_loai"] == "NEN":
            cot["B0p"].append((r["id_chang"], goc)); cot["S1"].append((r["id_chang"], goc))
            continue
        huong = r["huong_duong_dai"]; rfl = int(r["rfl"])
        ma_cu = "Q1" if huong == "B->N" else "Q2"
        ma_s1, quy_tac, cxn = gan_duong_s1(huong, r["adep"], r["ades"])
        fl_s1 = muc_bay_theo_khung(rfl, PB[ma_s1]["khung_muc_bay"])
        fl_b0p = muc_bay_theo_khung(rfl, "chan" if ma_cu == "Q1" else "le")
        i0, i1 = mut_trong_hanh_lang(tr, q12[ma_cu], r["adep"], r["ades"])
        qb, mb = tong_hop(tr, q12[ma_cu], fl_b0p, r["ades"], i0, i1)
        qs, ms = tong_hop(tr, duong_moi[ma_s1], fl_s1, r["ades"], i0, i1)
        dong = {"id_chang": r["id_chang"], "callsign": r["callsign"], "loai_tau_bay": r["loai_tau_bay"], "adep": r["adep"], "ades": r["ades"],
                "huong": huong, "rfl": rfl, "duong_hien_huu": ma_cu, "duong_S1": ma_s1, "quy_tac_S1": quy_tac,
                "can_xac_nhan_quy_tac": cxn, "fl_B0p": fl_b0p, "fl_S1": fl_s1, "ha_muc_S1": fl_s1 < round(rfl / 10) * 10}
        if qb is None or qs is None:
            dong["trang_thai"] = f"GIU_THAT:{mb if qb is None else ms}"
            ly_do_bo[dong["trang_thai"]] += 1
            cot["B0p"].append((r["id_chang"], goc)); cot["S1"].append((r["id_chang"], goc))
        else:
            dong["trang_thai"] = "OK"
            dong.update({f"B0p_{k}": v for k, v in mb.items()})
            dong.update({f"S1_{k}": v for k, v in ms.items()})
            cot["B0p"].append((r["id_chang"], qb)); cot["S1"].append((r["id_chang"], qs))
        bang.append(dong)

    # ghi npz từng cột
    for ten, ds in cot.items():
        lens = np.array([len(q["t"]) for _, q in ds]); offs = np.concatenate([[0], np.cumsum(lens)])
        np.savez_compressed(KB_DIR / f"{ten}.npz", offset=offs, id_chang=np.array([i for i, _ in ds]),
                            t=np.concatenate([q["t"] for _, q in ds]), lat=np.concatenate([q["lat"] for _, q in ds]),
                            lon=np.concatenate([q["lon"] for _, q in ds]), fl=np.concatenate([q["fl"] for _, q in ds]).astype(np.float32),
                            gs_kt=np.concatenate([q["gs"] for _, q in ds]).astype(np.float32), pha=np.concatenate([q["pha"] for _, q in ds]).astype(np.int8))
    cols = sorted({k for d in bang for k in d}, key=lambda k: (k.startswith("B0p_"), k.startswith("S1_"), k))
    with open(KB_DIR / "chuyen_truc.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(bang)
    ok = [d for d in bang if d["trang_thai"] == "OK"]
    tom_tat = {
        "cua_so": CS, "so_chang": len(chon), "so_chang_nen": sum(1 for r in chon if r["phan_loai"] == "NEN"),
        "so_chang_truc": len(bang), "so_tong_hop_ok": len(ok), "giu_that": dict(ly_do_bo),
        "phan_bo_S1": dict(Counter(d["duong_S1"] for d in ok)),
        "phan_bo_S1_theo_quy_tac": dict(Counter(f"{d['duong_S1']}|{d['quy_tac_S1']}" for d in ok)),
        "so_quy_tac_can_xac_nhan": sum(1 for d in ok if d["can_xac_nhan_quy_tac"]),
        "so_ha_muc_S1": sum(1 for d in ok if d["ha_muc_S1"]),
        "neo_hat_canh": dict(Counter(d["S1_neo_hat_canh"].split(":")[0] for d in ok)),
        "truc_tiep_khong_vao_duong_S1": sum(1 for d in ok if d["S1_truc_tiep_khong_vao_duong"]),
        "chenh_quang_duong_toan_tuyen_nm": {
            "B0p_tru_B0_trung_binh": round(float(np.mean([d["B0p_quang_toan_tuyen_moi_nm"] - d["B0p_quang_toan_tuyen_that_nm"] for d in ok])), 1),
            "S1_tru_B0_trung_binh": round(float(np.mean([d["S1_quang_toan_tuyen_moi_nm"] - d["S1_quang_toan_tuyen_that_nm"] for d in ok])), 1),
        },
        "chenh_thoi_gian_den_s_trung_binh": {"B0p": round(float(np.mean([d["B0p_chenh_thoi_gian_den_s"] for d in ok])), 1),
                                              "S1": round(float(np.mean([d["S1_chenh_thoi_gian_den_s"] for d in ok])), 1)},
        "md5_dau_vao": {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in (OUT / "chang_bay_20260605.csv", HERE / "rules.json")},
        "ma_pha": PHA,
    }
    json.dump(tom_tat, open(KB_DIR / "plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in tom_tat.items() if k not in ("cua_so", "md5_dau_vao", "ma_pha")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
