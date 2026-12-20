'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import clsx from 'clsx';
import {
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
  const pathname = usePathname().replace(/\/$/, '');
  const { user } = useAuth();

  return (
    <aside className="w-full lg:w-64 shrink-0 border-r border-slate-200 bg-white lg:min-h-screen flex flex-col">
      {/* Brand Header */}
      <div className="flex h-16 items-center gap-3 border-b border-slate-200 px-6 bg-slate-900 text-white">
        <div className="flex h-8 w-8 items-center justify-center rounded bg-blue-700 font-bold text-white shadow-sm">
          BP
        </div>
        <div>
          <h1 className="text-sm font-bold tracking-tight">BhuPolicy AI</h1>
          <p className="text-[10px] text-slate-400 font-medium">Land Governance Intelligence</p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="max-lg:flex max-lg:overflow-x-auto max-lg:whitespace-nowrap flex-1 lg:space-y-1 p-2 lg:p-4">
        <div className="hidden lg:block mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-600">
          Platform Modules
        </div>
        {navItems.map((item) => {
          if (item.adminOnly && user?.role !== 'admin') return null;
          const isActive = pathname === item.href;
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              className={clsx(
                'flex items-center gap-3 rounded-md px-3 py-2 text-xs font-medium transition-colors',
                isActive
                  ? 'bg-blue-50 text-blue-800 font-semibold border-l-4 border-blue-700'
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
      <div className="hidden lg:block border-t border-slate-200 p-4 bg-slate-50 text-[11px] text-slate-500">
        <p className="font-semibold text-slate-700">Major Project CSE</p>
        <p className="text-[10px] text-slate-400">MiniLM • pgvector • PostGIS</p>
      </div>
    </aside>
  );
};
