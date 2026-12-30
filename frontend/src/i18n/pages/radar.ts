/* Chuỗi của buồng ra-đa dùng chung (`modules/radar/`, `ui/radar/`).
 *
 * Tách khỏi `training.ts` vì buồng ra-đa KHÔNG thuộc riêng trang huấn luyện: nó
 * là thành phần dùng chung, nhận nguồn dữ liệu qua tham số. Đặt chuỗi dưới tiền
 * tố `training.*` sẽ khiến trang thứ hai dùng nó phải gọi khoá mang tên trang
 * khác — đúng kiểu lệch pha mà quy ước đặt khoá theo trang sinh ra để tránh. */

export const radar = {
  vi: {
    'radar.controls': 'Lớp hiển thị ra-đa',
    'radar.layers': 'Lớp',
    'radar.layers.expandHint': 'Mở bảng chọn lớp hiển thị',
    'radar.layers.collapseHint': 'Thu bảng chọn lớp để trả lại màn hình ra-đa',
    'radar.group.tracks': 'Vệt',
    'radar.group.chart': 'Nền hải đồ',
    'radar.labels': 'Nhãn',
    'radar.labels.hint': 'Khối dữ liệu cạnh vệt: số hiệu, loại tàu, mức bay, tốc độ',
    'radar.speedVector': 'Vector tốc độ',
    'radar.speedVector.hint':
      'Đoạn thẳng tới vị trí dự báo theo tốc độ và vệt bay hiện tại (ngoại suy thẳng)',
    'radar.speedVector.minutes': 'phút',
    'radar.history': 'Vệt lịch sử',
    'radar.history.hint': 'Các dấu vị trí đã đi qua; chấm càng thưa thì tốc độ càng lớn',
    'radar.conflictPairs': 'Cặp xung đột',
    'radar.conflictPairs.hint':
      'Đường nối cặp tàu bay bị dự báo vi phạm phân cách, kèm cự ly tại điểm tiếp cận gần nhất và đếm ngược. Nét liền = đang mất phân cách, nét đứt = dự báo. Trang Mô phỏng trực tiếp không có dữ liệu cặp nên lớp này để trống ở đó.',
    'radar.rangeRings': 'Vòng cự ly',
    'radar.rangeRings.hint': 'Vòng tròn cự ly quanh tâm vùng tập, ghi bán kính theo hải lý',
    'radar.compassRose': 'Hoa gió',
    'radar.compassRose.hint':
      'Vạch chia phương vị trên vòng cự ly ngoài cùng, ghi theo Bắc THẬT (dự án chưa có dữ liệu độ lệch từ)',
    'radar.navFixes': 'Điểm trọng yếu',
    'radar.navFixes.hint':
      'Ký hiệu tam giác kèm tên, lấy từ dữ liệu phương thức bay và Phụ lục A V4.1 của dự án',
    'radar.navAirports': 'Sân bay',
    'radar.navAirports.hint': 'Ký hiệu hình vuông kèm mã ICAO, lấy từ bộ dữ liệu sân bay của Tổng công ty',
    'radar.sectors': 'Ranh giới vùng trời',
    'radar.sectors.hint': 'Biên TMA/CTR và phân khu vẽ nét đứt, nguồn AIP ENR 2.1',
    'radar.navChart.missing': 'Chưa nạp được dữ liệu dẫn đường — không có gì để vẽ',
    'radar.navChart.failed': 'Thiếu nền hải đồ',
    'radar.recentre': 'Canh lại khung',
    'radar.fullscreen.enter': 'Toàn màn hình',
    'radar.fullscreen.enterHint':
      'Buồng ra-đa chiếm trọn màn hình, ẩn hai cột bên. Phím tắt: F, Ctrl+Shift+F hoặc F11.',
    'radar.fullscreen.exit': 'Thu nhỏ',
    'radar.fullscreen.exitHint': 'Về bố cục ba cột. Phím tắt: Esc, F hoặc Ctrl+Shift+F.',
  },
  en: {
    'radar.controls': 'Radar display layers',
    'radar.layers': 'Layers',
    'radar.layers.expandHint': 'Open the layer picker',
    'radar.layers.collapseHint': 'Collapse the layer picker to free up the scope',
    'radar.group.tracks': 'Tracks',
    'radar.group.chart': 'Chart underlay',
    'radar.labels': 'Labels',
    'radar.labels.hint': 'Data block beside each track: callsign, type, flight level, speed',
    'radar.speedVector': 'Speed vector',
    'radar.speedVector.hint':
      'Leader line to the predicted position at the current speed and track (straight extrapolation)',
    'radar.speedVector.minutes': 'min',
    'radar.history': 'History trail',
    'radar.history.hint': 'Past position marks; wider dot spacing means higher speed',
    'radar.conflictPairs': 'Conflict pairs',
    'radar.conflictPairs.hint':
      'Lines joining aircraft pairs predicted to lose separation, labelled with the distance at closest point of approach and a countdown. Solid = separation already lost, dashed = predicted. The live simulation page has no pair data, so this layer is empty there.',
    'radar.rangeRings': 'Range rings',
    'radar.rangeRings.hint': 'Range rings around the training area centre, labelled in nautical miles',
    'radar.compassRose': 'Compass rose',
    'radar.compassRose.hint':
      'Bearing ticks on the outermost range ring, referenced to TRUE north (no magnetic variation data in this project yet)',
    'radar.navFixes': 'Fixes',
    'radar.navFixes.hint':
      'Triangles with names, taken from the project procedure data and Appendix A V4.1',
    'radar.navAirports': 'Airports',
    'radar.navAirports.hint': 'Squares with ICAO codes, taken from the corporation aerodrome dataset',
    'radar.sectors': 'Airspace boundaries',
    'radar.sectors.hint': 'TMA/CTR and sector boundaries drawn dashed, sourced from AIP ENR 2.1',
    'radar.navChart.missing': 'Navigation data not loaded — nothing to draw',
    'radar.navChart.failed': 'Chart underlay incomplete',
    'radar.recentre': 'Recentre',
    'radar.fullscreen.enter': 'Full screen',
    'radar.fullscreen.enterHint':
      'Give the radar scope the whole screen and hide both side columns. Shortcuts: F, Ctrl+Shift+F or F11.',
    'radar.fullscreen.exit': 'Exit full screen',
    'radar.fullscreen.exitHint':
      'Back to the three-column layout. Shortcuts: Esc, F or Ctrl+Shift+F.',
  },
};
