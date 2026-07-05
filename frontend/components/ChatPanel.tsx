"use client";

import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { Send, Paperclip, Bot, User, Cpu, CheckCircle } from 'lucide-react';
import { Message } from '../lib/api';
import { ConnectionErrorCard } from './ConnectionErrorCard';

interface ChatPanelProps {
  messages: Message[];
  activeChatTitle: string;
  onSendMessage: (text: string) => void;
  onFileUpload: (file: File) => void;
  isStreaming: boolean;
  onPreviewFile?: (path: string) => void;
  connectionError?: {
    message: string;
    lastError?: string;
    debugPayload?: string;
  } | null;
  onRetryConnection?: () => void;
  onDismissConnectionError?: () => void;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({
  messages,
  activeChatTitle,
  onSendMessage,
  onFileUpload,
  isStreaming,
  onPreviewFile,
  connectionError,
  onRetryConnection,
  onDismissConnectionError
}) => {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, connectionError]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    onSendMessage(input);
    setInput('');
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      onFileUpload(e.target.files[0]);
    }
  };

  return (
    <div className="flex-1 h-full flex flex-col bg-[#1A1F2B] border-r border-[#2A3142] relative overflow-hidden nexus-ambient-bg font-sans">
      {/* Header */}
      <header className="px-5 py-3 border-b border-[#2A3142] flex items-center justify-between bg-[#12151C]/80 backdrop-blur-sm">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-[#C77B3D]" />
          <h2 className="font-semibold text-xs text-[#E8E6E0] font-mono-tech">{activeChatTitle || 'Session Workspace'}</h2>
        </div>
        <div className="flex items-center gap-2 font-mono-tech">
          <button
            suppressHydrationWarning
            onClick={() => setInput("Find my resume and summarize it.")}
            className="btn-nexus-secondary px-2.5 py-1 text-[11px]"
          >
            Demo 1: Resume PDF
          </button>
          <button
            suppressHydrationWarning
            onClick={() => setInput("Analyze this screenshot and tell me what's wrong.")}
            className="btn-nexus-secondary px-2.5 py-1 text-[11px]"
          >
            Demo 2: Vision Screenshot
          </button>
          <button
            suppressHydrationWarning
            onClick={() => setInput("Summarize all my meeting notes.")}
            className="btn-nexus-secondary px-2.5 py-1 text-[11px]"
          >
            Demo 3: Meeting Notes
          </button>
        </div>
      </header>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center space-y-3 max-w-md mx-auto">
            <div className="w-12 h-12 rounded bg-[#C77B3D]/10 border border-[#C77B3D]/30 flex items-center justify-center text-[#C77B3D]">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#E8E6E0] font-mono-tech mb-1">Gemma Nexus Computer Companion</h3>
              <p className="text-xs text-[#8C96A8] leading-relaxed">
                Autonomous on-device agent. Ask questions, inspect local workspace documents, process screenshots, or search files.
              </p>
            </div>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-3 max-w-3xl ${msg.role === 'user' ? 'ml-auto flex-row-reverse' : ''}`}
            >
              <div className={`w-7 h-7 rounded flex items-center justify-center shrink-0 text-xs font-bold font-mono-tech ${
                msg.role === 'user' ? 'bg-[#5B8DBE] text-white' : 'bg-[#C77B3D] text-white'
              }`}>
                {msg.role === 'user' ? <User className="w-3.5 h-3.5" /> : <Bot className="w-3.5 h-3.5" />}
              </div>

              <div className={`flex-1 rounded p-3.5 text-xs leading-relaxed border ${
                msg.role === 'user'
                  ? 'bg-[#12151C] border-[#5B8DBE]/40 text-[#E8E6E0]'
                  : 'bg-[#12151C] border-[#2A3142] text-[#E8E6E0]'
              }`}>
                <ReactMarkdown className="prose prose-invert prose-xs max-w-none">
                  {msg.content}
                </ReactMarkdown>

                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-2.5 pt-2.5 border-t border-[#2A3142] flex flex-wrap gap-1.5 font-mono-tech">
                    <span className="text-[10px] text-[#8C96A8] uppercase flex items-center gap-1">
                      <CheckCircle className="w-3 h-3 text-emerald-400" /> Grounded Sources:
                    </span>
                    {msg.citations.map((c, i) => (
                      <button
                        key={i}
                        onClick={() => onPreviewFile && onPreviewFile(c)}
                        className="px-1.5 py-0.5 rounded bg-[#1A1F2B] hover:bg-[#2A3142] text-[#5B8DBE] text-[10px] border border-[#2A3142] truncate max-w-xs transition-colors"
                      >
                        {c.split(/[\\/]/).pop()}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {/* Actionable Connection Error Card if active */}
        {connectionError && (
          <ConnectionErrorCard
            errorMessage={connectionError.message}
            lastError={connectionError.lastError}
            debugPayload={connectionError.debugPayload}
            onRetry={onRetryConnection || (() => {})}
            onDismiss={onDismissConnectionError || (() => {})}
          />
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Form */}
      <div className="p-3 border-t border-[#2A3142] bg-[#12151C]">
        <form onSubmit={handleSubmit} className="flex items-center gap-2 bg-[#1A1F2B] rounded border border-[#2A3142] focus-within:border-[#C77B3D] p-1.5 transition-colors">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            className="hidden"
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="p-1.5 rounded text-[#8C96A8] hover:text-[#E8E6E0] hover:bg-[#2A3142] transition-colors"
            title="Attach file or screenshot"
          >
            <Paperclip className="w-4 h-4" />
          </button>

          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask Gemma Nexus or type a computer command..."
            className="flex-1 bg-transparent border-none text-xs text-[#E8E6E0] focus:outline-none px-2 font-mono-tech"
            disabled={isStreaming}
          />

          <button
            type="submit"
            disabled={!input.trim() || isStreaming}
            className="btn-nexus-primary px-3 py-1.5 text-xs flex items-center gap-1 disabled:opacity-40"
          >
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
      </div>
    </div>
  );
};
