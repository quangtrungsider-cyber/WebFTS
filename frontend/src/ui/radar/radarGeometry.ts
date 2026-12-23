/**
 * Hình học cầu cho buồng ra-đa: điểm đến theo phương vị, vòng cự ly.
 *
 * Tự viết thay vì gọi `@turf/*`: hai hàm dưới đây là toàn bộ nhu cầu hình học
 * của buồng ra-đa, và chúng chạy mỗi nhịp dữ liệu cho từng vệt nên tránh được
 * một lớp bọc nữa là có lợi. `@turf/circle` vẫn đang dùng ở chỗ khác trong dự án
 * cho vòng bảo vệ, không đụng tới.
 */

/** Bán kính Trái Đất trung bình, hải lý. */
const EARTH_RADIUS_NM = 3440.065;

const DEG = Math.PI / 180;
const RAD = 180 / Math.PI;

/**
 * Điểm cách `distanceNm` hải lý theo phương vị `bearingDeg` tính từ (lat, lon).
 *
 * Dùng công thức điểm đến trên vòng tròn lớn. Ở cự ly vài chục hải lý, sai khác
 * giữa cầu và ellipsoid nhỏ hơn bề rộng nét vẽ, nên không cần tới Vincenty.
 *
 * @returns `[lon, lat]` — thứ tự của GeoJSON, KHÔNG phải thứ tự đọc quen thuộc.
 */
export function destinationPoint(
    lat: number,
    lon: number,
    bearingDeg: number,
    distanceNm: number
): [number, number] {
    const angular = distanceNm / EARTH_RADIUS_NM;
    const bearing = bearingDeg * DEG;
    const lat1 = lat * DEG;
    const lon1 = lon * DEG;

    const sinLat1 = Math.sin(lat1);
    const cosLat1 = Math.cos(lat1);
    const sinAngular = Math.sin(angular);
    const cosAngular = Math.cos(angular);

    const sinLat2 = sinLat1 * cosAngular + cosLat1 * sinAngular * Math.cos(bearing);
    const lat2 = Math.asin(Math.min(1, Math.max(-1, sinLat2)));
    const lon2 =
        lon1 +
        Math.atan2(
            Math.sin(bearing) * sinAngular * cosLat1,
            cosAngular - sinLat1 * sinLat2
        );

    // Gói kinh độ về [-180, 180] để không sinh toạ độ ngoài miền khi vệt đi qua
    // kinh tuyến đổi ngày.
    const lonDeg = (((lon2 * RAD + 540) % 360) - 180);
    return [lonDeg, lat2 * RAD];
}

/**
 * Vòng tròn cự ly dạng vành khép kín quanh một tâm.
 *
 * @param steps Số cạnh của đa giác xấp xỉ. 72 cạnh (mỗi 5°) nhìn đã tròn ở mọi
 *   mức thu phóng dùng trong buồng tập, mà vẫn rẻ.
 * @returns Mảng `[lon, lat]` đã khép kín (điểm cuối trùng điểm đầu) để dùng
 *   trực tiếp làm `LineString`.
 */
export function rangeRing(
    lat: number,
    lon: number,
    radiusNm: number,
    steps = 72
): Array<[number, number]> {
    const ring: Array<[number, number]> = [];
    for (let i = 0; i <= steps; i += 1) {
        ring.push(destinationPoint(lat, lon, (i * 360) / steps, radiusNm));
    }
    return ring;
}

/**
 * Quãng đường một vệt đi được trong `minutes` phút ở tốc độ `groundSpeedKt`.
 * Dùng cho chiều dài vector tốc độ (leader line).
 */
export function leaderLengthNm(groundSpeedKt: number, minutes: number): number {
    return (groundSpeedKt * minutes) / 60;
}
