"use client";

import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Activity, Terminal, CheckCircle2, AlertTriangle, Cpu, ShieldAlert, FileText } from 'lucide-react';
import { ToolStepEvent } from '../lib/api';
import { NexusNodeGraph } from './NexusNodeGraph';

interface ActivityTimelineProps {
  events: ToolStepEvent[];
  isThinking: boolean;
}

export const ActivityTimeline: React.FC<ActivityTimelineProps> = ({ events, isThinking }) => {
  return (
    <div className="w-80 h-full bg-[#1A1F2B] border-l border-[#2A3142] flex flex-col p-4 select-none font-mono-tech">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-[#2A3142] mb-3">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-[#C77B3D]" />
          <h2 className="text-xs font-semibold text-[#E8E6E0] uppercase tracking-wider">Nexus Graph Trace</h2>
        </div>
        {isThinking && (
          <span className="text-[10px] text-[#C77B3D] bg-[#C77B3D]/10 px-2 py-0.5 rounded border border-[#C77B3D]/30 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-[#C77B3D] animate-ping" />
            Active
          </span>
        )}
      </div>

      {/* Signature Nexus Convergence Node Graph */}
      <div className="mb-4">
        <NexusNodeGraph events={events} isThinking={isThinking} />
      </div>

      {/* Execution Step Log */}
      <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">
        {events.length === 0 ? (
          <div className="h-40 flex flex-col items-center justify-center text-center p-4 border border-dashed border-[#2A3142] rounded-md">
            <Terminal className="w-6 h-6 text-[#8C96A8] mb-2 opacity-60" />
            <p className="text-[11px] text-[#8C96A8]">No active reasoning trace</p>
          </div>
        ) : (
          <AnimatePresence initial={false}>
            {events.map((ev, idx) => (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.15 }}
                className="p-2.5 rounded bg-[#12151C] border border-[#2A3142] text-[11px] space-y-1.5"
              >
                {/* Step Badge */}
                <div className="flex items-center justify-between">
                  <span className={`px-1.5 py-0.5 rounded text-[9px] uppercase font-bold flex items-center gap-1 ${
                    ev.step_type === 'plan' ? 'bg-[#5B8DBE]/20 text-[#5B8DBE] border border-[#5B8DBE]/30' :
                    ev.step_type === 'reason' ? 'bg-[#C77B3D]/20 text-[#C77B3D] border border-[#C77B3D]/30' :
                    ev.step_type === 'tool_call_start' ? 'bg-[#5B8DBE]/20 text-[#5B8DBE] border border-[#5B8DBE]/30' :
                    ev.step_type === 'tool_call_result' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' :
                    ev.step_type === 'error' ? 'bg-[#E54D42]/20 text-[#E54D42] border border-[#E54D42]/30' :
                    'bg-[#2A3142] text-[#E8E6E0]'
                  }`}>
                    {ev.step_type.replace('_', ' ')}
                  </span>
                  {ev.tool_name && (
                    <span className="text-[10px] text-[#C77B3D] font-bold">{ev.tool_name}</span>
                  )}
                </div>

                {/* Reasoning Description */}
                {ev.reasoning && (
                  <p className="text-[#E8E6E0] text-[11px] leading-relaxed font-sans">
                    {ev.reasoning}
                  </p>
                )}

                {/* Code Block for Arguments */}
                {ev.tool_args && Object.keys(ev.tool_args).length > 0 && (
                  <div className="bg-[#1A1F2B] p-1.5 rounded text-[10px] text-[#8C96A8] border border-[#2A3142] overflow-x-auto">
                    {JSON.stringify(ev.tool_args, null, 2)}
                  </div>
                )}

                {/* Citations */}
                {ev.citations && ev.citations.length > 0 && (
                  <div className="pt-1 border-t border-[#2A3142] flex flex-col gap-1">
                    <span className="text-[9px] text-[#8C96A8] uppercase">Grounding Citations:</span>
                    {ev.citations.map((c, i) => (
                      <span key={i} className="text-[10px] text-[#5B8DBE] truncate flex items-center gap-1">
                        <FileText className="w-3 h-3 shrink-0" />
                        <span className="truncate">{c}</span>
                      </span>
                    ))}
                  </div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
        )}
      </div>
    </div>
  );
};
