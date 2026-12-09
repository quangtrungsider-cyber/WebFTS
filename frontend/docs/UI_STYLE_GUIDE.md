# Quy ước giao diện nền tảng WebFTS

Áp dụng cho phần quản lý (đăng nhập, Tổng quan, Nghiên cứu, Kịch bản, AIXM, KPI…).
Màn hình mô phỏng với bản đồ (`frontend/src/ui/**`, `WebATM/static/css/style.css`) có hệ màu riêng, không theo tài liệu này.

Tham chiếu: công cụ vận hành (Grafana mặc định, Linear, ứng dụng nội bộ ATC). Bảng dữ liệu là thành phần chính;
không gradient, glow, bóng, animation (trừ hover 120 ms và spinner); không emoji; không hình minh họa.

## 1. Token (`frontend/src/index.css`)

| Nhóm | Token | Giá trị |
|---|---|---|
| Chữ | `--font-sans` | Inter (vendored) → system-ui |
| | `--fs-xl / --fs-md / --fs-base / --fs-sm` | 20 / 15 / 13 / 12 px — chỉ 4 cỡ |
| | `--fw-regular / --fw-semibold` | 400 / 600 — chỉ 2 độ đậm |
| Khoảng cách | `--space-1…6` | 4 / 8 / 12 / 16 / 24 / 32 px (lưới 8 px) |
| Bo góc | `--radius-sm / --radius-md` | 4 / 6 px |
| Kích thước | `--content-max` | 1440 px |
| | `--header-height`, `--control-height`, `--control-height-sm` | 48 / 32 / 28 px |
| Chuyển động | `--transition` | 120 ms ease (chỉ hover) |

Màu theo theme (`html[data-theme="dark"|"light"]`):

| Vai trò | Token | Dark | Light |
|---|---|---|---|
| Nền trang | `--bg` | `#15191f` | `#f6f5f2` |
| Bề mặt (panel, bảng) | `--surface` | `#1c2129` | `#ffffff` |
| Bề mặt nổi / hover | `--surface-2` | `#232a33` | `#f1f0ec` |
| Viền | `--border` / `--border-strong` | `#2a3139` / `#3a434e` | `#dcdad4` / `#c3c0b8` |
| Chữ chính | `--text` | `#e3e6ea` | `#1f2429` |
| Chữ phụ | `--text-muted` | `#9aa4b0` | `#5c6773` |
| Chữ mờ (placeholder, icon trang trí) | `--text-faint` | `#6f7a86` | `#8a939d` |
| Nhấn (liên kết, mục đang chọn) | `--accent` | `#7fb0f7` | `#1f5fc0` |
| Nền nút chính | `--accent-solid` + `--on-accent` | `#2f6fdd` + trắng | `#1f5fc0` + trắng |
| Trạng thái | `--success / --warning / --danger` (+ `-subtle`) | `#5fc86f / #e0b03b / #f27b72` | `#176f32 / #8a5a00 / #c7322a` |

**Một màu nhấn duy nhất** (`--accent`). Màu trạng thái chỉ dùng cho trạng thái (badge, alert, dòng log), không dùng để trang trí.

Tương phản (WCAG, tính bằng script `contrast.py` khi thiết kế, 2026-12-09):

| Cặp | Dark | Light |
|---|---|---|
| `--text` trên `--surface` | 12.9 : 1 | 15.6 : 1 |
| `--text-muted` trên `--surface` | 6.4 : 1 | 5.8 : 1 |
| `--text-muted` trên `--surface-2` | 5.7 : 1 | 5.1 : 1 |
| `--accent` trên `--surface` | 7.3 : 1 | 6.1 : 1 |
| `--success / --warning / --danger` trên `--surface` | 7.7 / 8.0 / 6.0 | 5.4 / 5.9 / 5.4 |
| trắng trên `--accent-solid` | 4.7 : 1 | 6.1 : 1 |
| `--text-faint` trên `--surface` | 3.7 : 1 | 3.1 : 1 — **không dùng cho chữ mang thông tin** |

Bí danh cũ (`--primary`, `--card-bg`, `--bg-surface`, `--input-bg`, `--border-radius-*`, `--spacing-*`…) vẫn tồn tại
để trang chưa chuyển đổi đổi theme được; **không dùng trong mã mới**.

## 2. Chữ

- Tiêu đề trang: 20 px / 600. Tiêu đề panel: 15 px / 600. Nội dung, nhãn, nút: 13 px. Chú thích, cột phụ, badge: 12 px.
- Không in hoa toàn bộ, không `letter-spacing`, không đậm 700/800.
- Cột số: `font-variant-numeric: tabular-nums` (lớp `.u-num`, bảng đã bật sẵn); căn phải (`.is-num`).
- Chuỗi hiển thị đi qua `useI18n().t(...)` với khóa trong `frontend/src/i18n/{vi,en}.ts`. Khi VI thì toàn bộ tiếng Việt,
  kể cả trạng thái (`status.*`, `scenarioStatus.*`, `studyType.*`), không hiển thị enum thô.
- Trạng thái rỗng/lỗi: một câu rõ nghĩa ("Chưa có kịch bản nào trong nghiên cứu này."), không hình minh họa.

## 3. Bố cục trang

```
<div className="fts-page">
  <PageHeader title="…" description="một dòng" actions={<Button variant="primary">Tạo mới</Button>} />
  <Toolbar>…bộ lọc / tìm kiếm…</Toolbar>
  <Panel title="…">…bảng hoặc nội dung…</Panel>
</div>
```

- `fts-page`: rộng tối đa 1440 px, cột, khoảng cách 16 px.
- Hành động tạo mới nằm ở `PageHeader.actions` của trang tương ứng, không ở header chung.
- Danh sách + chi tiết: `<div className="ui-split">` (320 px / 1fr), bên trái `Panel` chứa `ui-list`, bên phải `Panel` chi tiết.
- Panel: viền 1 px, bo 6 px, không bóng. Không lồng panel trong panel; bên trong dùng `DefinitionList`, bảng hoặc form.

## 4. Thành phần (`frontend/src/components/ui/`)

Xem `frontend/src/components/ui/README.md`. Tóm tắt:

| Thành phần | Dùng khi |
|---|---|
| `PageHeader` | đầu mỗi trang: tiêu đề + mô tả một dòng + hành động |
| `Toolbar` | hàng bộ lọc, tìm kiếm, nút phụ |
| `Panel` | khối nội dung có tiêu đề; `flush` cho bảng/danh sách, `fill` khi cần chiếm hết chiều cao |
| `DataTable` | mọi danh sách dạng bảng; cột số `align="right"` |
| `StatusBadge` | trạng thái bản ghi; nhận `status` (enum) và tự dịch |
| `EmptyState`, `LoadingState`, `Alert` | rỗng / đang tải / lỗi & cảnh báo |
| `FormField` + `Input` / `Select` / `Textarea` / `Checkbox` | form; nhãn 13 px, control cao 32 px |
| `Button` | `primary` (một nút mỗi vùng), `default`, `ghost`, `danger`, `link`; `size="sm"` trong bảng |
| `Tabs` | chuyển vùng nội dung trong trang (ngang) hoặc mục bên trái (`vertical`) |
| `DefinitionList` | nhãn + giá trị trong màn hình chi tiết |
| `Stat` | một số liệu có ý nghĩa (20 px); số 0 hiển thị mờ, không phóng to |
| `Modal` | hộp thoại; không animation |

Icon: FontAwesome 6 `fa-solid`, 13–16 px, màu `--text-faint` khi trang trí, `--accent` khi là mục đang chọn.

## 5. Ví dụ

```tsx
import { PageHeader, Toolbar, Panel, DataTable, StatusBadge, Button, EmptyState, Select } from '../components/ui';

<div className="fts-page">
  <PageHeader
    title={t('studies.title')}
    description={t('studies.description')}
    actions={<Button variant="primary" icon="fa-plus" onClick={create}>{t('studies.create')}</Button>}
  />
  <Toolbar>
    <Select value={status} onChange={e => setStatus(e.target.value)} size="sm">…</Select>
  </Toolbar>
  <Panel flush>
    <DataTable
      rows={studies}
      rowKey={s => s.id}
      emptyText={t('studies.empty')}
      columns={[
        { key: 'name', header: t('studies.col.name'), render: s => s.name },
        { key: 'status', header: t('common.status'), render: s => <StatusBadge status={s.status} /> },
        { key: 'updatedAt', header: t('common.updatedAt'), render: s => formatDateTime(s.updatedAt), align: 'right' },
      ]}
    />
  </Panel>
</div>
```

## 6. Những điều không làm

- Không `style={{ … }}` cho màu, cỡ chữ, bo góc, khoảng cách — dùng lớp `.ui-*`/`.u-*` hoặc token. Chấp nhận inline
  cho giá trị động thuần (độ rộng thanh tiến trình, vị trí trên bản đồ).
- Không mã màu cứng (`#38bdf8`, `#1e293b`…) trong TSX.
- Không emoji; không chữ in hoa giãn cách; không gradient/glow/bóng; không `fontWeight` 700–800.
- Không lặp lại sidebar bằng "Quick Actions"; không ô trạng thái cứng ("OPERATIONAL") không lấy từ API.
- Không bịa số liệu mẫu: API rỗng → `EmptyState`.
