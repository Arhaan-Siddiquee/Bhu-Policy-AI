'use client';

import React, { useEffect, useState } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Modal } from '@/components/ui/Modal';
import { EmptyState } from '@/components/ui/EmptyState';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { FileUploader } from '@/components/ui/FileUploader';
import { api } from '@/lib/api';
import type { FileUpload, FileStatus, Workspace, FilePreviewResponse } from '@/types';
import { RotateCcw, Trash2, Eye, FileText, AlertTriangle } from 'lucide-react';

export default function KnowledgeHubPage() {
  const [files, setFiles] = useState<FileUpload[]>([]);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [selectedPreview, setSelectedPreview] = useState<FilePreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const fetchFiles = React.useCallback(async () => {
    try {
      const res = await api.files.list({
        search: search || undefined,
        status: (statusFilter as FileStatus) || undefined,
        category: categoryFilter || undefined,
      });
      setFiles(res.items);
    } catch {
      setActionError('Could not load files or workspaces.');
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, categoryFilter]);

  const fetchWorkspaces = async () => {
    try {
      const ws = await api.workspaces.list();
      setWorkspaces(ws);
    } catch {
      setActionError('Could not load files or workspaces.');
    }
  };

  useEffect(() => {
    fetchWorkspaces();
  }, []);
  useEffect(() => {
    const timer = setTimeout(fetchFiles, 200);
    return () => clearTimeout(timer);
  }, [fetchFiles]);

  const handleDelete = async (fileId: string) => {
    if (
      !confirm(
        'Are you sure you want to delete this file and its indexed passages and linked chat turns?',
      )
    ) {
      return;
    }
    try {
      await api.files.delete(fileId);
      setFiles((prev) => prev.filter((f) => f.id !== fileId));
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to delete file.');
    }
  };

  const handleOpenPreview = async (fileId: string) => {
    setPreviewLoading(true);
    setSelectedPreview(null);
    try {
      const p = await api.files.preview(fileId);
      setSelectedPreview(p);
    } catch {
      setActionError('Preview could not be generated yet.');
    } finally {
      setPreviewLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          Knowledge Hub / Document Intelligence
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Upload, manage, and inspect research papers, government reports, cadastral maps, and tabular
          land statistics.
        </p>
      </div>

      {/* Unified Universal File Uploader */}
      <FileUploader workspaces={workspaces} onUploadSuccess={() => fetchFiles()} />

      {/* Filter and Search Bar */}
      <Card>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Input
            placeholder="Search titles and document text…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />

          <Select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            options={[
              { label: 'All Ingestion States', value: '' },
              { label: 'Ready (Indexed)', value: 'ready' },
            ]}
          />

          <Select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            options={[
              { label: 'All Categories', value: '' },
              { label: 'Land Records & Cadastral', value: 'Land Records' },
              { label: 'Agricultural & Land Use', value: 'Agriculture' },
              { label: 'Policy Guidelines & Acts', value: 'Policy' },
              { label: 'Geospatial & Boundaries', value: 'Geospatial' },
              { label: 'Survey & Revenue Courts', value: 'Survey' },
            ]}
          />
        </div>
      </Card>

      {/* Action Error Banner */}
      {actionError && (
        <div className="flex items-center gap-2 rounded bg-rose-50 p-3 text-xs text-rose-700 border border-rose-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{actionError}</span>
          <button onClick={() => setActionError(null)} className="ml-auto text-rose-500 font-bold">
            ✕
          </button>
        </div>
      )}

      {/* Files List */}
      <Card
        title={`Uploaded Research Files (${files.length})`}
        subtitle="Traceable source files with page extraction and vector embedding status"
        action={
          <Button variant="ghost" size="sm" onClick={() => fetchFiles()}>
            <RotateCcw className="h-3.5 w-3.5 mr-1.5" />
            <span>Refresh</span>
          </Button>
        }
      >
        {loading ? (
          <LoadingSpinner message="Retrieving knowledge repository..." />
        ) : files.length === 0 ? (
          <EmptyState
            title="No Documents Found"
            description="No files match your current filters. Upload a new PDF report or CSV dataset above."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 uppercase tracking-wider font-semibold border-b border-slate-200">
                <tr>
                  <th className="py-2.5 px-4">Title / Filename</th>
                  <th className="py-2.5 px-4">Format</th>
                  <th className="py-2.5 px-4">Category</th>
                  <th className="py-2.5 px-4">Size</th>
                  <th className="py-2.5 px-4">Ingestion Status</th>
                  <th className="py-2.5 px-4">Date Uploaded</th>
                  <th className="py-2.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {files.map((f) => (
                  <tr key={f.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-3 px-4 font-medium text-slate-900 max-w-sm truncate">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4 shrink-0 text-slate-400" />
                        <div>
                          <p className="truncate font-semibold">{f.title || f.original_filename}</p>
                          <p className="text-[10px] text-slate-400 truncate">{f.original_filename}</p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3 px-4 uppercase font-bold text-slate-500">{f.file_type}</td>
                    <td className="py-3 px-4 text-slate-600">{f.category || 'General'}</td>
                    <td className="py-3 px-4 text-slate-500">
                      {(f.file_size / 1024 / 1024).toFixed(2)} MB
                    </td>
                    <td className="py-3 px-4">
                      <Badge status={f.status}>{f.status}</Badge>
                      {f.error_message && (
                        <p
                          className="mt-1 text-[10px] text-red-600 max-w-xs truncate"
                          title={f.error_message}
                        >
                          {f.error_message}
                        </p>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {new Date(f.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          onClick={() => handleOpenPreview(f.id)}
                          title="Preview Extracted Content"
                          className="rounded p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          className="text-xs text-blue-700"
                          onClick={() =>
                            api.files
                              .download(f.id, f.original_filename)
                              .catch(() => setActionError('Download failed'))
                          }
                        >
                          Download
                        </button>
                        {f.shared ? (
                          <span className="text-xs px-2">Public</span>
                        ) : (
                          <>
                            <button
                              onClick={() => handleDelete(f.id)}
                              title="Delete File"
                              className="rounded p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Preview Modal */}
      <Modal
        isOpen={!!selectedPreview || previewLoading}
        onClose={() => setSelectedPreview(null)}
        title={selectedPreview ? `Preview: ${selectedPreview.original_filename}` : 'Loading Preview...'}
      >
        {previewLoading ? (
          <LoadingSpinner message="Extracting preview content..." />
        ) : selectedPreview ? (
          <div className="space-y-4">
            <div className="flex items-center gap-2">
              <Badge status={selectedPreview.status}>{selectedPreview.status}</Badge>
              <span className="text-xs text-slate-500 uppercase font-semibold">
                Format: {selectedPreview.file_type}
              </span>
              {selectedPreview.page_count && (
                <span className="text-xs text-slate-500 font-semibold">
                  • {selectedPreview.page_count} Pages
                </span>
              )}
            </div>

            {selectedPreview.preview_text && (
              <div>
                <p className="text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                  Extracted Text Excerpts
                </p>
                <div className="rounded border border-slate-200 bg-slate-50 p-4 text-xs font-mono text-slate-800 whitespace-pre-wrap max-h-72 overflow-y-auto">
                  {selectedPreview.preview_text}
                </div>
              </div>
            )}

            {selectedPreview.preview_rows && selectedPreview.preview_rows.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                  Sample Data Rows ({selectedPreview.preview_rows.length})
                </p>
                <div className="rounded border border-slate-200 overflow-x-auto max-h-72">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-100 text-slate-700 font-semibold">
                      <tr>
                        {selectedPreview.columns?.map((c: string) => (
                          <th key={c} className="p-2 border-b border-slate-200">
                            {c}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {selectedPreview.preview_rows.map((row, i: number) => (
                        <tr key={i} className="hover:bg-slate-50">
                          {selectedPreview.columns?.map((c: string) => (
                            <td key={c} className="p-2 text-slate-700 whitespace-nowrap">
                              {String(row[c] ?? '')}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
