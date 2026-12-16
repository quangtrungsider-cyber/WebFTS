import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n } from '../../i18n';
import { useTheme } from '../../theme/ThemeProvider';
import { Alert, Button } from '../../components/ui';

/* Tài khoản thử của auth_manager.py — chỉ hiện ngoài bản build production. */
const DEMO_ACCOUNTS = [
  { label: 'admin', username: 'admin', password: 'admin123' },
  { label: 'analyst', username: 'analyst', password: 'analyst123' },
  { label: 'demo', username: 'demo', password: 'demo123' },
];
const SHOW_DEMO = process.env.NODE_ENV !== 'production';
const SUPPORT_MAIL = 'mailto:vatmfts@gmail.com';

/** Cờ Việt Nam nhỏ cho nút ngôn ngữ (emoji cờ không hiện trên Windows). */
const VnFlag: React.FC = () => (
  <svg className="login-flag" viewBox="0 0 30 20" aria-hidden="true">
    <rect width="30" height="20" fill="#da251d" rx="2" />
    <path
      d="M15 4l1.76 5.41h5.69l-4.6 3.34 1.75 5.41L15 14.82l-4.6 3.34 1.75-5.41-4.6-3.34h5.69z"
      fill="#ffde00"
    />
  </svg>
);

/** Đồng hồ góc phải: HH:MM | DD/MM/YYYY, cập nhật mỗi giây. */
const HeaderClock: React.FC = () => {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(id);
  }, []);
  const hhmm = now.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
  const ddmmyyyy = now.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
  return (
    <span className="login-clock">
      <i className="fa-regular fa-clock" aria-hidden="true" /> {hhmm}
      <span className="login-clock__sep">|</span> {ddmmyyyy}
    </span>
  );
};

export const LoginPage: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login, isAuthenticated } = useAuth();
  const { t, language, setLanguage } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    if (isAuthenticated) {
      const from = (location.state as any)?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, location]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, rememberMe }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.message || t('auth.invalid'));
        setIsLoading(false);
        return;
      }
      login(data.token, data.user, rememberMe);
      const from = (location.state as any)?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
    } catch (err) {
      setError(t('auth.networkError'));
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-page auth-page--login">
      {/* Thanh tiêu đề trên cùng */}
      <header className="login-topbar">
        <div className="login-topbar__brand">
          <img src="/static/vatm_logo.png" alt="VATM" className="login-topbar__logo" />
          <span className="login-topbar__company">{t('auth.companyName')}</span>
          <span className="login-topbar__divider" />
          <span className="login-topbar__app">
            WebFTS <i className="login-topbar__dot">•</i>{' '}
            <span className="login-topbar__tag">{t('auth.platformTag')}</span>
          </span>
        </div>
        <div className="login-topbar__actions">
          <button
            type="button"
            className="login-lang"
            onClick={() => setLanguage(language === 'vi' ? 'en' : 'vi')}
            title={t('header.toggleLanguage')}
          >
            <VnFlag />
            <span className={language === 'vi' ? 'is-active' : ''}>VI</span>
            <span className="login-lang__sep">|</span>
            <span className={language === 'en' ? 'is-active' : ''}>EN</span>
          </button>
          <button
            type="button"
            className="login-iconbtn"
            onClick={toggleTheme}
            title={t('header.toggleTheme')}
            aria-label={t('header.toggleTheme')}
          >
            <i className={theme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon'} aria-hidden="true" />
          </button>
          <HeaderClock />
        </div>
      </header>

      {/* Thẻ đăng nhập */}
      <form className="login-card" onSubmit={handleSubmit}>
        <img src="/static/vatm_logo.png" alt="VATM" className="login-card__logo" />

        <div className="login-card__brand">
          <i className="fa-solid fa-plane-departure" aria-hidden="true" />
          <div>
            <div className="login-card__name">WebFTS</div>
            <div className="login-card__sub">{t('auth.platformName').toUpperCase()}</div>
          </div>
        </div>

        <hr className="login-card__rule" />

        <h1 className="login-card__title">{t('auth.loginTitle')}</h1>
        <p className="login-card__subtitle">{t('auth.loginSubtitle')}</p>

        {error && <Alert tone="danger">{error}</Alert>}

        <label className="login-label" htmlFor="login-username">{t('auth.username')}</label>
        <div className="login-input">
          <i className="fa-regular fa-user" aria-hidden="true" />
          <input
            id="login-username"
            value={username}
            onChange={e => setUsername(e.target.value)}
            required
            autoComplete="username"
            autoFocus
          />
        </div>

        <label className="login-label" htmlFor="login-password">{t('auth.password')}</label>
        <div className="login-input">
          <i className="fa-solid fa-lock" aria-hidden="true" />
          <input
            id="login-password"
            type={showPassword ? 'text' : 'password'}
            value={password}
            onChange={e => setPassword(e.target.value)}
            required
            autoComplete="current-password"
          />
          <button
            type="button"
            className="login-input__eye"
            onClick={() => setShowPassword(s => !s)}
            title={showPassword ? t('auth.hidePassword') : t('auth.showPassword')}
            aria-label={showPassword ? t('auth.hidePassword') : t('auth.showPassword')}
          >
            <i className={showPassword ? 'fa-regular fa-eye' : 'fa-regular fa-eye-slash'} aria-hidden="true" />
          </button>
        </div>

        <div className="login-row">
          <label className="login-remember">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={e => setRememberMe(e.target.checked)}
            />
            {t('auth.rememberMe')}
          </label>
          <a className="login-link" href={SUPPORT_MAIL + '?subject=WebFTS%20-%20Quen%20mat%20khau'}>
            {t('auth.forgotPassword')}
          </a>
        </div>

        <button type="submit" className="login-submit" disabled={isLoading}>
          {isLoading ? t('auth.signingIn') : t('auth.signIn')}{' '}
          <i className="fa-solid fa-arrow-right" aria-hidden="true" />
        </button>

        <div className="login-card__footer">
          <a className="login-link" href={SUPPORT_MAIL + '?subject=WebFTS%20-%20Ho%20tro%20ky%20thuat'}>
            {t('auth.supportDocs')}
          </a>
          <div className="login-card__version">{t('auth.versionLine')}</div>
        </div>

        {SHOW_DEMO && (
          <div className="auth-footer">
            <span>{t('auth.demoAccounts')}</span>
            {DEMO_ACCOUNTS.map(acc => (
              <Button
                key={acc.username}
                size="sm"
                onClick={() => { setUsername(acc.username); setPassword(acc.password); }}
              >
                {acc.label}
              </Button>
            ))}
          </div>
        )}
      </form>

      {/* Chân trang */}
      <footer className="login-bottombar">{t('auth.copyright')}</footer>
    </div>
  );
};
