/**
 * Biến tham số của một ý định huấn lệnh thành câu người đọc được.
 *
 * Dùng chung cho cả hai lối nhập — ô gõ tay (`modules/training/
 * ClearanceComposer.tsx`, React) lẫn panel bấm-để-nói (`ui/voice/
 * VoiceClearanceView.ts`, DOM thuần). Trước đây mỗi bên giữ một bản sao của
 * `describeParams`, nên thêm một tham số mới vào lớp NLU là có đúng một nửa giao
 * diện hiển thị được nó.
 *
 * `t` là tuỳ chọn: panel giọng nói chạy ngoài cây React nên không có móc i18n,
 * và ở đó mọi nhãn vốn đã là tiếng Việt. Truyền `t` vào thì mọi nhãn chạy theo
 * ngôn ngữ đang chọn.
 */

import type { NluCommand } from './nluApi';

export type Translate = (key: string) => string;

/** Nhãn tiếng Việt mặc định — dùng khi gọi mà không có móc i18n. */
const FALLBACK: Record<string, string> = {
    'training.params.turnLeft': 'quay trái',
    'training.params.turnRight': 'quay phải',
    'training.params.heading': 'hướng',
    'training.params.climb': 'lên',
    'training.params.descend': 'xuống',
    'training.params.maintain': 'giữ',
    'training.params.speed': 'tốc độ',
    'training.params.directTo': 'thẳng tới',
    'training.params.rate': 'tốc độ lên/xuống',
    'training.params.frequency': 'tần số',
    'training.params.afterPassing': 'sau khi qua',
    'training.params.advisory': 'chỉ ghi nhận — không gửi engine',
};

function label(key: string, t?: Translate): string {
    return t ? t(key) : FALLBACK[key] || key;
}

/**
 * Mô tả tham số theo cách kiểm soát viên đọc được.
 *
 * Thứ tự các mảnh bám đúng thứ tự đọc của thoại: điều kiện trước (nó quyết định
 * KHI NÀO lệnh có hiệu lực), rồi mới tới nội dung lệnh.
 */
export function describeParams(params: Record<string, unknown>, t?: Translate): string {
    const parts: string[] = [];
    const L = (key: string) => label(key, t);

    if (params.at_fix) parts.push(`${L('training.params.afterPassing')} ${params.at_fix}`);

    const turn = params.turn as string | undefined;
    if (turn) {
        parts.push(
            turn === 'left' ? L('training.params.turnLeft') : L('training.params.turnRight')
        );
    }
    if (params.heading_deg != null) {
        parts.push(`${L('training.params.heading')} ${params.heading_deg}°`);
    }

    const vertical = params.vertical as string | undefined;
    const verticalWord = vertical ? L(`training.params.${vertical}`) : '';
    if (params.flight_level != null) {
        parts.push(`${verticalWord} FL${params.flight_level}`.trim());
    }
    if (params.altitude_ft != null) {
        parts.push(`${verticalWord} ${params.altitude_ft} ft`.trim());
    }

    if (params.speed_kt != null) {
        parts.push(`${L('training.params.speed')} ${params.speed_kt} kt`);
    }
    if (params.fix) parts.push(`${L('training.params.directTo')} ${params.fix}`);

    // Tốc độ lên/xuống hiện luôn ở trị tuyệt đối kèm chiều: engine BỎ QUA dấu
    // của tham số này, nên bày dấu ra màn hình chỉ gây hiểu nhầm là nó có nghĩa.
    if (params.vertical_speed_fpm != null) {
        const rate = Math.abs(Number(params.vertical_speed_fpm));
        const direction = (params.direction as string | undefined) || vertical;
        const word = direction ? L(`training.params.${direction}`) : '';
        parts.push(`${L('training.params.rate')} ${word} ${rate} ft/min`.replace(/\s+/g, ' ').trim());
    }

    if (params.facility) parts.push(String(params.facility));
    if (params.frequency_mhz != null) {
        parts.push(`${L('training.params.frequency')} ${params.frequency_mhz}`);
    }

    return parts.join(', ');
}

/**
 * Huấn lệnh hợp lệ nhưng cố ý KHÔNG sinh chuỗi lệnh engine (hiện chỉ có chuyển
 * tần số). Phải phân biệt với lệnh bị chặn, nếu không giao diện sẽ hiện một
 * dòng trống và người dùng tưởng hệ thống nuốt mất huấn lệnh.
 */
export function isAdvisory(command: NluCommand): boolean {
    return command.ok && command.engine_command === null;
}

/** Nhãn ngắn cho một lệnh chỉ ghi nhận. */
export function advisoryLabel(t?: Translate): string {
    return label('training.params.advisory', t);
}

/**
 * Mẫu câu gợi ý, mỗi nhóm huấn lệnh một câu. Giữ ở đây để giao diện và lớp NLU
 * không trôi khỏi nhau: thêm nhóm lệnh mới mà quên câu gợi ý thì người dùng
 * không có cách nào biết là nói được.
 *
 * Giá trị là khoá i18n; câu mẫu bản thân nó là THOẠI TIẾNG ANH nên không dịch,
 * chỉ phần chú thích đi kèm mới dịch.
 */
export const CLEARANCE_EXAMPLES: ReadonlyArray<{ key: string; phrase: string }> = [
    { key: 'training.examples.heading', phrase: 'turn left heading 180' },
    { key: 'training.examples.level', phrase: 'descend flight level 200' },
    { key: 'training.examples.speed', phrase: 'reduce speed 250 knots' },
    { key: 'training.examples.direct', phrase: 'proceed direct DOVIN' },
    {
        key: 'training.examples.levelRate',
        phrase: 'descend flight level 200 rate of descent 1500 feet per minute',
    },
    { key: 'training.examples.rate', phrase: 'descend at 2000 feet per minute' },
    {
        key: 'training.examples.conditional',
        phrase: 'after passing DOVIN descend flight level 200',
    },
    { key: 'training.examples.multi', phrase: 'descend flight level 200 speed 250' },
    { key: 'training.examples.frequency', phrase: 'contact Ho Chi Minh Control on 125.5' },
];
