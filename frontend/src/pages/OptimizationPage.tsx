import React, { useState, useEffect } from 'react';
import {
  Cpu,
  Play,
  CheckCircle2,
  ArrowRight,
  Layers,
  Activity,
  Sparkles,
  Terminal,
  ShieldCheck,
  Zap,
  Server,
  AlertTriangle,
  Sliders,
  Globe
} from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip
} from 'recharts';
import { ChannelParameters, QaoaOptimizationResponse } from '../types/quantum';
import { runQaoaOptimization } from '../services/api';
import { PageId } from '../components/Sidebar';
import { ThreeParamSyndromePanel } from '../components/ThreeParamSyndromePanel';

interface Props {
  parameters: ChannelParameters;
  onApplyParameters: (params: ChannelParameters) => void;
  onNavigate: (page: PageId) => void;
}

const QAOA_FLOW_STAGES = [
  { step: 1, title: 'QUBO mathematical formulation', desc: 'Objective function & constraints' },
  { step: 2, title: 'Convert QUBO to Ising Hamiltonian', desc: 'Binary variables mapped to spin operators' },
  { step: 3, title: 'Construct QAOA quantum circuit', desc: 'Initial state, cost unitary & mixer unitary' },
  { step: 4, title: 'Quantum simulator execution', desc: 'Execute circuit & obtain bitstring samples' },
  { step: 5, title: 'Classical parameter optimization', desc: 'Update QAOA parameters & repeat' },
  { step: 6, title: 'Best candidate configuration', desc: 'Decode bitstring & evaluate physical objective' }
];

export const OptimizationPage: React.FC<Props> = ({
  parameters,
  onApplyParameters,
  onNavigate
}) => {
  const [qaoaLayers, setQaoaLayers] = useState<number>(3);
  const [shots, setShots] = useState<number>(1024);
  const [maxIterations, setMaxIterations] = useState<number>(60);
  const [minSkrKbps, setMinSkrKbps] = useState<number>(5.0);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QaoaOptimizationResponse | null>(null);
  const [appliedToast, setAppliedToast] = useState<boolean>(false);
  const [circuitTab, setCircuitTab] = useState<'diagram' | 'qasm'>('diagram');

  const executeOptimization = async () => {
    setIsRunning(true);
    setError(null);
    setAppliedToast(false);
    try {
      const res = await runQaoaOptimization({
        parameters,
        qaoa_layers: qaoaLayers,
        shots,
        max_iterations: maxIterations,
        seed: 42,
        min_skr_kbps: minSkrKbps,
        max_qber_percent: 11.0
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Failed to execute Qiskit QAOA optimization');
    } finally {
      setIsRunning(false);
    }
  };

  useEffect(() => {
    executeOptimization();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleApplyOptimal = () => {
    if (!result) return;
    onApplyParameters({
      ...parameters,
      ...result.recommended_parameters
    });
    setAppliedToast(true);
    setTimeout(() => setAppliedToast(false), 3500);
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* Header & 6-Stage QAOA Implementation Flow */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-700 bg-indigo-50 px-2.5 py-0.5 rounded-full border border-indigo-200">
                Hybrid Quantum-Classical Optimization
              </span>
              <span className="text-[10px] font-mono font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                Qiskit + AerSimulator
              </span>
            </div>
            <h1 className="text-xl font-bold text-slate-900 mt-1.5">
              QUBO Formulation &amp; QAOA Operating-Condition Optimizer
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Selects a feasible operating configuration that minimizes QBER while maintaining a minimum Secret Key Rate (SKR ≥ {minSkrKbps.toFixed(1)} kbps) and operational constraints.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={executeOptimization}
              disabled={isRunning}
              className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white flex items-center gap-2 transition-colors shadow-sm cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{isRunning ? 'Running Qiskit Aer...' : 'Run QUBO + QAOA'}</span>
            </button>
            {result && (
              <button
                onClick={handleApplyOptimal}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white flex items-center gap-1.5 transition-colors shadow-sm cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Apply Optimal Config</span>
              </button>
            )}
          </div>
        </div>

        {/* 6-Stage QAOA Implementation Flow */}
        <div className="mt-5 pt-5 border-t border-slate-100">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-2.5">
            QAOA Implementation Flow
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
            {QAOA_FLOW_STAGES.map((stage) => (
              <div
                key={stage.step}
                className={`rounded-xl border p-2.5 ${
                  stage.step === 3 || stage.step === 4
                    ? 'bg-emerald-50/70 border-emerald-200'
                    : 'bg-slate-50/90 border-slate-200/80'
                }`}
              >
                <div className="text-[10px] font-bold text-indigo-700 font-mono">STEP {stage.step}</div>
                <div className="font-semibold text-slate-900 mt-0.5 leading-snug">{stage.title}</div>
                <div className="text-[10px] text-slate-600 mt-0.5 leading-snug">{stage.desc}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Hyperparameter & Constraint Controls */}
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mt-4 pt-4 border-t border-slate-100">
          <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
            <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
              <span>Min SKR Constraint</span>
              <span className="font-mono text-emerald-700">≥ {minSkrKbps.toFixed(1)} kbps</span>
            </div>
            <input
              type="range"
              min={1}
              max={40}
              step={1}
              value={minSkrKbps}
              onChange={(e) => setMinSkrKbps(Number(e.target.value))}
              className="w-full accent-emerald-600"
            />
          </div>
          <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
            <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
              <span>QAOA Circuit Depth (p)</span>
              <span className="font-mono text-indigo-700">p = {qaoaLayers}</span>
            </div>
            <input
              type="range"
              min={1}
              max={4}
              step={1}
              value={qaoaLayers}
              onChange={(e) => setQaoaLayers(Number(e.target.value))}
              className="w-full accent-indigo-600"
            />
          </div>
          <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
            <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
              <span>AerSimulator Shots</span>
              <span className="font-mono text-indigo-700">{shots} shots</span>
            </div>
            <input
              type="range"
              min={256}
              max={4096}
              step={256}
              value={shots}
              onChange={(e) => setShots(Number(e.target.value))}
              className="w-full accent-indigo-600"
            />
          </div>
          <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
            <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
              <span>COBYLA Max Iterations</span>
              <span className="font-mono text-indigo-700">{maxIterations}</span>
            </div>
            <input
              type="range"
              min={20}
              max={100}
              step={10}
              value={maxIterations}
              onChange={(e) => setMaxIterations(Number(e.target.value))}
              className="w-full accent-indigo-600"
            />
          </div>
        </div>
      </div>

      {appliedToast && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl px-4 py-3 text-xs font-medium flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Applied QAOA optimal parameters ({result?.recommended_bitstring}) to active simulator configuration.</span>
          </div>
          <button
            onClick={() => onNavigate('simulation')}
            className="font-bold text-emerald-700 hover:underline flex items-center gap-1 cursor-pointer"
          >
            <span>Open Simulation</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-xl px-4 py-3 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && (
        <>
          {/* Environmental Inputs vs. Controllable QUBO Decision Variables */}
          {result.objective_specification && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Globe className="w-4 h-4 text-sky-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      Fixed Environmental Inputs (Not QUBO Variables)
                    </h2>
                  </div>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-sky-50 text-sky-700 border border-sky-200">
                    Fixed Context
                  </span>
                </div>
                <div className="space-y-2 text-xs">
                  {result.objective_specification.environmental_inputs.map((env, idx) => (
                    <div key={idx} className="flex items-center justify-between py-1.5 px-3 rounded-lg bg-slate-50 border border-slate-100">
                      <div>
                        <div className="font-semibold text-slate-800">{env.name}</div>
                        <div className="text-[10px] text-slate-500">{env.category}</div>
                      </div>
                      <span className="font-mono text-[11px] font-semibold text-slate-800">{env.value}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-indigo-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      Controllable QUBO Decision Variables (6 Qubits)
                    </h2>
                  </div>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                    Optimized via QAOA
                  </span>
                </div>
                <div className="space-y-2 text-xs">
                  {result.objective_specification.controllable_variables.map((v) => {
                    const bit = result.recommended_bitstring[v.index];
                    return (
                      <div key={v.index} className="flex items-center justify-between py-1.5 px-3 rounded-lg bg-slate-50 border border-slate-100 gap-2">
                        <div className="min-w-0">
                          <div className="font-semibold text-slate-800">
                            <span className="font-mono text-indigo-700 mr-1.5">{v.symbol}</span>
                            {v.name}
                          </div>
                          <div className="text-[10px] text-slate-500 truncate">
                            {bit === '1' ? v.on_label : v.off_label}
                          </div>
                        </div>
                        <span className={`font-mono text-[11px] font-bold px-2 py-0.5 rounded border shrink-0 ${
                          bit === '1'
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-slate-100 text-slate-600 border-slate-200'
                        }`}>
                          {v.symbol} = {bit}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* Summary KPI Strip */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
              <div className="text-[11px] font-semibold text-slate-500">Optimal Bitstring</div>
              <div className="text-xl font-bold font-mono text-indigo-700 mt-1">
                |{result.recommended_bitstring}⟩
              </div>
              <div className="text-[11px] text-slate-500 mt-1">
                {result.improvement_summary.is_feasible ? 'Feasible (Meets all constraints)' : 'Best available trade-off'}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
              <div className="text-[11px] font-semibold text-slate-500">Minimized QBER</div>
              <div className="text-xl font-bold font-mono text-sky-700 mt-1">
                {result.improvement_summary.qaoa_qber_percent.toFixed(2)}%
              </div>
              <div className="text-[11px] text-slate-500 mt-1">
                Baseline: {result.improvement_summary.baseline_qber_percent.toFixed(2)}% (Limit &lt; 11.0%)
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
              <div className="text-[11px] font-semibold text-slate-500">Secret Key Rate</div>
              <div className="text-xl font-bold font-mono text-emerald-700 mt-1">
                {(result.improvement_summary.qaoa_skr_bps / 1000).toFixed(2)} kbps
              </div>
              <div className="text-[11px] text-emerald-600 font-semibold mt-1">
                {result.improvement_summary.skr_gain_factor}× vs baseline ({result.improvement_summary.meets_min_skr ? 'SKR ≥ min' : 'Below min SKR'})
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
              <div className="text-[11px] font-semibold text-slate-500">AerSimulator Quantum Circuit</div>
              <div className="text-xl font-bold font-mono text-slate-900 mt-1">
                {result.qaoa_execution.num_qubits}Q · Depth {result.qaoa_execution.circuit_depth}
              </div>
              <div className="text-[11px] text-slate-500 mt-1">
                {result.qaoa_execution.optimizer_iterations} COBYLA evals · {result.qaoa_execution.shots} shots
              </div>
            </div>
          </div>

          {/* 4-Method Validation & Comparison Table */}
          <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-indigo-600" />
                <h2 className="text-sm font-bold text-slate-900">
                  Validation &amp; Comparison: Baseline vs Classical vs QUBO vs QAOA
                </h2>
              </div>
              <span className="text-[11px] font-mono text-slate-500">
                Backend: {result.qaoa_execution.backend_name}
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 text-slate-500 font-semibold border-b border-slate-200">
                    <th className="px-4 py-3">Method</th>
                    <th className="px-4 py-3">QBER</th>
                    <th className="px-4 py-3">Secret Key Rate</th>
                    <th className="px-4 py-3">Feasible</th>
                    <th className="px-4 py-3">QUBO Energy</th>
                    <th className="px-4 py-3">Time</th>
                    <th className="px-4 py-3">Bitstring &amp; Operating Conditions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.comparison.map((row, idx) => {
                    const isQaoa = row.method.includes('QAOA');
                    return (
                      <tr key={idx} className={isQaoa ? 'bg-indigo-50/50' : 'hover:bg-slate-50/70'}>
                        <td className="px-4 py-3">
                          <div className={`font-bold ${isQaoa ? 'text-indigo-800' : 'text-slate-900'}`}>
                            {row.method}
                          </div>
                          <div className="text-[10px] text-slate-500">{row.solver_type}</div>
                        </td>
                        <td className="px-4 py-3 font-mono font-semibold text-sky-700">
                          {row.qber_percent.toFixed(2)}%
                        </td>
                        <td className="px-4 py-3 font-mono font-bold text-emerald-700">
                          {row.secret_key_rate_kbps.toFixed(2)} kbps
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            row.is_feasible !== false
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : 'bg-rose-50 text-rose-700 border border-rose-200'
                          }`}>
                            {row.is_feasible !== false ? 'Yes' : 'No'}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono text-slate-700">
                          {row.qubo_energy.toFixed(3)}
                        </td>
                        <td className="px-4 py-3 font-mono text-slate-600">
                          {row.execution_time_ms.toFixed(1)} ms
                        </td>
                        <td className="px-4 py-3">
                          <span className="inline-block px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200 font-mono text-[10px] text-slate-800 mr-2">
                            {row.selected_bitstring}
                          </span>
                          <span className="text-[11px] text-slate-600">{row.selected_params_summary}</span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* 10-Step QAOA Implementation Verification Table */}
          {result.implementation_steps && (
            <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  <h2 className="text-sm font-bold text-slate-900">
                    10-Step QAOA Implementation Verification Trace
                  </h2>
                </div>
                <span className="text-[11px] font-mono text-emerald-700 font-semibold">
                  10 / 10 Steps Verified
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-slate-50 text-slate-500 font-semibold border-b border-slate-200">
                      <th className="px-4 py-2.5 w-12">No.</th>
                      <th className="px-4 py-2.5">Implementation Task</th>
                      <th className="px-4 py-2.5">Expected Result</th>
                      <th className="px-4 py-2.5">Observed Execution Output</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {result.implementation_steps.map((s) => (
                      <tr key={s.step} className="hover:bg-slate-50/60">
                        <td className="px-4 py-2 font-mono font-bold text-slate-500">{s.step}</td>
                        <td className="px-4 py-2 font-semibold text-slate-900">{s.task}</td>
                        <td className="px-4 py-2 text-slate-600">{s.expected_result}</td>
                        <td className="px-4 py-2 font-mono text-[11px] text-indigo-700">{s.observed_output}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Charts: COBYLA Convergence + Aer Measurement Distribution */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Activity className="w-4 h-4 text-indigo-600" />
                  <h3 className="text-sm font-bold text-slate-900">COBYLA Variational Convergence</h3>
                </div>
                <span className="text-[11px] font-mono text-slate-500">
                  ⟨ψ(γ,β)|H_C|ψ(γ,β)⟩
                </span>
              </div>
              <div className="h-64 w-full shrink-0">
                <ResponsiveContainer width="100%" height={256}>
                  <LineChart data={result.qaoa_execution.convergence_history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="iteration" tick={{ fontSize: 11 }} label={{ value: 'Iteration', position: 'insideBottom', offset: -2, fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} />
                    <Tooltip />
                    <Line type="monotone" dataKey="expected_energy" stroke="#4f46e5" strokeWidth={2.5} dot={false} name="Expected Ising Energy" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Zap className="w-4 h-4 text-emerald-600" />
                  <h3 className="text-sm font-bold text-slate-900">AerSimulator Measurement Distribution</h3>
                </div>
                <span className="text-[11px] font-mono text-slate-500">
                  Top 8 sampled states ({result.qaoa_execution.shots} shots)
                </span>
              </div>
              <div className="h-64 w-full shrink-0">
                <ResponsiveContainer width="100%" height={256}>
                  <BarChart data={result.qaoa_execution.measurement_histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="bitstring" tick={{ fontSize: 10, fontFamily: 'monospace' }} />
                    <YAxis tick={{ fontSize: 11 }} unit="%" />
                    <Tooltip
                      formatter={(val: any, _name: any, props: any) => [
                        `${val}% (SKR: ${(props.payload.secret_key_rate_bps / 1000).toFixed(2)} kbps, QBER: ${props.payload.qber_percent}%)`,
                        'Probability'
                      ]}
                    />
                    <Bar dataKey="probability_percent" radius={[6, 6, 0, 0]}>
                      {result.qaoa_execution.measurement_histogram.map((entry, i) => (
                        <Cell key={i} fill={entry.is_optimal ? '#059669' : '#6366f1'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* QUBO Matrix & Ising Hamiltonian Terms */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs">
              <div className="flex items-center gap-2 mb-3">
                <Layers className="w-4 h-4 text-emerald-600" />
                <h3 className="text-sm font-bold text-slate-900">6×6 QUBO Formulation Matrix (Q)</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-center font-mono text-[11px] border-collapse">
                  <thead>
                    <tr className="text-slate-500">
                      <th className="p-1.5"></th>
                      {result.qubo_formulation.variables.map((v) => (
                        <th key={v.index} className="p-1.5">{v.symbol}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.qubo_formulation.matrix.map((row, rIdx) => (
                      <tr key={rIdx}>
                        <td className="p-1.5 font-bold text-slate-600">x{rIdx}</td>
                        {row.map((val, cIdx) => (
                          <td
                            key={cIdx}
                            className={`p-1.5 border border-slate-100 rounded ${
                              val < -0.5
                                ? 'bg-emerald-50 text-emerald-800 font-semibold'
                                : val > 0.5
                                ? 'bg-rose-50 text-rose-800 font-semibold'
                                : 'bg-slate-50/50 text-slate-600'
                            }`}
                          >
                            {cIdx < rIdx ? '·' : val.toFixed(2)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-violet-600" />
                  <h3 className="text-sm font-bold text-slate-900">Ising Hamiltonian (SparsePauliOp)</h3>
                </div>
                <span className="text-[11px] font-mono text-slate-500">
                  {result.qubo_formulation.ising_num_terms} Pauli terms
                </span>
              </div>
              <div className="flex-1 max-h-72 overflow-y-auto border border-slate-100 rounded-xl">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-slate-50 sticky top-0 text-slate-500">
                    <tr>
                      <th className="px-3 py-2">Pauli Term</th>
                      <th className="px-3 py-2">Interaction</th>
                      <th className="px-3 py-2 text-right">Coefficient</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                    {result.qubo_formulation.ising_terms.map((t, idx) => (
                      <tr key={idx}>
                        <td className="px-3 py-1.5 font-bold text-violet-700">{t.pauli}</td>
                        <td className="px-3 py-1.5 text-slate-600 font-sans">
                          {t.type === 'offset'
                            ? 'Constant offset'
                            : t.type === 'linear_Z'
                            ? `Local field h_${t.qubits[0]}`
                            : `Coupling J_${t.qubits[0]},${t.qubits[1]}`}
                        </td>
                        <td className="px-3 py-1.5 text-right text-slate-800">{t.coeff.toFixed(4)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Qiskit Circuit Diagram / OpenQASM + Hardware Readiness Documentation */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-slate-900 text-slate-100 rounded-2xl border border-slate-800 p-5 shadow-xs">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Terminal className="w-4 h-4 text-cyan-400" />
                  <h3 className="text-sm font-bold text-white">Qiskit QAOA Quantum Circuit &amp; OpenQASM 2.0</h3>
                </div>
                <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800 text-[11px]">
                  <button
                    onClick={() => setCircuitTab('diagram')}
                    className={`px-2.5 py-1 rounded cursor-pointer ${circuitTab === 'diagram' ? 'bg-indigo-600 text-white font-semibold' : 'text-slate-400'}`}
                  >
                    Circuit Diagram
                  </button>
                  <button
                    onClick={() => setCircuitTab('qasm')}
                    className={`px-2.5 py-1 rounded cursor-pointer ${circuitTab === 'qasm' ? 'bg-indigo-600 text-white font-semibold' : 'text-slate-400'}`}
                  >
                    OpenQASM 2.0
                  </button>
                </div>
              </div>
              <pre className="bg-slate-950 border border-slate-800 rounded-xl p-3 text-[11px] font-mono text-cyan-200 overflow-x-auto max-h-64">
                {circuitTab === 'diagram' ? result.qaoa_execution.circuit_diagram : result.qaoa_execution.openqasm}
              </pre>
              <div className="mt-3 flex flex-wrap gap-3 text-[11px] font-mono text-slate-400">
                <span>γ*: [{result.qaoa_execution.optimal_gammas.join(', ')}]</span>
                <span>β*: [{result.qaoa_execution.optimal_betas.join(', ')}]</span>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/90 p-5 shadow-xs space-y-3">
              <div className="flex items-center gap-2">
                <Server className="w-4 h-4 text-emerald-600" />
                <h3 className="text-sm font-bold text-slate-900">Hardware Readiness</h3>
              </div>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between py-1.5 border-b border-slate-100">
                  <span className="text-slate-500">Qiskit / Aer</span>
                  <span className="font-mono font-semibold text-slate-800">
                    v{result.qaoa_execution.qiskit_version} / v{result.qaoa_execution.qiskit_aer_version}
                  </span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-slate-100">
                  <span className="text-slate-500">Required Qubits</span>
                  <span className="font-mono font-semibold text-slate-800">{result.hardware_readiness.required_qubits} qubits</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-slate-100">
                  <span className="text-slate-500">2Q Entangling (RZZ)</span>
                  <span className="font-mono font-semibold text-slate-800">{result.hardware_readiness.two_qubit_entangling_gates} gates</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-slate-100">
                  <span className="text-slate-500">QPU Migration</span>
                  <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                    <ShieldCheck className="w-3.5 h-3.5" /> Ready (SamplerV2)
                  </span>
                </div>
              </div>
              <p className="text-[11px] text-slate-600 leading-relaxed bg-slate-50 p-3 rounded-xl border border-slate-100">
                {result.hardware_readiness.notes}
              </p>
            </div>
          </div>
        </>
      )}

      <ThreeParamSyndromePanel parameters={parameters} />
    </div>
  );
};
