"""Tiêu chuẩn phân cách dùng cho dự báo xung đột của buồng tập.

**Không có trị số nào trong tệp này được gõ bằng tay.** Cả ba tham số đều đọc
lúc chạy từ chính tệp cấu hình mà engine của dự án đang dùng —
`FTS Server/settings.cfg` — rồi mang theo đường dẫn nguồn ra tới giao diện.

=================  ======  ===========================  ==============================
tham số            trị     khoá trong settings.cfg      ý nghĩa
=================  ======  ===========================  ==============================
phân cách ngang    5 NM    `asas_pzr`                   bán kính vùng bảo vệ (RPZ)
phân cách đứng     1000 ft `asas_pzh`                   nửa chiều cao vùng bảo vệ (HPZ)
tầm nhìn trước     300 s   `asas_dtlookahead`           chỉ báo xung đột trong ngần ấy
=================  ======  ===========================  ==============================

## Vì sao `can_xac_nhan = True`

Ba trị trên là **mặc định của engine**, không phải phân cách công bố của một
vùng trời Việt Nam cụ thể. Khảo sát kho mã cho thấy dự án có hai lớp trị số
khác nhau, và chúng KHÔNG trùng nhau:

* **Mặc định engine** — `asas_pzr = 5.0` / `asas_pzh = 1000.0` /
  `asas_dtlookahead = 300.0` trong `FTS Server/settings.cfg` (và cùng trị trong
  `FTS Server/bluesky/resources/default.cfg`). Đây là trị *dùng được ngay*,
  nhưng là mặc định của BlueSky gốc.
* **Trị khai thác trong kịch bản** — các bộ sinh kịch bản FTS phát `ZONER 3`
  (3 NM, phân cách giám sát ATS) cho VVLT/VVTS và `ZONER 5` cho cặp CHC song
  song Đà Nẵng. Tức là *chính dự án* đã coi 5 NM là trị của phương thức song
  song chứ không phải trị chung.
* **Phân cách nhiễu động** — `FTS Server/data/compliance_rulesets/VVTS.json`,
  `VVNB.json`, `VVDN.json` có ma trận 4–10 NM theo cặp hạng nhiễu động, kèm
  tài liệu nguồn. Đó là phân cách **trên chặng cuối / theo cặp cất-hạ**, không
  phải phân cách ra-đa giữa hai tàu bất kỳ đang bay bằng — dùng nó cho dự báo
  CPA giữa mọi cặp tàu bay là đọc sai phạm vi áp dụng, đúng kiểu sai lầm mà
  `CLAUDE.md` đã ghi lại với `compliance_rulesets/VVDN.json`.

Không tìm được trong kho mã một trị phân cách ra-đa **có nguồn tài liệu** cho
vùng trời của buồng tập (TMA Long Thành — Tân Sơn Nhất). Nên theo đúng yêu cầu:
dùng mặc định của engine và **nói rõ là chưa xác nhận**, chứ không bịa.

Một kịch bản huấn luyện được phép đặt trị riêng (xem `scenario.py`), nhưng khi
đặt thì phải kèm `nguon` — nếu không, trường `can_xac_nhan` vẫn là `True`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent

#: Cfg mà nền tảng fast-time đang dùng. CHỈ ĐỌC.
_FTS_SETTINGS = _REPO_ROOT / "FTS Server" / "settings.cfg"
#: Cfg gốc của engine, dùng khi cfg của FTS thiếu khoá.
_ENGINE_DEFAULTS = _REPO_ROOT / "FTS Server" / "bluesky" / "resources" / "default.cfg"

#: Khoá trong cfg ↔ tên trường của lớp dưới đây.
_KEYS = {
    "asas_pzr": "rpz_nm",
    "asas_pzh": "hpz_ft",
    "asas_dtlookahead": "lookahead_s",
}

#: Trị cuối cùng khi KHÔNG đọc được tệp nào. Giống hệt `default.cfg` của engine
#: — chép ở đây chỉ để module không sụp khi cây `FTS Server/` vắng mặt (ví dụ
#: chạy test trên bản sao chỉ có `WebATM/`), và lúc đó `source` nói rõ là không
#: đọc được tệp nào.
_HARDCODED_FALLBACK = {"rpz_nm": 5.0, "hpz_ft": 1000.0, "lookahead_s": 300.0}

_ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([-+0-9.eE]+)\s*(?:#.*)?$")


@dataclass(frozen=True)
class SeparationStandard:
    """Ba ngưỡng của dự báo xung đột, kèm lai lịch của chính chúng."""

    rpz_nm: float
    hpz_ft: float
    lookahead_s: float
    #: Đường dẫn tệp đã đọc được trị số, hoặc lý do không đọc được.
    source: str
    #: Giải thích ngắn hiện thẳng lên giao diện.
    note: str
    #: `True` khi trị số chưa phải phân cách công bố của vùng trời đang tập.
    can_xac_nhan: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "rpz_nm": self.rpz_nm,
            "hpz_ft": self.hpz_ft,
            "lookahead_s": self.lookahead_s,
            "source": self.source,
            "note": self.note,
            "can_xac_nhan": self.can_xac_nhan,
        }


def _parse_cfg(path: Path) -> dict[str, float]:
    """Rút đúng ba khoá cần dùng từ một tệp cfg của engine.

    Tự viết thay vì `exec()` tệp cfg như engine làm: tệp này đến từ cây
    `FTS Server/` nên không phải dữ liệu lạ, nhưng `exec` một tệp cấu hình để
    lấy ba con số là đổi cả bề mặt tấn công lấy sự tiện tay.
    """
    found: dict[str, float] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return found
    for line in text.splitlines():
        match = _ASSIGN_RE.match(line)
        if match is None:
            continue
        field = _KEYS.get(match.group(1))
        if field is None:
            continue
        try:
            found[field] = float(match.group(2))
        except ValueError:
            continue
    return found


def load_separation_standard(
    settings_file: Path | None = None,
    defaults_file: Path | None = None,
) -> SeparationStandard:
    """Đọc ba ngưỡng từ cfg của FTS, bù khoá thiếu bằng cfg gốc của engine."""
    primary = settings_file or _FTS_SETTINGS
    fallback = defaults_file or _ENGINE_DEFAULTS

    values = _parse_cfg(primary)
    sources: list[str] = [str(primary)] if values else []

    if len(values) < len(_KEYS):
        extra = _parse_cfg(fallback)
        missing = {k: v for k, v in extra.items() if k not in values}
        if missing:
            values.update(missing)
            sources.append(str(fallback))

    if not values:
        return SeparationStandard(
            **_HARDCODED_FALLBACK,
            source="không đọc được settings.cfg nào",
            note=(
                "Không đọc được tệp cấu hình engine nào; đang dùng mặc định gốc"
                " của BlueSky (5 NM / 1000 ft / 300 s). Hãy kiểm tra cây"
                " 'FTS Server/'."
            ),
            can_xac_nhan=True,
        )

    merged = {**_HARDCODED_FALLBACK, **values}
    return SeparationStandard(
        rpz_nm=merged["rpz_nm"],
        hpz_ft=merged["hpz_ft"],
        lookahead_s=merged["lookahead_s"],
        source=" + ".join(sources),
        note=(
            "Mặc định của engine (asas_pzr / asas_pzh / asas_dtlookahead)."
            " CHƯA phải phân cách ra-đa công bố cho TMA Long Thành — Tân Sơn"
            " Nhất: kịch bản FTS của cụm này phát ZONER 3, còn ma trận nhiễu"
            " động trong compliance_rulesets chỉ áp cho cặp cất-hạ trên chặng"
            " cuối. Cần người có thẩm quyền xác nhận trị dùng cho buồng tập."
        ),
        can_xac_nhan=True,
    )


def override(
    base: SeparationStandard,
    *,
    rpz_nm: float | None = None,
    hpz_ft: float | None = None,
    lookahead_s: float | None = None,
    source: str | None = None,
) -> SeparationStandard:
    """Thay ngưỡng theo khai báo của một kịch bản huấn luyện.

    `source` là đường dẫn/trích dẫn tài liệu cho trị mới. Không có `source` thì
    `can_xac_nhan` vẫn là `True` — đổi số mà không nêu nguồn không làm trị số
    đáng tin hơn.
    """
    changed = any(v is not None for v in (rpz_nm, hpz_ft, lookahead_s))
    if not changed:
        return base
    cited = bool(source and source.strip())
    return SeparationStandard(
        rpz_nm=base.rpz_nm if rpz_nm is None else float(rpz_nm),
        hpz_ft=base.hpz_ft if hpz_ft is None else float(hpz_ft),
        lookahead_s=base.lookahead_s if lookahead_s is None else float(lookahead_s),
        source=source.strip() if cited else f"{base.source} (bị kịch bản ghi đè, KHÔNG nêu nguồn)",
        note=(
            "Kịch bản huấn luyện đặt ngưỡng riêng kèm nguồn trích dẫn."
            if cited
            else "Kịch bản huấn luyện đặt ngưỡng riêng NHƯNG không nêu nguồn."
        ),
        can_xac_nhan=True,
    )


__all__ = ["SeparationStandard", "load_separation_standard", "override"]
