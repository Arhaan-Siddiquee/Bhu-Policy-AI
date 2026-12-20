'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

import { Input } from '@/components/ui/Input';
import { EmptyState } from '@/components/ui/EmptyState';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { ResultChart } from '@/components/charts/ResultChart';
import { api } from '@/lib/api';
import type { Dataset, DatasetProfile, AnalysisResult } from '@/types';
import { Database, Download } from 'lucide-react';

export default function DataImportsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>(null);
  const [profile, setProfile] = useState<DatasetProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [profileLoading, setProfileLoading] = useState(false);

  const [nlQuery, setNlQuery] = useState('');
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const requestId = useRef(0);
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    async function loadDatasets() {
      try {
        const list = await api.datasets.list();
        setDatasets(list);
        if (list.length > 0) {
          setSelectedDatasetId(list[0].id);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadDatasets();
  }, []);

  useEffect(() => {
    if (!selectedDatasetId) return;

    let cancelled = false;
    requestId.current++;
    setAnalyzing(false);
    setProfile(null);
    async function loadProfile() {
      setProfileLoading(true);
      setAnalysisResult(null);
      try {
        const prof = await api.datasets.getProfile(selectedDatasetId!);
        if (!cancelled) setProfile(prof);
      } catch (err) {
        console.error(err);
      } finally {
        if (!cancelled) setProfileLoading(false);
      }
    }
    loadProfile();
    return () => { cancelled = true; };
  }, [selectedDatasetId]);

  const handleRunAnalysis = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!selectedDatasetId || !nlQuery.trim()) return;

    const id = ++requestId.current;
    setAnalysisResult(null);
    setAnalyzing(true);
    try {
      const res = await api.datasets.analyse(selectedDatasetId, nlQuery.trim());
      if (id === requestId.current) setAnalysisResult(res);
    } catch (err) {
      if (id === requestId.current) alert(err instanceof Error ? err.message : 'Analysis could not be computed.');
    } finally {
      if (id === requestId.current) setAnalyzing(false);
    }
  };

  const handleExport = async () => {
    if (!selectedDatasetId) return;
    try {
      const blob = await api.datasets.exportCsv(selectedDatasetId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${profile?.dataset.name || 'dataset'}.csv`;
      a.click();
    } catch {
      alert('Export failed.');
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-5">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            Data Intelligence & Tabular Analysis
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Schema profiling, statistical metrics, and deterministic calculations on uploaded CSV and
            Excel datasets.
          </p>
        </div>
        {selectedDatasetId && (
          <Button variant="outline" size="sm" onClick={handleExport} className="gap-1.5">
            <Download className="h-4 w-4" />
            <span>Export Cleaned CSV</span>
          </Button>
        )}
      </div>

      {loading ? (
        <LoadingSpinner message="Loading dataset catalog..." />
      ) : datasets.length === 0 ? (
        <EmptyState
          title="No Structured Datasets Ingested"
          description="Upload a CSV or Excel spreadsheet in Knowledge Hub to inspect schemas and calculate metrics."
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          {/* Dataset Selector Sidebar */}
          <div className="space-y-2 lg:col-span-1">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-2">
              Imported Datasets ({datasets.length})
            </p>
            {datasets.map((d) => (
              <div
                key={d.id}
                onClick={() => setSelectedDatasetId(d.id)}
                className={`cursor-pointer rounded-lg border p-3 text-xs transition-colors ${
                  selectedDatasetId === d.id
                    ? 'border-blue-600 bg-blue-50/60 shadow-xs'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center gap-2">
                  <Database className="h-4 w-4 text-blue-700 shrink-0" />
                  <span className="font-semibold text-slate-900 truncate">{d.name}</span>
                </div>
                <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                  <span>
                    {d.row_count} Rows • {d.column_count} Cols
                  </span>
                  <span className="uppercase font-semibold">{d.file_type}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Main Dataset Profile & Analytics View */}
          <div className="space-y-6 lg:col-span-3">
            {profileLoading || !profile ? (
              <LoadingSpinner message="Computing schema statistics and profiling columns..." />
            ) : (
              <>
                {/* Natural Language Analytics Bar */}
                <Card title="Ask Dataset Questions (Deterministic Execution)">
                  <form onSubmit={handleRunAnalysis} className="flex gap-2">
                    <Input
                      placeholder="Try “Top 5 by Cards distributed” or “Average Cards prepared”"
                      value={nlQuery}
                      onChange={(e) => setNlQuery(e.target.value)}
                    />
                    <Button type="submit" loading={analyzing} className="shrink-0">
                      Calculate
                    </Button>
                  </form>

                  {/* Analysis Result */}
                  {analysisResult && (
                    <div className="mt-4 rounded-md border border-slate-200 bg-slate-50 p-4 space-y-3">
                      <p className="text-xs font-semibold text-slate-900 leading-relaxed">
                        {analysisResult.answer}
                      </p>

                      <div className="rounded bg-emerald-50 border border-emerald-200 p-2 text-[11px] text-emerald-800 font-mono">
                        Methodology: {analysisResult.calculation_method}
                      </div>

                      {/* Result Chart */}
                      {Boolean(analysisResult.chart_data && analysisResult.chart_data.length > 0) && (
                        <ResultChart
                          data={analysisResult.chart_data || []}
                          type={analysisResult.chart_type === 'line' ? 'line' : 'bar'}
                          title="Computed Indicators"
                        />
                      )}

                      {/* Result Table */}
                      {analysisResult.result_table && analysisResult.result_table.length > 0 && (
                        <div className="overflow-x-auto rounded border border-slate-200 bg-white">
                          <table className="w-full text-left text-xs">
                            <thead className="bg-slate-100 text-slate-700 font-semibold border-b">
                              <tr>
                                {Object.keys(analysisResult.result_table[0]).map((k) => (
                                  <th key={k} className="p-2 border-r last:border-r-0">
                                    {k}
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                              {analysisResult.result_table.map((row, i) => (
                                <tr key={i} className="hover:bg-slate-50">
                                  {Object.values(row).map((val, j) => (
                                    <td key={j} className="p-2 border-r last:border-r-0">
                                      {String(val ?? '')}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  )}
                </Card>

                {/* Schema & Column Profiling Table */}
                <Card
                  title={`Schema & Column Diagnostics (${profile.columns.length} Columns)`}
                  subtitle="Inferred data types, numeric ranges, and missing-value counts"
                >
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
                        <tr>
                          <th className="py-2.5 px-3">Column Name</th>
                          <th className="py-2.5 px-3">Inferred Type</th>
                          <th className="py-2.5 px-3">Numeric?</th>
                          <th className="py-2.5 px-3">Distinct</th>
                          <th className="py-2.5 px-3">Nulls</th>
                          <th className="py-2.5 px-3">Min</th>
                          <th className="py-2.5 px-3">Max</th>
                          <th className="py-2.5 px-3">Mean</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                        {profile.columns.map((c) => (
                          <tr key={c.name} className="hover:bg-slate-50">
                            <td className="py-2.5 px-3 font-semibold text-slate-900">{c.name}</td>
                            <td className="py-2.5 px-3 text-slate-600">{c.data_type}</td>
                            <td className="py-2.5 px-3">
                              {c.is_numeric ? (
                                <span className="text-emerald-700 font-bold">YES</span>
                              ) : (
                                <span className="text-slate-400">NO</span>
                              )}
                            </td>
                            <td className="py-2.5 px-3 text-slate-700">{c.distinct_count}</td>
                            <td className="py-2.5 px-3 text-slate-700">{c.null_count}</td>
                            <td className="py-2.5 px-3 text-slate-700">{c.min_value ?? '—'}</td>
                            <td className="py-2.5 px-3 text-slate-700">{c.max_value ?? '—'}</td>
                            <td className="py-2.5 px-3 text-slate-700">{c.mean_value ?? '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>

                {/* Sample Data Rows */}
                <Card
                  title={`Sample Data Preview (${profile.sample_rows.length} Rows)`}
                  subtitle="Verified row records directly from the database"
                >
                  <div className="overflow-x-auto max-h-80">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-100 text-slate-700 font-semibold border-b">
                        <tr>
                          {profile.columns.map((c) => (
                            <th key={c.name} className="p-2 border-r last:border-r-0 whitespace-nowrap">
                              {c.name}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                        {profile.sample_rows.map((row, i) => (
                          <tr key={i} className="hover:bg-slate-50">
                            {profile.columns.map((c) => (
                              <td
                                key={c.name}
                                className="p-2 border-r last:border-r-0 text-slate-700 whitespace-nowrap"
                              >
                                {String(row[c.name] ?? '')}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
