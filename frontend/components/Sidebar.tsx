"use client";

import React, { useEffect, useState } from 'react';
import { Bot, MessageSquare, Cpu, Settings as SettingsIcon, Plus, AlertCircle, CheckCircle2, Trash2 } from 'lucide-react';
import { ChatSession, fetchHealth } from '../lib/api';

interface SidebarProps {
  chats: ChatSession[];
  activeChatId: string | null;
  onSelectChat: (id: string) => void;
  onDeleteChat?: (id: string) => void;
  onNewChat: () => void;
  onOpenSettings: () => void;
  provider: string;
  activeModel?: string;
  isOffline: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({
  chats,
  activeChatId,
  onSelectChat,
  onDeleteChat,
  onNewChat,
  onOpenSettings,
  provider,
  activeModel,
  isOffline
}) => {
  const [healthStatus, setHealthStatus] = useState<{ status: string; message: string } | null>(null);

  useEffect(() => {
    checkHealth();
  }, [provider, isOffline]);

  const checkHealth = async () => {
    const res = await fetchHealth();
    setHealthStatus(res);
  };

  return (
    <aside className="w-64 h-full bg-[#1A1F2B] border-r border-[#2A3142] p-4 flex flex-col justify-between select-none">
      <div>
        {/* Brand / Header */}
        <div className="flex items-center gap-3 mb-6">
          <div className="w-8 h-8 rounded bg-[#12151C] border border-[#2A3142] flex items-center justify-center">
            <Bot className="w-5 h-5 text-[#C77B3D]" />
          </div>
          <div>
            <h1 className="font-bold text-sm tracking-tight text-[#E8E6E0] font-sans">
              Gemma Nexus
            </h1>
            <p className="text-[10px] text-[#8C96A8]">Local Agent Environment</p>
          </div>
        </div>

        {/* New Chat Button */}
        <button
          suppressHydrationWarning
          onClick={onNewChat}
          className="w-full btn-nexus-primary flex items-center justify-center gap-2 py-2 px-3 text-xs font-semibold mb-5"
        >
          <Plus className="w-4 h-4" />
          <span>New Session</span>
        </button>

        {/* System Model Status Badge (Plain sentence-case in monospace) */}
        <div className="mb-5 p-3 rounded bg-[#12151C] border border-[#2A3142] space-y-1.5">
          <div className="flex items-center justify-between text-[11px]">
            <span className="text-[#8C96A8] flex items-center gap-1.5 font-sans">
              <Cpu className="w-3.5 h-3.5 text-[#C77B3D]" />
              <span>Provider Engine</span>
            </span>
            <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-[#2A3142] text-[#E8E6E0] font-mono-tech">
              {isOffline ? 'Offline' : provider === 'ollama' ? 'Ollama' : 'Cloud'}
            </span>
          </div>
          
          <p className="text-[11px] text-[#E8E6E0] truncate">
            {healthStatus?.status === 'ok' ? (
              <span className="text-emerald-400 flex items-center gap-1 text-[10px]" title={activeModel || healthStatus.message}>
                <CheckCircle2 className="w-3 h-3 shrink-0" />
                <span className="truncate">
                  {isOffline || provider === 'ollama'
                    ? `Ollama (${activeModel || 'gemma4:latest'})`
                    : `Google AI Studio (${activeModel || 'gemini-3.5-flash-lite'})`}
                </span>
              </span>
            ) : healthStatus?.status === 'missing_model' ? (
              <span className="text-amber-400 flex items-center gap-1 text-[10px]">
                <AlertCircle className="w-3 h-3 shrink-0" />
                <span className="truncate">gemma4 not pulled</span>
              </span>
            ) : healthStatus?.status === 'missing_key' ? (
              <span className="text-amber-400 flex items-center gap-1 text-[10px]">
                <AlertCircle className="w-3 h-3 shrink-0" />
                <span className="truncate">Google AI API key missing</span>
              </span>
            ) : healthStatus?.status === 'unreachable' ? (
              <span className="text-red-400 flex items-center gap-1 text-[10px]">
                <AlertCircle className="w-3 h-3 shrink-0" />
                <span className="truncate">Backend unreachable</span>
              </span>
            ) : (
              <span className="text-[#8C96A8] text-[10px]">Checking backend...</span>
            )}
          </p>
        </div>

        {/* Recent Chats List */}
        <div className="space-y-1">
          <h3 className="px-1 text-[10px] uppercase font-bold text-[#8C96A8] tracking-wider mb-2">Recent Sessions</h3>
          <div className="max-h-[300px] overflow-y-auto space-y-1 pr-1">
            {chats.length === 0 ? (
              <p className="text-[11px] text-[#8C96A8] px-1 py-1 font-sans">No recent sessions</p>
            ) : (
              chats.map((c) => (
                <div
                  key={c.id}
                  className={`group relative flex items-center justify-between px-2.5 py-1.5 rounded text-xs transition-colors font-sans ${
                    activeChatId === c.id
                      ? 'bg-[#2A3142] text-[#E8E6E0] font-semibold border-l-2 border-[#C77B3D]'
                      : 'text-[#8C96A8] hover:bg-[#12151C] hover:text-[#E8E6E0]'
                  }`}
                >
                  <button
                    suppressHydrationWarning
                    onClick={() => onSelectChat(c.id)}
                    className="flex-1 flex items-center gap-2 truncate text-left"
                  >
                    <MessageSquare className="w-3.5 h-3.5 shrink-0 text-[#8C96A8]" />
                    <span className="truncate">{c.title || 'Session'}</span>
                  </button>
                  {onDeleteChat && (
                    <button
                      suppressHydrationWarning
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteChat(c.id);
                      }}
                      title="Delete Session"
                      className="opacity-0 group-hover:opacity-100 transition-opacity p-1 text-[#8C96A8] hover:text-red-400 shrink-0"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Footer Settings Trigger */}
      <div className="border-t border-[#2A3142] pt-3">
        <button
          suppressHydrationWarning
          onClick={onOpenSettings}
          className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded text-xs text-[#8C96A8] hover:bg-[#12151C] hover:text-[#E8E6E0] transition-colors font-sans"
        >
          <SettingsIcon className="w-4 h-4 text-[#8C96A8]" />
          <span>Agent Configuration</span>
        </button>
      </div>
    </aside>
  );
};
