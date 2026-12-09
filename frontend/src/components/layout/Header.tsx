import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useI18n } from '../../i18n';
import { useTheme, FONT_SCALES, FontScale } from '../../theme/ThemeProvider';
import { useAuth } from '../../auth/AuthProvider';
import { Input, Select } from '../ui';

const ROLE_KEYS: Record<string, string> = {
  admin: 'header.roleAdmin',
  analyst: 'header.roleAnalyst',
  reviewer: 'header.roleReviewer',
  viewer: 'header.roleViewer',
  demo: 'header.roleDemo',
};

const Header = () => {
  const { t, language, setLanguage } = useI18n();
  const { theme, setTheme, toggleTheme, fontScale, setFontScale } = useTheme();
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [menuOpen, setMenuOpen] = useState(false);
  const accountRef = useRef<HTMLDivElement>(null);
  const { user, logout } = useAuth();

  // Đóng menu tài khoản khi bấm ra ngoài hoặc nhấn Esc.
  useEffect(() => {
    if (!menuOpen) return;
    const onPointer = (e: MouseEvent) => {
      if (accountRef.current && !accountRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('mousedown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [menuOpen]);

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

        <div className="fts-header__account" ref={accountRef}>
          <button
            type="button"
            className="fts-header__user"
            onClick={() => setMenuOpen(open => !open)}
            aria-haspopup="menu"
            aria-expanded={menuOpen}
            title={t('header.openMenu')}
          >
            <div className="fts-header__avatar" aria-hidden="true">
              {user?.displayName?.[0]?.toUpperCase() || 'U'}
            </div>
            <div>
              <div className="fts-header__user-name">{user?.displayName || user?.username || ''}</div>
              <div className="fts-header__user-role">{roleLabel}</div>
            </div>
            <i className="fa-solid fa-chevron-down fts-header__user-chevron" aria-hidden="true" />
          </button>

          {menuOpen && (
            <div className="fts-header__menu" role="menu" aria-label={t('header.account')}>
              <div className="fts-header__menu-head">
                <div className="fts-header__user-name">{user?.displayName || user?.username || ''}</div>
                <div className="fts-header__user-role">{user?.username ? `${user.username} · ${roleLabel}` : roleLabel}</div>
              </div>

              <div className="fts-header__menu-row">
                <label htmlFor="account-theme">{t('common.theme')}</label>
                <Select id="account-theme" size="sm" value={theme} onChange={e => setTheme(e.target.value as 'light' | 'dark')}>
                  <option value="light">{t('common.themeLight')}</option>
                  <option value="dark">{t('common.themeDark')}</option>
                </Select>
              </div>
              <div className="fts-header__menu-row">
                <label htmlFor="account-font">{t('header.fontSize')}</label>
                <Select id="account-font" size="sm" value={fontScale} onChange={e => setFontScale(e.target.value as FontScale)}>
                  {FONT_SCALES.map(sc => (
                    <option key={sc} value={sc}>{sc} %</option>
                  ))}
                </Select>
              </div>
              <div className="fts-header__menu-row">
                <label htmlFor="account-language">{t('common.language')}</label>
                <Select id="account-language" size="sm" value={language} onChange={e => setLanguage(e.target.value as 'vi' | 'en')}>
                  <option value="vi">{t('header.languageVi')}</option>
                  <option value="en">{t('header.languageEn')}</option>
                </Select>
              </div>

              <div className="fts-header__menu-foot">
                <button type="button" className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--block" onClick={handleLogout}>
                  <i className="fa-solid fa-arrow-right-from-bracket" aria-hidden="true" />
                  {t('header.logout')}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

export default Header;
