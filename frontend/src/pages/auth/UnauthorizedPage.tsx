import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n } from '../../i18n';
import { Button } from '../../components/ui';

export const UnauthorizedPage: React.FC = () => {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const { t } = useI18n();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <i className="fa-solid fa-lock" aria-hidden="true" />
          <span>{t('auth.unauthorizedTitle')}</span>
        </div>
        <p className="u-muted">{t('auth.unauthorizedDesc')}</p>
        <div className="u-flex">
          <Button variant="primary" onClick={() => navigate('/dashboard')}>{t('auth.backToDashboard')}</Button>
          <Button onClick={handleLogout}>{t('auth.logout')}</Button>
        </div>
      </div>
    </div>
  );
};
