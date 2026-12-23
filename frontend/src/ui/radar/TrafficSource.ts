/**
 * Nguồn dữ liệu trừu tượng cho buồng ra-đa.
 *
 * Đây là điểm tách then chốt của module huấn luyện: phần KẾT XUẤT (vẽ vệt, nhãn,
 * vector tốc độ, vệt lịch sử, vòng cự ly) không được biết dữ liệu từ đâu tới.
 * Trang Mô phỏng trực tiếp đẩy dữ liệu qua Socket.IO vào `StateManager`; phiên
 * huấn luyện thăm dò `/api/training/traffic` trên node Vatm-Engine thứ hai. Hai
 * đường ống đó KHÔNG được trộn — nhưng chúng hoàn toàn có thể dùng chung một bộ
 * kết xuất, miễn là quy về cùng một kiểu vệt đã chuẩn hoá.
 *
 * Quy ước đơn vị (quan trọng — hai nguồn hiện dùng hai hệ khác nhau):
 *   - `AircraftData` của nền fast-time là hệ SI: độ cao **mét**, tốc độ **m/s**.
 *   - `/api/training/traffic` đã quy đổi sẵn ở máy chủ: **ft** và **kt**.
 * Vì thế `RadarTrack` chốt hẳn đơn vị hàng không (ft / kt / ft-per-min) và mỗi
 * adapter tự quy đổi khi vào. Không có chỗ nào trong lớp kết xuất được phép đoán
 * đơn vị.
 */

/** Một vệt ra-đa đã chuẩn hoá, độc lập với nguồn sinh ra nó. */
export interface RadarTrack {
    /** Số hiệu tàu bay — khoá định danh vệt. */
    callsign: string;
    lat: number;
    lon: number;
    /** Độ cao so với mực nước biển, **feet**. `null` khi nguồn không có. */
    altitudeFt: number | null;
    /** Tốc độ đối đất, **knot**. `null` khi nguồn không có. */
    groundSpeedKt: number | null;
    /** Vệt bay, **độ** [0..360) tính từ Bắc thật. `null` khi nguồn không có. */
    trackDeg: number | null;
    /** Tốc độ leo/hạ, **ft/phút**. `null` khi nguồn không phát trường này. */
    verticalSpeedFpm: number | null;
    /** Mã ICAO loại tàu bay. */
    actype: string | null;
    /** Đang trong xung đột (nguồn nào không tính xung đột thì để `false`). */
    inConflict: boolean;
}

/**
 * Một cặp tàu bay được dự báo vi phạm phân cách.
 *
 * Mọi con số ở đây do **máy chủ** tính (`WebATM/training/conflict.py`), lớp kết
 * xuất chỉ vẽ lại. Xem ghi chú đầu tệp Python đó về lý do: một nguồn sự thật cho
 * cả băng cảnh báo, bảng strip và đường nối trên màn hình; và vì hình học CPA là
 * thứ sai lặng lẽ nên nó phải nằm ở chỗ có bộ test.
 */
export interface RadarConflict {
    first: string;
    second: string;
    /** Giây tới điểm tiếp cận gần nhất. Âm = đã qua CPA. */
    tcpa_s: number;
    /** Cự ly ngang tại điểm tiếp cận gần nhất, hải lý. */
    dcpa_nm: number;
    /** Cự ly ngang hiện tại, hải lý. */
    distance_nm: number;
    /** Chênh mực bay hiện tại, bộ. */
    vertical_sep_ft: number;
    /** Giây tới lúc bắt đầu vi phạm cả hai chiều. */
    time_to_violation_s: number;
    /** `true` khi phân cách ĐANG bị vi phạm, không còn là dự báo. */
    is_violation: boolean;
    first_lat: number;
    first_lon: number;
    second_lat: number;
    second_lon: number;
}

/** Một lát cắt tức thời của toàn bộ không lưu đang theo dõi. */
export interface RadarSnapshot {
    tracks: RadarTrack[];
    /**
     * Cặp xung đột do máy chủ dự báo.
     *
     * Nguồn nào không tính xung đột thì để mảng rỗng — **không** để `undefined`,
     * để lớp vẽ không phải kiểm `?? []` ở mọi chỗ dùng.
     */
    conflicts: RadarConflict[];
    /** Thời gian mô phỏng, giây. */
    simTime: number | null;
    /** Hệ số tốc độ mô phỏng (1.0 = thời gian thực). */
    simSpeed: number | null;
    /**
     * Mốc nhận ở trình duyệt, ms (`Date.now()`).
     *
     * Vệt lịch sử lấy mốc theo `simTime` khi nguồn có, vì mô phỏng chạy nhanh
     * hơn thời gian thực thì đồng hồ tường cho khoảng cách mẫu sai hoàn toàn.
     * `receivedAt` chỉ là phương án dự phòng.
     */
    receivedAt: number;
}

export type RadarSnapshotListener = (snapshot: RadarSnapshot) => void;

/**
 * Hợp đồng mà mọi nguồn không lưu phải thoả.
 *
 * Cố ý theo kiểu đăng ký-lắng nghe chứ không phải trả `Promise`: nguồn đẩy
 * (Socket.IO) và nguồn kéo (thăm dò định kỳ) đều biểu diễn được, và lớp kết xuất
 * không phải biết mình đang dùng loại nào.
 */
export interface TrafficSource {
    /** Tên ngắn để ghi nhật ký, ví dụ `'training'` hoặc `'live'`. */
    readonly id: string;

    /** Bắt đầu lấy dữ liệu. Gọi nhiều lần phải vô hại. */
    start(): void;

    /** Ngừng lấy dữ liệu và dọn tài nguyên. Gọi nhiều lần phải vô hại. */
    stop(): void;

    /**
     * Đăng ký nhận lát cắt mới. Trả về hàm huỷ đăng ký.
     *
     * Nếu đã có lát cắt trong tay, nguồn NÊN gọi ngay `listener` một lần để bản
     * đồ không phải chờ tới nhịp kế tiếp mới hiện tàu bay.
     */
    subscribe(listener: RadarSnapshotListener): () => void;

    /** Lát cắt gần nhất, `null` khi chưa có dữ liệu nào. */
    getSnapshot(): RadarSnapshot | null;
}

/** Hệ số quy đổi dùng chung cho các adapter. */
export const METRES_TO_FEET = 1 / 0.3048;
export const MS_TO_KNOTS = 1 / 0.514444;
/** m/s sang ft/phút. */
export const MS_TO_FEET_PER_MIN = METRES_TO_FEET * 60;

/** Chuẩn hoá góc về [0..360). */
export function normaliseTrack(deg: number): number {
    const wrapped = deg % 360;
    return wrapped < 0 ? wrapped + 360 : wrapped;
}
