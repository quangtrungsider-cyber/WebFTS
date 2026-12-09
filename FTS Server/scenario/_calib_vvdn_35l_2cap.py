"""Hieu chuan moc thoi gian cho VVDN-35L-ONLY-2CAP.

Van de: generator phai biet TRUOC hai dai luong de lap lich, ma ca hai chi do
duoc bang mo phong chay that:

  1. Thoi gian bay CADAS -> cham banh 35L. Guide muc 4.3: uoc luong sai trung
     binh 52 s, lon nhat 85 s. Sai o day lam tau di len duong CHC sai luc.
  2. Thoi gian xa da tu cham banh den khi DUOI tau vuot moc thoat ly G4/G6.
     Sai o day lam chuoi MOVE lan vao ben khoi dong KHI TAU CHUA TOI noi --
     lenh MOVE dau tien keo tau di (da do 11.669 m trong 1 giay).

Cach lam: sinh kich ban -> chay mo phong -> do -> ghi .calib.json -> sinh lai.
Lap den khi hai dai luong on dinh.

Chay:  .venv\\Scripts\\python.exe "FTS Server/scenario/_calib_vvdn_35l_2cap.py"
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def _doi_so(ten: str, mac_dinh: str) -> str:
    """Doc doi so dang --ten=gia-tri tu dong lenh."""
    for a in sys.argv[1:]:
        if a.startswith(f"--{ten}="):
            return a.split("=", 1)[1]
    return mac_dinh


HERE = Path(__file__).parent
TEP_QUY_TAC = _doi_so("rules", "vvdn_35l_2cap_rules.json")
RULES = json.loads((HERE / TEP_QUY_TAC).read_text(encoding="utf-8"))
TEN = RULES.get("ten_kich_ban", "VVDN-35L-ONLY-2CAP")
CALIB = HERE / f"{TEN}.calib.json"
PLAN = HERE / f"{TEN}.plan.json"

NGUONG_35L = (RULES["duong_CHC"]["nguong_35L"]["lat"], RULES["duong_CHC"]["nguong_35L"]["lon"])
THAN_M = RULES["tau_bay"]["chieu_dai_than_m"]
_MOC = RULES["dieu_kien_chuyen_pha"]["B_tau_di_duoc_phep_chay_da"]["moc_thoat_ly"]
MOC = {k: (v["lat"], v["lon"]) for k, v in _MOC.items()}

NGUONG_HOI_TU_S = 3.0
SO_VONG = 8


def hav_m(a, b) -> float:
    R = 6_371_000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def sinh(hieu_chuan: bool = False) -> None:
    # PHAI truyen tiep --rules, neu khong generator sinh kich ban MAC DINH
    # (2 cap) trong khi hieu chuan dang do kich ban khac.
    cmd = [sys.executable, str(HERE / "_gen_vvdn_35l_2cap.py"), f"--rules={TEP_QUY_TAC}"]
    if hieu_chuan:
        cmd.append("--hieu-chuan")
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"Sinh kich ban that bai:\n{r.stdout}\n{r.stderr}")


def do_mo_phong(t_end: float, loi_cua: dict[str, str]) -> dict:
    """Chay headless, do moc cham banh va moc DUOI vuot diem thoat ly.

    `loi_cua` cho biet tung tau thoat ly qua loi nao. BAT BUOC phai co: neu do
    bang "moc nao cung duoc" thi tau thoat G6 se khop nham moc G4 va cho ra
    cung mot con so cho ca hai loi -- da mac loi nay o lan do dau.
    """
    os.chdir(HERE.parent)
    sys.path.insert(0, str(HERE.parent))
    import bluesky as bs
    if getattr(bs, "traf", None) is None:
        bs.init(mode="sim", detached=True)
    else:
        bs.stack.stack("RESET")
        for _ in range(5):
            bs.sim.step()
    # DUNG BAN HIEU CHUAN (khong co lenh MOVE cho tau den). Do tren ban day du
    # thi phep do ghi lai chinh hau qua cua viec MOVE keo tau -- vong lap tu
    # cung co, da lam MOVE khoi dong khi tau con cach dich 1.400 m.
    bs.stack.stack(f"IC {TEN}_HIEUCHUAN")
    bs.sim.op()

    td: dict[str, float] = {}       # cham banh
    vacate: dict[str, float] = {}   # duoi vuot moc thoat ly (dieu kien nghiep vu)
    xong_xa_da: dict[str, tuple[float, float, float]] = {}   # (t, lat, lon) khi <= 12 kt
    truoc: dict[str, tuple[float, float]] = {}
    next_log = 0.0
    while bs.sim.simt < t_end:
        bs.sim.step()
        if bs.sim.simt < next_log:
            continue
        next_log += 1.0
        for i, acid in enumerate(bs.traf.id):
            if not acid.startswith("VN1"):
                continue
            la, lo = float(bs.traf.lat[i]), float(bs.traf.lon[i])
            alt_ft = float(bs.traf.alt[i]) / 0.3048
            if acid not in td and alt_ft < 50 and hav_m((la, lo), NGUONG_35L) < 3000:
                td[acid] = float(bs.sim.simt)
            # DUOI tau vuot moc THUOC LOI CUA CHINH NO: mui da qua moc, va da di
            # them it nhat mot than tau ke tu khi qua.
            if acid in td and acid not in vacate and acid in loi_cua:
                p = MOC[loi_cua[acid]]
                truoc_p = truoc.get(acid)
                d = hav_m((la, lo), p)
                if truoc_p and hav_m(truoc_p, p) < d and d > THAN_M:
                    vacate[acid] = float(bs.sim.simt)
            # XONG XA DA: thoi diem tau giam con <= 12 kt lan dau sau cham banh.
            #
            # Day la moc VAT LY luon do duoc, khac voi "toi waypoint cuoi" --
            # moc do khong dung duoc vi engine XOA TAU ngay khi het route
            # (Guide muc 4.1), nen tau bien mat truoc khi toi noi.
            #
            # Ghi lai CA VI TRI, vi chuoi MOVE phai bat dau DUNG CHO tau dang
            # dung (Guide muc 4.2). Truoc day generator tu chon diem dau tuyen
            # nen lenh MOVE dau tien keo tau 1.400 m.
            gs_kt = float(bs.traf.gs[i]) / 0.514444
            if acid in td and acid not in xong_xa_da and gs_kt <= 12.0:
                xong_xa_da[acid] = (float(bs.sim.simt), la, lo)
            truoc[acid] = (la, lo)
    return {"cham_banh": td, "thoat_ly": vacate, "xong_xa_da": xong_xa_da}


def main() -> None:
    calib = json.loads(CALIB.read_text(encoding="utf-8")) if CALIB.exists() else {}
    for vong in range(1, SO_VONG + 1):
        CALIB.write_text(json.dumps(calib, ensure_ascii=False, indent=1), encoding="utf-8")
        sinh(hieu_chuan=True)
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        arrs = plan["arr"]
        t_end = max(d["t_chay_da"] for d in plan["dep"]) + 300.0
        do = do_mo_phong(t_end, {a["id"]: a["loi_thoat"] for a in arrs})

        bao = []
        for a in arrs:
            tb = do["cham_banh"].get(a["id"])
            tv = do["thoat_ly"].get(a["id"])
            xx = do["xong_xa_da"].get(a["id"])
            bao.append((a["id"], a["loi_thoat"], a["t_cadas"], tb, tv, xx))
        print(f"\n--- Vong {vong} ---")
        for acid, loi, t_cad, tb, tv, xx in bao:
            s_tb = f"{tb - t_cad:6.1f}s" if tb else "  KHONG DO DUOC"
            s_tv = f"{tv - tb:6.1f}s" if (tb and tv) else "  KHONG DO DUOC"
            s_xx = (f"{xx[0] - tb:6.1f}s tai {xx[1]:.6f},{xx[2]:.6f}"
                    if (tb and xx) else "  KHONG DO DUOC")
            print(f"  {acid} ({loi}): bay {s_tb} | ->moc thoat ly {s_tv} | xong xa da {s_xx}")

        do_duoc = [(tb - t_cad) for _, _, t_cad, tb, _, _ in bao if tb]
        if not do_duoc:
            raise SystemExit("Khong do duoc moc cham banh nao -- xem lai kich ban.")
        t_bay_moi = sum(do_duoc) / len(do_duoc)

        xa, xx_do = {}, {}
        for _, loi, _, tb, tv, xx in bao:
            if tb and tv:
                xa.setdefault(loi, []).append(tv - tb)
            if tb and xx:
                xx_do[loi] = {"tre_s": round(xx[0] - tb, 1),
                              "lat": round(xx[1], 6), "lon": round(xx[2], 6)}
        xa_moi = {k: sum(v) / len(v) for k, v in xa.items()}

        cu_bay = calib.get("thoi_gian_bay_CADAS_den_cham_banh_s", 450.0)
        cu_xa = {}
        cu_xx = calib.get("xong_xa_da", {})
        lech = abs(t_bay_moi - cu_bay)
        lech_xa = 0.0   # moc thoat ly do generator tu tinh tu chuoi MOVE, khong hieu chuan
        lech_xx = max((abs(xx_do[k]["tre_s"] - cu_xx.get(k, {}).get("tre_s", -999))
                       for k in xx_do), default=99.0)
        print(f"  => bay {cu_bay:.1f} -> {t_bay_moi:.1f}s (lech {lech:+.1f}s)"
              f" | moc thoat ly -> { {k: round(v,1) for k,v in xa_moi.items()} }"
              f" | xong xa da -> { {k: v['tre_s'] for k,v in xx_do.items()} }")

        calib["thoi_gian_bay_CADAS_den_cham_banh_s"] = round(t_bay_moi, 1)

        calib["xong_xa_da"] = {**cu_xx, **xx_do}
        calib["_do_ngay"] = ("tu dong -- do tren ban HIEUCHUAN (khong co lenh MOVE nao cho tau "
                             "den), nen khong bi chinh lenh MOVE lam nhieu phep do")

        if (lech <= NGUONG_HOI_TU_S and lech_xa <= NGUONG_HOI_TU_S
                and lech_xx <= NGUONG_HOI_TU_S and len(do_duoc) == len(arrs)
                and len(xx_do) == len({b[1] for b in bao})):
            CALIB.write_text(json.dumps(calib, ensure_ascii=False, indent=1), encoding="utf-8")
            sinh()
            print(f"\nDa hoi tu sau {vong} vong. Bang hieu chuan: {CALIB.name}")
            return
    CALIB.write_text(json.dumps(calib, ensure_ascii=False, indent=1), encoding="utf-8")
    sinh()
    print(f"\nHet {SO_VONG} vong chua hoi tu duoi {NGUONG_HOI_TU_S}s -- xem so lieu tung vong.")


if __name__ == "__main__":
    main()
