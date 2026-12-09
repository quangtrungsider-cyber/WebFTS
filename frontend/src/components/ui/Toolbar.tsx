import React from 'react';

export interface ToolbarProps {
  children: React.ReactNode;
  className?: string;
}

/** Hàng bộ lọc / tìm kiếm / nút phụ. Dùng <Toolbar.Spacer /> để đẩy phần còn lại sang phải. */
export const Toolbar: React.FC<ToolbarProps> & {
  Spacer: React.FC;
  Group: React.FC<{ children: React.ReactNode; label?: React.ReactNode }>;
} = ({ children, className }) => (
  <div className={`ui-toolbar ${className || ''}`.trim()}>{children}</div>
);

Toolbar.Spacer = () => <div className="ui-toolbar__spacer" />;
Toolbar.Group = ({ children, label }) => (
  <div className="ui-toolbar__group">
    {label && <span className="ui-toolbar__label">{label}</span>}
    {children}
  </div>
);

export default Toolbar;
