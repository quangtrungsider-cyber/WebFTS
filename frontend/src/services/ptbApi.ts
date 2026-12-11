/* Client cho REST /api/ptb/* (WebATM/server/ptb_api.py): lớp dữ liệu PTB chuẩn
 * (FTS Server/data/ptb, schema ptb_canonical 1.0) qua resolver base + SUP.
 *
 * Đây là nguồn AIP có cấu trúc (chuỗi chặng theo thứ tự, ràng buộc độ cao / tốc độ
 * giữ nguyên dấu AIP) cho trang Tuyến bay SID/STAR. Tên trường phía API giữ nguyên
 * (snake_case, tiếng Việt không dấu) để khớp tài liệu README của lớp dữ liệu. */

export type PtbKind = 'SID' | 'STAR' | 'IAP';
export type PtbAltType = 'AT' | 'AT_OR_ABOVE' | 'AT_OR_BELOW' | 'BETWEEN';

export interface PtbQuantity { value: number; unit: string }

export interface PtbAltConstraint {
  type: PtbAltType;
  lower_ft: number | null;
  upper_ft: number | null;
  src?: { lower?: PtbQuantity | null; upper?: PtbQuantity | null } | null;
  raw?: string | null;
}

export interface PtbSpeedConstraint {
  type: 'AT_OR_BELOW' | 'AT' | 'AT_OR_ABOVE';
  kt: number | null;
  src?: PtbQuantity | null;
  raw?: string | null;
  /** Chỉ vòng chờ: điều kiện mức bay ("-390 ≤ FL140"). */
  when?: { fl_op: string; fl: number } | null;
}

export interface PtbLeg {
  seq: number | null;
  path_terminator: string | null;
  fix: string | null;
  fix_role: string | null;
  flyover: boolean;
  course_mag: number | null;
  course_true: number | null;
  dist_km: number | null;
  dist_nm: number | null;
  turn: string | null;
  alt: PtbAltConstraint | null;
  speed: PtbSpeedConstraint | null;
  vpa_deg: number | null;
  tch_m: number | null;
  climb_gradient_pct: number | null;
  descent_gradient_pct: number | null;
  nav_spec: string | null;
  can_xac_nhan?: boolean;
  ly_do?: string | null;
  raw?: Record<string, string | null>;
}

export interface PtbSegment {
  name: string | null;
  role: string | null;
  legs: PtbLeg[];
}

export interface PtbSource {
  doc?: string | null;
  method?: string | null;
  pages?: string[];
  code?: string | null;
  chart_date?: string | null;
  chart_title?: string | null;
}

export interface PtbProcedureSummary {
  id: string;
  kind: PtbKind;
  name: string;
  runways: string[];
  category: string | null;
  nav_spec: string | null;
  status: string | null;
  segments: number;
  legs: number;
  legs_alt: number;
  legs_speed: number;
  can_xac_nhan: boolean;
  source: PtbSource | null;
  lineage?: { layer_id: string; kind: string } | null;
}

export interface PtbProcedure extends Omit<PtbProcedureSummary, 'segments' | 'legs' | 'legs_alt' | 'legs_speed'> {
  segments: PtbSegment[];
  notes?: string | null;
}

export interface PtbHolding {
  id: string;
  fix: string;
  inbound_mag: number | null;
  inbound_true: number | null;
  turn: 'L' | 'R' | null;
  leg_time_min: { value: number; when?: { fl_op: string; fl: number } | null }[];
  leg_dist_km: { value: number; when?: { fl_op: string; fl: number } | null }[];
  alt: PtbAltConstraint | null;
  speed: PtbSpeedConstraint[];
  nav_spec: string | null;
  procedures: string[];
  source: PtbSource | null;
  can_xac_nhan: boolean;
  ly_do?: string | null;
}

export interface PtbHoldingFix { lat: number; lon: number; src: 'AIP' | 'hien_thi'; can_xac_nhan: boolean }

export interface PtbAirport {
  icao: string;
  date: string;
  layers: string[];
  procedures: PtbProcedureSummary[];
  withdrawn: PtbProcedureSummary[];
  holdings: PtbHolding[];
  waypoints: number;
  /** Có từ 2026-12-11; client cũ không đọc. */
  holding_fixes?: Record<string, PtbHoldingFix>;
}

/** Một điểm trong `targets.diem` của ptb_targets.diem_cua_ptb: tọa độ + cửa sổ AIP + mục tiêu engine. */
export interface PtbTargetPoint {
  seq: number | null;
  doan: string | null;
  vai_tro_doan: string | null;
  huong: 'len' | 'xuong';
  ten: string;
  fix_role: string | null;
  path_terminator: string | null;
  flyover: boolean;
  lat: number | null;
  lon: number | null;
  toa_do_nguon: 'AIP' | 'nguong_chc' | 'hien_thi' | null;
  alt_type: PtbAltType | null;
  lower_ft: number | null;
  upper_ft: number | null;
  alt_raw: string | null;
  spd_aip_kt: number | null;
  speed_type: string | null;
  speed_raw: string | null;
  can_xac_nhan: boolean;
  ly_do: string | null;
  alt_ft: number | null;
  alt_bien: 'AT' | 'lower' | 'upper' | 'giua' | null;
  du_tru_ft: number | null;
  spd_kt: number | null;
  spd_nguon: string | null;
}

export interface PtbTargets {
  id: string;
  kind: PtbKind;
  chinh_sach: string;
  tham_so: Record<string, number>;
  diem: PtbTargetPoint[];
  bo_qua: { seq: number | null; path_terminator: string | null; doan: string | null; ly_do: string }[];
  thong_ke: Record<string, number>;
}

export interface PtbProcedureDetail {
  date: string;
  layers: string[];
  procedure: PtbProcedure;
  targets: PtbTargets;
}

/** Một hàng bảng = một chặng AIP, ghép với điểm mục tiêu cùng thứ tự (nếu chặng có fix). */
export interface PtbLegRow {
  idx: number;
  segment: PtbSegment;
  leg: PtbLeg;
  point: PtbTargetPoint | null;
}

const API_BASE = '/api/ptb';

async function getJson<T>(url: string, what: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error((data as { error?: string }).error || `Failed to load ${what}`);
  }
  return res.json() as Promise<T>;
}

let airportsCache: Promise<string[]> | null = null;

export const ptbApi = {
  /** ICAO có dữ liệu PTB chuẩn (base hoặc SUP), đã sắp xếp. Lỗi quyền / mạng → []. */
  listAirports: (): Promise<string[]> => {
    if (!airportsCache) {
      airportsCache = getJson<{ airports: { icao: string }[] }>(`${API_BASE}/airports`, 'PTB airports')
        .then(d => d.airports.map(a => a.icao).sort())
        .catch(() => { airportsCache = null; return []; });
    }
    return airportsCache;
  },

  /** Tập hiệu lực của một sân bay tại `date` (mặc định hôm nay UTC phía server). */
  getAirport: (icao: string, date?: string): Promise<PtbAirport> =>
    getJson<PtbAirport>(`${API_BASE}/${icao}${date ? `?date=${date}` : ''}`, `PTB data for ${icao}`),

  getProcedure: (icao: string, kind: PtbKind, name: string, date?: string): Promise<PtbProcedureDetail> =>
    getJson<PtbProcedureDetail>(
      `${API_BASE}/${icao}/procedures/${kind}/${encodeURIComponent(name)}${date ? `?date=${date}` : ''}`,
      `PTB procedure ${kind} ${name} of ${icao}`,
    ),

  /** Ghép chặng ↔ điểm mục tiêu. diem_cua_ptb đẩy đúng một điểm cho mỗi chặng có fix,
   * theo thứ tự đoạn/chặng của tệp, nên ghép theo thứ tự và đối chiếu lại tên fix. */
  legRows: (detail: PtbProcedureDetail): PtbLegRow[] => {
    const points = [...detail.targets.diem];
    const rows: PtbLegRow[] = [];
    detail.procedure.segments.forEach(segment => {
      segment.legs.forEach(leg => {
        let point: PtbTargetPoint | null = null;
        if (leg.fix) {
          const next = points[0];
          if (next && next.ten === leg.fix) point = points.shift() ?? null;
        }
        rows.push({ idx: rows.length + 1, segment, leg, point });
      });
    });
    return rows;
  },
};

/* ---------- Định dạng ràng buộc (giữ dấu AIP) ---------- */

const fmtFt = (v: number | null | undefined) => (v == null ? '—' : `${v.toLocaleString()} ft`);

/** "≥ 3 937 ft", "≤ 8 038 ft", "= 3 000 ft", "6 070 – 8 038 ft". */
export function formatAlt(alt: { type: PtbAltType | null; lower_ft: number | null; upper_ft: number | null } | null | undefined): string | null {
  if (!alt || !alt.type) return null;
  switch (alt.type) {
    case 'AT': return `= ${fmtFt(alt.lower_ft ?? alt.upper_ft)}`;
    case 'AT_OR_ABOVE': return `≥ ${fmtFt(alt.lower_ft)}`;
    case 'AT_OR_BELOW': return `≤ ${fmtFt(alt.upper_ft)}`;
    case 'BETWEEN': return `${alt.lower_ft?.toLocaleString() ?? '—'} – ${fmtFt(alt.upper_ft)}`;
    default: return null;
  }
}

/** Chuỗi AIP gốc kèm đơn vị bản in ("+1200 m", "-FL130 +2750 m", "-425 km/h"). */
export function formatAltRaw(alt: PtbAltConstraint | null | undefined): string | null {
  if (!alt?.raw) return null;
  const unit = alt.src?.lower?.unit ?? alt.src?.upper?.unit ?? null;
  return unit && unit !== 'FL' ? `${alt.raw} ${unit}` : alt.raw;
}

export function formatSpeed(speed: { type: string | null; kt: number | null } | null | undefined): string | null {
  if (!speed || speed.kt == null) return null;
  const sign = speed.type === 'AT_OR_BELOW' ? '≤' : speed.type === 'AT_OR_ABOVE' ? '≥' : '=';
  return `${sign} ${speed.kt} kt`;
}

export function formatSpeedRaw(speed: PtbSpeedConstraint | null | undefined): string | null {
  if (!speed?.raw) return null;
  return speed.src?.unit && speed.src.unit !== 'kt' ? `${speed.raw} ${speed.src.unit}` : speed.raw;
}

/** Điều kiện mức bay của vòng chờ: {fl_op: "<=", fl: 140} → "≤ FL140". */
export function formatWhen(when: { fl_op: string; fl: number } | null | undefined): string {
  if (!when) return '';
  const op = when.fl_op === '<=' ? '≤' : when.fl_op === '>=' ? '≥' : when.fl_op;
  return `${op} FL${when.fl}`;
}

/** Chuẩn hóa tên để tìm hình học KMZ cùng tên trong procedures_index.json
 * (quy tắc R1/R6/R9 của alias_ten_ptb.json: hoa, gộp khoảng trắng, bỏ "RWY", tách chữ-số). */
export function normalizeProcName(name: string): string {
  return name
    .toUpperCase()
    .replace(/[​]/g, '')
    .replace(/\bRWY\s*/g, '')
    .replace(/([A-Z])(\d)/g, '$1 $2')
    .replace(/\s+/g, ' ')
    .trim();
}
