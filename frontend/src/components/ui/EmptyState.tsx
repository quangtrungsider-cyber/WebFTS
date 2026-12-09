import React from 'react';

export interface EmptyStateProps {
  /** Một câu rõ nghĩa, ví dụ "Chưa có kịch bản nào trong nghiên cứu này." */
  title: React.ReactNode;
  description?: React.ReactNode;
  action?: React.ReactNode;
  compact?: boolean;
  className?: string;
}

/** Trạng thái rỗng: chữ, không hình minh họa. */
export const EmptyState: React.FC<EmptyStateProps> = ({ title, description, action, compact, className }) => (
  <div className={`ui-empty ${compact ? 'ui-empty--compact' : ''} ${className || ''}`.trim()}>
    <div className="ui-empty__title">{title}</div>
    {description && <div className="ui-empty__desc">{description}</div>}
    {action && <div className="u-mt-2">{action}</div>}
  </div>
);

export default EmptyState;
