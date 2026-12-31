/* Chuỗi của trang Huấn luyện ATC (`pages/TrainingAtcPage.tsx`).
 *
 * Lưu ý về ngôn ngữ, cố ý không nhất quán: readback là **thoại vô tuyến tiếng
 * Anh** do máy chủ sinh ra (xem `WebATM/nlu/README.md`) nên không dịch; còn
 * cảnh báo và lý do bị chặn là **văn bản giải thích cho kiểm soát viên**, luôn
 * tiếng Việt kể cả khi giao diện đang để tiếng Anh. Hai thứ đó đến từ máy chủ
 * nên không nằm trong tệp này.
 */
export const training = {
  vi: {
    'nav.training': 'Huấn luyện',
    'nav.trainingAtc': 'Huấn luyện ATC',

    'training.page.title': 'Huấn luyện ATC',
    'training.page.description':
      'Buồng tập thời gian thực trên một node Vatm-Engine riêng (cổng 11010/11011). Hoàn toàn tách khỏi nền tảng mô phỏng nhanh: phiên tập chạy 1x và nhận huấn lệnh xen vào, còn kịch bản mô phỏng nhanh giữ nguyên khả năng sinh lại y hệt.',

    // Bảng điều khiển phiên
    'training.session.title': 'Phiên huấn luyện',
    'training.session.error': 'Không thực hiện được',
    'training.session.nodeUp': 'Node đang chạy',
    'training.session.nodeDown': 'Node chưa chạy',
    'training.session.linked': 'Đã kết nối',
    'training.session.unlinked': 'Chưa kết nối',
    'training.session.unmanaged': 'Không do WebFTS khởi — không dừng hộ',
    'training.session.ports': 'Cổng huấn luyện',
    'training.session.ftsPorts': 'Cổng mô phỏng nhanh',
    'training.session.simSpeed': 'Tốc độ mô phỏng',
    'training.session.pid': 'Mã tiến trình',
    'training.session.start': 'Dựng phiên',
    'training.session.restart': 'Dựng lại phiên',
    'training.session.stop': 'Dừng phiên',
    'training.session.stopNode': 'Dừng node',
    'training.session.stopNodeHint':
      'Dừng hẳn tiến trình engine huấn luyện. Không ảnh hưởng tới nền tảng mô phỏng nhanh.',
    'training.session.isolationNote':
      'Dựng phiên sẽ nạp kịch bản sạch, đặt tốc độ 1x và tạo tàu bay tập trên node huấn luyện. Nền tảng mô phỏng nhanh không bị tác động.',

    // Danh sách tàu bay
    'training.traffic.title': 'Tàu bay trong phiên',
    'training.traffic.count': '{n} tàu bay',
    'training.traffic.empty': 'Chưa có tàu bay. Bấm “Dựng phiên” để bắt đầu.',
    'training.traffic.callsign': 'Số hiệu',
    'training.traffic.level': 'Mực bay',
    'training.traffic.speed': 'Tốc độ (kt)',
    'training.traffic.track': 'Vệt bay',

    // Bài tập
    'training.scenario.title': 'Bài tập',
    'training.scenario.label': 'Chọn bài tập',
    'training.scenario.none': '— Không dùng bài tập (3 tàu bay gõ thử) —',
    'training.scenario.noneHint':
      'Không chọn bài tập thì phiên dựng với ba tàu bay rời rạc trên lộ điểm thật, chỉ đủ để gõ thử huấn lệnh.',
    'training.scenario.objectives': 'Mục tiêu của học viên',
    'training.scenario.showMore': 'Xem tình huống và {n} mục tiêu còn lại',
    'training.scenario.whyUnverified': 'Vì sao chưa xác nhận',
    'training.scenario.centre': 'Tâm màn hình: {fix}',
    'training.scenario.separation': 'Phân cách {nm} NM / {ft} ft',
    'training.scenario.unverified': 'Dữ liệu chưa được xác nhận',
    'training.scenario.loadFailed': 'Có tệp bài tập không nạp được',

    // Bản đồ
    'training.map.aircraft': 'Tàu bay',
    'training.map.simTime': 'Thời gian mô phỏng',
    'training.map.selected': 'Đang chọn',

    // Ô nhập huấn lệnh nổi chồng (chỉ ở chế độ toàn màn hình)
    'training.dock.collapse': 'Gập ô nhập huấn lệnh',
    'training.dock.collapseHint': 'Gập ô nhập xuống để trả sạch nền ra-đa',
    'training.dock.expand': 'Ô nhập huấn lệnh',
    'training.dock.expandHint': 'Mở lại ô nhập huấn lệnh',

    // Bảng strip
    'training.strip.title': 'Bảng strip',
    'training.strip.empty': 'Chưa có tàu bay nào trong phiên.',
    'training.strip.callsign': 'Số hiệu / loại',
    'training.strip.level': 'Mực bay',
    'training.strip.speed': 'kt',
    'training.strip.heading': 'CAP',
    'training.strip.vs': 'ft/ph',
    'training.strip.conflictWith': 'XUNG ĐỘT với {callsigns}',

    // Cảnh báo xung đột
    'training.conflict.predictedTitle': 'XUNG ĐỘT DỰ BÁO',
    'training.conflict.violationTitle': 'ĐANG MẤT PHÂN CÁCH',
    'training.conflict.standard': 'ngưỡng {nm} NM / {ft} ft',
    'training.conflict.cpa': 'CPA {nm} NM sau {s} s',
    'training.conflict.now': 'đang cách {nm} NM / {ft} ft',
    'training.conflict.lineLabel': '{nm} NM / {s} s',
    'training.conflict.more': 'và {n} cặp nữa',
    'training.conflict.unverified':
      'Ngưỡng phân cách chưa được xác nhận cho vùng trời này:',

    // Ô nhập huấn lệnh
    // Bấm-để-nói
    'training.voice.holdToTalk': 'Giữ để nói',
    'training.voice.releaseToSend': 'Nhả ra là gửi…',
    'training.voice.openingMic': 'Đang mở micro…',
    'training.voice.transcribing': 'Đang nghe…',
    'training.voice.heard': 'Máy nghe được:',
    'training.voice.confidence': '(tin cậy {pct}%)',
    'training.voice.tooShort': 'Đoạn thu quá ngắn. Giữ nút cho tới khi dứt câu.',
    'training.voice.unsupported': 'Trình duyệt này không thu âm được, hoặc trang không chạy trên HTTPS/localhost nên quyền micro bị chặn. Vẫn gõ huấn lệnh được bình thường.',

    'training.clearance.title': 'Huấn lệnh',
    'training.clearance.subtitle':
      'Gõ huấn lệnh bằng tiếng Anh (thoại vô tuyến ICAO). Máy chủ hiểu, kiểm chứng và trả câu đọc lại; lệnh chỉ tới engine sau khi bạn xác nhận.',
    'training.clearance.placeholder': 'Ví dụ: HVN101 turn left heading 180',
    'training.clearance.parse': 'Hiểu câu này',
    'training.clearance.confirm': 'Xác nhận & phát lệnh',
    'training.clearance.confirmHint': 'Phát lệnh tới node huấn luyện sau khi đã đọc lại',
    'training.clearance.confirmBlocked':
      'Chỉ bật khi câu huấn lệnh được hiểu và qua lớp kiểm chứng',
    'training.clearance.cancel': 'Huỷ',
    'training.clearance.error': 'Lỗi',
    'training.clearance.offline': 'Chưa có phiên huấn luyện',
    'training.clearance.offlineHint': 'Bấm “Dựng phiên” ở bảng bên trái trước khi gõ huấn lệnh.',
    'training.clearance.callsignsInSession': 'Tàu bay đang có:',
    'training.clearance.sentTitle': 'Đã phát lệnh',
    'training.clearance.sentHint': 'Theo dõi tàu bay trên bản đồ để xác nhận engine đã thực hiện.',
    'training.clearance.sendFailed': 'PHÁT THẤT BẠI',
    'training.clearance.examples': 'Mẫu câu huấn lệnh nói được',
    'training.clearance.examplesHint': 'Bấm để chèn vào ô nhập',

    // Mô tả tham số của ý định (dùng chung với panel bấm-để-nói)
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

    // Chú thích cho từng mẫu câu
    'training.examples.heading': 'dẫn hướng',
    'training.examples.level': 'mực bay',
    'training.examples.speed': 'tốc độ',
    'training.examples.direct': 'bay thẳng tới điểm trên đường bay',
    'training.examples.levelRate': 'mực bay kèm tốc độ xuống — dạng an toàn nhất',
    'training.examples.rate': 'chỉ đổi tốc độ xuống; chỉ dùng được khi tàu bay ĐANG xuống',
    'training.examples.conditional': 'huấn lệnh điều kiện; điểm phải nằm trên đường bay',
    'training.examples.multi': 'nhiều mệnh đề trong một câu',
    'training.examples.frequency':
      'chuyển tần số — chỉ ghi nhận, engine không có khái niệm tần số',

    // Kết quả phân tích
    'training.status.ok': 'Hiểu được — chờ xác nhận',
    'training.status.ambiguous': 'Hiểu chưa chắc — cần nói rõ lại',
    'training.status.rejected': 'Hiểu được nhưng bị lớp kiểm chứng từ chối',
    'training.status.unparsed': 'Không hiểu được câu này',
    'training.source.grammar': 'tầng văn phạm',
    'training.source.llm': 'tầng mô hình ngôn ngữ',
    'training.outcome.understood': 'Hiểu thành lệnh gì',
    'training.outcome.noCommand': '— không rút được huấn lệnh nào —',
    'training.outcome.readback': 'Câu đọc lại & cảnh báo',
    'training.outcome.blocked': 'Lý do bị chặn',
  },
  en: {
    'nav.training': 'Training',
    'nav.trainingAtc': 'ATC Training',

    'training.page.title': 'ATC Training',
    'training.page.description':
      'Real-time training position on its own Vatm-Engine node (ports 11010/11011). Fully separate from the fast-time platform: the training session runs at 1x and accepts spoken clearances, while fast-time scenarios keep their bit-identical reproducibility.',

    'training.session.title': 'Training session',
    'training.session.error': 'Action failed',
    'training.session.nodeUp': 'Node running',
    'training.session.nodeDown': 'Node stopped',
    'training.session.linked': 'Connected',
    'training.session.unlinked': 'Not connected',
    'training.session.unmanaged': 'Not started by WebFTS — will not be stopped',
    'training.session.ports': 'Training ports',
    'training.session.ftsPorts': 'Fast-time ports',
    'training.session.simSpeed': 'Simulation rate',
    'training.session.pid': 'Process id',
    'training.session.start': 'Start session',
    'training.session.restart': 'Restart session',
    'training.session.stop': 'Stop session',
    'training.session.stopNode': 'Stop node',
    'training.session.stopNodeHint':
      'Terminate the training engine process. Does not affect the fast-time platform.',
    'training.session.isolationNote':
      'Starting a session loads a clean scenario, sets the rate to 1x and creates training aircraft on the training node. The fast-time platform is untouched.',

    'training.traffic.title': 'Aircraft in session',
    'training.traffic.count': '{n} aircraft',
    'training.traffic.empty': 'No aircraft yet. Press "Start session" to begin.',
    'training.traffic.callsign': 'Callsign',
    'training.traffic.level': 'Level',
    'training.traffic.speed': 'Speed (kt)',
    'training.traffic.track': 'Track',

    'training.scenario.title': 'Exercise',
    'training.scenario.label': 'Pick an exercise',
    'training.scenario.none': '- No exercise (3 aircraft for typing practice) -',
    'training.scenario.noneHint':
      'With no exercise selected the session starts with three unconnected aircraft on real fixes, which is only enough to try out clearances.',
    'training.scenario.objectives': 'Trainee objectives',
    'training.scenario.showMore': 'Show the situation and {n} more objectives',
    'training.scenario.whyUnverified': 'Why not confirmed',
    'training.scenario.centre': 'Scope centre: {fix}',
    'training.scenario.separation': 'Separation {nm} NM / {ft} ft',
    'training.scenario.unverified': 'Data not yet confirmed',
    'training.scenario.loadFailed': 'Some exercise files could not be loaded',

    'training.map.aircraft': 'Aircraft',
    'training.map.simTime': 'Sim time',
    'training.map.selected': 'Selected',

    // Floating clearance box (full-screen mode only)
    'training.dock.collapse': 'Collapse clearance box',
    'training.dock.collapseHint': 'Fold the clearance box away to clear the radar picture',
    'training.dock.expand': 'Clearance box',
    'training.dock.expandHint': 'Open the clearance box again',

    'training.strip.title': 'Strip bay',
    'training.strip.empty': 'No aircraft in the session yet.',
    'training.strip.callsign': 'Callsign / type',
    'training.strip.level': 'Level',
    'training.strip.speed': 'kt',
    'training.strip.heading': 'HDG',
    'training.strip.vs': 'ft/min',
    'training.strip.conflictWith': 'CONFLICT with {callsigns}',

    'training.conflict.predictedTitle': 'PREDICTED CONFLICT',
    'training.conflict.violationTitle': 'SEPARATION LOST',
    'training.conflict.standard': 'minima {nm} NM / {ft} ft',
    'training.conflict.cpa': 'CPA {nm} NM in {s} s',
    'training.conflict.now': 'now {nm} NM / {ft} ft apart',
    'training.conflict.lineLabel': '{nm} NM / {s} s',
    'training.conflict.more': 'and {n} more pairs',
    'training.conflict.unverified':
      'The separation minima are not yet confirmed for this airspace:',

    // Push to talk
    'training.voice.holdToTalk': 'Hold to talk',
    'training.voice.releaseToSend': 'Release to send…',
    'training.voice.openingMic': 'Opening microphone…',
    'training.voice.transcribing': 'Listening…',
    'training.voice.heard': 'Heard:',
    'training.voice.confidence': '({pct}% confidence)',
    'training.voice.tooShort': 'That clip was too short. Hold the button until you finish the sentence.',
    'training.voice.unsupported': 'This browser cannot record audio, or the page is not on HTTPS/localhost so microphone access is blocked. Typing clearances still works.',

    'training.clearance.title': 'Clearance',
    'training.clearance.subtitle':
      'Type the clearance in English (ICAO radiotelephony). The server parses and validates it and returns a readback; nothing reaches the engine until you confirm.',
    'training.clearance.placeholder': 'e.g. HVN101 turn left heading 180',
    'training.clearance.parse': 'Parse',
    'training.clearance.confirm': 'Confirm & send',
    'training.clearance.confirmHint': 'Send to the training node after reading back',
    'training.clearance.confirmBlocked': 'Enabled only once the clearance parses and validates',
    'training.clearance.cancel': 'Cancel',
    'training.clearance.error': 'Error',
    'training.clearance.offline': 'No training session',
    'training.clearance.offlineHint': 'Press "Start session" on the left before typing a clearance.',
    'training.clearance.callsignsInSession': 'Aircraft in session:',
    'training.clearance.sentTitle': 'Clearance sent',
    'training.clearance.sentHint': 'Watch the aircraft on the map to confirm the engine applied it.',
    'training.clearance.sendFailed': 'SEND FAILED',
    'training.clearance.examples': 'Phraseology the system understands',
    'training.clearance.examplesHint': 'Click to insert into the input box',

    'training.params.turnLeft': 'turn left',
    'training.params.turnRight': 'turn right',
    'training.params.heading': 'heading',
    'training.params.climb': 'climb',
    'training.params.descend': 'descend',
    'training.params.maintain': 'maintain',
    'training.params.speed': 'speed',
    'training.params.directTo': 'direct to',
    'training.params.rate': 'vertical rate',
    'training.params.frequency': 'frequency',
    'training.params.afterPassing': 'after passing',
    'training.params.advisory': 'acknowledged only — nothing sent to the engine',

    'training.examples.heading': 'vectoring',
    'training.examples.level': 'flight level',
    'training.examples.speed': 'speed',
    'training.examples.direct': 'direct to a fix already on the route',
    'training.examples.levelRate': 'level plus rate of descent — the safest form',
    'training.examples.rate': 'rate only; valid only while the aircraft IS descending',
    'training.examples.conditional': 'conditional clearance; the fix must be on the route',
    'training.examples.multi': 'several clauses in one transmission',
    'training.examples.frequency':
      'frequency change — acknowledged only, the engine has no frequency concept',

    'training.status.ok': 'Understood — awaiting confirmation',
    'training.status.ambiguous': 'Not certain — please rephrase',
    'training.status.rejected': 'Understood but rejected by validation',
    'training.status.unparsed': 'Could not parse this',
    'training.source.grammar': 'grammar tier',
    'training.source.llm': 'language-model tier',
    'training.outcome.understood': 'Parsed as',
    'training.outcome.noCommand': '— no clearance extracted —',
    'training.outcome.readback': 'Readback & warnings',
    'training.outcome.blocked': 'Why it was blocked',
  },
};
