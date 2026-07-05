"use client";

import React, { useEffect, useState } from 'react';
import { ToolStepEvent } from '../lib/api';

interface NexusNodeGraphProps {
  events: ToolStepEvent[];
  isThinking: boolean;
}

interface NodePoint {
  id: string;
  label: string;
  type: string;
  x: number;
  y: number;
  status: 'active' | 'completed' | 'error';
}

export const NexusNodeGraph: React.FC<NexusNodeGraphProps> = ({ events, isThinking }) => {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    setPrefersReducedMotion(mediaQuery.matches);
    const handler = (e: MediaQueryListEvent) => setPrefersReducedMotion(e.matches);
    mediaQuery.addEventListener('change', handler);
    return () => mediaQuery.removeEventListener('change', handler);
  }, []);

  // Calculate nodes position based on event history
  const nodes: NodePoint[] = [];
  const links: { from: NodePoint; to: NodePoint }[] = [];

  // Central Answer node (Convergence Target)
  const answerNode: NodePoint = {
    id: 'target-answer',
    label: 'Answer Nexus',
    type: 'target',
    x: 140,
    y: 190,
    status: events.some(e => e.step_type === 'final_response') ? 'completed' : isThinking ? 'active' : 'completed'
  };

  // Build sequential execution nodes
  events.forEach((ev, idx) => {
    const total = Math.max(events.length, 1);
    const angle = (idx / total) * Math.PI * 1.5 - Math.PI * 0.75;
    const radius = 90;
    const x = 140 + Math.cos(angle) * radius;
    const y = 100 + Math.sin(angle) * radius;

    const node: NodePoint = {
      id: `node-${idx}`,
      label: ev.tool_name || ev.step_type.replace('_', ' '),
      type: ev.step_type,
      x,
      y,
      status: ev.step_type === 'error' ? 'error' : idx === events.length - 1 && isThinking ? 'active' : 'completed'
    };
    nodes.push(node);
  });

  // Connect nodes sequentially towards target
  for (let i = 0; i < nodes.length; i++) {
    const nextNode = nodes[i + 1] || answerNode;
    links.push({ from: nodes[i], to: nextNode });
  }

  return (
    <div className="w-full bg-[#12151C] rounded-md border border-[#2A3142] p-3 flex flex-col items-center justify-center select-none relative overflow-hidden">
      <div className="w-full flex items-center justify-between mb-2 text-[10px] font-mono-tech text-[#8C96A8] uppercase tracking-wider">
        <span>Reasoning Convergence Graph</span>
        <span className="text-[#C77B3D]">{nodes.length} Nodes Connected</span>
      </div>

      <svg className="w-[280px] h-[220px]" viewBox="0 0 280 220">
        <defs>
          <linearGradient id="link-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#5B8DBE" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#C77B3D" stopOpacity="0.8" />
          </linearGradient>
        </defs>

        {/* Drawn Link Lines */}
        {links.map((link, i) => (
          <line
            key={i}
            x1={link.from.x}
            y1={link.from.y}
            x2={link.to.x}
            y2={link.to.y}
            stroke="url(#link-grad)"
            strokeWidth="1.5"
            strokeDasharray={prefersReducedMotion ? 'none' : '4,2'}
            className={prefersReducedMotion ? '' : 'animate-pulse'}
          />
        ))}

        {/* Central Answer Node */}
        <g transform={`translate(${answerNode.x}, ${answerNode.y})`}>
          <circle
            r="16"
            fill="#1A1F2B"
            stroke={answerNode.status === 'completed' ? '#C77B3D' : '#2A3142'}
            strokeWidth="2"
          />
          <circle
            r="6"
            fill={answerNode.status === 'active' ? '#C77B3D' : '#5B8DBE'}
            className={!prefersReducedMotion && isThinking ? 'animate-ping' : ''}
          />
          <text
            y="26"
            textAnchor="middle"
            fill="#E8E6E0"
            fontSize="9"
            className="font-mono-tech"
          >
            Convergence Target
          </text>
        </g>

        {/* Event Step Nodes */}
        {nodes.map((node) => (
          <g key={node.id} transform={`translate(${node.x}, ${node.y})`}>
            <circle
              r="10"
              fill="#1A1F2B"
              stroke={node.status === 'error' ? '#E54D42' : node.status === 'active' ? '#C77B3D' : '#5B8DBE'}
              strokeWidth="1.5"
            />
            <circle
              r="3.5"
              fill={node.status === 'error' ? '#E54D42' : node.status === 'active' ? '#C77B3D' : '#5B8DBE'}
            />
            <text
              y="18"
              textAnchor="middle"
              fill="#8C96A8"
              fontSize="8"
              className="font-mono-tech"
            >
              {node.label.length > 12 ? node.label.slice(0, 10) + '..' : node.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
};
