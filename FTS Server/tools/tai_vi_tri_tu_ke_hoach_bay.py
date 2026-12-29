#!/usr/bin/env python3
"""Tải công việc từng VỊ TRÍ TRỰC, tính thẳng từ KẾ HOẠCH BAY.

Đây là nửa còn lại của cặp nguồn mà ATWI cần:

* **Thoại** (`huan_lenh_thuc_te.json`, khoá `atwi_theo_vi_tri`) cho biết mỗi tàu
  bay thì một loại vị trí phải làm **bao nhiêu lần** mỗi tác vụ — tức SUẤT.
* **Kế hoạch bay** (`fpl_thang11_hop_nhat.json`) cho biết **có bao nhiêu tàu bay**
  ở sân nào, vào cửa sổ thời gian nào — tức PHƠI NHIỄM.

Nhân hai thứ đó ra số lần tác vụ, nhân tiếp `baseEffortSec` ra giây công việc,
chia cho sức chứa thì ra ATWI cho **từng vị trí trực**, không cần chạy mô phỏng.

VÌ SAO CẦN BỘ NÀY — và nói cho đúng, vì cách diễn đạt đầu tiên đã SAI:

Vị trí **GCU** khai đúng MỘT mã `AIRPORT_SURFACE_FEEDBACK`, còn vị trí **PLC**
khai 5 mã trong đó 4 thuộc nhóm `CROSS_SECTOR_COORD` / `HANDOFF_COORD` /
`MILITARY_COORD` / `SYSTEM_DEGRADED`. Trên đường track-based, những mã đó ra 0.

**Số 0 đó KHÔNG phải khiếm khuyết — nó ĐÚNG, và đang được test bảo vệ:**

* `tests/test_atwi_tsn_lt_48chuyen.py::test_tac_vu_khong_co_trong_kich_ban_phai_bang_0`
  — *"Không được BỊA tải cho thời tiết/quân sự/suy giảm/mặt đất"* — bắt buộc bốn
  mã đó bằng 0 ở MỌI cửa sổ, vì kịch bản không chứa các hiện tượng ấy.
* `...::test_gcu_bang_0_vi_chua_mo_phong_pha_lan` — *"GCU chỉ có tác vụ mặt đất,
  mà kịch bản chưa mô phỏng lăn → ĐÚNG BẰNG 0. Đây KHÔNG phải lỗi dữ liệu."*

Nghĩa là tệp này **không vá một lỗi**. Nó trả lời một CÂU HỎI KHÁC:

    track-based : "kịch bản mô phỏng NÀY tạo ra bao nhiêu tải?"  -> 0 là đúng,
                  vì trong kịch bản không có thời tiết/quân sự/lăn.
    tệp này     : "một LỊCH BAY THẬT, với nhịp làm việc đo từ THOẠI THẬT, thì
                  ước lượng ra bao nhiêu tải?"  -> khác 0, vì ngoài đời có.

⚠ HỆ QUẢ BẮT BUỘC: **không được đấu nguồn suất thoại vào đường track-based.** Làm
thế chính là "bịa tải cho thời tiết/quân sự/suy giảm/mặt đất" mà bài test trên
cấm. Hai đường phải đứng riêng, và mọi con số ở đây là **ƯỚC LƯỢNG từ suất lịch
sử**, không bao giờ được gọi là "đo được cho kịch bản".

KHÁC GÌ `tinh_atwi_moi_co_so.py`: bộ kia ăn `--track` (vệt bay thật hoặc do chạy
headless sinh), nên đo được xung đột và chuyển giao phân khu. Bộ này ăn kế hoạch
bay, **không có quỹ đạo** nên KHÔNG đo được `CONFLICT_CHECK`, `STCA_RESPONSE`,
`RUNWAY_VISUAL_SCAN` — các mã đó để 0 và liệt ở `khong_do_duoc_tu_ke_hoach_bay`.

Chạy:
    python "FTS Server/tools/tai_vi_tri_tu_ke_hoach_bay.py" --ngay 2026-11-29
    python "FTS Server/tools/tai_vi_tri_tu_ke_hoach_bay.py" --ngay tat-ca --cua-so 3600
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from typing import Any

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DU_LIEU = os.path.join(GOC, "FTS Server", "data")

TEP_FPL = os.path.join(DU_LIEU, "fpl_thang11_hop_nhat.json")
TEP_THOAI = os.path.join(DU_LIEU, "huan_lenh_thuc_te.json")
TEP_VI_TRI = os.path.join(DU_LIEU, "atwi_positions.json")
TEP_TAC_VU = os.path.join(DU_LIEU, "atwi_task_index.json")
TEP_MO_HINH = os.path.join(DU_LIEU, "atwi_models.json")

#: Ngày đỉnh và ngày điển hình đã chốt ở `docs/FPL_THANG11_HOP_NHAT.md` mục 1.
NGAY_DINH = "2026-11-29"
NGAY_DIEN_HINH = "2026-11-19"

#: Tác vụ mà hàm sản phẩm tính THEO ĐỊNH NGHĨA là một lần cho mỗi tàu bay trong
#: mỗi cửa sổ (`atwi_analyzer.py:378-379`). Chép đúng quy ước đó để hai bộ đặt
#: cạnh nhau so được; KHÔNG lấy suất thoại cho hai mã này.
TAC_VU_THEO_SO_TAU_BAY: frozenset[str] = frozenset(
    {"SURV_SCAN", "TRAFFIC_COUNT_MONITOR"}
)

#: Tác vụ cần QUỸ ĐẠO mới đo được — kế hoạch bay không có. Để 0 và nói rõ.
TAC_VU_CAN_QUY_DAO: frozenset[str] = frozenset(
    {"CONFLICT_CHECK", "STCA_RESPONSE"}
)

#: Tác vụ đã khai trong bộ mã nhưng CHƯA có đơn giá (baseEffortSec = 0), nên dù
#: đếm được vẫn góp 0 giây. Không phải lỗi của bộ này.
#: (`RUNWAY_VISUAL_SCAN` — xem `atwi_task_index.json`.)


# ---------------------------------------------------------------------------
# Nạp dữ liệu
# ---------------------------------------------------------------------------


def nap_json(tep: str) -> Any:
    with open(tep, encoding="utf-8") as f:
        return json.load(f)


def duong_dan_ghi_nhan(tep: str) -> str:
    """Đường dẫn để GHI VÀO kết quả.

    `relpath` thuần cho ra `../../../FTS Server/data/...` khi tệp nằm ngoài kho
    mã (ví dụ chạy worktree nhưng đọc dữ liệu ở cây production) — đường dẫn đó
    vô nghĩa với người đọc sau. Nếu tên tệp trùng tệp chuẩn thì ghi đường dẫn
    chuẩn trong kho mã; ngược lại ghi nguyên đường dẫn tuyệt đối.
    """
    t = os.path.abspath(tep)
    if t.startswith(os.path.abspath(GOC) + os.sep):
        return os.path.relpath(t, GOC).replace("\\", "/")
    chuan = os.path.join(DU_LIEU, os.path.basename(t))
    if os.path.basename(t) == os.path.basename(chuan):
        return (os.path.relpath(chuan, GOC).replace("\\", "/")
                + "  (lần chạy này đọc từ: " + t.replace("\\", "/") + ")")
    return t.replace("\\", "/")


#: Loại bàn mà suất thoại KHÔNG đo riêng, phải mượn suất của bàn khác.
#: `CTR` = sân lẻ, MỘT kiểm soát viên làm cả đài + tiếp cận + mặt đất (30/88 vị
#: trí, xem `atwi_positions.json`). Mượn suất `TWR` vì đó là bàn duy nhất có đủ
#: cả 12 mã trong bảng suất, và phần việc trội của CTR sân lẻ là việc đài.
#: KHÔNG cộng dồn TWR+APP+GCU: một tàu bay chỉ cần mỗi tác vụ một lần, dù một
#: người hay ba người cùng làm — cộng dồn là tính ba lần.
BI_DANH_BAN_TRUC: dict[str, str] = {"CTR": "TWR"}


def loai_ban_truc(ma_vi_tri: str, ten: str) -> str:
    """Quy một vị trí trực về loại bàn mà suất thoại phân biệt.

    Suất thoại đo theo TWR / APP / GCU / ACC (nhãn người nói trong bản chép).
    `atwi_positions.json` thì đặt mã kiểu `pos-vvts-app-tmc-plc`, nên bóc từ mã.
    """
    phan = ma_vi_tri.lower().split("-")
    for p in phan:
        if p in ("twr", "tower"):
            return "TWR"
        if p in ("app", "tma", "arr", "tmc"):
            return "APP"
        if p in ("gcu", "gnd", "smc"):
            return "GCU"
        if p == "ctr":
            return "CTR"
        if p in ("acc", "ec", "plc") and "acc" in ma_vi_tri.lower():
            return "ACC"
        if p in ("del", "clr"):
            return "DEL"
    t = (ten or "").lower()
    for khoa, ra in (("twr", "TWR"), ("app", "APP"), ("gcu", "GCU"),
                     ("acc", "ACC"), ("ctr", "CTR")):
        if khoa in t:
            return ra
    return "KHAC"


def ban_lay_suat(loai: str) -> str:
    """Bàn trực mà suất thoại được lấy từ đó (có thể khác bàn thật)."""
    return BI_DANH_BAN_TRUC.get(loai, loai)


def vai_tro_vi_tri(ma_vi_tri: str) -> str:
    """EC (trực điều hành) / PLC (trực hiệp đồng) / đơn (không tách)."""
    p = ma_vi_tri.lower()
    if p.endswith("-ec") or "-ec-" in p:
        return "EC"
    if p.endswith("-plc") or "-plc-" in p or "coord" in p:
        return "PLC"
    return "don"


def chieu_phu_trach(ma_vi_tri: str) -> frozenset[str]:
    """Vị trí này nhận lượt CẤT, lượt HẠ, hay cả hai.

    Bản nháp đầu phát toàn bộ lượt của sân cho MỌI vị trí, nên
    `pos-vvts-app-arr-ec` và `pos-vvts-app-tmc-ec` ra **số y hệt nhau** — dấu
    hiệu rõ ràng là phép tính sai, vì phân khu ARR và TMC không cùng làm một
    việc. Chiều cất/hạ vốn đã có sẵn trong kế hoạch bay, chỉ là bị vứt đi.

    NGUỒN: `FTS Server/data/app_tmc_arr_rules_vvts_vvnb.json`, khoá `chia_tai`
    (đặc tả nghiệp vụ người dùng cung cấp 28/12/2026, dẫn MANOPS APP/TWR TSN
    04/2025). KHÔNG suy diễn từ tên vị trí.

    * `arr` → chỉ lượt HẠ. `chia_tai.ARR.luong = "den"`.
    * `tmc` → **CẢ HAI**. `chia_tai.TMC.luong_di_phan_tram = 100`, và nhiệm vụ
      còn gồm *"Luồng đến vòng ngoài và bay chờ: quản lý trì hoãn…"*, bàn sang
      ARR khoảng 7 NM trước ranh giới (VVTS) / tại `BISAX`-`SUBUP` ở ≥6.000 ft
      (VVNB). Nghĩa là một chuyến ĐẾN đi qua TMC **rồi mới** tới ARR.
    * `dep` → chỉ lượt CẤT (tên gọi tường minh, chưa sân nào dùng).
    * TWR / GCU / APP không tách → cả hai, vì một đài phục vụ cả hai chiều.

    BẢN NHÁP ĐẦU ĐẶT `tmc → chỉ lượt cất` — SAI, và sai vì **tự bịa luật trong
    khi đặc tả đã có sẵn trong kho**. Hậu quả đo được: TMC hụt mất toàn bộ luồng
    đến (VVTS 373 thay vì 749 lượt). Ghi nhớ dự án cũng đã nói sẵn *"một chuyến
    đi qua cả TMC rồi ARR thì đếm ở cả hai đơn vị"*.
    """
    p = ma_vi_tri.lower().split("-")
    if "arr" in p:
        return frozenset({"ha"})
    if "dep" in p:
        return frozenset({"cat"})
    return frozenset({"cat", "ha"})


# ---------------------------------------------------------------------------
# Bước 1 — phơi nhiễm: bao nhiêu tàu bay, ở sân nào, cửa sổ nào
# ---------------------------------------------------------------------------


def phoi_nhiem(
    chuyen_bay: list[dict], ngay: str | None, cua_so: float
) -> tuple[dict[str, Counter[int]], dict[str, Any]]:
    """Đếm lần cất/hạ cánh theo (sân bay, cửa sổ).

    BẪY ĐÃ BIẾT của bộ dữ liệu này (`docs/FPL_THANG11_DATA_AUDIT.md`): cột
    `trang_thai` (`ARR`/`DEP`/`CNL`) là TRẠNG THÁI BẢN GHI chứ KHÔNG phải chiều
    bay — có 2.067 bản ghi mã `ARR` mà đường bay `VVNB→WMKK`, tức rời Việt Nam.
    Nên chiều bay ở đây căn theo ĐỊA LÝ `adep`/`ades` bắt đầu bằng `VV`, đúng
    như bản kiểm kê kết luận. Căn theo mã loại cho tỷ lệ vào/ra 3:1, vô lý.
    """
    dem: dict[tuple[str, str], Counter[int]] = defaultdict(Counter)
    thieu_gio = Counter()
    bo_huy = 0
    dung = 0
    san_bay_gap: Counter[str] = Counter()

    for r in chuyen_bay:
        if r.get("nguon") != "cat_ha":
            continue  # quá cảnh: không sinh lần cất/hạ nào trên sân
        if ngay and r.get("ngay") != ngay:
            continue
        if not r.get("movement_tai_vn"):
            bo_huy += 1
            continue
        for khoa_san, khoa_gio, chieu in (
            ("adep", "gio_cat_utc", "cat"),
            ("ades", "gio_ha_utc", "ha"),
        ):
            san = (r.get(khoa_san) or "").strip().upper()
            if not san.startswith("VV"):
                continue
            t = r.get(khoa_gio)
            if t is None:
                thieu_gio[chieu] += 1
                continue
            dem[(san, chieu)][int(float(t) // cua_so)] += 1
            san_bay_gap[san] += 1
            dung += 1

    return dem, {
        "so_luot_tinh_duoc": dung,
        "so_luot_thieu_gio": dict(thieu_gio),
        "so_ban_ghi_khong_movement": bo_huy,
        "so_san_bay": len({s for s, _c in dem}),
        "so_luot_theo_chieu": {
            c: sum(sum(w.values()) for (_s, cc), w in dem.items() if cc == c)
            for c in ("cat", "ha")
        },
        "top_san_bay": dict(san_bay_gap.most_common(10)),
    }


# ---------------------------------------------------------------------------
# Bước 2 — nhân suất thoại với phơi nhiễm
# ---------------------------------------------------------------------------


def suat_thoai(thoai: dict) -> dict[str, dict[str, float]]:
    """Suất `tren_1_tau_bay` theo loại bàn trực, bỏ hai mã tính theo số tàu bay."""
    ra: dict[str, dict[str, float]] = {}
    for loai, g in thoai["atwi_theo_vi_tri"]["theo_loai_vi_tri"].items():
        ra[loai] = {
            ma: v["tren_1_tau_bay"]
            for ma, v in g["tac_vu"].items()
            if ma not in TAC_VU_THEO_SO_TAU_BAY
        }
    return ra


def tinh(
    dem: dict[tuple[str, str], Counter[int]],
    vi_tri_ds: list[dict],
    suat: dict[str, dict[str, float]],
    don_gia: dict[str, float],
    mo_hinh: dict,
    cua_so: float,
    mot_ngay: bool = False,
) -> tuple[list[dict], list[dict], list[dict]]:
    """Trả về (bảng tổng hợp theo vị trí, bảng chuỗi theo cửa sổ, vị trí bỏ qua)."""
    giay_moi_gio = max(1, int(mo_hinh.get("availableSecondsPerAtcoPerHour", 3600)))
    co_san = {s for s, _c in dem}
    tong_hop: list[dict] = []
    chuoi: list[dict] = []
    bo_qua: list[dict] = []

    # Lưới cửa sổ DÙNG CHUNG cho mọi vị trí, trải từ cửa sổ sớm nhất tới muộn
    # nhất của toàn bộ dữ liệu. Thiếu lưới chung thì mỗi vị trí có mẫu số khác
    # nhau và không đặt cạnh nhau so được — đúng lý do `ghi_ban_ghi()` của
    # `tinh_atwi_moi_co_so.py` phải ghi hai mốc thời gian vào `event_log`.
    moi_w = [w for c in dem.values() for w in c]
    w_dau, w_cuoi = (min(moi_w), max(moi_w)) if moi_w else (0, 0)
    so_cua_so_quan_sat = w_cuoi - w_dau + 1

    # MẪU SỐ CỦA CON SỐ TOÀN CUỘC. Quy ước của chính bộ dữ liệu (`quy_uoc` trong
    # fpl_thang11_hop_nhat.json): `gio_*_utc` là "giây kể từ 00:00 UTC của trường
    # `ngay`; có thể ÂM (hôm trước) hoặc >86400 (hôm sau)". Đo trên ngày đỉnh:
    # 119/2.253 mốc ≥ 86400, mốc muộn nhất 116.100 s = 32 h 15 m. Lấy dải quan
    # sát làm mẫu số thì một ngày hoá ra 388 cửa sổ (32,3 h), trong đó 8 giờ
    # cuối gần như rỗng — con số toàn cuộc bị LOÃNG và không so được với bản
    # chạy track-based (mẫu số ~24 h).
    #
    # Nên khi lọc đúng MỘT ngày thì mẫu số là tròn 24 giờ. Lượt thuộc phần đuôi
    # qua nửa đêm vẫn được tính vào TỬ SỐ — đó là việc thật, chỉ ghi sang hôm
    # trước.
    so_cua_so_toan_cuoc = (round(86400.0 / cua_so) if mot_ngay
                           else so_cua_so_quan_sat)

    for p in vi_tri_ds:
        icao = p.get("icao") or ""
        if icao not in co_san:
            # Vị trí có khai báo nhưng cơ sở không xuất hiện trong kế hoạch bay.
            # Hai nguyên nhân khác hẳn nhau, phải tách: ACC thì thiếu quỹ đạo
            # (bản chất phương pháp), còn sân bay thì thiếu chuyến (lỗ hổng dữ
            # liệu — VVCM Cà Mau và VVLT Long Thành KHÔNG có bản ghi nào trong
            # cả 30 ngày). Lặng lẽ bỏ qua thì người đọc tưởng đã phủ hết.
            bo_qua.append({
                "vi_tri": p["id"], "icao": icao,
                "loai_ban": loai_ban_truc(p["id"], p.get("name", "")),
                "ly_do": ("cơ sở ACC — kế hoạch bay không có quỹ đạo nên không"
                          " đặt được tàu bay vào phân khu"
                          if loai_ban_truc(p["id"], p.get("name", "")) == "ACC"
                          else "sân bay không có chuyến nào trong dữ liệu"),
            })
            continue
        loai = loai_ban_truc(p["id"], p.get("name", ""))
        chieu = chieu_phu_trach(p["id"])
        phoi: Counter[int] = Counter()
        for c in chieu:
            phoi.update(dem.get((icao, c), Counter()))
        ma_tac_vu = sorted(p.get("taskCodes") or [])
        if not ma_tac_vu:
            tong_hop.append({
                "vi_tri": p["id"], "icao": icao, "loai_ban": loai,
                "vai_tro": vai_tro_vi_tri(p["id"]), "so_ksvkl": p.get("atcoCount") or 1,
                "chieu_phu_trach": sorted(chieu),
                "ghi_chu": "taskCodes rỗng — không tính được gì",
                "ATWI_toan_cuoc_percent": 0.0,
                "ATWI_tb_percent": 0.0, "ATWI_max_percent": 0.0,
                "tong_giay": 0.0, "so_cua_so_co_chuyen": 0,
                "so_cua_so_toan_cuoc": so_cua_so_toan_cuoc,
                "so_cua_so_quan_sat": so_cua_so_quan_sat, "so_luot": 0,
                "tac_vu": {}, "thieu_suat_thoai": [], "khong_do_duoc": [],
            })
            continue

        n_atco = max(1, int(p.get("atcoCount") or 1))
        suc_chua = (cua_so / 3600.0) * n_atco * giay_moi_gio
        ban_suat = ban_lay_suat(loai)
        suat_loai = suat.get(ban_suat, {})

        thieu: list[str] = []
        khong_do: list[str] = []
        he_so: dict[str, float] = {}
        for ma in ma_tac_vu:
            if ma in TAC_VU_THEO_SO_TAU_BAY:
                he_so[ma] = 1.0
            elif ma in TAC_VU_CAN_QUY_DAO:
                khong_do.append(ma)
            elif ma in suat_loai:
                he_so[ma] = suat_loai[ma]
            else:
                thieu.append(ma)

        cong_tac_vu: dict[str, dict[str, float]] = {}
        tong_giay = 0.0
        atwi_ds: list[float] = []
        tong_luot = 0
        for w, n in sorted(phoi.items()):
            giay_w = 0.0
            for ma, k in he_so.items():
                so_lan = k * n
                g = so_lan * don_gia.get(ma, 0.0)
                giay_w += g
                m = cong_tac_vu.setdefault(ma, {"so_lan": 0.0, "giay": 0.0})
                m["so_lan"] += so_lan
                m["giay"] += g
            tong_giay += giay_w
            tong_luot += n
            a = 100.0 * giay_w / suc_chua
            atwi_ds.append(a)
            chuoi.append({
                "vi_tri": p["id"], "icao": icao, "loai_ban": loai,
                "cua_so": w, "giay_bat_dau_UTC": int(w * cua_so),
                "so_luot": n, "giay_cong_viec": round(giay_w, 1),
                "ATWI_percent": round(a, 2),
            })

        tong_hop.append({
            "vi_tri": p["id"], "icao": icao, "loai_ban": loai,
            "vai_tro": vai_tro_vi_tri(p["id"]), "so_ksvkl": n_atco,
            "chieu_phu_trach": sorted(chieu),
            "suat_lay_tu_ban": ban_suat,
            "suat_la_bi_danh": ban_suat != loai,
            "ten": p.get("name", ""),
            # `ATWI_toan_cuoc` chia cho sức chứa của TOÀN BỘ dải thời gian (kể cả
            # cửa sổ ban đêm không có chuyến nào) — cùng định nghĩa với cột
            # `ATWI_toan_cuoc` của bản chạy track-based, nên hai bên so được.
            # `ATWI_tb_percent` chỉ trung bình trên các cửa sổ CÓ chuyến, nên luôn
            # cao hơn; giữ cả hai vì chúng trả lời hai câu khác nhau.
            "ATWI_toan_cuoc_percent": round(
                100.0 * tong_giay / (so_cua_so_toan_cuoc * suc_chua), 2
            ) if suc_chua else 0.0,
            "ATWI_tb_percent": round(sum(atwi_ds) / len(atwi_ds), 2) if atwi_ds else 0.0,
            "ATWI_max_percent": round(max(atwi_ds), 2) if atwi_ds else 0.0,
            "tong_giay": round(tong_giay, 1),
            "so_cua_so_co_chuyen": len(atwi_ds),
            "so_cua_so_toan_cuoc": so_cua_so_toan_cuoc,
            "so_cua_so_quan_sat": so_cua_so_quan_sat,
            "so_luot": tong_luot,
            "tac_vu": {
                ma: {"so_lan": round(v["so_lan"], 1), "giay": round(v["giay"], 1),
                     "don_gia": don_gia.get(ma, 0.0)}
                for ma, v in sorted(cong_tac_vu.items(), key=lambda kv: -kv[1]["giay"])
            },
            "thieu_suat_thoai": thieu,
            "khong_do_duoc": khong_do,
        })

    tong_hop.sort(key=lambda r: -r["ATWI_max_percent"])
    return tong_hop, chuoi, bo_qua


def cap_ec_plc_trung_task_codes(vi_tri_ds: list[dict]) -> dict[str, Any]:
    """LIỆT KÊ các cặp EC/PLC khai `taskCodes` trùng khít. KHÔNG gán nhãn lỗi.

    ⚠ ĐÃ TỪNG KẾT LUẬN SAI Ở ĐÂY. Bản đầu gọi đây là "lỗi dữ liệu, cùng một việc
    bị tính hai lần". Sai với phần lớn các cặp: **ở đài kiểm soát tại sân nhỏ,
    công việc EC và PLC NHƯ NHAU** — người dùng chốt 24/12/2026 — nên trùng bộ mã
    là CỐ Ý và đã được khoá bởi
    `tests/test_atwi_vi_tri_ksvkl.py::test_san_le_ec_va_plc_cung_bo_ma_tac_vu`
    (nhóm `SAN_LE`, 15 sân). Hai vị trí ra số y hệt nhau ở các sân đó là ĐÚNG
    THIẾT KẾ, không phải triệu chứng.

    Riêng `pos-vvci-app-phankhu-ec/plc` (13 mã) thì đúng là lệch — nhưng cũng
    **đã được ghi nhận từ trước** trong `LECH_VAI_DA_BIET` của chính tệp test ấy,
    kèm lý do chưa sửa (sửa sẽ làm lệch số so với báo cáo đã phát hành).

    Nên hàm này chỉ ĐẾM và LIỆT KÊ. Việc phân định cặp nào cố ý, cặp nào lệch
    thuộc về `tests/test_atwi_vi_tri_ksvkl.py` — đó là nơi ghi ý định thiết kế,
    và cũng là nguồn duy nhất của danh sách `SAN_LE`/`LECH_VAI_DA_BIET`. Chép
    danh sách đó sang đây sẽ tạo nguồn sự thật thứ hai.
    """
    theo_ma = {p["id"]: p for p in vi_tri_ds}
    trung: list[dict] = []
    tong_cap = 0
    for ma, p in theo_ma.items():
        if not ma.endswith("-ec"):
            continue
        ma_plc = ma[:-3] + "-plc"
        q = theo_ma.get(ma_plc)
        if not q:
            continue
        tong_cap += 1
        a, b = sorted(p.get("taskCodes") or []), sorted(q.get("taskCodes") or [])
        if a and a == b:
            trung.append({"ec": ma, "plc": ma_plc, "so_ma_tac_vu": len(a)})
    return {
        "y_nghia": (
            "LIỆT KÊ, KHÔNG phải danh sách lỗi. Ở đài kiểm soát tại sân nhỏ"
            " (nhóm SAN_LE), công việc EC và PLC NHƯ NHAU — người dùng chốt"
            " 24/12/2026 — nên trùng bộ mã là CỐ Ý và hai vị trí ra số y hệt nhau"
            " là đúng thiết kế."
        ),
        "nguon_phan_dinh": (
            "tests/test_atwi_vi_tri_ksvkl.py — `SAN_LE` +"
            " `test_san_le_ec_va_plc_cung_bo_ma_tac_vu` (cố ý) và"
            " `LECH_VAI_DA_BIET` (lệch đã ghi nhận, chưa sửa vì sẽ lệch số so với"
            " báo cáo đã phát hành). Đừng chép hai danh sách đó sang đây."
        ),
        "tong_so_cap_ec_plc": tong_cap,
        "so_cap_trung_khit": len(trung),
        "cap_trung_khit": trung,
    }


def doi_chieu_voi_track(
    tong_hop: list[dict], tep_track: str
) -> dict[str, Any] | None:
    """So với bản chạy TRACK-BASED cùng ngày — phép kiểm độc lập mạnh nhất có.

    Hai đường hoàn toàn khác nhau: bên kia đi từ vệt bay thật qua
    `atwi_analyzer.py`, bên này đi từ kế hoạch bay nhân suất thoại. Trùng nhau ở
    cột đỉnh thì cả hai cùng đúng; lệch thì ít nhất một bên sai và phải tìm ra
    bên nào TRƯỚC khi dùng số.
    """
    if not os.path.exists(tep_track):
        return None
    d = nap_json(tep_track)
    # Một vị trí xuất hiện ở nhiều khoá đơn vị (VVTS, VVTS-TWR, VVTS-APP). Lấy
    # bản ghi của cơ sở GỘP (khoá không có hậu tố) vì đó là phạm vi tương đương
    # với cách tệp này gán toàn bộ lượt của sân cho vị trí.
    track: dict[str, dict] = {}
    for khoa, v in (d.get("don_vi") or {}).items():
        if "-" in khoa:
            continue
        for vt in v.get("vi_tri_truc") or []:
            track[vt["id"]] = vt

    hang = []
    for r in tong_hop:
        t = track.get(r["vi_tri"])
        if not t:
            continue
        hang.append({
            "vi_tri": r["vi_tri"],
            "loai_ban": r["loai_ban"],
            "vai_tro": r["vai_tro"],
            "ke_hoach_bay_dinh": r["ATWI_max_percent"],
            "track_dinh": t.get("ATWI_dinh"),
            "ke_hoach_bay_toan_cuoc": r["ATWI_toan_cuoc_percent"],
            "track_toan_cuoc": t.get("ATWI_toan_cuoc"),
        })
    hang.sort(key=lambda x: -(x["track_dinh"] or 0))

    bang_0_track = [h["vi_tri"] for h in hang if not h["track_dinh"]]
    co_so_ben_nay = [h for h in hang if h["ke_hoach_bay_dinh"] > 0]

    # Mức độ khớp phải đo trên TOÀN BỘ vị trí so được, không chỉ nhìn vài dòng
    # đầu bảng. Sắp theo đỉnh của bản track thì các sân lớn lên đầu và trông rất
    # khớp, trong khi phần đuôi lệch tới cả chục lần.
    ty: list[float] = [h["ke_hoach_bay_dinh"] / h["track_dinh"]
                       for h in hang if h["track_dinh"]]
    ty.sort()
    trong_khoang = sum(1 for t in ty if 0.8 <= t <= 1.25)
    return {
        "tep_doi_chieu": tep_track.replace("\\", "/"),
        "y_nghia": (
            "Hai đường độc lập: track-based qua atwi_analyzer, và kế hoạch bay"
            " nhân suất thoại. Cột đỉnh trùng nhau thì cả hai cùng đúng."
        ),
        "so_vi_tri_so_duoc": len(hang),
        "vi_tri_track_cham_0": bang_0_track,
        "so_vi_tri_track_cham_0": len(bang_0_track),
        "so_vi_tri_ben_nay_khac_0": len(co_so_ben_nay),
        "muc_do_khop": {
            "so_vi_tri_co_ca_hai_so": len(ty),
            "ty_le_trung_vi": round(ty[len(ty) // 2], 2) if ty else None,
            "ty_le_thap_nhat": round(min(ty), 2) if ty else None,
            "ty_le_cao_nhat": round(max(ty), 2) if ty else None,
            "so_vi_tri_trong_khoang_25_percent": trong_khoang,
            "doc_nhu_the_nao": (
                "Khớp tốt ở các vị trí BẬN NHẤT (sân lớn, cả hai bên đều nhiều"
                " dữ liệu), lệch mạnh ở sân lẻ — ở đó bản track chỉ đếm mẫu nằm"
                " TRONG vùng CTR nên nhiều chuyến chỉ bay qua thì không tính,"
                " còn tệp này đếm mọi chuyến có lịch cất/hạ. ⇒ con số tuyệt đối"
                " của tệp này CHƯA được kiểm chứng ngoài nhóm sân lớn."
            ),
        },
        "chi_tiet": hang,
    }


def doi_chung_khong_co_thoai(
    tong_hop: list[dict], don_gia: dict[str, float]
) -> dict[str, Any]:
    """Nếu KHÔNG có nguồn thoại thì từng vị trí còn lại bao nhiêu.

    Đây là phép đối chứng quan trọng nhất của tệp này: nó cho thấy nguồn thoại
    thay đổi bức tranh tới mức nào, và vị trí nào trước đây chấm đúng 0.
    """
    truoc: list[dict] = []
    for r in tong_hop:
        giay_khong_thoai = sum(
            v["giay"] for ma, v in r["tac_vu"].items()
            if ma in TAC_VU_THEO_SO_TAU_BAY
        )
        ty = r["tong_giay"] and giay_khong_thoai / r["tong_giay"]
        truoc.append({
            "vi_tri": r["vi_tri"], "loai_ban": r["loai_ban"], "vai_tro": r["vai_tro"],
            "giay_khi_khong_co_thoai": round(giay_khong_thoai, 1),
            "giay_khi_co_thoai": r["tong_giay"],
            "ty_le_phan_khong_thoai": round(100.0 * ty, 1) if r["tong_giay"] else 0.0,
        })
    bang_0 = [t["vi_tri"] for t in truoc if t["giay_khi_khong_co_thoai"] == 0]
    return {
        "y_nghia": (
            "Cột `giay_khi_khong_co_thoai` chỉ giữ hai tác vụ giám sát mà hàm sản"
            " phẩm tính theo số tàu bay. Mọi tác vụ còn lại của vị trí đều phải"
            " chờ nguồn thoại (hoặc nhật ký engine) mới khác 0."
        ),
        "khong_phai_danh_sach_loi": (
            "Vị trí ở `vi_tri_truoc_day_bang_0` KHÔNG phải vị trí bị tính sai."
            " Trên đường track-based, số 0 của chúng là ĐÚNG và đang được khoá"
            " bởi `tests/test_atwi_tsn_lt_48chuyen.py` —"
            " `test_tac_vu_khong_co_trong_kich_ban_phai_bang_0` (cấm bịa tải cho"
            " thời tiết/quân sự/suy giảm/mặt đất) và"
            " `test_gcu_bang_0_vi_chua_mo_phong_pha_lan`. Cột này chỉ cho biết"
            " phần tải nào của vị trí PHỤ THUỘC HOÀN TOÀN vào nguồn thoại, tức"
            " chỗ con số mềm nhất — đọc kèm `he_so_phong_dai` và các mục"
            " `han_che`."
        ),
        "so_vi_tri_truoc_day_bang_0": len(bang_0),
        "vi_tri_truoc_day_bang_0": bang_0,
        "chi_tiet": truoc,
    }


def gop_nhieu_ngay(theo_ngay: dict[str, list[dict]],
                   nguong_cao: float) -> list[dict]:
    """Gộp kết quả nhiều ngày về một bảng theo vị trí.

    Ba đại lượng trả lời ba câu khác nhau, giữ cả ba:

    * `toan_cuoc_tb` — tải trung bình của một ngày thường. Dùng để xếp hạng.
    * `dinh_cao_nhat` — cửa sổ 5 phút nặng nhất của CẢ THÁNG. Dùng để biết đỉnh
      có thật sự chạm trần không, nhưng một đỉnh đơn lẻ không nói lên nhiều.
    * `so_ngay_dinh_vuot_nguong` — bao nhiêu NGÀY có ít nhất một cửa sổ vượt
      ngưỡng. Đây mới là thứ phân biệt "quá tải thường xuyên" với "một ngày xui".
    """
    gom: dict[str, dict] = {}
    for ngay, bang in sorted(theo_ngay.items()):
        for r in bang:
            g = gom.setdefault(r["vi_tri"], {
                "vi_tri": r["vi_tri"], "icao": r["icao"],
                "loai_ban": r["loai_ban"], "vai_tro": r["vai_tro"],
                "so_ksvkl": r["so_ksvkl"], "ten": r.get("ten", ""),
                "_tc": [], "_dinh": [], "_luot": [], "_ngay": [],
            })
            g["_tc"].append(r["ATWI_toan_cuoc_percent"])
            g["_dinh"].append(r["ATWI_max_percent"])
            g["_luot"].append(r["so_luot"])
            g["_ngay"].append(ngay)

    ra: list[dict] = []
    for g in gom.values():
        tc = sorted(g.pop("_tc"))
        dinh = g.pop("_dinh")
        luot = g.pop("_luot")
        ngays = g.pop("_ngay")
        i_dinh = max(range(len(dinh)), key=lambda i: dinh[i])
        vuot = [n for n, d in zip(ngays, dinh, strict=True) if d > nguong_cao]
        g.update({
            "so_ngay": len(tc),
            "toan_cuoc_tb": round(sum(tc) / len(tc), 2),
            "toan_cuoc_trung_vi": round(tc[len(tc) // 2], 2),
            "toan_cuoc_thap_nhat": round(tc[0], 2),
            "toan_cuoc_cao_nhat": round(tc[-1], 2),
            "dinh_cao_nhat": round(max(dinh), 2),
            "dinh_cao_nhat_ngay": ngays[i_dinh],
            "dinh_tb_cac_ngay": round(sum(dinh) / len(dinh), 2),
            "so_ngay_dinh_vuot_nguong": len(vuot),
            "ngay_dinh_vuot_nguong": vuot,
            "luot_tb_moi_ngay": round(sum(luot) / len(luot), 1),
            "luot_ca_thang": sum(luot),
        })
        ra.append(g)
    ra.sort(key=lambda r: -r["toan_cuoc_tb"])
    return ra


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def _chay_moi_ngay(a, fpl: dict, thoai: dict, vi_tri_ds: list[dict],
                   don_gia: dict[str, float], mo_hinh: dict) -> int:
    """Chạy từng ngày rồi gộp.

    KHÁC `--ngay tat-ca`: chế độ đó dồn cả 30 ngày vào MỘT dải thời gian, nên
    mẫu số thành ~720 giờ và mọi con số loãng ra 30 lần. Ở đây mỗi ngày là một
    phép tính riêng với mẫu số tròn 24 giờ, rồi mới gộp thống kê.
    """
    suat = suat_thoai(thoai)
    ngay_ds = sorted({r["ngay"] for r in fpl["chuyen_bay"]
                      if r.get("nguon") == "cat_ha" and r.get("movement_tai_vn")
                      and r.get("ngay")})
    nguong = float((mo_hinh.get("thresholds") or {}).get("highMax", 85))
    print(f"chạy {len(ngay_ds)} ngày: {ngay_ds[0]} → {ngay_ds[-1]}"
          f"  |  cửa sổ {a.cua_so:.0f}s  |  ngưỡng cao {nguong:.0f}%")

    theo_ngay: dict[str, list[dict]] = {}
    tom_tat_ngay: list[dict] = []
    for ng in ngay_ds:
        dem, kk = phoi_nhiem(fpl["chuyen_bay"], ng, a.cua_so)
        if not kk["so_luot_tinh_duoc"]:
            print(f"  {ng}: KHÔNG có lượt nào — bỏ qua", file=sys.stderr)
            continue
        bang, _chuoi, bo_qua = tinh(dem, vi_tri_ds, suat, don_gia, mo_hinh,
                                    a.cua_so, mot_ngay=True)
        theo_ngay[ng] = bang
        tom_tat_ngay.append({
            "ngay": ng,
            "so_luot": kk["so_luot_tinh_duoc"],
            "so_san_bay": kk["so_san_bay"],
            "so_vi_tri": len(bang),
            "so_vi_tri_bo_qua": len(bo_qua),
            "vi_tri_tai_cao_nhat": bang[0]["vi_tri"] if bang else None,
            "dinh_cao_nhat": bang[0]["ATWI_max_percent"] if bang else 0.0,
        })
        print(f"  {ng}: {kk['so_luot_tinh_duoc']:5d} lượt, {len(bang):3d} vị trí,"
              f" đỉnh {tom_tat_ngay[-1]['dinh_cao_nhat']:6.1f}%"
              f" ({tom_tat_ngay[-1]['vi_tri_tai_cao_nhat']})")

    if not theo_ngay:
        print("Không ngày nào tính được", file=sys.stderr)
        return 2

    gop = gop_nhieu_ngay(theo_ngay, nguong)
    print(f"\n15 vị trí tải cao nhất, gộp {len(theo_ngay)} ngày:")
    print(f"  {'vị trí':<26}{'bàn':<5}{'TB %':>7}{'thấp':>7}{'cao':>7}"
          f"{'đỉnh tháng':>12}{'ngày vượt':>11}")
    for r in gop[:15]:
        print(f"  {r['vi_tri']:<26}{r['loai_ban']:<5}"
              f"{r['toan_cuoc_tb']:>7.1f}{r['toan_cuoc_thap_nhat']:>7.1f}"
              f"{r['toan_cuoc_cao_nhat']:>7.1f}{r['dinh_cao_nhat']:>12.1f}"
              f"{r['so_ngay_dinh_vuot_nguong']:>8}/{len(theo_ngay)}")

    vuot_moi_ngay = [r["vi_tri"] for r in gop
                     if r["so_ngay_dinh_vuot_nguong"] == len(theo_ngay)]
    khong_bao_gio = [r["vi_tri"] for r in gop if r["so_ngay_dinh_vuot_nguong"] == 0]
    print(f"\nvượt ngưỡng {nguong:.0f}% ở CẢ {len(theo_ngay)} ngày:"
          f" {len(vuot_moi_ngay)} vị trí")
    print(f"không ngày nào vượt: {len(khong_bao_gio)} vị trí")

    ket_qua = {
        "mo_ta": (
            "Tải từng vị trí trực tính từ KẾ HOẠCH BAY nhân SUẤT TÁC VỤ đo từ"
            " thoại, chạy TỪNG NGÀY rồi gộp. Mỗi ngày một phép tính riêng với"
            " mẫu số tròn 24 giờ — không dồn 30 ngày vào một dải."
        ),
        "sinh_boi": "FTS Server/tools/tai_vi_tri_tu_ke_hoach_bay.py --moi-ngay",
        "nguon": {
            "ke_hoach_bay": duong_dan_ghi_nhan(a.fpl),
            "suat_thoai": duong_dan_ghi_nhan(a.thoai),
            "mo_hinh": mo_hinh["id"],
        },
        "tham_so": {
            "so_ngay": len(theo_ngay), "cua_so_giay": a.cua_so,
            "nguong_cao_percent": nguong,
            "ngay_dau": ngay_ds[0], "ngay_cuoi": ngay_ds[-1],
        },
        "han_che": [
            "Mọi hạn chế của bản một ngày vẫn giữ nguyên — xem"
            " `tai_vi_tri_ke_hoach_bay.json`. Chạy 30 ngày KHÔNG làm con số chắc"
            " hơn: nó chỉ cho biết tải ổn định hay dao động, vì cùng một suất"
            " thoại và cùng một bộ `baseEffortSec` giả định được dùng lại cho cả"
            " 30 ngày.",
            "`so_ngay_dinh_vuot_nguong` đếm NGÀY có ít nhất một cửa sổ vượt"
            " ngưỡng — đây mới là thứ phân biệt quá tải thường xuyên với một ngày"
            " bất thường. Đừng xếp hạng bằng `dinh_cao_nhat`.",
            "ĐỈNH BỊ LƯỢNG TỬ HOÁ nên đừng đọc kỹ quá hai chữ số. Tải một lượt"
            " cất/hạ ở đài TWR là ~170 giây, sức chứa một cửa sổ 5 phút là 300"
            " giây, nên MỖI lượt thêm vào cộng ~58 điểm phần trăm. Vì vậy nhiều"
            " sân ra ĐỈNH Y HỆT NHAU — đã kiểm: cả VVTS lẫn VVNB đều chạm 6"
            " lượt/cửa sổ trong tháng (VVTS 4 ngày, VVNB chỉ 14/11), nên cùng ra"
            " 350,2 %. Đó là trùng thật, không phải lỗi; `dinh_cao_nhat_ngay` ghi"
            " rõ hai ngày khác nhau.",
        ],
        "tom_tat_tung_ngay": tom_tat_ngay,
        "vi_tri_vuot_nguong_moi_ngay": vuot_moi_ngay,
        "vi_tri_khong_ngay_nao_vuot": khong_bao_gio,
        "gop_theo_vi_tri": gop,
    }
    ra = a.ra
    if ra.endswith(".json") and "moi_ngay" not in ra:
        ra = ra[:-5] + "_moi_ngay.json"
    os.makedirs(os.path.dirname(os.path.abspath(ra)), exist_ok=True)
    with open(ra, "w", encoding="utf-8") as f:
        json.dump(ket_qua, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\nđã ghi:", ra)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fpl", default=TEP_FPL)
    ap.add_argument("--thoai", default=TEP_THOAI)
    ap.add_argument("--ngay", default=NGAY_DINH,
                    help=f"ngày YYYY-MM-DD, 'dinh' ({NGAY_DINH}), "
                         f"'dien-hinh' ({NGAY_DIEN_HINH}) hoặc 'tat-ca'")
    ap.add_argument("--cua-so", dest="cua_so", type=float, default=300.0,
                    help="độ dài cửa sổ, giây (mặc định 300 — khớp báo cáo tháng 11)")
    ap.add_argument("--ra", default=os.path.join(GOC, "FTS Server", "data",
                                                 "tai_vi_tri_ke_hoach_bay.json"))
    ap.add_argument("--csv", default=None, help="xuất thêm CSV tổng hợp")
    ap.add_argument("--doi-chieu-track", dest="doi_chieu_track", default=None,
                    help="thư mục kết quả chạy track-based (ví dụ "
                         "results/atwi_thang11) để đối chiếu cùng ngày")
    ap.add_argument("--moi-ngay", dest="moi_ngay", action="store_true",
                    help="chạy TỪNG NGÀY rồi gộp — khác hẳn `--ngay tat-ca` vốn "
                         "dồn cả 30 ngày vào một dải thời gian duy nhất")
    a = ap.parse_args(argv)

    if not os.path.exists(a.fpl):
        print(f"THIẾU dữ liệu đầu vào: {a.fpl}", file=sys.stderr)
        print("Sinh lại bằng: python \"FTS Server/tools/hop_nhat_fpl_thang11.py\"",
              file=sys.stderr)
        print("(cần nguồn FPL THANG 11 trên OneDrive)", file=sys.stderr)
        return 2

    ngay = {"dinh": NGAY_DINH, "dien-hinh": NGAY_DIEN_HINH,
            "tat-ca": None}.get(a.ngay, a.ngay)

    fpl = nap_json(a.fpl)
    thoai = nap_json(a.thoai)
    vi_tri_ds = nap_json(TEP_VI_TRI)
    don_gia = {t["code"]: float(t.get("baseEffortSec") or 0.0)
               for t in nap_json(TEP_TAC_VU)}
    mo_hinh = nap_json(TEP_MO_HINH)[0]

    if a.moi_ngay:
        return _chay_moi_ngay(a, fpl, thoai, vi_tri_ds, don_gia, mo_hinh)

    dem, kk = phoi_nhiem(fpl["chuyen_bay"], ngay, a.cua_so)
    print(f"ngày: {ngay or 'tất cả 30 ngày'}  |  cửa sổ: {a.cua_so:.0f}s")
    print(f"lượt cất/hạ tính được: {kk['so_luot_tinh_duoc']}"
          f"  |  thiếu giờ: {kk['so_luot_thieu_gio']}"
          f"  |  sân bay: {kk['so_san_bay']}")
    if not kk["so_luot_tinh_duoc"]:
        print("KHÔNG có lượt nào — kiểm lại --ngay", file=sys.stderr)
        return 2

    suat = suat_thoai(thoai)
    tong_hop, chuoi, bo_qua = tinh(dem, vi_tri_ds, suat, don_gia, mo_hinh,
                                   a.cua_so, mot_ngay=bool(ngay))
    doi_chung = doi_chung_khong_co_thoai(tong_hop, don_gia)

    print(f"\nvị trí trực tính được: {len(tong_hop)}/{len(vi_tri_ds)}"
          f"  |  trước đây chấm 0: {doi_chung['so_vi_tri_truoc_day_bang_0']}")
    if bo_qua:
        theo_ly_do = Counter(b["ly_do"] for b in bo_qua)
        for ly_do, n in theo_ly_do.most_common():
            print(f"  bỏ qua {n} vị trí: {ly_do}")
        thieu_chuyen = sorted({b["icao"] for b in bo_qua
                               if "không có chuyến" in b["ly_do"]})
        if thieu_chuyen:
            print(f"    sân không có chuyến nào: {thieu_chuyen}")
    print("\n15 vị trí tải cao nhất (ATWI đỉnh của một cửa sổ):")
    print(f"  {'vị trí':<28}{'bàn':<5}{'vai trò':<8}{'đỉnh %':>9}"
          f"{'toàn cuộc %':>13}{'lượt':>7}")
    for r in tong_hop[:15]:
        print(f"  {r['vi_tri']:<28}{r['loai_ban']:<5}{r['vai_tro']:<8}"
              f"{r['ATWI_max_percent']:>9.1f}{r['ATWI_toan_cuoc_percent']:>13.1f}"
              f"{r['so_luot']:>7}")

    dc_track = None
    if a.doi_chieu_track and ngay:
        dc_track = doi_chieu_voi_track(
            tong_hop,
            os.path.join(a.doi_chieu_track, ngay, "atwi_chi_so_thanh_phan.json"),
        )
    if dc_track:
        print(f"\nĐối chiếu với bản chạy track-based ({dc_track['so_vi_tri_so_duoc']}"
              f" vị trí so được):")
        print(f"  {'vị trí':<28}{'đỉnh KHB':>10}{'đỉnh track':>12}"
              f"{'t.cuộc KHB':>12}{'t.cuộc track':>14}")
        for h in dc_track["chi_tiet"][:12]:
            print(f"  {h['vi_tri']:<28}{h['ke_hoach_bay_dinh']:>10.1f}"
                  f"{(h['track_dinh'] or 0):>12.1f}"
                  f"{h['ke_hoach_bay_toan_cuoc']:>12.1f}"
                  f"{(h['track_toan_cuoc'] or 0):>14.1f}")
        print(f"  vị trí bản track chấm 0: {dc_track['so_vi_tri_track_cham_0']}"
              f" -> {dc_track['vi_tri_track_cham_0']}")
        mk = dc_track["muc_do_khop"]
        print(f"  mức độ khớp trên CẢ {mk['so_vi_tri_co_ca_hai_so']} vị trí:"
              f" tỷ lệ trung vị {mk['ty_le_trung_vi']},"
              f" dải {mk['ty_le_thap_nhat']}–{mk['ty_le_cao_nhat']},"
              f" trong ±25%: {mk['so_vi_tri_trong_khoang_25_percent']}"
              f"/{mk['so_vi_tri_co_ca_hai_so']}")

    cap_trung = cap_ec_plc_trung_task_codes(vi_tri_ds)
    if cap_trung["so_cap_trung_khit"]:
        print(f"\nGhi nhận: {cap_trung['so_cap_trung_khit']}"
              f"/{cap_trung['tong_so_cap_ec_plc']} cặp EC/PLC khai taskCodes trùng"
              f" khít nên hai vị trí ra số y hệt nhau. KHÔNG phải lỗi — ở đài sân"
              f" nhỏ công việc EC và PLC như nhau (chốt 24/12/2026). Phân định"
              f" cặp nào cố ý: tests/test_atwi_vi_tri_ksvkl.py")

    # Gộp union toàn cục thì SAI NGHĨA: `WEATHER_DEVIATION` có suất ở TWR nhưng
    # vị trí GCU không khai nó, vậy mà union vẫn liệt nó ra như thể thiếu hẳn.
    # Phải tách theo BÀN TRỰC — thiếu ở bàn nào mới là thiếu.
    thieu_tat: dict[str, list[str]] = {}
    for r in tong_hop:
        if r["thieu_suat_thoai"]:
            kho = thieu_tat.setdefault(r["loai_ban"], [])
            for m in r["thieu_suat_thoai"]:
                if m not in kho:
                    kho.append(m)
    for k in thieu_tat:
        thieu_tat[k].sort()
    if thieu_tat:
        print("\nmã tác vụ vị trí có khai mà suất thoại CHƯA có, theo bàn trực:")
        for ban, ds in sorted(thieu_tat.items()):
            print(f"   {ban:<6} {ds}")

    ket_qua = {
        "mo_ta": (
            "Tải từng vị trí trực tính từ KẾ HOẠCH BAY nhân với SUẤT TÁC VỤ đo từ"
            " thoại điều hành bay. Không chạy mô phỏng, không có quỹ đạo."
        ),
        "sinh_boi": "FTS Server/tools/tai_vi_tri_tu_ke_hoach_bay.py",
        "nguon": {
            "ke_hoach_bay": duong_dan_ghi_nhan(a.fpl),
            "suat_thoai": duong_dan_ghi_nhan(a.thoai),
            "vi_tri_truc": "FTS Server/data/atwi_positions.json",
            "don_gia_tac_vu": "FTS Server/data/atwi_task_index.json",
            "mo_hinh": mo_hinh["id"],
        },
        "tham_so": {"ngay": ngay or "tat-ca", "cua_so_giay": a.cua_so,
                    "atcoOnPosition": mo_hinh.get("atcoOnPosition"),
                    "availableSecondsPerAtcoPerHour":
                        mo_hinh.get("availableSecondsPerAtcoPerHour")},
        "khao_sat_dau_vao": kk,
        "han_che": [
            "SỐ RA LÀ CẬN DƯỚI. Kế hoạch bay không có quỹ đạo nên"
            f" {sorted(TAC_VU_CAN_QUY_DAO)} để 0; `RUNWAY_VISUAL_SCAN` thì đếm"
            " được nhưng baseEffortSec = 0 nên vẫn góp 0 giây.",
            "Mọi `baseEffortSec` trong atwi_task_index.json đều ở mức"
            " `evidenceLevel: assumed`. Nhân một suất đo được với một đơn giá giả"
            " định thì tích vẫn là giả định — dùng để SO SÁNH giữa các vị trí, chưa"
            " dùng làm con số tuyệt đối.",
            "Suất thoại trích từ hồ sơ điều tra sự cố, KHÔNG phải mẫu ngẫu nhiên"
            " của khai thác bình thường; SYSTEM_DEGRADED và WEATHER_DEVIATION"
            " nhiều khả năng cao hơn ngày thường.",
            "Mỗi lần cất/hạ được gán vào cửa sổ chứa GIỜ TẠI ĐƯỜNG CHC. Thực tế"
            " GCU bận trước đó (lăn ra) và APP bận sau đó (tiếp cận); độ lệch này"
            " chưa hiệu chỉnh vì chưa có số liệu thời gian lăn đo được.",
            "Nhóm quá cảnh (38.692 bản ghi) KHÔNG được tính: không sinh lần"
            " cất/hạ nào, và `gio_vao_fir`/`gio_ra_fir` của QC MN là null nên"
            " không đặt được vào phân khu ACC. ⇒ tệp này chỉ phủ vị trí SÂN BAY.",
            "Dữ liệu tên tệp ghi 11.2025, người dùng chỉ định coi như 11/2026 —"
            " giả định khai thác, đi kèm mọi số rút ra từ đây.",
            "VỀ CẶP `app-arr` / `app-tmc` RA SỐ Y HỆT NHAU Ở BẢN TRACK-BASED"
            " (VVTS 253,51/69,0 cả hai): đó là HẠN CHẾ ĐÃ GHI NHẬN, không phải"
            " sót. `tests/test_atwi_tsn_lt_48chuyen.py` có"
            " `test_vi_tri_dung_chung_vung_phai_canh_bao` bắt buộc cả bốn vị trí"
            " mang ghi chú 'CẬN TRÊN' vì hai phân khu đo trên CÙNG vùng 40 NM,"
            " và `test_arr_va_tmc_do_tren_cung_vung` ghim chính sự trùng số đó."
            " Lý do: cộng hai con số lại sẽ kết luận sai về tổng tải APP TSN."
            " Tệp này tách theo chiều cất/hạ theo `app_tmc_arr_rules_vvts_vvnb"
            ".json` nên ra số khác nhau — chênh lệch giữa hai bộ ở cặp này KHÔNG"
            " phải sai số của bên nào.",
        ],
        "khong_do_duoc_tu_ke_hoach_bay": sorted(TAC_VU_CAN_QUY_DAO),
        "ma_chua_co_suat_thoai": thieu_tat,
        "so_vi_tri_khai_bao": len(vi_tri_ds),
        "vi_tri_bo_qua": bo_qua,
        "doi_chung_khong_co_thoai": doi_chung,
        "cap_ec_plc_trung_task_codes": cap_ec_plc_trung_task_codes(vi_tri_ds),
        "doi_chieu_voi_track": dc_track,
        "theo_vi_tri": tong_hop,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(ket_qua, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\nđã ghi:", a.ra)

    if a.csv:
        with open(a.csv, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=[
                "vi_tri", "icao", "loai_ban", "vai_tro", "so_ksvkl",
                "ATWI_tb_percent", "ATWI_max_percent", "tong_giay", "so_luot",
            ], extrasaction="ignore")
            w.writeheader()
            w.writerows(tong_hop)
        print("đã ghi:", a.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
