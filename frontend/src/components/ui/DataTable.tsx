import React from 'react';

export interface DataTableColumn<T> {
  key: string;
  header: React.ReactNode;
  render: (row: T, index: number) => React.ReactNode;
  align?: 'left' | 'right';
  /** Cho phép xuống dòng trong ô. */
  wrap?: boolean;
  width?: string | number;
  className?: string;
}

export interface DataTableProps<T> {
  columns: DataTableColumn<T>[];
  rows: T[];
  rowKey: (row: T, index: number) => string | number;
  onRowClick?: (row: T) => void;
  selectedKey?: string | number | null;
  emptyText?: React.ReactNode;
  loading?: boolean;
  loadingText?: React.ReactNode;
  compact?: boolean;
  className?: string;
  /** Chiều cao tối đa của vùng cuộn (header dính). */
  maxHeight?: string | number;
}

export function DataTable<T>({
  columns, rows, rowKey, onRowClick, selectedKey, emptyText, loading, loadingText, compact, className, maxHeight,
}: DataTableProps<T>) {
  return (
    <div className="ui-table-wrap" style={maxHeight !== undefined ? { maxHeight } : undefined}>
      <table className={`ui-table ${compact ? 'ui-table--compact' : ''} ${className || ''}`.trim()}>
        <thead>
          <tr>
            {columns.map(col => (
              <th
                key={col.key}
                className={`${col.align === 'right' ? 'is-num' : ''} ${col.className || ''}`.trim() || undefined}
                style={col.width !== undefined ? { width: col.width } : undefined}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {loading ? (
            <tr>
              <td colSpan={columns.length} className="ui-table__empty">
                <span className="ui-loading" style={{ padding: 0 }}>
                  <span className="ui-spinner" aria-hidden="true" />
                  {loadingText ?? '…'}
                </span>
              </td>
            </tr>
          ) : rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="ui-table__empty">{emptyText ?? '—'}</td>
            </tr>
          ) : (
            rows.map((row, i) => {
              const key = rowKey(row, i);
              const classes = [
                onRowClick ? 'is-clickable' : '',
                selectedKey !== undefined && selectedKey !== null && selectedKey === key ? 'is-selected' : '',
              ].filter(Boolean).join(' ');
              return (
                <tr key={key} className={classes || undefined} onClick={onRowClick ? () => onRowClick(row) : undefined}>
                  {columns.map(col => (
                    <td
                      key={col.key}
                      className={`${col.align === 'right' ? 'is-num' : ''} ${col.wrap ? 'is-wrap' : ''} ${col.className || ''}`.trim() || undefined}
                    >
                      {col.render(row, i)}
                    </td>
                  ))}
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}

export default DataTable;
