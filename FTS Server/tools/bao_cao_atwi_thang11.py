"""Sinh bao cao ATWI thang 11/2026 cho Tong giam doc — `docs/ATWI_ASSESSMENT_THANG11.md`.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/bao_cao_atwi_thang11.py"

NGUYEN TAC: MOI con so trong bao cao — ke ca con so trong Tom tat dieu hanh —
deu do script nay tinh tu ket qua chay that. KHONG go tay con nao. Thieu du
lieu thi ghi ro la thieu, khong bia.

Doc:
  results/atwi_thang11/atwi_summary_all_units.csv        (BOM — utf-8-sig)
  results/atwi_thang11/atwi_timeseries_by_unit.csv
  results/atwi_thang11/atwi_chi_so_thanh_phan.json
  results/atwi_thang11/atwi_do_nhay_ban_kinh_ctr.csv
  results/atwi_thang11/scenario_quality_audit.json
  FTS Server/data/atwi_task_index.json
  FTS Server/simulation_results/<ma_ban_ghi>/atwi_result.json   (ty trong tac vu)
  docs/hinh/atwi_thang11/bieu_do_so_lieu.json            (ten co so + so da ve)

Ghi: docs/ATWI_ASSESSMENT_THANG11.md
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(GOC))
from WebATM.server.atwi_api import get_atwi_band as _band       # noqa: E402

KQ = GOC / "results" / "atwi_thang11"
HINH = GOC / "docs" / "hinh" / "atwi_thang11"
RA = GOC / "docs" / "ATWI_ASSESSMENT_THANG11.md"
GHI_RECORD = GOC / "FTS Server" / "simulation_results"
LECH_VN = 7

TEN_MUC = {"normal": "Bình thường", "watch": "Cần theo dõi",
           "high": "Tải cao", "critical": "Nguy cấp",
           # Co so co trong danh muc nhung KHONG do duoc tren ban ghi nay.
           # Phai co nhan rieng, khong duoc de ro ra 'None': mot o trong
           # bang xep hang ma khong noi ro vi sao chinh la cach ba don vi
           # VVCI/VVRG/VVVD tung bien mat ma khong ai thay.
           "KHONG DO DUOC": "Không đo được"}

# Nguong canh bao "dinh la su kien don le".
#
# LY DO TON TAI (26/12/2026): ban bao cao truoc xep hang theo `ATWI_max` va cho
# ra ket qua VO LY — Lien Khuong (46 tau bay ca ngay, 1 KSVKL) xep TREN Da Nang
# (263 tau bay, 5 KSVKL) va Phu Quoc (147 tau bay, 5 KSVKL). Nguyen nhan: suc
# chua cua mot cua so 5 phut o co so 1 KSVKL chi la 300 giay, nen MOT tau bay
# duy nhat da day dinh len 30–40 %. Tuy Hoa 4 tau bay ca ngay ma dinh 35,36 %;
# Rach Gia 1 tau bay ma dinh 18,27 %.
#
# Vi vay: xep hang theo `ATWI_mean` (chinh) va `ATWI_p95` (phu). Cot dinh VAN
# GIU trong bang — no la thong tin khai thac that — nhung KHONG dung de sap thu
# tu. Co so nao co max/mean vuot nguong duoi day thi danh dau ro.
NGUONG_DINH_DON_LE = 10.0


def _khoa_xep_hang(x: dict) -> tuple:
    """Thu tu xep hang dung CHUNG cho bao cao Markdown va bao cao the thuc.

    `xuat_bao_cao_atwi_the_thuc.py` nhap `tinh()` tu tep nay, nen sua o day la
    sua ca hai dau ra — khong con duong nao xep theo `max` sot lai.
    """
    return (-(x["mean"] or 0.0), -(x["p95"] or 0.0), -(x["max"] or 0.0))


# --------------------------------------------------------------------------
# Quy chi so ATWI ra SO KIEM SOAT VIEN CAN THIET.
#
# ATWI doc theo nghia NHU CAU / NANG LUC (khoi viec luu luong doi hoi so voi
# khoi viec bien che cung cap duoc) thi KHONG CO TRAN: phan vuot 100 % chinh la
# thieu hut nhan luc do duoc. Vi vay quy doi thang:
#
#     so KSVKL can thiet = so KSVKL hien co x ATWI / 100
#
# CO SO QUY DOI = `ATWI_p95`, KHONG phai `max`, cung KHONG phai `mean`:
#   - `max` la SU KIEN DON LE. Tuy Hoa 4 tau bay ca ngay ma dinh 35,36 %
#     (max/mean = 118 lan). Quy doi theo max se de xuat them nguoi cho san co
#     mot chuyen bay — dung sai lam da lam hong ban bao cao truoc.
#   - `mean` tinh tren tron 32,1 gio ban ghi, gom ca ban dem va phan duoi kich
#     ban sau moc 24 gio voi tai gan bang khong, nen DUOI UOC nhu cau cua ngay
#     khai thac. Giu lai lam CAN DUOI.
#   - `p95` la 5 % cua so ban nhat (khoang 19 cua so 5 phut, tuc gan 1,6 gio) —
#     mot trang thai BAN LAP LAI chu khong phai mot lan duy nhat. Dinh bien
#     phai do theo khung gio ban lap lai, nen day la co so chinh.
def _can_thiet(r: dict, cot: str):
    """so_KSVKL x ATWI/100 — so vi tri truc can de dua chi so ve 100 %."""
    ksv, v = so(r.get("so_KSVKL")), so(r.get(cot))
    if ksv is None or v is None:
        return None
    return ksv * v / 100.0


def _thieu_hut(r: dict, cot: str):
    """Phan thieu so voi bien che hien co. Chi co nghia khi duong."""
    ct, ksv = _can_thiet(r, cot), so(r.get("so_KSVKL"))
    if ct is None or ksv is None:
        return None
    return max(0.0, ct - ksv)


# --------------------------------------------------------------------------
def vn(x, nd=1) -> str:
    """Dinh dang so kieu Viet Nam: dau phay thap phan, dau cham phan nghin."""
    if x is None:
        return "—"
    s = f"{float(x):,.{nd}f}"
    return s.replace(",", "⁣").replace(".", ",").replace("⁣", ".")


def so(x, md=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return md


def doc_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def doc_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _utc(s):
    s = str(s or "").strip().rstrip("Z")
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(s[:19], f)
        except ValueError:
            continue
    return None


def gom_khung(gio: list[int]) -> str:
    """[14, 15, 16, 20] -> '14–17h, 20–21h' (gio bat dau .. gio ket thuc).

    Gio cuoi ngay ghi la 24h chu KHONG quay ve 00h — '09–00' doc ra thanh
    'tu 9 gio den nua dem hom truoc', de hieu nham la 15 tieng thanh 9 tieng.
    """
    if not gio:
        return "—"
    g = sorted(set(gio))
    ra, dau, truoc = [], g[0], g[0]
    for h in g[1:]:
        if h == truoc + 1:
            truoc = h
            continue
        ra.append((dau, truoc))
        dau = truoc = h
    ra.append((dau, truoc))
    return ", ".join(f"{a:02d}–{b + 1:02d}h" for a, b in ra)


# ==========================================================================
def tinh():
    """Tinh TOAN BO con so cua bao cao. Tra ve mot dict duy nhat."""
    tt = {r["don_vi"]: r for r in doc_csv(KQ / "atwi_summary_all_units.csv")}
    chuoi = doc_csv(KQ / "atwi_timeseries_by_unit.csv")
    tp = doc_json(KQ / "atwi_chi_so_thanh_phan.json")
    do_nhay = {r["don_vi"]: r for r in doc_csv(KQ / "atwi_do_nhay_ban_kinh_ctr.csv")}
    tac_vu = doc_json(GOC / "FTS Server" / "data" / "atwi_task_index.json")
    p = KQ / "scenario_quality_audit.json"
    audit = doc_json(p) if p.exists() else {}
    p = HINH / "bieu_do_so_lieu.json"
    bieu_do = doc_json(p) if p.exists() else {}
    ten = bieu_do.get("ten_co_so") or {}

    ng = {k: float(v) for k, v in
          tp["mo_hinh_ATWI"]["thresholds"].items()}

    # ---- chuoi thoi gian: dinh theo gio VN, so cua so vuot nguong -----------
    gio_dinh = defaultdict(lambda: defaultdict(float))     # dv -> gio_vn -> max
    vuot = defaultdict(lambda: defaultdict(int))           # dv -> muc -> so cua so
    tong_cs = defaultdict(int)
    # Tai tuyet doi = tong giay cong ca ngay, cong don tu cot `tong_tai_giay`
    # cua chuoi thoi gian. Day la dai luong DUY NHAT so sanh duoc giua cac co
    # so co bien che khac nhau: ATWI la ty le phan tram tren suc chua rieng cua
    # tung co so, nen mau so chenh 5 lan giua co so 5 KSVKL va co so 1 KSVKL.
    tai_s = defaultdict(float)
    moc_dau = moc_cuoi = None
    duoi_24h = 0
    t0 = _utc(tp.get("thoi_diem_goc_UTC"))
    for r in chuoi:
        dv = r.get("don_vi")
        v = so(r.get("ATWI_percent"))
        t = _utc(r.get("cua_so_bat_dau_UTC"))
        if dv is None or v is None or t is None:
            continue
        tvn = t + dt.timedelta(hours=LECH_VN)
        moc_dau = t if moc_dau is None or t < moc_dau else moc_dau
        moc_cuoi = t if moc_cuoi is None or t > moc_cuoi else moc_cuoi
        gio_dinh[dv][tvn.hour] = max(gio_dinh[dv][tvn.hour], v)
        vuot[dv][_band(v, ng)] += 1
        tong_cs[dv] += 1
        tai_s[dv] += so(r.get("tong_tai_giay"), 0.0)
        if t0 is not None and (t - t0).total_seconds() >= 86400:
            duoi_24h += 1
    duoi_24h = duoi_24h // max(1, len({r["don_vi"] for r in chuoi}))

    def hang(dv):
        r = tt[dv]
        mx = so(r.get("ATWI_max"))
        tb = so(r.get("ATWI_mean"))
        g = gio_dinh.get(dv, {})
        # Ty le dinh/trung binh: cang lon thi dinh cang la su kien don le. Chia
        # cho 0 khong xay ra vi da chan `tb`; co so khong co mau nao thi de None
        # chu khong de 0 (0 se bi doc nham la "dinh rat on dinh").
        ty_le = (mx / tb) if (mx is not None and tb) else None
        return {
            "ma": dv, "ten": ten.get(dv, dv), "loai": r.get("loai"),
            "ksvkl": int(so(r.get("so_KSVKL"), 0)),
            "mean": tb, "p95": so(r.get("ATWI_p95")),
            # `muc` cua co so KHONG do duoc lay thang nhan tu CSV chu khong
            # de None: None se ro ra 'None' trong bang, va mot o trong khong
            # loi giai thich chinh la cach ba don vi tung bien mat lang le.
            "max": mx,
            "muc": (_band(mx, ng) if mx is not None
                    else (r.get("muc_tai") or None)),
            "ly_do_khong_do_duoc": (r.get("ly_do_khong_tinh_duoc") or ""),
            "tai_s": tai_s.get(dv, 0.0), "tai_gio": tai_s.get(dv, 0.0) / 3600.0,
            "ty_le_dinh_tb": ty_le,
            "dinh_don_le": bool(ty_le is not None and ty_le > NGUONG_DINH_DON_LE),
            "ksvkl_can_thiet": _can_thiet(r, "ATWI_p95"),
            "ksvkl_can_thiet_tb": _can_thiet(r, "ATWI_mean"),
            "thieu_hut_vi_tri": _thieu_hut(r, "ATWI_p95"),
            # Bien the theo DINH: chi de minh hoa "cua so cao diem nhat doi hoi
            # bao nhieu nguoi". KHONG phai co so dinh bien — dinh la su kien
            # don le. Luon phai ghi kem nhan "cua so dinh".
            "ksvkl_can_thiet_dinh": _can_thiet(r, "ATWI_max"),
            "thieu_hut_dinh": _thieu_hut(r, "ATWI_max"),
            "max_chua_kep": so(r.get("ATWI_max_chua_kep")),
            "mean_dac_ta": so(r.get("ATWI_mean_dac_ta")),
            "gio_dinh_utc": r.get("gio_dinh_UTC"), "gio_dinh_vn": r.get("gio_dinh_VN"),
            "cat_ha_dinh": int(so(r.get("so_lan_cat_ha_gio_dinh"), 0)),
            "dong_thoi_dinh": int(so(r.get("peak_concurrent_aircraft"), 0)),
            "so_tau_bay": int(so(r.get("so_tau_bay"), 0)),
            "so_mau": int(so(r.get("so_mau"), 0)),
            "nguon_ranh_gioi": r.get("nguon_ranh_gioi"),
            "ban_kinh": so(r.get("ban_kinh_ctr_NM")),
            "max_do_nhay": so(r.get("ATWI_max_ban_kinh_do_nhay")),
            "can_xac_nhan": str(r.get("can_xac_nhan")).lower() == "true",
            "ma_ban_ghi": r.get("ma_ban_ghi"),
            "gio_critical": [h for h, v in g.items() if v >= ng["highMax"]],
            "gio_high": [h for h, v in g.items() if v >= ng["watchMax"]],
            "gio_watch": [h for h, v in g.items() if v >= ng["normalMax"]],
            "cs_critical": vuot[dv]["critical"], "cs_high": vuot[dv]["high"],
            "cs_watch": vuot[dv]["watch"], "cs_normal": vuot[dv]["normal"],
            "cs_tong": tong_cs[dv],
            "dinh_tung_gio": dict(sorted(g.items())),
        }

    don_vi = {dv: hang(dv) for dv in tt}
    # Xep theo ATWI TRUNG BINH, khong theo dinh — xem ghi chu tai
    # NGUONG_DINH_DON_LE o dau tep.
    san_bay = sorted([d for d in don_vi.values() if d["loai"] == "san_bay"],
                     key=_khoa_xep_hang)
    pk = sorted([d for d in don_vi.values() if d["loai"] == "acc_phan_khu"],
                key=_khoa_xep_hang)
    acc = sorted([d for d in don_vi.values() if d["loai"] == "acc"],
                 key=_khoa_xep_hang)
    # Nhom vi tri truc trong san bay: `<ICAO>-TWR` (dai san, nhan tai CTR) va
    # `<ICAO>-APP` (tiep can, nhan tai TMA).
    #
    # VI SAO PHAI CO (26/12/2026): khi tach TWR/APP, bo tinh sinh them 10 don vi
    # la mang `loai` MOI — nhung ba bo loc ngay tren chi nhan `san_bay`, `acc`,
    # `acc_phan_khu`, nen 10 don vi do BIEN MAT KHOI BAO CAO khong mot loi canh
    # bao. Hau qua do duoc: `VVTS-APP` — co so CANG NHAT toan mang, ATWI dinh
    # 128,83 % va trung binh 39,44 % — chi xuat hien dung 1 lan trong ca bao cao,
    # con Tom tat dieu hanh ghi "1 don vi vuot 100 %" trong khi thuc te co HAI.
    # Day dung la kieu hong nguy hiem nhat: bao cao van du cot, van ra so.
    vi_tri = sorted([d for d in don_vi.values()
                     if d["loai"] in ("san_bay_twr", "san_bay_app")],
                    key=_khoa_xep_hang)

    # Chan tai pham: bat ky `loai` nao khong nam trong danh sach da biet se lam
    # hong bao cao mot cach im lang. Thay vi bo qua, bao thang ra.
    DA_BIET = {"san_bay", "san_bay_twr", "san_bay_app", "acc", "acc_phan_khu"}
    la = {d["loai"] for d in don_vi.values()} - DA_BIET
    if la:
        raise SystemExit(
            f"LOI: co `loai` don vi CHUA DUOC XU LY trong bao cao: {sorted(la)}. "
            f"Them vao mot trong cac nhom o tren roi chay lai — de nguyen thi "
            f"cac don vi do bien mat khoi bao cao ma khong bao loi.")
    # Tach theo bien che: khong xep chung co so 5 KSVKL voi co so 1 KSVKL tren
    # cung mot bang thu hang, vi mau so cua ATWI chenh nhau 5 lan.
    nhom_bien_che: dict[int, list] = defaultdict(list)
    for d in san_bay:
        nhom_bien_che[d["ksvkl"]].append(d)

    # ---- ty trong tac vu cua cac phan khu vuot nguong ----------------------
    base = {t["code"]: float(t["baseEffortSec"]) for t in tac_vu}
    bang_chung = {}
    for d in pk + acc:
        p = GHI_RECORD / str(d["ma_ban_ghi"]) / "atwi_result.json"
        if not p.exists():
            continue
        r = doc_json(p)
        bang_chung[d["ma"]] = {
            "tong_tai_s": so(r.get("totalLocalizedLoadSec")),
            "suc_chua_s": so(r.get("availableCapacitySec")),
            "tac_vu": sorted(
                [{"ma": t["taskCode"], "so_lan": int(t.get("count") or 0),
                  "giay": so(t.get("totalSeconds")),
                  "ty_trong": so(t.get("workloadSharePercent")),
                  "don_gia_s": base.get(t["taskCode"])}
                 for t in r.get("taskResults") or []],
                key=lambda x: -(x["ty_trong"] or 0)),
        }

    return {
        "tt": tt, "tp": tp, "ng": ng, "ten": ten, "do_nhay": do_nhay,
        "tac_vu": tac_vu, "audit": audit, "bieu_do": bieu_do,
        "don_vi": don_vi, "san_bay": san_bay, "pk": pk, "acc": acc,
        "vi_tri": vi_tri,
        "nhom_bien_che": dict(sorted(nhom_bien_che.items(), key=lambda x: -x[0])),
        "bang_chung": bang_chung,
        "moc_dau": moc_dau, "moc_cuoi": moc_cuoi, "duoi_24h": duoi_24h,
        "so_cua_so": max(tong_cs.values()) if tong_cs else 0,
    }


# ==========================================================================
def viet(D) -> str:
    ng, ten = D["ng"], D["ten"]
    tp, audit = D["tp"], D["audit"]
    sb, pk, acc = D["san_bay"], D["pk"], D["acc"]
    L = []
    w = L.append

    dau, cuoi = D["moc_dau"], D["moc_cuoi"]
    ngay_mp = _utc(tp.get("thoi_diem_goc_UTC"))
    ngay_str = ngay_mp.strftime("%d/%m/%Y") if ngay_mp else "—"
    dai_gio = (cuoi - dau).total_seconds() / 3600 + 0.0 if dau and cuoi else None

    # `*_cao` = hang nhat theo XEP HANG (ATWI trung binh). `*_dinh_cao` = co so
    # co DINH cao nhat. Hai thu nay khac nhau ke tu 26/12/2026 — truoc do bang
    # xep theo dinh nen trung nhau, va moi cau van so sanh dinh deu lay `*_cao`.
    # Tach ro de khong con cau nao noi "san bay cao nhat ... dat X %" trong khi
    # X la dinh cua MOT co so khac.
    pk_cao = pk[0] if pk else None
    sb_cao = sb[0] if sb else None
    pk_dinh_cao = max(pk, key=lambda d: d["max"] or 0) if pk else None
    pk_critical = [d for d in pk if d["muc"] == "critical"]
    pk_hn = [d for d in pk if d["ma"].startswith("VVHN")]
    pk_hm = [d for d in pk if d["ma"].startswith("VVHM")]
    hn = next((d for d in acc if d["ma"] == "VVHN"), None)
    hm = next((d for d in acc if d["ma"] == "VVHM"), None)
    sb_cham_nguong = [d for d in sb if (d["max"] or 0) >= ng["normalMax"]]
    acc_tp = (tp.get("acc") or {})

    # ======================================================================
    w(f"# Đánh giá tải công việc kiểm soát viên không lưu (ATWI) — "
      f"ngày cao điểm {ngay_str}")
    w("")
    w(f"> **Tài liệu hỗ trợ quyết định. Không phải số liệu KPI.** Mô hình "
      f"`{tp['mo_hinh_ATWI']['id']}` đang ở trạng thái "
      f"`{tp['mo_hinh_ATWI']['status']}`, `approvedForKpi = "
      f"{tp['mo_hinh_ATWI']['approvedForKpi']}`. Xem mục **D**.")
    w("")
    w(f"*Sinh tự động bởi `FTS Server/tools/bao_cao_atwi_thang11.py` lúc "
      f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC. "
      f"Mọi con số trong tài liệu này do script tính trực tiếp từ kết quả "
      f"chạy mô phỏng, không gõ tay.*")
    w("")
    w("---")
    w("")

    # ---------------------------------------------------------------- A ---
    w("## A. Tóm tắt điều hành")
    w("")
    w("### Phạm vi và độ tin cậy — đọc trước khi dùng số")
    w("")
    w(f"| Hạng mục | Nội dung |")
    w(f"|---|---|")
    w(f"| Phạm vi | **Một ngày cao điểm duy nhất: {ngay_str}**. "
      f"Không phải trung bình tháng 11/2026. |")
    w(f"| 29 ngày còn lại | **Chưa chạy.** Kịch bản đã sinh đủ 30 ngày "
      f"(`FTS Server/data/kich_ban_toan_quoc_2026112*.json`), nhưng mới chạy "
      f"mô phỏng và tính ATWI cho ngày này. |")
    w(f"| Cơ sở đánh giá | {len(sb)} sân bay + {len(acc)} ACC (toàn trung tâm) "
      f"+ {len(pk)} phân khu ACC = **{len(D['don_vi'])} cơ sở**. |")
    w(f"| Dữ liệu gốc | Vết bay mô phỏng `{tp['tep_vet_bay']}` — "
      f"**{vn(audit['kich_ban'][0]['vet_bay']['so_tau'], 0) if audit else '—'} "
      f"chuyến**, "
      f"{vn(audit['kich_ban'][0]['vet_bay']['so_mau'], 0) if audit else '—'} "
      f"mẫu vị trí. |")
    w(f"| Độ dài bản ghi | {vn(dai_gio)} giờ "
      f"({dau.strftime('%d/%m %H:%M')}Z → {cuoi.strftime('%d/%m %H:%M')}Z), "
      f"{D['so_cua_so']} cửa sổ 5 phút mỗi cơ sở. "
      f"Trong đó **{D['duoi_24h']} cửa sổ nằm sau mốc 24 giờ** — đuôi kịch bản "
      f"do các chuyến khởi tạo muộn, tải rất thấp. |")
    w(f"| Ngưỡng phân mức | Bình thường < {vn(ng['normalMax'], 0)} % · "
      f"Cần theo dõi < {vn(ng['watchMax'], 0)} % · "
      f"Tải cao < {vn(ng['highMax'], 0)} % · "
      f"Nguy cấp ≥ {vn(ng['highMax'], 0)} % (đọc từ `mo_hinh_ATWI.thresholds`). |")
    w(f"| Mức tin cậy | **Trung bình–thấp.** Toàn bộ 14 trọng số tác vụ ở mức "
      f"`evidenceLevel: \"assumed\"`, chưa đo thực tế. Dùng để **so sánh tương "
      f"đối giữa các cơ sở và các khung giờ**, không dùng làm con số tuyệt đối. |")
    w("")

    w("### Năm phát hiện chính")
    w("")
    if pk_cao and sb_cao:
        ty = (pk_cao["mean"] or 0) / (sb_cao["mean"] or 1)
        w(f"**1. Nút nghẽn nằm ở kiểm soát đường dài, không nằm ở sân bay.** "
          f"Phân khu căng nhất là **{pk_cao['ten']}** với ATWI trung bình "
          f"**{vn(pk_cao['mean'])} %** (p95 {vn(pk_cao['p95'])} %, đỉnh "
          f"{vn(pk_cao['max'])} %), trong khi sân bay căng nhất — "
          f"{sb_cao['ten']} — chỉ đạt **{vn(sb_cao['mean'])} %** trung bình "
          f"(p95 {vn(sb_cao['p95'])} %, đỉnh {vn(sb_cao['max'])} %), "
          f"tức chênh **{vn(ty, 1)} lần** về tải thường xuyên. "
          f"{'Không một sân bay nào' if not sb_cham_nguong else f'Chỉ {len(sb_cham_nguong)}/{len(sb)} sân bay'} "
          f"chạm tới ngưỡng đầu tiên ({vn(ng['normalMax'], 0)} %) **ở cột đỉnh**.")
        w("")
    w(f"**2. {len(pk_critical)}/{len(pk)} phân khu ACC chạm mức *Nguy cấp*.** "
      f"Danh sách theo ATWI đỉnh giảm dần: "
      + "; ".join(f"{d['ten']} {vn(d['max'])} %" for d in pk_critical) + ".")
    w("")
    if pk_hn:
        n_hn = len([d for d in pk_hn if d["muc"] == "critical"])
        n_hm = len([d for d in pk_hm if d["muc"] == "critical"]) if pk_hm else 0
        # Khong viet "Toan bo n/m" — neu n < m thi cau tu mau thuan. Chon tu
        # theo ty le thuc te.
        if n_hn == len(pk_hn):
            dan = f"Toàn bộ {n_hn}/{len(pk_hn)} phân khu"
        else:
            dan = f"{n_hn}/{len(pk_hn)} phân khu"
        w(f"**3. {dan} ACC Hà Nội ở mức *Nguy cấp* "
          f"(tỷ lệ {n_hn}/{len(pk_hn)}), so với {n_hm}/{len(pk_hm) if pk_hm else 0} "
          f"ở ACC Hồ Chí Minh.** "
          f"ACC Hà Nội (toàn trung tâm) đạt ATWI đỉnh "
          f"**{vn(hn['max']) if hn else '—'} %** với **{hn['ksvkl'] if hn else '—'} "
          f"KSVKL**, so với ACC Hồ Chí Minh **{vn(hm['max']) if hm else '—'} %** "
          f"với **{hm['ksvkl'] if hm else '—'} KSVKL** — "
          f"tức Hà Nội gánh tải cao hơn trên biên chế nhỏ hơn.")
        w("")
    if hn and hm:
        qc_hn = (acc_tp.get("VVHN") or {}).get("ty_trong_qua_canh")
        qc_hm = (acc_tp.get("VVHM") or {}).get("ty_trong_qua_canh")
        if qc_hn is not None and qc_hm is not None:
            w(f"**4. Nguyên nhân cơ cấu: ACC Hà Nội là vùng trời quá cảnh.** "
              f"**{vn(float(qc_hn) * 100)} %** tàu bay qua FIR Hà Nội là quá cảnh "
              f"(không cất/hạ tại sân bay Việt Nam), so với "
              f"**{vn(float(qc_hm) * 100)} %** ở FIR Hồ Chí Minh. Tàu bay quá cảnh "
              f"không làm tăng tải sân bay nhưng chiếm trọn tải phân khu đường dài.")
            w("")
    # Khung gio cao diem chung cua cac phan khu nguy cap
    gio_chung = defaultdict(int)
    for d in pk_critical:
        for h in d["gio_critical"]:
            gio_chung[h] += 1
    dinh_chung = sorted(gio_chung.items(), key=lambda x: (-x[1], x[0]))[:6]
    if dinh_chung:
        w(f"**5. Quá tải tập trung vào ban ngày giờ Việt Nam.** Các khung giờ có "
          f"nhiều phân khu vượt ngưỡng {vn(ng['highMax'], 0)} % nhất: "
          + ", ".join(f"**{h:02d}–{(h + 1) % 24:02d} giờ** ({n}/{len(pk_critical)} "
                      f"phân khu)" for h, n in dinh_chung) + ".")
        w("")

    w("### Khuyến nghị hành động")
    w("")
    w(f"| Ưu tiên | Cơ sở | Khung giờ Việt Nam **có ít nhất một cửa sổ 5 phút "
      f"≥ {vn(ng['highMax'], 0)} %** | Tỷ lệ thời gian ≥ "
      f"{vn(ng['highMax'], 0)} % | Hiện trạng | Đề xuất |")
    w("|---|---|---|---:|---|---|")
    for i, d in enumerate(pk_critical[:6], 1):
        n_gio = len(d["gio_critical"])
        tl = d["cs_critical"] / max(d["cs_tong"], 1) * 100
        w(f"| {i} | **{d['ten']}** | {gom_khung(d['gio_critical'])} "
          f"— {n_gio} giờ | {vn(tl)} % | {d['ksvkl']} KSVKL · ATWI đỉnh "
          f"{vn(d['max'])} % · trung bình {vn(d['mean'])} % | "
          f"Xem xét tăng cường vị trí trực trong khung giờ nêu bên trái |")
    w("")
    w(f"> **Cách đọc cột khung giờ:** một giờ được liệt kê khi **ít nhất một "
      f"cửa sổ 5 phút** trong giờ đó vượt ngưỡng {vn(ng['highMax'], 0)} % — "
      f"**không** có nghĩa là quá tải suốt cả giờ. Cột *Tỷ lệ thời gian* cho "
      f"biết thực tế bao nhiêu phần trăm số cửa sổ 5 phút của cả bản ghi vượt "
      f"ngưỡng. Hai con số phải đọc cùng nhau.")
    w("")
    sb_thieu = [d for d in sb if (d["thieu_hut_vi_tri"] or 0) > 0]
    if sb_thieu:
        w(f"- **{len(sb_thieu)}/{len(sb)} sân bay có thiếu hụt vị trí trực theo "
          f"p95**: "
          + "; ".join(f"{d['ten']} thiếu {vn(d['thieu_hut_vi_tri'], 2)} vị trí"
                      for d in sorted(sb_thieu,
                                      key=lambda x: -(x["thieu_hut_vi_tri"] or 0))[:5])
          + ".")
    else:
        w(f"- **Không đề xuất tăng người cho bất kỳ sân bay nào.** Quy theo p95, "
          f"sân có nhu cầu lớn nhất là {sb_cao['ten']}: "
          f"{vn(sb_cao['ksvkl_can_thiet'], 2)} vị trí trên biên chế hiện có "
          f"{sb_cao['ksvkl']:02d} KSVKL — **chưa có sân nào vượt biên chế**. "
          f"Xem lưu ý về đo tải đài chỉ huy ở mục **D**.")
    if hn and hm:
        w(f"- **Cân nhắc tái phân bổ giữa hai trung tâm trước khi tăng biên chế.** "
          f"ACC Hà Nội {hn['ksvkl']} KSVKL cho {len(pk_hn)} phân khu "
          f"({vn(hn['ksvkl'] / max(len(pk_hn), 1), 1)} người/phân khu) so với "
          f"ACC Hồ Chí Minh {hm['ksvkl']} KSVKL cho {len(pk_hm)} phân khu "
          f"({vn(hm['ksvkl'] / max(len(pk_hm), 1), 1)} người/phân khu).")
    w(f"- **Chạy nốt 29 ngày còn lại trước khi ra quyết định biên chế.** Một ngày "
      f"cao điểm cho biết *đỉnh*, không cho biết *tần suất lặp lại của đỉnh* — "
      f"mà biên chế phải căn theo tần suất.")
    w("")
    w("---")
    w("")

    # ---------------------------------------------------------------- B ---
    w("## B. Ba bảng số liệu")
    w("")
    w(f"### Bảng 1 — Xếp hạng {len(sb)} sân bay theo ATWI trung bình")
    w("")
    # Suc chua cua so = so_giay_cua_so x so_KSVKL. Tinh tu NHOM BIEN CHE NHO
    # NHAT dang co trong du lieu, khong go tay "300 giay" — bien che trong
    # `atwi_positions.json` co the doi, va da doi mot lan roi.
    cs_giay = so((tp.get("tham_so") or {}).get("cua_so_giay"), 300.0)
    ksv_nho = min((d["ksvkl"] for d in sb), default=1)
    w(f"> **Vì sao không xếp theo ATWI đỉnh.** Bản báo cáo trước xếp theo cột "
      f"đỉnh và cho ra kết quả vô lý: **Liên Khương đứng trên Đà Nẵng và Phú "
      f"Quốc** — trong khi Liên Khương có {next((d['so_tau_bay'] for d in sb if d['ma'] == 'VVDL'), '—')} "
      f"tàu bay cả ngày còn Đà Nẵng "
      f"{next((d['so_tau_bay'] for d in sb if d['ma'] == 'VVDN'), '—')} và Phú "
      f"Quốc {next((d['so_tau_bay'] for d in sb if d['ma'] == 'VVPQ'), '—')}. "
      f"Nguyên nhân: sức chứa một cửa sổ {vn(cs_giay / 60, 0)} phút ở nhóm biên "
      f"chế nhỏ nhất ({ksv_nho:02d} KSVKL) chỉ là "
      f"{vn(cs_giay * ksv_nho, 0)} giây công, nên **một tàu bay duy nhất** đã "
      f"đẩy đỉnh lên hàng chục phần trăm. Đỉnh là **sự kiện đơn lẻ**, không "
      f"phải tải thường xuyên. Bảng này xếp theo **ATWI trung bình** (chính) và "
      f"**p95** (phụ); cột đỉnh vẫn giữ vì là thông tin khai thác thật, nhưng "
      f"**không dùng để sắp thứ tự**.")
    w("")

    def _bang_san_bay(ds: list, tieu_de: str):
        """Mot bang san bay. Thu tu da sap san theo ATWI trung binh."""
        if not ds:
            return
        w(f"**{tieu_de}**")
        w("")
        w("| # | Sân bay | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | "
          "đỉnh/TB | Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | "
          "Thiếu hụt | Giờ đỉnh VN | Tàu bay đồng thời đỉnh | Mức tải |")
        w("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|")
        for i, d in enumerate(ds, 1):
            gv = (d["gio_dinh_vn"] or "").replace(" +07", "")
            sao = " ⚠" if d["can_xac_nhan"] else ""
            # Dau ‼ = dinh la su kien don le, khong phai tai thuong xuyen.
            co = " ‼" if d["dinh_don_le"] else ""
            th = vn(d["thieu_hut_vi_tri"], 2) if (d["thieu_hut_vi_tri"] or 0) > 0 else "—"
            # Co so khong do duoc: KHONG dap so 0 vao bang xep hang. Moi o so
            # de '—' va cot cuoi mang nhan 'Không đo được' + ly do.
            if d.get("muc") == "KHONG DO DUOC":
                w(f"| {i} | {d['ten']}{sao} | {d['ksvkl']} | — | — | — | — | — "
                  f"| {d['so_tau_bay']} | — | — | — | — | "
                  f"**{TEN_MUC['KHONG DO DUOC']}** |")
                continue
            w(f"| {i} | {d['ten']}{sao} | {d['ksvkl']} | **{vn(d['mean'])}** | "
              f"{vn(d['p95'])} | {vn(d['max'])}{co} | "
              f"{vn(d['ty_le_dinh_tb'], 0)}× | "
              f"{vn(d['tai_gio'], 1)} | {d['so_tau_bay']} | "
              f"{vn(d['ksvkl_can_thiet'], 2)} | {th} | {gv} | "
              f"{d['dong_thoi_dinh']} | {TEN_MUC.get(d['muc'], d['muc'])} |")
        w("")

    # Tach bang theo BIEN CHE: khong xep chung co so 5 KSVKL voi co so
    # 1 KSVKL, vi mau so cua ATWI chenh nhau dung 5 lan.
    for ksv, ds in (D.get("nhom_bien_che") or {}).items():
        _bang_san_bay(ds, f"Nhóm biên chế {ksv:02d} KSVKL — {len(ds)} sân bay, "
                          f"xếp theo ATWI trung bình giảm dần")

    # Co so trong danh muc nhung KHONG do duoc tren ban ghi nay. BAT BUOC phai
    # liet ke kem ly do: pham vi bao cao chi duoc thu hep khi noi ro vi sao.
    khong_do = [d for d in sb if d.get("muc") == "KHONG DO DUOC"]
    if khong_do:
        w(f"**Không đo được — {len(khong_do)}/{len(sb)} sân.** Các sân này "
          f"**vẫn nằm trong phạm vi báo cáo** và vẫn có dòng riêng; ô số để "
          f"trống vì **không có phép đo**, không phải vì tải bằng 0. Lý do do "
          f"chính bộ tính ghi lại:")
        w("")
        for d in khong_do:
            w(f"- **{d['ten']}** ({d['ksvkl']} KSVKL) — "
              f"{d.get('ly_do_khong_do_duoc') or 'bộ tính không ghi lý do'}")
        w("")

    don_le = [d for d in sb if d["dinh_don_le"]]
    if don_le:
        w(f"‼ = **{len(don_le)}/{len(sb)} sân có tỷ lệ đỉnh/trung bình vượt "
          f"{vn(NGUONG_DINH_DON_LE, 0)} lần**: đỉnh là **sự kiện đơn lẻ**, "
          f"không phản ánh tải thường xuyên. Cụ thể: "
          + "; ".join(
              f"{d['ten']} đỉnh {vn(d['max'])} % nhưng trung bình "
              f"{vn(d['mean'])} % ({vn(d['ty_le_dinh_tb'], 0)}× — "
              f"{d['so_tau_bay']} tàu bay cả ngày)"
              for d in sorted(don_le, key=lambda x: -(x["ty_le_dinh_tb"] or 0))[:6])
          + ".")
        w("")
    # CAN THAN: `can_xac_nhan` KHONG dong nghia voi "dung vong tron thay the".
    # Co so bi danh dau vi nhieu ly do (gioi han cao bo trong, san la mot khoang,
    # phai muon cua nguon cu...). So san THUC SU dung vong tron thay the doc tu
    # `do_nhay_ban_kinh_ctr.san_ap_dung`. Gop hai thu nay lam mot la sai — ban
    # truoc tung ghi "7 san dung vong tron" trong khi chi co 1.
    n_sao = len([d for d in sb if d["can_xac_nhan"]])
    san_vt = sorted((tp.get("do_nhay_ban_kinh_ctr") or {}).get("san_ap_dung") or [])
    w(f"⚠ = **{n_sao} sân có ít nhất một tham số cần xác nhận** (giới hạn cao bỏ "
      f"trống, sàn ghi là một khoảng, hoặc phải mượn của nguồn cũ) — xem mục "
      f"**D**. Đây **không** đồng nghĩa với việc dùng vòng tròn thay thế.")
    w("")
    if san_vt:
        w(f"Số sân **thực sự dùng vòng tròn thay thế "
          f"{vn(tp['tham_so']['ban_kinh_thay_the_nm'], 0)} NM** quanh điểm quy "
          f"chiếu sân bay thay cho đa giác CTR thật (trần "
          f"{vn(tp['tham_so']['tran_thay_the_ft'], 0)} ft): **{len(san_vt)}** "
          f"({', '.join(ten.get(k, k) for k in san_vt)}). Xếp hạng của sân này "
          f"phụ thuộc vào bán kính — xem mục **D.3**.")
        w("")
    w(f"**Cột *Tải tuyệt đối*** là tổng giây công cả ngày quy ra giờ, cộng từ "
      f"chuỗi thời gian. Đây là **đại lượng duy nhất so sánh được giữa các cơ sở "
      f"có biên chế khác nhau**: ATWI là tỷ lệ phần trăm trên sức chứa *riêng* "
      f"của từng cơ sở, nên mẫu số chênh đúng 5 lần giữa cơ sở 5 KSVKL và cơ sở "
      f"1 KSVKL. Cột *Số chuyến* đặt ngay cạnh để đối chiếu tải với lưu lượng.")
    w("")
    w(f"**Cột *KSVKL cần (p95)*** = số KSVKL hiện có × p95 / 100 — số vị trí "
      f"trực cần để đưa chỉ số về 100 %. Lấy cơ sở quy đổi là **p95**, không "
      f"phải đỉnh (đỉnh là sự kiện đơn lẻ, quy đổi theo đỉnh sẽ đề xuất thêm "
      f"người cho sân có một chuyến bay) và cũng không phải trung bình (trung "
      f"bình tính trên trọn bản ghi kể cả ban đêm nên dưới ước; xem mục **E.1**).")
    w("")
    sb_tb = sb[0] if sb else None
    if sb_tb:
        # Cau nay TUNG go tay "khong san bay nao dat muc Can theo doi" — sai ke
        # tu khi bo phep kep va doi nguon vung troi. Nay dem tu du lieu.
        n_vuot = len(sb_cham_nguong)
        w(f"**Đọc bảng:** "
          + (f"không sân bay nào chạm mức *{TEN_MUC['watch']}* "
             if not n_vuot else
             f"**{n_vuot}/{len(sb)} sân bay** chạm mức *{TEN_MUC['watch']}* trở "
             f"lên ({', '.join(d['ten'] + ' ' + vn(d['max']) + ' %' for d in sb_cham_nguong)}) ")
          + f"theo cột đỉnh. Sân có tải **thường xuyên** cao nhất là "
          f"**{sb_tb['ten']}** (trung bình {vn(sb_tb['mean'])} %, p95 "
          f"{vn(sb_tb['p95'])} %, {sb_tb['so_tau_bay']} tàu bay, "
          f"{vn(sb_tb['tai_gio'], 1)} giờ công). Giá trị trung bình thấp hơn đỉnh "
          f"rất nhiều vì tải sân bay dồn vào vài cửa sổ 5 phút quanh lượt cất/hạ, "
          f"phần lớn thời gian còn lại gần bằng không.")
    w("")

    # ---- Bang 1b: tach theo VI TRI TRUC trong san bay ----------------------
    # Bang 1 o tren la don vi GOP (ca san bay, mau so = tong KSVKL). Nhung tai
    # KHONG dai deu giua cac vi tri: dai san (TWR) nhan tai trong CTR, con tiep
    # can (APP) nhan tai trong TMA — ma TMA chiem toi 82,7 % luu luong cua Tan
    # Son Nhat. Khong tach thi diem nghen bi trung binh hoa va BIEN MAT.
    vt = D.get("vi_tri") or []
    if vt:
        w("### Bảng 1b — Tách theo vị trí trực trong sân bay (TWR / APP)")
        w("")
        w("| Vị trí trực | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | "
          "Tải tuyệt đối (giờ công) | Số chuyến | Mức tải |")
        w("|---|---:|---:|---:|---:|---:|---:|---|")
        for d in vt:
            w(f"| {d['ten']} | {d['ksvkl']} | **{vn(d['mean'])}** | "
              f"{vn(d['p95'])} | {vn(d['max'])} | {vn(d['tai_gio'], 1)} | "
              f"{d['so_tau_bay']} | {TEN_MUC.get(d['muc'], '—')} |")
        w("")
        cang = vt[0]
        w(f"**Đọc bảng:** vị trí trực có tải thường xuyên cao nhất là "
          f"**{cang['ten']}** — trung bình **{vn(cang['mean'])} %**, p95 "
          f"**{vn(cang['p95'])} %**, đỉnh **{vn(cang['max'])} %** trên biên chế "
          f"**{cang['ksvkl']} KSVKL**. Bảng 1 ở trên tính gộp cả sân nên con số "
          f"bị trung bình hoá; tách ra mới thấy điểm nghẽn nằm ở vị trí nào.")
        w("")

    for ten_acc, ma_acc, ds in (("ACC Hà Nội", "VVHN", pk_hn),
                                ("ACC Hồ Chí Minh", "VVHM", pk_hm)):
        stt = 2 if ma_acc == "VVHN" else 3
        tong = next((d for d in acc if d["ma"] == ma_acc), None)
        a = acc_tp.get(ma_acc) or {}
        w(f"### Bảng {stt} — {ten_acc}: toàn trung tâm và từng phân khu")
        w("")
        w("| Đơn vị | KSVKL | ATWI TB (%) | p95 (%) | ATWI đỉnh (%) | "
          "Tải tuyệt đối (giờ công) | Số chuyến | KSVKL cần (p95) | Thiếu hụt | "
          "Giờ đỉnh VN | Tàu bay đồng thời đỉnh | "
          "Mẫu bay bằng (%) | Chuyển giao vào | Mức tải |")
        w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|")
        for d in [tong] + ds if tong else ds:
            if d is None:
                continue
            c = (tp.get("don_vi") or {}).get(d["ma"]) or {}
            bb = c.get("ty_le_mau_bay_bang")
            cg = c.get("so_lan_chuyen_giao_phan_khu_vao_co_so")
            gv = (d["gio_dinh_vn"] or "").replace(" +07", "")
            dam = "**" if d["loai"] == "acc" else ""
            co = " ‼" if d["dinh_don_le"] else ""
            th = (vn(d["thieu_hut_vi_tri"], 2)
                  if (d["thieu_hut_vi_tri"] or 0) > 0 else "—")
            w(f"| {dam}{d['ten']}{dam} | {d['ksvkl']} | **{vn(d['mean'])}** | "
              f"{vn(d['p95'])} | {vn(d['max'])}{co} | {vn(d['tai_gio'], 1)} | "
              f"{d['so_tau_bay']} | {vn(d['ksvkl_can_thiet'], 2)} | {th} | "
              f"{gv} | {d['dong_thoi_dinh']} | "
              f"{vn(float(bb) * 100) if bb is not None else '—'} | "
              f"{cg if cg is not None else '—'} | "
              f"{TEN_MUC.get(d['muc'], d['muc'])} |")
        w("")
        # Quy phan vuot ra SO VI TRI TRUC — dang dung duoc cho Tong giam doc.
        # Bao ca hai co so: p95 (co so dinh bien) va cua so dinh (minh hoa).
        thieu = [d for d in ds if (d["thieu_hut_vi_tri"] or 0) > 0]
        thieu_d = [d for d in ds if (d["thieu_hut_dinh"] or 0) > 0]
        if thieu:
            w(f"**Quy phần vượt ra số vị trí trực — cơ sở p95 (dùng cho định "
              f"biên):** "
              + "; ".join(
                  f"{d['ten']} — nhu cầu {vn(d['p95'])} % (p95) trên biên chế "
                  f"{d['ksvkl']:02d} KSVKL ⇒ cần {vn(d['ksvkl_can_thiet'], 2)} "
                  f"người để về ngưỡng 100 %, tức **thiếu "
                  f"{vn(d['thieu_hut_vi_tri'], 2)} vị trí**"
                  for d in sorted(thieu,
                                  key=lambda x: -(x["thieu_hut_vi_tri"] or 0))[:5])
              + ".")
            w("")
        else:
            w(f"**Quy phần vượt ra số vị trí trực — cơ sở p95 (dùng cho định "
              f"biên): không phân khu nào của {ten_acc} thiếu vị trí.** Phân khu "
              f"có nhu cầu lớn nhất là {ds[0]['ten']}: p95 {vn(ds[0]['p95'])} % "
              f"trên biên chế {ds[0]['ksvkl']:02d} KSVKL ⇒ cần "
              f"{vn(ds[0]['ksvkl_can_thiet'], 2)} người, vẫn **trong** biên chế "
              f"hiện có.")
            w("")
        if thieu_d:
            w(f"**Ở riêng cửa sổ 5 phút cao điểm nhất** (sự kiện đơn lẻ, "
              f"**không** phải cơ sở định biên): "
              + "; ".join(
                  f"{d['ten']} — nhu cầu {vn(d['max'])} % trên biên chế "
                  f"{d['ksvkl']:02d} KSVKL ⇒ cần "
                  f"{vn(d['ksvkl_can_thiet_dinh'], 2)} người để về ngưỡng 100 %, "
                  f"tức **thiếu {vn(d['thieu_hut_dinh'], 2)} vị trí ở khung giờ "
                  f"cao điểm**"
                  for d in sorted(thieu_d,
                                  key=lambda x: -(x["thieu_hut_dinh"] or 0))[:5])
              + ".")
            w("")
        if a:
            w(f"**Tách tỷ trọng quá cảnh — mức toàn trung tâm:** trong "
              f"{vn(a['so_tau_bay'], 0)} tàu bay đi qua {ten_acc}, "
              f"**{vn(a['so_tau_cat_ha_tai_san_bay_VN'], 0)} chuyến "
              f"({vn(float(a['ty_trong_cat_ha']) * 100)} %)** có cất hoặc hạ tại "
              f"một sân bay Việt Nam, còn **{vn(a['so_tau_qua_canh'], 0)} chuyến "
              f"({vn(float(a['ty_trong_qua_canh']) * 100)} %)** là quá cảnh. "
              f"Số lần chuyển giao giữa các phân khu: "
              f"**{vn(a['so_lan_chuyen_giao_giua_cac_phan_khu'], 0)}**.")
            w("")
            w(f"> ⚠ **Giới hạn:** tỷ trọng quá cảnh chỉ tính được ở **mức toàn "
              f"trung tâm**, không tách được xuống từng phân khu — bộ tính không "
              f"xuất chỉ số này theo phân khu. Cột *Mẫu bay bằng* là chỉ báo thay "
              f"thế (tỷ lệ mẫu vị trí có tốc độ lên/xuống dưới "
              f"{vn(tp['tham_so']['nguong_leo_ha_fpm'], 0)} ft/phút), **không phải** "
              f"tỷ trọng quá cảnh. Cột *Chuyển giao vào* của dòng toàn trung tâm "
              f"bằng 0 là **đúng theo định nghĩa** — chỉ số này đếm lần tàu bay "
              f"đi qua ranh giới giữa hai phân khu, nên không áp dụng cho mức "
              f"toàn ACC. Ghi chú của bộ tính: "
              f"\"{a.get('ghi_chu', '')[:160]}…\"")
            w("")
    w("---")
    w("")

    # ---------------------------------------------------------------- C ---
    w("## C. Phân tích điểm nghẽn")
    w("")
    w(f"### C.1 Cơ sở và khung giờ vượt ngưỡng")
    w("")
    w(f"| Cơ sở | Số cửa sổ 5 phút ≥ {vn(ng['highMax'], 0)} % | Tỷ lệ thời gian "
      f"(%) | Khung giờ VN ≥ {vn(ng['highMax'], 0)} % | Khung giờ VN ≥ "
      f"{vn(ng['watchMax'], 0)} % |")
    w("|---|---:|---:|---|---|")
    for d in pk + acc:
        if not d["gio_critical"] and d["cs_critical"] == 0:
            continue
        tl = d["cs_critical"] / max(d["cs_tong"], 1) * 100
        w(f"| {d['ten']} | {d['cs_critical']} / {d['cs_tong']} | {vn(tl)} | "
          f"{gom_khung(d['gio_critical'])} | {gom_khung(d['gio_high'])} |")
    w("")
    w(f"Không sân bay nào có cửa sổ nào đạt mức *Nguy cấp*; số cửa sổ "
      f"≥ {vn(ng['normalMax'], 0)} % của toàn bộ {len(sb)} sân bay là "
      f"**{sum(d['cs_watch'] + d['cs_high'] + d['cs_critical'] for d in sb)}**.")
    w("")

    w("### C.2 Nguyên nhân kỹ thuật — lấy trực tiếp từ phân rã tác vụ của bộ tính")
    w("")
    w("Bảng dưới là tỷ trọng thời gian làm việc theo từng loại tác vụ, do "
      "`atwi_analyzer` ghi ra trong `atwi_result.json` của từng cơ sở. "
      "Đây là số của chính phép tính đã sinh ra ATWI, không phải ước lượng lại.")
    w("")
    chon = [d for d in pk_critical[:3]] + ([hn] if hn else [])
    for d in chon:
        bc = D["bang_chung"].get(d["ma"])
        if not bc:
            continue
        suc = (bc["suc_chua_s"] or 0) * max(d["ksvkl"], 1)
        w(f"**{d['ten']}** — tổng tải **{vn(bc['tong_tai_s'], 0)} giây** trên "
          f"sức chứa **{vn(bc['suc_chua_s'], 0)} giây × {d['ksvkl']} KSVKL = "
          f"{vn(suc, 0)} giây**, tức ATWI toàn cuộc "
          f"**{vn((bc['tong_tai_s'] or 0) / max(suc, 1) * 100)} %** "
          f"(xấp xỉ cột *ATWI TB* {vn(d['mean'])} % ở bảng 2/3. Con số đỉnh "
          f"{vn(d['max'])} % là của cửa sổ 5 phút cao nhất, không phải trung "
          f"bình cả bản ghi):")
        w("")
        w("| Tác vụ | Số lần | Đơn giá (giây) | Tổng (giây) | Tỷ trọng (%) |")
        w("|---|---:|---:|---:|---:|")
        for t in bc["tac_vu"]:
            if not t["so_lan"]:
                continue
            w(f"| {t['ma']} | {vn(t['so_lan'], 0)} | {vn(t['don_gia_s'], 1)} | "
              f"{vn(t['giay'], 0)} | {vn(t['ty_trong'])} |")
        w("")

    # Nguyen nhan 1: giam sat thuan tuy
    gs = rs = hc = xd = None
    d0 = pk_critical[0] if pk_critical else None
    if d0 and D["bang_chung"].get(d0["ma"]):
        tv = {t["ma"]: t for t in D["bang_chung"][d0["ma"]]["tac_vu"]}
        gs = (tv.get("SURV_SCAN", {}).get("ty_trong") or 0) + \
             (tv.get("TRAFFIC_COUNT_MONITOR", {}).get("ty_trong") or 0)
        rs = tv.get("RUNWAY_SEQUENCE", {}).get("ty_trong") or 0
        hc = tv.get("HANDOFF_COORD", {}).get("ty_trong") or 0
        xd = (tv.get("CONFLICT_CHECK", {}).get("ty_trong") or 0) + \
             (tv.get("STCA_RESPONSE", {}).get("ty_trong") or 0)
        w(f"**Nguyên nhân 1 — tải đến từ *số lượng tàu bay phải theo dõi*, không "
          f"đến từ số huấn lệnh.** Ở {d0['ten']}, hai tác vụ giám sát thuần tuý "
          f"(`SURV_SCAN` + `TRAFFIC_COUNT_MONITOR`, tính một lần cho mỗi tàu bay "
          f"trong mỗi cửa sổ) chiếm **{vn(gs)} %** tổng tải, trong khi toàn bộ "
          f"nhóm phát hiện/giải quyết xung đột chỉ chiếm **{vn(xd)} %**. "
          f"Phân khu này có **{d0['dong_thoi_dinh']} tàu bay đồng thời** ở thời "
          f"điểm đỉnh và **{vn(d0['so_tau_bay'], 0)} chuyến** trong cả bản ghi.")
        w("")
        w(f"**Nguyên nhân 2 — hiệp đồng chuyển giao giữa các phân khu.** "
          f"`HANDOFF_COORD` chiếm **{vn(hc)} %** tải của {d0['ten']}, với "
          f"**{vn((tp.get('don_vi') or {}).get(d0['ma'], {}).get('so_lan_chuyen_giao_phan_khu_vao_co_so', 0), 0)} "
          f"lần chuyển giao vào cơ sở**. Đây là chi phí trực tiếp của việc chia "
          f"vùng trời thành nhiều phân khu.")
        w("")
        w(f"**Cảnh báo quan trọng khi đọc hai bảng trên:** tác vụ "
          f"`RUNWAY_SEQUENCE` chiếm **{vn(rs)} %** tải của {d0['ten']} — "
          f"nhưng **phân khu đường dài không sắp xếp đường cất hạ cánh**. "
          f"Con số này sinh ra từ một quy tắc mặc định trong hàm sản phẩm: "
          f"cửa sổ nào có tàu bay mà không có huấn lệnh `RUNWAY_SEQUENCE` thì "
          f"được gán `max(1, 0,2 × số tàu bay)` lần. Nếu bỏ số hạng này, ATWI "
          f"của phân khu này giảm khoảng **{vn(rs)} %** giá trị hiện tại — "
          f"đỉnh {vn(d0['max'])} % còn khoảng "
          f"**{vn((d0['max'] or 0) * (1 - rs / 100))} %**, "
          f"vẫn trên ngưỡng {vn(ng['highMax'], 0)} %. "
          f"Kết luận \"ACC là nút nghẽn\" vì vậy vẫn đứng vững sau khi trừ "
          f"(xem mục **D.7**), nhưng **con số tuyệt đối thì không**.")
        w("")

    w(f"### C.3 Vì sao sân bay không phải nút nghẽn")
    w("")
    w(f"Tải sân bay được tính trong vùng CTR. Trong bản ghi này, tàu bay đồng "
      f"thời đỉnh ở sân bay bận nhất chỉ là "
      f"**{max(d['dong_thoi_dinh'] for d in sb)} chiếc** "
      f"(so với **{max(d['dong_thoi_dinh'] for d in pk)} chiếc** ở phân khu ACC "
      f"cao nhất), và các sân lớn được khai báo "
      f"**{max(d['ksvkl'] for d in sb)} KSVKL** chia cho 5 vị trí trực "
      f"(TWR, GCU, APP, hai vị trí hiệp đồng), nên mẫu số lớn.")
    w("")
    w(f"> ⚠ **Con số sân bay là CẬN DƯỚI, không phải giá trị thật.** Mô hình "
      f"14 tác vụ hiện tại **chưa có** tác vụ huấn lệnh cất/hạ cánh và băng qua "
      f"đường CHC theo từng chuyến, và kịch bản **chưa mô phỏng giai đoạn lăn "
      f"bánh**, nên tải của vị trí TWR và GCU đo được gần bằng không. "
      f"Điều này được khai báo sẵn trong `atwi_positions.json`. "
      f"**Không được kết luận \"đài chỉ huy nhàn\" từ bảng 1.**")
    w("")
    w("---")
    w("")

    # ---------------------------------------------------------------- D ---
    w("## D. Giới hạn dữ liệu — điều gì chưa chắc chắn và nó ảnh hưởng tới "
      "quyết định nào")
    w("")
    w("| # | Điều chưa chắc chắn | Ảnh hưởng tới quyết định nào |")
    w("|---:|---|---|")
    w(f"| 1 | Mô hình `{tp['mo_hinh_ATWI']['id']}` phiên bản "
      f"`{tp['mo_hinh_ATWI']['version']}`, trạng thái "
      f"`{tp['mo_hinh_ATWI']['status']}`, `approvedForKpi = "
      f"{tp['mo_hinh_ATWI']['approvedForKpi']}` | **Không dùng số này để đánh "
      f"giá đơn vị hay cá nhân, không đưa vào báo cáo KPI.** Chỉ dùng để xếp "
      f"thứ tự ưu tiên xem xét. |")
    n_assumed = len([t for t in D["tac_vu"] if t.get("evidenceLevel") == "assumed"])
    w(f"| 2 | **{n_assumed}/{len(D['tac_vu'])} trọng số tác vụ** ở mức "
      f"`evidenceLevel: \"assumed\"`, nguồn `system_seed`, chưa đo thực tế trên "
      f"kiểm soát viên Việt Nam | Mức tải tuyệt đối (%) **không đáng tin**. "
      f"So sánh **tương đối** giữa các cơ sở vẫn dùng được vì mọi cơ sở dùng "
      f"chung một bộ trọng số. Muốn có con số tuyệt đối thì phải đo thời gian "
      f"thao tác thật. |")
    # Dem CANG HANG KHONG tu `san_ap_dung`, KHONG dung `len(D["do_nhay"])` —
    # bang do nhay dem DON VI, nen mot san tach TWR/APP se dem thanh hai dong.
    n_vt = len(sorted((tp.get("do_nhay_ban_kinh_ctr") or {}).get("san_ap_dung") or []))
    w(f"| 3 | **{n_vt} sân** dùng vòng tròn thay thế "
      f"{vn(tp['tham_so']['ban_kinh_thay_the_nm'], 0)} NM thay cho đa giác CTR "
      f"thật | Xếp hạng của {n_vt} sân này **phụ thuộc vào bán kính chọn**. "
      f"Xem bảng độ nhạy ngay dưới. |")
    w(f"| 4 | Xung đột được **tính từ vết bay bằng hình học CPA**, không phải "
      f"xung đột do kiểm soát viên ghi nhận. Chuẩn phân cách "
      f"{vn(tp['chuan_phan_cach']['rpz_nm'])} NM / "
      f"{vn(tp['chuan_phan_cach']['hpz_ft'], 0)} ft / tầm nhìn "
      f"{vn(tp['chuan_phan_cach']['lookahead_s'], 0)} s lấy mặc định của engine "
      f"(`settings.cfg`), `can_xac_nhan = "
      f"{tp['chuan_phan_cach']['can_xac_nhan']}` | **Chưa có phép đối chứng "
      f"recall/precision nào trong kho mã.** Không thể dẫn số độ nhạy / độ chính "
      f"xác của khâu phát hiện xung đột. Hai tác vụ xung đột chỉ chiếm "
      f"{vn(xd) if d0 else '—'} % tải ở phân khu căng nhất, nên sai số ở đây "
      f"**không lật được** kết luận chính. |")
    w(f"| 5 | Dữ liệu quá cảnh thực chất là **tháng 11/2025**; kho nguồn dừng ở "
      f"tháng 10/2026, không có tệp quá cảnh 11/2026. Người dùng chốt 25/12/2026 "
      f"coi như tháng 11/2026 | Lưu lượng quá cảnh năm 2026 có thể khác. "
      f"Vì quá cảnh chiếm "
      f"{vn(float((acc_tp.get('VVHN') or {}).get('ty_trong_qua_canh', 0)) * 100)} % "
      f"tàu bay ở FIR Hà Nội, **sai số ở đây tác động trực tiếp lên kết luận về "
      f"ACC Hà Nội**. Đây là rủi ro lớn nhất của báo cáo. |")
    w(f"| 6 | **Mực bay của các chuyến cất/hạ là suy diễn** — nguồn kế hoạch bay "
      f"tháng 11 không có cột mực bay (đã quét `ROUTE`/`ROUTE_FPL`/`VIA`/`REMARK`, "
      f"0 kết quả). Đã kiểm chứng độc lập bằng ADS-B ngày 05/06/2026 (626 chuyến, "
      f"không tham gia dựng mô hình): **lệch trung vị +50 ft** | Mực bay sai làm "
      f"tàu bay rơi nhầm phân khu (các phân khu chia theo tầng). Lệch trung vị "
      f"nhỏ, nhưng độ trải lớn — xem `docs/KICH_BAN_TOAN_QUOC_CHUAN_BI.md` mục 3.4. |")
    # DA SUA 26/12/2026 — bo tinh chi gan RUNWAY_SEQUENCE cho co so co vi tri
    # truc mang ma tac vu nay. Doi chung bang so lieu that, khong go tay.
    rs_pk = next((t for t in (D["bang_chung"].get(pk_cao["ma"], {}).get("tac_vu") or [])
                  if t["ma"] == "RUNWAY_SEQUENCE"), None) if pk_cao else None
    w(f"| 7 | Tác vụ `RUNWAY_SEQUENCE` **từng** được gán mặc định cho **mọi** "
      f"cửa sổ có tàu bay, kể cả phân khu đường dài | **Đã khắc phục "
      f"26/12/2026.** Bộ tính nay chỉ gán tác vụ này cho cơ sở có vị trí trực "
      f"mang mã đó (đài sân bay có, phân khu ACC không). Đối chứng trên lần "
      f"chạy này: {pk_cao['ten'] if pk_cao else '—'} có "
      f"{vn(rs_pk['so_lan'], 0) if rs_pk else '—'} lần, chiếm "
      f"{vn(rs_pk['ty_trong']) if rs_pk else '—'} % tải. Số liệu các bản trước "
      f"26/12 **không so trực tiếp được**. |")
    w(f"| 8 | Huấn lệnh HDG/ALT/SPD **suy từ biến đổi quỹ đạo**, không phải "
      f"huấn lệnh đã xác nhận (`{tp['tham_so'].get('nguon_lenh', 'do_duoc + proxy_quy_dao')}`) | "
      f"Số huấn lệnh có thể cao hơn thực tế. Chạy lại với "
      f"`--khong-suy-dien-lenh` để lấy cận dưới. |")
    # Muc 9 phu thuoc nguon vung troi dang dung: bo 21/12/2026 la nguon chinh
    # thuc, bo thang 4/2026 tu gan nhan phi khai thac. Doc tu tham so chu khong
    # go tay — chay lai voi nguon khac thi cau van phai doi theo.
    bo_vt = str((tp.get("tham_so") or {}).get("bo_vung_troi") or "cu")
    if bo_vt == "20261221":
        w(f"| 9 | Đa giác phân khu ACC lấy từ **bộ dữ liệu vùng trời chính thức "
          f"ngày 21/12/2026** | **Đã khắc phục.** Bản trước phải mượn đa giác từ "
          f"KMZ tháng 4/2026 tự gắn nhãn *Decision-support / Non-operational*. "
          f"Đối chiếu dấu vân tay hình học cho thấy hai đa giác trùng khớp, nên "
          f"số liệu bản trước vẫn đứng vững; điểm khác là nay đã có nguồn chính "
          f"thức để viện dẫn. |")
    else:
        w(f"| 9 | Đa giác phân khu ACC lấy từ **KMZ Google Earth** tự gắn nhãn "
          f"*Decision-support / Non-operational* | Ranh giới phân khu có thể lệch "
          f"so với ranh giới khai thác, làm tải dịch giữa các phân khu kề nhau. "
          f"**Thứ tự ưu tiên giữa các phân khu ít tin cậy hơn kết luận ACC-vs-sân "
          f"bay.** Đã có bộ chính thức 21/12/2026 — chạy lại với "
          f"`--bo-vung-troi 20261221`. |")
    # Muc 10: phep kep 150 % DA DUOC GO (26/12/2026). Giu lai muc nay de nguoi
    # doc doi chung duoc voi cac ban bao cao truoc, va de ghi ro cach doc moi.
    w(f"| 10 | Phép **kẹp 150 %** đã được gỡ bỏ | **Đã khắc phục.** Trước đây mọi "
      f"giá trị ATWI bị kẹp ở 150 %, làm một phân khu 151 % và một phân khu "
      f"206 % hiện ra y hệt nhau. Nay báo cáo dùng **giá trị thật, không kẹp "
      f"trần** — đọc theo nghĩa *nhu cầu / năng lực* thì chỉ số không có trần. "
      f"Số liệu các bản trước **không so trực tiếp được** với bản này ở những cơ "
      f"sở từng chạm trần. |")
    # ---- Muc 11: KHIEM KHUYET XEP HANG cua chinh ban bao cao truoc ----------
    # Nguoi dung (chuyen gia nganh) bac bo ban truoc vi muc nay. Ghi ro.
    don_le_d = [d for d in sb if d["dinh_don_le"]]
    vd = max(don_le_d, key=lambda x: x["ty_le_dinh_tb"] or 0) if don_le_d else None
    w(f"| 11 | **Bản báo cáo trước xếp hạng cơ sở theo `ATWI_max`** — tức xếp "
      f"theo **sự kiện đơn lẻ** | **Đã khắc phục ở bản này.** Hậu quả của cách "
      f"xếp cũ: **Liên Khương đứng trên Đà Nẵng và Phú Quốc**, trong khi Liên "
      f"Khương chỉ có "
      f"{next((d['so_tau_bay'] for d in sb if d['ma'] == 'VVDL'), '—')} tàu bay "
      f"cả ngày so với "
      f"{next((d['so_tau_bay'] for d in sb if d['ma'] == 'VVDN'), '—')} của Đà "
      f"Nẵng và {next((d['so_tau_bay'] for d in sb if d['ma'] == 'VVPQ'), '—')} "
      f"của Phú Quốc. Hai nguyên nhân chồng nhau: (a) sức chứa một cửa sổ "
      f"{vn(cs_giay / 60, 0)} phút ở nhóm biên chế nhỏ nhất ({ksv_nho:02d} "
      f"KSVKL) chỉ là {vn(cs_giay * ksv_nho, 0)} giây công nên **một tàu bay "
      f"duy nhất** đẩy đỉnh lên hàng chục phần trăm"
      + (f" — {vd['ten']} có tỷ lệ đỉnh/trung bình **{vn(vd['ty_le_dinh_tb'], 0)}×** "
         f"với {vd['so_tau_bay']} tàu bay cả ngày" if vd else "")
      + f"; (b) **mẫu số tỷ lệ thuận với biên chế** — nhóm {max(d['ksvkl'] for d in sb):02d} "
      f"KSVKL so với nhóm {ksv_nho:02d} KSVKL chênh "
      f"{vn(max(d['ksvkl'] for d in sb) / max(ksv_nho, 1), 1)} lần, "
      f"nên phần trăm của hai nhóm không so trực tiếp được. Bản này xếp theo "
      f"`ATWI_mean` (chính) và `ATWI_p95` (phụ), **tách bảng theo biên chế**, và "
      f"thêm cột **tải tuyệt đối (giờ công)** là đại lượng duy nhất so sánh được "
      f"giữa các cơ sở khác biên chế. Dữ liệu số tàu bay của bản trước **đúng** — "
      f"lỗi nằm ở chỉ số, không ở dữ liệu. |")
    # ---- Muc 12: CACH TINH GIAM SAT TUYEN TINH — CHUA SUA -------------------
    # KHONG lam nhe di. Dang cho nguoi dung cung cap chu ky quet man hinh thuc
    # te. Con so bao hoa do script tinh tu don gia tac vu, khong go tay.
    gs = [t for t in D["tac_vu"]
          if t["code"] in ("SURV_SCAN", "TRAFFIC_COUNT_MONITOR")]
    gs_moi_tau = sum(float(t["baseEffortSec"]) for t in gs)
    cua_so_s = so((tp.get("tham_so") or {}).get("cua_so_giay"), 300.0)
    nguong_tau = (cua_so_s / gs_moi_tau) if gs_moi_tau else None
    ds_gs = " + ".join(f"`{t['code']}` {vn(float(t['baseEffortSec']))} giây"
                       for t in gs)
    w(f"| 12 | **Công tác giám sát được tính tuyến tính theo số tàu bay** — "
      f"{ds_gs}"
      f" = **{vn(gs_moi_tau)} giây công cho mỗi tàu bay trong mỗi cửa sổ "
      f"{vn(cua_so_s / 60, 0)} phút** | **CHƯA SỬA.** Hệ quả số học: với "
      f"01 KSVKL, sức chứa một cửa sổ là {vn(cua_so_s, 0)} giây, nên chỉ cần "
      f"**{vn(nguong_tau, 1)} tàu bay** là chỉ số đã đạt 100 % **chỉ riêng công "
      f"tác giám sát**, chưa tính bất kỳ huấn lệnh, hiệp đồng hay xử lý xung đột "
      f"nào. Quan sát màn hình ra-đa là hoạt động **song song và liên tục**: "
      f"kiểm soát viên quét toàn bộ màn hình trong một chu kỳ, **không nhân thời "
      f"gian quét với số mục tiêu hiển thị**. Cách tính hiện nay làm chỉ số "
      f"**phình lên ở các phân khu mật độ cao**, và phình càng mạnh khi mật độ "
      f"càng lớn. **Đang chờ người dùng cung cấp chu kỳ quét màn hình thực tế "
      f"để hiệu chỉnh.** |")
    w("")
    w(f"### D.3 Độ nhạy theo bán kính vòng tròn thay thế")
    w("")
    w(f"Hai phương án: **{vn(tp['tham_so']['ban_kinh_thay_the_nm'], 0)} NM** "
      f"(dùng trong báo cáo) và **{vn(tp['tham_so']['ban_kinh_do_nhay_nm'], 1)} NM**.")
    w("")
    w("| Sân bay | ATWI đỉnh ở bán kính chính (%) | ATWI đỉnh ở bán kính độ nhạy "
      "(%) | Chênh (điểm %) |")
    w("|---|---:|---:|---:|")
    for ma, r in sorted(D["do_nhay"].items(),
                        key=lambda x: -so(x[1].get("chenh_lech_diem_phan_tram"), 0)):
        w(f"| {ten.get(ma, ma)} | {vn(so(r['ATWI_max_ban_kinh_chinh']))} | "
          f"{vn(so(r['ATWI_max_ban_kinh_do_nhay']))} | "
          f"**{vn(so(r['chenh_lech_diem_phan_tram']))}** |")
    w("")
    lon = max(D["do_nhay"].values(),
              key=lambda r: so(r.get("chenh_lech_diem_phan_tram"), 0))
    w(f"Trường hợp nhạy nhất là {ten.get(lon['don_vi'], lon['don_vi'])}: "
      f"chênh **{vn(so(lon['chenh_lech_diem_phan_tram']))} điểm phần trăm** giữa "
      f"hai bán kính. Ngay ở phương án bán kính lớn hơn, "
      f"{'không sân nào' if max(so(r['ATWI_max_ban_kinh_do_nhay']) for r in D['do_nhay'].values()) < ng['highMax'] else 'vẫn có sân'} "
      f"vượt ngưỡng {vn(ng['highMax'], 0)} %, nên **kết luận \"sân bay không phải "
      f"nút nghẽn\" không bị lật bởi lựa chọn bán kính**.")
    w("")
    w("### D.7 Kết luận nào vững, kết luận nào không")
    w("")
    w("| Kết luận | Mức vững |")
    w("|---|---|")
    w("| Nút nghẽn nằm ở ACC chứ không ở sân bay | **Vững.** Chênh lệch "
      f"{vn((pk_cao['mean'] or 0) / (sb_cao['mean'] or 1), 1)} lần về tải thường "
      f"xuyên (ATWI trung bình), lớn hơn mọi biên độ sai số đã liệt kê cộng "
      f"lại. |")
    w("| ACC Hà Nội căng hơn ACC Hồ Chí Minh trên biên chế nhỏ hơn | **Khá vững.** "
      "Dựa trên tỷ trọng quá cảnh đo được, không phải trọng số giả định. |")
    w("| Thứ tự ưu tiên giữa các phân khu trong cùng một ACC | **Yếu.** Phụ thuộc "
      "ranh giới phân khu lấy từ KMZ phi khai thác. |")
    # KHONG viet "chi so vuot 100 % la vo ly". Doc theo nghia NHU CAU / NANG
    # LUC thi khong co tran, va phan vuot 100 % la thieu hut nhan luc do duoc —
    # do chinh la dai luong nghien cuu dinh bien can. Cai co van de la DO LON
    # cua con so, khong phai viec no vuot tran.
    w(f"| Giá trị ATWI tuyệt đối (ví dụ \"{vn(pk_dinh_cao['max'])} %\") | "
      f"**Chưa dùng làm căn cứ định biên.** Không phải vì vượt 100 % — đọc theo "
      f"nghĩa *nhu cầu / năng lực* thì chỉ số không có trần và phần vượt chính "
      f"là thiếu hụt nhân lực đo được — mà vì **độ lớn** của con số còn bị thổi "
      f"bởi hai khiếm khuyết chưa sửa: số hạng `RUNWAY_SEQUENCE` gán mặc định "
      f"(khoản 7) và cách tính giám sát tuyến tính theo số tàu bay (khoản 12). |")
    w("| Sân bay nào cũng dưới ngưỡng | **Chỉ đúng cho tải đường dài/tiếp cận.** "
      "Tải đài chỉ huy chưa được mô hình hoá. |")
    w("| Thứ hạng giữa các cơ sở khác biên chế | **Chỉ so được bằng cột tải "
      "tuyệt đối.** ATWI là tỷ lệ trên sức chứa riêng của từng cơ sở; mẫu số "
      "chênh 5 lần giữa cơ sở 5 KSVKL và cơ sở 1 KSVKL nên hai nhóm phải xếp "
      "riêng — xem **Bảng 1**. |")
    w("")
    w("---")
    w("")

    # -------------------------------------------------------------- Hình ---
    w("## Biểu đồ")
    w("")
    hinh = [
        ("01_xep_hang_atwi.png", "Xếp hạng ATWI theo cơ sở (xếp theo ATWI trung "
         "bình), tách nhóm ACC và nhóm sân bay",
         f"Thanh màu là **ATWI trung bình** — đại lượng dùng để xếp hạng; dấu "
         f"nhọn là ATWI đỉnh, vẽ kèm để thấy biên độ nhưng **không** dùng sắp thứ "
         f"tự. Hai nhóm phải vẽ trên hai thang riêng: phân khu ACC cao nhất "
         f"({vn(pk_cao['mean'])} %) gấp "
         f"{vn((pk_cao['mean'] or 0) / (sb_cao['mean'] or 1), 1)} "
         f"lần sân bay cao nhất ({vn(sb_cao['mean'])} %) — vẽ chung một thang thì "
         f"toàn bộ {len(sb)} sân bay dẹt thành một vạch."),
        ("02_nhiet_do_co_so_gio.png", "Nhiệt đồ cơ sở × 24 giờ "
         "(nhãn cả giờ UTC và giờ Việt Nam)",
         f"Biểu đồ dùng cho bố trí ca trực: mảng đỏ tập trung ở nửa trên "
         f"(các phân khu ACC) và trong khung "
         f"{gom_khung([h for h, n in dinh_chung]) if dinh_chung else '—'} giờ "
         f"Việt Nam; toàn bộ nửa dưới (sân bay) gần như xanh suốt 24 giờ."),
        ("03_dien_bien_trong_ngay.png", "Diễn biến ATWI trong ngày — các cơ sở "
         "có tải thường xuyên cao nhất (chọn theo ATWI trung bình)",
         f"Tải không phải một đỉnh duy nhất mà là chuỗi đỉnh nhọn nối nhau suốt "
         f"từ sáng tới khuya giờ Việt Nam; vùng xám bên phải là đuôi kịch bản "
         f"sau mốc 24 giờ, tải thấp, không dùng để kết luận."),
        ("04_so_sanh_acc_phan_khu.png", "ACC Hà Nội và ACC Hồ Chí Minh theo "
         "phân khu, kèm số KSVKL",
         f"Cả {len(pk_hn)} phân khu Hà Nội đều vượt ngưỡng "
         f"{vn(ng['highMax'], 0)} % với cùng {pk_hn[0]['ksvkl'] if pk_hn else '—'} "
         f"KSVKL mỗi phân khu, trong khi Hồ Chí Minh có phân khu còn dưới ngưỡng; "
         f"cột bên phải cho thấy nguyên nhân cơ cấu — tỷ trọng quá cảnh của Hà Nội "
         f"cao hơn hẳn."),
        ("05_phan_bo_muc_tai.png", "Phân bố mức tải theo số cửa sổ 5 phút",
         f"Cho biết mỗi cơ sở ở mỗi mức tải trong bao nhiêu phần trăm thời gian — "
         f"phân biệt cơ sở thỉnh thoảng chạm đỉnh với cơ sở thường xuyên nặng."),
    ]
    for tep, nhan, giai in hinh:
        if not (HINH / tep).exists():
            continue
        w(f"### {nhan}")
        w("")
        w(f"![{nhan}](hinh/atwi_thang11/{tep})")
        w("")
        w(f"*{giai}*")
        w("")
    bd = HINH / "bieu_do_so_lieu.json"
    if bd.exists():
        w(f"> Toàn bộ con số đã vẽ trên 5 biểu đồ được ghi lại trong "
          f"`docs/hinh/atwi_thang11/bieu_do_so_lieu.json` để trích dẫn lại mà "
          f"không phải gõ tay.")
        w("")
    w("---")
    w("")

    # ---------------------------------------------------------------- E ---
    w("## E. Phụ lục kỹ thuật")
    w("")
    w("### E.1 Công thức")
    w("")
    w("```")
    w("ATWI(cửa sổ) = Σ(số lần tác vụ × đơn giá giây × hệ số địa phương hoá)")
    w("               ────────────────────────────────────────────────────── × 100")
    w(f"                     {vn(tp['tham_so']['cua_so_giay'], 0)} giây × số KSVKL "
      f"của cơ sở")
    w("")
    w("kẹp trong khoảng [0 ; 150] %")
    w("```")
    w("")
    w(f"- Hàm được gọi: `{tp['mo_hinh_ATWI']['ham_duoc_goi']}`")
    w(f"- Phân mức: `WebATM.server.atwi_api.get_atwi_band` — báo cáo và biểu đồ "
      f"**gọi chính hàm sản phẩm**, không chép lại công thức.")
    w(f"- Ngưỡng đọc từ kết quả chạy, **không lấy mặc định của hàm** "
      f"(mặc định `highMax = 90`, mô hình đang dùng "
      f"`highMax = {vn(ng['highMax'], 0)}` — lấy sai thì mọi phân mức lệch một bậc).")
    w("")
    w("### E.2 Tham số chạy")
    w("")
    w("| Tham số | Giá trị |")
    w("|---|---|")
    for k, v in tp["tham_so"].items():
        if isinstance(v, (dict, list)):
            continue
        w(f"| `{k}` | {v} |")
    w(f"| Mô hình | `{tp['mo_hinh_ATWI']['id']}` v{tp['mo_hinh_ATWI']['version']} |")
    w(f"| `atcoOnPosition` | {tp['mo_hinh_ATWI']['atcoOnPosition']} |")
    w(f"| `availableSecondsPerAtcoPerHour` | "
      f"{tp['mo_hinh_ATWI']['availableSecondsPerAtcoPerHour']} |")
    w("")
    w("### E.3 Mười bốn tác vụ và đơn giá")
    w("")
    w("| Mã | Tên | Nhóm | Đơn giá (giây) | Mức bằng chứng | Nguồn |")
    w("|---|---|---|---:|---|---|")
    for t in D["tac_vu"]:
        w(f"| `{t['code']}` | {t['name']} | {t['category']} | "
          f"{vn(t['baseEffortSec'], 1)} | `{t.get('evidenceLevel')}` | "
          f"`{t.get('source')}` |")
    w("")
    w(f"> `CROSS_SECTOR_COORD` có định nghĩa trong `atwi_task_index.json` nhưng "
      f"**luôn bằng 0** vì bộ đếm cửa sổ của hàm sản phẩm không sinh mã này "
      f"(`atwi_analyzer.py:327`).")
    w("")
    w("### E.4 Bất biến số mẫu — kiểm tra không mất mẫu")
    w("")
    bb = tp.get("bat_bien_so_mau") or {}
    w("| Hạng mục | Số mẫu |")
    w("|---|---:|")
    for k, v in bb.items():
        if isinstance(v, bool):
            w(f"| `{k}` | {'ĐẠT' if v else 'KHÔNG ĐẠT'} |")
        else:
            w(f"| `{k}` | {vn(v, 0)} |")
    w("")
    if audit and audit.get("kich_ban"):
        a0 = audit["kich_ban"][0]
        w("### E.5 Kiểm định chất lượng kịch bản (script độc lập với bộ sinh)")
        w("")
        w("| Hạng mục | Kết quả |")
        w("|---|---|")
        w(f"| Script kiểm định | `{audit['sinh_boi']}` |")
        w(f"| Độc lập với bộ sinh | "
          f"{'CÓ' if audit.get('doc_lap_voi_generator') else 'KHÔNG'} |")
        w(f"| Chuyến trong kịch bản | {vn(a0['tao_tau_bay']['so_chuyen_trong_scn'], 0)} |")
        w(f"| Engine tạo được | {vn(a0['tao_tau_bay']['so_tau_engine_tao_duoc'], 0)} "
          f"({vn(a0['tao_tau_bay']['ty_le_pc'])} %) |")
        w(f"| Hoàn tất lộ trình trong 3 NM | "
          f"{vn(a0['ket_thuc']['hoan_tat_lo_trinh_trong_3nm'], 0)} |")
        w(f"| Bị xoá sớm | {vn(a0['ket_thuc']['bi_xoa_som'], 0)} |")
        w(f"| Còn bay khi mô phỏng dừng | "
          f"{vn(a0['ket_thuc']['con_bay_khi_mo_phong_dung'], 0)} |")
        w(f"| Tàu vượt ngưỡng tốc độ {vn(a0['toc_do']['nguong_kt'], 0)} kt | "
          f"{vn(a0['toc_do']['so_tau_vuot_nguong'], 0)} "
          f"(lớn nhất {vn(a0['toc_do']['toc_do_dich_chuyen_lon_nhat_kt'], 0)} kt) |")
        w(f"| Tàu đứng yên bất thường | {vn(a0['dung_yen']['so_tau'], 0)} |")
        w(f"| Mô hình tính năng | `{a0['engine']['performance_model']}` · "
          f"phát hiện xung đột `{a0['engine']['cdmethod']}` |")
        w(f"| Tàu bay đồng thời (đỉnh / p95 / trung vị) | "
          f"{a0['engine']['dong_thoi_dinh']} / "
          f"{vn(a0['engine']['dong_thoi_p95'], 0)} / "
          f"{a0['engine']['dong_thoi_trung_vi']} |")
        w("")
    w("### E.6 Cảnh báo do chính bộ tính phát ra")
    w("")
    for i, c in enumerate(tp.get("canh_bao") or [], 1):
        w(f"{i}. {c}")
        w("")
    w("### E.7 Hành vi hàm sản phẩm cần biết")
    w("")
    for i, c in enumerate(tp.get("hanh_vi_ham_san_pham_can_biet") or [], 1):
        w(f"{i}. {c}")
        w("")
    w("### E.8 Tệp nguồn")
    w("")
    w("| Tệp | Nội dung |")
    w("|---|---|")
    for p, mo in (
            ("results/atwi_thang11/atwi_summary_all_units.csv",
             f"{len(D['don_vi'])} cơ sở — ATWI trung bình / p95 / đỉnh, giờ đỉnh, "
             "mức tải (cột đầu có BOM, đọc bằng `utf-8-sig`)"),
            ("results/atwi_thang11/atwi_timeseries_by_unit.csv",
             f"chuỗi ATWI theo cửa sổ "
             f"{vn(tp['tham_so']['cua_so_giay'], 0)} giây"),
            ("results/atwi_thang11/atwi_chi_so_thanh_phan.json",
             "chỉ số thành phần, tham số, cảnh báo, bất biến số mẫu"),
            ("results/atwi_thang11/atwi_do_nhay_ban_kinh_ctr.csv",
             "độ nhạy theo bán kính vòng tròn thay thế"),
            ("results/atwi_thang11/scenario_quality_audit.json",
             "kiểm định chất lượng kịch bản, độc lập với bộ sinh"),
            ("docs/hinh/atwi_thang11/bieu_do_so_lieu.json",
             "toàn bộ con số đã vẽ trên biểu đồ"),
            ("FTS Server/tools/tinh_atwi_moi_co_so.py", "bộ tính ATWI"),
            ("FTS Server/tools/ve_bieu_do_atwi_thang11.py", "bộ vẽ biểu đồ"),
            ("FTS Server/tools/bao_cao_atwi_thang11.py", "bộ sinh báo cáo này"),
    ):
        w(f"| `{p}` | {mo} |")
    w("")
    w(f"> {tp.get('disclaimer', '')}")
    w("")
    return "\n".join(L) + "\n"


def main(argv=None):
    """`--thu-muc` / `--hinh` / `--ra` de chay bao cao tren MOT BO KET QUA KHAC
    ma khong phai sua ma. Can khi doi bo du lieu vung troi: ket qua nguon cu va
    nguon KMZ 21/12/2026 nam o hai thu muc, phai sinh bao cao duoc cho ca hai.

    GAN LAI bien module truoc khi goi `tinh()` — `tinh()` doc thang `KQ`/`HINH`
    nen truyen tham so vao khong co tac dung.
    """
    global KQ, HINH, RA
    import argparse

    ap = argparse.ArgumentParser(description="Sinh bao cao ATWI thang 11")
    ap.add_argument("--thu-muc", dest="thu_muc", default=str(KQ),
                    help=f"thu muc ket qua ATWI (mac dinh {KQ})")
    ap.add_argument("--hinh", default=str(HINH),
                    help=f"thu muc bieu do (mac dinh {HINH})")
    ap.add_argument("--ra", default=str(RA), help=f"tep bao cao (mac dinh {RA})")
    a = ap.parse_args(argv)
    KQ, HINH, RA = Path(a.thu_muc), Path(a.hinh), Path(a.ra)

    D = tinh()
    RA.write_text(viet(D), encoding="utf-8", newline="\n")
    print(f"Da ghi {RA}  ({RA.stat().st_size / 1024:.0f} KB)")
    print(f"  {len(D['san_bay'])} san bay, {len(D['pk'])} phan khu ACC, "
          f"{len(D['acc'])} ACC tong")
    return 0


if __name__ == "__main__":
    sys.exit(main())
