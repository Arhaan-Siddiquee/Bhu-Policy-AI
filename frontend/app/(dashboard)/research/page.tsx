'use client';

import React, { useEffect, useState, useRef } from 'react';

import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';

import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { CitationCard } from '@/components/research/CitationCard';
import { ResultChart } from '@/components/charts/ResultChart';
import { api } from '@/lib/api';
import type { FileUpload, Workspace, AnalysisScope, ResearchResponse } from '@/types';
import { Bot, Send, CheckSquare, Square, Calculator, AlertCircle, Clock } from 'lucide-react';

interface ChatTurn {
  id: string;
  question: string;
  response?: ResearchResponse;
  loading?: boolean;
  error?: string;
}

export default function ResearchAssistantPage() {
  const [files, setFiles] = useState<FileUpload[]>([]);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedFileIds, setSelectedFileIds] = useState<string[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState<string>('');
  const [scope, setScope] = useState<AnalysisScope>('selected_files');

  const [restoring, setRestoring] = useState(false);
  const [inputQuery, setInputQuery] = useState('');
  const [chatHistory, setChatHistory] = useState<ChatTurn[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);

  const [history, setHistory] = useState<{ id: string; title: string }[]>([]);
  useEffect(() => {
    api.research.getConversations().then(setHistory).catch(console.error);
  }, [activeConversationId]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const [filesRes, wsRes] = await Promise.all([
          api.files.list({ page_size: 50 }),
          api.workspaces.list(),
        ]);
        setFiles(filesRes.items);
        setWorkspaces(wsRes);

        // Select first ready file by default
        const readyFiles = filesRes.items.filter((f) => f.status === 'ready');
        if (readyFiles.length > 0) {
          setSelectedFileIds([readyFiles[0].id]);
        }
      } catch (err) {
        console.error(err);
      }
    }
    loadData();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory]);

  const busy = restoring || chatHistory.some((turn) => turn.loading);

  function chooseScope(mode: AnalysisScope) {
    setScope(mode);
    if (mode !== 'dataset' && mode !== 'combined') return;
    const available = files.filter((file) => file.status === 'ready');
    const ids = available.filter((file) => selectedFileIds.includes(file.id)
      && (mode !== 'dataset' || !file.is_document));
    for (const document of mode === 'dataset' ? [false] : [true, false]) {
      const candidate = available.find((file) => file.is_document === document);
      if (candidate && !ids.some((file) => file.is_document === document)) ids.push(candidate);
    }
    setSelectedFileIds(ids.map((file) => file.id));
  }

  const toggleFile = (fileId: string) => {
    setSelectedFileIds((prev) =>
      prev.includes(fileId) ? prev.filter((id) => id !== fileId) : [...prev, fileId],
    );
  };

  const selectAllReady = () => {
    const ready = files.filter((f) => f.status === 'ready' && (scope !== 'dataset' || !f.is_document)).map((f) => f.id);
    setSelectedFileIds(ready);
  };

  const clearSelection = () => {
    setSelectedFileIds([]);
  };

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const query = inputQuery.trim();
    if (!query || busy) return;

    if (scope !== 'workspace' && selectedFileIds.length === 0) {
      alert('Please select at least one document or dataset from the left panel.');
      return;
    }

    const turnId = Math.random().toString();
    const newTurn: ChatTurn = {
      id: turnId,
      question: query,
      loading: true,
    };

    setChatHistory((prev) => [...prev, newTurn]);
    setInputQuery('');

    try {
      const res = await api.research.ask({
        question: query,
        file_ids: selectedFileIds,
        dataset_ids: [],
        workspace_id: selectedWorkspaceId || undefined,
        conversation_id: activeConversationId || undefined,
        analysis_scope: scope,
      });

      setActiveConversationId(res.conversation_id || null);
      setChatHistory((prev) =>
        prev.map((t) => (t.id === turnId ? { ...t, response: res, loading: false } : t)),
      );
    } catch (err) {
      setChatHistory((prev) =>
        prev.map((t) =>
          t.id === turnId
            ? {
                ...t,
                loading: false,
                error: err instanceof Error ? err.message : 'Failed to generate response.',
              }
            : t,
        ),
      );
    }
  };

  return (
    <div className="flex flex-col lg:flex-row lg:h-[calc(100vh-7.5rem)] gap-4">
      {/* Left Panel: Scope & File Selector */}
      <div className="w-full max-lg:max-h-80 lg:w-72 shrink-0 flex flex-col border border-slate-200 bg-white rounded-lg p-4 shadow-sm overflow-hidden">
        <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-2">
          Research Scope & Sources
        </h3>

        {/* Scope Selector Tabs */}
        <div className="space-y-1 mb-4">
          <label className="text-[11px] font-semibold text-slate-600">Analysis Mode</label>
          <div className="grid grid-cols-2 gap-1 rounded bg-slate-100 p-1 text-[11px]">
            <button
              disabled={busy || !files.length}
              onClick={() => chooseScope('selected_files')}
              className={`rounded py-1 px-1.5 font-medium transition-colors ${
                scope === 'selected_files'
                  ? 'bg-white text-blue-800 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Selected Files
            </button>
            <button
              disabled={busy || !files.length}
              onClick={() => chooseScope('combined')}
              className={`rounded py-1 px-1.5 font-medium transition-colors ${
                scope === 'combined'
                  ? 'bg-white text-blue-800 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Doc + Data
            </button>
            <button
              disabled={busy || !files.length}
              onClick={() => chooseScope('dataset')}
              className={`rounded py-1 px-1.5 font-medium transition-colors ${
                scope === 'dataset'
                  ? 'bg-white text-blue-800 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Data Analysis
            </button>
            <button
              disabled={busy || !files.length}
              onClick={() => chooseScope('workspace')}
              className={`rounded py-1 px-1.5 font-medium transition-colors ${
                scope === 'workspace'
                  ? 'bg-white text-blue-800 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              All Workspace
            </button>
          </div>
        </div>

        <select
          aria-label="Conversation history"
          className="mb-2 text-xs border rounded p-2"
          disabled={busy || !files.length}
          value={activeConversationId || ''}
          onChange={async (e) => {
            const id = e.target.value;
            setRestoring(true);
            try {
              const old = id ? await api.research.getConversation(id) : null;
              const turns = old?.turns || [];
              const last = turns[turns.length - 1];
              if (last) {
                const meta = last.response.metadata;
                // Older workspace turns lack a workspace ID. Preserve their
                // exact files instead of widening access to all sources.
                setScope(meta.analysis_type === 'workspace' && !('workspace_id' in meta)
                  ? 'selected_files' : meta.analysis_type);
                setSelectedWorkspaceId(meta.workspace_id || '');
                setSelectedFileIds(last.file_ids || []);
              }
              setChatHistory(turns);
              setActiveConversationId(id || null);
              setInputQuery('');
            } catch (error) {
              alert(error instanceof Error ? error.message : 'Could not load this conversation.');
            } finally {
              setRestoring(false);
            }
          }}
        >
          <option value="">New conversation</option>
          {history.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
        </select>
        {scope === 'workspace' && (
          <select
            aria-label="Workspace"
            className="mb-2 text-xs border p-2"
            value={selectedWorkspaceId}
            onChange={(e) => setSelectedWorkspaceId(e.target.value)}
          >
            <option value="">All sources including public files</option>
            {workspaces.map((w) => (
              <option value={w.id} key={w.id}>
                {w.name}
              </option>
            ))}
          </select>
        )}
        {scope !== 'workspace' && (
          <>
            {/* File Selection Controls */}
            <div className="flex items-center justify-between border-t border-slate-100 pt-3 pb-2 text-[11px]">
              <span className="font-semibold text-slate-700">
                Files ({selectedFileIds.length} of {files.length})
              </span>
              <div className="flex gap-2">
                <button onClick={selectAllReady} className="text-blue-700 hover:underline">
                  Select Ready
                </button>
                <span>•</span>
                <button onClick={clearSelection} className="text-slate-500 hover:underline">
                  Clear
                </button>
              </div>
            </div>

            {/* File Checkbox List */}
            <div className="flex-1 overflow-y-auto space-y-1.5 pr-1 text-xs">
              {files.length === 0 ? (
                <p className="p-4 text-center text-slate-400">No uploaded files available.</p>
              ) : (
                files.map((file) => {
                  const isSelected = selectedFileIds.includes(file.id);
                  const isReady = file.status === 'ready' && (scope !== 'dataset' || !file.is_document);

                  return (
                    <div
                      key={file.id}
                      onClick={() => isReady && toggleFile(file.id)}
                      className={`flex items-start gap-2.5 rounded border p-2 cursor-pointer transition-colors ${
                        !isReady
                          ? 'opacity-60 cursor-not-allowed bg-slate-50 border-slate-200'
                          : isSelected
                            ? 'border-blue-500 bg-blue-50/50'
                            : 'border-slate-200 hover:bg-slate-50'
                      }`}
                    >
                      <div className="mt-0.5 shrink-0 text-blue-700">
                        {isSelected ? (
                          <CheckSquare className="h-4 w-4" />
                        ) : (
                          <Square className="h-4 w-4 text-slate-400" />
                        )}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="font-medium text-slate-900 truncate">
                          {file.title || file.original_filename}
                        </p>
                        <div className="flex items-center gap-1.5 mt-0.5 text-[10px] text-slate-500">
                          <span className="uppercase font-semibold">{file.file_type}</span>
                          <span>•</span>
                          <span>{(file.file_size / 1024 / 1024).toFixed(1)} MB</span>
                          <span>•</span>
                          <Badge status={file.status} className="text-[9px] py-0 px-1">
                            {file.status}
                          </Badge>
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </>
        )}
      </div>

      {/* Main Chat & Synthesis Panel */}
      <div className="flex-1 min-w-0 max-lg:min-h-[560px] flex flex-col border border-slate-200 bg-white rounded-lg shadow-sm overflow-hidden">
        {/* Chat Header */}
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-3.5 bg-slate-50/70">
          <div className="flex items-center gap-2">
            <Bot className="h-5 w-5 text-blue-700" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">BhuPolicy Research Assistant</h3>
              <p className="text-[11px] text-slate-500">
                Grounded in selected sources · Each question is evaluated independently
              </p>
            </div>
          </div>
          <Badge variant="info">Scope: {scope.replace('_', ' ').toUpperCase()}</Badge>
        </div>

        {/* Message Stream */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {chatHistory.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center max-w-md mx-auto p-6">
              <div className="p-3 bg-blue-50 rounded-full text-blue-700 mb-3">
                <Bot className="h-8 w-8" />
              </div>
              <h4 className="text-base font-semibold text-slate-800">Ask Any Question On Your Files</h4>
              <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                Select documents or statistical spreadsheets on the left panel. The AI will retrieve
                factual passages, compute exact mathematical operations, and provide page-level
                citations.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-2 text-xs">
                <button
                  disabled={busy || !files.length}
                  onClick={() => {
                    const example = files.find((f) => f.shared && f.is_document);
                    if (example) {
                      setScope('selected_files');
                      setSelectedFileIds([example.id]);
                    }
                    setInputQuery('What is the main objective of SVAMITVA?');
                  }}
                  className="rounded border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-700 hover:bg-slate-100"
                >
                  &ldquo;What is the objective of SVAMITVA?&rdquo;
                </button>
                <button
                  disabled={busy || !files.length}
                  onClick={() => {
                    const example = files.find((f) => f.shared && f.file_type === 'csv');
                    if (example) {
                      setScope('dataset');
                      setSelectedFileIds([example.id]);
                    }
                    setInputQuery('Top 5 by Cards distributed');
                  }}
                  className="rounded border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-700 hover:bg-slate-100"
                >
                  &ldquo;Top 5 by Cards distributed (CSV)&rdquo;
                </button>
              </div>
            </div>
          ) : (
            chatHistory.map((turn) => (
              <div key={turn.id} className="space-y-4">
                {/* User Query Bubble */}
                <div className="flex justify-end">
                  <div className="max-w-2xl rounded-lg bg-blue-700 px-4 py-2.5 text-xs text-white shadow-xs font-medium leading-relaxed">
                    {turn.question}
                  </div>
                </div>

                {/* Assistant Answer Bubble */}
                <div className="flex items-start gap-3 max-w-4xl">
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-100 text-blue-700 font-bold text-xs mt-0.5">
                    BP
                  </div>

                  <div className="flex-1 rounded-lg border border-slate-200 bg-slate-50/40 p-5 shadow-xs">
                    {turn.loading ? (
                      <LoadingSpinner message="Searching verified passages and running analytical operations..." />
                    ) : turn.error ? (
                      <div className="flex items-center gap-2 text-xs text-rose-700">
                        <AlertCircle className="h-4 w-4 shrink-0" />
                        <span>{turn.error}</span>
                      </div>
                    ) : turn.response ? (
                      <div className="space-y-4 text-xs text-slate-800 leading-relaxed">
                        {/* Answer Text */}
                        <div className="whitespace-pre-wrap font-normal">
                          {turn.response.answer}
                          <div className="mt-2 text-[11px] font-medium text-blue-700">
                            {turn.response.metadata.generator_status}
                          </div>
                        </div>

                        {/* Calculated Tables */}
                        {turn.response.tables?.map((table, k) =>
                          table.data?.length ? (
                            <div
                              key={k}
                              className="mt-3 overflow-x-auto rounded border border-slate-200 bg-white"
                            >
                              <table className="w-full text-left text-xs">
                                <thead className="bg-slate-100 text-slate-700 font-semibold border-b">
                                  <tr>
                                    {Object.keys(table.data[0] || {}).map((col) => (
                                      <th key={col} className="p-2 border-r last:border-r-0">
                                        {col}
                                      </th>
                                    ))}
                                  </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100">
                                  {table.data.map((row, i: number) => (
                                    <tr key={i} className="hover:bg-slate-50">
                                      {Object.values(row).map((val, j: number) => (
                                        <td key={j} className="p-2 border-r last:border-r-0 font-medium">
                                          {String(val ?? '')}
                                        </td>
                                      ))}
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            </div>
                          ) : null,
                        )}

                        {/* Chart Result */}
                        {turn.response.charts?.map((chart, k) => (
                          <div key={k}>
                            <ResultChart
                              data={chart.data}
                              type={chart.type || 'bar'}
                              title={chart.title}
                            />
                          </div>
                        ))}

                        {/* Calculations Explanation */}
                        {turn.response.calculations && turn.response.calculations.length > 0 && (
                          <div className="rounded border border-emerald-200 bg-emerald-50/50 p-3 text-emerald-900">
                            <div className="flex items-center gap-1.5 font-semibold text-emerald-800 mb-1">
                              <Calculator className="h-4 w-4" />
                              <span>Verified Deterministic Calculation</span>
                            </div>
                            <p className="font-mono text-[11px]">
                              {turn.response.calculations.map((c) => c.method).join(' · ')}
                            </p>
                          </div>
                        )}

                        {/* Citations List */}
                        {turn.response.citations && turn.response.citations.length > 0 && (
                          <div className="mt-4 border-t border-slate-200 pt-3">
                            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-2">
                              Evidence ({turn.response.citations.length})
                            </p>
                            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                              {turn.response.citations.map((c, i) => (
                                <CitationCard
                                  key={c.id}
                                  citation={{
                                    ...c,
                                    document_title: '[' + (i + 1) + '] ' + c.document_title,
                                  }}
                                />
                              ))}
                            </div>
                          </div>
                        )}

                        {/* RAG Diagnostics Footer */}
                        <div className="flex items-center justify-between border-t border-slate-200/80 pt-2 text-[10px] text-slate-400">
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            Retrieval: {turn.response.metadata.retrieval_time_ms}ms • Generation:{' '}
                            {turn.response.metadata.generation_time_ms}ms
                          </span>
                          <span>Chunks Evaluated: {turn.response.metadata.total_chunks_retrieved}</span>
                        </div>
                      </div>
                    ) : null}
                  </div>
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar */}
        <form
          onSubmit={handleSend}
          className="border-t border-slate-200 p-4 bg-slate-50 flex items-center gap-3"
        >
          <input
            type="text"
            className="flex-1 rounded-md border border-slate-300 bg-white px-4 py-2.5 text-xs text-slate-900 placeholder-slate-400 focus:border-blue-600 focus:outline-none focus:ring-1 focus:ring-blue-600 shadow-xs"
            placeholder={
              selectedFileIds.length > 0
                ? `Ask question about the ${selectedFileIds.length} selected source file${selectedFileIds.length > 1 ? 's' : ''}...`
                : 'Select files on the left to begin asking questions...'
            }
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
          />
          <Button
            type="submit"
            disabled={!inputQuery.trim() || busy}
            className="gap-1.5 px-5"
          >
            <Send className="h-4 w-4" />
            <span>Ask</span>
          </Button>
        </form>
      </div>
    </div>
  );
}
