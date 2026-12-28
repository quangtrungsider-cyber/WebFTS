"""Phase 5 — xuat bao cao Word so sanh tai cong viec KSVKL giua cac san bay.

Doc:
  mang_21122026/ATWI-TONGHOP.json        ket qua ATWI (Phase 4)
  mang_21122026/MANG-*.plan.json         ke hoach sinh kich ban (Phase 3)
  mang_21122026/_KIEMCHUNG-*.ketqua.json  ket qua kiem chung (neu co)
  KHAOSAT-21122026.json / KHAOSAT-PTB-22SAN.json   buoc khao sat

Ra: FTS Server/scenario/BaoCao_TaiCongViec_21122026.docx (+ ban .md de doc nhanh)

Bao cao BAT BUOC co muc GIOI HAN DU LIEU: mot bang so sanh ma khong noi ro cho
nao chua do duoc thi de bi doc nham thanh ket luan khai thac.

Chay: .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_baocao_mang_21122026.py"
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RA_DIR = HERE / "mang_21122026"
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

from docx import Document                                  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT             # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH              # noqa: E402
from docx.shared import Pt, RGBColor                       # noqa: E402

MUC_VN = {"normal": "Bình thường", "watch": "Cần theo dõi",
          "high": "Cao", "critical": "Tới hạn"}
MAU_MUC = {"normal": RGBColor(0x1B, 0x7F, 0x3B), "watch": RGBColor(0xB8, 0x86, 0x00),
           "high": RGBColor(0xC0, 0x50, 0x00), "critical": RGBColor(0xA3, 0x12, 0x12)}


#: Chu viet tat KHONG phai ten san — dung de loai ket qua rac khi tach nhan.
_VIET_TAT = {"GCU", "TWR", "APP", "ARR", "DEP", "TMC", "TSN", "EC", "PLC",
             "CTR", "TWR/GCU", "ACC"}


def ten_san() -> dict[str, str]:
    """Ten san bay cho cot "San bay" cua bang so sanh.

    NGUON CHINH la bang `TEN` trong `_atwi_tonghop_28coso.py` — ten tieng Viet
    DU DAU, phu ca 21 san. DUNG LAI chu khong chep sang day: hai ban sao cua
    cung mot du lieu roi sua mot ben chinh la goc re cua loi seed vi tri truc
    (xem docstring `_seed_positions` trong WebATM/server/atwi_api.py).

    Du phong: bo du lieu so do san (`aerodrome_layout/.../dataset.json`, nhap tu
    KML chinh thuc, ten khong dau) roi den nhan vi tri truc trong
    `atwi_positions.json` — chi khi nhan co chua ten dia danh.

    Ban truoc tach ten bang regex tren NHAN VI TRI TRUC roi lay chuoi NGAN
    NHAT. Cach do hong ngay 28/12/2026 khi nhanh khac doi nhan: "Trực điều hành
    GCU" khien regex bat duoc "GCU" (3 ky tu, ngan nhat nen thang) va bang in
    "GCU" lam ten cho Tan Son Nhat, Noi Bai, Da Nang, Phu Quoc, Cam Ranh; con 13
    dai le doi sang "KSVKL điều hành CTR ..." thi khong khop mau nao nen o ten
    BO TRONG. Goc re: ten san khong phai thu suy ra duoc tu ten vi tri truc —
    co 5 san ma nhan vi tri khong he chua ten san.
    """
    ra: dict[str, str] = {}
    try:
        import importlib.util
        _s = importlib.util.spec_from_file_location(
            "_tonghop28", HERE / "_atwi_tonghop_28coso.py")
        _m = importlib.util.module_from_spec(_s)
        _s.loader.exec_module(_m)
        ra.update({k: v for k, v in _m.TEN.items() if not v.startswith("ACC ")})
    except Exception:
        pass
    try:
        ds = json.loads((REPO / "FTS Server/data/aerodrome_layout/datasets"
                         / "vietnam_kml_layout/dataset.json")
                        .read_text(encoding="utf-8"))
        for ic, a in (ds.get("airports") or {}).items():
            t = (a or {}).get("name") if isinstance(a, dict) else None
            if ic and t and not ra.get(ic):
                ra[ic] = str(t).strip()
    except (OSError, ValueError):
        pass

    vt = json.loads((REPO / "FTS Server/data/atwi_positions.json")
                    .read_text(encoding="utf-8"))
    for p in vt:
        ic = p.get("icao")
        if not ic or ic in ra:
            continue
        m = re.search(
            r"(?:KSVKL|Trực|Truc)\s+(?:điều hành|dieu hanh|hiệp đồng|hiep dong)\s+"
            r"(?:CTR|phân khu tiếp cận|phan khu tiep can|TWR|APP)\s+(.+)$",
            p.get("name", ""))
        if not m:
            continue
        # Bo duoi "— EC"/"— PLC" va phan trong ngoac.
        t = re.split(r"\s+[—–-]\s+(?:EC|PLC)\b|\s*\(", m.group(1))[0].strip()
        if t and t.upper() not in _VIET_TAT:
            ra[ic] = t
    return ra


def kiem_chung() -> dict[str, dict]:
    ra = {}
    for f in RA_DIR.glob("_KIEMCHUNG-*.ketqua.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        ra[d["icao"]] = d
    return ra


def dong_bang(tb, gia_tri, dam=False, co=9):
    hang = tb.add_row()
    for o, v in zip(hang.cells, gia_tri):
        o.text = ""
        r = o.paragraphs[0].add_run(str(v))
        r.font.size = Pt(co)
        r.bold = dam
    return hang


def main() -> None:
    T = json.loads((RA_DIR / "ATWI-TONGHOP.json").read_text(encoding="utf-8"))
    san = T["san_bay"]
    ten = ten_san()
    # Canh bao NGAY neu bang ten thieu san nao: cot "San bay" da tung am tham in
    # "GCU" cho nam san lon va bo trong 13 dai le vi nguon ten bi doi nhan.
    thieu_ten = [x["icao"] for x in san if not ten.get(x["icao"])]
    if thieu_ten:
        print(f"CANH BAO: thieu ten san cho {len(thieu_ten)} san: "
              f"{', '.join(thieu_ten)} — cot 'San bay' se in ma ICAO.")
    kc = kiem_chung()
    plans = {p.stem.split("-")[1]: json.loads(p.read_text(encoding="utf-8"))
             for p in RA_DIR.glob("MANG-*-21122026.plan.json")}
    tomtat = json.loads((RA_DIR / "TOMTAT.json").read_text(encoding="utf-8"))
    khao = json.loads((HERE / "KHAOSAT-21122026.json").read_text(encoding="utf-8"))
    vt_all = json.loads((REPO / "FTS Server/data/atwi_positions.json")
                        .read_text(encoding="utf-8"))
    n_vt, n_vt_san = len(vt_all), len({p.get("icao") for p in vt_all})
    # Dem theo san de muc gioi han du lieu TU DOC tu du lieu. Ghi cung ten san
    # vao van ban da tung sai ngay hom sau: nhanh khac doi Cat Bi tu 01 vi tri
    # gop thanh 05 theo MANOP, cau "Cat Bi va Cam Ranh da gop ve 01" thanh sai
    # trong khi so lieu trong bang van dung.
    n_vt_theo_san: dict[str, int] = {}
    n_ksvkl_theo_san: dict[str, int] = {}
    nhom_theo_san: dict[str, set] = {}
    for p in vt_all:
        ic = p.get("icao")
        if ic:
            n_vt_theo_san[ic] = n_vt_theo_san.get(ic, 0) + 1
            n_ksvkl_theo_san[ic] = n_ksvkl_theo_san.get(ic, 0) + (p.get("atcoCount") or 0)
            nhom_theo_san.setdefault(ic, set()).add(p.get("nhom"))
    # Cap EC/PLC: dem xem bao nhieu co so khai dung mot cap, va trong so do bao
    # nhieu cap mang Y HET bo ma tac vu. Phai DO chu khong duoc viet cung: ban
    # truoc cua muc gioi han so 13 khang dinh "vi tri thuc te co hai nguoi truc
    # (EC + PLC) se cho ATWI thap hon mot nua" — sai ca hai ve sau khi nhanh
    # khac khai EC/PLC thanh HAI vi tri rieng ngay 26/12/2026.
    _cap: dict[str, dict[str, list]] = {}
    for p in vt_all:
        ic = p.get("icao")
        if not ic:
            continue
        ten_vt = p.get("name") or ""
        vai = "plc" if "PLC" in ten_vt else ("ec" if "EC" in ten_vt else None)
        if vai:
            _cap.setdefault(ic, {"ec": [], "plc": []})[vai].append(p)
    cap_ecplc = [ic for ic, v in _cap.items()
                 if len(v["ec"]) == 1 and len(v["plc"]) == 1]
    cap_cung_ma = [ic for ic in cap_ecplc
                   if set(_cap[ic]["ec"][0].get("taskCodes") or ())
                   == set(_cap[ic]["plc"][0].get("taskCodes") or ())]
    # Mau so cua chi so GOP lay tu MO HINH (`atcoOnPosition`), khong lay tu bien
    # che trong atwi_positions.json — doc thang tu nguon de khong phai doan.
    _mh = [m for m in json.loads((REPO / "FTS Server/data/atwi_models.json")
                                .read_text(encoding="utf-8"))
           if m.get("id") == T.get("mo_hinh")]
    atco_mo_hinh = int((_mh[0].get("atcoOnPosition") if _mh else 1) or 1)

    # Ma tac vu CO trong bang nhung don gia = 0 thi KHONG dong gop gi vao ATWI,
    # nen moi con so cua vi tri mang ma do chi la CAN DUOI. Phai doc tu bang chu
    # khong viet cung: RUNWAY_VISUAL_SCAN moi them 27/12/2026 va se co don gia
    # that khi don vi khai thac cung cap.
    _bang_tv = json.loads((REPO / "FTS Server/data/atwi_task_index.json")
                          .read_text(encoding="utf-8"))
    ma_don_gia_0 = sorted(t["code"] for t in _bang_tv if not t.get("baseEffortSec"))
    vt_dinh_gia_thieu = sorted(
        {p["icao"] for p in vt_all if p.get("icao")
         and set(p.get("taskCodes") or ()) & set(ma_don_gia_0)})
    n_vt_dinh_gia_thieu = sum(
        1 for p in vt_all if set(p.get("taskCodes") or ()) & set(ma_don_gia_0))

    co_lan = sorted(ic for ic, pl in plans.items()
                    if any(c.get("pha_lan") for c in pl["chuyen"]))

    d = Document()
    for s in d.styles:
        pass
    d.styles["Normal"].font.name = "Times New Roman"
    d.styles["Normal"].font.size = Pt(11)

    h = d.add_heading("BÁO CÁO SO SÁNH TẢI CÔNG VIỆC KIỂM SOÁT VIÊN KHÔNG LƯU "
                      "GIỮA CÁC SÂN BAY", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = d.add_paragraph("Ngày khai thác 21/12/2026 — mô phỏng WebFTS, chỉ số ATWI")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True

    tong_chuyen = sum(x["so_chuyen"] for x in san)
    d.add_heading("1. Mục đích và phạm vi", level=1)
    d.add_paragraph(
        f"Báo cáo so sánh tải công việc của kiểm soát viên không lưu (KSVKL) giữa "
        f"{len(san)} sân bay có chuyến trong kế hoạch bay ngày 21/12/2026, trên cơ sở "
        f"{tong_chuyen} lượt cất/hạ cánh được dựng thành kịch bản mô phỏng và chấm "
        f"bằng chỉ số ATWI (Air Traffic Workload Index).")
    d.add_paragraph(
        "Mỗi sân bay có một kịch bản riêng, giữ nguyên GIỜ KHAI THÁC THỰC TẾ "
        "(ATD/ATA) của từng chuyến. Không dồn lịch: tải công việc phụ thuộc số tàu "
        "bay đồng thời và phân bố theo giờ, nên dồn lịch chỉ rút ngắn thời gian chạy "
        "mà phá mất chính cái cần đo.", style="List Bullet")
    d.add_paragraph(
        "Mốc thời gian t = 0 của mọi kịch bản ứng với 00:00 UTC ngày 21/12/2026, nên "
        "cửa sổ ATWI thứ i là đúng một khung giờ đồng hồ ở mọi sân bay — điều kiện để "
        "so sánh được.", style="List Bullet")
    d.add_paragraph(
        "Báo cáo này là công cụ hỗ trợ ra quyết định. ATWI không phải công cụ ATC "
        "khai thác, không phải phê chuẩn an toàn, và không dùng để đánh giá cá nhân "
        "kiểm soát viên.", style="List Bullet")

    d.add_heading("2. Nguồn dữ liệu", level=1)
    tb = d.add_table(rows=1, cols=2)
    tb.style = "Light Grid Accent 1"
    for o, v in zip(tb.rows[0].cells, ["Hạng mục", "Nguồn"]):
        o.text = v
        o.paragraphs[0].runs[0].bold = True
    for a, b in [
        ("Kế hoạch bay", "21122026.xlsx (exported_dbhdb) — 1.690 dòng, dùng giờ THỰC TẾ "
                         "ATD/ATA; 133 dòng trạng thái CNL (bị huỷ) đã loại"),
        ("Phương thức bay", f"Dữ liệu PTB chuẩn AIP, lớp {plans[san[0]['icao']]['lop_ptb'][0]} "
                            "— 607 PTB RNP có bảng mã hoá (độ cao + tốc độ + toạ độ)"),
        ("Lộ điểm bổ sung", "AIP AD 2, mục 'Các lộ điểm RNP SID/STAR/IAP/Transition'"),
        ("Ngưỡng đường CHC", "HAI nguồn độc lập: runway_geometry (đo từ tim đường CHC, "
                             "geometryStatus=verified) và AIP AD 2.12 (tự kiểm chứng bằng "
                             "chiều dài + phương vị công bố); lệch > 150 m thì dừng"),
        ("Hiệu năng tàu bay", "BADA 3.16 của EUROCONTROL — Vstall theo cấu hình, lấy từ "
                              "file .OPF của đúng loại tàu"),
        ("Mô hình ATWI", f"{T['mo_hinh_ten']} (phiên bản {T['mo_hinh_phien_ban']}, trạng "
                         f"thái {T['mo_hinh_trang_thai']}, "
                         f"{'ĐÃ' if T['duoc_duyet_cho_kpi'] else 'CHƯA'} được duyệt cho KPI)"),
        ("Vị trí KSVKL", f"atwi_positions.json — {n_vt} vị trí/{n_vt_san} sân bay, "
                         f"nguồn MANOP"),
    ]:
        dong_bang(tb, [a, b], co=10)

    d.add_heading("3. Phương pháp", level=1)
    d.add_paragraph(
        "Kịch bản được sinh tự động theo bộ quy tắc mang_21122026_rules.json, không gõ "
        "tay toạ độ nào. Chuỗi bay của từng chuyến gồm: STAR (một nhánh) nối vào IAP của "
        "đường CHC đang dùng, kết thúc tại ngưỡng; hoặc SID từ điểm rời đất trên tim "
        "đường CHC. Mục tiêu độ cao và tốc độ cho engine lấy theo chính sách "
        f"'{plans[san[0]['icao']]['chinh_sach_bien']}' (biên có dự trữ).")
    d.add_paragraph(
        f"ATWI tính trên cửa sổ {T['cua_so_s'] / 60:.0f} phút. Tải mỗi cửa sổ là tổng "
        "thời gian tác vụ đã địa phương hoá; ATWI% = tải / (số KSVKL × 3.600 s). "
        f"Ngưỡng phân mức: Bình thường < {T['nguong']['normalMax']} %, Cần theo dõi < "
        f"{T['nguong']['watchMax']} %, Cao < {T['nguong']['highMax']} %, trên đó là Tới hạn.")
    d.add_paragraph(
        "Lệnh ADDWPT phát trong 30 giây đầu của mỗi tàu được tính là NẠP LỘ TRÌNH (định "
        "nghĩa đường bay cho mô phỏng), không phải huấn lệnh dẫn dắt; mỗi chuyến được "
        "tính một tác vụ cấp huấn lệnh bay theo phương thức công bố. Đếm từng waypoint "
        "thành một tác vụ dẫn dắt làm hạng mục này chiếm 61,5 % tổng tải ở Tân Sơn Nhất "
        "và biến độ dài chuỗi phương thức thành tải công việc.", style="List Bullet")

    # ---------------------------------------------------------- bang chinh
    d.add_heading("4. Bảng so sánh tải công việc giữa các sân bay", level=1)
    tb = d.add_table(rows=1, cols=9)
    tb.style = "Light Grid Accent 1"
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tieu_de = ["ICAO", "Sân bay", "Lượt\n(đến/đi)", "CHC", "Tàu trong\ngiờ đông nhất",
               "Giờ\nđông nhất", "ATWI\ntoàn kỳ", "ATWI\nđỉnh", "Mức tải"]
    for o, v in zip(tb.rows[0].cells, tieu_de):
        o.text = ""
        r = o.paragraphs[0].add_run(v)
        r.bold = True
        r.font.size = Pt(9)
    for x in san:
        hang = dong_bang(tb, [
            x["icao"], ten.get(x["icao"], x["icao"]),
            f"{x['so_chuyen']} ({x['arr']}/{x['dep']})", x["duong_chc"],
            x["tau_dong_thoi_dinh"], x["gio_dinh_tau"],
            f"{x['atwi_gop_toan_ky']:.1f} %", f"{x['atwi_gop_dinh']:.1f} %",
            MUC_VN[x["atwi_gop_muc"]]])
        r = hang.cells[8].paragraphs[0].runs[0]
        r.font.color.rgb = MAU_MUC[x["atwi_gop_muc"]]
        r.bold = x["atwi_gop_muc"] in ("high", "critical")
    p = d.add_paragraph()
    p.add_run("Ghi chú: ").bold = True
    p.add_run(
        "cột ATWI là chỉ số GỘP, tính theo giả định 01 KSVKL đảm nhiệm toàn bộ tác vụ "
        "của sân bay — nó là thước đo TỔNG KHỐI LƯỢNG công việc để so sánh giữa các sân, "
        "không phải tải của một vị trí trực cụ thể. Tải theo từng vị trí trực ở mục 5. "
        "Trị số không bị kẹp ở 150 % để giữ được thứ tự giữa các sân quá tải. "
        "«Toàn kỳ» là 24 khung giờ của ngày 21/12; chuyến hạ cánh sang ngày 22 vẫn "
        "nằm trong kịch bản nhưng không tính vào cột này, nếu không thì sân có nhiều "
        "chuyến đêm sẽ bị pha loãng so với sân không có. Cột «tàu trong giờ đông nhất» "
        "đếm số tàu CÓ MẶT trong khung giờ đó (gồm cả tàu vào từ giờ trước còn đang "
        "bay), không phải số tàu đồng thời tại một thời điểm, cũng không phải số lượt "
        "cất/hạ cánh trong giờ.").italic = True

    # --------------------------------------------------- tai theo vi tri truc
    if co_lan:
        p = d.add_paragraph()
        p.add_run("Pha lăn: ").bold = True
        p.add_run(
            f"{', '.join(co_lan)} có pha lăn từ bến đỗ ra điểm chờ cho chuyến đi "
            f"(tổng {sum(1 for ic in co_lan for c in plans[ic]['chuyen'] if c.get('pha_lan'))} "
            f"chuyến). Hạng mục tải khu vực mặt đất vì vậy chỉ khác 0 ở ba sân này — "
            f"xem mục giới hạn dữ liệu số 1 trước khi so sánh cột ATWI.").italic = True

    d.add_heading("5. Tải theo vị trí trực — sân bay có nhiều hơn một vị trí", level=1)
    nhieu = [x for x in san if x["so_vi_tri_ksvkl"] > 1]
    tb = d.add_table(rows=1, cols=6)
    tb.style = "Light Grid Accent 1"
    for o, v in zip(tb.rows[0].cells, ["ICAO", "Số vị trí", "Vị trí nặng nhất toàn kỳ",
                                       "ATWI toàn kỳ", "Vị trí đỉnh", "ATWI đỉnh (giờ)"]):
        o.text = ""
        r = o.paragraphs[0].add_run(v)
        r.bold = True
        r.font.size = Pt(9)
    for x in nhieu:
        ky, di = x["vi_tri_tai_cao_nhat_toan_ky"], x["vi_tri_dinh"]
        dong_bang(tb, [
            x["icao"], f"{x['so_vi_tri_ksvkl']} ({x['so_ksvkl']} KSVKL)",
            ky["ten"] if ky else "—", f"{ky['pct']:.1f} %" if ky else "—",
            di["ten"] if di else "—",
            f"{di['pct']:.1f} % ({di['gio']})" if di else "—"])
    for x in nhieu:
        d.add_paragraph(f"{x['icao']} — {ten.get(x['icao'], '')}: tải từng vị trí "
                        f"(ngày 21/12)", style="List Bullet")
        tb2 = d.add_table(rows=1, cols=4)
        tb2.style = "Light List Accent 1"
        for o, v in zip(tb2.rows[0].cells, ["Vị trí trực", "ATWI toàn kỳ",
                                           "ATWI đỉnh (giờ)", "Mức tải"]):
            o.text = ""
            r = o.paragraphs[0].add_run(v)
            r.bold = True
            r.font.size = Pt(9)
        for p in x.get("tai_tung_vi_tri", []):
            hang = dong_bang(tb2, [p["ten"], f"{p['pct']:.1f} %",
                                   f"{p['dinh']:.1f} % ({p['gio_dinh']})",
                                   MUC_VN[p["muc"]]], co=9)
            hang.cells[3].paragraphs[0].runs[0].font.color.rgb = MAU_MUC[p["muc"]]

    chua = sum(x["so_vi_tri_chua_anh_xa"] for x in san)
    if chua:
        d.add_paragraph(
            f"{chua} vị trí (kíp trưởng, giám sát) chưa được ánh xạ tác vụ nên luôn báo "
            f"0 % — đã loại khỏi bảng này. Đây là khoảng trống của mô hình, không phải "
            f"kết luận rằng các vị trí đó không có việc.", style="List Bullet")

    # ------------------------------------------------------- phan bo theo gio
    d.add_heading("6. Phân bố tải theo giờ ngày 21/12 — năm sân bận nhất", level=1)
    top = san[:5]
    gio_set = sorted({g["gio"] for x in top for g in x["theo_gio"]
                      if g["tau"] > 0 and g.get("ngay", 0) == 0})
    tb = d.add_table(rows=1, cols=1 + len(top))
    tb.style = "Light Grid Accent 1"
    for o, v in zip(tb.rows[0].cells, ["Giờ UTC"] + [x["icao"] for x in top]):
        o.text = ""
        r = o.paragraphs[0].add_run(v)
        r.bold = True
        r.font.size = Pt(8)
    for g in gio_set:
        hang = [g]
        for x in top:
            m = next((y for y in x["theo_gio"]
                      if y["gio"] == g and y.get("ngay", 0) == 0), None)
            hang.append(f"{m['tau']} tàu / {m['atwi']:.0f} %" if m and m["tau"] else "—")
        dong_bang(tb, hang, co=8)

    # ------------------------------------------------------------ co cau tac vu
    d.add_heading("7. Cơ cấu tác vụ — ba sân bận nhất", level=1)
    for x in san[:3]:
        d.add_paragraph(f"{x['icao']} — {ten.get(x['icao'], '')}:", style="List Bullet")
        for t in x.get("ty_trong_tac_vu", [])[:5]:
            d.add_paragraph(f"{t['ma']}: {t['so_lan']} lần, {t['ty_trong']:.1f} % tổng tải",
                            style="List Bullet 2")

    # ----------------------------------------------------------- kiem chung
    d.add_heading("8. Kết quả kiểm chứng kịch bản", level=1)
    if kc:
        n_dat = sum(v["tong"]["dat"] for v in kc.values())
        n_kd = sum(v["tong"]["khong_dat"] for v in kc.values())
        co_sim = [k for k, v in kc.items() if v["co_mo_phong"]]
        d.add_paragraph(
            f"Kiểm chứng bằng script ĐỘC LẬP (tự đọc lại kế hoạch bay, ngưỡng đường CHC "
            f"và ràng buộc PTB rồi tính lại từ đầu, không gọi hàm nào của bộ sinh): "
            f"{n_dat} mục ĐẠT, {n_kd} mục KHÔNG ĐẠT trên {len(kc)} sân bay. "
            f"{len(co_sim)} sân bay đã chạy mô phỏng headless thật.")
        d.add_paragraph(
            "Phép kiểm tĩnh gồm: mọi ADDWPT đủ bốn trường lat/lon/alt/spd (bẫy engine "
            "đọc trị số thứ ba là độ cao); độ cao đơn điệu theo chiều bay; chuỗi đến kết "
            "thúc tại ngưỡng đường CHC đo từ nguồn độc lập; điểm rời đất nằm trên tim và "
            "trong chiều dài công bố; thời điểm khớp ATD/ATA đọc lại từ xlsx; loại tàu "
            "giải được trong BADA; tốc độ không vượt trần AIP của chính PTB đang bay.",
            style="List Bullet")
        d.add_paragraph(
            "Phép kiểm động (mô phỏng thật, cửa sổ giờ cao điểm, mốc dời về 0 chỉ để "
            "chạy được headless): mọi tàu xuất hiện; không tàu nào trôi (đo bằng dịch "
            "chuyển giữa hai mẫu, không dùng tốc độ tức thời của engine); chuyến đến hạ "
            "tới trong 0,6 NM và ≤ 120 ft trên mặt đường CHC; chuyến đi leo quá 1.000 ft; "
            "không tàu nào đang bay mà đứng yên.", style="List Bullet")
        if co_sim:
            tb = d.add_table(rows=1, cols=5)
            tb.style = "Light Grid Accent 1"
            for o, v in zip(tb.rows[0].cells, ["ICAO", "Cửa sổ mô phỏng", "Tàu",
                                               "Chuyến đến chạm bánh", "Lệch độ cao tại fix"]):
                o.text = ""
                r = o.paragraphs[0].add_run(v)
                r.bold = True
                r.font.size = Pt(9)
            for ic in sorted(co_sim):
                m = {x["ma"]: x["mo_ta"] for x in kc[ic]["muc"]}
                kq = {x["ma"]: x["ket_qua"] for x in kc[ic]["muc"]}
                # Khung gio lay tu muc A8 (co trong MOI ban ghi) chu khong tu
                # dong in ra man hinh cua phan B.
                a8 = re.search(r"dong nhat (\d{2}:\d{2}) UTC", m.get("A8", ""))
                b1 = re.search(r"(\d+)/(\d+)", m.get("B1", ""))
                b3 = re.search(r"(\d+) tau, tat ca", m.get("B3", ""))
                b6 = re.search(r"trung vi (\d+) ft, p90 (\d+) ft", m.get("B6", ""))
                dong_bang(tb, [
                    ic, (a8.group(1) if a8 else "giờ cao điểm") + " UTC",
                    f"{b1.group(1)}/{b1.group(2)}" if b1 else "—",
                    f"{b3.group(1)} tàu, đạt" if b3 and kq.get("B3") == "DAT" else
                    ("không có chuyến đến trong cửa sổ"
                     if kq.get("B3") == "SO LIEU" else "KHÔNG ĐẠT"),
                    f"trung vị {b6.group(1)} ft, p90 {b6.group(2)} ft" if b6 else "—"])
        p = d.add_paragraph()
        p.add_run("Về cột lệch độ cao: ").bold = True
        p.add_run(
            "đây là SỐ LIỆU đo được, không phải tiêu chí đạt/không đạt. Trung vị bằng "
            "0 ft ở 14/21 sân, nhưng p90 ở một số sân lên tới hàng nghìn feet. Đó là "
            "đặc tính đã biết của engine chứ không phải lỗi kịch bản: điểm hạ độ cao "
            "được tính theo góc cố định 300 ft/NM không xét tốc độ lên xuống đạt được, "
            "và tàu rời độ cao từ chỗ bắt đầu rẽ fly-by chứ không phải ngay tại fix "
            "(đã ghi trong HUONG_DAN_TAO_KICH_BAN.md mục 4.3). Muốn số này nhỏ lại thì "
            "phải đặt khống chế ở cả fix liền trước, đổi lại là kịch bản xa dữ liệu "
            "công bố hơn.").italic = True
    else:
        d.add_paragraph("Chưa có kết quả kiểm chứng dạng JSON trong thư mục kịch bản.")

    # ------------------------------------------------------- GIOI HAN DU LIEU
    d.add_heading("9. GIỚI HẠN DỮ LIỆU — đọc trước khi dùng bảng so sánh", level=1)
    gh = [
        ("Chỉ 3/21 sân có tải khu vực mặt đất — cột ATWI KHÔNG đồng nhất giữa các sân",
         f"Pha lăn chỉ dựng được ở {', '.join(co_lan)}: đó là những sân vừa có tim "
         "đường lăn vừa có bến đỗ, và mạng đường lăn chạm được đường CHC. Ba sân còn "
         "lại trong nhóm 6 sân có sơ đồ mặt đất đều thiếu một mảnh: Buôn Ma Thuột "
         "không có tim đường lăn, Điện Biên không có bến đỗ (chỉ có 9 đoạn đường lăn "
         "từ OpenStreetMap), Long Thành có đủ tệp nhưng không có chuyến nào ngày "
         "21/12. 18 sân không có sơ đồ mặt đất. Hệ quả: hạng mục "
         "AIRPORT_SURFACE_FEEDBACK chiếm khoảng 8 % tổng tải ở ba sân có pha lăn và "
         "bằng 0 ở 18 sân còn lại, nên ba sân đó bị tính CAO HƠN một cách hệ thống. "
         "So sánh công bằng thì phải trừ hạng mục này ra, hoặc chờ bổ sung sơ đồ mặt "
         "đất cho các sân còn lại."),
        ("Pha lăn chỉ có chiều ĐI, chưa có chiều ĐẾN",
         "Chuyến đi lăn từ bến ra điểm chờ; chuyến đến dừng tại điểm chạy xả trên "
         "đường CHC và chưa lăn về bến. Lý do: thời điểm chuyển sang điều khiển bằng "
         "MOVE phải khớp vị trí thật, nếu sớm thì lệnh đầu tiên kéo tàu đi (đã đo "
         "11.669 m trong 1 giây ở lần trước). Với chuyến đi, thời điểm rời bến do "
         "kịch bản tự định nên khớp chắc chắn; với chuyến đến thì phải biết mốc chạm "
         "bánh THẬT, tức phải chạy hiệu chuẩn một lượt mô phỏng cho từng sân trước. "
         "Tải mặt đất vì vậy mới có khoảng một nửa."),
        ("Số hiệu bến đỗ là quy tắc PHÂN BỔ, không phải dữ liệu",
         "Kế hoạch bay không ghi bến đỗ. Mỗi chuyến đi được gán bến theo vòng tròn "
         "với seed cố định. Cự ly lăn vì vậy đúng về phân bố nhưng không đúng cho "
         "từng chuyến cụ thể."),
        ("Tốc độ lăn là GIẢ ĐỊNH",
         "Long Thành có bảng giới hạn tốc độ cho từng nút trong hồ sơ định tuyến "
         "(10 kt tại bến, 15 kt tại nút giao, 20 kt trên đường lăn chính); ba sân có "
         "pha lăn ở đây KHÔNG có dữ liệu tương đương, nên lấy theo bộ trị số của Long "
         "Thành để ít nhất nhất quán trong dự án. Gia tốc ngang giới hạn 0,10 g cũng "
         "lấy từ Long Thành: hai cung bo cua có thật trong hồ sơ thiết kế (End-Around "
         "15 kt/60,4 m và RET 45 kt/536,6 m) đều cho 0,1006–0,1019 g — hai cung độc "
         "lập cho cùng một trị nên đó là hằng số thiết kế, nhưng áp sang sân khác vẫn "
         "là diễn giải."),
        ("Bối cảnh khai thác đặt bằng 0",
         "Thời tiết, hoạt động quân sự và suy giảm hệ thống đều ở mức 0 vì dự án không "
         "có dữ liệu khí tượng/quân sự ngày 21/12/2026. Theo đặc tả ATWI v2.1 các yếu tố "
         "này nhân tải lên tới 2,80 lần ở mức cao nhất. Bảng so sánh vì vậy chỉ phản ánh "
         "TẢI GIAO THÔNG, không phản ánh bối cảnh khai thác."),
        ("Đường CHC sử dụng là GIẢ ĐỊNH",
         "Không có dữ liệu gió (METAR/TAF) ngày 21/12/2026 nên không suy được đường CHC "
         "thực tế đang khai thác. Thứ tự chọn: (1) dựng được chuỗi cho cả hai chiều, "
         "(2) là chế độ khai thác công bố trong runway_geometry, (3) đến và đi CÙNG "
         "CHIỀU, (4) nhiều chuỗi phương thức nhất. Đường CHC khác có thể cho chuỗi dài "
         "ngắn khác và do đó tải khác. Riêng Điện Biên buộc phải dùng hai đầu ngược "
         "nhau (hạ 35, cất 17) vì bộ PTB RNP công bố chỉ có IAP cho đầu 35 và SID cho "
         "đầu 17 — đã ghi cảnh báo trong plan.json."),
        ("Phương thức bay cho từng chuyến là quy tắc CHỌN, không phải dữ liệu",
         "Kế hoạch bay không ghi SID/STAR thực tế được cấp. Mỗi chuyến chọn phương thức "
         "có hướng khớp nhất với sân bay đối tác (theo phương vị); không biết toạ độ sân "
         "đối tác thì phân bố vòng tròn với seed cố định."),
        ("Năm lượt không sinh được kịch bản",
         "Bốn lượt loại tàu 'ATEC' (không phải mã loại ICAO, không có trong BADA và "
         "không có trong bảng ánh xạ) và một lượt đến Vân Đồn: sân này chỉ công bố "
         "ILS U 03 là phương thức dẫn đường truyền thống, chưa được nhập bảng mô tả, "
         "nên không dựng được chuỗi tiếp cận."),
        ("Vân Đồn chỉ có chuyến đi",
         "Hệ quả của mục trên: ATWI của VVVD chỉ phản ánh một lượt cất cánh."),
        ("Không có sân bay Gia Lâm (VVGL)",
         "Kế hoạch bay có 1 lượt cất cánh từ VVGL nhưng dự án không có phương thức bay "
         "lẫn ngưỡng đường CHC của sân này."),
        ("Mô hình ATWI chưa được duyệt cho KPI",
         f"{T['mo_hinh_ten']} đang ở trạng thái '{T['mo_hinh_trang_thai']}', "
         f"approvedForKpi = {T['duoc_duyet_cho_kpi']}. Hệ số và ngưỡng có thể còn thay "
         f"đổi; thứ tự giữa các sân bền hơn trị số tuyệt đối."),
        ("Hệ số complexity không nằm trong đặc tả v2.1",
         f"Mô hình có thêm complexityCoeff = {T['he_so'].get('complexityCoeff')} nhân với "
         "mật độ giao thông. Mười ba dòng mẫu của đặc tả gốc khớp chính xác với bốn số "
         "hạng bối cảnh mà không cần số hạng này; đây là phần mở rộng của dự án."),
        *([("Mọi con số của vị trí đài chỉ huy là CẬN DƯỚI",
            f"Bảng tác vụ có {len(ma_don_gia_0)} mã đơn giá = 0 giây "
            f"({', '.join(ma_don_gia_0)}), tức mã đó KHÔNG đóng góp gì vào ATWI. "
            f"Mã này được gán cho {n_vt_dinh_gia_thieu}/{n_vt} vị trí trực, trải "
            f"{len(vt_dinh_gia_thieu)} cơ sở. RUNWAY_VISUAL_SCAN (nhìn đường CHC "
            "bằng mắt, bổ sung 27/12/2026 theo xác nhận của chuyên gia vận hành) "
            "chưa có nguồn nào cho thời lượng thật và cũng chưa có luật suy ra số "
            "lần từ dữ liệu vết bay, nên đơn giá 0 là CHỖ TRỐNG chứ không phải ước "
            "lượng. Hệ quả cho bảng so sánh: sân nào tải nghiêng về phần đài chỉ "
            "huy bị tính thiếu nhiều hơn sân nào tải nghiêng về tiếp cận và hiệp "
            "đồng, nên thứ hạng giữa hai nhóm đó chưa kết luận được.")]
          if ma_don_gia_0 else []),
        ("Chỉ số ATWI gộp KHÔNG phải mức dùng hết biên chế",
         f"Mẫu số của cột ATWI gộp là atcoOnPosition = {atco_mo_hinh} KSVKL × "
         f"{T['cua_so_s'] / 3600:.0f} giờ, lấy từ mô hình chứ không lấy từ số người "
         "trực thực tế. Vì vậy phải đọc là \"khối lượng công việc quy ra bao nhiêu "
         "KSVKL-giờ\": ATWI gộp 120 % nghĩa là việc đo được cần 1,2 người làm liên "
         "tục, KHÔNG phải biên chế đã dùng hết 120 %. Hệ quả tốt: thay đổi biên chế "
         "không làm xê dịch thứ hạng giữa các sân. Muốn biết mức dùng hết biên chế "
         "thì xem bảng tải theo từng vị trí — ở đó mẫu số là atcoCount của chính vị "
         "trí đó."),
        ("Mỗi vị trí trực khai 01 KSVKL; EC và PLC là hai vị trí riêng",
         f"atwi_positions.json đặt atcoCount = 1 cho tất cả {n_vt} vị trí. Từ "
         f"26/12/2026 EC và PLC được khai thành HAI vị trí riêng chứ không phải hai "
         f"người trên một vị trí: {len(cap_ecplc)} cơ sở có đúng một cặp EC/PLC, và "
         f"{len(cap_cung_ma)}/{len(cap_ecplc)} cặp mang Y HỆT bộ mã tác vụ. Chỗ hai "
         "mã trùng nhau thì ATWI của EC và của PLC BẰNG NHAU — tải không chia đôi, vì "
         "mô hình coi cả hai người cùng làm trọn bộ việc. Phân công chi tiết theo "
         "MANOP riêng của từng đài chưa được đối chiếu."),
        ("Chia vị trí trực chưa đồng nhất giữa các phân khu tiếp cận",
         "Theo quy tắc của chủ dự án, ba phân khu tiếp cận (Cát Bi–Vân Đồn, Cam Ranh, "
         "Phú Quốc) mỗi nơi 01 KSVKL đảm nhiệm tới điểm chuyển giao TWR ở 8 NM. Số "
         "vị trí thực tế đang khai báo trong atwi_positions.json: "
         + "; ".join(f"{ic} {n_vt_theo_san.get(ic, 0)} vị trí/"
                     f"{n_ksvkl_theo_san.get(ic, 0)} KSVKL"
                     for ic in ("VVCI", "VVVD", "VVCR", "VVPQ")
                     if ic in n_vt_theo_san)
         + ". Nguồn khai báo của từng nơi cũng khác nhau: "
         + "; ".join(
             f"{ic} ({', '.join(sorted({(p.get('source') or '?') for p in vt_all if p.get('icao') == ic}))})"
             for ic in ("VVCI", "VVVD", "VVCR", "VVPQ") if ic in n_vt_theo_san)
         + ". Hai hệ quả: (a) bảng tải theo vị trí của bốn sân này "
         "không so sánh trực tiếp được với nhau; (b) giả định về số người trực lệch "
         # TI LE max/min, khong phai max. Ban cu in thang max nen chi dung khi
         # con mot noi khai 01 KSVKL; tu 26/12/2026 min = 2 thi "5 lan" thanh sai.
         f"nhau tới {max(_kv := [n_ksvkl_theo_san[ic] for ic in ('VVCI', 'VVVD', 'VVCR', 'VVPQ') if n_ksvkl_theo_san.get(ic)]) / min(_kv):.1f}".replace(".", ",") + " "
         f"lần ({min(_kv)}–{max(_kv)} KSVKL), nên sân chia nhiều vị trí trông nhẹ tải hơn ở bảng mục 5 dù tổng "
         "khối lượng công việc như nhau. Cột ATWI gộp ở bảng chính KHÔNG bị ảnh "
         "hưởng vì nó tính theo giả định 01 KSVKL làm tất cả. Cách chia nào đúng là "
         "quyết định của chủ dự án."),
        ("Giờ thực tế",
         f"{sum(p['tong']['chuyen'] for p in plans.values())}/"
         f"{sum(p['tong']['chuyen'] for p in plans.values())} chuyến dùng GIỜ THỰC TẾ "
         f"(ATD/ATA). Số chuyến phải lùi về giờ kế hoạch ETD/ETA: "
         + str(sum(p["tong"]["gio_ke_hoach"] for p in plans.values()))
         + ". Số chuyến bị kẹp về mốc 0 vì thời điểm thả rơi vào trước 00:00: "
         + str(sum(p["tong"]["kep_ve_0"] for p in plans.values())) + "."),
    ]
    for a, b in gh:
        p = d.add_paragraph(style="List Number")
        p.add_run(a + ". ").bold = True
        p.add_run(b)

    d.add_heading("10. Nhận xét", level=1)
    cao = [x for x in san if x["atwi_gop_muc"] in ("high", "critical")]
    theo_doi = [x for x in san if x["atwi_gop_muc"] == "watch"]
    d.add_paragraph(
        f"Trong {len(san)} sân bay, {len(cao)} sân ở mức Cao/Tới hạn"
        + (f" ({', '.join(x['icao'] for x in cao)})" if cao else "")
        + (f" và {len(theo_doi)} sân ở mức Cần theo dõi "
           f"({', '.join(x['icao'] for x in theo_doi)})" if theo_doi else "")
        + f". {len(san) - len(cao) - len(theo_doi)} sân còn lại ở mức Bình thường.")
    dinh_nhat = max(san, key=lambda x: x["atwi_gop_dinh"])
    d.add_paragraph(
        f"Giờ cao điểm nặng nhất toàn mạng là {dinh_nhat['atwi_gop_gio_dinh']} UTC tại "
        f"{dinh_nhat['icao']} với ATWI gộp {dinh_nhat['atwi_gop_dinh']:.1f} % "
        f"({dinh_nhat['tau_dong_thoi_dinh']} tàu bay đồng thời ở giờ đông nhất).",
        style="List Bullet")
    # Nhom "san le" lay tu truong `nhom` cua chinh atwi_positions.json. Ban cu
    # loc `so_vi_tri_ksvkl == 1`; tu 26/12/2026 moi dai deu khai 02 vi tri
    # (EC + PLC) nen bo loc do tra ve RONG va min() nem ValueError.
    le = [x for x in san if nhom_theo_san.get(x["icao"]) == {"san_le"}]
    cau = ("Chênh lệch giữa các sân rất lớn: từ "
           f"{min(x['atwi_gop_toan_ky'] for x in san):.1f} % đến "
           f"{max(x['atwi_gop_toan_ky'] for x in san):.1f} % toàn kỳ. ")
    if le:
        muc_le = sorted({x["atwi_gop_muc"] for x in le})
        cau += (
            f"{len(le)} sân thuộc nhóm đài lẻ (mỗi nơi 02 KSVKL — EC và PLC — "
            f"phụ trách toàn bộ CTR), tải toàn kỳ từ "
            f"{min(x['atwi_gop_toan_ky'] for x in le):.1f} % đến "
            f"{max(x['atwi_gop_toan_ky'] for x in le):.1f} %"
            + (" và đều ở mức Bình thường" if muc_le == ["normal"]
               else f" (mức: {', '.join(muc_le)})")
            + ", nhưng giờ cao điểm cao nhất trong nhóm đã lên "
            f"{max(x['atwi_gop_dinh'] for x in le):.1f} % "
            f"({max(le, key=lambda x: x['atwi_gop_dinh'])['icao']}).")
    else:
        cau += ("Không sân nào trong kịch bản thuộc nhóm đài lẻ theo khai báo "
                "atwi_positions.json.")
    d.add_paragraph(cau, style="List Bullet")
    d.add_paragraph(
        "Khuyến nghị tiếp theo: bổ sung dữ liệu khí tượng và hoạt động quân sự để nâng "
        "mức bối cảnh khỏi 0; dựng pha lăn cho các sân đã có sơ đồ mặt đất để bảng so "
        "sánh có cả tải GCU; và ánh xạ tác vụ cho các vị trí kíp trưởng/giám sát.",
        style="List Bullet")

    out = HERE / "BaoCao_TaiCongViec_21122026.docx"
    d.save(out)
    print(f"-> {out.name} ({out.stat().st_size} byte)")

    # Ban Markdown de doc nhanh / dua vao git
    md = [f"# Báo cáo so sánh tải công việc KSVKL giữa các sân bay — 21/12/2026", "",
          f"Nguồn: {T['mo_hinh_ten']} v{T['mo_hinh_phien_ban']} "
          f"({T['mo_hinh_trang_thai']}); cửa sổ {T['cua_so_s'] / 60:.0f} phút; "
          f"t=0 ứng với 00:00 UTC 21/12/2026.", "",
          "| ICAO | Sân bay | Lượt (đến/đi) | CHC | Tàu trong giờ đông nhất | "
          "Giờ đông nhất | ATWI toàn kỳ | ATWI đỉnh | Mức tải |",
          "|---|---|---|---|---|---|---|---|---|"]
    for x in san:
        md.append(f"| {x['icao']} | {ten.get(x['icao'], '')} | {x['so_chuyen']} "
                  f"({x['arr']}/{x['dep']}) | {x['duong_chc']} | "
                  f"{x['tau_dong_thoi_dinh']} | {x['gio_dinh_tau']} | "
                  f"{x['atwi_gop_toan_ky']:.1f} % | {x['atwi_gop_dinh']:.1f} % | "
                  f"{MUC_VN[x['atwi_gop_muc']]} |")
    md += ["", "## Giới hạn dữ liệu", ""]
    md += [f"{i}. **{a}.** {b}" for i, (a, b) in enumerate(gh, 1)]
    md += ["", f"Chuyến bị huỷ (CNL) đã loại: {tomtat.get('chuyen_bi_huy_CNL')} dòng.",
           f"Sân bay có chuyến nhưng không sinh được kịch bản: "
           f"{len(khao['san_bay']) - len(san)}."]
    (HERE / "BaoCao_TaiCongViec_21122026.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8")
    print("-> BaoCao_TaiCongViec_21122026.md")


if __name__ == "__main__":
    main()
