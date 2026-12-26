"""Xuat bao cao ATWI sang .docx de trinh Tong giam doc.

Doc `docs/ATWI_ASSESSMENT_THANG11.md` (do `bao_cao_atwi_thang11.py` sinh) va
chuyen sang Word, nhung 5 bieu do tu `docs/hinh/atwi_thang11/`.

KHONG dung lai `FTS Server/scenario/_md2docx_baocao.py`: tep do viet CUNG cho
bao cao VVDN xen ke (bo qua moi tham so dong lenh, luon ghi ra
`BaoCao_KiemChung_VVDN_XenKe.docx`).

Chay: .venv/Scripts/python.exe "FTS Server/tools/xuat_bao_cao_atwi_docx.py"
"""
from __future__ import annotations

import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", ".."))
MD = os.path.join(REPO, "docs", "ATWI_ASSESSMENT_THANG11.md")
HINH = os.path.join(REPO, "docs", "hinh", "atwi_thang11")
RA = os.path.join(REPO, "docs", "BaoCao_ATWI_Thang11_2026.docx")

PHONG = "Segoe UI"          # co du dau tieng Viet tren Windows


def dam(para, txt: str):
    """Dich `**dam**` va `` `ma` `` trong mot doan."""
    for i, phan in enumerate(re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", txt)):
        if not phan:
            continue
        if phan.startswith("**") and phan.endswith("**"):
            para.add_run(phan[2:-2]).bold = True
        elif phan.startswith("`") and phan.endswith("`"):
            r = para.add_run(phan[1:-1])
            r.font.name = "Consolas"
        else:
            para.add_run(phan)


def main():
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    if not os.path.exists(MD):
        raise SystemExit(f"Khong tim thay {MD} — chay bao_cao_atwi_thang11.py truoc")

    d = Document()
    for ten in ("Normal", "Title", "Heading 1", "Heading 2", "Heading 3"):
        try:
            d.styles[ten].font.name = PHONG
        except KeyError:
            pass
    d.styles["Normal"].font.size = Pt(10.5)

    lines = open(MD, encoding="utf-8").read().split("\n")
    i = 0
    n_bang = n_hinh = 0

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()

        # ---- Anh ----
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if m:
            p = os.path.join(REPO, "docs", m.group(2).replace("/", os.sep))
            if not os.path.exists(p):
                p = os.path.join(HINH, os.path.basename(m.group(2)))
            if os.path.exists(p):
                d.add_picture(p, width=Inches(6.4))
                d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                if m.group(1):
                    c = d.add_paragraph(m.group(1))
                    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    r = c.runs[0]
                    r.italic = True
                    r.font.size = Pt(9)
                n_hinh += 1
            i += 1
            continue

        # ---- Bang ----
        if s.startswith("|") and i + 1 < len(lines) and re.match(
                r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            hdr = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = d.add_table(rows=1, cols=len(hdr))
            t.style = "Light Grid Accent 1"
            for j, h in enumerate(hdr):
                cell = t.rows[0].cells[j]
                cell.text = ""
                dam(cell.paragraphs[0], h)
                for r_ in cell.paragraphs[0].runs:
                    r_.bold = True
                    r_.font.size = Pt(9)
            for row in rows:
                cells = t.add_row().cells
                for j in range(min(len(row), len(hdr))):
                    cells[j].text = ""
                    dam(cells[j].paragraphs[0], row[j])
                    for r_ in cells[j].paragraphs[0].runs:
                        r_.font.size = Pt(9)
            d.add_paragraph()
            n_bang += 1
            continue

        # ---- Tieu de ----
        if s.startswith("#"):
            mh = re.match(r"^(#+)\s*(.+)$", s)
            lv, txt = len(mh.group(1)), mh.group(2)
            txt = re.sub(r"[*`]", "", txt)
            if lv == 1:
                h = d.add_heading(txt, 0)
            else:
                h = d.add_heading(txt, min(lv - 1, 4))
            for r_ in h.runs:
                r_.font.name = PHONG
            i += 1
            continue

        # ---- Trich dan (canh bao) ----
        if s.startswith(">"):
            txt = s.lstrip("> ").strip()
            if txt:
                p = d.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.3)
                dam(p, txt)
                for r_ in p.runs:
                    r_.font.color.rgb = RGBColor(0xA0, 0x40, 0x00)
            i += 1
            continue

        # ---- Gach ngang ----
        if s in ("---", "***"):
            d.add_page_break()
            i += 1
            continue

        # ---- Danh sach ----
        if re.match(r"^[-*]\s+", s):
            p = d.add_paragraph(style="List Bullet")
            dam(p, re.sub(r"^[-*]\s+", "", s))
            i += 1
            continue
        if re.match(r"^\d+\.\s+", s):
            p = d.add_paragraph(style="List Number")
            dam(p, re.sub(r"^\d+\.\s+", "", s))
            i += 1
            continue

        # ---- Doan thuong ----
        if s:
            p = d.add_paragraph()
            dam(p, s)
        i += 1

    d.save(RA)
    kb = os.path.getsize(RA) / 1024
    print(f"Da ghi {RA}")
    print(f"  {kb:,.0f} KB | {n_bang} bang | {n_hinh} bieu do nhung vao")
    if n_hinh == 0:
        print("  CANH BAO: khong nhung duoc bieu do nao — kiem lai duong dan anh")


if __name__ == "__main__":
    main()
