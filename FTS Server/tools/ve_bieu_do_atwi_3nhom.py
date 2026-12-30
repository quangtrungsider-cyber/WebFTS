"""Bieu do ATWI trung binh theo 03 nhom — mot cot duy nhat, khong gi khac.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/tools/ve_bieu_do_atwi_3nhom.py"

Ra: docs/hinh/atwi_3nhom/ATWI_TB_3nhom.png
    docs/BieuDo_ATWI_TB_3Nhom.docx

Nguoi dung yeu cau 28/12/2026: "Don gian chi co cot ATWI TB, theo 03 nhom:
Nhom A: Cac san bay dia phuong. Nhom B: APP, Nhom C: Cac phan khu ACC, co
thanh bar ro (khong dua thong tin khac vao) chi ATWI TB thoi."

=> KHONG them p95, dinh, so chuyen, muc tai, vach nguong hay bat ky cot nao
khac. Moi lan ai do muon "them mot cot nho nua" thi doc lai cau tren.

NGUON SO: goi `bao_cao_atwi_thang11.tinh()` — DUNG ham da sinh ra ban bao cao
Word va giao dien web. Khong doc lai CSV roi tu trung binh: lam vay la mo mot
duong tinh song song, va duong song song chinh la thu da lam bieu do noi
30,19 % trong khi bang ghi 40,37 % (sua 27/12/2026).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402

GOC = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(GOC / "FTS Server" / "tools"))
import bao_cao_atwi_thang11 as B                                   # noqa: E402

RA_HINH = GOC / "docs" / "hinh" / "atwi_3nhom"
RA_WORD = GOC / "docs" / "BieuDo_ATWI_TB_3Nhom.docx"

#: Ten tieng Viet co dau cho ba san ma nguon du lieu chi co ban ASCII
#: (AIXM ghi "VVDB - DIEN BIEN/DIEN BIEN"). KHONG tu go: lay tu tai lieu
#: trong repo — docs/ATWI_READINESS_CHECK.md va
#: docs/DO_NHAY_THOI_DIEM_HIEP_DONG.md da dung cac ten nay.
TEN_CO_DAU = {
    "VVCI": "Cát Bi",
    "VVDB": "Điện Biên",
    "VVVD": "Vân Đồn",
}

#: Co so bi loai khoi bieu do vi KHONG CO MAU NAO. Dien trong `phan_nhom()`,
#: doc lai o `main()` va o ghi chu ban Word — bo im lang la kieu hong kho
#: phat hien nhat.
BO_VI_KHONG_DO_DUOC: list[str] = []

MAU = {"A": "#1F6FB4", "B": "#C77700", "C": "#1E7A4C"}
NHAN = {
    "A": "NHÓM A — Các sân bay địa phương",
    "B": "NHÓM B — Kiểm soát tiếp cận (APP)",
    "C": "NHÓM C — Các phân khu ACC",
}

plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 11,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
})


def vn(x: float) -> str:
    """Dinh dang so kieu Viet Nam — dung lai ham cua bo sinh bao cao."""
    return B.vn(x, 2)


def ten_gon(u: dict) -> str:
    """Ten hien tren truc, TUY theo loai don vi.

    VI SAO PHAI TUY LOAI (do duoc 28/12/2026): ban dau ham nay cat o dau "—"
    cho moi don vi. Voi san bay thi dung ("Đà Nẵng — Kiểm soát tiếp cận" ->
    "Đà Nẵng"), nhung voi phan khu ACC thi "ACC Hà Nội — Phân khu 4" bi cat
    thanh "ACC Hà Nội" — ca 11 phan khu hien RA Y HET NHAU tren bieu do, mat
    sach so phan khu. Nhin anh moi phat hien.

    Ten trong cau hinh co duoi " — PLC" (dong gop san bay le lay ten tu vi
    tri truc) va co ban chi co ASCII — ca hai deu khong hop de in bao cao.
    """
    ma_goc = u["ma"].split("-")[0]
    t = (u.get("ten") or u["ma"]).split(" (")[0].strip()
    for bo in (" — PLC", " — EC", " - PLC", " - EC"):
        t = t.replace(bo, "")

    if u.get("loai") == "acc_phan_khu":
        return t                        # GIU nguyen: "ACC Hà Nội — Phân khu 4"
    if "—" in t:                        # "Đà Nẵng — Kiểm soát tiếp cận"
        t = t.split("—")[0].strip()
    t = TEN_CO_DAU.get(ma_goc, t).strip()

    # Phan khu TMC/ARR chua co ten tieng Viet nen `ten` = chinh ma don vi.
    # Them "(ma)" vao nua se ra "VVNB_TMC_EC (VVNB_TMC_EC)" — do duoc bang
    # cach mo anh ra xem, 29/12/2026. Chi them ma khi no THEM thong tin.
    if t in (u["ma"], ma_goc):
        return u["ma"]
    return f"{t} ({ma_goc})"


def phan_nhom(dv: dict) -> dict[str, list[dict]]:
    """Chia don vi vao ba nhom theo DUNG cach nguoi dung mo ta.

    - A: san bay dia phuong = dong `san_bay` KHONG co nhanh APP. Sau san lon
         (TSN, NB, DN, CR, PQ, Cat Bi) co nhanh APP/TWR nen dong gop cua
         chung khong phai "san bay dia phuong", va de o day thi se cong trung
         voi chinh nhanh APP nam o nhom B.
    - B: cac nhanh `san_bay_app`.
    - C: cac `acc_phan_khu`.

    Nam ngoai pham vi (ghi ro trong ban Word, khong bien mat im lang):
    6 dong gop san lon, 6 nhanh TWR, 2 dong toan ACC.
    """
    co_app = {u["ma"].split("-")[0] for u in dv.values()
              if u.get("loai") == "san_bay_app"}
    g: dict[str, list[dict]] = {"A": [], "B": [], "C": []}
    BO_VI_KHONG_DO_DUOC.clear()
    for u in dv.values():
        if u.get("mean") is None:
            continue
        # LOC THEO SO MAU, KHONG theo `mean`. Co so khong duoc do (Ca Mau,
        # Long Thanh — khai bien che roi nhung thang 11 chua chay) co
        # `so_mau = 0` va `mean = 0.0` chu KHONG phai None. De nguyen thi
        # chung hien tren bieu do thanh hai thanh 0,00 %, doc ra la "do duoc
        # va rat ranh" — trong khi su that la CHUA HE DUOC DO.
        #
        # Do duoc 29/12/2026: nhom A phinh tu 15 len 17 vi dung hai dong nay.
        if not (u.get("so_mau") or 0):
            BO_VI_KHONG_DO_DUOC.append(u["ma"])
            continue
        loai = u.get("loai")
        if loai == "san_bay" and u["ma"] not in co_app:
            g["A"].append(u)
        elif loai in ("san_bay_app", "app_phan_khu"):
            # `app_phan_khu` = phan khu TMC/ARR, sinh khi chay bo tinh voi
            # `--tach-phan-khu-app`. PHAI nam o nhom B cung voi cac APP khac.
            #
            # Khong co nhanh nay thi khi chay tren bo du lieu DA TACH, hai
            # dong `VVNB-APP` va `VVTS-APP` co `so_mau = 0` (tai da chuyen het
            # sang phan khu con) nen bi loai, va NOI BAI VOI TAN SON NHAT —
            # hai co so ban nhat — BIEN MAT khoi nhom APP. Do duoc 29/12/2026:
            # nhom B tut tu 6 xuong 4.
            g["B"].append(u)
        elif loai == "acc_phan_khu":
            g["C"].append(u)
    for k in g:
        g[k].sort(key=lambda u: -(u["mean"] or 0.0))
    return g


def ve(g: dict[str, list[dict]], ra: Path) -> Path:
    """Mot hinh, ba bang ngang. Chieu cao tung bang ti le voi so thanh."""
    dem = [len(g[k]) for k in "ABC"]
    cao = sum(dem) * 0.40 + 2.2
    fig, truc = plt.subplots(
        3, 1, figsize=(10.2, cao), height_ratios=dem,
        gridspec_kw={"hspace": 0.38},
    )

    for ax, k in zip(truc, "ABC"):
        ds = g[k]
        y = range(len(ds))
        # MOI NHOM MOT THANG DO RIENG. Dung chung truc toi 47 % thi ca nhom A
        # (0,08–2,12 %) thanh nhung vach mo khong doc duoc — do bang cach ve
        # ra roi MO ANH XEM, 28/12/2026. Nguoi dung yeu cau "co thanh bar ro".
        # Doi lai khong so sanh duoc chieu dai thanh GIUA cac nhom, nen moi
        # thanh deu in san con so, va ban Word noi ro dieu nay.
        tran = max(u["mean"] for u in ds) * 1.16
        ax.barh(list(y), [u["mean"] for u in ds], height=0.66,
                color=MAU[k], zorder=3)
        ax.set_yticks(list(y))
        ax.set_yticklabels([ten_gon(u) for u in ds], fontsize=10.5)
        ax.invert_yaxis()
        ax.set_xlim(0, tran)
        # Ghi THANG DO ngay tren tieu de nhom. Bat buoc, khong phai trang tri:
        # moi nhom mot thang nen thanh 2,12 % cua Lien Khuong dai bang thanh
        # 40,37 % cua Phan khu 4 ACC Ha Noi. Nguoi doc luot qua se hieu nham
        # neu khong thay ngay day la hai thuoc do khac nhau.
        ax.set_title(f"{NHAN[k]}   (thang đo 0–{vn(tran)} %)", loc="left",
                     fontsize=12.5, fontweight="bold", color=MAU[k], pad=9)
        ax.tick_params(axis="y", length=0)
        # So le khi dai hep: `{v:.0f}` lam truc nhom A ra "0% 0% 1% 2% 2%"
        # — trung nhan va sai. Do duoc 28/12/2026 bang cach mo anh ra xem.
        nd = 1 if tran < 6 else 0
        ax.xaxis.set_major_formatter(
            lambda v, _, nd=nd: f"{v:.{nd}f}%".replace(".", ","))
        ax.grid(axis="x", alpha=0.18, zorder=0)
        ax.set_axisbelow(True)
        for i, u in enumerate(ds):
            ax.text(u["mean"] + tran * 0.012, i, vn(u["mean"]),
                    va="center", fontsize=10.5, fontweight="bold",
                    color=MAU[k])

    fig.suptitle("ATWI trung bình theo nhóm cơ sở — tháng 11/2026",
                 fontsize=15.5, fontweight="bold", y=0.998)
    fig.subplots_adjust(top=0.955, bottom=0.035, left=0.235, right=0.975)
    ra.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ra, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return ra


def xuat_word(g: dict[str, list[dict]], hinh: Path, meta: dict) -> Path:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, Inches

    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Inches(0.8)
        s.top_margin = s.bottom_margin = Inches(0.7)
    chuan = d.styles["Normal"]
    chuan.font.name = "Times New Roman"
    chuan.font.size = Pt(13)

    tieu_de = d.add_paragraph()
    tieu_de.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = tieu_de.add_run("BIỂU ĐỒ ATWI TRUNG BÌNH THEO NHÓM CƠ SỞ")
    r.bold = True
    r.font.size = Pt(14)
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(meta["nhan_ky"])
    r.italic = True

    d.add_picture(str(hinh), width=Inches(6.9))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Pham vi: noi ro cai gi KHONG co trong hinh. Co so bien mat im lang la
    # kieu hong kho phat hien nhat — nguyen tac da dung xuyen suot bo bao cao.
    p = d.add_paragraph()
    p.add_run("Phạm vi: ").bold = True
    p.add_run(
        f"{len(g['A'])} sân bay địa phương, {len(g['B'])} cơ sở kiểm soát "
        f"tiếp cận, {len(g['C'])} phân khu ACC. "
        "Biểu đồ không gồm dòng gộp của 6 sân bay có tách TWR/APP "
        "(để ở nhóm B theo nhánh tiếp cận, tránh cộng trùng), 6 nhánh đài "
        "kiểm soát tại sân và 2 dòng tổng của hai ACC."
    )
    if BO_VI_KHONG_DO_DUOC:
        p = d.add_paragraph()
        p.add_run("Không có trong biểu đồ: ").bold = True
        p.add_run(
            f"{', '.join(sorted(BO_VI_KHONG_DO_DUOC))} — đã khai biên chế "
            "nhưng tháng 11/2026 không có mẫu nào, nên bỏ khỏi biểu đồ thay vì "
            "vẽ thành cột 0 %. Cột 0 % sẽ bị đọc là “đo được và rất rảnh”, "
            "trong khi thực tế là chưa hề được đo."
        )

    p = d.add_paragraph()
    p.add_run("Cách tính: ").bold = True
    p.add_run(
        "ATWI trung bình là tỷ lệ nhu cầu trên năng lực, lấy trung bình trên "
        "mọi cửa sổ 5 phút trong 24 giờ của từng ngày — bằng tổng tải tuyệt "
        "đối chia cho tích của số kiểm soát viên với 24 giờ và số ngày. "
        "Mẫu số tính đủ cả ban đêm nên đây là cận dưới của nhu cầu ngày "
        "khai thác."
    )
    p = d.add_paragraph()
    p.add_run("Thang đo: ").bold = True
    p.add_run(
        "Mỗi nhóm có thang đo riêng để thanh của nhóm A đọc được — dải của "
        "nhóm A chỉ 0,08–2,12 %, dùng chung thang với nhóm C (tới 40,37 %) "
        "thì mọi thanh của nhóm A thành vạch mờ. Vì vậy KHÔNG so sánh chiều "
        "dài thanh giữa các nhóm; con số in sẵn trên từng thanh mới là căn cứ."
    )
    p = d.add_paragraph()
    p.add_run("Lưu ý khi so sánh: ").bold = True
    p.add_run(
        "ATWI là phần trăm trên năng lực RIÊNG của từng cơ sở, nên hai cơ sở "
        "khác biên chế không so sánh trực tiếp bằng cột này."
    )
    RA_WORD.parent.mkdir(parents=True, exist_ok=True)
    d.save(RA_WORD)
    return RA_WORD


def main() -> None:
    global RA_HINH, RA_WORD

    # Cho phep tro sang MOT BO KET QUA KHAC (vi du ban co tach phan khu
    # TMC/ARR). Khong co co nay thi phai sua ma moi doi duoc nguon — va sua ma
    # de sinh mot ban bao cao la cach chac chan de hai ban khong con tai lap
    # duoc nua.
    import argparse
    ap = argparse.ArgumentParser(description="Bieu do ATWI TB theo 03 nhom")
    ap.add_argument("--thu-muc", dest="thu_muc", default=None,
                    help="thu muc ket qua (mac dinh: ban cua bao cao thang 11)")
    ap.add_argument("--hinh", default=str(RA_HINH))
    ap.add_argument("--ra", default=str(RA_WORD))
    a = ap.parse_args()
    RA_HINH, RA_WORD = Path(a.hinh), Path(a.ra)

    # `tinh()` KHONG nhan tham so — no doc bien `KQ` o cap mo-dun cua
    # `bao_cao_atwi_thang11`. Dat lai bien do truoc khi goi, giong het cach
    # `bao_cao_atwi_thang11.main()` van lam.
    if a.thu_muc:
        B.KQ = Path(a.thu_muc)
    D = B.tinh()
    g = phan_nhom(D["don_vi"])
    # `nhan_ky` la nhan ky bao cao do chinh `tinh()` dung san
    # ("30 ngày, 01/11–30/11/2026"). KHONG tu ghep lai tu so ngay: ban dau
    # ham nay doc `meta.ds_ngay` — khoa khong ton tai, `.get()` tra ve rong
    # va ban Word in "0 ngày khai thác" ma khong bao gi. Doc tep Word ra moi
    # thay. Nay thieu khoa thi vo thang KeyError.
    nhan_ky = D["nhan_ky"]
    hinh = ve(g, RA_HINH / "ATWI_TB_3nhom.png")
    word = xuat_word(g, hinh, {"nhan_ky": nhan_ky})

    if BO_VI_KHONG_DO_DUOC:
        print(f"BO khoi bieu do (khong co mau nao): "
              f"{', '.join(sorted(BO_VI_KHONG_DO_DUOC))}")
    print(f"Nhom A (san bay dia phuong): {len(g['A'])}")
    print(f"Nhom B (APP)              : {len(g['B'])}")
    print(f"Nhom C (phan khu ACC)     : {len(g['C'])}")
    print(f"\n{hinh}  ({hinh.stat().st_size / 1024:,.0f} KB)")
    print(f"{word}  ({word.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
