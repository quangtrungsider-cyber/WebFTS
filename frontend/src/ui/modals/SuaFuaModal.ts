/**
 * Bảng SUA/FUA — trạng thái hoạt động của khu vực quân sự (P/R/D).
 *
 * KHÁC HẲN các hộp thoại lớp bản đồ khác (`AirwaysModal`, `BoundariesModal`):
 * chúng chỉ chọn thứ để VẼ, còn bảng này PHÁT LỆNH `VATC_FUA` xuống engine và
 * do đó **thay đổi luồng bay thật** — khu chờ bị đổi, SID bị dừng, tàu bay bị
 * vector vòng tránh. Vì vậy:
 *
 *  - Không có nút "bật tất cả". Bật một vùng cấm là một quyết định khai thác,
 *    phải gõ từng cái; bật hàng loạt bằng một cú nhấp là sai bản chất.
 *  - Trạng thái hiển thị là thứ NGƯỜI DÙNG đã gửi, không phải thứ hộp thoại tự
 *    suy. Engine mới là nơi giữ sổ vùng; mọi dòng trả lời của nó đi về
 *    `ECHO` và hiện trong Console.
 *
 * Dải cao / biên đệm để trống = GIỮ NGUYÊN số của kho. Điền vào tức là khẳng
 * định mạnh hơn nguồn (xem `hazard_manager.NGUON_NGUOI_DUNG`), nên ô nhập có
 * nhắc rõ điều đó.
 *
 * VATM FTS / Decision-support / Non-operational.
 */
import {
  getActiveAirspaceMap,
  setPrdVisible,
  isPrdVisible,
  setPrdActiveZones,
  hangVung,
  HANG_TRANH_HINH_HOC,
  PRD_SOURCE_URL,
  VUNG_CHI_CO_TEN,
} from '../map/VietnamKmlAirspaceControls';
import { logger } from '../../utils/Logger';

/** Đỏ — trùng màu lớp P/R/D trên bản đồ. */
const ACCENT = '#ef4444';

/** localStorage: trạng thái ON/OFF + dải cao người dùng đã đặt cho từng vùng. */
const STORAGE_KEY = 'webfts_sua_fua_state';

/**
 * Ô "Vẽ ranh giới" — lưu RIÊNG, không nhét vào {@link STORAGE_KEY}.
 *
 * `STORAGE_KEY` là `Record<mã vùng, ZoneState>`; thêm một khoá không-phải-mã
 * vào đó sẽ lọt vào mọi vòng duyệt vùng. Tách khoá là rẻ hơn là nhớ lọc.
 *
 * Phải LƯU chứ không để mặc định mỗi lần tải: nó quyết định vẽ 86 vùng hay chỉ
 * vùng đang bật, mà lớp P/R/D thì có khôi phục trạng thái hiện/ẩn — lệch nhau
 * là ra cảnh "bật mỗi VVR19 mà F5 xong hiện tất cả".
 */
const KHOA_VE_TAT_CA = 'webfts_sua_fua_ve_tat_ca';

function docVeTatCa(): boolean {
  try {
    return localStorage.getItem(KHOA_VE_TAT_CA) === '1';
  } catch {
    return false;
  }
}

/**
 * Áp lại cách vẽ P/R/D lên bản đồ TỪ BỘ NHỚ, không cần mở bảng SUA/FUA.
 *
 * VÌ SAO CẦN (31/12/2026): lớp P/R/D có lưu trạng thái hiện/ẩn, nên sau F5 nó
 * được dựng lại và BẬT. Nhưng `setPrdActiveZones()` chỉ chạy trong
 * `dongBoBanDo()` — tức chỉ khi mở bảng hoặc bật/tắt một vùng. Giữa hai việc đó
 * là một lỗ: lớp hiện với sơn MẶC ĐỊNH, nghĩa là cả 86 vùng, dù người dùng chỉ
 * bật đúng một vùng.
 *
 * Đọc thẳng localStorage chứ không dùng `this.zones`: danh sách vùng chỉ nạp
 * khi bảng mở lần đầu, mà hàm này phải chạy được ngay lúc dựng bản đồ. Không
 * lọc `veDuoc` cũng không sao — mã của vùng thiếu hình học đơn giản là không
 * khớp đặc trưng nào.
 */
export function apDungVungDangBatLenBanDo(map: maplibregl.Map): void {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const obj = raw ? (JSON.parse(raw) as Record<string, ZoneState>) : {};
    const bat = Object.entries(obj).filter(([, s]) => s?.on).map(([ma]) => ma);
    setPrdActiveZones(map, bat, !docVeTatCa());
  } catch (e) {
    logger.error('SuaFuaModal', 'Không áp lại được vùng P/R/D sau khi tải', e);
  }
}

interface ZoneState {
  on: boolean;
  /** ft AMSL; null = không đặt (giữ số của kho). */
  lower: number | null;
  upper: number | null;
  /** NM; null = không đặt. */
  buffer: number | null;
  /**
   * Ép tầng 2 vòng tránh dù vùng thuộc hạng `R` (hạn chế).
   *
   * Chỉ có nghĩa với hạng `R`: `P` và `D` vốn đã tránh. Bật cờ này thì lệnh gửi
   * đi là `AVOID` thay vì `ON`. Dùng khi NOTAM nói lần này KHÔNG hiệp đồng được.
   */
  epTranh?: boolean;
}

interface ZoneEntry {
  ma: string;
  /** Tên mô tả lấy từ KMZ; rỗng với vùng chỉ có tên. */
  ten: string;
  /** false = không có đa giác trong kho → chỉ dùng được ở tầng 1. */
  veDuoc: boolean;
}

/**
 * Khai báo DUY NHẤT cho `window.app` trong nhóm hộp thoại/lớp bản đồ.
 *
 * Khai lại cùng thuộc tính `app` ở tệp khác sẽ xung đột (TypeScript gộp
 * interface nhưng không cho hai khai báo cùng một thuộc tính), nên `CbCloudLayer`
 * dùng nhờ khai báo này. Kiểu `getStateManager` để dạng CẤU TRÚC thay vì import
 * `StateManager`: lớp bản đồ chỉ cần đúng `getSimulationTime()`, không nên kéo cả
 * lõi ứng dụng vào chỉ để lấy một con số.
 */
declare global {
  interface Window {
    app?: {
      sendCommand: (command: string) => void;
      getStateManager?: () => { getSimulationTime?: () => number } | null;
    };
  }
}

export class SuaFuaModal {
  private modalElement: HTMLElement | null = null;
  private initialized = false;
  private zones: ZoneEntry[] = [];
  private state = new Map<string, ZoneState>();

  private searchInput!: HTMLInputElement;
  private countLabel!: HTMLElement;
  private listContainer!: HTMLElement;
  private veCheckbox!: HTMLInputElement;
  private btnChiDangBat!: HTMLButtonElement;
  private chiDangBat = false;
  /**
   * Người dùng có muốn vẽ CẢ 86 vùng không (ô "Vẽ ranh giới").
   *
   * Phải là cờ riêng, KHÔNG suy từ `isPrdVisible()`: lớp còn hiện cả trong
   * trường hợp chỉ vẽ mấy vùng đang bật, nên suy ngược lại sẽ tự tích ô và
   * biến "bật một vùng" thành "hiện tất cả" ngay lần mở bảng kế tiếp.
   */
  private veTatCa = docVeTatCa();

  constructor() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const obj = JSON.parse(saved) as Record<string, ZoneState>;
        Object.entries(obj).forEach(([ma, st]) => this.state.set(ma, st));
      }
    } catch (e) {
      logger.error('SuaFuaModal', 'Không đọc được trạng thái SUA/FUA đã lưu', e);
    }
  }

  public async open(): Promise<void> {
    if (!this.initialized) await this.init();
    if (this.modalElement) this.modalElement.style.display = 'flex';
    this.veCheckbox.checked = this.veTatCa;
    this.renderList();
    this.searchInput?.focus();
  }

  public close(): void {
    if (this.modalElement) this.modalElement.style.display = 'none';
  }

  private async init(): Promise<void> {
    this.createDOM();
    await this.loadData();
    this.renderList();
    this.makeDraggable();
    this.initialized = true;
  }

  // -- dữ liệu ------------------------------------------------------------

  private async loadData(): Promise<void> {
    const ds: ZoneEntry[] = [];
    try {
      const res = await fetch(PRD_SOURCE_URL);
      if (res.ok) {
        const geo = await res.json() as {
          features?: { properties?: Record<string, unknown> }[]
        };
        (geo.features || []).forEach(f => {
          // Khoá là `name` — `ICAO_TXT` nằm trong chuỗi `description` phẳng nên
          // KHÔNG có ở cấp cao nhất. Đã đối chiếu: `name` trùng
          // `prd_limits.ma_vung()` ở cả 74/74 vùng.
          const ma = typeof f.properties?.name === 'string' ? f.properties.name.trim() : '';
          if (!ma) return;
          const mo = typeof f.properties?.description === 'string' ? f.properties.description : '';
          ds.push({ ma, ten: this.tenNgan(mo), veDuoc: true });
        });
      }
    } catch (e) {
      logger.error('SuaFuaModal', 'Không tải được geojson P/R/D', e);
    }

    const daCo = new Set(ds.map(z => z.ma));
    VUNG_CHI_CO_TEN.forEach(ma => {
      if (!daCo.has(ma)) ds.push({ ma, ten: '', veDuoc: false });
    });

    const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });
    this.zones = ds.sort((a, b) => collator.compare(a.ma, b.ma));
  }

  /** Vài chữ đầu của `NAME_TXT` trong chuỗi AIXM phẳng — chỉ để người dùng nhận ra vùng. */
  private tenNgan(moTa: string): string {
    const m = /NAME_TXT\s+(.+?)\s+(?:ICAO_TXT|STATUS|UPPERLIMIT)\b/.exec(moTa);
    const raw = (m ? m[1] : moTa).trim();
    return raw.length > 48 ? `${raw.slice(0, 47)}…` : raw;
  }

  private st(ma: string): ZoneState {
    let s = this.state.get(ma);
    if (!s) {
      s = { on: false, lower: null, upper: null, buffer: null };
      this.state.set(ma, s);
    }
    return s;
  }

  private save(): void {
    try {
      const obj: Record<string, ZoneState> = {};
      this.state.forEach((v, k) => {
        if (v.on || v.lower !== null || v.upper !== null || v.buffer !== null) obj[k] = v;
      });
      localStorage.setItem(STORAGE_KEY, JSON.stringify(obj));
    } catch (e) {
      logger.error('SuaFuaModal', 'Không lưu được trạng thái SUA/FUA', e);
    }
  }

  // -- phát lệnh ----------------------------------------------------------

  /**
   * Gửi `VATC_FUA` xuống engine.
   *
   * Dựng chuỗi tham số theo ĐUÔI: chỉ cắt bớt các trường rỗng ở CUỐI, còn
   * trường rỗng ở GIỮA phải giữ lại dấu phẩy, nếu không `buffer` sẽ trôi vào vị
   * trí của `lower`. `VATC_FUA Z,ON,,,8` là dạng hợp lệ và có chủ đích.
   */
  private phatLenh(ma: string): void {
    const s = this.st(ma);
    // `AVOID` chỉ dùng khi ĐANG BẬT; tắt thì luôn là `OFF`.
    const trangThai = s.on ? (s.epTranh ? 'AVOID' : 'ON') : 'OFF';
    const phan = [
      ma, trangThai,
      s.lower === null ? '' : String(s.lower),
      s.upper === null ? '' : String(s.upper),
      s.buffer === null ? '' : String(s.buffer),
    ];
    while (phan.length > 2 && phan[phan.length - 1] === '') phan.pop();
    const cmd = `VATC_FUA ${phan.join(',')}`;
    if (!window.app?.sendCommand) {
      logger.warn('SuaFuaModal', `Chưa nối engine, không gửi được: ${cmd}`);
      return;
    }
    window.app.sendCommand(cmd);
    logger.info('SuaFuaModal', cmd);
  }

  /**
   * Phát lại `VATC_FUA` cho mọi vùng ĐANG BẬT; trả về số vùng đã gửi.
   *
   * Cần sau `VATC_ON` và sau `RESET`: cả hai dựng lại `AppController` phía
   * engine (`entry.py:457`) nên sổ vùng về rỗng, trong khi bảng này và bản đồ
   * vẫn giữ nguyên trạng thái cũ. Không đẩy lại thì vùng hiện ra là "đang bật"
   * mà engine hoàn toàn không biết tới — đúng cái vẻ ngoài khiến người dùng
   * tưởng tính năng hỏng.
   *
   * Chỉ gửi vùng `on`: vùng tắt vốn là trạng thái mặc định phía engine, gửi
   * thêm `OFF` chỉ tốn hạn mức lệnh của tick.
   */
  public dongBoLai(): number {
    let n = 0;
    this.state.forEach((s, ma) => {
      if (!s.on) return;
      this.phatLenh(ma);
      n += 1;
    });
    logger.info('SuaFuaModal', `Đồng bộ lại ${n} vùng SUA/FUA đang bật`);
    return n;
  }

  /**
   * Đồng bộ bản đồ với trạng thái bảng. Ba trường hợp, không hơn:
   *
   * - Ô "Vẽ ranh giới" TÍCH   → vẽ CẢ 86 vùng (xem tham chiếu để chọn), vùng
   *   đang bật tô đậm hơn.
   * - Ô không tích, có vùng bật → chỉ vẽ ĐÚNG những vùng đang bật.
   * - Ô không tích, không vùng  → ẩn hẳn lớp.
   *
   * Trường hợp giữa là thứ bị thiếu trước đây. Lớp P/R/D là MỘT lớp chứa cả 86
   * vùng, nên "mở lớp" = hiện hết; bật một vùng mà 85 vùng kia cùng hiện mờ thì
   * người dùng đọc thành "bật một phát ra tất cả".
   */
  private dongBoBanDo(): void {
    const map = getActiveAirspaceMap();
    if (!map) return;
    const bat = this.zones.filter(z => z.veDuoc && this.st(z.ma).on).map(z => z.ma);
    const nenHien = this.veTatCa || bat.length > 0;
    if (nenHien !== isPrdVisible()) setPrdVisible(map, nenHien);
    setPrdActiveZones(map, bat, !this.veTatCa);
  }

  private datTrangThai(ma: string, on: boolean): void {
    this.st(ma).on = on;
    this.save();
    this.phatLenh(ma);
    this.updateHeader();

    // Hiện/ẩn lớp vẽ do `dongBoBanDo()` quyết — KHÔNG tự tích ô "Vẽ ranh giới"
    // ở đây. Ô đó nay mang nghĩa "vẽ CẢ 86 vùng"; tích hộ người dùng chính là
    // cách tạo ra đúng lỗi vừa phải sửa ("bật một vùng mà ra tất cả").
    this.dongBoBanDo();
  }

  // -- DOM ----------------------------------------------------------------

  private createDOM(): void {
    this.modalElement = document.createElement('div');
    this.modalElement.className = 'sua-fua-modal';
    this.modalElement.style.cssText = `
            position: fixed; top: 120px; left: 370px; width: 420px; max-height: 82vh;
            background: rgba(15, 23, 42, 0.95); border: 1px solid rgba(148, 163, 184, 0.2);
            border-radius: 8px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            display: none; flex-direction: column; z-index: 1000; color: #cbd5e1;
            font-family: system-ui, sans-serif; overflow: hidden; backdrop-filter: blur(8px);
        `;

    const header = document.createElement('div');
    header.className = 'sua-fua-modal-header';
    header.style.cssText = `
            padding: 10px 12px; background: rgba(30, 41, 59, 0.8); cursor: move;
            display: flex; justify-content: space-between; align-items: center;
            border-bottom: 1px solid rgba(148, 163, 184, 0.2); user-select: none;
        `;
    const title = document.createElement('div');
    title.innerHTML = '<b>⚠️ Khu vực quân sự (SUA/FUA)</b>';
    title.style.fontSize = '13px';
    const closeBtn = document.createElement('button');
    closeBtn.innerHTML = '✕';
    closeBtn.title = 'Đóng';
    closeBtn.style.cssText = 'background:none;border:none;color:#94a3b8;cursor:pointer;font-size:14px;';
    closeBtn.onpointerdown = (e) => e.stopPropagation();
    closeBtn.onclick = () => this.close();
    header.appendChild(title);
    header.appendChild(closeBtn);

    const canhBao = document.createElement('div');
    canhBao.innerHTML =
      'Bật một vùng sẽ <b>đổi luồng bay thật</b>: khu chờ thay thế, SID tạm dừng, '
      + 'tàu bay vector vòng tránh. Lệnh <code>VATC_FUA</code> gửi thẳng xuống engine — '
      + 'xem phản hồi trong Console.';
    canhBao.style.cssText = `
            padding: 8px 12px; font-size: 10.5px; line-height: 1.45; color: #fca5a5;
            background: rgba(239, 68, 68, 0.08); border-bottom: 1px solid rgba(239,68,68,.2);
        `;

    const toolbar = document.createElement('div');
    toolbar.style.cssText = 'padding:10px;display:flex;flex-direction:column;gap:8px;border-bottom:1px solid rgba(148,163,184,0.1);';

    this.searchInput = document.createElement('input');
    this.searchInput.type = 'text';
    this.searchInput.placeholder = 'Tìm vùng (VVD32, VVR19, KV88…)';
    this.searchInput.style.cssText = 'width:100%;padding:6px 8px;background:#0f172a;color:#fff;border:1px solid rgba(148,163,184,0.3);border-radius:4px;font-size:12px;box-sizing:border-box;';
    this.searchInput.oninput = () => this.renderList();

    const veRow = document.createElement('label');
    veRow.style.cssText = 'display:flex;align-items:center;gap:8px;font-size:12px;color:#e2e8f0;cursor:pointer;user-select:none;';
    this.veCheckbox = document.createElement('input');
    this.veCheckbox.type = 'checkbox';
    this.veCheckbox.style.cssText = `margin:0;accent-color:${ACCENT};`;
    this.veCheckbox.onchange = () => {
      // Mọi quyết định hiện/ẩn và tô đậm nằm gọn trong `dongBoBanDo()`, kể cả
      // khi bỏ tích mà vẫn còn vùng đang bật (lúc đó lớp PHẢI ở lại, chỉ thu về
      // đúng mấy vùng ấy).
      this.veTatCa = this.veCheckbox.checked;
      try {
        localStorage.setItem(KHOA_VE_TAT_CA, this.veTatCa ? '1' : '0');
      } catch (e) {
        logger.error('SuaFuaModal', 'Không lưu được lựa chọn vẽ ranh giới', e);
      }
      this.dongBoBanDo();
    };
    const veText = document.createElement('span');
    veText.textContent = 'Vẽ ranh giới P/R/D lên bản đồ';
    veText.style.flex = '1';
    this.countLabel = document.createElement('span');
    this.countLabel.style.cssText = 'font-weight:600;color:#94a3b8;font-variant-numeric:tabular-nums;';
    veRow.appendChild(this.veCheckbox);
    veRow.appendChild(veText);
    veRow.appendChild(this.countLabel);

    toolbar.appendChild(this.searchInput);
    toolbar.appendChild(veRow);

    this.listContainer = document.createElement('div');
    this.listContainer.style.cssText = 'flex:1;overflow-y:auto;padding:6px 8px;max-height:420px;';

    const footer = document.createElement('div');
    footer.style.cssText = 'padding:8px;border-top:1px solid rgba(148,163,184,0.1);display:flex;gap:6px;background:rgba(30,41,59,0.5);';

    // CỐ Ý KHÔNG có nút bật hàng loạt — xem ghi chú đầu tệp.
    const btnTatHet = document.createElement('button');
    btnTatHet.innerText = 'Tắt tất cả';
    btnTatHet.className = 'nav-btn';
    btnTatHet.title = 'Đưa mọi vùng về OFF (an toàn: không vùng nào chặn luồng bay)';
    btnTatHet.style.cssText = 'flex:1;font-size:11px;padding:4px;cursor:pointer;';
    btnTatHet.onclick = () => this.tatTatCa();

    this.btnChiDangBat = document.createElement('button');
    this.btnChiDangBat.innerText = 'Chỉ vùng đang bật';
    this.btnChiDangBat.className = 'nav-btn';
    this.btnChiDangBat.style.cssText = 'flex:1;font-size:11px;padding:4px;cursor:pointer;';
    this.btnChiDangBat.onclick = () => {
      this.chiDangBat = !this.chiDangBat;
      this.btnChiDangBat.style.background = this.chiDangBat ? 'rgba(239,68,68,0.25)' : '';
      this.renderList();
    };

    footer.appendChild(btnTatHet);
    footer.appendChild(this.btnChiDangBat);

    this.modalElement.appendChild(header);
    this.modalElement.appendChild(canhBao);
    this.modalElement.appendChild(toolbar);
    this.modalElement.appendChild(this.listContainer);
    this.modalElement.appendChild(footer);
    document.body.appendChild(this.modalElement);
  }

  private tatTatCa(): void {
    const dangBat = this.zones.filter(z => this.st(z.ma).on);
    if (dangBat.length === 0) return;
    dangBat.forEach(z => {
      this.st(z.ma).on = false;
      this.phatLenh(z.ma);
    });
    this.save();
    this.renderList();
    this.dongBoBanDo();
  }

  private makeDraggable(): void {
    if (!this.modalElement) return;
    const header = this.modalElement.querySelector('.sua-fua-modal-header') as HTMLElement;
    let isDragging = false;
    let startX = 0, startY = 0, initialLeft = 0, initialTop = 0;

    header.onpointerdown = (e: PointerEvent) => {
      isDragging = true;
      startX = e.clientX;
      startY = e.clientY;
      const rect = this.modalElement!.getBoundingClientRect();
      initialLeft = rect.left;
      initialTop = rect.top;
      header.setPointerCapture(e.pointerId);
    };
    header.onpointermove = (e: PointerEvent) => {
      if (!isDragging) return;
      this.modalElement!.style.left = `${initialLeft + e.clientX - startX}px`;
      this.modalElement!.style.top = `${initialTop + e.clientY - startY}px`;
    };
    header.onpointerup = (e: PointerEvent) => {
      isDragging = false;
      header.releasePointerCapture(e.pointerId);
    };
  }

  private updateHeader(): void {
    const n = this.zones.filter(z => this.st(z.ma).on).length;
    this.countLabel.textContent = `${n} đang bật / ${this.zones.length}`;
    this.countLabel.style.color = n > 0 ? ACCENT : '#94a3b8';
  }

  private oSo(gt: number | null, cho: string, rong: string, onSet: (v: number | null) => void): HTMLInputElement {
    const inp = document.createElement('input');
    inp.type = 'number';
    inp.placeholder = cho;
    inp.title = `${cho} — để trống = giữ số của kho`;
    inp.value = gt === null ? '' : String(gt);
    inp.style.cssText = `width:${rong};padding:3px 4px;background:#0f172a;color:#e2e8f0;border:1px solid rgba(148,163,184,0.25);border-radius:3px;font-size:10.5px;box-sizing:border-box;`;
    inp.onchange = () => {
      const t = inp.value.trim();
      // Chuỗi rỗng = KHÔNG ĐẶT (giữ số của kho). Khác hẳn `0`, vốn là trị số
      // hợp lệ (sàn mặt đất) — engine dùng `-1` làm dấu "bỏ qua" vì lý do này.
      onSet(t === '' ? null : Number(t));
      this.save();
    };
    return inp;
  }

  private renderList(): void {
    this.listContainer.innerHTML = '';
    this.updateHeader();
    const q = this.searchInput.value.trim().toLowerCase();
    let rendered = 0;

    this.zones.forEach(z => {
      const s = this.st(z.ma);
      if (q && !z.ma.toLowerCase().includes(q) && !z.ten.toLowerCase().includes(q)) return;
      if (this.chiDangBat && !s.on) return;

      const row = document.createElement('div');
      row.className = 'sua-fua-row';
      row.dataset.zone = z.ma;
      row.style.cssText = `
                display:flex; flex-direction:column; gap:4px; padding:6px 6px;
                border-radius:4px; border-bottom:1px solid rgba(148,163,184,0.07);
                background:${s.on ? 'rgba(239,68,68,0.10)' : 'transparent'};
            `;

      const hang1 = document.createElement('div');
      hang1.style.cssText = 'display:flex;align-items:center;gap:8px;';

      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.className = 'sua-fua-on';
      cb.checked = s.on;
      cb.title = s.on ? 'Đang HOẠT ĐỘNG — bỏ tích để tắt' : 'Bật = khu vực hoạt động';
      cb.style.cssText = `margin:0;accent-color:${ACCENT};`;
      cb.onchange = () => {
        this.datTrangThai(z.ma, cb.checked);
        row.style.background = cb.checked ? 'rgba(239,68,68,0.10)' : 'transparent';
        if (this.chiDangBat && !cb.checked) row.remove();
      };

      const ma = document.createElement('span');
      ma.className = 'sua-fua-ma';
      ma.textContent = z.ma;
      ma.style.cssText = 'font-weight:700;font-family:ui-monospace,Consolas,monospace;letter-spacing:0.3px;font-size:12px;min-width:62px;';

      const ten = document.createElement('span');
      ten.textContent = z.ten;
      ten.title = z.ten;
      ten.style.cssText = 'flex:1;font-size:10.5px;color:#94a3b8;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;';

      hang1.appendChild(cb);
      hang1.appendChild(ma);
      hang1.appendChild(ten);

      // Hạng P/R/D — thứ quyết định tầng 2 có bẻ hướng hay không. Hiện ngay
      // cạnh mã vùng, vì "ON" một mình KHÔNG nói được điều đó: bật một vùng
      // hạn chế thì không tàu bay nào bị vector, và người trực cần biết trước
      // chứ không phải đọc Console mới vỡ lẽ.
      const h = hangVung(z.ma);
      if (h) {
        const mau: Record<string, [string, string]> = {
          P: ['#f87171', 'CẤM bay — tầng 2 vòng tránh'],
          D: ['#fb923c', 'NGUY HIỂM — tầng 2 vòng tránh khi hoạt động'],
          R: ['#38bdf8', 'HẠN CHẾ — hiệp đồng; tầng 2 KHÔNG vòng tránh'],
        };
        const [c, mo] = mau[h] ?? ['#94a3b8', ''];
        const tagH = document.createElement('span');
        tagH.className = 'sua-fua-hang';
        tagH.textContent = h;
        tagH.title = mo;
        tagH.style.cssText = `font-size:9px;font-weight:700;padding:1px 6px;border-radius:8px;color:${c};background:${c}1f;border:1px solid ${c}55;`;
        hang1.appendChild(tagH);
      }

      if (!z.veDuoc) {
        const tag = document.createElement('span');
        tag.className = 'sua-fua-khong-ve';
        tag.textContent = 'không vẽ được';
        tag.title = 'Vùng chỉ có TÊN trong ma trận FUA, không có đa giác trong kho: '
          + 'dùng được để đổi phương thức (khu chờ / SID), KHÔNG tránh hình học được.';
        tag.style.cssText = 'font-size:9px;padding:1px 5px;border-radius:8px;color:#fbbf24;background:rgba(251,191,36,0.12);border:1px solid rgba(251,191,36,0.3);white-space:nowrap;';
        hang1.appendChild(tag);
      }

      row.appendChild(hang1);

      // Dải cao / biên đệm CHỈ có nghĩa khi vùng có hình học.
      if (z.veDuoc) {
        const hang2 = document.createElement('div');
        hang2.style.cssText = 'display:flex;align-items:center;gap:4px;padding-left:22px;';
        const nhan = document.createElement('span');
        nhan.textContent = 'sàn/trần ft:';
        nhan.style.cssText = 'font-size:10px;color:#64748b;';
        hang2.appendChild(nhan);
        hang2.appendChild(this.oSo(s.lower, 'sàn ft', '62px', v => { s.lower = v; }));
        hang2.appendChild(this.oSo(s.upper, 'trần ft', '62px', v => { s.upper = v; }));
        const nhan2 = document.createElement('span');
        nhan2.textContent = 'biên đệm NM:';
        nhan2.style.cssText = 'font-size:10px;color:#64748b;margin-left:4px;';
        hang2.appendChild(nhan2);
        hang2.appendChild(this.oSo(s.buffer, 'NM', '48px', v => { s.buffer = v; }));

        const ap = document.createElement('button');
        ap.className = 'sua-fua-ap';
        ap.textContent = 'Áp';
        ap.title = 'Gửi lại VATC_FUA với dải cao / biên đệm đã nhập.\n'
          + 'Số này là của NGƯỜI DÙNG (NOTAM / hiệp đồng), KHÔNG phải số của kho.';
        ap.style.cssText = 'font-size:10px;padding:2px 8px;cursor:pointer;margin-left:auto;';
        ap.onclick = () => this.phatLenh(z.ma);
        hang2.appendChild(ap);

        row.appendChild(hang2);

        // Vùng HẠN CHẾ: cho ép tránh hình học khi NOTAM nói lần này không hiệp
        // đồng được. Chỉ hiện với hạng `R` — `P`/`D` vốn đã tránh nên thêm ô
        // này chỉ tổ gợi ý sai rằng chúng có thể KHÔNG tránh.
        if (!HANG_TRANH_HINH_HOC.includes(h) && h === 'R') {
          const hang3 = document.createElement('label');
          hang3.style.cssText = 'display:flex;align-items:center;gap:6px;padding-left:22px;font-size:10px;color:#94a3b8;cursor:pointer;user-select:none;';
          const cbEp = document.createElement('input');
          cbEp.type = 'checkbox';
          cbEp.className = 'sua-fua-ep-tranh';
          cbEp.checked = !!s.epTranh;
          cbEp.style.cssText = `margin:0;accent-color:${ACCENT};`;
          cbEp.onchange = () => {
            s.epTranh = cbEp.checked;
            this.save();
            if (s.on) this.phatLenh(z.ma);
          };
          const t = document.createElement('span');
          t.textContent = 'ÉP vòng tránh (NOTAM cấm hẳn, không hiệp đồng được)';
          hang3.appendChild(cbEp);
          hang3.appendChild(t);
          row.appendChild(hang3);
        }
      }

      this.listContainer.appendChild(row);
      rendered++;
    });

    if (rendered === 0) {
      this.listContainer.innerHTML =
        '<div style="text-align:center;padding:20px;color:#64748b;font-size:12px;">Không có vùng phù hợp.</div>';
    }
    this.dongBoBanDo();
  }
}

export const suaFuaModal = new SuaFuaModal();
