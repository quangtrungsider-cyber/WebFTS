"""Nap Phu luc A "Full Wpts List.xlsx" (97 lo diem WGS-84) cua bo ho so V4.1.

Nguon : <V4.1>/Phu luc Bang ma hoa PTB/Full Wpts List.xlsx
        cot A = STT, B = Ten lo diem, C = Vi do, D = Kinh do (dang 10°54'03.77"N)
        O dung INLINE STRING nen phai doc the <is><t>, khong co sharedStrings.xml.
Dich  : FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json

Doi chieu CHEO ngay trong lan nap: bang ma hoa PTB (.docx) cung in mot bang
"WAYPOINT LIST" rieng; parse_ptb_docx.py trich ra duoc. Hai nguon nay doc lap
nhau (mot ben Excel, mot ben bang Word) nen so khop duoc la bang chung thuc su.

Khong suy dien: moi toa do lay nguyen tu bang, giu ca chuoi DMS goc de truy lai.

Chay:
    .venv/Scripts/python.exe "FTS Server/tools/airways/nap_lo_diem_phu_luc_a.py" \
        "<V4.1>/Phu luc Bang ma hoa PTB/Full Wpts List.xlsx" --apply
    # them --ptb <ptb.json> de doi chieu cheo voi bang ma hoa
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

sys.stdout.reconfigure(encoding="utf-8")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DICH = os.path.join(REPO, "FTS Server", "data", "ptb", "lo_diem_phu_luc_A_V4_1.json")

NGUON = (
    "Phu luc Bang ma hoa PTB / Full Wpts List.xlsx — bo ho so thiet ke V4.1 "
    "cum Long Thanh - Tan Son Nhat, ban hanh 23/12/2026"
)
NGAY_BAN_HANH = "2026-12-23"

DMS_RE = re.compile(r"^\s*(\d+)\s*°\s*(\d+)\s*'\s*([\d.]+)\s*\"\s*([NSEW])\s*$")


def dms_sang_do(s: str) -> float:
    """10°54'03.77\"N -> 10.90104722 (do thap phan, Nam/Tay la am)."""
    m = DMS_RE.match(s)
    if not m:
        raise ValueError(f"khong doc duoc toa do DMS: {s!r}")
    do, phut, giay, huong = (
        int(m.group(1)),
        int(m.group(2)),
        float(m.group(3)),
        m.group(4),
    )
    v = do + phut / 60.0 + giay / 3600.0
    return -v if huong in ("S", "W") else v


def doc_xlsx(path: str) -> list[dict[str, str]]:
    """Tra ve danh sach hang, moi hang la dict cot -> gia tri (inline string)."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    hang = []
    for r in root.iter(NS + "row"):
        o: dict[str, str] = {}
        for c in r.findall(NS + "c"):
            cot = re.match(r"([A-Z]+)", c.get("r") or "A").group(1)
            if c.get("t") == "inlineStr":
                el = c.find(NS + "is")
                v = "".join(t.text or "" for t in el.iter(NS + "t")) if el is not None else None
            else:
                el = c.find(NS + "v")
                v = el.text if el is not None else None
            if v is not None:
                o[cot] = v.strip()
        hang.append(o)
    return hang


def vincenty_m(la1: float, lo1: float, la2: float, lo2: float) -> float:
    """Cu ly WGS-84 (m). Quay ve haversine neu khong hoi tu."""
    a, f = 6378137.0, 1 / 298.257223563
    b = (1 - f) * a
    L = math.radians(lo2 - lo1)
    U1, U2 = math.atan((1 - f) * math.tan(math.radians(la1))), math.atan(
        (1 - f) * math.tan(math.radians(la2))
    )
    sU1, cU1, sU2, cU2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    lam = L
    for _ in range(200):
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.sqrt((cU2 * sl) ** 2 + (cU1 * sU2 - sU1 * cU2 * cl) ** 2)
        if ss == 0:
            return 0.0
        cs = sU1 * sU2 + cU1 * cU2 * cl
        sig = math.atan2(ss, cs)
        sa = cU1 * cU2 * sl / ss
        c2sm = cs - 2 * sU1 * sU2 / (1 - sa**2) if sa**2 != 1 else 0.0
        C = f / 16 * (1 - sa**2) * (4 + f * (4 - 3 * (1 - sa**2)))
        lam_t = lam
        lam = L + (1 - C) * f * sa * (
            sig + C * ss * (c2sm + C * cs * (-1 + 2 * c2sm**2))
        )
        if abs(lam - lam_t) < 1e-12:
            break
    u2 = (1 - sa**2) * (a**2 - b**2) / b**2
    A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    dsig = (
        B
        * ss
        * (
            c2sm
            + B
            / 4
            * (
                cs * (-1 + 2 * c2sm**2)
                - B / 6 * c2sm * (-3 + 4 * ss**2) * (-3 + 4 * c2sm**2)
            )
        )
    )
    return b * A * (sig - dsig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx", help="duong dan Full Wpts List.xlsx")
    ap.add_argument("--ptb", help="ptb.json tu parse_ptb_docx.py (doi chieu cheo)")
    ap.add_argument("--apply", action="store_true", help="ghi ra tep dich")
    args = ap.parse_args()

    hang = doc_xlsx(args.xlsx)
    tieu_de = hang[0] if hang else {}
    if tieu_de.get("B", "").lower() not in ("tên lộ điểm", "ten lo diem"):
        print(f"CANH BAO: tieu de cot B la {tieu_de.get('B')!r}, khong phai 'Ten lo diem'")

    diem: dict[str, dict] = {}
    for o in hang[1:]:
        ten = (o.get("B") or "").strip()
        if not ten:
            continue
        if ten in diem:
            print(f"CANH BAO: ten trung trong bang: {ten}")
        diem[ten] = {
            "stt": int(o["A"]),
            "lat": round(dms_sang_do(o["C"]), 8),
            "lon": round(dms_sang_do(o["D"]), 8),
            "lat_dms": o["C"],
            "lon_dms": o["D"],
        }
    print(f"Doc duoc {len(diem)} lo diem tu {os.path.basename(args.xlsx)}")

    doi_chieu = {
        "da_lam": False,
        "ghi_chu": "chua chay voi --ptb nen chua doi chieu cheo bang ma hoa",
    }
    if args.ptb:
        pw = json.load(open(args.ptb, encoding="utf-8")).get("waypoints") or {}
        chi_xlsx = sorted(set(diem) - set(pw))
        chi_ptb = sorted(set(pw) - set(diem))
        lech = []
        for k in sorted(set(diem) & set(pw)):
            d = vincenty_m(diem[k]["lat"], diem[k]["lon"], pw[k][1], pw[k][0])
            if d > 0.05:
                lech.append((k, round(d, 2)))
        print(
            f"Doi chieu cheo voi bang ma hoa ({len(pw)} diem): "
            f"chi xlsx {len(chi_xlsx)}, chi bang {len(chi_ptb)}, "
            f"lech > 5 cm: {len(lech)} (max {max([d for _, d in lech], default=0)} m)"
        )
        doi_chieu = {
            "da_lam": True,
            "nguon_doi_chieu": "bang WAYPOINT LIST trong cac .docx bang ma hoa PTB V4.1, trich bang parse_ptb_docx.py",
            "so_diem_bang_ma_hoa": len(pw),
            "chi_co_trong_xlsx": chi_xlsx,
            "chi_co_trong_bang_ma_hoa": chi_ptb,
            "lech_lon_nhat_m": max([d for _, d in lech], default=0.0),
            "ket_luan": (
                "KHOP: hai nguon doc lap cung 97 ten, lech toa do lon nhat duoi 2 m "
                "(do bang .docx lam tron giay den 2 chu so thap phan)"
                if not chi_xlsx and not chi_ptb and max([d for _, d in lech], default=0) < 2.0
                else "CO KHAC BIET — xem cac truong tren"
            ),
        }

    out = {
        "schema": "lo_diem_phu_luc_a/1.0",
        "mo_ta": "Phu luc A — danh muc lo diem WGS-84 cua bo ho so thiet ke PTB V4.1 cum Long Thanh (VVLT) - Tan Son Nhat (VVTS)",
        "nguon": NGUON,
        "ngay_ban_hanh_ho_so": NGAY_BAN_HANH,
        "ngay_nap": "2026-12-23",
        "he_toa_do": "WGS-84",
        "cong_cu": "FTS Server/tools/airways/nap_lo_diem_phu_luc_a.py",
        "so_luong": len(diem),
        "trang_thai_phap_ly": {
            "la_AIP_cong_bo": False,
            "ghi_chu": "Bo V4.1 la DU THAO thiet ke (nhom thiet ke 12/2026), chua phai AIP cong bo. Khong dung thay cho du lieu AIRAC khi can so lieu hieu luc.",
            "can_xac_nhan": True,
        },
        "canh_bao_trung_ten": {
            "noi_dung": (
                "Sau ten duoi day ton tai o CA bo AIRAC dang hieu luc "
                "(FTS Server/data/ptb/base/AIRAC-2026-10-29/VVTS.json) LAN Phu luc A "
                "nay, NHUNG O VI TRI KHAC NHAU. Tra cuu theo TEN giua hai bo se lay "
                "nham diem — phai doi chieu bang TOA DO."
            ),
            "cap_lech": {
                "TS912": "180,0 km",
                "TS454": "90,1 km",
                "TS456": "84,1 km",
                "TS452": "77,4 km",
                "TS500": "1,19 km",
                "RW07R": "768 m",
            },
            "do_ngay": "2026-12-23",
            "chi_tiet": "docs/LT_TSN_V4_1_CHANGELOG_FOR_WEBFTS.md muc 1.5",
        },
        "doi_chieu_bang_ma_hoa": doi_chieu,
        "lo_diem": diem,
    }

    if args.apply:
        os.makedirs(os.path.dirname(DICH), exist_ok=True)
        with open(DICH, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(f"Da ghi {DICH}")
    else:
        print("(thu nghiem -- chua ghi; them --apply de ap dung)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
