/**
 * Dựng nền cho buồng ra-đa: **màn hình tổng hợp**, KHÔNG có bản đồ nền.
 *
 * ## Vì sao không còn ảnh vệ tinh / địa hình
 *
 * Kiểm soát viên không lưu không nhìn ảnh vệ tinh. Màn hình điều hành là nền đen
 * với đúng những thứ phục vụ phân cách: vệt tàu bay, vector tốc độ, vòng cự ly,
 * hoa gió, điểm trọng yếu, sân bay, ranh giới vùng trời. Ảnh vệ tinh và địa hình
 * không giúp được việc gì ở đó, mà còn làm hỏng tương phản của nhãn — thứ phải
 * đọc được liên tục hàng giờ. Bản dựng đầu của trang huấn luyện vẽ các lớp ra-đa
 * lên nền bản đồ chính là sai bản chất, và đây là chỗ sửa.
 *
 * ## Vì sao vẫn là MapLibre chứ không phải canvas thuần
 *
 * Ứng dụng tham khảo (`simulateur-controleur-aerien`, giấy phép MIT) vẽ bằng
 * canvas 2D với hệ toạ độ hải lý quanh tâm phân khu. Cách đó gọn cho một phân khu
 * hư cấu, nhưng ở đây dữ liệu là **toạ độ địa lý thật** (WGS-84) của engine, của
 * Phụ lục A V4.1 và của ranh giới AIP. Chuyển sang canvas nghĩa là phải tự viết
 * lại phép chiếu, thu phóng, kéo thả và bắt sự kiện chuột — và phải viết hai lần,
 * vì trang Mô phỏng trực tiếp vẫn dùng chung gói `ui/radar/` trên bản đồ MapLibre
 * của nó. Nên lựa chọn ở đây là **giữ MapLibre, bỏ bản đồ nền**: style tổng hợp
 * chỉ có đúng một lớp nền màu. Mọi lớp ra-đa (vệt, nhãn, vector, vòng cự ly, hoa
 * gió, lộ điểm, ranh giới) vẫn là lớp MapLibre như cũ, nên trang Mô phỏng trực
 * tiếp không bị đụng tới một dòng nào.
 *
 * ## Hệ quả tốt: hết phụ thuộc mạng và hết tranh chấp tệp style
 *
 * Bản trước dò `world.pmtiles` rồi rơi sang style tối trên CDN. Nay style dựng
 * ngay trong mã, nên buồng ra-đa mở được khi mất mạng hoàn toàn và KHÔNG đọc
 * `WebATM/static/map/*.json` nữa.
 *
 * Còn đúng một thứ phải lấy qua mạng: **glyph** để kết xuất `text-field`. MapLibre
 * không vẽ được bất kỳ nhãn nào khi thiếu nguồn glyph, và nó hỏng LẶNG LẼ — không
 * cảnh báo, không lỗi, nhãn chỉ đơn giản biến mất. Dự án chưa có bộ glyph cục bộ
 * (`WebATM/static/map/` hiện không khai báo `glyphs`), nên hằng số dưới đây vẫn
 * trỏ ra ngoài. Khi nào bộ glyph cục bộ được đưa vào, đổi đúng một dòng.
 */

import maplibregl, { Map as MapLibreMap, type StyleSpecification } from 'maplibre-gl';
import { DEFAULT_RADAR_PALETTE } from './RadarTheme';

/**
 * Nguồn glyph cho mọi `text-field` của buồng ra-đa.
 *
 * Thiếu nó thì toàn bộ nhãn (khối dữ liệu tàu bay, bán kính vòng cự ly, phương vị
 * hoa gió, tên lộ điểm) biến mất mà không báo gì.
 */
export const RADAR_GLYPHS = 'https://fonts.openmaptiles.org/{fontstack}/{range}.pbf';

/**
 * Style màn hình ra-đa tổng hợp: một lớp nền màu, không nguồn tile nào.
 *
 * Màu nền lấy từ bảng màu ra-đa để nền bản đồ và nền CSS của khung bao khớp nhau
 * tuyệt đối — lệch một sắc là thấy ngay đường ghép ở mép canvas.
 */
export function syntheticRadarStyle(background: string): StyleSpecification {
    return {
        version: 8,
        name: 'FTS radar scope',
        glyphs: RADAR_GLYPHS,
        sources: {},
        layers: [
            {
                id: 'radar-backdrop',
                type: 'background',
                paint: { 'background-color': background },
            },
        ],
    };
}

export interface RadarMapOptions {
    /** `[lon, lat]` — tâm ban đầu. */
    centre: [number, number];
    zoom: number;
    /** Màu nền; bỏ trống thì lấy của bảng màu ra-đa mặc định. */
    background?: string;
}

/**
 * Tạo bản đồ nền của buồng ra-đa.
 *
 * Vẫn `async` dù style đã dựng sẵn trong mã: bên gọi (`RadarScopeView`) đang chờ
 * một `Promise`, và giữ nguyên chữ ký thì việc bỏ bản đồ nền không lan thành sửa
 * vòng đời component. Chi phí là một micro-task.
 *
 * `fadeDuration: 0` là có chủ ý: hiệu ứng mờ dần mặc định của MapLibre làm nhãn
 * vệt nhấp nháy mỗi lần dữ liệu đổi, ở nhịp 1 Hz thì trông như màn hình bị lỗi.
 *
 * Không gắn `AttributionControl`: style tổng hợp không dùng dữ liệu bản đồ của ai
 * cả, nên dòng ghi công rỗng chỉ chiếm chỗ. Giữ `ScaleControl` theo hải lý và
 * `NavigationControl` vì cả hai đều là công cụ làm việc thật trên màn hình này.
 */
export async function createRadarMap(
    container: HTMLElement,
    options: RadarMapOptions
): Promise<MapLibreMap> {
    const background = options.background ?? DEFAULT_RADAR_PALETTE.background;

    const map = new maplibregl.Map({
        container,
        style: syntheticRadarStyle(background),
        center: options.centre,
        zoom: options.zoom,
        fadeDuration: 0,
        attributionControl: false,
    });

    map.addControl(new maplibregl.NavigationControl(), 'top-left');
    map.addControl(new maplibregl.ScaleControl({ unit: 'nautical' }), 'bottom-left');

    return map;
}
