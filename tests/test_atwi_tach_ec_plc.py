"""Khoa: EC va PLC cua CUNG mot vi tri truc khong duoc mang chung ma tac vu.

VI SAO (28/12/2026): EC va PLC la HAI NGUOI khac nhau ngoi cung mot vi tri —
mot nguoi dieu hanh bay (noi voi tau bay, cap huan lenh), mot nguoi lam cong
tac hiep dong voi cac don vi lien quan. Ho lam viec KHAC NHAU.

Khi ca hai mang Y HET bo ma, moi tau bay bi tinh hai lan o tang vi tri truc.
Do duoc o phan khu tiep can Cat Bi, ngay 01/11/2026:

    TRUOC   EC 7,38 % (dinh 69,25)   PLC 7,38 % (dinh 69,25)   -> cong 14,76
    SAU     EC 3,12 % (dinh 39,93)   PLC 2,19 % (dinh 22,97)   -> cong  5,31

Loi nay nam im o 15 co so: Cat Bi va 14 san bay le (VVBM VVCA VVCS VVCT VVDB
VVDH VVDL VVPB VVPC VVPK VVRG VVTH VVTX VVVH), moi noi trung du 14 ma.

PHAM VI CUA TEST — doc ky truoc khi mo rong:
Chi so sanh EC voi PLC cua CUNG mot vi tri (`<x>-ec` voi `<x>-plc`). KHONG so
sanh hai phan khu khac nhau: `pos-vvhn-pk1-ec` va `pos-vvhn-pk2-ec` trung 7 ma
la DUNG — hai kiem soat vien khac nhau lam cung loai viec tren hai vung troi
khac nhau. Ban quet dau tien gom nhom sai nen bao 15 co so thanh hon 70 cap,
phan lon la bao dong gia.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
CAU_HINH = GOC / "FTS Server" / "data" / "atwi_positions.json"

#: Duoi cua vi tri dieu hanh -> duoi cua vi tri hiep dong tuong ung.
CAP_DUOI = {"-ec": ("-plc",), "-exec": ("-coord",)}


def _vi_tri() -> list[dict]:
    j = json.loads(CAU_HINH.read_text(encoding="utf-8"))
    if isinstance(j, list):
        return j
    ds = j.get("positions")
    if ds is None:
        ds = next(v for v in j.values() if isinstance(v, list))
    return ds


def _cac_cap() -> list[tuple[dict, dict]]:
    """Cac cap (dieu hanh, hiep dong) cua CUNG mot vi tri truc."""
    m = {p["id"]: p for p in _vi_tri()}
    ra = []
    for p in m.values():
        for dh, ds_hd in CAP_DUOI.items():
            if not p["id"].endswith(dh):
                continue
            for hd in ds_hd:
                q = m.get(p["id"][: -len(dh)] + hd)
                if q is not None:
                    ra.append((p, q))
    return ra


def test_co_du_cap_de_kiem():
    """Chan bao dong gia: neu quy uoc dat ten doi, test duoi se xanh gia."""
    cap = _cac_cap()
    assert len(cap) >= 15, (
        f"Chi ghep duoc {len(cap)} cap EC/PLC — truoc day co 40+. Quy uoc dat "
        f"ten vi tri co the da doi; sua `CAP_DUOI` truoc khi tin test nay."
    )


def test_ec_va_plc_cung_vi_tri_khong_trung_ma():
    """Khong mot ma tac vu nao duoc nam o ca hai nguoi cua cung mot vi tri."""
    loi = []
    for dh, hd in _cac_cap():
        chung = set(dh.get("taskCodes") or []) & set(hd.get("taskCodes") or [])
        if chung:
            loi.append(f"{dh['id']} x {hd['id']}: {len(chung)} ma chung "
                       f"({', '.join(sorted(chung))})")
    assert not loi, (
        "Tai cong viec bi dem hai lan o tang vi tri truc:\n  "
        + "\n  ".join(loi)
    )


def test_ca_hai_nguoi_deu_co_viec():
    """Tach xong khong duoc de mot nguoi tay trang.

    Tach nham thanh EC giu het va PLC rong thi test tren van xanh — nhung luc
    do PLC se hien 0 % trong bang vi tri truc, vo nghia het.
    """
    trong = [f"{dh['id']} x {hd['id']}" for dh, hd in _cac_cap()
             if not (dh.get("taskCodes") and hd.get("taskCodes"))]
    # `pos-vvpq-twr-gcu-coord` co so ma = 0 tu truoc va khong ghep cap nao;
    # neu danh sach duoi day dai ra thi la do phep tach moi lam hong.
    assert not trong, "Mot phia khong con ma tac vu nao: " + ", ".join(trong)


@pytest.mark.parametrize("ma", ["RUNWAY_SEQUENCE", "RUNWAY_VISUAL_SCAN"])
def test_vi_tri_tiep_can_khong_mang_ma_cua_dai_san_bay(ma: str):
    """Phan khu tiep can khong sap xep va khong nhin duong CHC.

    Day KHONG phai chuyen hinh thuc: `atwi_analyzer.py` dong 381-385 tu BOM
    mot luong viec sap xep duong CHC bang `max(1; so_tau_bay x 0,2)` khi co it
    nhat mot vi tri cua co so mang `RUNWAY_SEQUENCE` ma luu luong lai khong
    sinh ra su kien nao. Cong nay dung de chan cho phan khu ACC, nhung phan
    khu tiep can Cat Bi tung lot qua va an them 2,07 % tai khong co that.
    """
    xau = [p["id"] for p in _vi_tri()
           if "-app" in p["id"] and ma in (p.get("taskCodes") or [])]
    assert not xau, (
        f"Vi tri tiep can mang `{ma}` (viec cua dai san bay): {', '.join(xau)}"
    )
