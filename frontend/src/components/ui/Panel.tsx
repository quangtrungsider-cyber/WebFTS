import React from 'react';

export interface PanelProps {
  title?: React.ReactNode;
  subtitle?: React.ReactNode;
  /** Lớp FontAwesome không kèm tiền tố, ví dụ "fa-table". */
  icon?: string;
  actions?: React.ReactNode;
  footer?: React.ReactNode;
  /** Không padding trong body (bảng, danh sách). */
  flush?: boolean;
  /** Chiếm hết chiều cao còn lại của cột cha (flex). */
  fill?: boolean;
  /** Body tự cuộn khi vượt chiều cao. */
  scroll?: boolean;
  className?: string;
  bodyClassName?: string;
  children?: React.ReactNode;
}

export const Panel: React.FC<PanelProps> = ({
  title, subtitle, icon, actions, footer, flush, fill, scroll, className, bodyClassName, children,
}) => {
  const classes = ['ui-panel', flush ? 'ui-panel--flush' : '', fill ? 'ui-panel--fill' : '', scroll ? 'ui-panel--scroll' : '', className || '']
    .filter(Boolean).join(' ');
  return (
    <section className={classes}>
      {(title || actions) && (
        <div className="ui-panel__header">
          <div className="u-grow">
            {title && (
              <h2 className="ui-panel__title">
                {icon && <i className={`fa-solid ${icon}`} aria-hidden="true" />}
                {title}
              </h2>
            )}
            {subtitle && <div className="ui-panel__subtitle">{subtitle}</div>}
          </div>
          {actions && <div className="ui-panel__actions">{actions}</div>}
        </div>
      )}
      <div className={`ui-panel__body ${bodyClassName || ''}`.trim()}>{children}</div>
      {footer && <div className="ui-panel__footer">{footer}</div>}
    </section>
  );
};

export default Panel;
