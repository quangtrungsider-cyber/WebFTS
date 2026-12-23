/**
 * Khung chung cho một nhóm lớp GeoJSON của buồng ra-đa.
 *
 * Mỗi tính năng ra-đa (vệt, vector tốc độ, vệt lịch sử, vòng cự ly) đều lặp lại
 * đúng một chuỗi việc với MapLibre: bảo đảm nguồn tồn tại → thêm các lớp vẽ →
 * `setData` mỗi nhịp → bật/tắt → gỡ sạch khi rời trang. Gom vào đây để bốn lớp
 * kia chỉ còn phần thật sự riêng của chúng là hình học và kiểu vẽ.
 *
 * Lưu ý về vòng đời MapLibre: đổi style (`setStyle`) thì MỌI nguồn và lớp do mã
 * ứng dụng thêm vào đều bị xoá sạch. Nên `attach()` phải gọi lại được nhiều lần
 * mà không nổ, và mọi phương thức phải chịu được việc nguồn tạm thời biến mất.
 */

import type { Map as MapLibreMap, GeoJSONSource, LayerSpecification } from 'maplibre-gl';

/** GeoJSON rỗng — dùng làm dữ liệu khởi tạo và để dọn lớp. */
export const EMPTY_COLLECTION: GeoJSON.FeatureCollection = {
    type: 'FeatureCollection',
    features: [],
};

/**
 * Đặc tả lớp vẽ, bỏ `source` vì lớp cơ sở tự gắn.
 *
 * Phải là `Omit` PHÂN PHỐI trên hợp (`T extends any ? Omit<T, 'source'> : never`).
 * `Omit<LayerSpecification, 'source'>` thường sẽ thu hợp đó về phần giao của các
 * khoá, làm mất những trường chỉ có ở một số loại lớp — `filter` là ví dụ, và
 * `RangeRingLayer` cần nó để tách vòng (LineString) khỏi nhãn (Point).
 */
type DistributiveOmitSource<T> = T extends unknown ? Omit<T, 'source'> : never;
export type RadarLayerSpec = DistributiveOmitSource<LayerSpecification> & { id: string };

export abstract class RadarLayerBase {
    protected map: MapLibreMap | null = null;
    private attached = false;
    private visible = true;

    /** Id nguồn GeoJSON, duy nhất trong một bản đồ. */
    protected abstract get sourceId(): string;

    /** Các lớp vẽ đọc từ nguồn trên, theo đúng thứ tự chồng lớp mong muốn. */
    protected abstract layerSpecs(): RadarLayerSpec[];

    /**
     * Id lớp dưới cùng của nhóm — mốc để nhóm khác chèn xuống phía dưới.
     *
     * `undefined` khi nhóm không khai báo lớp nào, điều không xảy ra với các lớp
     * hiện có nhưng vẫn phải chịu được.
     */
    get bottomLayerId(): string | undefined {
        return this.layerSpecs()[0]?.id;
    }

    /**
     * Gắn nguồn và lớp vào bản đồ.
     *
     * Tự chữa lành và gọi lại bao nhiêu lần cũng được: điều kiện thoát sớm đòi
     * HỎI LẠI bản đồ xem nguồn còn đó không, chứ không chỉ tin vào cờ `attached`.
     * Nhờ vậy sau khi đổi style (MapLibre xoá sạch nguồn và lớp của ứng dụng),
     * lần gọi kế tiếp tự dựng lại mà không cần ai báo trước.
     *
     * `beforeId` quyết định chỗ chèn. KHÔNG truyền thì `addLayer` đặt lên TRÊN
     * CÙNG, và đó chính là cái bẫy: một nhóm lớp được bật muộn (nền hải đồ chỉ
     * bật sau khi dữ liệu dẫn đường về) sẽ nằm đè lên ký hiệu vệt tàu bay. Bên
     * gọi phải nói rõ nó muốn chèn xuống dưới lớp nào.
     *
     * Nhiều lớp trong cùng nhóm dùng chung một `beforeId` vẫn giữ đúng thứ tự
     * tương đối với nhau: mỗi lớp được chèn ngay trước `beforeId`, nên lớp thêm
     * sau nằm trên lớp thêm trước.
     */
    attach(map: MapLibreMap, beforeId?: string): void {
        this.map = map;
        if (this.attached && map.getSource(this.sourceId)) return;

        if (!map.getSource(this.sourceId)) {
            map.addSource(this.sourceId, { type: 'geojson', data: EMPTY_COLLECTION });
        }
        for (const spec of this.layerSpecs()) {
            if (map.getLayer(spec.id)) continue;
            map.addLayer({ ...spec, source: this.sourceId } as LayerSpecification, beforeId);
        }
        this.attached = true;
        this.applyVisibility();
    }

    /** Đã gắn và nguồn còn sống hay chưa. */
    protected get ready(): boolean {
        return this.attached && !!this.map?.getSource(this.sourceId);
    }

    /**
     * Nguồn hoặc lớp nào đó đang thiếu, tức là cần `attach()` lại.
     *
     * Hỏi thẳng bản đồ chứ không tin cờ nội bộ: sau `setStyle`, MapLibre xoá hết
     * nguồn và lớp của ứng dụng mà không báo cho ai cả.
     */
    needsAttach(map: MapLibreMap): boolean {
        if (!map.getSource(this.sourceId)) return true;
        return this.layerSpecs().some(spec => !map.getLayer(spec.id));
    }

    /** Đổ dữ liệu mới. Bỏ qua lặng lẽ khi nguồn chưa sẵn sàng. */
    protected setData(data: GeoJSON.FeatureCollection): void {
        if (!this.ready) return;
        const source = this.map?.getSource(this.sourceId) as GeoJSONSource | undefined;
        source?.setData(data);
    }

    setVisible(visible: boolean): void {
        this.visible = visible;
        this.applyVisibility();
    }

    isVisible(): boolean {
        return this.visible;
    }

    private applyVisibility(): void {
        if (!this.attached || !this.map) return;
        const value = this.visible ? 'visible' : 'none';
        for (const spec of this.layerSpecs()) {
            if (this.map.getLayer(spec.id)) {
                this.map.setLayoutProperty(spec.id, 'visibility', value);
            }
        }
    }

    /** Gỡ lớp rồi gỡ nguồn — đúng thứ tự, vì MapLibre từ chối xoá nguồn còn lớp dùng. */
    detach(): void {
        const map = this.map;
        if (map) {
            for (const spec of this.layerSpecs()) {
                if (map.getLayer(spec.id)) map.removeLayer(spec.id);
            }
            if (map.getSource(this.sourceId)) map.removeSource(this.sourceId);
        }
        this.attached = false;
        this.map = null;
    }
}
