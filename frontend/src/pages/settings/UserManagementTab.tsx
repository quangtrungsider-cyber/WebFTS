import React, { useState, useEffect } from 'react';
import { useAuth } from '../../auth/AuthProvider';
import { useI18n } from '../../i18n';
import { Button, DataTable, StatusBadge, Alert, BadgeTone } from '../../components/ui';

interface User {
  id: string;
  username: string;
  displayName: string;
  email: string;
  role: string;
}

const ROLE_TONE: Record<string, BadgeTone> = {
  admin: 'danger',
  analyst: 'info',
  reviewer: 'neutral',
  viewer: 'neutral',
  demo: 'warning',
};

const ROLE_LABEL_KEY: Record<string, string> = {
  admin: 'header.roleAdmin',
  analyst: 'header.roleAnalyst',
  reviewer: 'header.roleReviewer',
  viewer: 'header.roleViewer',
  demo: 'header.roleDemo',
};

export const UserManagementTab: React.FC = () => {
  const { t } = useI18n();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const { hasPermission } = useAuth();

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      const res = await fetch('/api/users');
      if (res.ok) {
        const data = await res.json();
        setUsers(data);
      }
    } catch (e) {
      console.error('Failed to fetch users', e);
    } finally {
      setLoading(false);
    }
  };

  if (!hasPermission('users.read')) {
    return <Alert tone="danger">{t('settings.users.noPermission')}</Alert>;
  }

  return (
    <div className="u-stack">
      <div className="u-flex-between">
        <h3 className="u-md u-semibold">{t('settings.users.title')}</h3>
        {hasPermission('users.create') && (
          <Button variant="primary" icon="fa-plus">{t('settings.users.add')}</Button>
        )}
      </div>

      <DataTable
        rows={users}
        rowKey={u => u.id}
        loading={loading}
        emptyText={t('settings.users.empty')}
        columns={[
          { key: 'username', header: t('settings.users.col.username'), render: u => <span className="u-mono">{u.username}</span> },
          { key: 'displayName', header: t('settings.users.col.displayName'), render: u => u.displayName },
          { key: 'email', header: t('settings.users.col.email'), render: u => u.email },
          {
            key: 'role',
            header: t('settings.users.col.role'),
            render: u => (
              <StatusBadge
                status={u.role}
                tone={ROLE_TONE[u.role] || 'neutral'}
                label={ROLE_LABEL_KEY[u.role] ? t(ROLE_LABEL_KEY[u.role]) : u.role}
              />
            ),
          },
          {
            key: 'actions',
            header: t('common.actions'),
            align: 'right',
            render: u => (
              <span className="u-flex" onClick={e => e.stopPropagation()}>
                {hasPermission('users.update') && (
                  <Button size="sm">{t('common.edit')}</Button>
                )}
                {hasPermission('users.delete') && u.username !== 'admin' && (
                  <Button size="sm" variant="danger">{t('common.delete')}</Button>
                )}
              </span>
            ),
          },
        ]}
      />
    </div>
  );
};
