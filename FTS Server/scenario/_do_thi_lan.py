"""Do thi mat dat dung tu `taxiway_centerlines.geojson` — dinh tuyen lan.

VI SAO PHAI PHANG HOA TRUOC (do duoc 25/12/2026)
------------------------------------------------
`taxiway_centerlines.geojson` la hinh hoc VE DE HIEN THI, khong phai mang topo:
cac doan CHAM nhau tren man hinh nhung KHONG dung chung dau mut. Gop dau mut
khong thoi la khong du — do duoc ty le nut thuoc thanh phan lien thong lon nhat:

    dung sai gop     VVDN     VVNB     VVTS     VVLT
       1 m          48,9 %    5,8 %   15,6 %    4,2 %
       5 m          56,3 %   45,1 %   22,9 %    7,3 %
      20 m          84,3 %   78,1 %   79,3 %   11,9 %

Nghia la o dung sai hop ly ve vat ly (5 m, nho hon moi be rong duong lan) thi
hon MOT NUA mang bi roi ra. Dung sai 20 m thi gop nham hai duong lan song song.

Cach dung: PHANG HOA (`unary_union` cat moi doan tai giao diem) roi moi gop dau
mut 5 m. Ket qua do lai:

                     VVDN     VVNB     VVTS     VVLT
    phang hoa       92,9 %   68,0 %   84,2 %   26,7 %
    + gop 5 m       94,9 %  100,0 %   95,6 %   (khong do)

VVLT van khong dung duoc du da phang hoa — day la ly do bo sinh kich ban VVLT
dung `routing_network.json` rieng chu khong dung tep nay. VVBM khong co tep nay.
VVDB co 9 doan nhung khong co ben do.

DUNG SAI 5 m — can cu: nho hon be rong duong lan hep nhat theo ICAO Annex 14
(ma chu cai A: 7,5 m), lon hon sai so lam tron toa do cua KML (6 chu so thap
phan ~ 0,1 m). Module ghi lai ty le lien thong moi lan dung de nguoi doc tu
thay do nhay cam, khong giau sau mot hang so.
"""
from __future__ import annotations

import heapq
import json
import math
from collections import defaultdict, deque
from pathlib import Path

from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import snap, unary_union

REPO = Path(__file__).resolve().parents[2]
LAYOUT = (REPO / "FTS Server/data/aerodrome_layout/datasets/vietnam_kml_layout"
          / "normalized/airports")
RWG = REPO / "FTS Server/data/runway_geometry"

DUNG_SAI_GOP_M = 5.0
LUOI_NUT_M = 0.5          # luoi lam tron toa do nut sau khi phang hoa

# Canh nao di xa TIM DUONG LAN GOC qua nguong nay thi KHONG phai duong lan —
# loai khoi do thi. Day la phep kiem hinh hoc dat ngay trong bo dung, khong phai
# phep khang dinh chay sau.
#
# Vi sao 6 m: gop dau mut 5 m co the keo hai dau cua mot canh moi dau 5 m, nen
# tai cho re gap day cung canh tao thanh day cung lech tim. Do duoc lech LON
# NHAT doc tung canh (lay mau moi 5 m):
#       VVDN  trung vi 0,00  p95 1,71  p99 3,88  max 6,47 m
#       VVNB  trung vi 0,00  p95 2,64  p99 5,52  max 11,99 m
#       VVTS  trung vi 0,00  p95 2,27  p99 4,01  max  7,91 m
# Nua be rong duong lan hep nhat theo ICAO Annex 14 ma chu cai C la 7,5 m, ma D
# la 9 m; 6 m nam duoi ca hai nen canh qua nguong chac chan ra ngoai le duong.
# So canh bi loai: 1/1.647 (VVDN), 24/2.939 (VVNB), 4/3.825 (VVTS).
LECH_TIM_TOI_DA_M = 6.0
BUOC_LAY_MAU_CANH_M = 5.0


def m_tren_do(lat0: float) -> tuple[float, float]:
    """(met moi do vi do, met moi do kinh do) tai vi do lat0."""
    return 111132.95, 111319.49 * math.cos(math.radians(lat0))


class DoThiLan:
    """Do thi mat dat cua MOT san bay. Toa do noi bo tinh bang MET phang."""

    def __init__(self, icao: str, dung_sai_m: float = DUNG_SAI_GOP_M):
        self.icao = icao
        self.dung_sai_m = dung_sai_m
        self.canh_bao: list[str] = []
        self._hop_chc = None
        self._nap()

    # ------------------------------------------------------------- dung graph
    def _nap(self) -> None:
        p = LAYOUT / self.icao / "taxiway_centerlines.geojson"
        if not p.exists():
            raise SystemExit(f"[LOI] {self.icao}: khong co taxiway_centerlines.geojson")
        g = json.loads(p.read_text(encoding="utf-8"))
        fs = [f for f in g.get("features", [])
              if (f.get("geometry") or {}).get("type") == "LineString"
              and len(f["geometry"]["coordinates"]) >= 2]
        if not fs:
            raise SystemExit(f"[LOI] {self.icao}: taxiway_centerlines rong")
        self.lat0 = fs[0]["geometry"]["coordinates"][0][1]
        self.my, self.mx = m_tren_do(self.lat0)

        # Giu nguyen hinh hoc GOC de phep kiem doi chieu lai duoc
        self.tim_goc = [LineString([(c[0] * self.mx, c[1] * self.my)
                                    for c in f["geometry"]["coordinates"]])
                        for f in fs]
        self.ten_doan = [(f.get("properties") or {}).get("name") for f in fs]

        u = unary_union(self.tim_goc)
        u = unary_union(snap(u, u, self.dung_sai_m))
        phan = list(u.geoms) if isinstance(u, MultiLineString) else [u]

        self.nut: list[tuple[float, float]] = []
        self._chi: dict[tuple[int, int], int] = {}
        self.canh: list[tuple[int, int, float]] = []
        self.ke: dict[int, list[tuple[int, float]]] = defaultdict(list)
        self.hop_tim = MultiLineString(self.tim_goc)
        self.canh_loai: list[dict] = []
        for pl in phan:
            cs = list(pl.coords)
            for a, b in zip(cs, cs[1:]):
                ia, ib = self._idx(a), self._idx(b)
                if ia == ib:
                    continue
                d = math.dist(self.nut[ia], self.nut[ib])
                lech = self._lech_doc_canh(self.nut[ia], self.nut[ib], d)
                if lech > LECH_TIM_TOI_DA_M:
                    self.canh_loai.append({"a": ia, "b": ib, "dai_m": round(d, 1),
                                           "lech_tim_m": round(lech, 1)})
                    continue
                self.canh.append((ia, ib, d))
                self.ke[ia].append((ib, d))
                self.ke[ib].append((ia, d))
        if self.canh_loai:
            self.canh_bao.append(
                f"loai {len(self.canh_loai)} canh lech tim duong lan > "
                f"{LECH_TIM_TOI_DA_M:.0f} m (lon nhat "
                f"{max(c['lech_tim_m'] for c in self.canh_loai):.1f} m)")

        self.thanh_phan = self._thanh_phan()
        self.chinh = self.thanh_phan[0] if self.thanh_phan else set()
        ty_le = len(self.chinh) / len(self.nut) * 100 if self.nut else 0.0
        self.ty_le_lien_thong = round(ty_le, 1)
        if ty_le < 80.0:
            self.canh_bao.append(
                f"mang duong lan chi lien thong {ty_le:.1f} % so nut — dinh tuyen "
                f"se bo nhieu ben do")

    def _lech_doc_canh(self, pa, pb, dai: float) -> float:
        """Lech tim LON NHAT doc mot canh, lay mau deu. Do voi hinh hoc GOC.

        Lay mau doc canh chu khong chi o trung diem: mot canh 'nhay qua cho
        khong co duong lan' van co the co trung diem rot trung mot tim duong
        khac cat ngang.
        """
        n = max(2, int(dai / BUOC_LAY_MAU_CANH_M) + 1)
        return max(Point(pa[0] + (pb[0] - pa[0]) * k / n,
                         pa[1] + (pb[1] - pa[1]) * k / n).distance(self.hop_tim)
                   for k in range(n + 1))

    def _idx(self, p) -> int:
        k = (round(p[0] / LUOI_NUT_M), round(p[1] / LUOI_NUT_M))
        i = self._chi.get(k)
        if i is None:
            i = len(self.nut)
            self._chi[k] = i
            self.nut.append((p[0], p[1]))
        return i

    def _thanh_phan(self) -> list[set[int]]:
        chua = set(range(len(self.nut)))
        ra = []
        while chua:
            g = chua.pop()
            c = {g}
            q = deque([g])
            while q:
                u = q.popleft()
                for v, _d in self.ke[u]:
                    if v in chua:
                        chua.discard(v)
                        c.add(v)
                        q.append(v)
            ra.append(c)
        return sorted(ra, key=len, reverse=True)

    # -------------------------------------------------------------- toa do
    def sang_met(self, lat: float, lon: float) -> tuple[float, float]:
        return lon * self.mx, lat * self.my

    def sang_do(self, x: float, y: float) -> tuple[float, float]:
        return y / self.my, x / self.mx

    # ------------------------------------------------------------- tra cuu
    def nut_gan(self, lat: float, lon: float, trong_mang_chinh: bool = True
                ) -> tuple[int, float]:
        """Nut gan nhat mot toa do. Tra (chi so, cu ly m)."""
        p = self.sang_met(lat, lon)
        tot, d_tot = -1, float("inf")
        nguon = self.chinh if trong_mang_chinh else range(len(self.nut))
        for i in nguon:
            d = math.dist(p, self.nut[i])
            if d < d_tot:
                tot, d_tot = i, d
        return tot, d_tot

    def nut_quanh_tim_chc(self, t1, t2, trong_m: float = 25.0) -> list[int]:
        """Nut nam trong `trong_m` quanh tim duong CHC (loi ra / diem cho)."""
        a = self.sang_met(*t1)
        b = self.sang_met(*t2)
        ra = []
        for i in self.chinh:
            if _cu_ly_doan(self.nut[i], a, b) <= trong_m:
                ra.append(i)
        return ra

    def duong_di(self, dau: int, cuoi: int, phat: set | None = None,
                 he_so_phat: float = 4.0) -> tuple[list[int], float]:
        """Dijkstra. Tra (chuoi nut, tong cu ly m); khong co duong -> ([], inf).

        `phat`: tap canh (dang frozenset{u, v}) bi PHAT trong so. Dung de tach
        luong den khoi luong di: canh ma chuyen DI da dung se dat hon `he_so_phat`
        lan voi chuyen DEN, nen Dijkstra tu tim duong lan khac neu co. Day la
        cach dua ra "he thong mot chieu" tu chinh lich bay, vi ho so so do mat dat
        cua VVDN/VVNB/VVTS KHONG ghi chieu luu thong cua tung duong lan.
        Cu ly tra ve van la cu ly THAT, khong gom phat.
        """
        if dau == cuoi:
            return [dau], 0.0
        d = {dau: 0.0}
        truoc: dict[int, int] = {}
        h = [(0.0, dau)]
        while h:
            du, u = heapq.heappop(h)
            if u == cuoi:
                break
            if du > d.get(u, float("inf")):
                continue
            for v, w in self.ke[u]:
                if phat and frozenset((u, v)) in phat:
                    w = w * he_so_phat
                nd = du + w
                if nd < d.get(v, float("inf")):
                    d[v] = nd
                    truoc[v] = u
                    heapq.heappush(h, (nd, v))
        if cuoi not in d:
            return [], float("inf")
        duong = [cuoi]
        while duong[-1] != dau:
            duong.append(truoc[duong[-1]])
        duong = duong[::-1]
        # Cu ly THAT (khong gom phat) de bo sinh tinh thoi gian lan dung
        dai = sum(math.dist(self.nut[a], self.nut[b])
                  for a, b in zip(duong, duong[1:]))
        return duong, dai

    def toa_do_duong(self, duong: list[int]) -> list[tuple[float, float]]:
        """Chuoi nut -> chuoi (lat, lon)."""
        return [self.sang_do(*self.nut[i]) for i in duong]

    # ------------------------------------------- phep kiem hinh hoc (quan trong)
    def lech_tim_duong_lan_m(self, lat: float, lon: float) -> float:
        """Cu ly vuong goc tu mot diem toi TIM DUONG LAN GOC gan nhat.

        Do voi hinh hoc GOC (`tim_goc`) chu khong voi do thi da phang hoa: neu
        do voi chinh do thi thi phep kiem chi xac nhan do thi nhat quan voi
        chinh no. Day la phep kiem ma nguoi dung yeu cau — tuyen lan phai nam
        tren duong lan THAT.
        """
        return Point(*self.sang_met(lat, lon)).distance(self.hop_tim)

    def lech_tim_mat_dat_m(self, lat: float, lon: float) -> float:
        """Cu ly toi TIM MAT DUONG gan nhat — duong lan HOAC duong CHC.

        Pha chay xa cua chuyen den nam tren DUONG CHC chu khong tren duong lan,
        nen do voi rieng tim duong lan se cho so vo nghia (dung bay do dac 4.4).
        Bat bien dung la "tau o tren mot tim mat duong CONG BO nao do".
        """
        p = Point(*self.sang_met(lat, lon))
        d = p.distance(self.hop_tim)
        if self._hop_chc is None:
            ds = []
            for t1, t2 in doc_duong_chc(self.icao).values():
                ds.append(LineString([self.sang_met(*t1), self.sang_met(*t2)]))
            self._hop_chc = MultiLineString(ds) if ds else None
        if self._hop_chc is not None:
            d = min(d, p.distance(self._hop_chc))
        return d

    def thong_ke(self) -> dict:
        return {
            "icao": self.icao, "dung_sai_gop_m": self.dung_sai_m,
            "so_doan_goc": len(self.tim_goc), "so_nut": len(self.nut),
            "so_canh": len(self.canh), "so_thanh_phan": len(self.thanh_phan),
            "nut_mang_chinh": len(self.chinh),
            "ty_le_lien_thong_pct": self.ty_le_lien_thong,
            "canh_loai_lech_tim": len(self.canh_loai),
            "lech_tim_toi_da_m": LECH_TIM_TOI_DA_M,
            "canh_bao": self.canh_bao,
        }


def _cu_ly_doan(p, a, b) -> float:
    px, py = p[0] - a[0], p[1] - a[1]
    bx, by = b[0] - a[0], b[1] - a[1]
    L2 = bx * bx + by * by
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, (px * bx + py * by) / L2))
    return math.hypot(px - t * bx, py - t * by)


def doc_ben(icao: str) -> list[dict]:
    """Ben do tu `gates.geojson`: [{'ten', 'lat', 'lon'}]."""
    p = LAYOUT / icao / "gates.geojson"
    if not p.exists():
        return []
    g = json.loads(p.read_text(encoding="utf-8"))
    ra = []
    for f in g.get("features", []):
        geo = f.get("geometry") or {}
        if geo.get("type") != "Point":
            continue
        ra.append({"ten": (f.get("properties") or {}).get("name") or f"BEN{len(ra)}",
                   "lat": geo["coordinates"][1], "lon": geo["coordinates"][0]})
    return ra


def doc_duong_chc(icao: str) -> dict:
    """{so_hieu: ((lat,lon) nguong, (lat,lon) dau doi dien)} tu nguon da kiem chung."""
    f = RWG / f"{icao}.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("geometryStatus") == "verified":
            return {r["designator"]: ((r["thresholdLat"], r["thresholdLon"]),
                                      (r["oppositeThresholdLat"],
                                       r["oppositeThresholdLon"]))
                    for r in d.get("runways", [])}
    aip = json.loads((RWG / "nguong_chc_tu_aip.json").read_text(encoding="utf-8"))
    san = aip["san_bay"].get(icao, {})
    ra = {}
    for a, va in san.items():
        for b, vb in san.items():
            if a != b and abs(abs(va["true_brg_deg"] - vb["true_brg_deg"]) - 180) < 5:
                ra[a] = ((va["lat"], va["lon"]), (vb["lat"], vb["lon"]))
    return ra
