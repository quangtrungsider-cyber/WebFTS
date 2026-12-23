/**
 * Rasteriser ký hiệu vệt cho buồng ra-đa.
 *
 * Dùng lại nguyên các hàm vẽ đường bao trong `ui/map/aircraft/AircraftShapes.ts`
 * thay vì vẽ lại hình tàu bay: đó chính là ký hiệu mà trang Mô phỏng trực tiếp
 * đang hiện, nên hai màn hình giữ đúng một hình dạng. Chuỗi phụ thuộc không kéo
 * theo gì nặng — `AircraftShapes.ts` chỉ nhập KIỂU `AircraftShapeDrawer`, mà
 * TypeScript lược bỏ nhập kiểu khi sinh mã, nên gói ra-đa KHÔNG kéo theo
 * `AircraftRenderer`/`EntityRenderer`/`StateManager` vào bó mã lúc chạy.
 */

import type { Map as MapLibreMap } from 'maplibre-gl';
import { drawChevronShape } from '../../map/aircraft/AircraftShapes';

/** Cạnh ảnh ký hiệu, điểm ảnh. Đủ nét ở màn hình HiDPI mà không phí bộ nhớ. */
const ICON_SIZE = 32;

/**
 * Vẽ ký hiệu vệt ra `ImageData`.
 *
 * `stroke` là màu viền, `fill` là màu nền trong. Viền sáng + nền mờ cùng tông là
 * lối thể hiện quen thuộc của màn hình ra-đa: thấy rõ hướng mũi mà không che mất
 * nền bản đồ bên dưới.
 */
export function rasteriseTrackIcon(stroke: string, fill: string): ImageData | null {
    const canvas = document.createElement('canvas');
    canvas.width = ICON_SIZE;
    canvas.height = ICON_SIZE;
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;

    ctx.clearRect(0, 0, ICON_SIZE, ICON_SIZE);
    drawChevronShape(ctx, ICON_SIZE);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 2.5;
    ctx.lineJoin = 'round';
    ctx.stroke();

    return ctx.getImageData(0, 0, ICON_SIZE, ICON_SIZE);
}

/**
 * Nạp (hoặc nạp đè) một ký hiệu vào style đang hoạt động.
 *
 * Có `updateImage` thì dùng, để đổi màu không phải gỡ lớp — gỡ ảnh đang được lớp
 * tham chiếu làm MapLibre cảnh báo ồn.
 */
export function registerTrackIcon(
    map: MapLibreMap,
    name: string,
    stroke: string,
    fill: string
): void {
    const image = rasteriseTrackIcon(stroke, fill);
    if (!image) return;
    if (map.hasImage(name)) {
        map.updateImage(name, image);
    } else {
        map.addImage(name, image);
    }
}

/** Pha màu nền trong từ màu viền: cùng tông, độ đục thấp. */
export function translucentFill(stroke: string, alpha = 0.28): string {
    const hex = stroke.trim().replace('#', '');
    if (hex.length !== 6 || !/^[0-9a-fA-F]{6}$/.test(hex)) {
        // Không phải mã hex 6 ký tự (ví dụ đã là `rgba(...)`) thì dùng nguyên;
        // thà nền đậm hơn mong muốn còn hơn mất hẳn ký hiệu.
        return stroke;
    }
    const r = parseInt(hex.slice(0, 2), 16);
    const g = parseInt(hex.slice(2, 4), 16);
    const b = parseInt(hex.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}
