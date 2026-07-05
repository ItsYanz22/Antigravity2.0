"use client";

import React from 'react';
import { ShieldAlert, AlertTriangle, Check, X } from 'lucide-react';

interface ConfirmationModalProps {
  isOpen: boolean;
  confirmationId: string | null;
  toolName: string | null;
  toolArgs: Record<string, any> | null;
  onApprove: (id: string) => void;
  onReject: (id: string) => void;
}

export const ConfirmationModal: React.FC<ConfirmationModalProps> = ({
  isOpen,
  confirmationId,
  toolName,
  toolArgs,
  onApprove,
  onReject
}) => {
  if (!isOpen || !confirmationId) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="w-full max-w-sm glass-panel rounded-2xl border border-red-500/40 p-6 space-y-5 shadow-2xl animate-in fade-in zoom-in duration-200">
        {/* Warning Badge */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-red-500/20 border border-red-500/30 flex items-center justify-center text-red-400 shrink-0">
            <ShieldAlert className="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-1">
              Destructive Action Confirmation
            </h3>
            <p className="text-[11px] text-zinc-400">Gemma Nexus requests authorization</p>
          </div>
        </div>

        {/* Action Details */}
        <div className="p-3 rounded-xl bg-zinc-900 border border-zinc-800 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-zinc-400">Target Tool:</span>
            <span className="font-mono font-bold text-amber-400">{toolName}</span>
          </div>
          {toolArgs && (
            <div className="space-y-1">
              <span className="text-[10px] uppercase font-bold text-zinc-500">Parameters:</span>
              <pre className="p-2 rounded bg-black/60 font-mono text-[10px] text-zinc-300 overflow-x-auto border border-zinc-800">
                {JSON.stringify(toolArgs, null, 2)}
              </pre>
            </div>
          )}
        </div>

        <p className="text-xs text-zinc-300 leading-relaxed">
          This operation modifies or removes local system data. Would you like to grant permission to execute this tool?
        </p>

        {/* Action Buttons */}
        <div className="grid grid-cols-2 gap-3 pt-2">
          <button
            onClick={() => onReject(confirmationId)}
            className="py-2.5 px-4 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-300 font-medium text-xs flex items-center justify-center gap-1.5 transition-colors"
          >
            <X className="w-4 h-4" /> Deny Action
          </button>
          <button
            onClick={() => onApprove(confirmationId)}
            className="py-2.5 px-4 rounded-xl bg-red-600 hover:bg-red-500 text-white font-medium text-xs flex items-center justify-center gap-1.5 shadow-lg shadow-red-500/20 transition-all"
          >
            <Check className="w-4 h-4" /> Authorize Tool
          </button>
        </div>
      </div>
    </div>
  );
};
