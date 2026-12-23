/* Chuỗi theo từng trang. Mỗi trang một file trong thư mục này xuất { vi, en };
 * đăng ký ở đây để vi.ts / en.ts gộp vào từ điển chung. Khóa đặt theo tiền tố trang
 * (ví dụ 'studies.col.name'); khóa dùng chung nhiều trang đặt ở vi.ts / en.ts. */
import { dashboard } from './dashboard';
import { auth } from './auth';
import { studies } from './studies';
import { simulation } from './simulation';
import { scenarios } from './scenarios';
import { aixm } from './aixm';
import { kpi } from './kpi';
import { replay } from './replay';
import { misc } from './misc';
import { atwi } from './atwi';
import { scenarioData } from './scenarioData';
import { training } from './training';
import { radar } from './radar';

const PAGES = [dashboard, auth, studies, simulation, scenarios, aixm, kpi, replay, misc, atwi, scenarioData, training, radar];

export const pagesVi: Record<string, string> = Object.assign({}, ...PAGES.map(p => p.vi));
export const pagesEn: Record<string, string> = Object.assign({}, ...PAGES.map(p => p.en));
