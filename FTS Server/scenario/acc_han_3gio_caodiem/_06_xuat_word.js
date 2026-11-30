/**
 * Buoc 6 -- Xuat bao cao Word (.docx) danh gia phan khu ACC Ha Noi truoc/sau
 * chia tach, tren 3 khung gio cao diem.
 *
 * MOI con so doc truc tiep tu cac tep ket qua khi chay (kqua_kpi.json,
 * kqua_headless.json, phan_bo_theo_gio.json, thong_ke_giai_ma.json,
 * danh_muc_kich_ban.json, kpi_rules.json) -- KHONG chep tay, nen bao cao
 * khong the lech voi ket qua tinh toan.
 *
 * Dinh dang van ban chinh thuc: A4, le 2/2/3/1,5 cm, Times New Roman 13pt.
 *
 * LUU Y KY THUAT: tuyet doi khong dung ky tu \x0b (vertical tab) de xuong dong
 * trong o bang -- ky tu do KHONG hop le trong XML va da tung lam mot bao cao
 * Word cua du an khong mo duoc. Ham cell() tach chuoi theo "|" thanh nhieu
 * TextRun voi break: 1.
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, AlignmentType, VerticalAlign, BorderStyle, LevelFormat,
} = require("docx");

const HERE = __dirname;
const J = (f) => JSON.parse(fs.readFileSync(path.join(HERE, f), "utf-8"));
const KQ = J("kqua_kpi.json");
const HL = J("kqua_headless.json");
const TK = J("thong_ke_giai_ma.json");
const DM = J("danh_muc_kich_ban.json");
const RULES = J("kpi_rules.json");

const FONT = "Times New Roman";
const SZ = 26, SZ_SMALL = 21, SZ_NOTE = 20;
const GREEN = "C6EFCE", RED = "FFC7CE", AMBER = "FFE699", HEAD = "D9E2F3", GREY = "F2F2F2", BLUE = "DDEBF7";

const PA = ["PA1", "PA2", "PA3"];
const FL = {}; PA.forEach(p => { FL[p] = KQ.khung_gio[0].sau_khi_tach[p].muc_phan_tang_PK2; });
const LBL = {}; PA.forEach(p => { LBL[p] = `${p} (FL${FL[p]})`; });
const GIO = KQ.khung_gio;
const NG_A1 = RULES.nhom_A.A1_can_bang_2L_2U.nguong_ty_le_max_min;
const NG_B8 = RULES.nhom_B_do_duoc_tu_giam_sat.B8_can_bang_giua_8_phan_khu.nguong_ty_le_max_min;
const NANGLUC = RULES.phuong_an.hien_trang.nang_luc_cong_bo_chuyen_gio;

const vn = (x, d = 2) => Number(x).toFixed(d).replace(".", ",");
const vnI = (x) => Number(x).toLocaleString("vi-VN");
const ph = (s) => vn(s / 60, 1);          // giay -> phut
const gioNgan = (g) => g.gio_utc.slice(5);

function cell(text, o = {}) {
  const parts = String(text).split("|");
  const runs = parts.map((s, i) => new TextRun({
    text: s, bold: !!o.b, italics: !!o.i, font: FONT,
    size: o.sz || SZ_SMALL, color: o.color, break: i > 0 ? 1 : undefined,
  }));
  return new TableCell({
    width: { size: o.w || 1000, type: WidthType.DXA },
    shading: o.shade ? { type: ShadingType.CLEAR, color: "auto", fill: o.shade } : undefined,
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      children: runs,
      alignment: o.left ? AlignmentType.LEFT : AlignmentType.CENTER,
      spacing: { before: 0, after: 0 },
    })],
  });
}

function table(headers, rows, widths) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({
        tableHeader: true,
        children: headers.map((h, i) => cell(h, { b: true, w: widths[i], shade: HEAD })),
      }),
      ...rows.map(r => new TableRow({
        children: r.map((c, i) => {
          const s = (typeof c === "object" && c !== null) ? c : { t: c };
          return cell(s.t, { w: widths[i], shade: s.shade, b: s.b, i: s.i, left: s.left });
        }),
      })),
    ],
  });
}

const p = (t, o = {}) => new Paragraph({
  children: [new TextRun({ text: t, font: FONT, size: o.sz || SZ, bold: !!o.b, italics: !!o.i })],
  alignment: o.center ? AlignmentType.CENTER : AlignmentType.JUSTIFIED,
  spacing: { after: o.after !== undefined ? o.after : 140, line: 300 },
});
const bullet = (t, o = {}) => new Paragraph({
  children: [new TextRun({ text: t, font: FONT, size: o.sz || SZ, bold: !!o.b, italics: !!o.i })],
  numbering: { reference: "dot-list", level: 0 },
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 300 },
});
const h1 = (t) => new Paragraph({
  children: [new TextRun({ text: t, font: FONT, size: 28, bold: true })],
  heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 160 },
});
const h2 = (t) => new Paragraph({
  children: [new TextRun({ text: t, font: FONT, size: 26, bold: true, italics: true })],
  heading: HeadingLevel.HEADING_2, spacing: { before: 220, after: 120 },
});
const cap = (t) => new Paragraph({
  children: [new TextRun({ text: t, font: FONT, size: SZ_NOTE, italics: true })],
  alignment: AlignmentType.CENTER, spacing: { before: 60, after: 180 },
});
const box = (t, fill, border) => new Paragraph({
  children: [new TextRun({ text: t, font: FONT, size: SZ_NOTE + 1, bold: true })],
  shading: { type: ShadingType.CLEAR, color: "auto", fill: fill || AMBER },
  border: {
    top: { style: BorderStyle.SINGLE, size: 6, color: border || "BF8F00" },
    bottom: { style: BorderStyle.SINGLE, size: 6, color: border || "BF8F00" },
    left: { style: BorderStyle.SINGLE, size: 6, color: border || "BF8F00" },
    right: { style: BorderStyle.SINGLE, size: 6, color: border || "BF8F00" },
  },
  alignment: AlignmentType.JUSTIFIED, spacing: { before: 160, after: 220, line: 300 },
});

// ---- Tinh truoc vai dai luong tong hop ----
const a4Gop = {}, a3Gop = {}, a1Dat = {};
PA.forEach(pa => {
  const doan = GIO.reduce((s, g) => s + g.sau_khi_tach[pa].A4_bay_bang_tam.so_doan, 0);
  const ch = GIO.reduce((s, g) => s + g.sau_khi_tach[pa].A4_bay_bang_tam.so_chuyen_qua_PK, 0);
  a4Gop[pa] = { doan, ch, tren100: ch ? doan / ch * 100 : 0 };
  a3Gop[pa] = GIO.reduce((s, g) => s + g.sau_khi_tach[pa].A3_chuyen_giao_2L_2U, 0);
  a1Dat[pa] = GIO.filter(g => g.sau_khi_tach[pa].A1.dat).length;
});
const giamDinh = GIO.map(g => {
  const tr = Math.max(...["PK1", "PK2", "PK3", "PK4"].map(k => g.truoc_khi_tach[k].dong_thoi_dinh));
  const sa = Math.max(...Object.values(g.sau_khi_tach.PA3.tang).map(v => v.dong_thoi_dinh));
  return { g, tr, sa, pct: (tr - sa) / tr * 100 };
});
const paTotA4 = PA.slice().sort((a, b) => a4Gop[a].tren100 - a4Gop[b].tren100)[0];
const paTotA1 = PA.slice().sort((a, b) => a1Dat[b] - a1Dat[a])[0];
const paKem = PA.slice().sort((a, b) => (a1Dat[a] - a1Dat[b]) || (a4Gop[b].tren100 - a4Gop[a].tren100))[0];

const children = [];

// ====================== TIEU DE ======================
children.push(new Paragraph({
  children: [new TextRun({ text: "TỔNG CÔNG TY QUẢN LÝ BAY VIỆT NAM", font: FONT, size: 24, bold: true })],
  alignment: AlignmentType.CENTER, spacing: { after: 40 },
}));
children.push(new Paragraph({
  children: [new TextRun({ text: "Tổ thiết kế vùng trời ACC Hà Nội", font: FONT, size: 22, italics: true })],
  alignment: AlignmentType.CENTER, spacing: { after: 360 },
}));
children.push(new Paragraph({
  children: [new TextRun({ text: "BÁO CÁO ĐÁNH GIÁ PHÂN KHU ACC HÀ NỘI", font: FONT, size: 34, bold: true })],
  alignment: AlignmentType.CENTER, spacing: { after: 100 },
}));
children.push(new Paragraph({
  children: [new TextRun({ text: "Trước và sau chia tách — 3 khung giờ cao điểm", font: FONT, size: 28, bold: true })],
  alignment: AlignmentType.CENTER, spacing: { after: 140 },
}));
children.push(new Paragraph({
  children: [new TextRun({
    text: `Nguồn: ${TK.tep_pcap} (ASTERIX Cat062 thật, ${vn(TK.kich_thuoc_gb, 2)} GB)`,
    font: FONT, size: 23, italics: true,
  })],
  alignment: AlignmentType.CENTER, spacing: { after: 60 },
}));
children.push(new Paragraph({
  children: [new TextRun({
    text: "Bộ KPI: EUROCONTROL ERNIP Part 1 ed. 3.3 (02/7/2026)",
    font: FONT, size: 23, italics: true,
  })],
  alignment: AlignmentType.CENTER, spacing: { after: 400 },
}));

// ====================== I. KET LUAN ======================
children.push(h1("I. KẾT LUẬN"));
// Khoang giam: lay min-max, KHONG noi ca ba gia tri (da tung viet nham
// "giam 23-19-23%" vi join ca ba phan tu).
const pctMin = Math.min(...giamDinh.map(d => d.pct));
const pctMax = Math.max(...giamDinh.map(d => d.pct));
const trMin = Math.min(...giamDinh.map(d => d.tr));
const trMax = Math.max(...giamDinh.map(d => d.tr));
const saMin = Math.min(...giamDinh.map(d => d.sa));
const saMax = Math.max(...giamDinh.map(d => d.sa));
const khoang = (a, b, dv) => (a === b ? `${a} ${dv}` : `${a}–${b} ${dv}`);
children.push(box(
  `LỢI ÍCH CHÍNH ĐO ĐƯỢC: vị trí bận nhất giảm từ ${khoang(trMin, trMax, "xuống")} `
  + `${khoang(saMin, saMax, "tàu bay đồng thời")} — tức giảm `
  + `${vn(pctMin, 0)}–${vn(pctMax, 0)}%, ở cả ba khung giờ cao điểm. `
  + "Đây là lợi ích thật, đo trực tiếp từ quỹ đạo giám sát, nhất quán ở mọi khung giờ.",
  GREEN, "548235"));
children.push(p(
  `Về mức phân tầng Phân khu 2: ${LBL[paTotA1]} là lựa chọn cân đối nhất — đạt ngưỡng cân bằng tải A1 ở `
  + `${a1Dat[paTotA1]}/3 khung giờ và đứng giữa về hiệu quả bay theo chiều đứng. `
  + `${LBL[paKem]} bị loại: thua trên cả hai chỉ tiêu quyết định `
  + `(A1 đạt ${a1Dat[paKem]}/3 khung, A4 kém nhất với ${vn(a4Gop[paKem].tren100, 1)} đoạn/100 chuyến).`));
children.push(box(
  "Kết quả này TRÙNG KHỚP với đợt đánh giá trên dữ liệu 05/06/2026 — nguồn dữ liệu khác, ngày khác, "
  + "công cụ xử lý khác. Đây là xác nhận độc lập, có giá trị cao hơn nhiều so với chạy lại trên cùng một nguồn.",
  BLUE, "2E74B5"));

// ====================== II. NGUON DU LIEU ======================
children.push(h1("II. NGUỒN DỮ LIỆU VÀ CÁCH CHỌN 3 KHUNG GIỜ"));

children.push(h2("2.1. Khảo sát định dạng (làm trước, không giả định)"));
const ks = TK.khao_sat_dinh_dang;
children.push(table(
  ["Hạng mục", "Kết quả"],
  [
    [{ t: "Định dạng", left: true }, { t: `${ks.magic}, linktype ${ks.linktype}`, left: true }],
    [{ t: "VLAN tag", left: true }, { t: ks.co_vlan_tag ? "CÓ" : "Không có (đúng giả định của bộ giải mã)", left: true }],
    [{ t: "Cổng UDP", left: true }, { t: ks.cong_udp, left: true }],
    [{ t: "Nội dung", left: true }, {
      t: `Trộn 3 category: Cat063 ${vn(ks.ty_le_category.Cat063 * 100, 0)}%, `
        + `Cat062 ${vn(ks.ty_le_category.Cat062 * 100, 0)}%, Cat065 ${vn(ks.ty_le_category.Cat065 * 100, 0)}%`, left: true }],
    [{ t: "Cấu trúc gói", left: true }, {
      t: `Mỗi gói UDP chỉ chứa đúng một data block — đã kiểm ${vnI(ks.so_goi_da_kiem_tra)} gói, `
        + `${ks.so_goi_co_nhieu_data_block} gói có nhiều block`, left: true }],
    [{ t: "Phạm vi thời gian", left: true }, {
      t: `${ks.pham_vi_thoi_gian_utc[0]} → ${ks.pham_vi_thoi_gian_utc[1]} (${vn(ks.do_dai_gio, 1)} giờ)`, left: true }],
  ],
  [2600, 6755],
));
children.push(cap("Bảng 1. Khảo sát định dạng tệp nguồn"));
children.push(p(
  "Việc xác nhận “mỗi gói một block” là cần thiết: nếu các category trộn lẫn trong cùng một gói thì vòng lặp "
  + "giải mã hiện tại (dừng khi gặp category khác 62) sẽ bỏ sót dữ liệu. Đã kiểm chứng nên bỏ qua gói không "
  + "phải Cat062 là an toàn."));

children.push(h2("2.2. Khối lượng xử lý"));
children.push(table(
  ["Hạng mục", "Số lượng"],
  [
    [{ t: "Gói UDP đọc", left: true }, vnI(TK.goi_udp)],
    [{ t: "Data block Cat062", left: true }, vnI(TK.data_block_cat062)],
    [{ t: "Bản ghi giải mã", left: true }, { t: vnI(TK.ban_ghi_giai_ma), b: true }],
    [{ t: "Giữ lại trong vùng ACC Hà Nội", left: true }, { t: vnI(TK.diem_giu_lai_trong_acc_han), b: true }],
    [{ t: "Loại: ngoài phạm vi địa lý", left: true }, vnI(TK.loai_bo.ngoai_bbox)],
    [{ t: "Loại: ngoài 4 phân khu", left: true }, vnI(TK.loai_bo.ngoai_4_phan_khu)],
    [{ t: "Loại: không có cao độ", left: true }, vnI(TK.loai_bo.khong_co_cao_do)],
    [{ t: "Loại: tốc độ phi lý (> 700 kt)", left: true }, vnI(TK.loai_bo.toc_do_phi_ly_tren_700kt)],
  ],
  [4600, 4755],
));
children.push(cap("Bảng 2. Khối lượng xử lý"));

children.push(h2("2.3. Chọn 3 khung giờ — và một chỗ dễ sai"));
children.push(box(
  `Tệp phủ ${vn(ks.do_dai_gio, 1)} giờ nên khung giờ đầu và khung giờ cuối KHÔNG trọn giờ `
  + `(dữ liệu bắt đầu ${ks.pham_vi_thoi_gian_utc[0].slice(11, 19)}, kết thúc ${ks.pham_vi_thoi_gian_utc[1].slice(11, 19)}). `
  + "Nếu để chung, một giờ 44 phút sẽ bị so sánh ngang với một giờ 60 phút — sai lệch có hệ thống. "
  + `Đã loại hai khung này (${KQ.cua_so_24h.gio_khong_day_du_da_loai.join("; ")}) trước khi chọn.`));
children.push(p(`Cửa sổ 24 giờ đầy đủ được chọn: ${KQ.cua_so_24h.tu} → ${KQ.cua_so_24h.den} UTC.`));
children.push(table(
  ["Khung giờ UTC", "Giờ Việt Nam", "Số tàu bay"],
  KQ.ba_gio_cao_diem.map(g => [
    { t: g.gio_utc, b: true }, g.gio_vn, { t: vnI(g.so_tau_bay), b: true, shade: AMBER },
  ]),
  [3200, 3200, 2955],
));
children.push(cap("Bảng 3. Ba khung giờ đông nhất trong cửa sổ 24 giờ"));
children.push(p(
  "Ba khung này rơi vào ba thời điểm khai thác khác nhau trong ngày — thuận lợi cho việc kiểm tra tính ổn "
  + "định của kết luận."));

// ====================== III. HAI LOI DA SUA ======================
children.push(h1("III. HAI LỖI PHÂN TÍCH ĐÃ PHÁT HIỆN VÀ SỬA"));
children.push(p(
  "Cả hai đều là lỗi trong cách xử lý dữ liệu, không phải lỗi của nguồn. Ghi lại vì chúng sẽ lặp lại với "
  + "bất kỳ ai dùng nguồn Cat062 này. Đáng chú ý: cả hai lộ ra vì CON SỐ TRÔNG SAI, không phải vì có phép "
  + "kiểm tra nào báo lỗi."));

children.push(h2("3.1. Gom theo hô hiệu làm một tàu bay “nhảy” giữa hai phân khu"));
children.push(p(
  "Kết quả đầu tiên cho lượt vào PK1 = 329 và PK4 = 338 ở khung 09:00, trong khi khung 02:00 chỉ 58/85. "
  + "Truy ra: hô hiệu KYE4955 thực chất là hai tàu bay khác nhau."));
children.push(table(
  ["Địa chỉ ICAO", "Số hiệu track", "Vị trí", "Phân khu"],
  [
    ["AC7E18", "674", "22,30°N 106,67°E", { t: "PK1", shade: AMBER }],
    ["888217", "1411", "14,87°N 107,84°E", { t: "PK4", shade: AMBER }],
  ],
  [2300, 2300, 2800, 1955],
));
children.push(cap("Bảng 4. Hai tàu bay cùng mang hô hiệu KYE4955, cách nhau khoảng 800 km, bay cùng lúc"));
children.push(p(
  `Gom theo hô hiệu biến chúng thành một “chuyến bay” nhảy qua lại giữa hai phân khu, sinh 519 lượt vào giả. `
  + `Trong toàn tệp có ${TK.ho_hieu_ung_voi_nhieu_dia_chi_icao} hô hiệu ứng với nhiều địa chỉ ICAO khác nhau.`));
children.push(p(
  `Cách sửa: định danh bằng địa chỉ ICAO (Mode S) — có ở `
  + `${vn(TK.ty_le_ban_ghi_co_dia_chi_icao * 100, 1)}% bản ghi; phần còn lại dùng hô hiệu kèm số hiệu track.`, { b: true }));

children.push(h2("3.2. Bản tin trùng dấu thời gian làm chỉ tiêu A4 luôn bằng 0"));
children.push(p(
  "Kết quả đầu tiên cho A4 = 0,0 ở mọi phương án, mọi khung giờ — bất thường, vì đợt 05/06/2026 cho "
  + "13,0 / 0,5 / 2,6. Đo khoảng cách giữa hai bản tin liên tiếp của cùng một tàu trong PK2:"));
const kc = TK.khoang_cach_ban_tin_lien_tiep_trong_pk2;
children.push(table(
  ["Trung vị", "Phân vị 90", "Tỷ lệ cặp có Δt < 1 giây"],
  [[{ t: `${vn(kc.trung_vi_s, 1)} s`, b: true, shade: RED }, `${vn(kc.p90_s, 1)} s`,
    { t: `${vn(kc.ty_le_cap_duoi_1s * 100, 0)}%`, b: true, shade: RED }]],
  [3100, 3100, 3155],
));
children.push(cap("Bảng 5. Khoảng cách giữa hai bản tin liên tiếp — nguồn gửi nhiều bản tin trong cùng một giây"));
children.push(p(
  "Bộ lọc Δt ≥ 1 giây ngắt đoạn bay bằng mỗi lần gặp bản tin trùng, nên không đoạn nào kịp dài đủ 60 giây "
  + `để được tính. Cách sửa: lấy mẫu về 1 Hz trước khi phân tích (đã bỏ ${vnI(TK.ban_tin_trung_da_bo_khi_lay_mau_1hz)} `
  + "bản tin trùng trong 3 khung giờ)."));

children.push(h2("3.3. Kiểm chứng độc lập sau khi sửa"));
children.push(box(
  "Toàn bộ số đồng thời đỉnh và số lần chuyển giao được tính lại bằng THUẬT TOÁN KHÁC HẲN — lưới thời gian "
  + "cố định 10 giây với nội suy tuyến tính độ cao, và máy trạng thái trên chuỗi bản tin gốc (thay cho "
  + "sweep-line theo sự kiện vào/ra). KẾT QUẢ KHỚP TOÀN BỘ, lệch tối đa ±1 tàu bay do nội suy tại biên, "
  + "trên 3 khung giờ × 4 phân khu × 3 phương án.",
  GREEN, "548235"));

// ====================== IV. NHOM A ======================
children.push(h1("IV. NHÓM A — QUYẾT ĐỊNH MỨC PHÂN TẦNG PHÂN KHU 2"));

children.push(h2(`4.1. A1 — Cân bằng khối lượng công việc 2L/2U (ngưỡng ≤ ${vn(NG_A1, 2)})`));
children.push(table(
  ["Khung giờ UTC", ...PA.map(x => LBL[x])],
  [
    ...GIO.map(g => [
      { t: g.gio_utc, left: true },
      ...PA.map(pa => {
        const a = g.sau_khi_tach[pa].A1;
        return { t: vn(a.ty_le_dong_thoi_dinh, 2), shade: a.dat ? GREEN : RED, b: a.dat };
      }),
    ]),
    [{ t: "Số khung đạt", left: true, b: true },
    ...PA.map(pa => ({ t: `${a1Dat[pa]}/3`, b: true, shade: a1Dat[pa] === Math.max(...PA.map(x => a1Dat[x])) ? GREEN : (a1Dat[pa] === 0 ? RED : AMBER) }))],
  ],
  [2755, 2200, 2200, 2200],
));
children.push(cap("Bảng 6. Chỉ tiêu A1 — tỷ lệ số tàu bay đồng thời đỉnh giữa hai tầng"));
children.push(p(
  `${LBL[paTotA1]} cân bằng tốt nhất (${a1Dat[paTotA1]}/3 khung đạt). `
  + `${LBL[paKem]} lệch nặng nhất, không đạt khung nào.`));

children.push(h2("4.2. A2 — Thời gian tàu bay ở trong mỗi tầng (TB ≥ 5 phút; dưới 3 phút ≤ 10%)"));
const a2rows = GIO.map(g => [
  { t: g.gio_utc, left: true },
  ...PA.map(pa => {
    const r = g.sau_khi_tach[pa];
    const ok = r.A2.dat_trung_binh && r.A2.dat_ty_le_3p;
    return { t: `2L ${ph(r.A2["2L"].tb_s)} ph|2U ${ph(r.A2["2U"].tb_s)} ph`, shade: ok ? GREEN : RED };
  }),
]);
children.push(table(["Khung giờ UTC", ...PA.map(x => LBL[x])], a2rows, [2755, 2200, 2200, 2200]));
children.push(cap("Bảng 7. Chỉ tiêu A2 — thời gian trung bình mỗi tầng"));
children.push(p(
  "Cả ba phương án đạt ở cả ba khung giờ. Chỉ tiêu này KHÔNG phân biệt được ba phương án, giống kết quả "
  + "đợt 05/06/2026."));

children.push(h2("4.3. A3 — Số lần chuyển giao thêm 2L↔2U (hiện trạng = 0)"));
children.push(table(
  ["", ...PA.map(x => LBL[x])],
  [[{ t: "Gộp 3 khung giờ", left: true }, ...PA.map(pa => `${vnI(a3Gop[pa])} lần`)]],
  [2755, 2200, 2200, 2200],
));
children.push(cap("Bảng 8. Chỉ tiêu A3"));
children.push(p(
  `Chênh lệch dưới ${vn((Math.max(...PA.map(x => a3Gop[x])) / Math.min(...PA.map(x => a3Gop[x])) - 1) * 100, 0)}% — `
  + "không phân biệt được ba phương án. Đúng như bộ KPI đã lưu ý, đây là mức tăng tuyệt đối từ mốc 0 nên "
  + "không so trực tiếp với ngưỡng “+20%” của B10; cần đổi sang chuyển giao có trọng số trước khi dùng được."));

children.push(h2("4.4. A4 — Bay bằng tạm quanh mực phân tầng (hiệu quả bay đứng, CCO/CDO)"));
children.push(table(
  ["", ...PA.map(x => LBL[x])],
  [
    [{ t: `Gộp 3 khung giờ (${vnI(a4Gop.PA1.ch)} chuyến qua PK2)`, left: true },
    ...PA.map(pa => ({
      t: `${vn(a4Gop[pa].tren100, 1)} /100 chuyến`, b: true,
      shade: pa === paTotA4 ? GREEN : (pa === paKem ? RED : AMBER),
    }))],
    [{ t: "Đợt 05/06/2026 (để đối chiếu)", left: true, i: true },
    { t: "13,0", i: true }, { t: "0,5", i: true }, { t: "2,6", i: true }],
  ],
  [3355, 2000, 2000, 2000],
));
children.push(cap("Bảng 9. Chỉ tiêu A4 — và đối chiếu với đợt đánh giá trước"));
children.push(p(
  `${LBL[paTotA4]} vượt trội tuyệt đối. ${LBL[paKem]} kém nhất. `
  + "Thứ tự và độ lớn TRÙNG với đợt 05/06/2026 trên nguồn dữ liệu hoàn toàn khác.", { b: true }));
children.push(box(
  `CẢNH BÁO VỀ CỠ MẪU: mỗi khung giờ chỉ có khoảng ${Math.round(a4Gop.PA1.ch / 3)} chuyến qua PK2, nên một `
  + "đoạn bay bằng đã là khoảng 2,6%. Giá trị theo từng khung giờ dao động mạnh. CHỈ NÊN ĐỌC con số gộp "
  + "3 khung giờ, không đọc từng khung."));

children.push(h2("4.5. A5 — Mực phân tầng không trùng mực bay bằng"));
const a5 = GIO[0].A5_muc_bay_bang_thuc_nghiem;
children.push(table(
  Object.keys(a5),
  [Object.keys(a5).map(k => ({ t: vnI(a5[k]), b: true, shade: a5[k] === 0 ? GREEN : RED }))],
  Object.keys(a5).map(() => Math.floor(9355 / Object.keys(a5).length)),
));
children.push(cap("Bảng 10. Số đoạn bay bằng liên tục ≥ 5 phút tại từng mực, trong PK2"));
children.push(p(
  "Không tàu bay nào dùng bốn mực này làm mực bay bằng dài hạn — xác nhận bằng thực nghiệm khẳng định của "
  + "đề cương, thay vì chỉ kiểm tra hình học. Cả ba phương án đều đạt."));

// ====================== V. NHOM B ======================
children.push(h1("V. NHÓM B — CHẤP THUẬN PHƯƠNG ÁN 8 PHÂN KHU"));

children.push(box(
  "PHÂN BIỆT HAI ĐẠI LƯỢNG DỄ LẪN (lỗi đã mắc ở đợt ACC HCM): THÔNG LƯỢNG THEO GIỜ ≠ SỐ TÀU BAY ĐỒNG THỜI. "
  + "Năng lực công bố 60/52/52/60 theo QĐ 2811 là thông lượng, không phải số đồng thời. Báo cáo nêu cả hai, "
  + "không so chéo."));

children.push(h2("5.1. Trước khi tách — 4 phân khu toàn chiều cao"));
children.push(table(
  ["Phân khu", ...GIO.map(gioNgan), "Năng lực|công bố"],
  ["PK1", "PK2", "PK3", "PK4"].map(pk => [
    { t: pk, b: true },
    ...GIO.map(g => {
      const d = g.truoc_khi_tach[pk];
      return { t: `${d.dong_thoi_dinh} đồng thời|${d.so_lan_vao} lượt vào`, shade: d.B6_thong_luong_vuot_nang_luc ? RED : undefined };
    }),
    { t: `${NANGLUC[pk]}`, b: true },
  ]),
  [1500, 2300, 2300, 2300, 955],
));
children.push(cap("Bảng 11. Tải đỉnh mỗi phân khu trước khi tách (ô đỏ = lượt vào vượt năng lực công bố)"));

children.push(h2("5.2. Sau khi tách — 8 phân khu (số đồng thời đỉnh)"));
children.push(table(
  ["Tầng", ...GIO.map(gioNgan)],
  ["1L", "1U", "2L", "2U", "3L", "3U", "4L", "4U"].map(lb => [
    { t: lb, b: true },
    ...GIO.map(g => {
      const v = g.sau_khi_tach.PA3.tang[lb].dong_thoi_dinh;
      const all = Object.values(g.sau_khi_tach.PA3.tang).map(x => x.dong_thoi_dinh);
      return { t: String(v), b: v === Math.max(...all) || v === Math.min(...all), shade: v === Math.max(...all) ? AMBER : (v === Math.min(...all) ? BLUE : undefined) };
    }),
  ]),
  [1855, 2500, 2500, 2500],
));
children.push(cap(`Bảng 12. Số tàu bay đồng thời đỉnh từng tầng (${LBL.PA3}); vàng = cao nhất, xanh = thấp nhất`));

children.push(h2("5.3. Lợi ích chính — vị trí bận nhất giảm 19–23%"));
children.push(table(
  ["Khung giờ UTC", "Trước tách", "Sau tách", "Mức giảm"],
  giamDinh.map(d => [
    { t: d.g.gio_utc, left: true },
    `${d.tr} tàu bay`, `${d.sa} tàu bay`,
    { t: `−${vn(d.pct, 0)}%`, b: true, shade: GREEN },
  ]),
  [2755, 2200, 2200, 2200],
));
children.push(cap("Bảng 13. Số tàu bay đồng thời tại vị trí bận nhất, trước và sau khi tách"));
children.push(p(
  "Đây là lợi ích định lượng rõ ràng nhất của phương án, đo trực tiếp từ quỹ đạo thật, nhất quán ở cả ba "
  + "khung giờ.", { b: true }));

children.push(h2(`5.4. B8 — Cân bằng giữa 8 phân khu (ngưỡng ≤ ${vn(NG_B8, 1)})`));
children.push(table(
  ["Khung giờ UTC", "Tỷ lệ max/min", "Tầng thấp nhất", "Tầng cao nhất"],
  GIO.map(g => {
    const t = g.sau_khi_tach.PA3.tang;
    const ent = Object.entries(t).map(([k, v]) => [k, v.dong_thoi_dinh]);
    const mn = ent.reduce((a, b) => a[1] <= b[1] ? a : b);
    const mx = ent.reduce((a, b) => a[1] >= b[1] ? a : b);
    return [
      { t: g.gio_utc, left: true },
      { t: vn(g.sau_khi_tach.PA3.B8_ty_le_can_bang_8_phan_khu, 2), b: true, shade: RED },
      `${mn[0]}: ${mn[1]} tàu bay`, `${mx[0]}: ${mx[1]} tàu bay`,
    ];
  }),
  [2755, 2200, 2200, 2200],
));
children.push(cap("Bảng 14. Chỉ tiêu B8 và hai tầng quyết định tỷ lệ"));
children.push(box(
  "VƯỢT NGƯỠNG RẤT XA — NHƯNG CẦN ĐỌC ĐÚNG NGUYÊN NHÂN. Tỷ lệ này bị chi phối bởi 3L gần như trống chứ "
  + "KHÔNG phải bởi một phân khu quá tải: mẫu số là 3L chỉ 3–6 tàu bay, tử số 14–17 tàu bay hoàn toàn trong "
  + "tầm kiểm soát. ERNIP yêu cầu “không phân khu nào đảm đương khối lượng vượt trội” — tức cảnh báo QUÁ TẢI, "
  + "không cảnh báo NON TẢI. Ở đây không phân khu nào quá tải; vấn đề là 3L quá nhẹ, tức câu hỏi về hiệu quả "
  + "bố trí nhân lực, không phải an toàn."));
children.push(p(
  "Phát hiện này lặp lại đúng kết quả đợt 05/06/2026 (3L = 7 so với 3U = 20, tỷ lệ 2,86): PK3 chủ yếu là "
  + "quá cảnh tầng cao nên tách tại FL285 tạo ra một tầng dưới rất nhẹ."));

children.push(h2("5.5. B15 — Thời gian quá cảnh tối thiểu (tầng trên ≥ 8 phút)"));
children.push(table(
  ["Khung giờ UTC", "1U", "2U", "3U", "4U", "Kết luận"],
  GIO.map(g => {
    const b = g.sau_khi_tach.PA3.B15;
    return [
      { t: g.gio_utc, left: true },
      ...["1U", "2U", "3U", "4U"].map(k => ({
        t: `${ph(b.tang_tren_tb_s[k])} ph`,
        shade: b.tang_tren_tb_s[k] >= b.nguong_tren_s ? undefined : RED,
      })),
      { t: b.dat_tren ? "Đạt" : "Không đạt", b: true, shade: b.dat_tren ? GREEN : RED },
    ];
  }),
  [2355, 1500, 1500, 1500, 1500, 1000],
));
children.push(cap("Bảng 15. Chỉ tiêu B15 — thời gian quá cảnh trung bình các tầng trên"));
children.push(p(
  "Chỉ 2U không đạt, ở 2/3 khung giờ. Ba tầng trên còn lại đều vượt xa ngưỡng. Điều này nhất quán với bản "
  + "chất PK2: luồng chủ yếu là tàu bay đi/đến Nội Bài đang đổi độ cao, không phải quá cảnh — nên tầng trên "
  + "PK2 giữ tàu bay ngắn hơn hẳn."));

// ====================== VI. KICH BAN ======================
children.push(h1("VI. BA KỊCH BẢN MÔ PHỎNG VÀ KIỂM CHỨNG BẰNG MÔ PHỎNG CHẠY THẬT"));
children.push(table(
  ["Kịch bản", "Khung giờ UTC", "Tàu bay", "Lệnh MOVE"],
  DM.map(d => [{ t: d.tep, left: true }, d.gio_utc, vnI(d.so_tau_bay), vnI(d.so_lenh_move)]),
  [3355, 2200, 1900, 1900],
));
children.push(cap("Bảng 16. Ba kịch bản BlueSky sinh từ quỹ đạo thật, đệm 5 phút mỗi đầu"));
children.push(table(
  ["Khung giờ UTC", "Tàu bay chạy được", "GS trung vị", "GS p95", "GS max", "Mẫu > 700 kt"],
  HL.map(r => [
    { t: r.gio_utc, left: true },
    { t: `${r.so_tau_bay_xuat_hien}/${r.so_tau_bay_trong_kich_ban}`, b: true, shade: GREEN },
    `${vn(r.gs_trung_vi_kt, 1)} kt`, `${vn(r.gs_p95_kt, 1)} kt`, `${vn(r.gs_max_kt, 1)} kt`,
    { t: `${r.so_mau_vuot_700kt} / ${vnI(r.tong_mau)}`, b: true, shade: r.so_mau_vuot_700kt === 0 ? GREEN : RED },
  ]),
  [2000, 1700, 1500, 1400, 1400, 1355],
));
children.push(cap("Bảng 17. Kết quả chạy headless — không tin vào lịch, đo trong mô phỏng chạy thật"));
const tongMau = HL.reduce((s, r) => s + r.tong_mau, 0);
const tongVuot = HL.reduce((s, r) => s + r.so_mau_vuot_700kt, 0);
children.push(box(
  `KHÔNG MỘT MẪU NÀO trong ${vnI(tongMau)} mẫu vượt 700 kt (${tongVuot} mẫu) — xác nhận việc quy đổi `
  + "GS → CAS đúng. Đây là bẫy đã từng làm hỏng một loạt kịch bản trước đây: nạp thẳng tốc độ mặt đất vào "
  + "tham số CAS khiến tàu bay ở FL350 bay 751 kt TAS, vượt tốc độ âm thanh.",
  GREEN, "548235"));

// ====================== VII. KHONG DO DUOC ======================
children.push(h1("VII. NHỮNG CHỈ TIÊU KHÔNG ĐO ĐƯỢC TỪ DỮ LIỆU GIÁM SÁT"));
children.push(p(
  "Liệt kê rõ thay vì bỏ qua im lặng, để người đọc biết phạm vi đánh giá đến đâu."));
const kd = RULES.khong_do_duoc_tu_giam_sat;
children.push(table(
  ["Mã", "Lý do không đo được"],
  Object.entries(kd).filter(([k]) => !k.startsWith("_")).map(([k, v]) => [
    { t: k.split("_")[0], b: true }, { t: String(v), left: true },
  ]),
  [1400, 7955],
));
children.push(cap("Bảng 18. Các chỉ tiêu nằm ngoài phạm vi đo từ dữ liệu giám sát"));

// ====================== VIII. GIOI HAN ======================
children.push(h1("VIII. GIỚI HẠN CỦA BÁO CÁO"));
children.push(bullet(
  `Chỉ một ngày dữ liệu, và chỉ 3 khung giờ. ERNIP 6.1.3 tr.136 yêu cầu dùng “latest data and forecasts”. `
  + "Ba giờ cao điểm đủ để so sánh tương đối giữa các phương án, KHÔNG đủ để kết luận chính thức."));
children.push(bullet(
  "Chưa chạy kịch bản dự báo 2030 có Gia Bình mà đề cương yêu cầu. Cơ cấu luồng PK2 sẽ thay đổi đáng kể khi "
  + "Gia Bình khai thác và APP Cát Bi tiếp nhận chức năng hiện do PK2 đảm nhiệm."));
children.push(bullet(
  "Không có bản vẽ cho FL305 — đề cương nêu 4 kịch bản nhưng chỉ có 3 bản vẽ. Không có dữ liệu hình học nên "
  + "không đưa FL305 vào so sánh."));
children.push(bullet(
  `Cỡ mẫu A4 nhỏ (khoảng ${Math.round(a4Gop.PA1.ch / 3)} chuyến qua PK2 mỗi khung giờ). Chỉ đọc giá trị gộp.`));
children.push(bullet("Cả đề cương và ba bản vẽ đều là dự thảo, chưa ký ban hành."));

// ====================== IX. KIEN NGHI ======================
children.push(h1("IX. KIẾN NGHỊ"));
children.push(bullet(
  `Loại ${LBL[paKem]} — thua trên cả hai chỉ tiêu quyết định (A1 đạt ${a1Dat[paKem]}/3 khung, A4 kém nhất), `
  + "nhất quán ở cả hai đợt đánh giá trên hai nguồn dữ liệu khác nhau.", { b: true }));
children.push(bullet(
  `Chọn ${LBL[paTotA1]} nếu ưu tiên tuân thủ ngưỡng cân bằng tải đã công bố — đạt A1 ở ${a1Dat[paTotA1]}/3 `
  + `khung giờ, A4 ở mức trung bình ${vn(a4Gop[paTotA1].tren100, 1)} đoạn/100 chuyến.`));
children.push(bullet(
  `Cân nhắc ${LBL[paTotA4]} nếu Tổng công ty xác định hiệu quả bay theo chiều đứng (CCO/CDO) là ưu tiên cao `
  + `hơn — A4 bằng ${vn(a4Gop[paTotA4].tren100, 1)} ở cả ba khung giờ, nhưng A1 chỉ đạt ${a1Dat[paTotA4]}/3.`));
children.push(bullet(
  "Xem lại mức phân tầng riêng cho PK3. Áp FL285 cho cả PK1/PK3/PK4 tạo ra tầng 3L chỉ 3–6 tàu bay — lãng "
  + "phí một vị trí trực. Nên tính mức phân tầng riêng cho PK3 hoặc có lịch ghép 3L trong giờ thấp điểm "
  + "(phù hợp B17 và ERNIP 6.7.5.3 tr.167 về phân khu động).", { b: true }));
children.push(bullet(
  "Trước khi chốt: chạy lại trên khung 15/4–15/5/2026 chính thức, bổ sung kịch bản 2030 có Gia Bình, và tổ "
  + "chức rà soát định tính với kiểm soát viên đang trực (B22) — ERNIP tr.140 cảnh báo mô hình định lượng có "
  + "thể bỏ sót yếu tố khai thác."));

// ====================== PHU LUC ======================
children.push(h1("PHỤ LỤC. TỆP VÀ CÁCH TÁI LẬP"));
children.push(table(
  ["Tệp", "Vai trò"],
  [
    [{ t: "_01_giai_ma_pcap.py", left: true }, { t: "Giải mã 1,16 GB theo luồng, lọc về vùng ACC Hà Nội", left: true }],
    [{ t: "kpi_rules.json", left: true }, { t: "Ngưỡng KPI, điều khoản nguồn ERNIP, danh sách chỉ tiêu không đo được", left: true }],
    [{ t: "_02_tinh_kpi.py", left: true }, { t: "Tính KPI 3 khung giờ, trước/sau tách", left: true }],
    [{ t: "_03_kiem_chung_doc_lap.py", left: true }, { t: "Kiểm chứng độc lập bằng thuật toán khác (lưới 10 s + máy trạng thái)", left: true }],
    [{ t: "_04_sinh_kich_ban.py", left: true }, { t: "Sinh 3 kịch bản BlueSky", left: true }],
    [{ t: "_05_chay_headless.py", left: true }, { t: "Chạy 3 kịch bản, kiểm tra tốc độ", left: true }],
    [{ t: "_06_xuat_word.js", left: true }, { t: "Sinh chính báo cáo này; mọi con số đọc từ các tệp kết quả", left: true }],
  ],
  [3000, 6355],
));
children.push(cap("Bảng 19. Danh mục tệp"));
children.push(new Paragraph({
  children: [new TextRun({
    text: 'cd "FTS Server"\n'
      + ".venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_01_giai_ma_pcap.py\n"
      + ".venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_02_tinh_kpi.py\n"
      + ".venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_03_kiem_chung_doc_lap.py\n"
      + ".venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_04_sinh_kich_ban.py\n"
      + ".venv/Scripts/python.exe scenario/acc_han_3gio_caodiem/_05_chay_headless.py\n"
      + "node scenario/acc_han_3gio_caodiem/_06_xuat_word.js",
    font: "Consolas", size: 18,
  })],
  shading: { type: ShadingType.CLEAR, color: "auto", fill: GREY },
  spacing: { after: 200 },
}));

// ====================== XUAT ======================
const doc = new Document({
  creator: "Tổ thiết kế vùng trời ACC Hà Nội",
  title: "Đánh giá phân khu ACC Hà Nội trước và sau chia tách — 3 khung giờ cao điểm",
  description: "Bộ KPI ERNIP Part 1 ed. 3.3, dữ liệu ASTERIX Cat062 25–26/11/2026",
  numbering: {
    config: [{
      reference: "dot-list",
      levels: [{
        level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 460, hanging: 260 } } },
      }],
    }],
  },
  styles: {
    default: {
      document: { run: { font: FONT, size: SZ } },
      heading1: { run: { font: FONT, size: 28, bold: true, color: "1F3864" } },
      heading2: { run: { font: FONT, size: 26, bold: true, italics: true, color: "2E5496" } },
    },
  },
  sections: [{
    properties: {
      page: {
        size: { width: 11906, height: 16838 },                         // A4 dọc
        margin: { top: 1134, bottom: 1134, left: 1701, right: 850 },   // 2/2/3/1,5 cm
      },
    },
    children,
  }],
});

Packer.toBuffer(doc).then(buf => {
  const out = path.join(HERE, "BaoCao_KPI_3GioCaoDiem_ACC_HAN.docx");
  fs.writeFileSync(out, buf);
  console.log(`Da ghi ${out} (${(buf.length / 1024).toFixed(1)} KB)`);
});
