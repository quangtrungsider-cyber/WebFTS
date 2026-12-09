/**
 * Hộp thoại chọn đường bay ATS hiển thị trên bản đồ (lớp "Đường bay" trong DỮ LIỆU KHÔNG PHẬN).
 * Cho phép bật/tắt từng đường bay hoặc tất cả; lựa chọn lưu trong localStorage.
 *
 * VATM FTS / Decision-support / Non-operational.
 */
import { getActiveAirspaceMap, setAirwayNames, AIRWAYS_SOURCE_URL, AIRWAYS_STORAGE_KEY } from '../map/VietnamKmlAirspaceControls';
import { logger } from '../../utils/Logger';

interface AirwayEntry { name: string; segments: number }

const ACCENT = '#22d3ee'; // trùng màu đường bay trên bản đồ

export class AirwaysModal {
    private modalElement: HTMLElement | null = null;
    private initialized = false;
    private airways: AirwayEntry[] = [];
    /** null = tất cả đường bay (chưa tùy chỉnh). */
    private checked: Set<string> | null = null;
    private showSelectedOnly = false;

    private searchInput!: HTMLInputElement;
    private masterCheckbox!: HTMLInputElement;
    private countLabel!: HTMLElement;
    private listContainer!: HTMLElement;
    private btnShowSelected!: HTMLButtonElement;

    constructor() {
        try {
            const saved = localStorage.getItem(AIRWAYS_STORAGE_KEY);
            if (saved) this.checked = new Set(JSON.parse(saved) as string[]);
        } catch (e) {
            logger.error('AirwaysModal', 'Failed to load checked airways from localStorage', e);
        }
    }

    public async open() {
        if (!this.initialized) await this.init();
        if (this.modalElement) this.modalElement.style.display = 'flex';
        // Mở hộp thoại cũng bật lớp theo lựa chọn hiện có để bản đồ khớp với các ô đã tích.
        this.updateMap();
        this.searchInput?.focus();
    }

    public close() {
        if (this.modalElement) this.modalElement.style.display = 'none';
    }

    private async init() {
        this.createDOM();
        await this.loadData();
        this.renderList();
        this.makeDraggable();
        this.initialized = true;
    }

    private createDOM() {
        this.modalElement = document.createElement('div');
        this.modalElement.className = 'airways-modal';
        this.modalElement.style.cssText = `
            position: fixed; top: 120px; left: 370px; width: 340px; max-height: 80vh;
            background: rgba(15, 23, 42, 0.95); border: 1px solid rgba(148, 163, 184, 0.2);
            border-radius: 8px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            display: none; flex-direction: column; z-index: 1000; color: #cbd5e1;
            font-family: system-ui, sans-serif; overflow: hidden; backdrop-filter: blur(8px);
        `;

        const header = document.createElement('div');
        header.className = 'airways-modal-header';
        header.style.cssText = `
            padding: 10px 12px; background: rgba(30, 41, 59, 0.8); cursor: move;
            display: flex; justify-content: space-between; align-items: center;
            border-bottom: 1px solid rgba(148, 163, 184, 0.2); user-select: none;
        `;
        const title = document.createElement('div');
        title.innerHTML = '<b>Đường bay (ATS routes)</b>';
        title.style.fontSize = '13px';
        const closeBtn = document.createElement('button');
        closeBtn.innerHTML = '✕';
        closeBtn.title = 'Đóng';
        closeBtn.style.cssText = 'background:none; border:none; color:#94a3b8; cursor:pointer; font-size:14px;';
        closeBtn.onpointerdown = (e) => e.stopPropagation();
        closeBtn.onclick = () => this.close();
        header.appendChild(title);
        header.appendChild(closeBtn);

        const toolbar = document.createElement('div');
        toolbar.style.cssText = 'padding: 10px; display: flex; flex-direction: column; gap: 8px; border-bottom: 1px solid rgba(148, 163, 184, 0.1);';

        this.searchInput = document.createElement('input');
        this.searchInput.type = 'text';
        this.searchInput.placeholder = 'Tìm đường bay (A1, L642, W…)';
        this.searchInput.style.cssText = 'width: 100%; padding: 6px 8px; background: #0f172a; color: #fff; border: 1px solid rgba(148,163,184,0.3); border-radius: 4px; font-size: 12px; box-sizing: border-box;';
        this.searchInput.oninput = () => this.renderList();

        const masterRow = document.createElement('label');
        masterRow.style.cssText = 'display:flex; align-items:center; gap:8px; font-size: 12px; font-weight: 600; color: #e2e8f0; cursor: pointer; user-select: none;';
        this.masterCheckbox = document.createElement('input');
        this.masterCheckbox.type = 'checkbox';
        this.masterCheckbox.style.cssText = `margin: 0; accent-color: ${ACCENT};`;
        this.masterCheckbox.onchange = () => this.setAll(this.masterCheckbox.checked);
        const masterText = document.createElement('span');
        masterText.textContent = 'Tất cả đường bay';
        masterText.style.flex = '1';
        this.countLabel = document.createElement('span');
        this.countLabel.style.cssText = 'font-weight: 500; color: #94a3b8; font-variant-numeric: tabular-nums;';
        masterRow.appendChild(this.masterCheckbox);
        masterRow.appendChild(masterText);
        masterRow.appendChild(this.countLabel);

        toolbar.appendChild(this.searchInput);
        toolbar.appendChild(masterRow);

        this.listContainer = document.createElement('div');
        this.listContainer.style.cssText = 'flex: 1; overflow-y: auto; padding: 6px 8px; max-height: 400px;';

        const footer = document.createElement('div');
        footer.style.cssText = 'padding: 8px; border-top: 1px solid rgba(148, 163, 184, 0.1); display: flex; gap: 6px; background: rgba(30, 41, 59, 0.5);';

        const btnAllOn = document.createElement('button');
        btnAllOn.innerText = 'Bật tất cả';
        btnAllOn.className = 'nav-btn';
        btnAllOn.style.cssText = 'flex: 1; font-size: 11px; padding: 4px; cursor: pointer;';
        btnAllOn.onclick = () => this.setAll(true);

        const btnAllOff = document.createElement('button');
        btnAllOff.innerText = 'Tắt tất cả';
        btnAllOff.className = 'nav-btn';
        btnAllOff.style.cssText = 'flex: 1; font-size: 11px; padding: 4px; cursor: pointer;';
        btnAllOff.onclick = () => this.setAll(false);

        this.btnShowSelected = document.createElement('button');
        this.btnShowSelected.innerText = 'Chỉ mục đã bật';
        this.btnShowSelected.className = 'nav-btn';
        this.btnShowSelected.style.cssText = 'flex: 1; font-size: 11px; padding: 4px; cursor: pointer;';
        this.btnShowSelected.onclick = () => {
            this.showSelectedOnly = !this.showSelectedOnly;
            this.btnShowSelected.style.background = this.showSelectedOnly ? 'rgba(34, 211, 238, 0.25)' : '';
            this.renderList();
        };

        footer.appendChild(btnAllOn);
        footer.appendChild(btnAllOff);
        footer.appendChild(this.btnShowSelected);

        this.modalElement.appendChild(header);
        this.modalElement.appendChild(toolbar);
        this.modalElement.appendChild(this.listContainer);
        this.modalElement.appendChild(footer);
        document.body.appendChild(this.modalElement);
    }

    private makeDraggable() {
        if (!this.modalElement) return;
        const header = this.modalElement.querySelector('.airways-modal-header') as HTMLElement;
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

    private async loadData() {
        try {
            const res = await fetch(AIRWAYS_SOURCE_URL);
            if (!res.ok) return;
            const geo = await res.json() as { features?: { properties?: Record<string, unknown> }[] };
            const counts = new Map<string, number>();
            (geo.features || []).forEach(f => {
                const raw = f.properties?.name;
                const name = typeof raw === 'string' && raw.trim() ? raw.trim() : '';
                if (!name) return;
                counts.set(name, (counts.get(name) || 0) + 1);
            });
            const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });
            this.airways = Array.from(counts.entries())
                .map(([name, segments]) => ({ name, segments }))
                .sort((a, b) => collator.compare(a.name, b.name));
        } catch (e) {
            logger.error('AirwaysModal', 'Failed to load ATS routes GeoJSON', e);
        }
    }

    private isChecked(name: string): boolean {
        return this.checked === null || this.checked.has(name);
    }

    private checkedCount(): number {
        return this.checked === null ? this.airways.length : this.airways.filter(a => this.checked!.has(a.name)).length;
    }

    private save() {
        try {
            if (this.checked === null) localStorage.removeItem(AIRWAYS_STORAGE_KEY);
            else localStorage.setItem(AIRWAYS_STORAGE_KEY, JSON.stringify(Array.from(this.checked)));
        } catch (e) {
            logger.error('AirwaysModal', 'Failed to save checked airways to localStorage', e);
        }
    }

    private setAll(on: boolean) {
        this.checked = on ? null : new Set();
        this.save();
        this.renderList();
        this.updateMap();
    }

    private toggle(name: string, on: boolean) {
        if (this.checked === null) this.checked = new Set(this.airways.map(a => a.name));
        if (on) this.checked.add(name); else this.checked.delete(name);
        if (this.checked.size === this.airways.length) this.checked = null;
        this.save();
        this.updateHeader();
        this.updateMap();
    }

    private updateHeader() {
        const n = this.checkedCount();
        const total = this.airways.length;
        this.countLabel.textContent = `${n}/${total}`;
        this.masterCheckbox.checked = n === total && total > 0;
        this.masterCheckbox.indeterminate = n > 0 && n < total;
    }

    private renderList() {
        this.listContainer.innerHTML = '';
        this.updateHeader();
        const query = this.searchInput.value.trim().toLowerCase();
        let rendered = 0;

        this.airways.forEach(a => {
            if (query && !a.name.toLowerCase().includes(query)) return;
            const on = this.isChecked(a.name);
            if (this.showSelectedOnly && !on) return;

            const lbl = document.createElement('label');
            lbl.style.cssText = 'display:flex; align-items:center; gap:8px; font-size: 12px; color: #cbd5e1; cursor: pointer; padding: 3px 4px; border-radius: 4px; user-select: none;';
            lbl.onmouseenter = () => { lbl.style.background = 'rgba(148,163,184,0.08)'; };
            lbl.onmouseleave = () => { lbl.style.background = ''; };

            const cb = document.createElement('input');
            cb.type = 'checkbox';
            cb.checked = on;
            cb.style.cssText = `margin: 0; accent-color: ${ACCENT};`;
            cb.onchange = () => {
                this.toggle(a.name, cb.checked);
                if (this.showSelectedOnly && !cb.checked) lbl.remove();
            };

            const name = document.createElement('span');
            name.textContent = a.name;
            name.style.cssText = 'flex: 1; font-weight: 600; font-family: ui-monospace, Consolas, monospace; letter-spacing: 0.3px;';

            const seg = document.createElement('span');
            seg.textContent = `${a.segments} đoạn`;
            seg.style.cssText = 'font-size: 10.5px; color: #64748b; font-variant-numeric: tabular-nums;';

            lbl.appendChild(cb);
            lbl.appendChild(name);
            lbl.appendChild(seg);
            this.listContainer.appendChild(lbl);
            rendered++;
        });

        if (rendered === 0) {
            this.listContainer.innerHTML = '<div style="text-align:center; padding: 20px; color: #64748b; font-size: 12px;">Không có đường bay phù hợp.</div>';
        }
    }

    private updateMap() {
        const map = getActiveAirspaceMap();
        if (!map) {
            logger.warn('AirwaysModal', 'updateMap: no active map instance');
            return;
        }
        setAirwayNames(map, this.checked === null ? null : Array.from(this.checked));
    }
}

export const airwaysModal = new AirwaysModal();
