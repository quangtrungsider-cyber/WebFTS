import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useI18n } from '../../i18n';
import { useTheme } from '../../theme/ThemeProvider';
import { useAuth } from '../../auth/AuthProvider';
import { Input } from '../ui';

const ROLE_KEYS: Record<string, string> = {
  admin: 'header.roleAdmin',
  analyst: 'header.roleAnalyst',
  reviewer: 'header.roleReviewer',
  viewer: 'header.roleViewer',
  demo: 'header.roleDemo',
};

const Header = () => {
  const { t, language, setLanguage } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const { user, logout } = useAuth();

  const handleSearch = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && searchQuery) {
      const q = searchQuery.toLowerCase();
      if (q.includes('scenario') || q.includes('kịch bản')) navigate('/scenarios');
      else if (q.includes('kpi')) navigate('/kpi-reports');
      else if (q.includes('study') || q.includes('nghiên cứu')) navigate('/studies');
      else if (q.includes('record') || q.includes('bản ghi') || q.includes('replay')) navigate('/replay');
      else navigate('/dashboard');
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const roleLabel = user?.role ? t(ROLE_KEYS[user.role] || 'header.roleViewer') : '';

  return (
    <header className="fts-header">
      <div className="fts-header__search">
        <i className="fa-solid fa-magnifying-glass" aria-hidden="true" />
        <Input
          type="search"
          placeholder={t('header.searchPlaceholder')}
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
          onKeyDown={handleSearch}
          aria-label={t('common.search')}
        />
      </div>

      <div className="fts-header__actions">
        <button
          type="button"
          className="ui-btn ui-btn--ghost ui-btn--sm"
          onClick={() => setLanguage(language === 'vi' ? 'en' : 'vi')}
          title={t('header.toggleLanguage')}
        >
          <i className="fa-solid fa-globe" aria-hidden="true" />
          {language === 'vi' ? 'VI' : 'EN'}
        </button>
        <button
          type="button"
          className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--icon"
          onClick={toggleTheme}
          title={t('header.toggleTheme')}
          aria-label={t('header.toggleTheme')}
        >
          <i className={theme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon'} aria-hidden="true" />
        </button>

        <div className="fts-header__divider" />

        <div className="fts-header__user">
          <div className="fts-header__avatar" aria-hidden="true">
            {user?.displayName?.[0]?.toUpperCase() || 'U'}
          </div>
          <div>
            <div className="fts-header__user-name">{user?.displayName || user?.username || ''}</div>
            <div className="fts-header__user-role">{roleLabel}</div>
          </div>
        </div>
        <button
          type="button"
          className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--icon"
          onClick={handleLogout}
          title={t('header.logout')}
          aria-label={t('header.logout')}
        >
          <i className="fa-solid fa-arrow-right-from-bracket" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
};

export default Header;
