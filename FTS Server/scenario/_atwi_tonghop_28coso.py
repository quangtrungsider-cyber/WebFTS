"""Gop ket qua ATWI cua CA 25 co so vao mot bang duy nhat.

PHAM VI DOI TU 28 XUONG 25 NGAY 27/12/2026. Nguoi dung chot: "PR va KP la san
bay quan su" -> VVPR (Phan Rang) va VVKP (Kep) bi LOAI khoi pham vi danh gia,
xu ly giong VVVT (Vung Tau) va VVGL (Gia Lam) tu truoc. VVGB (Gia Binh) cung
duoc go cho toi khi nguoi dung quyet -- no khong nam trong quyet dinh 27/12.
Ten tep (`*28COSO*`, `BaoCao_ATWI_28CoSo.md`) giu nguyen de khong keo theo mot
loat doi duong dan; con so that luon doc tu `tong_so_co_so` trong JPSON ket qua.

Ba nguon khac nhau, moi nguon mot loai du lieu vao -- KHONG tron lan, moi dong
deu ghi ro nguon va do tin cay:

  21 san bay  : mang_21122026/ATWI-TONGHOP.json
                Tu "Tep kich ban" MANG-<ICAO>-21122026.scn (kich ban toan mang
                ngay 21/12/2026, 2.144 chuyen gio that). Cua so 60 phut.
  Long Thanh  : atwi_tsn_lt/atwi_vvlt_48chuyen.json
                Tu vet bay mo phong headless kich ban 48 chuyen. Cua so 5 phut.
  ACC Ha Noi  : atwi_acc/atwi_vvhn_acc_hanoi.json
                Tu vet bay ADS-B THAT ngay 05/6/2026. Cua so 60 phut.
  ACC HCM     : atwi_acc/atwi_vvhm_acc_hcm.json -- KHONG danh gia duoc.
  01 san con lai (Ca Mau): khong co kich ban -> khong danh gia duoc.

CON SO ATWI DA TINH LAI 28/12/2026. Truoc do cac gia tri dinh trong bang duoc
tinh TRUOC khi nguoi dung sua bien che (26-27/12/2026), tuc con mau so cu. Dot
28/12 da chay lai du chuoi `_atwi_mang_21122026.py` -> tep nay, nen bang hien
tai phan anh dung bien che da chot VA ban sua bo ma theo vai cua APP Cat Bi /
APP Phu Quoc (go no ky thuat `LECH_VAI_DA_BIET` trong
tests/test_atwi_vi_tri_ksvkl.py). Moi lan sua atwi_positions.json deu phai chay
lai dung chuoi do, neu khong bang se lech am tham voi du lieu goc.

LUU Y KHI DOC: ba nguon dung CUA SO khac nhau (60 phut vs 5 phut) va DU LIEU
VAO khac nhau (tep kich ban vs vet bay mo phong vs vet bay ADS-B that), nen
con so dinh KHONG so sanh truc tiep duoc giua cac nhom. Cua so cang ngan thi
dinh cang cao. Bang nay de thay BUC TRANH BAO PHU, khong phai de xep hang.

Chay: .venv/Scripts/python.exe -X utf8 "FTS Server/scenario/_atwi_tonghop_28coso.py"
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "FTS Server" / "data"

F_21 = HERE / "mang_21122026" / "ATWI-TONGHOP.json"
F_LT = HERE / "atwi_tsn_lt" / "atwi_vvlt_48chuyen.json"
F_HN = HERE / "atwi_acc" / "atwi_vvhn_acc_hanoi.json"
F_HM = HERE / "atwi_acc" / "atwi_vvhm_acc_hcm.json"
RA = HERE / "atwi_acc" / "ATWI-TONGHOP-28COSO.json"

TEN = {
    "VVTS": "Tân Sơn Nhất", "VVNB": "Nội Bài", "VVDN": "Đà Nẵng",
    "VVLT": "Long Thành", "VVPQ": "Phú Quốc", "VVCI": "Cát Bi",
    "VVCR": "Cam Ranh", "VVVD": "Vân Đồn", "VVDB": "Điện Biên",
    "VVVH": "Vinh", "VVTX": "Thọ Xuân", "VVDH": "Đồng Hới",
    "VVPB": "Phú Bài", "VVCA": "Chu Lai", "VVPC": "Phù Cát",
    "VVPK": "Pleiku", "VVDL": "Liên Khương", "VVBM": "Buôn Ma Thuột",
    "VVRG": "Rạch Giá", "VVCM": "Cà Mau", "VVCS": "Côn Đảo",
    "VVCT": "Cần Thơ", "VVTH": "Tuy Hoà",
    "VVHN": "ACC Hà Nội", "VVHM": "ACC Hồ Chí Minh",
}

# San co cau hinh bien che nhung KHONG co kich ban ngay 21/12/2026.
# VVGB/VVKP/VVPR da bi go khoi day 27/12/2026 -- xem docstring dau tep. Chung
# khong co vi tri truc nao trong atwi_positions.json nua, nen de lai se tao ra
# nhung dong "0 vi tri" vo nghia trong bang.
LY_DO_KHONG_CO_KICH_BAN = {
    "VVCM": "Khong co chuyen bay trong kich ban mang ngay 21/12/2026.",
}


F_MD = HERE / "BaoCao_ATWI_28CoSo.md"
MOC_BAT_DAU = "<!-- BANG-TU-SINH:BAT-DAU -->"
MOC_KET_THUC = "<!-- BANG-TU-SINH:KET-THUC -->"


def _pct(v) -> str:
    """So thap phan kieu Viet Nam: dau phay, kem dau %."""
    return "—" if v is None else f"{v:.2f} %".replace(".", ",")


def ghi_bang_vao_bao_cao(dong: list[dict]) -> None:
    """Ghi de khoi bang trong bao cao .md bang so liet ra tu JSON.

    Truoc day bang nay duoc GO TAY, va da lech that: bo tong hop doc lai
    ATWI-TONGHOP.json moi (Tan Son Nhat 180,99 %) trong khi bao cao van ghi so
    cu (192,86 %). Tu sinh de khong con cho lech.
    """
    if not F_MD.exists():
        print(f"  (bo qua: khong thay {F_MD.name})")
        return
    noi_dung = F_MD.read_text(encoding="utf-8")
    if MOC_BAT_DAU not in noi_dung or MOC_KET_THUC not in noi_dung:
        print(f"  (bo qua: {F_MD.name} khong co moc BANG-TU-SINH)")
        return

    hang = ["| ICAO | Cơ sở | Đỉnh | Toàn kỳ | Vị trí | Cửa sổ | Vị trí nặng nhất |",
            "|---|---|---:|---:|---:|---:|---|"]
    for x in dong:
        if not x["danh_gia_duoc"]:
            hang.append(f"| {x['icao']} | {x['ten']} | — | — | "
                        f"{x['so_vi_tri']} | — | **không đánh giá được** |")
            continue
        dinh = _pct(x.get("atwi_gop_dinh"))
        toan = _pct(x.get("atwi_gop_toan_ky"))
        # To dam cac co so vuot nguong toi han (85 %)
        if (x.get("atwi_gop_dinh") or 0) > 85:
            dinh = f"**{dinh}**"
        if (x.get("atwi_gop_toan_ky") or 0) > 85:
            toan = f"**{toan}**"
        cs = f"{x['cua_so_phut']} ph"
        if x["cua_so_phut"] != 60:
            cs = f"**{cs}**"
        nang = x.get("vi_tri_nang_nhat") or "—"
        hang.append(f"| {x['icao']} | {x['ten']} | {dinh} | {toan} | "
                    f"{x['so_vi_tri']} | {cs} | {nang} |")

    toi_han = [x["ten"] for x in dong
               if x["danh_gia_duoc"] and (x.get("atwi_gop_dinh") or 0) > 85]
    hang.append("")
    hang.append(f"{len(toi_han)} cơ sở vượt ngưỡng tới hạn: "
                f"**{', '.join(toi_han)}**.")

    i = noi_dung.index(MOC_BAT_DAU) + len(MOC_BAT_DAU)
    j = noi_dung.index(MOC_KET_THUC)
    moi = noi_dung[:i] + "\n" + "\n".join(hang) + "\n" + noi_dung[j:]
    F_MD.write_text(moi, encoding="utf-8")
    print(f"  Da ghi lai bang {len(dong)} dong vao {F_MD.name}")


def main() -> None:
    vi_tri = json.loads((DATA / "atwi_positions.json").read_text(encoding="utf-8"))
    so_vt = {}
    for p in vi_tri:
        so_vt.setdefault(p["icao"], [0, 0])
        so_vt[p["icao"]][0] += 1
        if p["taskCodes"]:
            so_vt[p["icao"]][1] += 1

    dong = []

    # ---- 21 san bay tu kich ban mang ----
    d21 = json.loads(F_21.read_text(encoding="utf-8"))
    for s in d21["san_bay"]:
        vt = s.get("vi_tri_tai_cao_nhat_toan_ky") or {}
        dong.append({
            "icao": s["icao"], "ten": TEN.get(s["icao"], s["icao"]),
            "danh_gia_duoc": True,
            "nguon": "kich ban mang 21/12/2026 (tep kich ban)",
            "cua_so_phut": 60,
            "so_chuyen": s.get("so_chuyen"),
            "so_vi_tri": so_vt.get(s["icao"], [0, 0])[0],
            "so_vi_tri_chiu_tai": so_vt.get(s["icao"], [0, 0])[1],
            "tau_dong_thoi_dinh": s.get("tau_dong_thoi_dinh"),
            "atwi_gop_toan_ky": s.get("atwi_gop_toan_ky"),
            "atwi_gop_dinh": s.get("atwi_gop_dinh"),
            "muc": s.get("atwi_gop_muc"),
            "vi_tri_nang_nhat": vt.get("ten"),
            "vi_tri_nang_nhat_pct": vt.get("pct"),
        })

    # ---- Long Thanh tu kich ban 48 chuyen ----
    if F_LT.exists():
        dlt = json.loads(F_LT.read_text(encoding="utf-8"))
        nang = max(dlt["vi_tri"].values(),
                   key=lambda x: x["atwi_dinh_phan_tram"])
        dong.append({
            "icao": "VVLT", "ten": TEN["VVLT"], "danh_gia_duoc": True,
            "nguon": "kich ban 48 chuyen (vet bay mo phong headless)",
            "cua_so_phut": 5,
            "so_chuyen": dlt.get("so_tau_bay"),
            "so_vi_tri": so_vt.get("VVLT", [0, 0])[0],
            "so_vi_tri_chiu_tai": so_vt.get("VVLT", [0, 0])[1],
            "tau_dong_thoi_dinh": nang.get("so_tau_cua_so_dinh"),
            "atwi_gop_toan_ky": None,
            "atwi_gop_dinh": nang["atwi_dinh_phan_tram"],
            "atwi_dinh_chi_tu_du_lieu_that":
                nang.get("atwi_dinh_chi_tu_du_lieu_that_phan_tram"),
            "muc": None,
            "vi_tri_nang_nhat": nang["ten"],
            "vi_tri_nang_nhat_pct": nang["atwi_dinh_phan_tram"],
            "ghi_chu": "Cua so 5 phut nen con so dinh KHONG so sanh truc tiep "
                       "duoc voi 21 san (cua so 60 phut).",
        })

    # ---- ACC Ha Noi tu vet bay ADS-B that ----
    if F_HN.exists():
        dhn = json.loads(F_HN.read_text(encoding="utf-8"))
        nang = max(dhn["vi_tri"].values(),
                   key=lambda x: x["atwi_dinh_phan_tram"])
        vuot = [r for r in dhn["vi_tri"].values()
                if (r.get("ty_le_dinh_tren_nang_luc_phan_tram") or 0) > 100]
        dong.append({
            "icao": "VVHN", "ten": TEN["VVHN"], "danh_gia_duoc": True,
            "nguon": "vet bay ADS-B THAT ngay 05/6/2026",
            "cua_so_phut": 60,
            "so_chuyen": dhn.get("so_tau_bay"),
            "so_vi_tri": so_vt.get("VVHN", [0, 0])[0],
            "so_vi_tri_chiu_tai": so_vt.get("VVHN", [0, 0])[1],
            "tau_dong_thoi_dinh": nang.get("dinh_so_tau_trong_ngay"),
            "atwi_gop_toan_ky": None,
            "atwi_gop_dinh": nang["atwi_dinh_phan_tram"],
            "atwi_dinh_chi_tu_du_lieu_that":
                nang.get("atwi_dinh_chi_tu_du_lieu_that_phan_tram"),
            "muc": None,
            "vi_tri_nang_nhat": nang["ten"],
            "vi_tri_nang_nhat_pct": nang["atwi_dinh_phan_tram"],
            "so_phan_khu_vuot_nang_luc_cong_bo": len({r["phan_khu"] for r in vuot}),
            "ghi_chu": "Nguon DUY NHAT trong ca bang la vet bay THAT (khong phai "
                       "mo phong). Luu luong gio cao diem VUOT nang luc cong bo "
                       "o mot so phan khu.",
        })

    # ---- ACC HCM: khong danh gia duoc ----
    if F_HM.exists():
        dhm = json.loads(F_HM.read_text(encoding="utf-8"))
        dong.append({
            "icao": "VVHM", "ten": TEN["VVHM"], "danh_gia_duoc": False,
            "nguon": None, "cua_so_phut": None,
            "so_vi_tri": so_vt.get("VVHM", [0, 0])[0],
            "so_vi_tri_chiu_tai": so_vt.get("VVHM", [0, 0])[1],
            "ly_do_khong_danh_gia_duoc": dhm["ly_do"],
            "can_de_danh_gia_duoc": dhm["can_de_danh_gia_duoc"],
        })

    # ---- 04 san khong co kich ban ----
    for ic, ly_do in LY_DO_KHONG_CO_KICH_BAN.items():
        dong.append({
            "icao": ic, "ten": TEN.get(ic, ic), "danh_gia_duoc": False,
            "nguon": None, "cua_so_phut": None,
            "so_vi_tri": so_vt.get(ic, [0, 0])[0],
            "so_vi_tri_chiu_tai": so_vt.get(ic, [0, 0])[1],
            "ly_do_khong_danh_gia_duoc": ly_do,
            "can_de_danh_gia_duoc":
                "Du lieu phuong thuc bay (PTB) va lich bay thuc te de sinh "
                "kich ban." if ic != "VVCM" else
                "Kich ban cho mot ngay CO chuyen bay tai Ca Mau.",
        })

    dong.sort(key=lambda x: (not x["danh_gia_duoc"],
                             -(x.get("atwi_gop_dinh") or 0)))
    kq = {
        "ngay_lap": "2026-12-28",
        "tong_so_co_so": len(dong),
        "danh_gia_duoc": sum(1 for x in dong if x["danh_gia_duoc"]),
        "khong_danh_gia_duoc": sum(1 for x in dong if not x["danh_gia_duoc"]),
        "tong_so_vi_tri": len(vi_tri),
        "tong_so_vi_tri_chiu_tai": sum(1 for p in vi_tri if p["taskCodes"]),
        "mo_hinh": d21.get("mo_hinh"),
        "mo_hinh_trang_thai": d21.get("mo_hinh_trang_thai"),
        "duoc_duyet_cho_kpi": d21.get("duoc_duyet_cho_kpi"),
        "he_so": d21.get("he_so"),
        "nguong": d21.get("nguong"),
        "canh_bao_so_sanh": (
            "Ba nguon du lieu vao khac nhau (tep kich ban / vet bay mo phong / "
            "vet bay ADS-B that) va hai co cua so khac nhau (60 phut / 5 phut). "
            "Cua so cang ngan thi dinh cang cao. KHONG xep hang truc tiep giua "
            "cac nhom."),
        "co_so": dong,
    }
    RA.parent.mkdir(parents=True, exist_ok=True)
    RA.write_text(json.dumps(kq, ensure_ascii=False, indent=1) + "\n",
                  encoding="utf-8")
    ghi_bang_vao_bao_cao(dong)

    print(f"{kq['tong_so_co_so']} co so | danh gia duoc "
          f"{kq['danh_gia_duoc']} | khong "
          f"{kq['khong_danh_gia_duoc']} | {kq['tong_so_vi_tri']} vi tri "
          f"({kq['tong_so_vi_tri_chiu_tai']} chiu tai)\n")
    print(f"{'ICAO':6s} {'Co so':18s} {'dinh%':>8s} {'toan ky%':>9s} "
          f"{'VT':>3s} {'cua so':>7s}  nguon")
    for x in dong:
        if not x["danh_gia_duoc"]:
            print(f"{x['icao']:6s} {x['ten'][:18]:18s} {'--':>8s} {'--':>9s} "
                  f"{x['so_vi_tri']:3d} {'--':>7s}  KHONG DANH GIA DUOC")
            continue
        tk = x.get("atwi_gop_toan_ky")
        print(f"{x['icao']:6s} {x['ten'][:18]:18s} "
              f"{x.get('atwi_gop_dinh') or 0:8.2f} "
              f"{(f'{tk:9.2f}' if tk is not None else '       --')} "
              f"{x['so_vi_tri']:3d} {x['cua_so_phut']:5d}ph  {x['nguon'][:40]}")
    print(f"\n-> {RA}")


if __name__ == "__main__":
    main()
