/* Chuỗi theo từng trang. Mỗi trang một file trong thư mục này xuất { vi, en };
 * đăng ký ở đây để vi.ts / en.ts gộp vào từ điển chung. Khóa đặt theo tiền tố trang
 * (ví dụ 'studies.col.name'); khóa dùng chung nhiều trang đặt ở vi.ts / en.ts. */
import { dashboard } from './dashboard';
import { auth } from './auth';

const PAGES = [dashboard, auth];

export const pagesVi: Record<string, string> = Object.assign({}, ...PAGES.map(p => p.vi));
export const pagesEn: Record<string, string> = Object.assign({}, ...PAGES.map(p => p.en));
