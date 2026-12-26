"""Audit chat luong kich ban toan quoc — doi chieu `.scn` / `.plan.json` / vet bay.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/thang11_atwi/_audit_chat_luong.py" \
        --ten TOANQUOC-PEAK-20261129 [--ten TOANQUOC-TYPICAL-20261119]

Ghi `results/atwi_thang11/scenario_quality_audit.json`.

DOC LAP voi generator: script nay doc `.scn` bang bo phan tich RIENG (dem lenh
tu van ban) va doc vet bay tu ket qua chay that. No KHONG goi lai ham nao cua
`_gen_toan_quoc_thang11.py` — neu goi lai thi chi chung minh generator nhat
quan voi chinh no (nguyen tac 3 cua HUONG_DAN_TAO_KICH_BAN.md).


BAY KHI DO DAC DA TRANH (HUONG_DAN_TAO_KICH_BAN.md muc 4.4)
-----------------------------------------------------------
  * Toc do "phi ly" do tu DICH CHUYEN GIUA HAI MAU, khong lay toc do tuc thoi
    cua engine: tai buoc co lenh dich tau, quang duong bi quy ra toc do cua mot
    buoc 0,05 s -> doc duoc 1.021 kt du dich chuyen that chi 6,2 m/s.
  * "Dung yen vinh vien" LOAI tau da hoan tat nhiem vu (da ha canh / da roi
    FIR): tau ha canh xong nam yen la dung, khong phai loi. Day la "loi kinh
    dien" ghi o cuoi muc 4.4.
  * "Bi xoa som" so voi DIEM CUOI cua lo trinh, khong so voi `t_end`: tau den
    waypoint cuoi roi bi engine xoa la THIET KE, khong phai loi.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
GOC = FTS.parent
RA = GOC / "results" / "atwi_thang11"

NEO = "SENTINEL"
NGUONG_TOC_DO_KT = 600.0        # bay do luong muc 4.4
NGUONG_DUNG_YEN_S = 600.0
NGUONG_DUNG_YEN_NM = 0.1        # ~185 m trong suot 600 s


def cu_ly_nm(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 3440.065 * 2 * math.asin(math.sqrt(h))


def doc_scn(p: Path) -> dict:
    """Phan tich `.scn` DOC LAP — dem lenh tu van ban, khong dung generator."""
    cre, addwpt, lnav, vnav, spd = {}, Counter(), Counter(), Counter(), Counter()
    moc = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if len(line) < 10 or line.startswith("#") or ">" not in line:
            continue
        ts, cmd = line.split(">", 1)
        hh, mm, ss = ts.split(":")
        t = int(hh) * 3600 + int(mm) * 60 + float(ss)
        c = cmd.strip().split()
        if not c:
            continue
        if c[0] == "CRE":
            o = cmd.strip()[4:].split(",")
            if len(o) >= 7:
                cre[o[0].strip()] = {"loai": o[1].strip(), "lat": float(o[2]),
                                     "lon": float(o[3]), "hdg": float(o[4]),
                                     "alt_ft": float(o[5]), "cas_kt": float(o[6])}
                moc[o[0].strip()] = t
        elif c[0] == "ADDWPT" and len(c) >= 3:
            addwpt[c[1]] += 1
        elif c[0] == "LNAV" and len(c) >= 3:
            lnav[c[1]] += 1
        elif c[0] == "VNAV" and len(c) >= 3:
            vnav[c[1]] += 1
        elif c[0] == "SPD" and len(c) >= 2:
            spd[c[1]] += 1
    return {"cre": cre, "moc_tao_s": moc, "addwpt": addwpt,
            "lnav": lnav, "vnav": vnav, "spd": spd}


def addwpt_thieu_tham_so(p: Path) -> list[str]:
    """ADDWPT khong du CA do cao LAN toc do -> dinh bay VMO (muc 4.3)."""
    xau = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if ">ADDWPT " not in line:
            continue
        o = line.split(">", 1)[1].strip().split()
        # ADDWPT <acid> <lat,lon> <alt> <spd>
        if len(o) < 5:
            xau.append(line.strip())
    return xau


def audit_mot(ten: str, hau: str) -> dict:
    p_scn = HERE / f"{ten}.scn"
    p_plan = HERE / f"{ten}.plan.json"
    p_run = HERE / f"{ten}{hau}.run.json"
    p_tr = HERE / f"{ten}{hau}.track.json"

    scn = doc_scn(p_scn)
    plan = json.loads(p_plan.read_text(encoding="utf-8"))
    ke = {k["acid"]: k for k in plan["chuyen_bay"]}

    ra: dict = {
        "ten_kich_ban": ten,
        "hau_to_lan_chay": hau.lstrip(".") or None,
        "tep": {"scn": p_scn.name, "plan": p_plan.name,
                "run": p_run.name if p_run.exists() else None,
                "track": p_tr.name if p_tr.exists() else None},
        "scn": {
            "so_lenh_cre": len(scn["cre"]),
            "so_lenh_addwpt": sum(scn["addwpt"].values()),
            "so_lenh_lnav": sum(scn["lnav"].values()),
            "so_lenh_vnav": sum(scn["vnav"].values()),
            "so_lenh_spd": sum(scn["spd"].values()),
            "addwpt_thieu_tham_so": addwpt_thieu_tham_so(p_scn),
            "moc_tao_muon_nhat_s": max(scn["moc_tao_s"].values()),
            "so_chuyen_tao_sau_86400s": sum(1 for v in scn["moc_tao_s"].values()
                                            if v > 86400),
        },
        "doi_chieu_scn_vs_plan": {
            "so_chuyen_plan": len(ke),
            "so_cre_scn_tru_tau_neo": len(scn["cre"]) - (1 if NEO in scn["cre"] else 0),
            "khop": len(ke) == len(scn["cre"]) - (1 if NEO in scn["cre"] else 0),
            "acid_chi_co_trong_scn": sorted(set(scn["cre"]) - set(ke) - {NEO})[:20],
            "acid_chi_co_trong_plan": sorted(set(ke) - set(scn["cre"]))[:20],
            "ho_hieu_trung_da_doi_ten": len(plan["thong_ke"]["ho_hieu_trung_da_doi_ten"]),
        },
        "chat_luong_chuoi": {
            "sua_thu_tu_transition": plan["thong_ke"]["sua_chuoi_transition"],
            "chuoi_nghi_van": plan["thong_ke"]["chuoi_nghi_van"],
            "canh_bao_generator": plan["thong_ke"]["canh_bao"],
            "loai_thieu_bada": plan["thong_ke"]["loai_thieu_bada"],
        },
    }

    # --- kiem tinh nhat quan ma loai tau bay -------------------------------
    sai_loai = [a for a, v in scn["cre"].items()
                if a != NEO and v["loai"] != ke[a]["ma_cre"]]
    ra["scn"]["ma_loai_lech_plan"] = len(sai_loai)
    ra["scn"]["ma_loai_co_hau_to_gach_duoi"] = sorted(
        {v["loai"] for v in scn["cre"].values() if v["loai"].endswith("_")})

    # --- do cao pha leo don dieu (phep kiem re tien cua muc 4.3) -------------
    xau_leo = []
    for a, k in ke.items():
        al = [d["alt_ft"] for d in k["diem"] if d["huong"] == "len"]
        if any(al[i + 1] < al[i] for i in range(len(al) - 1)):
            xau_leo.append(a)
    ra["chat_luong_chuoi"]["do_cao_pha_leo_khong_don_dieu"] = {
        "so_chuyen": len(xau_leo), "vi_du": xau_leo[:10]}

    if not p_run.exists() or not p_tr.exists():
        ra["vet_bay"] = "CHUA CHAY — thieu .run.json hoac .track.json"
        return ra

    run = json.loads(p_run.read_text(encoding="utf-8"))
    vet = json.loads(p_tr.read_text(encoding="utf-8"))

    tao_duoc = set(vet)
    ra["engine"] = {
        "cdmethod": run["cdmethod_engine"],
        "performance_model": run["performance_model"],
        "simt_dat_duoc_s": run["simt_dat_duoc_s"],
        "wall_mo_phong_s": run["wall_mo_phong_s"],
        "ty_le_thoi_gian_thuc": run["ty_le_thoi_gian_thuc"],
        "ram_dinh_mb": run["ram_dinh_mb"],
        "dong_thoi_dinh": run["dong_thoi"]["dinh"],
        "dong_thoi_p95": run["dong_thoi"]["p95"],
        "dong_thoi_trung_vi": run["dong_thoi"]["trung_vi"],
        "ngoai_le": run["ngoai_le_traceback"],
        "bi_cat": run["bi_cat"],
    }
    ra["tao_tau_bay"] = {
        "so_chuyen_trong_scn": len(ke),
        "so_tau_engine_tao_duoc": len(tao_duoc),
        "thieu": len(set(ke) - tao_duoc),
        "acid_khong_xuat_hien": sorted(set(ke) - tao_duoc)[:30],
        "ty_le_pc": round(len(tao_duoc) / len(ke) * 100, 2),
    }

    # --- xoa som: so voi diem CUOI cua lo trinh, khong so voi t_end ---------
    som, du_som, toc_do_xau, dung_yen, gs_max = [], [], [], [], []
    hoan_tat = 0
    for a, ms in vet.items():
        k = ke.get(a)
        if not k:
            continue
        cuoi = ms[-1]
        dich = k["diem"][-1]
        d_cuoi = cu_ly_nm((cuoi[1], cuoi[2]), (dich["lat"], dich["lon"]))
        # Tau coi la HOAN TAT khi da toi trong 3 NM quanh diem cuoi cua lo trinh.
        xong = d_cuoi <= 3.0
        if xong:
            hoan_tat += 1
        elif cuoi[0] < run["simt_dat_duoc_s"] - 2 * run["dt_lay_mau_s"]:
            # Vet ket thuc TRUOC khi mo phong ket thuc ma chua toi dich -> bi xoa som.
            som.append({"acid": a, "t_cuoi_s": cuoi[0],
                        "cach_dich_nm": round(d_cuoi, 1),
                        "alt_cuoi_ft": cuoi[3], "ket_thuc_du_kien": k["ket_thuc_du_kien"]})

        # Toc do do tu DICH CHUYEN giua hai mau (bay muc 4.4), khong lay gs.
        vmax = 0.0
        for i in range(len(ms) - 1):
            dt = ms[i + 1][0] - ms[i][0]
            if dt <= 0:
                continue
            v = cu_ly_nm((ms[i][1], ms[i][2]), (ms[i + 1][1], ms[i + 1][2])) / (dt / 3600.0)
            vmax = max(vmax, v)
        gs_max.append(vmax)
        if vmax > NGUONG_TOC_DO_KT:
            toc_do_xau.append({"acid": a, "toc_do_dich_chuyen_kt": round(vmax, 1),
                               "loai": k["ma_cre"]})

        # Dung yen vinh vien — LOAI tau da hoan tat nhiem vu.
        if not xong and len(ms) >= 2:
            t_yen = None
            for i in range(len(ms) - 1, 0, -1):
                if cu_ly_nm((ms[i][1], ms[i][2]), (ms[i - 1][1], ms[i - 1][2])) > NGUONG_DUNG_YEN_NM:
                    break
                t_yen = ms[i][0] - ms[i - 1][0] + (t_yen or 0.0)
            if t_yen and t_yen >= NGUONG_DUNG_YEN_S:
                dung_yen.append({"acid": a, "dung_yen_s": round(t_yen, 1),
                                 "alt_ft": ms[-1][3], "gs_kt": ms[-1][4]})

    ra["ket_thuc"] = {
        "hoan_tat_lo_trinh_trong_3nm": hoan_tat,
        "bi_xoa_som": len(som),
        "bi_xoa_som_vi_du": sorted(som, key=lambda x: -x["cach_dich_nm"])[:20],
        "con_bay_khi_mo_phong_dung": len(run["con_lai_cuoi"]),
    }
    ra["toc_do"] = {
        "nguong_kt": NGUONG_TOC_DO_KT,
        "cach_do": "dich chuyen giua hai mau lien tiep (bay muc 4.4)",
        "so_tau_vuot_nguong": len(toc_do_xau),
        "vi_du": sorted(toc_do_xau, key=lambda x: -x["toc_do_dich_chuyen_kt"])[:20],
        "toc_do_dich_chuyen_lon_nhat_kt": round(max(gs_max), 1) if gs_max else None,
        "p99_kt": round(statistics.quantiles(gs_max, n=100)[98], 1) if len(gs_max) > 2 else None,
        "trung_vi_kt": round(statistics.median(gs_max), 1) if gs_max else None,
    }
    ra["dung_yen"] = {
        "nguong_s": NGUONG_DUNG_YEN_S, "nguong_nm": NGUONG_DUNG_YEN_NM,
        "da_loai_tau_hoan_tat_nhiem_vu": True,
        "so_tau": len(dung_yen),
        "vi_du": sorted(dung_yen, key=lambda x: -x["dung_yen_s"])[:20],
    }
    ra["vet_bay"] = {
        "so_tau": len(vet), "so_mau": sum(len(v) for v in vet.values()),
        "mb": round(p_tr.stat().st_size / 1048576.0, 1),
        "dt_lay_mau_s": run["dt_lay_mau_s"],
    }
    return ra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ten", action="append", required=True)
    ap.add_argument("--hau-to", default="")
    ap.add_argument("--ra", default=None)
    a = ap.parse_args()
    hau = f".{a.hau_to}" if a.hau_to else ""

    out = {
        "sinh_boi": "FTS Server/scenario/thang11_atwi/_audit_chat_luong.py",
        "doc_lap_voi_generator": True,
        "nguong": {"toc_do_kt": NGUONG_TOC_DO_KT,
                   "dung_yen_s": NGUONG_DUNG_YEN_S,
                   "dung_yen_nm": NGUONG_DUNG_YEN_NM,
                   "hoan_tat_lo_trinh_nm": 3.0},
        "kich_ban": [audit_mot(t, hau) for t in a.ten],
    }
    RA.mkdir(parents=True, exist_ok=True)
    fp = Path(a.ra) if a.ra else RA / "scenario_quality_audit.json"
    fp.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                  encoding="utf-8", newline="\n")
    print(f"Da ghi {fp}")
    for k in out["kich_ban"]:
        print(f"\n[{k['ten_kich_ban']}]")
        print(f"  scn: CRE {k['scn']['so_lenh_cre']:,} · ADDWPT {k['scn']['so_lenh_addwpt']:,}"
              f" · SPD {k['scn']['so_lenh_spd']} · ADDWPT thieu tham so "
              f"{len(k['scn']['addwpt_thieu_tham_so'])}")
        print(f"  ma loai lech plan: {k['scn']['ma_loai_lech_plan']} · "
              f"ma co hau to '_': {k['scn']['ma_loai_co_hau_to_gach_duoi']}")
        c = k["chat_luong_chuoi"]
        print(f"  chuoi: sua transition {c['sua_thu_tu_transition']} · nghi van "
              f"{c['chuoi_nghi_van']} · leo khong don dieu "
              f"{c['do_cao_pha_leo_khong_don_dieu']['so_chuyen']}")
        if isinstance(k.get("vet_bay"), str):
            print(f"  {k['vet_bay']}")
            continue
        t = k["tao_tau_bay"]
        print(f"  tao tau: {t['so_tau_engine_tao_duoc']:,}/{t['so_chuyen_trong_scn']:,}"
              f" ({t['ty_le_pc']}%) · thieu {t['thieu']}")
        print(f"  ket thuc: hoan tat {k['ket_thuc']['hoan_tat_lo_trinh_trong_3nm']:,}"
              f" · xoa som {k['ket_thuc']['bi_xoa_som']:,}")
        print(f"  toc do > {NGUONG_TOC_DO_KT:g} kt: {k['toc_do']['so_tau_vuot_nguong']}"
              f" tau (max {k['toc_do']['toc_do_dich_chuyen_lon_nhat_kt']} kt,"
              f" p99 {k['toc_do']['p99_kt']})")
        print(f"  dung yen: {k['dung_yen']['so_tau']} tau")
        e = k["engine"]
        print(f"  engine: {e['ty_le_thoi_gian_thuc']}x · dinh dong thoi "
              f"{e['dong_thoi_dinh']} · RAM {e['ram_dinh_mb']} MB"
              f" · ngoai le {'CO' if e['ngoai_le'] else 'khong'}")


if __name__ == "__main__":
    main()
