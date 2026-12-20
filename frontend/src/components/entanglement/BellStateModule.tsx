import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  LabelList,
} from 'recharts';
import { Atom, CheckCircle2, Sigma, BarChart3, Terminal } from 'lucide-react';
import type {
  BellStateResponse,
  EntanglementStateId,
} from '../../types/entanglement';
import { BellCircuitDiagram } from './BellCircuitDiagram';

interface StateOption {
  id: EntanglementStateId;
  symbol: string;
  equation: string;
  subtitle: string;
  group: 'bell' | 'control';
}

export const STATE_OPTIONS: StateOption[] = [
  { id: 'phi_plus', symbol: 'Φ⁺', equation: '(|00⟩ + |11⟩)/√2', subtitle: 'Even · Symmetric', group: 'bell' },
  { id: 'phi_minus', symbol: 'Φ⁻', equation: '(|00⟩ − |11⟩)/√2', subtitle: 'Even · Phase Flip', group: 'bell' },
  { id: 'psi_plus', symbol: 'Ψ⁺', equation: '(|01⟩ + |10⟩)/√2', subtitle: 'Odd · Symmetric', group: 'bell' },
  { id: 'psi_minus', symbol: 'Ψ⁻', equation: '(|01⟩ − |10⟩)/√2', subtitle: 'Odd · Singlet', group: 'bell' },
];

interface Props {
  data: BellStateResponse;
  selectedState: EntanglementStateId;
  onSelectState: (state: EntanglementStateId) => void;
  isLoading: boolean;
}

export const BellStateModule: React.FC<Props> = ({
  data,
  selectedState,
  onSelectState,
  isLoading,
}) => {
  return (
    <div className="space-y-5">
      {/* Four Bell-State Selection Grid */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Atom className="w-4 h-4 text-violet-600" />
              Four Bell-State Selection
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Select any maximally entangled Bell basis state (or switch to a separable control state in Verification) to prepare on Qiskit Aer.
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            {(['separable_00', 'separable_pp'] as EntanglementStateId[]).map((ctrl) => (
              <button
                key={ctrl}
                type="button"
                onClick={() => onSelectState(ctrl)}
                disabled={isLoading}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border cursor-pointer transition-all ${
                  selectedState === ctrl
                    ? 'bg-amber-100 text-amber-900 border-amber-300 font-semibold'
                    : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {ctrl === 'separable_00' ? 'Control |00⟩' : 'Control |++⟩'}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {STATE_OPTIONS.map((opt) => {
            const active = selectedState === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => onSelectState(opt.id)}
                disabled={isLoading}
                className={`p-3.5 rounded-xl border text-left transition-all cursor-pointer relative ${
                  active
                    ? 'bg-violet-50 border-violet-500 ring-2 ring-violet-500/20 shadow-xs'
                    : 'bg-slate-50/60 border-slate-200 hover:border-violet-300 hover:bg-violet-50/30'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className={`text-lg font-extrabold ${active ? 'text-violet-700' : 'text-slate-800'}`}>
                    |{opt.symbol}⟩
                  </span>
                  {active && (
                    <CheckCircle2 className="w-4 h-4 text-violet-600 shrink-0" />
                  )}
                </div>
                <div className="text-xs font-mono font-semibold text-slate-700 mt-1">
                  {opt.equation}
                </div>
                <div className="text-[11px] text-slate-500 mt-1">
                  {opt.subtitle}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Circuit + Statevector + Histogram */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-slate-900">
              Quantum Circuit ({data.symbol})
            </h3>
            <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-violet-50 text-violet-700 border border-violet-200">
              {data.circuit.num_qubits} qubits · {data.circuit.gates.length} ops
            </span>
          </div>
          <BellCircuitDiagram data={data} />
          <p className="text-[11px] text-slate-500 mt-3 leading-relaxed">
            {data.description}
          </p>
        </div>

        <div className="lg:col-span-3 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5 mb-3">
              <Sigma className="w-4 h-4 text-violet-600" />
              State Vector Verification
            </h3>
            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3 text-center mb-3">
              <div className="text-sm font-bold text-slate-900 font-mono">
                {data.statevector.ket_expression}
              </div>
              <div className="text-[11px] font-mono text-violet-700 font-semibold mt-1.5 break-all">
                = {data.statevector.vector_text}
              </div>
            </div>

            <table className="w-full text-[11px]">
              <thead>
                <tr className="text-slate-400 border-b border-slate-100">
                  <th className="py-1 text-left font-semibold">Basis</th>
                  <th className="py-1 text-right font-semibold">Amp α</th>
                  <th className="py-1 text-right font-semibold">|α|²</th>
                </tr>
              </thead>
              <tbody className="font-mono divide-y divide-slate-100">
                {data.statevector.amplitudes.map((a) => (
                  <tr key={a.basis}>
                    <td className="py-1.5 font-bold text-slate-700">{a.ket}</td>
                    <td className="py-1.5 text-right text-slate-800">{a.text}</td>
                    <td className="py-1.5 text-right text-violet-700 font-semibold">
                      {(a.ideal_probability * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between text-[11px]">
            <span className="text-slate-500">Normalization ‖ψ‖</span>
            <span className="font-mono font-bold text-emerald-700">{data.statevector.norm.toFixed(6)}</span>
          </div>
        </div>

        <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <BarChart3 className="w-4 h-4 text-violet-600" />
              Measurement Histogram
            </h3>
            <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
              {data.shots.toLocaleString()} shots
            </span>
          </div>

          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.histogram} margin={{ top: 20, right: 8, left: -16, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="outcome" tick={{ fontSize: 11, fill: '#334155', fontWeight: 600 }} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 10.5, fill: '#64748b' }} />
                <Tooltip
                  formatter={(value: any, name: any) => [
                    Number(value).toFixed(4),
                    name === 'probability' ? 'Aer Measured Prob' : 'Ideal Prob',
                  ]}
                  contentStyle={{ fontSize: 11, borderRadius: 10, borderColor: '#cbd5e1' }}
                />
                <Bar dataKey="probability" radius={[6, 6, 0, 0]} maxBarSize={44}>
                  {data.histogram.map((entry) => (
                    <Cell
                      key={entry.outcome}
                      fill={entry.probability > 0.05 ? '#7c3aed' : '#cbd5e1'}
                    />
                  ))}
                  <LabelList
                    dataKey="probability"
                    position="top"
                    formatter={(v: any) => Number(v).toFixed(3)}
                    style={{ fontSize: 10.5, fontWeight: 700, fill: '#1e293b' }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-4 gap-2 mt-2 pt-2.5 border-t border-slate-100 text-center">
            {data.histogram.map((h) => (
              <div key={h.outcome} className="rounded-lg bg-slate-50 border border-slate-200/70 py-1.5 px-1">
                <div className="text-[10px] font-bold text-slate-500 font-mono">|{h.outcome}⟩</div>
                <div className="text-xs font-mono font-bold text-slate-900">{h.count.toLocaleString()}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Text Circuit & Backend Provenance */}
      <div className="bg-slate-900 text-slate-200 rounded-2xl border border-slate-800 p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold text-sky-300">
            <Terminal className="w-3.5 h-3.5" />
            Qiskit Circuit ASCII Preview ({data.simulator_backend})
          </div>
          <pre className="text-[11px] font-mono text-slate-300 mt-2 overflow-x-auto leading-snug">
            {data.circuit.text_diagram}
          </pre>
        </div>
        <div className="text-[11px] font-mono text-slate-400 shrink-0 space-y-1 bg-slate-950/60 border border-slate-800 rounded-xl p-3">
          <div>qiskit: <span className="text-emerald-400 font-semibold">{data.qiskit_version}</span></div>
          <div>qiskit-aer: <span className="text-emerald-400 font-semibold">{data.qiskit_aer_version}</span></div>
          <div>shots: <span className="text-white font-semibold">{data.shots.toLocaleString()}</span></div>
          <div>noise p: <span className="text-amber-300 font-semibold">{data.depolarizing_error.toFixed(3)}</span></div>
        </div>
      </div>
    </div>
  );
};
