/**
 * Bảng ổ mây đối lưu (CB) — đặt, sửa thông số, xoá.
 *
 * Việc KÉO-THẢ nằm ở `CbCloudLayer` (trên bản đồ); bảng này lo phần còn lại:
 * đặt ổ mây mới, chỉnh bán kính / trần / sàn / biên đệm, xoá, và đồng bộ lại.
 *
 * Cùng cảnh báo như bảng SUA/FUA: đặt một ổ mây **đổi luồng bay thật** — tàu
 * bay sẽ vector vòng tránh (CT1) và nếu mây chắn trục tiếp cận cuối liên tục
 * 10 giây thì cả sân đổi đầu CHC (CT4).
 *
 * VATM FTS / Decision-support / Non-operational.
 */
import {
  batChePlace,
  dangODangPlace,
  danhSachOMay,
  datGio,
  dongBoLai,
  sua,
  xoa,
  xoaTatCa,
} from '../map/CbCloudLayer';

const ACCENT = '#c084fc';

export class CbCloudModal {
  private modalElement: HTMLElement | null = null;
  private initialized = false;
  private listContainer!: HTMLElement;
  private btnDat!: HTMLButtonElement;
  private countLabel!: HTMLElement;

  public open(): void {
    if (!this.initialized) {
      this.createDOM();
      this.makeDraggable();
      this.initialized = true;
    }
    if (this.modalElement) this.modalElement.style.display = 'flex';
    this.render();
  }

  public close(): void {
    if (this.modalElement) this.modalElement.style.display = 'none';
    batChePlace(false);
    this.syncNutDat();
  }

  private createDOM(): void {
    this.modalElement = document.createElement('div');
    this.modalElement.className = 'cb-cloud-modal';
    this.modalElement.style.cssText = `
            position: fixed; top: 140px; left: 400px; width: 400px; max-height: 80vh;
            background: rgba(15, 23, 42, 0.95); border: 1px solid rgba(148, 163, 184, 0.2);
            border-radius: 8px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            display: none; flex-direction: column; z-index: 1000; color: #cbd5e1;
            font-family: system-ui, sans-serif; overflow: hidden; backdrop-filter: blur(8px);
        `;

    const header = document.createElement('div');
    header.className = 'cb-cloud-modal-header';
    header.style.cssText = `
            padding: 10px 12px; background: rgba(30, 41, 59, 0.8); cursor: move;
            display: flex; justify-content: space-between; align-items: center;
            border-bottom: 1px solid rgba(148, 163, 184, 0.2); user-select: none;
        `;
    const title = document.createElement('div');
    title.innerHTML = '<b>🌩 Ổ mây đối lưu (CB)</b>';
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
      'Đặt một ổ mây <b>đổi luồng bay thật</b>: tàu bay vector vòng tránh, và nếu '
      + 'mây chắn trục tiếp cận cuối liên tục 10 s thì cả sân <b>đổi đầu CHC</b>. '
      + 'Kéo ổ mây trên bản đồ chỉ phát lệnh khi <b>thả chuột</b>.';
    canhBao.style.cssText = `
            padding: 8px 12px; font-size: 10.5px; line-height: 1.45; color: #e9d5ff;
            background: rgba(168, 85, 247, 0.10); border-bottom: 1px solid rgba(168,85,247,.25);
        `;

    const toolbar = document.createElement('div');
    toolbar.style.cssText = 'padding:10px;display:flex;gap:6px;align-items:center;border-bottom:1px solid rgba(148,163,184,0.1);';

    this.btnDat = document.createElement('button');
    this.btnDat.className = 'nav-btn';
    this.btnDat.style.cssText = 'flex:1;font-size:11px;padding:5px;cursor:pointer;';
    this.btnDat.onclick = () => {
      batChePlace();
      this.syncNutDat();
    };

    this.countLabel = document.createElement('span');
    this.countLabel.style.cssText = 'font-size:11px;font-weight:600;color:#94a3b8;font-variant-numeric:tabular-nums;';

    toolbar.appendChild(this.btnDat);
    toolbar.appendChild(this.countLabel);

    this.listContainer = document.createElement('div');
    this.listContainer.style.cssText = 'flex:1;overflow-y:auto;padding:6px 8px;max-height:380px;';

    const footer = document.createElement('div');
    footer.style.cssText = 'padding:8px;border-top:1px solid rgba(148,163,184,0.1);display:flex;gap:6px;background:rgba(30,41,59,0.5);';

    const btnDongBo = document.createElement('button');
    btnDongBo.innerText = 'Đồng bộ lại';
    btnDongBo.className = 'nav-btn';
    btnDongBo.title = 'Phát lại toàn bộ danh sách xuống engine.\n'
      + 'Cần sau VATC_ON hoặc RESET: sổ vùng phía engine rỗng trong khi bản đồ vẫn vẽ.';
    btnDongBo.style.cssText = 'flex:1;font-size:11px;padding:4px;cursor:pointer;';
    btnDongBo.onclick = () => {
      const n = dongBoLai();
      btnDongBo.innerText = `Đã gửi ${n}`;
      setTimeout(() => { btnDongBo.innerText = 'Đồng bộ lại'; }, 1500);
    };

    const btnXoaHet = document.createElement('button');
    btnXoaHet.innerText = 'Xoá tất cả';
    btnXoaHet.className = 'nav-btn';
    btnXoaHet.style.cssText = 'flex:1;font-size:11px;padding:4px;cursor:pointer;';
    btnXoaHet.onclick = () => { xoaTatCa(); this.render(); };

    footer.appendChild(btnDongBo);
    footer.appendChild(btnXoaHet);

    this.modalElement.appendChild(header);
    this.modalElement.appendChild(canhBao);
    this.modalElement.appendChild(toolbar);
    this.modalElement.appendChild(this.listContainer);
    this.modalElement.appendChild(footer);
    document.body.appendChild(this.modalElement);
  }

  private syncNutDat(): void {
    if (!this.btnDat) return;
    const bat = dangODangPlace();
    this.btnDat.innerText = bat ? '✛ Nhấp lên bản đồ… (bấm để huỷ)' : '+ Đặt ổ mây mới';
    this.btnDat.style.background = bat ? 'rgba(192,132,252,0.28)' : '';
  }

  private oSo(gt: number, don_vi: string, rong: string, onSet: (v: number) => void): HTMLInputElement {
    const inp = document.createElement('input');
    inp.type = 'number';
    inp.value = String(gt);
    inp.title = don_vi;
    inp.style.cssText = `width:${rong};padding:3px 4px;background:#0f172a;color:#e2e8f0;border:1px solid rgba(148,163,184,0.25);border-radius:3px;font-size:10.5px;box-sizing:border-box;`;
    inp.onchange = () => {
      const v = Number(inp.value.trim());
      if (!Number.isFinite(v)) return;
      onSet(v);
    };
    return inp;
  }

  private render(): void {
    this.syncNutDat();
    const ds = danhSachOMay();
    this.countLabel.textContent = `${ds.length} ổ mây`;
    this.listContainer.innerHTML = '';

    if (ds.length === 0) {
      this.listContainer.innerHTML =
        '<div style="text-align:center;padding:20px;color:#64748b;font-size:12px;">'
        + 'Chưa có ổ mây nào.<br/>Bấm “Đặt ổ mây mới” rồi nhấp lên bản đồ.</div>';
      return;
    }

    ds.forEach(o => {
      const row = document.createElement('div');
      row.className = 'cb-cloud-row';
      row.dataset.cb = o.ma;
      row.style.cssText = 'display:flex;flex-direction:column;gap:4px;padding:6px;border-radius:4px;border-bottom:1px solid rgba(148,163,184,0.07);';

      const h1 = document.createElement('div');
      h1.style.cssText = 'display:flex;align-items:center;gap:8px;';
      const ma = document.createElement('span');
      ma.textContent = o.ma;
      ma.style.cssText = 'font-weight:700;font-family:ui-monospace,Consolas,monospace;font-size:12px;min-width:56px;';
      const toado = document.createElement('span');
      toado.textContent = `${o.lat.toFixed(3)}, ${o.lon.toFixed(3)}`;
      toado.style.cssText = 'flex:1;font-size:10.5px;color:#94a3b8;font-variant-numeric:tabular-nums;';
      const btnXoa = document.createElement('button');
      btnXoa.innerText = 'Xoá';
      btnXoa.className = 'nav-btn';
      btnXoa.style.cssText = 'font-size:10px;padding:2px 8px;cursor:pointer;';
      btnXoa.onclick = () => { xoa(o.ma); this.render(); };
      h1.appendChild(ma);
      h1.appendChild(toado);
      h1.appendChild(btnXoa);

      const h2 = document.createElement('div');
      h2.style.cssText = 'display:flex;align-items:center;gap:4px;flex-wrap:wrap;font-size:10px;color:#64748b;';
      const nhan = (t: string) => {
        const s = document.createElement('span');
        s.textContent = t;
        return s;
      };
      h2.appendChild(nhan('bán kính NM'));
      h2.appendChild(this.oSo(o.banKinhNm, 'Bán kính lõi (NM)', '46px',
        v => { sua(o.ma, { banKinhNm: v }); this.render(); }));
      h2.appendChild(nhan('đệm'));
      h2.appendChild(this.oSo(o.demNm, 'Biên đệm (NM)', '42px',
        v => { sua(o.ma, { demNm: v }); this.render(); }));
      h2.appendChild(nhan('sàn ft'));
      h2.appendChild(this.oSo(o.sanFt, 'Sàn (ft AMSL)', '56px',
        v => { sua(o.ma, { sanFt: v }); this.render(); }));
      h2.appendChild(nhan('trần FL'));
      h2.appendChild(this.oSo(o.tranFl, 'Trần (mực bay)', '46px',
        v => { sua(o.ma, { tranFl: v }); this.render(); }));

      // Gió trôi — ô mây tự đi theo thời gian SIM. Đây là thứ cho CT4 một kích
      // hoạt THỰC TẾ: mây trôi vào trục tiếp cận cuối, thay vì phải kéo tay.
      const h3 = document.createElement('div');
      h3.style.cssText = 'display:flex;align-items:center;gap:4px;padding-left:22px;font-size:10px;color:#64748b;';
      const nhanGio = document.createElement('span');
      nhanGio.textContent = 'trôi: hướng°';
      h3.appendChild(nhanGio);
      const inpH = this.oSo(o.troiHuongDeg ?? 0, 'Hướng ổ mây ĐI TỚI (độ)', '46px', () => { /* áp khi bấm nút */ });
      const inpT = this.oSo(o.troiKt ?? 0, 'Tốc độ trôi (kt); 0 = đứng yên', '44px', () => { /* áp khi bấm nút */ });
      inpH.className = 'cb-gio-huong';
      inpT.className = 'cb-gio-toc';
      const nhanTtoc = document.createElement('span');
      nhanTtoc.textContent = 'kt';
      h3.appendChild(inpH);
      h3.appendChild(nhanTtoc);
      h3.appendChild(inpT);

      const btnGio = document.createElement('button');
      btnGio.className = 'nav-btn cb-ap-gio';
      btnGio.textContent = 'Áp gió';
      btnGio.title = 'Đặt gió trôi. MỐC tính trôi đặt lại về vị trí hiện tại —\n'
        + 'giữ mốc cũ thì quãng đã đi bị tính lại bằng vận tốc mới và ổ mây nhảy chỗ.';
      btnGio.style.cssText = 'font-size:10px;padding:2px 8px;cursor:pointer;margin-left:auto;';
      btnGio.onclick = () => {
        const hd = Number(inpH.value.trim());
        const tc = Number(inpT.value.trim());
        if (!Number.isFinite(hd) || !Number.isFinite(tc)) return;
        datGio(o.ma, hd, tc);
        this.render();
      };
      h3.appendChild(btnGio);

      row.appendChild(h1);
      row.appendChild(h2);
      row.appendChild(h3);
      this.listContainer.appendChild(row);
    });
  }

  private makeDraggable(): void {
    if (!this.modalElement) return;
    const header = this.modalElement.querySelector('.cb-cloud-modal-header') as HTMLElement;
    let isDragging = false;
    let startX = 0, startY = 0, initialLeft = 0, initialTop = 0;
    header.onpointerdown = (e: PointerEvent) => {
      isDragging = true;
      startX = e.clientX; startY = e.clientY;
      const r = this.modalElement!.getBoundingClientRect();
      initialLeft = r.left; initialTop = r.top;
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
}

export const cbCloudModal = new CbCloudModal();
