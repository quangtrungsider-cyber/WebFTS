/**
 * Hợp đồng dữ liệu cho **nền hải đồ** của buồng ra-đa.
 *
 * Cùng một lý do với `TrafficSource`: lớp kết xuất không được biết dữ liệu từ đâu
 * tới. `TrafficSource` lo phần ĐỘNG (vệt tàu bay, đổi mỗi giây); `NavChart` lo
 * phần TĨNH (điểm trọng yếu, sân bay, ranh giới vùng trời — nạp một lần). Vì tĩnh
 * nên đây chỉ là cấu trúc dữ liệu thuần, không cần giao diện đăng ký-lắng nghe.
 *
 * Việc *nạp* nằm ở `services/navChartApi.ts`, cố ý đặt ngoài gói `ui/radar/`: gói
 * này phải cắm được vào trang nào cũng được, kể cả trang tự có cơ sở dữ liệu dẫn
 * đường riêng.
 *
 * Mọi toạ độ là WGS-84, độ thập phân. **Không có chỗ nào trong gói này sinh ra toạ
 * độ** — thiếu dữ liệu thì mảng rỗng, và lớp tương ứng không vẽ gì. Vẽ đại một
 * ranh giới "gần đúng" lên màn hình điều hành là tạo ra chứng cứ giả.
 */

/** Điểm trọng yếu (fix / waypoint) — vẽ bằng ký hiệu tam giác. */
export interface NavFix {
    name: string;
    lat: number;
    lon: number;
}

/** Sân bay — vẽ bằng ký hiệu hình vuông, nhãn là mã ICAO. */
export interface NavAirport {
    /** Mã ICAO, ví dụ `VVTS`. */
    icao: string;
    lat: number;
    lon: number;
}

/**
 * Ranh giới một vùng trời (TMA / CTR / phân khu) — vẽ nét đứt.
 *
 * `rings` theo đúng quy ước GeoJSON `Polygon.coordinates`: mảng các vành, mỗi
 * vành là mảng `[lon, lat]`. Vành đầu là biên ngoài, các vành sau là lỗ.
 */
export interface NavAirspace {
    name: string;
    /** Loại dịch vụ, ví dụ `TMA`, `CTR` — dùng để lọc khi cần. */
    service: string;
    rings: Array<Array<[number, number]>>;
}

/**
 * Nền hải đồ hoàn chỉnh.
 *
 * `sources` ghi lại CHÍNH XÁC từng nguồn đã nạp được (và nguồn nào hỏng), để màn
 * hình có thể nói thật với người dùng là họ đang nhìn thiếu cái gì. Một buồng tập
 * im lặng bỏ qua phân khu không nạp được còn tệ hơn một buồng tập báo lỗi.
 */
export interface NavChart {
    fixes: NavFix[];
    airports: NavAirport[];
    airspaces: NavAirspace[];
    /** Nguồn nào nạp hỏng — mảng rỗng nghĩa là đủ cả. */
    failedSources: string[];
}

export const EMPTY_NAV_CHART: NavChart = {
    fixes: [],
    airports: [],
    airspaces: [],
    failedSources: [],
};
