/**
 * Nối hai ô đánh dấu "Speed Vectors" / "Range Rings" của trang Mô phỏng trực tiếp
 * vào buồng ra-đa dùng chung.
 *
 * Cố ý KHÔNG đặt trong `ui/panels/left/DisplayOptionsPanel.ts`: tệp đó đã 1279
 * dòng, vượt xa mức 500 dòng mà dự án tự đặt, nên thêm vào đấy là làm tình hình
 * tệ thêm. Hai lớp này cũng không thuộc `DisplayOptions` của bộ kết xuất cũ — chúng
 * do `ui/radar/` vẽ — nên để cạnh phần mã sở hữu chúng là đúng chỗ hơn.
 *
 * Ghi nhớ lựa chọn vào `storage` theo đúng quy ước sẵn có của panel (khoá trùng
 * tên id của ô đánh dấu), để lần mở trang sau còn nhớ.
 */

import { storage } from '../../utils/StorageManager';
import { logger } from '../../utils/Logger';
import type { LiveRadarBridge } from './LiveRadarBridge';

const KEY_SPEED_VECTORS = 'show-speed-vectors';
const KEY_RANGE_RINGS = 'show-range-rings';

/**
 * Gắn sự kiện cho hai ô đánh dấu và áp lại lựa chọn đã lưu.
 *
 * Mặc định khi chưa có gì trong `storage` là TẮT: trang này đang khai thác thật,
 * nên lần đầu mở sau khi cập nhật phải trông y như trước.
 */
export function bindLiveRadarControls(bridge: LiveRadarBridge): void {
    bindToggle(KEY_SPEED_VECTORS, value => bridge.setSpeedVectorVisible(value));
    bindToggle(KEY_RANGE_RINGS, value => bridge.setRangeRingsVisible(value));
}

function bindToggle(elementId: string, apply: (value: boolean) => void): void {
    const checkbox = document.getElementById(elementId) as HTMLInputElement | null;
    if (!checkbox) {
        // Trang nào không có ô này thì bỏ qua — buồng ra-đa vẫn chạy, chỉ là
        // không có nút bật.
        logger.debug('liveRadarControls', `Không thấy ô đánh dấu #${elementId}`);
        return;
    }

    const saved = storage.get<boolean>(elementId) ?? false;
    checkbox.checked = saved;
    apply(saved);

    checkbox.addEventListener('change', event => {
        const value = (event.target as HTMLInputElement).checked;
        storage.set(elementId, value);
        apply(value);
    });
}
