import React from 'react';
import { useI18n } from '../../i18n';

export interface LoadingStateProps {
  text?: React.ReactNode;
  className?: string;
}

export const LoadingState: React.FC<LoadingStateProps> = ({ text, className }) => {
  const { t } = useI18n();
  return (
    <div className={`ui-loading ${className || ''}`.trim()} role="status">
      <span className="ui-spinner" aria-hidden="true" />
      <span>{text ?? t('common.loading')}</span>
    </div>
  );
};

export const Spinner: React.FC<{ className?: string }> = ({ className }) => (
  <span className={`ui-spinner ${className || ''}`.trim()} aria-hidden="true" />
);

export default LoadingState;
