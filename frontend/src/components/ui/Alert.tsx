import React from 'react';

export type AlertTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger';

const ICONS: Record<AlertTone, string> = {
  neutral: 'fa-circle-info',
  info: 'fa-circle-info',
  success: 'fa-circle-check',
  warning: 'fa-triangle-exclamation',
  danger: 'fa-circle-exclamation',
};

export interface AlertProps {
  tone?: AlertTone;
  title?: React.ReactNode;
  children?: React.ReactNode;
  onClose?: () => void;
  className?: string;
}

export const Alert: React.FC<AlertProps> = ({ tone = 'neutral', title, children, onClose, className }) => (
  <div className={`ui-alert ${tone !== 'neutral' ? `ui-alert--${tone}` : ''} ${className || ''}`.trim()} role={tone === 'danger' ? 'alert' : 'status'}>
    <i className={`fa-solid ${ICONS[tone]}`} aria-hidden="true" />
    <div className="ui-alert__body">
      {title && <div className="ui-alert__title">{title}</div>}
      {children}
    </div>
    {onClose && (
      <button type="button" className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--icon" onClick={onClose} aria-label="close">
        <i className="fa-solid fa-xmark" aria-hidden="true" />
      </button>
    )}
  </div>
);

export default Alert;
