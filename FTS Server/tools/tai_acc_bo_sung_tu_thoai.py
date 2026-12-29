#!/usr/bin/env python3
"""ATWI cho ACC: phần tải mà đường track KHÔNG sinh ra được, ước lượng từ thoại.

Khác hẳn `tai_vi_tri_tu_ke_hoach_bay.py`: ACC **không** tính được từ kế hoạch bay
(không có quỹ đạo thì không đặt được tàu bay vào phân khu, và 49.790 bản ghi
cất/hạ còn KHÔNG có mực bay trong khi phân khu ACC HCM chia theo dải mực bay).
Nên ở đây lấy PHƠI NHIỄM từ bản chạy track-based đã có — tức vệt bay thật — và
chỉ bổ sung SUẤT cho những mã mà đường đó không thể sinh ra.

ĐÃ ĐO (không đọc regex bằng mắt) bằng cách cho đúng bốn dạng lệnh mà
`lenh_suy_dien()` phát ra chạy qua chính bảng `patterns` của `atwi_analyzer.py`:

    HANDOFF    -> HANDOFF_COORD        ALT 35000 -> ALTITUDE_CHANGE
    HDG 270    -> VECTOR_OR_DIRECT     SPD 280   -> SPEED_CONTROL

mỗi dạng khớp ĐÚNG MỘT mã, không chồng chéo. Cộng với bốn mã suy từ số tàu
bay / số xung đột (`SURV_SCAN`, `TRAFFIC_COUNT_MONITOR`, `CONFLICT_CHECK`,
`STCA_RESPONSE`), đường track phủ 8 mã. Sáu mã còn lại nó KHÔNG BAO GIỜ sinh ra;
trong đó vị trí trực ACC có khai bốn mã:

    EC  : WEATHER_DEVIATION
    PLC : CROSS_SECTOR_COORD · MILITARY_COORD · SYSTEM_DEGRADED

Đó đúng là bốn mã tệp này bổ sung. `HANDOFF_COORD` thì KHÔNG đụng vào — đường
track đo nó bằng số lần chuyển giao phân khu THẬT (VVHN-4: 574 lần), cộng thêm
suất thoại là tính hai lần.

RANH GIỚI PHẢI GIỮ: tệp này **không sửa** bản chạy track-based và **không** đổ
lệnh giả vào bản ghi. `tests/test_atwi_tsn_lt_48chuyen.py::
test_tac_vu_khong_co_trong_kich_ban_phai_bang_0` ("Khong duoc BIA tai cho thoi
tiet/quan su/suy giam/mat dat") bắt buộc bốn mã đó bằng 0 trong bản ghi kịch
bản — và điều đó ĐÚNG, vì kịch bản không chứa các hiện tượng ấy. Tệp này trả lời
câu khác: *"nếu áp nhịp làm việc đo từ thoại thật vào chính số tàu bay thật này
thì tải ước lượng là bao nhiêu?"* Kết quả luôn ghi riêng, có nhãn ước lượng,
KHÔNG BAO GIỜ gộp vào con số chính thức.

Chạy:
    python "FTS Server/tools/tai_acc_bo_sung_tu_thoai.py" --ngay 2026-11-29
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict
from typing import Any

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DU_LIEU = os.path.join(GOC, "FTS Server", "data")

TEP_THOAI = os.path.join(DU_LIEU, "huan_lenh_thuc_te.json")
TEP_VI_TRI = os.path.join(DU_LIEU, "atwi_positions.json")
TEP_TAC_VU = os.path.join(DU_LIEU, "atwi_task_index.json")
TEP_MO_HINH = os.path.join(DU_LIEU, "atwi_models.json")

NGAY_DINH = "2026-11-29"
NGAY_DIEN_HINH = "2026-11-19"

#: Mã mà đường track-based ĐÃ phủ — tuyệt đối không bổ sung, sẽ tính hai lần.
#: Bốn mã đầu suy từ số tàu bay/số xung đột, bốn mã sau từ văn bản lệnh.
MA_TRACK_DA_PHU: frozenset[str] = frozenset({
    "SURV_SCAN", "TRAFFIC_COUNT_MONITOR", "CONFLICT_CHECK", "STCA_RESPONSE",
    "HANDOFF_COORD", "VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL",
})

#: Mã có đơn giá 0 giây nên dù đếm được vẫn góp 0 — không bổ sung làm gì.
MA_CHUA_CO_DON_GIA: frozenset[str] = frozenset({"RUNWAY_VISUAL_SCAN"})

#: Khoá đơn vị dạng `VVHN-4` = PHÂN KHU. Khoá `VVHN` trần = tổng trung tâm, phải
#: bỏ qua kẻo mỗi vị trí bị tính hai lần (lần sau với số tàu bay của cả ACC).
_RE_PHAN_KHU = re.compile(r"^(VV[A-Z]{2})-(\d+)$")


def nap_json(tep: str) -> Any:
    with open(tep, encoding="utf-8") as f:
        return json.load(f)


def doc_chuoi_cua_so(tep_csv: str) -> dict[str, list[dict]]:
    """Chuỗi theo cửa sổ của từng đơn vị, từ CSV của bản chạy track-based."""
    theo_dv: dict[str, list[dict]] = defaultdict(list)
    with open(tep_csv, encoding="utf-8-sig", newline="") as f:
        for h in csv.DictReader(f):
            theo_dv[h["don_vi"]].append({
                "giay": float(h["cua_so_bat_dau_giay"]),
                "moc_utc": h["cua_so_bat_dau_UTC"],
                "so_tau_bay": int(float(h["so_tau_bay"] or 0)),
                "tai_giay": float(h["tong_tai_giay"] or 0.0),
                "atwi": float(h["ATWI_percent"] or 0.0),
                "atwi_chua_kep": float(h["ATWI_percent_chua_kep"] or 0.0),
            })
    for ds in theo_dv.values():
        ds.sort(key=lambda w: w["giay"])
    return theo_dv


def suat_acc(thoai: dict, vi_tri_ds: list[dict]) -> dict[str, float]:
    """Suất `tren_1_tau_bay` của bàn trực ACC, đã lọc ba lớp.

    Bỏ (1) mã đường track đã phủ, (2) mã chưa có đơn giá, và (3) mã KHÔNG vị trí
    ACC nào khai báo. Thiếu lớp thứ ba thì bảng in ra có cả
    `AIRPORT_SURFACE_FEEDBACK` và `RUNWAY_SEQUENCE` — hai mã mà
    `tests/test_atwi_vi_tri_ksvkl.py` cấm gán cho ACC — khiến người đọc tưởng
    tệp này định cộng tải mặt đất cho phân khu đường dài.
    """
    g = thoai["atwi_theo_vi_tri"]["theo_loai_vi_tri"].get("ACC")
    if not g:
        return {}
    acc_khai: set[str] = set()
    for p in vi_tri_ds:
        if p.get("icao") in ("VVHN", "VVHM"):
            acc_khai.update(p.get("taskCodes") or [])
    return {
        ma: v["tren_1_tau_bay"]
        for ma, v in g["tac_vu"].items()
        if ma in acc_khai
        and ma not in MA_TRACK_DA_PHU and ma not in MA_CHUA_CO_DON_GIA
    }


def tinh_bo_sung(
    don_vi_track: dict[str, dict],
    chuoi: dict[str, list[dict]],
    vi_tri_ds: list[dict],
    suat: dict[str, float],
    don_gia: dict[str, float],
    mo_hinh: dict,
    cua_so: float,
) -> list[dict]:
    """Tải bổ sung cho từng vị trí trực ACC.

    Mẫu số của suất thoại là **tàu bay PHÂN BIỆT** (320 lượt phát / 15 tàu bay),
    nên phải nhân với `so_tau_bay` CẢ NGÀY của phân khu — KHÔNG nhân với số tàu
    bay từng cửa sổ. Một tàu bay hiện diện qua hàng chục cửa sổ; nhân theo cửa sổ
    sẽ đếm thừa đúng bấy nhiêu lần. Đây là bẫy đơn vị khác hẳn bộ sân bay, nơi
    mỗi "lượt" cất/hạ là sự kiện tức thời nằm gọn trong một cửa sổ.
    """
    giay_moi_gio = max(1, int(mo_hinh.get("availableSecondsPerAtcoPerHour", 3600)))
    ra: list[dict] = []

    # Vị trí trực ACC tra theo chính bản chạy track: mỗi đơn vị tự khai
    # `vi_tri_truc`, nên không phải đoán vị trí nào thuộc phân khu nào.
    khai_bao = {p["id"]: p for p in vi_tri_ds}

    for khoa, dv in sorted(don_vi_track.items()):
        if not str(dv.get("loai", "")).startswith("acc"):
            continue
        # MỖI VỊ TRÍ CHỈ ĐƯỢC TÍNH MỘT LẦN, Ở ĐÚNG PHÂN KHU CỦA NÓ.
        # `atwi_analyzer.py:288` lọc vị trí trực theo MÃ ICAO, nên bản ghi của
        # phân khu 4 vẫn liệt cả 8 vị trí của ACC Hà Nội, và bản ghi TỔNG trung
        # tâm (`VVHN`) thì liệt tất cả kèm `so_tau_bay` của CẢ ACC. Bản đầu của
        # tệp này lấy hết -> mỗi vị trí ra hai dòng, dòng dưới tổng trung tâm
        # gán nhầm 1.920 tàu bay cho một phân khu. Nay chỉ nhận đơn vị PHÂN KHU
        # (`VVHN-4`) và chỉ vị trí mang đúng `pk4` của đúng ICAO đó.
        m = _RE_PHAN_KHU.match(khoa)
        if not m:
            continue  # bản ghi tổng trung tâm — bỏ, tránh tính trùng
        icao_pk, so_pk = m.group(1).lower(), m.group(2)
        tien_to = f"pos-{icao_pk}-pk{so_pk}-"

        tau_bay_ngay = int(dv.get("so_tau_bay") or 0)
        ws = chuoi.get(khoa) or []
        tong_tau_bay_cua_so = sum(w["so_tau_bay"] for w in ws) or 1

        for vt in dv.get("vi_tri_truc") or []:
            if not vt["id"].startswith(tien_to):
                continue
            p = khai_bao.get(vt["id"])
            ma_khai = set((p or {}).get("taskCodes") or [])
            them = {ma: suat[ma] for ma in sorted(ma_khai & set(suat))}
            n_atco = max(1, int(vt.get("soKSVKL") or 1))
            suc_chua_cua_so = (cua_so / 3600.0) * n_atco * giay_moi_gio

            tac_vu: dict[str, Any] = {}
            giay_them = 0.0
            for ma, k in them.items():
                so_lan = k * tau_bay_ngay
                g = so_lan * don_gia.get(ma, 0.0)
                giay_them += g
                tac_vu[ma] = {
                    "suat_tren_1_tau_bay": round(k, 3),
                    "so_lan_uoc_luong": round(so_lan, 1),
                    "don_gia_giay": don_gia.get(ma, 0.0),
                    "giay": round(g, 1),
                }

            # Rải theo cửa sổ: dùng TỶ TRỌNG SỐ TÀU BAY của cửa sổ làm khoá phân
            # bổ. Đây là GIẢ ĐỊNH (hiệp đồng/thời tiết đông hơn khi đông tàu
            # bay), nhưng nó giữ nguyên tổng ngày nên không đổi con số tổng.
            dinh_them = 0.0
            dinh_gop = 0.0
            for w in ws:
                phan = w["so_tau_bay"] / tong_tau_bay_cua_so
                g_w = giay_them * phan
                dinh_them = max(dinh_them, 100.0 * g_w / suc_chua_cua_so)
                dinh_gop = max(dinh_gop, w["atwi_chua_kep"]
                               + 100.0 * g_w / suc_chua_cua_so)

            chinh_thuc_toan_cuoc = float(vt.get("ATWI_toan_cuoc") or 0.0)
            them_toan_cuoc = (100.0 * giay_them / (len(ws) * suc_chua_cua_so)
                              if ws else 0.0)
            ra.append({
                "don_vi": khoa,
                "vi_tri": vt["id"],
                "ten": vt.get("ten", ""),
                "vai_tro": "PLC" if vt["id"].endswith("-plc") else "EC",
                "so_ksvkl": n_atco,
                "so_tau_bay_ngay": tau_bay_ngay,
                "so_cua_so": len(ws),
                "ATWI_chinh_thuc_toan_cuoc": round(chinh_thuc_toan_cuoc, 2),
                "ATWI_chinh_thuc_dinh": round(float(vt.get("ATWI_dinh") or 0.0), 2),
                "ATWI_bo_sung_toan_cuoc": round(them_toan_cuoc, 2),
                "ATWI_bo_sung_dinh": round(dinh_them, 2),
                "ATWI_uoc_luong_toan_cuoc": round(
                    chinh_thuc_toan_cuoc + them_toan_cuoc, 2),
                "ATWI_uoc_luong_dinh": round(dinh_gop, 2),
                "giay_bo_sung": round(giay_them, 1),
                "tac_vu_bo_sung": tac_vu,
                "ma_khai_ma_khong_co_suat_thoai": sorted(
                    ma_khai - MA_TRACK_DA_PHU - MA_CHUA_CO_DON_GIA - set(suat)
                ),
            })
    ra.sort(key=lambda r: -r["ATWI_uoc_luong_toan_cuoc"])
    return ra


def gop_nhieu_ngay(theo_ngay: dict[str, list[dict]],
                   nguong_cao: float) -> list[dict]:
    """Gộp kết quả nhiều ngày theo vị trí trực ACC.

    Giữ riêng ba cột chính thức / bổ sung / ước lượng ở dạng trung bình, vì gộp
    chúng lại sẽ mất đúng thứ mà tệp này tồn tại để cho thấy: phần nào đo được,
    phần nào là ước lượng từ thoại.
    """
    gom: dict[str, dict] = {}
    for ngay, bang in sorted(theo_ngay.items()):
        for r in bang:
            g = gom.setdefault(r["vi_tri"], {
                "don_vi": r["don_vi"], "vi_tri": r["vi_tri"],
                "ten": r.get("ten", ""), "vai_tro": r["vai_tro"],
                "so_ksvkl": r["so_ksvkl"],
                "_ct": [], "_bs": [], "_ul": [], "_dinh_ul": [], "_tb": [],
                "_ngay": [],
            })
            g["_ct"].append(r["ATWI_chinh_thuc_toan_cuoc"])
            g["_bs"].append(r["ATWI_bo_sung_toan_cuoc"])
            g["_ul"].append(r["ATWI_uoc_luong_toan_cuoc"])
            g["_dinh_ul"].append(r["ATWI_uoc_luong_dinh"])
            g["_tb"].append(r["so_tau_bay_ngay"])
            g["_ngay"].append(ngay)

    ra: list[dict] = []
    for g in gom.values():
        ct, bs, ul = g.pop("_ct"), g.pop("_bs"), g.pop("_ul")
        dinh, tb, ngays = g.pop("_dinh_ul"), g.pop("_tb"), g.pop("_ngay")
        i = max(range(len(dinh)), key=lambda k: dinh[k])
        vuot = [n for n, d in zip(ngays, dinh, strict=True) if d > nguong_cao]
        n = len(ct)
        g.update({
            "so_ngay": n,
            "chinh_thuc_tb": round(sum(ct) / n, 2),
            "bo_sung_tb": round(sum(bs) / n, 2),
            "uoc_luong_tb": round(sum(ul) / n, 2),
            "ty_trong_bo_sung_percent": round(
                100.0 * sum(bs) / sum(ul), 1) if sum(ul) else 0.0,
            "uoc_luong_dinh_cao_nhat": round(max(dinh), 2),
            "uoc_luong_dinh_ngay": ngays[i],
            "so_ngay_dinh_vuot_nguong": len(vuot),
            "so_tau_bay_tb_moi_ngay": round(sum(tb) / n, 1),
        })
        ra.append(g)
    ra.sort(key=lambda r: -r["uoc_luong_tb"])
    return ra


def _chay_moi_ngay(a, vi_tri_ds: list[dict], don_gia: dict[str, float],
                   mo_hinh: dict, thoai: dict) -> int:
    """Chạy toàn bộ các ngày có trong thư mục kết quả track-based."""
    suat = suat_acc(thoai, vi_tri_ds)
    ngay_ds = sorted(
        d for d in os.listdir(a.ket_qua_track)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)
        and os.path.exists(os.path.join(a.ket_qua_track, d,
                                        "atwi_chi_so_thanh_phan.json"))
    )
    if not ngay_ds:
        print(f"Không có ngày nào trong {a.ket_qua_track}", file=sys.stderr)
        return 2
    nguong = float((mo_hinh.get("thresholds") or {}).get("highMax", 85))
    print(f"chạy {len(ngay_ds)} ngày: {ngay_ds[0]} → {ngay_ds[-1]}"
          f"  |  ngưỡng cao {nguong:.0f}%")

    theo_ngay: dict[str, list[dict]] = {}
    for ng in ngay_ds:
        tm = os.path.join(a.ket_qua_track, ng)
        tp = nap_json(os.path.join(tm, "atwi_chi_so_thanh_phan.json"))
        tep_cs = os.path.join(tm, "atwi_timeseries_by_unit.csv")
        chuoi = doc_chuoi_cua_so(tep_cs) if os.path.exists(tep_cs) else {}
        bang = tinh_bo_sung(tp["don_vi"], chuoi, vi_tri_ds, suat, don_gia,
                            mo_hinh, a.cua_so)
        if not bang:
            print(f"  {ng}: không có đơn vị ACC — bỏ qua", file=sys.stderr)
            continue
        theo_ngay[ng] = bang
        cao = max(bang, key=lambda r: r["ATWI_uoc_luong_toan_cuoc"])
        print(f"  {ng}: {len(bang):3d} vị trí, cao nhất"
              f" {cao['ATWI_uoc_luong_toan_cuoc']:6.1f}% ({cao['vi_tri']})")

    if not theo_ngay:
        return 2
    gop = gop_nhieu_ngay(theo_ngay, nguong)
    print(f"\nvị trí trực ACC, gộp {len(theo_ngay)} ngày:")
    print(f"  {'vị trí':<22}{'vai':<5}{'tàu bay':>9}{'chính thức':>12}"
          f"{'bổ sung':>9}{'ước lượng':>11}{'% bổ sung':>11}")
    for r in gop:
        print(f"  {r['vi_tri']:<22}{r['vai_tro']:<5}"
              f"{r['so_tau_bay_tb_moi_ngay']:>9.0f}{r['chinh_thuc_tb']:>12.1f}"
              f"{r['bo_sung_tb']:>9.1f}{r['uoc_luong_tb']:>11.1f}"
              f"{r['ty_trong_bo_sung_percent']:>10.0f}%")

    ket_qua = {
        "mo_ta": (
            "ƯỚC LƯỢNG BỔ SUNG cho vị trí trực ACC, gộp nhiều ngày. Phơi nhiễm"
            " lấy từ bản chạy track-based (vệt bay thật), suất tác vụ từ thoại"
            " thật. KHÔNG sửa và KHÔNG thay con số chính thức."
        ),
        "sinh_boi": "FTS Server/tools/tai_acc_bo_sung_tu_thoai.py --moi-ngay",
        "tham_so": {"so_ngay": len(theo_ngay), "cua_so_giay": a.cua_so,
                    "nguong_cao_percent": nguong,
                    "ngay_dau": ngay_ds[0], "ngay_cuoi": ngay_ds[-1]},
        "ma_track_da_phu_khong_bo_sung": sorted(MA_TRACK_DA_PHU),
        "suat_thoai_acc": {ma: round(k, 3) for ma, k in sorted(suat.items())},
        "han_che": [
            "Chạy 30 ngày KHÔNG làm con số chắc hơn: cùng một suất thoại (mẫu 15"
            " tàu bay phân biệt) và cùng một bộ `baseEffortSec` giả định được"
            " dùng lại cho cả 30 ngày. Nó chỉ cho biết tải dao động thế nào theo"
            " phơi nhiễm thật.",
            "Cột `ty_trong_bo_sung_percent` là thước đo mức PHỤ THUỘC vào nguồn"
            " mềm: càng cao thì con số càng ít dựa trên phép đo.",
            "Mọi hạn chế của bản một ngày giữ nguyên — xem `tai_acc_bo_sung.json`.",
        ],
        "gop_theo_vi_tri": gop,
    }
    ra = a.ra
    if ra.endswith(".json") and "moi_ngay" not in ra:
        ra = ra[:-5] + "_moi_ngay.json"
    with open(ra, "w", encoding="utf-8") as f:
        json.dump(ket_qua, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\nđã ghi:", ra)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ket-qua-track", dest="ket_qua_track",
                    default=os.path.join(GOC, "results", "atwi_thang11"),
                    help="thư mục kết quả chạy track-based")
    ap.add_argument("--ngay", default=NGAY_DINH,
                    help=f"YYYY-MM-DD, 'dinh' ({NGAY_DINH}) hoặc "
                         f"'dien-hinh' ({NGAY_DIEN_HINH})")
    ap.add_argument("--thoai", default=TEP_THOAI)
    ap.add_argument("--cua-so", dest="cua_so", type=float, default=300.0)
    ap.add_argument("--ra", default=os.path.join(DU_LIEU, "tai_acc_bo_sung.json"))
    ap.add_argument("--moi-ngay", dest="moi_ngay", action="store_true",
                    help="chạy mọi ngày có trong thư mục kết quả rồi gộp")
    a = ap.parse_args(argv)

    if a.moi_ngay:
        return _chay_moi_ngay(a, nap_json(TEP_VI_TRI),
                              {t["code"]: float(t.get("baseEffortSec") or 0.0)
                               for t in nap_json(TEP_TAC_VU)},
                              nap_json(TEP_MO_HINH)[0], nap_json(a.thoai))

    ngay = {"dinh": NGAY_DINH, "dien-hinh": NGAY_DIEN_HINH}.get(a.ngay, a.ngay)
    thu_muc = os.path.join(a.ket_qua_track, ngay)
    tep_tp = os.path.join(thu_muc, "atwi_chi_so_thanh_phan.json")
    tep_cs = os.path.join(thu_muc, "atwi_timeseries_by_unit.csv")
    for t in (tep_tp, tep_cs):
        if not os.path.exists(t):
            print(f"THIẾU: {t}", file=sys.stderr)
            print('Sinh lại bằng: python "FTS Server/tools/tinh_atwi_moi_co_so.py"'
                  " --track <tep>.track.json", file=sys.stderr)
            return 2

    tp = nap_json(tep_tp)
    chuoi = doc_chuoi_cua_so(tep_cs)
    thoai = nap_json(a.thoai)
    vi_tri_ds = nap_json(TEP_VI_TRI)
    don_gia = {t["code"]: float(t.get("baseEffortSec") or 0.0)
               for t in nap_json(TEP_TAC_VU)}
    mo_hinh = nap_json(TEP_MO_HINH)[0]

    suat = suat_acc(thoai, vi_tri_ds)
    if not suat:
        print("Không có suất thoại cho bàn trực ACC", file=sys.stderr)
        return 2

    bang = tinh_bo_sung(tp["don_vi"], chuoi, vi_tri_ds, suat, don_gia,
                        mo_hinh, a.cua_so)
    if not bang:
        print("Không tìm thấy đơn vị ACC nào trong bản chạy track", file=sys.stderr)
        return 2

    print(f"ngày {ngay}  |  cửa sổ {a.cua_so:.0f}s  |  {len(bang)} vị trí trực ACC")
    print("\nsuất thoại dùng để bổ sung (mã đường track không sinh ra được):")
    for ma, k in sorted(suat.items(), key=lambda kv: -kv[1]):
        print(f"   {ma:<22} {k:6.3f} lần/tàu bay × {don_gia.get(ma, 0):4.1f}s")

    print(f"\n{'vị trí':<26}{'vai':<5}{'tàu bay':>8}"
          f"{'chính thức':>11}{'bổ sung':>9}{'ước lượng':>11}")
    for r in bang:
        print(f"   {r['vi_tri']:<23}{r['vai_tro']:<5}{r['so_tau_bay_ngay']:>8}"
              f"{r['ATWI_chinh_thuc_toan_cuoc']:>11.1f}"
              f"{r['ATWI_bo_sung_toan_cuoc']:>9.1f}"
              f"{r['ATWI_uoc_luong_toan_cuoc']:>11.1f}")

    thieu = sorted({m for r in bang for m in r["ma_khai_ma_khong_co_suat_thoai"]})
    if thieu:
        print(f"\nmã vị trí ACC có khai mà suất thoại chưa có: {thieu}")

    ket_qua = {
        "mo_ta": (
            "ƯỚC LƯỢNG BỔ SUNG cho vị trí trực ACC. Phơi nhiễm (số tàu bay) lấy"
            " từ bản chạy track-based — vệt bay thật. Suất tác vụ lấy từ thoại"
            " điều hành bay thật. Chỉ bổ sung những mã mà đường track KHÔNG sinh"
            " ra được. KHÔNG sửa và KHÔNG thay con số chính thức."
        ),
        "sinh_boi": "FTS Server/tools/tai_acc_bo_sung_tu_thoai.py",
        "nguon": {
            "phoi_nhiem": os.path.relpath(tep_tp, GOC).replace("\\", "/"),
            "chuoi_cua_so": os.path.relpath(tep_cs, GOC).replace("\\", "/"),
            "suat_thoai": os.path.relpath(a.thoai, GOC).replace("\\", "/"),
            "mo_hinh": mo_hinh["id"],
        },
        "tham_so": {"ngay": ngay, "cua_so_giay": a.cua_so},
        "ma_track_da_phu_khong_bo_sung": sorted(MA_TRACK_DA_PHU),
        "suat_thoai_acc": {ma: round(k, 3) for ma, k in sorted(suat.items())},
        "han_che": [
            "Đây là ƯỚC LƯỢNG, không phải phép đo. Suất thoại trích từ hồ sơ điều"
            " tra sự cố — KHÔNG phải mẫu ngẫu nhiên của khai thác bình thường,"
            " nên SYSTEM_DEGRADED và WEATHER_DEVIATION nhiều khả năng cao hơn"
            " ngày thường.",
            "Mẫu số suất ACC chỉ 15 tàu bay phân biệt trên 23 tệp. Mẫu nhỏ; riêng"
            " `CROSS_SECTOR_COORD` và `MILITARY_COORD` mỗi mã chỉ dựa trên 7 lượt"
            " hiệp đồng tiếng Việt.",
            "Mọi `baseEffortSec` đều ở mức `evidenceLevel: assumed`. Nhân một"
            " suất đo được với một đơn giá giả định thì tích vẫn là giả định.",
            "Phép rải theo cửa sổ dùng tỷ trọng số tàu bay làm khoá phân bổ — giả"
            " định rằng hiệp đồng và xử lý thời tiết đông hơn khi đông tàu bay."
            " Nó giữ nguyên TỔNG ngày nên cột `toan_cuoc` không phụ thuộc giả"
            " định này; chỉ cột `dinh` mới phụ thuộc.",
            "`CROSS_SECTOR_COORD` vốn KHÔNG có khoá trong `window_counts` của"
            " `atwi_analyzer.py` (đã ghi ở tinh_atwi_moi_co_so.py:2471,"
            " docs/ATWI_ASSESSMENT_THANG11.md:580 và docs/PLC_AIDC_RA_SOAT.md"
            ":742). Tệp này KHÔNG vá chỗ đó — chỉ ước lượng bên ngoài.",
            "`HANDOFF_COORD` KHÔNG được bổ sung: đường track đo nó bằng số lần"
            " chuyển giao phân khu thật. Cộng suất thoại vào là tính hai lần.",
        ],
        "theo_vi_tri": bang,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(ket_qua, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\nđã ghi:", a.ra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
