/* Hàm dùng chung cho màn hình Đánh giá ATWI nhiều ngày (46 cơ sở).
 *
 * KHÔNG tính lại chỉ số nào. Máy chủ trả về số đã gộp sẵn từ
 * `bao_cao_atwi_thang11.tinh()` — đúng hàm đã sinh ra bản báo cáo Word. Ở đây
 * chỉ có định dạng hiển thị, phân nhóm và phân mức theo ngưỡng của mô hình. */
import type {
  AtwiAssessment, AtwiAssessmentUnit, AtwiAssessmentMeta, AtwiBand,
} from '../../../types/atwi';

export type AtwiLoadLevel = 'low' | 'mid' | 'high' | 'over' | 'none';

export const ATWI_BANDS: AtwiBand[] = ['normal', 'watch', 'high', 'critical'];

/** Ngưỡng mặc định khớp `atwi_models.json` của mô hình Việt Nam. Chỉ dùng khi
 *  máy chủ không trả `meta.nguong` — bình thường luôn đọc từ mô hình. */
export const NGUONG_MAC_DINH = { normalMax: 60, watchMax: 75, highMax: 85 };

export const nguongCua = (meta?: AtwiAssessmentMeta | null) => ({
  normalMax: meta?.nguong?.normalMax ?? NGUONG_MAC_DINH.normalMax,
  watchMax: meta?.nguong?.watchMax ?? NGUONG_MAC_DINH.watchMax,
  highMax: meta?.nguong?.highMax ?? NGUONG_MAC_DINH.highMax,
});

/** Phân mức một giá trị ATWI theo ngưỡng của mô hình.
 *
 *  `null` trả 'none' chứ KHÔNG trả 'normal': ô trống nghĩa là không đo được,
 *  không phải tải thấp. */
export const mucCua = (
  v: number | null | undefined,
  ng: { normalMax: number; watchMax: number; highMax: number },
): AtwiBand | null => {
  if (v === null || v === undefined || Number.isNaN(v)) return null;
  if (v < ng.normalMax) return 'normal';
  if (v < ng.watchMax) return 'watch';
  if (v < ng.highMax) return 'high';
  return 'critical';
};

export const bandToLevel = (band?: string | null): AtwiLoadLevel => {
  switch (band) {
    case 'normal': return 'low';
    case 'watch': return 'mid';
    case 'high': return 'high';
    case 'critical': return 'over';
    default: return 'none';
  }
};

/** Làm tròn GIỐNG HỆT `format(x, '.{nd}f')` của Python.
 *
 *  VÌ SAO KHÔNG DÙNG `toLocaleString` (27/12/2026): bản báo cáo Word in ô
 *  "Bình thường" của ACC Hồ Chí Minh — Phân khu 3 là **93,8** còn trang web in
 *  **93,9** trên đúng cùng một con số. Nguyên nhân: giá trị là `93.85`, mà
 *  `93.85` lưu trong double thật ra là `93.849999999999994`. Python định dạng
 *  theo GIÁ TRỊ NHỊ PHÂN nên ra 93,8; `toLocaleString` của V8 lại làm tròn
 *  theo biểu diễn thập phân NGẮN NHẤT ("93.85") nên ra 93,9.
 *
 *  `toFixed` của V8 làm tròn theo giá trị nhị phân, tức trùng Python ở mọi
 *  trường hợp TRỪ số chẵn đúng nửa (0,25 → Python 0,2 vì làm tròn về chữ số
 *  chẵn, `toFixed` 0,3). Nên: dùng `toFixed`, và bắt riêng trường hợp nửa chẵn.
 *
 *  `tests/test_atwi_lam_tron_web.py` khoá sự trùng khớp này trên toàn bộ số
 *  thật của 46 cơ sở. */
const lamTronNhuPython = (v: number, nd: number): string => {
  if (!Number.isFinite(v) || Math.abs(v) >= 1e21) return v.toFixed(nd);
  const am = v < 0;
  const duong = Math.abs(v);
  // Khai triển thập phân ĐỦ DÀI của chính giá trị nhị phân. Không được thử
  // `v * 10 ** nd` rồi xem có đúng nửa không: phép nhân đó tự nó làm tròn, nên
  // `19.05 * 10` ra đúng `190.5` và một số KHÔNG phải nửa bị nhận nhầm thành
  // nửa (19,05 phải ra 19,1 vì double của nó là 19,05000000000000071).
  const mo = duong.toFixed(Math.min(100, nd + 25));
  const cham = mo.indexOf('.');
  const catTai = cham + (nd > 0 ? nd + 1 : 0);
  const duoi = mo.slice(catTai).replace('.', '');

  // Chỉ khi phần bị cắt là ĐÚNG NỬA (5 rồi toàn số 0) thì hai bên mới khác
  // nhau: JS chọn số lớn hơn, Python làm tròn về chữ số CHẴN.
  if (!/^50*$/.test(duoi)) return am ? `-${duong.toFixed(nd)}` : duong.toFixed(nd);

  const n = Number(mo.slice(0, catTai).replace('.', ''));
  const chon = n % 2 === 0 ? n : n + 1;
  const s = (chon / 10 ** nd).toFixed(nd);
  return am ? `-${s}` : s;
};

/** Số kiểu Việt Nam: dấu phẩy thập phân, dấu chấm phần nghìn.
 *  `null`/`undefined` ra '—', KHÔNG ra '0'. */
export const soVn = (v: number | null | undefined, nd = 1): string => {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  const [nguyen, le] = lamTronNhuPython(v, nd).split('.');
  const dauAm = nguyen.startsWith('-');
  const sNguyen = (dauAm ? nguyen.slice(1) : nguyen).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return `${dauAm ? '-' : ''}${sNguyen}${le ? `,${le}` : ''}`;
};

export const soNguyenVn = (v: number | null | undefined): string => {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return Math.round(v).toLocaleString('vi-VN');
};

/** Tên tiếng Việt có dấu cho ba sân mà nguồn dữ liệu chỉ có bản ASCII
 *  (AIXM ghi "VVDB - DIEN BIEN/DIEN BIEN"). KHÔNG tự gõ ra: lấy từ tài liệu
 *  trong repo — `docs/ATWI_READINESS_CHECK.md` và
 *  `docs/DO_NHAY_THOI_DIEM_HIEP_DONG.md` đã dùng các tên này.
 *  Bản Python đối ứng: `TEN_CO_DAU` trong
 *  `FTS Server/tools/ve_bieu_do_atwi_3nhom.py` — sửa một bên thì sửa cả hai. */
const TEN_CO_DAU: Record<string, string> = {
  VVCI: 'Cát Bi',
  VVDB: 'Điện Biên',
  VVVD: 'Vân Đồn',
};

/** Tên gọn để in lên nhãn biểu đồ, TUỲ theo loại đơn vị.
 *
 *  VÌ SAO PHẢI TUỲ LOẠI (đo được 28/12/2026 trên bản Python): cắt ở dấu "—"
 *  cho mọi đơn vị thì đúng với sân bay ("Đà Nẵng — Kiểm soát tiếp cận" →
 *  "Đà Nẵng") nhưng nuốt mất số phân khu của "ACC Hà Nội — Phân khu 4" —
 *  cả 11 phân khu hiện ra y hệt nhau. Chỉ nhìn ảnh mới phát hiện.
 *
 *  Tên trong cấu hình còn có đuôi " — PLC" (dòng gộp sân bay lẻ lấy tên từ
 *  vị trí trực), cũng không hợp để in. */
export const tenHienThi = (u: AtwiAssessmentUnit): string => {
  const maGoc = u.ma.split('-')[0];
  let t = (u.ten ?? u.ma).split(' (')[0].trim();
  for (const bo of [' — PLC', ' — EC', ' - PLC', ' - EC']) t = t.split(bo).join('');
  if (u.loai === 'acc_phan_khu') return t;   // GIỮ "ACC Hà Nội — Phân khu 4"
  if (t.includes('—')) t = t.split('—')[0].trim();
  return `${(TEN_CO_DAU[maGoc] ?? t).trim()} (${maGoc})`;
};

/** Giờ UTC tương ứng với một giờ Việt Nam (mảng 24 phần tử đánh theo giờ VN). */
export const gioUtcCua = (gioVn: number, lech = 7): number => ((gioVn - lech) % 24 + 24) % 24;

export const hai = (n: number): string => String(n).padStart(2, '0');

/** 'YYYY-MM-DD' → 'DD/MM'. */
export const ngayNgan = (iso: string): string =>
  (iso || '').length >= 10 ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}` : iso;

/** '2026-11-06 18:55:10 +07' → '06/11 18:55'. */
export const mocNgan = (s: string | null | undefined): string => {
  if (!s) return '—';
  const m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/.exec(s);
  return m ? `${m[3]}/${m[2]} ${m[4]}:${m[5]}` : s;
};

export interface AtwiUnitGroup {
  /** Khóa ổn định để làm React key và để mở/đóng nhóm. */
  id: string;
  /** Nhãn đã dịch sẵn do nơi gọi truyền vào. */
  nhan: string;
  ghiChu?: string;
  rows: AtwiAssessmentUnit[];
}

const theoMean = (a: AtwiAssessmentUnit, b: AtwiAssessmentUnit) =>
  (a.mean === null ? 1 : 0) - (b.mean === null ? 1 : 0)
  || (b.mean ?? 0) - (a.mean ?? 0)
  || (b.p95 ?? 0) - (a.p95 ?? 0)
  || (b.max ?? 0) - (a.max ?? 0);

/** Xếp theo ATWI TRUNG BÌNH giảm dần.
 *
 *  KHÔNG xếp theo đỉnh. Lý do đã đo được: sức chứa một cửa sổ 5 phút ở nhóm
 *  biên chế nhỏ nhất chỉ là 600 giây công, nên MỘT tàu bay duy nhất đã đẩy đỉnh
 *  lên hàng chục phần trăm — xếp theo đỉnh thì Liên Khương (1.126 chuyến) đứng
 *  trên Đà Nẵng (7.421 chuyến). */
export const xepTheoMean = (rows: AtwiAssessmentUnit[]): AtwiAssessmentUnit[] =>
  [...rows].sort(theoMean);

/** Các đơn vị ACC: 2 trung tâm + 11 phân khu. */
export const nhomAcc = (d: AtwiAssessment): AtwiAssessmentUnit[] =>
  xepTheoMean(d.don_vi.filter(u => u.loai === 'acc' || u.loai === 'acc_phan_khu'));

/** 12 nhánh vị trí trực TWR/APP. */
export const nhomNhanh = (d: AtwiAssessment): AtwiAssessmentUnit[] =>
  xepTheoMean(d.don_vi.filter(u => !!u.nhanh));

/** Nhánh của một sân bay, TWR trước APP. */
export const nhanhCua = (d: AtwiAssessment, ma: string): AtwiAssessmentUnit[] =>
  d.don_vi.filter(u => u.nhanh_cua === ma)
    .sort((a, b) => (a.nhanh === 'TWR' ? 0 : 1) - (b.nhanh === 'TWR' ? 0 : 1));

/** 21 sân bay tách theo NHÓM BIÊN CHẾ, biên chế lớn trước.
 *
 *  Vì sao phải tách: ATWI là tỷ lệ phần trăm trên sức chứa RIÊNG của từng cơ
 *  sở, nên mẫu số chênh đúng 3 lần giữa cơ sở 6 KSVKL và cơ sở 2 KSVKL. Xếp
 *  chung một bảng thì hai cột phần trăm không so sánh được với nhau. */
export const nhomSanBayTheoBienChe = (
  d: AtwiAssessment,
  nhan: (ksvkl: number, soSan: number) => string,
): AtwiUnitGroup[] => {
  const sanBay = d.don_vi.filter(u => u.loai === 'san_bay');
  const theoKsv = new Map<number, AtwiAssessmentUnit[]>();
  for (const u of sanBay) {
    const k = u.ksvkl ?? 0;
    const ds = theoKsv.get(k);
    if (ds) ds.push(u); else theoKsv.set(k, [u]);
  }
  return [...theoKsv.entries()]
    .sort((a, b) => b[0] - a[0])
    .map(([ksvkl, rows]) => ({
      id: `ksvkl-${ksvkl}`,
      nhan: nhan(ksvkl, rows.length),
      rows: xepTheoMean(rows),
    }));
};

/** Cơ sở có ít nhất một cửa sổ ở mức Nguy cấp trong cả kỳ. */
export const coNguyCap = (u: AtwiAssessmentUnit): boolean =>
  (u.so_cua_so?.critical ?? 0) > 0;
