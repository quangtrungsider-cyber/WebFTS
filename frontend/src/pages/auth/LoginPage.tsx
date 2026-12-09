import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n } from '../../i18n';
import { useTheme } from '../../theme/ThemeProvider';
import { Alert, Button, Checkbox, FormField, Input } from '../../components/ui';

/* Tài khoản thử của auth_manager.py — chỉ hiện ngoài bản build production. */
const DEMO_ACCOUNTS = [
  { label: 'admin', username: 'admin', password: 'admin123' },
  { label: 'analyst', username: 'analyst', password: 'analyst123' },
  { label: 'demo', username: 'demo', password: 'demo123' },
];
const SHOW_DEMO = process.env.NODE_ENV !== 'production';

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
    <div className="auth-page">
      <div className="auth-top-actions">
        <button type="button" className="ui-btn ui-btn--ghost ui-btn--sm" onClick={() => setLanguage(language === 'vi' ? 'en' : 'vi')} title={t('header.toggleLanguage')}>
          <i className="fa-solid fa-globe" aria-hidden="true" />
          {language === 'vi' ? 'VI' : 'EN'}
        </button>
        <button type="button" className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--icon" onClick={toggleTheme} title={t('header.toggleTheme')} aria-label={t('header.toggleTheme')}>
          <i className={theme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon'} aria-hidden="true" />
        </button>
      </div>

      <form className="auth-card" onSubmit={handleSubmit}>
        <div className="auth-brand">
          <i className="fa-solid fa-plane-departure" aria-hidden="true" />
          <span>WebFTS</span>
          <small>{t('auth.platformName')}</small>
        </div>

        {error && <Alert tone="danger">{error}</Alert>}

        <FormField label={t('auth.username')} htmlFor="login-username">
          <Input
            id="login-username"
            value={username}
            onChange={e => setUsername(e.target.value)}
            required
            autoComplete="username"
            autoFocus
          />
        </FormField>

        <FormField label={t('auth.password')} htmlFor="login-password">
          <div className="u-flex">
            <Input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={e => setPassword(e.target.value)}
              required
              autoComplete="current-password"
            />
            <Button
              iconOnly
              icon={showPassword ? 'fa-eye-slash' : 'fa-eye'}
              variant="ghost"
              onClick={() => setShowPassword(s => !s)}
              title={showPassword ? t('auth.hidePassword') : t('auth.showPassword')}
              aria-label={showPassword ? t('auth.hidePassword') : t('auth.showPassword')}
            />
          </div>
        </FormField>

        <Checkbox label={t('auth.rememberMe')} checked={rememberMe} onChange={e => setRememberMe(e.target.checked)} />

        <Button type="submit" variant="primary" block loading={isLoading}>
          {isLoading ? t('auth.signingIn') : t('auth.signIn')}
        </Button>

        {SHOW_DEMO && (
          <div className="auth-footer">
            <span>{t('auth.demoAccounts')}</span>
            {DEMO_ACCOUNTS.map(acc => (
              <Button key={acc.username} size="sm" onClick={() => { setUsername(acc.username); setPassword(acc.password); }}>
                {acc.label}
              </Button>
            ))}
          </div>
        )}
      </form>
    </div>
  );
};
