/**
 * Rasteriser ký hiệu nền hải đồ: tam giác cho điểm trọng yếu, vuông cho sân bay.
 *
 * Hai hình này là quy ước đọc được ngay trên hải đồ hàng không, và cũng là cách
 * ứng dụng tham khảo thể hiện. Cả hai vẽ **rỗng ruột** (chỉ có viền): ký hiệu đặc
 * ở nền hải đồ dễ bị đọc nhầm thành vệt tàu bay, mà nhầm một ký hiệu tĩnh với một
 * tàu bay đang bay là kiểu nhầm không được phép xảy ra trên màn hình điều hành.
 *
 * Tách khỏi `radarIcons.ts` vì tệp đó rasterise ký hiệu TÀU BAY và còn nhập hình
 * mũi tên từ `ui/map/aircraft/AircraftShapes.ts`; hai nhóm ký hiệu không có gì
 * chung ngoài việc cùng đi qua `map.addImage`.
 */

import type { Map as MapLibreMap } from 'maplibre-gl';

/** Cạnh ảnh ký hiệu, điểm ảnh. Đủ nét ở màn hình HiDPI mà không phí bộ nhớ. */
const ICON_SIZE = 24;
/** Chừa mép cho nét viền khỏi bị cắt cụt. */
const PADDING = 4;
const STROKE_WIDTH = 2;

export type NavIconKind = 'fix' | 'airport';

/**
 * Vẽ ký hiệu nền hải đồ ra `ImageData`.
 *
 * Trả `null` khi không lấy được ngữ cảnh 2D (môi trường không có canvas). Bên gọi
 * bỏ qua lặng lẽ: thiếu ký hiệu thì nhãn tên vẫn còn, màn hình vẫn dùng được.
 */
export function rasteriseNavIcon(kind: NavIconKind, stroke: string): ImageData | null {
    const canvas = document.createElement('canvas');
    canvas.width = ICON_SIZE;
    canvas.height = ICON_SIZE;
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;

    ctx.clearRect(0, 0, ICON_SIZE, ICON_SIZE);
    ctx.strokeStyle = stroke;
    ctx.lineWidth = STROKE_WIDTH;
    ctx.lineJoin = 'round';

    const min = PADDING;
    const max = ICON_SIZE - PADDING;
    const mid = ICON_SIZE / 2;

    ctx.beginPath();
    if (kind === 'fix') {
        // Tam giác đều hướng lên.
        ctx.moveTo(mid, min);
        ctx.lineTo(max, max);
        ctx.lineTo(min, max);
        ctx.closePath();
    } else {
        ctx.rect(min, min, max - min, max - min);
    }
    ctx.stroke();

    return ctx.getImageData(0, 0, ICON_SIZE, ICON_SIZE);
}

/**
 * Nạp (hoặc nạp đè) một ký hiệu vào style đang hoạt động.
 *
 * Có `updateImage` thì dùng, để đổi màu không phải gỡ ảnh đang được lớp tham
 * chiếu — gỡ kiểu đó làm MapLibre cảnh báo ồn.
 */
export function registerNavIcon(
    map: MapLibreMap,
    name: string,
    kind: NavIconKind,
    stroke: string
): void {
    const image = rasteriseNavIcon(kind, stroke);
    if (!image) return;
    if (map.hasImage(name)) {
        map.updateImage(name, image);
    } else {
        map.addImage(name, image);
    }
}
