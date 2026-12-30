/**
 * Ổ mây đối lưu (CB) — vẽ lên bản đồ, đặt bằng cú nhấp, DỜI BẰNG CÁCH KÉO.
 *
 * Phát ba lệnh đã có sẵn phía engine: `VATC_CB_ADD` / `VATC_CB_MOVE` /
 * `VATC_CB_DEL`. Ổ mây vào CÙNG MỘT SỔ với vùng P/R/D (`hazard_manager`) nên
 * khe hẹp giữa một ổ mây và một vùng cấm kề bên tự động bị coi là bịt.
 *
 * CHỈ PHÁT `MOVE` KHI THẢ CHUỘT — KHÔNG PHÁT TRONG LÚC KÉO
 * --------------------------------------------------------
 * Đây là hàng rào THỨ NHẤT cho đúng tình huống người dùng nêu 28/12/2026:
 * *"tránh trường hợp bạn chỉ kéo lướt ổ mây ngang qua đường băng để đặt sang
 * chỗ khác mà hệ thống đã vội đảo đầu CHC"*. Kéo một ổ mây từ A sang B thì trên
 * đường đi nó quét qua đủ thứ — trục tiếp cận, khu chờ, mạch bay. Nếu giao diện
 * phát `MOVE` theo từng `pointermove` thì engine thấy hàng trăm vị trí trung
 * gian và CT4 phải tự lọc hết.
 *
 * Giữ vị trí trung gian HOÀN TOÀN trong trình duyệt thì engine chỉ biết đúng
 * điểm đặt cuối. Hàng rào thứ hai (`weather_swing.GIAY_CHAN_TOI_THIEU` = 10 s
 * chắn liên tục) vẫn còn nguyên cho trường hợp người dùng đặt hẳn ổ mây lên
 * trục rồi mới nhấc đi.
 *
 * GIAO DIỆN KHÔNG ĐỌC ĐƯỢC SỔ VÙNG
 * ---------------------------------
 * Engine không có API trả trạng thái sổ vùng về, nên danh sách ở đây là bản
 * GIAO DIỆN TỰ GIỮ (giống `SuaFuaModal`). Hệ quả phải nói rõ: gõ thẳng
 * `VATC_CB_ADD` trong Console thì bản đồ KHÔNG biết, và `VATC_ON`/`RESET` xoá
 * sổ phía engine trong khi giao diện vẫn vẽ. Nút "Đồng bộ lại" phát lại toàn bộ
 * danh sách để kéo hai bên về cùng một trạng thái.
 *
 * VATM FTS / Decision-support / Non-operational.
 */
import type maplibregl from "maplibre-gl";
import circle from "@turf/circle";
import { logger } from "../../utils/Logger";

const SRC = "webfts-cb-clouds";
const LAYER_DEM = `${SRC}-dem`;      // biên đệm (vùng ngoài)
const LAYER_LOI = `${SRC}-loi`;      // lõi ổ mây
const LAYER_VIEN = `${SRC}-vien`;
const LAYER_NHAN = `${SRC}-nhan`;

/** NM → km, cho `@turf/circle`. */
const KM_MOI_NM = 1.852;

/** Bước vẽ đường tròn. 64 đủ mượt ở mọi mức thu phóng dùng trong radar. */
const BUOC_TRON = 64;

/** Mặc định khi đặt một ổ mây mới — khớp mặc định của `VATC_CB_ADD`. */
const MAC_DINH = { banKinhNm: 8, tranFl: 380, sanFt: 2000, demNm: 5, mucDo: "SEVERE" };

const STORAGE_KEY = "webfts_cb_clouds";

interface OMay {
  ma: string;
  lat: number;
  lon: number;
  banKinhNm: number;
  tranFl: number;
  sanFt: number;
  demNm: number;
  mucDo: string;
}

let map: maplibregl.Map | null = null;
let danhSach: OMay[] = [];
let demTang = 0;
/** Đang chờ người dùng nhấp lên bản đồ để đặt ổ mây mới. */
let chePlaceDangBat = false;
/** Mã ổ mây đang bị kéo; rỗng = không kéo. */
let dangKeo = "";

function phat(cmd: string): void {
  if (!window.app?.sendCommand) {
    logger.warn("CbCloudLayer", `Chưa nối engine, không gửi được: ${cmd}`);
    return;
  }
  window.app.sendCommand(cmd);
  logger.info("CbCloudLayer", cmd);
}

function luu(): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(danhSach));
  } catch (e) {
    logger.error("CbCloudLayer", "Không lưu được danh sách ổ mây", e);
  }
}

function doc(): void {
  try {
    const s = localStorage.getItem(STORAGE_KEY);
    if (s) danhSach = JSON.parse(s) as OMay[];
  } catch (e) {
    logger.error("CbCloudLayer", "Không đọc được danh sách ổ mây đã lưu", e);
  }
}

function maMoi(): string {
  // Tránh trùng với mã đang có, kể cả sau khi đọc lại từ localStorage.
  do {
    demTang += 1;
  } while (danhSach.some(o => o.ma === `CB-${String(demTang).padStart(2, "0")}`));
  return `CB-${String(demTang).padStart(2, "0")}`;
}

/** Hai vòng tròn cho mỗi ổ mây: lõi và lõi+đệm. */
function duLieu(): GeoJSON.FeatureCollection {
  const fs: GeoJSON.Feature[] = [];
  danhSach.forEach(o => {
    const loi = circle([o.lon, o.lat], o.banKinhNm * KM_MOI_NM, {
      steps: BUOC_TRON, units: "kilometers",
    });
    loi.properties = { ma: o.ma, vai_tro: "loi", dang_keo: o.ma === dangKeo };
    fs.push(loi);
    const dem = circle([o.lon, o.lat], (o.banKinhNm + o.demNm) * KM_MOI_NM, {
      steps: BUOC_TRON, units: "kilometers",
    });
    dem.properties = { ma: o.ma, vai_tro: "dem" };
    fs.push(dem);
    fs.push({
      type: "Feature",
      geometry: { type: "Point", coordinates: [o.lon, o.lat] },
      properties: {
        ma: o.ma, vai_tro: "tam",
        nhan: `${o.ma}  ${o.banKinhNm}+${o.demNm} NM  ${o.sanFt}–FL${o.tranFl}`,
      },
    });
  });
  return { type: "FeatureCollection", features: fs };
}

function ve(): void {
  if (!map) return;
  const src = map.getSource(SRC) as maplibregl.GeoJSONSource | undefined;
  if (src) {
    src.setData(duLieu() as never);
    return;
  }
  map.addSource(SRC, { type: "geojson", data: duLieu() as never });

  // Biên đệm vẽ TRƯỚC (nằm dưới) để lõi nổi lên trên.
  map.addLayer({
    id: LAYER_DEM, type: "fill", source: SRC,
    filter: ["==", ["get", "vai_tro"], "dem"],
    paint: { "fill-color": "#a855f7", "fill-opacity": 0.12 },
  });
  map.addLayer({
    id: LAYER_LOI, type: "fill", source: SRC,
    filter: ["==", ["get", "vai_tro"], "loi"],
    paint: {
      "fill-color": "#c084fc",
      "fill-opacity": ["case", ["get", "dang_keo"], 0.55, 0.32],
    },
  });
  map.addLayer({
    id: LAYER_VIEN, type: "line", source: SRC,
    filter: ["==", ["get", "vai_tro"], "loi"],
    paint: { "line-color": "#e9d5ff", "line-width": 2 },
  });
  map.addLayer({
    id: LAYER_NHAN, type: "symbol", source: SRC,
    filter: ["==", ["get", "vai_tro"], "tam"],
    layout: {
      "text-field": ["get", "nhan"],
      "text-size": 11,
      "text-offset": [0, 0.6],
      "text-allow-overlap": false,
    },
    paint: { "text-color": "#f3e8ff", "text-halo-color": "#1e1b4b", "text-halo-width": 1.5 },
  });

  noiSuKien();
}

// ---------------------------------------------------------------------------
// Tương tác: nhấp để đặt, kéo để dời
// ---------------------------------------------------------------------------

function noiSuKien(): void {
  if (!map) return;

  map.on("click", (e) => {
    if (!chePlaceDangBat) return;
    chePlaceDangBat = false;
    if (map) map.getCanvas().style.cursor = "";
    them(e.lngLat.lat, e.lngLat.lng);
  });

  // Con trỏ đổi hình khi rê lên ổ mây — tín hiệu "kéo được".
  map.on("mouseenter", LAYER_LOI, () => {
    if (map && !chePlaceDangBat) map.getCanvas().style.cursor = "move";
  });
  map.on("mouseleave", LAYER_LOI, () => {
    if (map && !dangKeo && !chePlaceDangBat) map.getCanvas().style.cursor = "";
  });

  map.on("mousedown", LAYER_LOI, (e) => {
    if (chePlaceDangBat) return;
    const ma = e.features?.[0]?.properties?.ma;
    if (typeof ma !== "string") return;
    // Chặn map pan: nếu không, kéo ổ mây sẽ kéo cả bản đồ theo.
    e.preventDefault();
    dangKeo = ma;
    if (map) {
      map.getCanvas().style.cursor = "grabbing";
      map.on("mousemove", keo);
      map.once("mouseup", tha);
    }
  });
}

function keo(e: maplibregl.MapMouseEvent): void {
  if (!dangKeo) return;
  const o = danhSach.find(x => x.ma === dangKeo);
  if (!o) return;
  o.lat = e.lngLat.lat;
  o.lon = e.lngLat.lng;
  // CHỈ vẽ lại, KHÔNG phát lệnh — xem ghi chú đầu tệp.
  ve();
}

function tha(): void {
  if (!map || !dangKeo) return;
  const ma = dangKeo;
  dangKeo = "";
  map.off("mousemove", keo);
  map.getCanvas().style.cursor = "";
  const o = danhSach.find(x => x.ma === ma);
  if (!o) return;
  luu();
  ve();
  // Một lệnh DUY NHẤT cho cả thao tác kéo, phát lúc THẢ.
  phat(`VATC_CB_MOVE ${o.ma},${o.lat.toFixed(5)},${o.lon.toFixed(5)}`);
}

// ---------------------------------------------------------------------------
// API cho thanh công cụ / hộp thoại
// ---------------------------------------------------------------------------

export function installCbCloudLayer(m: maplibregl.Map): void {
  map = m;
  doc();
  ve();
}

/** Bật chế độ "nhấp lên bản đồ để đặt ổ mây". Nhấp lần nữa để huỷ. */
export function batChePlace(bat?: boolean): boolean {
  chePlaceDangBat = bat === undefined ? !chePlaceDangBat : bat;
  if (map) map.getCanvas().style.cursor = chePlaceDangBat ? "crosshair" : "";
  return chePlaceDangBat;
}

export function them(lat: number, lon: number, tuy?: Partial<OMay>): OMay {
  const o: OMay = {
    ma: tuy?.ma ?? maMoi(),
    lat, lon,
    banKinhNm: tuy?.banKinhNm ?? MAC_DINH.banKinhNm,
    tranFl: tuy?.tranFl ?? MAC_DINH.tranFl,
    sanFt: tuy?.sanFt ?? MAC_DINH.sanFt,
    demNm: tuy?.demNm ?? MAC_DINH.demNm,
    mucDo: tuy?.mucDo ?? MAC_DINH.mucDo,
  };
  danhSach = danhSach.filter(x => x.ma !== o.ma).concat(o);
  luu();
  ve();
  phatAdd(o);
  return o;
}

function phatAdd(o: OMay): void {
  phat(
    `VATC_CB_ADD ${o.ma},${o.lat.toFixed(5)},${o.lon.toFixed(5)},${o.banKinhNm},`
    + `${o.tranFl},${o.sanFt},${o.demNm},${o.mucDo}`,
  );
}

/** Đổi thông số một ổ mây đang có (bán kính / trần / sàn / đệm / mức độ). */
export function sua(ma: string, thay: Partial<OMay>): void {
  const o = danhSach.find(x => x.ma === ma);
  if (!o) return;
  Object.assign(o, thay);
  luu();
  ve();
  // `VATC_CB_ADD` vừa thêm vừa CẬP NHẬT nên dùng lại được cho việc sửa;
  // `VATC_CB_MOVE` chỉ đổi được vị trí và bán kính.
  phatAdd(o);
}

export function xoa(ma: string): void {
  danhSach = danhSach.filter(x => x.ma !== ma);
  luu();
  ve();
  phat(`VATC_CB_DEL ${ma}`);
}

export function xoaTatCa(): void {
  if (danhSach.length === 0) return;
  danhSach = [];
  luu();
  ve();
  phat("VATC_CB_DEL ALL");
}

/**
 * Phát lại TOÀN BỘ danh sách xuống engine.
 *
 * Cần vì giao diện không đọc được sổ vùng: sau `VATC_ON` hoặc `RESET` thì sổ
 * phía engine rỗng trong khi bản đồ vẫn vẽ. Gọi hàm này kéo hai bên về cùng một
 * trạng thái mà không phải đặt lại từng ổ bằng tay.
 */
export function dongBoLai(): number {
  danhSach.forEach(phatAdd);
  return danhSach.length;
}

export function danhSachOMay(): readonly OMay[] {
  return danhSach;
}

export function dangODangPlace(): boolean {
  return chePlaceDangBat;
}
