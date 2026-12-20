import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  ReferenceLine,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { Info, Play, ShieldCheck, AlertTriangle, Radio } from 'lucide-react';
import type { EntanglementConfig, SatelliteEntanglementResponse } from '../../types/entanglement';

interface Props {
  data: SatelliteEntanglementResponse;
  config: EntanglementConfig;
  satellites: Array<{ id: string; name: string; altitude_km: number; norad_id: number }>;
  onChangeConfig: (patch: Partial<EntanglementConfig>) => void;
  onRunSatellite: () => void;
  isLoading: boolean;
  compact?: boolean;
}

export const SatelliteTopologySvg: React.FC<{ hasRelay: boolean; leoAlt: number; hapAlt: number }> = ({
  hasRelay,
  leoAlt,
  hapAlt,
}) => (
  <svg viewBox="0 0 460 155" className="w-full h-auto" role="img" aria-label="LEO to HAP to Ground entanglement distribution">
    <defs>
      <linearGradient id="earthGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.45" />
        <stop offset="100%" stopColor="#0284c7" stopOpacity="0.92" />
      </linearGradient>
      <marker id="arrowViolet" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8 Z" fill="#7c3aed" />
      </marker>
    </defs>

    {/* Earth horizon arc */}
    <ellipse cx="230" cy="235" rx="310" ry="120" fill="url(#earthGrad)" />
    <ellipse cx="230" cy="235" rx="310" ry="120" fill="none" stroke="#0ea5e9" strokeWidth="1.5" strokeOpacity="0.5" />

    {/* Connecting beams */}
    {hasRelay ? (
      <>
        <line x1="112" y1="54" x2="188" y2="54" stroke="#7c3aed" strokeWidth="2.8" markerEnd="url(#arrowViolet)" />
        <line x1="272" y1="54" x2="348" y2="54" stroke="#7c3aed" strokeWidth="2.8" markerEnd="url(#arrowViolet)" />
      </>
    ) : (
      <path d="M 112 54 Q 230 12 348 54" fill="none" stroke="#d97706" strokeWidth="2.6" strokeDasharray="6 4" markerEnd="url(#arrowViolet)" />
    )}

    {/* LEO Satellite Node */}
    <g transform="translate(65, 54)">
      {/* Solar panels */}
      <rect x="-38" y="-9" width="22" height="18" rx="2" fill="#0369a1" stroke="#0c4a6e" strokeWidth="1.2" />
      <rect x="16" y="-9" width="22" height="18" rx="2" fill="#0369a1" stroke="#0c4a6e" strokeWidth="1.2" />
      <line x1="-27" y1="-9" x2="-27" y2="9" stroke="#7dd3fc" strokeWidth="0.9" />
      <line x1="27" y1="-9" x2="27" y2="9" stroke="#7dd3fc" strokeWidth="0.9" />
      {/* Bus */}
      <rect x="-15" y="-12" width="30" height="24" rx="4" fill="#cbd5e1" stroke="#334155" strokeWidth="1.6" />
      <circle cx="0" cy="0" r="4.5" fill="#7c3aed" />
      <text x="0" y="34" textAnchor="middle" fontSize="11.5" fontWeight="800" fill="#0f172a">LEO ({Math.round(leoAlt)} km)</text>
      <text x="0" y="48" textAnchor="middle" fontSize="9.5" fill="#334155">(Entangled Pair Source)</text>
    </g>

    {/* HAP Relay Node */}
    <g transform="translate(230, 54)" opacity={hasRelay ? 1 : 0.3}>
      <ellipse cx="0" cy="0" rx="33" ry="15" fill="#38bdf8" stroke="#0c4a6e" strokeWidth="1.6" />
      <polygon points="31,-5 41,-11 41,11 31,5" fill="#0284c7" stroke="#0c4a6e" strokeWidth="1.2" />
      <rect x="-9" y="13" width="18" height="7" rx="2" fill="#e2e8f0" stroke="#334155" strokeWidth="1.2" />
      <text x="0" y="37" textAnchor="middle" fontSize="11.5" fontWeight="800" fill="#0f172a">
        {hasRelay ? `HAP (${Math.round(hapAlt)} km)` : 'HAP Bypassed'}
      </text>
      <text x="0" y="51" textAnchor="middle" fontSize="9.5" fill="#334155">
        {hasRelay ? '(Relay / Distribution)' : '(Direct Downlink)'}
      </text>
    </g>

    {/* Ground Station Node */}
    <g transform="translate(395, 54)">
      {/* Base */}
      <rect x="-12" y="12" width="24" height="10" rx="2" fill="#e2e8f0" stroke="#334155" strokeWidth="1.4" />
      {/* Pedestal */}
      <line x1="0" y1="2" x2="0" y2="12" stroke="#334155" strokeWidth="2.5" />
      {/* Dish */}
      <path d="M -20 -8 A 22 22 0 0 0 18 10 Z" fill="#f8fafc" stroke="#334155" strokeWidth="1.8" transform="rotate(-25)" />
      <line x1="-2" y1="-2" x2="-14" y2="-16" stroke="#334155" strokeWidth="1.5" />
      <circle cx="-15" cy="-17" r="2.6" fill="#7c3aed" />
      <text x="0" y="38" textAnchor="middle" fontSize="11.5" fontWeight="800" fill="#0f172a">Ground Station</text>
      <text x="0" y="52" textAnchor="middle" fontSize="9.5" fill="#334155">(Detection)</text>
    </g>
  </svg>
);

export const SatelliteEntanglementModule: React.FC<Props> = ({
  data,
  config,
  satellites,
  onChangeConfig,
  onRunSatellite,
  isLoading,
}) => {
  const { metrics, link_budget, architecture } = data;

  return (
    <div className="space-y-5">
      {/* Controls */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Radio className="w-4 h-4 text-violet-600" />
              Satellite Entanglement Distribution Controls ({data.ket})
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Conceptual LEO → HAP → Ground entangled-pair distribution scenario reusing existing FSO optical link-budget attenuation (independent of BB84 trusted relay).
            </p>
          </div>
          <button
            type="button"
            onClick={onRunSatellite}
            disabled={isLoading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold bg-violet-700 hover:bg-violet-800 text-white shadow-sm disabled:opacity-50 cursor-pointer self-start lg:self-auto"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            Run Satellite Scenario
          </button>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
          <label className="block">
            <span className="text-[11px] font-semibold text-slate-600 block mb-1">Satellite Preset</span>
            <select
              value={config.satellite}
              onChange={(e) => {
                const sat = satellites.find((s) => s.id === e.target.value);
                onChangeConfig({
                  satellite: e.target.value,
                  distance_km: sat ? sat.altitude_km : config.distance_km,
                });
              }}
              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-medium text-slate-800"
            >
              {(satellites.length > 0
                ? satellites
                : [{ id: 'micius', name: 'Micius LEO (500 km)', altitude_km: 500, norad_id: 41740 }]
              ).map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name.split('(')[0].trim()}
                </option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold text-slate-600 block mb-1">
              Distance ({config.distance_km} km)
            </span>
            <input
              type="range"
              min={200}
              max={1500}
              step={50}
              value={config.distance_km}
              onChange={(e) => onChangeConfig({ distance_km: Number(e.target.value) })}
              className="w-full accent-violet-600 mt-1.5 cursor-pointer"
            />
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold text-slate-600 block mb-1">HAP Relay Node</span>
            <button
              type="button"
              onClick={() => onChangeConfig({ has_relay: !config.has_relay })}
              className={`w-full py-1.5 px-2.5 rounded-lg border text-xs font-semibold cursor-pointer transition-all ${
                config.has_relay
                  ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
                  : 'bg-amber-50 text-amber-800 border-amber-300'
              }`}
            >
              {config.has_relay ? `Active (${config.relay_altitude_km} km)` : 'Direct Only'}
            </button>
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold text-slate-600 block mb-1">Turbulence</span>
            <select
              value={config.turbulence}
              onChange={(e) => onChangeConfig({ turbulence: e.target.value as 'low' | 'moderate' | 'high' })}
              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-medium text-slate-800"
            >
              <option value="low">Low</option>
              <option value="moderate">Moderate</option>
              <option value="high">High</option>
            </select>
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold text-slate-600 block mb-1">
              Pointing ({config.pointing_error_urad} μrad)
            </span>
            <input
              type="range"
              min={1}
              max={20}
              step={1}
              value={config.pointing_error_urad}
              onChange={(e) => onChangeConfig({ pointing_error_urad: Number(e.target.value) })}
              className="w-full accent-violet-600 mt-1.5 cursor-pointer"
            />
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold text-slate-600 block mb-1">
              Visibility ({config.visibility_km} km)
            </span>
            <input
              type="range"
              min={2}
              max={50}
              step={2}
              value={config.visibility_km}
              onChange={(e) => onChangeConfig({ visibility_km: Number(e.target.value) })}
              className="w-full accent-violet-600 mt-1.5 cursor-pointer"
            />
          </label>
        </div>
      </div>

      {/* Topology + Simulation Output + Notes */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h3 className="text-sm font-bold text-slate-900">
              Satellite Entanglement Distribution ({architecture.has_relay ? 'LEO – HAP – Ground' : 'Direct LEO – Ground'})
            </h3>
            <span
              className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                metrics.chsh_violated
                  ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                  : 'bg-amber-50 text-amber-800 border-amber-200'
              }`}
            >
              {metrics.chsh_violated ? <ShieldCheck className="w-3.5 h-3.5" /> : <AlertTriangle className="w-3.5 h-3.5" />}
              {metrics.chsh_violated ? 'Non-Local Correlation Preserved' : 'Below CHSH Threshold'}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-center">
            <div className="md:col-span-7 rounded-xl bg-sky-50/40 border border-slate-200/80 p-2 overflow-hidden">
              <SatelliteTopologySvg
                hasRelay={architecture.has_relay}
                leoAlt={architecture.leo_altitude_km}
                hapAlt={architecture.hap_altitude_km}
              />
            </div>

            <div className="md:col-span-5 rounded-xl bg-emerald-50/40 border border-emerald-200/80 overflow-hidden">
              <div className="bg-emerald-100/70 px-3.5 py-2 text-xs font-bold text-emerald-900 border-b border-emerald-200/70">
                Simulation Output (Qiskit Aer)
              </div>
              <table className="w-full text-xs">
                <tbody className="divide-y divide-emerald-100/90">
                  <tr>
                    <td className="px-3.5 py-2 text-slate-700 font-medium">Channel Loss (Total)</td>
                    <td className="px-3.5 py-2 text-right font-mono font-bold text-slate-900">
                      {metrics.total_loss_db.toFixed(1)} dB
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3.5 py-2 text-slate-700 font-medium">Coincidence Rate</td>
                    <td className="px-3.5 py-2 text-right font-mono font-bold text-slate-900">
                      {Math.round(metrics.coincidence_rate_cps).toLocaleString()} cps
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3.5 py-2 text-slate-700 font-medium">CHSH Value (|S|)</td>
                    <td className="px-3.5 py-2 text-right font-mono font-bold text-violet-700">
                      {metrics.chsh_s.toFixed(3)}
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3.5 py-2 text-slate-700 font-medium">Bell-State Fidelity</td>
                    <td className="px-3.5 py-2 text-right font-mono font-bold text-emerald-700">
                      {metrics.bell_state_fidelity.toFixed(3)}
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3.5 py-2 text-slate-700 font-medium">Entropy S(ρA)</td>
                    <td className="px-3.5 py-2 text-right font-mono font-bold text-slate-900">
                      {metrics.entropy_a_bits.toFixed(3)} bit
                    </td>
                  </tr>
                  <tr>
                    <td className="px-3.5 py-2 text-slate-700 font-medium">Relay Loss Savings</td>
                    <td className="px-3.5 py-2 text-right font-mono font-bold text-sky-700">
                      {link_budget.loss_savings_db.toFixed(1)} dB
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Link budget breakdown strip */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 mt-4 pt-3 border-t border-slate-100 text-center text-[11px]">
            <div className="rounded-lg bg-slate-50 border border-slate-200/70 p-2">
              <div className="text-slate-500">Geometric</div>
              <div className="font-mono font-bold text-slate-800">{link_budget.geometric_loss_db.toFixed(1)} dB</div>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200/70 p-2">
              <div className="text-slate-500">Atmospheric</div>
              <div className="font-mono font-bold text-slate-800">{link_budget.atmospheric_loss_db.toFixed(1)} dB</div>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200/70 p-2">
              <div className="text-slate-500">Pointing</div>
              <div className="font-mono font-bold text-slate-800">{link_budget.pointing_loss_db.toFixed(1)} dB</div>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200/70 p-2">
              <div className="text-slate-500">Turbulence</div>
              <div className="font-mono font-bold text-slate-800">{link_budget.turbulence_loss_db.toFixed(1)} dB</div>
            </div>
            <div className="rounded-lg bg-violet-50 border border-violet-200/70 p-2">
              <div className="text-violet-700">Relay Insertion</div>
              <div className="font-mono font-bold text-violet-900">{link_budget.relay_loss_db.toFixed(1)} dB</div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5 mb-2.5">
              <Info className="w-4 h-4 text-sky-600" />
              Notes &amp; Relay Comparison
            </h3>
            <ul className="space-y-2 text-xs text-slate-600 list-disc pl-4 leading-relaxed">
              {data.notes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-[11px] space-y-1.5">
            <div className="font-bold text-slate-800">Active vs Direct Baseline (Theory)</div>
            <div className="flex justify-between">
              <span className="text-slate-500">Direct Loss (no HAP):</span>
              <span className="font-mono font-semibold text-slate-800">{link_budget.direct_loss_db.toFixed(1)} dB</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Direct Coincidence Rate:</span>
              <span className="font-mono font-semibold text-slate-800">
                {Math.round(metrics.direct_coincidence_rate_cps).toLocaleString()} cps
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Channel Visibility (V):</span>
              <span className="font-mono font-semibold text-violet-700">{metrics.visibility.toFixed(4)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Werner Depol (p = 1 − V):</span>
              <span className="font-mono font-semibold text-amber-700">{metrics.depolarizing_error.toFixed(4)}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Distance Sweep Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Channel Loss vs Satellite Distance (HAP Relay vs Direct)
          </h3>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.distance_sweep} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="distance_km" tick={{ fontSize: 11, fill: '#475569' }} tickFormatter={(v) => `${v}`} />
                <YAxis tick={{ fontSize: 11, fill: '#475569' }} unit=" dB" />
                <Tooltip
                  labelFormatter={(l) => `Distance: ${l} km`}
                  contentStyle={{ fontSize: 11, borderRadius: 10, borderColor: '#cbd5e1' }}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="relay_loss_db" name="LEO→HAP→Ground (dB)" stroke="#7c3aed" strokeWidth={2.3} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="direct_loss_db" name="Direct LEO→Ground (dB)" stroke="#f59e0b" strokeWidth={2} strokeDasharray="5 4" dot={{ r: 2.5 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Projected CHSH |S| vs Satellite Distance
          </h3>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.distance_sweep} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="distance_km" tick={{ fontSize: 11, fill: '#475569' }} />
                <YAxis domain={[1.4, 3.0]} tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip
                  labelFormatter={(l) => `Distance: ${l} km`}
                  contentStyle={{ fontSize: 11, borderRadius: 10, borderColor: '#cbd5e1' }}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={2} stroke="#ef4444" strokeDasharray="5 4" label={{ value: 'Classical Bound (2.0)', position: 'insideBottomRight', fontSize: 10, fill: '#dc2626' }} />
                <Line type="monotone" dataKey="relay_chsh_s" name="HAP Relay |S|" stroke="#7c3aed" strokeWidth={2.3} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="direct_chsh_s" name="Direct |S|" stroke="#0ea5e9" strokeWidth={2} strokeDasharray="5 4" dot={{ r: 2.5 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
