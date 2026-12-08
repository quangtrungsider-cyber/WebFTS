"""Phase 3 - kiem chung DOC LAP PTB canonical bang cach doc lai o bang tho cua AIP.

Quy tac du an: script nay KHONG import parser (aip_pdf/) hay bo chuan hoa (chuan_hoa_ptb,
ptb_common). No chi doc:
  - FTS Server/data/ptb/base/AIRAC-2026-10-29/<ICAO>.json  (canonical can kiem)
  - PDF AIP/eAIP_2026-10-29/_out/<ICAO>/*.tables.json     (o bang tho tu pdfplumber)
va tu tinh lai bang bo doc o rieng cua file nay:
  1. So hang chang tho moi trang (hang co path terminator o o khong-rong thu 1 hoac 2)
     so voi so chang canonical; trang dung chung / PTB nhieu trang duoc xet theo
     thanh phan lien thong (trang noi voi nhau qua cung mot PTB).
  2. Do cao / toc do tung chang: tim hang tho theo (fix, serial, path terminator), doc lai
     dau + - @, FL, don vi tu tieu de cot, doi ft = round(m*3.28084), kt = round(kmh*0.539957)
     va so voi lower_ft / upper_ft / kt trong canonical.
  3. Holding: tap (fix, huong vao) tho moi trang so voi canonical.
Ghi  : FTS Server/tools/airways/ptb/verify_phase3.json
       them muc "Kiem chung doc lap" vao FTS Server/tools/airways/output/BaoCao_DoiSoat_Phase3.md
Thoat 0 khi khong co sai khac do cao/toc do va khong co chenh lech so chang chua giai thich.
Chay voi `python -I` vi dau vao la file trich tu PDF tai ve.

Dung: python -I -X utf8 _verify_ptb_canonical.py [ICAO ...]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
CANON = REPO / "FTS Server" / "data" / "ptb" / "base" / "AIRAC-2026-10-29"
RAW = REPO / "PDF AIP" / "eAIP_2026-10-29" / "_out"
OUT_JSON = HERE / "verify_phase3.json"
OUT_MD = (
    REPO / "FTS Server" / "tools" / "airways" / "output" / "BaoCao_DoiSoat_Phase3.md"
)
MARK = "## Kiểm chứng độc lập"

TERMS = frozenset(
    "IF TF CF DF RF AF CA FA VA HM HA HF VI VM CI CD CR FM PI VD VR FC FD".split()
)
M_TO_FT = 3.28084
KMH_TO_KT = 0.539957
RE_TOKEN = re.compile(r"([+\-@]?)\s*(FL)?\s*(\d+(?:\.\d+)?)")
RE_COURSE = re.compile(r"^(\d{3})\s*°?\s*\(\s*\d{3}(?:\.\d)?\s*°?\s*\)$")
RE_MAGVAR = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def norm(c: object) -> str:
    """Gop khoang trang / xuong dong; None -> ''."""
    return re.sub(r"\s+", " ", str(c)).strip() if c is not None else ""


def non_empty(row: list) -> list[str]:
    return [norm(c) for c in row if norm(c)]


def is_holding_row(row: list) -> bool:
    """Hang bang holding: o dau la ten fix, mot trong 3 o ke la huong vao 'NNN(NNN.N)'."""
    if len(row) < 4:
        return False
    a = norm(row[0])
    return bool(a) and not a.isdigit() and a not in TERMS and huong_vao(row) is not None


def huong_vao(row: list) -> int | None:
    """Huong vao: 'NNN(NNN.N)' o mot o, hoac (VVTS) 'NNN' tach voi 'NNN.N' o o ke."""
    cells = [norm(c) for c in row]
    for i in range(1, min(4, len(cells))):
        m = RE_COURSE.match(cells[i])
        if m:
            return int(m.group(1))
        if (
            re.fullmatch(r"\d{3}", cells[i])
            and i + 1 < len(cells)
            and re.fullmatch(r"\d{3}\.\d", cells[i + 1])
        ):
            return int(cells[i])
    return None


def is_leg_row(row: list) -> bool:
    if is_holding_row(row):
        return False
    ne = non_empty(row)
    return any(c in TERMS for c in ne[:2])


def serial_of(row: list) -> int | None:
    ne = non_empty(row)
    return int(ne[0]) if ne and ne[0].isdigit() else None


def parse_levels(text: str, unit: str) -> list[tuple[str, int]]:
    """Doc cac 'dau + so' trong mot o do cao/toc do -> [(dau, gia tri da doi)].

    unit: 'm' | 'ft' | 'km/h' | 'kt'; tien to FL luon la FL*100 (chi o cot do cao).
    """
    out = []
    for sign, fl, num in RE_TOKEN.findall(text):
        v = float(num)
        if fl:
            val = round(v * 100)
        elif unit == "m":
            val = round(v * M_TO_FT)
        elif unit == "km/h":
            val = round(v * KMH_TO_KT)
        else:
            val = round(v)
        out.append((sign, val))
    return out


def derive_alt(text: str, unit: str) -> dict | None | str:
    """Tinh lai rang buoc do cao. None = khong co rang buoc; 'ERR' = khong phan tich duoc."""
    t = parse_levels(text, unit)
    if not t:
        return None
    if len(t) == 1:
        s, v = t[0]
        if s == "+":
            return {"type": "AT_OR_ABOVE", "lower_ft": v, "upper_ft": None}
        if s == "-":
            return {"type": "AT_OR_BELOW", "lower_ft": None, "upper_ft": v}
        return {"type": "AT", "lower_ft": v, "upper_ft": v}
    if len(t) == 2 and {t[0][0], t[1][0]} == {"+", "-"}:
        lo = next(v for s, v in t if s == "+")
        hi = next(v for s, v in t if s == "-")
        return {"type": "BETWEEN", "lower_ft": lo, "upper_ft": hi}
    return "ERR"


def derive_speed(text: str, unit: str) -> dict | None | str:
    t = parse_levels_speed(text, unit)
    if not t:
        return None
    if len(t) != 1:
        return "ERR"
    s, v = t[0]
    typ = {"+": "AT_OR_ABOVE", "-": "AT_OR_BELOW"}.get(s, "AT")
    return {"type": typ, "kt": v}


def parse_levels_speed(text: str, unit: str) -> list[tuple[str, int]]:
    """Nhu parse_levels nhung toc do khong co tien to FL."""
    out = []
    for sign, _fl, num in RE_TOKEN.findall(text):
        v = float(num)
        out.append((sign, round(v * KMH_TO_KT) if unit == "km/h" else round(v)))
    return out


def unit_alt(header_text: str) -> str:
    t = header_text.upper()
    return "ft" if re.search(r"\bF+T\b", t) else "m"


def unit_speed(header_text: str) -> str:
    t = header_text.upper()
    return "kt" if re.search(r"\bKT\b", t) else "km/h"


def canon_alt_view(alt: dict | None) -> dict | None:
    if not alt:
        return None
    return {k: alt.get(k) for k in ("type", "lower_ft", "upper_ft")}


def canon_speed_view(sp: dict | None) -> dict | None:
    if not sp:
        return None
    return {"type": sp.get("type"), "kt": sp.get("kt")}


def so_alt(a: dict | None, b: dict | None | str) -> bool:
    """AT: canonical co the ghi lower=upper; so ca ba truong."""
    return a == b


class Header:
    """Vi tri cot do cao / toc do va don vi cua mot bang chang."""

    def __init__(self, row: list, nxt: list[list]) -> None:
        self.n = len(row)
        cells = [norm(c).upper() for c in row]
        self.alt = next((i for i, c in enumerate(cells) if c.startswith("ALTITUDE")), 8)
        sp = [i for i, c in enumerate(cells) if c.startswith(("SPEED", "MAXSPEED"))]
        self.speed = sp[0] if sp else self.alt + 1
        # tieu de co the tach nhieu hang (VVVH): lay them cac hang ngay sau khong phai chang
        extra_a = " ".join(norm(r[self.alt]) for r in nxt if len(r) > self.alt)
        extra_s = " ".join(norm(r[self.speed]) for r in nxt if len(r) > self.speed)
        self.u_alt = unit_alt(norm(row[self.alt]) + " " + extra_a)
        self.u_speed = unit_speed(norm(row[self.speed]) + " " + extra_s)

    def cols(self, row_len: int) -> tuple[int, int]:
        """Neu hang du lieu khac so cot voi tieu de thi neo tu ben phai."""
        if row_len == self.n:
            return self.alt, self.speed
        d = row_len - self.n
        return self.alt + d, self.speed + d


def la_tieu_de_chang(row: list) -> bool:
    """Hang tieu de bang chang: co o 'Altitude...' va khong phai bang holding."""
    cells = [norm(c).upper() for c in row]
    if not cells or not cells[0] or cells[0].startswith("HOLDING"):
        return False
    return any(c.startswith("ALTITUDE") for c in cells)


def doc_trang(path: Path, carry: Header | None) -> tuple[dict, Header | None]:
    """Doc mot file *.tables.json -> (thong tin trang, header cuoi cung)."""
    tables = json.loads(path.read_text(encoding="utf-8"))
    leg_rows: list[dict] = []
    hold: set[tuple[str, int]] = set()
    hdr = carry
    for tb in tables:
        rows = tb["rows"]
        for i, r in enumerate(rows):
            if la_tieu_de_chang(r):
                nxt = []
                for r2 in rows[i + 1 : i + 4]:
                    if is_leg_row(r2) or is_holding_row(r2):
                        break
                    nxt.append(r2)
                hdr = Header(r, nxt)
                break
        for i, r in enumerate(rows):
            if is_holding_row(r):
                hold.add((norm(r[0]), huong_vao(r)))
                continue
            if not is_leg_row(r):
                continue
            nxt_row = rows[i + 1] if i + 1 < len(rows) else None
            leg_rows.append({"row": r, "next": nxt_row, "hdr": hdr})
    return {"legs": leg_rows, "hold": hold}, hdr


def cell_pair(rec: dict) -> tuple[str, str, str, str]:
    """(alt_text, speed_text, unit_alt, unit_speed) cua mot hang chang tho."""
    r, h = rec["row"], rec["hdr"]
    if h is None:
        ai, si, ua, us = 8, 9, "m", "km/h"
    else:
        ai, si = h.cols(len(r))
        ua, us = h.u_alt, h.u_speed

    def lay(idx: int) -> str:
        t = norm(r[idx]) if 0 <= idx < len(r) else ""
        nx = rec["next"]
        if nx is not None and not is_leg_row(nx) and not is_holding_row(nx):
            if 0 <= idx < len(nx):
                t = (t + " " + norm(nx[idx])).strip()
        return t

    return lay(ai), lay(si), ua, us


def ung_vien(rows: list[dict], leg: dict, dung_serial: bool = True) -> list[dict]:
    fx = norm((leg.get("raw") or {}).get("fix") or leg.get("fix") or "")
    out = []
    for rec in rows:
        r = rec["row"]
        ne = non_empty(r)
        if leg["path_terminator"] not in ne[:2]:
            continue
        sr = serial_of(r)
        if dung_serial and sr is not None and sr != leg["seq"]:  # VVCR khong in serial
            continue
        if fx and not any(norm(c) == fx for c in r):
            continue
        out.append(rec)
    return out


def mau_thuan_nguon(tinh: dict | None | str, canon: dict | None) -> bool:
    """Nguon in dai BETWEEN co bien duoi > bien tren; canonical de null + can_xac_nhan."""
    return (
        canon is None
        and isinstance(tinh, dict)
        and tinh["type"] == "BETWEEN"
        and tinh["lower_ft"] > tinh["upper_ft"]
    )


def kiem_chang(rows: list[dict], leg: dict) -> tuple[str, dict | None]:
    """Tra ve (ket_qua, chi_tiet): 'khop' | 'lech' | 'khong_thay' | 'mo_ho'."""
    cands = ung_vien(rows, leg)
    if not cands:  # serial canonical co the la thu tu hang khi AIP in serial rong
        cands = ung_vien(rows, leg, dung_serial=False)
    if not cands:
        return "khong_thay", None
    want_a, want_s = canon_alt_view(leg.get("alt")), canon_speed_view(leg.get("speed"))
    first = None
    ok_any = False
    for rec in cands:
        at, st, ua, us = cell_pair(rec)
        da, ds = derive_alt(at, ua), derive_speed(st, us)
        if first is None:
            first = {"alt_tho": at, "toc_do_tho": st, "alt_tinh": da, "toc_do_tinh": ds}
        if so_alt(want_a, da) and so_alt(want_s, ds):
            ok_any = True
            break
    if ok_any:
        return "khop", None
    if leg.get("can_xac_nhan") and mau_thuan_nguon(first["alt_tinh"], want_a):
        return "gan_co", first
    return "lech", first


def thanh_phan(procs: list[dict]) -> dict[str, int]:
    """Union-find cac trang noi voi nhau qua cung mot PTB -> trang -> ma thanh phan."""
    par: dict[str, str] = {}

    def f(x: str) -> str:
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    for p in procs:
        ps = p["source"]["pages"]
        for a in ps:
            f(a)
        for a in ps[1:]:
            par[f(a)] = f(ps[0])
    roots = sorted({f(x) for x in par})
    return {x: roots.index(f(x)) for x in sorted(par)}


def verify(icao: str) -> dict:
    canon = json.loads((CANON / f"{icao}.json").read_text(encoding="utf-8"))
    pages: dict[str, dict] = {}
    carry = None
    for f in sorted((RAW / icao).glob("*.tables.json")):
        pages[f.name[: -len(".tables.json")]], carry = doc_trang(f, carry)
    procs = canon["procedures"]
    comp = thanh_phan(procs)
    legs_by_page: dict[str, int] = {}
    for p in procs:
        n = sum(len(sg["legs"]) for sg in p["segments"])
        for pg in p["source"]["pages"]:
            legs_by_page[pg] = legs_by_page.get(pg, 0) + n
    # 1. so chang theo trang va theo thanh phan
    trang = []
    thieu_file = []
    comp_raw: dict[int, int] = {}
    comp_can: dict[int, int] = {}
    for pg in sorted(comp):
        if pg not in pages:
            thieu_file.append(pg)
            continue
        comp_raw[comp[pg]] = comp_raw.get(comp[pg], 0) + len(pages[pg]["legs"])
    for p in procs:
        c = comp[p["source"]["pages"][0]]
        comp_can[c] = comp_can.get(c, 0) + sum(len(sg["legs"]) for sg in p["segments"])
    for pg in sorted(comp):
        if pg in pages:
            raw_n, can_n = len(pages[pg]["legs"]), legs_by_page.get(pg, 0)
            if raw_n != can_n:
                trang.append(
                    {
                        "trang": pg,
                        "tho": raw_n,
                        "canonical": can_n,
                        "thanh_phan": comp[pg],
                        "giai_thich": comp_raw[comp[pg]] == comp_can[comp[pg]],
                    }
                )
    chua_giai_thich = [t for t in trang if not t["giai_thich"]]
    comp_lech = sorted({t["thanh_phan"] for t in chua_giai_thich})
    # 2. do cao / toc do
    kq = {"khop": 0, "lech": 0, "khong_thay": 0}
    gan_co = []
    lech = []
    khong_thay = []
    co_rang_buoc = 0
    for p in procs:
        rows = [
            r for pg in p["source"]["pages"] if pg in pages for r in pages[pg]["legs"]
        ]
        for sg in p["segments"]:
            for lg in sg["legs"]:
                # moi chang deu duoc doi chieu hai chieu (canonical co/khong co rang buoc)
                st, info = kiem_chang(rows, lg)
                has = bool(lg.get("alt") or lg.get("speed"))
                co_rang_buoc += has
                key = "khop" if st == "khop" else st
                if st == "gan_co":
                    continue
                if has or st == "lech":
                    kq[key] = kq.get(key, 0) + 1
                if st == "gan_co":
                    gan_co.append(
                        {
                            "id": p["id"],
                            "seq": lg["seq"],
                            "fix": lg.get("fix"),
                            "raw": info["alt_tho"],
                            "ly_do": lg.get("ly_do"),
                        }
                    )
                elif st == "lech":
                    lech.append(
                        {
                            "id": p["id"],
                            "trang": p["source"]["pages"],
                            "doan": sg["name"] or sg["role"],
                            "seq": lg["seq"],
                            "fix": lg.get("fix"),
                            "canonical": {
                                "alt": canon_alt_view(lg.get("alt")),
                                "speed": canon_speed_view(lg.get("speed")),
                            },
                            "raw": info,
                            "canonical_co_rang_buoc": has,
                        }
                    )
                elif st == "khong_thay" and has:
                    khong_thay.append(
                        {"id": p["id"], "seq": lg["seq"], "fix": lg.get("fix")}
                    )
    # 3. holding
    hold_can: dict[str, set[tuple[str, int]]] = {}
    for h in canon["holdings"]:
        for pg in h["source"]["pages"]:
            hold_can.setdefault(pg, set()).add((h["fix"], h["inbound_mag"]))
    hold_lech = []
    hold_raw_n = 0
    for pg in sorted(set(pages) | set(hold_can)):
        raw = pages[pg]["hold"] if pg in pages else set()
        hold_raw_n += len(raw)
        can = hold_can.get(pg, set())
        if raw != can:
            hold_lech.append(
                {
                    "trang": pg,
                    "chi_co_trong_tho": sorted(raw - can),
                    "chi_co_trong_canonical": sorted(can - raw),
                }
            )
    raw_all = set().union(*(p["hold"] for p in pages.values())) if pages else set()
    can_all = {(h["fix"], h["inbound_mag"]) for h in canon["holdings"]}
    return {
        "holding_cap_san_bay": {
            "chi_co_trong_tho": sorted(raw_all - can_all),
            "chi_co_trong_canonical": sorted(can_all - raw_all),
        },
        "so_trang_tho": len(pages),
        "trang_thieu_file": thieu_file,
        "chang_tho": sum(len(p["legs"]) for p in pages.values()),
        "chang_canonical": sum(len(sg["legs"]) for p in procs for sg in p["segments"]),
        "trang_lech_so_chang": trang,
        "thanh_phan_lech": comp_lech,
        "chang_co_rang_buoc": co_rang_buoc,
        "khop": kq["khop"],
        "lech": len(lech),
        "khong_thay": len(khong_thay),
        "ds_gan_co": gan_co,
        "ds_lech": lech,
        "ds_khong_thay": khong_thay,
        "holding_tho": hold_raw_n,
        "holding_canonical": len(canon["holdings"]),
        "holding_trang_lech": hold_lech,
    }


def md_muc(kq: dict) -> str:
    L = [
        MARK,
        "",
        "Sinh bởi `_verify_ptb_canonical.py` (độc lập với parser và bộ chuẩn hóa): đọc lại "
        "ô bảng thô `*.tables.json`, tự tính lại loại ràng buộc, đơn vị và quy đổi ft/kt.",
        "",
        "| ICAO | trang thô | chặng thô | chặng canonical | trang lệch số chặng (chưa giải thích) "
        "| chặng có ràng buộc | khớp | lệch | không tìm thấy | holding thô | holding canonical "
        "| trang holding lệch |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    tot = [0] * 10
    for icao, a in kq.items():
        cg = len([t for t in a["trang_lech_so_chang"] if not t["giai_thich"]])
        L.append(
            f"| {icao} | {a['so_trang_tho']} | {a['chang_tho']} | {a['chang_canonical']} | "
            f"{len(a['trang_lech_so_chang'])} ({cg}) | {a['chang_co_rang_buoc']} | {a['khop']} "
            f"| {a['lech']} | {a['khong_thay']} | {a['holding_tho']} | {a['holding_canonical']} "
            f"| {len(a['holding_trang_lech'])} |"
        )
        for i, v in enumerate(
            (
                a["so_trang_tho"],
                a["chang_tho"],
                a["chang_canonical"],
                cg,
                a["chang_co_rang_buoc"],
                a["khop"],
                a["lech"],
                a["khong_thay"],
                a["holding_tho"],
                len(a["holding_trang_lech"]),
            )
        ):
            tot[i] += v
    L.append(
        f"| **Tổng** | {tot[0]} | {tot[1]} | {tot[2]} | ({tot[3]}) | {tot[4]} | {tot[5]} "
        f"| {tot[6]} | {tot[7]} | {tot[8]} | | {tot[9]} |"
    )
    L += [
        "",
        "Ghi chú: 'trang lệch số chặng' so theo từng trang; trang thuộc PTB nhiều trang hoặc "
        "trang dùng chung được coi là đã giải thích nếu tổng chặng thô của cả thành phần liên thông "
        "bằng tổng chặng canonical.",
        "",
    ]
    for icao, a in kq.items():
        if a["ds_lech"]:
            L += [f"### {icao}: chặng lệch độ cao/tốc độ ({a['lech']})", ""]
            for x in a["ds_lech"][:40]:
                L.append(
                    f"- {x['id']} {x['doan']} seq {x['seq']} fix {x['fix']} (trang "
                    f"{', '.join(x['trang'])}): thô `{x['raw']['alt_tho']}` / "
                    f"`{x['raw']['toc_do_tho']}` → tính lại {x['raw']['alt_tinh']} / "
                    f"{x['raw']['toc_do_tinh']}; canonical {x['canonical']}"
                )
            L.append("")
        unexpl = [t for t in a["trang_lech_so_chang"] if not t["giai_thich"]]
        if unexpl:
            L += [f"### {icao}: trang lệch số chặng chưa giải thích", ""]
            L += [
                f"- {t['trang']}: thô {t['tho']}, canonical {t['canonical']}"
                for t in unexpl
            ]
            L.append("")
        if a["holding_trang_lech"]:
            L += [f"### {icao}: holding lệch", ""]
            for t in a["holding_trang_lech"]:
                L.append(
                    f"- {t['trang']}: chỉ có trong thô {t['chi_co_trong_tho']}; "
                    f"chỉ có trong canonical {t['chi_co_trong_canonical']}"
                )
            L.append("")
    return "\n".join(L)


def main(argv: list[str]) -> int:
    ds = argv or sorted(p.stem for p in CANON.glob("*.json"))
    kq = {}
    for icao in ds:
        kq[icao] = verify(icao)
        a = kq[icao]
        cg = len([t for t in a["trang_lech_so_chang"] if not t["giai_thich"]])
        hc = a["holding_cap_san_bay"]
        print(
            f"{icao} trang={a['so_trang_tho']} chang_tho={a['chang_tho']} "
            f"chang_can={a['chang_canonical']} trang_lech_chua_gt={cg} "
            f"rang_buoc={a['chang_co_rang_buoc']} khop={a['khop']} lech={a['lech']} "
            f"khong_thay={a['khong_thay']} holding_lech_trang={len(a['holding_trang_lech'])} "
            f"holding_cap_san_bay={len(hc['chi_co_trong_tho'])}+{len(hc['chi_co_trong_canonical'])}"
        )
    OUT_JSON.write_text(
        json.dumps(kq, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    if not argv and OUT_MD.exists():
        txt = OUT_MD.read_text(encoding="utf-8")
        txt = txt.split(MARK)[0].rstrip() + "\n\n" + md_muc(kq) + "\n"
        OUT_MD.write_text(txt, encoding="utf-8")
    sai = sum(a["lech"] for a in kq.values())
    cg = sum(
        len([t for t in a["trang_lech_so_chang"] if not t["giai_thich"]])
        for a in kq.values()
    )
    print(f"TONG lech={sai} trang_lech_chua_giai_thich={cg}")
    return 0 if sai == 0 and cg == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
