import React from 'react';

export interface DefinitionItem {
  label: React.ReactNode;
  value: React.ReactNode;
  /** Chiếm hai cột. */
  span2?: boolean;
  mono?: boolean;
}

export interface DefinitionListProps {
  items: DefinitionItem[];
  columns?: 1 | 2 | 3 | 4;
  /** Chữ hiển thị khi giá trị rỗng. */
  emptyText?: React.ReactNode;
  className?: string;
}

const isEmpty = (v: React.ReactNode) => v === null || v === undefined || v === '' || (Array.isArray(v) && v.length === 0);

/** Nhãn + giá trị trong màn hình chi tiết. */
export const DefinitionList: React.FC<DefinitionListProps> = ({ items, columns = 2, emptyText = '—', className }) => (
  <dl className={`ui-dl ${columns !== 2 ? `ui-dl--${columns}` : ''} ${className || ''}`.trim()}>
    {items.map((item, i) => (
      <div key={i} className={`ui-dl__item ${item.span2 ? 'is-span-2' : ''}`.trim()}>
        <dt className="ui-dl__label">{item.label}</dt>
        <dd className={`ui-dl__value ${isEmpty(item.value) ? 'is-empty' : ''} ${item.mono ? 'u-mono' : ''}`.trim()}>
          {isEmpty(item.value) ? emptyText : item.value}
        </dd>
      </div>
    ))}
  </dl>
);

export default DefinitionList;
