import React, { useState, useCallback } from 'react';
import { Layout, Model, TabNode, IJsonModel, Actions } from 'flexlayout-react';
import 'flexlayout-react/style/dark.css';

import { LeaderboardPanel } from './AlphaForge/LeaderboardPanel';
import { GenomeInspector } from './AlphaForge/GenomeInspector';
import { EvolutionConsole } from './AlphaForge/EvolutionConsole';
import { EvolutionConfigPanel } from './AlphaForge/EvolutionConfigPanel';
import { Hexagon, Activity, Dna } from 'lucide-react';
import { ContextualHelp } from '../dashboard/ContextualHelp';

const DEFAULT_LAYOUT: IJsonModel = {
  global: {
    tabEnableClose: false,
    tabEnableRename: false,
    tabEnablePopout: false,
    tabSetEnableMaximize: true,
    tabSetEnableTabStrip: true,
    tabSetEnableDrop: false,
    splitterSize: 1,
    tabSetTabLocation: "top",
  },
  layout: {
    type: "row",
    weight: 100,
    children: [
      {
        type: "tabset",
        weight: 60,
        id: "main-panel",
        children: [
          { type: "tab", name: "CONFIGURATION", component: "config", id: "config-tab" },
          { type: "tab", name: "LEADERBOARD", component: "leaderboard", id: "leaderboard-tab" },
          { type: "tab", name: "EVOLUTION CONSOLE", component: "console", id: "console-tab" }
        ]
      },
      {
        type: "tabset",
        weight: 40,
        id: "inspector-panel",
        children: [{ type: "tab", name: "GENOME INSPECTOR", component: "inspector", id: "inspector-tab" }]
      }
    ]
  }
};

export function AlphaForgeWorkspace() {
  const [model] = useState<Model>(() => Model.fromJson(DEFAULT_LAYOUT));
  const [selectedGenomeId, setSelectedGenomeId] = useState<string | null>(null);
  const [activeRunId, setActiveRunId] = useState<string | null>(null);

  const handleEvolutionTrigger = async (config: any) => {
    try {
      const res = await fetch('/api/evolution/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      if (res.ok) {
        const data = await res.json();
        setActiveRunId(data.run_id);
        // FORCE SWITCH TO CONSOLE
        model.doAction(Actions.selectTab("console-tab"));
      } else {
        const err = await res.json();
        alert(`Failed to start evolution: ${err.detail || 'Unknown error'}`);
      }
    } catch (e: any) {
      console.error("Evolution trigger error:", e);
      alert(`Critical Connection Error: ${e.message}`);
    }
  };

  const factory = useCallback((node: TabNode) => {
    const component = node.getComponent();
    switch (component) {
      case "leaderboard":
        return <LeaderboardPanel onSelectGenome={setSelectedGenomeId} selectedGenomeId={selectedGenomeId} />;
      case "console":
        return <EvolutionConsole activeRunId={activeRunId} />;
      case "config":
        return <EvolutionConfigPanel onTrigger={handleEvolutionTrigger} isBusy={!!activeRunId} />;
      case "inspector":
        return <GenomeInspector genomeId={selectedGenomeId} />;
      default:
        return <div>Unknown</div>;
    }
  }, [selectedGenomeId, activeRunId]);

  return (
    <div className="h-full w-full bg-zinc-950 flex flex-col overflow-hidden honeycomb-bg">
      <div className="flex items-center justify-between px-6 py-4 border-b border-white/5 bg-black/40 backdrop-blur-md z-10 shrink-0">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/20">
            <Dna className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-widest uppercase font-orbitron drop-shadow-[0_0_15px_rgba(34,211,238,0.3)] flex items-center gap-3">
              ALPHA FORGE <span className="text-cyan-500 font-light">AUTONOMOUS GP SERVER</span>
              <ContextualHelp slug="alpha-forge-autonomous-gp" size={18} className="translate-y-[1px]" />
            </h1>
          </div>
        </div>
        <div className="flex items-center space-x-3">
          <div className="px-3 py-1 rounded bg-zinc-900 border border-white/10 text-xs font-mono text-zinc-400 uppercase flex items-center space-x-2">
            <div className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse" />
            <span>Engines Active</span>
          </div>
        </div>
      </div>

      <div className="flex-1 relative min-h-0">
        <Layout 
          model={model} 
          factory={factory} 
        />
      </div>
      <style>{`
        .flexlayout__layout { position: absolute; left: 0; top: 0; right: 0; bottom: 0; overflow: hidden; background: transparent; }
        .flexlayout__tabset { background: rgba(9,9,11,0.5); border: 1px solid rgba(255,255,255,0.05); }
        .flexlayout__tabset_header { background: rgba(24,24,27,0.95) !important; border-bottom: 1px solid rgba(255,255,255,0.05) !important; height: 34px !important; }
        .flexlayout__tab_button { background: transparent !important; color: #71717a !important; font-family: 'Orbitron', sans-serif !important; font-size: 9px !important; letter-spacing: 0.12em !important; padding: 0px 18px !important; border-right: 1px solid rgba(255,255,255,0.05) !important; transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important; display: flex !important; align-items: center !important; text-transform: uppercase; clip-path: polygon(8% 0%, 92% 0%, 100% 50%, 92% 100%, 8% 100%, 0% 50%); }
        .flexlayout__tab_button:hover { color: #22d3ee !important; background: rgba(34, 211, 238, 0.06) !important; }
        .flexlayout__tab_button--selected { background: rgba(34, 211, 238, 0.1) !important; color: #22d3ee !important; border-bottom: 2px solid #22d3ee !important; text-shadow: 0 0 10px rgba(34,211,238,0.5); }
        .flexlayout__splitter { background-color: #0c0c0e !important; }
        .flexlayout__splitter:hover { background-color: #22d3ee44 !important; }
      `}</style>
    </div>
  );
}
