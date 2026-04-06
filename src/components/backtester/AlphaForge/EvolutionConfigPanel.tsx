import React, { useState, useEffect } from 'react';
import { cn } from '../../../lib/utils';
import { motion } from 'framer-motion';
import { Hexagon, Play, HelpCircle, Cpu, ShieldCheck, Zap } from 'lucide-react';

const HEX_CLIP_WIDE = 'polygon(12% 0%, 88% 0%, 100% 50%, 88% 100%, 12% 100%, 0% 50%)';

interface EvolutionConfig {
  symbol: string;
  timeframe: string;
  market_type: 'spot' | 'perp';
  pop_size: number;
  generations: number;
  maker_fee: number;
  taker_fee: number;
  slippage_bps: number;
  initial_capital: number;
  position_size_pct: number;
  is_oos_ratio: number;
  strategy_idea?: string;
}

interface Props {
  onTrigger: (config: EvolutionConfig) => void;
  isBusy: boolean;
}

/** Hex-styled section header */
function HexHeader({ label, icon: Icon, color = 'text-cyan-400' }: { label: string; icon: any; color?: string }) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <div className={cn("w-4 h-4 flex items-center justify-center", color.replace('text-', 'bg-') + '/10')} style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)' }}>
        <Icon size={10} className={color} />
      </div>
      <span className={cn("font-sci-fi text-[10px] tracking-[0.15em] uppercase", color)}>{label}</span>
    </div>
  );
}

const inputClass = "w-full hex-input rounded px-2 py-1.5 text-xs text-white font-mono tabular-nums bg-zinc-900/50 border border-white/10";

export function EvolutionConfigPanel({ onTrigger, isBusy }: Props) {
  const [config, setConfig] = useState<EvolutionConfig>(() => {
    const saved = localStorage.getItem('forge_config');
    if (saved) return JSON.parse(saved);
    return {
      symbol: 'btcusdt',
      timeframe: '15m',
      market_type: 'spot',
      pop_size: 100,
      generations: 20,
      maker_fee: 0.001,
      taker_fee: 0.001,
      slippage_bps: 1.0,
      initial_capital: 10000,
      position_size_pct: 0.1,
      is_oos_ratio: 0.7,
      strategy_idea: ''
    };
  });

  const [directive, setDirective] = useState("");

  // Persist and Update Directive
  useEffect(() => {
    localStorage.setItem('forge_config', JSON.stringify(config));
    
    // Generate the "In Words" directive (Token-Free)
    const isPct = Math.round(config.is_oos_ratio * 100);
    const text = `ENGINE DIRECTIVE:
Evolution targeting ${config.symbol.toUpperCase()} on ${config.timeframe} intervals. 
Physics: ${config.market_type.toUpperCase()} execution with ${(config.taker_fee * 100).toFixed(2)}% fees and ${config.slippage_bps}bps slippage.
Fitness: GT-Score optimized over ${isPct}% In-Sample data (${100 - isPct}% blind OOS validation).
Population: ${config.pop_size} candidates evolving over ${config.generations} generations.`;
    
    setDirective(text);
  }, [config]);

  const handleTrigger = (e: React.FormEvent) => {
    e.preventDefault();
    onTrigger(config);
  };

  return (
    <div className="h-full w-full overflow-y-auto p-4 custom-scrollbar honeycomb-bg space-y-6">
      <form onSubmit={handleTrigger} className="max-w-2xl mx-auto space-y-6 pb-12">
        
        {/* Row 1: Strategy Idea (Optional Add-on) */}
        <div className="hex-card rounded-lg p-4 bg-zinc-900/40 border-fuchsia-500/20">
          <HexHeader label="AI STRATEGY DESIGNER (OPTIONAL)" icon={Cpu} color="text-fuchsia-400" />
          <p className="text-[10px] text-zinc-500 font-mono mb-3 leading-relaxed">
            Describe a market edge or thesis. The AI will attempt to synthesize this into the initial seed population.
          </p>
          <textarea 
            value={config.strategy_idea}
            onChange={e => setConfig({...config, strategy_idea: e.target.value})}
            placeholder="e.g. Look for RSI crossovers during high volume volatility..."
            className={cn(inputClass, "h-20 resize-none border-fuchsia-500/10 focus:border-fuchsia-500/40")}
          />
        </div>

        {/* Row 2: Evolution Directive (The Informer) */}
        <div className="hex-card rounded-lg p-4 bg-zinc-950/60 border-cyan-500/20">
          <HexHeader label="CURRENT EVOLUTION DIRECTIVE" icon={ShieldCheck} color="text-cyan-400" />
          <pre className="w-full bg-black/40 p-3 rounded font-mono text-[10px] text-cyan-500/80 leading-relaxed whitespace-pre-wrap border border-cyan-500/10">
            {directive}
          </pre>
        </div>

        {/* Row 3: Basic Rules & Execution */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          
          <div className="hex-card rounded-lg p-4 bg-zinc-900/40">
            <HexHeader label="MARKET RULES" icon={Zap} />
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Symbol</label>
                  <input type="text" value={config.symbol} onChange={e => setConfig({...config, symbol: e.target.value.toLowerCase()})} className={cn(inputClass, "uppercase")} />
                </div>
                <div className="space-y-1">
                  <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Timeframe</label>
                  <select value={config.timeframe} onChange={e => setConfig({...config, timeframe: e.target.value})} className={inputClass}>
                    {['1m','5m','15m','1h','4h','1d'].map(t => <option key={t} value={t}>{t}</option>)}
                  </select>
                </div>
              </div>
              <div className="space-y-1">
                  <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Market Type</label>
                  <select value={config.market_type} onChange={e => setConfig({...config, market_type: e.target.value as any})} className={inputClass}>
                    <option value="spot">Binance Spot</option>
                    <option value="perp">Binance USDT-M Futures</option>
                  </select>
                </div>
            </div>
          </div>

          <div className="hex-card rounded-lg p-4 bg-zinc-900/40">
            <HexHeader label="PHYSICS / FRICTION" icon={Zap} />
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Taker Fee</label>
                <input type="number" step="0.0001" value={config.taker_fee} onChange={e => setConfig({...config, taker_fee: e.target.valueAsNumber})} className={inputClass} />
              </div>
              <div className="space-y-1">
                <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Slippage (BPS)</label>
                <input type="number" step="0.1" value={config.slippage_bps} onChange={e => setConfig({...config, slippage_bps: e.target.valueAsNumber})} className={inputClass} />
              </div>
              <div className="space-y-1">
                <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">IS/OOS Ratio</label>
                <input type="number" step="0.05" min="0.5" max="0.95" value={config.is_oos_ratio} onChange={e => setConfig({...config, is_oos_ratio: e.target.valueAsNumber})} className={inputClass} />
              </div>
               <div className="space-y-1">
                <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Initial Capital</label>
                <input type="number" value={config.initial_capital} onChange={e => setConfig({...config, initial_capital: e.target.valueAsNumber})} className={inputClass} />
              </div>
            </div>
          </div>

        </div>

        {/* Row 4: Population Controls */}
        <div className="hex-card rounded-lg p-4 bg-zinc-900/40">
           <HexHeader label="POPULATION DYNAMICS" icon={Zap} color="text-amber-400" />
           <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Population Size</label>
                <input type="number" value={config.pop_size} onChange={e => setConfig({...config, pop_size: e.target.valueAsNumber})} className={inputClass} />
              </div>
              <div className="space-y-1">
                <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">Total Generations</label>
                <input type="number" value={config.generations} onChange={e => setConfig({...config, generations: e.target.valueAsNumber})} className={inputClass} />
              </div>
           </div>
        </div>

        {/* Foot: Trigger Evolution */}
        <div className="pt-8 text-center space-y-4">
          <motion.button
            whileHover={!isBusy ? { scale: 1.02 } : {}}
            whileTap={!isBusy ? { scale: 0.98 } : {}}
            type="submit"
            disabled={isBusy}
            className={cn(
              "w-full max-w-md mx-auto py-4 text-xs font-sci-fi tracking-[0.2em] flex items-center justify-center gap-3 hex-button transition-all duration-300",
              isBusy
                ? "bg-zinc-800 text-cyan-500/60 cursor-not-allowed"
                : "bg-cyan-500/15 hover:bg-cyan-500/25 text-cyan-400 shadow-[0_0_35px_rgba(34,211,238,0.15)]"
            )}
            style={{
              border: isBusy ? '1px solid rgba(63, 63, 70, 0.5)' : '1px solid rgba(34, 211, 238, 0.3)',
            }}
          >
            {isBusy ? (
              <div className="w-5 h-5 border-2 border-cyan-500/20 border-t-cyan-500 rounded-full animate-spin" />
            ) : (
              <Play size={16} fill="currentColor" />
            )}
            <span>{isBusy ? "EVOLUTION IN PROGRESS..." : "TRIGGER EVOLUTION ENGINE"}</span>
          </motion.button>
          
          <p className="text-[8px] text-zinc-600 font-mono tracking-widest uppercase">
            CAUTION: Evolution processes require significant CPU resources
          </p>
        </div>

      </form>
    </div>
  );
}
