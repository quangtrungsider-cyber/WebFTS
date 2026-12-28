"""Route doc KET QUA DANH GIA ATWI NHIEU NGAY cho giao dien web.

VI SAO CO TEP NAY (27/12/2026)
-----------------------------
Ban bao cao Word giao Tong giam doc (`docs/ATWI_ASSESSMENT_THANG11.md` ->
`xuat_bao_cao_atwi_docx.py`) danh gia **46 co so** tren **30 ngay**, xep hang
theo `ATWI_mean`. Giao dien thi khong co man hinh nao cho ket qua do — trang
`AtwiWorkloadPage` chi co quan tri mo hinh va danh gia MOT ban ghi. Nguoi dung
27/12: "UI chua khop thi lam lai".

RANG BUOC SO MOT — KHONG TINH LAI, KHONG CHEP LAI CONG THUC
-----------------------------------------------------------
Moi con so o day lay tu `bao_cao_atwi_thang11.tinh()` — DUNG ham da sinh ra ban
Word. Khong chep lai phep gop, khong chep lai phan vi, khong lam tron kieu khac.

Ly do: phep gop 30 ngay co mot chi tiet rat de lam sai — ban ghi moi ngay dai
~30,4 gio (365 cua so) chu khong phai 24 gio, nen phai CAT o 86 400 s cho moi
ngay dong gop dung 288 cua so. Khong cat thi phan duoi cua ngay D trung voi
phan dau cua ngay D+1.

Da do duoc hau qua: `docs/hinh/atwi_thang11/bieu_do_so_lieu.json` (bo ve bieu
do) KHONG cat, nen `ATWI_mean` cua ACC Ha Noi — Phan khu 4 o do la **30,19 %**
trong khi ban Word ghi **40,37 %**. Hai con so lech 1,34 lan tren cung mot bo
du lieu. Neu giao dien doc tep bieu do cho tien thi se hien 30,19 % canh mot
ban bao cao in ra 40,37 % — dung kieu lech ma khong ai truy duoc nguon.

=> Giao dien doc `tinh()`. Tep `bieu_do_so_lieu.json` chi duoc dung cho DUY
NHAT mot viec: lay ban do ten tieng Viet cua 46 co so (`ten_co_so`), va viec do
chinh `tinh()` da lam san.

CACHE
-----
`tinh()` mat ~7 giay (doc 30 x 16k dong CSV). Ket qua duoc giu lai theo dau van
tay thu muc ket qua (duong dan + mtime + kich thuoc cua tung tep CSV), nen chay
lai bo tinh la cache tu het han — khong can khoi dong lai may chu.
"""
from __future__ import annotations

import importlib.util
import sys
import threading
from pathlib import Path

from flask import jsonify

from .auth_manager import require_permission

GOC = Path(__file__).resolve().parent.parent.parent
KQ_THANG11 = GOC / "results" / "atwi_thang11"
TOOLS = GOC / "FTS Server" / "tools"

#: Gio Viet Nam = UTC + 7. Khoa cua `dinh_tung_gio` / `ty_le_vuot_tung_gio` do
#: `tinh()` tra ve la GIO VIET NAM (xem `gio_dinh` trong bao_cao_atwi_thang11).
LECH_VN = 7

#: Hau to nhanh vi tri truc trong san bay do `tinh_atwi_moi_co_so.py` sinh ra.
NHANH = ("TWR", "APP")

_khoa_cache: tuple | None = None
_gia_tri_cache: dict | None = None
_khoa_lock = threading.Lock()


def _nap_bo_bao_cao():
    """Nap `bao_cao_atwi_thang11` — nap TRE, trong ham, khong nap o dau tep.

    Bo bao cao lai `import WebATM.server.atwi_api` o dau tep cua no (de dung
    `get_atwi_band`). Nap o dau tep nay se thanh vong tron. Nap trong ham thi
    luc do `WebATM.server.*` da nam tron trong `sys.modules`.

    Thu muc `FTS Server/tools` co KHOANG TRANG trong ten nen khong phai goi
    package; nap bang duong dan tep that.
    """
    if "bao_cao_atwi_thang11" in sys.modules:
        return sys.modules["bao_cao_atwi_thang11"]
    for p in (str(GOC), str(TOOLS)):
        if p not in sys.path:
            sys.path.insert(0, p)
    tep = TOOLS / "bao_cao_atwi_thang11.py"
    spec = importlib.util.spec_from_file_location("bao_cao_atwi_thang11", tep)
    if spec is None or spec.loader is None:
        raise ImportError(f"Khong nap duoc bo bao cao ATWI: {tep}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["bao_cao_atwi_thang11"] = mod
    spec.loader.exec_module(mod)
    return mod


def _dau_van_tay(base: Path) -> tuple:
    """Dau van tay cua bo ket qua: (duong dan, mtime, kich thuoc) moi tep CSV.

    Dung mtime + kich thuoc chu khong chi dem thu muc: chay lai bo tinh tren
    CUNG so ngay van phai lam cache het han.
    """
    if not base.is_dir():
        return ()
    ra = []
    for p in sorted(base.rglob("atwi_*.csv")):
        try:
            st = p.stat()
        except OSError:
            continue
        ra.append((str(p.relative_to(base)), int(st.st_mtime_ns), st.st_size))
    return tuple(ra)


def _mang_24(d, lam_tron=2) -> list:
    """{gio_vn: gia_tri} -> mang 24 phan tu theo gio Viet Nam 0..23.

    Khoa cua dict co the la int (tu `defaultdict`) hoac str (sau mot vong
    JSON), nen tra ca hai. Gio khong co du lieu de `None` chu KHONG de 0 —
    "khong do duoc" va "do duoc bang khong" la hai chuyen khac nhau.
    """
    d = d or {}
    ra = []
    for h in range(24):
        v = d.get(h, d.get(str(h)))
        ra.append(round(float(v), lam_tron) if v is not None else None)
    return ra


def _lam_tron(v, nd=2):
    return round(float(v), nd) if v is not None else None


def _mot_don_vi(u: dict, ds_ngay: list[str], co_nhanh: set[str]) -> dict:
    """Mot dong cua bang xep hang, lay nguyen tu `tinh()['don_vi'][ma]`."""
    ma = u["ma"]
    goc, nhanh = ma, None
    if "-" in ma and ma.split("-", 1)[1] in NHANH:
        goc, nhanh = ma.split("-", 1)
    return {
        "ma": ma,
        "ten": u.get("ten") or ma,
        "loai": u.get("loai"),
        # Nhanh vi tri truc: `nhanh_cua` tro ve dong GOP cua san bay. Dong gop
        # `<ICAO>` KHONG phai don vi la — khong duoc cong voi hai nhanh cua no.
        "nhanh": nhanh,
        "nhanh_cua": goc if nhanh else None,
        "co_nhanh": ma in co_nhanh,
        "ksvkl": u.get("ksvkl"),

        # --- chi so chinh: xep hang theo `mean`, KHONG theo `max` ---
        "mean": _lam_tron(u.get("mean")),
        "p95": _lam_tron(u.get("p95")),
        "max": _lam_tron(u.get("max")),
        "muc": u.get("muc"),
        # Canh bao "dinh la su kien don le": max/mean > 10.
        "ty_le_dinh_tb": _lam_tron(u.get("ty_le_dinh_tb"), 1),
        "dinh_don_le": bool(u.get("dinh_don_le")),

        # --- tai tuyet doi: dai luong DUY NHAT so sanh duoc giua cac co so co
        # bien che khac nhau; `so_tau_bay` de ngay canh de doi chieu ---
        "tai_gio": _lam_tron(u.get("tai_gio"), 1),
        "so_tau_bay": u.get("so_tau_bay"),

        # --- quy ra nhan luc (co so quy doi la p95) ---
        "ksvkl_can_thiet": _lam_tron(u.get("ksvkl_can_thiet")),
        "ksvkl_can_thiet_tb": _lam_tron(u.get("ksvkl_can_thiet_tb")),
        "thieu_hut_vi_tri": _lam_tron(u.get("thieu_hut_vi_tri")),

        # --- thoi diem dinh ---
        "gio_dinh_utc": u.get("gio_dinh_utc") or None,
        "gio_dinh_vn": u.get("gio_dinh_vn") or None,
        "dong_thoi_dinh": u.get("dong_thoi_dinh"),
        "cat_ha_dinh": u.get("cat_ha_dinh"),

        # --- phan bo ca thang (mau so lich 288 x so ngay) ---
        "ty_le": {
            "normal": _lam_tron(u.get("ty_le_normal")),
            "watch": _lam_tron(u.get("ty_le_watch")),
            "high": _lam_tron(u.get("ty_le_high")),
            "critical": _lam_tron(u.get("ty_le_critical")),
        },
        "ty_le_vuot": _lam_tron(u.get("ty_le_vuot")),
        "so_cua_so": {
            "normal": u.get("cs_normal"), "watch": u.get("cs_watch"),
            "high": u.get("cs_high"), "critical": u.get("cs_critical"),
            "tong": u.get("cs_tong"),
        },
        "ngay_critical": u.get("ngay_critical"),
        "ngay_high": u.get("ngay_high"),
        "ngay_vuot": u.get("ngay_vuot"),
        "so_ngay_do": u.get("so_ngay_do"),
        "mean_ngay_min": _lam_tron(u.get("mean_ngay_min")),
        "mean_ngay_max": _lam_tron(u.get("mean_ngay_max")),
        "dinh_ngay_min": _lam_tron(u.get("dinh_ngay_min")),
        "dinh_ngay_max": _lam_tron(u.get("dinh_ngay_max")),
        "ngay_dinh_cao_nhat": u.get("ngay_dinh_cao_nhat") or None,

        # --- nhiet do co so x 24 gio (khoa = GIO VIET NAM) ---
        # `dinh_tung_gio`       : gio nao TUNG cang nhat (dinh cua gio do)
        # `ty_le_vuot_tung_gio` : gio nao THUONG XUYEN vuot nguong — day moi la
        #                         cot dung de xep ca truc
        "dinh_tung_gio": _mang_24(u.get("dinh_tung_gio")),
        "ty_le_vuot_tung_gio": _mang_24(u.get("ty_le_vuot_tung_gio"), 1),
        "gio_vuot_thuong_xuyen": sorted(u.get("gio_vuot_thuong_xuyen") or []),
        "gio_vuot_khung": u.get("gio_vuot_khung") or None,

        # --- dien bien nhieu ngay (xep theo `meta.ds_ngay`) ---
        "mean_theo_ngay": [_lam_tron((u.get("mean_theo_ngay") or {}).get(n))
                           for n in ds_ngay],
        "dinh_theo_ngay": [_lam_tron((u.get("dinh_theo_ngay") or {}).get(n))
                           for n in ds_ngay],

        # --- xuat xu va do chac chan ---
        "nguon_ranh_gioi": u.get("nguon_ranh_gioi") or None,
        "ban_kinh_ctr_NM": _lam_tron(u.get("ban_kinh"), 1),
        "can_xac_nhan": bool(u.get("can_xac_nhan")),
        # Co so khong do duoc van PHAI co dong trong bang, o so de TRONG (None)
        # kem ly do — bien mat im lang la kieu hong kho phat hien nhat.
        "ly_do_khong_do_duoc": u.get("ly_do_khong_do_duoc") or None,
        "ma_ban_ghi": u.get("ma_ban_ghi") or None,
    }


def _dung_payload() -> dict:
    B = _nap_bo_bao_cao()
    D = B.tinh()

    ds_ngay: list[str] = list(D.get("ds_ngay") or [])
    don_vi_goc: dict = D.get("don_vi") or {}

    # San bay co tach nhanh vi tri truc: dong `<ICAO>` cua no la dong GOP.
    co_nhanh = {ma.split("-", 1)[0] for ma in don_vi_goc
                if "-" in ma and ma.split("-", 1)[1] in NHANH}

    don_vi = [_mot_don_vi(u, ds_ngay, co_nhanh)
              for u in don_vi_goc.values()]
    # Xep theo ATWI TRUNG BINH giam dan — KHONG theo dinh. Co so khong do duoc
    # xuong cuoi thay vi bi coi nhu 0.
    don_vi.sort(key=lambda r: (r["mean"] is None,
                               -(r["mean"] or 0.0),
                               -(r["p95"] or 0.0),
                               -(r["max"] or 0.0)))

    mh = (D.get("tp") or {}).get("mo_hinh_ATWI") or {}
    cua_so_ngay = getattr(B, "CUA_SO_TRONG_NGAY", 288)
    so_ngay = int(D.get("so_ngay") or 0)

    return {
        "meta": {
            "bo_cuc": D.get("bo_cuc"),
            "nhan_ky": D.get("nhan_ky"),
            "so_ngay": so_ngay,
            "ds_ngay": ds_ngay,
            "ngay_tham_chieu": D.get("ngay_tham_chieu"),
            "moc_dau": str(D.get("moc_dau") or "") or None,
            "moc_cuoi": str(D.get("moc_cuoi") or "") or None,
            # Mau so cua MOI ty le phan bo la mau so LICH (288 x so ngay), khong
            # phai so cua so thuc co — lay mau so thuc thi co so vang khach se
            # co ty le khong so sanh duoc voi co so khac.
            "cua_so_trong_ngay": cua_so_ngay,
            "mau_so_lich": cua_so_ngay * so_ngay if so_ngay else None,
            "so_cua_so_thuc_te": D.get("so_cua_so"),
            "lech_gio_vn": LECH_VN,
            "nguong": D.get("ng") or {},
            "nguong_dinh_don_le": getattr(B, "NGUONG_DINH_DON_LE", 10.0),
            "ty_le_gio_thuong_xuyen": getattr(B, "TY_LE_GIO_THUONG_XUYEN", 0.2),
            "mo_hinh": {
                "id": mh.get("id"), "version": mh.get("version"),
                "status": mh.get("status"),
                "approvedForKpi": bool(mh.get("approvedForKpi")),
                "atcoOnPosition": mh.get("atcoOnPosition"),
                "availableSecondsPerAtcoPerHour":
                    mh.get("availableSecondsPerAtcoPerHour"),
            },
            "disclaimer": (D.get("tp") or {}).get("disclaimer"),
            "canh_bao_gop": list(D.get("canh_bao_gop") or []),
            "sinh_luc": (D.get("tp") or {}).get("sinh_luc"),
            "nguon_bao_cao": "docs/ATWI_ASSESSMENT_THANG11.md",
            "so_don_vi": len(don_vi),
            # So don vi LA = tong tru cac dong gop cua san bay co tach nhanh.
            "so_don_vi_la": len(don_vi) - len(co_nhanh),
        },
        # Nhom bien che: khong xep chung co so 2 KSVKL voi co so 6 KSVKL — mau
        # so cua ATWI chenh dung 3 lan nen hai cot phan tram khong so sanh duoc.
        "nhom_bien_che": [
            {"ksvkl": int(k), "ma": [x["ma"] for x in v]}
            for k, v in (D.get("nhom_bien_che") or {}).items()
        ],
        "don_vi": don_vi,
    }


def lay_danh_gia_nhieu_ngay() -> dict:
    """Payload danh gia nhieu ngay, co cache theo dau van tay thu muc ket qua."""
    global _khoa_cache, _gia_tri_cache
    khoa = _dau_van_tay(KQ_THANG11)
    with _khoa_lock:
        if _gia_tri_cache is not None and _khoa_cache == khoa:
            return _gia_tri_cache
    # Tinh NGOAI khoa: `tinh()` mat ~7 giay, giu khoa suot thoi gian do se chan
    # moi yeu cau khac. Hai yeu cau cung luc thi tinh hai lan — chap nhan duoc,
    # ket qua nhu nhau.
    gt = _dung_payload()
    with _khoa_lock:
        _khoa_cache, _gia_tri_cache = khoa, gt
    return gt


def register_atwi_assessment_routes(app):
    """Dang ky route danh gia ATWI nhieu ngay."""

    @app.route("/api/atwi/assessment/thang11", methods=["GET"])
    @require_permission("atwi.read")
    def get_atwi_assessment_thang11():
        try:
            if not KQ_THANG11.is_dir():
                return jsonify({
                    "error": "Chua co ket qua danh gia ATWI nhieu ngay.",
                    "duong_dan": str(KQ_THANG11.relative_to(GOC)),
                }), 404
            return jsonify(lay_danh_gia_nhieu_ngay()), 200
        except Exception as e:  # noqa: BLE001
            return jsonify({"error": str(e)}), 500
