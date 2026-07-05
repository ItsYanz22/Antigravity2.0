"use client";

import React, { useState } from 'react';
import { AlertTriangle, RefreshCw, ChevronDown, ChevronRight, X } from 'lucide-react';

interface ConnectionErrorCardProps {
  errorMessage: string;
  lastError?: string;
  debugPayload?: string;
  onRetry: () => void;
  onDismiss: () => void;
}

export const ConnectionErrorCard: React.FC<ConnectionErrorCardProps> = ({
  errorMessage,
  lastError,
  debugPayload,
  onRetry,
  onDismiss
}) => {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <div className="w-full bg-[#1A1F2B] border border-[#E54D42]/40 rounded-md p-4 text-xs space-y-3 font-mono-tech select-none">
      {/* Header */}
      <div className="flex items-start gap-3">
        <div className="w-7 h-7 rounded bg-[#E54D42]/10 border border-[#E54D42]/30 flex items-center justify-center text-[#E54D42] shrink-0">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div className="flex-1">
          <h4 className="font-semibold text-[#E8E6E0] text-xs">Model Provider Connection Failure</h4>
          <p className="text-[#8C96A8] text-[11px] mt-1 leading-relaxed font-sans">
            {errorMessage}
          </p>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex items-center gap-2 pt-1">
        <button
          onClick={onRetry}
          className="btn-nexus-primary px-3 py-1.5 text-xs flex items-center gap-1.5"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Retry Connection</span>
        </button>
        <button
          onClick={onDismiss}
          className="btn-nexus-secondary px-3 py-1.5 text-xs flex items-center gap-1.5"
        >
          <X className="w-3.5 h-3.5" />
          <span>Cancel</span>
        </button>
        {(lastError || debugPayload) && (
          <button
            onClick={() => setShowDetails(!showDetails)}
            className="ml-auto text-[11px] text-[#5B8DBE] hover:underline flex items-center gap-1"
          >
            {showDetails ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
            <span>{showDetails ? 'Hide Debug Info' : 'Details'}</span>
          </button>
        )}
      </div>

      {/* Collapsible Details */}
      {showDetails && (
        <div className="pt-2 border-t border-[#2A3142] space-y-2">
          {lastError && (
            <div>
              <span className="text-[10px] text-[#8C96A8] uppercase font-bold">Error Output:</span>
              <pre className="p-2 rounded bg-[#12151C] text-[10px] text-[#E8E6E0] overflow-x-auto border border-[#2A3142] mt-1">
                {lastError}
              </pre>
            </div>
          )}
          {debugPayload && (
            <div>
              <span className="text-[10px] text-[#8C96A8] uppercase font-bold">Serialized Request Payload:</span>
              <pre className="p-2 rounded bg-[#12151C] text-[10px] text-[#8C96A8] overflow-x-auto border border-[#2A3142] mt-1 max-h-36">
                {debugPayload}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
