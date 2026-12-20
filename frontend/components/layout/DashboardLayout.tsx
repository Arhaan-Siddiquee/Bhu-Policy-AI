'use client';

import React from 'react';
import { Sidebar } from './Sidebar';
import { Header } from './Header';

export const DashboardLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="portal workspace flex flex-col lg:flex-row min-h-screen">
      <Sidebar />
      <div className="flex flex-1 min-w-0 flex-col">
        <Header />
        <main className="flex-1 min-w-0 overflow-x-auto p-4 md:p-6 xl:p-8">{children}</main>
      </div>
    </div>
  );
};
