/**
 * Bảng màu và tuỳ chọn hiển thị của buồng ra-đa.
 *
 * Màu tách khỏi lớp vẽ để trang nào cũng chỉnh được mà không phải sờ vào mã kết
 * xuất. Mặc định theo lối màn hình ra-đa đường dài: nền đen xanh, vệt xanh lơ
 * sáng, vệt được chọn màu hổ phách, xung đột màu đỏ cam, còn nền hải đồ (hoa gió,
 * lộ điểm, ranh giới) thì xám lạnh và mờ hẳn xuống — chúng là nền để tra cứu, tuyệt
 * đối không được tranh độ sáng với vệt tàu bay.
 *
 * Vì sao nhãn vệt KHÔNG đặt `text-allow-overlap: false`: với màn hình phục vụ
 * điều hành, giấu số hiệu đúng lúc hai tàu bay ở gần nhau là điều tuyệt đối không
 * được làm — mà đó lại là hành vi mặc định của MapLibre. Ghi chú này giữ nguyên từ
 * bản khung đầu tiên của trang huấn luyện vì lý do vẫn còn nguyên giá trị. Nhãn
 * của **nền hải đồ** thì ngược lại: ở đó chen chúc còn hại hơn thiếu một tên, nên
 * chúng được phép bị giấu bớt.
 */

export interface RadarPalette {
    /** Nền màn hình ra-đa. Dùng cho cả style bản đồ lẫn nền CSS của khung bao. */
    background: string;
    /** Ký hiệu vệt thường. */
    track: string;
    /** Vệt đang được chọn. */
    trackSelected: string;
    /** Vệt đang trong xung đột. */
    trackConflict: string;
    /** Chữ nhãn. */
    label: string;
    /** Viền chữ nhãn — phải đủ tối để đọc được trên nền ảnh vệ tinh lẫn nền tối. */
    labelHalo: string;
    /** Vector tốc độ. */
    speedVector: string;
    /** Vệt lịch sử. */
    historyTrail: string;
    /** Vòng cự ly. */
    rangeRing: string;
    /** Nhãn bán kính trên vòng cự ly. */
    rangeRingLabel: string;
    /** Vạch chia phương vị của hoa gió. */
    compassRose: string;
    /** Nhãn phương vị (000, 030, 060...). */
    compassRoseLabel: string;
    /** Ký hiệu điểm trọng yếu (tam giác). */
    navFix: string;
    /** Ký hiệu sân bay (hình vuông). */
    navAirport: string;
    /** Ranh giới phân khu / vùng trời, nét đứt. */
    sectorBoundary: string;
}

export const DEFAULT_RADAR_PALETTE: RadarPalette = {
    background: '#060b10',
    track: '#38bdf8',
    trackSelected: '#fbbf24',
    trackConflict: '#f87171',
    label: '#e2e8f0',
    // Cố ý GIỮ NGUYÊN giá trị cũ. Nền ra-đa đổi sang `#060b10` thì viền chữ tối
    // hơn nữa sẽ hợp mắt hơn — nhưng `labelHalo` là thuộc tính vẽ dùng chung với
    // trang Mô phỏng trực tiếp (vòng cự ly, vector tốc độ), và trang đó đang khai
    // thác thật. Đổi màu ở đây là đổi hình của trang kia, vô cớ. Khi nào bảng màu
    // tách được theo từng trang thì mới chỉnh.
    labelHalo: '#0f172a',
    speedVector: '#38bdf8',
    historyTrail: '#38bdf8',
    rangeRing: 'rgba(148, 163, 184, 0.45)',
    rangeRingLabel: 'rgba(203, 213, 225, 0.9)',
    compassRose: 'rgba(148, 163, 184, 0.55)',
    compassRoseLabel: 'rgba(203, 213, 225, 0.85)',
    navFix: '#7dd3a8',
    navAirport: '#d8b25a',
    sectorBoundary: 'rgba(125, 211, 168, 0.5)',
};

/** Trường nào được ghép vào khối dữ liệu (data block) cạnh vệt. */
export interface RadarLabelFields {
    callsign: boolean;
    actype: boolean;
    altitude: boolean;
    speed: boolean;
}

export const DEFAULT_LABEL_FIELDS: RadarLabelFields = {
    callsign: true,
    actype: true,
    altitude: true,
    speed: true,
};

export interface RadarScopeOptions {
    /**
     * Vẽ ký hiệu vệt hay không.
     *
     * Trang Mô phỏng trực tiếp đặt `false`: bộ kết xuất cũ (`ui/map/`) đã vẽ vệt,
     * nhãn và vệt lịch sử rồi, nên buồng ra-đa dùng chung ở đó chỉ góp thêm những
     * lớp mà bộ cũ KHÔNG có (vector tốc độ, vòng cự ly). Bật cả hai sẽ thành vẽ
     * chồng hai lần lên cùng một tàu bay.
     */
    showTracks: boolean;
    showLabels: boolean;
    labelFields: RadarLabelFields;
    showSpeedVector: boolean;
    /**
     * Vector tốc độ dài bằng quãng đường bay trong bấy nhiêu phút.
     * 1 phút là quy ước quen thuộc của màn hình tiếp cận; đường dài hay dùng 2–3.
     */
    speedVectorMinutes: number;
    showHistoryTrail: boolean;
    showRangeRings: boolean;
    /** Tâm vòng cự ly, `[lon, lat]`. `null` thì không vẽ. */
    rangeRingCentre: [number, number] | null;
    /** Các bán kính vòng cự ly, hải lý. */
    rangeRingRadiiNm: number[];

    // ---------------------------------------------------------------------
    // Nền hải đồ của màn hình tổng hợp.
    //
    // Bốn tuỳ chọn dưới đây mặc định TẮT, và khi tắt thì lớp tương ứng **không
    // được gắn vào bản đồ chút nào** (xem `RadarScope.activeLayers`). Đó không
    // phải tối ưu hoá mà là hàng rào: trang Mô phỏng trực tiếp đang khai thác
    // thật, và nó phải giữ nguyên đúng từng lớp MapLibre như trước khi có các
    // lớp này. Chỉ `RadarScopeView` (trang huấn luyện) bật chúng lên.
    // ---------------------------------------------------------------------

    /** Hoa gió la bàn quanh vòng cự ly ngoài cùng. */
    showCompassRose: boolean;
    /**
     * Bán kính hoa gió, hải lý. `null` thì lấy bán kính vòng cự ly lớn nhất —
     * vạch chia nằm đúng trên vòng ngoài cùng là cách đọc quen thuộc.
     */
    compassRoseRadiusNm: number | null;
    /** Điểm trọng yếu — ký hiệu tam giác, có nhãn tên. */
    showNavFixes: boolean;
    /** Sân bay — ký hiệu hình vuông, có nhãn ICAO. */
    showNavAirports: boolean;
    /** Ranh giới phân khu / vùng trời — nét đứt. */
    showSectorBoundaries: boolean;

    /**
     * Đường nối cặp tàu bay đang có xung đột dự báo, kèm đếm ngược CPA.
     *
     * Cùng nhóm "không bật thì không gắn" với bốn tuỳ chọn trên, và cùng lý do.
     * Thêm vào đó, trang Mô phỏng trực tiếp không có dữ liệu để vẽ: nguồn
     * fast-time nhả `conflicts: []` vì `ACDATA` chỉ có cờ `inconf` cho từng tàu
     * bay chứ không có danh sách cặp (xem `sources/LiveTrafficSource.ts`).
     */
    showConflictPairs: boolean;

    palette: RadarPalette;
}

export const DEFAULT_RADAR_OPTIONS: RadarScopeOptions = {
    showTracks: true,
    showLabels: true,
    labelFields: DEFAULT_LABEL_FIELDS,
    showSpeedVector: true,
    speedVectorMinutes: 1,
    showHistoryTrail: true,
    showRangeRings: false,
    rangeRingCentre: null,
    rangeRingRadiiNm: [10, 20, 40],
    showCompassRose: false,
    compassRoseRadiusNm: null,
    showNavFixes: false,
    showNavAirports: false,
    showSectorBoundaries: false,
    showConflictPairs: false,
    palette: DEFAULT_RADAR_PALETTE,
};
