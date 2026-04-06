import React, { useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Activity, DollarSign, HelpCircle, Hexagon, ChevronDown, ChevronUp, Zap } from 'lucide-react';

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

function HexSectionHeader({ label }: { label: string }) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <div className="w-4 h-4 flex items-center justify-center" style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)', background: 'rgba(34, 211, 238, 0.15)' }}>
        <Hexagon size={8} className="text-cyan-400" />
      </div>
      <span className="font-sci-fi text-[10px] text-cyan-400/70 tracking-[0.15em] uppercase">{label}</span>
    </div>
  );
}

/** Simple SVG equity curve chart */
function EquityCurveChart({ equityCurve }: { equityCurve: Array<{ timestamp: number; equity: number; drawdown: number }> }) {
  const { points, ddPoints, minEq, maxEq, width, height } = useMemo(() => {
    const w = 600;
    const h = 180;
    if (!equityCurve || equityCurve.length < 2) return { points: '', ddPoints: '', minEq: 0, maxEq: 0, width: w, height: h };

    const eqs = equityCurve.map(e => e.equity);
    const minE = Math.min(...eqs);
    const maxE = Math.max(...eqs);
    const range = maxE - minE || 1;

    const pts = equityCurve.map((e, i) => {
      const x = (i / (equityCurve.length - 1)) * w;
      const y = h - ((e.equity - minE) / range) * (h - 20) - 10;
      return `${x},${y}`;
    }).join(' ');

    // Drawdown fill (inverted from top)
    const ddPts = equityCurve.map((e, i) => {
      const x = (i / (equityCurve.length - 1)) * w;
      const y = e.drawdown * (h - 20);
      return `${x},${y}`;
    }).join(' ');

    return { points: pts, ddPoints: ddPts, minEq: minE, maxEq: maxE, width: w, height: h };
  }, [equityCurve]);

  if (!equityCurve || equityCurve.length < 2) {
    return <div className="text-zinc-600 text-xs font-mono text-center py-8">Insufficient data for equity curve</div>;
  }

  return (
    <div className="w-full overflow-hidden">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto" preserveAspectRatio="none">
        {/* Drawdown fill */}
        <polygon
          points={`0,0 ${ddPoints} ${width},0`}
          fill="rgba(239, 68, 68, 0.1)"
        />
        {/* Grid lines */}
        {[0.25, 0.5, 0.75].map(f => (
          <line key={f} x1="0" y1={height * f} x2={width} y2={height * f} stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
        ))}
        {/* Equity line */}
        <polyline
          points={points}
          fill="none"
          stroke="#22d3ee"
          strokeWidth="2"
          strokeLinejoin="round"
        />
        {/* Glow */}
        <polyline
          points={points}
          fill="none"
          stroke="#22d3ee"
          strokeWidth="4"
          strokeLinejoin="round"
          opacity="0.2"
        />
      </svg>
      <div className="flex justify-between text-[9px] font-mono text-zinc-600 mt-1 px-1">
        <span>${minEq.toLocaleString(undefined, { maximumFractionDigits: 0 })}</span>
        <span className="text-zinc-500">EQUITY CURVE</span>
        <span>${maxEq.toLocaleString(undefined, { maximumFractionDigits: 0 })}</span>
      </div>
    </div>
  );
}

interface BacktesterResultsProps {
  status: string;
  result: any;
}

export function BacktesterResults({ status, result }: BacktesterResultsProps) {
  const [showAllTrades, setShowAllTrades] = useState(false);

  if (status === 'idle') {
    return (
      <div className="h-full w-full flex flex-col items-center justify-center text-zinc-600 space-y-4 relative honeycomb-bg">
        <div className="absolute top-4 right-4"><WikiHelp slug="understanding-backtest-results" /></div>
        <div className="p-6" style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)', background: 'rgba(24, 24, 27, 0.4)' }}>
          <Activity size={36} className="opacity-30 animate-pulse" />
        </div>
        <p className="font-sci-fi text-xs tracking-widest uppercase">Awaiting Execution</p>
        <p className="text-[9px] font-mono text-zinc-700">Configure parameters → Execute Backtest</p>
      </div>
    );
  }

  if (status === 'running') {
    return (
      <div className="h-full w-full flex flex-col items-center justify-center text-cyan-500/50 space-y-4 honeycomb-bg">
        <div className="relative">
          <div className="w-16 h-16 flex items-center justify-center" style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)' }}>
            <div className="w-12 h-12 border-2 border-cyan-500/20 border-t-cyan-500 rounded-full animate-spin" />
          </div>
        </div>
        <p className="font-sci-fi text-xs tracking-widest animate-pulse">Processing Simulation...</p>
      </div>
    );
  }

  // Normalize: backend returns { run: { metrics, equity_curve, ... }, trades: [...] }
  const runData = result?.run || result;
  const metrics = runData?.metrics;
  const equityCurve = runData?.equity_curve || [];
  const trades = result?.trades || [];
  const warnings = runData?.warnings || [];

  if (!metrics || Object.keys(metrics).length === 0) {
    return (
      <div className="h-full w-full flex flex-col items-center justify-center p-6 space-y-4 honeycomb-bg">
        <div className="text-red-400 font-sci-fi text-xs uppercase tracking-widest bg-red-500/10 border border-red-500/20 px-6 py-2.5 flex items-center gap-2" style={{ clipPath: 'polygon(5% 0%, 95% 0%, 100% 50%, 95% 100%, 5% 100%, 0% 50%)' }}>
          <span className="w-2 h-2 bg-red-500 animate-pulse" style={{ clipPath: 'polygon(25% 0%, 75% 0%, 100% 50%, 75% 100%, 25% 100%, 0% 50%)' }} />
          Simulation Failed
        </div>
        {warnings.length > 0 && (
          <div className="hex-card rounded-lg p-4 max-w-md w-full">
            <h5 className="text-[10px] text-zinc-500 uppercase font-sci-fi mb-2 border-b border-white/5 pb-1">Error Details</h5>
            <ul className="space-y-1">
              {warnings.map((w: string, i: number) => (
                <li key={i} className="text-[11px] font-mono text-red-500/80 leading-relaxed">• {w}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    );
  }

  // Safe access helpers — handle both old and new key names
  const safe = (val: any, fallback = 0) => (val != null && !isNaN(val)) ? val : fallback;
  const netProfit = safe(metrics.net_profit, (safe(metrics.total_return, 0) * 10000)); // fallback: compute from return
  const sharpeRatio = safe(metrics.sharpe_ratio, safe(metrics.sharpe, 0));
  const sortinoRatio = safe(metrics.sortino_ratio, safe(metrics.sortino, 0));
  const avgTrade = safe(metrics.avg_trade, 0);
  const avgWin = safe(metrics.avg_win, 0);
  const avgLoss = safe(metrics.avg_loss, 0);

  const StatBox = ({ label, value, icon: Icon, colorClass = "text-cyan-400" }: any) => (
    <div className="hex-stat-box rounded-lg p-4 flex flex-col gap-2 relative overflow-hidden group">
      <div className={`absolute top-0 right-0 p-2 opacity-5 group-hover:opacity-10 transition-opacity ${colorClass}`}>
        <Icon size={36} />
      </div>
      <span className="text-[9px] text-zinc-500 uppercase font-sci-fi tracking-wider">{label}</span>
      <span className={`text-xl font-bold font-mono tabular-nums ${colorClass}`}>{value}</span>
    </div>
  );

  const displayedTrades = showAllTrades ? trades : trades.slice(0, 15);

  return (
    <div className="h-full w-full overflow-y-auto p-6 custom-scrollbar space-y-6 relative honeycomb-bg">
      <div className="absolute top-4 right-4 z-10">
        <WikiHelp slug="understanding-backtest-results" />
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3 pt-2">
        <StatBox label="GT-Score" value={safe(metrics.gt_score, 0).toFixed(3)} icon={Zap} colorClass={safe(metrics.gt_score) > 0 ? "text-amber-400" : "text-red-400"} />
        <StatBox label="Net Profit" value={`$${netProfit.toFixed(2)}`} icon={DollarSign} colorClass={netProfit >= 0 ? "text-emerald-400" : "text-red-400"} />
        <StatBox label="Win Rate" value={`${(safe(metrics.win_rate) * 100).toFixed(1)}%`} icon={Activity} colorClass="text-cyan-400" />
        <StatBox label="Total Trades" value={safe(metrics.total_trades, 0)} icon={Activity} colorClass="text-zinc-300" />
        <StatBox label="Profit Factor" value={safe(metrics.profit_factor, 0).toFixed(2)} icon={safe(metrics.profit_factor) >= 1 ? TrendingUp : TrendingDown} colorClass={safe(metrics.profit_factor) >= 1 ? "text-cyan-400" : "text-amber-400"} />
      </div>

      {/* Equity Curve */}
      {equityCurve.length > 1 && (
        <div className="hex-card rounded-lg p-4">
          <HexSectionHeader label="Equity Curve & Drawdown" />
          <EquityCurveChart equityCurve={equityCurve} />
        </div>
      )}

      {/* Detail Panels */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="hex-card rounded-lg p-4 space-y-4">
          <HexSectionHeader label="Risk Metrics" />
          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Max Drawdown</span>
              <span className="text-[11px] font-mono tabular-nums text-red-400">{(safe(metrics.max_drawdown) * 100).toFixed(2)}%</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Sharpe Ratio</span>
              <span className="text-[11px] font-mono tabular-nums text-cyan-400">{sharpeRatio.toFixed(2)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Sortino Ratio</span>
              <span className="text-[11px] font-mono tabular-nums text-cyan-400">{sortinoRatio.toFixed(2)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Calmar Ratio</span>
              <span className="text-[11px] font-mono tabular-nums text-cyan-400">{safe(metrics.calmar, 0).toFixed(2)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Total Return</span>
              <span className={`text-[11px] font-mono tabular-nums ${safe(metrics.total_return) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>{(safe(metrics.total_return) * 100).toFixed(2)}%</span>
            </div>
            <div className="flex justify-between items-center border-t border-white/5 pt-2">
              <span className="text-[11px] text-amber-400/80 font-mono font-bold">GT-Score</span>
              <span className={`text-[11px] font-mono tabular-nums font-bold ${safe(metrics.gt_score) > 0 ? 'text-amber-400' : 'text-red-400'}`}>{safe(metrics.gt_score, 0).toFixed(4)}</span>
            </div>
            {metrics.signal_quality?.overall_ic && (
              <>
                <div className="flex justify-between items-center">
                  <span className="text-[11px] text-zinc-400 font-mono">Rank IC</span>
                  <span className="text-[11px] font-mono tabular-nums" style={{color: metrics.signal_quality.overall_ic.color || '#888'}}>{safe(metrics.signal_quality.overall_ic.ic, 0).toFixed(4)} ({metrics.signal_quality.overall_ic.quality})</span>
                </div>
                {metrics.signal_quality?.decay_diagnostic && (
                  <div className="flex justify-between items-center">
                    <span className="text-[11px] text-zinc-400 font-mono">IC Trend</span>
                    <span className="text-[11px] font-mono tabular-nums" style={{color: metrics.signal_quality.decay_diagnostic.color || '#888'}}>
                      {metrics.signal_quality.decay_diagnostic.trend === 'strengthening' && '📈'}
                      {metrics.signal_quality.decay_diagnostic.trend === 'stable' && '➡️'}
                      {metrics.signal_quality.decay_diagnostic.trend === 'mild_decay' && '📉'}
                      {metrics.signal_quality.decay_diagnostic.trend === 'severe_decay' && '🔴'}
                      {' '}{metrics.signal_quality.decay_diagnostic.trend}
                    </span>
                  </div>
                )}
              </>
            )}
          </div>
        </div>

        <div className="hex-card rounded-lg p-4 space-y-4">
          <HexSectionHeader label="Trade Details" />
          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Avg Trade</span>
              <span className={`text-[11px] font-mono tabular-nums ${avgTrade >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>${avgTrade.toFixed(2)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Avg Win</span>
              <span className="text-[11px] font-mono tabular-nums text-emerald-400">${avgWin.toFixed(2)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[11px] text-zinc-400 font-mono">Avg Loss</span>
              <span className="text-[11px] font-mono tabular-nums text-red-400">${avgLoss.toFixed(2)}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Warnings */}
      {warnings.length > 0 && (
        <div className="hex-card rounded-lg p-4">
          <HexSectionHeader label="Execution Warnings" />
          <div className="max-h-32 overflow-y-auto custom-scrollbar space-y-1">
            {warnings.map((w: string, i: number) => (
              <div key={i} className="text-[10px] font-mono text-amber-500/80 leading-relaxed flex gap-2">
                <span className="text-amber-500/40 select-none">⬡</span>
                <span>{w}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Trade Log */}
      {trades.length > 0 && (
        <div className="hex-card rounded-lg p-4">
          <HexSectionHeader label={`Trade Ledger (${trades.length} trades)`} />
          <div className="overflow-x-auto">
            <table className="w-full text-[10px] font-mono">
              <thead>
                <tr className="text-zinc-500 uppercase tracking-wider border-b border-white/5">
                  <th className="py-2 px-2 text-left">#</th>
                  <th className="py-2 px-2 text-left">Side</th>
                  <th className="py-2 px-2 text-right">Entry</th>
                  <th className="py-2 px-2 text-right">Exit</th>
                  <th className="py-2 px-2 text-right">Size</th>
                  <th className="py-2 px-2 text-right">PnL</th>
                  <th className="py-2 px-2 text-right">PnL %</th>
                  <th className="py-2 px-2 text-right">Fees</th>
                </tr>
              </thead>
              <tbody>
                {displayedTrades.map((t: any, i: number) => (
                  <tr key={i} className="border-b border-white/[0.02] hover:bg-cyan-500/[0.03] transition-colors">
                    <td className="py-1.5 px-2 text-zinc-600">{i + 1}</td>
                    <td className={`py-1.5 px-2 font-bold tracking-wider ${t.side === 'long' ? 'text-emerald-500' : 'text-red-500'}`}>
                      {t.side?.toUpperCase()}
                    </td>
                    <td className="py-1.5 px-2 text-right tabular-nums text-zinc-300">${safe(t.entry_price).toFixed(2)}</td>
                    <td className="py-1.5 px-2 text-right tabular-nums text-zinc-300">${safe(t.exit_price).toFixed(2)}</td>
                    <td className="py-1.5 px-2 text-right tabular-nums text-zinc-400">{safe(t.size).toFixed(6)}</td>
                    <td className={`py-1.5 px-2 text-right tabular-nums font-bold ${safe(t.pnl) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      ${safe(t.pnl).toFixed(2)}
                    </td>
                    <td className={`py-1.5 px-2 text-right tabular-nums ${safe(t.pnl_pct) >= 0 ? 'text-emerald-400/70' : 'text-red-400/70'}`}>
                      {(safe(t.pnl_pct) * 100).toFixed(2)}%
                    </td>
                    <td className="py-1.5 px-2 text-right tabular-nums text-zinc-500">${safe(t.fee_paid).toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {trades.length > 15 && (
            <button
              onClick={() => setShowAllTrades(!showAllTrades)}
              className="mt-3 w-full flex items-center justify-center gap-2 text-[9px] text-cyan-500/60 hover:text-cyan-400 font-sci-fi tracking-widest uppercase transition-colors py-1.5"
            >
              {showAllTrades ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
              {showAllTrades ? 'COLLAPSE' : `SHOW ALL ${trades.length} TRADES`}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
