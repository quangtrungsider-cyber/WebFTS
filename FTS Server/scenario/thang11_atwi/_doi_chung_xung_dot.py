"""PHEP DOI CHUNG BAT BUOC: CPA tu vet bay vs xung dot do ENGINE bao.

    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe \
        "FTS Server/scenario/thang11_atwi/_doi_chung_xung_dot.py" \
        --ten TOANQUOC-PEAK-20261129

VI SAO PHAI CO PHEP NAY
-----------------------
Bo tinh ATWI (`FTS Server/tools/tinh_atwi_moi_co_so.py`) KHONG dung phat hien
xung dot cua engine: no tu tinh CPA tu vet bay bang `WebATM.training.conflict.
detect`. Neu dung, thi chay `CDMETHOD OFF` khong mat gi ma cat duoc phan dat
nhat (`docs/ENGINE_CAPACITY_PROBE.md` muc 4.2: 3.200 tau bay chay 14,6x thoi
gian thuc khi tat, so voi 0,383x khi bat).

Nhung do la mot GIA THIET. Phep nay kiem no bang so lieu: chay `detect` tren
dung vet bay cua lan chay co bat `STATEBASED`, roi so TAP CAP tau bay voi tap
cap ma engine bao trong chinh lan chay do.

KHAC BIET DA BIET TRUOC, phai tinh den khi doc ket qua
------------------------------------------------------
  * Engine chay `detect` moi `asas_dt` = 1,0 s tren trang thai LIEN TUC; vet
    bay chi co mau moi `dt_log` (10 s). Ta chi nhin duoc 1/10 so moc -> cap nao
    chi xung dot DUOI 10 s co the lot luoi. Vi vay so sanh TAP CAP, khong so
    sanh so luot theo tung buoc.
  * Engine dung RPZ/HPZ/DTLOOK cua `settings.cfg`; script lay DUNG ba tri so do
    tu engine (khong go tay) de hai ben cung mot chuan.
  * `detect` ngoai suy THANG tu (lat, lon, alt, gs, hdg, vs) cua mau; engine
    dung vector trang thai that. Cap dang re se lech.

Nguong doc ket qua: quan tam `recall` = |giao| / |engine| — ta co bat duoc cac
cap engine bao hay khong. `precision` thap hon khong phai loi: ta lay mau thua
hon nen co the bao them cap engine bo qua giua hai moc.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FTS = HERE.parent.parent
GOC = FTS.parent
sys.path.insert(0, str(FTS))
sys.path.insert(0, str(GOC))


def chuan_cua_engine():
    """Lay RPZ/HPZ/DTLOOK DANG dung trong engine — khong go tay."""
    import bluesky as bs
    bs.init(mode="sim", detached=True)
    rpz = float(bs.settings.asas_pzr)
    hpz = float(bs.settings.asas_pzh)
    look = float(bs.settings.asas_dtlookahead)
    dt = float(getattr(bs.settings, "asas_dt", 1.0))
    return rpz, hpz, look, dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ten", required=True)
    ap.add_argument("--hau-to", default="")
    ap.add_argument("--vs-fpm-mac-dinh", type=float, default=0.0,
                    help="vet bay khong luu toc do doc; suy tu hai mau lien tiep")
    a = ap.parse_args()
    hau = f".{a.hau_to}" if a.hau_to else ""

    p_run = HERE / f"{a.ten}{hau}.run.json"
    p_tr = HERE / f"{a.ten}{hau}.track.json"
    for p in (p_run, p_tr):
        if not p.exists():
            raise SystemExit(f"KHONG CO {p}")

    run = json.loads(p_run.read_text(encoding="utf-8"))
    if run.get("cdmethod_engine", "").upper() in ("OFF", "CONFLICTDETECTIONOFF"):
        raise SystemExit("Lan chay nay KHONG bat phat hien xung dot -> khong doi chung duoc.")
    cap_engine = set(run["xung_dot_engine"]["cap"])
    print(f"Engine bao : {len(cap_engine):,} cap rieng biet "
          f"(dinh dong thoi {run['xung_dot_engine']['cap_dinh_dong_thoi']})")

    rpz, hpz, look, asas_dt = chuan_cua_engine()
    print(f"Chuan engine: RPZ {rpz} NM · HPZ {hpz} ft · DTLOOK {look} s · asas_dt {asas_dt} s")
    print(f"Vet bay     : lay mau moi {run['dt_lay_mau_s']} s  "
          f"-> ta chi nhin duoc 1/{run['dt_lay_mau_s'] / asas_dt:.0f} so moc engine xet")

    import dataclasses

    from WebATM.training import separation as _sep
    from WebATM.training.conflict import ConflictTrack, detect

    # Lay chuan cua du an roi GHI DE bang dung tri so engine dang chay, de hai
    # ben chac chan cung mot thuoc do (hai nguon le ra trung nhau vi cung doc
    # `settings.cfg`, nhung ghi de thi khong phai tin vao dieu do).
    chuan = dataclasses.replace(_sep.load_separation_standard(),
                                rpz_nm=rpz, hpz_ft=hpz, lookahead_s=look,
                                source="engine dang chay (bs.settings)")

    vet = json.loads(p_tr.read_text(encoding="utf-8"))
    print(f"Vet bay     : {len(vet):,} tau · "
          f"{sum(len(v) for v in vet.values()):,} mau")

    # --- gom mau theo moc thoi gian, suy toc do doc tu hai mau lien tiep ----
    theo_t: dict[float, list] = {}
    for acid, ms in vet.items():
        for i, m in enumerate(ms):
            t, lat, lon, alt, gs, hdg = m[:6]
            if i + 1 < len(ms) and ms[i + 1][0] > t:
                vs = (ms[i + 1][3] - alt) / ((ms[i + 1][0] - t) / 60.0)
            elif i > 0 and t > ms[i - 1][0]:
                vs = (alt - ms[i - 1][3]) / ((t - ms[i - 1][0]) / 60.0)
            else:
                vs = a.vs_fpm_mac_dinh
            theo_t.setdefault(t, []).append(
                ConflictTrack(callsign=acid, lat=lat, lon=lon, altitude_ft=alt,
                              speed_kt=gs, track_deg=hdg, vertical_speed_fpm=vs))

    cap_ta: dict[str, int] = {}
    vi_pham: set[str] = set()
    n_moc = 0
    for t in sorted(theo_t):
        ds = theo_t[t]
        n_moc += 1
        if len(ds) < 2:
            continue
        for p in detect(ds, chuan):
            k = "|".join(sorted((p.first, p.second)))
            cap_ta[k] = cap_ta.get(k, 0) + 1
            if p.is_violation:
                vi_pham.add(k)
        if n_moc % 2000 == 0:
            print(f"  ... {n_moc:,}/{len(theo_t):,} moc · {len(cap_ta):,} cap",
                  flush=True)

    S = set(cap_ta)
    giao = S & cap_engine
    kq = {
        "ten": a.ten + hau,
        "chuan": {"rpz_nm": rpz, "hpz_ft": hpz, "lookahead_s": look,
                  "asas_dt_s": asas_dt, "nguon": "engine settings.cfg"},
        "dt_lay_mau_s": run["dt_lay_mau_s"],
        "so_moc_xet": n_moc,
        "cap_engine": len(cap_engine),
        "cap_cpa_cua_ta": len(S),
        "giao": len(giao),
        "chi_engine_co": len(cap_engine - S),
        "chi_ta_co": len(S - cap_engine),
        "recall_pc": round(len(giao) / len(cap_engine) * 100, 2) if cap_engine else None,
        "precision_pc": round(len(giao) / len(S) * 100, 2) if S else None,
        "jaccard_pc": round(len(giao) / len(S | cap_engine) * 100, 2) if (S | cap_engine) else None,
        "cap_vi_pham_that": len(vi_pham),
        "vi_du_chi_engine_co": sorted(cap_engine - S)[:20],
        "vi_du_chi_ta_co": sorted(S - cap_engine)[:20],
    }
    (HERE / f"{a.ten}{hau}.doichung_xungdot.json").write_text(
        json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    print(f"\nKET QUA DOI CHUNG")
    print(f"  engine bao         {kq['cap_engine']:,} cap")
    print(f"  CPA cua ta bao     {kq['cap_cpa_cua_ta']:,} cap")
    print(f"  giao               {kq['giao']:,} cap")
    print(f"  recall             {kq['recall_pc']}%   (|giao| / |engine|)")
    print(f"  precision          {kq['precision_pc']}%   (|giao| / |ta|)")
    print(f"  Jaccard            {kq['jaccard_pc']}%")
    print(f"  cap vi pham THAT   {kq['cap_vi_pham_that']:,}")


if __name__ == "__main__":
    main()
