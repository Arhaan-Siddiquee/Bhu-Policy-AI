'use client';

import React from 'react';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { ShieldCheck, Server, Key, Database, Cpu } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';

export default function AdminPage() {
  const { user } = useAuth();

  const services = [
    { name: 'FastAPI REST Core', status: 'Healthy', port: '8000', tech: 'Python 3.12 / Uvicorn' },
    { name: 'PostgreSQL Relational Storage', status: 'Healthy', port: '5432', tech: 'PostgreSQL 16' },
    { name: 'PostGIS Spatial Engine', status: 'Enabled', port: '5432', tech: 'PostGIS 3.4' },
    { name: 'pgvector High-Dim Vectors', status: 'Enabled', port: '5432', tech: 'pgvector 0.3.6 (768-dim)' },
    { name: 'Ollama Local Runtime', status: 'Local (6GB VRAM)', port: '11434', tech: 'Qwen3 4B / nomic-embed-text' },
    { name: 'CrossEncoder Neural Reranker', status: 'CPU Mode', port: 'In-Process', tech: 'ms-marco-MiniLM-L-6-v2' },
  ];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="border-b border-slate-200 pb-5">
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">System Administration & Compliance</h2>
        <p className="mt-1 text-xs text-slate-500">
          Role-based access control, security posture, and local infrastructure telemetry.
        </p>
      </div>

      {/* Security Status Card */}
      <Card title="Security & Authentication Posture (CERT-In Aligned)">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 text-xs">
          <div className="rounded border border-slate-200 p-3 bg-slate-50">
            <span className="text-slate-500 font-semibold uppercase tracking-wider text-[10px]">Current User Role</span>
            <p className="text-sm font-bold text-slate-900 mt-1 uppercase">{user?.role || 'Researcher'}</p>
            <p className="text-[11px] text-slate-500 mt-1">Full access to workspaces and analytics</p>
          </div>

          <div className="rounded border border-slate-200 p-3 bg-slate-50">
            <span className="text-slate-500 font-semibold uppercase tracking-wider text-[10px]">Session Token Algorithm</span>
            <p className="text-sm font-bold text-slate-900 mt-1">HS256 JWT</p>
            <p className="text-[11px] text-slate-500 mt-1">24-hour expiration with cryptographic signature</p>
          </div>

          <div className="rounded border border-slate-200 p-3 bg-slate-50">
            <span className="text-slate-500 font-semibold uppercase tracking-wider text-[10px]">AI Privacy Guarantee</span>
            <p className="text-sm font-bold text-emerald-700 mt-1">100% Local Inference</p>
            <p className="text-[11px] text-slate-500 mt-1">No document tokens leave the local machine</p>
          </div>
        </div>
      </Card>

      {/* System Infrastructure Telemetry */}
      <Card title="Local Platform Infrastructure Components">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase font-semibold border-b">
              <tr>
                <th className="py-2.5 px-3">Service Name</th>
                <th className="py-2.5 px-3">Technology Stack</th>
                <th className="py-2.5 px-3">Port / Bind</th>
                <th className="py-2.5 px-3">Operational Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {services.map((s) => (
                <tr key={s.name} className="hover:bg-slate-50">
                  <td className="py-3 px-3 font-semibold text-slate-900">{s.name}</td>
                  <td className="py-3 px-3 text-slate-600">{s.tech}</td>
                  <td className="py-3 px-3 font-mono text-[11px] text-slate-500">{s.port}</td>
                  <td className="py-3 px-3">
                    <Badge variant="success">{s.status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
