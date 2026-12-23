import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { LngLatBounds, type Map as MapLibreMap } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { logger } from '../../utils/Logger';
import { createRadarMap } from '../../ui/radar/createRadarMap';
import { RadarScope, defaultConflictLabel } from '../../ui/radar/RadarScope';
import type { NavChart } from '../../ui/radar/NavChart';
import type { RadarConflict, RadarSnapshot, TrafficSource } from '../../ui/radar/TrafficSource';
import { RadarToolbar, type RadarToggleKey, type RadarViewOptions } from './RadarToolbar';
import '../../styles/pages/radar.css';

/**
 * Vỏ React cho buồng ra-đa dùng chung — **màn hình tổng hợp nền đen**.
 *
 * Thành phần này KHÔNG chứa logic ra-đa — toàn bộ phần kết xuất nằm ở
 * `ui/radar/RadarScope.ts`, vốn là mã TypeScript thuần gắn thẳng vào MapLibre.
 * Tách như vậy vì trang Mô phỏng trực tiếp là ứng dụng DOM cũ, không phải React:
 * nếu nhét logic vào component thì trang kia không dùng lại được, và ta quay về
 * đúng chỗ phải nhân bản mã.
 *
 * Bản đồ ở đây do `createRadarMap` dựng, và nó KHÔNG có bản đồ nền — chỉ một lớp
 * nền màu, rồi các lớp ra-đa vẽ lên trên. Kiểm soát viên không nhìn ảnh vệ tinh
 * hay địa hình; xem ghi chú đầu `createRadarMap.ts` về việc vì sao vẫn giữ
 * MapLibre thay vì chuyển sang canvas thuần.
 *
 * `source` phải là thể hiện ỔN ĐỊNH (bọc `useMemo` ở trang gọi). Mỗi lần đổi
 * `source` là một lần dựng lại bản đồ, mà dựng lại bản đồ thì mất hết vệt lịch sử
 * đang tích.
 */

interface Props {
    /** Nguồn dữ liệu — quyết định buồng ra-đa đang soi node nào. */
    source: TrafficSource;
    selectedCallsign: string | null;
    onSelect: (callsign: string | null) => void;
    /** Nhận mỗi lát cắt, để trang cập nhật bảng danh sách bên cạnh. */
    onSnapshot?: (snapshot: RadarSnapshot) => void;
    /**
     * Chuỗi nhãn đặt giữa đường nối cặp xung đột.
     *
     * Trang cấp để chuỗi đi qua lớp i18n — `ui/radar/` không nhúng văn bản hiển
     * thị. Bỏ trống thì buồng ra-đa dùng dạng gọn không chữ.
     */
    onConflictLabel?: (conflict: RadarConflict) => string;
    /**
     * Nền hải đồ: lộ điểm, sân bay, ranh giới vùng trời.
     *
     * `null` nghĩa là chưa nạp xong (hoặc trang không dùng) — lúc đó nhóm nút nền
     * hải đồ bị khoá và không lớp nào của nó được gắn vào bản đồ.
     */
    navChart?: NavChart | null;
    /** Tâm ban đầu `[lon, lat]`. */
    initialCentre?: [number, number];
    initialZoom?: number;
    /** Tâm vòng cự ly `[lon, lat]`; bỏ trống thì lấy theo `initialCentre`. */
    rangeRingCentre?: [number, number] | null;
    /**
     * Tự thu phóng vào vùng có tàu bay ở lát cắt ĐẦU TIÊN có dữ liệu.
     * Chỉ làm một lần: tự canh khung mỗi nhịp sẽ giật bản đồ dưới tay người dùng.
     */
    autoFit?: boolean;
    /** Nội dung phủ lên góc bản đồ (nhãn trạng thái, đồng hồ phiên...). */
    children?: React.ReactNode;
}

/** Cụm Long Thành — Tân Sơn Nhất, nơi đặt bộ tàu bay tập mặc định. */
const DEFAULT_CENTRE: [number, number] = [106.9, 10.9];
const DEFAULT_ZOOM = 9;

/** Đệm quanh khung tự canh, điểm ảnh. */
const FIT_PADDING = 90;
/** Mức thu phóng tối đa khi tự canh — tránh phóng sát vào một tàu bay đơn độc. */
const FIT_MAX_ZOOM = 11;

/**
 * Bộ bán kính vòng cự ly của buồng tập, hải lý.
 *
 * 10/20/40 là các mốc quen thuộc của màn hình tiếp cận; vòng 40 NM cũng là nơi đặt
 * hoa gió, nên nó phải đủ lớn để bao vùng tập mà vẫn nằm trong khung nhìn mặc định.
 */
const TRAINING_RANGE_RINGS_NM = [10, 20, 40];

export const RadarScopeView: React.FC<Props> = ({
    source,
    selectedCallsign,
    onSelect,
    onSnapshot,
    onConflictLabel,
    navChart = null,
    initialCentre = DEFAULT_CENTRE,
    initialZoom = DEFAULT_ZOOM,
    rangeRingCentre,
    autoFit = true,
    children,
}) => {
    const containerRef = useRef<HTMLDivElement | null>(null);
    const mapRef = useRef<MapLibreMap | null>(null);
    const scopeRef = useRef<RadarScope | null>(null);
    const hasFitted = useRef(false);

    // Handler mới nhất, cho callback gắn một lần lúc dựng buồng ra-đa dùng.
    const onSelectRef = useRef(onSelect);
    onSelectRef.current = onSelect;
    const onSnapshotRef = useRef(onSnapshot);
    onSnapshotRef.current = onSnapshot;
    const onConflictLabelRef = useRef(onConflictLabel);
    onConflictLabelRef.current = onConflictLabel;
    // Nền hải đồ mới nhất: bản đồ dựng BẤT ĐỒNG BỘ, nên lúc nó dựng xong thì
    // `useEffect` theo dõi `navChart` có thể đã chạy từ lâu với một scope khác (hoặc
    // chưa có scope nào). Đọc qua ref ngay trong `.then()` là chỗ duy nhất chắc chắn.
    const navChartRef = useRef(navChart);
    navChartRef.current = navChart;

    // Nền hải đồ có dữ liệu thật hay không. Chart rỗng (mọi nguồn đều hỏng) cũng
    // tính là CHƯA sẵn sàng: bật một lớp không có gì để vẽ chỉ gây hiểu nhầm.
    const navChartReady = Boolean(
        navChart
        && (navChart.fixes.length > 0
            || navChart.airports.length > 0
            || navChart.airspaces.length > 0)
    );

    const [options, setOptions] = useState<RadarViewOptions>({
        showLabels: true,
        showSpeedVector: true,
        showHistoryTrail: true,
        // Buồng tập BẬT sẵn đường nối cặp xung đột: đó là thứ mà cả băng cảnh
        // báo lẫn bảng strip đang nói tới, nên màn hình phải chỉ ra được *ở đâu*.
        // Trang Mô phỏng trực tiếp để tắt (xem `LiveRadarBridge`), và khi tắt thì
        // lớp này không được gắn vào bản đồ chút nào.
        showConflictPairs: true,
        showRangeRings: true,
        // Nền hải đồ mặc định BẬT trên màn hình tổng hợp: bỏ bản đồ nền mà cũng
        // không có hoa gió, lộ điểm hay ranh giới thì còn lại đúng một nền đen
        // trống — chính là thứ làm màn hình vô dụng.
        showCompassRose: true,
        showNavFixes: true,
        showNavAirports: true,
        showSectorBoundaries: true,
        speedVectorMinutes: 1,
    });

    /**
     * Tuỳ chọn thật sự đẩy xuống buồng ra-đa.
     *
     * Ba lớp phụ thuộc dữ liệu dẫn đường bị ép TẮT khi chưa có dữ liệu, thay vì
     * gắn lớp rỗng rồi để nút sáng mà màn hình không đổi. Hoa gió không nằm trong
     * nhóm này: nó chỉ là hình học quanh tâm cự ly, không cần nguồn nào cả.
     */
    const effectiveOptions = useMemo<RadarViewOptions>(
        () => ({
            ...options,
            showNavFixes: options.showNavFixes && navChartReady,
            showNavAirports: options.showNavAirports && navChartReady,
            showSectorBoundaries: options.showSectorBoundaries && navChartReady,
        }),
        [options, navChartReady]
    );
    const effectiveOptionsRef = useRef(effectiveOptions);
    effectiveOptionsRef.current = effectiveOptions;

    /** Canh khung vào toàn bộ vệt đang có. */
    const fitToTracks = useCallback((snapshot: RadarSnapshot) => {
        const map = mapRef.current;
        if (!map || snapshot.tracks.length === 0) return;

        const bounds = new LngLatBounds();
        for (const track of snapshot.tracks) bounds.extend([track.lon, track.lat]);
        // Một tàu bay duy nhất cho khung suy biến; `maxZoom` đã chặn nên vẫn an toàn.
        map.fitBounds(bounds, { padding: FIT_PADDING, maxZoom: FIT_MAX_ZOOM, duration: 600 });
    }, []);

    // Dựng bản đồ + buồng ra-đa. Chạy lại khi đổi nguồn.
    useEffect(() => {
        if (!containerRef.current) return;
        let disposed = false;
        hasFitted.current = false;

        void createRadarMap(containerRef.current, {
            centre: initialCentre,
            zoom: initialZoom,
        }).then(map => {
            if (disposed) {
                map.remove();
                return;
            }
            mapRef.current = map;

            const scope = new RadarScope(
                map,
                source,
                {
                    rangeRingCentre: rangeRingCentre ?? initialCentre,
                    showRangeRings: true,
                    rangeRingRadiiNm: TRAINING_RANGE_RINGS_NM,
                },
                {
                    onSelect: callsign => onSelectRef.current(callsign),
                    conflictLabel: conflict =>
                        (onConflictLabelRef.current ?? defaultConflictLabel)(conflict),
                    onSnapshot: snapshot => {
                        onSnapshotRef.current?.(snapshot);
                        if (autoFit && !hasFitted.current && snapshot.tracks.length > 0) {
                            hasFitted.current = true;
                            fitToTracks(snapshot);
                        }
                    },
                }
            );
            scopeRef.current = scope;
            // Áp tuỳ chọn và nền hải đồ ĐANG CÓ trước khi chạy: hai `useEffect`
            // bên dưới chỉ bắn khi giá trị đổi, nên một buồng ra-đa dựng muộn sẽ
            // không bao giờ nhận được chúng nếu chỉ trông vào đó.
            scope.setOptions(effectiveOptionsRef.current);
            if (navChartRef.current) scope.setNavChart(navChartRef.current);
            scope.start();

            // Bấm ra nền trống thì bỏ chọn. Handler của vệt đã chặn nổi bọt nên
            // hai việc này không giẫm lên nhau.
            map.on('click', () => onSelectRef.current(null));
            logger.info('RadarScopeView', `Buồng ra-đa dựng xong cho nguồn "${source.id}"`);
        });

        return () => {
            disposed = true;
            scopeRef.current?.destroy();
            scopeRef.current = null;
            mapRef.current?.remove();
            mapRef.current = null;
        };
        // `initialCentre`/`initialZoom` cố ý không nằm trong danh sách phụ thuộc:
        // chúng chỉ là giá trị khởi tạo, đổi chúng mà dựng lại bản đồ thì người
        // dùng mất khung nhìn đang xem.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [source]);

    // Đồng bộ vệt đang chọn từ bên ngoài (bấm ở bảng danh sách).
    useEffect(() => {
        scopeRef.current?.setSelected(selectedCallsign);
    }, [selectedCallsign]);

    // Tâm vòng cự ly có thể đổi SAU khi bản đồ dựng xong: trang huấn luyện lấy
    // tâm từ bài tập đang chạy, mà trạng thái phiên về muộn hơn lần kết xuất đầu.
    // Không có hiệu ứng này thì vòng cự ly và hoa gió vĩnh viễn nằm ở tâm khởi
    // tạo, và người dùng đọc cự ly từ sai gốc — lỗi im lặng đúng nghĩa.
    useEffect(() => {
        if (rangeRingCentre === undefined) return;
        scopeRef.current?.setOptions({ rangeRingCentre });
    }, [rangeRingCentre]);

    // Đổi tuỳ chọn hiển thị.
    useEffect(() => {
        scopeRef.current?.setOptions(effectiveOptions);
    }, [effectiveOptions]);

    // Nạp nền hải đồ khi trang lấy xong. Chạy cả khi `navChart` là `null` để lần
    // dựng lại bản đồ (đổi nguồn) không bỏ sót dữ liệu đã có trong tay.
    useEffect(() => {
        if (navChart) scopeRef.current?.setNavChart(navChart);
    }, [navChart, source]);

    // MapLibre chỉ đọc kích thước khung một lần lúc tạo; trang này nằm trong lưới
    // CSS nên phải theo dõi để canvas không khoá ở kích thước tạm thời.
    useEffect(() => {
        if (!containerRef.current) return;
        const observer = new ResizeObserver(() => mapRef.current?.resize());
        observer.observe(containerRef.current);
        return () => observer.disconnect();
    }, []);

    const toggle = useCallback(
        (key: RadarToggleKey) => setOptions(prev => ({ ...prev, [key]: !prev[key] })),
        []
    );

    const setSpeedVectorMinutes = useCallback(
        (minutes: number) => setOptions(prev => ({ ...prev, speedVectorMinutes: minutes })),
        []
    );

    const recentre = useCallback(() => {
        const snapshot = scopeRef.current?.getSnapshot();
        if (snapshot && snapshot.tracks.length > 0) {
            fitToTracks(snapshot);
        } else {
            mapRef.current?.easeTo({ center: initialCentre, zoom: initialZoom, duration: 500 });
        }
    }, [fitToTracks, initialCentre, initialZoom]);

    return (
        <div className="radar-scope">
            <div ref={containerRef} className="radar-scope__canvas" />

            <RadarToolbar
                options={effectiveOptions}
                onToggle={toggle}
                onSpeedVectorMinutes={setSpeedVectorMinutes}
                onRecentre={recentre}
                navChartReady={navChartReady}
            />

            {children}
        </div>
    );
};

export default RadarScopeView;
