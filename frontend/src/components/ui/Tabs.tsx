import React from 'react';
import { NavLink } from 'react-router-dom';

export interface TabItem {
  id: string;
  label: React.ReactNode;
  /** Lớp FontAwesome không kèm tiền tố. */
  icon?: string;
  /** Khi có `to`, tab là NavLink (chuyển trang) thay vì nút. */
  to?: string;
  end?: boolean;
  disabled?: boolean;
  count?: number;
}

export interface TabsProps {
  items: TabItem[];
  value?: string;
  onChange?: (id: string) => void;
  vertical?: boolean;
  className?: string;
}

export const Tabs: React.FC<TabsProps> = ({ items, value, onChange, vertical, className }) => (
  <div className={`ui-tabs ${vertical ? 'ui-tabs--vertical' : ''} ${className || ''}`.trim()} role="tablist">
    {items.map(item => {
      const content = (
        <>
          {item.icon && <i className={`fa-solid ${item.icon}`} aria-hidden="true" />}
          <span>{item.label}</span>
          {item.count !== undefined && <span className="ui-badge">{item.count}</span>}
        </>
      );
      if (item.to) {
        return (
          <NavLink
            key={item.id}
            to={item.to}
            end={item.end}
            className={({ isActive }) => `ui-tabs__item ${isActive ? 'is-active' : ''}`.trim()}
            role="tab"
          >
            {content}
          </NavLink>
        );
      }
      const active = value === item.id;
      return (
        <button
          key={item.id}
          type="button"
          role="tab"
          aria-selected={active}
          disabled={item.disabled}
          className={`ui-tabs__item ${active ? 'is-active' : ''}`.trim()}
          onClick={() => onChange?.(item.id)}
        >
          {content}
        </button>
      );
    })}
  </div>
);

export default Tabs;
