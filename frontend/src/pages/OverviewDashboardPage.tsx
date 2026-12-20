import React, { useState } from 'react';
import {
  Activity,
  ArrowRight,
  BarChart3,
  BookmarkCheck,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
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
  plain: string;
  detail: string;
  target: PageId;
}[] = [
  {
    step: 1,
    title: 'Real Data',
    plain: 'CelesTrak + NASA MERRA-2',
    detail: '14,120 LEO orbits & 8,760 hourly weather records',
    target: 'dataset',
  },
  {
    step: 2,
    title: 'Space Link',
    plain: 'LEO → HAP → Ground',
    detail: 'Diffraction, Kim/Kruse extinction, turbulence & pointing',
    target: 'channel',
  },
  {
    step: 3,
    title: 'Quantum Key',
    plain: 'BB84 & Eve Detection',
    detail: 'Sifting, QBER vs 11% threshold, asymptotic SKR',
    target: 'quantum-simulation',
  },
  {
    step: 4,
    title: 'AI Prediction',
    plain: 'Random Forest Models',
    detail: 'Predicts optical loss, QBER, SKR & security class',
    target: 'dataset',
  },
  {
    step: 5,
    title: 'QAOA Tuning',
    plain: '6Q & 9Q One-Hot QUBO',
    detail: 'Qiskit + AerSimulator COBYLA variational optimization',
    target: 'optimization',
  },
  {
    step: 6,
    title: 'Error Fix & Export',
    plain: 'Hamming(7,4) + PDF/CSV',
    detail: 'Public (H, d) decoding & verification exports',
    target: 'report',
  },
];

const THREE_PARAM_SPECS = [
  {
    name: 'Beam Divergence Angle (θb)',
    choices: 'Low (5 µrad) • Medium (10 µrad) • High (20 µrad)',
    impact: 'Trades beam spreading loss against pointing jitter sensitivity.',
  },
  {
    name: 'Pointing Control Mode',
    choices: 'Mode A (3.0 µrad) • Mode B (1.2 µrad) • Mode C (0.5 µrad)',
    impact: 'Balances residual RMS jitter against insertion loss & link duty cycle.',
  },
  {
    name: 'Detector Gate Width (tg)',
    choices: '0.5 ns • 1.0 ns • 1.5 ns',
    impact: 'Balances signal photon capture against background & dark counts.',
  },
];

const PROTOTYPE_MODULES: {
  group: string;
  items: {
    id: PageId;
    title: string;
    desc: string;
    badge: string;
    icon: React.FC<{ className?: string }>;
  }[];
}[] = [
  {
    group: 'Run & View Results',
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
    group: 'Quantum & AI Tools',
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
    group: 'Presets & Reports',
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
  const [showTechDetails, setShowTechDetails] = useState(true);
  const [showAllModules, setShowAllModules] = useState(true);

  const effectiveResult = currentResult || realisticResult?.simulation || null;
  const qberPct = effectiveResult ? effectiveResult.qber * 100 : null;
  const lossDb = effectiveResult ? effectiveResult.channel_loss_db : null;
  const skrBps = effectiveResult ? effectiveResult.secret_key_rate : null;
  const isSecure = effectiveResult ? effectiveResult.is_secure : null;

  const relayComp = effectiveResult?.relay_comparison;
  const comparisonChartData = relayComp
    ? [
        {
          metric: 'Signal Loss (dB)',
          Direct: Number(relayComp.before_relay.total_loss_db.toFixed(1)),
          Relay: Number(relayComp.after_relay.total_loss_db.toFixed(1)),
        },
        {
          metric: 'Error Rate (%)',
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
    <div className="space-y-6 pb-14 max-w-6xl mx-auto">
      {/* 1. Simple, Friendly Hero */}
      <section className="rounded-2xl bg-white border border-slate-200 p-6 sm:p-8 shadow-xs">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-3 max-w-2xl">
            <div className="flex flex-wrap items-center gap-3 text-xs font-medium text-slate-600">
              <span className="inline-flex items-center gap-1.5 text-emerald-700 font-semibold">
                <span
                  className={`w-2 h-2 rounded-full ${
                    isBackendConnected ? 'bg-emerald-500' : 'bg-rose-500'
                  }`}
                />
                {isBackendConnected ? 'Live System Ready' : 'Backend Offline'}
              </span>
              <span className="text-slate-300">•</span>
              <span>{parameters.has_relay ? 'LEO → HAP → Ground' : 'Direct LEO → Ground'}</span>
              <span className="text-slate-300">•</span>
              <span>Qiskit + AerSimulator</span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 leading-tight">
              Satellite Quantum Communication Simulator
            </h1>

            <p className="text-sm sm:text-[15px] text-slate-600 leading-relaxed">
              Send secure quantum keys from a satellite to Earth, pick the best link settings using
              hybrid quantum optimization (QAOA), and fix key errors automatically — all using real
              satellite and weather data.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row lg:flex-col gap-2.5 shrink-0 lg:w-52">
            <button
              onClick={onRunDemo}
              disabled={isSimulating}
              className="px-5 py-3 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-semibold text-sm flex items-center justify-center gap-2 transition-colors cursor-pointer"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>{isSimulating ? 'Running...' : 'Run Live Demo'}</span>
            </button>
            <button
              onClick={() => onNavigate('workflow')}
              className="px-5 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200/80 text-slate-800 font-semibold text-xs flex items-center justify-center gap-2 transition-colors cursor-pointer"
            >
              <Workflow className="w-3.5 h-3.5 text-slate-600" />
              <span>Open Full Workflow</span>
            </button>
          </div>
        </div>
      </section>

      {/* 2. Key Numbers at a Glance (plain English first) */}
      <section className="grid grid-cols-2 lg:grid-cols-5 gap-3.5">
        <div className="bg-white rounded-2xl border border-slate-200 p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Signal Loss</span>
            <Activity className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">
            {lossDb != null ? `${lossDb.toFixed(1)} dB` : '—'}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">
            {parameters.satellite_altitude.toFixed(0)} km • {parameters.wavelength.toFixed(0)} nm
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Error Rate (QBER)</span>
            {isSecure === false ? (
              <ShieldAlert className="w-4 h-4 text-rose-600" />
            ) : (
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
            )}
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">
            {qberPct != null ? `${qberPct.toFixed(2)}%` : '—'}
          </div>
          <div className="mt-1.5">
            {isSecure == null ? (
              <span className="text-[11px] text-slate-500">Safe limit: under 11%</span>
            ) : (
              <span
                className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                  isSecure
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'bg-rose-50 text-rose-700'
                }`}
              >
                {isSecure ? 'Safe (< 11%)' : 'Unsafe (≥ 11%)'}
              </span>
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Key Speed (SKR)</span>
            <Zap className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">{skrFormatted}</div>
          <div className="text-[11px] text-slate-500 mt-1">
            Sifted: {effectiveResult ? effectiveResult.sifted_key_length.toLocaleString() : '—'} bits
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>QAOA Optimizers</span>
            <Cpu className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">6Q + 9Q</div>
          <div className="text-[11px] text-slate-500 mt-1">27 choices + Hamming(7,4)</div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 col-span-2 lg:col-span-1">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Real Datasets</span>
            <Database className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900 mt-2">14,120</div>
          <div className="text-[11px] text-slate-500 mt-1">LEO orbits • 8,760 weather hrs</div>
        </div>
      </section>

      {/* 3. Three Simple Things Judges Can Do Right Now */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <button
          onClick={onRunSimulation}
          disabled={isSimulating}
          className="text-left bg-white hover:bg-blue-50/40 border border-slate-200 hover:border-blue-300 rounded-2xl p-5 transition-all cursor-pointer group"
        >
          <div className="text-xs font-semibold text-blue-600">Action 1</div>
          <div className="text-base font-bold text-slate-900 mt-1 flex items-center justify-between">
            <span>Run Link Simulation</span>
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-blue-600 transition-colors" />
          </div>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed">
            Test satellite-to-ground key transfer under live weather and relay settings.
          </p>
        </button>

        <a
          href="#live-qaoa-console"
          className="text-left bg-white hover:bg-blue-50/40 border border-slate-200 hover:border-blue-300 rounded-2xl p-5 transition-all group block"
        >
          <div className="text-xs font-semibold text-blue-600">Action 2</div>
          <div className="text-base font-bold text-slate-900 mt-1 flex items-center justify-between">
            <span>Try Quantum Optimizer</span>
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-blue-600 transition-colors" />
          </div>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed">
            Compare Classical vs 9-qubit QAOA and test Hamming(7,4) error fixing below.
          </p>
        </a>

        <button
          onClick={() => onNavigate('report')}
          className="text-left bg-white hover:bg-blue-50/40 border border-slate-200 hover:border-blue-300 rounded-2xl p-5 transition-all cursor-pointer group"
        >
          <div className="text-xs font-semibold text-blue-600">Action 3</div>
          <div className="text-base font-bold text-slate-900 mt-1 flex items-center justify-between">
            <span>View Charts &amp; Reports</span>
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-blue-600 transition-colors" />
          </div>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed">
            Inspect full graphs and download PDF or CSV verification reports.
          </p>
        </button>
      </section>

      {/* 4. Simple 6-Step Flow (How It Works) */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-5">
          <div>
            <h2 className="text-base font-bold text-slate-900">How the Prototype Works (6 Steps)</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Click any step to open that module directly.
            </p>
          </div>
          <span className="text-xs text-slate-500">
            {scenarios.length || 6} Preset Scenarios • {recentSimulations.length} Recent Runs
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {PIPELINE_STAGES.map((stage) => (
            <button
              key={stage.step}
              onClick={() => onNavigate(stage.target)}
              className="text-left rounded-xl bg-slate-50 hover:bg-blue-50/60 p-4 transition-colors cursor-pointer group border border-transparent hover:border-blue-200"
            >
              <div className="flex items-center justify-between">
                <span className="w-6 h-6 rounded-full bg-white text-blue-700 border border-slate-200 text-[11px] font-bold flex items-center justify-center">
                  {stage.step}
                </span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-blue-600" />
              </div>
              <div className="text-sm font-bold text-slate-900 mt-3">{stage.title}</div>
              <div className="text-[11px] font-medium text-slate-600 mt-0.5">{stage.plain}</div>
              <div className="text-[11px] text-slate-500 mt-1.5 leading-snug">{stage.detail}</div>
            </button>
          ))}
        </div>
      </section>

      {/* 5. Current Link Summary & Direct vs Relay Chart */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-6 flex flex-col justify-between space-y-5">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Satellite className="w-4 h-4 text-blue-600" />
                <span>Current Live Setup</span>
              </h2>
              <button
                onClick={() => onNavigate('analysis')}
                className="text-xs font-semibold text-blue-600 hover:underline cursor-pointer"
              >
                More graphs →
              </button>
            </div>

            <dl className="divide-y divide-slate-100 text-sm">
              <div className="py-2.5 flex items-center justify-between gap-3">
                <dt className="text-slate-500">Ground Station (Bob)</dt>
                <dd className="font-semibold text-slate-900 text-right truncate max-w-[60%]">
                  {groundStation.name}
                </dd>
              </div>
              <div className="py-2.5 flex items-center justify-between gap-3">
                <dt className="text-slate-500">Satellite</dt>
                <dd className="font-semibold text-slate-900 text-right truncate max-w-[60%]">
                  {realisticResult?.satellite_info?.name || `LEO (${parameters.satellite_altitude} km)`}
                </dd>
              </div>
              <div className="py-2.5 flex items-center justify-between gap-3">
                <dt className="text-slate-500">Weather / Visibility</dt>
                <dd className="font-semibold text-slate-900 text-right capitalize">
                  {realisticResult?.weather?.condition || parameters.atmospheric_condition} ({parameters.visibility.toFixed(1)} km)
                </dd>
              </div>
              <div className="py-2.5 flex items-center justify-between gap-3">
                <dt className="text-slate-500">HAP Relay (20 km)</dt>
                <dd className="font-semibold text-slate-900 text-right">
                  {parameters.has_relay ? `On (${(parameters.relay_efficiency * 100).toFixed(0)}% eff)` : 'Off (Direct)'}
                </dd>
              </div>
            </dl>
          </div>

          <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
            <button
              onClick={() => onNavigate('results')}
              className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold cursor-pointer"
            >
              Inspect Results
            </button>
            <button
              onClick={() => onNavigate('compare')}
              className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold cursor-pointer"
            >
              Compare Scenarios
            </button>
          </div>
        </div>

        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 flex flex-col justify-between space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">Direct vs HAP-Relayed Link</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Lower signal loss and lower error rate are better.
              </p>
            </div>
            <div className="flex items-center gap-4 text-xs text-slate-600">
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-xs bg-slate-300" /> Direct
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-xs bg-blue-600" /> Relay
              </span>
            </div>
          </div>

          {comparisonChartData.length > 0 ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonChartData} barGap={10}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="metric" tick={{ fontSize: 12, fill: '#334155' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} width={40} />
                  <Tooltip
                    contentStyle={{ fontSize: 12, borderRadius: 10, border: '1px solid #cbd5e1' }}
                  />
                  <Bar dataKey="Direct" radius={[6, 6, 0, 0]} fill="#cbd5e1" maxBarSize={64} />
                  <Bar dataKey="Relay" radius={[6, 6, 0, 0]} fill="#2563eb" maxBarSize={64} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex-1 min-h-48 rounded-xl bg-slate-50 border border-dashed border-slate-200 flex items-center justify-center p-6 text-center text-sm text-slate-500">
              Click <strong className="mx-1 text-slate-700">Run Live Demo</strong> above to populate this comparison chart.
            </div>
          )}
        </div>
      </section>

      {/* 6. Quantum Engine Details (cleanly collapsible, open by default so zero data hidden) */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-5">
        <button
          onClick={() => setShowTechDetails((v) => !v)}
          className="w-full flex items-center justify-between text-left cursor-pointer"
        >
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Layers className="w-4 h-4 text-blue-600" />
              <span>How the Quantum Engine Works (QUBO → Ising → QAOA → Error Fix)</span>
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Both QAOA optimizers, the 3 decision parameters, security rule, and simulator note.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 shrink-0 ml-4">
            <span>{showTechDetails ? 'Hide' : 'Show'}</span>
            {showTechDetails ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </span>
        </button>

        {showTechDetails && (
          <div className="space-y-5 pt-2 border-t border-slate-100">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-xl bg-slate-50 p-4">
                <div className="text-xs font-semibold text-blue-700">Engine 1 • 6 Qubits</div>
                <div className="text-sm font-bold text-slate-900 mt-1">Operating-Condition QAOA</div>
                <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
                  Minimizes QBER under minimum SKR constraints across relay routing, HAP band,
                  optical wavelength, receiver aperture, tracking mode, and FEC configuration.
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-4">
                <div className="text-xs font-semibold text-blue-700">Engine 2 • 9 Qubits + Hamming(7,4)</div>
                <div className="text-sm font-bold text-slate-900 mt-1">3-Parameter One-Hot &amp; Syndrome Decoder</div>
                <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
                  Encodes 3 parameters × 3 choices (27 valid states of 512 bitstrings) with
                  calibrated one-hot penalty, then reconciles BB84 errors using QAOA syndrome decoding.
                </p>
              </div>
            </div>

            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-xs sm:text-sm text-left">
                <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-3">Decision Parameter</th>
                    <th className="px-4 py-3">3 Choices</th>
                    <th className="px-4 py-3">What It Controls</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {THREE_PARAM_SPECS.map((row) => (
                    <tr key={row.name}>
                      <td className="px-4 py-3 font-semibold text-slate-900 whitespace-nowrap">{row.name}</td>
                      <td className="px-4 py-3 text-slate-700 font-mono text-xs">{row.choices}</td>
                      <td className="px-4 py-3 text-slate-600 text-xs">{row.impact}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-700 bg-slate-50 rounded-xl p-4">
              <div className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                <span>
                  <strong>Privacy Rule:</strong> Error decoder sees only public <code>(H, d)</code> — never key bits or true error positions.
                </span>
              </div>
              <div className="flex items-start gap-2">
                <BrainCircuit className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
                <span>
                  <strong>Backend:</strong> <code>qiskit_aer.AerSimulator</code> (<code>is_hardware = false</code>), QPU-ready via <code>SamplerV2</code>.
                </span>
              </div>
              <button
                onClick={() => onNavigate('optimization')}
                className="text-blue-600 font-semibold hover:underline whitespace-nowrap shrink-0 cursor-pointer"
              >
                Open Full Studio →
              </button>
            </div>
          </div>
        )}
      </section>

      {/* 7. Interactive 9Q QAOA & Syndrome Decoder */}
      <section id="live-qaoa-console" className="scroll-mt-4">
        <ThreeParamSyndromePanel parameters={parameters} />
      </section>

      {/* 8. All Prototype Options (simple clean list, collapsible toggle) */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-5">
        <button
          onClick={() => setShowAllModules((v) => !v)}
          className="w-full flex items-center justify-between text-left cursor-pointer"
        >
          <div>
            <h2 className="text-base font-bold text-slate-900">All 14 Tools Included in This Prototype</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Click any item to open that page.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 shrink-0 ml-4">
            <span>{showAllModules ? 'Hide' : 'Show'}</span>
            {showAllModules ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </span>
        </button>

        {showAllModules && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 pt-2 border-t border-slate-100">
            {PROTOTYPE_MODULES.map((group) => (
              <div key={group.group} className="space-y-2">
                <div className="text-xs font-bold text-slate-500 uppercase tracking-wider pb-1.5">
                  {group.group}
                </div>
                <div className="space-y-1.5">
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    return (
                      <button
                        key={item.id}
                        onClick={() => onNavigate(item.id)}
                        className="w-full text-left rounded-xl hover:bg-slate-50 p-2.5 transition-colors flex items-start gap-3 cursor-pointer group"
                      >
                        <div className="w-8 h-8 rounded-lg bg-slate-100 group-hover:bg-blue-50 flex items-center justify-center shrink-0">
                          <Icon className="w-4 h-4 text-slate-600 group-hover:text-blue-600" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-sm font-semibold text-slate-900 truncate">{item.title}</span>
                            <span className="text-[10px] font-medium text-slate-500 shrink-0">
                              {item.badge}
                            </span>
                          </div>
                          <p className="text-xs text-slate-500 mt-0.5 leading-snug">{item.desc}</p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* 9. Simple Tech Stack Summary */}
      <section className="bg-white rounded-2xl border border-slate-200 px-6 py-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
          {TECH_STACK.map((entry) => (
            <div key={entry.label}>
              <div className="font-bold text-slate-900">{entry.label}</div>
              <div className="text-slate-500 mt-0.5 leading-relaxed">{entry.value}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
