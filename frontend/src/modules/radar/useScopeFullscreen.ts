import { useCallback, useEffect, useRef, useState } from 'react';
import { logger } from '../../utils/Logger';

/**
 * Chế độ toàn màn hình cho buồng ra-đa.
 *
 * ## Vì sao dùng Fullscreen API thật chứ không chỉ phóng to trong trang
 *
 * Kiểm soát viên nhìn màn hình ra-đa chiếm **trọn màn hình vật lý**. Phóng to
 * trong trang vẫn để lại thanh địa chỉ, thanh dấu trang và thanh tác vụ — chỗ đó
 * đáng lẽ là vùng trời. Chỉ `requestFullscreen()` mới lấy được những điểm ảnh ấy.
 *
 * ## Vì sao vẫn phải có đường dự phòng
 *
 * `requestFullscreen()` TỪ CHỐI được, và từ chối thật: không có cử chỉ người dùng
 * (phím tắt phát từ mã, không từ sự kiện tin cậy), iframe thiếu `allowfullscreen`,
 * chính sách thiết bị khoá, hoặc trình duyệt đời cũ không có API. Nếu lúc đó
 * không làm gì thì người dùng bấm nút mà màn hình đứng im — đúng kiểu hỏng im
 * lặng. Nên khi bị từ chối, hook rơi sang **chế độ dự phòng trong trang**: cùng
 * một bố cục, chỉ khác là phủ kín khung nhìn bằng `position: fixed` thay vì lấy
 * cả màn hình. Trang phân biệt hai chế độ qua `fallback` để áp thêm lớp CSS.
 *
 * Có cả lưới an toàn cho trường hợp tệ nhất: trình duyệt KHÔNG từ chối mà cũng
 * không vào toàn màn hình (đã gặp với một số chính sách doanh nghiệp). Quá
 * `FALLBACK_TIMEOUT_MS` mà `fullscreenchange` chưa bắn thì coi như bị từ chối.
 *
 * ## Phím tắt
 *
 * Theo đúng quy ước sẵn có của dự án: trang Mô phỏng trực tiếp đã dùng
 * **Ctrl/Cmd+Shift+F** cho chế độ bản đồ toàn khung (xem
 * `ui/panels/PanelCollapseManager.ts`), nên ở đây giữ nguyên tổ hợp đó. Thêm hai
 * lối tắt nữa cho người đang làm việc bằng một tay:
 *
 *   * **F** trần — chỉ khi con trỏ không nằm trong ô nhập. Buồng tập có ô nhập
 *     huấn lệnh luôn mở, nên không chặn thì gõ `FL240` sẽ nhảy toàn màn hình.
 *   * **F11** — phản xạ của người dùng Windows. Chặn hành vi mặc định để toàn
 *     màn hình của trình duyệt (chỉ ẩn thanh công cụ, không đổi bố cục) không
 *     chen ngang chế độ của trang.
 *   * **Esc** thoát. Ở chế độ toàn màn hình thật thì chính trình duyệt xử lý Esc
 *     và ta nhận lại qua `fullscreenchange`; nhánh dưới đây là cho chế độ dự
 *     phòng, nơi không ai xử lý hộ.
 *
 * Bộ nghe gắn vào `document` nhưng **sống theo vòng đời component**, nên nó không
 * tồn tại khi người dùng rời trang — khác với các phím tắt của ứng dụng DOM cũ
 * vốn gắn vĩnh viễn.
 */

/** Chờ `fullscreenchange` bao lâu trước khi coi như trình duyệt từ chối. */
const FALLBACK_TIMEOUT_MS = 600;

export type ScopeFullscreenMode = 'off' | 'native' | 'inpage';

export interface ScopeFullscreen {
    /** Đang ở chế độ toàn màn hình (gồm cả đường dự phòng trong trang). */
    active: boolean;
    /** Đang chạy bằng đường dự phòng vì không vào được toàn màn hình thật. */
    fallback: boolean;
    /** Trình duyệt có cho phép toàn màn hình không — dùng để chú thích nút. */
    supported: boolean;
    toggle: () => void;
    enter: () => void;
    exit: () => void;
}

interface Options {
    /** Tắt hẳn hook (kể cả phím tắt). Mặc định bật. */
    enabled?: boolean;
}

/** Con trỏ đang nằm trong ô nhập chữ — lúc đó phím trần là ký tự, không phải lệnh. */
function isTypingTarget(target: EventTarget | null): boolean {
    if (!(target instanceof HTMLElement)) return false;
    const tag = target.tagName;
    return (
        tag === 'INPUT'
        || tag === 'TEXTAREA'
        || tag === 'SELECT'
        || target.isContentEditable
    );
}

export function useScopeFullscreen(
    targetRef: React.RefObject<HTMLElement | null>,
    { enabled = true }: Options = {}
): ScopeFullscreen {
    const [mode, setMode] = useState<ScopeFullscreenMode>('off');
    // Handler phím gắn MỘT lần, nên nó phải đọc chế độ hiện tại qua ref.
    const modeRef = useRef<ScopeFullscreenMode>('off');
    modeRef.current = mode;
    const timerRef = useRef<number | null>(null);

    const supported =
        typeof document !== 'undefined' && document.fullscreenEnabled === true;

    const clearTimer = useCallback(() => {
        if (timerRef.current !== null) {
            window.clearTimeout(timerRef.current);
            timerRef.current = null;
        }
    }, []);

    const enter = useCallback(() => {
        const element = targetRef.current;
        if (!element) return;
        clearTimer();

        if (!supported || typeof element.requestFullscreen !== 'function') {
            logger.warn(
                'useScopeFullscreen',
                'Trình duyệt không cho toàn màn hình — dùng chế độ phủ kín trong trang'
            );
            setMode('inpage');
            return;
        }

        // Lưới an toàn: không từ chối mà cũng không vào.
        timerRef.current = window.setTimeout(() => {
            timerRef.current = null;
            if (modeRef.current === 'off') {
                logger.warn(
                    'useScopeFullscreen',
                    'Yêu cầu toàn màn hình không có hồi đáp — chuyển sang chế độ phủ kín trong trang'
                );
                setMode('inpage');
            }
        }, FALLBACK_TIMEOUT_MS);

        void element.requestFullscreen().catch((exc: unknown) => {
            clearTimer();
            logger.warn(
                'useScopeFullscreen',
                'Trình duyệt từ chối toàn màn hình — dùng chế độ phủ kín trong trang:',
                exc
            );
            setMode('inpage');
        });
    }, [clearTimer, supported, targetRef]);

    const exit = useCallback(() => {
        clearTimer();
        if (typeof document !== 'undefined' && document.fullscreenElement) {
            void document.exitFullscreen().catch((exc: unknown) => {
                logger.warn('useScopeFullscreen', 'Không thoát được toàn màn hình:', exc);
            });
        }
        setMode('off');
    }, [clearTimer]);

    const toggle = useCallback(() => {
        if (modeRef.current === 'off') enter();
        else exit();
    }, [enter, exit]);

    // Đồng bộ với trình duyệt: người dùng có thể thoát bằng Esc hoặc nút của
    // trình duyệt, và lúc đó chỉ sự kiện này báo cho ta biết.
    useEffect(() => {
        if (!enabled) return;
        const onChange = () => {
            const element = targetRef.current;
            const current = document.fullscreenElement;
            if (current && element && (current === element || element.contains(current))) {
                clearTimer();
                setMode('native');
            } else {
                // Chỉ hạ chế độ thật; chế độ dự phòng không liên quan tới sự kiện này.
                setMode(prev => (prev === 'native' ? 'off' : prev));
            }
        };
        document.addEventListener('fullscreenchange', onChange);
        return () => document.removeEventListener('fullscreenchange', onChange);
    }, [clearTimer, enabled, targetRef]);

    // Phím tắt — xem ghi chú đầu tệp về từng tổ hợp.
    useEffect(() => {
        if (!enabled) return;
        const onKeyDown = (event: KeyboardEvent) => {
            if (event.defaultPrevented) return;

            if (event.key === 'F11') {
                event.preventDefault();
                toggle();
                return;
            }

            if (event.key === 'Escape') {
                if (modeRef.current === 'off') return;
                // Không giành Esc của hộp thoại đang mở.
                if (document.querySelector('[role="dialog"]')) return;
                event.preventDefault();
                exit();
                return;
            }

            if (event.code !== 'KeyF' && event.key.toLowerCase() !== 'f') return;

            if ((event.ctrlKey || event.metaKey) && event.shiftKey && !event.altKey) {
                event.preventDefault();
                toggle();
                return;
            }
            if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
            if (isTypingTarget(event.target)) return;
            event.preventDefault();
            toggle();
        };
        document.addEventListener('keydown', onKeyDown);
        return () => document.removeEventListener('keydown', onKeyDown);
    }, [enabled, exit, toggle]);

    // Rời trang trong lúc đang toàn màn hình thì phải trả màn hình lại cho trình
    // duyệt, nếu không trang kế tiếp hiện trong một khung toàn màn hình mồ côi.
    //
    // Điều kiện đọc `modeRef` chứ không đọc `targetRef`: tới lúc dọn dẹp thì React
    // đã gỡ ref khỏi nút DOM, nên so sánh phần tử sẽ luôn trượt. Chỉ thoát khi
    // CHÍNH hook này đã vào toàn màn hình thật — không đụng của ai khác.
    useEffect(
        () => () => {
            clearTimer();
            if (modeRef.current !== 'native') return;
            if (typeof document !== 'undefined' && document.fullscreenElement) {
                void document.exitFullscreen().catch(() => undefined);
            }
        },
        [clearTimer]
    );

    return {
        active: mode !== 'off',
        fallback: mode === 'inpage',
        supported,
        toggle,
        enter,
        exit,
    };
}

export default useScopeFullscreen;
