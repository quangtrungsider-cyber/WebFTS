import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { NAVIGATION_GROUPS, NavItem } from '../../app/navigation';
import { useI18n } from '../../i18n';

const isItemActive = (item: NavItem, pathname: string): boolean => {
  if (item.children) return item.children.some(c => isItemActive(c, pathname));
  return pathname === item.path || pathname.startsWith(item.path + '/');
};

const Sidebar = () => {
  const { t } = useI18n();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [expanded, setExpanded] = useState<Record<string, boolean>>(() => {
    const initial: Record<string, boolean> = {};
    NAVIGATION_GROUPS.forEach(group => group.items.forEach(item => {
      if (item.children && isItemActive(item, location.pathname)) initial[item.path] = true;
    }));
    return initial;
  });

  const toggleExpanded = (path: string) => {
    setExpanded(prev => ({ ...prev, [path]: !prev[path] }));
  };

  const renderLeaf = (item: NavItem, child: boolean) => (
    <NavLink
      key={item.path}
      to={item.path}
      end={item.path === '/scenarios'}
      title={collapsed ? t(item.i18nKey) : undefined}
      className={({ isActive }) => `fts-nav__item ${child ? 'fts-nav__item--child' : ''} ${isActive ? 'is-active' : ''}`.trim()}
    >
      <i className={item.icon} aria-hidden="true" />
      {!collapsed && <span className="fts-nav__label">{t(item.i18nKey)}</span>}
    </NavLink>
  );

  const renderItem = (item: NavItem) => {
    if (!item.children) return renderLeaf(item, false);

    const active = isItemActive(item, location.pathname);
    const isOpen = collapsed ? false : (expanded[item.path] ?? active);

    return (
      <div key={item.path}>
        <button
          type="button"
          onClick={() => toggleExpanded(item.path)}
          title={collapsed ? t(item.i18nKey) : undefined}
          className={`fts-nav__item ${active ? 'is-active' : ''}`.trim()}
          aria-expanded={isOpen}
        >
          <i className={item.icon} aria-hidden="true" />
          {!collapsed && (
            <>
              <span className="fts-nav__label">{t(item.i18nKey)}</span>
              <i className={`fts-nav__chevron fa-solid ${isOpen ? 'fa-chevron-up' : 'fa-chevron-down'}`} aria-hidden="true" />
            </>
          )}
        </button>
        {!collapsed && isOpen && (
          <div>{item.children.map(child => renderLeaf(child, true))}</div>
        )}
      </div>
    );
  };

  return (
    <aside className={`fts-sidebar ${collapsed ? 'collapsed' : ''}`.trim()}>
      <div className="fts-sidebar__brand">
        <i className="fa-solid fa-plane-departure" aria-hidden="true" />
        {!collapsed && (
          <span>
            WebFTS <span className="fts-sidebar__brand-sub">VATM</span>
          </span>
        )}
      </div>

      <nav className="fts-nav" aria-label="main">
        {NAVIGATION_GROUPS.map(group => (
          <div key={group.key} className="fts-nav__group">
            {!collapsed && <div className="fts-nav__group-label">{t(group.i18nKey)}</div>}
            {group.items.map(item => renderItem(item))}
          </div>
        ))}
      </nav>

      <div className="fts-sidebar__footer">
        <button
          type="button"
          onClick={() => setCollapsed(!collapsed)}
          className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--icon"
          title={collapsed ? t('header.expandSidebar') : t('header.collapseSidebar')}
          aria-label={collapsed ? t('header.expandSidebar') : t('header.collapseSidebar')}
        >
          <i className={collapsed ? 'fa-solid fa-angles-right' : 'fa-solid fa-angles-left'} aria-hidden="true" />
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
