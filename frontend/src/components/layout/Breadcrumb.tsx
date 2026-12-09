import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { NAVIGATION_GROUPS, NavItem } from '../../app/navigation';
import { useI18n } from '../../i18n';

interface Crumb {
  label: string;
  path?: string;
}

const matches = (item: NavItem, pathname: string) => pathname === item.path || pathname.startsWith(item.path + '/');

/** Trang chủ / nhóm / mục / mục con — dựng từ cây NAVIGATION_GROUPS. */
const Breadcrumb = () => {
  const location = useLocation();
  const { t } = useI18n();

  let crumbs: Crumb[] = [];
  for (const group of NAVIGATION_GROUPS) {
    for (const item of group.items) {
      const child = item.children?.find(c => matches(c, location.pathname) && c.path !== item.path);
      if (child) {
        crumbs = [{ label: t(item.i18nKey), path: item.path }, { label: t(child.i18nKey) }];
      } else if (matches(item, location.pathname)) {
        if (!crumbs.length) crumbs = [{ label: t(item.i18nKey) }];
      }
    }
  }

  if (!crumbs.length) return null;

  return (
    <nav className="fts-breadcrumb" aria-label="breadcrumb">
      <Link to="/dashboard" title={t('header.home')}>
        <i className="fa-solid fa-house" aria-hidden="true" />
      </Link>
      {crumbs.map((c, i) => (
        <React.Fragment key={i}>
          <span className="fts-breadcrumb__sep">/</span>
          {c.path && i < crumbs.length - 1 ? <Link to={c.path}>{c.label}</Link> : <span className="fts-breadcrumb__current">{c.label}</span>}
        </React.Fragment>
      ))}
    </nav>
  );
};

export default Breadcrumb;
