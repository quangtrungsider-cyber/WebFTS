/**
 * Trạng thái THẬT của KSVKL ảo, do engine đẩy lên.
 *
 * VÌ SAO TỒN TẠI (31/12/2026). Hàng ⚙️ KSVKL ảo trước đây chỉ hiện ĐIỀU ĐÃ
 * GỬI, vì engine không có đường nói ngược lại. Hệ quả gặp liên tiếp hai ngày:
 * khởi động lại engine xong, giao diện vẫn xanh "ĐANG PHÁT LỆNH" trong khi
 * plugin đã tắt sạch — người dùng vẽ mây, bật vùng, chạy kịch bản, rồi không
 * hiểu vì sao không có gì xảy ra. Mỗi lần chẩn ra đều phải đi đọc
 * `FTS Server/output/vatc/*.jsonl` bằng tay.
 *
 * Đường đi: plugin `ECHO VATC_STATE {...}` → cổng 11001 → `BlueSkyProxy` →
 * Socket.IO `echo` → `SocketManager` chặn lại → `CustomEvent` trên `window`.
 * Đi nhờ ECHO vì mở kênh mới nghĩa là sửa lõi BlueSky, điều đề bài cấm.
 */

/** Khớp `WebftsAtc.TIEN_TO_TRANG_THAI` phía plugin. Đổi một bên là đứt. */
export const VATC_TIEN_TO_TRANG_THAI = 'VATC_STATE ';

/** Tên `CustomEvent` phát trên `window` khi có nhịp tim mới. */
export const VATC_SU_KIEN_TRANG_THAI = 'vatc:trang-thai';

/**
 * Quá bao nhiêu mili-giây không nghe thấy gì thì coi là MẤT TÍN HIỆU.
 *
 * Plugin đẩy mỗi 2 giây (`TICK_MOI_LAN_DAY_TRANG_THAI = 2`, `update()` 1 Hz).
 * Lấy 7 s ≈ ba nhịp: đủ rộng để một lần nghẽn kênh ECHO không báo động giả,
 * đủ hẹp để người dùng biết ngay khi engine khởi động lại.
 *
 * Mốc này đo TỪ LÚC NHẬN nhịp cuối, nên khi engine chưa chạy thì nó cũng hết
 * hạn — đúng ý: "không biết" phải hiện ra khác "đang chạy".
 */
export const VATC_HAN_NHIP_MS = 7000;

/** Gói tin nhịp tim. Mọi trường đều có thể thiếu — engine cắt bớt khi cần. */
export interface TrangThaiVatc {
  /** Plugin có đang bật không. Đây là SỰ THẬT, không phải điều đã gửi. */
  bat?: boolean;
  /** `OFF` | `SHADOW` | `RULE_ONLY` | `HYBRID_AI`. */
  che_do?: string;
  san?: string;
  chc?: string;
  /** Số vòng `update()` đã chạy kể từ lần bật gần nhất. */
  tick?: number;
  /** Số vùng nguy hiểm đang bật trong sổ của engine (gồm cả ổ mây). */
  vung?: number;
  /** Trong số đó, bao nhiêu là ổ mây CB. */
  may?: number;
  loi?: number;
  loi_cuoi?: string;
}
