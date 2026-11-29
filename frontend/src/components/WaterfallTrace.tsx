import React from 'react';
import { TraceSpan } from '../types';
import { CheckCircle2, XCircle, Clock, Wrench, Sparkles, Terminal } from 'lucide-react';

interface WaterfallTraceProps {
  rootSpans: TraceSpan[];
  totalDurationMs: number;
}

export const WaterfallTrace: React.FC<WaterfallTraceProps> = ({ rootSpans, totalDurationMs }) => {
  const minTime = Math.min(...rootSpans.map(s => s.start_time_ms));
  const maxDuration = totalDurationMs > 0 ? totalDurationMs : 100;

  const renderSpan = (span: TraceSpan, depth = 0) => {
    const leftOffsetPercent = Math.max(0, Math.min(100, ((span.start_time_ms - minTime) / maxDuration) * 100));
    const widthPercent = Math.max(2, Math.min(100 - leftOffsetPercent, (span.duration_ms / maxDuration) * 100));

    const getSpanIcon = (type: string) => {
      switch (type.toUpperCase()) {
        case 'TOOL':
          return <Wrench className="w-3.5 h-3.5 text-amber-400" />;
        case 'LLM':
          return <Sparkles className="w-3.5 h-3.5 text-purple-400" />;
        default:
          return <Terminal className="w-3.5 h-3.5 text-blue-400" />;
      }
    };

    const getSpanColor = (type: string, status: string) => {
      if (status === 'ERROR') return 'bg-rose-500/80 border-rose-400 text-rose-100';
      switch (type.toUpperCase()) {
        case 'TOOL':
          return 'bg-amber-500/40 border-amber-500/60 text-amber-200';
        case 'LLM':
          return 'bg-purple-500/40 border-purple-500/60 text-purple-200';
        default:
          return 'bg-emerald-500/40 border-emerald-500/60 text-emerald-200';
      }
    };

    return (
      <div key={span.span_id} className="space-y-1">
        <div className="grid grid-cols-12 gap-2 py-1.5 px-3 rounded hover:bg-slate-800/40 items-center text-xs">
          {/* Label & Details */}
          <div
            className="col-span-5 flex items-center gap-2 truncate text-slate-300"
            style={{ paddingLeft: `${depth * 18}px` }}
          >
            {getSpanIcon(span.span_type)}
            <span className="font-mono font-medium truncate">{span.name}</span>
            <span className="text-[10px] uppercase font-semibold px-1 rounded bg-slate-800 text-slate-400">
              {span.span_type}
            </span>
          </div>

          {/* Timeline Bar */}
          <div className="col-span-5 relative h-5 bg-slate-950/80 rounded border border-slate-800 flex items-center px-1 overflow-hidden">
            <div
              className={`absolute h-3.5 rounded border text-[10px] font-mono flex items-center px-1 truncate ${getSpanColor(
                span.span_type,
                span.status_code
              )}`}
              style={{
                left: `${leftOffsetPercent}%`,
                width: `${widthPercent}%`,
                minWidth: '24px'
              }}
            >
              {span.duration_ms}ms
            </div>
          </div>

          {/* Status & Latency */}
          <div className="col-span-2 text-right flex items-center justify-end gap-1.5 font-mono text-slate-400">
            {span.status_code === 'OK' ? (
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            ) : (
              <XCircle className="w-3.5 h-3.5 text-rose-400" />
            )}
            <span>{span.duration_ms.toFixed(1)} ms</span>
          </div>
        </div>

        {/* Render child spans recursively */}
        {span.children && span.children.map(child => renderSpan(child, depth + 1))}
      </div>
    );
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
        <div className="col-span-5">Operation & Spans</div>
        <div className="col-span-5">Execution Timeline (0 - {totalDurationMs.toFixed(0)} ms)</div>
        <div className="col-span-2 text-right">Duration</div>
      </div>
      <div className="space-y-1">
        {rootSpans.map(span => renderSpan(span, 0))}
      </div>
    </div>
  );
};
