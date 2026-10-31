'use client';

import React, { useEffect, useState } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { api } from '@/lib/api';
import type { DataSource } from '@/types';
import {
  Server,
  ExternalLink,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  Lock,
  UploadCloud,
} from 'lucide-react';

export default function DataSourcesPage() {
  const [sources, setSources] = useState<DataSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncingId, setSyncingId] = useState<string | null>(null);

  const fetchSources = async () => {
    try {
      const data = await api.sources.list();
      setSources(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSources();
  }, []);

  const handleSync = async (sourceId: string) => {
    setSyncingId(sourceId);
    try {
      await api.sources.sync(sourceId);
      alert('Source sync job initiated. Check Data Imports for updated observation records.');
      fetchSources();
    } catch (err: any) {
      alert(err?.detail || 'Sync failed.');
    } finally {
      setSyncingId(null);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'connected':
        return <Badge variant="success">Connected</Badge>;
      case 'available':
        return <Badge variant="info">Available for Download</Badge>;
      case 'upload_required':
        return <Badge variant="warning">Upload Required</Badge>;
      case 'requires_credentials':
        return <Badge variant="warning">Requires API Key</Badge>;
      case 'unavailable':
        return <Badge variant="danger">Unavailable</Badge>;
      default:
        return <Badge variant="default">Not Verified</Badge>;
    }
  };

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="border-b border-slate-200 pb-5">
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">Official Government Data Sources</h2>
        <p className="mt-1 text-xs text-slate-500">
          Documented public land records repositories, cadastral geoportals, and thematic boundary services.
        </p>
      </div>

      {loading ? (
        <LoadingSpinner message="Verifying official data endpoint connections..." />
      ) : (
        <div className="space-y-4">
          {sources.map((src) => (
            <Card key={src.id} className="hover:border-slate-300 transition-colors">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1.5 flex-1">
                  <div className="flex items-center gap-2.5">
                    <Server className="h-4 w-4 text-blue-700" />
                    <h3 className="text-sm font-bold text-slate-900">{src.name}</h3>
                    {getStatusBadge(src.status)}
                  </div>

                  <a
                    href={src.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-700 hover:underline"
                  >
                    <span>{src.official_url}</span>
                    <ExternalLink className="h-3 w-3" />
                  </a>

                  <p className="text-xs text-slate-600 mt-2">
                    <span className="font-semibold text-slate-700">Attribution: </span>
                    {src.attribution}
                  </p>

                  <p className="text-xs text-slate-500">
                    <span className="font-semibold text-slate-700">Integration Notes: </span>
                    {src.limitations}
                  </p>

                  <div className="mt-3 flex flex-wrap gap-4 text-[11px] text-slate-500">
                    <span>Integration: <strong className="uppercase text-slate-700">{src.integration_method}</strong></span>
                    <span>Last Reporting Period: <strong className="text-slate-700">{src.last_reporting_period || 'Annual 2023-24'}</strong></span>
                  </div>
                </div>

                <div className="flex shrink-0 gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    loading={syncingId === src.id}
                    onClick={() => handleSync(src.id)}
                  >
                    <RefreshCw className="h-3.5 w-3.5 mr-1.5" />
                    <span>Check Source</span>
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
