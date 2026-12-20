import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  ReferenceLine,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  LabelList,
  Legend,
} from 'recharts';
import { ShieldCheck, AlertTriangle, RotateCcw, Sliders, TrendingUp } from 'lucide-react';
import type { ChshAnalysisResponse, EntanglementConfig } from '../../types/entanglement';

interface Props {
  data: ChshAnalysisResponse;
  config: EntanglementConfig;
  onChangeAngles: (angles: { a_deg: number; a_prime_deg: number; b_deg: number; b_prime_deg: number }) => void;
  onResetOptimalAngles: () => void;
  onRunChsh: () => void;
  isLoading: boolean;
}

const ANGLE_CHOICES = [-90, -67.5, -45, -22.5, 0, 22.5, 45, 67.5, 90, 112.5, 135];

export const ChshCorrelationModule: React.FC<Props> = ({
  data,
  config,
  onChangeAngles,
  onResetOptimalAngles,
  onRunChsh,
  isLoading,
}) => {
  const violated = data.inequality_violated;

  return (
    <div className="space-y-5">
      {/* Angle Controls Card */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Sliders className="w-4 h-4 text-violet-600" />
              CHSH Measurement Settings (Polarization Angles)
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Alice measures at angles (a, a′) and Bob at (b, b′) on Qiskit AerSimulator. Optimal Bell-violation spacing is 22.5°.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={onResetOptimalAngles}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200 cursor-pointer"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Optimal Angles
            </button>
            <button
              type="button"
              onClick={onRunChsh}
              disabled={isLoading}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-violet-700 hover:bg-violet-800 text-white shadow-xs disabled:opacity-50 cursor-pointer"
            >
              Run CHSH ({config.shots.toLocaleString()} shots)
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mt-4">
          {[
            { label: "Alice a", key: 'a_deg' as const, value: config.a_deg },
            { label: "Alice a′", key: 'a_prime_deg' as const, value: config.a_prime_deg },
            { label: "Bob b", key: 'b_deg' as const, value: config.b_deg },
            { label: "Bob b′", key: 'b_prime_deg' as const, value: config.b_prime_deg },
          ].map((ctrl) => (
            <label key={ctrl.key} className="block rounded-xl bg-slate-50 border border-slate-200/80 p-3">
              <span className="text-[11px] font-bold text-slate-600 block mb-1">{ctrl.label}</span>
              <select
                value={ctrl.value}
                onChange={(e) => {
                  const val = parseFloat(e.target.value);
                  onChangeAngles({
                    a_deg: ctrl.key === 'a_deg' ? val : config.a_deg,
                    a_prime_deg: ctrl.key === 'a_prime_deg' ? val : config.a_prime_deg,
                    b_deg: ctrl.key === 'b_deg' ? val : config.b_deg,
                    b_prime_deg: ctrl.key === 'b_prime_deg' ? val : config.b_prime_deg,
                  });
                }}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-mono font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-violet-500"
              >
                {!ANGLE_CHOICES.includes(ctrl.value) && (
                  <option value={ctrl.value}>{ctrl.value}°</option>
                )}
                {ANGLE_CHOICES.map((deg) => (
                  <option key={deg} value={deg}>
                    {deg}°
                  </option>
                ))}
              </select>
            </label>
          ))}
        </div>
      </div>

      {/* Main Correlation Table + CHSH Result + Bar Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Measurement Correlation Analysis ({data.ket})
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 text-slate-500 border-y border-slate-200">
                  <th className="py-2 px-2 text-left font-bold">Setting Pair</th>
                  <th className="py-2 px-2 text-center font-bold">Angles</th>
                  <th className="py-2 px-2 text-right font-bold">Aer E</th>
                  <th className="py-2 px-2 text-right font-bold">Theory</th>
                  <th className="py-2 px-2 text-right font-bold">±σ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {data.pairs.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70">
                    <td className="py-2.5 px-2 font-bold text-slate-800">{p.label}</td>
                    <td className="py-2.5 px-2 text-center text-[11px] text-slate-500">
                      ({p.alice_deg}°, {p.bob_deg}°)
                    </td>
                    <td className={`py-2.5 px-2 text-right font-bold ${p.correlation >= 0 ? 'text-violet-700' : 'text-sky-700'}`}>
                      {p.correlation.toFixed(3)}
                    </td>
                    <td className="py-2.5 px-2 text-right text-slate-500">
                      {p.theoretical_correlation.toFixed(3)}
                    </td>
                    <td className="py-2.5 px-2 text-right text-slate-400">
                      {p.std_error.toFixed(3)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Raw Counts Breakdown */}
          <div className="grid grid-cols-2 gap-2 mt-4">
            {data.pairs.map((p) => (
              <div key={`cnt-${p.id}`} className="rounded-lg bg-slate-50 border border-slate-200/70 p-2 text-[10.5px] font-mono">
                <div className="font-bold text-slate-700 mb-1">{p.label} counts</div>
                <div className="flex justify-between text-slate-600">
                  <span>00:{p.counts['00']}</span>
                  <span>01:{p.counts['01']}</span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>10:{p.counts['10']}</span>
                  <span>11:{p.counts['11']}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-3 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col justify-between gap-4">
          <div className="text-center">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              CHSH Result
            </span>
            <div className="mt-2 rounded-2xl bg-violet-50 border border-violet-200 py-4 px-3">
              <div className="text-3xl font-extrabold font-mono text-violet-700">
                |S| = {data.s_abs.toFixed(3)}
              </div>
              <div className="text-[11px] font-mono text-violet-600 mt-1">
                Signed S = {data.s_signed_exact.toFixed(3)} ± {data.s_std_error.toFixed(3)}
              </div>
            </div>
          </div>

          <div className="space-y-1.5 text-xs text-slate-700">
            <div className="flex justify-between">
              <span className="text-slate-500">Classical Bound:</span>
              <span className="font-mono font-bold text-slate-900">|S| ≤ {data.classical_bound.toFixed(3)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Quantum Max (2√2):</span>
              <span className="font-mono font-bold text-indigo-700">{data.quantum_maximum.toFixed(3)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Theoretical |S|:</span>
              <span className="font-mono font-semibold text-slate-800">{Math.abs(data.s_theoretical).toFixed(3)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Canonical S:</span>
              <span className="font-mono font-semibold text-slate-600">{data.s_canonical.toFixed(3)}</span>
            </div>
            <div className="text-[10.5px] font-mono text-slate-500 pt-1 border-t border-slate-100">
              Formula: {data.s_formula}
            </div>
          </div>

          <div
            className={`rounded-xl p-3 border text-xs font-semibold flex items-start gap-2 ${
              violated
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-amber-50 border-amber-200 text-amber-800'
            }`}
          >
            {violated ? (
              <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            )}
            <div>
              <div>{data.status_message}</div>
              {violated && (
                <div className="text-[10.5px] font-normal text-emerald-700 mt-0.5">
                  Margin: +{data.violation_margin.toFixed(3)} ({data.sigma_above_classical.toFixed(1)}σ above classical bound)
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            CHSH Comparison Graph
          </h3>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.comparison_bars} margin={{ top: 24, right: 12, left: -14, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 10.5, fill: '#334155', fontWeight: 600 }} interval={0} />
                <YAxis domain={[0, 3.2]} tick={{ fontSize: 10.5, fill: '#64748b' }} />
                <Tooltip
                  formatter={(v: any) => [Number(v).toFixed(3), '|S| Value']}
                  contentStyle={{ fontSize: 11, borderRadius: 10, borderColor: '#cbd5e1' }}
                />
                <ReferenceLine
                  y={2}
                  stroke="#ef4444"
                  strokeDasharray="5 4"
                  strokeWidth={1.8}
                  label={{ value: 'Classical = 2.0', position: 'insideTopRight', fill: '#dc2626', fontSize: 10 }}
                />
                <ReferenceLine
                  y={2.828}
                  stroke="#4f46e5"
                  strokeDasharray="4 4"
                  strokeWidth={1.4}
                  label={{ value: 'Tsirelson = 2.828', position: 'insideTopLeft', fill: '#4338ca', fontSize: 10 }}
                />
                <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={54}>
                  {data.comparison_bars.map((entry) => (
                    <Cell
                      key={entry.label}
                      fill={
                        entry.kind === 'classical'
                          ? '#0ea5e9'
                          : entry.kind === 'simulated'
                          ? violated ? '#7c3aed' : '#f59e0b'
                          : '#4338ca'
                      }
                    />
                  ))}
                  <LabelList
                    dataKey="value"
                    position="top"
                    formatter={(v: any) => Number(v).toFixed(3)}
                    style={{ fontSize: 11, fontWeight: 800, fill: '#0f172a' }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-500 mt-1 leading-relaxed">
            Compares the local hidden-variable bound (|S| ≤ 2.000), the Qiskit AerSimulator measurement result, and the Tsirelson quantum limit (2√2 ≈ 2.828).
          </p>
        </div>
      </div>

      {/* Angle Sweep Curve */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <TrendingUp className="w-4 h-4 text-violet-600" />
              CHSH Parameter Sweep vs Bob Basis Angle (θ)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Analytical curve for {data.ket} with a = 0°, a′ = 45°, b = θ, b′ = θ − 45° (noise p = {data.depolarizing_error.toFixed(2)}). Shaded crossings above |S| = 2 indicate Bell violation windows.
            </p>
          </div>
        </div>
        <div className="h-60 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data.angle_sweep} margin={{ top: 10, right: 20, left: -10, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="theta_deg"
                tick={{ fontSize: 11, fill: '#475569' }}
                tickFormatter={(v) => `${v}°`}
              />
              <YAxis domain={[-3.1, 3.1]} tick={{ fontSize: 11, fill: '#475569' }} />
              <Tooltip
                labelFormatter={(l) => `θ = ${l}°`}
                formatter={(v: any, name: any) => [Number(v).toFixed(3), name]}
                contentStyle={{ fontSize: 11, borderRadius: 10, borderColor: '#cbd5e1' }}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <ReferenceLine y={2} stroke="#ef4444" strokeDasharray="5 4" />
              <ReferenceLine y={-2} stroke="#ef4444" strokeDasharray="5 4" />
              <ReferenceLine y={2.828} stroke="#6366f1" strokeDasharray="3 4" />
              <ReferenceLine y={-2.828} stroke="#6366f1" strokeDasharray="3 4" />
              <Line
                type="monotone"
                dataKey="s_value"
                name="Theoretical S(θ)"
                stroke="#7c3aed"
                strokeWidth={2.5}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
