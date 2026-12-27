"use client";

import React, { useState, useEffect } from 'react';
import { FileText, Image as ImageIcon, X, ExternalLink, RefreshCw } from 'lucide-react';
import { API_BASE } from '../lib/api';

interface FilePreviewPanelProps {
  filePath: string | null;
  onClose: () => void;
}

export const FilePreviewPanel: React.FC<FilePreviewPanelProps> = ({ filePath, onClose }) => {
  const [content, setContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [fileType, setFileType] = useState<'text' | 'image' | 'pdf' | 'unknown'>('text');

  useEffect(() => {
    if (!filePath) return;
    const ext = filePath.split('.').pop()?.toLowerCase();
    if (['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp'].includes(ext || '')) {
      setFileType('image');
    } else if (ext === 'pdf') {
      setFileType('pdf');
      fetchPdfContent(filePath);
    } else {
      setFileType('text');
      fetchTextContent(filePath);
    }
  }, [filePath]);

  const fetchTextContent = async (path: string) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/search?q=${encodeURIComponent(path)}`);
      const data = await res.json();
      if (data.results && data.results.length > 0) {
        setContent(data.results[0].chunk_text);
      } else {
        setContent(`Previewing document:\nPath: ${path}\n\n[File loaded in workspace indexer context]`);
      }
    } catch (e) {
      setContent(`Document location: ${path}`);
    } finally {
      setLoading(false);
    }
  };

  const fetchPdfContent = async (path: string) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/pdf`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path })
      });
      const data = await res.json();
      if (data.data && data.data.text) {
        setContent(data.data.text);
      } else {
        setContent(`PDF Document: ${path}`);
      }
    } catch (e) {
      setContent(`PDF Path: ${path}`);
    } finally {
      setLoading(false);
    }
  };

  if (!filePath) return null;

  const fileName = filePath.split(/[\\/]/).pop();

  return (
    <div className="w-80 h-full glass-panel border-l border-border flex flex-col p-4 select-none">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-border mb-4">
        <div className="flex items-center gap-2 truncate">
          <FileText className="w-4 h-4 text-indigo-400 shrink-0" />
          <h2 className="text-sm font-semibold text-white tracking-wide truncate">{fileName}</h2>
        </div>
        <button
          onClick={onClose}
          className="p-1 rounded-lg text-zinc-400 hover:text-white hover:bg-zinc-800 transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Body Preview */}
      <div className="flex-1 overflow-y-auto font-mono text-xs text-zinc-300 space-y-3 pr-1">
        {loading ? (
          <div className="h-full flex items-center justify-center text-zinc-500">
            <RefreshCw className="w-5 h-5 animate-spin" />
          </div>
        ) : fileType === 'image' ? (
          <div className="space-y-2">
            <p className="text-[10px] text-zinc-500 font-sans">Image Preview:</p>
            <img
              src={`file://${filePath}`}
              alt={fileName}
              className="w-full rounded-xl border border-zinc-800 object-contain max-h-[300px]"
              onError={(e) => {
                (e.target as HTMLElement).style.display = 'none';
              }}
            />
            <p className="text-[10px] text-zinc-500 font-mono break-all">{filePath}</p>
          </div>
        ) : (
          <div className="p-3 rounded-xl bg-zinc-900/80 border border-zinc-800 leading-relaxed whitespace-pre-wrap">
            {content}
          </div>
        )}
      </div>
    </div>
  );
};
