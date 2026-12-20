'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { EmptyState } from '@/components/ui/EmptyState';
import { FileUploader } from '@/components/ui/FileUploader';
import { api } from '@/lib/api';
import type { DashboardSummary } from '@/types';
import { FileText, Database, UploadCloud, Layers, ArrowRight, MapPin, Bot } from 'lucide-react';

export default function OverviewDashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [showUploader, setShowUploader] = useState(false);

  const [coverage, setCoverage] = useState<{ name: string; value: number }[]>([]);
  const fetchSummary = async () => {
    try {
      const data = await api.dashboard.getSummary();
      setSummary(data);
      const map = await api.geo.getMapData('card');
      setCoverage(
        map.features
          .filter((f) =>
            [
              'Gujarat',
              'Punjab',
              'Karnataka',
              'Madhya Pradesh',
              'Uttar Pradesh',
              'Maharashtra',
            ].includes(f.properties.name || ''),
          )
          .map((f) => ({ name: String(f.properties.name), value: Number(f.properties.value) })),
      );
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSummary();
  }, []);

  if (loading) {
    return <LoadingSpinner message="Loading governance intelligence metrics..." />;
  }

  const kpis = [
    {
      title: 'Indexed Documents',
      value: summary?.total_documents ?? 0,
      desc: 'Government reports, policy acts & whitepapers',
      icon: FileText,
      color: 'text-blue-700 bg-blue-50',
    },
    {
      title: 'Structured Datasets',
      value: summary?.total_datasets ?? 0,
      desc: 'Land records, utilization tables & statistics',
      icon: Database,
      color: 'text-emerald-700 bg-emerald-50',
    },
    {
      title: 'Total Ingested Files',
      value: summary?.total_uploads ?? 0,
      desc: 'Public sources and private uploads',
      icon: UploadCloud,
      color: 'text-purple-700 bg-purple-50',
    },
    {
      title: 'Active Workspaces',
      value: summary?.active_workspaces ?? 0,
      desc: 'Thematic research partitions',
      icon: Layers,
      color: 'text-amber-700 bg-amber-50',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-5">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Overview Dashboard</h2>
          <p className="mt-1 text-xs text-slate-500">
            Real-time analytics and evidence-driven synthesis of land governance records.
          </p>
        </div>
        <div className="flex gap-2.5">
          <Button variant="outline" size="sm" onClick={() => setShowUploader(!showUploader)}>
            {showUploader ? 'Close Upload' : 'Upload File'}
          </Button>
          <Link href="/research">
            <Button size="sm" className="gap-1.5">
              <Bot className="h-4 w-4" />
              <span>Launch Research Assistant</span>
            </Button>
          </Link>
        </div>
      </div>

      {/* Conditional File Uploader */}
      {showUploader && (
        <div className="animate-in fade-in-50">
          <FileUploader
            onUploadSuccess={() => {
              fetchSummary();
              setShowUploader(false);
            }}
          />
        </div>
      )}

      {/* KPI Cards (derived from actual DB records) */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.title} className="hover:border-slate-300 transition-colors">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold text-slate-600 uppercase tracking-wider">
                  {kpi.title}
                </p>
                <div className={`p-2 rounded-md ${kpi.color}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-3 text-2xl font-bold text-slate-900">{kpi.value}</p>
              <p className="mt-1 text-xs text-slate-500">{kpi.desc}</p>
            </Card>
          );
        })}
      </div>

      {/* Quick Navigation Links */}
      <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
        <Link href="/research">
          <Card className="hover:border-blue-300 hover:shadow-md transition-all cursor-pointer h-full">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2 text-blue-700 font-semibold text-sm">
                <Bot className="h-4 w-4" />
                <span>AI Research Assistant</span>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-400" />
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Query uploaded PDF reports, compare multi-document evidence, and synthesize findings
              grounded in source pages.
            </p>
          </Card>
        </Link>

        <Link href="/data-imports">
          <Card className="hover:border-emerald-300 hover:shadow-md transition-all cursor-pointer h-full">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2 text-emerald-700 font-semibold text-sm">
                <Database className="h-4 w-4" />
                <span>Data Intelligence</span>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-400" />
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Analyze CSV/Excel datasets using verified calculations (rankings, averages and sums).
            </p>
          </Card>
        </Link>

        <Link href="/geoinsights">
          <Card className="hover:border-amber-300 hover:shadow-md transition-all cursor-pointer h-full">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2 text-amber-700 font-semibold text-sm">
                <MapPin className="h-4 w-4" />
                <span>GeoInsights GIS</span>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-400" />
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Visualize land governance indicators across selected state boundaries using interactive
              choropleth maps.
            </p>
          </Card>
        </Link>
      </div>

      <Card
        title="SVAMITVA coverage · 4 August 2026"
        subtitle="Share of notified villages where property cards were prepared. Selected states from PIB Annexure I."
      >
        <div className="space-y-3 text-xs">
          {coverage.map((r) => (
            <div key={r.name} className="grid grid-cols-[120px_1fr_60px] items-center gap-2">
              <span>{r.name}</span>
              <div className="h-2 bg-slate-100 rounded">
                <div className="h-2 rounded bg-blue-700" style={{ width: r.value + '%' }} />
              </div>
              <b>{r.value}%</b>
            </div>
          ))}
        </div>
        <Link className="block mt-4 text-xs text-blue-700" href="/geoinsights">
          Explore all 22 states on the map →
        </Link>
      </Card>
      {/* Recent Uploads Table */}
      <Card
        title="Recent File Ingestions"
        subtitle="Live status of uploaded research documents and statistical datasets"
        action={
          <Link href="/knowledge-hub">
            <Button variant="ghost" size="sm">
              View All Files
            </Button>
          </Link>
        }
      >
        {!summary?.recent_uploads || summary.recent_uploads.length === 0 ? (
          <EmptyState
            title="No Files Uploaded Yet"
            description="Upload official government reports (PDF), land records statistics (CSV/Excel), or GeoJSON boundaries to begin analysis."
            actionText="Upload First File"
            onAction={() => setShowUploader(true)}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
                <tr>
                  <th className="py-2.5 px-4">Filename</th>
                  <th className="py-2.5 px-4">Category</th>
                  <th className="py-2.5 px-4">Type</th>
                  <th className="py-2.5 px-4">Size</th>
                  <th className="py-2.5 px-4">Status</th>
                  <th className="py-2.5 px-4">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {summary.recent_uploads.map((file) => (
                  <tr key={file.id} className="hover:bg-slate-50/50">
                    <td className="py-3 px-4 font-medium text-slate-900 truncate max-w-xs">
                      {file.title || file.original_filename}
                    </td>
                    <td className="py-3 px-4 text-slate-600">{file.category || 'General'}</td>
                    <td className="py-3 px-4 uppercase font-semibold text-slate-500">
                      {file.file_type}
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {(file.file_size / 1024 / 1024).toFixed(2)} MB
                    </td>
                    <td className="py-3 px-4">
                      <Badge status={file.status}>{file.status}</Badge>
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {new Date(file.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
