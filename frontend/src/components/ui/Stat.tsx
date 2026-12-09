import React from 'react';

export interface StatProps {
  label: React.ReactNode;
  value: number | string | null | undefined;
  hint?: React.ReactNode;
  className?: string;
}

/** Một số liệu. Số 0 / rỗng hiển thị mờ, không phóng to. */
export const Stat: React.FC<StatProps> = ({ label, value, hint, className }) => {
  const zero = value === 0 || value === null || value === undefined || value === '' || value === '0';
  return (
    <div className={`ui-stat ${className || ''}`.trim()}>
      <div className="ui-stat__label">{label}</div>
      <div className={`ui-stat__value ${zero ? 'is-zero' : ''}`.trim()}>{zero && (value === null || value === undefined || value === '') ? '—' : value}</div>
      {hint && <div className="ui-stat__hint">{hint}</div>}
    </div>
  );
};

export const StatRow: React.FC<{ className?: string; children: React.ReactNode }> = ({ className, children }) => (
  <div className={`ui-stat-row ${className || ''}`.trim()}>{children}</div>
);

export default Stat;
