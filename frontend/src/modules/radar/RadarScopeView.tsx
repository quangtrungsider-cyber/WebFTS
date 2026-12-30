import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { LngLatBounds, type Map as MapLibreMap } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { logger } from '../../utils/Logger';
import { createRadarMap } from '../../ui/radar/createRadarMap';
import { RadarScope, defaultConflictLabel } from '../../ui/radar/RadarScope';
import type { NavChart } from '../../ui/radar/NavChart';
import type { RadarConflict, RadarSnapshot, TrafficSource } from '../../ui/radar/TrafficSource';
import { RadarToolbar, type RadarToggleKey, type RadarViewOptions } from './RadarToolbar';
import { storage } from '../../utils/StorageManager';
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
    /**
     * Bật/tắt toàn màn hình. Bỏ trống thì thanh công cụ không hiện nút.
     *
     * Trạng thái do TRANG giữ (qua `useScopeFullscreen`) chứ không phải component
     * này: phần tử được phóng to là khung bố cục của trang — nó còn phải chứa cả
     * ô nhập huấn lệnh và băng cảnh báo, vốn nằm ngoài buồng ra-đa. Phần tử ngoài
     * phần tử toàn màn hình thì trình duyệt KHÔNG kết xuất, nên chọn sai phần tử
     * là mất ô nhập huấn lệnh.
     */
    onToggleFullscreen?: () => void;
    fullscreenActive?: boolean;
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

/**
 * Chờ bao lâu rồi đo lại lần cuối sau khi đổi kích thước, mili-giây.
 *
 * Lấy đúng 350 ms mà `PanelCollapseManager` của trang Mô phỏng trực tiếp dùng làm
 * lưới an toàn cho chuyển cảnh panel — cùng một bài toán, nên cùng một con số.
 */
const FULLSCREEN_SETTLE_MS = 350;

/** Khoá localStorage giữ lựa chọn lớp hiển thị của buồng ra-đa. */
const KHOA_LUU = 'radar-scope-options';

/**
 * Mặc định hiển thị của buồng ra-đa.
 *
 * Người dùng báo ngày 30/12/2026: *"vệt bay, nhãn… không tắt được thì làm sao
 * nhìn thấy gì phía sau"*. Bản trước BẬT cả 9 lớp cùng lúc, nên ngay khi mở
 * trang màn hình đã kín đặc — và vì lựa chọn không được lưu (xem `KHOA_LUU`
 * bên dưới), tắt xong nạp lại trang là bật hết trở lại. Hai thứ đó cộng lại
 * đúng là "không tắt được".
 *
 * Nguyên tắc chọn mặc định: **bật thứ cần để ĐIỀU HÀNH, tắt thứ chỉ để tham
 * khảo.** Không phải "bật ít cho đỡ rối" — bật thiếu thì kiểm soát viên không
 * làm được việc, mà đó là lỗi nặng hơn rối mắt.
 *
 *   BẬT  nhãn           — không có thì không biết tàu bay nào là tàu bay nào
 *   BẬT  vector tốc độ  — công cụ phát hiện xung đột bằng mắt, bỏ là mù
 *   BẬT  vệt lịch sử    — nay chỉ 6 chấm (24 giây), đủ đọc hướng; xem
 *                         `TrackHistoryBuffer.DEFAULT_HISTORY_OPTIONS`
 *   BẬT  cặp xung đột   — băng cảnh báo và bảng strip đang nói tới nó, màn
 *                         hình phải chỉ ra được *ở đâu*
 *   BẬT  lộ điểm + sân bay — cần để phát huấn lệnh DIRECT; thiếu thì chỉ còn
 *                         nền đen trống, đúng thứ làm màn hình vô dụng
 *   TẮT  vòng cự ly, hoa gió, ranh giới phân khu — đều là hình học TĨNH phủ
 *                         kín nền. Hữu ích khi cần, nhưng để sẵn thì chúng che
 *                         mất chính cái cần nhìn. Bật lại bằng một cú bấm, và
 *                         từ nay lựa chọn đó được NHỚ.
 */
const MAC_DINH: RadarViewOptions = {
    showLabels: true,
    showSpeedVector: true,
    showHistoryTrail: true,
    showConflictPairs: true,
    showNavFixes: true,
    showNavAirports: true,
    showRangeRings: false,
    showCompassRose: false,
    showSectorBoundaries: false,
    speedVectorMinutes: 1,
};

/**
 * Đọc lựa chọn đã lưu, trộn lên mặc định.
 *
 * Trộn chứ không thay thế: bản lưu cũ thiếu khoá mới thì khoá đó phải lấy mặc
 * định, nếu không người dùng cập nhật phiên bản sẽ mất một lớp mà không hiểu vì
 * sao. Chỉ nhận đúng kiểu dữ liệu mong đợi — localStorage là thứ người dùng sửa
 * tay được, và một `showLabels: "true"` dạng chuỗi sẽ lọt qua mọi phép kiểm.
 */
function doc_mac_dinh(): RadarViewOptions {
    const luu = storage.get<Partial<RadarViewOptions>>(KHOA_LUU, {}) ?? {};
    const ra: RadarViewOptions = { ...MAC_DINH };
    for (const khoa of Object.keys(MAC_DINH) as Array<keyof RadarViewOptions>) {
        const v = luu[khoa];
        if (typeof v === typeof MAC_DINH[khoa]) (ra[khoa] as typeof v) = v;
    }
    return ra;
}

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
    onToggleFullscreen,
    fullscreenActive = false,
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

    const [options, setOptions] = useState<RadarViewOptions>(doc_mac_dinh);

    // Lưu NGAY mỗi lần đổi. Không lưu thì tắt một lớp xong nạp lại trang là nó
    // bật lại — với người dùng thì đó chính là "tắt không được", không phải
    // "quên lưu". Lưu `options` chứ KHÔNG phải `effectiveOptions`: cái sau đã bị
    // ép tắt theo tình trạng nền hải đồ, ghi nó xuống là biến một lần thiếu dữ
    // liệu tạm thời thành lựa chọn vĩnh viễn của người dùng.
    useEffect(() => {
        storage.set(KHOA_LUU, options);
    }, [options]);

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

    /**
     * Ép MapLibre đọc lại kích thước khung NGAY BÂY GIỜ.
     *
     * Bỏ qua khi khung đang 0×0 (trang bị `display:none`, hoặc đang giữa hai bước
     * bố cục): gọi `resize()` lúc đó khoá canvas ở kích thước suy biến, và mọi lần
     * gọi sau cũng không gỡ ra được vì MapLibre coi như không có gì đổi. Đây đúng
     * là cái bẫy mà `PanelCollapseManager.resizeMapNow()` của trang Mô phỏng trực
     * tiếp đã phải chặn.
     */
    const resizeMapNow = useCallback(() => {
        const map = mapRef.current;
        const element = containerRef.current;
        if (!map || !element) return;
        if (element.clientWidth === 0 || element.clientHeight === 0) return;
        try {
            // `resize()` giữ nguyên tâm và mức thu phóng — khung nhìn rộng ra chứ
            // không nhảy. Nhờ vậy vào/ra toàn màn hình không làm mất chỗ đang xem.
            map.resize();
        } catch (exc) {
            logger.warn('RadarScopeView', 'map.resize() hỏng:', exc);
        }
    }, []);

    // MapLibre chỉ đọc kích thước khung một lần lúc tạo; trang này nằm trong lưới
    // CSS nên phải theo dõi để canvas không khoá ở kích thước tạm thời.
    useEffect(() => {
        if (!containerRef.current) return;
        const observer = new ResizeObserver(() => resizeMapNow());
        observer.observe(containerRef.current);
        return () => observer.disconnect();
    }, [resizeMapNow]);

    /**
     * Vào/ra toàn màn hình: đo lại ở cả hai mốc, khung hình kế tiếp VÀ sau khi
     * mọi thứ lắng.
     *
     * `ResizeObserver` ở trên về nguyên tắc đã đủ, nhưng chỉ về nguyên tắc. Trình
     * duyệt đổi kích thước phần tử toàn màn hình theo NHIỀU bước (lấy màn hình,
     * ẩn thanh công cụ, trả lại vùng an toàn), và mỗi bước là một lần bố cục
     * riêng; thêm nữa `ResizeObserver` không bắn khi chỉ có khung nhìn đổi mà hộp
     * của phần tử thì không. Thiếu một nhịp nào là canvas lệch hẳn với khung nhìn
     * — nghĩa là bấm vào một vệt lại chọn trúng vệt khác, lỗi tệ nhất có thể có
     * trên màn hình điều hành.
     *
     * Cùng một cách chữa mà `changeMapStyle` trong `ui/map/MapDisplay.ts` dùng sau
     * khi đổi style (ở đó là `map.once('idle', ...)`): đừng tin một mốc duy nhất.
     */
    useEffect(() => {
        let frame: number | null = null;
        let settle: number | null = null;

        const schedule = () => {
            if (frame === null) {
                frame = requestAnimationFrame(() => {
                    frame = null;
                    resizeMapNow();
                });
            }
            if (settle !== null) window.clearTimeout(settle);
            settle = window.setTimeout(() => {
                settle = null;
                resizeMapNow();
            }, FULLSCREEN_SETTLE_MS);
        };

        document.addEventListener('fullscreenchange', schedule);
        // Chế độ dự phòng trong trang không bắn `fullscreenchange`; nó đổi lớp CSS,
        // nên bám theo chính giá trị prop.
        schedule();

        return () => {
            document.removeEventListener('fullscreenchange', schedule);
            if (frame !== null) cancelAnimationFrame(frame);
            if (settle !== null) window.clearTimeout(settle);
        };
    }, [fullscreenActive, resizeMapNow]);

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
                onToggleFullscreen={onToggleFullscreen}
                fullscreenActive={fullscreenActive}
            />

            {children}
        </div>
    );
};

export default RadarScopeView;
