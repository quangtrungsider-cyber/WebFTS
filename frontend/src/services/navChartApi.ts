/**
 * Nạp **nền hải đồ** cho buồng ra-đa từ dữ liệu dẫn đường THẬT của dự án.
 *
 * Ba nguồn, ba lý do chọn:
 *
 * 1. **Điểm trọng yếu** — `GET /api/airports/<icao>/waypoints`, tức là đúng bộ
 *    `procs.waypoints` mà `WebATM/server/capacity_scenario_engine.py` dựng từ
 *    phương thức bay thật, hợp nhất với Phụ lục A V4.1
 *    (`FTS Server/data/ptb/lo_diem_phu_luc_A_V4_1.json`, 97 lộ điểm WGS-84). Đây
 *    cũng là nguồn mà `WebATM/nlu/context.py` dùng cho `NavigationData`, nên màn
 *    hình và lớp kiểm chứng huấn lệnh nhìn cùng một tập điểm — tên nào vẽ được
 *    trên màn hình thì `DCT` tới nó cũng được chấp nhận.
 *
 *    Vì sao KHÔNG dùng `/static/data/vietnam_ats_waypoints.geojson` (202 điểm cả
 *    nước): tệp đó tự khai `"Auto-extracted from PDF. Review before operational or
 *    official use."`, và tên bị dính rác trích xuất thật sự — `"FL265) LEDUP"`,
 *    `"+/- 5 NM AN LOC NDB (AC)"`, `"SAPEN (2) (3)"`. Cắt gọt lại những chuỗi đó
 *    là SỬA dữ liệu dẫn đường bằng phỏng đoán, nên thà dùng bộ nhỏ hơn mà sạch.
 *
 * 2. **Sân bay** — `/static/data/vatm_kmz/vatm_aerodromes.geojson`, 23 sân bay kèm
 *    mã ICAO và toạ độ điểm quy chiếu, rút từ KMZ của Tổng công ty. Đây là nguồn
 *    duy nhất trong kho mã có toạ độ sân bay: `GET /api/airports` chỉ trả danh
 *    sách ICAO có dữ liệu phương thức, không có toạ độ. Cùng tệp mà
 *    `ui/map/VietnamKmlAirspaceControls.ts` đang dùng cho lớp phủ sân bay.
 *
 * 3. **Ranh giới vùng trời** — dùng lại `sectorsApi.listSectors()`, tức
 *    `/static/data/vietnam_tma_app_control_areas.geojson` (26 đa giác TMA/CTR/CTL
 *    và phân khu Point Merge của Tân Sơn Nhất, nguồn AIP ENR 2.1 + KMZ
 *    2026.09.19). Gọi lại dịch vụ sẵn có thay vì tự `fetch` để chỉ có MỘT chỗ hiểu
 *    hình dạng tệp đó.
 *
 * ## Hỏng từng phần, không hỏng cả cụm
 *
 * Ba nguồn nạp độc lập bằng `allSettled`. Một nguồn chết thì hai nguồn kia vẫn
 * hiện, và tên nguồn chết đi vào `failedSources` để màn hình nói thật là đang
 * thiếu gì. Đây là nền hải đồ, không phải dữ liệu bay: thiếu nó thì buồng tập vẫn
 * làm việc được, nên nuốt lỗi để trắng màn hình mới là lựa chọn sai.
 */

import { logger } from '../utils/Logger';
import type { NavAirport, NavAirspace, NavChart, NavFix } from '../ui/radar/NavChart';
import { airportProceduresApi } from './airportProceduresApi';
import { sectorsApi } from './sectorsApi';

const AERODROMES_GEOJSON_URL = '/static/data/vatm_kmz/vatm_aerodromes.geojson';

/**
 * Sân bay nào được nạp lộ điểm theo mặc định.
 *
 * `VVLT` (Long Thành, 77 lộ điểm) phủ đúng vùng tập mặc định của trang huấn luyện
 * — cụm Long Thành — Tân Sơn Nhất. `VVTS` KHÔNG có trong `PROCEDURE_REGISTRY` nên
 * không gọi được; ký hiệu sân bay Tân Sơn Nhất vẫn hiện, vì nó đến từ nguồn sân
 * bay chứ không phải nguồn lộ điểm.
 */
export const DEFAULT_FIX_AIRPORTS = ['VVLT'];

interface AerodromeFeature {
    properties: { icao?: string; name?: string };
    geometry: { type: string; coordinates: [number, number] };
}

/** Toạ độ hợp lệ hay không — chặn `null`/`NaN` trước khi vào lớp vẽ. */
function isFinitePair(lat: number, lon: number): boolean {
    return Number.isFinite(lat) && Number.isFinite(lon);
}

async function loadFixes(icaos: string[]): Promise<NavFix[]> {
    const byName = new Map<string, NavFix>();
    // Nạp tuần tự theo từng sân bay nhưng gộp theo TÊN: nhiều sân bay dùng chung
    // một lộ điểm en-route, và vẽ chồng hai ký hiệu lên cùng toạ độ thì nhãn đậm
    // gấp đôi, trông như lỗi kết xuất.
    const results = await Promise.allSettled(
        icaos.map(icao => airportProceduresApi.getWaypoints(icao))
    );
    results.forEach((result, index) => {
        if (result.status !== 'fulfilled') {
            logger.warn(
                'navChartApi',
                `Không nạp được lộ điểm của ${icaos[index]}: ${String(result.reason)}`
            );
            return;
        }
        for (const wpt of result.value) {
            if (!wpt.name || !isFinitePair(wpt.lat, wpt.lon)) continue;
            if (!byName.has(wpt.name)) {
                byName.set(wpt.name, { name: wpt.name, lat: wpt.lat, lon: wpt.lon });
            }
        }
    });
    if (byName.size === 0) throw new Error('không lộ điểm nào nạp được');
    return [...byName.values()];
}

async function loadAirports(): Promise<NavAirport[]> {
    const response = await fetch(AERODROMES_GEOJSON_URL);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = (await response.json()) as { features?: AerodromeFeature[] };

    const airports: NavAirport[] = [];
    for (const feature of data.features ?? []) {
        if (feature.geometry?.type !== 'Point') continue;
        const icao = feature.properties?.icao ?? feature.properties?.name;
        const [lon, lat] = feature.geometry.coordinates ?? [];
        if (!icao || !isFinitePair(lat, lon)) continue;
        airports.push({ icao, lat, lon });
    }
    return airports;
}

async function loadAirspaces(): Promise<NavAirspace[]> {
    const sectors = await sectorsApi.listSectors();
    return sectors
        .filter(sector => sector.rings.length > 0)
        .map(sector => ({
            name: sector.name,
            service: sector.service,
            rings: sector.rings,
        }));
}

export const navChartApi = {
    /**
     * Nạp cả ba nguồn song song.
     *
     * @param fixAirports Sân bay nào lấy lộ điểm; bỏ trống thì dùng
     *   `DEFAULT_FIX_AIRPORTS`.
     */
    load: async (fixAirports: string[] = DEFAULT_FIX_AIRPORTS): Promise<NavChart> => {
        const [fixes, airports, airspaces] = await Promise.allSettled([
            loadFixes(fixAirports),
            loadAirports(),
            loadAirspaces(),
        ]);

        const failedSources: string[] = [];
        const take = <T>(result: PromiseSettledResult<T[]>, source: string): T[] => {
            if (result.status === 'fulfilled') return result.value;
            failedSources.push(source);
            logger.warn('navChartApi', `Nguồn "${source}" hỏng: ${String(result.reason)}`);
            return [];
        };

        const chart: NavChart = {
            fixes: take(fixes, 'fixes'),
            airports: take(airports, 'airports'),
            airspaces: take(airspaces, 'airspaces'),
            failedSources,
        };
        logger.info(
            'navChartApi',
            `Nền hải đồ: ${chart.fixes.length} lộ điểm, ${chart.airports.length} sân bay, `
            + `${chart.airspaces.length} vùng trời`
            + (failedSources.length ? ` (hỏng: ${failedSources.join(', ')})` : '')
        );
        return chart;
    },
};
