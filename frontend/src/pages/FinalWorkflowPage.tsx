import React, { useState, useEffect } from 'react';
import {
  Play,
  Cpu,
  Satellite,
  ShieldCheck,
  BrainCircuit,
  BarChart3,
  Terminal,
  Sparkles,
  CheckCircle2,
  ArrowDown,
  AlertTriangle,
  Sliders,
  TrendingDown
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip
} from 'recharts';
import {
  ChannelParameters,
  SimulationResult,
  UnifiedWorkflowResponse
} from '../types/quantum';
import { executeUnifiedWorkflow } from '../services/api';
import { LossVsDistanceChart } from '../charts/LossVsDistanceChart';
import { QberVsDistanceChart } from '../charts/QberVsDistanceChart';
import { SkrVsDistanceChart } from '../charts/SkrVsDistanceChart';
import { PageId } from '../components/Sidebar';

interface Props {
  parameters: ChannelParameters;
  onApplyParameters: (params: ChannelParameters) => void;
  onSimulationSynced: (sim: SimulationResult) => void;
  onNavigate: (page: PageId) => void;
}

type FinalDashboardTab = 'channel' | 'qber_skr' | 'circuit' | 'config';

export const FinalWorkflowPage: React.FC<Props> = ({
  parameters,
  onApplyParameters,
  onSimulationSynced,
  onNavigate
}) => {
  const [elevationDeg, setElevationDeg] = useState<number>(45);
  const [minSkrKbps, setMinSkrKbps] = useState<number>(5.0);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [workflow, setWorkflow] = useState<UnifiedWorkflowResponse | null>(null);
  const [activeTab, setActiveTab] = useState<FinalDashboardTab>('channel');
  const [applied, setApplied] = useState<boolean>(false);

  const runPipeline = async () => {
    setIsRunning(true);
    setError(null);
    setApplied(false);
    try {
      const res = await executeUnifiedWorkflow({
        parameters,
        elevation_deg: elevationDeg,
        min_skr_kbps: minSkrKbps,
        max_qber_percent: 11.0,
        qaoa_layers: 3,
        shots: 1024,
        max_iterations: 60
      });
      setWorkflow(res);
      if (res.classical_simulation) {
        onSimulationSynced(res.classical_simulation);
      }
    } catch (err: any) {
      setError(err.message || 'Unified workflow execution failed');
    } finally {
      setIsRunning(false);
    }
  };

  useEffect(() => {
    runPipeline();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleApplyOptimized = () => {
    if (!workflow) return;
    onApplyParameters({
      ...parameters,
      ...workflow.final_dashboard.optimized_configuration.recommended_parameters
    });
    setApplied(true);
    setTimeout(() => setApplied(false), 3500);
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* Top Control & Flowchart Header */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-2.5 py-0.5 rounded-full border border-sky-200">
              End-to-End Hybrid Architecture
            </span>
            <h1 className="text-xl font-bold text-slate-900 mt-1.5">
              Final Hybrid Project Workflow Console
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Unified execution across Web Application → FastAPI → Classical &amp; Quantum Engines → Validation Engine → Final Dashboard.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={runPipeline}
              disabled={isRunning}
              className="px-4 py-2 rounded-xl text-xs font-bold bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white flex items-center gap-2 transition-colors shadow-sm cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{isRunning ? 'Executing Full Workflow...' : 'Execute Full Workflow'}</span>
            </button>
            {workflow && (
              <button
                onClick={handleApplyOptimized}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white flex items-center gap-1.5 transition-colors shadow-sm cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Apply Optimized Config</span>
              </button>
            )}
          </div>
        </div>

        {/* Inputs */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4 pt-4 border-t border-slate-100">
          <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
            <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
              <span>Ground Station Elevation Angle</span>
              <span className="font-mono text-sky-700">{elevationDeg}°</span>
            </div>
            <input
              type="range"
              min={15}
              max={85}
              step={5}
              value={elevationDeg}
              onChange={(e) => setElevationDeg(Number(e.target.value))}
              className="w-full accent-sky-600"
            />
          </div>
          <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
            <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
              <span>Minimum Required Secret Key Rate</span>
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
        </div>

        {/* Visual Architecture Flow matching diagram */}
        <div className="mt-5 pt-5 border-t border-slate-100 space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="rounded-xl bg-sky-50 border border-sky-200 p-3 text-center">
              <div className="text-[11px] font-bold text-sky-900">1. EXISTING WEB APPLICATION</div>
              <div className="text-[11px] text-sky-700 mt-0.5">HTML • CSS • JavaScript • React</div>
            </div>
            <div className="rounded-xl bg-sky-50 border border-sky-200 p-3 text-center">
              <div className="text-[11px] font-bold text-sky-900">2. APPLICATION API / BACKEND (FastAPI)</div>
              <div className="text-[11px] text-sky-700 mt-0.5">Accept inputs • Execute models • Retrieve results</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Classical Engine */}
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-emerald-900 flex items-center gap-1.5">
                  <Satellite className="w-4 h-4 text-emerald-600" />
                  CLASSICAL ENGINE
                </span>
                {workflow && (
                  <span className="text-[10px] font-mono text-emerald-700">
                    {workflow.classical_engine.execution_time_ms.toFixed(1)} ms
                  </span>
                )}
              </div>
              <div className="grid grid-cols-5 gap-1.5 text-center text-[10px]">
                {[
                  ['Satellite Geometry', workflow ? `${workflow.classical_engine.satellite_geometry.slant_range_km} km` : 'SGP4'],
                  ['Channel Loss', workflow ? `${workflow.classical_engine.channel_loss_db} dB` : 'FSO'],
                  ['BB84 Protocol', workflow ? `${workflow.classical_engine.bb84_sifted_bits} bits` : 'Sifting'],
                  ['QBER Calc', workflow ? `${workflow.classical_engine.qber_percent}%` : 'Error'],
                  ['SKR Calc', workflow ? `${workflow.classical_engine.secret_key_rate_kbps} kbps` : 'Key Rate']
                ].map(([title, val], i) => (
                  <div key={i} className="bg-white border border-emerald-200/80 rounded-lg p-2">
                    <div className="font-semibold text-slate-800 leading-tight">{title}</div>
                    <div className="font-mono text-emerald-700 mt-1">{val}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Quantum Engine */}
            <div className="rounded-xl border border-violet-200 bg-violet-50/50 p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-violet-900 flex items-center gap-1.5">
                  <Cpu className="w-4 h-4 text-violet-600" />
                  QUANTUM ENGINE (Qiskit)
                </span>
                {workflow && (
                  <span className="text-[10px] font-mono text-violet-700">
                    {workflow.quantum_engine.execution_time_ms.toFixed(1)} ms
                  </span>
                )}
              </div>
              <div className="grid grid-cols-4 gap-1.5 text-center text-[10px]">
                {[
                  ['QUBO Formulation', workflow ? `${workflow.quantum_engine.qubo_variables} vars` : '6×6 Q'],
                  ['Ising Model', workflow ? `${workflow.quantum_engine.ising_terms} terms` : 'Z / ZZ'],
                  ['QAOA Optimization', workflow ? `p=${workflow.quantum_engine.qaoa_layers_p}` : 'COBYLA'],
                  ['Quantum Simulator', workflow ? `|${workflow.quantum_engine.recommended_bitstring}⟩` : 'Aer']
                ].map(([title, val], i) => (
                  <div key={i} className="bg-white border border-violet-200/80 rounded-lg p-2">
                    <div className="font-semibold text-slate-800 leading-tight">{title}</div>
                    <div className="font-mono text-violet-700 mt-1">{val}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="flex justify-center text-slate-400">
            <ArrowDown className="w-4 h-4" />
          </div>

          {/* Validation Engine */}
          <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4">
            <div className="text-xs font-bold text-amber-900 mb-2 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-amber-600" />
              VALIDATION ENGINE
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div className="bg-white rounded-lg border border-amber-200/80 p-3">
                <div className="font-bold text-slate-800">Classical vs QAOA Comparison</div>
                {workflow ? (
                  <div className="text-[11px] text-slate-600 mt-1">
                    Classical QBER <strong>{workflow.classical_engine.qber_percent}%</strong> vs QAOA{' '}
                    <strong className="text-emerald-700">{workflow.quantum_engine.qaoa_qber_percent}%</strong> · SKR{' '}
                    <strong className="text-indigo-700">{workflow.quantum_engine.qaoa_skr_kbps} kbps</strong>
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400 mt-1">Awaiting run...</div>
                )}
              </div>
              <div className="bg-white rounded-lg border border-amber-200/80 p-3">
                <div className="font-bold text-slate-800 flex items-center gap-1">
                  <BrainCircuit className="w-3.5 h-3.5 text-amber-600" />
                  AI Prediction (Random Forest)
                </div>
                {workflow ? (
                  <div className="text-[11px] text-slate-600 mt-1">
                    Predicted QBER <strong>{workflow.validation_engine.ai_prediction.predicted_qber_percent}%</strong> · Loss{' '}
                    <strong>{workflow.validation_engine.ai_prediction.predicted_channel_loss_db} dB</strong> (Residual Δ{' '}
                    {workflow.validation_engine.ai_prediction.qber_residual_vs_classical}%)
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400 mt-1">Awaiting run...</div>
                )}
              </div>
              <div className="bg-white rounded-lg border border-amber-200/80 p-3">
                <div className="font-bold text-slate-800 flex items-center gap-1">
                  <BarChart3 className="w-3.5 h-3.5 text-amber-600" />
                  Statistical Analysis (Monte Carlo)
                </div>
                {workflow ? (
                  <div className="text-[11px] text-slate-600 mt-1">
                    {workflow.validation_engine.statistical_analysis.monte_carlo_iterations} runs · Mean QBER{' '}
                    <strong>{workflow.validation_engine.statistical_analysis.mean_qber_percent}%</strong> · 95% CI [
                    {workflow.validation_engine.statistical_analysis.ci_95_lower_percent}% –{' '}
                    {workflow.validation_engine.statistical_analysis.ci_95_upper_percent}%]
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400 mt-1">Awaiting run...</div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {applied && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl px-4 py-3 text-xs font-medium flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Applied QAOA optimized configuration to simulator parameters.</span>
          </div>
          <button onClick={() => onNavigate('simulation')} className="font-bold text-emerald-700 hover:underline cursor-pointer">
            Go to Simulation →
          </button>
        </div>
      )}

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-xl px-4 py-3 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* FINAL DASHBOARD (4 Panels from Workflow Diagram) */}
      {workflow && (
        <div className="bg-white rounded-2xl border border-emerald-200/90 shadow-xs p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                Final Dashboard
              </span>
              <h2 className="text-lg font-bold text-slate-900 mt-1">
                Unified Outputs: Channel Performance · QBER &amp; SKR · Quantum Circuit · Optimized Config
              </h2>
            </div>

            <div className="flex flex-wrap gap-1.5 bg-slate-100 p-1 rounded-xl border border-slate-200 text-xs">
              {[
                { id: 'channel' as FinalDashboardTab, label: 'Channel Performance' },
                { id: 'qber_skr' as FinalDashboardTab, label: 'QBER and SKR' },
                { id: 'circuit' as FinalDashboardTab, label: 'Quantum Circuit' },
                { id: 'config' as FinalDashboardTab, label: 'Optimized Configuration' }
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id)}
                  className={`px-3 py-1.5 rounded-lg font-medium transition-all cursor-pointer ${
                    activeTab === t.id ? 'bg-white text-slate-900 font-bold shadow-xs' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>

          {activeTab === 'channel' && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
                  <div className="text-slate-500">Total Channel Loss</div>
                  <div className="text-lg font-bold font-mono text-slate-900 mt-0.5">
                    {workflow.final_dashboard.channel_performance.channel_loss_db} dB
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
                  <div className="text-slate-500">Geometric Loss</div>
                  <div className="text-lg font-bold font-mono text-indigo-700 mt-0.5">
                    {workflow.final_dashboard.channel_performance.geometric_loss_db} dB
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
                  <div className="text-slate-500">Atmospheric Loss</div>
                  <div className="text-lg font-bold font-mono text-teal-700 mt-0.5">
                    {workflow.final_dashboard.channel_performance.atmospheric_loss_db} dB
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/80">
                  <div className="text-slate-500">Pointing Loss</div>
                  <div className="text-lg font-bold font-mono text-amber-700 mt-0.5">
                    {workflow.final_dashboard.channel_performance.pointing_loss_db} dB
                  </div>
                </div>
              </div>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <LossVsDistanceChart data={workflow.final_dashboard.channel_performance.loss_vs_distance_curve} />
                <QberVsDistanceChart data={workflow.final_dashboard.channel_performance.distance_performance_curve} />
              </div>
            </div>
          )}

          {activeTab === 'qber_skr' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
                <div className="bg-sky-50 rounded-xl p-4 border border-sky-200">
                  <div className="text-sky-700 font-semibold flex items-center gap-1">
                    <TrendingDown className="w-3.5 h-3.5" /> Classical BB84 Physics
                  </div>
                  <div className="text-lg font-bold font-mono text-slate-900 mt-1">
                    QBER {workflow.final_dashboard.qber_and_skr.classical_qber_percent}% · {workflow.final_dashboard.qber_and_skr.classical_skr_kbps} kbps
                  </div>
                </div>
                <div className="bg-emerald-50 rounded-xl p-4 border border-emerald-200">
                  <div className="text-emerald-700 font-semibold">QAOA (Qiskit AerSimulator)</div>
                  <div className="text-lg font-bold font-mono text-emerald-800 mt-1">
                    QBER {workflow.final_dashboard.qber_and_skr.qaoa_qber_percent}% · {workflow.final_dashboard.qber_and_skr.qaoa_skr_kbps} kbps ({workflow.final_dashboard.qber_and_skr.skr_gain_factor}×)
                  </div>
                </div>
                <div className="bg-amber-50 rounded-xl p-4 border border-amber-200">
                  <div className="text-amber-700 font-semibold">AI Prediction (Random Forest)</div>
                  <div className="text-lg font-bold font-mono text-amber-900 mt-1">
                    QBER {workflow.final_dashboard.qber_and_skr.ai_predicted_qber_percent}% · {workflow.final_dashboard.qber_and_skr.ai_predicted_skr_kbps} kbps
                  </div>
                </div>
              </div>
              <SkrVsDistanceChart data={workflow.final_dashboard.channel_performance.distance_performance_curve} />
            </div>
          )}

          {activeTab === 'circuit' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-slate-900 text-slate-100 rounded-xl p-4 border border-slate-800">
                <div className="text-xs font-bold text-white mb-2 flex items-center gap-1.5">
                  <Terminal className="w-4 h-4 text-cyan-400" />
                  Qiskit QAOA Circuit ({workflow.final_dashboard.quantum_circuit.num_qubits} Qubits · Depth {workflow.final_dashboard.quantum_circuit.circuit_depth})
                </div>
                <pre className="bg-slate-950 rounded-lg p-3 text-[11px] font-mono text-cyan-200 overflow-x-auto max-h-64">
                  {workflow.final_dashboard.quantum_circuit.circuit_diagram}
                </pre>
              </div>
              <div className="bg-slate-50 rounded-xl p-4 border border-slate-200">
                <div className="text-xs font-bold text-slate-900 mb-2">
                  AerSimulator Bitstring Measurement Distribution ({workflow.final_dashboard.quantum_circuit.shots} shots)
                </div>
                <div className="h-60 w-full shrink-0">
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={workflow.final_dashboard.quantum_circuit.measurement_histogram}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="bitstring" tick={{ fontSize: 10, fontFamily: 'monospace' }} />
                      <YAxis tick={{ fontSize: 11 }} unit="%" />
                      <Tooltip />
                      <Bar dataKey="probability_percent" radius={[6, 6, 0, 0]}>
                        {workflow.final_dashboard.quantum_circuit.measurement_histogram.map((entry, idx) => (
                          <Cell key={idx} fill={entry.is_optimal ? '#059669' : '#6366f1'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'config' && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 bg-emerald-50/70 border border-emerald-200 rounded-xl p-4">
                <div>
                  <div className="text-xs font-bold text-emerald-900 flex items-center gap-1.5">
                    <Sliders className="w-4 h-4 text-emerald-600" />
                    Selected Optimal Operating Configuration: |{workflow.final_dashboard.optimized_configuration.recommended_bitstring}⟩
                  </div>
                  <div className="text-[11px] text-emerald-700 mt-0.5">
                    {workflow.final_dashboard.optimized_configuration.objective_specification.goal}
                  </div>
                </div>
                <button
                  onClick={handleApplyOptimized}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold cursor-pointer"
                >
                  Apply to Simulator
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
                {workflow.final_dashboard.optimized_configuration.objective_specification.controllable_variables.map((v) => {
                  const bit = workflow.final_dashboard.optimized_configuration.recommended_bitstring[v.index];
                  return (
                    <div key={v.index} className="bg-slate-50 rounded-xl p-3 border border-slate-200">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-800">{v.symbol} · {v.name}</span>
                        <span className={`font-mono font-bold px-1.5 py-0.5 rounded ${bit === '1' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-700'}`}>
                          {bit}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-600 mt-1">
                        {bit === '1' ? v.on_label : v.off_label}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
