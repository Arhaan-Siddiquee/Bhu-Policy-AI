'use client';

import React from 'react';
import clsx from 'clsx';
import type { FileStatus } from '@/types';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'default' | 'success' | 'warning' | 'danger' | 'info';
  status?: FileStatus;
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  status,
  className,
}) => {
  let effectiveVariant = variant;

  if (status) {
    switch (status) {
      case 'ready':
        effectiveVariant = 'success';
        break;
      case 'failed':
        effectiveVariant = 'danger';
        break;
      case 'uploaded':
      case 'validating':
        effectiveVariant = 'default';
        break;
      case 'processing':
      case 'extracting':
      case 'indexing':
      case 'analysing':
        effectiveVariant = 'info';
        break;
      case 'awaiting_approval':
        effectiveVariant = 'warning';
        break;
    }
  }

  const styles = {
    default: 'bg-slate-100 text-slate-700 border-slate-200',
    success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    warning: 'bg-amber-50 text-amber-700 border-amber-200',
    danger: 'bg-rose-50 text-rose-700 border-rose-200',
    info: 'bg-blue-50 text-blue-700 border-blue-200',
  };

  return (
    <span
      className={clsx(
        'inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium uppercase tracking-wider',
        styles[effectiveVariant],
        className
      )}
    >
      {children}
    </span>
  );
};
