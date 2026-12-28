export type AtwiBand =
  | "normal"
  | "watch"
  | "high"
  | "critical";

export type AtwiTaskCategory =
  | "surveillance"
  | "conflict_monitoring"
  | "coordination"
  | "communication"
  | "planning"
  | "procedure"
  | "system"
  | "airport_surface"
  | "weather"
  | "military_sua"
  | "other";

export type AtwiEvidenceLevel =
  | "assumed"
  | "local_expert"
  | "measured"
  | "validated";

export type AtwiModelStatus =
  | "draft"
  | "imported"
  | "under_review"
  | "reviewed"
  | "approved"
  | "retired";

export type AtwiModelSource =
  | "manual"
  | "excel_import"
  | "csv_import"
  | "json_import"
  | "ai_generated"
  | "expert_review"
  | "system_seed";

export interface AtwiThresholds {
  normalMax: number;
  watchMax: number;
  highMax: number;
}

export interface AtwiTaskDefinition {
  id: string;
  code: string;
  name: string;
  category: AtwiTaskCategory;
  baseEffortSec: number;
  description: string;
  evidenceLevel: AtwiEvidenceLevel;
  source?: AtwiModelSource | string;
  notes?: string;
}

export interface AtwiContextFactors {
  complexity: number;
  weather: number;
  military: number;
  coordination: number;
  airport: number;
  degraded: number;
  evidenceFactor: number;
}

export interface AtwiCoefficients {
  complexityCoeff: number;
  weatherCoeff: number;
  militaryCoeff: number;
  coordinationCoeff: number;
  airportCoeff: number;
  degradedCoeff: number;
}

export interface AtwiTaskInstance {
  id: string;
  taskDefinitionId: string;
  count: number;
  contextFactors: AtwiContextFactors;
}

export interface AtwiModelMetadata {
  version: string;
  status: AtwiModelStatus;
  source: AtwiModelSource;
  sourceFileName?: string;
  reviewStatus:
    | "not_reviewed"
    | "in_review"
    | "reviewed"
    | "approved";
  approvedForKpi: boolean;
  createdBy?: string;
  reviewedBy?: string;
  approvedBy?: string;
  createdAt: string;
  updatedAt: string;
  reviewedAt?: string | null;
  approvedAt?: string | null;
  notes?: string;
}

export interface AtwiWorkloadModel {
  id: string;
  name: string;
  description: string;
  atcoOnPosition: number;
  availableSecondsPerAtcoPerHour: number;
  coefficients: AtwiCoefficients;
  thresholds: AtwiThresholds;
  taskDefinitions: AtwiTaskDefinition[];
  metadata: AtwiModelMetadata;
}

export interface AtwiPosition {
  id: string;
  icao: string;
  name: string;
  nameEn: string;
  description: string;
  taskCodes: string[];
  atcoCount: number;
  source?: string;
  createdAt?: string;
  updatedAt?: string;
}

export interface AtwiPositionWindowResult {
  positionId: string;
  positionName: string;
  totalSeconds: number;
  availableCapacitySec: number;
  atwiPercent: number;
  band: AtwiBand;
  hasMappedTasks: boolean;
}

export interface AtwiPositionSummary {
  positionId: string;
  positionName: string;
  positionNameEn?: string;
  description: string;
  atcoCount: number;
  taskCodes: string[];
  hasMappedTasks: boolean;
  totalLocalizedLoadSec: number;
  availableCapacitySec: number;
  overallAtwiPercent: number;
  overallBand: AtwiBand;
  peakAtwiPercent: number;
  peakTimeLabel: string | null;
}

export interface AtwiCalculationInput {
  modelId: string;
  studyId?: string;
  scenarioId?: string;
  recordingId?: string;
  timeWindowStart: string;
  timeWindowEnd: string;
  taskInstances: AtwiTaskInstance[];
  controllerPositionId?: string;
  controllerPositionName?: string;
  calculationMode?: string;
}

export interface AtwiTaskResult {
  taskDefinitionId: string;
  taskCode: string;
  taskName: string;
  category: AtwiTaskCategory;
  count: number;
  baseEffortSec: number;
  localizedSingleTaskSec: number;
  totalSeconds: number;
  workloadSharePercent: number;
}

export interface AtwiCalculationResult {
  id: string;
  input: AtwiCalculationInput;
  modelId: string;
  modelName: string;
  modelVersion: string;
  modelStatus: AtwiModelStatus;
  approvedForKpi: boolean;
  totalLocalizedLoadSec: number;
  availableCapacitySec: number;
  atwiPercent: number;
  band: AtwiBand;
  taskResults: AtwiTaskResult[];
  generatedAt: string;
  disclaimer: string;
  warnings: string[];
  controllerPositionId?: string;
  controllerPositionName?: string;
  calculationMode?: string;
  durationSec?: number;
  capacityScalingMethod?: string;
}

/* ===================================================================
 * ĐÁNH GIÁ ATWI NHIỀU NGÀY — 46 cơ sở (GET /api/atwi/assessment/thang11)
 *
 * Mô hình dữ liệu này KHÁC HẲN phần đánh giá một bản ghi ở trên:
 *   - 46 cơ sở (21 sân bay + 2 ACC + 11 phân khu ACC + 6 nhánh TWR + 6 nhánh
 *     APP) chứ không phải một con số cho mỗi sân;
 *   - xếp hạng theo `mean`, KHÔNG theo `max` — xem `dinhDonLe`;
 *   - mọi ô số có thể là `null` (cơ sở không đo được). `null` ≠ 0: phải hiển
 *     thị ô TRỐNG kèm `lyDoKhongDoDuoc`, không được quy về 0.
 * =================================================================== */

/** Loại cơ sở. Dòng gộp `<ICAO>` của sân bay có tách nhánh mang `san_bay`
 *  nhưng `coNhanh = true` — KHÔNG phải đơn vị lá, không cộng với hai nhánh. */
export type AtwiUnitKind = 'san_bay' | 'san_bay_twr' | 'san_bay_app' | 'acc' | 'acc_phan_khu';

export interface AtwiAssessmentUnit {
  ma: string;
  ten: string;
  loai: AtwiUnitKind;
  /** 'TWR' | 'APP' nếu đây là một nhánh vị trí trực trong sân bay. */
  nhanh: string | null;
  /** Mã sân bay cha của nhánh (ví dụ 'VVNB' của 'VVNB-TWR'). */
  nhanh_cua: string | null;
  /** Sân bay này có tách nhánh TWR/APP → dòng này là dòng GỘP. */
  co_nhanh: boolean;
  ksvkl: number | null;

  mean: number | null;
  p95: number | null;
  max: number | null;
  muc: AtwiBand | 'KHONG DO DUOC' | null;
  /** max / mean. */
  ty_le_dinh_tb: number | null;
  /** max/mean vượt ngưỡng → đỉnh là sự kiện đơn lẻ, không phản ánh tải thường xuyên. */
  dinh_don_le: boolean;

  /** Tải tuyệt đối quy ra giờ công — đại lượng DUY NHẤT so sánh được giữa các
   *  cơ sở có biên chế khác nhau. */
  tai_gio: number | null;
  so_tau_bay: number | null;

  ksvkl_can_thiet: number | null;
  ksvkl_can_thiet_tb: number | null;
  thieu_hut_vi_tri: number | null;

  gio_dinh_utc: string | null;
  gio_dinh_vn: string | null;
  dong_thoi_dinh: number | null;
  cat_ha_dinh: number | null;

  /** Phần trăm thời gian ở từng mức tải (mẫu số lịch 288 × số ngày). */
  ty_le: Record<AtwiBand, number | null>;
  ty_le_vuot: number | null;
  so_cua_so: Record<AtwiBand | 'tong', number | null>;
  ngay_critical: number | null;
  ngay_high: number | null;
  ngay_vuot: number | null;
  so_ngay_do: number | null;
  mean_ngay_min: number | null;
  mean_ngay_max: number | null;
  dinh_ngay_min: number | null;
  dinh_ngay_max: number | null;
  ngay_dinh_cao_nhat: string | null;

  /** 24 phần tử, chỉ số = GIỜ VIỆT NAM 0..23. */
  dinh_tung_gio: (number | null)[];
  /** 24 phần tử, chỉ số = GIỜ VIỆT NAM. Tỷ lệ % cửa sổ của giờ đó vượt ngưỡng. */
  ty_le_vuot_tung_gio: (number | null)[];
  gio_vuot_thuong_xuyen: number[];
  gio_vuot_khung: string | null;

  /** Xếp theo `meta.ds_ngay`. */
  mean_theo_ngay: (number | null)[];
  dinh_theo_ngay: (number | null)[];

  nguon_ranh_gioi: string | null;
  ban_kinh_ctr_NM: number | null;
  can_xac_nhan: boolean;
  /** Khác null ⇒ cơ sở không đo được: các ô số phải để trống. */
  ly_do_khong_do_duoc: string | null;
  ma_ban_ghi: string | null;
}

export interface AtwiAssessmentMeta {
  bo_cuc: string | null;
  nhan_ky: string | null;
  so_ngay: number;
  ds_ngay: string[];
  ngay_tham_chieu: string | null;
  moc_dau: string | null;
  moc_cuoi: string | null;
  cua_so_trong_ngay: number;
  mau_so_lich: number | null;
  so_cua_so_thuc_te: number | null;
  lech_gio_vn: number;
  nguong: { normalMax?: number; watchMax?: number; highMax?: number };
  nguong_dinh_don_le: number;
  ty_le_gio_thuong_xuyen: number;
  mo_hinh: {
    id?: string; version?: string; status?: AtwiModelStatus;
    approvedForKpi?: boolean; atcoOnPosition?: number;
    availableSecondsPerAtcoPerHour?: number;
  };
  disclaimer: string | null;
  canh_bao_gop: string[];
  sinh_luc: string | null;
  nguon_bao_cao: string | null;
  so_don_vi: number;
  so_don_vi_la: number;
}

export interface AtwiAssessment {
  meta: AtwiAssessmentMeta;
  /** Nhóm biên chế: không xếp chung cơ sở 2 KSVKL với cơ sở 6 KSVKL. */
  nhom_bien_che: { ksvkl: number; ma: string[] }[];
  /** Đã xếp sẵn theo `mean` giảm dần; cơ sở không đo được nằm cuối. */
  don_vi: AtwiAssessmentUnit[];
}
