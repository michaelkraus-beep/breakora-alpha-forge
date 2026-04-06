import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { cn } from '../../lib/utils';
import { Play, Activity, Hexagon, Loader2, AlertTriangle, ShieldCheck } from 'lucide-react';
import { CapacitySurface } from './CapacitySurface';

interface WalkForwardLog {
  fold: number;
  train_start: string;
  train_end: string;
  test_end: string;
  best_params: Record<string, string | number>;
  oos_sharpe: number;
  oos_return: number;
}

interface WalkForwardResult {
  global_equity: number[];
  global_is_equity: number[];
  global_returns: number[];
  global_sharpe: number;
  total_return: number;
  fold_logs: WalkForwardLog[];
}

export function WalkForwardPanel() {
  const [config, setConfig] = useState({
    symbol: 'BTCUSDT',
    timeframe: '1d',
    strategy_name: 'sma_cross',
    start_date: '2022-01-01',
    end_date: new Date().toISOString().split('T')[0],
    train_months: 12,
    test_months: 3,
    n_trials: 30,
    initial_capital: 10000.0,
    position_size_pct: 0.1,
    maker_fee: 0.001,
    taker_fee: 0.001,
    slippage_bps: 1.0,
    market_type: 'spot',
  });

  const [status, setStatus] = useState<'idle' | 'running' | 'completed' | 'failed'>('idle');
  const [result, setResult] = useState<WalkForwardResult | null>(null);
  const [errorMsg, setErrorMsg] = useState('');

  const handleRun = async () => {
    setStatus('running');
    setResult(null);
    setErrorMsg('');
    try {
      const resp = await fetch('/api/backtester/walk-forward', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || 'Walk-forward failed');
      setResult(data.result);
      setStatus('completed');
    } catch (e: any) {
      setErrorMsg(e.message);
      setStatus('failed');
    }
  };

  const isProcessing = status === 'running';
  const buttonLabel = isProcessing ? 'EXECUTING OOS FOLDS...' : 'RUN ANALYSIS';

  const renderConfig = () => (
    <div className="w-80 border-r border-white/5 bg-zinc-950/80 p-6 space-y-6 overflow-y-auto custom-scrollbar honeycomb-bg">
      <div>
        <h2 className="font-sci-fi text-sm tracking-widest text-cyan-400 mb-1 flex items-center gap-2">
          <ShieldCheck size={14} /> WALK-FORWARD ENGINE
        </h2>
        <p className="text-[10px] text-zinc-500 font-mono">Strict out-of-sample validation to prevent curve-fitting.</p>
      </div>

      <div className="space-y-4">
        {/* Core Settings */}
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">SYMBOL</label>
              <input type="text" value={config.symbol} onChange={e => setConfig({...config, symbol: e.target.value.toUpperCase()})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white uppercase focus:border-cyan-500/50 outline-none transition-colors" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">TIMEFRAME</label>
              <select value={config.timeframe} onChange={e => setConfig({...config, timeframe: e.target.value})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none transition-colors appearance-none">
                {['1m','3m','5m','15m','30m', '1h','2h','4h','6h','8h','12h','1d','3d','1w'].map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">MARKET TYPE</label>
              <select value={config.market_type} onChange={e => setConfig({...config, market_type: e.target.value})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none transition-colors appearance-none">
                <option value="spot">SPOT</option>
                <option value="perp">PERPETUAL</option>
              </select>
            </div>
          </div>
          
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">START DATE</label>
              <input type="date" value={config.start_date} onChange={e => setConfig({...config, start_date: e.target.value})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none transition-colors custom-date-input" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">END DATE</label>
              <input type="date" value={config.end_date} onChange={e => setConfig({...config, end_date: e.target.value})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none transition-colors custom-date-input" />
            </div>
          </div>
        </div>

        <div className="h-px w-full bg-gradient-to-r from-transparent via-white/10 to-transparent" />

        {/* Folds */}
        <div className="space-y-3">
          <label className="text-[10px] font-mono text-cyan-500 tracking-wider block">ROLLING FOLDS</label>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">TRAIN (MONTHS)</label>
              <input type="number" value={config.train_months} onChange={e => setConfig({...config, train_months: parseInt(e.target.value) || 12})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none" min="1" max="60" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">TEST (MONTHS)</label>
              <input type="number" value={config.test_months} onChange={e => setConfig({...config, test_months: parseInt(e.target.value) || 3})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none" min="1" max="24" />
            </div>
          </div>
        </div>

        {/* Execution Model */}
        <div className="space-y-3">
          <label className="text-[10px] font-mono text-cyan-500 tracking-wider block">EXECUTION MODEL</label>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">MAKER FEE</label>
              <input type="number" step="0.0001" value={config.maker_fee} onChange={e => setConfig({...config, maker_fee: parseFloat(e.target.value) || 0.001})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">TAKER FEE</label>
              <input type="number" step="0.0001" value={config.taker_fee} onChange={e => setConfig({...config, taker_fee: parseFloat(e.target.value) || 0.001})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">SLIPPAGE (BPS)</label>
              <input type="number" step="0.1" value={config.slippage_bps} onChange={e => setConfig({...config, slippage_bps: parseFloat(e.target.value) || 1.0})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[9px] font-sci-fi text-zinc-500 tracking-wider">POS SIZE (%)</label>
              <input type="number" step="0.01" value={config.position_size_pct} onChange={e => setConfig({...config, position_size_pct: parseFloat(e.target.value) || 0.1})} className="w-full bg-zinc-900/50 border border-white/10 rounded px-3 py-1.5 text-xs text-white focus:border-cyan-500/50 outline-none" />
            </div>
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-3 pt-4">
        <motion.button
          whileHover={!isProcessing ? { scale: 1.02 } : {}}
          whileTap={!isProcessing ? { scale: 0.98 } : {}}
          onClick={handleRun}
          disabled={isProcessing}
          className={cn(
            "w-full py-3 text-xs font-sci-fi tracking-[0.15em] flex items-center justify-center gap-3 hex-button transition-all duration-300",
            isProcessing
              ? "bg-zinc-800 text-cyan-500/60 cursor-not-allowed"
              : "bg-cyan-500/15 hover:bg-cyan-500/25 text-cyan-400 shadow-[0_0_25px_rgba(34,211,238,0.15)]"
          )}
          style={{
            border: isProcessing ? '1px solid rgba(63, 63, 70, 0.5)' : '1px solid rgba(34, 211, 238, 0.3)',
          }}
        >
          {isProcessing ? (
            <div className="w-4 h-4 border-2 border-cyan-500/20 border-t-cyan-500 rounded-full animate-spin" />
          ) : (
            <Play size={14} fill="currentColor" />
          )}
          <span>{buttonLabel}</span>
        </motion.button>
      </div>

      {status === 'failed' && (
        <div className="p-3 bg-red-500/10 border border-red-500/30 rounded text-red-400 text-[10px] font-mono flex items-start gap-2">
          <AlertTriangle size={14} className="shrink-0 mt-0.5" />
          <p className="break-words">{errorMsg}</p>
        </div>
      )}
    </div>
  );

  const renderResults = () => {
    if (status === 'idle') {
      return (
        <div className="flex-1 flex flex-col items-center justify-center text-zinc-600 space-y-4">
          <Hexagon size={48} className="opacity-10 stroke-1" />
          <div className="text-center font-mono text-[10px] uppercase tracking-widest text-zinc-500">
            Configure Parameters<br/>To Run Walk-Forward Validation
          </div>
        </div>
      );
    }
    
    if (status === 'running') {
      return (
        <div className="flex-1 flex flex-col items-center justify-center text-cyan-500/40 space-y-4">
          <div className="w-12 h-12 border-2 border-cyan-500/20 border-t-cyan-500 rounded-full animate-spin" />
          <div className="text-center font-mono text-[10px] text-cyan-400/80">
            <p className="animate-pulse">Optimizing In-Sample Folds...</p>
            <p className="text-zinc-500 mt-2">Validating blindly on Out-of-Sample data.</p>
          </div>
        </div>
      );
    }

    if (!result) return null;

    const totalRetPct = result.total_return * 100;
    
    // Alpha Mirror Math: Z-Score Scaling
    const zScore = (arr: number[]) => {
      if (!arr || arr.length === 0) return [];
      const mean = arr.reduce((a,b) => a+b, 0) / arr.length;
      const std = Math.sqrt(arr.reduce((a,b) => a + Math.pow(b - mean, 2), 0) / arr.length) || 1;
      return arr.map(v => (v - mean) / std);
    };

    const is_eq = result.global_is_equity || [];
    const eq = result.global_equity || [];
    
    // Z-Score them
    const is_z = zScore(is_eq);
    const oos_z = zScore(eq);

    // Combine to find global SVG min/max
    const all_z = [...is_z, ...oos_z];
    const minZ = all_z.length > 0 ? Math.min(...all_z) * 1.05 : -1;
    const maxZ = all_z.length > 0 ? Math.max(...all_z) * 1.05 : 1;
    const zRange = maxZ - minZ || 1;
    
    const buildPath = (z_arr: number[]) => {
       if (!z_arr.length) return "";
       return z_arr.map((z, i) => {
         const x = (i / (z_arr.length - 1)) * 100;
         const y = 100 - ((z - minZ) / zRange) * 100;
         return `${i === 0 ? 'M' : 'L'} ${x} ${y}`;
       }).join(' ');
    };

    const oosPathObj = buildPath(oos_z);
    const isPathObj = buildPath(is_z);

    return (
      <div className="flex-1 overflow-y-auto p-6 space-y-6 custom-scrollbar">
        {/* Top KPI Cards */}
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-zinc-900/40 border border-zinc-800 rounded p-4 relative overflow-hidden group">
            <div className="text-[10px] font-sci-fi text-zinc-500 tracking-wider mb-1">WALK-FORWARD RETURN</div>
            <div className={`text-2xl font-mono ${totalRetPct >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              {totalRetPct > 0 ? '+' : ''}{totalRetPct.toFixed(2)}%
            </div>
          </div>
          <div className="bg-zinc-900/40 border border-zinc-800 rounded p-4 relative overflow-hidden group">
            <div className="text-[10px] font-sci-fi text-zinc-500 tracking-wider mb-1">OOS SHARPE RATIO</div>
            <div className="text-2xl font-mono text-cyan-400">
              {result.global_sharpe.toFixed(2)}
            </div>
          </div>
          <div className="bg-zinc-900/40 border border-zinc-800 rounded p-4 relative overflow-hidden group">
            <div className="text-[10px] font-sci-fi text-zinc-500 tracking-wider mb-1">DATA FOLDS TESTED</div>
            <div className="text-2xl font-mono text-purple-400">
              {result.fold_logs.length}
            </div>
          </div>
        </div>

        {/* Alpha Mirror SVG */}
        <div className="bg-zinc-900/40 border border-zinc-800 rounded p-4">
          <div className="flex items-center justify-between mb-4">
            <div className="text-[10px] font-sci-fi text-cyan-500 tracking-widest flex items-center gap-2">
              <Activity size={12} /> ALPHA MIRROR (Z-SCORED)
            </div>
            <div className="flex gap-4 text-[9px] font-mono">
              <span className="text-zinc-500 flex items-center gap-1"><div className="w-2 h-2 border border-zinc-500 border-dashed rounded-full" />IN-SAMPLE (TRAIN)</span>
              <span className="text-cyan-400 flex items-center gap-1"><div className="w-2 h-2 bg-cyan-400 rounded-full shadow-[0_0_8px_rgba(34,211,238,0.5)]" />OUT-OF-SAMPLE (TEST)</span>
            </div>
          </div>
          <div className="h-64 w-full relative group">
            {oosPathObj ? (
              <svg className="w-full h-full overflow-visible" preserveAspectRatio="none" viewBox="0 0 100 100">
                {/* IS Path Background (Dashed) */}
                <path d={isPathObj} fill="none" stroke="#71717a" strokeWidth="1" strokeDasharray="2,2" vectorEffect="non-scaling-stroke" strokeLinejoin="round" opacity="0.5" />
                {/* OOS Path Foreground */}
                <path d={oosPathObj} fill="none" stroke="#22d3ee" strokeWidth="1.5" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
                <path d={`${oosPathObj} L 100 100 L 0 100 Z`} fill="url(#eqGradWF)" stroke="none" />
                <defs>
                  <linearGradient id="eqGradWF" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.2"/>
                    <stop offset="100%" stopColor="#22d3ee" stopOpacity="0"/>
                  </linearGradient>
                </defs>
              </svg>
            ) : (
              <div className="w-full h-full flex items-center justify-center text-zinc-600 font-mono text-xs">No equity data</div>
            )}
          </div>
        </div>

        {/* Fold Log Table */}
        <div className="bg-zinc-900/40 border border-zinc-800 rounded flex flex-col overflow-hidden">
          <div className="p-4 border-b border-zinc-800 flex justify-between items-center">
            <div className="text-[10px] font-sci-fi text-zinc-400 tracking-widest">OPTUNA FOLD LOG</div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-black/40 border-b border-zinc-800/50">
                  <th className="px-4 py-2 text-[9px] font-sci-fi text-zinc-500 tracking-widest uppercase font-normal">Fold</th>
                  <th className="px-4 py-2 text-[9px] font-sci-fi text-zinc-500 tracking-widest uppercase font-normal">Train Win</th>
                  <th className="px-4 py-2 text-[9px] font-sci-fi text-zinc-500 tracking-widest uppercase font-normal">Test End</th>
                  <th className="px-4 py-2 text-[9px] font-sci-fi text-zinc-500 tracking-widest uppercase font-normal text-right">OOS Return</th>
                  <th className="px-4 py-2 text-[9px] font-sci-fi text-zinc-500 tracking-widest uppercase font-normal text-right">Sharpe</th>
                  <th className="px-4 py-2 text-[9px] font-sci-fi text-zinc-500 tracking-widest uppercase font-normal">Best Params</th>
                </tr>
              </thead>
              <tbody className="font-mono text-[10px]">
                {result.fold_logs.map((log) => {
                  const retPct = log.oos_return * 100;
                  // formatting the dates (they arrive as full ISO strings)
                  const trStart = log.train_start.split('T')[0];
                  const trEnd = log.train_end.split('T')[0];
                  const teEnd = log.test_end.split('T')[0];

                  return (
                    <tr key={log.fold} className="border-b border-zinc-800/30 hover:bg-white/[0.02] transition-colors">
                      <td className="px-4 py-3 text-zinc-300">#{log.fold}</td>
                      <td className="px-4 py-3 text-zinc-500">{trStart} <span className="text-zinc-600 ml-1">→</span> {trEnd}</td>
                      <td className="px-4 py-3 text-cyan-500/80">{teEnd}</td>
                      <td className={`px-4 py-3 text-right ${retPct >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        {retPct > 0 ? '+' : ''}{retPct.toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 text-right text-zinc-300">{log.oos_sharpe.toFixed(2)}</td>
                      <td className="px-4 py-3 text-zinc-500 max-w-[200px] truncate" title={JSON.stringify(log.best_params)}>
                        {Object.entries(log.best_params).map(([k,v]) => `${k.replace('_', '')}:${typeof v==='number'?v.toFixed(2):v}`).join(' ')}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* 3D Capacity Surface */}
        <div className="h-[450px]">
          <CapacitySurface config={config} />
        </div>
      </div>
    );
  };

  return (
    <div className="h-full w-full flex bg-zinc-950 overflow-hidden font-sans">
      {renderConfig()}
      {renderResults()}
    </div>
  );
}
