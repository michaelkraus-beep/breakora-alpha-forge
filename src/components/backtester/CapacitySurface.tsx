import React, { useEffect, useState } from 'react';
import Plot from 'react-plotly.js';
import { Loader2, HelpCircle } from 'lucide-react';

const HexSectionHeader = ({ label, slug }: { label: string, slug?: string }) => (
  <div className="flex items-center justify-between mb-3 border-b border-white/5 pb-2">
    <div className="flex items-center gap-2">
      <div className="w-1.5 h-1.5 rotate-45 border border-cyan-500/50 bg-cyan-500/20 shadow-[0_0_8px_rgba(34,211,238,0.3)]"></div>
      <h3 className="text-[10px] font-sci-fi tracking-[0.2em] text-zinc-300">{label}</h3>
    </div>
    {slug && (
      <button className="text-zinc-600 hover:text-cyan-400 transition-colors" title="View Wiki Article">
        <HelpCircle size={12} />
      </button>
    )}
  </div>
);
interface CapacitySurfaceProps {
  config: any;
}

export const CapacitySurface: React.FC<CapacitySurfaceProps> = ({ config }) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!config || !config.symbol) return;

    const fetchSurfaceData = async () => {
      setLoading(true);
      setError(null);
      try {
        const payload = {
          ...config,
          param_x_name: 'fast_period',
          param_x_min: 5,
          param_x_max: 25,
          param_y_name: 'slow_period',
          param_y_min: 30,
          param_y_max: 70,
          grid_size: 15
        };

        const response = await fetch(`/api/backtester/capacity-surface`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        if (!response.ok) {
          throw new Error('Failed to fetch capacity surface data');
        }
        const json = await response.json();
        setData(json);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchSurfaceData();
  }, [config]);

  if (loading) {
    return (
      <div className="hex-card rounded-lg p-4 flex flex-col items-center justify-center min-h-[400px]">
        <Loader2 className="w-8 h-8 text-cyan-400 animate-spin mb-4" />
        <span className="text-zinc-400 font-mono text-sm uppercase">Calculating Orbital Mesh...</span>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="hex-card rounded-lg p-4 min-h-[400px] flex flex-col items-center justify-center">
        <span className="text-red-400 font-mono text-sm bg-red-900/20 px-3 py-1 rounded">
          {error || "Surface generation failed."}
        </span>
      </div>
    );
  }

  return (
    <div className="hex-card rounded-lg p-4 h-full flex flex-col">
      <HexSectionHeader label="PARAMETER CAPACITY SURFACE" slug="capacity-surface-3d" />
      <p className="text-zinc-400 text-xs mb-4 font-mono">
        Visualizing strategy robustness. Look for broad plateau regions vs sharp fragile ridges.
      </p>

      <div className="flex-1 w-full relative min-h-[400px] bg-zinc-950 rounded border border-zinc-800 flex items-center justify-center overflow-hidden">
        <Plot
          data={[
            {
              z: data.z_matrix, // 2D array of GT-Scores / Sharpe
              x: data.x_params, // 1D array of Param X values
              y: data.y_params, // 1D array of Param Y values
              type: 'surface',
              colorscale: [
                ['0.0', 'rgb(9, 9, 11)'],     // zinc-950
                ['0.3', 'rgb(63, 63, 70)'],   // zinc-700
                ['0.6', 'rgb(147, 51, 234)'], // purple-600
                ['0.8', 'rgb(6, 182, 212)'],  // cyan-500
                ['1.0', 'rgb(34, 211, 238)']  // cyan-400
              ],
              showscale: true,
              colorbar: { 
                title: { text: 'Robustness', font: { color: '#a1a1aa' } }, 
                tickfont: { color: '#a1a1aa' },
                thickness: 10
              }
            }
          ]}
          layout={{
            autosize: true,
            margin: { l: 0, r: 0, b: 0, t: 0 },
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent',
            scene: {
              xaxis: { 
                title: { text: data.x_label || 'Param X', font: { color: '#a1a1aa', family: 'monospace' } },
                gridcolor: '#27272a', zerolinecolor: '#27272a', tickfont: { color: '#71717a' }
              },
              yaxis: { 
                title: { text: data.y_label || 'Param Y', font: { color: '#a1a1aa', family: 'monospace' } },
                gridcolor: '#27272a', zerolinecolor: '#27272a', tickfont: { color: '#71717a' }
              },
              zaxis: { 
                title: { text: 'Score', font: { color: '#a1a1aa', family: 'monospace' } },
                gridcolor: '#27272a', zerolinecolor: '#27272a', tickfont: { color: '#71717a' } 
              },
              camera: {
                eye: { x: 1.5, y: 1.5, z: 1.2 }
              }
            }
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={{ displayModeBar: false }}
        />
      </div>
    </div>
  );
};
