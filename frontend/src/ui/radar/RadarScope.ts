/**
 * Buồng ra-đa dùng chung — bộ kết xuất độc lập với nguồn dữ liệu.
 *
 * Nhận một bản đồ MapLibre ĐÃ CÓ và một `TrafficSource`, rồi dựng đủ bộ lớp của
 * màn hình điều hành: vòng cự ly, vệt lịch sử, vector tốc độ, ký hiệu vệt kèm
 * khối dữ liệu. Không biết Socket.IO, không biết `StateManager`, không biết
 * `/api/training/*` — tất cả đi qua `TrafficSource`.
 *
 * Nhận bản đồ từ bên ngoài chứ không tự tạo là có chủ ý: trang Mô phỏng trực tiếp
 * đã có sẵn một thể hiện MapLibre với đủ thứ khác gắn lên (sơ đồ sân bay, phân khu
 * KML, công cụ đo), nên buồng ra-đa phải cắm được vào bản đồ có sẵn thay vì đòi
 * dựng bản đồ riêng.
 *
 * Thứ tự chồng lớp từ dưới lên: ranh giới vùng trời → vòng cự ly → hoa gió →
 * lộ điểm/sân bay → vệt lịch sử → vector tốc độ → vệt. Nền hải đồ nằm dưới cùng,
 * ký hiệu vệt và nhãn luôn trên cùng — đó là thứ phải đọc được trong mọi hoàn cảnh.
 *
 * ## Lớp nền hải đồ chỉ được GẮN khi có ai bật
 *
 * Ba lớp của màn hình tổng hợp (hoa gió, lộ điểm/sân bay, ranh giới vùng trời)
 * không nằm trong danh sách gắn cố định mà đi qua `activeLayers()`: tắt thì chúng
 * không được thêm vào bản đồ chút nào, chứ không phải thêm rồi ẩn đi. Lý do là
 * trang Mô phỏng trực tiếp đang khai thác thật — ở đó `LiveRadarBridge` không bật
 * lớp nào trong ba lớp này, nên số nguồn và số lớp MapLibre của trang đó phải giữ
 * nguyên tuyệt đối. "Thêm rồi ẩn" sẽ làm số lớp đổi, và kiểm chứng không-hồi-quy
 * của trang đó dựa đúng vào con số ấy.
 */

import type { Map as MapLibreMap, MapMouseEvent } from 'maplibre-gl';
import { logger } from '../../utils/Logger';
import { EMPTY_NAV_CHART, type NavChart } from './NavChart';
import { DEFAULT_RADAR_OPTIONS, type RadarScopeOptions } from './RadarTheme';
import { TrackHistoryBuffer } from './TrackHistoryBuffer';
import type { RadarConflict, RadarSnapshot, TrafficSource } from './TrafficSource';
import { AirspaceBoundaryLayer } from './layers/AirspaceBoundaryLayer';
import { CompassRoseLayer } from './layers/CompassRoseLayer';
import { ConflictPairLayer } from './layers/ConflictPairLayer';
import { HistoryTrailLayer } from './layers/HistoryTrailLayer';
import { NavPointLayer } from './layers/NavPointLayer';
import { RadarLayerBase } from './layers/RadarLayerBase';
import { RangeRingLayer } from './layers/RangeRingLayer';
import { SpeedVectorLayer } from './layers/SpeedVectorLayer';
import { TrackLayer } from './layers/TrackLayer';

export interface RadarScopeCallbacks {
    /** Người dùng bấm vào một vệt (hoặc bấm ra nền trống → `null`). */
    onSelect?: (callsign: string | null) => void;
    /** Có lát cắt mới — trang dùng để cập nhật bảng bên cạnh. */
    onSnapshot?: (snapshot: RadarSnapshot) => void;
    /**
     * Chuỗi nhãn đặt giữa đường nối cặp xung đột.
     *
     * Do trang cấp để chuỗi đi qua lớp i18n: `ui/radar/` là mã kết xuất thuần,
     * không nhúng văn bản hiển thị. Bỏ trống thì dùng dạng gọn không chữ.
     */
    conflictLabel?: (conflict: RadarConflict) => string;
}

/**
 * Nhãn mặc định: `3.4NM / 144s`.
 *
 * Cố ý không có chữ nào — trang không cấp bộ dịch thì thà hiện hai con số trần
 * còn hơn hiện một từ tiếng Việt cứng trong mã kết xuất.
 */
export function defaultConflictLabel(conflict: RadarConflict): string {
    return `${conflict.dcpa_nm.toFixed(1)}NM / ${Math.round(conflict.tcpa_s)}s`;
}

export class RadarScope {
    private readonly map: MapLibreMap;
    private readonly source: TrafficSource;
    private readonly callbacks: RadarScopeCallbacks;
    private options: RadarScopeOptions;

    private readonly history = new TrackHistoryBuffer();
    private readonly airspaces: AirspaceBoundaryLayer;
    private readonly rings: RangeRingLayer;
    private readonly compass: CompassRoseLayer;
    private readonly navPoints: NavPointLayer;
    private readonly trails: HistoryTrailLayer;
    private readonly vectors: SpeedVectorLayer;
    private readonly conflictPairs: ConflictPairLayer;
    private readonly tracks: TrackLayer;

    private unsubscribe: (() => void) | null = null;
    private selectedCallsign: string | null = null;
    private latest: RadarSnapshot | null = null;
    private navChart: NavChart = EMPTY_NAV_CHART;
    private destroyed = false;

    constructor(
        map: MapLibreMap,
        source: TrafficSource,
        options: Partial<RadarScopeOptions> = {},
        callbacks: RadarScopeCallbacks = {}
    ) {
        this.map = map;
        this.source = source;
        this.callbacks = callbacks;
        this.options = { ...DEFAULT_RADAR_OPTIONS, ...options };

        const palette = this.options.palette;
        this.airspaces = new AirspaceBoundaryLayer(palette);
        this.rings = new RangeRingLayer(palette);
        this.compass = new CompassRoseLayer(palette);
        this.navPoints = new NavPointLayer(palette);
        this.trails = new HistoryTrailLayer(palette);
        this.vectors = new SpeedVectorLayer(palette, this.options.speedVectorMinutes);
        this.conflictPairs = new ConflictPairLayer(palette);
        this.tracks = new TrackLayer(palette, this.options.labelFields);
    }

    /**
     * TOÀN BỘ các nhóm lớp theo thứ tự chồng lớp, từ dưới lên.
     *
     * Danh sách này là nguồn sự thật duy nhất về thứ tự, kể cả cho những nhóm hiện
     * đang tắt — `attachLayers()` dùng nó để tính mốc chèn, nên nó phải đầy đủ.
     */
    private orderedLayers(): RadarLayerBase[] {
        return [
            this.airspaces,
            this.rings,
            this.compass,
            this.navPoints,
            this.trails,
            this.vectors,
            // Đường nối cặp xung đột nằm NGAY DƯỚI ký hiệu vệt: nó phải đè lên
            // vector tốc độ và vệt lịch sử để đọc được, nhưng không bao giờ được
            // che chính hai cái ký hiệu mà nó đang nối.
            this.conflictPairs,
            this.tracks,
        ];
    }

    /**
     * Các lớp PHẢI có mặt trên bản đồ.
     *
     * Lớp nền hải đồ chỉ lọt vào danh sách khi tuỳ chọn của nó đang bật — xem ghi
     * chú ở đầu tệp về việc vì sao "không gắn" khác hẳn "gắn rồi ẩn".
     *
     * `showNavFixes`/`showNavAirports` dùng CHUNG một `NavPointLayer`, nên chỉ cần
     * một trong hai bật là lớp phải có mặt; việc hiện loại nào do `filter` của lớp
     * quyết định.
     */
    private activeLayers(): RadarLayerBase[] {
        const o = this.options;
        return this.orderedLayers().filter(layer => {
            if (layer === this.airspaces) return o.showSectorBoundaries;
            if (layer === this.compass) return o.showCompassRose;
            if (layer === this.navPoints) return o.showNavFixes || o.showNavAirports;
            if (layer === this.conflictPairs) return o.showConflictPairs;
            return true;
        });
    }

    /**
     * Dựng lớp và bắt đầu nhận dữ liệu.
     *
     * Gọi được cả trước lẫn sau khi style tải xong: nếu style chưa sẵn sàng thì
     * hoãn tới sự kiện `load`.
     */
    start(): void {
        if (this.destroyed) return;

        // Thử gắn ngay, rồi để `idle`/`styledata` lo những lần sau.
        this.ensureAttached();

        // ## Vì sao nghe `idle` chứ không phải `load` hay `styledata`
        //
        // Cả hai lựa chọn hiển nhiên kia đều đã được thử và đều HỎNG trên trang
        // Mô phỏng trực tiếp, vì ở đó buồng ra-đa được dựng từ bên TRONG callback
        // `setMapLoadCallback` của `MapDisplay` — tức là ngay sau khi `load` vừa
        // bắn, và sau khi style đã kịp lắng.
        //
        //   * `once('load')` — `load` đã bắn xong trước khi ta kịp đăng ký, nên
        //     handler vĩnh viễn không chạy.
        //   * `on('styledata')` — đo trên trang thật: 0 lần bắn sau khi style
        //     lắng (so với `idle` 22 lần, `sourcedata` 531 lần).
        //
        // Hậu quả của cả hai là giống nhau và rất khó thấy: buồng ra-đa coi như
        // đã gắn, `getLiveRadarBridge()` trả về đối tượng tử tế, mà KHÔNG một
        // nguồn hay lớp nào được thêm vào bản đồ — hỏng lặng lẽ.
        //
        // `idle` bắn mỗi khi bản đồ vẽ xong và nằm yên, kể cả ngay sau khi tải và
        // sau mỗi lần đổi style, và lúc đó `isStyleLoaded()` chắc chắn `true`.
        // Nó bắn nhiều lần, nên `ensureAttached()` phải rẻ khi không có việc.
        this.map.on('idle', this.ensureAttached);
        // Vẫn giữ `styledata`: trong lúc ĐỔI style nó có bắn, nhờ vậy lớp được
        // dựng lại sớm hơn là đợi bản đồ nằm yên.
        this.map.on('styledata', this.ensureAttached);

        this.unsubscribe = this.source.subscribe(this.handleSnapshot);
        this.source.start();
        logger.info('RadarScope', `Buồng ra-đa đã gắn vào nguồn "${this.source.id}"`);
    }

    /**
     * Dựng lớp nếu đang thiếu. Gọi rất thường xuyên (mỗi lần bản đồ nằm yên) nên
     * đường thoát nhanh phải đặt lên trước.
     */
    private ensureAttached = (): void => {
        if (this.destroyed || !this.map.isStyleLoaded()) return;
        if (!this.activeLayers().some(layer => layer.needsAttach(this.map))) return;

        this.attachLayers();
    };

    /**
     * Dựng nguồn và lớp. Gọi lại bao nhiêu lần cũng được: `RadarLayerBase.attach`
     * tự bỏ qua khi đã gắn, và tự dựng lại khi nguồn biến mất vì đổi style.
     */
    private attachLayers(): void {
        // Mỗi nhóm được chèn XUỐNG DƯỚI nhóm đang có mặt gần nhất ở phía trên nó.
        //
        // Không thể chỉ dựa vào "gắn theo đúng thứ tự" như bản trước: nền hải đồ
        // chỉ bật SAU khi dữ liệu dẫn đường về, tức là sau khi ký hiệu vệt đã nằm
        // trên bản đồ. Lúc đó `addLayer` không kèm mốc sẽ đặt ranh giới vùng trời
        // và lộ điểm ĐÈ LÊN tàu bay — đúng thứ không được phép trên màn hình điều
        // hành. Mốc tính từ `orderedLayers()` nên lần gắn muộn vẫn vào đúng tầng.
        const ordered = this.orderedLayers();
        const active = new Set(this.activeLayers());

        for (let i = 0; i < ordered.length; i += 1) {
            const layer = ordered[i];
            if (!active.has(layer)) continue;

            let beforeId: string | undefined;
            for (let j = i + 1; j < ordered.length; j += 1) {
                const candidate = ordered[j].bottomLayerId;
                if (candidate && this.map.getLayer(candidate)) {
                    beforeId = candidate;
                    break;
                }
            }
            layer.attach(this.map, beforeId);
        }

        this.applyOptions();
        this.bindInteractions();

        // Dựng lại hình ngay từ dữ liệu đang có: style tải xong thường muộn hơn
        // lát cắt đầu tiên, nếu chờ nhịp sau thì màn hình trống vài giây. Nền hải
        // đồ cũng vậy — nó thường về trước khi lớp được bật.
        this.rings.redraw();
        this.compass.redraw();
        this.navPoints.redraw();
        this.airspaces.redraw();
        if (this.latest) this.render(this.latest);
    }

    private interactionsBound = false;

    /**
     * Gắn sự kiện chuột lên lớp vệt — CHỈ khi buồng ra-đa này thật sự vẽ vệt.
     *
     * Điều kiện `showTracks` là một hàng rào an toàn cho trang Mô phỏng trực tiếp,
     * nơi `showTracks` luôn `false`. Ở đó `handleTrackClick` gọi
     * `stopPropagation()` để handler bấm-ra-nền-trống không bỏ chọn ngay sau khi
     * vừa chọn — nhưng nếu handler ấy được gắn trên một trang mà bộ kết xuất CŨ
     * mới là nơi xử lý chọn tàu bay, thì chặn nổi bọt sẽ nuốt mất cú bấm và làm
     * hỏng cả việc chọn lẫn menu chuột phải sẵn có.
     *
     * Không dựa vào chuyện "lớp ẩn thì MapLibre không bắn sự kiện": đúng là hiện
     * nay `queryRenderedFeatures` bỏ qua lớp `visibility: none`, nhưng đó là chi
     * tiết nội bộ của thư viện, còn thứ đang đặt cược là chức năng đang khai thác.
     */
    private bindInteractions(): void {
        if (this.interactionsBound || !this.options.showTracks) return;
        this.interactionsBound = true;

        for (const layerId of this.tracks.interactiveLayerIds) {
            this.map.on('click', layerId, this.handleTrackClick);
            this.map.on('mouseenter', layerId, this.handlePointerEnter);
            this.map.on('mouseleave', layerId, this.handlePointerLeave);
        }
    }

    private handleTrackClick = (e: MapMouseEvent & { features?: GeoJSON.Feature[] }): void => {
        const callsign = e.features?.[0]?.properties?.callsign;
        if (typeof callsign !== 'string') return;
        // Chặn nổi bọt để handler bấm-ra-nền-trống của trang không bỏ chọn ngay
        // sau khi vừa chọn.
        e.originalEvent?.stopPropagation();
        this.setSelected(callsign);
        this.callbacks.onSelect?.(callsign);
    };

    private handlePointerEnter = (): void => {
        this.map.getCanvas().style.cursor = 'pointer';
    };

    private handlePointerLeave = (): void => {
        this.map.getCanvas().style.cursor = '';
    };

    private handleSnapshot = (snapshot: RadarSnapshot): void => {
        if (this.destroyed) return;
        this.latest = snapshot;
        this.history.ingest(snapshot);
        this.render(snapshot);
        this.callbacks.onSnapshot?.(snapshot);
    };

    private render(snapshot: RadarSnapshot): void {
        this.tracks.update(snapshot.tracks, this.selectedCallsign);
        this.vectors.update(snapshot.tracks, this.selectedCallsign);
        this.conflictPairs.update(
            snapshot.conflicts,
            this.callbacks.conflictLabel ?? defaultConflictLabel
        );

        const conflicts = new Set(
            snapshot.tracks.filter(t => t.inConflict).map(t => t.callsign)
        );
        this.trails.update(this.history, conflicts);
    }

    /** Đổi vệt đang chọn từ bên ngoài (ví dụ bấm ở bảng danh sách). */
    setSelected(callsign: string | null): void {
        if (this.selectedCallsign === callsign) return;
        this.selectedCallsign = callsign;
        if (this.latest) this.render(this.latest);
    }

    getSelected(): string | null {
        return this.selectedCallsign;
    }

    /** Cập nhật tuỳ chọn hiển thị; chỉ phần truyền vào bị đổi. */
    setOptions(partial: Partial<RadarScopeOptions>): void {
        this.options = { ...this.options, ...partial };
        // Bật một lớp nền hải đồ lần đầu thì lúc này nó mới cần được gắn. Gọi
        // trước `applyOptions()` để lớp vừa gắn nhận luôn cấu hình của nó.
        this.ensureAttached();
        this.applyOptions();
        // Bật vẽ vệt muộn (sau khi dựng) thì giờ mới đến lúc gắn sự kiện chuột.
        // `bindInteractions()` tự kiểm `showTracks` nên gọi vô điều kiện là an toàn.
        this.bindInteractions();
        if (this.latest) this.render(this.latest);
    }

    getOptions(): RadarScopeOptions {
        return this.options;
    }

    /**
     * Nạp nền hải đồ (lộ điểm, sân bay, ranh giới vùng trời).
     *
     * Dữ liệu tĩnh nên không đi qua `TrafficSource`. Trang nào không gọi hàm này
     * thì nền hải đồ rỗng — và vì các lớp tương ứng cũng mặc định tắt, chúng không
     * hề được gắn vào bản đồ. Đó chính là trường hợp của trang Mô phỏng trực tiếp.
     */
    setNavChart(chart: NavChart): void {
        this.navChart = chart;
        this.navPoints.setPoints(chart.fixes, chart.airports);
        this.airspaces.setAirspaces(chart.airspaces);
    }

    getNavChart(): NavChart {
        return this.navChart;
    }

    private applyOptions(): void {
        const o = this.options;
        this.tracks.setLabelFields(o.labelFields);
        this.tracks.setVisible(o.showTracks);
        this.tracks.setLabelsVisible(o.showLabels);
        this.vectors.setMinutes(o.speedVectorMinutes);
        this.vectors.setVisible(o.showSpeedVector);
        this.trails.setVisible(o.showHistoryTrail);
        this.rings.setVisible(o.showRangeRings);
        this.rings.configure(o.rangeRingCentre, o.rangeRingRadiiNm);

        // Hoa gió bám đúng tâm vòng cự ly: vạch phương vị chỉ có nghĩa khi đọc từ
        // cùng một tâm với các vòng. Bán kính mặc định là vòng ngoài cùng.
        this.compass.setVisible(o.showCompassRose);
        this.compass.configure(
            o.rangeRingCentre,
            o.compassRoseRadiusNm ?? Math.max(0, ...o.rangeRingRadiiNm)
        );

        this.navPoints.setVisible(o.showNavFixes || o.showNavAirports);
        this.navPoints.setKindsVisible(o.showNavFixes, o.showNavAirports);
        this.airspaces.setVisible(o.showSectorBoundaries);
        this.conflictPairs.setVisible(o.showConflictPairs);
    }

    /** Lát cắt gần nhất đã kết xuất. */
    getSnapshot(): RadarSnapshot | null {
        return this.latest;
    }

    /** Gỡ sạch: ngắt nguồn, gỡ lớp, gỡ handler. */
    destroy(): void {
        if (this.destroyed) return;
        this.destroyed = true;

        this.unsubscribe?.();
        this.unsubscribe = null;
        this.source.stop();

        this.map.off('idle', this.ensureAttached);
        this.map.off('styledata', this.ensureAttached);
        if (this.interactionsBound) {
            for (const layerId of this.tracks.interactiveLayerIds) {
                this.map.off('click', layerId, this.handleTrackClick);
                this.map.off('mouseenter', layerId, this.handlePointerEnter);
                this.map.off('mouseleave', layerId, this.handlePointerLeave);
            }
            this.interactionsBound = false;
        }

        // Style có thể đã bị gỡ trước khi tới đây (bản đồ bị remove); gỡ lớp lúc
        // đó ném lỗi, mà lỗi ấy không nói lên điều gì hữu ích.
        // Gỡ TẤT CẢ các lớp, không chỉ các lớp đang hoạt động: một lớp nền hải đồ
        // có thể đã được gắn rồi bị tắt lại, và nó vẫn còn trên bản đồ.
        try {
            for (const layer of [
                this.tracks,
                this.conflictPairs,
                this.vectors,
                this.trails,
                this.navPoints,
                this.compass,
                this.rings,
                this.airspaces,
            ]) {
                layer.detach();
            }
        } catch {
            /* bản đồ đã bị gỡ — không còn gì để dọn */
        }
        this.history.clear();
    }
}
