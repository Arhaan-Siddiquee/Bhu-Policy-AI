'use client';

import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { UploadCloud, File, CheckCircle2, AlertCircle, X } from 'lucide-react';
import { Button } from './Button';
import { Input } from './Input';
import { Select } from './Select';
import { api } from '@/lib/api';
import type { Workspace, FileUpload } from '@/types';

interface FileUploaderProps {
  workspaces?: Workspace[];
  onUploadSuccess?: (uploaded: FileUpload[]) => void;
}

export const FileUploader: React.FC<FileUploaderProps> = ({ workspaces = [], onUploadSuccess }) => {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('Land Records');
  const [sourceUrl, setSourceUrl] = useState('');
  const [workspaceId, setWorkspaceId] = useState<string>('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    setSelectedFiles((prev) => [...prev, ...acceptedFiles]);
    setError(null);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    onDropRejected: () => setError('Check the file format and 8 MB limit.'),
    maxSize: 8388608,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt', '.md'],
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'application/geo+json': ['.geojson'],
      'application/zip': ['.zip'],
      'application/json': ['.json'],
    },
  });

  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      setError('Please select at least one document or dataset to upload.');
      return;
    }

    setUploading(true);
    setError(null);
    setSuccessMsg(null);

    try {
      if (selectedFiles.length === 1) {
        const file = selectedFiles[0];
        const res = await api.files.upload({
          file,
          title: title.trim() || file.name,
          description: description.trim() || undefined,
          category,
          source_url: sourceUrl.trim() || undefined,
          workspace_id: workspaceId || undefined,
        });
        setSuccessMsg(`File "${file.name}" uploaded successfully. Indexing complete.`);
        setSelectedFiles([]);
        setTitle('');
        setDescription('');
        setSourceUrl('');
        if (onUploadSuccess) onUploadSuccess([res]);
      } else {
        const resList = await api.files.uploadMultiple({
          files: selectedFiles,
          category,
          workspace_id: workspaceId || undefined,
        });
        setSuccessMsg(`Successfully uploaded ${resList.length} files. Indexing complete.`);
        setSelectedFiles([]);
        if (onUploadSuccess) onUploadSuccess(resList);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed. Please check file format.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
      <h3 className="text-base font-semibold text-slate-900">Universal File Upload</h3>
      <p className="mt-1 text-xs text-slate-500">
        Upload government reports, policy PDFs, land statistics CSVs, multi-sheet Excel files, or GeoJSON
        boundaries.
      </p>

      {/* Drag & Drop Area */}
      <div
        {...getRootProps()}
        className={`mt-4 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition-colors ${
          isDragActive
            ? 'border-blue-600 bg-blue-50/50'
            : 'border-slate-300 bg-slate-50/60 hover:bg-slate-100/50'
        }`}
      >
        <input {...getInputProps()} />
        <UploadCloud className="h-10 w-10 text-slate-400" />
        <p className="mt-3 text-sm font-medium text-slate-700">
          Drag & drop files here, or <span className="text-blue-700 underline">browse</span>
        </p>
        <p className="mt-1 text-xs text-slate-400">
          Supports PDF, DOCX, TXT, CSV, XLSX, XLS, JSON, GeoJSON, Shapefile (ZIP) · 8 MB each · 5 files
          per batch · GIS imports use attributes only
        </p>
      </div>

      {/* Selected Files List */}
      {selectedFiles.length > 0 && (
        <div className="mt-4 space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-600">
            Selected Files ({selectedFiles.length})
          </p>
          <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
            {selectedFiles.map((file, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between rounded border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700"
              >
                <div className="flex items-center gap-2 truncate">
                  <File className="h-4 w-4 shrink-0 text-slate-400" />
                  <span className="truncate font-medium">{file.name}</span>
                  <span className="text-slate-400">({(file.size / 1024 / 1024).toFixed(2)} MB)</span>
                </div>
                <button
                  type="button"
                  onClick={() => removeFile(idx)}
                  className="rounded p-0.5 text-slate-400 hover:text-red-600"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Metadata Form */}
      {selectedFiles.length > 0 && (
        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
          {selectedFiles.length === 1 && (
            <Input
              label="Document Title"
              placeholder="e.g. DILRMP Annual Progress Report 2024"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          )}
          <Select
            label="Category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            options={[
              { label: 'Land Records & Cadastral', value: 'Land Records' },
              { label: 'Agricultural & Land Use', value: 'Agriculture' },
              { label: 'Policy Guidelines & Acts', value: 'Policy' },
              { label: 'Geospatial & Boundaries', value: 'Geospatial' },
              { label: 'Survey & Revenue Courts', value: 'Survey' },
            ]}
          />
          {workspaces.length > 0 && (
            <Select
              label="Research Workspace"
              value={workspaceId}
              onChange={(e) => setWorkspaceId(e.target.value)}
              options={[
                { label: 'Default workspace', value: '' },
                ...workspaces.map((w) => ({ label: w.name, value: w.id })),
              ]}
            />
          )}
          {selectedFiles.length === 1 && (
            <>
              {' '}
              <Input
                label="Official Source URL (Optional)"
                placeholder="e.g. https://dilrmp.gov.in/reports/..."
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
              />
              <div className="sm:col-span-2">
                <Input
                  label="Description / Provenance Notes"
                  placeholder="Optional background on this report or dataset"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
            </>
          )}{' '}
        </div>
      )}

      {/* Notifications */}
      {error && (
        <div className="mt-4 flex items-center gap-2 rounded-md bg-rose-50 p-3 text-xs text-rose-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {successMsg && (
        <div className="mt-4 flex items-center gap-2 rounded-md bg-emerald-50 p-3 text-xs text-emerald-700">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Submit Action */}
      {selectedFiles.length > 0 && (
        <div className="mt-5 flex justify-end">
          <Button onClick={handleUpload} loading={uploading}>
            {uploading
              ? 'Processing & Ingesting...'
              : `Upload & Process ${selectedFiles.length} File${selectedFiles.length > 1 ? 's' : ''}`}
          </Button>
        </div>
      )}
    </div>
  );
};
