import React, { useEffect, useRef } from 'react';
import maplibregl, { Map as MapLibreMap } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { StatusBadge } from '../../components/ui';
import { useI18n } from '../../i18n';
import { logger } from '../../utils/Logger';
import type { TrainingAircraft } from '../../services/trainingApi';

/**
 * Màn hình ra-đa của phiên huấn luyện.
 *
 * Vì sao không dùng thẳng `components/OfflineMapView.tsx` như các trang dữ liệu
 * kịch bản: thành phần đó vẽ lại chỉ khi "dấu vân nội dung" đổi, mà dấu vân ấy
 * gồm *danh sách id* điểm chứ không gồm *toạ độ*. Với dữ liệu tĩnh (lộ điểm,
 * phân khu) thế là đúng và rẻ; với tàu bay đang bay thì id không đổi còn toạ độ
 * đổi liên tục, nên bản đồ sẽ đứng im. Trang này vì thế theo đúng khuôn
 * `modules/replay/ReplayMapViewer.tsx` — nguồn GeoJSON cập nhật tại chỗ qua
 * `setData`, không dựng lại lớp.
 *
 * Nhãn số hiệu đặt `text-allow-overlap: true` có chủ ý: với màn hình phục vụ
 * điều hành, giấu số hiệu đúng lúc hai tàu bay ở gần nhau là điều tuyệt đối
 * không được làm — mà đó lại chính là hành vi mặc định của MapLibre.
 */

const OFFLINE_STYLE = '/static/map/offline-style.json';
const PMTILES_ARCHIVE = '/static/tiles/world.pmtiles';
/** Bộ tile ngoại tuyến không đi kèm kho mã; dò một lần rồi mới chọn kiểu nền. */
const FALLBACK_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-nolabels-gl-style/style.json';

const SOURCE_ID = 'training-aircraft';
const ICON_LAYER = 'training-aircraft-icon';
const LABEL_LAYER = 'training-aircraft-label';
const ICON_NAME = 'training-plane';
const ICON_SELECTED = 'training-plane-selected';

/** Cụm Long Thành — Tân Sơn Nhất, nơi đặt bộ tàu bay tập mặc định. */
const DEFAULT_CENTER: [number, number] = [106.5, 10.5];
const DEFAULT_ZOOM = 8;

let styleUrlPromise: Promise<string> | null = null;
function resolveStyleUrl(): Promise<string> {
    if (!styleUrlPromise) {
        styleUrlPromise = fetch(PMTILES_ARCHIVE, { method: 'HEAD' })
            .then(r => (r.ok ? OFFLINE_STYLE : FALLBACK_STYLE))
            .catch(() => FALLBACK_STYLE);
    }
    return styleUrlPromise;
}

/** Vẽ ký hiệu tàu bay thành ImageData để nạp vào style. */
function planeIcon(stroke: string, fill: string): ImageData | null {
    const canvas = document.createElement('canvas');
    canvas.width = 24;
    canvas.height = 24;
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 2.5;
    ctx.fillStyle = fill;
    ctx.beginPath();
    ctx.moveTo(12, 2);
    ctx.lineTo(22, 20);
    ctx.lineTo(12, 15);
    ctx.lineTo(2, 20);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    return ctx.getImageData(0, 0, 24, 24);
}

function toFeatureCollection(
    aircraft: TrainingAircraft[],
    selected: string | null
): GeoJSON.FeatureCollection {
    return {
        type: 'FeatureCollection',
        features: aircraft.map(a => {
            const fl = a.altitude_ft != null ? Math.round(a.altitude_ft / 100) : null;
            const speed = a.speed_kt != null ? Math.round(a.speed_kt) : null;
            return {
                type: 'Feature' as const,
                geometry: { type: 'Point' as const, coordinates: [a.lon, a.lat] },
                properties: {
                    callsign: a.callsign,
                    heading: a.track_deg ?? 0,
                    isSelected: a.callsign === selected,
                    tag: [
                        fl != null ? `FL${String(fl).padStart(3, '0')}` : '',
                        speed != null ? `${speed}kt` : '',
                    ]
                        .filter(Boolean)
                        .join(' · '),
                },
            };
        }),
    };
}

interface Props {
    aircraft: TrainingAircraft[];
    selectedCallsign: string | null;
    onSelect: (callsign: string | null) => void;
    /** Thời gian mô phỏng, hiện góc bản đồ để thấy ngay phiên có đang chạy không. */
    simTime?: number;
    simSpeed?: number;
}

export const TrainingMapView: React.FC<Props> = ({
    aircraft,
    selectedCallsign,
    onSelect,
    simTime,
    simSpeed,
}) => {
    const { t } = useI18n();
    const containerRef = useRef<HTMLDivElement | null>(null);
    const mapRef = useRef<MapLibreMap | null>(null);
    const readyRef = useRef(false);
    // Hàm chọn tàu bay luôn đọc được bản mới nhất: handler `click` chỉ gắn một
    // lần lúc tạo bản đồ nên không được đóng gói `onSelect` của lần kết xuất đó.
    const onSelectRef = useRef(onSelect);
    onSelectRef.current = onSelect;
    // Bản mới nhất của dữ liệu, cho callback `load` dùng: bản đồ tạo bất đồng
    // bộ nên hiệu ứng đổ dữ liệu bên dưới thường chạy xong trước khi style load.
    const aircraftRef = useRef(aircraft);
    aircraftRef.current = aircraft;
    const selectedRef = useRef(selectedCallsign);
    selectedRef.current = selectedCallsign;

    useEffect(() => {
        if (!containerRef.current) return;
        let disposed = false;
        let created: MapLibreMap | null = null;

        void resolveStyleUrl().then(styleUrl => {
            if (disposed || !containerRef.current) return;
            const map = new maplibregl.Map({
                container: containerRef.current,
                style: styleUrl,
                center: DEFAULT_CENTER,
                zoom: DEFAULT_ZOOM,
                fadeDuration: 0,
                attributionControl: { compact: true },
            });
            created = map;
            mapRef.current = map;
            map.addControl(new maplibregl.NavigationControl(), 'top-left');
            map.addControl(new maplibregl.ScaleControl(), 'bottom-left');

            map.once('load', () => {
                if (disposed) return;
                const normal = planeIcon('#38bdf8', 'rgba(56, 189, 248, 0.25)');
                const selected = planeIcon('#fbbf24', 'rgba(251, 191, 36, 0.35)');
                if (normal) map.addImage(ICON_NAME, normal);
                if (selected) map.addImage(ICON_SELECTED, selected);

                map.addSource(SOURCE_ID, {
                    type: 'geojson',
                    data: { type: 'FeatureCollection', features: [] },
                });
                map.addLayer({
                    id: ICON_LAYER,
                    type: 'symbol',
                    source: SOURCE_ID,
                    layout: {
                        'icon-image': ['case', ['get', 'isSelected'], ICON_SELECTED, ICON_NAME],
                        'icon-rotate': ['get', 'heading'],
                        'icon-rotation-alignment': 'map',
                        'icon-allow-overlap': true,
                        'icon-ignore-placement': true,
                        'icon-size': 0.9,
                    },
                });
                map.addLayer({
                    id: LABEL_LAYER,
                    type: 'symbol',
                    source: SOURCE_ID,
                    layout: {
                        'text-field': ['format', ['get', 'callsign'], {}, '\n', {}, ['get', 'tag'], { 'font-scale': 0.85 }],
                        'text-font': ['Open Sans Bold', 'Arial Unicode MS Bold', 'Noto Sans Regular'],
                        'text-offset': [0, 1.6],
                        'text-anchor': 'top',
                        'text-size': 12,
                        'text-allow-overlap': true,
                        'text-ignore-placement': true,
                    },
                    paint: {
                        'text-color': '#e2e8f0',
                        'text-halo-color': '#0f172a',
                        'text-halo-width': 1.6,
                    },
                });

                map.on('click', ICON_LAYER, e => {
                    const callsign = e.features?.[0]?.properties?.callsign;
                    onSelectRef.current(typeof callsign === 'string' ? callsign : null);
                });
                map.on('mouseenter', ICON_LAYER, () => {
                    map.getCanvas().style.cursor = 'pointer';
                });
                map.on('mouseleave', ICON_LAYER, () => {
                    map.getCanvas().style.cursor = '';
                });

                readyRef.current = true;
                logger.info('TrainingMapView', `Bản đồ huấn luyện sẵn sàng (${styleUrl})`);
                // Lần đổ dữ liệu đầu tiên: hiệu ứng bên dưới đã chạy trước khi
                // style load xong nên nguồn còn rỗng.
                const source = map.getSource(SOURCE_ID) as maplibregl.GeoJSONSource | undefined;
                source?.setData(toFeatureCollection(aircraftRef.current, selectedRef.current));
            });
        });

        return () => {
            disposed = true;
            readyRef.current = false;
            if (created) created.remove();
            mapRef.current = null;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    // Cập nhật tại chỗ, không dựng lại lớp.
    useEffect(() => {
        const map = mapRef.current;
        if (!map || !readyRef.current) return;
        const source = map.getSource(SOURCE_ID) as maplibregl.GeoJSONSource | undefined;
        source?.setData(toFeatureCollection(aircraft, selectedCallsign));
    }, [aircraft, selectedCallsign]);

    // MapLibre chỉ đọc kích thước khung một lần lúc tạo; trang này nằm trong
    // lưới CSS nên phải theo dõi để canvas không khoá ở kích thước tạm thời.
    useEffect(() => {
        if (!containerRef.current) return;
        const observer = new ResizeObserver(() => mapRef.current?.resize());
        observer.observe(containerRef.current);
        return () => observer.disconnect();
    }, []);

    return (
        <div className="training-map">
            <div ref={containerRef} className="training-map__canvas" />

            {/* Nhãn hỗ trợ huấn luyện, không dùng cho khai thác thật */}
            <div className="training-map__badge">
                <StatusBadge tone="warning" label={t('header.nonOperational')} />
            </div>

            <div className="training-map__info">
                <div>
                    {t('training.map.aircraft')}: <strong>{aircraft.length}</strong>
                </div>
                {simTime != null && (
                    <div>
                        {t('training.map.simTime')}: <strong>{simTime.toFixed(0)}s</strong>
                        {simSpeed != null && ` (${simSpeed.toFixed(2)}x)`}
                    </div>
                )}
                {selectedCallsign && (
                    <div>
                        {t('training.map.selected')}: <strong>{selectedCallsign}</strong>
                    </div>
                )}
            </div>
        </div>
    );
};

export default TrainingMapView;
