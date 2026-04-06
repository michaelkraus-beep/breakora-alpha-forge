import React, { useState } from 'react';
import { cn } from '../../../lib/utils';
import { Activity, Play, Plus, Cpu, GitMerge } from 'lucide-react';
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

interface Props {
  activeRunId: string | null;
}

export function EvolutionConsole({ activeRunId }: Props) {
  const [history, setHistory] = React.useState<any[]>([]);
  const [status, setStatus] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  // Poll for status
  React.useEffect(() => {
    if (!activeRunId) return;

    const poll = async () => {
      try {
        const res = await fetch(`/api/evolution/status/${activeRunId}`);
        if (res.ok) {
          const data = await res.json();
          setStatus(data.status);
          if (data.status === 'failed') {
            setError(data.error || "Evolution failed to initialize. Check data coverage.");
          }
          if (data.history) {
            setHistory(data.history);
          }
        }
      } catch (e) {
        console.error("Polling error:", e);
      }
    };

    poll();
    const interval = setInterval(poll, 2000);
    return () => clearInterval(interval);
  }, [activeRunId]);

  return (
    <div className="h-full flex flex-col pt-2 bg-black/20">
      <div className="flex items-center justify-between px-4 pb-3 border-b border-white/5">
        <h2 className="text-xs font-orbitron text-zinc-400 tracking-wider flex items-center space-x-2">
          <Activity className="w-3.5 h-3.5 text-blue-500" />
          <span>EVOLUTION CONSOLE</span>
        </h2>
      </div>

      <div className="flex-1 overflow-y-auto p-4 custom-scrollbar space-y-6">
        
        {status === 'failed' && (
          <div className="bg-red-500/10 border border-red-500/30 p-4 rounded-lg flex items-start gap-4 animate-in fade-in slide-in-from-top-4">
            <div className="w-10 h-10 bg-red-500/20 flex items-center justify-center shrink-0" style={{ clipPath: 'polygon(12% 0%, 88% 0%, 100% 50%, 88% 100%, 12% 100%, 0% 50%)' }}>
              <span className="text-red-400 font-bold">!</span>
            </div>
            <div>
              <h4 className="text-red-400 font-orbitron text-[10px] tracking-widest uppercase mb-1">ENGINE FAILURE</h4>
              <p className="text-zinc-400 text-xs font-mono">{error}</p>
              <p className="text-[9px] text-zinc-500 mt-2 italic font-mono uppercase tracking-[0.1em]">PROCESS TERMINATED BY DEAP_GP_SUPERVISOR</p>
            </div>
          </div>
        )}

        {/* Timeline Chart */}
        <div className={cn("space-y-2", status === 'failed' && "opacity-30")}>
          <h3 className="text-xs font-orbitron text-zinc-500 tracking-widest uppercase">FITNESS PROGRESSION</h3>
          <div className="h-[240px] w-full p-4 rounded bg-zinc-900/40 border border-white/5">
            <ResponsiveContainer width="100%" height="100%">
              {/* ... chart remains same ... */}
              <AreaChart data={history}>
                <defs>
                  <linearGradient id="colorFitness" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="gen" stroke="#3f3f46" fontSize={10} tickLine={false} axisLine={false} />
                <YAxis stroke="#3f3f46" fontSize={10} tickLine={false} axisLine={false} domain={['auto', 'auto']} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#18181b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '4px', fontSize: '12px' }}
                  itemStyle={{ color: '#22d3ee' }}
                />
                <Area type="monotone" dataKey="fitness" stroke="#22d3ee" fillOpacity={1} fill="url(#colorFitness)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>
    </div>
  );
}
