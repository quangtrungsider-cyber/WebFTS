"""Sinh lại tệp track cho hai kịch bản 48 chuyến (TSN và Long Thành).

    python "FTS Server/scenario/_chay_track_48chuyen.py" \
        --scn Kich_ban_TSN-LT_NEW/VVTS-48F-TS426 \
        --ra "FTS Server/scenario/atwi_tsn_lt/track_vvts.json" --t-end 7200

VÌ SAO PHẢI VIẾT BỘ NÀY (31/12/2026): `_atwi_tsn_lt_48chuyen.py` đọc track THẬT
đo từ mô phỏng headless, nhưng hai tệp track ấy KHÔNG còn tồn tại ở bất kỳ cây
nào — chúng bị `.gitignore` và đã bị dọn. Khi `baseEffortSec` trong
`atwi_task_index.json` đổi (từ `system_seed` sang trị số đo được), kết quả ATWI
đã lưu trong `atwi_tsn_lt/*.json` không còn khớp hồ sơ tác vụ và bốn phép kiểm
toàn vẹn của `tests/test_atwi_tsn_lt_48chuyen.py` đỏ — đúng việc chúng sinh ra
để làm. Sinh lại kết quả thì phải có track, nên phải chạy lại mô phỏng.

ĐỊNH DẠNG ĐẦU RA phải khớp `doc_track`: ``{acid: [(t, lat, lon, alt_ft, cas_kt,
hdg_deg), ...]}`` — một dict PHẲNG, không bọc thêm khoá nào, và **cas ở chỉ số
4** (không phải gs). Lấy nhầm `gs` vào đó thì mọi phép suy PROXY về đổi tốc độ
đều lệch mà không có phép kiểm nào bắt được.

BA LÔ LỆNH BA TICK — không gộp được, vì `bs.stack.stack` chỉ XẾP HÀNG: `PLUGIN
LOAD` phát cùng tick với `VATC_ON` thì lệnh sau chạy khi plugin chưa có. Ở đây
chỉ cần nạp kịch bản nên không bật plugin, nhưng vẫn giữ mốc `t >= 0.2` cho
`DTMULT` theo đúng lý do đó.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
FTS = GOC / "FTS Server"

M_SANG_FT = 3.280839895
MS_SANG_KT = 1.0 / 0.514444


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scn", required=True,
                    help="tên kịch bản cho lệnh IC, KHÔNG kèm đuôi .scn")
    ap.add_argument("--ra", required=True, help="tệp track JSON kết quả")
    ap.add_argument("--t-end", type=float, default=7200.0, dest="t_end")
    ap.add_argument("--dtmult", default="20")
    a = ap.parse_args(argv)

    sys.path.insert(0, str(FTS))
    os.chdir(FTS)
    import bluesky as bs

    bs.init(mode="sim", detached=True)
    # `IC` + tên kịch bản: KHÔNG thêm tiền tố thư mục lần hai — bẫy "IC
    # double-prefix hang" đã ghi trong HUONG_DAN_TAO_KICH_BAN.md.
    bs.stack.stack("IC " + a.scn)
    bs.sim.op()

    mau: dict[str, list] = {}
    nl = 0.0
    da_dat = False
    loi = ""
    while bs.sim.simt < a.t_end:
        try:
            bs.sim.step()
        except Exception as e:  # noqa: BLE001
            loi = f"{type(e).__name__}: {e} @t={bs.sim.simt}"
            break
        t = float(bs.sim.simt)
        if not da_dat and t >= 0.2:
            da_dat = True
            bs.stack.stack("DTMULT %s" % a.dtmult)
        if t < nl:
            continue
        nl += 1.0
        for i, acid in enumerate(bs.traf.id):
            mau.setdefault(acid, []).append((
                round(t, 2),
                round(float(bs.traf.lat[i]), 7),
                round(float(bs.traf.lon[i]), 7),
                round(float(bs.traf.alt[i]) * M_SANG_FT, 1),
                round(float(bs.traf.cas[i]) * MS_SANG_KT, 2),
                round(float(bs.traf.hdg[i]), 1),
            ))

    ra = Path(a.ra)
    if not ra.is_absolute():
        ra = GOC / ra
    ra.parent.mkdir(parents=True, exist_ok=True)
    ra.write_text(json.dumps(mau, ensure_ascii=False), encoding="utf-8")
    print(f"lỗi: {loi or '(không)'}")
    print(f"chuyến: {len(mau)} | mẫu: {sum(len(v) for v in mau.values())} "
          f"| t_cuối: {bs.sim.simt:.0f} s")
    print(f"ghi: {ra}")
    return 1 if loi else 0


if __name__ == "__main__":
    raise SystemExit(main())
