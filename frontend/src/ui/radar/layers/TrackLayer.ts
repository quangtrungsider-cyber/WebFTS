/**
 * Lớp vệt ra-đa: ký hiệu tàu bay + khối dữ liệu (data block) đi kèm.
 *
 * Nhãn cố ý đặt `text-allow-overlap: true` và `icon-allow-overlap: true`. Mặc
 * định MapLibre giấu bớt nhãn khi chúng đè nhau — với bản đồ địa danh thì hợp lý,
 * với màn hình điều hành thì KHÔNG: số hiệu biến mất đúng lúc hai tàu bay tới gần
 * nhau là đúng lúc kiểm soát viên cần đọc nó nhất.
 */

import type { Map as MapLibreMap } from 'maplibre-gl';
import { RadarLayerBase, type RadarLayerSpec } from './RadarLayerBase';
import { registerTrackIcon, translucentFill } from './radarIcons';
import type { RadarPalette, RadarLabelFields } from '../RadarTheme';
import type { RadarTrack } from '../TrafficSource';

const SOURCE = 'radar-tracks';
const ICON_LAYER = 'radar-tracks-icon';
const LABEL_LAYER = 'radar-tracks-label';

const ICON_NORMAL = 'radar-track-normal';
const ICON_SELECTED = 'radar-track-selected';
const ICON_CONFLICT = 'radar-track-conflict';

/** Dựng khối dữ liệu nhiều dòng cạnh vệt. */
export function buildDataBlock(track: RadarTrack, fields: RadarLabelFields): string {
    const lines: string[] = [];
    if (fields.callsign) lines.push(track.callsign);
    if (fields.actype && track.actype) lines.push(track.actype);

    if (fields.altitude && track.altitudeFt != null) {
        // Mức bay là cách đọc độ cao quen thuộc trong buồng điều hành.
        let text = `FL${String(Math.round(track.altitudeFt / 100)).padStart(3, '0')}`;
        // Ngưỡng 100 ft/ph: dưới mức đó là dao động giữ mực, không phải leo/hạ.
        if (track.verticalSpeedFpm != null && Math.abs(track.verticalSpeedFpm) >= 100) {
            text += track.verticalSpeedFpm > 0 ? ' ↑' : ' ↓';
        }
        lines.push(text);
    }

    if (fields.speed && track.groundSpeedKt != null) {
        lines.push(`${Math.round(track.groundSpeedKt)}kt`);
    }
    return lines.join('\n');
}

export class TrackLayer extends RadarLayerBase {
    private palette: RadarPalette;
    private labelFields: RadarLabelFields;
    private labelsVisible = true;

    constructor(palette: RadarPalette, labelFields: RadarLabelFields) {
        super();
        this.palette = palette;
        this.labelFields = labelFields;
    }

    protected get sourceId(): string {
        return SOURCE;
    }

    protected layerSpecs(): RadarLayerSpec[] {
        return [
            {
                id: ICON_LAYER,
                type: 'symbol',
                layout: {
                    'icon-image': [
                        'case',
                        ['get', 'isSelected'], ICON_SELECTED,
                        ['get', 'inConflict'], ICON_CONFLICT,
                        ICON_NORMAL,
                    ],
                    'icon-rotate': ['get', 'trackDeg'],
                    'icon-rotation-alignment': 'map',
                    'icon-allow-overlap': true,
                    'icon-ignore-placement': true,
                    'icon-size': 0.75,
                },
            },
            {
                id: LABEL_LAYER,
                type: 'symbol',
                layout: {
                    'text-field': ['get', 'dataBlock'],
                    'text-font': ['Open Sans Bold', 'Arial Unicode MS Bold', 'Noto Sans Regular'],
                    'text-offset': [0, 1.4],
                    'text-anchor': 'top',
                    'text-size': 11,
                    'text-line-height': 1.1,
                    'text-allow-overlap': true,
                    'text-ignore-placement': true,
                },
                paint: {
                    'text-color': [
                        'case',
                        ['get', 'isSelected'], this.palette.trackSelected,
                        ['get', 'inConflict'], this.palette.trackConflict,
                        this.palette.label,
                    ],
                    'text-halo-color': this.palette.labelHalo,
                    'text-halo-width': 1.6,
                },
            },
        ];
    }

    attach(map: MapLibreMap, beforeId?: string): void {
        this.registerIcons(map);
        super.attach(map, beforeId);
        this.applyLabelVisibility();
    }

    private registerIcons(map: MapLibreMap): void {
        const p = this.palette;
        registerTrackIcon(map, ICON_NORMAL, p.track, translucentFill(p.track));
        registerTrackIcon(map, ICON_SELECTED, p.trackSelected, translucentFill(p.trackSelected, 0.4));
        registerTrackIcon(map, ICON_CONFLICT, p.trackConflict, translucentFill(p.trackConflict, 0.4));
    }

    /** Lớp nào nhận sự kiện bấm chuột để chọn vệt. */
    get interactiveLayerIds(): string[] {
        return [ICON_LAYER, LABEL_LAYER];
    }

    setPalette(palette: RadarPalette): void {
        this.palette = palette;
        if (this.map) this.registerIcons(this.map);
        if (!this.ready || !this.map) return;
        this.map.setPaintProperty(LABEL_LAYER, 'text-color', [
            'case',
            ['get', 'isSelected'], palette.trackSelected,
            ['get', 'inConflict'], palette.trackConflict,
            palette.label,
        ]);
        this.map.setPaintProperty(LABEL_LAYER, 'text-halo-color', palette.labelHalo);
    }

    setLabelFields(fields: RadarLabelFields): void {
        this.labelFields = fields;
    }

    /** Bật/tắt riêng khối dữ liệu, giữ nguyên ký hiệu vệt. */
    setLabelsVisible(visible: boolean): void {
        this.labelsVisible = visible;
        this.applyLabelVisibility();
    }

    private applyLabelVisibility(): void {
        if (!this.ready || !this.map?.getLayer(LABEL_LAYER)) return;
        this.map.setLayoutProperty(
            LABEL_LAYER,
            'visibility',
            this.isVisible() && this.labelsVisible ? 'visible' : 'none'
        );
    }

    setVisible(visible: boolean): void {
        super.setVisible(visible);
        this.applyLabelVisibility();
    }

    update(tracks: RadarTrack[], selectedCallsign: string | null): void {
        this.setData({
            type: 'FeatureCollection',
            features: tracks.map(track => ({
                type: 'Feature' as const,
                geometry: { type: 'Point' as const, coordinates: [track.lon, track.lat] },
                properties: {
                    callsign: track.callsign,
                    trackDeg: track.trackDeg ?? 0,
                    isSelected: track.callsign === selectedCallsign,
                    inConflict: track.inConflict,
                    dataBlock: buildDataBlock(track, this.labelFields),
                },
            })),
        });
        this.applyLabelVisibility();
    }
}
