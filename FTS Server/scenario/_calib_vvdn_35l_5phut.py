"""Hieu chuan moc thoi gian cho VVDN-35L-ONLY-60MIN-5PHUT.

Generator can biet TRUOC, cho TUNG chuyen bay (loai tau va STAR khac nhau):
  0. Tau den (tru tau dau tien, xuat hien tai CADAS): diem tren STAR cach CADAS
     dung mot gian cach thoi gian bay. Vong dau tau xuat hien tai IAF va bay ca
     STAR de ghi HO SO bay that (cu ly doc STAR, thoi gian, cao do, CAS, GS);
     diem xuat hien lay tu ho so do, roi dich doc STAR moi vong cho thoi gian
     xuat hien -> CADAS dung bang gian cach.
  1. Tau den: xuat hien -> CADAS (de CADAS dung gian cach), CADAS -> cham banh,
     va thoi diem + vi tri XONG XA DA (<= 12 kt) de chuoi MOVE bat dau dung cho
     tau dang dung (Guide muc 4.2).
  2. Tau di: chay da -> qua het dau CHC 35L (dieu kien cho tau den sau qua
     nguong va cho tau di sau len duong CHC).
Ca bon dai luong chi do duoc bang mo phong that. Lam: sinh ban HIEUCHUAN (tau
den khong co MOVE) -> chay -> do -> ghi .calib.json -> sinh lai, lap den khi on
dinh.

Chay:  .venv\\Scripts\\python.exe _calib_vvdn_35l_5phut.py [--rules=...]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _star_vvdn as S  # noqa: E402


def _doi_so(ten: str, mac_dinh: str) -> str:
    for a in sys.argv[1:]:
        if a.startswith(f"--{ten}="):
            return a.split("=", 1)[1]
    return mac_dinh


HERE = Path(__file__).parent
TEP_QUY_TAC = _doi_so("rules", "vvdn_35l_60min_5phut_rules.json")
RULES = json.loads((HERE / TEP_QUY_TAC).read_text(encoding="utf-8"))
TEN = RULES["ten_kich_ban"]
CALIB = HERE / f"{TEN}.calib.json"
PLAN = HERE / f"{TEN}.plan.json"
NGUONG = (RULES["duong_CHC"]["nguong_35L"]["lat"], RULES["duong_CHC"]["nguong_35L"]["lon"])
_c = [p for p in RULES["tau_den"]["STAR"]["PAPRA 2K"]["diem"] if p["ten"] == "CADAS"][0]
CADAS = (_c["lat"], _c["lon"])
GIAN_ARR = float(RULES["tau_den"]["gian_cach_tai_CADAS_s"])
NGUONG_HOI_TU_S = 2.0
SO_VONG = 8
LAT0 = 16.04


def hav_m(a, b) -> float:
    R = 6_371_000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _xy(la, lo):
    return ((lo - NGUONG[1]) * math.cos(math.radians(LAT0)) * 111_320.0, (la - NGUONG[0]) * 110_574.0)


_rwy = json.loads((HERE / "../data/aerodrome_layout/datasets/vietnam_kml_layout/normalized/airports/VVDN/"
                   "runway_centerlines.geojson").read_text(encoding="utf-8"))
_pts = [[(c[1], c[0]) for c in f["geometry"]["coordinates"]] for f in _rwy["features"]
        if f["properties"].get("name") == "17R/35L"][0]
_A, _B = (_pts[0], _pts[-1]) if _pts[0][0] < _pts[-1][0] else (_pts[-1], _pts[0])
_ax, _ay = _xy(*_A)
_bx, _by = _xy(*_B)
L35 = math.hypot(_bx - _ax, _by - _ay)
UX, UY = (_bx - _ax) / L35, (_by - _ay) / L35


def doc_tim(la, lo) -> float:
    x, y = _xy(la, lo)
    return (x - _ax) * UX + (y - _ay) * UY


def sinh(hieu_chuan: bool = False) -> None:
    cmd = [sys.executable, str(HERE / "_gen_vvdn_35l_5phut.py"), f"--rules={TEP_QUY_TAC}"]
    if hieu_chuan:
        cmd.append("--hieu-chuan")
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"Sinh kich ban that bai:\n{r.stdout}\n{r.stderr}")
    print(r.stdout.splitlines()[0])


def do_mo_phong(plan: dict) -> dict:
    os.chdir(HERE.parent)
    sys.path.insert(0, str(HERE.parent))
    import bluesky as bs
    if getattr(bs, "traf", None) is None:
        bs.init(mode="sim", detached=True)
    else:
        bs.stack.stack("RESET")
        for _ in range(5):
            bs.sim.step()
    bs.stack.stack(f"IC {TEN}_HIEUCHUAN")
    bs.sim.op()

    den = {a["id"] for a in plan["arr"]}
    roll = {d["id"]: d["t_chay_da"] for d in plan["dep"]}
    t_end = max(max(roll.values()) + 180.0, max(a["t_cham_banh"] for a in plan["arr"]) + 300.0)
    cadas: dict[str, tuple[float, float]] = {}      # acid -> (t, khoang cach nho nhat)
    vet: dict[str, list] = {}                       # acid -> [(t, lat, lon, alt_ft, cas_kt, gs_kt)] truoc cham banh
    td: dict[str, float] = {}
    xx: dict[str, tuple[float, float, float]] = {}
    het_chc: dict[str, float] = {}
    next_log = 0.0
    while bs.sim.simt < t_end:
        bs.sim.step()
        if bs.sim.simt < next_log:
            continue
        next_log += 1.0
        t = float(bs.sim.simt)
        for i, acid in enumerate(bs.traf.id):
            la, lo = float(bs.traf.lat[i]), float(bs.traf.lon[i])
            alt_ft = float(bs.traf.alt[i]) / 0.3048
            if acid in den:
                d = hav_m((la, lo), CADAS)
                if acid not in cadas or d < cadas[acid][1]:
                    cadas[acid] = (t, d)
                if acid not in td and alt_ft < 50 and hav_m((la, lo), NGUONG) < 3000:
                    td[acid] = t
                gs_kt = float(bs.traf.gs[i]) / 0.514444
                if acid not in td:
                    vet.setdefault(acid, []).append((t, la, lo, alt_ft, float(bs.traf.cas[i]) / 0.514444, gs_kt))
                if acid in td and acid not in xx and gs_kt <= 12.0:
                    xx[acid] = (t, la, lo)
            elif acid in roll and acid not in het_chc and t >= roll[acid]:
                if doc_tim(la, lo) >= L35:
                    het_chc[acid] = t
    return {"cadas": cadas, "td": td, "xx": xx, "het_chc": het_chc, "vet": vet}


def doan_STAR(star: str) -> list[dict]:
    return S.doan_toi_CADAS(RULES["tau_den"]["STAR"][star]["diem"])


def ho_so_STAR(star: str, vet: list, t0: float, t_cadas: float) -> list[list[float]]:
    """Ho so bay that tren doan IAF -> CADAS: [[s_m, t_tu_luc_xuat_hien, alt_ft, cas_kt, gs_kt], ...].

    s = cu ly doc duong gay khuc STAR (chieu vi tri tau len duong gay khuc). Lay
    mau 2 s, chi giu mau co s tang chat (vong fly-by co the lui s vai met).
    """
    doan = S.doan_toi_CADAS(RULES["tau_den"]["STAR"][star]["diem"])
    hs, t_ke = [], -1e9
    for t, la, lo, alt, cas, gs in vet:
        if t > t_cadas + 0.5:
            break
        if t - t_ke < 2.0 and t < t_cadas:
            continue
        s, _lech = S.chieu_len(doan, la, lo)
        if hs and s <= hs[-1][0]:
            continue
        hs.append([round(s, 1), round(t - t0, 1), round(alt), round(cas, 1), round(gs, 1)])
        t_ke = t
    return hs


def main() -> None:
    calib = json.loads(CALIB.read_text(encoding="utf-8")) if CALIB.exists() else {}
    for vong in range(1, SO_VONG + 1):
        CALIB.write_text(json.dumps(calib, ensure_ascii=False, indent=1), encoding="utf-8")
        sinh(hieu_chuan=True)
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        do = do_mo_phong(plan)
        cu_den, cu_di = calib.get("tau_den", {}), calib.get("tau_di", {})
        moi_den, moi_di, lech, thieu = {}, {}, 0.0, []
        print(f"\n--- Vong {vong} ---")
        for a in plan["arr"]:
            c, tb, x = do["cadas"].get(a["id"]), do["td"].get(a["id"]), do["xx"].get(a["id"])
            if not (c and tb and x):
                thieu.append(a["id"])
                continue
            o = cu_den.get(a["id"], {})
            kieu = a["xuat_hien"]["kieu"]
            T = round(c[0] - a["t_xuat_hien"], 1)          # xuat hien -> qua CADAS
            e = {k: v for k, v in o.items() if k in ("ho_so_STAR", "IAF_den_CADAS_s", "_xuat_hien_kep_truoc")}
            e.update({"CADAS_den_cham_banh_s": round(tb - c[0], 1),
                      "xong_xa_da": {"tre_s": round(x[0] - tb, 1), "lat": round(x[1], 6), "lon": round(x[2], 6)},
                      "_qua_CADAS_cach_m": round(c[1])})
            sai_dich = 0.0
            if kieu == "IAF":
                # Vong dau: tau bay ca STAR -> ghi ho so, dat diem xuat hien ban dau
                # tai noi tau co mat GIAN_ARR giay truoc khi qua CADAS.
                e["IAF_den_CADAS_s"] = T
                e["ho_so_STAR"] = ho_so_STAR(a["star"], do["vet"][a["id"]], a["t_xuat_hien"], c[0])
                s_moi, kep = S.kep_truoc_diem(doan_STAR(a["star"]),
                                              S.s_tai_thoi_diem(e["ho_so_STAR"], T - GIAN_ARR))
                e["xuat_hien_s_m"] = round(s_moi, 1)
                e["_xuat_hien_kep_truoc"] = kep
                e["xuat_hien_den_CADAS_s"] = GIAN_ARR
                sai_dich = 1e9
            elif kieu == "STAR":
                # Dich diem xuat hien doc STAR cho thoi gian bay toi CADAS dung GIAN_ARR.
                s0 = a["xuat_hien"]["s_m"]
                gs_ms = S.noi_suy(e["ho_so_STAR"], s0, 4) * 0.514444
                sai_dich = T - GIAN_ARR
                s_moi, kep = S.kep_truoc_diem(doan_STAR(a["star"]), s0 + sai_dich * gs_ms)
                e["xuat_hien_s_m"] = round(s_moi, 1)
                e["_xuat_hien_kep_truoc"] = kep
                e["xuat_hien_den_CADAS_s"] = T
                if kep and abs(s_moi - s0) < 1.0:
                    # Diem da nam o mep vung cam: khong dich duoc nua, gio xuat hien
                    # bu phan du -> hoi tu khi T on dinh giua hai vong.
                    sai_dich = T - o.get("xuat_hien_den_CADAS_s", 1e9)
            else:                                          # CADAS: tau dau tien
                e["xuat_hien_den_CADAS_s"] = T
            dl = max(abs(T - o.get("xuat_hien_den_CADAS_s", o.get("IAF_den_CADAS_s", -1e9))),
                     abs(e["CADAS_den_cham_banh_s"] - o.get("CADAS_den_cham_banh_s", -1e9)),
                     abs(e["xong_xa_da"]["tre_s"] - o.get("xong_xa_da", {}).get("tre_s", -1e9)),
                     abs(sai_dich))
            lech = max(lech, dl)
            moi_den[a["id"]] = e
            print(f"  {a['id']:8s} {a['loai']} {a['star']}: xuat hien ({kieu:5s}) -> CADAS {T:7.1f}s "
                  f"(qua CADAS cach {c[1]:5.0f} m, lech lich {c[0] - a['t_cadas']:+6.1f}s) | CADAS->cham banh "
                  f"{e['CADAS_den_cham_banh_s']:6.1f}s | xong xa da +{e['xong_xa_da']['tre_s']:.1f}s"
                  + (f" | sai {sai_dich:+.1f}s -> s={e['xuat_hien_s_m']:.0f} m" if kieu == "STAR" else ""))
        for d in plan["dep"]:
            h = do["het_chc"].get(d["id"])
            if h is None:
                thieu.append(d["id"])
                continue
            e = {"chay_da_den_het_CHC_s": round(h - d["t_chay_da"], 1)}
            o = cu_di.get(d["id"], {})
            lech = max(lech, abs(e["chay_da_den_het_CHC_s"] - o.get("chay_da_den_het_CHC_s", -1e9)))
            moi_di[d["id"]] = e
            print(f"  {d['id']:8s} {d['loai']} {d['sid']}: chay da -> qua het 35L {e['chay_da_den_het_CHC_s']:.1f}s")
        calib = {"tau_den": {**cu_den, **moi_den}, "tau_di": {**cu_di, **moi_di},
                 "_do_ngay": "tu dong -- do tren ban HIEUCHUAN (tau den khong co lenh MOVE)"}
        print(f"  => lech lon nhat so voi vong truoc {lech:.1f}s; thieu so do: {thieu or 'khong'}")
        if lech <= NGUONG_HOI_TU_S and not thieu:
            CALIB.write_text(json.dumps(calib, ensure_ascii=False, indent=1), encoding="utf-8")
            sinh()
            xoa_ban_hieu_chuan()
            print(f"\nDa hoi tu sau {vong} vong. Bang hieu chuan: {CALIB.name}")
            return
    CALIB.write_text(json.dumps(calib, ensure_ascii=False, indent=1), encoding="utf-8")
    sinh()
    xoa_ban_hieu_chuan()
    print(f"\nHet {SO_VONG} vong chua hoi tu duoi {NGUONG_HOI_TU_S}s -- xem so lieu tung vong.")


def xoa_ban_hieu_chuan() -> None:
    """Xoa ban _HIEUCHUAN.scn sau khi do xong.

    Ban nay nam trong thu muc scenario nen hien trong danh sach kich ban cua
    WebATM; tau den trong do KHONG co lenh lan ve ben (dung lai o diem cho
    truoc 35R). Nguoi dung da mo nham no tren web ngay 2026-12-05 va tuong kich
    ban chinh bi loi -- vi vay khong de no lai.
    """
    tep = HERE / f"{TEN}_HIEUCHUAN.scn"
    if tep.exists():
        tep.unlink()
        print(f"Da xoa {tep.name} (ban hieu chuan, khong dung de chay tren web)")


if __name__ == "__main__":
    main()
