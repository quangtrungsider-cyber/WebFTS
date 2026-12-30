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
 * Còn đúng một thứ phải lấy qua mạng: **glyph** để kết xuất `text-field`.
 *
 * Đừng tin lời đồn "thiếu glyph là mất sạch nhãn" — bản trước của chính tệp này
 * chép nó, và nó SAI. Đo ngày 23/12/2026 trên đúng MapLibre 5.22.0 mà bản dựng
 * production dùng: style không có `glyphs` vẫn vẽ nhãn bình thường, MapLibre tự
 * kết xuất bằng phông hệ thống của máy trạm, phủ cả chữ Việt có dấu và vẫn phân
 * biệt đậm/thường. "Biến mất lặng lẽ" là hành vi của MapLibre đời cũ.
 *
 * Cái thật sự mất khi không lấy được glyph là **tính nhất quán**: `text-font`
 * khai trong style bị bỏ qua, mỗi vị trí làm việc kết xuất bằng phông hệ thống
 * của nó, bề rộng chữ lệch nhau. Muốn biết đang chạy đường nào thì đo advance
 * của một glyph: lấy từ PBF ra số nguyên (`A` = 15), máy tự kết xuất ra số thập
 * phân (`A` = 16.0078125, vì đo bằng `measureText`).
 *
 * Bộ glyph cục bộ đã có, nhưng ở nhánh `claude/youthful-bohr-a31d42`
 * (`WebATM/static/fonts/` + `WebATM/server/glyphs_api.py`, phục vụ tại
 * `/static/fonts/{fontstack}/{range}.pbf`) — CHƯA có trong cây làm việc này.
 * Khi nào nhánh đó nhập vào thì đổi `RADAR_GLYPHS` sang đường dẫn ấy, buồng
 * ra-đa hết hẳn phụ thuộc mạng. Đổi sớm hơn thì 404.
 */

import maplibregl, { Map as MapLibreMap, type StyleSpecification } from 'maplibre-gl';
import { DEFAULT_RADAR_PALETTE } from './RadarTheme';

/**
 * Nguồn glyph cho mọi `text-field` của buồng ra-đa.
 *
 * Thiếu nó thì nhãn KHÔNG biến mất — MapLibre 5.22 tự kết xuất bằng phông hệ
 * thống của máy trạm. Cái mất là `text-font` khai trong style không còn hiệu
 * lực, nên mỗi vị trí làm việc hiện nhãn bằng một phông khác nhau. Trên màn
 * hình ra-đa thì đó mới là thiệt hại: khối dữ liệu tàu bay phải đọc giống hệt
 * nhau ở mọi vị trí.
 *
 * Đây là thứ duy nhất buồng ra-đa còn lấy qua mạng — xem ghi chú đầu tệp.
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
