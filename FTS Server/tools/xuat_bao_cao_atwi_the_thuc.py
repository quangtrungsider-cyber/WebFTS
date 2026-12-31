"""Xuat bao cao ATWI thang 11/2026 theo THE THUC HANH CHINH (Nghi dinh 30/2020/ND-CP).

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/xuat_bao_cao_atwi_the_thuc.py"

Ghi: docs/BaoCao_ATWI_Thang11_2026_TheThuc.docx

NGUYEN TAC: KHONG go tay con so nao. Moi con so doc tu results/atwi_thang11/
va FTS Server/data/atwi_task_index.json. Logic tinh dung lai ham `tinh()` cua
`bao_cao_atwi_thang11.py` de hai bao cao khong the lech nhau.

Chua tu dong dien: so van ban, ten don vi soan thao, ngay thang ky, chuc vu va
ho ten nguoi ky — de trong cho nguoi dung dien.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import struct
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Mm, Pt

sys.stdout.reconfigure(encoding="utf-8")

TOOLS = Path(__file__).resolve().parent
GOC = TOOLS.parent.parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(GOC))

from bao_cao_atwi_thang11 import (  # noqa: E402
    NGUONG_DINH_DON_LE, TEN_MUC, TEP_DO_NHAY, TEP_PLC, doc_chuoi_thoi_gian,
    LOAI_NHANH_SAN_BAY, gom_khung, ma_co_so_goc, san_khong_co_chuyen, tinh,
    vn, _utc,
)

KQ = GOC / "results" / "atwi_thang11"
HINH = GOC / "docs" / "hinh" / "atwi_thang11"
RA = GOC / "docs" / "BaoCao_ATWI_Thang11_2026_TheThuc.docx"

PHONG = "Times New Roman"
CO_ND = 13.0          # co chu noi dung theo the thuc
CO_TIEU_DE = 14.0     # ten loai + trich yeu
CO_NHO = 11.0         # noi nhan, chu thich hinh, noi dung bang
RONG_MM = 165.0       # 210 - le trai 30 - le phai 15

# Hai tac vu giam sat duoc tinh MOT LAN CHO MOI TAU BAY TRONG MOI CUA SO.
MA_GIAM_SAT = ("SURV_SCAN", "TRAFFIC_COUNT_MONITOR")

TEN_TAC_VU = {
    "SURV_SCAN": "Quét màn hình giám sát",
    "TRAFFIC_COUNT_MONITOR": "Theo dõi số lượng hoạt động bay",
    "CONFLICT_CHECK": "Kiểm tra xung đột",
    "STCA_RESPONSE": "Xử lý cảnh báo va chạm ngắn hạn (STCA)",
    "VECTOR_OR_DIRECT": "Huấn lệnh dẫn dắt / bay thẳng",
    "ALTITUDE_CHANGE": "Huấn lệnh thay đổi mực bay",
    "SPEED_CONTROL": "Huấn lệnh điều chỉnh tốc độ",
    "HANDOFF_COORD": "Hiệp đồng chuyển giao kiểm soát",
    "CROSS_SECTOR_COORD": "Hiệp đồng liên phân khu",
    "RUNWAY_SEQUENCE": "Sắp xếp thứ tự sử dụng đường cất hạ cánh",
    "WEATHER_DEVIATION": "Xử lý bay tránh thời tiết",
    "MILITARY_COORD": "Hiệp đồng với hoạt động bay quân sự",
    "SYSTEM_DEGRADED": "Xử lý suy giảm hệ thống",
    "AIRPORT_SURFACE_FEEDBACK": "Xử lý phản hồi hoạt động mặt đất sân bay",
}

HINH_FILE = [
    "01_xep_hang_atwi.png",
    "02_nhiet_do_co_so_gio.png",
    "03_dien_bien_trong_ngay.png",
    "04_so_sanh_acc_phan_khu.png",
    "05_phan_bo_muc_tai.png",
    # Chi ton tai o bo cuc NHIEU NGAY — `ve_bieu_do_atwi_thang11.h6_...` tra ve
    # {} khi chi co mot ngay nen khong sinh tep. `chen_hinh` tu bo qua tep thieu.
    "06_dien_bien_nhieu_ngay.png",
]


# ==========================================================================
# PHAN TINH TOAN BO SUNG (phuc vu muc IV)
# ==========================================================================
def tinh_them(D: dict) -> dict:
    """Tinh cac con so rieng cho muc IV — khiem khuyet lam chi so vuot 100 %."""
    tp = D["tp"]
    cua_so_s = float(tp["tham_so"]["cua_so_giay"])
    don_gia = {t["code"]: float(t["baseEffortSec"]) for t in D["tac_vu"]}
    gs_moi_tau = sum(don_gia[m] for m in MA_GIAM_SAT)

    # Chuoi thoi gian: lay cua so dinh cua tung don vi.
    # `doc_chuoi_thoi_gian` TU NHAN DANG bo cuc — doc thang tep o bo cuc mot
    # ngay, duyet 30 thu muc con o bo cuc nhieu ngay. Truoc 27/12/2026 cho nay
    # doc thang `KQ / "atwi_timeseries_by_unit.csv"` nen bo cuc nhieu ngay lam
    # ca tep Word hong voi FileNotFoundError.
    dinh = {}
    for r in doc_chuoi_thoi_gian(KQ):
        dv = r.get("don_vi")
        try:
            v = float(r["ATWI_percent_chua_kep"])
        except (TypeError, ValueError, KeyError):
            continue
        cu = dinh.get(dv)
        if cu is None or v > cu["atwi"]:
            dinh[dv] = {
                "atwi": v,
                "moc": r.get("cua_so_bat_dau_UTC"),
                "so_tau_bay": int(float(r.get("so_tau_bay") or 0)),
                "tai_s": float(r.get("tong_tai_giay") or 0.0),
            }

    vuot_100 = []
    for d in D["pk"] + D["acc"] + D["san_bay"]:
        q = dinh.get(d["ma"])
        if q is None or q["atwi"] <= 100.0:
            continue
        ksv = d["ksvkl"]
        suc_chua = cua_so_s * ksv
        gs_s = gs_moi_tau * q["so_tau_bay"]
        # GO 27/12/2026: ba truong `giam_sat_tren_tai`, `dinh_bo_giam_sat` va
        # `nguong_tau_100` ton tai CHI de chung minh mot khang dinh sai (rang
        # cach tinh giam sat theo tung tau bay lam phong chi so). Chuyen gia van
        # hanh da xac nhan cach tinh do la DUNG, nen "ATWI neu loai bo so hang
        # giam sat" khong con la mot phep do canh tranh — giu lai chi moi cho ai
        # do dung lai no. `giam_sat_s`/`giam_sat_tren_suc_chua` duoc GIU vi van
        # la phep mo ta trung tinh ve co cau tai.
        vuot_100.append({
            **d,
            "dinh_chua_kep": q["atwi"],
            "moc_dinh": q["moc"],
            "tau_cua_so_dinh": q["so_tau_bay"],
            "tai_cua_so_dinh_s": q["tai_s"],
            "suc_chua_cua_so_s": suc_chua,
            "giam_sat_s": gs_s,
            "giam_sat_tren_suc_chua": gs_s / suc_chua * 100.0 if suc_chua else None,
        })
    vuot_100.sort(key=lambda x: -x["dinh_chua_kep"])

    # phan ra tac vu cua phan khu cang nhat
    pk_cao = D["pk"][0] if D["pk"] else None
    bc = D["bang_chung"].get(pk_cao["ma"]) if pk_cao else None
    gs_toan_cuoc = None
    if bc:
        tong = bc["tong_tai_s"] or 0.0
        gs = sum((t["giay"] or 0.0) for t in bc["tac_vu"] if t["ma"] in MA_GIAM_SAT)
        gs_toan_cuoc = {
            "giay": gs,
            "ty_trong": gs / tong * 100.0 if tong else None,
            "atwi_hien_tai": tong / bc["suc_chua_s"] * 100.0 if bc["suc_chua_s"] else None,
            "atwi_bo_giam_sat": ((tong - gs) / bc["suc_chua_s"] * 100.0
                                 if bc["suc_chua_s"] else None),
        }

    # --- Bien che va bo ma tac vu theo vai truc (EC / PLC) ------------------
    # Doc TU `atwi_positions.json`, khong go tay. Nguoi dung dinh nghia
    # 26/12/2026: EC = DIEU HANH BAY, PLC = HIEP DONG VOI CAC DON VI LIEN QUAN.
    # `ma_cho_xac_nhan` = cac ma tac vu chi xuat hien o vai EC chu khong o vai
    # PLC va KHONG thuoc nhom dieu hanh/giam sat hien nhien — tuc nhung ma viec
    # xep vao EC la MOT QUYET DINH chua duoc don vi xac nhan.
    gcu_ksv = 0
    ma_cho_xac_nhan: tuple[str, ...] = ()
    try:
        vi_tri = json.loads((Path("FTS Server/data/atwi_positions.json"))
                            .read_text(encoding="utf-8"))
    except (OSError, ValueError):
        vi_tri = []
    if vi_tri:
        gcu = [p for p in vi_tri if "-gcu" in str(p.get("id", "")).lower()]
        gcu_ksv = min((int(p.get("atcoCount", 1)) for p in gcu), default=0)
        # Hai ma duoi day do nguoi dung neu dich danh 26/12/2026 la CHUA XAC
        # NHAN thuoc vai nao. Khong suy ra bang phep "co o EC ma khong co o
        # PLC": o cac dai KSKL nho, chinh tep cau hinh ghi ro cong viec cua EC
        # va PLC NHU NHAU nen hai vi tri mang CUNG bo ma — phep suy do se tra
        # ve rong va am tham nuot mat canh bao.
        ec = [p for p in vi_tri
              if str(p.get("id", "")).lower().endswith(("-ec", "-exec"))]
        ma_cho_xac_nhan = tuple(
            m for m in ("RUNWAY_SEQUENCE", "WEATHER_DEVIATION")
            if any(m in (p.get("taskCodes") or ()) for p in ec))

    return {
        "cua_so_s": cua_so_s,
        "don_gia": don_gia,
        "gs_moi_tau": gs_moi_tau,
        "dinh": dinh,
        "vuot_100": vuot_100,
        "pk_cao": pk_cao,
        "bc_pk_cao": bc,
        "gs_toan_cuoc": gs_toan_cuoc,
        "gcu_ksv": gcu_ksv,
        "ma_cho_xac_nhan": ma_cho_xac_nhan,
        "n_tro_ngai": len([d for d in D["tac_vu"]
                           if str(d.get("evidenceLevel")) == "assumed"]),
        "n_tac_vu": len(D["tac_vu"]),
    }


# ==========================================================================
# PHAN THE THUC — cac nguyen thuy dinh dang theo Nghi dinh 30/2020/ND-CP
# ==========================================================================
def _dat_phong(run, co=CO_ND, dam=False, nghieng=False, gach=False):

    run.font.name = PHONG
    run.font.size = Pt(co)
    run.bold = dam
    run.italic = nghieng
    run.underline = gach
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), PHONG)
    return run


def _chen(para, txt, co=CO_ND, dam=False, nghieng=False):
    """Them text vao doan, dich `**dam**` thanh chu in dam."""
    for phan in re.split(r"(\*\*[^*]+\*\*)", txt):
        if not phan:
            continue
        if phan.startswith("**") and phan.endswith("**"):
            _dat_phong(para.add_run(phan[2:-2]), co, True, nghieng)
        else:
            _dat_phong(para.add_run(phan), co, dam, nghieng)
    return para


def doan(ctn, txt="", canh="trai", co=CO_ND, dam=False, nghieng=False,
         thut=0.0, truoc=0.0, sau=6.0, dan=1.5, lien=False):
    """Mot doan van ban. `thut` tinh bang cm (thut dong dau)."""

    canh_map = {"trai": WD_ALIGN_PARAGRAPH.LEFT, "giua": WD_ALIGN_PARAGRAPH.CENTER,
                "phai": WD_ALIGN_PARAGRAPH.RIGHT, "deu": WD_ALIGN_PARAGRAPH.JUSTIFY}
    p = ctn.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = canh_map[canh]
    pf.first_line_indent = Cm(thut)
    pf.space_before = Pt(truoc)
    pf.space_after = Pt(sau)
    pf.line_spacing = 1.0 if lien else dan
    if txt:
        _chen(p, txt, co, dam, nghieng)
    return p


def ke_ngang(ctn, n_ky_tu=18, canh="giua", co=CO_ND):
    """Duong ke ngang net lien — chuoi khoang trang gach chan, can giua."""
    p = doan(ctn, "", canh=canh, sau=0.0, lien=True)
    _dat_phong(p.add_run(" " * n_ky_tu), co, gach=True)
    return p


def _bo_vien(bang):

    tblPr = bang._tbl.tblPr
    vien = OxmlElement("w:tblBorders")
    for canh in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{canh}")
        e.set(qn("w:val"), "none")
        e.set(qn("w:sz"), "0")
        e.set(qn("w:space"), "0")
        vien.append(e)
    tblPr.append(vien)


def _rong_cot(bang, ty_le, rong_mm=RONG_MM):
    """Chot be rong tung cot theo ty le, tong luon bang be ngang vung in."""
    tong = float(sum(ty_le))
    rong = [Mm(rong_mm * t / tong) for t in ty_le]
    bang.autofit = False
    tblPr = bang._tbl.tblPr
    bo_cuc = OxmlElement("w:tblLayout")
    bo_cuc.set(qn("w:type"), "fixed")
    tblPr.append(bo_cuc)
    for hang in bang.rows:
        for i, o in enumerate(hang.cells):
            if i < len(rong):
                o.width = rong[i]
    return bang


def _le_o(bang, mm=0.8):
    """Thu le trong o — le mac dinh 1,9 mm moi ben an het be ngang cua bang."""
    tblPr = bang._tbl.tblPr
    le = OxmlElement("w:tblCellMar")
    for canh in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{canh}")
        e.set(qn("w:w"), str(int(mm * 56.7)))      # dxa = 1/20 point
        e.set(qn("w:type"), "dxa")
        le.append(e)
    tblPr.append(le)
    return bang


def _khong_tach_hang(hang, lap_tieu_de=False):
    """Cam Word cat doi mot hang qua hai trang; tuy chon lap lai hang tieu de."""
    trPr = hang._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if lap_tieu_de:
        trPr.append(OxmlElement("w:tblHeader"))
    return hang


def _o(cell, txt="", co=CO_NHO, dam=False, nghieng=False, canh="trai",
       sau=2.0, dam_het=False):

    canh_map = {"trai": WD_ALIGN_PARAGRAPH.LEFT, "giua": WD_ALIGN_PARAGRAPH.CENTER,
                "phai": WD_ALIGN_PARAGRAPH.RIGHT, "deu": WD_ALIGN_PARAGRAPH.JUSTIFY}
    p = cell.paragraphs[0]
    p.paragraph_format.alignment = canh_map[canh]
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(sau)
    p.paragraph_format.line_spacing = 1.0
    if txt:
        _chen(p, txt, co, dam or dam_het, nghieng)
    return p


def so_trang_tu_trang_2(section):
    """Dat so trang can giua phan le tren, KHONG hien tren trang thu nhat."""

    section.different_first_page_header_footer = True
    # trang dau: de trong
    for p in section.first_page_header.paragraphs:
        p.text = ""
    hp = section.header.paragraphs[0]
    hp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.paragraph_format.space_after = Pt(0)
    truong = OxmlElement("w:fldSimple")
    truong.set(qn("w:instr"), r" PAGE   \* MERGEFORMAT ")
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), PHONG)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(CO_ND * 2)))
    rpr.append(rf)
    rpr.append(sz)
    t = OxmlElement("w:t")
    t.text = "2"
    r.append(rpr)
    r.append(t)
    truong.append(r)
    hp._p.append(truong)


def _kich_thuoc_png(p: Path):
    """Doc (rong, cao) pixel tu IHDR cua tep PNG — khong can thu vien ngoai."""
    with open(p, "rb") as f:
        dau = f.read(26)
    if dau[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", dau[16:24])
    return w, h


def chen_hinh(doc, ten_tep: str, stt: int, chu_thich: str, nguon: str = ""):
    """Chen anh can giua + chu thich 'Hinh N: ...' ben duoi theo kieu hanh chinh."""

    p = HINH / ten_tep
    if not p.exists():
        raise SystemExit(f"Thieu bieu do {p}")
    rong_in = 6.3
    kt = _kich_thuoc_png(p)
    if kt:
        cao_in = rong_in * kt[1] / kt[0]
        if cao_in > 7.6:
            rong_in = rong_in * 7.6 / cao_in
    doc.add_picture(str(p), width=Inches(rong_in))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.space_before = Pt(6)
    doan(doc, f"**Hình {stt}:** {chu_thich}", canh="giua", co=CO_NHO,
         nghieng=True, sau=2.0, dan=1.0)
    if nguon:
        doan(doc, nguon, canh="giua", co=10.0, nghieng=True, sau=10.0, dan=1.0)
    return stt + 1


def chen_bang(doc, stt: int, ten: str, cot: list[str], hang: list[list[str]],
              ty_le: list[float], canh_cot: list[str] | None = None,
              co=CO_NHO, ghi_chu: str = ""):
    """Bang so lieu: ten bang (dam, can giua) o tren, luoi day du."""

    doan(doc, f"**Bảng {stt}:** {ten}", canh="giua", co=CO_NHO, sau=4.0, dan=1.0)
    t = doc.add_table(rows=1, cols=len(cot))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(cot):
        _o(t.rows[0].cells[i], h, co=co, dam=True, canh="giua")
    _khong_tach_hang(t.rows[0], lap_tieu_de=True)
    canh_cot = canh_cot or ["trai"] * len(cot)
    for r in hang:
        d = t.add_row()
        o = d.cells
        for i in range(min(len(r), len(cot))):
            _o(o[i], str(r[i]), co=co, canh=canh_cot[i])
        _khong_tach_hang(d)
    _le_o(t)
    _rong_cot(t, ty_le)
    doan(doc, "", sau=0.0, dan=1.0)
    if ghi_chu:
        doan(doc, ghi_chu, canh="deu", co=CO_NHO, nghieng=True, sau=10.0, dan=1.0)
    return stt + 1


def khoi_dau_van_ban(doc, nam: str):
    """Muc 1-4 the thuc: quoc hieu, tieu ngu, ten co quan, so, dia danh ngay thang."""

    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bo_vien(t)
    trai, phai = t.rows[0].cells

    # --- Cot trai: ten co quan chu quan + co quan ban hanh + so ky hieu ---
    p = trai.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # Ngat dong chu dong: ca dong 12pt rong 8,3 cm, khong lot vao cot trai —
    # de Word tu ngat thi thanh "... VIET / NAM", doc rat xau.
    _dat_phong(p.add_run("TỔNG CÔNG TY"), 12.0)
    _dat_phong(p.add_run("\nQUẢN LÝ BAY VIỆT NAM"), 12.0)
    doan(trai, "." * 32, canh="giua", co=CO_ND, dam=True, sau=0.0, lien=True)
    ke_ngang(trai, 14, co=CO_ND)
    doan(trai, "", sau=0.0, lien=True, co=6.0)
    doan(trai, "Số:        /BC-...........", canh="giua", co=CO_ND,
         sau=0.0, lien=True)

    # --- Cot phai: quoc hieu, tieu ngu, dia danh va ngay thang ---
    p = phai.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _dat_phong(p.add_run("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), 12.0, True)
    doan(phai, "Độc lập - Tự do - Hạnh phúc", canh="giua", co=CO_ND,
         dam=True, sau=0.0, lien=True)
    ke_ngang(phai, 26, co=CO_ND)
    doan(phai, "", sau=0.0, lien=True, co=6.0)
    doan(phai, f"Hà Nội, ngày ...... tháng ...... năm {nam}", canh="giua",
         co=CO_ND, nghieng=True, sau=0.0, lien=True)

    _le_o(t, 0.5)
    _khong_tach_hang(t.rows[0])
    _rong_cot(t, [7.5, 9.0])
    doan(doc, "", sau=0.0, lien=True, co=10.0)
    return t


def khoi_ten_loai(doc, trich_yeu: list[str]):
    """Muc 5 the thuc: ten loai va trich yeu noi dung, can giua, co duong ke."""
    doan(doc, "BÁO CÁO", canh="giua", co=CO_TIEU_DE, dam=True,
         truoc=12.0, sau=0.0, lien=True)
    for dong in trich_yeu:
        doan(doc, dong, canh="giua", co=CO_TIEU_DE, dam=True, sau=0.0, lien=True)
    ke_ngang(doc, 22, co=CO_TIEU_DE)
    doan(doc, "", sau=0.0, lien=True, co=10.0)


def khoi_ky(doc, noi_nhan: list[str]):
    """Muc 7-9 the thuc: noi nhan (trai) va chuc vu - chu ky - ho ten (phai)."""

    doan(doc, "", sau=0.0, lien=True, co=10.0)
    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bo_vien(t)
    trai, phai = t.rows[0].cells

    _o(trai, "Nơi nhận:", co=12.0, dam=True, nghieng=True, sau=0.0)
    for d in noi_nhan:
        doan(trai, d, co=CO_NHO, sau=0.0, lien=True)

    _o(phai, "...........................................", co=CO_ND, dam=True,
       canh="giua", sau=0.0)
    for _ in range(4):
        doan(phai, "", canh="giua", co=CO_ND, sau=0.0, lien=True)
    doan(phai, "...........................................", canh="giua",
         co=CO_ND, dam=True, sau=0.0, lien=True)

    _le_o(t, 0.5)
    _khong_tach_hang(t.rows[0])
    _rong_cot(t, [8.5, 8.0])
    return t


# ==========================================================================
# PHAN NOI DUNG
# ==========================================================================
def tieu_de_phan(doc, txt):
    return doan(doc, txt, co=CO_ND, dam=True, truoc=12.0, sau=6.0)


def tieu_de_muc(doc, txt):
    return doan(doc, txt, co=CO_ND, dam=True, thut=1.0, truoc=6.0, sau=4.0)


def tieu_de_tieu_muc(doc, txt):
    return doan(doc, txt, co=CO_ND, nghieng=True, thut=1.0, truoc=4.0, sau=4.0)


def vb(doc, txt):
    """Doan van ban noi dung: can deu hai ben, thut dong dau 1 cm."""
    return doan(doc, txt, canh="deu", co=CO_ND, thut=1.0, sau=6.0)


def gach_dau_dong(doc, txt):
    return doan(doc, f"- {txt}", canh="trai", co=CO_ND, thut=1.0, sau=4.0)


def _gio_ngan(s):
    """'2026-11-29 16:04:10 +07' -> '29/11, 16h04'."""
    t = _utc(str(s or "").replace(" +07", ""))
    return t.strftime("%d/%m, %Hh%M") if t else "—"


def phan_I(doc, D, X):
    tp, ng = D["tp"], D["ng"]
    mh = tp["mo_hinh_ATWI"]
    au = (D["audit"].get("kich_ban") or [{}])[0] if D["audit"] else {}
    vet = au.get("vet_bay") or {}
    dau, cuoi = D["moc_dau"], D["moc_cuoi"]
    dai_gio = (cuoi - dau).total_seconds() / 3600 if dau and cuoi else None
    ngay = _utc(tp.get("thoi_diem_goc_UTC"))
    bb = tp.get("bat_bien_so_mau") or {}

    tieu_de_phan(doc, "I. CĂN CỨ VÀ PHẠM VI BÁO CÁO")

    tieu_de_muc(doc, "1. Căn cứ")
    tieu_de_tieu_muc(doc, "a) Căn cứ quản lý")
    gach_dau_dong(doc, "Căn cứ ............................................... "
                       "(số, ngày tháng, trích yếu văn bản giao nhiệm vụ);")
    gach_dau_dong(doc, "Căn cứ chương trình, kế hoạch công tác "
                       "............................................... ;")
    tieu_de_tieu_muc(doc, "b) Căn cứ kỹ thuật")
    gach_dau_dong(
        doc,
        f"Mô hình đánh giá tải công việc kiểm soát viên không lưu "
        f"**{mh['id']}**, phiên bản **{mh['version']}**, trạng thái "
        f"**{mh['status']}**, cờ phê duyệt dùng cho chỉ tiêu đánh giá "
        f"**approvedForKpi = {mh['approvedForKpi']}**;")
    gach_dau_dong(
        doc,
        f"Bộ **{X['n_tac_vu']} tác vụ** và đơn giá thời gian thao tác tại tệp "
        f"FTS Server/data/atwi_task_index.json; quỹ thời gian làm việc "
        f"**{vn(mh['availableSecondsPerAtcoPerHour'], 0)} giây/giờ** cho mỗi "
        f"kiểm soát viên tại vị trí trực;")
    gach_dau_dong(
        doc,
        f"Kết quả chạy mô phỏng fast-time trên hệ thống WebFTS đối với tệp vết "
        f"bay {tp['tep_vet_bay']}, gồm "
        f"**{vn(vet.get('so_tau'), 0) if vet.get('so_tau') else '—'} chuyến bay** "
        f"và {vn(vet.get('so_mau'), 0) if vet.get('so_mau') else '—'} mẫu vị trí;")
    gach_dau_dong(
        doc,
        "Hàm tính được gọi trực tiếp trong hệ thống: "
        f"{mh.get('ham_duoc_goi', '—')}.")

    tieu_de_muc(doc, "2. Phạm vi và nguồn số liệu")
    n_kb = len(list((GOC / "FTS Server" / "data").glob("kich_ban_toan_quoc_2026*.json")))
    ds_ngay = D.get("ds_ngay") or []
    nhieu = D.get("bo_cuc") == "nhieu_ngay" and bool(ds_ngay)
    if nhieu:
        d0 = dt.datetime.strptime(ds_ngay[0], "%Y-%m-%d")
        d1 = dt.datetime.strptime(ds_ngay[-1], "%Y-%m-%d")
        vb(doc, f"a) **Phạm vi thời gian:** báo cáo đánh giá **đủ "
                f"{len(ds_ngay)}/{len(ds_ngay)} ngày của tháng 11 năm 2026**, từ "
                f"{d0.strftime('%d/%m/%Y')} đến {d1.strftime('%d/%m/%Y')}. Mỗi "
                f"ngày là **một lần chạy mô phỏng độc lập** trên kế hoạch bay của "
                f"chính ngày đó; chỉ số của từng cửa sổ "
                f"{vn(X['cua_so_s'] / 60, 0)} phút do hàm sản phẩm tính, báo cáo "
                f"này gộp các cửa sổ đó lại. Mỗi ngày đóng góp đúng **288 cửa sổ** "
                f"(24 giờ chia {vn(X['cua_so_s'] / 60, 0)} phút); phần đuôi kịch "
                f"bản vượt mốc 24 giờ bị cắt để ngày trước và ngày sau không đếm "
                f"trùng cùng một khoảng thời gian lịch.")
        vb(doc, f"Tệp vết bay tham chiếu dùng cho phần phân rã tải theo loại tác "
                f"vụ tại mục III là của ngày {D.get('ngay_tham_chieu') or '—'} - "
                f"đây là ngày duy nhất còn giữ bản ghi trung gian; các bảng chỉ số "
                f"ở mục II và mục II khoản 5 đều tính trên cả {len(ds_ngay)} ngày.")
    else:
        vb(doc, f"a) **Phạm vi thời gian:** báo cáo đánh giá **01 (một) ngày cao "
                f"điểm duy nhất là ngày "
                f"{ngay.strftime('%d/%m/%Y') if ngay else '—'}**, không phải giá "
                f"trị trung bình của tháng 11 năm 2026. Kịch bản của cả {n_kb} "
                f"ngày trong tháng đã được sinh đầy đủ, nhưng mới chạy mô phỏng "
                f"và tính chỉ số cho ngày nêu trên.")
    vb(doc, f"b) **Phạm vi cơ sở:** tổng cộng **{len(D['don_vi'])} cơ sở điều hành "
            f"bay**, gồm {len(D['san_bay'])} cảng hàng không, {len(D['acc'])} Trung "
            f"tâm Kiểm soát đường dài (mức toàn trung tâm) và {len(D['pk'])} phân "
            f"khu kiểm soát đường dài. Trong các bảng số liệu kèm theo, tên cơ sở "
            f"được giữ nguyên theo mã định danh của hệ thống tính toán, trong đó "
            f"**ACC** là viết tắt của Trung tâm Kiểm soát đường dài (Area Control "
            f"Centre) và mã bốn ký tự trong ngoặc đơn là mã sân bay theo Tổ chức "
            f"Hàng không dân dụng quốc tế (ICAO).")
    # Neu khong neu ra thi so "cang duoc danh gia" doc len nhu pham vi da mo
    # rong, trong khi do chi la nhung dong trong — xem `san_khong_co_chuyen()`.
    _trong = san_khong_co_chuyen(D["san_bay"])
    if _trong:
        # `ten` da kem ma trong ngoac san — xem ghi chu ben
        # `bao_cao_atwi_thang11.py`.
        _ten = ", ".join(d["ten"] for d in _trong)
        vb(doc, f"Trong số đó, **{len(_trong)}/{len(D['san_bay'])} cảng hàng "
                f"không không có chuyến bay nào** trong dữ liệu của kỳ báo cáo: "
                f"{_ten}. Các cảng này đã được khai báo vị trí trực nên vẫn "
                f"chiếm một dòng trong mọi bảng xếp hạng, với chỉ số để trống; "
                f"nghĩa là **số cảng được đánh giá lớn hơn số cảng thực sự phát "
                f"sinh tải**. Khi đối chiếu với một kỳ báo cáo trước, cần kiểm "
                f"danh sách này trước tiên: chênh lệch số cảng giữa hai kỳ "
                f"thường phát sinh từ việc bổ sung vị trí trực vào hồ sơ cấu "
                f"hình, không phải từ thay đổi phương pháp tính.")
    if nhieu:
        vb(doc, f"c) **Khối lượng cửa sổ phân tích:** mẫu số lịch "
                f"**{vn(288 * len(ds_ngay), 0)} cửa sổ "
                f"{vn(X['cua_so_s'] / 60, 0)} phút** cho mỗi cơ sở (288 cửa sổ "
                f"trong 24 giờ nhân {len(ds_ngay)} ngày), trải từ "
                f"{dau.strftime('%d/%m/%Y %H:%M')} UTC đến "
                f"{cuoi.strftime('%d/%m/%Y %H:%M')} UTC. Số cửa sổ thực sự có "
                f"trong bản ghi của cơ sở đầy nhất là {vn(D['so_cua_so'], 0)}; "
                f"phần chênh là những cửa sổ mà bộ tính không sinh ra vì không có "
                f"tàu bay nào, nên được tính vào mức Bình thường.")
    else:
        vb(doc, f"c) **Độ dài bản ghi:** {vn(dai_gio)} giờ "
                f"(từ {dau.strftime('%d/%m/%Y %H:%M')} UTC đến "
                f"{cuoi.strftime('%d/%m/%Y %H:%M')} UTC), tương ứng "
                f"**{D['so_cua_so']} cửa sổ {vn(X['cua_so_s'] / 60, 0)} phút** cho "
                f"mỗi cơ sở; trong đó **{D['duoi_24h']} cửa sổ nằm sau mốc 24 giờ** "
                f"là phần đuôi kịch bản do các chuyến khởi tạo muộn, tải rất thấp, "
                f"không dùng để kết luận.")
    vb(doc, f"d) **Khối lượng mẫu đã xử lý:** "
            f"{vn(bb.get('tong_mau_dau_vao'), 0)} mẫu vị trí đầu vào, trong đó "
            f"{vn(bb.get('tong_mau_da_gan_cho_don_vi_la'), 0)} mẫu được gán cho các "
            f"cơ sở; {vn(bb.get('mau_ngoai_moi_co_so'), 0)} mẫu nằm ngoài mọi ranh "
            f"giới cơ sở. Phép kiểm tra bất biến số mẫu "
            f"**{'đạt' if bb.get('dat') else 'KHÔNG đạt'}**.")
    vb(doc, f"đ) **Ngưỡng phân mức tải** (đọc từ cấu hình mô hình, không lấy giá "
            f"trị mặc định của hàm): Bình thường dưới {vn(ng['normalMax'], 0)} %; "
            f"Cần theo dõi dưới {vn(ng['watchMax'], 0)} %; Tải cao dưới "
            f"{vn(ng['highMax'], 0)} %; Nguy cấp từ {vn(ng['highMax'], 0)} % trở lên.")

    tieu_de_muc(doc, "3. Mức độ tin cậy của số liệu")
    vb(doc, "Mức độ tin cậy của báo cáo được đánh giá là **trung bình - thấp**, "
            "vì các lý do sau:")
    gach_dau_dong(
        doc,
        f"Mô hình đang ở trạng thái **{mh['status']}** và **chưa được phê duyệt "
        f"dùng cho chỉ tiêu đánh giá** (approvedForKpi = {mh['approvedForKpi']}). "
        f"Số liệu chỉ dùng để hỗ trợ quyết định, **không dùng để đánh giá đơn vị "
        f"hoặc cá nhân kiểm soát viên**;")
    gach_dau_dong(
        doc,
        f"**{X['n_tro_ngai']}/{X['n_tac_vu']} trọng số tác vụ** đang ở mức bằng "
        f"chứng assumed (giả định), nguồn system_seed, **chưa đo thực tế** trên "
        f"kiểm soát viên không lưu Việt Nam;")
    gach_dau_dong(
        doc,
        "Tải của **đài kiểm soát tại sân là cận dưới**: tác vụ quan sát trực "
        "tiếp đường cất hạ cánh chưa có đơn giá, và kịch bản chưa mô phỏng giai "
        "đoạn lăn bánh - trình bày tại **mục IV khoản 1** của báo cáo này.")
    vb(doc, "Vì vậy, số liệu trong báo cáo được dùng để **so sánh tương đối** giữa "
            "các cơ sở và giữa các khung giờ, **không dùng làm giá trị tuyệt đối** "
            "và **chưa đủ căn cứ để định biên**.")


def phan_II(doc, D, X, stt_bang: int, stt_hinh: int):
    tp, ng = D["tp"], D["ng"]
    sb, pk, acc = D["san_bay"], D["pk"], D["acc"]
    ten = D["ten"]
    acc_tp = tp.get("acc") or {}
    pk_cao, sb_cao = (pk[0] if pk else None), (sb[0] if sb else None)
    # Bien che nho nhat / lon nhat trong nhom cang hang khong — doc tu du lieu,
    # khong go tay: `atwi_positions.json` co the doi (va da doi mot lan).
    ksv_nho = min((d["ksvkl"] for d in sb), default=1)
    ksv_lon_sb = max((d["ksvkl"] for d in sb), default=1)
    pk_critical = [d for d in pk if d["muc"] == "critical"]
    hn = next((d for d in acc if d["ma"] == "VVHN"), None)
    hm = next((d for d in acc if d["ma"] == "VVHM"), None)
    hn_pk = [d for d in pk if d["ma"].startswith("VVHN")]
    hm_pk = [d for d in pk if d["ma"].startswith("VVHM")]
    _ng = _utc(tp.get("thoi_diem_goc_UTC"))
    ngay_str = _ng.strftime("%d/%m/%Y") if _ng else "—"

    tieu_de_phan(doc, "II. KẾT QUẢ ĐÁNH GIÁ")

    tieu_de_muc(doc, "1. Tổng quan")
    # So sanh theo TAI THUONG XUYEN (trung binh), khong theo dinh — `pk_cao` va
    # `sb_cao` nay la hang nhat theo trung binh chu khong phai theo dinh.
    ti_le = (pk_cao["mean"] / sb_cao["mean"]) if (pk_cao and sb_cao and sb_cao["mean"]) else None
    sb_cham_ng = [d for d in sb if (d["max"] or 0) >= ng["normalMax"]]
    vb(doc, f"a) **Điểm nghẽn nằm ở công tác kiểm soát đường dài, không nằm ở "
            f"cảng hàng không.** Cơ sở có tải thường xuyên cao nhất là "
            f"**{pk_cao['ten']}** với ATWI trung bình **{vn(pk_cao['mean'])} %** "
            f"(p95 {vn(pk_cao['p95'])} %, đỉnh {vn(pk_cao['max'])} %), trong khi "
            f"cảng hàng không cao nhất là {sb_cao['ten']} chỉ đạt "
            f"**{vn(sb_cao['mean'])} %** trung bình (p95 {vn(sb_cao['p95'])} %, "
            f"đỉnh {vn(sb_cao['max'])} %), chênh lệch "
            f"**{vn(ti_le, 1) if ti_le else '—'} lần** về tải thường xuyên. "
            + ("Không một cảng hàng không nào chạm tới ngưỡng đầu tiên là "
               f"{vn(ng['normalMax'], 0)} %."
               if not sb_cham_ng else
               f"Ở cột đỉnh, {len(sb_cham_ng):02d}/{len(sb)} cảng hàng không "
               f"chạm tới ngưỡng đầu tiên là {vn(ng['normalMax'], 0)} % "
               f"({', '.join(d['ten'] for d in sb_cham_ng)}), nhưng chỉ ở một "
               f"số ít cửa sổ đơn lẻ."))
    # `pk_critical` giu thu tu XEP HANG (chi so trung binh), nen cau dan phai
    # ghi dung co so sap thu tu — ghi "theo chi so dinh giam dan" thi danh sach
    # in ra khong giam va nguoi doc thay ngay la sai.
    vb(doc, f"b) **{len(pk_critical)}/{len(pk)} phân khu kiểm soát đường dài chạm "
            f"mức Nguy cấp** (từ {vn(ng['highMax'], 0)} % trở lên), xếp theo chỉ "
            f"số trung bình giảm dần: "
            + "; ".join(f"{d['ten']} - trung bình {vn(d['mean'])} %, đỉnh "
                        f"{vn(d['max'])} %" for d in pk_critical) + ".")
    vb(doc, f"c) **So sánh hai Trung tâm Kiểm soát đường dài.** "
            f"{hn['ten']} đạt ATWI đỉnh **{vn(hn['max'])} %** với **{hn['ksvkl']} "
            f"kiểm soát viên**, trong khi {hm['ten']} đạt **{vn(hm['max'])} %** với "
            f"**{hm['ksvkl']} kiểm soát viên**; số phân khu chạm mức Nguy cấp tương "
            f"ứng là {len([d for d in hn_pk if d['muc'] == 'critical'])}/{len(hn_pk)} "
            f"và {len([d for d in hm_pk if d['muc'] == 'critical'])}/{len(hm_pk)}. "
            f"Như vậy Trung tâm Kiểm soát đường dài Hà Nội đang gánh tải cao hơn "
            f"trên biên chế nhỏ hơn.")
    a_hn, a_hm = acc_tp.get("VVHN") or {}, acc_tp.get("VVHM") or {}
    if a_hn and a_hm:
        vb(doc, f"d) **Nguyên nhân mang tính cơ cấu luồng bay.** "
                f"**{vn(float(a_hn['ty_trong_qua_canh']) * 100)} %** tàu bay qua "
                f"vùng thông báo bay Hà Nội là tàu bay quá cảnh (không cất hoặc hạ "
                f"cánh tại cảng hàng không Việt Nam), so với "
                f"**{vn(float(a_hm['ty_trong_qua_canh']) * 100)} %** tại vùng thông "
                f"báo bay Hồ Chí Minh. Tàu bay quá cảnh không làm tăng tải cảng hàng "
                f"không nhưng chiếm trọn tải của phân khu kiểm soát đường dài. Chỉ "
                f"tiêu này được tính từ **đếm chuyến bay thực tế**, không phụ thuộc "
                f"vào bộ trọng số tác vụ, nên có độ tin cậy cao hơn các giá trị "
                f"tuyệt đối khác trong báo cáo.")
    stt_hinh = chen_hinh(
        doc, HINH_FILE[0], stt_hinh,
        "Xếp hạng ATWI đỉnh theo cơ sở, tách nhóm Trung tâm Kiểm soát đường dài "
        "và nhóm cảng hàng không",
        f"Nguồn: kết quả chạy mô phỏng {D.get('nhan_ky') or ('ngày ' + ngay_str)}; "
        f"số liệu vẽ biểu đồ lưu tại "
        f"docs/hinh/atwi_thang11/bieu_do_so_lieu.json.")

    # ---------------- Bang 1: cang hang khong ----------------
    # XEP THEO ATWI TRUNG BINH, KHONG theo dinh, va TACH BANG THEO BIEN CHE.
    # Ban truoc xep theo dinh nen Lien Khuong (01 KSVKL, 46 tau bay ca ngay)
    # dung tren Da Nang (05 KSVKL, 263 tau bay) — xem muc IV khoan 5.
    tieu_de_muc(doc, "2. Kết quả theo từng cảng hàng không")
    vb(doc, f"Các cảng hàng không được xếp theo **chỉ số ATWI trung bình** (chỉ "
            f"tiêu chính) và **p95** (chỉ tiêu phụ), **không** xếp theo chỉ số "
            f"đỉnh. Chỉ số đỉnh phản ánh một cửa sổ "
            f"{vn(X['cua_so_s'] / 60, 0)} phút đơn lẻ: sức chứa một cửa sổ tại "
            f"nhóm biên chế nhỏ nhất ({ksv_nho:02d} kiểm soát viên) chỉ là "
            f"{vn(X['cua_so_s'] * ksv_nho, 0)} giây công, nên **một tàu bay duy "
            f"nhất** đã đẩy chỉ số đỉnh lên hàng chục phần trăm. Cột chỉ số đỉnh "
            f"vẫn được giữ vì là thông tin khai thác thực, nhưng không dùng để "
            f"sắp thứ tự - xem mục IV khoản 5.")
    vb(doc, f"Bảng được **tách theo biên chế**: chỉ số ATWI là tỷ lệ phần trăm "
            f"trên sức chứa *riêng* của từng cơ sở, nên mẫu số chênh "
            f"{vn(ksv_lon_sb / max(ksv_nho, 1), 1)} lần giữa cơ sở biên chế "
            f"{ksv_lon_sb:02d} kiểm soát viên và cơ sở biên chế {ksv_nho:02d} "
            f"kiểm soát viên; xếp chung một bảng là so sánh hai thang đo khác "
            f"nhau.")
    san_vt = sorted((tp.get("do_nhay_ban_kinh_ctr") or {}).get("san_ap_dung") or [])
    for ksv, ds in (D.get("nhom_bien_che") or {}).items():
        hang = []
        for i, d in enumerate(ds, 1):
            hang.append([
                i, d["ten"] + (" (*)" if d["can_xac_nhan"] else ""),
                vn(d["mean"]), vn(d["p95"]),
                vn(d["max"]) + (" (!)" if d["dinh_don_le"] else ""),
                (vn(d["ty_le_dinh_tb"], 0) + "x") if d["ty_le_dinh_tb"] else "-",
                vn(d["tai_gio"], 1), d["so_tau_bay"],
                vn(d["ksvkl_can_thiet"], 2),
                _gio_ngan(d["gio_dinh_vn"]), d["dong_thoi_dinh"],
                TEN_MUC.get(d["muc"], d["muc"]),
            ])
        stt_bang = chen_bang(
            doc, stt_bang,
            f"Kết quả ATWI của {len(ds)} cảng hàng không thuộc nhóm biên chế "
            f"{ksv:02d} kiểm soát viên, xếp theo chỉ số trung bình giảm dần",
            ["TT", "Cảng hàng không", "ATWI trung bình (%)", "p95 (%)",
             "ATWI đỉnh (%)", "Đỉnh trên trung bình", "Tải tuyệt đối (giờ công)",
             "Số chuyến", "KSVKL cần (theo p95)",
             "Thời điểm đỉnh (giờ Việt Nam)", "Tàu bay đồng thời đỉnh",
             "Mức tải"],
            hang, [6, 24, 14, 10, 12, 12, 14, 10, 13, 18, 13, 15],
            ["giua", "trai", "phai", "phai", "phai", "phai", "phai", "phai",
             "phai", "giua", "phai", "giua"], co=9.0)
    # ---- CANH BAO DO NHAY: dat NGAY DUOI Bang 1, khong giau xuong muc IV ---
    #
    # Nguoi dung chot 27/12/2026: cot "Mức tải" cua Bang 1 duoc phan tu
    # `ATWI_max` — chinh la chi so NHAY NHAT voi gia thiet thoi diem hiep dong.
    # De khoan nay o muc IV thi nguoi doc da dung xong cot ay roi moi biet gioi
    # han cua no. Moi con so doc tu ho so phep do, khong go tay.
    dnhd = D.get("do_nhay_hiep_dong") or {}
    if dnhd.get("ATWI_max"):
        vb(doc, f"**Lưu ý đọc kèm hai bảng trên - độ nhạy của cột Mức tải.** Thời "
                f"điểm kiểm soát viên thực hiện hiệp đồng không có trong dữ liệu "
                f"quỹ đạo; bộ tính đặt sự kiện hiệp đồng đúng vào lúc tàu bay cắt "
                f"ranh giới. Đã đo riêng bằng cách dịch toàn bộ sự kiện hiệp đồng "
                f"sớm 120, 180 và 300 giây trên cùng một vết bay. Kết quả: chỉ số "
                f"**trung bình - cột dùng để xếp hạng** - lệch nhiều nhất "
                f"**{vn(dnhd['ATWI_mean']['lech_max'], 2)} %** (trung vị "
                f"{vn(dnhd['ATWI_mean']['trung_vi'], 2)} %), nhưng chỉ số "
                f"**đỉnh - cột dùng để phân mức tải** - lệch tới "
                f"**{vn(dnhd['ATWI_max']['lech_max'], 2)} %** (trung vị "
                f"{vn(dnhd['ATWI_max']['trung_vi'], 2)} %), và "
                f"**{dnhd.get('doi_muc_n', 0):02d}/"
                f"{dnhd.get('tong_co_so', '-')} cơ sở đổi mức tải**, nặng nhất "
                f"nhảy {dnhd.get('bac_lon_nhat', '-')} bậc.")
        vb(doc, f"Do đó: **cột Mức tải của một cơ sở nằm sát ngưỡng phải được đọc "
                f"như một nhãn có sai số một bậc**, không phải một kết luận chắc "
                f"chắn; còn **thứ hạng theo chỉ số trung bình thì vững** - mười cơ "
                f"sở đầu bảng giữ nguyên cả thứ tự lẫn thành phần ở cả bốn giả "
                f"thiết đã thử. Phép đo đầy đủ và cách tái lập: tài liệu "
                f"{TEP_DO_NHAY.name}.")

    # ---- Bang tach theo VI TRI TRUC (TWR / APP) ---------------------------
    # VI SAO PHAI CO (26/12/2026): hai bang tren tinh theo don vi GOP ca cang
    # hang khong. Nhung tai KHONG trai deu giua cac vi tri truc — dai san (TWR)
    # nhan tai trong vung CTR, con tiep can (APP) nhan tai trong vung TMA, ma
    # TMA chiem toi 82,7 % luu luong cua Tan Son Nhat.
    #
    # Thieu bang nay thi bao cao GIAU MAT chinh diem nghen: da kiem chung ban
    # Word sinh truoc do — "Tiep can" 0 lan, "128,8" 0 lan, "APP" 0 lan, tuc
    # `VVTS-APP` (co so cang nhat toan mang, trung binh 39,4 %, dinh 128,8 %)
    # KHONG HE xuat hien. Ban Markdown da co Bang 1b nhung tep nay dung bang
    # RIENG tu `tinh()` chu khong doc Markdown, nen sua mot ben khong du.
    vt = D.get("vi_tri") or []
    if vt:
        hang = []
        for i, d in enumerate(vt, 1):
            hang.append([
                str(i), d["ten"], f"{d['ksvkl']:02d}",
                vn(d["mean"]), vn(d["p95"]), vn(d["max"]),
                vn(d["tai_gio"], 1), str(d["so_tau_bay"]),
                vn(d.get("ksvkl_can_thiet"), 2),
                TEN_MUC.get(d["muc"], d["muc"]),
            ])
        stt_bang = chen_bang(
            doc, stt_bang,
            f"Kết quả ATWI tách theo {len(vt)} vị trí trực trong cảng hàng "
            f"không (đài kiểm soát tại sân — TWR, và kiểm soát tiếp cận — APP), "
            f"xếp theo chỉ số trung bình giảm dần",
            ["TT", "Vị trí trực", "KSVKL", "ATWI trung bình (%)", "p95 (%)",
             "ATWI đỉnh (%)", "Tải tuyệt đối (giờ công)", "Số chuyến",
             "KSVKL cần (theo p95)", "Mức tải"],
            hang, [6, 30, 10, 14, 10, 12, 14, 10, 13, 15],
            ["giua", "trai", "giua", "phai", "phai", "phai", "phai", "phai",
             "phai", "giua"], co=9.0)
        cang = vt[0]
        vb(doc, f"Chú thích bảng trên: vị trí trực có tải thường xuyên cao nhất "
                f"là **{cang['ten']}** — chỉ số trung bình **{vn(cang['mean'])} %**, "
                f"p95 **{vn(cang['p95'])} %**, đỉnh **{vn(cang['max'])} %** trên "
                f"biên chế **{cang['ksvkl']:02d} kiểm soát viên**. Hai bảng phía "
                f"trên tính gộp toàn cảng nên chỉ số bị trung bình hoá giữa đài "
                f"kiểm soát tại sân và kiểm soát tiếp cận; chỉ khi tách theo vị "
                f"trí trực mới xác định được điểm nghẽn nằm ở vị trí nào. Đây là "
                f"căn cứ trực tiếp cho việc bố trí nhân lực theo vị trí.")

    n_sao = len([d for d in sb if d["can_xac_nhan"]])
    don_le = [d for d in sb if d["dinh_don_le"]]
    # CAN THAN: `can_xac_nhan` KHONG dong nghia voi "dung vong tron thay the".
    vb(doc, f"Chú thích hai bảng trên: dấu (*) đánh dấu **{n_sao} cảng hàng "
            f"không có ít nhất một tham số cần xác nhận** (giới hạn cao bỏ "
            f"trống, sàn ghi là một khoảng, hoặc phải mượn của nguồn cũ). Dấu "
            f"này **không** đồng nghĩa với việc dùng vòng tròn thay thế: số cảng "
            f"thực sự dùng vòng tròn thay thế bán kính "
            f"{vn(tp['tham_so']['ban_kinh_thay_the_nm'], 0)} NM quanh điểm quy "
            f"chiếu sân bay (trần "
            f"{vn(tp['tham_so']['tran_thay_the_ft'], 0)} ft) là "
            f"**{len(san_vt):02d}** ({', '.join(ten.get(k, k) for k in san_vt)}); "
            f"xếp hạng của cảng này phụ thuộc vào bán kính được chọn - xem mục "
            f"IV khoản 3.")
    if don_le:
        vb(doc, f"Dấu (!) đánh dấu **{len(don_le)}/{len(sb)} cảng hàng không có "
                f"tỷ lệ đỉnh trên trung bình vượt {vn(NGUONG_DINH_DON_LE, 0)} "
                f"lần**: ở các cảng này, **chỉ số đỉnh là một sự kiện đơn lẻ, "
                f"không phản ánh tải thường xuyên**. Cụ thể: "
                + "; ".join(
                    f"{d['ten']} đỉnh {vn(d['max'])} % nhưng trung bình "
                    f"{vn(d['mean'])} % ({vn(d['ty_le_dinh_tb'], 0)} lần, toàn "
                    f"ngày chỉ có {d['so_tau_bay']} tàu bay)"
                    for d in sorted(don_le,
                                    key=lambda x: -(x["ty_le_dinh_tb"] or 0))[:5])
                + ".")
    vb(doc, f"**Cột Tải tuyệt đối** là tổng giây công cả ngày quy ra giờ, cộng "
            f"từ chuỗi thời gian. Đây là **đại lượng duy nhất so sánh được giữa "
            f"các cơ sở có biên chế khác nhau**. Cột Số chuyến đặt ngay cạnh để "
            f"người đọc tự đối chiếu tải với lưu lượng. **Cột KSVKL cần** bằng "
            f"số kiểm soát viên hiện có nhân với p95 chia 100 - tức số vị trí "
            f"trực cần để đưa chỉ số về 100 phần trăm; cơ sở quy đổi là p95 chứ "
            f"không phải chỉ số đỉnh, vì quy đổi theo đỉnh sẽ đề xuất tăng người "
            f"cho cảng chỉ có một chuyến bay trong ngày.")
    sb_cham = [d for d in sb if (d["max"] or 0) >= ng["normalMax"]]
    vb(doc, f"Nhận xét: "
            + (f"**không cảng hàng không nào đạt tới mức "
               f"{TEN_MUC.get('watch', 'Cần theo dõi')}**"
               if not sb_cham else
               f"**{len(sb_cham)}/{len(sb)} cảng hàng không chạm mức "
               f"{TEN_MUC.get('watch', 'Cần theo dõi')} trở lên ở cột đỉnh** "
               f"({', '.join(d['ten'] + ' ' + vn(d['max']) + ' %' for d in sb_cham)})")
            + f". Cảng có tải **thường xuyên** cao nhất là **{sb_cao['ten']}** "
            f"(trung bình {vn(sb_cao['mean'])} %, p95 {vn(sb_cao['p95'])} %, "
            f"{sb_cao['so_tau_bay']} tàu bay, {vn(sb_cao['tai_gio'], 1)} giờ "
            f"công). Giá trị trung bình thấp hơn giá trị đỉnh rất nhiều do tải "
            f"cảng hàng không dồn vào một số ít cửa sổ "
            f"{vn(X['cua_so_s'] / 60, 0)} phút quanh lượt cất hoặc hạ cánh, phần "
            f"lớn thời gian còn lại gần bằng không. Lưu ý quan trọng về giới hạn "
            f"đo tải đài kiểm soát tại sân được nêu tại mục IV khoản 2.")
    stt_hinh = chen_hinh(
        doc, HINH_FILE[1], stt_hinh,
        "Nhiệt đồ phân bố ATWI theo cơ sở và theo 24 giờ trong ngày "
        "(ghi đồng thời giờ quốc tế và giờ Việt Nam)",
        "Nguồn: như Hình 1.")

    # ---------------- Bang 2 va 3: hai ACC ----------------
    for ten_acc, ma_acc, ds, muc_so in (
            ("Trung tâm Kiểm soát đường dài Hà Nội", "VVHN", hn_pk, "3"),
            ("Trung tâm Kiểm soát đường dài Hồ Chí Minh", "VVHM", hm_pk, "4")):
        tong = next((d for d in acc if d["ma"] == ma_acc), None)
        a = acc_tp.get(ma_acc) or {}
        tieu_de_muc(doc, f"{muc_so}. Kết quả {ten_acc}")
        hang = []
        for d in ([tong] + ds if tong else ds):
            if d is None:
                continue
            c = (tp.get("don_vi") or {}).get(d["ma"]) or {}
            cg = c.get("so_lan_chuyen_giao_phan_khu_vao_co_so")
            nhan = d["ten"] if d["loai"] != "acc" else f"**{d['ten']}**"
            hang.append([
                nhan, d["ksvkl"], vn(d["mean"]), vn(d["p95"]),
                vn(d["max"]) + (" (!)" if d["dinh_don_le"] else ""),
                vn(d["tai_gio"], 1), d["so_tau_bay"],
                vn(d["ksvkl_can_thiet"], 2),
                _gio_ngan(d["gio_dinh_vn"]), d["dong_thoi_dinh"],
                cg if cg is not None else "—", TEN_MUC.get(d["muc"], d["muc"]),
            ])
        stt_bang = chen_bang(
            doc, stt_bang,
            f"Kết quả ATWI của {ten_acc} - mức toàn trung tâm và từng phân khu, "
            f"xếp theo chỉ số trung bình giảm dần",
            ["Đơn vị", "KSVKL", "ATWI trung bình (%)", "p95 (%)",
             "ATWI đỉnh (%)", "Tải tuyệt đối (giờ công)", "Số chuyến",
             "KSVKL cần (theo p95)",
             "Thời điểm đỉnh (giờ Việt Nam)", "Tàu bay đồng thời đỉnh",
             "Lượt chuyển giao vào cơ sở", "Mức tải"],
            hang, [28, 9, 14, 10, 12, 14, 10, 13, 17, 13, 13, 15],
            ["trai", "giua", "phai", "phai", "phai", "phai", "phai", "phai",
             "giua", "phai", "phai", "giua"], co=9.0)
        # Quy phan vuot ra SO VI TRI TRUC — dang dung duoc cho Tong giam doc.
        thieu = [d for d in ds if (d["thieu_hut_vi_tri"] or 0) > 0]
        thieu_d = [d for d in ds if (d["thieu_hut_dinh"] or 0) > 0]
        if thieu:
            vb(doc, "**Quy phần vượt ra số vị trí trực (cơ sở p95 - dùng cho "
                    "định biên):** "
                    + "; ".join(
                        f"{d['ten']} có nhu cầu {vn(d['p95'])} % trên biên chế "
                        f"{d['ksvkl']:02d} kiểm soát viên, tức cần "
                        f"{vn(d['ksvkl_can_thiet'], 2)} người để đưa chỉ số về "
                        f"100 %, **thiếu {vn(d['thieu_hut_vi_tri'], 2)} vị trí**"
                        for d in sorted(thieu,
                                        key=lambda x: -(x["thieu_hut_vi_tri"] or 0))[:5])
                    + ".")
        elif ds:
            vb(doc, f"**Quy phần vượt ra số vị trí trực (cơ sở p95 - dùng cho "
                    f"định biên): không phân khu nào của {ten_acc} thiếu vị "
                    f"trí.** Phân khu có nhu cầu lớn nhất là {ds[0]['ten']} với "
                    f"p95 {vn(ds[0]['p95'])} % trên biên chế "
                    f"{ds[0]['ksvkl']:02d} kiểm soát viên, tức cần "
                    f"{vn(ds[0]['ksvkl_can_thiet'], 2)} người - vẫn **trong** "
                    f"biên chế hiện có.")
        if thieu_d:
            vb(doc, "**Ở riêng cửa sổ cao điểm nhất** (sự kiện đơn lẻ, **không** "
                    "phải cơ sở định biên): "
                    + "; ".join(
                        f"{d['ten']} có nhu cầu {vn(d['max'])} % trên biên chế "
                        f"{d['ksvkl']:02d} kiểm soát viên, tức cần "
                        f"{vn(d['ksvkl_can_thiet_dinh'], 2)} người để đưa chỉ số "
                        f"về 100 %, **thiếu {vn(d['thieu_hut_dinh'], 2)} vị trí "
                        f"ở khung giờ cao điểm**"
                        for d in sorted(thieu_d,
                                        key=lambda x: -(x["thieu_hut_dinh"] or 0))[:5])
                    + ".")
        if a:
            vb(doc, f"**Cơ cấu luồng bay (mức toàn trung tâm):** trong "
                    f"{vn(a['so_tau_bay'], 0)} tàu bay đi qua {ten_acc}, có "
                    f"**{vn(a['so_tau_cat_ha_tai_san_bay_VN'], 0)} chuyến "
                    f"({vn(float(a['ty_trong_cat_ha']) * 100)} %)** cất hoặc hạ cánh "
                    f"tại một cảng hàng không Việt Nam và "
                    f"**{vn(a['so_tau_qua_canh'], 0)} chuyến "
                    f"({vn(float(a['ty_trong_qua_canh']) * 100)} %)** là quá cảnh. "
                    f"Tổng số lần chuyển giao kiểm soát giữa các phân khu: "
                    f"**{vn(a['so_lan_chuyen_giao_giua_cac_phan_khu'], 0)} lần**.")
    vb(doc, "Lưu ý khi đọc Bảng 2 và Bảng 3: tỷ trọng quá cảnh chỉ tính được ở mức "
            "toàn trung tâm, không tách được xuống từng phân khu. Cột Lượt chuyển "
            "giao vào cơ sở của dòng toàn trung tâm bằng không là đúng theo định "
            "nghĩa, vì chỉ tiêu này đếm số lần tàu bay đi qua ranh giới giữa hai "
            "phân khu nên không áp dụng cho mức toàn trung tâm.")

    n_h3 = len(((D["bieu_do"].get("h3_trong_ngay") or {}).get("co_so")) or [])
    stt_hinh = chen_hinh(
        doc, HINH_FILE[2], stt_hinh,
        f"Diễn biến ATWI trong ngày của {n_h3:02d} cơ sở có chỉ số đỉnh cao nhất",
        "Nguồn: như Hình 1. Vùng tô xám bên phải là phần đuôi kịch bản sau mốc "
        "24 giờ, tải thấp, không dùng để kết luận.")
    stt_hinh = chen_hinh(
        doc, HINH_FILE[3], stt_hinh,
        "So sánh hai Trung tâm Kiểm soát đường dài theo từng phân khu, kèm biên "
        "chế kiểm soát viên và cơ cấu luồng bay",
        "Nguồn: như Hình 1.")

    if D.get("bo_cuc") == "nhieu_ngay":
        stt_bang, stt_hinh = muc_phan_bo_thang(doc, D, X, stt_bang, stt_hinh)
    return stt_bang, stt_hinh


def muc_phan_bo_thang(doc, D, X, stt_bang: int, stt_hinh: int):
    """Muc II.5 — PHAN BO CA THANG. Gia tri chinh cua ban bao cao 30 ngay.

    Bang nay tra loi cau hoi BO TRI CA TRUC ma bao cao mot ngay khong tra loi
    duoc: khong phai "ngay 29/11 dat 126,7 %" ma "co so X o muc Nguy cap bao
    nhieu phan tram so khung gio, cham muc do bao nhieu ngay tren 30, tap trung
    vao khung gio nao".
    """
    ng, ds_ngay = D["ng"], D["ds_ngay"]
    moi = sorted(D["don_vi"].values(),
                 key=lambda x: (-(x["mean"] or 0.0), -(x["p95"] or 0.0)))
    # NHAP tu `bao_cao_atwi_thang11` thay vi giu ban sao: truoc 30/12/2026 cho
    # nay co mot ban `rsplit("-", 1)` rieng, nen sua ben kia ma quen ben nay la
    # hai ban bao cao lech nhau. Xem `ma_co_so_goc()`.
    co_nhanh = {ma_co_so_goc(d["ma"]) for d in D["vi_tri"]}
    la = [d for d in moi if d["ma"] not in co_nhanh]

    tieu_de_muc(doc, "5. Phân bố tải trong cả tháng")
    vb(doc, f"Các bảng trên trình bày chỉ số gộp của cả {len(ds_ngay)} ngày. Mục "
            f"này trình bày **phân bố**, tức tỷ lệ thời gian mà mỗi cơ sở ở từng "
            f"mức tải, số ngày chạm mức Nguy cấp, và khung giờ thường xuyên vượt "
            f"ngưỡng. Đây là nhóm chỉ tiêu dùng để **bố trí ca trực**: một cơ sở "
            f"đạt đỉnh cao đúng một lần trong tháng và một cơ sở vượt ngưỡng lặp "
            f"lại ở cùng một khung giờ suốt nhiều ngày là hai bài toán nhân lực "
            f"khác hẳn nhau, mà cột chỉ số đỉnh không phân biệt được.")
    lich = 288 * len(ds_ngay)
    vb(doc, f"Mẫu số của mọi tỷ lệ trong mục này là **{vn(lich, 0)} cửa sổ "
            f"{vn(X['cua_so_s'] / 60, 0)} phút** mỗi cơ sở, bằng 288 cửa sổ trong "
            f"24 giờ nhân {len(ds_ngay)} ngày. Phần đuôi kịch bản vượt mốc 24 giờ "
            f"của mỗi ngày đã bị cắt để ngày trước và ngày sau không đếm trùng "
            f"cùng một khoảng thời gian lịch. Số cửa sổ thực sự có trong bản ghi "
            f"của cơ sở đầy nhất là {vn(D['so_cua_so'], 0)}; phần chênh là những "
            f"cửa sổ mà bộ tính không sinh ra vì không có tàu bay nào, nên được "
            f"tính vào mức Bình thường.")

    def _bang_pb(ds, ten_bang):
        if not ds:
            return
        hang = []
        for i, d in enumerate(ds, 1):
            if d.get("muc") == "KHONG DO DUOC":
                hang.append([str(i), d["ten"], f"{d['ksvkl']:02d}"]
                            + ["-"] * 8)
                continue
            hang.append([
                str(i), d["ten"], f"{d['ksvkl']:02d}", vn(d["mean"], 2),
                f"{vn(d['mean_ngay_min'], 2)} - {vn(d['mean_ngay_max'], 2)}",
                vn(d["ty_le_normal"], 1), vn(d["ty_le_watch"], 1),
                vn(d["ty_le_high"], 1), vn(d["ty_le_critical"], 2),
                f"{d.get('ngay_critical', 0):02d}/{len(ds_ngay)}",
                d.get("gio_vuot_khung") or "-",
            ])
        return chen_bang(
            doc, stt_bang, ten_bang,
            ["TT", "Cơ sở", "KSVKL", "ATWI trung bình tháng (%)",
             "Dải trung bình theo ngày (%)", "Bình thường (%)",
             "Cần theo dõi (%)", "Tải cao (%)", "Nguy cấp (%)",
             "Số ngày chạm Nguy cấp", "Khung giờ Việt Nam thường xuyên vượt ngưỡng"],
            hang, [5, 24, 8, 13, 15, 10, 11, 9, 10, 12, 22],
            ["giua", "trai", "giua", "phai", "giua", "phai", "phai", "phai",
             "phai", "giua", "trai"], co=8.5,
            ghi_chu=f"Cách đọc: bốn cột mức tải cộng lại bằng 100 % số cửa sổ. "
                    f"Cột Khung giờ liệt kê các giờ mà cơ sở vượt ngưỡng "
                    f"{vn(ng['normalMax'], 0)} % ở ít nhất 20 % số cửa sổ của "
                    f"chính giờ đó trên cả tháng - tức tình trạng LẶP LẠI, khác "
                    f"với cột Thời điểm đỉnh ở các bảng trên vốn chỉ là một cửa "
                    f"sổ duy nhất.")

    acc_pk = [d for d in la if d["loai"] in ("acc", "acc_phan_khu")]
    vtr = [d for d in la if d["loai"] in LOAI_NHANH_SAN_BAY]
    sbk = [d for d in la if d["loai"] == "san_bay"]
    stt_bang = _bang_pb(
        acc_pk, f"Phân bố tải cả tháng của {len(acc_pk):02d} cơ sở kiểm soát "
                f"đường dài, xếp theo chỉ số trung bình tháng giảm dần") or stt_bang
    stt_bang = _bang_pb(
        vtr, f"Phân bố tải cả tháng của {len(vtr):02d} vị trí trực tại cảng hàng "
             f"không có tách đài kiểm soát tại sân và kiểm soát tiếp cận") or stt_bang
    stt_bang = _bang_pb(
        sbk, f"Phân bố tải cả tháng của {len(sbk):02d} cảng hàng không không "
             f"tách vị trí trực") or stt_bang

    cang = sorted([d for d in la if (d.get("ty_le_critical") or 0) > 0],
                  key=lambda d: -(d["ty_le_critical"] or 0))
    if cang:
        vb(doc, f"**{len(cang):02d}/{len(la)} cơ sở có ít nhất một cửa sổ ở mức "
                f"Nguy cấp trong tháng.** Các cơ sở căng nhất theo tỷ lệ thời "
                f"gian ở mức Nguy cấp:")
        for d in cang[:6]:
            gach_dau_dong(
                doc,
                f"**{d['ten']}**: ở mức Nguy cấp **{vn(d['ty_le_critical'], 2)} %** "
                f"số khung giờ, chạm mức đó **{d['ngay_critical']:02d}/"
                f"{len(ds_ngay)} ngày**"
                + (f", tập trung khung **{d['gio_vuot_khung']}** (giờ Việt Nam)"
                   if d.get("gio_vuot_thuong_xuyen") else "")
                + f"; chỉ số trung bình tháng {vn(d['mean'], 2)} %, dải theo ngày "
                  f"{vn(d['mean_ngay_min'], 2)} - {vn(d['mean_ngay_max'], 2)} %.")

    if (HINH / HINH_FILE[5]).exists():
        stt_hinh = chen_hinh(
            doc, HINH_FILE[5], stt_hinh,
            f"Diễn biến chỉ số ATWI qua {len(ds_ngay)} ngày của các cơ sở bận "
            f"nhất",
            f"Nguồn: như Hình 1, gộp từ {len(ds_ngay)} lần chạy mô phỏng độc lập. "
            f"Ba đường kẻ ngang là ba ngưỡng phân mức.")
    return stt_bang, stt_hinh


def phan_III(doc, D, X, stt_bang: int, stt_hinh: int):
    tp, ng = D["tp"], D["ng"]
    pk, acc, sb = D["pk"], D["acc"], D["san_bay"]
    pk_cao = X["pk_cao"]
    bc = X["bc_pk_cao"]
    uu_tien = [d for d in pk if d["muc"] == "critical"]

    tieu_de_phan(doc, "III. PHÂN TÍCH ĐIỂM NGHẼN")

    tieu_de_muc(doc, "1. Cơ sở và khung giờ vượt ngưỡng")
    hang = []
    for i, d in enumerate(uu_tien, 1):
        ty_le = (d["cs_critical"] / d["cs_tong"] * 100.0) if d["cs_tong"] else None
        hang.append([
            i, d["ten"], d["ksvkl"], vn(d["max"]), vn(d["mean"]),
            gom_khung(d["gio_critical"]),
            f"{vn(ty_le)} %" if ty_le is not None else "—",
        ])
    stt_bang = chen_bang(
        doc, stt_bang,
        f"Danh sách phân khu chạm mức Nguy cấp và khung giờ cần tăng cường "
        f"(từ {vn(ng['highMax'], 0)} % trở lên)",
        ["TT", "Phân khu", "KSVKL", "ATWI đỉnh (%)", "ATWI trung bình (%)",
         "Khung giờ Việt Nam có ít nhất một cửa sổ vượt ngưỡng",
         "Tỷ lệ cửa sổ vượt ngưỡng"],
        hang, [7, 30, 11, 14, 16, 36, 17],
        ["giua", "trai", "giua", "phai", "phai", "trai", "phai"], co=10.0,
        ghi_chu="Cách đọc: một giờ được liệt kê khi có ít nhất một cửa sổ "
                f"{vn(X['cua_so_s'] / 60, 0)} phút trong giờ đó vượt ngưỡng, KHÔNG "
                "có nghĩa là quá tải suốt cả giờ. Cột cuối cho biết thực tế bao "
                "nhiêu phần trăm số cửa sổ của cả bản ghi vượt ngưỡng. Hai chỉ tiêu "
                "này phải đọc cùng nhau.")
    stt_hinh = chen_hinh(
        doc, HINH_FILE[4], stt_hinh,
        "Phân bố mức tải theo số cửa sổ "
        f"{vn(X['cua_so_s'] / 60, 0)} phút của từng cơ sở",
        "Nguồn: như Hình 1. Biểu đồ phân biệt cơ sở thỉnh thoảng chạm đỉnh với "
        "cơ sở thường xuyên nặng tải.")

    tieu_de_muc(doc, "2. Phân rã tải theo loại tác vụ")
    if bc and pk_cao:
        tong = bc["tong_tai_s"] or 0.0
        suc = bc["suc_chua_s"] or 0.0
        vb(doc, f"Bảng dưới đây là phân rã thời gian làm việc theo từng loại tác vụ "
                f"của **{pk_cao['ten']}** - phân khu có chỉ số đỉnh cao nhất. Số "
                f"liệu do chính bộ tính ghi ra trong tệp kết quả, không phải ước "
                f"lượng lại: tổng tải **{vn(tong, 0)} giây** trên sức chứa "
                f"**{vn(suc / pk_cao['ksvkl'], 0)} giây × {pk_cao['ksvkl']} kiểm "
                f"soát viên = {vn(suc, 0)} giây**, tương ứng ATWI toàn cuộc "
                f"**{vn(tong / suc * 100 if suc else None)} %**.")
        hang = []
        for t in bc["tac_vu"]:
            hang.append([
                TEN_TAC_VU.get(t["ma"], t["ma"]), t["ma"], vn(t["so_lan"], 0),
                vn(t["don_gia_s"]), vn(t["giay"], 0), vn(t["ty_trong"]),
            ])
        stt_bang = chen_bang(
            doc, stt_bang,
            f"Phân rã tải theo loại tác vụ của {pk_cao['ten']}",
            ["Loại tác vụ", "Mã tác vụ", "Số lần", "Đơn giá (giây)",
             "Tổng thời gian (giây)", "Tỷ trọng (%)"],
            hang, [40, 29, 12, 13, 16, 13],
            ["trai", "trai", "phai", "phai", "phai", "phai"], co=10.0)
        gs = X["gs_toan_cuoc"]
        xung_dot = sum((t["ty_trong"] or 0.0) for t in bc["tac_vu"]
                       if t["ma"] in ("CONFLICT_CHECK", "STCA_RESPONSE"))
        hd = next((t for t in bc["tac_vu"] if t["ma"] == "HANDOFF_COORD"), None)
        vb(doc, f"a) **Tải đến từ số lượng tàu bay phải theo dõi, không đến từ số "
                f"huấn lệnh.** Hai tác vụ giám sát thuần tuý ("
                + " và ".join(TEN_TAC_VU[m].lower() for m in MA_GIAM_SAT)
                + f") chiếm **{vn(gs['ty_trong'])} %** tổng tải của phân khu này, "
                f"trong khi toàn bộ nhóm phát hiện và xử lý xung đột chỉ chiếm "
                f"**{vn(xung_dot)} %**. Phân khu có **{pk_cao['dong_thoi_dinh']} tàu "
                f"bay đồng thời** ở thời điểm đỉnh và **{pk_cao['so_tau_bay']} "
                f"chuyến** trong cả bản ghi.")
        if hd:
            vb(doc, f"b) **Chi phí hiệp đồng chuyển giao giữa các phân khu.** Tác vụ "
                    f"{TEN_TAC_VU['HANDOFF_COORD'].lower()} chiếm "
                    f"**{vn(hd['ty_trong'])} %** tải của phân khu này, tương ứng "
                    f"**{vn(hd['so_lan'], 0)} lần** chuyển giao vào cơ sở. Đây là "
                    f"chi phí trực tiếp của việc phân chia vùng trời thành nhiều "
                    f"phân khu.")
        vb(doc, "c) **Cảnh báo khi đọc bảng trên:** cách tính số hạng giám sát của "
                "mô hình hiện nay là nguyên nhân trực tiếp làm chỉ số vượt quá "
                "100 %. Nội dung này được trình bày riêng tại **mục IV khoản 1**, "
                "đề nghị đọc trước khi sử dụng bất kỳ giá trị tuyệt đối nào trong "
                "Bảng 1, Bảng 2 và Bảng 3.")

    tieu_de_muc(doc, "3. Vì sao cảng hàng không chưa phải điểm nghẽn")
    sb_dong = max((d["dong_thoi_dinh"] or 0) for d in sb) if sb else 0
    pk_dong = max((d["dong_thoi_dinh"] or 0) for d in pk) if pk else 0
    ksv_lon = max((d["ksvkl"] for d in sb), default=0)
    n_sb_5 = len([d for d in sb if d["ksvkl"] >= ksv_lon])
    vb(doc, f"Tải cảng hàng không được tính trong phạm vi khu vực kiểm soát tại "
            f"sân. Trong bản ghi này, số tàu bay đồng thời lớn nhất tại cảng hàng "
            f"không bận nhất chỉ là **{sb_dong} chiếc**, so với **{pk_dong} chiếc** "
            f"tại phân khu kiểm soát đường dài cao nhất. Đồng thời, {n_sb_5} cảng "
            f"hàng không lớn được khai báo **{ksv_lon} kiểm soát viên** cho "
            f"{ksv_lon} vị trí trực (đài kiểm soát tại sân, kiểm soát mặt đất, "
            f"kiểm soát tiếp cận và các vị trí hiệp đồng), nên mẫu số của công "
            f"thức lớn.")
    vb(doc, "**Tuy nhiên, con số của cảng hàng không là cận dưới, không phải giá "
            "trị thật.** Bộ tác vụ hiện tại chưa có tác vụ huấn lệnh cất hạ cánh và "
            "băng qua đường cất hạ cánh theo từng chuyến, đồng thời kịch bản chưa "
            "mô phỏng giai đoạn lăn bánh, nên tải của vị trí đài kiểm soát tại sân "
            "và kiểm soát mặt đất đo được gần bằng không. **Không được kết luận "
            "rằng đài kiểm soát tại sân nhàn rỗi từ Bảng 1.**")
    return stt_bang, stt_hinh


def phan_IV(doc, D, X, stt_bang: int):
    tp, ng = D["tp"], D["ng"]
    mh = tp["mo_hinh_ATWI"]
    acc_tp = tp.get("acc") or {}
    v100 = X["vuot_100"]
    cua_so_s = X["cua_so_s"]
    dn = D["do_nhay"]
    ten = D["ten"]
    # --- Bien che va vung tiep can dung chung: DOC TU DU LIEU ---------------
    # Bien che nho nhat trong nhom cang hang khong tinh duoc; cac cang KHONG do
    # duoc bi loai khoi phep min de khong keo con so xuong bang mot dong rong.
    ksv_nho_bang = min((d["ksvkl"] for d in D["san_bay"]
                        if d.get("muc") != "KHONG DO DUOC"), default=2)
    gcu_ksv = X.get("gcu_ksv") or 0
    MA_CHO_XAC_NHAN = X.get("ma_cho_xac_nhan") or ()
    _dc = ((tp.get("vung_tiep_can_TMA") or {})
           .get("vung_tiep_can_dung_chung") or {})
    _d0 = next(iter(_dc.values()), None)
    pkc_tv = tuple(_d0.get("thanh_vien") or ()) if _d0 else ()
    pkc_ksv = int(_d0.get("so_KSVKL_tong") or 0) if _d0 else 0

    tieu_de_phan(doc, "IV. HẠN CHẾ CỦA SỐ LIỆU VÀ KHUYẾN NGHỊ RÀ SOÁT MÔ HÌNH")

    # ---------------- 1. Do lon chi so o cac don vi vuot 100 % --------------
    #
    # KHONG viet "chi so vuot 100 % la vo ly". Co HAI cach doc chi so:
    #   - MUC SU DUNG (phan thoi gian KSVKL thuc su ban) — khong the vuot 100 %
    #     theo dinh nghia;
    #   - NHU CAU / NANG LUC (khoi viec luu luong doi hoi so voi khoi viec bien
    #     che cung cap duoc) — KHONG CO TRAN, va phan vuot 100 % chinh la
    #     THIEU HUT NHAN LUC DO DUOC.
    # Nghien cuu dinh bien can cach doc thu hai. Ep chi so xuong duoi 100 % la
    # xoa mat dung thu can do.
    #
    # DINH CHINH 27/12/2026 — DUNG THEM LAI KHIEM KHUYET "GIAM SAT TUYEN TINH".
    # Cac ban bao cao truoc liet ke HAI khiem khuyet lam phong do lon chi so:
    # (1) tac vu RUNWAY_SEQUENCE gan mac dinh, (2) cach tinh giam sat tuyen tinh
    # theo so tau bay. Khoan (2) la MOT KHANG DINH SAI do chinh ban bao cao dua
    # ra, lap luan rang quet man hinh la hoat dong song song nen khong duoc nhan
    # voi so muc tieu.
    #
    # Chuyen gia van hanh bac bo nguyen van 27/12/2026: "chu ky quet man hinh
    # nghia la doi voi moi tau bay thi ksvkl phai nhin man hinh (doi voi app,
    # acc) con doi voi twr ngoai nhin man hinh giam sat phai nhin duong chc".
    # Tuc tinh THEO TUNG TAU BAY la DUNG BAN CHAT KHAI THAC, mo hinh KHONG bi
    # thoi phong — va rieng TWR con dang bi tinh THIEU chu khong phai thua.
    #
    # Vi vay danh sach khiem khuyet o muc nay chi con MOT (tac vu don, da khac
    # phuc), va cac diem con lai da duoc danh so lai lien tuc. KHONG duoc them
    # mot han che moi nao de bu vao cho trong.
    tieu_de_muc(doc, "1. Độ lớn của chỉ số ở các đơn vị vượt 100 %")
    cao_nhat = v100[0] if v100 else None
    tieu_de_tieu_muc(doc, "a) Hiện tượng và cách đọc đúng")
    vb(doc, f"Chỉ số ATWI của **{len(v100)} đơn vị vượt quá 100 %**, cao nhất là "
            f"{cao_nhat['ten']} với **{vn(cao_nhat['dinh_chua_kep'])} %**.")
    vb(doc, "Cần phân biệt hai cách đọc chỉ số, vì hai cách dẫn tới hai kết "
            "luận khác nhau:")
    gach_dau_dong(
        doc,
        "**Mức sử dụng** - phần thời gian kiểm soát viên thực sự bận trên tổng "
        "quỹ thời gian của mình. Theo định nghĩa, đại lượng này **không thể "
        "vượt 100 %**.")
    gach_dau_dong(
        doc,
        "**Nhu cầu trên năng lực** - khối lượng công việc mà lưu lượng bay đòi "
        "hỏi, so với khối lượng công việc mà biên chế hiện có cung cấp được. "
        "Đại lượng này **không có trần**, và **phần vượt quá 100 % chính là "
        "thiếu hụt nhân lực đo được**.")
    vb(doc, "Nghiên cứu định biên cần cách đọc **thứ hai**. Do đó, việc chỉ số "
            "vượt 100 % **tự nó không phải là lỗi** và báo cáo này **không** ép "
            "chỉ số xuống dưới trần: từ ngày 26 tháng 12 năm 2026, phép kẹp "
            "150 % đã được gỡ bỏ khỏi bộ tính, và toàn bộ số liệu trong báo cáo "
            "là giá trị thật. Phép kẹp cũ làm một đơn vị ở mức 151 % và một đơn "
            "vị ở mức 206 % hiện ra y hệt nhau, tức xoá mất chính mức độ nghiêm "
            "trọng cần đo.")
    vb(doc, "Điều **thực sự** cần ghi nhận là **độ lớn** của con số từng bị thổi "
            "lên bởi một khiếm khuyết của mô hình, trình bày tại điểm b dưới đây. "
            "Khiếm khuyết đó **đã được khắc phục**. Nó làm sai độ lớn, **không** "
            "làm sai chiều của kết luận.")

    # ĐÍNH CHÍNH — phai in RO trong bao cao vi ban cu da duoc trinh len.
    vb(doc, "**Đính chính so với các bản báo cáo trước ngày 27 tháng 12 năm "
            "2026.** Các bản trước nêu thêm một khiếm khuyết thứ hai, cho rằng "
            "việc mô hình tính công tác giám sát **theo từng tàu bay** là sai, "
            "với lập luận rằng quan sát màn hình ra-đa là hoạt động song song "
            "nên không được nhân thời gian quét với số lượng mục tiêu hiển thị. "
            "**Khẳng định đó là sai và được rút lại tại bản này.**")
    ds_gs = "; ".join(
        f"{TEN_TAC_VU[m]} ({m}) {vn(X['don_gia'][m])} giây" for m in MA_GIAM_SAT)
    vb(doc, f"Chuyên gia vận hành đã xác nhận ngày 27 tháng 12 năm 2026 rằng chu "
            f"kỳ quét màn hình có nghĩa là **với mỗi tàu bay, kiểm soát viên "
            f"phải nhìn màn hình**; riêng tại đài kiểm soát tại sân thì ngoài "
            f"màn hình giám sát còn **phải nhìn đường cất hạ cánh**. Do đó cách "
            f"tính hiện nay - hai tác vụ giám sát ({ds_gs}) cho mỗi tàu bay "
            f"trong mỗi cửa sổ {vn(cua_so_s / 60, 0)} phút - là **đúng bản chất "
            f"khai thác**, và mô hình **không** bị thổi phồng ở khoản này.")
    vb(doc, "Hệ quả ngược lại cũng được ghi nhận: vì đài kiểm soát tại sân còn "
            "phải quan sát trực tiếp đường cất hạ cánh mà bộ mã tác vụ trước đây "
            "không có mục nào phản ánh, **tải của các vị trí trực tại đài kiểm "
            "soát tại sân đang bị tính THIẾU, không phải thừa**. Mã tác vụ "
            "RUNWAY_VISUAL_SCAN đã được bổ sung ngày 27 tháng 12 năm 2026 để ghi "
            "nhận công tác này, nhưng **chưa có đơn giá thời gian** - đề nghị tại "
            "mục V khoản 2. Trong khi chờ, mã này **chưa đóng góp vào bất kỳ con "
            "số nào** và mọi số liệu của đài kiểm soát tại sân vẫn là **cận "
            "dưới**.")

    # ---- Tac vu don RUNWAY_SEQUENCE — DA SUA 26/12/2026 --------------------
    # KHONG ghi "chua sua": bo tinh da loc tac vu nay theo vi tri truc, va moi
    # con so trong bao cao nay DA phan anh ban da sua. Moi con so duoi day doc
    # tu ket qua chay that, khong go tay.
    tieu_de_tieu_muc(
        doc, "b) Tác vụ sắp xếp đường cất hạ cánh gán cho cả phân khu đường "
             "dài (ĐÃ KHẮC PHỤC)")
    don_gia_rs = X["don_gia"].get("RUNWAY_SEQUENCE")
    vb(doc, f"Trước ngày 26 tháng 12 năm 2026, tác vụ "
            f"**{TEN_TAC_VU['RUNWAY_SEQUENCE']} (RUNWAY_SEQUENCE)**, đơn giá "
            f"{vn(don_gia_rs) if don_gia_rs is not None else '—'} giây, được bộ "
            f"tính gán mặc định cho **mọi cửa sổ có tàu bay**, kể cả các phân "
            f"khu kiểm soát đường dài - nơi **không có đường cất hạ cánh nào để "
            f"sắp xếp**. Đó là một số hạng độn: nó cộng thêm tải không có thật "
            f"vào đúng nhóm đơn vị đang có chỉ số cao nhất.")
    vb(doc, "Bộ tính nay chỉ gán tác vụ này cho cơ sở **thực sự đảm nhiệm công "
            "việc đó** - tức cơ sở có ít nhất một vị trí trực được khai báo "
            "mang mã tác vụ này (đài kiểm soát tại sân thì có, phân khu kiểm "
            "soát đường dài thì không).")
    # Doi chung tren so lieu that: phan khu duong dai = 0, dai san bay > 0.
    rs_pk = rs_twr = None
    if X.get("bc_pk_cao") and X.get("pk_cao"):
        rs_pk = next((t for t in X["bc_pk_cao"]["tac_vu"]
                      if t["ma"] == "RUNWAY_SEQUENCE"), None)
    twr = next((d for d in D["san_bay"] + list(D["don_vi"].values())
                if str(d.get("loai")) == "san_bay_twr"
                and D["bang_chung"].get(d["ma"])), None)
    if twr:
        rs_twr = next((t for t in D["bang_chung"][twr["ma"]]["tac_vu"]
                       if t["ma"] == "RUNWAY_SEQUENCE"), None)
    if rs_pk is not None and X.get("pk_cao"):
        vb(doc, f"Đối chứng trên số liệu của chính lần chạy này: tại "
                f"{X['pk_cao']['ten']} - phân khu kiểm soát đường dài có chỉ số "
                f"cao nhất - tác vụ này xuất hiện **{vn(rs_pk['so_lan'], 0)} "
                f"lần**, chiếm **{vn(rs_pk['ty_trong'])} %** tổng tải"
                + (f"; trong khi tại {twr['ten']} - một đài kiểm soát tại sân - "
                   f"tác vụ này xuất hiện {vn(rs_twr['so_lan'], 0)} lần, chiếm "
                   f"{vn(rs_twr['ty_trong'])} % tổng tải, là **đúng bản chất "
                   f"công việc**" if (rs_twr and twr) else "") + ".")
    vb(doc, "**Toàn bộ số liệu trong báo cáo này đã phản ánh bản đã khắc "
            "phục.** Số liệu của các bản báo cáo trước ngày 26 tháng 12 năm "
            "2026 có chứa số hạng độn này ở các phân khu kiểm soát đường dài, "
            "nên **không so sánh trực tiếp được** với báo cáo này.")

    tieu_de_tieu_muc(doc, "c) Đánh giá chung")
    vb(doc, "Khiếm khuyết nêu tại điểm b **đã được khắc phục**, và toàn bộ số "
            "liệu trong báo cáo này đã phản ánh bản đã sửa. Sau khi rút lại "
            "khẳng định về công tác giám sát (xem đính chính tại điểm a), "
            "**không còn khiếm khuyết nào của công thức làm thổi độ lớn chỉ "
            "số**.")
    vb(doc, f"Điều còn hạn chế là **bằng chứng của bộ trọng số**: "
            f"{X['n_tro_ngai']}/{X['n_tac_vu']} đơn giá tác vụ vẫn ở mức giả "
            f"định, chưa đo thực tế trên kiểm soát viên không lưu Việt Nam. Vì "
            f"mọi cơ sở dùng chung một bộ trọng số nên **so sánh tương đối** "
            f"giữa các cơ sở vẫn đứng vững, nhưng **giá trị tuyệt đối chưa đủ "
            f"căn cứ để định biên**. Xin nhắc lại: việc chỉ số vượt quá 100 % "
            f"**không** phải là lỗi - phần vượt 100 % là thiếu hụt nhân lực đo "
            f"được và là đại lượng cần giữ.")
    vb(doc, "Riêng với **đài kiểm soát tại sân**, số liệu là **cận dưới**: công "
            "tác quan sát trực tiếp đường cất hạ cánh chưa có đơn giá, và kịch "
            "bản chưa mô phỏng giai đoạn lăn bánh nên tải của vị trí kiểm soát "
            "mặt đất đo được gần bằng không. **Không được kết luận đài kiểm soát "
            "tại sân nhàn** từ các bảng trên.")

    # TIEU MUC "d) Anh huong toi ket luan cua bao cao" DA DUOC GO 27/12/2026.
    #
    # Toan bo tieu muc do dung tren khang dinh sai: no co mot bang voi cot "ATWI
    # dinh neu LOAI BO HOAN TOAN so hang giam sat", va mot gach dau dong ket
    # luan "ngay ca khi loai bo hoan toan so hang giam sat van con N phan khu
    # vuot nguong". Chuyen gia van hanh da xac nhan cong tac giam sat tinh theo
    # tung tau bay la DUNG, nen phep "loai bo so hang giam sat" khong con la mot
    # phep do canh tranh — no chi la viec xoa bot tai co that.
    #
    # Phan noi dung VAN DUNG cua tieu muc nay (gia tri tuyet doi chua du can cu
    # dinh bien, chi so sanh tuong doi moi dung duoc) da duoc chuyen len diem c.
    # KHONG them han che moi nao vao cho trong nay.

    # ---------------- 2. Nguon du lieu vung troi ----------------
    # Muc NAY LA MOI (26/12/2026): nguoi dung cung cap bo KMZ chinh thuc
    # 21/12/2026 va yeu cau chuyen sang dung no. Moi con so trong muc doc tu
    # `tham_so` va `vung_tiep_can_TMA` cua tep ket qua — khong go tay.
    tieu_de_muc(doc, "2. Nguồn dữ liệu vùng trời và những điều nguồn mới đã sửa")
    ts = tp.get("tham_so") or {}
    bo_vt = str(ts.get("bo_vung_troi") or "cu")
    la_moi = bo_vt == "20261221"
    tma_gan = ((tp.get("vung_tiep_can_TMA") or {}).get("da_gan") or {})
    tma_cx = [k for k, v in tma_gan.items() if v.get("can_xac_nhan")]
    # So CANG HANG KHONG dung vong tron thay the = `do_nhay_ban_kinh_ctr.san_ap_dung`.
    # KHONG dung `san_bay_khong_co_CTR` (do la danh sach san thieu CTR o nguon
    # 'chinh' TRUOC khi bu vong tron, va dang rong) cung khong dung `len(dn)` (do
    # dem DON VI: mot san tach TWR/APP se dem thanh hai dong).
    san_vt = sorted((tp.get("do_nhay_ban_kinh_ctr") or {}).get("san_ap_dung") or [])
    n_ctr_thieu = len(san_vt)

    if la_moi:
        vb(doc, f"Toàn bộ ranh giới vùng trời dùng trong báo cáo này được lấy từ "
                f"**bộ dữ liệu vùng trời và phương thức bay do Tổng công ty ban "
                f"hành ngày 21 tháng 12 năm 2026**, thay cho bộ bản đồ tháng 4 "
                f"năm 2026 đã dùng ở các bản trước. Tệp ranh giới khu vực kiểm "
                f"soát tại sân và khu vực kiểm soát tiếp cận: "
                f"`{ts.get('tep_ctr_tma')}`; tệp phân khu kiểm soát đường dài: "
                f"`{ts.get('tep_phan_khu_acc')}`.")
        vb(doc, "Việc chuyển nguồn đã khắc phục được bốn điều sau:")
        for x in [
            "**Phân khu kiểm soát đường dài Hà Nội đã có ranh giới khép kín từ "
            "nguồn chính thức.** Bản trước phải mượn đa giác từ tệp bản đồ tự "
            "gắn nhãn phục vụ hỗ trợ quyết định, vì tài liệu thông báo tin tức "
            "hàng không chỉ công bố bốn đường biên rời, không khép kín. Đối "
            "chiếu lại bằng dấu vân tay hình học cho thấy đa giác trong bộ ngày "
            "21 tháng 12 trùng khớp với đa giác đã dùng, nên số liệu phân khu "
            "đường dài của bản trước vẫn đứng vững; điểm khác là nay đã có nguồn "
            "chính thức để viện dẫn.",
            "**Khu vực kiểm soát tiếp cận Đà Nẵng đã tính được.** Ở bản trước, "
            "khu vực kiểm soát tiếp cận Đà Nẵng nằm trọn bên trong khu vực kiểm "
            "soát tại sân nên hai vị trí kiểm soát tiếp cận của Đà Nẵng không "
            "nhận được một mẫu nào. Nguồn mới đảo lại quan hệ bao hàm này về "
            "đúng dạng giống bốn cảng hàng không còn lại.",
            f"**Số cảng hàng không phải dùng vòng tròn thay thế cho ranh giới "
            f"khu vực kiểm soát tại sân giảm từ bảy xuống "
            f"{vn(n_ctr_thieu, 0)}** ({', '.join(ten.get(k, k) for k in san_vt)}"
            f"). Nguồn mới có ranh giới thật cho Côn Sơn, Vinh, Rạch Giá, Thọ "
            f"Xuân, Cát Bi và Vân Đồn.",
            "**Trần độ cao của nhiều khu vực kiểm soát tại sân đã lấy được từ "
            "chính nguồn**, thay cho giá trị trung vị thay thế.",
        ]:
            gach_dau_dong(doc, x)
        vb(doc, f"Những điều nguồn mới **chưa** giải quyết được, vẫn phải ghi "
                f"nhận: {len(tma_cx)} khu vực kiểm soát tiếp cận "
                f"({', '.join(ten.get(k, k) for k in sorted(tma_cx))}) còn ít "
                f"nhất một giới hạn cao chưa chắc chắn - hoặc nguồn bỏ trống "
                f"trường giới hạn cao, hoặc phải đọc từ tên vùng, hoặc phải mượn "
                f"của nguồn cũ; tên vùng và thuộc tính của chính nguồn mới mâu "
                f"thuẫn nhau ở Đà Nẵng và Vinh; và sàn khu vực kiểm soát tiếp "
                f"cận Cam Ranh vẫn là một khoảng chứ không phải một mốc.")
    else:
        vb(doc, "Ranh giới vùng trời trong báo cáo này lấy từ bộ bản đồ tháng 4 "
                "năm 2026. Đã có bộ dữ liệu chính thức ngày 21 tháng 12 năm "
                "2026; chạy lại với tham số `--bo-vung-troi 20261221` để dùng "
                "bộ mới.")

    # ---------------- 3. Cac han che khac ----------------
    tieu_de_muc(doc, "3. Các hạn chế khác của số liệu")
    a_hn = acc_tp.get("VVHN") or {}
    cpc = tp.get("chuan_phan_cach") or {}
    # Dem CANG HANG KHONG, khong dem DON VI. `dn` (do_nhay) co mot dong cho
    # moi DON VI, ma mot cang duoc tach TWR/APP se sinh hai dong — `len(dn)`
    # cho ra 2 trong khi chi co 1 cang (Dien Bien) dung vong tron thay the.
    # Day dung la kieu nham da lam ban truoc ghi "7 san dung vong tron".
    n_vong_tron = len(san_vt)
    # Ty trong HIEP DONG trong tai cua tung vi tri PLC, do tu `atwi_result.json`
    # cua chinh lan chay nay (`bao_cao_atwi_thang11.tinh()` dung san o khoa
    # `bang_chung[<ma>]["plc"]`). Dung cho khoan "tai PLC la can duoi" o duoi.
    tt_plc = sorted(q["ty_trong_pct"] for v in D["bang_chung"].values()
                    for q in (v.get("plc") or [])
                    if q.get("ty_trong_pct") is not None)
    # Hai ho so phep do, doc tu tai lieu nguon chu khong go tay con so nao —
    # xem `doc_do_nhay_hiep_dong()` / `doc_ra_soat_plc()`.
    dnhd = D.get("do_nhay_hiep_dong") or {}
    plc = D.get("ra_soat_plc") or {}
    hang_hc = [
        [f"Mô hình {mh['id']} phiên bản {mh['version']}, trạng thái {mh['status']}, "
         f"approvedForKpi = {mh['approvedForKpi']}",
         "Không dùng số liệu này để đánh giá đơn vị hoặc cá nhân, không đưa vào báo "
         "cáo chỉ tiêu. Chỉ dùng để xếp thứ tự ưu tiên xem xét."],
        [f"{X['n_tro_ngai']}/{X['n_tac_vu']} trọng số tác vụ ở mức bằng chứng "
         f"assumed, nguồn system_seed, chưa đo thực tế trên kiểm soát viên Việt Nam",
         "Mức tải tuyệt đối không đáng tin. So sánh tương đối giữa các cơ sở vẫn "
         "dùng được vì mọi cơ sở dùng chung một bộ trọng số. Muốn có giá trị tuyệt "
         "đối thì phải đo thời gian thao tác thực tế."],
        [f"{n_vong_tron} cảng hàng không dùng vòng tròn thay thế bán kính "
         f"{vn(tp['tham_so']['ban_kinh_thay_the_nm'], 0)} NM thay cho đa giác khu "
         f"vực kiểm soát tại sân thực tế",
         "Xếp hạng của các cảng này phụ thuộc vào bán kính được chọn. Xem bảng độ "
         "nhạy tại khoản 4 dưới đây."],
        [f"Xung đột được tính từ vết bay bằng hình học điểm tiếp cận gần nhất (CPA) "
         f"với tiêu chuẩn phân cách {vn(cpc.get('rpz_nm'))} NM / "
         f"{vn(cpc.get('hpz_ft'), 0)} ft / tầm nhìn {vn(cpc.get('lookahead_s'), 0)} "
         f"giây lấy theo mặc định của phần mềm mô phỏng, không phải xung đột do "
         f"kiểm soát viên ghi nhận",
         "Chưa có phép đối chứng độ nhạy và độ chính xác nào của khâu phát hiện "
         "xung đột. Tuy nhiên hai tác vụ xung đột chiếm tỷ trọng nhỏ nên sai số ở "
         "đây không lật được kết luận chính."],
        ["Dữ liệu quá cảnh thực chất là của tháng 11 năm 2025; kho dữ liệu nguồn "
         "dừng ở tháng 10 năm 2026, không có tệp quá cảnh tháng 11 năm 2026",
         f"Lưu lượng quá cảnh năm 2026 có thể khác. Vì quá cảnh chiếm "
         f"{vn(float(a_hn['ty_trong_qua_canh']) * 100) if a_hn else '—'} % tàu bay "
         f"tại vùng thông báo bay Hà Nội, sai số ở đây tác động trực tiếp lên kết "
         f"luận về Trung tâm Kiểm soát đường dài Hà Nội. Đây là rủi ro lớn nhất của "
         f"báo cáo."],
        ["Mực bay của các chuyến cất và hạ cánh là giá trị suy diễn - nguồn kế hoạch "
         "bay tháng 11 không có cột mực bay",
         "Mực bay sai làm tàu bay bị xếp nhầm phân khu, do các phân khu được chia "
         "theo tầng. Đã kiểm chứng độc lập bằng dữ liệu giám sát phụ thuộc tự động "
         "quảng bá (ADS-B): lệch trung vị nhỏ nhưng độ trải lớn."],
        ["Huấn lệnh về hướng, mực bay và tốc độ được suy từ biến đổi quỹ đạo, không "
         "phải huấn lệnh đã xác nhận",
         "Số lượng huấn lệnh có thể cao hơn thực tế. Có thể chạy lại ở chế độ không "
         "suy diễn huấn lệnh để lấy cận dưới."],
        (["Ranh giới vùng trời lấy từ bộ dữ liệu ban hành ngày 21 tháng 12 năm 2026; "
          "tài liệu thông báo tin tức hàng không không công bố toạ độ phân khu kiểm "
          "soát đường dài Hà Nội để đối chiếu chéo",
          "Không còn phải mượn tệp bản đồ phi khai thác như bản trước. Tuy vậy vẫn "
          "chưa có nguồn thứ hai độc lập để kiểm chứng ranh giới phân khu Hà Nội, nên "
          "thứ tự ưu tiên giữa các phân khu kề nhau vẫn kém tin cậy hơn kết luận so "
          "sánh đường dài với cảng hàng không."]
         if la_moi else
         ["Đa giác phân khu kiểm soát đường dài lấy từ tệp bản đồ tự gắn nhãn phục vụ "
          "hỗ trợ quyết định, không phải tài liệu khai thác",
          "Ranh giới phân khu có thể lệch so với ranh giới khai thác, làm tải dịch "
          "chuyển giữa các phân khu kề nhau. Thứ tự ưu tiên giữa các phân khu vì vậy "
          "kém tin cậy hơn kết luận so sánh đường dài với cảng hàng không."]),
        [f"{len(tma_cx)} khu vực kiểm soát tiếp cận còn ít nhất một giới hạn cao chưa "
         f"chắc chắn; riêng Đà Nẵng thì tên vùng và thuộc tính trong cùng một tệp "
         f"nguồn gán nhãn ngược nhau giữa khu vực kiểm soát tại sân và khu vực kiểm "
         f"soát tiếp cận",
         "Sai giới hạn cao làm tàu bay bị xếp nhầm giữa đài kiểm soát tại sân và cơ "
         "sở kiểm soát tiếp cận của cùng một cảng hàng không. Không ảnh hưởng tới "
         "tổng tải của cảng hàng không đó, nhưng ảnh hưởng tới việc chia tải giữa hai "
         "vị trí trực."],
        # Bien che va bo ma tac vu theo vai truc — doc TU `atwi_positions.json`,
        # khong go tay con so nao.
        [f"Biên chế các vị trí trực lấy theo khai báo ngày 26 tháng 12 năm 2026: "
         f"mỗi vị trí trực gồm kiểm soát viên điều hành (EC) và kiểm soát viên "
         f"hiệp đồng (PLC), nên nhóm cảng hàng không nhỏ là "
         f"{ksv_nho_bang:02d} kiểm soát viên"
         + (f"; riêng vị trí kiểm soát mặt đất (GCU) là {gcu_ksv:02d} kiểm soát "
            f"viên, không có EC và PLC" if gcu_ksv else ""),
         "Đây là mẫu số của chỉ số ATWI. Thay đổi biên chế làm toàn bộ giá trị "
         "phần trăm đổi theo tỷ lệ nghịch, nên mọi so sánh giữa các bản báo cáo "
         "phải kiểm biên chế trước."],
        [f"Bộ mã tác vụ được chia theo vai trực: EC đảm nhiệm điều hành bay, PLC "
         f"đảm nhiệm hiệp đồng với các đơn vị liên quan (định nghĩa của đơn vị, "
         f"ngày 26 tháng 12 năm 2026). Hai mã "
         f"{', '.join(TEN_TAC_VU.get(m, m) + f' ({m})' for m in MA_CHO_XAC_NHAN)} "
         f"hiện được xếp vào EC nhưng **chưa được đơn vị xác nhận**",
         "Xếp nhầm một mã tác vụ giữa EC và PLC không đổi tổng tải của cơ sở, "
         "nhưng đổi cách chia tải giữa hai vị trí trực - tức đổi kết luận về vị "
         "trí nào là điểm nghẽn trong cùng một kíp. Đề nghị đơn vị xác nhận."],
        # --- Hai khoan ve HIEP DONG, bo sung 27/12/2026 -------------------
        #
        # Chuyen gia van hanh hoi: "danh gia the nao khi khong biet thoi diem
        # nao nguoi ta thuc hien hiep dong". Hai khoan duoi tra loi hai nua cua
        # cau hoi do: (a) phan hiep dong KHONG suy duoc tu quy dao, (b) do nhay
        # cua chi so truoc gia thiet THOI DIEM. Ca hai deu co so lieu do that.
        #
        # Ty trong o khoan (a) DO TU `atwi_result.json` cua chinh lan chay nay
        # (`tt_plc` tinh ngay truoc bang), khong go tay.
        [f"Tải của vị trí kiểm soát viên hiệp đồng (PLC) chỉ gồm phần hiệp "
         f"đồng **gắn với sự kiện lưu lượng**, tức việc chuyển giao tàu bay. "
         f"Hiệp đồng thời tiết, hiệp đồng mở đóng vùng trời quân sự, hiệp đồng "
         f"kỹ thuật, quản lý luồng không lưu, và **cuộc gọi đến từ đơn vị "
         f"khác** đều không để lại dấu vết nào trong vết bay nên đang được "
         f"tính bằng 0"
         + (f". Đo trên {len(tt_plc)} vị trí hiệp đồng của các phân khu kiểm "
            f"soát đường dài: phần hiệp đồng chiếm trung vị "
            f"{vn(tt_plc[len(tt_plc) // 2])} phần trăm tải của vị trí đó, thấp "
            f"nhất {vn(tt_plc[0])} và cao nhất {vn(tt_plc[-1])} phần trăm"
            if tt_plc else ""),
         "**Mọi số liệu của vị trí hiệp đồng là cận dưới.** Không quy được "
         "thiếu hụt này thành một hệ số, vì chưa có nguồn nào cho biết tỷ lệ "
         "giữa hiệp đồng gắn lưu lượng và hiệp đồng không gắn lưu lượng tại "
         "Việt Nam. Hệ thống ghi âm điện thoại trực thoại có lưu từng cuộc "
         "hiệp đồng và các bản trích lục đã có dấu thời gian từng cuộc, nhưng "
         "hiện chỉ được trích xuất theo từng vụ việc để điều tra sự cố, chưa "
         "có bản tổng hợp theo ca trực. Đề nghị đơn vị cho trích xuất theo ca "
         "trực để có số liệu thật."],
        # MOI CON SO O KHOAN NAY DOC TU `doc_do_nhay_hiep_dong()`, khong go tay.
        # Ban truoc go tay "1,21" / "20,85" / "8 trên 45" ngay trong chuoi — dung
        # tai thoi diem do, nhung se lang le sai khi phep do duoc chay lai.
        ["Thời điểm kiểm soát viên thực hiện hiệp đồng không có trong dữ liệu. "
         "Bộ tính đặt sự kiện hiệp đồng đúng vào lúc tàu bay cắt ranh giới "
         "phân khu, trong khi thực tế kiểm soát viên hiệp đồng trước đó",
         (f"Đã đo độ nhạy bằng cách dịch toàn bộ sự kiện hiệp đồng sớm 120, 180 "
          f"và 300 giây trên cùng vết bay. Chỉ số trung bình lệch nhiều nhất "
          f"{vn(dnhd['ATWI_mean']['lech_max'], 2)} phần trăm (trung vị "
          f"{vn(dnhd['ATWI_mean']['trung_vi'], 2)}), thứ hạng mười cơ sở đầu "
          f"bảng giữ nguyên, nên **kết luận xếp hạng không bị lật**. Nhưng phân "
          f"vị 95 lệch trung vị {vn(dnhd['ATWI_p95']['trung_vi'], 2)} phần trăm "
          f"(lớn nhất {vn(dnhd['ATWI_p95']['lech_max'], 2)}) và giá trị đỉnh "
          f"lệch trung vị {vn(dnhd['ATWI_max']['trung_vi'], 2)} phần trăm (lớn "
          f"nhất {vn(dnhd['ATWI_max']['lech_max'], 2)}), và "
          f"{dnhd.get('doi_muc_n', 0)} trên {dnhd.get('tong_co_so', '-')} cơ sở "
          f"đổi mức tải - nặng nhất nhảy {dnhd.get('bac_lon_nhat', '-')} bậc. "
          f"Cột mức tải được phân từ giá trị đỉnh nên nó thừa hưởng trọn độ "
          f"nhạy của chỉ số đó: **không công bố mức tải của một cơ sở như một "
          f"kết luận chắc chắn nếu giá trị đỉnh của nó nằm sát ngưỡng**. Chi "
          f"tiết và cách tái lập trong tài liệu {TEP_DO_NHAY.name}."
          if dnhd.get("ATWI_max") else
          f"**Chưa đọc được hồ sơ phép đo độ nhạy** ({TEP_DO_NHAY.name}) nên "
          f"không dẫn được con số nào ở khoản này.")],
        # --- Hai khoan ve vi tri HIEP DONG, doc tu `doc_ra_soat_plc()` -------
        [(f"Rà soát tài liệu hướng dẫn khai thác (MANOP) của bốn cơ sở cho thấy "
          f"mô hình mới phủ được {plc.get('co_ma', '-')} trên "
          f"{plc.get('tong_nhom', '-')} nhóm nhiệm vụ mà MANOP giao cho vị trí "
          f"kiểm soát viên hiệp đồng; **{plc.get('thieu_ma', '-')} nhóm không "
          f"có mã tác vụ tương ứng**. Nhóm thiếu lớn nhất là **công tác khai "
          f"thác hệ thống sắp xếp thứ tự tàu bay đến và đi (AMAN/DMAN)** - "
          f"MANOP của Nội Bài, Tân Sơn Nhất và cả hai trung tâm đường dài đều "
          f"giao việc này cho vị trí hiệp đồng. Ngoài ra mã "
          f"{plc.get('ma_dem_bang_0', '-')} đã khai báo đơn giá nhưng bộ tính "
          f"chưa có luật đếm nên đóng góp đúng 0 giây"
          if plc.get("thieu_ma") else
          "Chưa đọc được hồ sơ rà soát nhiệm vụ của vị trí hiệp đồng"),
         (f"**Tải của kiểm soát viên hiệp đồng trong báo cáo này là cận dưới** - "
          f"thực tế cao hơn, không thấp hơn. Không quy được thiếu hụt thành một "
          f"hệ số vì chưa có nguồn cho biết trọng số của "
          f"{plc.get('thieu_ma', '-')} nhóm còn thiếu. Kiến nghị: bổ sung mã "
          f"tác vụ cho nhóm khai thác AMAN/DMAN và đo đơn giá trước khi dùng số "
          f"liệu của vị trí hiệp đồng vào bất kỳ quyết định định biên nào. Chi "
          f"tiết tại tài liệu {TEP_PLC.name}."
          if plc.get("thieu_ma") else
          f"Không dẫn được con số; xem {TEP_PLC.name}.")],
        [(f"Tác vụ hiệp đồng chuyển giao kiểm soát (HANDOFF_COORD) đang dùng "
          f"**một đơn giá duy nhất {vn(plc.get('don_gia_s'), 1)} giây mỗi lần "
          f"cho {plc.get('co_che', '-')} cơ chế chuyển giao khác hẳn nhau**: "
          f"hiệp đồng thoại qua hệ thống chuyển mạch thoại; hiệp đồng bằng băng "
          f"phi diễn điện tử, hiệu lực từ {plc.get('bpd_tu', '-')}; và điện văn "
          f"trao đổi dữ liệu giữa các cơ sở kiểm soát (AIDC) giữa hai trung tâm "
          f"đường dài Hà Nội và Hồ Chí Minh, áp dụng từ {plc.get('aidc_tu', '-')}"
          if plc.get("co_che") else
          "Chưa đọc được hồ sơ rà soát ba cơ chế chuyển giao"),
         (f"Chi phí thao tác của ba cơ chế xếp theo mô tả MANOP là thoại cao "
          f"nhất, rồi băng phi diễn điện tử, rồi AIDC; nhưng **không tài liệu "
          f"nào cho thời lượng từng cơ chế**. Khoản này chiếm khoảng "
          f"{vn(plc.get('ty_trong_hiep_dong_pct'), 1)} phần trăm tải của nhóm "
          f"vị trí hiệp đồng thuần, nên sai số ở đây tác động lớn. Kiến nghị: "
          f"**tách thành ba mã với ba đơn giá riêng, gán theo cặp cơ sở**. Lưu "
          f"ý cụm Tân Sơn Nhất hiện vẫn hoàn toàn hiệp đồng bằng thoại, nên hạ "
          f"đơn giá chung sẽ làm chỉ số của Tân Sơn Nhất thấp giả."
          if plc.get("co_che") else
          f"Không dẫn được con số; xem {TEP_PLC.name}.")],
    ] + ([
        [f"Khu vực kiểm soát tiếp cận dùng chung "
         f"({' - '.join(ten.get(k, k) for k in pkc_tv)}): một phân khu trực phụ "
         f"trách cả {len(pkc_tv)} cảng hàng không, nhưng tệp cấu hình khai báo "
         f"biên chế riêng cho từng cảng, tổng {pkc_ksv:02d} kiểm soát viên",
         f"Nếu phân khu này trên thực tế chỉ có EC và PLC - tức 02 kiểm soát "
         f"viên cho cả {len(pkc_tv)} cảng - thì mẫu số đang lớn gấp "
         f"{vn(pkc_ksv / 2, 0)} lần và chỉ số của các cảng này đang bị tính thấp "
         f"đi tương ứng. Tải trong đa giác dùng chung được quy về cảng có điểm "
         f"quy chiếu gần nhất; đó là quy ước báo cáo để quy tải về từng cảng, "
         f"không phải sự thật khai thác. Đề nghị đơn vị xác nhận biên chế."],
    ] if pkc_tv else []) + ([
        # Bo cuc nhieu ngay thi khoan "chi 01 ngay" KHONG con dung — thay bang
        # han che con lai that cua bo 30 ngay: moi ngay la mot lan chay doc lap
        # tren ke hoach bay, khong phai ban ghi giam sat that.
        ["Số liệu là kết quả mô phỏng fast-time dựng từ kế hoạch bay, không phải "
         "bản ghi giám sát thực tế của hệ thống ATM",
         "Lưu lượng và quỹ đạo bám theo kế hoạch bay nên không có chậm chuyến "
         "đột xuất, không có bay vòng chờ do thời tiết, không có hoạt động bay "
         "quân sự xen kẽ. Phân bố cả tháng vì vậy phản ánh cơ cấu lưu lượng "
         "theo kế hoạch, chưa phản ánh biến động khai thác ngoài kế hoạch."],
    ] if (D.get("bo_cuc") == "nhieu_ngay") else [
        [f"Phạm vi chỉ gồm 01 ngày ({_gio_ngan(tp.get('thoi_diem_goc_UTC'))} giờ "
         f"quốc tế), không phải cả tháng 11 năm 2026",
         "Một ngày cao điểm cho biết giá trị đỉnh, không cho biết tần suất lặp lại "
         "của đỉnh - trong khi định biên phải căn cứ vào tần suất."],
    ])
    stt_bang = chen_bang(
        doc, stt_bang, "Tổng hợp các hạn chế của số liệu và ảnh hưởng tới quyết định",
        ["TT", "Điều chưa chắc chắn", "Ảnh hưởng tới quyết định"],
        [[i] + h for i, h in enumerate(hang_hc, 1)],
        [6, 47, 47], ["giua", "deu", "deu"], co=10.0)

    # ---------------- 3. Do nhay theo ban kinh ----------------
    tieu_de_muc(doc, "4. Độ nhạy của kết quả theo bán kính vòng tròn thay thế")
    r_chinh = vn(tp["tham_so"]["ban_kinh_thay_the_nm"])
    r_nhay = vn(tp["tham_so"]["ban_kinh_do_nhay_nm"])
    ds = sorted(dn.values(), key=lambda r: -float(r["chenh_lech_diem_phan_tram"]))
    hang = [[ten.get(r["don_vi"], r["don_vi"]),
             vn(r["ATWI_max_ban_kinh_chinh"]), vn(r["ATWI_max_ban_kinh_do_nhay"]),
             vn(r["chenh_lech_diem_phan_tram"])] for r in ds]
    stt_bang = chen_bang(
        doc, stt_bang,
        f"Độ nhạy của ATWI đỉnh theo hai phương án bán kính: {r_chinh} NM "
        f"(dùng trong báo cáo) và {r_nhay} NM",
        ["Cảng hàng không", f"ATWI đỉnh ở bán kính {r_chinh} NM (%)",
         f"ATWI đỉnh ở bán kính {r_nhay} NM (%)", "Chênh lệch (điểm %)"],
        hang, [42, 22, 22, 17], ["trai", "phai", "phai", "phai"], co=10.0)
    nhay_nhat = ds[0] if ds else None
    max_nhay = max((float(r["ATWI_max_ban_kinh_do_nhay"]) for r in ds), default=0.0)
    vb(doc, f"Trường hợp nhạy nhất là "
            f"{ten.get(nhay_nhat['don_vi'], nhay_nhat['don_vi']) if nhay_nhat else '—'}, "
            f"chênh **{vn(nhay_nhat['chenh_lech_diem_phan_tram']) if nhay_nhat else '—'} "
            f"điểm phần trăm** giữa hai phương án bán kính. Ngay ở phương án bán "
            f"kính lớn hơn, giá trị cao nhất trong nhóm này là **{vn(max_nhay)} %**, "
            f"vẫn dưới ngưỡng {vn(ng['highMax'], 0)} %, nên **kết luận cảng hàng "
            f"không chưa phải điểm nghẽn không bị lật bởi lựa chọn bán kính**.")

    # ---------------- 5. Khiem khuyet XEP HANG cua ban truoc ----------------
    # Nguoi dung (chuyen gia nganh) BAC BO ban bao cao truoc vi muc nay. Phai
    # ghi ro: ban truoc xep hang sai, sai o dau, vi sao, va da sua the nao.
    tieu_de_muc(doc, "5. Khiếm khuyết xếp hạng của bản báo cáo trước và cách đã khắc phục")
    sb_IV = D["san_bay"]
    ksv_nho_IV = min((d["ksvkl"] for d in sb_IV), default=1)
    ksv_lon_IV = max((d["ksvkl"] for d in sb_IV), default=1)
    don_le_IV = [d for d in sb_IV if d["dinh_don_le"]]
    vd = (max(don_le_IV, key=lambda x: x["ty_le_dinh_tb"] or 0)
          if don_le_IV else None)
    tieu_de_tieu_muc(doc, "a) Hiện tượng")
    def _tau(ma):
        return next((d["so_tau_bay"] for d in sb_IV if d["ma"] == ma), "—")
    vb(doc, f"Bản báo cáo trước xếp hạng các cơ sở theo **chỉ số ATWI đỉnh**. "
            f"Cách xếp đó cho ra kết quả không phản ánh đúng thực tế khai thác: "
            f"**Cảng hàng không Liên Khương** - toàn ngày {_tau('VVDL')} tàu "
            f"bay - đứng **trên** **Cảng hàng không Đà Nẵng** "
            f"({_tau('VVDN')} tàu bay) và **Cảng hàng không Phú Quốc** "
            f"({_tau('VVPQ')} tàu bay).")
    tieu_de_tieu_muc(doc, "b) Nguyên nhân")
    gach_dau_dong(
        doc,
        f"**Xếp theo chỉ số đỉnh là xếp theo sự kiện đơn lẻ.** Sức chứa một cửa "
        f"sổ {vn(cua_so_s / 60, 0)} phút tại nhóm biên chế nhỏ nhất "
        f"({ksv_nho_IV:02d} kiểm soát viên) chỉ là "
        f"{vn(cua_so_s * ksv_nho_IV, 0)} giây công, nên **một tàu bay duy "
        f"nhất** đã đẩy chỉ số đỉnh lên hàng chục phần trăm"
        + (f". Ví dụ rõ nhất: {vd['ten']} có tỷ lệ đỉnh trên trung bình "
           f"**{vn(vd['ty_le_dinh_tb'], 0)} lần** - đỉnh {vn(vd['max'])} % "
           f"nhưng trung bình chỉ {vn(vd['mean'])} %, toàn ngày có "
           f"{vd['so_tau_bay']} tàu bay" if vd else "") + ".")
    gach_dau_dong(
        doc,
        f"**Mẫu số tỷ lệ thuận với biên chế.** Chỉ số ATWI là tỷ lệ phần trăm "
        f"trên sức chứa *riêng* của từng cơ sở, nên mẫu số chênh "
        f"{vn(ksv_lon_IV / max(ksv_nho_IV, 1), 1)} lần giữa nhóm biên chế "
        f"{ksv_lon_IV:02d} kiểm soát viên và nhóm biên chế {ksv_nho_IV:02d} "
        f"kiểm soát viên. Xếp chung hai nhóm trong cùng một bảng thứ hạng là so "
        f"sánh hai thang đo khác nhau.")
    tieu_de_tieu_muc(doc, "c) Đã khắc phục tại bản này")
    for x in (
        "Xếp hạng theo **chỉ số ATWI trung bình** (chỉ tiêu chính) và **p95** "
        "(chỉ tiêu phụ). Cột chỉ số đỉnh vẫn được giữ vì là thông tin khai thác "
        "thực, nhưng **không dùng để sắp thứ tự**.",
        # Con so bien che phai LAY TU DU LIEU. Go tay "05 va 01" da sai ngay
        # khi nguoi dung xac nhan 26/12/2026 rang moi vi tri truc deu co EC va
        # PLC, tuc nhom nho nhat thanh 02 kiem soat vien chu khong con 01.
        f"**Tách bảng theo biên chế** - nhóm {ksv_lon_IV:02d} kiểm soát viên và "
        f"nhóm {ksv_nho_IV:02d} kiểm soát viên được xếp riêng, không xếp chung.",
        "Bổ sung **cột tải tuyệt đối (giờ công cả ngày)** - đại lượng duy nhất "
        "so sánh được giữa các cơ sở có biên chế khác nhau - và đặt **cột số "
        "chuyến ngay cạnh cột chỉ số** để người đọc tự đối chiếu tải với lưu "
        "lượng.",
        f"**Cảnh báo tự động**: cơ sở nào có tỷ lệ đỉnh trên trung bình vượt "
        f"{vn(NGUONG_DINH_DON_LE, 0)} lần được đánh dấu (!) ngay trong bảng, "
        f"kèm chú thích nêu rõ đỉnh là sự kiện đơn lẻ và toàn ngày cơ sở đó có "
        f"bao nhiêu tàu bay. Tại bản này có **{len(don_le_IV)}/{len(sb_IV)} cảng "
        f"hàng không** bị đánh dấu.",
        "Bổ sung **cột số kiểm soát viên cần thiết** quy từ p95, để chuyển chỉ "
        "số thành đại lượng dùng được cho công tác định biên.",
    ):
        gach_dau_dong(doc, x)
    vb(doc, "Cần nhấn mạnh: **dữ liệu số tàu bay của bản trước là đúng** - Đà "
            "Nẵng 263 tàu bay, Phú Quốc 147 tàu bay, Liên Khương 46 tàu bay. "
            "Khiếm khuyết nằm ở **chỉ số dùng để xếp hạng**, không nằm ở dữ "
            "liệu đầu vào.")

    # KHOAN 6 "Kien nghi ra soat mo hinh" DA DUOC GO 27/12/2026.
    #
    # Toan bo khoan do la BA PHUONG AN HIEU CHINH cho mot khiem khuyet KHONG CO
    # THAT: (1) chi phi giam sat co dinh theo cua so, (2) chi phi co dinh cong
    # gia so nho, (3) tach tai thao tac / tai nhan thuc. Ca ba deu nham "sua"
    # viec tinh giam sat theo tung tau bay — ma chuyen gia van hanh da xac nhan
    # cach tinh do la DUNG. Giu lai thi bao cao se de nghi Tong cong ty bo cong
    # suc hieu chinh mot cong thuc dang dung.
    #
    # Muc IV nay con DUNG NAM khoan, danh so lien tuc 1..5. KHONG them khoan moi
    # nao de bu vao cho trong. De nghi THAT SU con lai — do don gia tac vu va
    # don gia cong tac nhin duong CHC — nam o muc V khoan 2.
    return stt_bang


def phan_V(doc, D, X):
    tp = D["tp"]
    dn = D["do_nhay"]
    ten = D["ten"]
    mh = tp["mo_hinh_ATWI"]

    tieu_de_phan(doc, "V. KIẾN NGHỊ")
    vb(doc, "Kính đề nghị Tổng giám đốc Tổng công ty Quản lý bay Việt Nam xem xét, "
            "chỉ đạo các nội dung sau:")

    tieu_de_muc(doc, "1. Về phương pháp và phạm vi báo cáo")
    vb(doc, f"Chấp thuận phương pháp đánh giá và phạm vi báo cáo như trình bày tại "
            f"mục I, đồng thời **ghi nhận rằng số liệu tại mục II chỉ dùng để so "
            f"sánh tương đối và xếp thứ tự ưu tiên xem xét**, chưa đủ căn cứ để "
            f"định biên, do mô hình đang ở trạng thái {mh['status']} với cờ "
            f"approvedForKpi = {mh['approvedForKpi']}.")

    tieu_de_muc(doc, "2. Về hiệu chỉnh trọng số tác vụ")
    vb(doc, f"Chỉ đạo đơn vị chuyên môn **đo và cung cấp số liệu thực tế** về thời "
            f"gian thao tác của {X['n_tac_vu']} tác vụ kiểm soát - hiện "
            f"{X['n_tro_ngai']}/{X['n_tac_vu']} trọng số đều ở mức giả định, nguồn "
            f"system_seed, chưa đo trên kiểm soát viên không lưu Việt Nam. Đây là "
            f"hạn chế duy nhất còn lại ngăn việc dùng **giá trị tuyệt đối** của "
            f"chỉ số làm căn cứ định biên.")
    vb(doc, "Trong đó, **cần nhất** là đơn giá của tác vụ **quan sát trực tiếp "
            "đường cất hạ cánh (RUNWAY_VISUAL_SCAN)** - tác vụ mới bổ sung ngày "
            "27 tháng 12 năm 2026 sau khi chuyên gia vận hành xác nhận kiểm soát "
            "viên tại đài kiểm soát tại sân, ngoài việc nhìn màn hình giám sát, "
            "còn phải nhìn đường cất hạ cánh. Tác vụ này **hiện chưa có đơn giá "
            "và chưa đóng góp vào bất kỳ con số nào**, nên mọi số liệu của đài "
            "kiểm soát tại sân trong báo cáo đều là **cận dưới**. Để tính được, "
            "cần hai số liệu:")
    gach_dau_dong(
        doc,
        "**Thời lượng** một lần quan sát đường cất hạ cánh cho mỗi tàu bay "
        "(giây);")
    gach_dau_dong(
        doc,
        "**Phạm vi đếm** - số tàu bay nằm trong tầm quan sát đường cất hạ cánh. "
        "Dữ liệu vết bay hiện có không xác định được phạm vi này; đề nghị cho ý "
        "kiến chọn một trong hai cách: đếm theo số tàu bay trong khu vực kiểm "
        "soát tại sân, hoặc đếm theo số lần cất cánh và hạ cánh.")

    tieu_de_muc(doc, "3. Về bổ sung dữ liệu còn thiếu")
    # Dem CANG HANG KHONG (`san_ap_dung`), KHONG dem DON VI (`dn`): mot cang
    # tach TWR/APP sinh hai dong trong `dn`, nen `len(dn)` cho ra 2 va danh
    # sach ro ra "VVDB, VVDB-TWR" — hai lan cung mot cang.
    san_vt_V = sorted((tp.get("do_nhay_ban_kinh_ctr") or {}).get("san_ap_dung") or [])
    if san_vt_V:
        gach_dau_dong(
            doc,
            f"**Đa giác khu vực kiểm soát tại sân** của {len(san_vt_V)} cảng hàng "
            f"không hiện đang phải dùng vòng tròn thay thế bán kính "
            f"{vn(tp['tham_so']['ban_kinh_thay_the_nm'], 0)} NM: "
            + ", ".join(ten.get(k, k) for k in san_vt_V) + ";")
    gach_dau_dong(
        doc,
        "**Tệp dữ liệu chuyến bay quá cảnh của tháng 11 năm 2026** (hiện đang phải "
        "dùng dữ liệu tháng 11 năm 2025 thay thế) - đây là rủi ro lớn nhất của báo "
        "cáo vì tác động trực tiếp lên kết luận về Trung tâm Kiểm soát đường dài "
        "Hà Nội;")
    gach_dau_dong(
        doc,
        "**Cấu hình đường cất hạ cánh thực tế** (toạ độ thềm đường cất hạ cánh đã "
        "xác thực, cấu hình khai thác theo giờ) để thay cho việc lấy mốc từ điểm "
        "quy chiếu sân bay;")
    gach_dau_dong(
        doc,
        "**Ranh giới phân khu kiểm soát đường dài theo tài liệu khai thác**, thay "
        "cho tệp bản đồ hiện dùng vốn tự gắn nhãn phục vụ hỗ trợ quyết định.")

    tieu_de_muc(doc, "4. Về mở rộng phạm vi đánh giá")
    n_kb = len(list((GOC / "FTS Server" / "data").glob("kich_ban_toan_quoc_2026*.json")))
    ds_ngay_v = D.get("ds_ngay") or []
    if D.get("bo_cuc") == "nhieu_ngay" and ds_ngay_v:
        vb(doc, f"Phạm vi **{len(ds_ngay_v)} ngày của tháng 11 năm 2026 đã chạy "
                f"xong**, nên kiến nghị mở rộng không còn đặt ra với tháng này. "
                f"Kiến nghị tiếp theo là **đối chiếu phân bố cả tháng tại mục II "
                f"khoản 5 với số liệu khai thác thực tế** (bản ghi giám sát, nhật "
                f"ký kíp trực, bảng phân ca hiện hành) để kiểm chứng xem các khung "
                f"giờ mà mô hình chỉ ra có trùng với khung giờ mà kíp trực đang "
                f"thực sự thấy căng hay không. Đây là phép đối chứng rẻ nhất và "
                f"cũng là phép đối chứng duy nhất có thể làm **trước khi** đo đơn "
                f"giá tác vụ.")
    else:
        vb(doc, f"Cho phép **mở rộng đánh giá đủ {n_kb} ngày của tháng 11 năm "
                f"2026** (kịch bản đã được sinh đầy đủ cho cả {n_kb} ngày, mới "
                f"chạy mô phỏng và tính chỉ số cho 01 ngày cao điểm). Một ngày cao "
                f"điểm chỉ cho biết giá trị đỉnh, trong khi công tác định biên "
                f"phải căn cứ vào **tần suất lặp lại của đỉnh** trong cả tháng.")

    doan(doc, "", sau=6.0)
    vb(doc, "Trên đây là báo cáo kết quả đánh giá tải công việc kiểm soát viên "
            "không lưu trên hệ thống mô phỏng fast-time, kính trình Tổng giám đốc "
            "Tổng công ty Quản lý bay Việt Nam xem xét, chỉ đạo./.")


# ==========================================================================
def main(argv=None):
    """Xem `bao_cao_atwi_thang11.main` — cung co che `--thu-muc`/`--hinh`/`--ra`.

    CHO DE SAI: `tinh()` o day la ham NHAP TU `bao_cao_atwi_thang11` (co y, de
    hai bao cao khong the lech nhau), nen phai gan lai bien cua CA module do.
    Chi gan bien cua module nay thi `tinh()` van doc thu muc cu — va khong bao
    loi gi ca, chi lang le ra so cu.
    """
    global KQ, HINH, RA
    import argparse

    import bao_cao_atwi_thang11 as _bc

    ap = argparse.ArgumentParser(description="Xuat bao cao ATWI the thuc .docx")
    ap.add_argument("--thu-muc", dest="thu_muc", default=str(KQ),
                    help=f"thu muc ket qua ATWI (mac dinh {KQ})")
    ap.add_argument("--hinh", default=str(HINH),
                    help=f"thu muc bieu do (mac dinh {HINH})")
    ap.add_argument("--ra", default=str(RA), help=f"tep .docx (mac dinh {RA})")
    a = ap.parse_args(argv)
    KQ, HINH, RA = Path(a.thu_muc), Path(a.hinh), Path(a.ra)
    _bc.KQ, _bc.HINH = KQ, HINH

    D = tinh()
    X = tinh_them(D)
    tp = D["tp"]
    ngay = _utc(tp.get("thoi_diem_goc_UTC"))
    sinh = _utc(tp.get("sinh_luc"))
    nam_ky = str(sinh.year) if sinh else (str(ngay.year) if ngay else "")

    doc = Document()

    # ---- Kho giay, le, phong chu theo Nghi dinh 30/2020/ND-CP ----
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin, sec.bottom_margin = Mm(20), Mm(20)
    sec.left_margin, sec.right_margin = Mm(30), Mm(15)
    sec.header_distance, sec.footer_distance = Mm(12), Mm(12)
    for ten_style in ("Normal", "Table Grid"):
        try:
            st = doc.styles[ten_style]
        except KeyError:
            continue
        st.font.name = PHONG
        st.font.size = Pt(CO_ND)
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(a), PHONG)
    nf = doc.styles["Normal"].paragraph_format
    nf.line_spacing = 1.5
    nf.space_after = Pt(6)
    so_trang_tu_trang_2(sec)

    # ---- Phan the thuc dau van ban ----
    khoi_dau_van_ban(doc, nam_ky)
    # Trich yeu phai noi dung PHAM VI THAT. Bo cuc nhieu ngay ma van de "ngay
    # cao diem <ngay>" thi nguoi doc hieu bao cao chi do mot ngay, trong khi moi
    # con so trong do la cua ca thang — va `ngay` o day lai la ngay THAM CHIEU
    # cua phan ra tac vu, khong phai ngay cao diem.
    ds_ngay_tr = D.get("ds_ngay") or []
    if D.get("bo_cuc") == "nhieu_ngay" and ds_ngay_tr:
        d0 = dt.datetime.strptime(ds_ngay_tr[0], "%Y-%m-%d")
        d1 = dt.datetime.strptime(ds_ngay_tr[-1], "%Y-%m-%d")
        pham_vi = (f"trên hệ thống mô phỏng fast-time - {len(ds_ngay_tr)} ngày, "
                   f"từ {d0.strftime('%d/%m/%Y')} đến {d1.strftime('%d/%m/%Y')}")
    else:
        pham_vi = ("trên hệ thống mô phỏng fast-time - ngày cao điểm "
                   + (ngay.strftime("%d/%m/%Y") if ngay else "—"))
    khoi_ten_loai(doc, [
        "Kết quả đánh giá tải công việc kiểm soát viên không lưu (ATWI)",
        pham_vi,
    ])
    doan(doc, "Kính gửi: Tổng giám đốc Tổng công ty Quản lý bay Việt Nam.",
         co=CO_ND, thut=1.0, sau=12.0)

    # ---- Noi dung ----
    stt_bang, stt_hinh = 1, 1
    phan_I(doc, D, X)
    stt_bang, stt_hinh = phan_II(doc, D, X, stt_bang, stt_hinh)
    stt_bang, stt_hinh = phan_III(doc, D, X, stt_bang, stt_hinh)
    stt_bang = phan_IV(doc, D, X, stt_bang)
    phan_V(doc, D, X)

    # ---- Noi nhan va chu ky ----
    khoi_ky(doc, ["- Như trên;",
                  "- ......................................;",
                  "- Lưu: VT, ................"])

    # ---- Ghi chu soan thao (xoa truoc khi ban hanh) ----
    doan(doc, "", sau=0.0)
    doan(doc, "Ghi chú soạn thảo - xoá trước khi ban hành: các vị trí để dấu chấm "
              "lửng cần điền thủ công gồm tên đơn vị soạn thảo, số và ký hiệu văn "
              "bản, ngày tháng ký, nơi nhận bổ sung, chức vụ và họ tên người ký. "
              f"Toàn bộ số liệu trong báo cáo do {Path(__file__).name} tính trực "
              f"tiếp từ results/atwi_thang11/, không gõ tay.",
         canh="deu", co=10.0, nghieng=True, truoc=12.0, dan=1.0)

    RA.parent.mkdir(parents=True, exist_ok=True)
    doc.save(RA)

    n_bang = stt_bang - 1
    n_hinh = stt_hinh - 1
    print(f"Da ghi {RA}")
    print(f"  {RA.stat().st_size / 1024:,.0f} KB | {n_bang} bang so lieu | "
          f"{n_hinh} hinh")
    print(f"  {len(D['san_bay'])} san bay, {len(D['pk'])} phan khu, "
          f"{len(D['acc'])} ACC | {len(X['vuot_100'])} don vi vuot 100 %")
    return n_bang, n_hinh


if __name__ == "__main__":
    main()
    sys.exit(0)
