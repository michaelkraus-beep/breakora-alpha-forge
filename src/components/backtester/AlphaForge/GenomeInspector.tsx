import React from 'react';
import { Network, FileJson, Copy, CheckCircle2 } from 'lucide-react';
import { clsx } from 'clsx';

interface Props {
  genomeId: string | null;
}

interface Genome {
  genome_id: string;
  expression: string;
  symbol: string;
  timeframe: string;
  fitness: number;
  sharpe: number;
  total_return: string;
  max_drawdown: string;
  win_rate: string;
  dsr_passed: boolean;
  status: string;
  generation: number;
}

export function GenomeInspector({ genomeId }: Props) {
  const [copied, setCopied] = React.useState(false);
  const [genome, setGenome] = React.useState<Genome | null>(null);
  const [loading, setLoading] = React.useState(false);

  React.useEffect(() => {
    if (!genomeId) {
      setGenome(null);
      return;
    }

    const fetchGenome = async () => {
      setLoading(true);
      try {
        const res = await fetch(`http://localhost:8000/api/evolution/genome/${genomeId}`);
        if (res.ok) {
          const data = await res.json();
          setGenome(data);
        }
      } catch (e) {
        console.error("Fetch error:", e);
      } finally {
        setLoading(false);
      }
    };

    fetchGenome();
  }, [genomeId]);

  const handleCopy = () => {
    if (genome) {
      navigator.clipboard.writeText(genome.expression);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="h-full flex flex-col pt-2 bg-black/20">
      <div className="flex items-center justify-between px-4 pb-3 border-b border-white/5">
        <h2 className="text-xs font-orbitron text-zinc-400 tracking-wider flex items-center space-x-2">
          <Network className="w-3.5 h-3.5 text-blue-500" />
          <span>GENOME INSPECTOR</span>
        </h2>
      </div>

      {!genome ? (
        <div className="flex-1 flex flex-col items-center justify-center p-8 text-center">
          <div className="w-16 h-16 rounded-full bg-zinc-900 border border-white/5 flex items-center justify-center mb-4">
            <Network className={clsx("w-6 h-6 text-zinc-700", loading && "animate-pulse color-cyan-500")} />
          </div>
          <p className="text-zinc-500 font-mono text-sm max-w-[200px]">
            {loading ? "Searching DNA sequence..." : "Select a genome from the leaderboard to inspect its DNA."}
          </p>
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto p-4 custom-scrollbar space-y-6">
          {/* Header Stats */}
          <div className="grid grid-cols-2 gap-4">
            <div className="p-3 rounded bg-zinc-900/50 border border-white/5">
              <div className="text-[10px] text-zinc-500 font-orbitron uppercase tracking-widest mb-1">Fitness Score</div>
              <div className="text-xl font-bold text-cyan-400 font-mono">{genome.fitness.toFixed(4)}</div>
            </div>
            <div className="p-3 rounded bg-zinc-900/50 border border-white/5">
              <div className="text-[10px] text-zinc-500 font-orbitron uppercase tracking-widest mb-1">DSR Validation</div>
              <div className={clsx("text-sm font-bold font-mono mt-1", genome.dsr_passed ? "text-emerald-400" : "text-rose-400")}>
                {genome.dsr_passed ? "PASSED" : "FAILED"}
              </div>
            </div>
          </div>

          {/* DNA Expression */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-orbitron text-zinc-400 tracking-widest flex items-center space-x-2">
                <FileJson className="w-3.5 h-3.5 text-cyan-500" />
                <span>EXPRESSION TREE</span>
              </h3>
              <button 
                onClick={handleCopy}
                className="flex items-center space-x-1.5 px-2 py-1 bg-white/5 hover:bg-white/10 rounded border border-white/5 transition-colors"
              >
                {copied ? <CheckCircle2 className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3 text-zinc-400" />}
                <span className="text-[10px] uppercase font-bold text-zinc-400 font-mono">{copied ? 'Copied' : 'Copy'}</span>
              </button>
            </div>
            <div className="p-4 rounded bg-[#0a0a0c] border border-white/10 font-mono text-sm text-cyan-300 break-all leading-relaxed relative overflow-hidden">
              <div className="absolute top-0 left-0 bottom-0 w-1 bg-cyan-500/20" />
              {genome.expression}
            </div>
          </div>

          {/* Metrics */}
          <div className="space-y-2">
             <h3 className="text-xs font-orbitron text-zinc-400 tracking-widest">PERFORMANCE DNA</h3>
             <div className="grid grid-cols-3 gap-2">
                <div className="p-2 bg-zinc-900/30 rounded border border-white/5 text-center">
                  <div className="text-[10px] text-zinc-500 mb-1">Return</div>
                  <div className="text-sm text-emerald-400 font-bold font-mono">{genome.total_return}</div>
                </div>
                <div className="p-2 bg-zinc-900/30 rounded border border-white/5 text-center">
                  <div className="text-[10px] text-zinc-500 mb-1">Sharpe</div>
                  <div className="text-sm text-white font-bold font-mono">{genome.sharpe.toFixed(2)}</div>
                </div>
                <div className="p-2 bg-zinc-900/30 rounded border border-white/5 text-center">
                  <div className="text-[10px] text-zinc-500 mb-1">Drawdown</div>
                  <div className="text-sm text-rose-400 font-bold font-mono">{genome.max_drawdown}</div>
                </div>
             </div>
          </div>
          
          <button className="w-full py-3 rounded bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-500/30 text-cyan-400 font-orbitron uppercase tracking-widest text-xs transition-colors shadow-[0_0_15px_rgba(34,211,238,0.1)]">
            Load into Walk-Forward Tester
          </button>
        </div>
      )}
    </div>
  );
}
