"""Kiểm LỚP ĐIỀU HÀNH của plugin KSVKL ảo `webfts_atc` (Milestone 1, phần 2/3).

Mọi phép đo về hành vi đều lấy từ **vết mô phỏng thật**: chạy engine headless với
kịch bản ứng suất `VVLT-V41-STRESS-DOVIN-CONGESTION`, lấy mẫu `lat/lon/alt/gs/
cas/hdg` mỗi giây, rồi **tự tính lại** cự ly, chênh cao, độ lệch trục. Không có
phép kiểm nào đọc biến nội bộ của plugin để kết luận về hành vi — nhật ký huấn
lệnh chỉ dùng để trả lời câu hỏi "cơ chế nào đã được kích hoạt", còn hệ quả của
nó thì đo từ vết.

    python -m pytest tests/test_webfts_atc_control.py -q

Ba lượt chạy mô phỏng (RULE_ONLY @DTMULT 1, RULE_ONLY @DTMULT 20, SHADOW) mất
khoảng 4–5 phút; chúng dùng chung một fixture phạm vi session.
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
import subprocess
import sys

import pytest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FTS = os.path.join(_REPO, "FTS Server")
_PLUGIN = os.path.join(_FTS, "bluesky", "plugins", "webfts_atc")
_CONFIGS = os.path.join(_PLUGIN, "configs")

pytest.importorskip("numpy")
if not os.path.isdir(os.path.join(_FTS, "bluesky")):
    pytest.skip("Không tìm thấy engine Vatm-Engine", allow_module_level=True)

if _FTS not in sys.path:
    sys.path.insert(0, _FTS)

from bluesky.plugins.webfts_atc import config as vatc_config  # noqa: E402
from bluesky.plugins.webfts_atc import control_params as cp  # noqa: E402
from bluesky.plugins.webfts_atc import traffic_view as tv  # noqa: E402
from bluesky.plugins.webfts_atc.airport_model import AirportModel  # noqa: E402
from bluesky.plugins.webfts_atc.aman_sequencer import (  # noqa: E402
    AmanSequencer,
    DauVaoAman,
    MaTranNhieuDong,
)
from bluesky.plugins.webfts_atc.control_params import (  # noqa: E402
    GS_CHOT_DANH_DINH_KT,
)
from bluesky.plugins.webfts_atc.entry_deconfliction import (  # noqa: E402
    TachTangVao,
)
from bluesky.plugins.webfts_atc.holding_stack import (  # noqa: E402
    MUC_DAY_TMC_FT,
    MUC_SAN_CONG_BO_FT,
    MUC_TRAN_TMC_FT,
    HoldingStack,
)

TEN_KICH_BAN = "Kich_ban_TSN-LT_NEW/VVLT-V41-STRESS-DOVIN-CONGESTION"
T_KET_THUC_S = 7200.0

#: Cửa sổ loại trừ ở đầu lượt chạy — 5 chuyến xuất hiện cùng lúc tại giây 0 nên
#: vài giây đầu là trạng thái khởi tạo, chưa phải kết quả điều hành (đề bài:
#: "0 LOS **sau giây thứ 5**").
T_BO_QUA_DAU_S = 5.0

#: Chỉ xét luật cứng TC-20 trong phạm vi khu vực tiếp cận ARR LT. Lấy 40 NM vì
#: cửa vào LT-GA01 (TEGAR) cách ngưỡng 23R 36,5 NM, nên 40 NM bao trọn cấu trúc
#: IAF→IF→chót mà ARR LT điều hành. Ngoài đó là STAR dưới quyền TMC/ACC, và
#: chính DOVIN nằm 18 NM phía BẮC trục kéo dài — đó là hình học công bố, không
#: phải vi phạm.
PHAM_VI_TRUC_NM = 40.0

#: Dung sai cho phép lệch về phía Bắc trong phạm vi trên. Đoạn rẽ fly-by tại IF
#: cắt góc nên tàu bay lướt qua trục vài phần mười NM.
DUNG_SAI_BAC_NM = 1.5

LOS_NM = cp.M5_LOS_NM
LOS_FT = cp.M5_LOS_FT

#: Phân cách nhỏ nhất đo được giữa hai tàu bay còn bay, dùng để báo cáo biên an
#: toàn thực tế chứ không chỉ "không có LOS".
BIEN_PHAN_CACH_TOI_THIEU_NM = 3.0

R_NM = 3440.065


# ---------------------------------------------------------------------------
# hình học — tự tính lại, không gọi lại mã của plugin
# ---------------------------------------------------------------------------


def cu_ly(a: tuple[float, float], b: tuple[float, float]) -> float:
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp = p2 - p1
    dl = math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_NM * math.asin(min(1.0, math.sqrt(h)))


def phuong_vi(a: tuple[float, float], b: tuple[float, float]) -> float:
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360.0


@pytest.fixture(scope="session")
def quy_tac() -> dict:
    with open(os.path.join(_CONFIGS, "lt_tsn_v41_rules.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def lo_diem() -> dict:
    with open(
        os.path.join(_CONFIGS, "lt_tsn_v41_waypoints.json"), encoding="utf-8"
    ) as f:
        return json.load(f)["lo_diem"]


@pytest.fixture(scope="session")
def truc_23r(quy_tac) -> dict:
    n = quy_tac["san_bay"]["VVLT"]["nguong_chc"]["23R"]
    return {
        "diem": (n["lat"], n["lon"]),
        "huong_vao": float(n["huong_thuc_deg"]),
        "truc_ra": (float(n["huong_thuc_deg"]) + 180.0) % 360.0,
        "cao_do_ft": n["cao_do_m"] * 3.280839895,
    }


def lech_nam_nm(truc: dict, p: tuple[float, float]) -> float:
    """Độ lệch so với trục 23R kéo dài; dương = phía NAM, âm = phía BẮC."""
    d = cu_ly(truc["diem"], p)
    brg = phuong_vi(truc["diem"], p)
    # Pháp tuyến "Nam" của trục ra 054,07° là hướng 144,07° (thành phần Bắc âm),
    # tức là bên PHẢI của trục ra → dấu +1.
    return d * math.sin(math.radians(brg - truc["truc_ra"]))


# ---------------------------------------------------------------------------
# chạy mô phỏng headless
# ---------------------------------------------------------------------------

_MA_CHAY = r"""
import json, os, sys
sys.path.insert(0, os.environ["FTS_DIR"])
import bluesky as bs

T_END = float(os.environ["T_END"])
MODE = os.environ.get("MODE", "")
DTM = os.environ.get("DTM", "")
# San bay cho `VATC_ON` (VVLT mac dinh) va danh sach khu vuc quan su bat sau do.
# Hai bien nay them 29/12/2026 de kiem lop tranh SUA tren CHINH khung do nay,
# thay vi dung mot vong chay rieng — xem ghi chu ve DOI_WP ben duoi.
SAN = os.environ.get("SAN", "VVLT")
FUA = os.environ.get("FUA", "")
VUNG = os.environ.get("VUNG", "")
# Lo lenh stack THEM VAO, dang JSON: [[lenh tick 1], [lenh tick 2], ...]. Lo thu
# i phat o t >= 3.2 + i, tuc MOI LO MOT TICK — `CRE` va `ADDWPT` cua cung mot
# chiec KHONG duoc gop: `bs.stack.stack` chi xep hang. Dung de them tau bay DI /
# QUA CANH vao mot kich ban san co thay vi phai sinh them tep `.scn`.
THEM = json.loads(os.environ.get("THEM", "[]") or "[]")
import bluesky.plugins.webfts_atc as pkg0

bs.init(mode="sim", detached=True)
bs.stack.stack("IC " + os.environ["SCN"])
bs.sim.op()
da_ghi_de = da_nap = da_fua = False
so_lo_da_them = 0
mau, nl, loi = {}, 0.0, ""
# Theo doi trang thai lo trinh cua MOT tau bay. Tat mac dinh: bat bang bien moi
# truong DOI_WP=<callsign>. Dat trong CHINH vong lay mau nay thay vi dung mot
# vong lap do rieng — bon lan truoc da chung minh vong lap rieng cho ket qua
# khac, roi ca bon lan deu do oan cho thu dang duoc do.
DOI_WP = os.environ.get("DOI_WP", "").upper()
wp_vet, wp_cuoi = [], None
while bs.sim.simt < T_END:
    try:
        bs.sim.step()
    except Exception as e:
        loi = "%s: %s @t=%s" % (type(e).__name__, e, bs.sim.simt)
        break
    t = float(bs.sim.simt)
    # Ghi đè chế độ / DTMULT sau khi lô lệnh giây 0 của kịch bản đã chạy, nhưng
    # TRƯỚC tick 1 Hz đầu tiên (t = 1,0 s) — nếu đặt trước `bs.sim.op()` thì dòng
    # `DTMULT 1` / `VATC_ON ... RULE_ONLY` của kịch bản sẽ ghi đè ngược lại.
    if not da_nap and t >= 0.2:
        # Kich ban doi chung (vi du TSNLT-S0-VVR19ON-1H) KHONG co dong
        # `PLUGIN LOAD WEBFTS_ATC`. Nap o day thay vi sua kich ban: nhung tep do
        # la MOC DOI CHUNG hien hanh, them lenh vao la hong vai tro doi chung.
        da_nap = True
        import bluesky.plugins.webfts_atc as _pkg
        if _pkg.WebftsAtc.instance() is None:
            bs.stack.stack("PLUGIN LOAD WEBFTS_ATC")
        if DTM:
            bs.stack.stack("DTMULT %s" % DTM)
    # BA LO LENH, BA TICK KHAC NHAU — khong gop lai duoc. `bs.stack.stack` chi
    # XEP HANG, nen `VATC_ON` phat cung tick voi `PLUGIN LOAD` se chay khi plugin
    # chua co; va `VATC_FUA` phat cung tick voi `VATC_ON` thi mat trang thai vi
    # `VATC_ON` dung lai AppController va nap lai so vung tu dau.
    if not da_ghi_de and t >= 1.2:
        da_ghi_de = True
        if MODE:
            bs.stack.stack("VATC_ON %s,%s,,C2" % (SAN, MODE))
    if not da_fua and t >= 2.2:
        da_fua = True
        for _z in [z for z in FUA.split(",") if z]:
            bs.stack.stack("VATC_FUA %s,ON" % _z)
        # VUNG DAT TAY — do thang vao so vung nguy hiem.
        # Vi sao phai co: KHONG mot vung P/R/D nao trong kho cat mach DOVIN cua
        # kich ban nay (da do: VVR19 gan nhat con cach 7,6 NM), nen bat mot vung
        # that KHONG kiem duoc lop tranh. Day la do ket noi M3 <-> bo giai, con
        # hinh hoc da co bai kiem rieng tren da giac VVD32 that.
        # DANG: "lat,lon,ban_kinh_nm[,loai[,tran_fl[,san_ft]]]".
        # Ba truong dau la dang CU va giu nguyen hanh vi cu (PRD, tran FL400,
        # san 0 ft). Bon truong tro len de kiem dai cao do that: ma vung doi
        # theo LOAI (`CB-TEST` / `TEST01`) vi `them_cb` suy hang P/R/D tu ma, va
        # nhan nhat ky (`WX_AVOID` / `MIL_AVOID`) suy tu `loai`.
        if VUNG:
            _p = VUNG.split(",")
            _la, _lo, _r = (float(x) for x in _p[:3])
            _loai = (_p[3].strip().upper() if len(_p) > 3 and _p[3].strip()
                     else "PRD")
            _tran = float(_p[4]) if len(_p) > 4 and _p[4].strip() else 400.0
            _san = float(_p[5]) if len(_p) > 5 and _p[5].strip() else 0.0
            _e = pkg0.WebftsAtc.instance()
            if _e is not None and _e.controller is not None:
                _e.controller.vung_nguy_hiem.them_cb(
                    "CB-TEST" if _loai == "CB" else "TEST01",
                    _la, _lo, _r, tran_fl=_tran, san_ft=_san, t_sim=t,
                    loai=_loai,
                )
    # LO LENH THEM VAO — MOI LO MOT TICK. Dem theo SO LO DA PHAT chu khong theo
    # `int(t)`: voi DTMULT > 1 thi `t` nhay hon 1 moi buoc nen chia theo thoi
    # gian se bo qua lo o giua.
    if so_lo_da_them < len(THEM) and t >= 3.2 + so_lo_da_them:
        for _c in THEM[so_lo_da_them]:
            bs.stack.stack(_c)
        so_lo_da_them += 1
    if t >= nl:
        nl += 1.0
        for i, a in enumerate(bs.traf.id):
            mau.setdefault(a, []).append((
                round(t, 2),
                round(float(bs.traf.lat[i]), 7),
                round(float(bs.traf.lon[i]), 7),
                round(float(bs.traf.alt[i]) * 3.280839895, 1),
                round(float(bs.traf.gs[i]) / 0.514444, 2),
                round(float(bs.traf.cas[i]) / 0.514444, 2),
                round(float(bs.traf.hdg[i]), 1),
            ))
        if DOI_WP:
            if DOI_WP in bs.traf.id:
                from bluesky.traffic.route import Route
                _r = Route._routes.get(DOI_WP)
                if _r is not None:
                    _j = _r.iactwp
                    _ten = _r.wpname[_j] if 0 <= _j < len(_r.wpname) else "?"
                    _k = bs.traf.id.index(DOI_WP)
                    wp_cuoi = {
                        "t": round(t, 2), "iactwp": int(_j),
                        "so_wp": len(_r.wpname), "ten_wp": _ten,
                        "alt_ft": round(float(bs.traf.alt[_k]) * 3.280839895, 1),
                        "gs_kt": round(float(bs.traf.gs[_k]) / 0.514444, 1),
                        "lnav": bool(bs.traf.swlnav[_k]),
                        "swlastwp": bool(bs.traf.actwp.swlastwp[_k]),
                        "vnav": bool(bs.traf.swvnav[_k]),
                        "con_lai": _r.wpname[_j + 1:_j + 4],
                    }
                    wp_vet.append(wp_cuoi)
            elif wp_cuoi is not None and not wp_cuoi.get("da_xoa"):
                # Tau bay vua bien mat: ghi lai mau CUOI CUNG truoc do. Day la
                # thong tin quyet dinh — no cho biet lo trinh con bao nhieu diem
                # vao luc engine xoa.
                wp_cuoi["da_xoa"] = True
                wp_cuoi["t_xoa"] = round(t, 2)

import bluesky.plugins.webfts_atc as pkg
from bluesky.traffic.route import Route
e = pkg.WebftsAtc.instance()
# Plugin khong nap duoc thi VAN ghi vet: thieu tep vet thi `_chay` chi bao
# "khong sinh vet" mà giau mat nguyen nhan — da mat mot luot chay vi chuyen do.
json.dump({
    "mau": mau,
    "loi": loi,
    "t_cuoi": float(bs.sim.simt),
    "dtmult": float(bs.sim.dtmult),
    "khong_co_plugin": e is None,
    "che_do": e.che_do if e else "",
    "enabled": bool(e.enabled) if e else False,
    "loi_cuoi": e.loi_cuoi if e else "plugin khong nap duoc",
    "ban_ghi": [b.thanh_dict() for b in e.logger.ban_ghi] if e else [],
    # Anh chup so vung nguy hiem + ghi chu cua tung tau bay. Thieu hai thu nay
    # thi "0 lenh tranh" khong phan biet duoc: so vung rong / mach khong bi chan
    # / bi chan nhung cong chan tu choi. Da mat mot luot chay vi thieu chung.
    "vung": (e.controller.vung_nguy_hiem.trang_thai()
             if e and e.controller else {}),
    "ghi_chu_tt": ({k: v.ghi_chu for k, v in e.controller._tt.items() if v.ghi_chu}
                   if e and e.controller else {}),
    "wp_vet": wp_vet[-40:],
    "wp_cuoi": wp_cuoi,
    # Bo dem cua lop tranh vung NGOAI luong den. Chi de giai trinh "co chay hay
    # khong" — ket luan ve hanh vi van do tu `mau`.
    "tranh_di": ({"so_lan_tranh": e.controller.tranh_di.so_lan_tranh,
                  "so_lan_nhap_lai": e.controller.tranh_di.so_lan_nhap_lai,
                  "dang_tranh": sorted(e.controller.tranh_di._dang_tranh)}
                 if e and e.controller else {}),
    # Mach bay (ten lo diem) cua tung tau bay o giay CUOI. Thieu cai nay thi
    # "chiec nay khong phai ARR" chi la loi khang dinh suong.
    "mach_cuoi": {a: list(Route._routes[a].wpname)
                  for a in bs.traf.id if Route._routes.get(a) is not None}
    if bs.traf.id else {},
}, open(os.environ["OUT"], "w", encoding="utf-8"), ensure_ascii=False)
"""


def _chay(
    tmp: str,
    ten: str,
    mode: str = "",
    dtmult: str = "",
    scn: str = TEN_KICH_BAN,
    t_end: float = T_KET_THUC_S,
    doi_wp: str = "",
    san: str = "VVLT",
    fua: str = "",
    vung: str = "",
    them: list[list[str]] | None = None,
) -> dict:
    out = os.path.join(tmp, f"vet_{ten}.json")
    env = {
        **os.environ,
        "FTS_DIR": _FTS,
        "SCN": scn,
        "OUT": out,
        "T_END": str(t_end),
        "MODE": mode,
        "DTM": dtmult,
        # Theo doi lo trinh mot tau bay. Rong = tat, khong doi hanh vi gi.
        "DOI_WP": doi_wp,
        "SAN": san,
        "FUA": fua,
        "VUNG": vung,
        # Lô lệnh thêm vào, mỗi lô một tick. Xem ghi chú ở `THEM` trong `_MA_CHAY`.
        "THEM": json.dumps(them or []),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    r = subprocess.run(
        [sys.executable, "-c", _MA_CHAY],
        cwd=_FTS,
        env=env,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    assert os.path.isfile(out), f"Mô phỏng {ten} không sinh vết:\n{r.stdout}\n{r.stderr}"
    with open(out, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def vet(tmp_path_factory) -> dict:
    """Ba lượt chạy mô phỏng dùng chung cho cả tệp kiểm."""
    tmp = str(tmp_path_factory.mktemp("vatc_vet"))
    return {
        "1x": _chay(tmp, "1x"),
        "20x": _chay(tmp, "20x", dtmult="20"),
        "shadow": _chay(tmp, "shadow", mode="SHADOW"),
    }


@pytest.fixture(scope="session")
def chinh(vet) -> dict:
    return vet["1x"]



# ---------------------------------------------------------------------------
# phép đo dùng lại
# ---------------------------------------------------------------------------


def _doan_los(v: dict, truc: dict) -> list[dict]:
    """Các ĐỢT mất phân cách đo từ vết: < 3,0 NM **và** < 1000 ft, cả hai còn bay.

    Loại tàu bay có cao độ ≤ 10 ft (bẫy đo đạc 4.4 của HUONG_DAN_TAO_KICH_BAN.md:
    coi tàu đã chạm bánh là "đang tiếp cận" từng báo sai 49 cặp xung đột) và loại
    :data:`T_BO_QUA_DAU_S` giây đầu.
    """
    theo_t: dict[float, list[tuple[str, tuple[float, float], float]]] = {}
    for cs, rows in v["mau"].items():
        for r in rows:
            if r[0] <= T_BO_QUA_DAU_S or r[3] <= tv.CAO_DO_COI_LA_MAT_DAT_FT:
                continue
            theo_t.setdefault(r[0], []).append((cs, (r[1], r[2]), r[3]))
    mau: list[tuple[float, str, str, float, float]] = []
    for t, ds in sorted(theo_t.items()):
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                (ca, pa, aa), (cb, pb, ab) = ds[i], ds[j]
                dh = abs(aa - ab)
                if dh >= LOS_FT - tv.DUNG_SAI_CHENH_CAO_FT:
                    continue
                d = cu_ly(pa, pb)
                if d < LOS_NM:
                    mau.append((t, *sorted((ca, cb)), d, dh))
    doan: list[dict] = []
    for t, ca, cb, d, dh in mau:
        cuoi = doan[-1] if doan else None
        if cuoi and cuoi["cap"] == (ca, cb) and t - cuoi["t_cuoi"] <= 2.0:
            cuoi["t_cuoi"] = t
            cuoi["so_mau"] += 1
            cuoi["d_min"] = min(cuoi["d_min"], d)
            cuoi["dh_min"] = min(cuoi["dh_min"], dh)
        else:
            doan.append(
                {
                    "cap": (ca, cb),
                    "t_dau": t,
                    "t_cuoi": t,
                    "so_mau": 1,
                    "d_min": d,
                    "dh_min": dh,
                }
            )
    return doan


def _phan_cach_nho_nhat(v: dict) -> float:
    """Cự ly ngang nhỏ nhất giữa hai tàu bay **chưa tách đứng**, sau cửa sổ đầu.

    Chỉ xét cặp còn chênh cao < 1000 ft. Đo cự ly ngang cho MỌI cặp là vô nghĩa ở
    kịch bản này: 5 chuyến xuất hiện cùng một điểm nên cự ly ngang bằng 0 suốt
    nhiều phút, và đó là hợp lệ vì chúng cách nhau đúng 1000 ft theo phương đứng.
    Biên cần báo cáo là biên trên **ràng buộc đang bị buộc**.
    """
    theo_t: dict[float, list[tuple[float, float, float]]] = {}
    for rows in v["mau"].values():
        for r in rows:
            if r[0] <= T_BO_QUA_DAU_S or r[3] <= tv.CAO_DO_COI_LA_MAT_DAT_FT:
                continue
            theo_t.setdefault(r[0], []).append((r[1], r[2], r[3]))
    nho_nhat = float("inf")
    nguong = LOS_FT - tv.DUNG_SAI_CHENH_CAO_FT
    for ds in theo_t.values():
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, b = ds[i], ds[j]
                if abs(a[2] - b[2]) >= nguong:
                    continue
                nho_nhat = min(nho_nhat, cu_ly((a[0], a[1]), (b[0], b[1])))
    return nho_nhat


def _lenh_da_phat(v: dict) -> list[dict]:
    return [b for b in v["ban_ghi"] if b.get("da_phat")]


# ---------------------------------------------------------------------------
# 1. Kịch bản ứng suất — kết cục của từng chuyến
# ---------------------------------------------------------------------------


def test_kich_ban_ton_tai_va_dung_cau_truc():
    """Kịch bản có 5 chuyến tại giây 0 ở DOVIN, 2 chuyến lúc 00:01:00, 0 lệnh MOVE."""
    duong_dan = os.path.join(_FTS, "scenario", TEN_KICH_BAN + ".scn")
    assert os.path.isfile(duong_dan), "Chưa sinh kịch bản ứng suất"
    with open(duong_dan, encoding="utf-8") as f:
        dong = f.read().splitlines()
    cre = [d for d in dong if ">CRE " in d]
    assert len(cre) == 7, f"Phải có đúng 7 chuyến, đang có {len(cre)}"
    assert sum(1 for d in cre if d.startswith("00:00:00.00>")) == 5
    assert sum(1 for d in cre if d.startswith("00:01:00.00>")) == 2
    assert not [d for d in dong if ">MOVE " in d], "Kịch bản KHÔNG được dùng MOVE"
    assert any(">DTMULT 1" in d for d in dong[:20])


def test_mo_phong_chay_tron_ven(chinh):
    """Không ngoại lệ, plugin không tự tắt, và nó thực sự ở chế độ phát lệnh."""
    assert chinh["loi"] == "", f"Mô phỏng văng ngoại lệ: {chinh['loi']}"
    assert chinh["che_do"] == "RULE_ONLY"
    assert chinh["enabled"] is True
    assert chinh["loi_cuoi"] == "", f"Plugin ghi nhận lỗi: {chinh['loi_cuoi']}"


def test_bay_cat_qua_lt754_va_ha_canh_23r(chinh, truc_23r, lo_diem):
    """7/7 chuyến đi qua IF LT754 và chạm bánh trên 23R.

    "Qua LT754" đo bằng cự ly nhỏ nhất tới lộ điểm (≤ 5 NM — đủ rộng cho đoạn rẽ
    fly-by và cho lần cắt lại mạch sau vector); "hạ cánh 23R" đo bằng cao độ
    ≤ 10 ft trong vòng 2 NM quanh ngưỡng 23R.
    """
    lt754 = (lo_diem["LT754"]["lat"], lo_diem["LT754"]["lon"])
    thr = truc_23r["diem"]
    thieu_if, thieu_ha = [], []
    for cs, rows in sorted(chinh["mau"].items()):
        d_if = min(cu_ly(lt754, (r[1], r[2])) for r in rows)
        da_ha = any(
            r[3] <= tv.CAO_DO_COI_LA_MAT_DAT_FT and cu_ly(thr, (r[1], r[2])) <= 2.0
            for r in rows
        )
        if d_if > 5.0:
            thieu_if.append(f"{cs} (gần nhất {d_if:.2f} NM)")
        if not da_ha:
            thieu_ha.append(cs)
    assert len(chinh["mau"]) == 7, f"Chỉ còn {len(chinh['mau'])}/7 chuyến trong vết"
    assert not thieu_if, "Không qua LT754: " + ", ".join(thieu_if)
    assert not thieu_ha, "Không hạ cánh 23R: " + ", ".join(thieu_ha)


def test_khong_chuyen_nao_vuot_len_phia_bac_truc_chc(chinh, truc_23r):
    """Luật cứng TC-20: không chuyến nào vượt lên phía Bắc trục CHC LT kéo dài.

    Chỉ xét trong :data:`PHAM_VI_TRUC_NM` — xem giải thích ở hằng số đó.
    """
    vi_pham = []
    for cs, rows in sorted(chinh["mau"].items()):
        xau_nhat = 0.0
        for r in rows:
            p = (r[1], r[2])
            if cu_ly(truc_23r["diem"], p) > PHAM_VI_TRUC_NM:
                continue
            xau_nhat = min(xau_nhat, lech_nam_nm(truc_23r, p))
        if xau_nhat < -DUNG_SAI_BAC_NM:
            vi_pham.append(f"{cs} lệch Bắc {-xau_nhat:.2f} NM")
    assert not vi_pham, "Vượt lên phía Bắc trục CHC: " + ", ".join(vi_pham)


def test_khong_mat_phan_cach_sau_giay_thu_5(chinh, truc_23r):
    """**0 LOS sau giây thứ 5** — đo từ vết thật, không nới tiêu chí.

    LOS = cả hai còn bay (> 10 ft) **và** < 3,0 NM **và** < 1000 ft. Dung sai
    chênh cao :data:`traffic_view.DUNG_SAI_CHENH_CAO_FT` là sai số ĐO (đổi
    mét→feet + dao động của bộ giữ độ cao), không phải nới ngưỡng.
    """
    doan = _doan_los(chinh, truc_23r)
    mo_ta = "; ".join(
        f"{d['cap'][0]}/{d['cap'][1]} t={d['t_dau']:.0f}–{d['t_cuoi']:.0f} "
        f"({d['so_mau']} mẫu, nhỏ nhất {d['d_min']:.2f} NM / {d['dh_min']:.0f} ft)"
        for d in doan
    )
    assert not doan, f"Còn {len(doan)} đợt mất phân cách: {mo_ta}"


def test_khong_mat_phan_cach_o_dtmult_20(vet, truc_23r):
    """0 LOS cũng phải đúng ở DTMULT 20, không chỉ ở DTMULT 1."""
    doan = _doan_los(vet["20x"], truc_23r)
    assert not doan, f"DTMULT 20 còn {len(doan)} đợt mất phân cách"


def test_bien_phan_cach_con_lai(chinh, truc_23r):
    """Báo cáo biên an toàn: phân cách ngang nhỏ nhất của cặp chưa tách đứng."""
    nho_nhat = _phan_cach_nho_nhat(chinh)
    assert nho_nhat >= BIEN_PHAN_CACH_TOI_THIEU_NM, (
        f"Phân cách nhỏ nhất {nho_nhat:.2f} NM < {BIEN_PHAN_CACH_TOI_THIEU_NM} NM"
    )


def test_shadow_giam_los_hon_mot_bac_do_lon(vet, truc_23r):
    """Đối chứng: cùng kịch bản, không điều hành thì có hàng nghìn mẫu LOS."""
    los_shadow = sum(d["so_mau"] for d in _doan_los(vet["shadow"], truc_23r))
    los_dieu_hanh = sum(d["so_mau"] for d in _doan_los(vet["1x"], truc_23r))
    assert los_dieu_hanh == 0
    assert los_shadow > 1000, (
        f"SHADOW chỉ {los_shadow} mẫu LOS — lượt đối chứng không còn là đối chứng"
    )


# ---------------------------------------------------------------------------
# 2. Ba cơ chế của M3 đều được dùng
# ---------------------------------------------------------------------------


def test_m3_tang1_phat_spd_trong_dai_bien_dang_v41(chinh):
    """Tầng 1: có `SPD`, và mọi trị số nằm trong dải biên dạng tốc độ V4.1."""
    spd = [b for b in _lenh_da_phat(chinh) if b["lenh"] == "SPD"]
    assert spd, "Không có huấn lệnh SPD nào"
    ngoai = [
        b
        for b in spd
        if not (cp.SPD_CHOT_KT <= float(b["tham_so"]) <= cp.SPD_DUOI_FL100_KT)
    ]
    assert not ngoai, "SPD ngoài dải V4.1: " + ", ".join(
        f"{b['callsign']}={b['tham_so']}" for b in ngoai[:5]
    )


def test_m3_tang2_co_vector_phia_nam_va_nhap_lai_mach(chinh, truc_23r):
    """Tầng 2: có vector 30–45° phía NAM, và mỗi lần vector đều kết thúc."""
    lenh = _lenh_da_phat(chinh)
    vector = [b for b in lenh if b["lenh"] == "HDG" and "PHÍA NAM" in b.get("ly_do", "")]
    assert vector, "Không có đợt vector tinh chỉnh nào về phía Nam"
    for b in vector:
        goc = b["ly_do"].split("vector ")[1].split("°")[0]
        assert cp.VECTOR_GOC_MIN_DEG <= float(goc) <= cp.VECTOR_GOC_MAX_DEG

    ket_thuc = [
        b
        for b in lenh
        if b["lenh"] in ("DIRECT", "LNAV") and "M3-T2" in b.get("ly_do", "")
    ]
    assert ket_thuc, "Có vector nhưng không có lần nào nhập lại mạch"
    # Mỗi chuyến từng bị vector đều phải có ít nhất một lần kết thúc vector.
    bi_vector = {b["callsign"] for b in vector}
    da_ket = {b["callsign"] for b in ket_thuc}
    assert bi_vector <= da_ket, "Vector không kết thúc cho: " + ", ".join(
        sorted(bi_vector - da_ket)
    )


def test_m3_tang3_vong_cho_trai_tai_tegar_co_step_down(chinh):
    """Tầng 3: vòng chờ TRÁI, có step-down 1000 ft, và CHIỀU RẼ đúng Bảng 38.

    Chiều rẽ không kiểm bằng con số tuyệt đối mà bằng **quan hệ** giữa hai cú rẽ
    của một vòng: nửa vòng đầu `I − 90°`, đoạn ra `I + 180°`, nên hiệu của chúng
    luôn đúng 270° nếu và chỉ nếu cả hai đều rẽ TRÁI. Cách này đúng cho cả khu
    chờ cửa vào (hướng vào in sẵn ở Bảng 38) lẫn khu chờ ACC tràn (hướng vào phải
    đo từ mạch bay vì hồ sơ V4.1 không in).
    """
    lenh = _lenh_da_phat(chinh)
    vao_cho = [b for b in lenh if "vòng chờ TEGAR" in b.get("ly_do", "")]
    assert vao_cho, "Không chuyến nào được cấp tầng chờ tại TEGAR"
    assert any("TRÁI" in b["ly_do"] for b in vao_cho), "Vòng chờ TEGAR không phải TRÁI"

    step = [b for b in lenh if "step-down 1000 ft" in b.get("ly_do", "")]
    assert step, "Không có step-down 1000 ft nào trong chồng chờ"

    nua_vong = [b for b in lenh if "nửa vòng" in b.get("ly_do", "")]
    assert nua_vong, "Không có lệnh rẽ vào vòng chờ nào"
    assert all("TRÁI" in b["ly_do"] for b in nua_vong), "Có vòng chờ rẽ PHẢI"

    doan_ra = [b for b in lenh if "đoạn ra" in b.get("ly_do", "")]
    assert doan_ra, "Không có đoạn bay ra 60 s nào"
    so_cap = 0
    for b in nua_vong:
        tiep = [
            x
            for x in doan_ra
            if x["callsign"] == b["callsign"] and x["t_sim"] > b["t_sim"]
        ]
        if not tiep:
            continue
        so_cap += 1
        hieu = (float(tiep[0]["tham_so"]) - float(b["tham_so"])) % 360.0
        assert hieu == pytest.approx(270.0, abs=1.0), (
            f"{b['callsign']}: nửa vòng {b['tham_so']}° → đoạn ra "
            f"{tiep[0]['tham_so']}° không phải hai lần rẽ TRÁI"
        )
    assert so_cap >= 1, "Không vòng chờ nào chạy trọn nửa vòng + đoạn ra"


def test_vong_cho_acc_tran_co_co_can_xac_nhan(chinh):
    """Khu chờ ACC dùng hình học SUY LUẬN nên mọi bản ghi phải mang can_xac_nhan.

    Hồ sơ V4.1 KHÔNG in hướng vào / chiều vòng / tốc độ cho 5 khu chờ ACC
    (`khu_cho.duong_dai_acc._hinh_hoc_can_xac_nhan`). Nếu lớp điều hành dùng tới
    chúng thì phải nói rõ trong nhật ký.
    """
    acc = [
        b
        for b in _lenh_da_phat(chinh)
        if "vòng chờ" in b.get("ly_do", "") and ", ACC)" in b.get("ly_do", "")
    ]
    if not acc:
        pytest.skip("Lượt chạy này không dùng tới khu chờ ACC")
    for b in acc:
        assert "can_xac_nhan" in b["ly_do"], (
            f"Bản ghi khu chờ ACC thiếu cờ can_xac_nhan: {b['ly_do'][:80]}"
        )


def test_tang_cho_nam_trong_dai_cong_bo(chinh):
    """Mọi tầng chờ đã cấp nằm trong dải 7000 ft – FL120 của Bảng 38 (hoặc FL130+ ACC)."""
    muc = []
    for b in _lenh_da_phat(chinh):
        ly_do = b.get("ly_do", "")
        if b["lenh"] == "ALT" and ("vòng chờ" in ly_do or "step-down" in ly_do):
            muc.append(float(b["tham_so"]))
    assert muc, "Không có lệnh ALT nào liên quan tới vòng chờ"
    for m in muc:
        assert m >= MUC_SAN_CONG_BO_FT, f"Tầng chờ {m:.0f} ft dưới đáy công bố"


# ---------------------------------------------------------------------------
# 3. DTMULT và SHADOW
# ---------------------------------------------------------------------------


def test_dtmult_1_va_20_cho_cung_ket_qua(vet):
    """Chạy đạt ở cả DTMULT 1 và DTMULT 20, và cho **đúng cùng một vết**.

    Trong engine này `DTMULT` chỉ co giãn nhịp đồng hồ THỰC (`Simulation.
    set_dtmult` chỉ đổi `self.dtmult`, dùng trong `self.syst`), còn bước tích
    phân `simdt` giữ nguyên 0,05 s. Vì vậy hai lượt chạy phải trùng khít; phép
    kiểm này khẳng định điều đó bằng số liệu thay vì bằng lập luận.
    """
    a, b = vet["1x"], vet["20x"]
    assert a["dtmult"] == 1.0 and b["dtmult"] == 20.0
    assert b["loi"] == "", f"Lượt DTMULT 20 văng ngoại lệ: {b['loi']}"
    assert sorted(a["mau"]) == sorted(b["mau"])
    lech_m = 0.0
    for cs in a["mau"]:
        ia = {r[0]: r for r in a["mau"][cs]}
        ib = {r[0]: r for r in b["mau"][cs]}
        for t in set(ia) & set(ib):
            x, y = ia[t], ib[t]
            lech_m = max(
                lech_m,
                cu_ly((x[1], x[2]), (y[1], y[2])) * 1852.0,
            )
    assert lech_m <= 1.0, f"Vết lệch {lech_m:.2f} m giữa DTMULT 1 và 20"
    la = [(x["t_sim"], x["callsign"], x["lenh"], x["tham_so"]) for x in _lenh_da_phat(a)]
    lb = [(x["t_sim"], x["callsign"], x["lenh"], x["tham_so"]) for x in _lenh_da_phat(b)]
    assert la == lb, "Chuỗi huấn lệnh khác nhau giữa DTMULT 1 và 20"


def test_shadow_khong_phat_lenh_nao(vet):
    """Chế độ SHADOW: 0 huấn lệnh xuống engine, nhưng VẪN ghi log "sẽ phát gì"."""
    s = vet["shadow"]
    assert s["che_do"] == "SHADOW"
    assert s["loi"] == ""
    da_phat = _lenh_da_phat(s)
    assert not da_phat, f"SHADOW phát {len(da_phat)} lệnh: {da_phat[:3]}"
    quyet_dinh = [b for b in s["ban_ghi"] if b["lenh"] in vatc_config.LENH_DUOC_PHEP_TOI_DA]
    assert quyet_dinh, "SHADOW không ghi lại quyết định điều hành nào"
    assert all(b.get("ly_do") for b in quyet_dinh[:50]), "Bản ghi SHADOW thiếu lý do"


def test_chi_phat_lenh_trong_danh_sach_cho_phep(chinh):
    """Mọi huấn lệnh đã phát đều nằm trong `khoa_cung.lenh_duoc_phep`."""
    duoc_phep = set(vatc_config.LENH_DUOC_PHEP_TOI_DA)
    la = {b["lenh"] for b in _lenh_da_phat(chinh)} - duoc_phep
    assert not la, f"Phát lệnh ngoài danh sách cho phép: {sorted(la)}"


def test_cooldown_12s_moi_tau_bay(chinh):
    """Giãn cách giữa hai huấn lệnh THƯỜNG của cùng một tàu bay ≥ 12 s.

    Lệnh KHẨN (can thiệp `[SAFETY_NET]`, tiếp cận hụt M4, các bước vòng chờ) cố ý
    bỏ qua mốc này — xem `control_params.COOLDOWN_S` — nên chỉ xét lệnh thường.
    """
    khan = ("[SAFETY_NET]", "M4 ", "M3-T3 vòng chờ", "M3-T3 nhập khu chờ", "M3-T3 nạp")
    cuoi: dict[str, float] = {}
    vi_pham = []
    for b in sorted(_lenh_da_phat(chinh), key=lambda x: x["t_sim"]):
        if any(k in b.get("ly_do", "") for k in khan):
            cuoi[b["callsign"]] = b["t_sim"]
            continue
        truoc = cuoi.get(b["callsign"])
        if truoc is not None and b["t_sim"] - truoc < cp.COOLDOWN_S - 0.01:
            vi_pham.append(f"{b['callsign']} {truoc:.0f}→{b['t_sim']:.0f}s")
        cuoi[b["callsign"]] = b["t_sim"]
    assert not vi_pham, "Vi phạm cooldown 12 s: " + ", ".join(vi_pham[:5])


# ---------------------------------------------------------------------------
# 4. Kiểm đơn vị — không cần engine
# ---------------------------------------------------------------------------


def test_truc_chc_quy_uoc_dau_phia_nam(quy_tac):
    """Độ lệch dương = phía NAM cho cả 23R lẫn 05L, suy từ hình học."""
    model = AirportModel.tu_cau_hinh(
        {**quy_tac, "lo_diem": {}}, "VVLT"
    )
    for chc in ("23R", "05L"):
        truc = tv.truc_tu_nguong(model.nguong(chc))
        # Một điểm cách ngưỡng 10 NM về phía chính Nam phải cho lệch Nam > 0.
        p_nam = (truc.lat - 10.0 / 60.0, truc.lon)
        p_bac = (truc.lat + 10.0 / 60.0, truc.lon)
        assert truc.lech_nam_nm(*p_nam) > 0.0, f"{chc}: điểm phía Nam ra dấu âm"
        assert truc.lech_nam_nm(*p_bac) < 0.0, f"{chc}: điểm phía Bắc ra dấu dương"


def test_huong_lech_ve_nam_va_huong_ve_truc_nguoc_nhau(quy_tac):
    """`huong_lech_ve_nam` đi RA XA trục, `huong_ve_truc` đi VỀ trục."""
    model = AirportModel.tu_cau_hinh({**quy_tac, "lo_diem": {}}, "VVLT")
    truc = tv.truc_tu_nguong(model.nguong("23R"))
    ra = truc.huong_lech_ve_nam(truc.huong_vao_deg, 30.0)
    ve = truc.huong_ve_truc(truc.huong_vao_deg, 30.0)
    assert truc.toc_do_lech_nam(ra, 200.0) > 0.0
    assert truc.toc_do_lech_nam(ve, 200.0) < 0.0
    assert tv.lech_goc(ra, ve) == pytest.approx(60.0, abs=0.1)


def test_ma_tran_nhieu_dong_doc_tu_config_va_giu_co_can_xac_nhan(quy_tac):
    """Ma trận đọc từ cấu hình, cộng đệm 0,5 NM, và GIỮ NGUYÊN cờ can_xac_nhan."""
    mt = MaTranNhieuDong.tu_cau_hinh(quy_tac)
    assert mt.can_xac_nhan is True, "Cờ can_xac_nhan của ma trận bị mất"
    assert "KHÔNG TÌM THẤY" in mt.ly_do_can_xac_nhan
    assert mt.canh_bao(), "Không phát cảnh báo nguồn số liệu"
    dem = quy_tac["phan_cach"]["nhieu_dong_vmc"]["dem_nm"]
    for khoa, tri in quy_tac["phan_cach"]["nhieu_dong_vmc"]["ma_tran"].items():
        a, b = khoa.split("_")
        assert mt.phan_cach_nm(a, b) == pytest.approx(tri + dem)
    # Cặp không có trong ma trận lấy phân cách giám sát 3,0 NM + đệm.
    assert mt.phan_cach_nm("M", "H") == pytest.approx(3.0 + dem)
    # LVP nâng sàn lên ≥ 6,0 NM.
    assert mt.phan_cach_nm("M", "M", lvp=True) >= 6.0


def test_aman_dong_bang_thu_tu_khi_con_duoi_20nm(quy_tac):
    """Thứ tự ĐÓNG BĂNG khi tàu bay còn < 20 NM trước IF."""
    aman = AmanSequencer(MaTranNhieuDong.tu_cau_hinh(quy_tac))
    gan = DauVaoAman("AAA", "M", cu_ly_toi_if_nm=15.0, cu_ly_if_nguong_nm=10.5, gs_kt=200)
    aman.cap_nhat(0.0, [gan])
    assert aman.da_dong_bang("AAA")
    assert aman.thu_tu("AAA") == 1
    # Một chuyến mới có ETA sớm hơn hẳn vẫn KHÔNG được chen lên trước.
    nhanh = DauVaoAman("BBB", "M", cu_ly_toi_if_nm=1.0, cu_ly_if_nguong_nm=10.5, gs_kt=250)
    aman.cap_nhat(1.0, [gan, nhanh])
    assert aman.thu_tu("AAA") == 1, "Thứ tự đã đóng băng vẫn bị đảo"
    assert aman.thu_tu("BBB") == 2


def test_aman_sta_giu_du_phan_cach_va_sinh_do_tre(quy_tac):
    """STA cách nhau đúng thời gian ứng với phân cách yêu cầu; trễ = STA − ETA."""
    mt = MaTranNhieuDong.tu_cau_hinh(quy_tac)
    aman = AmanSequencer(mt)
    ds = [
        DauVaoAman(f"X{i}", "H", cu_ly_toi_if_nm=80.0, cu_ly_if_nguong_nm=10.5,
                   gs_kt=250.0, alt_ft=13000.0 + 1000.0 * i,
                   gs_chot_kt=GS_CHOT_DANH_DINH_KT)
        for i in range(3)
    ]
    hang = aman.cap_nhat(0.0, ds)
    theo_tt = sorted(hang.values(), key=lambda v: v.thu_tu)
    sep = mt.phan_cach_nm("H", "H")
    dt = sep / GS_CHOT_DANH_DINH_KT * 3600.0
    for truoc, sau in zip(theo_tt, theo_tt[1:], strict=False):
        assert sau.sta_s - truoc.sta_s == pytest.approx(dt, abs=1.0)
    assert theo_tt[0].tre_s == pytest.approx(0.0, abs=0.5)
    assert theo_tt[-1].tre_s > theo_tt[0].tre_s


def test_holding_stack_cap_tang_tu_8000_va_don_chong(quy_tac, lo_diem):
    """Tầng đáy 8000 ft (để trống 7000 ft), cấp tăng dần, và dồn chồng khi trống."""
    model = AirportModel.tu_cau_hinh({**quy_tac, "lo_diem": lo_diem}, "VVLT")
    hs = HoldingStack(model, {**quy_tac, "lo_diem": lo_diem})
    khu = model.khu_cho("TEGAR")
    assert khu is not None and khu.phia_cho == "TRAI"

    class _Gia:
        """Tàu bay giả — chỉ cần những trường mà HoldingStack đọc."""

        def __init__(self, cs, alt):
            self.callsign, self.alt_ft = cs, alt
            self.lat, self.lon, self.trk_deg, self.lnav = 11.0, 107.5, 226.0, True
            self.iactwp = 0

        def chi_so_lo_diem(self, ten):
            return 0 if ten == "TEGAR" else -1

        def da_qua(self, ten):
            return False

    for i in range(3):
        c = hs.nhan(f"T{i}", khu, _Gia(f"T{i}", 20000), 0.0)
        assert c is not None
        assert c.muc_ft == MUC_DAY_TMC_FT + i * 1000
        assert c.vong_trai is True
    assert MUC_DAY_TMC_FT == MUC_SAN_CONG_BO_FT + 1000
    assert hs.don_chong() == [], "Chồng đã khít mà vẫn đề nghị dồn"

    hs.tra("T0")
    doi = hs.don_chong()
    assert ("T1", MUC_DAY_TMC_FT) in doi, f"Không dồn xuống đáy: {doi}"
    hs.dat_muc("T1", MUC_DAY_TMC_FT)
    assert hs.trang_thai("T1").muc_ft == MUC_DAY_TMC_FT


def test_holding_stack_tran_sang_dai_acc_khi_het_tang_tmc(quy_tac, lo_diem):
    """Hết tầng TMC thì tràn lên dải ACC FL130+, kèm cờ can_xac_nhan."""
    model = AirportModel.tu_cau_hinh({**quy_tac, "lo_diem": lo_diem}, "VVLT")
    hs = HoldingStack(model, {**quy_tac, "lo_diem": lo_diem})
    khu = model.khu_cho("TEGAR")

    class _Gia:
        def __init__(self, cs):
            self.callsign, self.alt_ft = cs, 8000.0
            self.lat, self.lon, self.trk_deg, self.lnav = 11.0, 107.5, 226.0, True
            self.iactwp = 0

        def chi_so_lo_diem(self, ten):
            return 0 if ten == "TEGAR" else -1

        def da_qua(self, ten):
            return False

    so_tang_tmc = (MUC_TRAN_TMC_FT - MUC_DAY_TMC_FT) // 1000 + 1
    cuoi = None
    for i in range(so_tang_tmc + 1):
        cuoi = hs.nhan(f"A{i}", khu, _Gia(f"A{i}"), 0.0)
    assert cuoi is not None
    assert cuoi.don_vi == "ACC"
    assert cuoi.muc_ft >= 13000
    assert cuoi.can_xac_nhan is True
    assert "Bảng 39" in cuoi.ly_do_can_xac_nhan


def test_tiep_can_hut_doc_dung_bang_42(quy_tac, lo_diem):
    """M4 lấy đúng phương thức tiếp cận hụt công bố của 23L/R (Bảng 42 R3)."""
    model = AirportModel.tu_cau_hinh({**quy_tac, "lo_diem": lo_diem}, "VVLT")
    pt = model.tiep_can_hut("23R")
    assert pt is not None
    assert pt["chuoi_diem"] == ["LT780", "AKVUK"]
    assert pt["diem_cho"] == "AKVUK"
    assert pt["do_cao_cho_ft"] == 5000
    assert pt["phia_cho"] == "PHAI"
    # Mạch tiếp cận lại (Bảng 42a R20) đi AKVUK → LT482 → LT760 → IF.
    lai = [m for m in model.mach_iaf_if("23R") if m.get("do_cao_la_toi_thieu")]
    assert lai, "Không có dòng 'tiếp cận lại' trong Bảng 42a"
    assert [q["diem"] for q in lai[0]["qua"]] == ["LT482", "LT760"]


class _AtcGia:
    """`WebftsAtc` giả — chỉ có những thuộc tính mà `AppController` đọc."""

    def __init__(self, cau_hinh: dict, cau_hinh_chc: str = "C2") -> None:
        self.cau_hinh = cau_hinh
        self.model = AirportModel.tu_cau_hinh(cau_hinh, "VVLT")
        self.san_bay = "VVLT"
        self.cau_hinh_chc = cau_hinh_chc
        self.che_do = "RULE_ONLY"
        self.trang_thai_fua: dict[str, str] = {}
        self.flights = None
        self.logger = None

    def phat_huan_lenh(self, *a, **k) -> bool:
        return False


def test_if_cua_tung_dau_chc_khop_bang_42a(quy_tac, lo_diem):
    """23R → LT754 và 05L → LT453, suy từ vị trí trong khoá bảng."""
    from bluesky.plugins.webfts_atc.app_controller import AppController

    gia = _AtcGia({**quy_tac, "lo_diem": lo_diem})
    ctl = AppController(gia)
    assert ctl.ten_if() == "LT754"
    # Cự ly IF→ngưỡng = đoạn giữa 5,0 + đoạn chót 5,5 (Bảng 41).
    assert ctl.cu_ly_if_nm() == pytest.approx(10.5, abs=0.01)
    gia.cau_hinh_chc = "C1"
    assert ctl.ten_if() == "LT453"


def test_m1_la_thanh_phan_hop_thanh_rieng(quy_tac, lo_diem):
    """M1 nằm ở mô-đun riêng và được hợp thành vào bộ điều hành."""
    from bluesky.plugins.webfts_atc.app_controller import AppController

    ctl = AppController(_AtcGia({**quy_tac, "lo_diem": lo_diem}))
    assert isinstance(ctl.m1, TachTangVao)
    assert ctl.m1.ctl is ctl


def test_dai_toc_do_theo_bien_dang_v41(quy_tac, lo_diem):
    """Dải tốc độ (trần, sàn) đúng bốn mốc của biên dạng V4.1."""
    from bluesky.plugins.webfts_atc.app_controller import AppController

    ctl = AppController(_AtcGia({**quy_tac, "lo_diem": lo_diem}))
    tb = _tau_gia("Z", 3000.0, 10.9, 107.2, 0.0)
    assert ctl.dai_toc_do(tb, 3.0) == (cp.SPD_CHOT_KT, cp.SPD_CHOT_KT)
    assert ctl.dai_toc_do(tb, 5.0) == (cp.SPD_BASE_KT, cp.SPD_CHOT_KT)
    assert ctl.dai_toc_do(tb, 9.0) == (cp.SPD_ROI_KHU_CHO_KT, cp.SPD_BASE_KT)
    tran, san = ctl.dai_toc_do(tb, 60.0)
    assert tran <= cp.SPD_DUOI_FL100_KT and san == cp.SPD_ROI_KHU_CHO_KT


def test_dung_sai_chenh_cao_du_cho_sai_so_doi_don_vi():
    """Dung sai chênh cao phải lớn hơn sai số đổi mét→feet của mốc 1000 ft."""
    m_1000ft = 304.8
    sai_so = abs((2 * m_1000ft - m_1000ft) * 3.280839895 - 1000.0)
    assert tv.DUNG_SAI_CHENH_CAO_FT > sai_so
    a = _tau_gia("A", 13000.0, 11.0, 107.0, 0.0)
    b = _tau_gia("B", 14000.0, 11.0, 107.0, 0.0)
    assert not tv.cap_gan_nhau({"A": a, "B": b}, 6.0, 1000.0), (
        "Cặp cách ĐÚNG 1000 ft vẫn bị tính là xung đột"
    )


def test_du_bao_khep_muc_bat_duoc_cap_dang_hoi_tu():
    """Dự báo khép mực: cặp đang hội tụ bị bắt trước khi chạm mốc 1000 ft."""
    a = _tau_gia("A", 15000.0, 11.0, 107.0, vs=-1500.0)
    b = _tau_gia("B", 14000.0, 11.0, 107.0, vs=0.0)
    anh = {"A": a, "B": b}
    assert not tv.cap_gan_nhau(anh, 6.0, 1000.0)
    assert tv.cap_gan_nhau(anh, 6.0, 1000.0, du_bao_s=60.0)


def _tau_gia(cs: str, alt_ft: float, lat: float, lon: float, vs: float) -> tv.TauBay:
    return tv.TauBay(
        callsign=cs,
        idx=0,
        loai_tb="A320",
        lat=lat,
        lon=lon,
        alt_ft=alt_ft,
        hdg_deg=226.0,
        trk_deg=226.0,
        cas_kt=250.0,
        tas_kt=300.0,
        gs_kt=300.0,
        vs_fpm=vs,
        mtow_kg=78000.0,
        lnav=True,
        vnav=True,
    )


@pytest.mark.parametrize(
    ("mtow_kg", "hang"),
    [(5_000.0, "L"), (78_000.0, "M"), (280_000.0, "H"), (0.0, "")],
)
def test_hang_nhieu_dong_tu_mtow_theo_icao(mtow_kg, hang):
    """Hạng nhiễu động suy từ MTOW theo ngưỡng ICAO Doc 4444 mục 4.9.1."""
    tb = dataclasses.replace(_tau_gia("A", 0, 0, 0, 0), mtow_kg=mtow_kg)
    assert tb.hang_nhieu_dong == hang


def test_hang_nhieu_dong_j_theo_danh_muc_loai():
    """Hạng J (Super) không suy từ MTOW mà theo danh mục loại tàu bay."""
    tb = dataclasses.replace(_tau_gia("A", 0, 0, 0, 0), loai_tb="A388")
    assert tb.hang_nhieu_dong == "J"


# ===========================================================================
# TRÁNH VÙNG NGUY HIỂM TRONG VÒNG ĐIỀU HÀNH M3
#
# Đo HỆ QUẢ từ vết bay, không đọc biến nội bộ: cự ly nhỏ nhất từ mỗi tàu bay
# tới tâm vùng, so giữa lượt CÓ vùng và lượt ĐỐI CHỨNG không vùng. Nhật ký
# huấn lệnh chỉ dùng để trả lời "cơ chế nào đã kích hoạt".
#
# VÙNG ĐẶT TAY, VÀ VÌ SAO: không một vùng P/R/D nào trong kho cắt mạch
# `DOVIN→UNVOR→TEGAR` của kịch bản này — đo ngày 29/12/2026, vùng gần nhất là
# VVR19 còn cách 7,6 NM. Nên muốn kiểm lớp tránh thì phải đặt vùng lên chính
# mạch bay. Hình học của bộ giải đã có bài kiểm riêng trên đa giác VVD32 THẬT
# ở `test_webfts_atc_reroute.py`.
#
# TÂM VÙNG đặt giữa chặng DOVIN→UNVOR, cách mỗi đầu ~20 NM trong khi bán kính
# + biên đệm là 13 NM. Phải kiểm điều này: đặt sát UNVOR hơn 13 NM thì chính
# lộ điểm đích nằm trong vùng, không đỉnh vòng tránh nào cứu được chặng cuối,
# và kết quả là 0 lệnh tránh — đã tự bẫy mình đúng kiểu đó một lần.
# ===========================================================================

_SUA_TAM = (11.623, 107.983)
_SUA_BAN_KINH_NM = 8.0
#: `them_cb` lấy biên đệm mặc định `hazard_manager.BUFFER_CB_NM` = 5 NM.
_SUA_BIEN_DEM_NM = 5.0
_SUA_NGUONG_NM = _SUA_BAN_KINH_NM + _SUA_BIEN_DEM_NM


@pytest.fixture(scope="session")
def vet_sua(tmp_path_factory) -> dict:
    """Hai lượt: có vùng trên mạch bay và đối chứng không vùng."""
    tmp = str(tmp_path_factory.mktemp("vatc_sua"))
    vung = f"{_SUA_TAM[0]},{_SUA_TAM[1]},{_SUA_BAN_KINH_NM}"
    return {
        "co_vung": _chay(tmp, "co_vung", mode="RULE_ONLY", dtmult="8",
                         t_end=1200.0, vung=vung),
        "doi_chung": _chay(tmp, "doi_chung", mode="RULE_ONLY", dtmult="8",
                           t_end=1200.0),
    }


def _cu_ly_nho_nhat_toi_vung(vet_mot_luot: dict) -> dict:
    return {
        cs: min(cu_ly(_SUA_TAM, (m[1], m[2])) for m in ms)
        for cs, ms in vet_mot_luot["mau"].items()
    }


def test_sua_doi_chung_that_su_xuyen_qua_vung(vet_sua):
    """ĐIỀU KIỆN CẦN của bài dưới: không có vùng thì tàu bay BAY XUYÊN chỗ đó.

    Thiếu bài này thì `test_sua_tranh_duoc` có thể ĐẠT một cách vô nghĩa — vì
    mạch bay vốn đã không đi qua đó.
    """
    d = _cu_ly_nho_nhat_toi_vung(vet_sua["doi_chung"])
    xuyen = [cs for cs, x in d.items() if x < _SUA_BAN_KINH_NM]
    assert len(xuyen) >= 5, f"chỉ {len(xuyen)} chuyến đi qua chỗ đặt vùng: {d}"


def test_sua_tranh_duoc(vet_sua):
    """Bật vùng thì MỌI tàu bay phải ra ngoài bán kính + biên đệm."""
    d = _cu_ly_nho_nhat_toi_vung(vet_sua["co_vung"])
    vi_pham = {cs: round(x, 2) for cs, x in d.items() if x < _SUA_NGUONG_NM}
    assert not vi_pham, f"còn chuyến vào trong {_SUA_NGUONG_NM:g} NM: {vi_pham}"


def test_sua_co_huan_lenh_dung_nhan(vet_sua):
    """Phải có huấn lệnh `HDG` mang nhãn MIL_AVOID, và đúng những chuyến bị chặn."""
    bg = vet_sua["co_vung"]["ban_ghi"]
    mil = [b for b in bg if b.get("nhan") == "MIL_AVOID"]
    assert mil, "không có huấn lệnh nào mang nhãn MIL_AVOID"
    assert all(b["lenh"] == "HDG" for b in mil), "lệnh tránh phải là HDG"
    assert all(b["da_phat"] for b in mil), "RULE_ONLY mà lệnh không xuống engine"
    # Chỉ những chuyến THẬT SỰ đi qua chỗ đó mới bị vector.
    d0 = _cu_ly_nho_nhat_toi_vung(vet_sua["doi_chung"])
    for b in mil:
        assert d0.get(b["callsign"], 1e9) < _SUA_NGUONG_NM, (
            f"{b['callsign']} bị vector tránh trong khi mạch của nó không qua vùng"
        )


def test_sua_khong_lam_mat_tau_bay(vet_sua):
    """Lớp tránh không được làm tàu bay biến mất — bẫy `swlastwp` đã biết."""
    a = set(vet_sua["doi_chung"]["mau"])
    b = set(vet_sua["co_vung"]["mau"])
    assert a == b, f"lệch danh sách tàu bay: thiếu {a - b}, thừa {b - a}"
    assert not vet_sua["co_vung"]["loi"], vet_sua["co_vung"]["loi"]


def test_sua_tat_vung_thi_khong_co_lenh_tranh(chinh):
    """Lượt chạy thường (không vùng nào bật) KHÔNG được sinh lệnh tránh nào.

    Vùng P/R/D mặc định TẮT hết, nên đây là phép kiểm chống hồi quy cho việc
    lớp tránh tự ý can thiệp khi người dùng chưa bật gì.
    """
    assert not [b for b in chinh["ban_ghi"] if b.get("nhan") == "MIL_AVOID"]

# ===========================================================================
# TRÁNH VÙNG CHO TÀU BAY **ĐI** VÀ **QUÁ CẢNH** (`transit_avoid`)
#
# Vòng M1–M5 chỉ chạy trên tập do `chon_arr_cua` lọc ra (phải có IF của đầu CHC
# đang dùng trên mạch bay), nên trước 30/12/2026 tàu ĐI và tàu QUÁ CẢNH **không
# hề** được xét tránh ổ mây hay vùng P/R/D. Phần này đo lớp bù vào chỗ đó.
#
# KỊCH BẢN NỀN ĐỔI SANG `VVLT-2CHUYEN-23R23L`, VÀ VÌ SAO: nó có một chuyến ĐI
# THẬT bay SID PTH 9M (`HVN1231`: LT23LLO → LT800 → LT801 → LOVBA → PTH) bên
# cạnh một chuyến ĐẾN. `VVLT-V41-STRESS-DOVIN-CONGESTION` chỉ có ARR, nên trên
# đó mọi "tàu ĐI" đều phải là tàu dựng tay — mà một bộ tránh chạy đúng trên tàu
# dựng tay rồi hỏng trên SID thật thì chính là thứ cần bắt.
#
# HAI TÀU QUÁ CẢNH TIÊM VÀO (không có trong kịch bản nền nào): bay Đông → Tây
# cắt ngang ổ mây, một chiếc TRONG dải cao của ổ mây và một chiếc TRÊN TRẦN. Cặp
# này mới trả lời được câu "dải cao độ có được tôn trọng không" — thiếu chiếc
# trên trần thì "đã tránh" và "tránh thừa mọi tầng" nhìn y hệt nhau.
#
# Ổ MÂY ĐẶT TẠI 2/3 CHẶNG LOVBA→PTH, KHÔNG PHẢI TÙY TIỆN. Ba ràng buộc cùng lúc:
#  1. Cách MỌI điểm trên mạch ARR (LTENTRY→UNVOR→TEGAR→LT752→RW23R) ≥ 23 NM, tức
#     ngoài bán kính + biên đệm 13 NM — nhờ vậy chuyến ĐẾN không bị đụng tới và
#     phép đối chứng "không hồi quy tàu đến" mới có nghĩa.
#  2. Cách ngưỡng 23R 46,7 NM > `transit_avoid.BAN_KINH_TC20_NM` (40 NM) nên
#     nằm NGOÀI khu vực tiếp cận — bộ lọc hướng TC-20 không tham gia, và kết quả
#     không phụ thuộc vào việc tàu bay có đang ở trong/ngoài 40 NM ở từng giây.
#  3. ĐÍCH nhập lại (PTH) cách tâm 16,1 NM > 13 NM. Nếu đặt gần hơn thì chính lộ
#     điểm đích nằm trong vùng, bộ giải ghi `tranh_di_bo_qua` rồi bỏ qua — đã tự
#     bẫy mình đúng kiểu đó ba lần.
# ===========================================================================

TEN_KICH_BAN_DI = "Kich_ban_TSN-LT_NEW/VVLT-2CHUYEN-23R23L"

#: 2/3 chặng LOVBA (10,4806; 107,3904) → PTH (10,9281; 108,0719) của SID PTH 9M.
_CB_TAM = (10.779, 107.845)
_CB_BAN_KINH_NM = 8.0
#: `them_cb` lấy biên đệm mặc định `hazard_manager.BUFFER_CB_NM` = 5 NM.
_CB_BIEN_DEM_NM = 5.0
_CB_NGUONG_NM = _CB_BAN_KINH_NM + _CB_BIEN_DEM_NM
#: Dải cao của ổ mây: sàn 2000 ft, trần FL250. Phải KHAI RÕ chứ không dùng mặc
#: định FL380 — bài `test_tranh_di_tren_tran_khong_bi_be_huong` cần một chiếc bay
#: TRÊN trần, mà FL380 thì không loại tàu bay nào trong kho lên nổi.
_CB_TRAN_FL = 250.0
_CB_SAN_FT = 2000.0

#: Đủ dài để chuyến ĐI thật đi hết SID: nó nhận lệnh tránh lúc t≈1071 s, cắt lại
#: vào mạch lúc t≈1660 s và lướt sát mép biên đệm lúc t≈1842 s. Cắt ngắn hơn thì
#: phép đo cự ly nhỏ nhất đọc phải đoạn CHƯA tới chỗ sát nhất.
_DI_T_KET_THUC_S = 2000.0

#: Hai tàu QUÁ CẢNH tiêm vào, mỗi lô một tick (xem `THEM` trong `_MA_CHAY`).
#: Cả hai bay dọc vĩ tuyến cắt ngang ổ mây; khác nhau ĐÚNG một thứ là mực bay.
#: `VTX9004` ở vĩ độ 10,879 — cách tâm 6,0 NM theo phương ngang, tức **nằm
#: trong** bán kính + biên đệm 13 NM. Dải cao bị bỏ qua thì nó CHẮC CHẮN bị bẻ.
_DI_THEM = [
    ["CRE VTX9001,A320,10.779,109.30,270,20000,280"],
    ["ADDWPT VTX9001,10.779,107.30,20000,280", "LNAV VTX9001 ON"],
    ["CRE VTX9004,A359,10.879,109.30,270,30000,260"],
    ["ADDWPT VTX9004,10.879,107.30,30000,260", "LNAV VTX9004 ON"],
]

#: Chuyến ĐẾN của kịch bản nền — mốc đối chứng "không hồi quy".
_DI_TAU_DEN = "HVN1230"
#: Chuyến ĐI THẬT trên SID PTH 9M.
_DI_TAU_DI = "HVN1231"
#: Chuyến quá cảnh TRONG dải cao / TRÊN trần ổ mây.
_DI_QUA_CANH = "VTX9001"
_DI_TREN_TRAN = "VTX9004"

#: Lộ điểm CUỐI của mạch từng chiếc. Dùng để đo "có bay hết mạch không" thay vì
#: "có kẹt ở hướng vector không" — xem `test_tranh_di_khong_ket_o_huong_vector`.
_DI_DIEM_CUOI = {
    _DI_TAU_DI: (10.9280556, 108.0719444),      # PTH, DEFWPT của kịch bản
    _DI_QUA_CANH: (10.779, 107.30),
    _DI_TREN_TRAN: (10.879, 107.30),
}


@pytest.fixture(scope="session")
def vet_di(tmp_path_factory) -> dict:
    """Hai lượt: có ổ mây trên mạch tàu ĐI/quá cảnh, và đối chứng không ổ mây."""
    tmp = str(tmp_path_factory.mktemp("vatc_di"))
    vung = (f"{_CB_TAM[0]},{_CB_TAM[1]},{_CB_BAN_KINH_NM},CB,"
            f"{_CB_TRAN_FL},{_CB_SAN_FT}")
    chung = {"mode": "RULE_ONLY", "dtmult": "1", "t_end": _DI_T_KET_THUC_S,
             "scn": TEN_KICH_BAN_DI, "them": _DI_THEM}
    return {
        "co_may": _chay(tmp, "di_co_may", vung=vung, **chung),
        "doi_chung": _chay(tmp, "di_doi_chung", **chung),
    }


def _cu_ly_nho_nhat_toi_may(vet_mot_luot: dict) -> dict:
    return {
        cs: min(cu_ly(_CB_TAM, (m[1], m[2])) for m in ms)
        for cs, ms in vet_mot_luot["mau"].items()
    }


def test_tranh_di_doi_chung_that_su_xuyen_qua_o_may(vet_di):
    """ĐIỀU KIỆN CẦN: không có ổ mây thì tàu ĐI và tàu quá cảnh BAY XUYÊN qua đó.

    Thiếu bài này thì mọi bài dưới có thể ĐẠT một cách vô nghĩa — vì mạch bay vốn
    đã không đi qua chỗ ấy.
    """
    d = _cu_ly_nho_nhat_toi_may(vet_di["doi_chung"])
    for cs in (_DI_TAU_DI, _DI_QUA_CANH):
        assert d.get(cs, 1e9) < _CB_BAN_KINH_NM, (
            f"{cs} không đi qua chỗ đặt ổ mây (gần nhất {d.get(cs, -1):.2f} NM) "
            "— kịch bản đo sai chỗ"
        )


def test_tranh_di_tau_di_va_qua_canh_tranh_duoc(vet_di):
    """Bật ổ mây thì tàu ĐI và tàu quá cảnh phải ra NGOÀI bán kính + biên đệm."""
    d = _cu_ly_nho_nhat_toi_may(vet_di["co_may"])
    vi_pham = {
        cs: round(d.get(cs, -1.0), 2)
        for cs in (_DI_TAU_DI, _DI_QUA_CANH)
        if d.get(cs, 0.0) < _CB_NGUONG_NM
    }
    assert not vi_pham, f"còn chuyến vào trong {_CB_NGUONG_NM:g} NM: {vi_pham}"


def test_tranh_di_tren_tran_khong_bi_be_huong(vet_di):
    """Chiếc bay TRÊN TRẦN ổ mây phải KHÔNG bị đụng tới — dải cao độ có hiệu lực.

    Nó nằm trong bán kính + biên đệm theo phương NGANG (6,0 NM so với ngưỡng
    13 NM) nên nếu `prd_limits.GioiHanCao.chua_do_cao` bị bỏ qua thì chắc chắn bị
    bẻ hướng. Phép kiểm mạnh nhất có thể: vết phải **trùng khít tuyệt đối** với
    lượt không có ổ mây.
    """
    a = vet_di["co_may"]["mau"].get(_DI_TREN_TRAN)
    b = vet_di["doi_chung"]["mau"].get(_DI_TREN_TRAN)
    assert a and b, f"{_DI_TREN_TRAN} không có trong vết"
    assert a == b, "chiếc trên trần ổ mây bị bẻ hướng — dải cao độ không hiệu lực"
    assert min(cu_ly(_CB_TAM, (m[1], m[2])) for m in a) < _CB_NGUONG_NM, (
        "chiếc 'trên trần' lại không hề bay vào trong biên đệm — phép kiểm vô nghĩa"
    )
    assert not [
        x for x in vet_di["co_may"]["ban_ghi"] if x["callsign"] == _DI_TREN_TRAN
    ], f"{_DI_TREN_TRAN} nhận huấn lệnh trong khi nó bay trên trần ổ mây"


def test_tranh_di_co_huan_lenh_dung_nhan(vet_di):
    """Huấn lệnh tránh phải là `HDG`, mang nhãn `WX_AVOID`, và đã xuống engine."""
    bg = vet_di["co_may"]["ban_ghi"]
    wx = [b for b in bg if b.get("nhan") == "WX_AVOID" and b["lenh"] == "HDG"]
    assert wx, f"không có huấn lệnh HDG nào mang nhãn WX_AVOID: {bg}"
    assert all(b["da_phat"] for b in wx), "RULE_ONLY mà lệnh không xuống engine"
    assert {b["callsign"] for b in wx} == {_DI_TAU_DI, _DI_QUA_CANH}, (
        f"sai tập chuyến bị vector: {sorted({b['callsign'] for b in wx})}"
    )
    for b in wx:
        # Từ khoá ATWI phải là của THỜI TIẾT. `MIL` không có `\b` trong regex của
        # `atwi_analyzer` nên "MILES" bị ăn luôn — cấm ghi cự ly bằng chữ đó.
        assert "WX" in b["ly_do"], f"lý do thiếu từ khoá WX: {b['ly_do']}"
        assert "MILES" not in b["ly_do"].upper(), b["ly_do"]
        assert "SUA" not in b["ly_do"].upper(), (
            f"tránh MÂY mà lý do mang từ khoá quân sự: {b['ly_do']}"
        )


def test_tranh_di_khong_ping_pong(vet_di):
    """Mỗi chiếc chỉ được một ít lệnh, không giật qua giật lại mỗi tick.

    Đo được 30/12/2026: ĐÚNG 1 lệnh `HDG` mỗi chiếc trên cả lượt chạy 2000 s.
    Biên 3 là chỗ nới cho sai số hình học, không phải mức kỳ vọng.
    """
    bg = vet_di["co_may"]["ban_ghi"]
    for cs in (_DI_TAU_DI, _DI_QUA_CANH):
        hdg = [b for b in bg if b["callsign"] == cs and b["lenh"] == "HDG"]
        assert 1 <= len(hdg) <= 3, f"{cs} nhận {len(hdg)} lệnh HDG: {hdg}"


def test_tranh_di_nhap_lai_mach_het(vet_di):
    """Mọi đợt vòng tránh phải KẾT THÚC — không chiếc nào còn treo ở cuối lượt."""
    td = vet_di["co_may"].get("tranh_di") or {}
    assert td.get("so_lan_tranh", 0) >= 2, td
    assert td.get("so_lan_nhap_lai") == td.get("so_lan_tranh"), (
        f"còn đợt vòng tránh chưa nhập lại mạch: {td}"
    )
    assert not td.get("dang_tranh"), f"còn chiếc đang treo ở hướng vector: {td}"


def test_tranh_di_khong_ket_o_huong_vector(vet_di):
    """Vòng tránh xong phải bay HẾT mạch, không giữ hướng vector bay ra ngoài.

    ĐÂY LÀ BÀI CHO MỘT LỖI ĐÃ ĐO, không phải lo xa. Bản đầu chỉ có một đường ra
    (`LNAV ON` khi cả phần mạch phía trước đã thông) và chặng bị chặn nằm GIỮA
    hai lộ điểm (`LOVBA → PTH`) thì không vector nào gỡ được — `HVN1231` giữ
    nguyên `HDG 051` tới hết lượt, trôi từ 18,5 NM ra 63 NM khỏi ổ mây. Đo bằng
    cự ly từ mẫu CUỐI tới lộ điểm cuối của chính mạch bay, không bằng biến nội bộ.
    """
    xa = {}
    for cs, dich in _DI_DIEM_CUOI.items():
        ms = vet_di["co_may"]["mau"].get(cs)
        assert ms, f"{cs} không có trong vết"
        d = cu_ly(dich, (ms[-1][1], ms[-1][2]))
        if d > 2.0:
            xa[cs] = f"{d:.1f} NM khỏi lộ điểm cuối @t={ms[-1][0]:.0f}"
    assert not xa, f"chuyến không bay hết mạch sau khi vòng tránh: {xa}"


def test_tranh_di_khong_hoi_quy_tau_den(vet_di):
    """Chuyến ĐẾN phải KHÔNG đổi một ly nào — lớp mới chỉ đụng ngoài luồng đến.

    So vết trùng khít TUYỆT ĐỐI, không so theo dung sai: ổ mây đặt cách mạch ARR
    ≥ 23 NM nên bất kỳ sai khác nào cũng là lớp mới đã chen vào chỗ không phải
    của nó.
    """
    a = vet_di["co_may"]["mau"].get(_DI_TAU_DEN)
    b = vet_di["doi_chung"]["mau"].get(_DI_TAU_DEN)
    assert a and b, f"{_DI_TAU_DEN} không có trong vết"
    assert a == b, "vết chuyến ĐẾN đổi khi bật ổ mây ngoài khu vực của nó"
    assert not [
        x for x in vet_di["co_may"]["ban_ghi"] if x["callsign"] == _DI_TAU_DEN
    ], "chuyến ĐẾN nhận huấn lệnh từ lớp tránh ngoài luồng đến"


def test_tranh_di_khong_lam_mat_tau_bay(vet_di):
    """Lớp tránh không được làm tàu bay biến mất — bẫy `swlastwp` đã biết.

    Đường ra số 2 phát `DIRECT`, đúng loại lệnh đã từng làm tàu bay lành lặn bị
    engine xoá giữa đường, nên bài này không thừa.
    """
    a = set(vet_di["doi_chung"]["mau"])
    b = set(vet_di["co_may"]["mau"])
    assert a == b, f"lệch danh sách tàu bay: thiếu {a - b}, thừa {b - a}"
    assert not vet_di["co_may"]["loi"], vet_di["co_may"]["loi"]


def test_tranh_di_tat_vung_thi_khong_co_lenh_nao(vet_di):
    """Không ổ mây nào bật thì lớp mới phải IM LẶNG tuyệt đối (giữ opt-in)."""
    dc = vet_di["doi_chung"]
    assert not dc["ban_ghi"], f"có huấn lệnh trong lượt không vùng: {dc['ban_ghi']}"
    assert (dc.get("tranh_di") or {}).get("so_lan_tranh", 0) == 0
