import React, { useState, useEffect } from 'react';
import { Trophy, ArrowUpCircle, Filter, Zap, Play } from 'lucide-react';
import { clsx } from 'clsx';

interface Genome {
  genome_id: string;
  expression: string;
  symbol: string;
  timeframe: string;
  fitness: number;
  status: string;
  generation: number;
}

interface Props {
  onSelectGenome: (id: string) => void;
  selectedGenomeId: string | null;
}

export function LeaderboardPanel({ onSelectGenome, selectedGenomeId }: Props) {
  const [genomes, setGenomes] = useState<Genome[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchLeaderboard = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/evolution/leaderboard');
      if (res.ok) {
        const data = await res.json();
        setGenomes(data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLeaderboard();
    const interval = setInterval(fetchLeaderboard, 10000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="h-full flex flex-col pt-2 bg-black/20">
      <div className="flex items-center justify-between px-4 pb-3 border-b border-white/5">
        <h2 className="text-xs font-orbitron text-zinc-400 tracking-wider flex items-center space-x-2">
          <Trophy className="w-3.5 h-3.5 text-yellow-500" />
          <span>TOP SURVIVORS</span>
        </h2>
        <div className="flex space-x-2">
          <button className="p-1 hover:bg-white/5 rounded text-zinc-500 transition-colors">
            <Filter className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-2 custom-scrollbar">
        {loading && genomes.length === 0 ? (
          <div className="flex items-center justify-center p-8 text-zinc-500 text-sm font-mono">
            Loading leaderboard...
          </div>
        ) : genomes.map((g, i) => (
          <div 
            key={g.genome_id}
            onClick={() => onSelectGenome(g.genome_id)}
            className={clsx(
              "group relative overflow-hidden flex items-center p-3 rounded bg-zinc-900/50 border transition-all cursor-pointer",
              selectedGenomeId === g.genome_id 
                ? "border-cyan-500/50 shadow-[0_0_15px_rgba(34,211,238,0.15)] bg-cyan-950/20" 
                : "border-white/5 hover:border-white/10 hover:bg-zinc-800/50"
            )}
          >
            <div className="absolute left-0 top-0 bottom-0 w-1 bg-gradient-to-b from-cyan-500 to-blue-500 opacity-50" />
            
            <div className="w-8 text-center text-xs font-bold text-zinc-500 font-mono">
              #{i + 1}
            </div>
            
            <div className="flex-1 min-w-0 pr-4">
              <div className="flex items-center space-x-2 mb-1">
                <span className="text-white font-mono text-sm truncate">{g.genome_id.split('_').slice(-2).join('_')}</span>
                <span className="px-1.5 py-0.5 rounded bg-white/5 text-[10px] text-zinc-400 font-mono uppercase border border-white/10">Gen {g.generation}</span>
                <span className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-[10px] text-emerald-400 font-mono font-bold border border-emerald-500/20">{g.symbol} {g.timeframe}</span>
              </div>
              <div className="text-xs text-zinc-500 font-mono truncate max-w-md">
                {g.expression}
              </div>
            </div>
            
            <div className="text-right pl-4 border-l border-white/5">
              <div className="text-xs text-zinc-500 uppercase tracking-widest font-orbitron mb-1">GT-SCORE</div>
              <div className="text-sm text-cyan-400 font-mono font-bold flex items-center space-x-1 justify-end">
                <Zap className="w-3 h-3 text-cyan-500" />
                <span>{g.fitness.toFixed(4)}</span>
              </div>
            </div>

            {selectedGenomeId === g.genome_id && (
              <div className="absolute right-0 top-0 bottom-0 w-12 flex items-center justify-center bg-gradient-to-l from-cyan-950/80 to-transparent">
                <Play className="w-4 h-4 text-cyan-400" />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
