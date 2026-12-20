'use client';

import React, { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp } from 'lucide-react';
import type { Citation } from '@/types';

export const CitationCard: React.FC<{ citation: Citation }> = ({ citation }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded border border-blue-200 bg-blue-50/40 p-2.5 text-xs text-slate-800 transition-colors hover:bg-blue-50/70">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-1.5 font-semibold text-blue-900 truncate">
          <BookOpen className="h-3.5 w-3.5 shrink-0 text-blue-700" />
          <span className="truncate">{citation.document_title || 'Source Document'}</span>
          {citation.page_number && (
            <span className="rounded bg-blue-200/70 px-1.5 py-0.2 text-[10px] text-blue-900 font-bold shrink-0">
              Page {citation.page_number}
            </span>
          )}
        </div>
        <button
          aria-label={`Show evidence for ${citation.document_title}`}
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
          className="text-slate-400 hover:text-slate-700 shrink-0"
        >
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
      </div>

      <p className="mt-1 text-slate-600 line-clamp-2 italic">&ldquo;{citation.citation_text}&rdquo;</p>

      {expanded && (
        <div className="mt-2 border-t border-blue-200/60 pt-2 text-slate-700">
          <p className="font-mono text-[11px] leading-relaxed whitespace-pre-wrap">
            {citation.citation_text}
          </p>
          {citation.source_url && (
            <a
              className="text-blue-700 underline"
              href={citation.source_url}
              target="_blank"
              rel="noopener noreferrer"
            >
              Open source
            </a>
          )}
          <div className="mt-2 flex items-center justify-between text-[10px] text-slate-500 font-medium">
            <span>Retrieval Relevance Score: {citation.relevance_score.toFixed(4)}</span>
            <span className="uppercase text-slate-600 font-medium">{citation.citation_type}</span>
          </div>
        </div>
      )}
    </div>
  );
};
