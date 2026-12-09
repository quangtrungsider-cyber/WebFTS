# `components/ui` — bộ thành phần dùng chung

Thành phần React không có style inline; mọi hình thức nằm ở `src/styles/components.css` và token `src/index.css`.
Quy ước đầy đủ: `frontend/docs/UI_STYLE_GUIDE.md`.

```tsx
import { PageHeader, Toolbar, Panel, DataTable, StatusBadge, EmptyState, Button, FormField, Input, Select } from '../components/ui';
```

| Thành phần | Props chính | Ghi chú |
|---|---|---|
| `PageHeader` | `title`, `description`, `actions` | Đầu mỗi trang. Nút tạo mới đặt ở `actions`. |
| `Toolbar` | children; `Toolbar.Spacer`, `Toolbar.Group label` | Hàng bộ lọc / tìm kiếm. |
| `Panel` | `title`, `subtitle`, `icon`, `actions`, `footer`, `flush`, `fill`, `scroll` | `flush` khi body là bảng/danh sách. |
| `DataTable<T>` | `columns[{key, header, render, align, wrap, width}]`, `rows`, `rowKey`, `onRowClick`, `selectedKey`, `emptyText`, `loading`, `compact`, `maxHeight` | Header dính; cột số `align: 'right'`. |
| `StatusBadge` | `status` (enum API), `label`, `tone`, `dot` | Tự dịch qua `status.<enum chữ thường>`; tông theo bảng trong file. |
| `EmptyState` | `title`, `description`, `action`, `compact` | Chỉ chữ. |
| `LoadingState` / `Spinner` | `text` | Spinner 14 px, animation duy nhất được phép. |
| `Alert` | `tone`, `title`, `onClose` | Thông báo trong trang; đặt trong `.ui-toast` nếu nổi góc màn hình. |
| `FormField` | `label`, `required`, `hint`, `error`, `inline` | Bọc một `Input` / `Select` / `Textarea`. |
| `Input` / `Select` / `Textarea` / `Checkbox` | như phần tử gốc + `size="sm"`, `mono` | Cao 32 px (28 px khi `sm`). |
| `FormGrid` / `FormActions` | `columns` | Lưới 2–3 cột; con thêm lớp `is-span-2`. |
| `Tabs` | `items[{id, label, icon, to, count}]`, `value`, `onChange`, `vertical` | `to` → NavLink; không `to` → nút. |
| `DefinitionList` | `items[{label, value, span2, mono}]`, `columns`, `emptyText` | Màn hình chi tiết. |
| `Stat` / `StatRow` | `label`, `value`, `hint` | Số 0 hiển thị mờ. |
| `Modal` | `open`, `title`, `onClose`, `footer`, `wide` | Esc / bấm nền để đóng. |

Lớp tiện ích (`.u-*`) trong `components.css`: `u-flex`, `u-flex-between`, `u-stack`, `u-grid-2`, `u-muted`, `u-sm`,
`u-mono`, `u-num`, `u-truncate`, `u-scroll`, `u-mt-2`… — dùng thay cho `style={{ display: 'flex', gap: 8 }}`.

Thêm thành phần mới: viết TSX ở đây, lớp `.ui-<tên>` ở `components.css`, export trong `index.ts`, một dòng trong bảng trên.
