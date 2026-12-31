/**
 * Công tắc KSVKL ảo (`webfts_atc`) — thứ quyết định mọi tính năng khác có tác
 * dụng hay không.
 *
 * VÌ SAO CÓ TỆP NÀY (30/12/2026). Bảng ổ mây CB và bảng SUA/FUA đều phát lệnh
 * xuống engine và đều báo "đã gửi" — nhưng người dùng vẫn thấy tàu bay đâm
 * thẳng vào ổ mây. Lý do: giao diện CHƯA TỪNG gửi `VATC_ON`, mà phía plugin
 * `enabled` mặc định `False` và chế độ mặc định là `SHADOW`
 * (`entry.py:77` và `entry.py:410`). `SHADOW` *có* tính ra đường vòng tránh,
 * *có* ghi nhật ký, rồi đặt `da_phat=False` và KHÔNG nói gì với tàu bay. Nhìn
 * từ ngoài, "chưa bật" và "bật rồi nhưng vô hiệu" giống hệt nhau — không có
 * cách nào phân biệt từ giao diện. Hàng điều khiển này tồn tại để chênh lệch
 * đó luôn hiện lên màn hình.
 *
 * BA ĐIỀU DỄ SAI, đã gói sẵn vào đây để người dùng không phải tự nhớ:
 *
 * 1. `bs.stack.stack()` chỉ XẾP HÀNG, lệnh thi hành ở `bs.sim.step()` kế tiếp.
 *    Bắn `PLUGIN LOAD` và `VATC_ON` trong cùng một nhịp thì lệnh sau đọc trạng
 *    thái CŨ. Vì vậy ba lô lệnh được tách bằng {@link NHIP_MS}.
 * 2. `VATC_ON` dựng LẠI `AppController` (`entry.py:457`) ⇒ sổ vùng nguy hiểm
 *    về RỖNG. Mọi ổ mây và mọi vùng P/R/D đang bật bị xoá khỏi engine trong khi
 *    bản đồ vẫn vẽ y nguyên — lại đúng cái vẻ ngoài "bật rồi mà không ăn". Nên
 *    sau khi bật, hàng này TỰ đẩy lại cả hai sổ.
 * 3. `PLUGIN LOAD` được gửi mỗi lần bật. Nếu plugin đã nạp thì engine chỉ báo
 *    lại một dòng vô hại; còn nếu chưa nạp mà ta bỏ qua bước này thì `VATC_ON`
 *    rơi vào hư không, không báo lỗi.
 *
 * GIỚI HẠN CẦN BIẾT: engine KHÔNG đẩy ngược trạng thái KSVKL lên giao diện
 * (`SocketManager`/`DataProcessor` không có kênh nào cho `vatc`). Nên phù hiệu
 * ở đây phản ánh ĐIỀU ĐÃ GỬI, không phải điều engine xác nhận. Chữ trên phù
 * hiệu được chọn theo đúng nghĩa đó, và phản hồi thật của engine nằm ở Console.
 */
import { logger } from '../../utils/Logger';
import {
  VATC_SU_KIEN_TRANG_THAI,
  VATC_HAN_NHIP_MS,
  type TrangThaiVatc,
} from '../../data/vatcState';

// KHÔNG khai báo lại `Window.app` ở đây: nơi khác đã khai báo một bản đầy đủ
// hơn (có `getStateManager`), và hai khối `declare global` lệch nhau thì TS báo
// TS2717 chứ không hợp nhất.

/** Khoảng cách giữa hai lô lệnh, đủ để engine chạy ít nhất một `sim.step()`. */
const NHIP_MS = 500;

const KHOA_LUU = 'webfts.vatc.engine';

/** Tên plugin dùng cho `PLUGIN LOAD` — khớp thư mục `plugins/webfts_atc/`. */
const TEN_PLUGIN = 'WEBFTS_ATC';

type CheDo = 'OFF' | 'SHADOW' | 'RULE_ONLY';

interface MoTaCheDo {
  nhan: string;
  mau: string;
  nen: string;
  /** Câu giải thích hậu quả thực tế, hiện ngay dưới hàng. Rỗng = không hiện. */
  canhBao: string;
}

/**
 * Chữ nghĩa ở đây là phần quan trọng nhất của tệp: nó là thứ duy nhất phân biệt
 * "engine đang phát lệnh" với "engine đang ghi chép suông".
 */
const CHE_DO: Record<CheDo, MoTaCheDo> = {
  OFF: {
    nhan: 'TẮT',
    mau: '#94a3b8',
    nen: 'rgba(148,163,184,.15)',
    canhBao: 'Ổ mây CB và vùng P/R/D chỉ là hình vẽ — engine không xét tới.',
  },
  SHADOW: {
    nhan: 'SHADOW',
    mau: '#fbbf24',
    nen: 'rgba(251,191,36,.15)',
    canhBao:
      'CHỈ GHI NHẬT KÝ — engine tính ra huấn lệnh rồi KHÔNG phát. '
      + 'Tàu bay sẽ bay thẳng qua ổ mây. Chọn RULE_ONLY nếu muốn tàu bay vòng tránh.',
  },
  RULE_ONLY: {
    nhan: 'ĐANG PHÁT LỆNH',
    mau: '#34d399',
    nen: 'rgba(52,211,153,.15)',
    canhBao: '',
  },
};

/**
 * Hai sân bay nêu trong chính docstring của `VATC_ON` (`entry.py:417`).
 * Danh sách thật do cấu hình phía engine quyết định; nếu chọn sân không có,
 * engine trả về câu liệt kê các mã hợp lệ — đọc trong Console.
 */
const SAN_BAY = ['VVLT', 'VVTS'] as const;

interface TrangThai {
  cheDo: CheDo;
  sanBay: string;
}

function doc(): TrangThai {
  const mac: TrangThai = { cheDo: 'OFF', sanBay: 'VVLT' };
  try {
    const raw = localStorage.getItem(KHOA_LUU);
    if (!raw) return mac;
    const o = JSON.parse(raw) as Partial<TrangThai>;
    return {
      cheDo: o.cheDo && o.cheDo in CHE_DO ? o.cheDo : mac.cheDo,
      sanBay: typeof o.sanBay === 'string' && o.sanBay ? o.sanBay : mac.sanBay,
    };
  } catch (e) {
    logger.error('VatcEngineControl', 'Không đọc được trạng thái đã lưu', e);
    return mac;
  }
}

function luu(t: TrangThai): void {
  try {
    localStorage.setItem(KHOA_LUU, JSON.stringify(t));
  } catch (e) {
    logger.error('VatcEngineControl', 'Không lưu được trạng thái', e);
  }
}

function phat(cmd: string): boolean {
  if (!window.app?.sendCommand) {
    logger.warn('VatcEngineControl', `Chưa nối engine, không gửi được: ${cmd}`);
    return false;
  }
  window.app.sendCommand(cmd);
  logger.info('VatcEngineControl', cmd);
  return true;
}

const doi = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));

/**
 * Đẩy lại hai sổ vùng sau khi `VATC_ON` xoá sạch chúng.
 *
 * Nạp động để hàng điều khiển này không kéo theo bảng SUA/FUA và lớp mây vào
 * gói khởi động — cả hai đều đã là mô-đun tách rời.
 */
async function dongBoLaiSoVung(): Promise<{ may: number; vung: number }> {
  let may = 0;
  let vung = 0;
  try {
    const m = await import('./CbCloudLayer');
    may = m.dongBoLai();
  } catch (e) {
    logger.error('VatcEngineControl', 'Không đẩy lại được ổ mây CB', e);
  }
  try {
    const m = await import('../modals/SuaFuaModal');
    vung = m.suaFuaModal.dongBoLai();
  } catch (e) {
    logger.error('VatcEngineControl', 'Không đẩy lại được vùng SUA/FUA', e);
  }
  return { may, vung };
}

/**
 * Dựng hàng điều khiển engine để gắn vào bảng DỮ LIỆU KHÔNG PHẬN.
 *
 * Đặt ở ĐẦU bảng là có chủ đích: đây là công tắc chủ, mọi nút bên dưới đều vô
 * nghĩa khi nó đang TẮT hoặc đang SHADOW.
 */
export function taoHangEngine(): HTMLElement {
  let tt = doc();
  /** Nhịp tim gần nhất từ engine. `null` = chưa nghe thấy lần nào. */
  let ttThat: TrangThaiVatc | null = null;
  /** Mốc nhận nhịp cuối (ms). `0` = chưa từng. */
  let nhipCuoi = 0;

  const hop = document.createElement('div');
  hop.style.cssText =
    'display:flex;flex-direction:column;gap:5px;padding:7px 8px;border-radius:8px;'
    + 'border:1px solid rgba(148,163,184,.25);background:rgba(15,23,42,.8);';

  // -- hàng tiêu đề: nhãn + phù hiệu trạng thái ----------------------------
  // `flex-wrap` + `nowrap` trên cả hai con: trong bảng hẹp, phù hiệu rớt xuống
  // DÒNG DƯỚI thay vì bóp nhãn. Bản đầu (30/12/2026) để nhãn `flex:1` mà không
  // khoá `white-space`, nên "⚙️ KSVKL ảo" bị bẻ làm ba dòng ngay khi phù hiệu
  // dài ra thành "ĐANG PHÁT LỆNH".
  const hangTren = document.createElement('div');
  hangTren.style.cssText =
    'display:flex;align-items:center;gap:6px;flex-wrap:wrap;row-gap:3px;';

  const nhan = document.createElement('span');
  nhan.textContent = '⚙️ KSVKL ảo';
  nhan.style.cssText =
    'font:600 11.5px system-ui,sans-serif;color:#dbeafe;white-space:nowrap;'
    + 'flex:1 0 auto;';
  hangTren.appendChild(nhan);

  const phuHieu = document.createElement('span');
  phuHieu.style.cssText =
    'font:700 9.5px system-ui,sans-serif;padding:2px 6px;border-radius:5px;'
    + 'letter-spacing:.3px;white-space:nowrap;flex:0 0 auto;';
  hangTren.appendChild(phuHieu);
  hop.appendChild(hangTren);

  // -- hàng chọn: sân bay + chế độ -----------------------------------------
  //
  // Nút "Áp" KHÔNG nằm cùng hàng với hai ô chọn. Thử lần đầu (30/12/2026) đặt
  // cả ba trên một hàng thì trong bảng hẹp nút bị đẩy ra ngoài và KHÔNG BẤM
  // ĐƯỢC — mà đổi ô chọn thì cố ý không tự phát lệnh, nên người dùng tưởng đã
  // bật trong khi engine chưa nhận gì. Nút phải chiếm trọn một hàng riêng.
  const hangDuoi = document.createElement('div');
  hangDuoi.style.cssText = 'display:flex;align-items:center;gap:4px;width:100%;';

  // `min-width:0` là bắt buộc: `<select>` có bề rộng nội tại, không có dòng này
  // thì flex không co lại được và hàng tràn ra ngoài bảng.
  const kieuChon =
    'font:500 10.5px system-ui,sans-serif;color:#dbeafe;background:rgba(15,23,42,.9);'
    + 'border:1px solid rgba(148,163,184,.3);border-radius:5px;padding:3px 4px;'
    + 'cursor:pointer;min-width:0;';

  const chonSanBay = document.createElement('select');
  chonSanBay.style.cssText = kieuChon;
  chonSanBay.title =
    'Sân bay cho lớp điều hành tiếp cận M1–M5.\n'
    + 'Danh sách thật do cấu hình phía engine quyết định — chọn sai thì engine '
    + 'liệt kê mã hợp lệ trong Console.';
  SAN_BAY.forEach(s => {
    const o = document.createElement('option');
    o.value = s;
    o.textContent = s;
    chonSanBay.appendChild(o);
  });
  chonSanBay.value = tt.sanBay;
  chonSanBay.style.flex = '1';
  hangDuoi.appendChild(chonSanBay);

  const chonCheDo = document.createElement('select');
  chonCheDo.style.cssText = `${kieuChon}flex:1;`;
  chonCheDo.title =
    'OFF — engine không xét ổ mây / vùng cấm.\n'
    + 'SHADOW — tính và ghi nhật ký nhưng KHÔNG phát lệnh (tàu bay bay thẳng).\n'
    + 'RULE_ONLY — phát huấn lệnh theo luật; đây là chế độ để tàu bay vòng tránh.';
  (Object.keys(CHE_DO) as CheDo[]).forEach(c => {
    const o = document.createElement('option');
    o.value = c;
    o.textContent = c === 'OFF' ? 'TẮT' : c;
    chonCheDo.appendChild(o);
  });
  chonCheDo.value = tt.cheDo;
  chonCheDo.style.flex = '1.4';
  hangDuoi.appendChild(chonCheDo);
  hop.appendChild(hangDuoi);

  // Hàng riêng, trọn bề ngang — xem lý do ở chú thích của `hangDuoi`.
  const nutAp = document.createElement('button');
  nutAp.textContent = 'ÁP XUỐNG ENGINE';
  nutAp.style.cssText =
    'font:700 10.5px system-ui,sans-serif;color:#dbeafe;background:rgba(59,130,246,.25);'
    + 'border:1px solid rgba(59,130,246,.45);border-radius:5px;padding:5px 8px;'
    + 'cursor:pointer;width:100%;letter-spacing:.3px;';
  nutAp.title =
    'Gửi PLUGIN LOAD rồi VATC_ON xuống engine (tách nhịp), sau đó đẩy lại ổ mây '
    + 'và vùng P/R/D — vì VATC_ON xoá sổ vùng phía engine.\n'
    + 'Đổi ô chọn KHÔNG tự gửi: phải bấm nút này.';
  hop.appendChild(nutAp);

  // -- dòng hậu quả / kết quả gửi ------------------------------------------
  const ghiChu = document.createElement('div');
  ghiChu.style.cssText =
    'font:500 9px system-ui,sans-serif;line-height:1.35;color:#94a3b8;';
  hop.appendChild(ghiChu);

  function veLai(): void {
    // ƯU TIÊN TUYỆT ĐỐI cho nhịp tim từ engine. `tt` chỉ là điều ĐÃ GỬI; từ
    // 31/12/2026 engine tự báo trạng thái thật, và hai cái này lệch nhau chính
    // là thứ người dùng cần thấy (khởi động lại engine → plugin tắt → giao
    // diện trước đây vẫn xanh).
    const moi = Date.now() - nhipCuoi < VATC_HAN_NHIP_MS;
    if (!moi) {
      phuHieu.textContent = 'MẤT TÍN HIỆU';
      phuHieu.style.color = '#f87171';
      phuHieu.style.background = 'rgba(248,113,113,.15)';
      phuHieu.title = 'Engine không báo trạng thái trong 7 giây. Có thể chưa chạy, '
        + 'vừa khởi động lại, hoặc plugin chưa được nạp.';
      ghiChu.textContent = nhipCuoi === 0
        ? 'Chưa nghe thấy engine lần nào. Nếu vừa khởi động lại, bấm "ÁP XUỐNG ENGINE".'
        : 'Mất liên lạc với engine. Trạng thái bên dưới là lần nghe cuối, có thể đã cũ.';
      ghiChu.style.color = '#f87171';
      return;
    }

    const batThat = ttThat?.bat === true;
    const cdThat = (ttThat?.che_do || 'OFF') as CheDo;
    const m = CHE_DO[cdThat] ?? CHE_DO.OFF;
    phuHieu.textContent = batThat ? m.nhan : 'TẮT';
    phuHieu.style.color = batThat ? m.mau : CHE_DO.OFF.mau;
    phuHieu.style.background = batThat ? m.nen : CHE_DO.OFF.nen;
    phuHieu.title = 'Trạng thái THẬT do engine báo về, không phải điều đã gửi.';
    // Ở RULE_ONLY phải nói rõ PHẠM VI, nếu không "bật rồi mà vẫn đâm vào mây"
    // lại bị quy cho bộ tránh hỏng.
    //
    // Câu này ĐÃ ĐỔI: tới 30/12/2026 chỉ tàu ĐẾN mới được vòng tránh, nay tàu
    // ĐI và quá cảnh cũng được (`transit_avoid.py`). Hai cổng chặn còn lại là
    // thật và phải nói ra, vì chúng tạo đúng cái vẻ ngoài "không tránh": dưới
    // 3000 ft và trong 12 NM thì KHÔNG bẻ hướng — bẻ hướng một chiếc vừa rời
    // đường CHC nguy hiểm hơn là để nó xuyên rìa ổ mây.
    // Lỗi của engine được ưu tiên hơn mọi câu giải thích khác.
    if (ttThat?.loi_cuoi) {
      ghiChu.textContent = `Engine báo lỗi: ${ttThat.loi_cuoi}`;
      ghiChu.style.color = '#f87171';
      return;
    }

    if (!batThat) {
      ghiChu.textContent = 'Engine đang TẮT KSVKL ảo. Ổ mây và vùng P/R/D chỉ là '
        + 'hình vẽ. Bấm "ÁP XUỐNG ENGINE" để bật.';
      ghiChu.style.color = '#94a3b8';
      return;
    }

    const soVung = ttThat?.vung ?? 0;
    const soMay = ttThat?.may ?? 0;
    // Số vùng ĐỌC TỪ SỔ CỦA ENGINE, không phải từ bảng SUA/FUA. Hai con số
    // lệch nhau nghĩa là lệnh chưa tới nơi — trước đây không cách nào thấy.
    const soLieu = ` · sổ engine: ${soVung} vùng (${soMay} ổ mây) · ${ttThat?.tick ?? 0} nhịp`;

    if (cdThat === 'SHADOW') {
      ghiChu.textContent = CHE_DO.SHADOW.canhBao + soLieu;
      ghiChu.style.color = '#fbbf24';
      return;
    }
    ghiChu.textContent = `Tàu ĐẾN ${ttThat?.san || tt.sanBay}, tàu ĐI và quá cảnh `
      + 'đều vòng tránh. Không bẻ hướng khi dưới 3000 ft hoặc trong 12 NM, và khi '
      + 'bay trên trần / dưới sàn vùng.' + soLieu;
    ghiChu.style.color = '#94a3b8';
  }

  async function ap(): Promise<void> {
    const cheDo = chonCheDo.value as CheDo;
    const sanBay = chonSanBay.value;
    nutAp.disabled = true;
    nutAp.textContent = 'đang gửi…';
    try {
      if (cheDo === 'OFF') {
        if (!phat('VATC_OFF')) {
          ghiChu.textContent = 'Chưa nối engine — không gửi được.';
          ghiChu.style.color = '#f87171';
          return;
        }
        tt = { cheDo, sanBay };
        luu(tt);
        veLai();
        return;
      }

      // Lô 1: nạp plugin. Gửi mỗi lần vì "chưa nạp" là lỗi câm — `VATC_ON` rơi
      // vào hư không mà engine không báo gì.
      if (!phat(`PLUGIN LOAD ${TEN_PLUGIN}`)) {
        ghiChu.textContent = 'Chưa nối engine — không gửi được.';
        ghiChu.style.color = '#f87171';
        return;
      }
      await doi(NHIP_MS);

      // Lô 2: bật. Tách nhịp vì stack chỉ xếp hàng.
      phat(`VATC_ON ${sanBay},${cheDo}`);
      await doi(NHIP_MS);

      // Lô 3: đẩy lại hai sổ vùng mà `VATC_ON` vừa xoá.
      const { may, vung } = await dongBoLaiSoVung();

      tt = { cheDo, sanBay };
      luu(tt);
      veLai();
      const them = `Đã gửi · đẩy lại ${may} ổ mây, ${vung} vùng. Xem Console.`;
      ghiChu.textContent = ghiChu.textContent ? `${ghiChu.textContent}\n${them}` : them;
    } finally {
      nutAp.disabled = false;
      nutAp.textContent = 'ÁP XUỐNG ENGINE';
    }
  }

  nutAp.onclick = () => { void ap(); };
  // Đổi ô chọn KHÔNG tự phát lệnh: người dùng phải bấm "Áp". Tự phát sẽ làm
  // sổ vùng bị xoá và dựng lại ngay giữa lúc họ còn đang chọn dở.
  chonCheDo.onchange = () => {
    const m = CHE_DO[chonCheDo.value as CheDo];
    ghiChu.textContent = `${m.canhBao}${m.canhBao ? ' ' : ''}Chưa gửi — bấm "ÁP XUỐNG ENGINE".`;
    ghiChu.style.color = chonCheDo.value === 'SHADOW' ? '#fbbf24' : '#94a3b8';
  };

  // Nghe nhịp tim từ engine.
  window.addEventListener(VATC_SU_KIEN_TRANG_THAI, (e: Event) => {
    ttThat = (e as CustomEvent<TrangThaiVatc>).detail || null;
    nhipCuoi = Date.now();
    veLai();
  });

  // Vẽ lại định kỳ để trạng thái TỰ CHUYỂN sang "MẤT TÍN HIỆU" khi engine im.
  // Không có nhịp này thì phù hiệu đứng yên ở lần nghe cuối — tức lặp lại đúng
  // lỗi đang sửa, chỉ chậm hơn vài giây.
  window.setInterval(veLai, 2000);

  veLai();
  return hop;
}
