/**
 * Hộp thoại thông báo căn giữa màn hình, thay cho window.alert().
 *
 * Vì sao không dùng alert(): hộp thoại của trình duyệt hiện ở MÉP TRÊN cửa sổ
 * kèm tên miền ("fts.vatmfts.com says"), không theo giao diện ứng dụng, và
 * quan trọng hơn là nó CHẶN TOÀN BỘ trang cho tới khi người dùng bấm OK —
 * mô phỏng, Socket.IO và mọi hoạt ảnh đều đứng im.
 *
 * Dùng lại đúng quy ước .modal/.modal-content/.modal-header của dự án nên
 * không phát sinh phong cách mới.
 */
import { logger } from '../utils/Logger';

export type LoaiThongBao = 'thanh_cong' | 'canh_bao' | 'loi' | 'tin';

export interface TuyChonThongBao {
    tieuDe: string;
    noiDung: string;
    /** Dòng gợi ý phụ, chữ nhỏ hơn, nằm dưới nội dung chính. */
    goiY?: string;
    loai?: LoaiThongBao;
    /** Nhãn nút chính (mặc định "Đã hiểu"). */
    nhanNut?: string;
}

const BIEU_TUONG: Record<LoaiThongBao, { ky_tu: string; lop: string }> = {
    thanh_cong: { ky_tu: '✓', lop: 'thanh-cong' },
    canh_bao: { ky_tu: '!', lop: 'canh-bao' },
    loi: { ky_tu: '×', lop: 'loi' },
    tin: { ky_tu: 'i', lop: 'tin' },
};

/** Chỉ cho phép một hộp thoại tại một thời điểm. */
let dangMo: HTMLElement | null = null;

/**
 * Hiện hộp thoại. Trả về Promise hoàn tất khi người dùng đóng (nút, Esc, hoặc
 * bấm ra nền ngoài) — gọi await được nếu cần chờ, nhưng KHÔNG chặn trang.
 */
export function hienThongBao(tuyChon: TuyChonThongBao): Promise<void> {
    const { tieuDe, noiDung, goiY, loai = 'tin', nhanNut = 'Đã hiểu' } = tuyChon;

    // Đang có hộp thoại khác -> đóng cái cũ để không chồng lớp lên nhau.
    if (dangMo) {
        dangMo.remove();
        dangMo = null;
    }

    const bieu = BIEU_TUONG[loai] ?? BIEU_TUONG.tin;
    const nen = document.createElement('div');
    nen.className = 'modal thong-bao-modal';
    nen.setAttribute('role', 'alertdialog');
    nen.setAttribute('aria-modal', 'true');
    nen.innerHTML = `
        <div class="modal-content thong-bao-content">
            <div class="thong-bao-than">
                <div class="thong-bao-bieu-tuong ${bieu.lop}" aria-hidden="true">${bieu.ky_tu}</div>
                <div class="thong-bao-chu">
                    <h3 class="thong-bao-tieu-de"></h3>
                    <p class="thong-bao-noi-dung"></p>
                    ${goiY ? '<p class="thong-bao-goi-y"></p>' : ''}
                </div>
            </div>
            <div class="thong-bao-chan">
                <button type="button" class="btn-primary thong-bao-nut"></button>
            </div>
        </div>
    `;

    // Đặt chữ bằng textContent (không nhét vào innerHTML) để nội dung do nơi
    // khác truyền vào không thể chèn thẻ HTML.
    (nen.querySelector('.thong-bao-tieu-de') as HTMLElement).textContent = tieuDe;
    (nen.querySelector('.thong-bao-noi-dung') as HTMLElement).textContent = noiDung;
    if (goiY) {
        (nen.querySelector('.thong-bao-goi-y') as HTMLElement).textContent = goiY;
    }
    const nut = nen.querySelector('.thong-bao-nut') as HTMLButtonElement;
    nut.textContent = nhanNut;

    document.body.appendChild(nen);
    dangMo = nen;
    // Chuyển tiêu điểm sang nút để bấm Enter/Space là đóng được ngay.
    window.setTimeout(() => nut.focus(), 0);

    return new Promise<void>((hoanTat) => {
        const dong = () => {
            document.removeEventListener('keydown', nhanPhim);
            nen.remove();
            if (dangMo === nen) {
                dangMo = null;
            }
            hoanTat();
        };
        const nhanPhim = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                dong();
            }
        };

        nut.addEventListener('click', dong);
        // Bấm ra vùng nền tối (không phải vào thẻ nội dung) cũng đóng.
        nen.addEventListener('click', (e) => {
            if (e.target === nen) {
                dong();
            }
        });
        document.addEventListener('keydown', nhanPhim);

        logger.debug('ThongBaoModal', `Hiện thông báo: ${tieuDe}`);
    });
}
