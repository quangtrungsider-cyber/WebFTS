"""Ghi `baseEffortSec` CÓ NGUỒN vào `atwi_task_index.json`, phần còn lại khai thật.

    python tools/cap_nhat_base_effort_atwi.py \
        --do "FTS Server/data/thoi_luong_tac_vu_atwi.json" \
        --ho-so "FTS Server/data/atwi_task_index.json"

Trước 31/12/2026 cả 15 mã đều `evidenceLevel: "assumed"`, `source:
"system_seed"`, `notes: "Initial seed value for ATWI foundation."` — tức mọi con
số ATWI trong báo cáo đứng trên 15 trị số không có nguồn, mà người đọc không
phân biệt được trị số nào khá hơn trị số nào.

HAI QUY TẮC NHẬN SỐ ĐO, cả hai đều phải đúng:

1. **Loại theo BẢN CHẤT trước.** Mã thuộc `surveillance` / `conflict_monitoring`
   KHÔNG có dấu vết trên tần số: quét màn hình, đếm tải, xét xung đột đều là
   việc trong đầu. Bộ đo vẫn ra số cho chúng (`TRAFFIC_COUNT_MONITOR` n=28,
   `CONFLICT_CHECK` n=12, `SURV_SCAN` n=3) nhưng đó là regex ghép nhầm chứ
   KHÔNG phải phép đo — nhận vào là tự bịa bằng một con đường vòng.
2. **Rồi mới xét cỡ mẫu.** ``n >= NGUONG_N``. Dưới ngưỡng thì khoảng tin cậy
   rộng hơn chính trị số (ví dụ `SPEED_CONTROL` n=2, p25–p75 = 32–46 s).

Mã không nhận số đo thì **GIỮ NGUYÊN trị số cũ** chứ không đưa về 0. Đưa về 0 là
lặng lẽ đổi mọi con số ATWI trong mọi báo cáo đã phát hành — đó là quyết định
của đơn vị khai thác, không phải của bộ công cụ. Nhưng chúng được gắn cờ
`chuaDoDuoc` / `canXacNhan` theo đúng tiền lệ `RUNWAY_VISUAL_SCAN` đã đặt từ
27/12, để báo cáo nói đúng độ tin cậy nó đang có.

TRỊ SỐ NHẬN VÀO là TRUNG VỊ của các cặp đo được, và nó vẫn là một **CẬN DƯỚI**
của công sức thật: bản chép chỉ chứng kiến phần trên tần số, phần nghĩ trước khi
bấm PTT không có ở đó. Ghi chú giữ đủ `n`, p25/p75, số cặp trùng mốc và cả
khoảng cận dưới–cận trên để người sau tự dựng lại được kết luận.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

#: Cỡ mẫu tối thiểu để nhận một trị số đo.
NGUONG_N = 15

#: Nhóm mã KHÔNG đo được bằng bản chép thoại — xem quy tắc 1 ở docstring.
LOAI_KHONG_CO_DAU_VET_THOAI = frozenset({"surveillance", "conflict_monitoring"})

_NGUON = "ban_chep_ghi_am_su_co_20261231"


def _ghi_chu_do(ma: str, d: dict) -> str:
    return (
        f"baseEffortSec = TRUNG VỊ {d['trung_vi_s']} s của {d['n_do_duoc']} cặp "
        f"huấn lệnh→đọc lại đo được trên bản chép ghi âm sự cố (ghép theo số "
        f"hiệu tàu bay; chỉ cặp có CẢ HAI mốc giờ mang trường giây). "
        f"p25–p75 = {d['p25_s']}–{d['p75_s']} s. "
        f"ĐÂY LÀ CẬN DƯỚI của công sức thật: bản chép chỉ chứng kiến phần TRÊN "
        f"TẦN SỐ, phần nghĩ trước khi bấm PTT không để lại dấu vết. "
        f"Hai nguồn sai số đã đo, không phỏng đoán: {d['so_cap_trung_moc']} cặp "
        f"có hai mốc TRÙNG NHAU (bản chép đánh dấu theo cụm trao đổi, không theo "
        f"từng lượt) nên loại chúng ra làm lệch CAO còn coi là 0 s làm lệch THẤP "
        f"— khoảng trung bình hai chiều là {d['tb_can_duoi_s']}–"
        f"{d['tb_can_tren_s']} s; và {d['so_lenh_khong_ghep_duoc']} huấn lệnh "
        f"không ghép được lượt đọc lại nào. Sinh bởi "
        f"tools/do_thoi_luong_tac_vu_atwi.py, tái lập được."
    )


def _ghi_chu_khong_do(ma: str, loai: str, d: dict | None) -> str:
    if loai in LOAI_KHONG_CO_DAU_VET_THOAI:
        vi_sao = (
            f"Mã thuộc nhóm '{loai}' — quét màn hình / đếm tải / xét xung đột là "
            f"việc TRONG ĐẦU, KHÔNG có dấu vết trên tần số, nên bản chép ghi âm "
            f"không đo được nó bằng bất kỳ cách nào."
        )
        if d:
            vi_sao += (
                f" Bộ đo CÓ ra số cho mã này (n={d['n_do_duoc']}, trung vị "
                f"{d['trung_vi_s']} s) nhưng đó là regex ghép nhầm chứ không "
                f"phải phép đo — CỐ Ý KHÔNG nhận."
            )
    elif d:
        vi_sao = (
            f"Chỉ đo được n={d['n_do_duoc']} cặp, dưới ngưỡng {NGUONG_N}; "
            f"p25–p75 = {d['p25_s']}–{d['p75_s']} s, tức khoảng rộng hơn chính "
            f"trị số."
        )
    else:
        vi_sao = (
            "Không đo được một cặp nào. Với MILITARY_COORD và CROSS_SECTOR_COORD "
            "thì đây là HỆ QUẢ TẤT YẾU chứ không phải thiếu sót: hiệp đồng nội bộ "
            "đi qua hotline bằng tiếng Việt và theo ràng buộc bảo mật chỉ được "
            "ĐẾM, không lưu một dòng nguyên văn nào — nên không có mốc giờ để đo."
        )
    return (
        f"CHƯA CÓ NGUỒN CHO baseEffortSec. {vi_sao} Trị số hiện tại GIỮ NGUYÊN "
        f"từ `system_seed`, KHÔNG phải số đo — mọi con số ATWI dùng mã này vẫn "
        f"là ước lượng. Không đưa về 0 vì làm thế là lặng lẽ đổi mọi báo cáo đã "
        f"phát hành; cần đơn vị khai thác cấp trị số đo, theo đúng cách "
        f"RUNWAY_VISUAL_SCAN đang chờ từ 27/12/2026."
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--do", required=True, help="JSON của bộ đo thời lượng")
    ap.add_argument("--ho-so", required=True, dest="ho_so",
                    help="atwi_task_index.json")
    ap.add_argument("--khong-ghi", action="store_true",
                    help="chỉ in, không ghi đè hồ sơ")
    a = ap.parse_args(argv)

    do = json.loads(Path(a.do).read_text(encoding="utf-8"))
    ho_so_p = Path(a.ho_so)
    tac_vu = json.loads(ho_so_p.read_text(encoding="utf-8"))

    nhan, khong = [], []
    for td in tac_vu:
        ma, loai = td["code"], td.get("category", "")
        d = do.get(ma)
        du_mau = bool(d) and d["n_do_duoc"] >= NGUONG_N
        hop_loai = loai not in LOAI_KHONG_CO_DAU_VET_THOAI
        # RUNWAY_VISUAL_SCAN đã có ghi chú riêng rất rõ từ 27/12 — KHÔNG đụng.
        if td.get("chuaDoDuoc") and td.get("baseEffortSec") == 0.0:
            continue
        if du_mau and hop_loai:
            td["baseEffortSec"] = float(d["trung_vi_s"])
            td["evidenceLevel"] = "measured"
            td["source"] = _NGUON
            td["notes"] = _ghi_chu_do(ma, d)
            td.pop("chuaDoDuoc", None)
            td.pop("canXacNhan", None)
            nhan.append((ma, d["n_do_duoc"], d["trung_vi_s"]))
        else:
            td["evidenceLevel"] = "assumed"
            td["canXacNhan"] = True
            td["chuaDoDuoc"] = True
            td["notes"] = _ghi_chu_khong_do(ma, loai, d)
            khong.append((ma, loai, (d or {}).get("n_do_duoc", 0)))

    print(f"NHẬN số đo ({len(nhan)}):")
    for ma, n, tv in nhan:
        print(f"  {ma:<26} n={n:<4} baseEffortSec={tv} s")
    print(f"\nKHAI chưa có nguồn ({len(khong)}):")
    for ma, loai, n in khong:
        print(f"  {ma:<26} {loai:<20} n đo được={n}")

    if a.khong_ghi:
        print("\n--khong-ghi: KHÔNG ghi đè hồ sơ")
        return 0
    ho_so_p.write_text(
        json.dumps(tac_vu, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"\nđã ghi: {ho_so_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
