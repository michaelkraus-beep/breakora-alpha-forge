import React, { useState, useEffect, useRef } from 'react';
import { cn } from '../../lib/utils';
import { motion } from 'framer-motion';
import { HelpCircle, Hexagon, Play, Download, RotateCcw } from 'lucide-react';

const HEX_CLIP_WIDE = 'polygon(12% 0%, 88% 0%, 100% 50%, 88% 100%, 12% 100%, 0% 50%)';

const WikiHelp = ({ slug }: { slug: string }) => (
  <button
    type="button"
    onClick={(e) => {
      e.preventDefault();
      window.dispatchEvent(new CustomEvent('open-wiki', { detail: { slug } }));
    }}
    className="ml-2 text-zinc-500 hover:text-cyan-400 transition-colors inline-flex items-center p-0.5 hover:bg-zinc-800 border border-zinc-700/50 hover:border-cyan-500/50"
    style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)' }}
    title="Read Wiki Documentation"
  >
    <HelpCircle size={10} />
  </button>
);

/** Hex section header — matches scanner category badges */
function HexSectionHeader({ label, slug }: { label: string; slug: string }) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <div className="w-4 h-4 flex items-center justify-center" style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)', background: 'rgba(34, 211, 238, 0.15)' }}>
        <Hexagon size={8} className="text-cyan-400" />
      </div>
      <span className="font-sci-fi text-[10px] text-cyan-400 tracking-[0.15em] uppercase">{label}</span>
      <WikiHelp slug={slug} />
    </div>
  );
}

/** Hex-styled input field */
function HexField({ label, children, className = '' }: { label: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("space-y-1", className)}>
      <label className="text-[9px] text-zinc-500 uppercase font-mono tracking-wider">{label}</label>
      {children}
    </div>
  );
}

const inputClass = "w-full hex-input rounded px-2 py-1.5 text-xs text-white font-mono tabular-nums";

interface ConfigPanelProps {
  onRunStart: (runId: string) => void;
  onRunComplete: (result: any) => void;
}

export function ConfigPanel({ onRunStart, onRunComplete }: ConfigPanelProps) {
  const [strategies, setStrategies] = useState<any[]>([]);
  const [form, setForm] = useState(() => {
    const saved = localStorage.getItem('bt_config');
    if (saved) return JSON.parse(saved);
    return {
      symbol: 'btcusdt',
      market_type: 'spot',
      timeframe: '1m',
      strategy_name: '',
      start_date: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      end_date: new Date().toISOString().split('T')[0],
      initial_capital: 10000,
      position_size_pct: 0.1,
      maker_fee: 0.001,
      taker_fee: 0.001,
      slippage_bps: 1.0,
      liquidity_threshold: 5.0,
      is_oos_ratio: 0.7,
      walk_forward_windows: 0,
      meta_label_enabled: false
    };
  });

  const [strategyParams, setStrategyParams] = useState<Record<string, any>>(() => {
    const saved = localStorage.getItem('bt_params');
    if (saved) return JSON.parse(saved);
    return {};
  });

  // Persist state
  useEffect(() => {
    localStorage.setItem('bt_config', JSON.stringify(form));
  }, [form]);

  useEffect(() => {
    localStorage.setItem('bt_params', JSON.stringify(strategyParams));
  }, [strategyParams]);

  const [phase, setPhase] = useState<'idle' | 'fetching' | 'running'>('idle');
  const [fetchProgress, setFetchProgress] = useState<string>('');
  const debounceRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    fetch('/api/backtester/strategies')
      .then(r => r.json())
      .then(data => {
        setStrategies(data);
        if (data.length > 0) {
          setForm((f: any) => {
            if (f.strategy_name) return f;
            return { ...f, strategy_name: data[0].name };
          });
          setStrategyParams(p => {
            if (Object.keys(p).length > 0) return p;
            return data[0].defaults;
          });
        }
      })
      .catch(err => console.error("Failed to load strategies", err));
  }, []);

  const selectedStrategy = strategies.find(s => s.name === form.strategy_name);

  const handleStrategyChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const name = e.target.value;
    setForm((f: any) => ({ ...f, strategy_name: name }));
    const strat = strategies.find(s => s.name === name);
    if (strat) {
      setStrategyParams(strat.defaults);
    }
  };

  const handleParamChange = (name: string, value: any) => {
    setStrategyParams(p => ({ ...p, [name]: value }));
  };

  /** Intelligent unified execute: fetch data first, then auto-run backtest */
  const handleExecute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (phase !== 'idle') return;
    if (debounceRef.current) clearTimeout(debounceRef.current);

    debounceRef.current = setTimeout(async () => {
      try {
        // Phase 1: Fetch Data
        setPhase('fetching');
        setFetchProgress('Preparing data...');

        const fetchRes = await fetch('/api/backtester/data/fetch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            symbol: form.symbol,
            timeframe: form.timeframe,
            start_date: form.start_date,
            end_date: form.end_date,
            market_type: form.market_type
          })
        });

        const fetchData = await fetchRes.json();
        if (fetchData.job_id) {
          // Poll fetch progress
          await new Promise<void>((resolve, reject) => {
            const poll = setInterval(async () => {
              try {
                const statusRes = await fetch(`/api/backtester/data/fetch-status/${fetchData.job_id}`);
                if (statusRes.ok) {
                  const statusData = await statusRes.json();
                  setFetchProgress(statusData.progress);
                  if (statusData.progress === 'Complete') {
                    clearInterval(poll);
                    resolve();
                  } else if (statusData.progress.startsWith('Error')) {
                    clearInterval(poll);
                    reject(new Error(statusData.progress));
                  }
                } else {
                  clearInterval(poll);
                  reject(new Error('Failed to get status'));
                }
              } catch (err) {
                clearInterval(poll);
                reject(err);
              }
            }, 1000);
          });
        }

        // Phase 2: Run Backtest
        setPhase('running');
        setFetchProgress('Running simulation...');

        const payload = {
          ...form,
          position_size_pct: Number(form.position_size_pct),
          initial_capital: Number(form.initial_capital),
          maker_fee: Number(form.maker_fee),
          taker_fee: Number(form.taker_fee),
          slippage_bps: Number(form.slippage_bps),
          liquidity_threshold: Number(form.liquidity_threshold),
          strategy_params: strategyParams
        };

        const res = await fetch('/api/backtester/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });

        if (!res.ok) {
          console.error("Run failed", await res.text());
          setPhase('idle');
          setFetchProgress('');
          return;
        }

        const data = await res.json();
        onRunStart(data.run_id);

        // Poll for completion
        const poll = setInterval(async () => {
          const statusRes = await fetch(`/api/backtester/status/${data.run_id}`);
          if (statusRes.ok) {
            const statusData = await statusRes.json();
            if (statusData.status === 'completed' || statusData.status === 'failed') {
              clearInterval(poll);
              const resultRes = await fetch(`/api/backtester/result/${data.run_id}`);
              if (resultRes.ok) {
                const fullResult = await resultRes.json();
                onRunComplete(fullResult);
              }
              setPhase('idle');
              setFetchProgress('');
            }
          }
        }, 2000);

      } catch (err) {
        console.error("Execute failed", err);
        setPhase('idle');
        setFetchProgress(err instanceof Error ? err.message : 'Error');
        setTimeout(() => setFetchProgress(''), 4000);
      }
    }, 400);
  };

  const isProcessing = phase !== 'idle';
  const buttonLabel = phase === 'fetching' ? 'FETCHING DATA...' : phase === 'running' ? 'RUNNING...' : 'EXECUTE BACKTEST';

  return (
    <div className="h-full w-full overflow-y-auto p-4 custom-scrollbar honeycomb-bg">
      <form onSubmit={handleExecute} className="space-y-5">

        {/* ── Target Asset ── */}
        <div className="hex-card rounded-lg p-3">
          <HexSectionHeader label="TARGET ASSET" slug="backtester-configuration-options" />
          <div className="grid grid-cols-2 gap-3">
            <HexField label="Symbol">
              <input type="text" value={form.symbol} onChange={e => setForm({...form, symbol: e.target.value.toLowerCase()})} className={cn(inputClass, "uppercase")} />
            </HexField>
            <HexField label="Type">
              <select value={form.market_type} onChange={e => setForm({...form, market_type: e.target.value as any})} className={inputClass}>
                <option value="spot">Spot</option>
                <option value="perp">Perpetual</option>
              </select>
            </HexField>
          </div>
          <div className="grid grid-cols-3 gap-3 mt-3">
            <HexField label="Timeframe">
              <select value={form.timeframe} onChange={e => setForm({...form, timeframe: e.target.value})} className={inputClass}>
                {['1m','3m','5m','15m','30m','1h','2h','4h','6h','8h','12h','1d','3d','1w'].map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </HexField>
            <HexField label="Start Date">
              <input type="date" value={form.start_date} onChange={e => setForm({...form, start_date: e.target.value})} className={cn(inputClass, "text-zinc-300")} />
            </HexField>
            <HexField label="End Date">
              <input type="date" value={form.end_date} onChange={e => setForm({...form, end_date: e.target.value})} className={cn(inputClass, "text-zinc-300")} />
            </HexField>
          </div>
        </div>

        {/* ── Strategy ── */}
        <div className="hex-card rounded-lg p-3">
          <HexSectionHeader label="STRATEGY" slug="backtester-configuration-options" />
          <select value={form.strategy_name} onChange={handleStrategyChange} className={cn(inputClass, "mb-3")}>
            {strategies.map(s => <option key={s.name} value={s.name}>{s.name.replace('_', ' ').toUpperCase()}</option>)}
          </select>

          {selectedStrategy && (
            <div className="grid grid-cols-2 gap-3 p-3 bg-zinc-950/50 border border-zinc-800/30 rounded-lg">
              {selectedStrategy.params.map((p: any) => (
                <HexField key={p.name} label={p.name.replace('_', ' ')}>
                  <input
                    type={p.type === 'int' || p.type === 'float' ? 'number' : 'text'}
                    step={p.type === 'float' ? '0.1' : '1'}
                    value={strategyParams[p.name] ?? p.default}
                    onChange={e => handleParamChange(p.name, p.type === 'float' ? parseFloat(e.target.value) : parseInt(e.target.value))}
                    className={inputClass}
                  />
                </HexField>
              ))}
            </div>
          )}
        </div>

        {/* ── Execution Model ── */}
        <div className="hex-card rounded-lg p-3">
          <HexSectionHeader label="EXECUTION MODEL" slug="backtester-configuration-options" />
          <div className="grid grid-cols-2 gap-3">
            <HexField label="Initial Capital">
              <input type="number" value={form.initial_capital} onChange={e => setForm({...form, initial_capital: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
            <HexField label="Position Size (%)">
              <input type="number" step="0.01" value={form.position_size_pct} onChange={e => setForm({...form, position_size_pct: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
            <HexField label="Maker Fee">
              <input type="number" step="0.0001" value={form.maker_fee} onChange={e => setForm({...form, maker_fee: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
            <HexField label="Taker Fee">
              <input type="number" step="0.0001" value={form.taker_fee} onChange={e => setForm({...form, taker_fee: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
            <HexField label="Slippage (bps)">
              <input type="number" step="0.1" value={form.slippage_bps} onChange={e => setForm({...form, slippage_bps: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
            <HexField label="Liquidity (%)">
              <input type="number" step="0.1" value={form.liquidity_threshold} onChange={e => setForm({...form, liquidity_threshold: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
          </div>
        </div>

        {/* ── Advanced Validation ── */}
        <div className="hex-card rounded-lg p-3">
          <HexSectionHeader label="ADVANCED VALIDATION" slug="backtester-configuration-options" />
          <div className="grid grid-cols-2 gap-3 mb-3">
            <HexField label="OOS Ratio (IS/OOS Split)">
              <input type="number" step="0.05" min="0.5" max="0.95" value={form.is_oos_ratio} onChange={e => setForm({...form, is_oos_ratio: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
            <HexField label="Walk-Forward Windows">
              <input type="number" step="1" min="0" max="10" value={form.walk_forward_windows} onChange={e => setForm({...form, walk_forward_windows: e.target.valueAsNumber})} className={inputClass} />
            </HexField>
          </div>
          <label className="flex items-center gap-2 text-[10px] text-zinc-400 font-mono cursor-pointer hover:text-cyan-400 transition-colors">
            <input 
              type="checkbox" 
              checked={form.meta_label_enabled} 
              onChange={e => setForm({...form, meta_label_enabled: e.target.checked})}
              className="rounded border-zinc-700 bg-zinc-900 text-cyan-500 focus:ring-cyan-500/30 w-3 h-3"
            />
            ENABLE META-LABELING PROBABILITY LAYER
          </label>
        </div>

        {/* ── Progress Indicator ── */}
        {isProcessing && (
          <div className="space-y-2">
            <div className="flex justify-between items-center text-[10px] font-mono">
              <span className="text-cyan-400 animate-pulse">{fetchProgress || 'INITIALIZING...'}</span>
              <div className="flex items-center gap-1.5">
                <div className="w-1.5 h-1.5 bg-cyan-500 animate-pulse" style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)' }} />
                <span className="text-zinc-500">{phase === 'fetching' ? 'PHASE 1/2' : 'PHASE 2/2'}</span>
              </div>
            </div>
            <div className="h-1 w-full bg-zinc-900 overflow-hidden border border-white/5" style={{ clipPath: HEX_CLIP_WIDE }}>
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: phase === 'running' ? '80%' : `${(fetchProgress.match(/\d+/) || ['30'])[0]}%` }}
                className="h-full bg-gradient-to-r from-cyan-600 to-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.5)]"
              />
            </div>
          </div>
        )}

        {/* ── Single Execute Button ── */}
        <div className="flex flex-col gap-3 pt-2">
          <motion.button
            whileHover={!isProcessing ? { scale: 1.02 } : {}}
            whileTap={!isProcessing ? { scale: 0.98 } : {}}
            type="submit"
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

          <button
            type="button"
            onClick={() => { localStorage.removeItem('bt_config'); localStorage.removeItem('bt_params'); window.location.reload(); }}
            className="text-[8px] text-zinc-600 hover:text-red-500/70 uppercase font-mono tracking-widest self-center transition-colors flex items-center gap-1.5"
          >
            <RotateCcw size={8} />
            Reset Defaults
          </button>
        </div>
      </form>
    </div>
  );
}
