import React from 'react';
import {
  Activity,
  ArrowRight,
  BarChart3,
  BookmarkCheck,
  BrainCircuit,
  CheckCircle2,
  Cpu,
  Database,
  FileText,
  GitCompare,
  Layers,
  Microscope,
  Play,
  Radio,
  Rocket,
  Satellite,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Sparkles,
  Workflow,
  Zap,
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
} from 'recharts';
import {
  ChannelParameters,
  GroundStationConfig,
  RealisticSimulationResult,
  RecentSimulation,
  ScenarioResponse,
  SimulationResult,
} from '../types/quantum';
import { PageId } from '../components/Sidebar';
import { ThreeParamSyndromePanel } from '../components/ThreeParamSyndromePanel';

interface Props {
  parameters: ChannelParameters;
  currentResult: SimulationResult | null;
  realisticResult: RealisticSimulationResult | null;
  recentSimulations: RecentSimulation[];
  scenarios: ScenarioResponse[];
  groundStation: GroundStationConfig;
  isBackendConnected: boolean;
  isSimulating: boolean;
  onNavigate: (page: PageId) => void;
  onRunSimulation: () => void;
  onRunDemo: () => void;
}

const PIPELINE_STAGES: {
  step: number;
  title: string;
  subtitle: string;
  detail: string;
  target: PageId;
  color: string;
}[] = [
  {
    step: 1,
    title: 'Telemetry & Datasets',
    subtitle: 'CelesTrak + NASA MERRA-2',
    detail: '14,120 LEO orbits & 8,760 hourly weather records',
    target: 'dataset',
    color: 'border-sky-200 bg-sky-50/70',
  },
  {
    step: 2,
    title: 'Two-Hop FSO Channel',
    subtitle: 'LEO → HAP → Ground',
    detail: 'Diffraction, Kim/Kruse extinction, turbulence & pointing',
    target: 'channel',
    color: 'border-cyan-200 bg-cyan-50/70',
  },
  {
    step: 3,
    title: 'BB84 QKD & Security',
    subtitle: 'Protocol & Eve Detection',
    detail: 'Sifting, QBER vs 11% threshold, asymptotic SKR',
    target: 'quantum-simulation',
    color: 'border-emerald-200 bg-emerald-50/70',
  },
  {
    step: 4,
    title: 'AI / ML Surrogates',
    subtitle: 'Random Forest Models',
    detail: 'Predicts optical loss, QBER, SKR & security class',
    target: 'dataset',
    color: 'border-violet-200 bg-violet-50/70',
  },
  {
    step: 5,
    title: 'Hybrid QAOA Engine',
    subtitle: '6Q & 9Q One-Hot QUBO',
    detail: 'Qiskit + AerSimulator COBYLA variational optimization',
    target: 'optimization',
    color: 'border-indigo-200 bg-indigo-50/70',
  },
  {
    step: 6,
    title: 'Syndrome & Reports',
    subtitle: 'Hamming(7,4) + PDF/CSV',
    detail: 'Public (H, d) decoding & verification exports',
    target: 'report',
    color: 'border-amber-200 bg-amber-50/70',
  },
];

const THREE_PARAM_SPECS = [
  {
    name: 'Beam Divergence Angle (θb)',
    choices: 'Low (5 µrad) • Medium (10 µrad) • High (20 µrad)',
    impact: 'Trades diffraction spreading loss against sensitivity to pointing jitter.',
  },
  {
    name: 'Pointing Control Mode',
    choices: 'Mode A (3.0 µrad) • Mode B (1.2 µrad) • Mode C (0.5 µrad)',
    impact: 'Balances residual RMS jitter against insertion loss & link duty cycle.',
  },
  {
    name: 'Detector Gate Width (tg)',
    choices: '0.5 ns • 1.0 ns • 1.5 ns',
    impact: 'Balances signal-photon timing capture against background & dark counts.',
  },
];

const PROTOTYPE_MODULES: {
  group: string;
  accent: string;
  items: {
    id: PageId;
    title: string;
    desc: string;
    badge: string;
    icon: React.FC<{ className?: string }>;
  }[];
}[] = [
  {
    group: 'Core Simulation & Analysis',
    accent: 'text-sky-700 bg-sky-50 border-sky-200',
    items: [
      {
        id: 'dashboard',
        title: 'Quick Launcher',
        desc: 'Interactive scenario, distance, weather & Eve toggles to launch a run.',
        badge: 'Interactive',
        icon: Sparkles,
      },
      {
        id: 'workflow',
        title: 'Final Unified Workflow',
        desc: 'Runs Dataset → Channel → BB84 → ML → QAOA end-to-end in one click.',
        badge: 'End-to-End',
        icon: Workflow,
      },
      {
        id: 'simulation',
        title: 'Simulation Studio',
        desc: 'Full BB84 optical channel execution with Monte Carlo statistics.',
        badge: 'Run',
        icon: Rocket,
      },
      {
        id: 'results',
        title: 'Results & Bit Trace',
        desc: 'Link budget breakdown, security status & Alice/Bob qubit bit trace.',
        badge: 'KPIs',
        icon: BarChart3,
      },
      {
        id: 'analysis',
        title: 'Analysis Graphs',
        desc: 'QBER vs distance/loss/turbulence/pointing & SKR performance curves.',
        badge: 'Charts',
        icon: Microscope,
      },
      {
        id: 'compare',
        title: 'Relay vs Direct Compare',
        desc: 'Side-by-side comparison across Scenarios A–F and HAP relay gain.',
        badge: 'Benchmark',
        icon: GitCompare,
      },
    ],
  },
  {
    group: 'Quantum & AI Engines',
    accent: 'text-indigo-700 bg-indigo-50 border-indigo-200',
    items: [
      {
        id: 'optimization',
        title: 'QUBO & QAOA Optimizer',
        desc: '6-qubit operating QAOA + 9-qubit 3-parameter QAOA + syndrome decoder.',
        badge: 'Qiskit',
        icon: Cpu,
      },
      {
        id: 'quantum-simulation',
        title: 'NQM Live 3D Studio',
        desc: 'Real-time 3D satellite–HAP–ground optical canvas & BB84 protocol lab.',
        badge: '3D Canvas',
        icon: Radio,
      },
      {
        id: 'dataset',
        title: 'NASA MERRA-2 & LEO ML',
        desc: 'Explore 14,120 CelesTrak LEO orbits, 8,760 weather rows & RF predictors.',
        badge: 'AI / Data',
        icon: Database,
      },
      {
        id: 'parameters',
        title: 'Detailed Optical Bench',
        desc: 'Fine-tune transmitter, aperture, detector, FEC, Cn² & pointing jitter.',
        badge: 'Physics',
        icon: Sliders,
      },
      {
        id: 'channel',
        title: 'Channel Physics Inspector',
        desc: 'Inspect geometric, atmospheric, scintillation & pointing loss models.',
        badge: 'Two-Hop',
        icon: Satellite,
      },
    ],
  },
  {
    group: 'Presets, Verification & Export',
    accent: 'text-emerald-700 bg-emerald-50 border-emerald-200',
    items: [
      {
        id: 'scenario',
        title: 'Scenario Presets (A–F)',
        desc: 'Browse nominal, extended-orbit, fog, turbulence & custom presets.',
        badge: 'Presets',
        icon: BookmarkCheck,
      },
      {
        id: 'report',
        title: 'PDF & CSV Reports',
        desc: 'Export structured verification reports & simulation datasets.',
        badge: 'Export',
        icon: FileText,
      },
      {
        id: 'settings',
        title: 'Settings & Ground Stations',
        desc: 'Switch Simple / Research mode, select ground station & global defaults.',
        badge: 'Config',
        icon: Settings,
      },
    ],
  },
];

const TECH_STACK = [
  { label: 'Frontend', value: 'React 19 • Vite 8 • TypeScript • Tailwind v4 • Recharts' },
  { label: 'Backend', value: 'FastAPI • Python • SQLite • ReportLab PDF' },
  { label: 'Quantum Engine', value: 'Qiskit 2 • Qiskit Aer (AerSimulator) • SamplerV2-Ready' },
  { label: 'Science & AI', value: 'NumPy • SciPy • Scikit-learn • Skyfield • SGP4' },
];

export const OverviewDashboardPage: React.FC<Props> = ({
  parameters,
  currentResult,
  realisticResult,
  recentSimulations,
  scenarios,
  groundStation,
  isBackendConnected,
  isSimulating,
  onNavigate,
  onRunSimulation,
  onRunDemo,
}) => {
  const effectiveResult = currentResult || realisticResult?.simulation || null;
  const qberPct = effectiveResult ? effectiveResult.qber * 100 : null;
  const lossDb = effectiveResult ? effectiveResult.channel_loss_db : null;
  const skrBps = effectiveResult ? effectiveResult.secret_key_rate : null;
  const isSecure = effectiveResult ? effectiveResult.is_secure : null;

  const relayComp = effectiveResult?.relay_comparison;
  const comparisonChartData = relayComp
    ? [
        {
          metric: 'Loss (dB)',
          Direct: Number(relayComp.before_relay.total_loss_db.toFixed(1)),
          Relay: Number(relayComp.after_relay.total_loss_db.toFixed(1)),
        },
        {
          metric: 'QBER (%)',
          Direct: Number(relayComp.before_relay.qber_percent.toFixed(2)),
          Relay: Number(relayComp.after_relay.qber_percent.toFixed(2)),
        },
      ]
    : [];

  const skrFormatted =
    skrBps == null
      ? '—'
      : skrBps >= 1000
        ? `${(skrBps / 1000).toFixed(2)} kbps`
        : `${skrBps.toFixed(1)} bps`;

  return (
    <div className="space-y-6 pb-12">
      {/* 1. Executive Hero Banner */}
      <section className="rounded-2xl bg-gradient-to-br from-slate-900 via-slate-900 to-sky-950 text-white border border-slate-800 shadow-sm p-6 lg:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-3xl space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-[10px] font-semibold uppercase tracking-wider">
              <span className="px-2.5 py-0.5 rounded-full bg-sky-500/20 text-sky-200 border border-sky-400/30">
                Single-Page Judge Overview
              </span>
              <span
                className={`px-2.5 py-0.5 rounded-full border inline-flex items-center gap-1.5 ${
                  isBackendConnected
                    ? 'bg-emerald-500/20 text-emerald-200 border-emerald-400/30'
                    : 'bg-rose-500/20 text-rose-200 border-rose-400/30'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    isBackendConnected ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'
                  }`}
                />
                {isBackendConnected ? 'Backend API Live' : 'Backend Offline'}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-200 border border-indigo-400/30 font-mono">
                Qiskit + AerSimulator
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700 font-mono">
                {parameters.has_relay ? 'LEO → HAP → Ground' : 'Direct LEO → Ground'}
              </span>
            </div>

            <h1 className="text-2xl lg:text-3xl font-bold tracking-tight text-white">
              Hierarchical Satellite–HAP–Ground Quantum Communication &amp; Hybrid QAOA Prototype
            </h1>
            <p className="text-sm text-slate-300 leading-relaxed">
              End-to-end free-space optical BB84 QKD simulator combining real CelesTrak LEO orbits and NASA MERRA-2
              weather data, Random Forest ML surrogates, two Qiskit QAOA optimizers (6-qubit operating &amp; 9-qubit
              3-parameter one-hot), and public-syndrome Hamming(7,4) error decoding.
            </p>
          </div>

          <div className="flex flex-wrap lg:flex-col gap-2.5 shrink-0">
            <button
              onClick={onRunDemo}
              disabled={isSimulating}
              className="px-4 py-2.5 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:opacity-50 text-slate-950 font-bold text-xs flex items-center justify-center gap-2 transition-colors shadow-sm cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{isSimulating ? 'Running Demo...' : 'Run Full Live Demo'}</span>
            </button>
            <button
              onClick={() => onNavigate('workflow')}
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/15 font-semibold text-xs flex items-center justify-center gap-2 transition-colors cursor-pointer"
            >
              <Workflow className="w-3.5 h-3.5" />
              <span>Open Final Workflow</span>
            </button>
            <a
              href="#live-qaoa-console"
              className="px-4 py-2.5 rounded-xl bg-indigo-500/25 hover:bg-indigo-500/35 text-indigo-100 border border-indigo-400/30 font-semibold text-xs flex items-center justify-center gap-2 transition-colors"
            >
              <Cpu className="w-3.5 h-3.5" />
              <span>Try 9Q QAOA &amp; Syndrome</span>
            </a>
          </div>
        </div>
      </section>

      {/* 2. Live KPI Snapshot Row */}
      <section className="grid grid-cols-2 lg:grid-cols-5 gap-3.5">
        <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
          <div className="flex items-center justify-between text-[11px] font-medium text-slate-500">
            <span>Channel Loss</span>
            <Activity className="w-3.5 h-3.5 text-sky-600" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 mt-1">
            {lossDb != null ? `${lossDb.toFixed(1)} dB` : '—'}
          </div>
          <div className="text-[11px] text-slate-500 mt-0.5 truncate">
            {parameters.satellite_altitude.toFixed(0)} km orbit • {parameters.wavelength.toFixed(0)} nm
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
          <div className="flex items-center justify-between text-[11px] font-medium text-slate-500">
            <span>QBER (Threshold 11%)</span>
            {isSecure === false ? (
              <ShieldAlert className="w-3.5 h-3.5 text-rose-600" />
            ) : (
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
            )}
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 mt-1">
            {qberPct != null ? `${qberPct.toFixed(2)}%` : '—'}
          </div>
          <div className="mt-0.5">
            {isSecure == null ? (
              <span className="text-[11px] text-slate-500">Awaiting run</span>
            ) : (
              <span
                className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                  isSecure
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-rose-50 text-rose-700 border-rose-200'
                }`}
              >
                {isSecure ? 'SECURE KEY' : 'ABORT (QBER ≥ 11%)'}
              </span>
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
          <div className="flex items-center justify-between text-[11px] font-medium text-slate-500">
            <span>Secret Key Rate</span>
            <Zap className="w-3.5 h-3.5 text-amber-500" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 mt-1">{skrFormatted}</div>
          <div className="text-[11px] text-slate-500 mt-0.5">
            Sifted: {effectiveResult ? effectiveResult.sifted_key_length.toLocaleString() : '—'} bits
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs">
          <div className="flex items-center justify-between text-[11px] font-medium text-slate-500">
            <span>QAOA Engines</span>
            <Cpu className="w-3.5 h-3.5 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 mt-1">6Q + 9Q</div>
          <div className="text-[11px] text-slate-500 mt-0.5">27 configs + Hamming(7,4)</div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/90 p-4 shadow-xs col-span-2 lg:col-span-1">
          <div className="flex items-center justify-between text-[11px] font-medium text-slate-500">
            <span>Real Datasets</span>
            <Database className="w-3.5 h-3.5 text-violet-600" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-900 mt-1">14,120</div>
          <div className="text-[11px] text-slate-500 mt-0.5">LEO TLEs • 8,760 weather hrs</div>
        </div>
      </section>

      {/* 3. End-to-End 6-Stage Architecture Flow */}
      <section className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900">End-to-End Implementation Architecture</h2>
            <p className="text-xs text-slate-500">
              Six connected layers from live satellite telemetry through quantum optimization &amp; error reconciliation. Click any stage to open it.
            </p>
          </div>
          <span className="text-[10px] font-mono text-slate-500 bg-slate-50 border border-slate-200 rounded-full px-2.5 py-1 self-start sm:self-auto">
            {scenarios.length || 6} Preset Scenarios • {recentSimulations.length} Recent Runs
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5">
          {PIPELINE_STAGES.map((stage) => (
            <button
              key={stage.step}
              onClick={() => onNavigate(stage.target)}
              className={`text-left rounded-xl border p-3 transition-all hover:shadow-sm hover:-translate-y-0.5 cursor-pointer flex flex-col justify-between ${stage.color}`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold font-mono text-slate-700">STAGE {stage.step}</span>
                  <ArrowRight className="w-3 h-3 text-slate-500" />
                </div>
                <div className="text-xs font-bold text-slate-900 mt-1">{stage.title}</div>
                <div className="text-[10px] font-semibold text-slate-700 mt-0.5">{stage.subtitle}</div>
              </div>
              <p className="text-[10px] text-slate-600 leading-snug mt-2">{stage.detail}</p>
            </button>
          ))}
        </div>
      </section>

      {/* 4. Core Implementation Highlights: Active Link Snapshot + 3-Parameter QUBO Design */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left: Live Link Snapshot & Direct vs Relay Chart */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Satellite className="w-4 h-4 text-sky-600" />
                <h2 className="text-sm font-bold text-slate-900">Active Link Telemetry &amp; Relay Impact</h2>
              </div>
              <button
                onClick={() => onNavigate('analysis')}
                className="text-[11px] font-semibold text-sky-700 hover:underline flex items-center gap-1 cursor-pointer"
              >
                <span>All Graphs</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2.5 text-xs">
              <div className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/70">
                <div className="text-[10px] text-slate-500">Ground Station (Bob)</div>
                <div className="font-semibold text-slate-900 truncate mt-0.5">{groundStation.name}</div>
              </div>
              <div className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/70">
                <div className="text-[10px] text-slate-500">Active Satellite</div>
                <div className="font-semibold text-slate-900 truncate mt-0.5">
                  {realisticResult?.satellite_info?.name || `LEO (${parameters.satellite_altitude} km)`}
                </div>
              </div>
              <div className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/70">
                <div className="text-[10px] text-slate-500">Atmosphere / Visibility</div>
                <div className="font-semibold text-slate-900 capitalize mt-0.5">
                  {realisticResult?.weather?.condition || parameters.atmospheric_condition} ({parameters.visibility.toFixed(1)} km)
                </div>
              </div>
              <div className="bg-slate-50 rounded-xl p-2.5 border border-slate-200/70">
                <div className="text-[10px] text-slate-500">HAP Relay (20 km)</div>
                <div className="font-semibold text-slate-900 mt-0.5">
                  {parameters.has_relay ? `Enabled (${(parameters.relay_efficiency * 100).toFixed(0)}% eff)` : 'Bypassed'}
                </div>
              </div>
            </div>

            {comparisonChartData.length > 0 ? (
              <div className="h-44 pt-2">
                <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                  Direct LEO vs HAP-Relayed Link (Live)
                </div>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonChartData} barGap={6}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="metric" tick={{ fontSize: 11, fill: '#475569' }} />
                    <YAxis tick={{ fontSize: 10, fill: '#64748b' }} width={36} />
                    <Tooltip
                      contentStyle={{ fontSize: 11, borderRadius: 8, border: '1px solid #cbd5e1' }}
                    />
                    <Bar dataKey="Direct" radius={[4, 4, 0, 0]} fill="#94a3b8" />
                    <Bar dataKey="Relay" radius={[4, 4, 0, 0]}>
                      {comparisonChartData.map((_, i) => (
                        <Cell key={i} fill={i === 0 ? '#0284c7' : '#059669'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-center text-xs text-slate-500">
                Run a simulation to view the live Direct vs HAP-Relayed comparison chart.
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2 pt-3 border-t border-slate-100">
            <button
              onClick={onRunSimulation}
              disabled={isSimulating}
              className="px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white text-xs font-bold flex items-center gap-1.5 cursor-pointer"
            >
              <Rocket className="w-3.5 h-3.5" />
              <span>Open Simulation</span>
            </button>
            <button
              onClick={() => onNavigate('results')}
              className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Inspect Results</span>
            </button>
            <button
              onClick={() => onNavigate('report')}
              className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
            >
              <FileText className="w-3.5 h-3.5" />
              <span>PDF / CSV Report</span>
            </button>
          </div>
        </div>

        {/* Right: Dual Hybrid Quantum Optimization & Security Guarantees */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-600" />
              <h2 className="text-sm font-bold text-slate-900">
                Core Quantum Implementation: QUBO → Ising → QAOA → Syndrome Decoding
              </h2>
            </div>
            <button
              onClick={() => onNavigate('optimization')}
              className="text-[11px] font-semibold text-indigo-700 hover:underline flex items-center gap-1 cursor-pointer self-start sm:self-auto"
            >
              <span>Full QAOA Studio</span>
              <ArrowRight className="w-3 h-3" />
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5">
              <div className="text-[10px] font-bold uppercase tracking-wider text-indigo-700 font-mono">
                Engine 1 • 6 Qubits
              </div>
              <div className="font-bold text-slate-900 mt-0.5">Operating-Condition QAOA</div>
              <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">
                Minimizes QBER under minimum SKR constraints across relay routing, HAP band, optical wavelength,
                receiver aperture, tracking mode, and FEC configuration.
              </p>
            </div>
            <div className="rounded-xl border border-cyan-200 bg-cyan-50/50 p-3.5">
              <div className="text-[10px] font-bold uppercase tracking-wider text-cyan-700 font-mono">
                Engine 2 • 9 Qubits + Hamming(7,4)
              </div>
              <div className="font-bold text-slate-900 mt-0.5">3-Parameter One-Hot &amp; Syndrome Decoder</div>
              <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">
                Encodes 3 parameters × 3 choices (27 valid states of 512 bitstrings) with calibrated one-hot penalty,
                then reconciles BB84 errors using QAOA syndrome decoding.
              </p>
            </div>
          </div>

          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-3 py-2">3-Parameter Decision Variable</th>
                  <th className="px-3 py-2">Discrete Choices (One-Hot)</th>
                  <th className="px-3 py-2">Physical Trade-Off</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {THREE_PARAM_SPECS.map((row) => (
                  <tr key={row.name}>
                    <td className="px-3 py-2 font-semibold text-slate-900 whitespace-nowrap">{row.name}</td>
                    <td className="px-3 py-2 font-mono text-[11px] text-cyan-800">{row.choices}</td>
                    <td className="px-3 py-2 text-slate-600">{row.impact}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-[11px]">
            <div className="flex items-start gap-2 bg-emerald-50/70 border border-emerald-200 rounded-xl p-2.5 text-emerald-900">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <span>
                <strong>Strict Security Rule:</strong> Syndrome decoder receives only public <code>(H, d)</code> —
                never key bits or true error positions.
              </span>
            </div>
            <div className="flex items-start gap-2 bg-slate-50 border border-slate-200 rounded-xl p-2.5 text-slate-700">
              <BrainCircuit className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
              <span>
                <strong>Honest Backend Labelling:</strong> Executes on <code>qiskit_aer.AerSimulator</code>{' '}
                (<code>is_hardware = false</code>); QPU-ready via <code>SamplerV2</code>.
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Interactive 9Q QAOA & Syndrome Console (live right on the main dashboard) */}
      <section id="live-qaoa-console" className="scroll-mt-4">
        <ThreeParamSyndromePanel parameters={parameters} />
      </section>

      {/* 6. Complete Directory of All Included Options & Modules */}
      <section className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-4">
        <div>
          <h2 className="text-sm font-bold text-slate-900">All Options &amp; Modules Included in This Prototype</h2>
          <p className="text-xs text-slate-500">
            Every interactive tool, visualization, dataset explorer, optimizer, and export option is accessible directly below or from the sidebar.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {PROTOTYPE_MODULES.map((group) => (
            <div key={group.group} className="space-y-2.5">
              <div className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-lg border inline-block ${group.accent}`}>
                {group.group}
              </div>
              <div className="space-y-2">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.id}
                      onClick={() => onNavigate(item.id)}
                      className="w-full text-left rounded-xl border border-slate-200/90 hover:border-sky-300 hover:bg-sky-50/40 p-3 transition-all flex items-start gap-3 cursor-pointer group"
                    >
                      <div className="w-8 h-8 rounded-lg bg-slate-100 group-hover:bg-sky-100 flex items-center justify-center shrink-0">
                        <Icon className="w-4 h-4 text-slate-600 group-hover:text-sky-700" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-slate-900 truncate">{item.title}</span>
                          <span className="text-[9px] font-mono font-semibold px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 shrink-0">
                            {item.badge}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">{item.desc}</p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 7. Tech Stack & Implementation Summary Footer */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {TECH_STACK.map((entry) => (
          <div key={entry.label} className="bg-slate-900 text-slate-200 rounded-xl border border-slate-800 p-3.5">
            <div className="text-[10px] font-bold uppercase tracking-wider text-sky-400">{entry.label}</div>
            <div className="text-[11px] font-mono text-slate-300 mt-1 leading-relaxed">{entry.value}</div>
          </div>
        ))}
      </section>
    </div>
  );
};
