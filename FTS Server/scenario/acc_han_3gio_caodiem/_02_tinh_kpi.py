"""
Buoc 2 -- Tinh KPI cho 3 khung gio dong nhat, so sanh TRUOC va SAU khi tach.

TRUOC  : 4 phan khu toan chieu cao (hien trang)
SAU    : 8 phan khu -- moi phan khu them mot gioi han dung.
         PK1/PK3/PK4 tach co dinh tai FL285 (de cuong muc 4.2.2).
         PK2 tach tai FL285 (PA1) / FL245 (PA2) / FL265 (PA3).

PHAN BIET BA DAI LUONG DE BI LAN (da tung mac loi o dot ACC HCM):
  - thong luong theo gio : so tau bay DI QUA phan khu trong mot gio
  - dong thoi dinh       : so tau bay CO MAT tai cung mot thoi diem  <-- rang buoc that cua kip truc
  - dong thoi trung binh : tich phan theo thoi gian / do dai cua so
Nang luc cong bo 60/52/52/60 theo QD 2811 la THONG LUONG, khong phai so dong
thoi -- bao cao phai neu ca hai, khong duoc so sanh cheo.

Chay:
    python scenario/acc_han_3gio_caodiem/_02_tinh_kpi.py
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACKS = HERE / "han_tracks_20261125.csv"
PHANBO = HERE / "phan_bo_theo_gio.json"
RULES = json.loads((HERE / "kpi_rules.json").read_text(encoding="utf-8"))
OUT = HERE / "kqua_kpi.json"

A = RULES["nhom_A"]
B = RULES["nhom_B_do_duoc_tu_giam_sat"]
PA_SPLIT = RULES["phuong_an"]["sau_tach"]["muc_phan_tang_PK2_theo_phuong_an"]
FL_134 = RULES["phuong_an"]["sau_tach"]["muc_phan_tang_PK1_PK3_PK4"]
NANG_LUC = RULES["phuong_an"]["hien_trang"]["nang_luc_cong_bo_chuyen_gio"]

LOC_CHAM_MEP_S = A["A2_thoi_gian_trong_tang"]["loc_cham_mep_giay"]
TB_MIN_S = A["A2_thoi_gian_trong_tang"]["nguong_trung_binh_giay"]
PCT_3P_MAX = A["A2_thoi_gian_trong_tang"]["nguong_ty_le_duoi_3_phut"]
NGUONG_A1 = A["A1_can_bang_2L_2U"]["nguong_ty_le_max_min"]
NGUONG_B8 = B["B8_can_bang_giua_8_phan_khu"]["nguong_ty_le_max_min"]
DAI_BANG_FT = A["A4_bay_bang_tam"]["dai_bang_ft"]
BANG_MIN_S = A["A4_bay_bang_tam"]["thoi_gian_toi_thieu_giay"]
VS_BANG_FPM = A["A4_bay_bang_tam"]["nguong_toc_do_doi_cao_fpm"]
B15_TREN_S = B["B15_thoi_gian_qua_canh_toi_thieu"]["nguong_tang_tren_giay"]
B15_DUOI_S = B["B15_thoi_gian_qua_canh_toi_thieu"]["nguong_tang_duoi_giay"]

TACH_GAP_S = 1200.0   # cung ho hieu, cach nhau > 20 phut -> coi la chuyen khac
MIN_DT_S = 1.0        # chan ban tin trung dau thoi gian (da dinh o dot truoc)
BIEN_S = 600.0        # dem 10 phut moi dau khung gio de bat tron luot vao/ra


def doc_gio_cao_diem(n=3):
    """Chon n gio dong nhat trong cua so 24 gio lien tuc.

    LOAI BO GIO KHONG DAY DU TRUOC: tep bat dau 08:16:32 va ket thuc 12:33:41
    nen khung gio dau va khung gio cuoi chi phu mot phan. Neu de chung, mot gio
    44 phut se bi so sanh ngang voi mot gio 60 phut -- sai lech co he thong.
    """
    bang = json.loads(PHANBO.read_text(encoding="utf-8"))
    bang.sort(key=lambda b: b["gio_epoch"])
    day_du = bang[1:-1]          # bo khung dau va khung cuoi (khong tron gio)
    bi_loai = [bang[0]["gio_utc"], bang[-1]["gio_utc"]]

    best, best_tong = None, -1
    for b0 in day_du:
        t0 = b0["gio_epoch"]
        trong = [b for b in day_du if t0 <= b["gio_epoch"] < t0 + 24 * 3600]
        if len(trong) < 24:      # chi xet cua so DU 24 gio
            continue
        tong = sum(x["so_tau_bay"] for x in trong)
        if tong > best_tong:
            best, best_tong = trong, tong
    if best is None:             # khong du 24 gio day du -> dung toan bo gio day du
        best = day_du
    top = sorted(best, key=lambda b: b["so_tau_bay"], reverse=True)[:n]
    top.sort(key=lambda b: b["gio_epoch"])
    return best, top, bi_loai


def danh_tinh(row):
    """Khoa dinh danh tau bay.

    PHAI dung dia chi ICAO (Mode S) chu KHONG phai ho hieu: trong tep nay co
    301 ho hieu ung voi NHIEU dia chi ICAO khac nhau. Vi du KYE4955 o khung
    09:00 la HAI tau bay that su -- AC7E18 o PK1 (22,3 N) va 888217 o PK4
    (14,9 N), cach nhau 800 km, bay cung luc. Neu gom theo ho hieu thi mot
    "chuyen bay" se nhay qua lai giua hai phan khu, sinh ra 519 luot vao gia.
    98,9% ban ghi co dia chi ICAO; so con lai dung ho hieu + so hieu track.
    """
    return row["icao24"] or f'{row["callsign"]}#{row["track_number"]}'


def nap_track(cac_gio):
    """Nap diem cua cac khung gio quan tam (co bien), nhom theo tau bay.

    LAY MAU VE 1 Hz: nguon Cat062 gui nhieu ban tin cho cung mot tau trong
    cung mot giay (trung vi khoang cach giua hai ban tin lien tiep = 0,0 s;
    50% cap co dt < 1 s). Neu de nguyen, moi phep do dua tren toc do doi cao
    deu hong -- da do: chi tieu A4 ra 0 o MOI phuong an vi bo loc dt lam dut
    doan bay bang truoc khi no kip dai 60 s.
    """
    khoang = [(g["gio_epoch"] - BIEN_S, g["gio_epoch"] + 3600 + BIEN_S) for g in cac_gio]
    lo, hi = min(k[0] for k in khoang), max(k[1] for k in khoang)
    tho = defaultdict(list)
    giay_cuoi = {}
    n_trung = 0
    with open(TRACKS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t = datetime.fromisoformat(row["received_at_utc"]).timestamp()
            if not (lo <= t <= hi):
                continue
            if not any(a <= t <= b for a, b in khoang):
                continue
            k = danh_tinh(row)
            giay = int(t)
            if giay_cuoi.get(k) == giay:      # da co mau trong giay nay
                n_trung += 1
                continue
            giay_cuoi[k] = giay
            try:
                tho[k].append((
                    t, float(row["lat"]), float(row["lon"]), float(row["alt_ft"]),
                    float(row["gs_kt"]) if row["gs_kt"] else 0.0,
                    row["sector"], row["callsign"],
                ))
            except ValueError:
                continue
    print(f"  (da bo {n_trung:,} ban tin trung trong cung mot giay, lay mau ve 1 Hz)")
    chuyen = {}
    for k, pts in tho.items():
        pts.sort(key=lambda r: r[0])
        doan, idx = [], 0
        for p in pts:
            if doan and (p[0] - doan[-1][0]) > TACH_GAP_S:
                chuyen[f"{k}__{idx}"] = doan
                idx += 1
                doan = []
            doan.append(p)
        if doan:
            chuyen[f"{k}__{idx}"] = doan
    return chuyen


def nhan(sector, alt_ft, tach):
    """tach: {'PK2': 285, ...}. Tra ve '2L'/'2U' hoac 'PK2' neu khong tach."""
    if sector not in tach:
        return None
    fl = tach[sector]
    if fl is None:
        return sector
    return f"{sector[-1]}{'L' if alt_ft < fl * 100.0 else 'U'}"


def lan_ghe_tham(chuyen, tach, t0, t1):
    """Cat quy dao thanh cac lan hien dien lien tuc trong cung mot nhan."""
    ra = []
    for acid, pts in chuyen.items():
        trong = [p for p in pts if t0 <= p[0] <= t1]
        if len(trong) < 2:
            continue
        dau, cuoi = trong[0][0], trong[-1][0]
        cur, t_vao, t_truoc = None, None, None
        for (t, la, lo, alt, gs, sec, icao) in trong:
            lb = nhan(sec, alt, tach)
            if lb != cur:
                if cur is not None:
                    ra.append([cur, t_vao, t_truoc, acid, t_vao == dau, t_truoc == cuoi])
                cur, t_vao = lb, t
            t_truoc = t
        if cur is not None:
            ra.append([cur, t_vao, t_truoc, acid, t_vao == dau, t_truoc == cuoi])
    return [v for v in ra if v[0] is not None]


def quet_dinh(khoang, t0, t1):
    """Sweep-line: (dinh dong thoi, dong thoi trung binh)."""
    sk = []
    for a, b in khoang:
        sk.append((a, 1))
        sk.append((b, -1))
    sk.sort()
    cur = dinh = 0
    dt = 0.0
    truoc = t0
    for t, d in sk:
        dt += cur * max(0.0, t - truoc)
        cur += d
        dinh = max(dinh, cur)
        truoc = t
    dt += cur * max(0.0, t1 - truoc)
    return dinh, dt / max(1.0, t1 - t0)


def thong_ke_thoi_gian(ds):
    if not ds:
        return {"n": 0, "tb_s": 0.0, "trung_vi_s": 0.0, "ty_le_duoi_3p": 0.0}
    ds = sorted(ds)
    return {"n": len(ds), "tb_s": round(sum(ds) / len(ds), 1),
            "trung_vi_s": round(ds[len(ds) // 2], 1),
            "ty_le_duoi_3p": round(sum(1 for d in ds if d < 180.0) / len(ds), 3)}


def do_mot_nhan(ghe, lb, t0, t1):
    v = [x for x in ghe if x[0] == lb]
    kh = [(x[1], x[2]) for x in v]
    dinh, tb = quet_dinh(kh, t0, t1)
    thoi_gian = [x[2] - x[1] for x in v
                 if (x[2] - x[1]) >= LOC_CHAM_MEP_S or x[4] or x[5]]
    return {
        "so_lan_vao": len(v),
        "so_chuyen_rieng": len({x[3].split("__")[0] for x in v}),
        "dong_thoi_dinh": dinh,
        "dong_thoi_tb": round(tb, 2),
        "thoi_gian": thong_ke_thoi_gian(thoi_gian),
    }


def chuyen_giao(ghe, a, b):
    theo = defaultdict(list)
    for v in ghe:
        theo[v[3]].append(v)
    n = 0
    for _acid, vs in theo.items():
        vs.sort(key=lambda x: x[1])
        for i in range(1, len(vs)):
            if {vs[i - 1][0], vs[i][0]} == {a, b}:
                n += 1
    return n


def bay_bang_quanh_muc(chuyen, sector, fl, t0, t1):
    """A4: dem doan bay bang tam trong +-1000 ft quanh muc phan tang."""
    lo, hi = fl * 100.0 - DAI_BANG_FT, fl * 100.0 + DAI_BANG_FT
    n_doan = 0
    n_chuyen = 0
    for acid, pts in chuyen.items():
        trong = [p for p in pts if t0 <= p[0] <= t1 and p[5] == sector]
        if not trong:
            continue
        n_chuyen += 1
        bat, truoc = None, None
        for i in range(1, len(trong)):
            t_a, _la, _lo, alt_a, *_r = trong[i - 1]
            t_b, _lb, _lo2, alt_b, *_r2 = trong[i]
            dt = t_b - t_a
            if dt < MIN_DT_S or dt > 30.0:
                bat = None
                continue
            vs = (alt_b - alt_a) / (dt / 60.0)
            if lo <= alt_b <= hi and abs(vs) <= VS_BANG_FPM:
                if bat is None:
                    bat = t_a
                truoc = t_b
            else:
                if bat is not None and truoc - bat >= BANG_MIN_S:
                    n_doan += 1
                bat = None
        if bat is not None and truoc is not None and truoc - bat >= BANG_MIN_S:
            n_doan += 1
    tren_100 = (n_doan / n_chuyen * 100.0) if n_chuyen else 0.0
    return {"so_doan": n_doan, "so_chuyen_qua_PK": n_chuyen,
            "tren_100_chuyen": round(tren_100, 1)}


def muc_bay_bang_thuc_nghiem(chuyen, sector, cac_fl, t0, t1):
    """A5: dem doan bay bang lien tuc >= 5 phut tai dung tung muc."""
    kq = {}
    for fl in cac_fl:
        muc = fl * 100.0
        n = 0
        for acid, pts in chuyen.items():
            trong = [p for p in pts if t0 <= p[0] <= t1 and p[5] == sector]
            bat, truoc = None, None
            for i in range(1, len(trong)):
                t_a, _a, _b, alt_a, *_r = trong[i - 1]
                t_b, _c, _d, alt_b, *_s = trong[i]
                dt = t_b - t_a
                if dt < MIN_DT_S or dt > 30.0:
                    bat = None
                    continue
                vs = (alt_b - alt_a) / (dt / 60.0)
                if abs(alt_b - muc) <= 150.0 and abs(vs) <= VS_BANG_FPM:
                    if bat is None:
                        bat = t_a
                    truoc = t_b
                else:
                    if bat is not None and truoc - bat >= 300.0:
                        n += 1
                    bat = None
            if bat is not None and truoc is not None and truoc - bat >= 300.0:
                n += 1
        kq[f"FL{fl}"] = n
    return kq


def main():
    cua_so, top3, bi_loai = doc_gio_cao_diem(3)
    print(f"Khung gio KHONG day du, da loai khoi viec chon: {bi_loai}")
    print(f"Cua so 24 gio chon duoc: {cua_so[0]['gio_utc']} -> {cua_so[-1]['gio_utc']} UTC "
          f"({len(cua_so)} gio)")
    print("\n3 khung gio dong nhat:")
    for g in top3:
        print(f"  {g['gio_utc']} UTC (gio VN {g['gio_vn']}): "
              f"{g['so_tau_bay']} tau bay, {g['so_diem']:,} diem")

    chuyen = nap_track(top3)
    print(f"\nDa nap {len(chuyen)} doan quy dao cho 3 khung gio")

    kq = {
        "nguon": RULES["du_lieu_nguon"],
        "cua_so_24h": {"tu": cua_so[0]["gio_utc"], "den": cua_so[-1]["gio_utc"],
                       "so_gio": len(cua_so),
                       "gio_khong_day_du_da_loai": bi_loai},
        "phan_bo_24h": [{"gio_utc": b["gio_utc"], "gio_vn": b["gio_vn"],
                          "so_tau_bay": b["so_tau_bay"]} for b in cua_so],
        "ba_gio_cao_diem": [{"gio_utc": g["gio_utc"], "gio_vn": g["gio_vn"],
                              "so_tau_bay": g["so_tau_bay"]} for g in top3],
        "khung_gio": [],
    }

    for g in top3:
        t0, t1 = g["gio_epoch"], g["gio_epoch"] + 3600
        print(f"\n{'=' * 72}\nKHUNG GIO {g['gio_utc']} UTC (VN {g['gio_vn']})\n{'=' * 72}")
        mucg = {"gio_utc": g["gio_utc"], "gio_vn": g["gio_vn"]}

        # ---------- TRUOC khi tach: 4 phan khu toan chieu cao ----------
        tach0 = {pk: None for pk in ("PK1", "PK2", "PK3", "PK4")}
        ghe0 = lan_ghe_tham(chuyen, tach0, t0, t1)
        truoc = {}
        for pk in ("PK1", "PK2", "PK3", "PK4"):
            d = do_mot_nhan(ghe0, pk, t0, t1)
            d["nang_luc_cong_bo_chuyen_gio"] = NANG_LUC[pk]
            d["B6_thong_luong_vuot_nang_luc"] = d["so_lan_vao"] > NANG_LUC[pk]
            truoc[pk] = d
        dinh0 = [truoc[pk]["dong_thoi_dinh"] for pk in truoc]
        truoc["_B8_ty_le_can_bang"] = round(max(dinh0) / max(1, min(dinh0)), 2)
        mucg["truoc_khi_tach"] = truoc
        print("\n-- TRUOC khi tach (4 phan khu toan chieu cao) --")
        for pk in ("PK1", "PK2", "PK3", "PK4"):
            d = truoc[pk]
            print(f"  {pk}: dong thoi dinh {d['dong_thoi_dinh']:3d} | TB {d['dong_thoi_tb']:5.2f} | "
                  f"luot vao {d['so_lan_vao']:3d} (nang luc {NANG_LUC[pk]}) | "
                  f"TG tb {d['thoi_gian']['tb_s'] / 60:.1f} ph")
        print(f"  Ty le can bang max/min (B8, nguong {NGUONG_B8}): {truoc['_B8_ty_le_can_bang']}")

        # ---------- SAU khi tach: 8 phan khu, theo tung phuong an ----------
        mucg["sau_khi_tach"] = {}
        for pa, fl2 in PA_SPLIT.items():
            if pa.startswith("_"):
                continue
            tach = {"PK1": FL_134, "PK2": fl2, "PK3": FL_134, "PK4": FL_134}
            ghe = lan_ghe_tham(chuyen, tach, t0, t1)
            res = {"muc_phan_tang_PK2": fl2, "tang": {}}
            for pk in ("PK1", "PK2", "PK3", "PK4"):
                for hau in ("L", "U"):
                    lb = f"{pk[-1]}{hau}"
                    res["tang"][lb] = do_mot_nhan(ghe, lb, t0, t1)
            dinh = [res["tang"][k]["dong_thoi_dinh"] for k in res["tang"]]
            res["B8_ty_le_can_bang_8_phan_khu"] = round(max(dinh) / max(1, min(dinh)), 2)
            res["B8_dat"] = res["B8_ty_le_can_bang_8_phan_khu"] <= NGUONG_B8

            # --- Nhom A cho PK2 ---
            l, u = res["tang"]["2L"], res["tang"]["2U"]
            r_dt = max(l["dong_thoi_dinh"], u["dong_thoi_dinh"]) / max(1, min(l["dong_thoi_dinh"], u["dong_thoi_dinh"]))
            r_vao = max(l["so_lan_vao"], u["so_lan_vao"]) / max(1, min(l["so_lan_vao"], u["so_lan_vao"]))
            res["A1"] = {
                "ty_le_dong_thoi_dinh": round(r_dt, 2),
                "ty_le_luot_vao": round(r_vao, 2),
                "nguong": NGUONG_A1,
                "dat": r_dt <= NGUONG_A1 and r_vao <= NGUONG_A1,
                "_dai_luong_quyet_dinh": "ty_le_dong_thoi_dinh",
            }
            res["A2"] = {
                "2L": l["thoi_gian"], "2U": u["thoi_gian"],
                "dat_trung_binh": l["thoi_gian"]["tb_s"] >= TB_MIN_S and u["thoi_gian"]["tb_s"] >= TB_MIN_S,
                "dat_ty_le_3p": l["thoi_gian"]["ty_le_duoi_3p"] <= PCT_3P_MAX and u["thoi_gian"]["ty_le_duoi_3p"] <= PCT_3P_MAX,
            }
            res["A3_chuyen_giao_2L_2U"] = chuyen_giao(ghe, "2L", "2U")
            res["A4_bay_bang_tam"] = bay_bang_quanh_muc(chuyen, "PK2", fl2, t0, t1)
            # B15: thoi gian qua canh toi thieu, tang tren vs tang duoi
            res["B15"] = {
                "tang_tren_tb_s": {k: res["tang"][k]["thoi_gian"]["tb_s"]
                                    for k in ("1U", "2U", "3U", "4U")},
                "tang_duoi_tb_s": {k: res["tang"][k]["thoi_gian"]["tb_s"]
                                    for k in ("1L", "2L", "3L", "4L")},
                "nguong_tren_s": B15_TREN_S, "nguong_duoi_s": B15_DUOI_S,
                "dat_tren": all(res["tang"][k]["thoi_gian"]["tb_s"] >= B15_TREN_S
                                for k in ("1U", "2U", "3U", "4U")),
                "dat_duoi": all(res["tang"][k]["thoi_gian"]["tb_s"] >= B15_DUOI_S
                                for k in ("1L", "2L", "3L", "4L")),
            }
            mucg["sau_khi_tach"][pa] = res

            print(f"\n-- SAU khi tach, {pa} (PK2 tach tai FL{fl2}) --")
            print(f"  PK2: 2L dong thoi dinh {l['dong_thoi_dinh']}, 2U {u['dong_thoi_dinh']} "
                  f"-> A1 ty le {res['A1']['ty_le_dong_thoi_dinh']} "
                  f"({'DAT' if res['A1']['dat'] else 'KHONG DAT'}, nguong {NGUONG_A1})")
            print(f"       A2 thoi gian tb: 2L {l['thoi_gian']['tb_s'] / 60:.1f} ph, "
                  f"2U {u['thoi_gian']['tb_s'] / 60:.1f} ph "
                  f"({'DAT' if res['A2']['dat_trung_binh'] else 'KHONG DAT'})")
            print(f"       A3 chuyen giao 2L<->2U: {res['A3_chuyen_giao_2L_2U']} lan")
            print(f"       A4 bay bang tam: {res['A4_bay_bang_tam']['tren_100_chuyen']} doan/100 chuyen")
            print(f"  B8 can bang 8 phan khu: {res['B8_ty_le_can_bang_8_phan_khu']} "
                  f"({'DAT' if res['B8_dat'] else 'KHONG DAT'}, nguong {NGUONG_B8})")

        # A5 kiem chung thuc nghiem (khong phu thuoc phuong an)
        mucg["A5_muc_bay_bang_thuc_nghiem"] = muc_bay_bang_thuc_nghiem(
            chuyen, "PK2", [245, 265, 285, 305], t0, t1)
        print(f"\n  A5 so doan bay bang >=5 phut tai tung muc, trong PK2: "
              f"{mucg['A5_muc_bay_bang_thuc_nghiem']}")

        kq["khung_gio"].append(mucg)

    json.dump(kq, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\nDa ghi {OUT}")


if __name__ == "__main__":
    main()
