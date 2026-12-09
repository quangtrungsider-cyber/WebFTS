"""Phase 3 - doi soat PTB canonical (AIP) voi du lieu hinh hoc hien thi.

Doc  : FTS Server/data/ptb/base/AIRAC-2026-10-29/<ICAO>.json  (canonical)
       WebATM/static/data/vatm_kmz/procedures_index.json
       WebATM/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_<ICAO>.geojson
Ghi  : FTS Server/data/ptb/alias_ten_ptb.json                  (chi muc do quy tac sinh ra)
       FTS Server/tools/airways/ptb/doi_soat_phase3.json       (may doc)
       FTS Server/tools/airways/output/BaoCao_DoiSoat_Phase3.md (bao cao tieng Viet)

Noi dung:
  1. Khop ten PTB: khop (chi khac hoa/thuong, khoang trang), khop qua alias (quy tac viet lai
     thuan tuy, xem QUY_TAC), khong khop; va PTB hien thi khong co trong AIP.
  2. Toa do waypoint: khoang cach dai vong lon giua toa do AIP va diem cung ten trong geojson.
  3. Fix cua chang khong co toa do AIP: geojson co diem cung ten hay khong.
  4. Logic do cao (chi bao cao): SID khong nen ha, STAR/IAP khong nen tang.
Xac dinh: khong dung gio he thong, moi tap duoc sap xep; chay lai cho byte giong het.

Dung: python -X utf8 doi_soat_ptb.py [ICAO ...]
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
CANON = REPO / "FTS Server" / "data" / "ptb" / "base" / "AIRAC-2026-10-29"
ALIAS = REPO / "FTS Server" / "data" / "ptb" / "alias_ten_ptb.json"
KMZ = REPO / "WebATM" / "static" / "data" / "vatm_kmz"
OUT_JSON = HERE / "doi_soat_phase3.json"
OUT_MD = (
    REPO / "FTS Server" / "tools" / "airways" / "output" / "BaoCao_DoiSoat_Phase3.md"
)
KINDS = ("SID", "STAR", "IAP")
R_EARTH_M = 6371008.8
NGUONG_M = (30.0, 185.2)  # 30 m va 0,1 NM

QUY_TAC = [
    "R1 (khop): doi chu hoa, gop khoang trang - khong tinh la alias",
    "R2: xoa ky tu zero-width (U+200B) va khoang trang rong (ten hien thi co ky tu an)",
    "R3: doi '_' thanh khoang trang (VD 'RNP_Z_RWY_15' -> 'RNP Z RWY 15')",
    "R4: bo tien to 'SID '/'STAR '/'IAP ' o dau ten hien thi (tien to nhom thu muc)",
    "R5: bo them so duong CHC dung ngay sau tien to (VD 'SID 03 CATBA 1C' -> 'CATBA 1C')"
    " - chi khi phan con lai trung dung ten AIP",
    "R6: bo tu 'RWY' (va 'RW' dinh lien so): 'RNP Z RWY10L' -> 'RNP Z 10L'",
    "R7: bo hau to ' (n)' (nhieu hinh hoc cua cung mot PTB: 'BIPHU 1A (1)') -> alias dang danh sach",
    "R8: bo hau to hang tau ' CAT AB|CD|C|ABC' hoac ' AB|CD' (ten AIP khong co hang tau;"
    " day la trang tri cua ban ve theo nhom may bay)",
    "R9: tach chu-so dinh lien 'ANKIN1A' -> 'ANKIN 1A'",
    "R10: dang '<RWY> <LOAI>' ('11L ILS') doi thanh '<LOAI> <RWY>' roi chi nhan khi khop"
    " duy nhat mot ten AIP chua duoc khop (cho phep chu bien the X/Y/Z/W giua loai va RWY)",
    "Khong alias: khac AIRAC ('AC 7A' != 'AC 1P'), hau to '_N', '(LNAV)', 'x', ten khac chu bien the",
    "Quy tac ap dung tich luy theo thu tu R2..R9; sau moi buoc thu khop dung ten AIP cung loai",
    "Ten AIP da khop (R1) thi khong nhan alias (tranh hai hinh hoc cho mot PTB tru R7)",
]

RE_CAT = re.compile(r"\s+(?:CAT\s+)?(?:ABC|AB|CD|C)$")
RE_RW = re.compile(r"\bRWY\s*(?=\d)|\bRWY\b|\bRW(?=\d)")
RE_NUMN = re.compile(r"\s*\(\d+\)$")
RE_GLUED = re.compile(r"^([A-Z]+)(\d[A-Z])$")
RE_RWYFIRST = re.compile(r"^(\d{2}[LRC]?)\s+(ILS|VOR|RNP|NDB|LOC|LNAV|GLS)$")
RE_PREFIX = re.compile(r"^(SID|STAR|IAP)\s+")
RE_RWYLEAD = re.compile(r"^\d{2}[LRC]?\s+")


def trivial(s: str) -> str:
    """R1: hoa, gop khoang trang."""
    return re.sub(r"\s+", " ", s.upper()).strip()


def chuan_hoa_tich_luy(ten: str) -> list[tuple[str, str]]:
    """Tra ve [(ma_quy_tac, chuoi_sau_buoc)] cho cac buoc R2..R9 (chi gom buoc co doi chuoi).

    Buoc dau tien luon la ('R1', trivial(ten)).
    """
    s = trivial(ten)
    out = [("R1", s)]

    def buoc(ma: str, moi: str) -> None:
        nonlocal s
        moi = re.sub(r"\s+", " ", moi).strip()
        if moi != s:
            s = moi
            out.append((ma, s))

    buoc("R2", s.replace("\u200b", "").replace("\u00a0", " "))
    buoc("R3", s.replace("_", " "))
    buoc("R4", RE_PREFIX.sub("", s))
    buoc("R5", RE_RWYLEAD.sub("", s) if out and any(m == "R4" for m, _ in out) else s)
    buoc("R6", RE_RW.sub("", s))
    buoc("R7", RE_NUMN.sub("", s))
    buoc("R8", RE_CAT.sub("", s))
    buoc("R9", RE_GLUED.sub(r"\1 \2", s))
    return out


def khop_ten(ten_hien_thi: str, ten_aip: set[str]) -> tuple[str, str | None, list[str]]:
    """Khop mot ten hien thi voi tap ten AIP cung loai.

    Tra ve (trang_thai, ten_aip_khop, [quy tac]) - trang_thai 'khop' | 'alias' | 'khong'.
    """
    chain = chuan_hoa_tich_luy(ten_hien_thi)
    ap_dung: list[str] = []
    for ma, s in chain:
        if ma != "R1":
            ap_dung.append(ma)
        if s in ten_aip:
            if ma == "R1":
                return "khop", s, []
            # R5 chi hop le khi da qua R4 va ket qua trung ten AIP (da kiem o tren)
            return "alias", s, list(ap_dung)
    return "khong", None, []


def tim_runway_dau(ten_hien_thi: str, ten_aip_chua_khop: set[str]) -> str | None:
    """R10: '11L ILS' -> loai 'ILS', RWY '11L'; nhan neu duy nhat mot ten AIP chua khop."""
    s = trivial(ten_hien_thi.replace("\u200b", "").replace("_", " "))
    s = RE_PREFIX.sub("", s)
    m = RE_RWYFIRST.match(s)
    if not m:
        return None
    rwy, loai = m.groups()
    ung = [
        n
        for n in sorted(ten_aip_chua_khop)
        if re.fullmatch(rf"{loai}(?: [A-Z])? {rwy}", n)
    ]
    return ung[0] if len(ung) == 1 else None


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH_M * math.asin(min(1.0, math.sqrt(a)))


RE_PT_PREFIX = re.compile(r"^(WP|POINT|NAVAID)\s+(.+)$")
RE_PT_CONSTRAINT = re.compile(r"\s*[+@].*$|\s+-.*$")
RE_PT_SUFFIX = re.compile(r"\s+(VOR/DME|VORDME|VOR|DME|NDB)$")


def ten_diem(ten: str) -> str | None:
    """'WP CAHEO' -> 'CAHEO'; 'Navaid HUE VOR' -> 'HUE'; khong dung dang -> None."""
    m = RE_PT_PREFIX.match(trivial(ten))
    if not m:
        return None
    ten = RE_PT_CONSTRAINT.sub(
        "", m.group(2)
    ).strip()  # 'BOMSU +4000ft -5000ft' -> 'BOMSU'
    return RE_PT_SUFFIX.sub("", ten).strip() or None


def doc_diem_geojson(icao: str) -> dict[str, list[tuple[float, float]]]:
    f = KMZ / "procedures_by_airport" / f"vatm_procedures_{icao}.geojson"
    d: dict[str, list[tuple[float, float]]] = defaultdict(list)
    if not f.exists():
        return d
    for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
        g = ft["geometry"]
        if g["type"] != "Point":
            continue
        n = ten_diem(ft["properties"].get("name") or "")
        if n:
            lon, lat = g["coordinates"][:2]
            d[n].append((lat, lon))
    return d


def gan_nhat(lat: float, lon: float, ds: list[tuple[float, float]]) -> float:
    return min(haversine_m(lat, lon, a, b) for a, b in ds)


def la_fix_ban_dau(leg: dict) -> bool:
    fx = leg.get("fix") or ""
    return fx.startswith("RW") or leg.get("fix_role") in ("MAPT", "THR")


def _lo_hi(alt: dict) -> tuple[int | None, int | None]:
    return alt.get("lower_ft"), alt.get("upper_ft")


def nghi_van_do_cao(proc: dict) -> list[dict]:
    """Chuoi chang theo thu tu; chi noi hai doan khi fix cuoi doan truoc = fix dau doan sau.

    SID khong nen ha: manh = tran sau < san truoc; nhe = san sau < tran truoc.
    STAR/IAP khong nen tang: manh = san sau > tran truoc; nhe = tran sau > san truoc.
    Doan 'missed' bi bo; chuoi STAR/IAP dung sau chang toi MAPT/RW (bay hut).
    """
    kind = proc["kind"]
    chains: list[list[tuple[str, int, dict]]] = []
    cur: list[tuple[str, int, dict]] = []
    last_fix = None
    for sg in proc["segments"]:
        if sg["role"] == "missed":
            cur = []
            last_fix = None
            continue
        legs = sg["legs"]
        if not legs:
            continue
        if not (cur and legs[0].get("fix") == last_fix):
            cur = []
            chains.append(cur)
        for lg in legs:
            cur.append((sg["name"] or sg["role"], lg["seq"], lg))
        last_fix = legs[-1].get("fix")
    res: list[dict] = []
    for ch in chains:
        prev = None
        for sgname, seq, lg in ch:
            if not lg.get("alt"):
                if kind != "SID" and la_fix_ban_dau(lg):
                    break
                continue
            if prev is not None:
                p_lo, p_hi = _lo_hi(prev[2]["alt"])
                c_lo, c_hi = _lo_hi(lg["alt"])
                muc = None
                if kind == "SID":
                    if c_hi is not None and p_lo is not None and c_hi < p_lo:
                        muc = "manh"
                    elif c_lo is not None and p_hi is not None and c_lo < p_hi:
                        muc = "nhe"
                else:
                    if c_lo is not None and p_hi is not None and c_lo > p_hi:
                        muc = "manh"
                    elif c_hi is not None and p_lo is not None and c_hi > p_lo:
                        muc = "nhe"
                if muc:
                    res.append(
                        {
                            "id": proc["id"],
                            "muc": muc,
                            "truoc": {
                                "doan": prev[0],
                                "seq": prev[1],
                                "fix": prev[2].get("fix"),
                                "raw": prev[2]["alt"]["raw"],
                            },
                            "sau": {
                                "doan": sgname,
                                "seq": seq,
                                "fix": lg.get("fix"),
                                "raw": lg["alt"]["raw"],
                            },
                        }
                    )
            prev = (sgname, seq, lg)
            if kind != "SID" and la_fix_ban_dau(lg):
                break  # sau MAPT/nguong CHC la bay hut: tang do cao hop le
    return res


def doi_soat_ten(icao: str, canon: dict, index: dict) -> dict:
    ket = {"theo_loai": {}, "alias": {}}
    for kind in KINDS:
        aip = {p["name"]: p["id"] for p in canon["procedures"] if p["kind"] == kind}
        disp = list(index.get(icao, {}).get(kind, {}))
        khop: dict[str, str] = {}
        alias: dict[str, list[tuple[str, list[str]]]] = defaultdict(list)
        chua: list[str] = []
        # luot 1: khop dung (R1)
        con: list[str] = []
        for d in disp:
            st, ten, _ = khop_ten(d, set(aip))
            if st == "khop":
                khop[ten] = d
            else:
                con.append(d)
        # luot 2: alias R2..R9 chi cho ten AIP chua khop dung
        con2: list[str] = []
        for d in con:
            st, ten, rules = khop_ten(d, set(aip) - set(khop))
            if st == "alias":
                alias[ten].append((d, rules))
            else:
                con2.append(d)
        # luot 3: R10 '<RWY> <LOAI>'
        for d in con2:
            tr = set(aip) - set(khop) - set(alias)
            ten = tim_runway_dau(d, tr)
            if ten:
                alias[ten].append((d, ["R10"]))
            else:
                chua.append(d)
        # R7 phu: bien the '(n)' cua ten AIP da khop dung duoc xem la phu (khong alias)
        da_phu = set()
        for d in list(chua):
            for ma, s in chuan_hoa_tich_luy(d):
                if ma in ("R7",) and s in khop:
                    da_phu.add(d)
        chua = [d for d in chua if d not in da_phu]
        khong_khop_aip = sorted(n for n in aip if n not in khop and n not in alias)
        ket["theo_loai"][kind] = {
            "aip": len(aip),
            "khop": len(khop),
            "alias": len(alias),
            "khong_khop": khong_khop_aip,
            "hien_thi_khong_co_trong_aip": sorted(chua),
            "hien_thi_la_bien_the_cua_khop": sorted(da_phu),
            "so_hien_thi": len(disp),
        }
        for ten, lst in sorted(alias.items()):
            ket["alias"][aip[ten]] = {
                "hien_thi": sorted(x[0] for x in lst),
                "quy_tac": sorted({r for x in lst for r in x[1]}),
            }
    return ket


def doi_soat_toa_do(canon: dict, pts: dict) -> dict:
    b30 = b185 = lon = khong = 0
    ds_lon = []
    for ten, w in sorted(canon["waypoints"].items()):
        ds = pts.get(ten)
        if not ds:
            khong += 1
            continue
        dm = gan_nhat(w["lat"], w["lon"], ds)
        if dm <= NGUONG_M[0]:
            b30 += 1
        elif dm <= NGUONG_M[1]:
            b185 += 1
        else:
            lon += 1
            near = min(ds, key=lambda c: haversine_m(w["lat"], w["lon"], c[0], c[1]))
            ds_lon.append(
                {
                    "fix": ten,
                    "aip": [w["lat"], w["lon"]],
                    "hien_thi": [near[0], near[1]],
                    "m": round(dm, 1),
                }
            )
    return {
        "tong": len(canon["waypoints"]),
        "le30": b30,
        "tu30den185": b185,
        "tren185": lon,
        "khong_thay": khong,
        "ds_tren185": ds_lon,
    }


def doi_soat_fix_thieu(canon: dict, pts: dict) -> dict:
    wp = set(canon["waypoints"])
    co: set[str] = set()
    khong: set[str] = set()
    for p in canon["procedures"]:
        for sg in p["segments"]:
            for lg in sg["legs"]:
                fx = lg.get("fix")
                if not fx or fx in wp or la_fix_ban_dau(lg):
                    continue
                (co if fx in pts else khong).add(fx)
    return {"co_trong_geojson": sorted(co), "khong_co": sorted(khong)}


def chay(ds_icao: list[str]) -> dict:
    index = json.loads((KMZ / "procedures_index.json").read_text(encoding="utf-8"))
    kq: dict = {"airports": {}, "alias": {}}
    for icao in ds_icao:
        canon = json.loads((CANON / f"{icao}.json").read_text(encoding="utf-8"))
        pts = doc_diem_geojson(icao)
        ten = doi_soat_ten(icao, canon, index)
        td = doi_soat_toa_do(canon, pts)
        fx = doi_soat_fix_thieu(canon, pts)
        nv = []
        for p in canon["procedures"]:
            nv.extend(nghi_van_do_cao(p))
        kq["airports"][icao] = {
            "aip_ptb": len(canon["procedures"]),
            "ten": ten["theo_loai"],
            "toa_do": td,
            "fix_thieu_toa_do": fx,
            "nghi_van_do_cao": nv,
            "so_diem_geojson": sum(len(v) for v in pts.values()),
        }
        if ten["alias"]:
            kq["alias"][icao] = ten["alias"]
    return kq


def tong_ten(a: dict) -> tuple[int, int, int, int]:
    t = a["ten"]
    return (
        sum(t[k]["khop"] for k in KINDS),
        sum(t[k]["alias"] for k in KINDS),
        sum(len(t[k]["khong_khop"]) for k in KINDS),
        sum(len(t[k]["hien_thi_khong_co_trong_aip"]) for k in KINDS),
    )


def viet_alias(kq: dict) -> None:
    alias: dict = {}
    for icao, m in sorted(kq["alias"].items()):
        alias[icao] = {}
        for pid, v in sorted(m.items()):
            alias[icao][pid] = (
                v["hien_thi"][0] if len(v["hien_thi"]) == 1 else v["hien_thi"]
            )
    doc = {
        "_mo_ta": (
            "Bang alias ten PTB giua AIP va du lieu hinh hoc hien thi (procedures_index.json), "
            "do doi_soat_ptb.py sinh ra (Phase 3). Khoa ngoai = ICAO; khoa trong = id PTB "
            "canonical; gia tri = ten trong procedures_index (chuoi) hoac danh sach chuoi khi "
            "co nhieu hinh hoc cho cung mot PTB (quy tac R7). Chi chua muc do quy tac sinh ra; "
            "ten da khop dung khong co o day."
        ),
        "quy_tac": QUY_TAC,
        "alias": alias,
    }
    ALIAS.write_text(
        json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def md_bao_cao(kq: dict) -> str:
    A = kq["airports"]
    L = [
        "# Báo cáo đối soát Phase 3: PTB chuẩn (AIP) và hình học hiển thị",
        "",
        "Sinh bởi `FTS Server/tools/airways/ptb/doi_soat_ptb.py` (xác định, không dùng giờ hệ thống). "
        "Nguồn: `data/ptb/base/AIRAC-2026-10-29`, `procedures_index.json`, "
        "`procedures_by_airport/*.geojson`.",
        "",
        "## 1. Bảng tổng hợp theo sân bay",
        "",
        "| ICAO | PTB AIP | khớp tên | khớp qua alias | không khớp | PTB hiển thị không có trong AIP "
        "| điểm có tọa độ | ≤30 m | 30–185 m | >185 m | không tìm thấy "
        "| fix thiếu tọa độ (có/không có trong geojson) | nghi vấn độ cao |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    T = [0] * 11
    for icao, a in A.items():
        k, al, kk, hk = tong_ten(a)
        td, fx = a["toa_do"], a["fix_thieu_toa_do"]
        nv = len(a["nghi_van_do_cao"])
        nvm = sum(1 for x in a["nghi_van_do_cao"] if x["muc"] == "manh")
        L.append(
            f"| {icao} | {a['aip_ptb']} | {k} | {al} | {kk} | {hk} | {td['tong']} | {td['le30']} "
            f"| {td['tu30den185']} | {td['tren185']} | {td['khong_thay']} "
            f"| {len(fx['co_trong_geojson'])}/{len(fx['khong_co'])} | {nv} (mạnh {nvm}) |"
        )
        for i, v in enumerate(
            (
                a["aip_ptb"],
                k,
                al,
                kk,
                hk,
                td["tong"],
                td["le30"],
                td["tu30den185"],
                td["tren185"],
                td["khong_thay"],
                nv,
            )
        ):
            T[i] += v
    L.append(
        f"| **Tổng** | {T[0]} | {T[1]} | {T[2]} | {T[3]} | {T[4]} | {T[5]} | {T[6]} | {T[7]} "
        f"| {T[8]} | {T[9]} | | {T[10]} |"
    )
    L += [
        "",
        "Ghi chú: 'nghi vấn độ cao' chỉ báo cáo, không phải lỗi; 'mạnh' = mâu thuẫn cứng "
        "(trần sau thấp hơn sàn trước với SID, hoặc ngược lại với STAR/IAP).",
        "",
        "## 2. Quy tắc alias đã áp dụng",
        "",
    ]
    L += [f"- {r}" for r in QUY_TAC]
    L += [
        "",
        f"Tổng số PTB AIP có alias: {sum(len(v) for v in kq['alias'].values())} "
        "(ghi tại `FTS Server/data/ptb/alias_ten_ptb.json`).",
        "",
        "## 3. Tên không khớp theo sân bay",
        "",
    ]
    for icao, a in A.items():
        for kind in KINDS:
            t = a["ten"][kind]
            if t["khong_khop"] or t["hien_thi_khong_co_trong_aip"]:
                L.append(f"### {icao} {kind}")
                if t["khong_khop"]:
                    L.append(
                        f"- AIP không có bản hiển thị ({len(t['khong_khop'])}): "
                        + ", ".join(t["khong_khop"])
                    )
                if t["hien_thi_khong_co_trong_aip"]:
                    L.append(
                        f"- Hiển thị không có trong AIP ({len(t['hien_thi_khong_co_trong_aip'])}): "
                        + ", ".join(t["hien_thi_khong_co_trong_aip"])
                    )
                L.append("")
    L += ["## 4. Waypoint lệch tọa độ trên 185 m (0,1 NM)", ""]
    for icao, a in A.items():
        ds = a["toa_do"]["ds_tren185"]
        if ds:
            L += [
                f"### {icao} ({len(ds)})",
                "",
                "| fix | AIP (lat, lon) | hiển thị (lat, lon) | lệch (m) |",
                "|---|---|---|--:|",
            ]
            for x in ds:
                L.append(
                    f"| {x['fix']} | {x['aip'][0]:.6f}, {x['aip'][1]:.6f} "
                    f"| {x['hien_thi'][0]:.6f}, {x['hien_thi'][1]:.6f} | {x['m']:.0f} |"
                )
            L.append("")
    L += ["## 5. Fix không có tọa độ AIP", ""]
    for icao, a in A.items():
        fx = a["fix_thieu_toa_do"]
        if fx["co_trong_geojson"] or fx["khong_co"]:
            L.append(
                f"- {icao}: có trong geojson ({len(fx['co_trong_geojson'])}): "
                f"{', '.join(fx['co_trong_geojson']) or '-'}; không có ({len(fx['khong_co'])}): "
                f"{', '.join(fx['khong_co']) or '-'}"
            )
    L += ["", "## 6. Nghi vấn logic độ cao", ""]
    for icao, a in A.items():
        manh = [x for x in a["nghi_van_do_cao"] if x["muc"] == "manh"]
        nhe = len(a["nghi_van_do_cao"]) - len(manh)
        if not a["nghi_van_do_cao"]:
            continue
        L.append(f"### {icao}: {len(manh)} mạnh, {nhe} nhẹ (nhẹ chỉ có trong JSON)")
        for x in manh:
            L.append(
                f"- {x['id']}: {x['truoc']['fix']} seq {x['truoc']['seq']} `{x['truoc']['raw']}` "
                f"→ {x['sau']['fix']} seq {x['sau']['seq']} `{x['sau']['raw']}`"
                f" (đoạn {x['truoc']['doan']} → {x['sau']['doan']})"
            )
        L.append("")
    rong = []
    for icao, a in A.items():
        co = sum(a["ten"][k]["khop"] + a["ten"][k]["alias"] for k in KINDS)
        hien = sum(a["ten"][k]["so_hien_thi"] for k in KINDS)
        if a["aip_ptb"] and hien and co == 0:
            rong.append(icao)
    thap = [
        i
        for i, a in A.items()
        if a["aip_ptb"]
        and sum(a["ten"][k]["khop"] + a["ten"][k]["alias"] for k in KINDS)
        < a["aip_ptb"] / 2
    ]
    khong_diem = [i for i, a in A.items() if a["so_diem_geojson"] == 0]
    khong_toa_do = [i for i, a in A.items() if a["toa_do"]["tong"] == 0]
    thieu_nhieu = [
        i
        for i, a in A.items()
        if a["toa_do"]["tong"] and a["toa_do"]["khong_thay"] > a["toa_do"]["tong"] / 2
    ]
    L += [
        "## 7. Kết luận",
        "",
        f"- Sân bay có hình học hiển thị thuộc AIRAC cũ (tập tên rời hẳn AIP, 0 khớp sau alias): "
        f"{', '.join(rong) or 'không có'}. Phase 5 phải quyết định: dựng lại hình học từ AIP "
        "hay giữ hiển thị cũ kèm cảnh báo.",
        f"- Sân bay có dưới một nửa PTB AIP khớp được với hiển thị (sau alias): "
        f"{', '.join(thap) or 'không có'} (tên cũ hơn AIRAC, ví dụ VVTS 'AC 7A' khác 'AC 1P').",
        f"- Sân bay mà geojson không có Point nào đặt tên được (không so được tọa độ): "
        f"{', '.join(khong_diem) or 'không có'}.",
        f"- Sân bay không có tọa độ waypoint AIP nào: {', '.join(khong_toa_do) or 'không có'}.",
        f"- Sân bay mà hơn nửa waypoint AIP không có điểm cùng tên trong geojson: "
        f"{', '.join(thieu_nhieu) or 'không có'}.",
        "- Fix chặng không có tọa độ AIP nhưng có điểm trong geojson có thể lấy tọa độ từ geojson ở "
        "Phase 5, bắt buộc gắn `can_xac_nhan` (mục 5).",
        "- Điểm lệch trên 185 m (mục 4) cần xem từng điểm: khác AIRAC hoặc nhầm trùng tên.",
        "",
    ]
    return "\n".join(L)


def main(argv: list[str]) -> int:
    ds = argv or sorted(p.stem for p in CANON.glob("*.json"))
    kq = chay(ds)
    OUT_JSON.write_text(
        json.dumps(kq, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    if not argv:
        viet_alias(kq)
        OUT_MD.write_text(md_bao_cao(kq) + "\n", encoding="utf-8")
    for icao, a in kq["airports"].items():
        k, al, kk, hk = tong_ten(a)
        td = a["toa_do"]
        print(
            f"{icao} aip={a['aip_ptb']} khop={k} alias={al} khong={kk} hienthi_thua={hk} "
            f"wp={td['tong']} <=30={td['le30']} 30-185={td['tu30den185']} >185={td['tren185']} "
            f"khong_thay={td['khong_thay']} nv={len(a['nghi_van_do_cao'])}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
