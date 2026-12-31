/**
 * VATM Google Earth KMZ Airspace Overlay Controls for WebATM / MapLibre.
 * Generated from VATM Google Earth KMZ dataset dated 2026-04-20.
 *
 * VATM FTS / Decision-support / Non-operational. Not for operational air traffic control use.
 */
import type maplibregl from "maplibre-gl";
import { installProcedurePerfPopup } from "./ProcedurePerfPopup";

type SourceDef = { id: string; data: string; geom: "line" | "fill" | "circle" };
type GroupDef = { key: string; label: string; active: boolean; sources: SourceDef[] };

// Filter out holdings, procedures, and airspace boundaries from floating overlay toolbar to be managed by Accordion Tree
const GROUPS: GroupDef[] = [
  { key: "routes", label: "🛫 Đường bay", active: false, sources: [
    { id: "vatm-kmz-ats-routes", data: "/static/data/vatm_kmz/vatm_ats_routes.geojson", geom: "line" }
  ]},
  { key: "points", label: "📍 Điểm trọng yếu", active: false, sources: [
    { id: "vatm-kmz-significant-points", data: "/static/data/vatm_kmz/vatm_significant_points.geojson", geom: "circle" }
  ]},
  { key: "corridors", label: "🛣 Hành lang bay", active: false, sources: [
    { id: "vatm-kmz-route-corridors", data: "/static/data/vatm_kmz/vatm_route_corridors.geojson", geom: "fill" }
  ]},
  { key: "prd", label: "⚠️ P/R/D", active: false, sources: [
    { id: "vatm-kmz-prd", data: "/static/data/vatm_kmz/vatm_prd_airspace.geojson", geom: "fill" }
  ]}
];

try {
  const savedGroups = localStorage.getItem('webfts_airspace_groups');
  if (savedGroups) {
    const activeStates = JSON.parse(savedGroups) as Record<string, boolean>;
    GROUPS.forEach(g => {
      if (g.key in activeStates) {
        g.active = activeStates[g.key];
      }
    });
  }
} catch (e) {
  console.error("Failed to load saved airspace groups state", e);
}

// Global reference for active map instance
let activeMapInstance: maplibregl.Map | null = null;

/* ---------- Lọc đường bay ATS theo tên (hộp thoại AirwaysModal) ---------- */
export const AIRWAYS_SOURCE_ID = "vatm-kmz-ats-routes";
export const AIRWAYS_SOURCE_URL = "/static/data/vatm_kmz/vatm_ats_routes.geojson";
/** localStorage: mảng tên đường bay đang bật; không có khóa = bật tất cả. */
export const AIRWAYS_STORAGE_KEY = "webfts_checked_airways";

/** Đọc lựa chọn đã lưu: null = tất cả. */
function loadAirwaySelection(): string[] | null {
  try {
    const saved = localStorage.getItem(AIRWAYS_STORAGE_KEY);
    if (!saved) return null;
    const arr = JSON.parse(saved);
    return Array.isArray(arr) ? arr.filter(x => typeof x === "string") : null;
  } catch {
    return null;
  }
}

/** Áp bộ lọc tên lên các lớp đường bay; names = null → không lọc. */
function applyAirwayFilter(map: maplibregl.Map, names: string[] | null): void {
  const filter: maplibregl.FilterSpecification | null = names === null
    ? null
    : ["in", ["get", "name"], ["literal", names]];
  ["line", "label"].forEach(suffix => {
    const id = `${AIRWAYS_SOURCE_ID}-${suffix}`;
    if (map.getLayer(id)) {
      try { map.setFilter(id, filter); } catch (e) { console.error("[VietnamKmlAirspaceControls] setFilter airways", e); }
    }
  });
}

/* ---------- Vùng P/R/D và bảng SUA/FUA (hộp thoại SuaFuaModal) ---------- */
export const PRD_SOURCE_ID = "vatm-kmz-prd";
export const PRD_SOURCE_URL = "/static/data/vatm_kmz/vatm_prd_airspace.geojson";

/**
 * Mã vùng CÓ TÊN trong ma trận FUA nhưng KHÔNG có đa giác trong kho.
 *
 * NGUỒN SỰ THẬT là `entry.VUNG_CHI_CO_TEN` (Python, phía engine); đây là bản
 * sao để giao diện liệt kê được chúng mà không cần gọi engine. Hai bản phải
 * khớp — `tests/test_webfts_atc_ui_fua.py` đối chiếu trực tiếp tệp này với
 * hằng số Python và sẽ gãy nếu một bên đổi mà bên kia không.
 *
 * Vì sao vẫn phải hiện ra: chúng dùng được ở TẦNG 1 (đổi phương thức theo tên
 * vùng — `KV466C` đổi khu chờ TEGAR→UNVOR, `KV88` đổi AKVUK→XOBAV), chỉ là
 * không vẽ được lên bản đồ và không tránh hình học được.
 */
export const VUNG_CHI_CO_TEN: readonly string[] = [
  "KV80", "KV81", "KV82", "KV83", "KV84", "KV85",
  "KV86", "KV87", "KV88", "KV466C", "DQ BV", "HL BV"
];

/**
 * Tiền tố mã vùng → hạng chế độ sử dụng vùng trời (ICAO Annex 15 / AIP ENR 5.1).
 *
 * Phải khớp `prd_limits.HANG_THEO_TIEN_TO` phía engine —
 * `tests/test_webfts_atc_ui_fua.py` đối chiếu trực tiếp hai bảng.
 */
export const HANG_THEO_TIEN_TO: Readonly<Record<string, string>> = {
  VVP: 'P', VVR: 'R', VVD: 'D',
};

/** Hạng nào ĐƯỢC tầng 2 vòng tránh theo mặc định. `R` thì không — xem SuaFuaModal. */
export const HANG_TRANH_HINH_HOC: readonly string[] = ['P', 'D'];

/** Hạng `P`/`R`/`D` của một mã vùng; `''` nếu không theo quy ước (KV88, DQ BV…). */
export function hangVung(ma: string): string {
  return HANG_THEO_TIEN_TO[(ma || '').trim().toUpperCase().slice(0, 3)] ?? '';
}

/** Bật/tắt lớp P/R/D trên bản đồ; nút trên thanh công cụ cập nhật theo. */
export function setPrdVisible(map: maplibregl.Map, visible: boolean): void {
  const group = GROUPS.find(g => g.key === "prd");
  if (!group) return;
  ensureGroupVisibility(map, group, visible);
  syncGroupButton(group);
  saveGroupStates();
}

/** Lớp P/R/D có đang hiện không (để hộp thoại đồng bộ ô tích). */
export function isPrdVisible(): boolean {
  return GROUPS.find(g => g.key === "prd")?.active ?? false;
}

/**
 * Tô ĐẬM các vùng đang hoạt động (state ON) để phân biệt với vùng chỉ đang vẽ.
 *
 * Dùng `setPaintProperty` với biểu thức trên `properties.name` thay vì tạo lớp
 * riêng: vùng hoạt động và vùng không hoạt động khác nhau ở MÀU chứ không ở
 * hình, nên thêm lớp chỉ tổ phải giữ hai lớp đồng bộ.
 *
 * KHOÁ LÀ `name`, KHÔNG PHẢI `ICAO_TXT`. Tệp geojson dồn mọi thuộc tính AIXM
 * vào chuỗi `description` phẳng, nên `ICAO_TXT` KHÔNG tồn tại ở cấp cao nhất —
 * biểu thức dùng nó sẽ không khớp vùng nào và việc tô đậm im lặng không chạy.
 * Đã đối chiếu 29/12/2026: `properties.name` trùng `prd_limits.ma_vung()` ở cả
 * 74/74 vùng và không trùng lặp.
 */
export function setPrdActiveZones(
  map: maplibregl.Map,
  zones: string[],
  chiVungDangBat = false,
): void {
  const fillId = `${PRD_SOURCE_ID}-fill`;
  const lineId = `${PRD_SOURCE_ID}-line`;
  // Lớp NHÃN là lớp thứ ba, tách khỏi tô và viền (`addSourceAndLayers` dựng
  // `${src.id}-label` kiểu symbol). Bỏ sót nó thì hình 85 vùng kia tắt nhưng
  // TÊN vẫn nằm đầy bản đồ — đã dính đúng vậy 30/12/2026.
  const labelId = `${PRD_SOURCE_ID}-label`;
  if (!map.getLayer(fillId)) return;
  // `chiVungDangBat` = ẩn HẲN các vùng không bật (độ mờ 0) thay vì vẽ nhạt.
  //
  // Lớp P/R/D là MỘT lớp chứa cả 86 vùng, nên mở lớp là hiện hết. Khi người
  // dùng bật đúng một vùng, mở cả lớp làm 85 vùng kia hiện mờ — và họ đọc đó
  // là "bật một phát ra tất cả" (phản hồi 30/12/2026). Dùng độ mờ 0 chứ không
  // `setFilter`: lớp có thể đã mang bộ lọc riêng, ghi đè lên là mất.
  const moKhac = chiVungDangBat ? 0 : 0.1;
  const netKhac = chiVungDangBat ? 0 : 1.2;
  try {
    if (zones.length === 0) {
      map.setPaintProperty(fillId, "fill-opacity", chiVungDangBat ? 0 : 0.15);
      if (map.getLayer(lineId)) {
        map.setPaintProperty(lineId, "line-width", chiVungDangBat ? 0 : 1.8);
      }
      if (map.getLayer(labelId)) {
        map.setPaintProperty(labelId, "text-opacity", chiVungDangBat ? 0 : 1);
      }
      return;
    }
    map.setPaintProperty(fillId, "fill-opacity", [
      "case", ["in", ["get", "name"], ["literal", zones]], 0.45, moKhac
    ] as unknown as maplibregl.DataDrivenPropertyValueSpecification<number>);
    if (map.getLayer(lineId)) {
      map.setPaintProperty(lineId, "line-width", [
        "case", ["in", ["get", "name"], ["literal", zones]], 3.0, netKhac
      ] as unknown as maplibregl.DataDrivenPropertyValueSpecification<number>);
    }
    if (map.getLayer(labelId)) {
      map.setPaintProperty(labelId, "text-opacity", [
        "case", ["in", ["get", "name"], ["literal", zones]], 1, chiVungDangBat ? 0 : 1
      ] as unknown as maplibregl.DataDrivenPropertyValueSpecification<number>);
    }
  } catch (e) {
    console.error("[VietnamKmlAirspaceControls] setPrdActiveZones", e);
  }
}

/**
 * Chọn những đường bay hiển thị. names = null → tất cả; [] → ẩn lớp.
 * Lớp "Đường bay" được bật khi có ít nhất một tên; nút trên thanh công cụ cập nhật theo.
 */
export function setAirwayNames(map: maplibregl.Map, names: string[] | null): void {
  const group = GROUPS.find(g => g.key === "routes");
  if (!group) return;
  const visible = names === null || names.length > 0;
  ensureGroupVisibility(map, group, visible);
  if (visible) applyAirwayFilter(map, names);
  syncGroupButton(group);
  saveGroupStates();
}

export function installVietnamKmlAirspaceControls(map: maplibregl.Map): void {
  activeMapInstance = map;

  const setupOnStyleLoad = () => {
    // 1. Re-create active static groups
    GROUPS.forEach(g => {
      if (g.active) {
        g.sources.forEach(s => addSourceAndLayers(map, g.key, s));
        ensureGroupVisibility(map, g, true);
        if (g.key === "routes") applyAirwayFilter(map, loadAirwaySelection());
        // Đối xứng với `routes`: lớp P/R/D cũng có trạng thái lưu lại, nên sau
        // F5 nó được bật lại — nhưng SƠN thì về mặc định, tức cả 86 vùng hiện
        // dù người dùng chỉ bật một. `setPrdActiveZones` vốn chỉ chạy trong
        // `SuaFuaModal.dongBoBanDo()` (mở bảng / bật-tắt vùng), không phủ lúc
        // tải trang. Nạp động để tránh vòng lặp import — SuaFuaModal nhập từ
        // chính tệp này.
        if (g.key === "prd") {
          import('../modals/SuaFuaModal')
            .then(m => m.apDungVungDangBatLenBanDo(map))
            .catch(e => console.error('[VietnamKmlAirspaceControls] Không áp lại vùng P/R/D', e));
        }
      }
    });

    // Ổ mây CB — dựng lại nguồn/lớp sau mỗi lần nạp style, vì `setStyle` xoá
    // sạch source. `installCbCloudLayer` tự đọc lại danh sách từ localStorage
    // nên ổ mây đang có vẫn hiện lại đúng chỗ.
    import('./CbCloudLayer').then(m => m.installCbCloudLayer(map));

    // 2. Pre-initialize and register procedures, holdings, and boundaries (initially filtered to empty)
    setupDynamicProcedureAndHoldingLayers(map).then(() => {
      // Load and apply saved boundary and procedure filter selections after layers are successfully created
      applySavedSectorsAndProcedures(map);

      // Click a SID/STAR/IAP track -> altitude/speed popup (registered once per map).
      installProcedurePerfPopup(map);

      // Load and apply saved aerodrome layouts
      try {
        const savedAero = localStorage.getItem('webfts_checked_aerodrome_layouts');
        if (savedAero) {
          const arr = JSON.parse(savedAero);
          if (Array.isArray(arr) && arr.length > 0) {
            import('./AerodromeLayoutLayer').then(m => {
              m.setAerodromeLayoutIds(map, arr);
            });
          }
        } else {
            import('./AerodromeLayoutLayer').then(m => {
              m.setAerodromeLayoutIds(map, ['VVNB', 'VVTS', 'VVDN']);
            });
        }
      } catch (e) {
        console.error("Failed to restore aerodrome layouts", e);
      }
    });

    // 3. Create the floating overlay toolbar
    createVatmOverlayToolbar(map);
  };

  map.on("style.load", setupOnStyleLoad);

  if (map.loaded()) {
    setupOnStyleLoad();
  }
}

/**
 * Gets the active Map instance. Useful for external modules (like DisplayOptionsPanel)
 * to communicate with the map without passing reference everywhere.
 */
export function getActiveAirspaceMap(): maplibregl.Map | null {
  return activeMapInstance;
}

/**
 * Sets up and registers procedure & holding layers with high-performance filters
 * and beautiful color mapping expressions.
 */

/* ---------- Vung bao ve chuong ngai vat (ICAO Doc 8168) ---------- */
/** localStorage: co bat lop vung bao ve khong. Mac dinh TAT. */
export const VUNG_BAO_VE_STORAGE_KEY = "webfts_hien_vung_bao_ve";

/** Mac dinh TAT — xem ghi chu trong applyActiveFilters(). */
let hienVungBaoVe = (() => {
  try {
    return localStorage.getItem(VUNG_BAO_VE_STORAGE_KEY) === "1";
  } catch {
    return false;
  }
})();

/** Bat/tat lop vung bao ve. Tra ve trang thai moi. */
export function setHienVungBaoVe(map: maplibregl.Map, bat: boolean): boolean {
  hienVungBaoVe = bat;
  try {
    localStorage.setItem(VUNG_BAO_VE_STORAGE_KEY, bat ? "1" : "0");
  } catch (e) {
    console.error("[VietnamKmlAirspaceControls] luu trang thai vung bao ve", e);
  }
  applyActiveFilters(map);
  return hienVungBaoVe;
}

/** Trang thai hien tai — cho panel dong bo nut. */
export function getHienVungBaoVe(): boolean {
  return hienVungBaoVe;
}

/**
 * URL cua cac nguon geojson TINH (holding / acc-fir / tma-ctr) cung dau ban
 * (ETag, hoac Last-Modified neu may chu khong gui ETag) cua lan tai gan nhat.
 *
 * VI SAO CAN: MapLibre tai URL cua mot nguon geojson DUNG MOT LAN luc
 * `addSource`, roi giu ban sao trong bo nho cua trang. Bat/tat lop chi doi
 * `filter` chu khong he tai lai. Nen khi tep duoi dia doi (sinh lai bang
 * add_pk1_pk5_new_sectors.py chang han), moi tab dang mo van ve hinh hoc CU
 * cho toi khi nguoi dung F5 — va vi bat/tat lop "co phan ung" nen rat de
 * tuong la du lieu moi. Da mat mot buoi 29/12/2026 vi hieu nham dung cho nay.
 */
const nguonTinhUrl = new Map<string, string>();
const nguonTinhDauBan = new Map<string, string>();
/** Thoi diem HEAD gan nhat cua tung nguon, de khong hoi don may chu. */
const nguonTinhLanHoi = new Map<string, number>();
const GIAN_CACH_HOI_MS = 3000;

/** Lay dau ban hien tai tren may chu bang HEAD (vai tram byte, khong tai tep). */
async function ghiNhoDauBan(srcId: string, url: string): Promise<void> {
  try {
    const res = await fetch(url, { method: "HEAD" });
    const dau = res.headers.get("etag") || res.headers.get("last-modified");
    if (dau) nguonTinhDauBan.set(srcId, dau);
  } catch {
    /* khong lay duoc dau ban thi thoi — lan sau se tai lai cho chac */
  }
}

/**
 * Tai lai mot nguon geojson tinh NEU tep tren may chu da doi.
 *
 * Hoi bang HEAD truoc roi moi quyet dinh tai: `vatm_acc_fir_sectors.geojson`
 * nang 4,6 MB, tai lai moi lan bat/tat lop la phi. Chi khi ETag khac dau ban
 * da ghi nho moi tai that va goi `setData`.
 */
async function lamMoiNguonTinhNeuDoi(map: maplibregl.Map, srcId: string): Promise<void> {
  const url = nguonTinhUrl.get(srcId);
  if (!url) return;
  const gio = Date.now();
  const truoc = nguonTinhLanHoi.get(srcId) ?? 0;
  if (gio - truoc < GIAN_CACH_HOI_MS) return;   // vua hoi xong, khoi hoi lai
  nguonTinhLanHoi.set(srcId, gio);
  try {
    const head = await fetch(url, { method: "HEAD" });
    const dau = head.headers.get("etag") || head.headers.get("last-modified");
    if (!dau) return;
    if (!nguonTinhDauBan.has(srcId)) {
      // Chua co moc so sanh: ghiNhoDauBan() chay bat dong bo luc tao nguon,
      // co the chua kip xong. KHONG duoc coi day la "tep da doi" — MapLibre
      // vua tai URL nay xong nen ban trong bo nho dang la ban moi nhat. Chi
      // ghi moc roi thoi; neu cu tai lai thi moi lan mo trang deu tai thua
      // 4,6 MB (do duoc 29/12/2026 khi dung thu ban dau).
      nguonTinhDauBan.set(srcId, dau);
      return;
    }
    if (dau === nguonTinhDauBan.get(srcId)) return;   // chua doi
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const geo = await res.json();
    const s = map.getSource(srcId) as maplibregl.GeoJSONSource | undefined;
    if (!s) return;
    s.setData(geo);
    nguonTinhDauBan.set(srcId, dau);
    console.info(`[VietnamKmlAirspaceControls] ${srcId} da doi tren may chu — da nap lai`);
  } catch (e) {
    console.error(`[VietnamKmlAirspaceControls] khong lam moi duoc ${srcId}`, e);
  }
}

/** URL that cua tung nguon phuong thuc — tai lan dau khi san bay duoc bat. */
const procSourceUrl = new Map<string, string>();
/** Nguon phuong thuc da tai xong, de khong tai lai moi lan bat/tat. */
const procSourceLoaded = new Set<string>();

/** Tai du lieu that cho mot nguon phuong thuc, dung mot lan duy nhat. */
async function napNguonPhuongThuc(map: maplibregl.Map, srcId: string): Promise<void> {
  if (procSourceLoaded.has(srcId)) return;
  const url = procSourceUrl.get(srcId);
  if (!url) return;
  procSourceLoaded.add(srcId);          // danh dau truoc de khong goi chong
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const geo = await res.json();
    const s = map.getSource(srcId) as maplibregl.GeoJSONSource | undefined;
    if (s) s.setData(geo);
  } catch (e) {
    procSourceLoaded.delete(srcId);     // cho phep thu lai lan bat sau
    console.error(`[VietnamKmlAirspaceControls] khong tai duoc ${srcId}`, e);
  }
}

async function setupDynamicProcedureAndHoldingLayers(map: maplibregl.Map): Promise<void> {
  let airports = ['VVTS', 'VVNB', 'VVDN'];
  try {
    const res = await fetch(`/static/data/vatm_kmz/procedures_index.json?v=${Date.now()}`);
    if (res.ok) {
        const data = await res.json();
        airports = Object.keys(data);
    }
  } catch(e) {
    console.error("Failed to fetch procedures index for map layers", e);
  }

  const dynamicSources: {id: string, data: string, type: string}[] = [
    { id: "vatm-kmz-holding", data: "/static/data/vatm_kmz/vatm_holding_areas.geojson", type: "holding" },
    { id: "vatm-kmz-acc-fir", data: "/static/data/vatm_kmz/vatm_acc_fir_sectors.geojson", type: "acc" },
    { id: "vatm-kmz-tma-ctr", data: "/static/data/vatm_kmz/vatm_tma_ctr.geojson", type: "tma" }
  ];

  // KHONG pha cache o day (sua 29/12/2026). Truoc do co mot bien
  // `const cacheBust = Date.now()` cung khoi chu thich noi rang cac tep
  // geojson duoi day duoc pha cache -- nhung bien do KHONG he duoc dung o
  // dau ca, nen chu thich mo ta mot co che khong ton tai.
  //
  // Quan trong hon: chu thich do CHAN DOAN SAI. No do cho cache HTTP, trong
  // khi do khong phai van de. Do truc tiep 29/12/2026 tren
  // vatm_acc_fir_sectors.geojson vua sinh lai: Flask phuc vu ca cay /static
  // voi `Cache-Control: no-cache` + ETag, va fetch voi cache 'default',
  // 'force-cache' lan 'no-store' deu tra ve hinh hoc MOI. Thu pham that la
  // MapLibre chi tai URL cua nguon geojson DUNG MOT LAN luc `addSource` roi
  // giu ban sao trong bo nho trang -- xem nguonTinhUrl / lamMoiNguonTinhNeuDoi
  // o dau tep, do la cho da sua that.
  airports.forEach(apt => {
    dynamicSources.push({
      id: `vatm-kmz-proc-${apt.toLowerCase()}`,
      data: `/static/data/vatm_kmz/procedures_by_airport/vatm_procedures_${apt}.geojson`,
      type: "proc"
    });
  });

  dynamicSources.forEach(src => {
    if (!map.getSource(src.id)) {
      // NAP LUOI cho nguon phuong thuc (sua 24/12). Truoc day ca 24 san bay
      // duoc nap NGAY luc khoi tao — tong 39,0 MB, rieng VVNB 17,9 MB — va
      // con bi pha cache bang Date.now() nen khong lan nao dung lai duoc.
      // Trinh duyet chi cho ~6 ket noi dong thoi nen 24 yeu cau xep hang, va
      // khi doi style thi cac yeu cau dang do BI HUY. Do duoc tren trang
      // that: 17 loi "Failed to fetch" mang sourceId vatm-kmz-proc-*, trong
      // khi goi thang URL lai tra 200. Hau qua: nut bat tat duoc nhung LOP
      // RONG — dung hien tuong "bat phuong thuc bay nhung khong thay mo len".
      // Nay nguon tao RONG, chi tai du lieu that khi san bay do duoc BAT.
      if (src.type === "proc") {
        map.addSource(src.id, {
          type: "geojson",
          data: { type: "FeatureCollection", features: [] } as any,
        });
        procSourceUrl.set(src.id, src.data);
      } else {
        map.addSource(src.id, { type: "geojson", data: src.data });
        // Ghi nho URL + dau ban hien tai de con TU LAM MOI khi tep doi
        // (xem lamMoiNguonTinhNeuDoi). MapLibre chi tai URL nay DUNG MOT
        // LAN luc tao nguon, nen neu khong co co che nay thi mot tab dang
        // mo se giu hinh hoc cu vinh vien.
        nguonTinhUrl.set(src.id, src.data);
        ghiNhoDauBan(src.id, src.data);
      }
    }


    const emptyFilter = ["literal", false] as any;
    const isProc = src.type === "proc";

    // Define colors and styles dynamically based on source type
    let fillColorExpr: any;
    let lineColorExpr: any;
    let fillOpacityExpr: number;
    let lineWidthExpr: number;
    let lineOpacityExpr: number;

    if (src.type === "holding") {
      fillColorExpr = "#f59e0b"; // Amber
      lineColorExpr = "#f59e0b";
      fillOpacityExpr = 0.12;
      lineWidthExpr = 1.5;
      lineOpacityExpr = 0.85;
    } else if (src.type === "acc") {
      fillColorExpr = "#8b5cf6"; // Purple
      lineColorExpr = "#a78bfa";
      fillOpacityExpr = 0.06;
      lineWidthExpr = 1.5;
      lineOpacityExpr = 0.7;
    } else if (src.type === "tma") {
      fillColorExpr = "#0284c7"; // Blue
      lineColorExpr = "#38bdf8";
      fillOpacityExpr = 0.08;
      lineWidthExpr = 1.6;
      lineOpacityExpr = 0.7;
    } else {
      // Procedures
      fillColorExpr = [
        "case",
        ["in", "sid", ["downcase", ["coalesce", ["get", "folder_path"], ""]]], "#22c55e", // Emerald
        ["in", "star", ["downcase", ["coalesce", ["get", "folder_path"], ""]]], "#22d3ee", // Cyan
        ["in", "iap", ["downcase", ["coalesce", ["get", "folder_path"], ""]]], "#d946ef", // Magenta
        ["in", "holding", ["downcase", ["coalesce", ["get", "folder_path"], ""]]], "#f59e0b", // Amber (matches the dedicated holding layer)
        "#22d3ee" // Default Cyans
      ] as any;
      lineColorExpr = fillColorExpr;
      fillOpacityExpr = 0.12;
      lineWidthExpr = 1.5;
      lineOpacityExpr = 0.85;
    }

    // 1. Add Fill Layer (for protection area polygons)
    const fillId = `${src.id}-fill`;
    if (!map.getLayer(fillId)) {
      map.addLayer({
        id: fillId,
        type: "fill",
        source: src.id,
        filter: isProc ? ["literal", false] : emptyFilter,
        paint: {
          "fill-color": fillColorExpr,
          "fill-opacity": fillOpacityExpr
        }
      });
    }

    // 2. Add Line Layer (for lines and polygon outlines)
    const lineId = `${src.id}-line`;
    if (!map.getLayer(lineId)) {
      map.addLayer({
        id: lineId,
        type: "line",
        source: src.id,
        filter: isProc 
          ? ["all", emptyFilter, ["==", ["geometry-type"], "LineString"]] 
          : emptyFilter,
        paint: {
          "line-color": lineColorExpr,
          "line-width": lineWidthExpr,
          "line-opacity": lineOpacityExpr
        }
      });
    }

    // 3. Add Label Layer
    const labelId = `${src.id}-label`;
    if (!map.getLayer(labelId)) {
      const isPointPlacement = src.type === "holding" || src.type === "acc" || src.type === "tma";
      map.addLayer({
        id: labelId,
        type: "symbol",
        source: src.id,
        filter: isProc 
          ? ["all", emptyFilter, ["==", ["geometry-type"], "LineString"]] 
          : emptyFilter,
        layout: {
          "symbol-placement": isPointPlacement ? "point" : "line",
          // Procedure features (SID/STAR/IAP) carry a real "procedure_name"
          // (e.g. "NUMDI") -- preferred over "name", which is the raw KML
          // leg-folder label (ARINC-424 "A-B" pair, e.g. "TIHAN-PQ704") and
          // reads as noise on the map. Non-procedure sources (airways,
          // sectors, holding) have no procedure_name, so they fall through
          // to "name"/"id" unchanged.
          "text-field": ["coalesce", ["get", "procedure_name"], ["get", "name"], ["get", "id"], ""] as any,
          "text-size": (src.type === "holding"
            ? ["interpolate", ["linear"], ["zoom"], 7, 0, 8.5, 8.5]
            : 8.5) as any,
          "text-allow-overlap": false
        },
        paint: {
          "text-color": "#ffffff",
          "text-halo-color": "#090d16",
          "text-halo-width": 2.0
        }
      });
      
      // Set zoom constraints dynamically for crisp details
      map.setLayerZoomRange(labelId, isPointPlacement ? 7.5 : 8.5, 24);
    }
  });

  // Manually add Aerodromes
  if (!map.getSource("vatm-kmz-aerodromes")) {
      map.addSource("vatm-kmz-aerodromes", { type: "geojson", data: "/static/data/vatm_kmz/vatm_aerodromes.geojson" });
  }
  const emptyFilter = ["in", ["get", "id"], ["literal", []]] as any;
  if (!map.getLayer("vatm-kmz-aerodromes-circle")) {
      map.addLayer({
          id: "vatm-kmz-aerodromes-circle",
          type: "circle",
          source: "vatm-kmz-aerodromes",
          filter: emptyFilter,
          paint: {
              "circle-radius": 4.5,
              "circle-color": "#facc15",
              "circle-stroke-color": "#020617",
              "circle-stroke-width": 1.5
          }
      });
  }
  if (!map.getLayer("vatm-kmz-aerodromes-label")) {
      map.addLayer({
          id: "vatm-kmz-aerodromes-label",
          type: "symbol",
          source: "vatm-kmz-aerodromes",
          filter: emptyFilter,
          layout: {
              "symbol-placement": "point",
              "text-field": ["coalesce", ["get", "icao"], ["slice", ["get", "name"], 0, 4]],
              "text-size": 11,
              "text-offset": [0, 1.2],
              "text-allow-overlap": false
          },
          paint: {
              "text-color": "#ffffff",
              "text-halo-color": "#000000",
              "text-halo-width": 2.0
          }
      });
  }

  // Manually add Runways
  if (!map.getSource("vatm-kmz-runways")) {
      map.addSource("vatm-kmz-runways", { type: "geojson", data: "/static/data/vatm_kmz/vatm_runways.geojson" });
  }
  if (!map.getLayer("vatm-kmz-runways-line")) {
      map.addLayer({
          id: "vatm-kmz-runways-line",
          type: "line",
          source: "vatm-kmz-runways",
          filter: emptyFilter,
          paint: {
              "line-color": "#ffffff",
              "line-width": 3.0,
              "line-opacity": 0.9
          }
      });
  }
  if (!map.getLayer("vatm-kmz-runways-label")) {
      map.addLayer({
          id: "vatm-kmz-runways-label",
          type: "symbol",
          source: "vatm-kmz-runways",
          filter: emptyFilter,
          layout: {
              "symbol-placement": "line",
              "text-field": ["get", "name"],
              "text-size": 10,
              "text-offset": [0, -1],
              "text-allow-overlap": false
          },
          paint: {
              "text-color": "#ffffff",
              "text-halo-color": "#000000",
              "text-halo-width": 2.0
          }
      });
  }
}

/**
 * Public high-performance filter updater called by the Accordion Tree selection handler.
 */

let globalActiveAirspaceIds: Set<string> = new Set();
let globalActiveProcedureIds: Set<string> = new Set();
let globalActiveAerodromeIds: Set<string> = new Set();

export function setAirspaceBoundaryIds(map: maplibregl.Map, ids: string[]): void {
    globalActiveAirspaceIds = new Set(ids);
    applyActiveFilters(map);
    // Loc da ap dung ngay o tren (khong cho mang, de bat/tat van tuc thi).
    // Song song do, hoi may chu xem tep ranh gioi co doi khong — neu co thi
    // nap lai va `setData`, de sua hinh hoc duoi dia la thay ngay, khong
    // phai F5. Xem lamMoiNguonTinhNeuDoi.
    void lamMoiNguonTinhNeuDoi(map, "vatm-kmz-acc-fir");
    void lamMoiNguonTinhNeuDoi(map, "vatm-kmz-tma-ctr");
    void lamMoiNguonTinhNeuDoi(map, "vatm-kmz-holding");
}

export function setProcedureIds(map: maplibregl.Map, ids: string[]): void {
    globalActiveProcedureIds = new Set(ids);
    applyActiveFilters(map);
}

// Gỡ 26/12 cùng `AirspaceDataPanel`: `setAerodromeIds` chỉ có `AerodromesModal`
// gọi, mà modal đó chỉ panel kia mở — cả chuỗi không ai nạp. Còn
// `updateActiveAirspaceFilters` thì chính chú thích của nó ghi "Legacy support
// for AirspaceDataPanel", và không nơi nào gọi tới.
//
// `globalActiveAerodromeIds` thì GIỮ NGUYÊN, không phải bỏ sót: nó vẫn được khôi
// phục từ `localStorage['webfts_checked_aerodromes']` mỗi lần nạp kiểu bản đồ
// (xem cuối tệp) và vẫn tham gia `applyActiveFilters`. Người dùng nào từng lưu
// một lựa chọn thì lựa chọn đó vẫn được áp; chỉ là không còn giao diện để đổi —
// và trước khi gỡ cũng đã không còn, vì panel mở modal ấy vốn đã không nạp được.

function applyActiveFilters(map: maplibregl.Map): void {
  const allActiveIds = [...Array.from(globalActiveAirspaceIds), ...Array.from(globalActiveProcedureIds), ...Array.from(globalActiveAerodromeIds)];

  console.log('[VietnamKmlAirspaceControls] applyActiveFilters called, allActiveIds=', allActiveIds);

  // We need to know all airport source IDs to update them
  const dynamicSourceIds = [
    "vatm-kmz-holding",
    "vatm-kmz-acc-fir",
    "vatm-kmz-tma-ctr",
    "vatm-kmz-aerodromes",
    "vatm-kmz-runways"
  ];

  // Find all proc sources dynamically
  const style = map.getStyle();
  if (style && style.sources) {
      Object.keys(style.sources).forEach(src => {
          if (src.startsWith("vatm-kmz-proc-") && !dynamicSourceIds.includes(src)) {
              dynamicSourceIds.push(src);
          }
      });
  }

  // Use ["match"] instead of ["in"] — more reliable across MapLibre GL JS 4.x/5.x,
  // and avoids potential type-inference issues with ["in", expr, ["literal", []]].
  const filterExpr: any = allActiveIds.length > 0
      ? ["match", ["get", "id"], allActiveIds, true, false]
      : ["literal", false];

  console.log('[VietnamKmlAirspaceControls] filterExpr=', JSON.stringify(filterExpr));

  dynamicSourceIds.forEach(srcId => {

    const isProc = srcId.startsWith("vatm-kmz-proc-");
    // Nap luoi: chi tai du lieu that khi san bay nay co phuong thuc duoc chon.
    if (isProc && allActiveIds.length > 0) {
      void napNguonPhuongThuc(map, srcId);
    }
    ["fill", "line", "circle", "label"].forEach(suffix => {
      const layerId = `${srcId}-${suffix}`;
      const layerExists = !!map.getLayer(layerId);
      if (layerExists) {
        try {
          if (isProc) {
            if (suffix === "fill") {
              map.setFilter(layerId, ["literal", false]);
            } else {
              // VUNG BAO VE mac dinh AN (24/12). KMZ chinh thuc cua VVDB mang
              // theo vung bao ve chuong ngai vat theo ICAO Doc 8168
              // (Primary/Secondary/Refined Secondary Area, Controlling
              // obstacle): 597/816 feature, tuc 73%. Moi muc bay trong vong
              // cho co mot vung rieng nen chung chong len nhau va PHU KIN
              // vong cho BQ — nguoi dung bao "vong cho VVDB sao lai nhieu o
              // the nay".
              // Day la du lieu THIET KE phuong thuc, dung cho danh gia tinh
              // khong, KHONG phai thu hien tren man hinh dieu hanh. Giu du
              // lieu (cong tac Danh gia SDVT can den) nhung an di, bat lai
              // bang nut rieng.
              const dk: any[] = [
                "all",
                filterExpr,
                ["==", ["geometry-type"], "LineString"],
              ];
              if (!hienVungBaoVe) {
                dk.push(["!=", ["get", "la_vung_bao_ve"], true]);
              }
              map.setFilter(layerId, dk as any);
            }
          } else {
            map.setFilter(layerId, filterExpr);
          }
        } catch (e) {
          console.error('[VietnamKmlAirspaceControls] setFilter error on', layerId, e);
        }
      } else if (srcId === 'vatm-kmz-acc-fir' || srcId === 'vatm-kmz-tma-ctr') {
        console.warn('[VietnamKmlAirspaceControls] layer NOT found:', layerId);
      }
    });
  });
}

function addSourceAndLayers(map: maplibregl.Map, groupKey: string, s: SourceDef): void {
  if (!map.getSource(s.id)) {
    map.addSource(s.id, { type: "geojson", data: s.data });
  }

  if (s.geom === "fill") {
    const fillId = `${s.id}-fill`;
    if (!map.getLayer(fillId)) {
      map.addLayer({
        id: fillId,
        type: "fill",
        source: s.id,
        paint: {
          "fill-color": fillColorFor(s.id),
          "fill-opacity": fillOpacityFor(s.id)
        }
      });
    }

    const lineId = `${s.id}-line`;
    if (!map.getLayer(lineId)) {
      map.addLayer({
        id: lineId,
        type: "line",
        source: s.id,
        paint: {
          "line-color": outlineColorFor(s.id),
          "line-width": outlineWidthFor(s.id),
          "line-opacity": outlineOpacityFor(s.id)
        }
      });
    }

    addLabelLayer(map, s.id, false);
  } else if (s.geom === "line") {
    const lineId = `${s.id}-line`;
    if (!map.getLayer(lineId)) {
      map.addLayer({
        id: lineId,
        type: "line",
        source: s.id,
        paint: {
          "line-color": lineColorFor(s.id),
          "line-width": lineWidthFor(s.id),
          "line-opacity": lineOpacityFor(s.id)
        }
      });
    }

    addLabelLayer(map, s.id, true);
  } else if (s.geom === "circle") {
    const circleId = `${s.id}-circle`;
    if (!map.getLayer(circleId)) {
      map.addLayer({
        id: circleId,
        type: "circle",
        source: s.id,
        paint: {
          "circle-radius": 3.2,
          "circle-color": "#facc15",
          "circle-stroke-color": "#020617",
          "circle-stroke-width": 1.2
        }
      });
    }

    addLabelLayer(map, s.id, false, true);
  }
}

function addLabelLayer(map: maplibregl.Map, sourceId: string, line = false, zoomDependent = false): void {
  const labelId = `${sourceId}-label`;
  if (map.getLayer(labelId)) return;

  map.addLayer({
    id: labelId,
    type: "symbol",
    source: sourceId,
    layout: {
      ...(line ? { "symbol-placement": "line" } : {}),
      "text-field": ["coalesce", ["get", "name"], ["get", "id"], ""],
      "text-size": zoomDependent
        ? ["interpolate", ["linear"], ["zoom"], 7, 0, 9.5, 9.5]
        : 8.5,
      "text-allow-overlap": false
    },
    paint: {
      "text-color": "#e2e8f0",
      "text-halo-color": "#090d16",
      "text-halo-width": 2.0
    }
  });
}

function ensureGroupVisibility(map: maplibregl.Map, group: GroupDef, visible: boolean): void {
  group.active = visible;

  if (visible) {
    group.sources.forEach(s => addSourceAndLayers(map, group.key, s));
  }

  group.sources.forEach(s => {
    ["fill", "line", "circle", "label"].forEach(suffix => {
      const id = `${s.id}-${suffix}`;
      if (map.getLayer(id)) {
        map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
      }
    });
  });
}

const groupButtons: Record<string, HTMLButtonElement> = {};

/** Cập nhật kiểu nút trên thanh công cụ theo trạng thái bật/tắt của nhóm. */
function syncGroupButton(group: GroupDef): void {
  const btn = groupButtons[group.key];
  if (!btn) return;
  if (group.active) {
    btn.style.background = "rgba(20,184,166,.35)";
    btn.style.borderColor = "#14b8a6";
    btn.style.boxShadow = "0 0 8px rgba(20,184,166,.3)";
  } else {
    btn.style.background = "rgba(15,23,42,.8)";
    btn.style.borderColor = "rgba(148,163,184,.25)";
    btn.style.boxShadow = "none";
  }
}

function saveGroupStates(): void {
  try {
    const activeStates: Record<string, boolean> = {};
    GROUPS.forEach(g => { activeStates[g.key] = g.active; });
    localStorage.setItem('webfts_airspace_groups', JSON.stringify(activeStates));
  } catch (e) {
    console.error("Failed to save airspace groups state", e);
  }
}

function createVatmOverlayToolbar(map: maplibregl.Map): void {
  let toolbar = document.getElementById("vatm-kmz-overlay-toolbar");
  if (toolbar) {
    return;
  }

  toolbar = document.createElement("div");
  toolbar.id = "vatm-kmz-overlay-toolbar";
  // Moved top down from 84px to 140px, and added clean styles
  toolbar.style.cssText = "position:absolute;left:12px;top:140px;z-index:10;display:flex;flex-direction:column;background:rgba(2,6,23,.78);border:1px solid rgba(148,163,184,.26);border-radius:12px;padding:9px;backdrop-filter:blur(12px);box-shadow:0 12px 36px rgba(0,0,0,0.6);transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);width:190px;overflow:hidden;";

  // Header row for collapsing
  const headerRow = document.createElement("div");
  headerRow.style.cssText = "display:flex;justify-content:space-between;align-items:center;cursor:pointer;padding-bottom:6px;border-bottom:1px solid rgba(148,163,184,.15);margin-bottom:8px;user-select:none;";

  const title = document.createElement("div");
  title.textContent = "🛰️ DỮ LIỆU KHÔNG PHẬN";
  title.style.cssText = "font:800 10px system-ui,sans-serif;color:#94a3b8;letter-spacing:0.5px;";
  headerRow.appendChild(title);

  // Chevron indicator
  const chevron = document.createElement("span");
  chevron.textContent = "▲";
  chevron.style.cssText = "font-size:9px;color:#94a3b8;transition:transform 0.3s ease;margin-left:6px;";
  headerRow.appendChild(chevron);
  
  toolbar.appendChild(headerRow);

  // Content container that holds the buttons and disclaimer
  const contentContainer = document.createElement("div");
  contentContainer.id = "vatm-kmz-overlay-content";
  contentContainer.style.cssText = "display:flex;flex-direction:column;gap:6px;transition:max-height 0.3s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.2s ease, margin 0.3s ease;max-height:380px;opacity:1;overflow:hidden;";

  const procBtn = document.createElement('button');
  procBtn.textContent = '🛫 Quản lý Phương thức';
  procBtn.style.cssText = "font:600 11.5px system-ui,sans-serif;color:#38bdf8;background:rgba(56,189,248,.15);border:1px solid rgba(56,189,248,.3);border-radius:8px;padding:6px 10px;cursor:pointer;text-align:left;transition:all 0.15s ease-in-out;width:100%;";
  procBtn.onclick = () => {
      import('../modals/ProceduresModal').then(m => m.proceduresModal.open());
  };
  contentContainer.appendChild(procBtn);

  // Công tắc chủ của KSVKL ảo. `insertBefore(..., firstChild)` chứ không phải
  // `appendChild`: nó phải nằm TRÊN CÙNG, mà các nút phía trên đã được thêm từ
  // trước đó rồi. Lý do phải lên trên cùng: ổ mây CB và bảng SUA/FUA bên dưới
  // đều phát lệnh xuống engine, nhưng engine bỏ qua sạch khi KSVKL ảo đang TẮT
  // hoặc đang ở SHADOW — trước 30/12/2026 giao diện không có chỗ nào bật nó,
  // nên hai tính năng kia im lặng không làm gì mà vẫn báo "đã gửi".
  import('./VatcEngineControl').then(m => {
    contentContainer.insertBefore(m.taoHangEngine(), contentContainer.firstChild);
    // Chèn BẤT ĐỒNG BỘ nên phải đo lại chiều cao: nếu không, bảng giữ chiều cao
    // của lúc chưa có hàng này và cắt mất mấy mục cuối.
    datChieuCaoMo();
  }).catch(e => console.error('[VietnamKmlAirspaceControls] Không nạp được công tắc KSVKL ảo', e));

  const boundBtn = document.createElement('button');
  boundBtn.textContent = '🛰️ Quản lý Phân khu';
  boundBtn.style.cssText = "font:600 11.5px system-ui,sans-serif;color:#a78bfa;background:rgba(167,139,250,.15);border:1px solid rgba(167,139,250,.3);border-radius:8px;padding:6px 10px;cursor:pointer;text-align:left;transition:all 0.15s ease-in-out;width:100%;";
  boundBtn.onclick = () => {
      import('../modals/BoundariesModal').then(m => m.boundariesModal.open());
  };
  contentContainer.appendChild(boundBtn);

  // We don't have aeroBtn anymore

  const cbBtn = document.createElement('button');
  cbBtn.textContent = '🌩 Ổ mây đối lưu (CB)';
  cbBtn.title = 'Đặt / kéo / sửa ổ mây CB — tàu bay sẽ vòng tránh';
  cbBtn.style.cssText = "font:600 11.5px system-ui,sans-serif;color:#c084fc;background:rgba(192,132,252,.15);border:1px solid rgba(192,132,252,.3);border-radius:8px;padding:6px 10px;cursor:pointer;text-align:left;transition:all 0.15s ease-in-out;width:100%;";
  cbBtn.onclick = () => {
      import('../modals/CbCloudModal').then(m => m.cbCloudModal.open());
  };
  contentContainer.appendChild(cbBtn);

  const aeroLayoutBtn = document.createElement('button');
  aeroLayoutBtn.textContent = '✈️ Sơ đồ mặt đất (Aerodrome Layout)';
  aeroLayoutBtn.style.cssText = "font:600 11.5px system-ui,sans-serif;color:#10b981;background:rgba(16,185,129,.15);border:1px solid rgba(16,185,129,.3);border-radius:8px;padding:6px 10px;cursor:pointer;text-align:left;transition:all 0.15s ease-in-out;width:100%;";
  let aeroLayoutActive = false;
  aeroLayoutBtn.onclick = () => {
      import('../modals/AerodromeLayoutModal').then(m => m.aerodromeLayoutModal.open());
  };
  contentContainer.appendChild(aeroLayoutBtn);

  GROUPS.forEach(group => {
    const btn = document.createElement("button");
    btn.textContent = group.label;
    btn.style.cssText = "font:600 11.5px system-ui,sans-serif;color:#dbeafe;background:rgba(15,23,42,.8);border:1px solid rgba(148,163,184,.25);border-radius:8px;padding:6px 10px;cursor:pointer;text-align:left;transition:all 0.15s ease-in-out;width:100%;";
    groupButtons[group.key] = btn;
    syncGroupButton(group);

    if (group.key === "routes") {
      // Đường bay: mở hộp thoại chọn từng đường bay / tất cả thay vì bật-tắt cả lớp.
      btn.title = "Chọn đường bay hiển thị";
      btn.onclick = () => {
        import('../modals/AirwaysModal').then(m => m.airwaysModal.open());
      };
    } else if (group.key === "prd") {
      // P/R/D: mở bảng SUA/FUA. Nút này KHÔNG còn chỉ bật-tắt lớp vẽ, vì trạng
      // thái thật sự quan trọng là vùng nào ĐANG HOẠT ĐỘNG (ảnh hưởng luồng
      // bay), chứ không phải vùng nào đang được tô lên bản đồ.
      btn.title = "Bảng SUA/FUA — trạng thái hoạt động khu vực quân sự";
      btn.onclick = () => {
        import('../modals/SuaFuaModal').then(m => m.suaFuaModal.open());
      };
    } else {
      btn.onclick = () => {
        ensureGroupVisibility(map, group, !group.active);
        syncGroupButton(group);
        saveGroupStates();
      };
    }
    contentContainer.appendChild(btn);
  });

  const disclaimer = document.createElement("div");
  disclaimer.innerHTML = "Dữ liệu VATM FTS<br/>Non-operational / FTS only";
  disclaimer.style.cssText = "font:500 8px system-ui,sans-serif;color:#64748b;margin-top:4px;text-align:center;padding:4px 4px 2px 4px;border-top:1px solid rgba(148,163,184,.12);line-height:1.3;";
  contentContainer.appendChild(disclaimer);

  toolbar.appendChild(contentContainer);

  /**
   * Đặt chiều cao mở bằng CHIỀU CAO THẬT của nội dung.
   *
   * Trước 30/12/2026 đây là hai hằng số khác nhau cho cùng một trạng thái: lúc
   * dựng bảng là `max-height:380px`, còn lúc bật lại sau khi co vào là `300px`.
   * Cộng với `overflow:hidden`, hệ quả là co vào rồi mở ra thì mấy mục cuối
   * BIẾN MẤT LẶNG LẼ — không thanh cuộn, không dấu hiệu gì. Thêm bất kỳ mục nào
   * vào bảng cũng làm lỗi này lộ ra, nên phải đo thay vì đoán.
   */
  const datChieuCaoMo = (): void => {
    const h = contentContainer.scrollHeight;
    // `scrollHeight` = 0 khi chưa có bố cục; lúc đó lấy mức rộng rãi còn hơn
    // kẹp nội dung về 0 làm bảng trông như rỗng.
    contentContainer.style.maxHeight = h > 0 ? `${h}px` : "600px";
  };
  requestAnimationFrame(datChieuCaoMo);

  // Toggle Collapse Logic
  let isCollapsed = false;
  headerRow.onclick = () => {
    isCollapsed = !isCollapsed;
    if (isCollapsed) {
      contentContainer.style.maxHeight = "0px";
      contentContainer.style.opacity = "0";
      contentContainer.style.margin = "0px";
      chevron.style.transform = "rotate(180deg)";
      headerRow.style.borderBottomColor = "transparent";
      headerRow.style.marginBottom = "0px";
      headerRow.style.paddingBottom = "0px";
    } else {
      datChieuCaoMo();
      contentContainer.style.opacity = "1";
      contentContainer.style.margin = "0px";
      chevron.style.transform = "rotate(0deg)";
      headerRow.style.borderBottomColor = "rgba(148,163,184,.15)";
      headerRow.style.marginBottom = "8px";
      headerRow.style.paddingBottom = "6px";
    }
  };

  const container = map.getContainer();
  container.appendChild(toolbar);
}

// Styling Helper functions
function fillColorFor(sourceId: string): string {
  if (sourceId === "vatm-kmz-prd") return "#ef4444"; // Red
  if (sourceId === "vatm-kmz-acc-fir") return "#8b5cf6"; // Purple
  if (sourceId === "vatm-kmz-tma-ctr") return "#0284c7"; // Blue
  return "#22d3ee"; // Cyan
}

function fillOpacityFor(sourceId: string): number {
  if (sourceId === "vatm-kmz-prd") return 0.15;
  if (sourceId === "vatm-kmz-acc-fir") return 0.06;
  if (sourceId === "vatm-kmz-tma-ctr") return 0.08;
  if (sourceId === "vatm-kmz-route-corridors") return 0.08;
  return 0.1;
}

function outlineColorFor(sourceId: string): string {
  if (sourceId === "vatm-kmz-prd") return "#f87171";
  if (sourceId === "vatm-kmz-acc-fir") return "#a78bfa";
  if (sourceId === "vatm-kmz-tma-ctr") return "#38bdf8";
  return "#22d3ee";
}

function outlineWidthFor(sourceId: string): number {
  if (sourceId === "vatm-kmz-prd") return 1.8;
  if (sourceId === "vatm-kmz-acc-fir") return 1.5;
  if (sourceId === "vatm-kmz-tma-ctr") return 1.6;
  return 1.2;
}

function outlineOpacityFor(sourceId: string): number {
  if (sourceId === "vatm-kmz-prd") return 0.8;
  if (sourceId === "vatm-kmz-route-corridors") return 0.4;
  return 0.7;
}

function lineColorFor(sourceId: string): string {
  return "#22d3ee"; // Cyan for ATS routes
}

function lineWidthFor(sourceId: string): number {
  if (sourceId === "vatm-kmz-ats-routes") return 1.2;
  return 1.5;
}

function lineOpacityFor(sourceId: string): number {
  if (sourceId === "vatm-kmz-ats-routes") return 0.5;
  return 0.85;
}

function applySavedSectorsAndProcedures(map: maplibregl.Map): void {
  try {
    const savedSectors = localStorage.getItem('webfts_checked_boundaries');
    if (savedSectors) {
      const parsedSectors = JSON.parse(savedSectors) as string[];
      globalActiveAirspaceIds = new Set(parsedSectors);
    } else {
      // Default to ACC Hanoi and ACC HCM
      globalActiveAirspaceIds = new Set([
        'VATM_000587', 'VATM_000588', 'VATM_000589', 'VATM_000590', 'VATM_000591',
        'VATM_000592', 'VATM_000593', 'VATM_000594', 'VATM_000595', 'VATM_000596',
        'VATM_000597', 'VATM_000598', 'VATM_000599', 'VATM_000600', 'VATM_000601',
        'VATM_000602', 'VATM_000603', 'VATM_000604', 'VATM_000605', 'VATM_000606',
        'VATM_000607', 'VATM_000608'
      ]);
    }
    
    const savedProcedures = localStorage.getItem('webfts_checked_procedures');
    if (savedProcedures) {
      const parsedProcedures = JSON.parse(savedProcedures) as string[];
      globalActiveProcedureIds = new Set(parsedProcedures);
    }

    const savedAerodromes = localStorage.getItem('webfts_checked_aerodromes');
    if (savedAerodromes) {
      const parsedAerodromes = JSON.parse(savedAerodromes) as string[];
      globalActiveAerodromeIds = new Set(parsedAerodromes);
    }
    
    applyActiveFilters(map);
  } catch (e) {
    console.error("Failed to apply saved sectors/procedures on style load", e);
  }
}
