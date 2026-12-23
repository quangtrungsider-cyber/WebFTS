"""Bài tập huấn luyện: đọc tệp kịch bản, kiểm, dựng thành lệnh `CRE`.

## Vì sao là tệp dữ liệu chứ không phải mã

Bộ tàu bay mặc định trong `aircraft.py` chỉ để có mục tiêu gõ thử huấn lệnh —
ba tàu bay rời rạc, không nội dung. Một *bài tập* thì phải nói được học viên
đang phải làm gì, nên nó cần mục tiêu, nguồn dữ liệu và luồng không lưu có
nghĩa. Những thứ đó thuộc về dữ liệu: thêm bài tập mới không được đụng vào mã.

## Hai quy tắc dữ liệu, không nhân nhượng

1. **Không toạ độ nào gõ tay trong tệp kịch bản.** Tệp chỉ nêu TÊN lộ điểm;
   toạ độ tra lúc chạy từ Phụ lục A bộ hồ sơ thiết kế V4.1
   (`FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json`, 97 lộ điểm WGS-84) — đúng
   tệp mà `aircraft.py` đang dùng. Tên không tra được thì **ném lỗi**, tuyệt đối
   không thay bằng toạ độ gần đúng.

2. **Không hướng bay nào gõ tay.** Mỗi tàu bay khai `fix` (vị trí) và `next_fix`
   (lộ điểm kế tiếp trên phương thức công bố của nó); hướng bay là phương vị
   giữa hai điểm đó, tính bằng đúng hàm `conflict.kwik_qdr_dist` mà bộ dự báo
   xung đột dùng. Nhờ vậy tàu bay luôn khởi đầu *dọc theo chặng công bố*, và
   không có con số hướng nào để mà bịa.

Mực bay và tốc độ thì **là tham số khai thác của bài tập**, không phải số liệu
trích nguồn: nguồn phương thức của cả VVLT lẫn VVTS đều không công bố tốc độ
trên phần lớn chặng STAR (xem `FTS Server/scenario/vvlt_48chuyen_rules.json`,
khoá `toc_do_tren_STAR`). Vì thế mỗi tệp kịch bản phải tự khai `can_xac_nhan`
cho hai trường này — bộ nạp không đoán hộ.

## Giới hạn đã biết của Phase 2

Tàu bay được đặt **tại** lộ điểm công bố, hướng dọc theo chặng công bố, nhưng
**chưa nạp lộ trình** vào engine (`ADDWPT`). Tức là nếu học viên không can
thiệp, tàu bay bay thẳng mãi chứ không tự bám STAR/SID. Đó là lựa chọn có chủ
ý cho đợt này: `CLAUDE.md` ghi lại hai cái bẫy đã trả giá — tàu bay **bị xoá ở
lộ điểm cuối** và **VNAV đứng sau `DELRTE`** — và cả hai đều hỏng một phiên tập
đang chạy theo cách rất khó hiểu. Bài tập vì thế là bài **dẫn dắt bằng huấn
lệnh** (`DCT` / `HDG` / `ALT` / `SPD`), đúng việc mà lớp NLU đã làm được.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .aircraft import AircraftSpec, AircraftSpecError, _load_waypoints, parse_spec
from .conflict import kwik_qdr_dist
from .separation import SeparationStandard, load_separation_standard, override

#: Thư mục chứa tệp bài tập. Nằm trong gói để đi theo mã khi đóng gói.
SCENARIO_DIR = Path(__file__).resolve().parent / "scenarios"

#: Phiên bản lược đồ tệp kịch bản mà bộ nạp này hiểu.
SCHEMA = "kich_ban_huan_luyen/1.0"

#: Trần số tàu bay một bài tập được phép tạo, bằng trần của `parse_specs`.
MAX_AIRCRAFT = 20


class ScenarioError(ValueError):
    """Tệp kịch bản sai, thông điệp sẵn sàng hiện cho người dùng."""


@dataclass(frozen=True)
class ScenarioAircraft:
    """Một tàu bay của bài tập, đã tra toạ độ và tính hướng."""

    spec: AircraftSpec
    #: Tên phương thức công bố (ví dụ `"BIXEX 9G"`).
    procedure: str
    #: Chuỗi lộ điểm công bố của phương thức, để hiện trên giao diện và làm gợi
    #: ý `DCT`. KHÔNG nạp vào engine ở đợt này — xem ghi chú đầu tệp.
    route: tuple[str, ...]
    #: Lộ điểm đang đứng và lộ điểm kế tiếp.
    at_fix: str
    next_fix: str

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.spec.to_dict(),
            "procedure": self.procedure,
            "route": list(self.route),
            "at_fix": self.at_fix,
            "next_fix": self.next_fix,
        }


@dataclass(frozen=True)
class TrainingScenario:
    """Một bài tập đã nạp và kiểm xong."""

    id: str
    airport: str
    name: dict[str, str]
    summary: dict[str, str]
    objectives: dict[str, list[str]]
    aircraft: tuple[ScenarioAircraft, ...]
    separation: SeparationStandard
    #: Tâm vòng cự ly / khung nhìn ban đầu, `(lat, lon)`.
    centre: tuple[float, float]
    centre_fix: str
    #: MỌI lộ điểm bài tập nhắc tới, kèm toạ độ — `(tên, lat, lon)`.
    #:
    #: Trường này có mặt vì một lỗ hổng đã đo được: nền hải đồ của buồng ra-đa
    #: nạp lộ điểm từ `GET /api/airports/VVLT/waypoints`, tức `_WP_COORDS` của
    #: `WebATM/server/vvlt_procedures.py` — và bộ đó chỉ phủ 6 trong 17 lộ điểm
    #: của bài tập VVLT, 4 trong 12 của bài VVTS. Nghĩa là kiểm soát viên được
    #: yêu cầu `DCT` tới những điểm KHÔNG hiện trên màn hình. Bài tập vì thế tự
    #: mang theo lộ điểm của nó để trang hợp vào nền hải đồ.
    fixes: tuple[tuple[str, float, float], ...]
    source: dict[str, Any]
    path: Path

    def specs(self) -> list[AircraftSpec]:
        return [item.spec for item in self.aircraft]

    def summary_dict(self) -> dict[str, Any]:
        """Dạng gọn cho danh sách chọn bài tập (không kèm từng tàu bay)."""
        return {
            "id": self.id,
            "airport": self.airport,
            "name": self.name,
            "summary": self.summary,
            "objectives": self.objectives,
            "aircraft_count": len(self.aircraft),
            "centre": {"lat": self.centre[0], "lon": self.centre[1], "fix": self.centre_fix},
            "fixes": [{"name": n, "lat": lat, "lon": lon} for n, lat, lon in self.fixes],
            "separation": self.separation.to_dict(),
            "source": self.source,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.summary_dict(),
            "aircraft": [item.to_dict() for item in self.aircraft],
        }


# ---------------------------------------------------------------------------
# Kiểm từng trường
# ---------------------------------------------------------------------------


def _text_map(value: Any, field: str) -> dict[str, str]:
    """Trường song ngữ: phải có cả `vi` lẫn `en`, cả hai đều không rỗng."""
    if not isinstance(value, dict):
        raise ScenarioError(f"Trường '{field}' phải là đối tượng {{vi, en}}.")
    out: dict[str, str] = {}
    for lang in ("vi", "en"):
        text = str(value.get(lang, "")).strip()
        if not text:
            raise ScenarioError(f"Trường '{field}.{lang}' không được để trống.")
        out[lang] = text
    return out


def _text_list_map(value: Any, field: str) -> dict[str, list[str]]:
    if not isinstance(value, dict):
        raise ScenarioError(f"Trường '{field}' phải là đối tượng {{vi, en}}.")
    out: dict[str, list[str]] = {}
    for lang in ("vi", "en"):
        items = value.get(lang)
        if not isinstance(items, list) or not items:
            raise ScenarioError(f"Trường '{field}.{lang}' phải là mảng không rỗng.")
        out[lang] = [str(x).strip() for x in items if str(x).strip()]
        if not out[lang]:
            raise ScenarioError(f"Trường '{field}.{lang}' không có mục nào đọc được.")
    return out


def _fix(name: Any, waypoints: dict[str, tuple[float, float]], where: str) -> str:
    key = str(name or "").upper().strip()
    if not key:
        raise ScenarioError(f"{where}: thiếu tên lộ điểm.")
    if key not in waypoints:
        raise ScenarioError(
            f"{where}: lộ điểm {key!r} không có trong Phụ lục A V4.1 —"
            " không bịa toạ độ thay thế."
        )
    return key


def _build_aircraft(
    data: Any,
    waypoints: dict[str, tuple[float, float]],
    index: int,
) -> ScenarioAircraft:
    if not isinstance(data, dict):
        raise ScenarioError(f"Tàu bay #{index + 1} phải là một đối tượng JSON.")
    where = f"Tàu bay #{index + 1} ({data.get('callsign', '?')})"

    at_fix = _fix(data.get("fix"), waypoints, f"{where}, trường 'fix'")
    next_fix = _fix(data.get("next_fix"), waypoints, f"{where}, trường 'next_fix'")
    if at_fix == next_fix:
        raise ScenarioError(f"{where}: 'fix' và 'next_fix' trùng nhau ({at_fix}).")

    lat, lon = waypoints[at_fix]
    next_lat, next_lon = waypoints[next_fix]
    heading_deg, leg_nm = kwik_qdr_dist(lat, lon, next_lat, next_lon)

    route = tuple(
        _fix(item, waypoints, f"{where}, trường 'route'")
        for item in (data.get("route") or [at_fix, next_fix])
    )
    if at_fix not in route or next_fix not in route:
        raise ScenarioError(
            f"{where}: 'route' phải chứa cả {at_fix} lẫn {next_fix} —"
            " nếu không thì hướng bay không khớp phương thức đã khai."
        )

    procedure = str(data.get("procedure", "")).strip()
    if not procedure:
        raise ScenarioError(f"{where}: thiếu trường 'procedure' (tên phương thức công bố).")

    # `parse_spec` lo phần kiểm số hiệu / loại tàu / khoảng giá trị, kể cả việc
    # chặn ký tự phân tách lệnh trong số hiệu. Không kiểm lại ở đây.
    spec = parse_spec(
        {
            "callsign": data.get("callsign"),
            "actype": data.get("actype"),
            "lat": lat,
            "lon": lon,
            # Làm tròn tới độ: engine nhận số nguyên, và một phần nghìn độ phương
            # vị không có nghĩa gì ở cự ly hàng chục hải lý.
            "heading_deg": round(heading_deg),
            "altitude_ft": data.get("altitude_ft"),
            "speed_kt": data.get("speed_kt"),
        }
    )
    if leg_nm <= 0:
        raise ScenarioError(f"{where}: {at_fix} và {next_fix} trùng toạ độ.")

    return ScenarioAircraft(
        spec=spec,
        procedure=procedure,
        route=route,
        at_fix=at_fix,
        next_fix=next_fix,
    )


def parse_scenario(
    data: Any,
    path: Path,
    *,
    waypoints: dict[str, tuple[float, float]] | None = None,
    base_separation: SeparationStandard | None = None,
) -> TrainingScenario:
    """Kiểm một tệp kịch bản đã đọc sẵn. Hàm thuần để test được."""
    if not isinstance(data, dict):
        raise ScenarioError(f"{path.name}: nội dung phải là một đối tượng JSON.")
    schema = str(data.get("schema", "")).strip()
    if schema != SCHEMA:
        raise ScenarioError(
            f"{path.name}: lược đồ {schema!r} không phải {SCHEMA!r}."
        )

    scenario_id = str(data.get("id", "")).strip().upper()
    if not scenario_id:
        raise ScenarioError(f"{path.name}: thiếu trường 'id'.")

    points = waypoints if waypoints is not None else _load_waypoints()

    raw_aircraft = data.get("tau_bay")
    if not isinstance(raw_aircraft, list) or not raw_aircraft:
        raise ScenarioError(f"{path.name}: trường 'tau_bay' phải là mảng không rỗng.")
    if len(raw_aircraft) > MAX_AIRCRAFT:
        raise ScenarioError(
            f"{path.name}: bài tập có {len(raw_aircraft)} tàu bay, trần là {MAX_AIRCRAFT}."
        )

    aircraft = tuple(
        _build_aircraft(item, points, i) for i, item in enumerate(raw_aircraft)
    )
    seen: set[str] = set()
    for item in aircraft:
        if item.spec.callsign in seen:
            raise ScenarioError(f"{path.name}: số hiệu {item.spec.callsign} bị lặp.")
        seen.add(item.spec.callsign)

    centre_fix = _fix(data.get("trung_tam_fix"), points, f"{path.name}, 'trung_tam_fix'")

    # Gom lộ điểm theo đúng thứ tự gặp để cùng tệp luôn cho cùng danh sách.
    fix_names: list[str] = []
    for item in aircraft:
        for name in item.route:
            if name not in fix_names:
                fix_names.append(name)
    if centre_fix not in fix_names:
        fix_names.append(centre_fix)

    separation = base_separation or load_separation_standard()
    raw_sep = data.get("phan_cach")
    if isinstance(raw_sep, dict):
        separation = override(
            separation,
            rpz_nm=raw_sep.get("rpz_nm"),
            hpz_ft=raw_sep.get("hpz_ft"),
            lookahead_s=raw_sep.get("lookahead_s"),
            source=raw_sep.get("nguon"),
        )

    source = data.get("nguon")
    if not isinstance(source, dict) or not source:
        raise ScenarioError(
            f"{path.name}: thiếu trường 'nguon' — mỗi bài tập phải nêu nguồn"
            " phương thức và nói rõ tham số nào chưa xác nhận."
        )

    return TrainingScenario(
        id=scenario_id,
        airport=str(data.get("san_bay", "")).strip().upper(),
        name=_text_map(data.get("ten"), f"{path.name}, 'ten'"),
        summary=_text_map(data.get("tom_tat"), f"{path.name}, 'tom_tat'"),
        objectives=_text_list_map(data.get("muc_tieu"), f"{path.name}, 'muc_tieu'"),
        aircraft=aircraft,
        separation=separation,
        centre=points[centre_fix],
        centre_fix=centre_fix,
        fixes=tuple((name, *points[name]) for name in fix_names),
        source=source,
        path=path,
    )


# ---------------------------------------------------------------------------
# Đọc từ đĩa
# ---------------------------------------------------------------------------


def load_scenario_file(path: Path, **kwargs: Any) -> TrainingScenario:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ScenarioError(f"Không đọc được tệp kịch bản {path}: {exc}.") from exc
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"{path.name}: JSON hỏng ở dòng {exc.lineno}: {exc.msg}.") from exc
    return parse_scenario(data, path, **kwargs)


def load_all(directory: Path | None = None) -> list[TrainingScenario]:
    """Nạp mọi bài tập trong thư mục, bỏ qua tệp hỏng nhưng ghi nhật ký.

    Một tệp hỏng không được làm trống cả danh sách: người vận hành vẫn phải
    chọn được những bài tập còn lại. Tệp hỏng hiện ra ở `load_errors()`.
    """
    folder = directory or SCENARIO_DIR
    scenarios: list[TrainingScenario] = []
    # Tra lộ điểm MỘT lần cho cả thư mục thay vì mỗi tệp một lần.
    try:
        points = _load_waypoints()
    except AircraftSpecError as exc:
        raise ScenarioError(str(exc)) from exc
    separation = load_separation_standard()
    for path in sorted(folder.glob("*.json")):
        scenarios.append(
            load_scenario_file(path, waypoints=points, base_separation=separation)
        )
    return scenarios


def load_catalogue(directory: Path | None = None) -> tuple[list[TrainingScenario], list[str]]:
    """Như `load_all` nhưng gom lỗi thay vì ném — dùng cho route liệt kê."""
    folder = directory or SCENARIO_DIR
    scenarios: list[TrainingScenario] = []
    errors: list[str] = []
    try:
        points = _load_waypoints()
    except AircraftSpecError as exc:
        return [], [str(exc)]
    separation = load_separation_standard()
    for path in sorted(folder.glob("*.json")):
        try:
            scenarios.append(
                load_scenario_file(path, waypoints=points, base_separation=separation)
            )
        except (ScenarioError, AircraftSpecError) as exc:
            errors.append(str(exc))
    return scenarios, errors


def get_scenario(scenario_id: str, directory: Path | None = None) -> TrainingScenario:
    """Lấy đúng một bài tập theo mã. Ném `ScenarioError` khi không có."""
    wanted = str(scenario_id or "").strip().upper()
    scenarios, errors = load_catalogue(directory)
    for scenario in scenarios:
        if scenario.id == wanted:
            return scenario
    known = ", ".join(s.id for s in scenarios) or "(không có bài tập nào)"
    detail = f" Lỗi khi nạp: {'; '.join(errors)}" if errors else ""
    raise ScenarioError(f"Không có bài tập {wanted!r}. Hiện có: {known}.{detail}")


__all__ = [
    "MAX_AIRCRAFT",
    "SCENARIO_DIR",
    "SCHEMA",
    "ScenarioAircraft",
    "ScenarioError",
    "TrainingScenario",
    "get_scenario",
    "load_all",
    "load_catalogue",
    "load_scenario_file",
    "parse_scenario",
]
