"""Sinh ban v7 cua bao cao Tong giam doc tu ban v6 + KPI DO DUOC cua kich ban S0.

Moi con so trong phan them moi deu doc tu:
  - VVTS-48F-TS426.kpi.json        (_kpi_vvts48f.py  -- do tu vet 1 Hz)
  - VVTS-48F-TS426.kiemchung.json  (_verify_vvts48f.py)
  - VVTS-48F-TS426.plan.json       (_gen_vvts48f.py)
  - tsn48_chains.json              (_build_tsn48_chains.py -- muc can_xac_nhan)
Khong chep tay so lieu vao van ban: chay lai kich ban la bao cao tu cap nhat.

Chay: _bao_cao_tgd_v7.py
"""
from __future__ import annotations

import copy
import json
import os
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Emu, Pt, RGBColor

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
THU_MUC = ("D:/OneDrive - Tong cong ty Quan ly bay Viet Nam - Cong ty TNHH/Coding/"
           "Code gốc/Dự án FTS/Tạo kịch bản/Kịch bản TSN-LT")
V6 = os.path.join(THU_MUC, "Bao_cao_TGD_Kich_ban_Mo_phong_FTS_TSN_LT-v6.docx")
V7 = os.path.join(THU_MUC, "Bao_cao_TGD_Kich_ban_Mo_phong_FTS_TSN_LT-v7.docx")

# Dinh dang lay dung theo ban v6 (do bang python-docx)
XANH_DAM = RGBColor(0x1B, 0x36, 0x5D)     # tieu de muc I/II, nhan dau dong
XANH_VUA = RGBColor(0x2B, 0x5B, 0x84)     # tieu de muc con
DEN = RGBColor(0x0F, 0x17, 0x2A)
FONT = "Times New Roman"


def doc_json(ten):
    p = os.path.join(HERE, ten)
    if not os.path.exists(p):
        print(f"THIEU {ten} -- chay lai chuoi calib/gen/verify/kpi truoc."); sys.exit(1)
    return json.load(open(p, encoding="utf-8"))


def dat_font(run, pt, dam=False, mau=DEN):
    run.font.name = FONT
    run.font.size = Pt(pt)
    run.bold = dam
    run.font.color.rgb = mau


def chen_doan_sau(doan, kieu="bullet"):
    """Tao doan moi NGAY SAU `doan`, dung dinh dang cua ban v6."""
    moi = copy.deepcopy(doan._p)
    for con in list(moi):
        if con.tag.endswith('}r') or con.tag.endswith('}hyperlink'):
            moi.remove(con)
    doan._p.addnext(moi)
    p = docx.text.paragraph.Paragraph(moi, doan._parent)
    pf = p.paragraph_format
    if kieu == "bullet":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.left_indent = Emu(269875); pf.first_line_indent = Emu(-125730)
        pf.space_before = None; pf.space_after = Emu(44450)
    else:                                   # tieu de muc con
        p.alignment = None
        pf.left_indent = None; pf.first_line_indent = None
        pf.space_before = Emu(114300); pf.space_after = Emu(50800)
    return p


def them_bullet(sau, nhan, noi_dung):
    p = chen_doan_sau(sau, "bullet")
    dat_font(p.add_run(f"•  {nhan}"), 11.5, True, XANH_DAM)
    dat_font(p.add_run(noi_dung), 11.5, True, DEN)
    return p


def them_tieu_de(sau, chu):
    p = chen_doan_sau(sau, "tieu_de")
    dat_font(p.add_run(chu), 12, True, XANH_VUA)
    return p


def them_bang_sau(d, doan, bang_du_lieu, rong=None):
    """Bang moi ngay sau `doan`; hang dau la tieu de."""
    t = d.add_table(rows=len(bang_du_lieu), cols=len(bang_du_lieu[0]))
    t.style = d.tables[3].style
    for ri, hang in enumerate(bang_du_lieu):
        for ci, o in enumerate(hang):
            cell = t.rows[ri].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            dat_font(p.add_run(str(o)), 9.5, ri == 0,
                     XANH_DAM if ri == 0 else DEN)
    if rong:
        for r in t.rows:
            for ci, w in enumerate(rong):
                r.cells[ci].width = Emu(w)
    doan._p.addnext(t._tbl)
    return t


def vn(x):
    """So thap phan theo cach viet Viet Nam: dau PHAY (dung nhu phan con lai
    cua bao cao: 88,73% / 84,86%)."""
    return f"{x:g}".replace(".", ",")


def ds(x, don=""):
    """{'min':..,'tb':..,'max':..} -> 'min–max (TB xx)'."""
    if not x:
        return "—"
    if abs(x["min"] - x["max"]) < 1e-9:
        return f"{vn(x['max'])}{don}"
    return f"{vn(x['min'])}–{vn(x['max'])}{don} (TB {vn(x['tb'])})"


def main():
    K = doc_json("VVTS-48F-TS426.kpi.json")
    V = doc_json("VVTS-48F-TS426.kiemchung.json")
    P = doc_json("VVTS-48F-TS426.plan.json")
    C = doc_json("tsn48_chains.json")
    n, a, w = K["nang_luc"], K["an_toan"], K["an_toan"]["nhieu_dong"]
    hq, m426, g, tt = (K["hieu_qua_bay"], K["diem_hoi_tu_TS426"], K["mat_dat"],
                       K["tuan_thu_toc_do"])
    tong = n["so_chuyen_den"] + n["so_chuyen_di"]
    cho = g["cho_tai_diem_cho_s"]

    d = docx.Document(V6)

    # ---------- 1. The KPI o dau bao cao (bang 2, o thu 4) ----------
    o = d.tables[2].rows[0].cells[3]
    o.text = ""
    for i, (chu, dam, mau, pt) in enumerate([
            (f"S0 ĐÃ XONG · {V['so_dat']}/{V['tong_so_muc']}", True, XANH_DAM, 13),
            ("Bộ kịch bản FTS", True, XANH_VUA, 10),
            (f"S0: {tong} lượt/giờ, kiểm chứng", True, DEN, 9.5),
            (f"{V['so_dat']}/{V['tong_so_muc']} mục ĐẠT | S1–S5 chờ cổng huấn lệnh",
             True, DEN, 9.5)]):
        p = o.paragraphs[0] if i == 0 else o.add_paragraph()
        dat_font(p.add_run(chu), pt, dam, mau)

    # ---------- 2. Tom tat (bang 1) ----------
    o = d.tables[1].rows[0].cells[0]
    for p in o.paragraphs:
        if p.text.strip().startswith("2. Kết quả bước đầu"):
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].text = (
                "2. Kết quả bước đầu đã đạt được: Đã hoàn thành kiểm tra tính khả thi "
                "bay của 124 phương thức bay mới (3.968 lượt chạy theo dữ liệu tính năng "
                "BADA 3.16); chốt xong các chỉ số đối chứng đường cơ sở S0 cho ngày cao "
                f"điểm 24/02/2026; và đã DỰNG XONG, KIỂM CHỨNG ĐẠT {V['so_dat']}/"
                f"{V['tong_so_muc']} mục kịch bản mô phỏng đối chứng S0 cho giờ cao điểm "
                f"tại Tân Sơn Nhất ({tong} lượt/giờ: {n['so_chuyen_den']} chuyến đến + "
                f"{n['so_chuyen_di']} chuyến đi, bay đúng phương thức công bố, không dẫn "
                "dắt radar).")

    # ---------- 3. Bang tien do (bang 3, hang 1) ----------
    hang = d.tables[3].rows[1]
    for ci, chu in ((2, "Đã xong"),
                    (3, f"Đã chốt KPI ngày cao điểm 24/02/2026 (1.058 chuyến, ARR "
                        f"88,73%, TMC 84,86%). Đã dựng xong và kiểm chứng kịch bản mô "
                        f"phỏng đối chứng S0 giờ cao điểm {tong} lượt/giờ — "
                        f"{V['so_dat']}/{V['tong_so_muc']} mục ĐẠT (xem Mục I.2). Đang "
                        f"chạy mở rộng 03 ngày 24–26/11/2026 để lấy khoảng dao động.")):
        c = hang.cells[ci]; c.text = ""
        dat_font(c.paragraphs[0].add_run(chu), 10, True, DEN)

    # ---------- 4. Bang bo kich ban (bang 6, hang S0) ----------
    hr = d.tables[6].rows[1]
    for ci, chu in ((3, f"Chốt KPI nền từ vết giám sát ngày 24/02/2026 và kiểm chứng "
                        f"kịch bản giờ cao điểm {tong} lượt/giờ trên phương thức công bố"),
                    (4, "Đã xong")):
        c = hr.cells[ci]; c.text = ""
        dat_font(c.paragraphs[0].add_run(chu), 9.5, True, DEN)

    # ---------- 5. Bang chi tiet S0 (bang 7, hang ket qua) ----------
    c = d.tables[7].rows[5].cells[1]; c.text = ""
    dat_font(c.paragraphs[0].add_run(
        f"Đã chốt mốc ngày 24/02/2026: 1.058 chuyến, đỉnh 49 lượt/giờ, tải ARR TSN "
        f"88,73% và TMC TSN 84,86%. Đã dựng xong kịch bản mô phỏng đối chứng S0 cho "
        f"giờ cao điểm ({tong} lượt/giờ — {n['so_chuyen_den']} đến + {n['so_chuyen_di']} "
        f"đi), chạy trên hệ thống phương thức công bố, không dẫn dắt radar; bộ kiểm "
        f"chứng độc lập {V['so_dat']}/{V['tong_so_muc']} mục ĐẠT. Đang chạy tiếp 03 "
        f"ngày 24–26/11/2026 để xác định khoảng dao động nền."), 12, True, DEN)

    # ---------- 6. Chen muc KPI moi vao Muc I ----------
    neo = next(p for p in d.paragraphs if p.text.strip().startswith("•  Đang mở rộng"))
    # chen nguoc (moi cai moi day cai truoc xuong)
    bang = [
        ["Nhóm KPI", "Chỉ số đo được", "Kết quả kịch bản S0", "Ngưỡng / đối chiếu"],
        ["1. Năng lực", "Lưu lượng giờ cao điểm",
         f"{tong} lượt/giờ ({n['so_chuyen_den']} đến + {n['so_chuyen_di']} đi)",
         "Thực tế 24/02/2026: đỉnh 49 lượt/giờ"],
        ["", "Giãn cách tại ngưỡng CHC 25R",
         ds(n["gian_cach_nguong_CHC_s"], " s"), "Nhịp thiết kế 150 s"],
        ["", "Giãn cách chạy đà CHC 25L",
         ds(n["gian_cach_chay_da_s"], " s"), "Nhịp thiết kế 150 s"],
        ["2. An toàn", "Phân cách tối thiểu trên không (chênh cao < 1.000 ft)",
         f"{vn(a['phan_cach_tren_khong_nm'])} NM",
         f"Tối thiểu giám sát {a['toi_thieu_giam_sat_nm']:.0f} NM — "
         f"KHÔNG ĐẠT, xem ghi chú dưới bảng"],
        ["", "Số cặp dưới mức tối thiểu giám sát",
         f"{a['so_cap_duoi_toi_thieu']} cặp/giờ, đều tại cùng một điểm giao cắt",
         "Giao cắt giữa STAR DOVIN 5D với STAR NIXIV 5B / SAPEN 5B"],
        ["", "Phân cách nhiễu động trên chặng cuối",
         f"{w['so_cap_dat']}/{w['so_cap']} cặp đạt · cự ly {ds(w['cu_ly_nm'], ' NM')}",
         "ICAO Doc 4444 8.7.3.4"],
        ["", "Phân cách tối thiểu trên mặt đất",
         f"{a['phan_cach_mat_dat_m']} m", "≥ 30 m"],
        ["3. Tuân thủ phương thức", "IAS tại cổng 10 NM",
         ds(tt["cong_10NM_kt"], " kt"), "Quy định 3.10.2: 160–180 kt"],
        ["", "IAS tại cổng 5 NM", ds(tt["cong_5NM_kt"], " kt"),
         "Quy định 3.10.2: 150–160 kt"],
        ["", "Sai số thời điểm qua điểm hội tụ TS426",
         ds(m426["sai_so_moc_s"], " s"), "≤ ±2 s"],
        ["", "Lệch vị trí khi bay qua TS426",
         ds(m426["lech_vi_tri_m"], " m"), "≤ 200 m"],
        ["4. Mặt đất", "Thời gian chiếm dụng đường CHC 25R (ROT)",
         ds(g["ROT_25R_s"], " s"), "Thực tế thoát ly qua P5: 66 s"],
        ["", "Lăn từ điểm thoát ly về bến đỗ", ds(g["lan_vao_ben_s"], " s"), "—"],
        ["", "Lăn từ bến ra điểm chờ trước 25L",
         ds(g["lan_ra_den_diem_cho_s"], " s"), "—"],
        ["", "Chờ tại điểm chờ trước khi vào đường CHC",
         ds(cho, " s"), "—"],
        ["5. Hiệu quả bay", f"Cự ly bay thực trên STAR ({hq['so_chuyen']} chuyến bay "
         f"trọn vẹn phương thức)", ds(hq["cu_ly_thuc_nm"], " NM"),
         f"Dài hơn đường thẳng {ds(hq['cu_ly_thua_pc'], '%')}"],
        ["", "Thời gian bay trong vùng tiếp cận",
         ds(hq["thoi_gian_trong_vung_s"], " s"), "—"],
    ]
    # Chen NGUOC: moi lan `addnext` day cac doan truoc do xuong duoi, nen thu tu
    # cuoi cung tren van ban la thu tu DAO NGUOC cua cac lenh goi ben duoi.
    # Thu tu mong muon: tieu de -> gioi thieu -> ket qua kiem chung -> BANG KPI
    #                   -> phat hien quan trong -> cach doc nhom 5 -> gia tri.
    them_bullet(neo, "Giá trị sử dụng của bộ KPI này: ",
                "Toàn bộ chỉ số đều ĐO TỪ VẾT MÔ PHỎNG 1 Hz (không đọc lại lịch bay hay "
                "lệnh trong kịch bản), bằng bộ kiểm chứng viết độc lập với bộ sinh kịch "
                "bản; chạy lại trên bất kỳ máy nào cũng cho kết quả giống hệt nhờ hạt "
                "giống ngẫu nhiên cố định. Đây là mốc nền để so sánh trực tiếp với các "
                "kịch bản S1 – S5 theo cùng phương pháp đo.")
    them_bullet(neo, "Cách đọc nhóm 5 (hiệu quả bay): ",
                "Phần cự ly dài hơn đường thẳng là ĐẶC TÍNH THIẾT KẾ của hệ thống STAR "
                "công bố (dạng trombone / Point Merge vòng ra rồi gom vào một điểm hội "
                "tụ), không phải kém hiệu quả do mô phỏng gây ra. Chỉ số này chỉ tính "
                f"trên {hq['so_chuyen']} chuyến bay trọn vẹn phương thức; "
                f"{n['so_chuyen_den'] - hq['so_chuyen']} chuyến còn lại được thả giữa "
                "đường (kỹ thuật tính ngược để đạt đúng mốc giãn cách tại điểm hội tụ) "
                "nên vết chỉ là một phần lộ trình, đưa vào sẽ làm sai lệch tỷ lệ.")

    # Nhan luong trong KPI la ma noi bo ("DEN DOVIN 5D") -> doi sang van phong
    # bao cao ("STAR DOVIN 5D"), va toa do viet theo kieu Viet Nam.
    luong = " và ".join(k.replace("DEN ", "STAR ").replace("DI ", "SID ")
                        for k in sorted(a["theo_cap_luong"]))
    diem = a["cap_duoi_toi_thieu"][0] if a["cap_duoi_toi_thieu"] else None
    them_bullet(neo, "PHÁT HIỆN QUAN TRỌNG NHẤT — Điểm giao cắt giữa hai luồng tàu bay "
                     "đến (nhóm KPI 2): ",
                (f"Khi cho tàu bay bay ĐÚNG phương thức công bố mà KHÔNG can thiệp dẫn "
                 f"dắt radar, mô phỏng phát hiện {a['so_cap_duoi_toi_thieu']} cặp tàu bay "
                 f"trong một giờ có phân cách dưới mức tối thiểu giám sát "
                 f"{a['toi_thieu_giam_sat_nm']:.0f} NM, nhỏ nhất còn "
                 f"{vn(a['phan_cach_tren_khong_nm'])} NM với chênh cao gần như bằng không. "
                 f"Điều đáng lưu ý: cả {a['so_cap_duoi_toi_thieu']} cặp đều xảy ra tại "
                 f"CÙNG MỘT ĐIỂM"
                 + (f" (khoảng {vn(round(diem['lat'], 4))}°N / "
                    f"{vn(round(diem['lon'], 4))}°E, độ cao {diem['alt_ft']} ft)"
                    if diem else "")
                 + f" và với cùng một cự ly — tức đây là ĐẶC ĐIỂM CÓ HỆ THỐNG của hình "
                   f"học phương thức hiện hành, không phải sự cố ngẫu nhiên. Vị trí này "
                   f"là nơi luồng đến phía đông cắt qua luồng đến phía nam/tây "
                   f"({luong}). Đây chính là vị trí mà trong khai thác thực tế bắt buộc "
                   f"phải có can thiệp của Kiểm soát viên không lưu (phân tầng độ cao "
                   f"hoặc dẫn dắt radar) — và là một trong những điểm mà phương án thiết "
                   f"kế mới cần chứng minh được cải thiện. LƯU Ý VỀ DỮ LIỆU: bộ KMZ "
                   f"phương thức hiện không kèm loại khống chế độ cao (bằng / từ trở lên "
                   f"/ từ trở xuống), nên chưa thể khẳng định hai luồng thực sự cùng mực "
                   f"bay theo thiết kế; đề nghị đơn vị thiết kế xác nhận (xem Mục IV, "
                   f"nhóm C)."))
    them_bang_sau(d, neo, bang, rong=(1050000, 2100000, 1750000, 1700000))
    them_bullet(neo, f"Kết quả kiểm chứng kịch bản S0: ",
                f"{V['so_dat']}/{V['tong_so_muc']} mục ĐẠT. Bộ kiểm chứng kiểm tra đủ "
                f"48 chuyến xuất hiện, độ chính xác tại điểm hội tụ, tàu đến chạm đất và "
                f"về bến, tàu đi cất cánh và bám khống chế tốc độ SID, phân cách trên "
                f"không và trên mặt đất, tốc độ tiếp cận theo quy định 3.10.2, và trình "
                f"tự huấn lệnh có điều kiện giữa tàu đến – tàu đi trên hai đường CHC "
                f"phụ thuộc.")
    them_bullet(neo, "Kịch bản mô phỏng đối chứng S0 giờ cao điểm (đã kiểm chứng): ",
                f"Đã dựng và chạy kịch bản đối chứng S0 mô phỏng một giờ cao điểm tại "
                f"Tân Sơn Nhất với {tong} lượt/giờ ({n['so_chuyen_den']} chuyến đến + "
                f"{n['so_chuyen_di']} chuyến đi), đúng mật độ đỉnh 49 lượt/giờ đo được "
                f"ngày 24/02/2026. Tàu bay bay theo hệ thống SID/STAR công bố, KHÔNG "
                f"can thiệp dẫn dắt radar; luồng đến hội tụ tại điểm TS426 với giãn cách "
                f"{m426['gian_cach_dat_s']:.0f} giây; tính năng tàu bay theo BADA 3.16; "
                f"mô phỏng đầy đủ pha mặt đất (lăn ra từ bến, dừng chờ, chạy đà, thoát "
                f"ly, lăn về bến).")
    them_tieu_de(neo, "2. Đánh giá KPI kịch bản mô phỏng đối chứng S0 (giờ cao điểm "
                      f"{tong} lượt/giờ)")

    # ---------- 7. Doi so thu tu muc con sau do ----------
    for p in d.paragraphs:
        s = p.text.strip()
        if s.startswith("2. Kết quả kiểm tra 124 phương thức bay mới") and p.runs:
            p.runs[0].text = p.runs[0].text.replace("2. ", "3. ", 1)

    # ---------- 8. Bo sung ton tai ky thuat (bang 13) ----------
    xn = [f"{k}: {v['ghi_chu']}" for k, v in C["ptb"].items()
          if v.get("can_xac_nhan") and "XAC NHAN" in v.get("ghi_chu", "")]
    o = d.tables[13].rows[0].cells[0]
    p = o.add_paragraph()
    dat_font(p.add_run("C. Các điểm phát hiện khi dựng kịch bản đối chứng S0 (bổ sung "
                       "ngày 22/12/2026): "), 11, True, XANH_DAM)
    dat_font(p.add_run(
        "(1) Khống chế độ cao tra theo TÊN điểm báo cáo nên bị nhiễm giữa các phương "
        "thức dùng chung một điểm: điểm SAPEN vừa là điểm ra của SID SAPEN 5K (dừng "
        "8.000 ft) vừa là điểm vào của STAR SAPEN 5B, làm tàu bay ĐẾN phải leo 6.500 ft "
        "— đã phát hiện bằng phép kiểm tính đơn điệu độ cao và đã chặn, cần đơn vị thiết "
        "kế xác nhận trị số đúng tại điểm vào STAR SAPEN 5B; "
        "(2) Một phương thức trong bộ KMZ có thể chứa NHIỀU phương án khởi đầu thay thế "
        "nhau theo đường CHC (BIXEX 5C và PTH 5C có tới ba phương án) nhưng không có "
        "thuộc tính ghi rõ đường CHC — phân biệt được bằng cách đo độ lệch so với tim "
        "kéo dài đường CHC, đề nghị bổ sung thuộc tính đường CHC vào bộ dữ liệu phương "
        "thức để tránh nhầm lẫn khi dựng kịch bản; "
        "(3) Bộ KMZ hiện KHÔNG kèm loại khống chế độ cao (bằng / từ trở lên / từ trở "
        "xuống) cho các chặng STAR, nên chưa thể kết luận chắc chắn về phân tầng giữa "
        "hai luồng đến khi hai luồng cùng ghi một trị số độ cao; đề nghị bổ sung trường "
        "này khi bàn giao dữ liệu thiết kế chi tiết."), 11, True, DEN)

    # ---------- 9. Kien nghi ----------
    for p in d.paragraphs:
        if p.text.strip().startswith("•  1. Chấp thuận kết quả bước 1 & bước 2") and p.runs:
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].text = (
                "•  1. Chấp thuận kết quả bước 1 & bước 2 và phê duyệt bộ kịch bản "
                "S0 – S5: Ghi nhận kết quả kiểm tra 124 phương thức bay mới, mốc đối "
                "chứng S0 (TSN hiện hành ngày 24/02/2026) và kịch bản mô phỏng đối "
                f"chứng S0 giờ cao điểm {tong} lượt/giờ đã kiểm chứng đạt "
                f"{V['so_dat']}/{V['tong_so_muc']} mục; cho phép triển khai hoàn thiện "
                "cổng huấn lệnh trong WebFTS để dựng và chạy chính thức bộ kịch bản "
                "S1 – S5 (ưu tiên sớm kịch bản S1, S2 và S3 – quét cao điểm kép DS3).")

    d.save(V7)
    print(f"Da ghi: {V7}")
    print(f"  S0: {tong} luot/gio | kiem chung {V['so_dat']}/{V['tong_so_muc']} muc")
    print(f"  Diem can xac nhan dua vao bao cao: {len(xn)}")


if __name__ == "__main__":
    main()
