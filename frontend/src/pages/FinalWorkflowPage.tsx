import React, { useState, useEffect } from 'react';
import {
  Play,
  Cpu,
  Satellite,
  BrainCircuit,
  BarChart3,
  Terminal,
  Sparkles,
  CheckCircle2,
  ArrowRight,
  AlertTriangle,
  Sliders,
  TrendingDown,
  Atom,
  Radio,
  Cloud,
  FileText,
  Download,
  Database,
  Check,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
} from 'recharts';
import {
  ChannelParameters,
  SimulationResult,
  UnifiedWorkflowResponse,
} from '../types/quantum';
import {
  executeUnifiedWorkflow,
  getPdfReportUrl,
  getCsvReportUrl,
  getDatasetCsvExportUrl,
} from '../services/api';
import { LossVsDistanceChart } from '../charts/LossVsDistanceChart';
import { QberVsDistanceChart } from '../charts/QberVsDistanceChart';
import { SkrVsDistanceChart } from '../charts/SkrVsDistanceChart';
import { PageId } from '../components/Sidebar';
import { DataCleaningSection } from '../components/DataCleaningSection';

interface Props {
  parameters: ChannelParameters;
  onApplyParameters: (params: ChannelParameters) => void;
  onSimulationSynced: (sim: SimulationResult) => void;
  onNavigate: (page: PageId) => void;
}

type FinalDashboardTab =
  | 'channel'
  | 'bb84'
  | 'entanglement'
  | 'qber_skr'
  | 'circuit'
  | 'config'
  | 'reports';

const OVERALL_FLOW = [
  { label: 'Raw Datasets', sub: 'CelesTrak + NASA/POWER', icon: Database },
  { label: 'Data Cleaning & Preprocessing', sub: '6-stage validation', icon: CheckCircle2 },
  { label: 'Satellite & Channel Modelling', sub: 'LEO → HAP → Ground', icon: Satellite },
  { label: 'Quantum Simulation', sub: 'BB84 / Entanglement', icon: Atom },
  { label: 'Optimization', sub: 'QUBO / QAOA', icon: Cpu },
  { label: 'Results & Reports', sub: 'Compare · PDF / CSV', icon: FileText },
];

export const FinalWorkflowPage: React.FC<Props> = ({
  parameters,
  onApplyParameters,
  onSimulationSynced,
  onNavigate,
}) => {
  const [recordId, setRecordId] = useState<number>(1);
  const [useDatasetWeather, setUseDatasetWeather] = useState<boolean>(true);
  const [satelliteId, setSatelliteId] = useState<string>('micius');
  const [bellState, setBellState] = useState<string>('phi_plus');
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
        record_id: recordId,
        use_dataset_weather: useDatasetWeather,
        satellite_id: satelliteId,
        bell_state: bellState,
        include_entanglement: true,
        entanglement_shots: 4096,
        elevation_deg: elevationDeg,
        min_skr_kbps: minSkrKbps,
        max_qber_percent: 11.0,
        qaoa_layers: 3,
        shots: 1024,
        max_iterations: 60,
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
      ...workflow.final_dashboard.optimized_configuration.recommended_parameters,
    });
    setApplied(true);
    setTimeout(() => setApplied(false), 3500);
  };

  const ent = workflow?.entanglement_engine;
  const hops = workflow?.bb84_relay_hops;
  const simId = workflow?.report_links?.simulation_id ?? workflow?.classical_simulation?.id;

  return (
    <div className="space-y-5 max-w-7xl mx-auto pb-12">
      {/* Top Control Bar */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-2.5 py-0.5 rounded-full border border-sky-200">
                SatQKD-Relay · UC-098
              </span>
              <span className="text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                End-to-End 10-Step Workflow
              </span>
            </div>
            <h1 className="text-xl font-bold text-slate-900 mt-1.5">
              End-to-End Data Flow &amp; Hybrid Simulation Workflow
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Data Sources → Data Cleaning &amp; Preprocessing → Satellite &amp; Channel Modelling → BB84 &amp; Entanglement/CHSH → QUBO/QAOA → Validation &amp; Reports.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={runPipeline}
              disabled={isRunning}
              className="px-4 py-2 rounded-xl text-xs font-bold bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white flex items-center gap-2 transition-colors shadow-sm cursor-pointer"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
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

        {/* Scenario Inputs (Step 3) */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-3 pt-3 border-t border-slate-100 text-xs">
          <label className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/80 block">
            <span className="text-[10.5px] font-semibold text-slate-600 block mb-1">NASA Record # (1–8760)</span>
            <input
              type="number"
              min={1}
              max={8760}
              value={recordId}
              onChange={(e) => setRecordId(Math.min(8760, Math.max(1, Number(e.target.value) || 1)))}
              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 font-mono font-semibold text-slate-900"
            />
          </label>

          <label className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/80 block">
            <span className="text-[10.5px] font-semibold text-slate-600 block mb-1">Satellite Preset</span>
            <select
              value={satelliteId}
              onChange={(e) => setSatelliteId(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 font-semibold text-slate-900"
            >
              <option value="micius">Micius (500 km)</option>
              <option value="iss">ISS (420 km)</option>
              <option value="tiangong">Tiangong (390 km)</option>
              <option value="starlink">Starlink (550 km)</option>
              <option value="qeyssat">QEYSSat (600 km)</option>
              <option value="noaa20">NOAA-20 (825 km)</option>
            </select>
          </label>

          <label className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/80 block">
            <span className="text-[10.5px] font-semibold text-slate-600 block mb-1">Bell State (Step 7)</span>
            <select
              value={bellState}
              onChange={(e) => setBellState(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 font-mono font-semibold text-violet-800"
            >
              <option value="phi_plus">Φ⁺ (|00⟩+|11⟩)/√2</option>
              <option value="phi_minus">Φ⁻ (|00⟩−|11⟩)/√2</option>
              <option value="psi_plus">Ψ⁺ (|01⟩+|10⟩)/√2</option>
              <option value="psi_minus">Ψ⁻ (|01⟩−|10⟩)/√2</option>
            </select>
          </label>

          <div className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/80">
            <div className="flex justify-between text-[10.5px] font-semibold text-slate-600 mb-1">
              <span>Elevation</span>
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

          <div className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/80 flex flex-col justify-between">
            <div className="flex justify-between text-[10.5px] font-semibold text-slate-600 mb-1">
              <span>Min SKR</span>
              <span className="font-mono text-emerald-700">≥ {minSkrKbps.toFixed(0)} kbps</span>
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
            <label className="flex items-center gap-1.5 text-[10px] text-slate-600 mt-1 cursor-pointer">
              <input
                type="checkbox"
                checked={useDatasetWeather}
                onChange={(e) => setUseDatasetWeather(e.target.checked)}
                className="rounded accent-sky-600"
              />
              <span>Use cleaned weather row</span>
            </label>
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

      {/* SECTIONS 1 & 2: Data Sources + Data Cleaning & Preprocessing */}
      {workflow?.data_cleaning ? (
        <DataCleaningSection
          report={workflow.data_cleaning}
          compact
          onOpenDatasetPortal={() => onNavigate('dataset')}
        />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200/90 p-5 text-xs text-slate-500 flex items-center gap-2">
          <Database className="w-4 h-4 text-sky-600" />
          <span>{isRunning ? 'Loading & auditing CelesTrak and NASA/POWER datasets...' : 'Click Execute Full Workflow to run Data Cleaning & Preprocessing.'}</span>
        </div>
      )}

      {/* Main Grid: Sections 3–5 (Left 8 cols) + Section 6 10-Step Workflow (Right 4 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 space-y-5">
          {/* SECTION 3: Satellite & Channel Modelling */}
          <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-700 bg-indigo-50 px-2.5 py-0.5 rounded-full border border-indigo-200">
                  Stage 3 · Satellite &amp; Channel Modelling
                </span>
                <h2 className="text-sm font-bold text-slate-900 mt-1">
                  Orbit Propagation · Link Geometry · Optical Channel Model
                </h2>
              </div>
              {workflow && (
                <span className="text-[10px] font-mono text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-full font-bold">
                  {workflow.classical_engine.satellite_geometry.visibility_window_open === false ? 'LOS Closed' : 'LOS Window Open'}
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs font-semibold text-slate-800">
              <span className="flex items-center gap-1.5">
                <Satellite className="w-4 h-4 text-indigo-600" />
                LEO ({parameters.satellite_altitude} km)
              </span>
              <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              <span className="text-[11px] font-mono text-indigo-700">
                {workflow?.classical_engine.satellite_geometry.leo_hap_distance_km != null
                  ? `${workflow.classical_engine.satellite_geometry.leo_hap_distance_km} km`
                  : 'Space Segment'}
              </span>
              <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              <span className="flex items-center gap-1.5">
                <Cloud className="w-4 h-4 text-sky-600" />
                HAP ({parameters.has_relay ? `${parameters.relay_altitude} km` : 'Bypassed'})
              </span>
              <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              <span className="text-[11px] font-mono text-sky-700">
                {workflow?.classical_engine.satellite_geometry.hap_ground_distance_km != null && parameters.has_relay
                  ? `${workflow.classical_engine.satellite_geometry.hap_ground_distance_km} km`
                  : 'Direct'}
              </span>
              <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
              <span className="flex items-center gap-1.5">
                <Radio className="w-4 h-4 text-emerald-600" />
                Ground (14°N, 78°E)
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-2.5">
                <div className="text-[10px] text-slate-500">Slant Range / El</div>
                <div className="font-mono font-bold text-slate-900 mt-0.5">
                  {workflow ? `${workflow.classical_engine.satellite_geometry.slant_range_km} km · ${elevationDeg}°` : '—'}
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-2.5">
                <div className="text-[10px] text-slate-500">Geometric (η_geo)</div>
                <div className="font-mono font-bold text-indigo-700 mt-0.5">
                  {workflow ? `${workflow.final_dashboard.channel_performance.geometric_loss_db} dB` : '—'}
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-2.5">
                <div className="text-[10px] text-slate-500">Atmosphere (η_atm)</div>
                <div className="font-mono font-bold text-teal-700 mt-0.5">
                  {workflow ? `${workflow.final_dashboard.channel_performance.atmospheric_loss_db} dB` : '—'}
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-2.5">
                <div className="text-[10px] text-slate-500">Total Loss (dB)</div>
                <div className="font-mono font-bold text-slate-900 mt-0.5">
                  {workflow ? `${workflow.classical_engine.channel_loss_db} dB` : '—'}
                </div>
              </div>
            </div>
          </div>

          {/* SECTION 4: Quantum Simulation Engine (BB84 + Entanglement & CHSH) */}
          <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-violet-700 bg-violet-50 px-2.5 py-0.5 rounded-full border border-violet-200">
                  Stage 4 · Quantum Simulation Engine (within Quantum Simulator)
                </span>
                <h2 className="text-sm font-bold text-slate-900 mt-1">
                  BB84 QKD (Trusted HAP Relay) &amp; Entanglement / CHSH
                </h2>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('simulation')}
                className="text-xs font-semibold text-violet-700 hover:underline cursor-pointer"
              >
                Open Quantum Simulator →
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5 text-xs">
              {/* BB84 Trusted HAP Relay */}
              <div className="rounded-xl border border-sky-200 bg-sky-50/40 p-3.5 space-y-2">
                <div className="font-bold text-sky-900 flex items-center gap-1.5">
                  <Radio className="w-4 h-4 text-sky-600" />
                  <span>BB84 QKD (Per-Hop Trusted Relay)</span>
                </div>
                {hops ? (
                  <div className="space-y-1.5 font-mono text-[11px]">
                    <div className="bg-white rounded-lg border border-sky-200/70 p-2 flex justify-between">
                      <span className="font-sans font-semibold text-slate-700">{hops.leo_hap.label}</span>
                      <span className="text-slate-900 font-bold">
                        QBER {hops.leo_hap.qber_percent.toFixed(2)}% · {Math.round(hops.leo_hap.skr_bps).toLocaleString()} bps
                      </span>
                    </div>
                    {hops.hap_ground && (
                      <div className="bg-white rounded-lg border border-sky-200/70 p-2 flex justify-between">
                        <span className="font-sans font-semibold text-slate-700">{hops.hap_ground.label}</span>
                        <span className="text-slate-900 font-bold">
                          QBER {hops.hap_ground.qber_percent.toFixed(2)}% · {Math.round(hops.hap_ground.skr_bps).toLocaleString()} bps
                        </span>
                      </div>
                    )}
                    <div className="text-[10.5px] font-sans text-sky-800 pt-0.5">
                      End-to-end bottleneck SKR: <strong className="font-mono">{Math.round(hops.end_to_end_bottleneck_skr_bps).toLocaleString()} bps</strong>
                    </div>
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400">Awaiting execution...</div>
                )}
              </div>

              {/* Entanglement & CHSH */}
              <div className="rounded-xl border border-violet-200 bg-violet-50/40 p-3.5 space-y-2">
                <div className="font-bold text-violet-900 flex items-center justify-between gap-1.5">
                  <span className="flex items-center gap-1.5">
                    <Atom className="w-4 h-4 text-violet-600" />
                    <span>Entanglement &amp; CHSH (Qiskit Aer)</span>
                  </span>
                  {ent && (
                    <span className="font-mono text-[10px] text-violet-700">{ent.execution_time_ms.toFixed(0)} ms</span>
                  )}
                </div>
                {ent ? (
                  <div className="grid grid-cols-2 gap-1.5 font-mono text-[11px]">
                    <div className="bg-white rounded-lg border border-violet-200/70 p-2">
                      <div className="font-sans text-[10px] text-slate-500">Bell State</div>
                      <div className="font-bold text-violet-800">{ent.bell_state.ket}</div>
                    </div>
                    <div className="bg-white rounded-lg border border-violet-200/70 p-2">
                      <div className="font-sans text-[10px] text-slate-500">CHSH |S|</div>
                      <div className={`font-bold ${ent.chsh.inequality_violated ? 'text-emerald-700' : 'text-amber-700'}`}>
                        {ent.chsh.s_abs.toFixed(3)} {ent.chsh.inequality_violated ? '✓ > 2' : '≤ 2'}
                      </div>
                    </div>
                    <div className="bg-white rounded-lg border border-violet-200/70 p-2">
                      <div className="font-sans text-[10px] text-slate-500">Entropy S(ρA)</div>
                      <div className="font-bold text-slate-900">{ent.verification.metrics.von_neumann_entropy_a_bits.toFixed(3)} bit</div>
                    </div>
                    <div className="bg-white rounded-lg border border-violet-200/70 p-2">
                      <div className="font-sans text-[10px] text-slate-500">Fidelity (Aer)</div>
                      <div className="font-bold text-emerald-700">{ent.verification.metrics.bell_state_fidelity.toFixed(3)}</div>
                    </div>
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400">Awaiting execution...</div>
                )}
              </div>
            </div>
          </div>

          {/* SECTION 5: Optimization & Validation */}
          <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-amber-800 bg-amber-50 px-2.5 py-0.5 rounded-full border border-amber-200">
                  Stage 5 · Optimization &amp; Validation
                </span>
                <h2 className="text-sm font-bold text-slate-900 mt-1">
                  QUBO Formulation → Classical Solver → QAOA (Qiskit/Aer) → Validation &amp; Compare
                </h2>
              </div>
              {workflow && (
                <span className="text-[10px] font-mono text-slate-500">
                  QAOA {workflow.quantum_engine.execution_time_ms.toFixed(0)} ms
                </span>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
                <div className="font-bold text-slate-800 flex items-center gap-1">
                  <Cpu className="w-3.5 h-3.5 text-indigo-600" />
                  QUBO / QAOA Optimizer
                </div>
                {workflow ? (
                  <div className="text-[11px] text-slate-600 mt-1 space-y-0.5">
                    <div>{workflow.quantum_engine.qubo_variables} vars · {workflow.quantum_engine.ising_terms} Ising terms · p={workflow.quantum_engine.qaoa_layers_p}</div>
                    <div>Optimal: <strong className="font-mono text-indigo-700">|{workflow.quantum_engine.recommended_bitstring}⟩</strong> · QBER <strong className="text-emerald-700">{workflow.quantum_engine.qaoa_qber_percent}%</strong></div>
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400 mt-1">Awaiting run...</div>
                )}
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
                <div className="font-bold text-slate-800 flex items-center gap-1">
                  <BrainCircuit className="w-3.5 h-3.5 text-amber-600" />
                  AI Prediction (Random Forest)
                </div>
                {workflow ? (
                  <div className="text-[11px] text-slate-600 mt-1 space-y-0.5">
                    <div>Predicted QBER <strong>{workflow.validation_engine.ai_prediction.predicted_qber_percent}%</strong></div>
                    <div>Loss <strong>{workflow.validation_engine.ai_prediction.predicted_channel_loss_db} dB</strong> (Δ {workflow.validation_engine.ai_prediction.qber_residual_vs_classical}%)</div>
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400 mt-1">Awaiting run...</div>
                )}
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3">
                <div className="font-bold text-slate-800 flex items-center gap-1">
                  <BarChart3 className="w-3.5 h-3.5 text-emerald-600" />
                  Statistical Validation (MC)
                </div>
                {workflow ? (
                  <div className="text-[11px] text-slate-600 mt-1 space-y-0.5">
                    <div>{workflow.validation_engine.statistical_analysis.monte_carlo_iterations} runs · Mean <strong>{workflow.validation_engine.statistical_analysis.mean_qber_percent}%</strong></div>
                    <div>95% CI [{workflow.validation_engine.statistical_analysis.ci_95_lower_percent}% – {workflow.validation_engine.statistical_analysis.ci_95_upper_percent}%]</div>
                  </div>
                ) : (
                  <div className="text-[11px] text-slate-400 mt-1">Awaiting run...</div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* SECTION 6: 10-Step End-to-End Workflow Status Checklist */}
        <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col">
          <span className="text-[10px] font-bold uppercase tracking-wider text-violet-700 bg-violet-50 px-2.5 py-0.5 rounded-full border border-violet-200 self-start">
            Stage 6 · End-to-End Workflow (10 Steps)
          </span>
          <h2 className="text-sm font-bold text-slate-900 mt-1.5 mb-3">Execution Trace</h2>
          <div className="space-y-2 flex-1">
            {(workflow?.workflow_steps ?? [
              { step: 1, title: 'Load datasets (CelesTrak & NASA/POWER)', status: 'pending', metric: 'Waiting' },
              { step: 2, title: 'Clean, validate and preprocess data', status: 'pending', metric: 'Waiting' },
              { step: 3, title: 'Select satellite, scenario date/time and HAP altitude', status: 'pending', metric: 'Waiting' },
              { step: 4, title: 'Propagate orbit & compute link geometry', status: 'pending', metric: 'Waiting' },
              { step: 5, title: 'Model optical channel using weather data', status: 'pending', metric: 'Waiting' },
              { step: 6, title: 'Run BB84 QKD (LEO–HAP and HAP–Ground)', status: 'pending', metric: 'Waiting' },
              { step: 7, title: 'Run Entanglement & CHSH simulation', status: 'pending', metric: 'Waiting' },
              { step: 8, title: 'Optimize link using QUBO and QAOA', status: 'pending', metric: 'Waiting' },
              { step: 9, title: 'Compare results (baseline vs optimized)', status: 'pending', metric: 'Waiting' },
              { step: 10, title: 'Visualize outputs and export reports', status: 'pending', metric: 'Waiting' },
            ]).map((st) => {
              const done = st.status === 'completed';
              return (
                <div
                  key={st.step}
                  className={`rounded-xl border px-3 py-2 flex items-start gap-2.5 text-xs ${
                    done
                      ? 'bg-emerald-50/45 border-emerald-200/80'
                      : 'bg-slate-50/70 border-slate-200/70'
                  }`}
                >
                  <span
                    className={`w-5 h-5 rounded-full text-[10px] font-bold flex items-center justify-center shrink-0 mt-0.5 ${
                      done ? 'bg-emerald-600 text-white' : 'bg-slate-200 text-slate-600'
                    }`}
                  >
                    {done ? <Check className="w-3 h-3" /> : st.step}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="font-semibold text-slate-900 leading-tight">{st.title}</div>
                    <div className="text-[10.5px] font-mono text-slate-500 mt-0.5 truncate">{st.metric}</div>
                  </div>
                </div>
              );
            })}
          </div>
          {workflow && (
            <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between text-[11px] font-mono text-slate-500">
              <span>Total Runtime</span>
              <span className="font-bold text-slate-800">{workflow.total_execution_time_ms.toFixed(0)} ms</span>
            </div>
          )}
        </div>
      </div>

      {/* SECTION 7: Output & Dashboard (7 Final Deliverables) */}
      {workflow && (
        <div className="bg-white rounded-2xl border border-emerald-200/90 shadow-xs p-5 space-y-4">
          <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-3 border-b border-slate-100 pb-3.5">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                Stage 7 · Output &amp; Dashboard (Final Deliverables)
              </span>
              <h2 className="text-base font-bold text-slate-900 mt-1">
                Satellite &amp; Channel · BB84 · Entanglement &amp; CHSH · Optimization · Reports &amp; Export
              </h2>
            </div>

            <div className="flex flex-wrap gap-1 bg-slate-100 p-1 rounded-xl border border-slate-200 text-xs">
              {[
                { id: 'channel' as FinalDashboardTab, label: 'Channel' },
                { id: 'bb84' as FinalDashboardTab, label: 'BB84 Per-Hop' },
                { id: 'entanglement' as FinalDashboardTab, label: 'Entanglement & CHSH' },
                { id: 'qber_skr' as FinalDashboardTab, label: 'QBER & SKR' },
                { id: 'circuit' as FinalDashboardTab, label: 'QAOA Circuit' },
                { id: 'config' as FinalDashboardTab, label: 'Optimized Config' },
                { id: 'reports' as FinalDashboardTab, label: 'Reports & Export' },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id)}
                  className={`px-2.5 py-1.5 rounded-lg font-medium transition-all cursor-pointer whitespace-nowrap ${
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
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <LossVsDistanceChart data={workflow.final_dashboard.channel_performance.loss_vs_distance_curve} />
                <QberVsDistanceChart data={workflow.final_dashboard.channel_performance.distance_performance_curve} />
              </div>
            </div>
          )}

          {activeTab === 'bb84' && hops && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              {[hops.leo_hap, ...(hops.hap_ground ? [hops.hap_ground] : [])].map((hop) => (
                <div key={hop.label} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-900">{hop.label} ({hop.distance_km} km)</span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                      hop.is_secure ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-rose-50 text-rose-700 border-rose-200'
                    }`}>
                      {hop.is_secure ? 'SECURE' : 'ABORT'}
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 font-mono">
                    <div className="bg-white rounded-lg border border-slate-200 p-2 text-center">
                      <div className="font-sans text-[10px] text-slate-500">Loss</div>
                      <div className="font-bold text-slate-900">{hop.channel_loss_db.toFixed(1)} dB</div>
                    </div>
                    <div className="bg-white rounded-lg border border-slate-200 p-2 text-center">
                      <div className="font-sans text-[10px] text-slate-500">QBER</div>
                      <div className="font-bold text-sky-700">{hop.qber_percent.toFixed(2)}%</div>
                    </div>
                    <div className="bg-white rounded-lg border border-slate-200 p-2 text-center">
                      <div className="font-sans text-[10px] text-slate-500">SKR</div>
                      <div className="font-bold text-emerald-700">{Math.round(hop.skr_bps).toLocaleString()} bps</div>
                    </div>
                  </div>
                  <div className="text-[11px] text-slate-600">
                    Sifted key length: <strong className="font-mono">{hop.sifted_bits.toLocaleString()}</strong> bits (5,000 sent pulses)
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeTab === 'entanglement' && ent && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-center">
              <div className="lg:col-span-7 grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                <div className="rounded-xl bg-violet-50 border border-violet-200 p-3">
                  <div className="text-violet-700 text-[10px] font-bold">Bell State</div>
                  <div className="font-mono font-bold text-lg text-violet-900 mt-0.5">{ent.bell_state.ket}</div>
                  <div className="text-[10.5px] font-mono text-slate-600">{ent.bell_state.equation}</div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                  <div className="text-slate-500 text-[10px] font-bold">Von Neumann Entropy</div>
                  <div className="font-mono font-bold text-lg text-slate-900 mt-0.5">
                    {ent.verification.metrics.von_neumann_entropy_a_bits.toFixed(3)} bit
                  </div>
                  <div className="text-[10.5px] text-slate-500">Concurrence: {ent.verification.metrics.concurrence.toFixed(3)}</div>
                </div>
                <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3">
                  <div className="text-emerald-700 text-[10px] font-bold">Bell-State Fidelity</div>
                  <div className="font-mono font-bold text-lg text-emerald-800 mt-0.5">
                    {ent.verification.metrics.bell_state_fidelity.toFixed(3)}
                  </div>
                  <div className="text-[10.5px] text-emerald-700">{ent.verification.classification}</div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                  <div className="text-slate-500 text-[10px] font-bold">CHSH |S|</div>
                  <div className="font-mono font-bold text-lg text-violet-700 mt-0.5">{ent.chsh.s_abs.toFixed(3)}</div>
                  <div className="text-[10.5px] text-slate-500">Signed: {ent.chsh.s_signed_exact.toFixed(3)}</div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                  <div className="text-slate-500 text-[10px] font-bold">Satellite Link Loss</div>
                  <div className="font-mono font-bold text-lg text-slate-900 mt-0.5">
                    {ent.satellite_distribution.metrics.total_loss_db.toFixed(1)} dB
                  </div>
                  <div className="text-[10.5px] text-slate-500">
                    {Math.round(ent.satellite_distribution.metrics.coincidence_rate_cps).toLocaleString()} cps
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                  <div className="text-slate-500 text-[10px] font-bold">Violation</div>
                  <div className={`font-bold text-sm mt-1 ${ent.chsh.inequality_violated ? 'text-emerald-700' : 'text-amber-700'}`}>
                    {ent.chsh.inequality_violated ? 'Yes (|S| > 2)' : 'No (≤ 2)'}
                  </div>
                  <div className="text-[10.5px] text-slate-500">Max 2√2 ≈ 2.828</div>
                </div>
              </div>
              <div className="lg:col-span-5 h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ent.chsh.comparison_bars} margin={{ top: 18, right: 8, left: -16, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="label" tick={{ fontSize: 10.5, fill: '#334155', fontWeight: 600 }} interval={0} />
                    <YAxis domain={[0, 3.2]} tick={{ fontSize: 10.5, fill: '#64748b' }} />
                    <Tooltip />
                    <ReferenceLine y={2} stroke="#ef4444" strokeDasharray="4 4" />
                    <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={48}>
                      {ent.chsh.comparison_bars.map((entry) => (
                        <Cell
                          key={entry.label}
                          fill={entry.kind === 'classical' ? '#0ea5e9' : entry.kind === 'simulated' ? '#7c3aed' : '#4338ca'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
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

          {activeTab === 'reports' && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <a
                href={simId ? getPdfReportUrl(simId) : '#'}
                target="_blank"
                rel="noreferrer"
                className="rounded-xl border border-slate-200 hover:border-sky-300 bg-slate-50 hover:bg-sky-50/40 p-4 flex items-center gap-3 transition-colors"
              >
                <FileText className="w-5 h-5 text-rose-600 shrink-0" />
                <div>
                  <div className="font-bold text-slate-900">Download PDF Report</div>
                  <div className="text-[11px] text-slate-500">Scenario summary, link budget &amp; verification</div>
                </div>
              </a>
              <a
                href={simId ? getCsvReportUrl(simId) : '#'}
                target="_blank"
                rel="noreferrer"
                className="rounded-xl border border-slate-200 hover:border-sky-300 bg-slate-50 hover:bg-sky-50/40 p-4 flex items-center gap-3 transition-colors"
              >
                <Download className="w-5 h-5 text-emerald-600 shrink-0" />
                <div>
                  <div className="font-bold text-slate-900">Download Simulation CSV</div>
                  <div className="text-[11px] text-slate-500">Tables &amp; numerical outputs</div>
                </div>
              </a>
              <a
                href={getDatasetCsvExportUrl()}
                target="_blank"
                rel="noreferrer"
                className="rounded-xl border border-slate-200 hover:border-sky-300 bg-slate-50 hover:bg-sky-50/40 p-4 flex items-center gap-3 transition-colors"
              >
                <Database className="w-5 h-5 text-sky-600 shrink-0" />
                <div>
                  <div className="font-bold text-slate-900">Export Cleaned Dataset CSV</div>
                  <div className="text-[11px] text-slate-500">8,760 hourly rows + physical projections</div>
                </div>
              </a>
            </div>
          )}
        </div>
      )}

      {/* Overall Data Flow Architecture Bar */}
      <div className="bg-slate-900 text-white rounded-2xl border border-slate-800 p-4">
        <div className="text-[10px] font-bold uppercase tracking-wider text-sky-300 mb-2.5">
          Overall Data Flow (Architecture)
        </div>
        <div className="flex flex-wrap lg:flex-nowrap items-center justify-between gap-2">
          {OVERALL_FLOW.map((step, i) => {
            const Icon = step.icon;
            return (
              <React.Fragment key={step.label}>
                <div className="flex-1 min-w-[140px] rounded-xl bg-slate-800/80 border border-slate-700/80 px-3 py-2 flex items-center gap-2">
                  <Icon className="w-4 h-4 text-sky-400 shrink-0" />
                  <div className="min-w-0">
                    <div className="text-[11px] font-bold truncate">{step.label}</div>
                    <div className="text-[9.5px] text-slate-400 truncate">{step.sub}</div>
                  </div>
                </div>
                {i < OVERALL_FLOW.length - 1 && (
                  <ArrowRight className="w-4 h-4 text-sky-400 shrink-0 hidden lg:block" />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </div>
  );
};
