import React, { useState } from 'react';
import { Play, RefreshCw, ShieldCheck, ShieldAlert, Radio, Cloud, ArrowRight, Binary } from 'lucide-react';
import { runQuantumLabSimulation } from '../../services/api';
import type { ChannelParameters, QuantumLabResult } from '../../types/quantum';

interface Props {
  parameters: ChannelParameters;
}

type SessionPreset = 'leo_hap' | 'hap_ground' | 'full_relay';

const SESSION_META: Record<SessionPreset, { label: string; subtitle: string; distanceKm: (p: ChannelParameters) => number; hasRelay: boolean }> = {
  leo_hap: {
    label: 'LEO–HAP Session',
    subtitle: 'Upper-stratosphere link (LEO → HAP)',
    distanceKm: (p) => Math.max(100, p.satellite_altitude - p.relay_altitude),
    hasRelay: true,
  },
  hap_ground: {
    label: 'HAP–Ground Session',
    subtitle: 'Tropospheric downlink (HAP → Ground)',
    distanceKm: (p) => Math.max(50, p.relay_altitude * 2.5),
    hasRelay: false,
  },
  full_relay: {
    label: 'Full LEO–HAP–Ground',
    subtitle: 'Combined trusted-relay BB84 session',
    distanceKm: (p) => p.satellite_altitude,
    hasRelay: true,
  },
};

export const Bb84PrepareMeasurePanel: React.FC<Props> = ({ parameters }) => {
  const [session, setSession] = useState<SessionPreset>('leo_hap');
  const [numBits, setNumBits] = useState<number>(Math.min(20000, Math.max(1000, parameters.num_bits || 10000)));
  const [eveEnabled, setEveEnabled] = useState<boolean>(false);
  const [result, setResult] = useState<QuantumLabResult | null>(null);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const runSession = async (preset: SessionPreset = session) => {
    setSession(preset);
    setIsRunning(true);
    setError(null);
    const meta = SESSION_META[preset];
    try {
      const res = await runQuantumLabSimulation({
        satellite: 'micius',
        distance_km: meta.distanceKm(parameters),
        num_bits: numBits,
        eavesdropping_enabled: eveEnabled,
        eavesdropping_probability: eveEnabled ? 0.25 : 0.0,
        attack_type: 'intercept_resend',
        channel_noise: parameters.optical_error_rate ?? 0.02,
        turbulence: parameters.turbulence_level === 'high' || parameters.turbulence_level === 'low' ? parameters.turbulence_level : 'moderate',
        pointing_error: parameters.pointing_error ?? 5.0,
        detector_efficiency: parameters.detector_efficiency ?? 0.8,
        fec_efficiency: parameters.fec_efficiency ?? 1.16,
        has_relay: meta.hasRelay,
        relay_altitude_km: parameters.relay_altitude ?? 20.0,
        relay_efficiency: parameters.relay_efficiency ?? 0.85,
        relay_aperture_m: parameters.relay_aperture ?? 0.35,
        dark_count_rate: parameters.dark_count_rate ?? 1e-6,
        background_noise: parameters.background_noise ?? 1e-6,
        monte_carlo_runs: 100,
        include_charts: false,
        data_source_mode: 'manual',
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Failed to run BB84 prepare-and-measure session');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-6 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-2.5 py-0.5 rounded-full border border-sky-200">
            Group 1 · Discrete BB84 Prepare-and-Measure
          </span>
          <h2 className="text-sm font-bold text-slate-900 mt-1.5 flex items-center gap-1.5">
            <Binary className="w-4 h-4 text-sky-600" />
            LEO–HAP &amp; HAP–Ground BB84 Sessions
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Runs the existing <code className="font-mono text-slate-700">/api/quantum-simulation/run</code> BB84 engine: quantum-state preparation, channel transmission, basis selection, measurement, QBER, and SKR.
          </p>
        </div>

        <button
          type="button"
          onClick={() => runSession(session)}
          disabled={isRunning}
          className="px-4 py-2 rounded-xl text-xs font-bold bg-sky-600 hover:bg-sky-700 text-white shadow-xs disabled:opacity-50 flex items-center gap-1.5 cursor-pointer self-start sm:self-auto whitespace-nowrap"
        >
          {isRunning ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5 fill-current" />}
          Run BB84 Session
        </button>
      </div>

      {/* Session Tabs & Quick Toggles */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <div className="flex flex-wrap items-center gap-2">
          {(['leo_hap', 'hap_ground', 'full_relay'] as SessionPreset[]).map((key) => {
            const meta = SESSION_META[key];
            const active = session === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => runSession(key)}
                disabled={isRunning}
                className={`px-3 py-1.5 rounded-xl border text-xs font-semibold flex items-center gap-1.5 cursor-pointer transition-all ${
                  active
                    ? 'bg-sky-50 border-sky-400 text-sky-800 shadow-xs'
                    : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                }`}
              >
                {key === 'leo_hap' ? <Radio className="w-3.5 h-3.5" /> : key === 'hap_ground' ? <Cloud className="w-3.5 h-3.5" /> : <ArrowRight className="w-3.5 h-3.5" />}
                <span>{meta.label}</span>
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-3 text-xs">
          <label className="flex items-center gap-1.5 text-slate-600 font-medium">
            <span>Pulses</span>
            <select
              value={numBits}
              onChange={(e) => setNumBits(Number(e.target.value))}
              className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-mono font-semibold text-slate-800"
            >
              {[1000, 5000, 10000, 20000].map((n) => (
                <option key={n} value={n}>{n.toLocaleString()}</option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-700 font-medium">
            <input
              type="checkbox"
              checked={eveEnabled}
              onChange={(e) => setEveEnabled(e.target.checked)}
              className="rounded accent-rose-600"
            />
            <span>Eve Intercept</span>
          </label>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {result && (
        <div className="space-y-4 pt-2 border-t border-slate-100">
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
              <div className="text-slate-500">Sent / Detected</div>
              <div className="font-mono font-bold text-slate-900 mt-0.5">
                {result.bits_sent.toLocaleString()} / {result.detections.toLocaleString()}
              </div>
            </div>
            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
              <div className="text-slate-500">Sifted Bits</div>
              <div className="font-mono font-bold text-sky-700 mt-0.5">
                {result.sifted_bits.toLocaleString()}
              </div>
            </div>
            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
              <div className="text-slate-500">QBER</div>
              <div className={`font-mono font-bold mt-0.5 ${result.qber_percent < 11 ? 'text-emerald-700' : 'text-rose-700'}`}>
                {result.qber_percent.toFixed(2)}%
              </div>
            </div>
            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
              <div className="text-slate-500">Est. SKR</div>
              <div className="font-mono font-bold text-slate-900 mt-0.5">
                {Math.round(result.estimated_skr).toLocaleString()} bps
              </div>
            </div>
            <div className={`rounded-xl border p-3 flex items-center gap-1.5 font-bold ${
              result.is_secure
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-rose-50 border-rose-200 text-rose-800'
            }`}>
              {result.is_secure ? <ShieldCheck className="w-4 h-4 shrink-0" /> : <ShieldAlert className="w-4 h-4 shrink-0" />}
              <span className="truncate">{result.is_secure ? 'Secure' : 'Abort'}</span>
            </div>
          </div>

          {result.bit_samples && result.bit_samples.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full text-[11px] font-mono">
                <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-1.5 px-2.5 text-left">#</th>
                    <th className="py-1.5 px-2.5 text-center">Alice Bit</th>
                    <th className="py-1.5 px-2.5 text-center">Alice Basis</th>
                    <th className="py-1.5 px-2.5 text-center">Prepared State</th>
                    <th className="py-1.5 px-2.5 text-center">Bob Basis</th>
                    <th className="py-1.5 px-2.5 text-center">Bob Bit</th>
                    <th className="py-1.5 px-2.5 text-center">Match</th>
                    <th className="py-1.5 px-2.5 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.bit_samples.slice(0, 8).map((row) => {
                    const preparedState =
                      row.alice_basis === 'Z'
                        ? row.alice_bit === 0 ? '|0⟩' : '|1⟩'
                        : row.alice_bit === 0 ? '|+⟩' : '|−⟩';
                    return (
                      <tr key={row.index}>
                        <td className="py-1.5 px-2.5 text-slate-500">{row.index}</td>
                        <td className="py-1.5 px-2.5 text-center font-bold text-slate-800">{row.alice_bit}</td>
                        <td className="py-1.5 px-2.5 text-center text-sky-700">{row.alice_basis}</td>
                        <td className="py-1.5 px-2.5 text-center font-semibold text-violet-700">{preparedState}</td>
                        <td className="py-1.5 px-2.5 text-center text-indigo-700">{row.bob_basis}</td>
                        <td className="py-1.5 px-2.5 text-center font-bold text-slate-800">{row.bob_bit ?? '—'}</td>
                        <td className="py-1.5 px-2.5 text-center">{row.basis_matched ? '✓' : '·'}</td>
                        <td className="py-1.5 px-2.5 text-center">
                          {!row.detected ? (
                            <span className="text-slate-400">Lost</span>
                          ) : !row.basis_matched ? (
                            <span className="text-slate-500">Discarded</span>
                          ) : row.is_error ? (
                            <span className="text-rose-700 font-bold">
                              Error{row.intercepted ? ' (Eve)' : ''}
                            </span>
                          ) : (
                            <span className="text-emerald-700 font-bold">
                              Kept{row.intercepted ? ' (Eve)' : ''}
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
