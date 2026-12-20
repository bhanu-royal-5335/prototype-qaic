import React from 'react';
import { ShieldCheck, AlertTriangle, Grid, Layers, SlidersHorizontal, Activity } from 'lucide-react';
import type { EntanglementVerificationResponse } from '../../types/entanglement';

interface Props {
  data: EntanglementVerificationResponse;
  depolarizingError: number;
  onChangeDepolarizingError: (p: number) => void;
  onCompareSeparable: () => void;
  isLoading: boolean;
}

const MatrixGrid: React.FC<{
  title: string;
  subtitle?: string;
  matrix: number[][];
  rowLabels: string[];
  colLabels: string[];
  highlightColor?: 'violet' | 'sky' | 'slate';
}> = ({ title, subtitle, matrix, rowLabels, colLabels, highlightColor = 'violet' }) => {
  const cellBg = (val: number) => {
    const mag = Math.min(1, Math.abs(val));
    if (mag < 0.001) return 'bg-slate-50 text-slate-400';
    if (highlightColor === 'sky') {
      return val > 0
        ? mag > 0.4 ? 'bg-sky-200/75 text-sky-950 font-bold' : 'bg-sky-100/80 text-sky-900 font-semibold'
        : 'bg-rose-100/80 text-rose-900 font-semibold';
    }
    if (highlightColor === 'slate') {
      return 'bg-slate-100 text-slate-800 font-semibold';
    }
    return val > 0
      ? mag > 0.4 ? 'bg-violet-200/80 text-violet-950 font-bold' : 'bg-violet-100/70 text-violet-900 font-semibold'
      : 'bg-indigo-100/80 text-indigo-950 font-semibold';
  };

  return (
    <div>
      <div className="mb-2">
        <div className="text-xs font-bold text-slate-800">{title}</div>
        {subtitle && <div className="text-[11px] text-slate-500">{subtitle}</div>}
      </div>
      <div className="overflow-x-auto">
        <table className="border-separate border-spacing-1 text-[11px] font-mono">
          <thead>
            <tr>
              <th className="w-8" />
              {colLabels.map((c) => (
                <th key={c} className="px-2 py-0.5 text-center text-slate-500 font-semibold">
                  ⟨{c}|
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, ri) => (
              <tr key={rowLabels[ri]}>
                <td className="pr-1.5 text-right text-slate-500 font-semibold">|{rowLabels[ri]}⟩</td>
                {row.map((val, ci) => (
                  <td
                    key={`${ri}-${ci}`}
                    className={`min-w-[54px] px-2 py-2 rounded-lg text-center border border-slate-200/60 ${cellBg(val)}`}
                  >
                    {Math.abs(val) < 0.0005 ? '0.000' : val.toFixed(3)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const EntanglementVerificationModule: React.FC<Props> = ({
  data,
  depolarizingError,
  onChangeDepolarizingError,
  onCompareSeparable,
  isLoading,
}) => {
  const { metrics, partial_trace, density_matrix, stabilizers } = data;
  const badgeClasses =
    data.severity === 'success'
      ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
      : data.severity === 'info'
      ? 'bg-sky-50 text-sky-800 border-sky-200'
      : 'bg-amber-50 text-amber-800 border-amber-200';

  return (
    <div className="space-y-5">
      {/* Top Status & Interactive Noise Controls */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex flex-col gap-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-sm font-bold text-slate-900">
              Numerical Entanglement Verification — {data.ket}
            </h2>
            <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold border ${badgeClasses}`}>
              {data.is_entangled ? <ShieldCheck className="w-3.5 h-3.5" /> : <AlertTriangle className="w-3.5 h-3.5" />}
              {data.classification}
            </span>
          </div>
          <p className="text-xs text-slate-500">
            Exact Qiskit <code className="font-mono text-slate-700">DensityMatrix</code> partial trace combined with AerSimulator <code className="font-mono text-slate-700">XX, YY, ZZ</code> stabilizer fidelity measurements.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <div className="min-w-[200px]">
            <div className="flex items-center justify-between text-[11px] font-medium text-slate-600 mb-1">
              <span className="flex items-center gap-1">
                <SlidersHorizontal className="w-3 h-3 text-violet-600" />
                Depolarizing Noise (p)
              </span>
              <span className="font-mono font-bold text-violet-700">{depolarizingError.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={depolarizingError}
              onChange={(e) => onChangeDepolarizingError(parseFloat(e.target.value))}
              className="w-full accent-violet-600 cursor-pointer"
            />
          </div>

          <button
            type="button"
            onClick={onCompareSeparable}
            disabled={isLoading}
            className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 cursor-pointer transition-all whitespace-nowrap"
          >
            Compare vs Separable |++⟩
          </button>
        </div>
      </div>

      {/* Key Entanglement KPIs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4">
          <div className="text-[11px] font-semibold text-slate-500">Von Neumann Entropy S(ρA)</div>
          <div className="text-2xl font-extrabold font-mono text-violet-700 mt-1">
            {metrics.von_neumann_entropy_a_bits.toFixed(3)}
            <span className="text-xs font-semibold text-slate-500 ml-1">bit</span>
          </div>
          <div className="text-[10.5px] text-slate-400 mt-1">1.000 = max entangled · 0.000 = separable</div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4">
          <div className="text-[11px] font-semibold text-slate-500">Bell-State Fidelity (Aer)</div>
          <div className="text-2xl font-extrabold font-mono text-emerald-700 mt-1">
            {metrics.bell_state_fidelity.toFixed(3)}
          </div>
          <div className="text-[10.5px] text-slate-400 mt-1">
            Ideal: {metrics.ideal_fidelity.toFixed(3)} (±{metrics.fidelity_std_error.toFixed(3)})
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4">
          <div className="text-[11px] font-semibold text-slate-500">Concurrence C(ρ)</div>
          <div className="text-2xl font-extrabold font-mono text-sky-700 mt-1">
            {metrics.concurrence.toFixed(3)}
          </div>
          <div className="text-[10.5px] text-slate-400 mt-1">
            PPT Negativity: {metrics.negativity.toFixed(3)}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4">
          <div className="text-[11px] font-semibold text-slate-500">Purity Tr(ρA²) / Tr(ρ²)</div>
          <div className="text-2xl font-extrabold font-mono text-slate-800 mt-1">
            {metrics.reduced_purity_a.toFixed(3)}
            <span className="text-sm font-semibold text-slate-400 ml-1">/ {metrics.purity.toFixed(3)}</span>
          </div>
          <div className="text-[10.5px] text-slate-400 mt-1">
            Mutual Info: {metrics.quantum_mutual_info_bits.toFixed(3)} bits
          </div>
        </div>
      </div>

      {/* Density Matrix & Partial Trace Derivation */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Grid className="w-4 h-4 text-violet-600" />
              Joint Density Matrix (ρ)
            </h3>
            <span className="text-[10px] font-mono font-semibold text-slate-600 bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
              Tr(ρ) = {density_matrix.trace.toFixed(3)}
            </span>
          </div>
          <MatrixGrid
            title="4×4 Density Operator (|q1 q0⟩ basis)"
            subtitle="Off-diagonal coherences encode quantum phase entanglement."
            matrix={density_matrix.real_matrix}
            rowLabels={density_matrix.labels}
            colLabels={density_matrix.labels}
            highlightColor="violet"
          />
          <div className="mt-4 pt-3 border-t border-slate-100 text-[11px] text-slate-600 space-y-1">
            <div className="flex justify-between">
              <span>Partial Transpose Eigenvalues (ρᵀᴮ):</span>
              <span className="font-mono font-semibold text-slate-800">
                [{metrics.partial_transpose_eigenvalues.map((v) => v.toFixed(3)).join(', ')}]
              </span>
            </div>
            <div className="text-[10.5px] text-slate-500">
              Negative eigenvalue in ρᵀᴮ confirms entanglement by the Peres–Horodecki (PPT) criterion.
            </div>
          </div>
        </div>

        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Layers className="w-4 h-4 text-sky-600" />
              Partial Trace Derivation &amp; Reduced Density Matrices
            </h3>
            <span className="text-[10px] font-mono font-semibold text-sky-700 bg-sky-50 px-2 py-0.5 rounded border border-sky-200">
              Tr_B(ρ) → ρA
            </span>
          </div>

          <div className="rounded-xl bg-slate-50 border border-slate-200/80 px-3.5 py-2.5 text-xs font-mono text-slate-700">
            {partial_trace.method}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-center">
            <MatrixGrid
              title="Block ⟨0|B ρ |0⟩B"
              matrix={partial_trace.block_b0}
              rowLabels={['0', '1']}
              colLabels={['0', '1']}
              highlightColor="slate"
            />
            <MatrixGrid
              title="Block ⟨1|B ρ |1⟩B"
              matrix={partial_trace.block_b1}
              rowLabels={['0', '1']}
              colLabels={['0', '1']}
              highlightColor="slate"
            />
            <MatrixGrid
              title="Reduced ρA = TrB(ρ)"
              subtitle={`Tr(ρA) = ${partial_trace.rho_a_trace.toFixed(3)}`}
              matrix={partial_trace.rho_a_real}
              rowLabels={['0', '1']}
              colLabels={['0', '1']}
              highlightColor="sky"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-3 border-t border-slate-100">
            <MatrixGrid
              title="Reduced ρB = TrA(ρ)"
              subtitle={`Eigenvalues: [${partial_trace.rho_b_eigenvalues.map((v) => v.toFixed(3)).join(', ')}]`}
              matrix={partial_trace.rho_b_real}
              rowLabels={['0', '1']}
              colLabels={['0', '1']}
              highlightColor="sky"
            />
            <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5 space-y-2 text-xs">
              <div className="font-bold text-slate-800">Spectrum &amp; Schmidt Decomposition</div>
              <div className="flex justify-between">
                <span className="text-slate-500">Eigenvalues of ρA (λ₁, λ₂):</span>
                <span className="font-mono font-semibold text-slate-900">
                  [{partial_trace.rho_a_eigenvalues.map((v) => v.toFixed(3)).join(', ')}]
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Schmidt coeffs (√λᵢ):</span>
                <span className="font-mono font-semibold text-violet-700">
                  [{partial_trace.schmidt_coefficients.map((v) => v.toFixed(3)).join(', ')}]
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Joint Entropy S(ρAB):</span>
                <span className="font-mono font-semibold text-slate-900">
                  {metrics.joint_entropy_bits.toFixed(3)} bit
                </span>
              </div>
              <div className="text-[10.5px] text-slate-500 pt-1 border-t border-slate-200/70">
                For a pure Bell state, S(ρAB) = 0 bit while S(ρA) = S(ρB) = 1 bit — maximal entanglement.
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Stabilizer Measurements from Qiskit AerSimulator */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Activity className="w-4 h-4 text-emerald-600" />
              Qiskit Aer Stabilizer Fidelity Tomography
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Bell-state fidelity estimated directly from AerSimulator measurements in the XX, YY, and ZZ Pauli bases: F = (1 ± ⟨XX⟩ ± ⟨YY⟩ ± ⟨ZZ⟩) / 4.
            </p>
          </div>
          {data.target_stabilizers.length > 0 && (
            <div className="flex items-center gap-1.5">
              {data.target_stabilizers.map((st) => (
                <span key={st} className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-violet-50 text-violet-700 border border-violet-200">
                  {st}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {(['XX', 'YY', 'ZZ'] as const).map((basis) => {
            const m = stabilizers[basis];
            return (
              <div key={basis} className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-800 font-mono">⟨{basis}⟩</span>
                  <span className={`text-sm font-mono font-extrabold ${m.expectation >= 0 ? 'text-emerald-700' : 'text-indigo-700'}`}>
                    {m.expectation >= 0 ? `+${m.expectation.toFixed(4)}` : m.expectation.toFixed(4)}
                  </span>
                </div>
                <div className="text-[10.5px] text-slate-500 mt-1">
                  σ = ±{m.std_error.toFixed(4)} · {m.shots.toLocaleString()} shots
                </div>
                <div className="grid grid-cols-4 gap-1 mt-2 text-center text-[10px] font-mono">
                  {(['00', '01', '10', '11'] as const).map((b) => (
                    <div key={b} className="bg-white rounded border border-slate-200/70 py-1">
                      <div className="text-slate-400">{b}</div>
                      <div className="font-semibold text-slate-800">{m.counts[b] ?? 0}</div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
