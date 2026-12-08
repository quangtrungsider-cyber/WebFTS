"""Tap hieu luc PTB (SID/STAR/IAP/holding) tai mot ngay: lop base AIRAC + cac lop SUP.

Du lieu: FTS Server/data/ptb/base/<AIRAC-id>/<ICAO>.json va sup/<SUP-id>/<ICAO>.json,
cung schema ptb_canonical 1.0 (xem FTS Server/data/ptb/README.md muc 6).

Quy tac ghep (README muc 6):
  - base: lop base moi nhat co effective_from <= ngay va co file cho san bay do.
    San bay chi co trong SUP (VVGB, VVLT) -> khong co base, tap hieu luc chi gom SUP.
  - SUP: moi lop sup co effective_from <= ngay < effective_to (effective_to null = vo han),
    ap theo thu tu effective_from tang dan roi id; lop sau ghi de lop truoc.
  - Ghi de o muc PTB / holding (cung id): thay nguyen khoi, khong tron chang.
    status "withdrawn" -> rut PTB khoi tap hieu luc (van tra cuu duoc o `rut`).
  - supersedes: lop bi mot lop dang hieu luc neu ten trong `supersedes` thi bo qua hoan toan.
  - waypoints: ghep theo ten, lop sau thang.
Moi PTB/holding trong ket qua mang `lineage` = {layer_id, kind, file} de tra nguoc.

Module nay chi dung thu vien chuan, khong import gi tu WebATM, de script va test nap
truc tiep (importlib) ma khong keo theo Flask.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "FTS Server" / "data" / "ptb"
KIND_ORDER = {"SID": 0, "STAR": 1, "IAP": 2}


class PtbDataError(ValueError):
    """Du lieu lop khong nhat quan (vd hai file cua mot lop khai bao ngay khac nhau)."""


@dataclass(frozen=True)
class Layer:
    kind: str            # "base" | "sup"
    id: str              # "AIRAC-2026-10-29" | "SUP-A12-2026"
    dir: Path
    effective_from: date
    effective_to: date | None
    supersedes: tuple[str, ...]
    icaos: tuple[str, ...]

    def hieu_luc_tai(self, ngay: date) -> bool:
        if ngay < self.effective_from:
            return False
        return self.effective_to is None or ngay < self.effective_to

    def file(self, icao: str) -> Path:
        return self.dir / f"{icao}.json"


@dataclass
class TapHieuLuc:
    icao: str
    ngay: date
    base: Layer | None
    sups: list[Layer]
    waypoints: dict[str, dict]
    procedures: list[dict]          # moi phan tu co them "lineage"
    holdings: list[dict]
    rut: list[dict] = field(default_factory=list)  # PTB bi SUP rut (status withdrawn), co lineage

    def ptb(self, pid: str) -> dict | None:
        return next((p for p in self.procedures if p["id"] == pid), None)

    def theo_loai(self, kind: str) -> list[dict]:
        return [p for p in self.procedures if p["kind"] == kind]

    def holding(self, hid: str) -> dict | None:
        return next((h for h in self.holdings if h["id"] == hid), None)

    @property
    def lop(self) -> list[str]:
        return ([self.base.id] if self.base else []) + [s.id for s in self.sups]


def _ngay(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


@lru_cache(maxsize=256)
def _doc_file(path: Path, mtime_ns: int) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def doc_file(path: Path) -> dict:
    return _doc_file(path, path.stat().st_mtime_ns)


def liet_ke_lop(data_dir: Path = DATA_DIR) -> list[Layer]:
    """Quet base/ va sup/; moi thu muc con la mot lop, doc khoi `layer` cua tung file
    de lay ngay hieu luc (moi file cua mot lop phai khai bao giong nhau)."""
    lops: list[Layer] = []
    for kind in ("base", "sup"):
        root = data_dir / kind
        if not root.is_dir():
            continue
        for d in sorted(p for p in root.iterdir() if p.is_dir()):
            files = sorted(d.glob("*.json"))
            if not files:
                continue
            khai_bao = None
            icaos = []
            for f in files:
                data = doc_file(f)
                lay = data["layer"]
                if lay["kind"] != kind or lay["id"] != d.name:
                    raise PtbDataError(f"{f}: layer.kind/id ({lay['kind']}/{lay['id']}) khong khop thu muc {kind}/{d.name}")
                key = (lay["effective_from"], lay.get("effective_to"), tuple(lay.get("supersedes", [])))
                if khai_bao is None:
                    khai_bao = key
                elif khai_bao != key:
                    raise PtbDataError(f"{f}: ngay hieu luc/supersedes khac cac file khac cua lop {d.name}")
                icaos.append(data["icao"])
            assert khai_bao is not None
            lops.append(Layer(kind, d.name, d, _ngay(khai_bao[0]), _ngay(khai_bao[1]), khai_bao[2], tuple(icaos)))
    return lops


def _gan_lineage(items: list[dict], lop: Layer, f: Path) -> list[dict]:
    out = []
    for it in items:
        it = copy.deepcopy(it)
        it["lineage"] = {"layer_id": lop.id, "kind": lop.kind, "file": f.relative_to(lop.dir.parent.parent).as_posix()}
        out.append(it)
    return out


def tap_hieu_luc(icao: str, ngay: date | str, data_dir: Path = DATA_DIR) -> TapHieuLuc:
    """PTB, holding va waypoint cua `icao` dang hieu luc tai `ngay`."""
    icao = icao.upper()
    if isinstance(ngay, str):
        ngay = date.fromisoformat(ngay)
    lops = [lop for lop in liet_ke_lop(data_dir) if icao in lop.icaos and lop.hieu_luc_tai(ngay)]
    bases = sorted((lop for lop in lops if lop.kind == "base"), key=lambda x: (x.effective_from, x.id))
    base = bases[-1] if bases else None
    sups = sorted((lop for lop in lops if lop.kind == "sup"), key=lambda x: (x.effective_from, x.id))
    bi_thay = {sid for lop in sups for sid in lop.supersedes}
    sups = [s for s in sups if s.id not in bi_thay]
    if base is not None and base.id in bi_thay:
        base = None

    wps: dict[str, dict] = {}
    procs: dict[str, dict] = {}
    holds: dict[str, dict] = {}
    rut: list[dict] = []

    def ap(lop: Layer) -> None:
        f = lop.file(icao)
        data = doc_file(f)
        wps.update(copy.deepcopy(data["waypoints"]))
        for p in _gan_lineage(data["procedures"], lop, f):
            if p["status"] == "withdrawn":
                procs.pop(p["id"], None)
                rut.append(p)
            else:
                procs[p["id"]] = p
        for h in _gan_lineage(data["holdings"], lop, f):
            holds[h["id"]] = h

    if base is not None:
        ap(base)
    for s in sups:
        ap(s)

    procedures = sorted(procs.values(), key=lambda p: (KIND_ORDER.get(p["kind"], 9), p["name"]))
    holdings = sorted(holds.values(), key=lambda h: h["id"])
    return TapHieuLuc(icao, ngay, base, sups, wps, procedures, holdings, rut)


def lich_su(icao: str, pid: str, data_dir: Path = DATA_DIR) -> list[dict]:
    """Moi lop co noi den PTB/holding `pid` cua `icao`: [{layer_id, kind, effective_from,
    effective_to, status}] theo thu tu ngay hieu luc -- de tra nguoc PTB doi khi nao."""
    icao = icao.upper()
    out = []
    for lop in sorted(liet_ke_lop(data_dir), key=lambda x: (x.effective_from, x.kind != "base", x.id)):
        if icao not in lop.icaos:
            continue
        data = doc_file(lop.file(icao))
        for it in data["procedures"] + data["holdings"]:
            if it["id"] == pid:
                out.append({
                    "layer_id": lop.id, "kind": lop.kind,
                    "effective_from": lop.effective_from.isoformat(),
                    "effective_to": lop.effective_to.isoformat() if lop.effective_to else None,
                    "status": it.get("status", "published"),
                })
    return out


def san_bay_co_du_lieu(data_dir: Path = DATA_DIR) -> list[str]:
    return sorted({ic for lop in liet_ke_lop(data_dir) for ic in lop.icaos})
