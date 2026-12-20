'use client';

import React, { useState } from 'react';
import { Brand } from './Brand';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import clsx from 'clsx';
import {
  Menu,
  X,
  LayoutDashboard,
  Bot,
  Database,
  MapPin,
  Sliders,
  Server,
  ShieldCheck,
  Settings,
  FolderOpen,
} from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';

const navItems = [
  { name: 'Overview Dashboard', href: '/overview', icon: LayoutDashboard },
  { name: 'AI Research Assistant', href: '/research', icon: Bot },
  { name: 'Knowledge Hub', href: '/knowledge-hub', icon: FolderOpen },
  { name: 'Data Imports', href: '/data-imports', icon: Database },
  { name: 'GeoInsights GIS', href: '/geoinsights', icon: MapPin },
  { name: 'Policy Simulator', href: '/policy-simulator', icon: Sliders },
  { name: 'Official Data Sources', href: '/data-sources', icon: Server },
  { name: 'Administration', href: '/admin', icon: ShieldCheck, adminOnly: true },
  { name: 'Account Settings', href: '/settings', icon: Settings },
];

export const Sidebar: React.FC = () => {
  const [open, setOpen] = useState(false);
  const pathname = usePathname().replace(/\/$/, '');
  const { user } = useAuth();

  return (
    <aside className="side-panel w-full lg:w-60 shrink-0 lg:min-h-screen flex flex-col"
      onKeyDown={e => { if (e.key === 'Escape') setOpen(false); }}>
      <div className="flex h-16 items-center justify-between px-5">
        <Brand href="/overview" />
        <button className="p-2 lg:hidden" aria-expanded={open} aria-controls="modules"
          aria-label={open ? 'Close navigation' : 'Open navigation'} onClick={() => setOpen(!open)}>
          {open ? <X /> : <Menu />}
        </button>
      </div>
      <nav id="modules" aria-label="Workspace" className={clsx('flex-1 space-y-1 p-3', !open && 'max-lg:hidden')}>
        <div className="mb-3 mt-4 px-3 text-[10px] font-semibold uppercase tracking-[.16em] text-slate-500">
          Workspace
        </div>
        {navItems.map((item) => {
          if (item.adminOnly && user?.role !== 'admin') return null;
          const isActive = pathname === item.href;
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive ? 'page' : undefined}
              onClick={() => setOpen(false)}
              className={clsx(
                'flex items-center gap-3 rounded-lg px-3 py-3 text-[13px] font-medium transition-colors',
                isActive
                  ? 'bg-blue-50 text-blue-800 font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900',
              )}
            >
              <Icon className={clsx('h-4 w-4', isActive ? 'text-blue-700' : 'text-slate-400')} />
              <span>{item.name}</span>
            </Link>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div className="hidden lg:block border-t border-slate-200 p-5 text-[11px] text-slate-500">
        <p className="font-semibold text-slate-700">Land governance research</p>
        <p className="text-[10px] text-slate-400">MiniLM • pgvector • PostGIS</p>
      </div>
    </aside>
  );
};
