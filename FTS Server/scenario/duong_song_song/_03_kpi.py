"""
Bước 3 -- Tính KPI an toàn / năng lực-tải / hiệu quả cho ba cột B0, B0', S1 (cửa sổ cao điểm).

Đầu vào : out/kich_ban_0630_0830Z/{B0,B0p,S1}.npz + chuyen_truc.csv (Bước 2), rules.json,
          polygon phân khu (vatm_acc_fir_sectors.geojson, vietnam_acc_sector_boundaries.geojson),
          biên giới data/bien_gioi_natural_earth_10m.geojson, bảng BADA PTF trong engine.
Thư viện: WebATM/server/trajectory_kpi (dùng chung cho API).
Đầu ra  : out/kich_ban_0630_0830Z/kpi/  kpi_tong_hop.json, xung_dot_<cot>.csv, tiem_can_<cot>.csv,
          phan_khu.csv, mat_do_doan.csv, hieu_qua_chuyen.csv, _03_log.txt
Mọi KPI tính lại từ quỹ đạo (không đọc số liệu quãng đường/thời gian trong chuyen_truc.csv,
chỉ lấy ở đó: gán đường, loại tàu bay, ADEP/ADES, RFL). Không có phần tử ngẫu nhiên.
Chạy:  python _03_kpi.py
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT))
from WebATM.server.trajectory_kpi import (BadaPTF, BienGioi, chieu_dai_nm, hfe_chuyen, lay_mau_cot,  # noqa: E402
                                          nap_phan_khu, phat_hien_xung_dot, thong_ke_phan_khu, tom_tat_xung_dot)
from WebATM.server.trajectory_kpi.lay_mau import NM_KM, xy_km  # noqa: E402


def _nap(ten):
    spec = importlib.util.spec_from_file_location(ten, HERE / f"{ten}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


G2 = _nap("_02_sinh_quy_dao")   # Duong, nap_duong_moi, nap_q1_q2 (không chạy main)
G1 = _nap("_01_tien_xu_ly_adsb")  # nap_san_bay
RULES = G2.RULES; CS = RULES["cua_so_cao_diem"]; NG = RULES["nguong_kpi"]
KB = G2.KB_DIR; KPI_DIR = KB / "kpi"
COT = ["B0", "B0p", "S1"]
PHA = G2.PHA
BUOC = 10.0
GIO_CAO_DIEM = (111600.0, 115200.0)  # 07:00-08:00Z, cửa sổ 60 phút đông nhất theo _01
CAP_SO_SANH = [("VVNB", "VVTS"), ("VVNB", "VVDN"), ("VVDN", "VVTS")]
LOG = []


def log(s=""):
    print(s); LOG.append(s)


def md5(p: Path):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def nap_cot(ten):
    with np.load(KB / f"{ten}.npz", allow_pickle=False) as zz:
        return {k: zz[k] for k in zz.files}


def chang(z, k):
    a, b = z["offset"][k], z["offset"][k + 1]
    return {kk: z[kk][a:b] for kk in ("t", "lat", "lon", "fl", "gs_kt", "pha")}


# ----------------------------------------------------------------------------- an toàn
def tiem_can_cap_doi(m, nhom_theo_duong, cap, d_nm, chi_pha):
    """Sự kiện khoảng cách ngang < d_nm giữa chuyến trên đường A và chuyến trên đường B (bất kể mực bay),
    và riêng những sự kiện có thêm chênh cao < 1000 ft."""
    kq = {}
    for a, b in cap:
        fa = {m["ids"].index(i) for i in nhom_theo_duong.get(a, []) if i in m["ids"]}
        fb = {m["ids"].index(i) for i in nhom_theo_duong.get(b, []) if i in m["ids"]}
        if not fa or not fb:
            kq[f"{a}-{b}"] = {"so_su_kien_ngang": 0, "so_su_kien_ngang_va_cao": 0, "su_kien": []}
            continue
        ev = phat_hien_xung_dot(m, d_nm=d_nm, dz_fl=9999, fl_toi_thieu=NG["fl_loc_duong_dai"], nhom_a=fa, nhom_b=fb, chi_pha=chi_pha)
        kq[f"{a}-{b}"] = {"so_su_kien_ngang": len(ev), "so_su_kien_ngang_va_cao": sum(1 for e in ev if e["dz_tai_min_ft"] < NG["xung_dot_cao_ft"]),
                          "d_min_nm": min((e["d_min_nm"] for e in ev), default=None), "su_kien": ev}
    return kq


def khoang_cach_bien_gioi(bg: BienGioi, duong: dict, cots: dict, truc_ids: set):
    kq = {"duong_danh_nghia_km": {}, "quy_dao_thuc_te_km": {}, "nguon": bg.nguon, "nguong_km": NG["bien_gioi_toi_thieu_km"]}
    for ma, d in duong.items():
        dist, (lo, la) = bg.khoang_cach_duong_km(d.lon, d.lat)
        kq["duong_danh_nghia_km"][ma] = {"min_km": round(dist, 2), "tai": [round(la, 4), round(lo, 4)], "dat_nguong": bool(dist >= NG["bien_gioi_toi_thieu_km"])}
    for ten, z in cots.items():
        ids = list(z["id_chang"]); best = (1e9, None, None)
        for k, i in enumerate(ids):
            if str(i) not in truc_ids:
                continue
            c = chang(z, k)
            sel = c["fl"] >= NG["fl_loc_duong_dai"]
            if ten != "B0":
                sel &= c["pha"] == PHA["ENROUTE_NEW"]
            if not sel.any():
                continue
            dd = bg.khoang_cach_km(c["lon"][sel], c["lat"][sel])
            j = int(np.argmin(dd))
            if dd[j] < best[0]:
                best = (float(dd[j]), str(i), (round(float(c["lat"][sel][j]), 4), round(float(c["lon"][sel][j]), 4)))
        kq["quy_dao_thuc_te_km"][ten] = {"min_km": round(best[0], 2), "chuyen": best[1], "tai": best[2]}
    return kq


# ----------------------------------------------------------------------------- năng lực
def mat_do_doan(z, duong: dict, gan: dict, ten_cot: str):
    """Với mỗi đường và từng đoạn (giữa hai điểm liên tiếp): số chuyến đi qua trong cửa sổ và trong giờ cao điểm,
    số chuyến đồng thời tối đa trên cả đường. Chuyến 'trên đường' = chuyến trục được gán đường đó; đoạn đi qua suy
    từ hình chiếu các mẫu pha ENROUTE_NEW (B0: mẫu FL>=200 cách đường <10 NM)."""
    ids = list(z["id_chang"]); rows = []; tom_tat = {}
    w0, w1 = CS["t_bat_dau_s"], CS["t_ket_thuc_s"]
    for ma, d in duong.items():
        chuyen = [i for i, g in gan.items() if g == ma]
        n_doan = len(d.s) - 1
        dem_cs = np.zeros(n_doan, int); dem_gcd = np.zeros(n_doan, int)
        vao_ra = []
        for i in chuyen:
            if i not in ids:
                continue
            c = chang(z, ids.index(i))
            sel = c["fl"] >= NG["fl_loc_duong_dai"]
            if ten_cot != "B0":
                sel &= c["pha"] == PHA["ENROUTE_NEW"]
            if not sel.any():
                continue
            x, y = xy_km(c["lon"][sel], c["lat"][sel]); t = c["t"][sel]
            s_list, d_list = zip(*[d.chieu(px, py) for px, py in zip(x[::3], y[::3])])
            s_arr, d_arr = np.array(s_list), np.array(d_list)
            ok = d_arr < 10.0
            if not ok.any():
                continue
            s_min, s_max = s_arr[ok].min(), s_arr[ok].max(); t_in, t_out = t[::3][ok].min(), t[::3][ok].max()
            if t_out < w0 or t_in > w1:
                continue
            vao_ra.append((max(t_in, w0), min(t_out, w1)))
            for k in range(n_doan):
                if s_max > d.s[k] and s_min < d.s[k + 1]:
                    dem_cs[k] += 1
                    if GIO_CAO_DIEM[0] <= t_in <= GIO_CAO_DIEM[1] or GIO_CAO_DIEM[0] <= t_out <= GIO_CAO_DIEM[1] or (t_in < GIO_CAO_DIEM[0] and t_out > GIO_CAO_DIEM[1]):
                        dem_gcd[k] += 1
        # đồng thời tối đa trên đường
        ev = sorted([(a, 1) for a, _ in vao_ra] + [(b, -1) for _, b in vao_ra], key=lambda e: (e[0], e[1]))
        cur = mx = 0
        for _, dv in ev:
            cur += dv; mx = max(mx, cur)
        for k in range(n_doan):
            rows.append({"cot": ten_cot, "duong": ma, "doan": f"{d.ten[k]}-{d.ten[k + 1]}", "dai_nm": round(float(d.s[k + 1] - d.s[k]), 1),
                         "so_chuyen_cua_so_2h": int(dem_cs[k]), "so_chuyen_gio_cao_diem": int(dem_gcd[k])})
        tom_tat[ma] = {"so_chuyen_cua_so_2h": len(vao_ra), "so_chuyen_gio_cao_diem": int(dem_gcd.max()) if n_doan else 0,
                       "doan_dong_nhat_2h": int(dem_cs.max()) if n_doan else 0, "dong_thoi_toi_da": mx,
                       "gio_bay_tren_duong": round(sum(b - a for a, b in vao_ra) / 3600, 2)}
    return rows, tom_tat


# ----------------------------------------------------------------------------- hiệu quả
def nhien_lieu_chang(c, loai, bada: BadaPTF):
    kg = bada.kg_phut(loai, c["fl"].astype(float), BadaPTF.toc_do_dung(c["t"].astype(float), c["fl"]))
    if kg is None:
        return None
    dt = np.diff(c["t"]) / 60.0
    return float(np.sum(0.5 * (kg[1:] + kg[:-1]) * dt))


def hieu_qua(cots: dict, truc: list[dict], san_bay: dict, bada: BadaPTF):
    rows = []
    ids_pos = {ten: {str(i): k for k, i in enumerate(z["id_chang"])} for ten, z in cots.items()}
    for r in truc:
        i = r["id_chang"]; row = {"id_chang": i, "callsign": r["callsign"], "adep": r["adep"], "ades": r["ades"], "loai_tau_bay": r["loai_tau_bay"],
                                  "duong_B0": r["duong_hien_huu"], "duong_S1": r["duong_S1"]}
        gc = None
        if r["adep"] in san_bay and r["ades"] in san_bay:
            gc = (san_bay[r["adep"]][0], san_bay[r["adep"]][1], san_bay[r["ades"]][0], san_bay[r["ades"]][1])
        for ten, z in cots.items():
            if i not in ids_pos[ten]:
                continue
            c = chang(z, ids_pos[ten][i])
            row[f"{ten}_thoi_gian_s"] = round(float(c["t"][-1] - c["t"][0]), 1)
            row[f"{ten}_quang_duong_nm"] = round(chieu_dai_nm(c["lon"], c["lat"]), 1)
            sel = c["fl"] >= NG["fl_loc_duong_dai"]
            row[f"{ten}_quang_duong_FL200_nm"] = round(chieu_dai_nm(c["lon"][sel], c["lat"][sel]), 1) if sel.sum() > 1 else 0.0
            row[f"{ten}_thoi_gian_FL200_s"] = round(float(c["t"][sel][-1] - c["t"][sel][0]), 1) if sel.sum() > 1 else 0.0
            if gc:
                h = hfe_chuyen(c["lon"], c["lat"], *gc); row[f"{ten}_hfe_pct"] = h["hfe_pct"]; row["vong_tron_lon_nm"] = h["vong_tron_lon_nm"]
            nl = nhien_lieu_chang(c, r["loai_tau_bay"], bada)
            row[f"{ten}_nhien_lieu_kg"] = round(nl, 1) if nl is not None else None
        rows.append(row)
    return rows


def tom_tat_hieu_qua(rows):
    def delta(k, a, b):
        v = [r[f"{a}_{k}"] - r[f"{b}_{k}"] for r in rows if r.get(f"{a}_{k}") is not None and r.get(f"{b}_{k}") is not None]
        return {"n": len(v), "trung_binh": round(float(np.mean(v)), 2), "trung_vi": round(float(np.median(v)), 2), "tong": round(float(np.sum(v)), 1)} if v else None
    kq = {"tat_ca_chuyen_truc": {}}
    for k in ("thoi_gian_s", "quang_duong_nm", "quang_duong_FL200_nm", "thoi_gian_FL200_s", "nhien_lieu_kg", "hfe_pct"):
        kq["tat_ca_chuyen_truc"][k] = {"S1_tru_B0": delta(k, "S1", "B0"), "B0p_tru_B0": delta(k, "B0p", "B0"), "S1_tru_B0p": delta(k, "S1", "B0p")}
    kq["tat_ca_chuyen_truc"]["co2_kg"] = {kk: ({"n": v["n"], "trung_binh": round(v["trung_binh"] * NG["he_so_co2_kg_tren_kg_nhien_lieu"], 1), "tong": round(v["tong"] * NG["he_so_co2_kg_tren_kg_nhien_lieu"], 1)} if v else None)
                                          for kk, v in kq["tat_ca_chuyen_truc"]["nhien_lieu_kg"].items()}
    kq["theo_cap_san_bay"] = {}
    for a, b in CAP_SO_SANH:
        for dep, arr in ((a, b), (b, a)):
            sub = [r for r in rows if r["adep"] == dep and r["ades"] == arr]
            if not sub:
                continue
            kq["theo_cap_san_bay"][f"{dep}-{arr}"] = {"n": len(sub)}
            for k in ("thoi_gian_s", "quang_duong_nm", "nhien_lieu_kg"):
                for lab, (x, y) in (("S1_tru_B0", ("S1", "B0")), ("B0p_tru_B0", ("B0p", "B0")), ("S1_tru_B0p", ("S1", "B0p"))):
                    v = [r[f"{x}_{k}"] - r[f"{y}_{k}"] for r in sub if r.get(f"{x}_{k}") is not None and r.get(f"{y}_{k}") is not None]
                    kq["theo_cap_san_bay"][f"{dep}-{arr}"][f"{k}_{lab}"] = round(float(np.mean(v)), 1) if v else None
            for ten in COT:
                v = [r[f"{ten}_hfe_pct"] for r in sub if r.get(f"{ten}_hfe_pct") is not None]
                kq["theo_cap_san_bay"][f"{dep}-{arr}"][f"hfe_pct_{ten}"] = round(float(np.mean(v)), 2) if v else None
    return kq


# ----------------------------------------------------------------------------- main
def main():
    KPI_DIR.mkdir(parents=True, exist_ok=True)
    w0, w1 = CS["t_bat_dau_s"], CS["t_ket_thuc_s"]
    truc = list(csv.DictReader(open(KB / "chuyen_truc.csv", encoding="utf-8")))
    truc_ids = {r["id_chang"] for r in truc}
    cots = {ten: nap_cot(ten) for ten in COT}
    duong_moi = G2.nap_duong_moi(); q12 = G2.nap_q1_q2()
    san_bay = G1.nap_san_bay()
    bada = BadaPTF(ROOT / "FTS Server/bluesky/data/performance/bada")
    bg = BienGioi(HERE / "data/bien_gioi_natural_earth_10m.geojson")
    phan_khu = nap_phan_khu(ROOT)
    log(f"Cửa sổ {CS['utc']}; {len(truc)} chuyến trục; cột: {COT}; bước lấy mẫu {BUOC:.0f} s")

    gan = {"B0": {r["id_chang"]: r["duong_hien_huu"] for r in truc}, "B0p": {r["id_chang"]: r["duong_hien_huu"] for r in truc},
           "S1": {r["id_chang"]: r["duong_S1"] for r in truc}}
    KQ = {"cua_so": CS, "buoc_lay_mau_s": BUOC, "gio_cao_diem_s": GIO_CAO_DIEM, "nguong": NG, "an_toan": {}, "nang_luc_tai": {}, "hieu_qua": {}, "ghi_chu": []}

    # ---------------- an toàn
    mau = {}
    pk_rows = []
    for ten in COT:
        m = lay_mau_cot(cots[ten], w0, w1, BUOC); mau[ten] = m
        fid_truc = {k for k, i in enumerate(m["ids"]) if i in truc_ids}
        ev = phat_hien_xung_dot(m, NG["xung_dot_ngang_nm"], NG["xung_dot_cao_ft"] / 100.0, fl_toi_thieu=10.0)
        ev_tho = phat_hien_xung_dot(m, NG["xung_dot_ngang_nm"], NG["xung_dot_cao_ft"] / 100.0, fl_toi_thieu=10.0, fl_key="fl_tho")
        ev_truc = [e for e in ev if e["id_a"] in truc_ids or e["id_b"] in truc_ids]
        ev_truc_truc = [e for e in ev if e["id_a"] in truc_ids and e["id_b"] in truc_ids]
        with open(KPI_DIR / f"xung_dot_{ten}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(ev[0].keys()) if ev else ["id_a"]); w.writeheader(); w.writerows(ev)
        # tiệm cận cặp ngược chiều
        nhom = defaultdict(list)
        for i, d in gan[ten].items():
            nhom[d].append(i)
        cap = NG["cap_nguoc_chieu"] if ten == "S1" else [["Q1", "Q2"]]
        tc = tiem_can_cap_doi(m, nhom, cap, NG["tiem_can_cap_nguoc_chieu_nm"], None if ten == "B0" else PHA["ENROUTE_NEW"])
        with open(KPI_DIR / f"tiem_can_{ten}.csv", "w", newline="", encoding="utf-8") as f:
            allev = [dict(cap=k, **e) for k, v in tc.items() for e in v["su_kien"]]
            w = csv.DictWriter(f, fieldnames=list(allev[0].keys()) if allev else ["cap"]); w.writeheader(); w.writerows(allev)
        KQ["an_toan"][ten] = {
            "so_mau": int(len(m["fid"])), "so_chuyen_co_mat": len(set(m["fid"].tolist())),
            "xung_dot_5nm_1000ft": tom_tat_xung_dot(ev),
            "xung_dot_5nm_1000ft_fl_tho_khong_lam_tron": tom_tat_xung_dot(ev_tho),
            "xung_dot_lien_quan_chuyen_truc": tom_tat_xung_dot(ev_truc),
            "xung_dot_truc_voi_truc": tom_tat_xung_dot(ev_truc_truc),
            "tiem_can_cap_nguoc_chieu_7nm": {k: {kk: vv for kk, vv in v.items() if kk != "su_kien"} for k, v in tc.items()},
        }
        log(f"[{ten}] mẫu {len(m['fid'])}, xung đột 5NM/1000ft: {len(ev)} [FL thô: {len(ev_tho)}] (liên quan trục {len(ev_truc)}, trục-trục {len(ev_truc_truc)}, "
            f"cả hai ≥FL200 {KQ['an_toan'][ten]['xung_dot_5nm_1000ft']['duong_dai_FL200']['so_su_kien']}); tiệm cận 7NM: "
            + ", ".join(f"{k}={v['so_su_kien_ngang']}" for k, v in tc.items()))
        # ---------------- năng lực / tải
        pk = thong_ke_phan_khu(m, phan_khu, ev)
        KQ["nang_luc_tai"].setdefault("phan_khu", {})[ten] = pk
        for k, v in pk.items():
            if k.startswith("_"):
                continue
            pk_rows.append(dict(cot=ten, phan_khu=k, **v))
        duong_cot = duong_moi if ten == "S1" else q12
        rows_md, tt_md = mat_do_doan(cots[ten], duong_cot, gan[ten], ten)
        KQ["nang_luc_tai"].setdefault("mat_do_duong", {})[ten] = tt_md
        KQ["nang_luc_tai"].setdefault("_rows_md", []).extend(rows_md)
        # độ phức tạp đường dài
        sel = m["fl"] >= NG["fl_loc_duong_dai"]
        KQ["nang_luc_tai"].setdefault("do_phuc_tap_FL200", {})[ten] = {
            "ty_le_mau_doi_cao_pct": round(float((np.abs(m["vs"][sel]) > 300).mean() * 100), 1),
            "ty_le_mau_lay_do_cao_pct": round(float((m["vs"][sel] > 300).mean() * 100), 1),
            "ty_le_mau_giam_do_cao_pct": round(float((m["vs"][sel] < -300).mean() * 100), 1),
            "piac_FL200_toan_vung": int(np.bincount(m["step"][sel], minlength=m["n_step"]).max()),
        }
        log(f"[{ten}] đường: " + "; ".join(f"{k}: {v['so_chuyen_cua_so_2h']} ch/2h, đồng thời {v['dong_thoi_toi_da']}" for k, v in tt_md.items())
            + f" | phân khu PIAC: " + ", ".join(f"{k}={v['piac']}" for k, v in pk.items() if not k.startswith("_")))
    KQ["nang_luc_tai"]["cong_thuc_tai"] = KQ["nang_luc_tai"]["phan_khu"]["B0"].pop("_cong_thuc_tai")
    # tỷ số so với B0 cho các chỉ số tải/tần suất theo phân khu
    PKB = KQ["nang_luc_tai"]["phan_khu"]
    KQ["nang_luc_tai"]["phan_khu_ty_so_so_voi_B0"] = {
        ten: {pk: {k: (round(PKB[ten][pk][k] / PKB["B0"][pk][k], 3) if PKB["B0"][pk][k] else None)
                   for k in ("piac", "luot_vao", "phut_tau_bay", "so_lan_bat_dau_doi_cao", "tai_giay_nhiem_vu_max_15phut", "tai_giay_nhiem_vu_trung_binh_15phut")}
              for pk in PKB["B0"] if not pk.startswith("_")} for ten in ("B0p", "S1")}
    for ten in ("B0p", "S1"):
        KQ["nang_luc_tai"]["phan_khu"][ten].pop("_cong_thuc_tai", None)
    with open(KPI_DIR / "phan_khu.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(pk_rows[0].keys())); w.writeheader(); w.writerows(pk_rows)
    rows_md = KQ["nang_luc_tai"].pop("_rows_md")
    with open(KPI_DIR / "mat_do_doan.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_md[0].keys())); w.writeheader(); w.writerows(rows_md)

    # biên giới
    KQ["an_toan"]["bien_gioi_lao_campuchia"] = khoang_cach_bien_gioi(bg, {**duong_moi, **q12}, cots, truc_ids)
    log("Biên giới (km): " + ", ".join(f"{k}={v['min_km']}" for k, v in KQ["an_toan"]["bien_gioi_lao_campuchia"]["duong_danh_nghia_km"].items()))

    # ---------------- hiệu quả
    rows_hq = hieu_qua(cots, truc, san_bay, bada)
    with open(KPI_DIR / "hieu_qua_chuyen.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for r in rows_hq for k in r}, key=lambda k: (k.split("_")[0] not in COT, k))
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows_hq)
    KQ["hieu_qua"] = tom_tat_hieu_qua(rows_hq)
    KQ["hieu_qua"]["loai_tau_bay_khong_co_bang_bada"] = sorted(bada.khong_co)
    KQ["hieu_qua"]["so_chuyen_co_nhien_lieu"] = sum(1 for r in rows_hq if r.get("S1_nhien_lieu_kg") is not None)
    KQ["hieu_qua"]["so_chuyen_co_hfe"] = sum(1 for r in rows_hq if r.get("S1_hfe_pct") is not None)
    hq = KQ["hieu_qua"]["tat_ca_chuyen_truc"]
    log(f"Hiệu quả (S1−B0, trung bình/chuyến): thời gian {hq['thoi_gian_s']['S1_tru_B0']['trung_binh']} s, quãng {hq['quang_duong_nm']['S1_tru_B0']['trung_binh']} NM, "
        f"nhiên liệu {hq['nhien_lieu_kg']['S1_tru_B0']['trung_binh'] if hq['nhien_lieu_kg']['S1_tru_B0'] else None} kg (n={KQ['hieu_qua']['so_chuyen_co_nhien_lieu']}); "
        f"B0'−B0: thời gian {hq['thoi_gian_s']['B0p_tru_B0']['trung_binh']} s, quãng {hq['quang_duong_nm']['B0p_tru_B0']['trung_binh']} NM")
    for k, v in KQ["hieu_qua"]["theo_cap_san_bay"].items():
        log(f"  {k}: n={v['n']} Δt S1−B0 {v['thoi_gian_s_S1_tru_B0']} s, B0'−B0 {v['thoi_gian_s_B0p_tru_B0']} s; Δnhiên liệu S1−B0 {v['nhien_lieu_kg_S1_tru_B0']} kg; HFE B0/B0'/S1 {v['hfe_pct_B0']}/{v['hfe_pct_B0p']}/{v['hfe_pct_S1']}")

    KQ["ghi_chu"] = [
        "Xung đột = cặp mẫu cùng mốc 10 s có khoảng cách ngang < 5 NM và chênh cao < 1000 ft, trên FL010; các mốc liền nhau gộp thành một sự kiện. "
        "FL của mẫu bay bằng (|Vz| <= 300 ft/min) được làm tròn về mực bay gần nhất trước khi so sánh, vì ADS-B báo hai tàu ở FL330/FL340 chênh 900-990 ft; "
        "số đếm trên FL thô (không làm tròn) ghi kèm ở xung_dot_5nm_1000ft_fl_tho_khong_lam_tron. "
        "Là 'xung đột tiềm ẩn' trên quỹ đạo không có can thiệp KSVKL, không phải vi phạm phân cách thực tế; so sánh tương đối giữa ba cột là ý nghĩa chính.",
        "B0 chứa quỹ đạo thật đã được KSVKL điều hành (đã tách), nên số xung đột B0 không so sánh công bằng với B0'/S1 (quỹ đạo giả lập không điều hành); cột đối chứng đúng là B0'.",
        "Tiệm cận 7 NM: chỉ xét mẫu pha ENROUTE_NEW của hai chuyến trên hai đường ngược chiều kề nhau, bất kể mực bay (cột B0: cặp Q1-Q2, mọi mẫu ≥FL200).",
        "Phân khu HAN PK1-4: polygon KMZ VATM, mọi mực bay. Phân khu HCM: polygon đơn giản hoá từ ENR 2.1 kèm dải mực bay (vietnam_acc_sector_boundaries.geojson).",
        "Nhiên liệu: bảng BADA 3 PTF nội suy theo FL, chế độ bay bằng/lấy/giảm độ cao theo tốc độ đứng ±300 ft/min, khối lượng danh định; chỉ tính cho chuyến trục có loại tàu bay có bảng.",
        "Biên giới: Natural Earth 1:10m (độ chính xác ~1-2 km), không phải đường biên pháp lý.",
    ]
    KQ["md5_dau_vao"] = {f"{ten}.npz": md5(KB / f"{ten}.npz") for ten in COT} | {"chuyen_truc.csv": md5(KB / "chuyen_truc.csv"), "rules.json": md5(HERE / "rules.json")}
    json.dump(KQ, open(KPI_DIR / "kpi_tong_hop.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    open(KPI_DIR / "_03_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
    log(f"Đã ghi {KPI_DIR}")


if __name__ == "__main__":
    main()
