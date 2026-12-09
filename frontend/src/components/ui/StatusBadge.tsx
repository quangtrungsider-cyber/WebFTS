import React from 'react';
import { useI18n } from '../../i18n';

export type BadgeTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger';

/** Ánh xạ trạng thái (mọi enum trong dự án, chữ thường) → tông màu. */
const TONE_BY_STATUS: Record<string, BadgeTone> = {
  draft: 'neutral',
  in_analysis: 'info',
  review: 'warning',
  completed: 'success',
  archived: 'neutral',
  validated: 'success',
  frozen: 'info',
  submitted: 'warning',
  active: 'success',
  staging: 'warning',
  passed: 'success',
  warning: 'warning',
  failed: 'danger',
  not_checked: 'neutral',
  ok: 'success',
  online: 'success',
  offline: 'danger',
  approved: 'success',
  pending: 'warning',
  error: 'danger',
  running: 'info',
  success: 'success',
  baseline: 'neutral',
  alternative: 'info',
};

export interface StatusBadgeProps {
  /** Giá trị enum từ API (ví dụ "in_analysis", "ACTIVE"). Nhãn dịch qua khóa `status.<giá trị chữ thường>`. */
  status?: string | null;
  /** Ghi đè nhãn hiển thị. */
  label?: React.ReactNode;
  /** Ghi đè tông màu. */
  tone?: BadgeTone;
  dot?: boolean;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, label, tone, dot, className }) => {
  const { t } = useI18n();
  const key = (status || '').toString().toLowerCase();
  const resolvedTone: BadgeTone = tone || TONE_BY_STATUS[key] || 'neutral';
  const text = label ?? (key ? t(`status.${key}`) : '—');
  const classes = ['ui-badge', resolvedTone !== 'neutral' ? `ui-badge--${resolvedTone}` : '', className || ''].filter(Boolean).join(' ');
  return (
    <span className={classes}>
      {dot && <span className="ui-badge__dot" aria-hidden="true" />}
      {text}
    </span>
  );
};

export default StatusBadge;
