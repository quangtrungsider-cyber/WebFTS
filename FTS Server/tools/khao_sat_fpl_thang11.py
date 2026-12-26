"""Khao sat 3 nguon du lieu bay thang 11 — CHI DOC, khong sua tep goc.

NGUON:
  1. Cat/ha canh : FPL/THANG 11/Cat ha THANG 11/  (30 tep)
  2. Qua canh MB : FPL/THANG 11/QC MB thang 11.2025.xlsx
  3. Qua canh MN : FPL/THANG 11/QC MN Thang 11.2025.xls

DINH DANG DA KIEM (magic bytes, khong tin duoi tep):
  - 28/30 tep trong "Cat ha" la BIFF .xls THAT (OLE2, d0cf11e0) -> doc bang xlrd
  - 2 tep la .xlsx THAT (ZIP, PK)                               -> doc bang openpyxl
  - QC MB .xlsx la ZIP THAT                                     -> openpyxl
  - QC MN .xls  la OLE2 THAT                                    -> xlrd

NGUYEN TAC: KHONG PHAN DOAN. Chi bao cao dung nhung gi co trong du lieu.
Khong tu suy dien y nghia cot, mui gio hay ngay bay neu tep khong ghi ro.

Chay: .venv/Scripts/python.exe "FTS Server/tools/khao_sat_fpl_thang11.py"
"""
from __future__ import annotations

import collections
import datetime as dt
import re
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
GOC = (r"D:\OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH"
       r"\Coding\Code gốc\Dự án FTS\FPL\THANG 11")
THU_MUC_CH = os.path.join(GOC, "Cat ha THANG 11")
QC_MB = os.path.join(GOC, "QC MB thang 11.2025.xlsx")
QC_MN = os.path.join(GOC, "QC MN Thang 11.2025.xls")
RA = os.path.join(REPO, "docs", "FPL_THANG11_DATA_AUDIT.md")

# Truong FTS can — de doi chieu xem nguon co du khong.
CAN_CO = {
    "Ngay bay": ("date", "ngay", "day", "service_date"),
    "Callsign": ("callsign", "acid", "flight", "so hieu", "chuyen bay"),
    "Reg/ICAO24": ("reg", "regis", "icao24", "mode_s", "mode s"),
    "Loai tau bay/WTC": ("type", "craft", "aircraft", "wtc", "loai"),
    "ADEP": ("adep", "dep", "from", "di", "khoi hanh"),
    "ADES": ("ades", "des", "dest", "to", "den"),
    "Duong bay/Route": ("route", "duong bay", "via", "fir"),
    "EOBT/ATOT/ALDT": ("eobt", "atot", "aldt", "etd", "eta", "atd", "ata",
                        "eto", "ato", "gio"),
    "Muc bay RFL/AFL": ("rfl", "afl", "level", "fl", "muc bay"),
    "San bay/Dai KS": ("airport", "san bay", "dai", "icao", "tower"),
}


def magic(p):
    with open(p, "rb") as f:
        return f.read(8).hex()


def doc_bang(p):
    """Tra [(ten_sheet, [hang...])] — tu chon thu vien theo MAGIC BYTES."""
    m = magic(p)
    if m.startswith("d0cf11e0"):
        import xlrd
        wb = xlrd.open_workbook(p)
        return [(s.name, [[s.cell_value(r, c) for c in range(s.ncols)]
                          for r in range(s.nrows)]) for s in wb.sheets()], "xlrd"
    if m.startswith("504b"):
        import openpyxl
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        ra = []
        for s in wb.worksheets:
            ra.append((s.title, [list(r) for r in s.iter_rows(values_only=True)]))
        wb.close()
        return ra, "openpyxl"
    # Nhan dang HTML theo NOI DUNG: co tep bat dau '<table', co tep bat dau
    # BOM + '<html' (efbbbf3c68746d6c). Kiem moi byte dau thi sot bien the BOM.
    with open(p, "rb") as f:
        dau = f.read(512).lstrip(b"\xef\xbb\xbf").lstrip().lower()
    if dau.startswith(b"<table") or dau.startswith(b"<html"):
        return doc_html(p), "regex-html"
    raise RuntimeError(f"dinh dang la: magic={m}")


_TR = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
_TD = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.S | re.I)
_THE = re.compile(r"<[^>]+>")


def doc_html(p):
    """12/30 tep trong "Cat ha" co duoi .xls nhung THUC CHAT la HTML.

    Hai bien the, deu phai nhan dang bang NOI DUNG chu khong bang duoi tep:
      - magic 3c7461626c65 = '<table '            (vi du 03112026.xls)
      - magic efbbbf3c68746d6c = BOM + '<html'    (vi du 21112026.xls)

    Dung BIEU THUC CHINH QUY chu khong dung `html.parser`: da thu
    `HTMLParser` va no DUNG NGAY SAU HANG TIEU DE — tra ve 1 hang trong khi
    tep co 1.606 the </tr> va 28.890 the </td>. Markup do may sinh ra nen
    khong can bo phan tich day du; regex lay dung va khong nghen.
    """
    raw = open(p, "rb").read()
    for enc in ("utf-8-sig", "utf-8", "utf-16", "cp1258", "latin-1"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        txt = raw.decode("latin-1", errors="replace")
    bang = []
    for tr in _TR.findall(txt):
        o = [" ".join(_THE.sub(" ", c).split()) for c in _TD.findall(tr)]
        if any(o):
            bang.append(o)
    return [("table_html", bang)]


def kieu(v):
    if v is None or v == "":
        return "rong"
    if isinstance(v, (dt.datetime, dt.date)):
        return "datetime"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "so"
    return "chuoi"


def tom_tat_sheet(ten, hang):
    """Tra dict mo ta: so hang/cot, tieu de, ty le rong, mau."""
    if not hang:
        return {"so_hang": 0, "so_cot": 0}
    # Tim hang tieu de: hang dau co >= 3 o khong rong
    i_td = next((i for i, h in enumerate(hang[:10])
                 if sum(1 for x in h if x not in (None, "")) >= 3), 0)
    td = [str(x).strip() if x is not None else "" for x in hang[i_td]]
    than = hang[i_td + 1:]
    n_cot = len(td)
    rong = []
    kieu_cot = []
    for c in range(n_cot):
        vals = [r[c] if c < len(r) else None for r in than]
        n_rong = sum(1 for v in vals if v in (None, ""))
        rong.append(round(n_rong / len(vals) * 100, 1) if vals else 100.0)
        kc = collections.Counter(kieu(v) for v in vals if v not in (None, ""))
        kieu_cot.append(kc.most_common(1)[0][0] if kc else "rong")
    return {
        "so_hang": len(hang), "so_hang_du_lieu": len(than), "so_cot": n_cot,
        "dong_tieu_de": i_td,
        "tieu_de": td,
        "kieu_cot": kieu_cot,
        "ty_le_rong_%": rong,
        "mau": [[("" if v is None else str(v))[:22] for v in r[:n_cot]]
                for r in than[:4]],
    }


def doi_chieu_truong(tieu_de):
    """Truong FTS nao CO trong tieu de nay — khop khong phan biet hoa thuong."""
    low = " | ".join(t.lower() for t in tieu_de)
    return {k: any(x in low for x in v) for k, v in CAN_CO.items()}


def main():
    bao = []            # dong markdown
    tom = []            # in ra man hinh
    tep_ch = sorted(os.listdir(THU_MUC_CH))

    bao.append("# Kiem ke du lieu bay thang 11 — bao cao khao sat\n")
    bao.append(f"Sinh tu doc (CHI DOC) bang `khao_sat_fpl_thang11.py`.\n")
    bao.append("## 1. Danh muc tep & sheet\n")
    bao.append("### 1.1 Thu muc `Cat ha THANG 11`\n")
    bao.append("| Tep | Dinh dang THAT | Sheet | Hang | Cot |")
    bao.append("|---|---|---|---|---|")

    ds_ch = []
    for ten in tep_ch:
        p = os.path.join(THU_MUC_CH, ten)
        if not os.path.isfile(p):
            continue
        try:
            sheets, lib = doc_bang(p)
        except Exception as e:
            bao.append(f"| {ten} | LOI: {type(e).__name__} | — | — | — |")
            continue
        for sn, hang in sheets:
            t = tom_tat_sheet(sn, hang)
            ds_ch.append((ten, sn, t))
            bao.append(f"| {ten} | {lib} | {sn} | {t['so_hang']} | {t['so_cot']} |")

    bao.append("\n### 1.2 Hai tep qua canh\n")
    bao.append("| Tep | Dinh dang THAT | Sheet | Hang | Cot |")
    bao.append("|---|---|---|---|---|")
    qc = {}
    for nhan, p in (("QC MB", QC_MB), ("QC MN", QC_MN)):
        try:
            sheets, lib = doc_bang(p)
        except Exception as e:
            bao.append(f"| {os.path.basename(p)} | LOI: {e} | — | — | — |")
            continue
        for sn, hang in sheets:
            t = tom_tat_sheet(sn, hang)
            qc[(nhan, sn)] = t
            bao.append(f"| {os.path.basename(p)} | {lib} | {sn} | "
                       f"{t['so_hang']} | {t['so_cot']} |")

    # ---- Muc 2: schema + mau ----
    bao.append("\n## 2. Cau truc bang & mau du lieu thuc\n")
    nhom = [("Cat/ha canh (tep dau tien doc duoc)",
             ds_ch[0] if ds_ch else None)]
    for (nhan, sn), t in qc.items():
        nhom.append((f"Qua canh {nhan} — sheet `{sn}`", (None, sn, t)))
    for ten_nhom, x in nhom:
        if not x:
            continue
        _, sn, t = x
        bao.append(f"\n### {ten_nhom}\n")
        bao.append(f"Dong tieu de: hang thu {t['dong_tieu_de']} · "
                   f"{t['so_hang_du_lieu']} hang du lieu · {t['so_cot']} cot\n")
        bao.append("| # | Ten cot | Kieu | Rong % |")
        bao.append("|---|---|---|---|")
        for i, (c, k, r) in enumerate(zip(t["tieu_de"], t["kieu_cot"],
                                          t["ty_le_rong_%"])):
            bao.append(f"| {i} | {c or '(khong ten)'} | {k} | {r} |")
        bao.append("\n**Mau du lieu thuc:**\n")
        bao.append("```")
        for r in t["mau"]:
            bao.append(" | ".join(r))
        bao.append("```\n")
        co = doi_chieu_truong(t["tieu_de"])
        bao.append("**Doi chieu truong FTS can:**\n")
        bao.append("| Truong | Co trong nguon? |")
        bao.append("|---|---|")
        for k, v in co.items():
            bao.append(f"| {k} | {'CO' if v else 'KHONG THAY'} |")

    # ---- Muc 3: pham vi thoi gian ----
    bao.append("\n## 3. Pham vi thoi gian & thong ke\n")
    bao.append("### Lech nam giua ten tep va noi dung\n")
    bao.append("| Nguon | Nam theo TEN TEP |")
    bao.append("|---|---|")
    nam_ch = sorted({t[4:8] for t in tep_ch if len(t) >= 8 and t[:8].isdigit()})
    bao.append(f"| Cat/ha canh | {', '.join(nam_ch) or 'khong doc duoc tu ten'} |")
    bao.append("| QC MB | 2025 |")
    bao.append("| QC MN | 2025 |")
    bao.append("| (ADS-B da phan tich truoc do) | 2026-06-05 |")

    os.makedirs(os.path.dirname(RA), exist_ok=True)
    open(RA, "w", encoding="utf-8").write("\n".join(bao) + "\n")

    print(f"Tep cat/ha: {len(tep_ch)} | doc duoc {len(ds_ch)} sheet")
    for ten, sn, t in ds_ch[:3]:
        print(f"   {ten} / {sn}: {t['so_hang']} hang x {t['so_cot']} cot")
    print(f"\nQua canh: {len(qc)} sheet")
    for (nhan, sn), t in qc.items():
        print(f"   {nhan} / {sn}: {t['so_hang']} hang x {t['so_cot']} cot")
    print(f"\nNam theo ten tep cat/ha: {nam_ch}")
    print(f"Da ghi {RA}")


if __name__ == "__main__":
    main()
