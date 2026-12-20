import React, { useState } from 'react';
import { Play, ShieldCheck, AlertTriangle, Cpu, Layers } from 'lucide-react';
import { ChannelParameters } from '../types/quantum';
import { runThreeParamQaoa, runSyndromeDecode } from '../services/api';

interface Props {
  parameters: ChannelParameters;
}

export const ThreeParamSyndromePanel: React.FC<Props> = ({ parameters }) => {
  const [phase1, setPhase1] = useState<any | null>(null);
  const [syndrome, setSyndrome] = useState<any | null>(null);
  const [loadingP1, setLoadingP1] = useState(false);
  const [loadingSyn, setLoadingSyn] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [numBlocks, setNumBlocks] = useState(12);
  const [layers, setLayers] = useState(2);

  const handleRunPhase1 = async () => {
    setLoadingP1(true);
    setError(null);
    try {
      const res = await runThreeParamQaoa({
        parameters,
        layers,
        shots: 512,
        final_shots: 1024,
        max_iterations: 40,
        restarts: 1,
        seed: 7,
        cvar_alpha: 0.25,
      });
      setPhase1(res);
    } catch (err: any) {
      setError(err.message || 'Failed to run 3-parameter QAOA');
    } finally {
      setLoadingP1(false);
    }
  };

  const handleRunSyndrome = async () => {
    setLoadingSyn(true);
    setError(null);
    try {
      const selected: [number, number, number] =
        phase1?.methods?.find((m: any) => m.method === 'qaoa_best_sampled_by_qubo_energy')?.config_indices ||
        phase1?.methods?.[0]?.config_indices ||
        [1, 1, 1];
      const res = await runSyndromeDecode({
        parameters,
        config_indices: selected,
        num_blocks: numBlocks,
        layers: 1,
        shots: 512,
        final_shots: 1024,
        max_iterations: 30,
        seed: 11,
        skip_zero_syndrome: true,
      });
      setSyndrome(res);
    } catch (err: any) {
      setError(err.message || 'Failed to run syndrome decoding');
    } finally {
      setLoadingSyn(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-5">
      <div className="flex flex-col gap-4">
        <div>
          <h2 className="text-base font-bold text-slate-900">
            Try Quantum Optimizer &amp; Error Correction
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Step 1 finds the best 3-parameter link setup (Beam Divergence, Pointing Mode, Gate Width — 27 choices on 9 qubits). Step 2 tests Hamming(7,4) error correction using public (H, d) only.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div className="rounded-xl bg-slate-50 p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-bold text-slate-900">Step 1: Find Best Settings (9-Qubit QAOA)</div>
              <div className="text-[11px] text-slate-500">Compare Classical vs Qiskit QAOA</div>
            </div>
            <div className="flex items-center gap-2">
              <label className="flex items-center gap-1.5 text-xs text-slate-600 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5">
                <span>p =</span>
                <select
                  value={layers}
                  onChange={(e) => setLayers(Number(e.target.value))}
                  className="bg-transparent font-mono font-bold text-slate-800 outline-none"
                >
                  {[1, 2, 3].map((v) => (
                    <option key={v} value={v}>{v}</option>
                  ))}
                </select>
              </label>
              <button
                onClick={handleRunPhase1}
                disabled={loadingP1}
                className="px-4 py-2 rounded-xl text-xs font-semibold bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white flex items-center gap-1.5 transition-colors cursor-pointer"
              >
                <Cpu className="w-3.5 h-3.5" />
                <span>{loadingP1 ? 'Running...' : 'Run 3-Param QAOA'}</span>
              </button>
            </div>
          </div>

          <div className="rounded-xl bg-slate-50 p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-bold text-slate-900">Step 2: Fix Key Errors (Hamming 7,4)</div>
              <div className="text-[11px] text-slate-500">Classical min-weight vs QAOA decoder</div>
            </div>
            <div className="flex items-center gap-2">
              <label className="flex items-center gap-1.5 text-xs text-slate-600 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5">
                <span>Blocks:</span>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={numBlocks}
                  onChange={(e) => setNumBlocks(Math.max(1, Math.min(50, Number(e.target.value) || 1)))}
                  className="w-10 bg-transparent font-mono font-bold text-slate-800 outline-none"
                />
              </label>
              <button
                onClick={handleRunSyndrome}
                disabled={loadingSyn}
                className="px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-900 disabled:opacity-50 text-white flex items-center gap-1.5 transition-colors cursor-pointer"
              >
                <Play className="w-3.5 h-3.5" />
                <span>{loadingSyn ? 'Decoding...' : 'Run Error Decoder'}</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-xl px-4 py-3 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {phase1 && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-600 bg-slate-50 border border-slate-200/80 rounded-xl px-3.5 py-2">
            <Layers className="w-3.5 h-3.5 text-blue-600" />
            <span>Hop 1: <strong className="font-mono">{phase1.channel_geometry.hop1_distance_km.toFixed(0)} km</strong></span>
            <span>Hop 2: <strong className="font-mono">{phase1.channel_geometry.hop2_distance_km.toFixed(1)} km</strong></span>
            <span>QUBO rank: <strong className="font-mono">{phase1.problem.qubo_model_rank}</strong></span>
            <span>Max residual: <strong className="font-mono">{phase1.problem.qubo_fit_max_abs_residual.toFixed(4)}</strong></span>
            <span>P(valid one-hot): <strong className="font-mono">{(phase1.qaoa_detail.probability_valid * 100).toFixed(1)}%</strong></span>
            <span>P(optimum): <strong className="font-mono">{(phase1.qaoa_detail.probability_on_qubo_optimum * 100).toFixed(2)}%</strong></span>
          </div>

          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-3 py-2">Method</th>
                  <th className="px-3 py-2">Selected Configuration</th>
                  <th className="px-3 py-2 text-right">Rank / 27</th>
                  <th className="px-3 py-2 text-right">QBER %</th>
                  <th className="px-3 py-2 text-right">SKR (bps)</th>
                  <th className="px-3 py-2 text-right">Time (s)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {phase1.methods.map((row: any) => (
                  <tr key={row.method} className={row.found_true_optimum ? 'bg-emerald-50/40' : ''}>
                    <td className="px-3 py-2 font-mono text-[11px] text-slate-800">{row.method}</td>
                    <td className="px-3 py-2 font-medium text-slate-900">
                      {row.selected_config ?? 'No valid state measured'}
                    </td>
                    <td className="px-3 py-2 text-right font-mono">{row.rank_among_27 ?? '—'}</td>
                    <td className="px-3 py-2 text-right font-mono">
                      {row.qber_percent != null ? row.qber_percent.toFixed(2) : '—'}
                    </td>
                    <td className="px-3 py-2 text-right font-mono">
                      {row.skr_bps != null ? row.skr_bps.toFixed(1) : '—'}
                    </td>
                    <td className="px-3 py-2 text-right font-mono">{row.execution_time_s.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-[11px] text-slate-500">{phase1.problem.note}</p>
        </div>
      )}

      {syndrome && (
        <div className="space-y-3 pt-2 border-t border-slate-100">
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-700">
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
            <span>Config: <strong>{syndrome.configuration}</strong></span>
            <span>Blocks: <strong className="font-mono">{syndrome.num_blocks} × {syndrome.block_length} bits</strong></span>
            <span>Analytic QBER: <strong className="font-mono">{(syndrome.analytic_qber * 100).toFixed(2)}%</strong></span>
            <span>Sampled Initial QBER: <strong className="font-mono">{(syndrome.initial_qber * 100).toFixed(2)}%</strong></span>
          </div>
          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-3 py-2">Decoder</th>
                  <th className="px-3 py-2 text-right">Decoded QBER %</th>
                  <th className="px-3 py-2 text-right">Block Success</th>
                  <th className="px-3 py-2 text-right">Corrected</th>
                  <th className="px-3 py-2 text-right">Wrong Flips</th>
                  <th className="px-3 py-2 text-right">QAOA Circuits</th>
                  <th className="px-3 py-2 text-right">Leakage (bits)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {Object.entries(syndrome.methods).map(([name, m]: [string, any]) => (
                  <tr key={name}>
                    <td className="px-3 py-2 font-mono text-[11px] text-slate-800">{name}</td>
                    <td className="px-3 py-2 text-right font-mono">{(m.decoded_qber * 100).toFixed(2)}</td>
                    <td className="px-3 py-2 text-right font-mono">{(m.decoding_success_rate * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2 text-right font-mono">{m.corrected_bits}</td>
                    <td className="px-3 py-2 text-right font-mono">{m.incorrectly_corrected_bits}</td>
                    <td className="px-3 py-2 text-right font-mono">{m.quantum_circuits_executed ?? '—'}</td>
                    <td className="px-3 py-2 text-right font-mono">{m.syndrome_leakage_bits_total}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
