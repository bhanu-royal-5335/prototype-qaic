import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  ReferenceLine,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  LabelList,
} from 'recharts';
import {
  Play,
  RefreshCw,
  AlertTriangle,
  ShieldCheck,
  Info,
  LayoutGrid,
  Atom,
  Shield,
  TrendingUp,
  Satellite,
  ArrowUpRight,
} from 'lucide-react';
import type {
  EntanglementConfig,
  EntanglementSubmodule,
  EntanglementStateId,
  EntanglementInfoResponse,
  RunAllEntanglementResponse,
} from '../../types/entanglement';
import {
  fetchEntanglementInfo,
  runAllEntanglementSimulations,
  runBellStateSimulation,
  runEntanglementVerification,
  runChshSimulation,
  runSatelliteEntanglementSimulation,
} from '../../services/api';
import { BellCircuitDiagram } from './BellCircuitDiagram';
import { BellStateModule } from './BellStateModule';
import { EntanglementVerificationModule } from './EntanglementVerificationModule';
import { ChshCorrelationModule } from './ChshCorrelationModule';
import { SatelliteEntanglementModule, SatelliteTopologySvg } from './SatelliteEntanglementModule';

const DEFAULT_BELL_ANGLES: Record<string, { a_deg: number; a_prime_deg: number; b_deg: number; b_prime_deg: number }> = {
  phi_plus: { a_deg: 0, a_prime_deg: 45, b_deg: 22.5, b_prime_deg: -22.5 },
  phi_minus: { a_deg: 0, a_prime_deg: 45, b_deg: -22.5, b_prime_deg: 22.5 },
  psi_plus: { a_deg: 0, a_prime_deg: 45, b_deg: -22.5, b_prime_deg: 22.5 },
  psi_minus: { a_deg: 0, a_prime_deg: 45, b_deg: 22.5, b_prime_deg: -22.5 },
};

const ANGLE_OPTIONS = [-90, -67.5, -45, -22.5, 0, 22.5, 45, 67.5, 90, 112.5, 135];
const SHOT_OPTIONS = [1024, 2048, 4096, 8192, 16384];

interface Props {
  activeSubmodule: EntanglementSubmodule;
  onSelectSubmodule: (sub: EntanglementSubmodule) => void;
  defaultSatelliteAltitude?: number;
  defaultHasRelay?: boolean;
  defaultRelayAltitude?: number;
}

export const EntanglementWorkspace: React.FC<Props> = ({
  activeSubmodule,
  onSelectSubmodule,
  defaultSatelliteAltitude = 500,
  defaultHasRelay = true,
  defaultRelayAltitude = 20,
}) => {
  const [config, setConfig] = useState<EntanglementConfig>({
    bell_state: 'phi_plus',
    a_deg: 0,
    a_prime_deg: 45,
    b_deg: 22.5,
    b_prime_deg: -22.5,
    shots: 8192,
    depolarizing_error: 0,
    satellite: 'micius',
    distance_km: Math.min(1500, Math.max(200, defaultSatelliteAltitude || 500)),
    has_relay: defaultHasRelay,
    relay_altitude_km: Math.min(50, Math.max(10, defaultRelayAltitude || 20)),
    pointing_error_urad: 5,
    turbulence: 'moderate',
    visibility_km: 20,
  });

  const [info, setInfo] = useState<EntanglementInfoResponse | null>(null);
  const [bundle, setBundle] = useState<RunAllEntanglementResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const requestIdRef = useRef(0);

  const runFullSuite = useCallback(async (override?: Partial<EntanglementConfig>) => {
    const nextCfg = override ? { ...config, ...override } : config;
    if (override) setConfig(nextCfg);
    const reqId = ++requestIdRef.current;
    setIsLoading(true);
    setError(null);
    try {
      const res = await runAllEntanglementSimulations(nextCfg);
      if (reqId === requestIdRef.current) setBundle(res);
    } catch (err: any) {
      if (reqId === requestIdRef.current) {
        setError(err.message || 'Failed to execute entanglement simulation on backend.');
      }
    } finally {
      if (reqId === requestIdRef.current) setIsLoading(false);
    }
  }, [config]);

  useEffect(() => {
    fetchEntanglementInfo()
      .then((res) => setInfo(res))
      .catch(() => {
        // Non-blocking metadata fetch
      });
    runFullSuite();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleStateChange = async (nextState: EntanglementStateId) => {
    const optimal = DEFAULT_BELL_ANGLES[nextState] ?? {
      a_deg: config.a_deg,
      a_prime_deg: config.a_prime_deg,
      b_deg: config.b_deg,
      b_prime_deg: config.b_prime_deg,
    };
    const nextCfg = { ...config, bell_state: nextState, ...optimal };
    setConfig(nextCfg);
    const reqId = ++requestIdRef.current;
    setIsLoading(true);
    setError(null);
    try {
      const res = await runAllEntanglementSimulations(nextCfg);
      if (reqId === requestIdRef.current) setBundle(res);
    } catch (err: any) {
      if (reqId === requestIdRef.current) {
        setError(err.message || 'Failed to update Bell state.');
      }
    } finally {
      if (reqId === requestIdRef.current) setIsLoading(false);
    }
  };

  const handleNoiseChange = async (p: number) => {
    const nextCfg = { ...config, depolarizing_error: p };
    setConfig(nextCfg);
    if (!bundle) return;
    const reqId = ++requestIdRef.current;
    setIsLoading(true);
    setError(null);
    try {
      const [bell, ver, chsh] = await Promise.all([
        runBellStateSimulation({ bell_state: nextCfg.bell_state, shots: nextCfg.shots, depolarizing_error: p }),
        runEntanglementVerification({ bell_state: nextCfg.bell_state, shots: nextCfg.shots, depolarizing_error: p }),
        runChshSimulation({
          bell_state: nextCfg.bell_state,
          a_deg: nextCfg.a_deg,
          a_prime_deg: nextCfg.a_prime_deg,
          b_deg: nextCfg.b_deg,
          b_prime_deg: nextCfg.b_prime_deg,
          shots: nextCfg.shots,
          depolarizing_error: p,
        }),
      ]);
      if (reqId === requestIdRef.current) {
        setBundle((prev) => (prev ? { ...prev, bell_state: bell, verification: ver, chsh } : prev));
      }
    } catch (err: any) {
      if (reqId === requestIdRef.current) {
        setError(err.message || 'Failed to update noise simulation.');
      }
    } finally {
      if (reqId === requestIdRef.current) setIsLoading(false);
    }
  };

  const handleRunChshOnly = async (nextAngles?: { a_deg: number; a_prime_deg: number; b_deg: number; b_prime_deg: number }) => {
    const a = nextAngles ?? config;
    if (nextAngles) setConfig((prev) => ({ ...prev, ...nextAngles }));
    if (!bundle) return runFullSuite(nextAngles);
    const reqId = ++requestIdRef.current;
    setIsLoading(true);
    setError(null);
    try {
      const chsh = await runChshSimulation({
        bell_state: config.bell_state,
        a_deg: a.a_deg,
        a_prime_deg: a.a_prime_deg,
        b_deg: a.b_deg,
        b_prime_deg: a.b_prime_deg,
        shots: config.shots,
        depolarizing_error: config.depolarizing_error,
      });
      if (reqId === requestIdRef.current) {
        setBundle((prev) => (prev ? { ...prev, chsh } : prev));
      }
    } catch (err: any) {
      if (reqId === requestIdRef.current) {
        setError(err.message || 'CHSH measurement failed.');
      }
    } finally {
      if (reqId === requestIdRef.current) setIsLoading(false);
    }
  };

  const handleRunSatelliteOnly = async () => {
    const satBell = config.bell_state.startsWith('separable') ? 'phi_plus' : config.bell_state;
    if (!bundle) return runFullSuite();
    const reqId = ++requestIdRef.current;
    setIsLoading(true);
    setError(null);
    try {
      const sat = await runSatelliteEntanglementSimulation({
        bell_state: satBell,
        satellite: config.satellite,
        distance_km: config.distance_km,
        has_relay: config.has_relay,
        relay_altitude_km: config.relay_altitude_km,
        pointing_error_urad: config.pointing_error_urad,
        turbulence: config.turbulence,
        visibility_km: config.visibility_km,
        shots: config.shots,
      });
      if (reqId === requestIdRef.current) {
        setBundle((prev) => (prev ? { ...prev, satellite_distribution: sat } : prev));
      }
    } catch (err: any) {
      if (reqId === requestIdRef.current) {
        setError(err.message || 'Satellite entanglement simulation failed.');
      }
    } finally {
      if (reqId === requestIdRef.current) setIsLoading(false);
    }
  };

  const subTabs: Array<{ id: EntanglementSubmodule; num?: string; label: string; icon: React.ComponentType<{ className?: string }> }> = [
    { id: 'overview', label: 'Combined View', icon: LayoutGrid },
    { id: 'bell-state', num: '2', label: 'Bell-State Generation', icon: Atom },
    { id: 'verification', num: '3', label: 'Entanglement Verification', icon: Shield },
    { id: 'chsh', num: '4', label: 'CHSH Correlation Analysis', icon: TrendingUp },
    { id: 'satellite', num: '5', label: 'Satellite Entanglement Distribution', icon: Satellite },
  ];

  const isViolated = bundle?.chsh.inequality_violated ?? false;

  return (
    <div className="space-y-4">
      {/* Submodule Pill Strip (Submodules 2–5 + Combined View) */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-2 flex flex-wrap items-center gap-1.5">
        {subTabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeSubmodule === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectSubmodule(tab.id)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer whitespace-nowrap ${
                active
                  ? 'bg-violet-700 text-white shadow-xs'
                  : 'text-slate-600 hover:text-violet-800 hover:bg-violet-50'
              }`}
            >
              {tab.num ? (
                <span
                  className={`w-4 h-4 rounded-full text-[10px] font-bold flex items-center justify-center ${
                    active ? 'bg-white/20 text-white' : 'bg-slate-200 text-slate-700'
                  }`}
                >
                  {tab.num}
                </span>
              ) : (
                <Icon className="w-3.5 h-3.5" />
              )}
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Unified Top Parameter Control Bar (mirrors reference layout) */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <label className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
            <span className="font-bold text-slate-700 whitespace-nowrap">Select Bell State:</span>
            <select
              value={config.bell_state}
              onChange={(e) => handleStateChange(e.target.value as EntanglementStateId)}
              className="bg-transparent font-mono font-semibold text-violet-800 focus:outline-none cursor-pointer"
            >
              <option value="phi_plus">Φ⁺ = (|00⟩ + |11⟩)/√2</option>
              <option value="phi_minus">Φ⁻ = (|00⟩ − |11⟩)/√2</option>
              <option value="psi_plus">Ψ⁺ = (|01⟩ + |10⟩)/√2</option>
              <option value="psi_minus">Ψ⁻ = (|01⟩ − |10⟩)/√2</option>
              <option value="separable_00">Control: |00⟩ (Separable)</option>
              <option value="separable_pp">Control: |++⟩ (Separable)</option>
            </select>
          </label>

          <div className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
            <span className="font-bold text-slate-700">Alice</span>
            <span className="text-slate-400">a</span>
            <select
              aria-label="Alice angle a"
              value={config.a_deg}
              onChange={(e) => setConfig((p) => ({ ...p, a_deg: Number(e.target.value) }))}
              className="bg-white border border-slate-200 rounded px-1.5 py-0.5 font-mono font-semibold text-slate-800"
            >
              {ANGLE_OPTIONS.map((d) => <option key={d} value={d}>{d}°</option>)}
            </select>
            <span className="text-slate-400 ml-1">a′</span>
            <select
              aria-label="Alice angle a prime"
              value={config.a_prime_deg}
              onChange={(e) => setConfig((p) => ({ ...p, a_prime_deg: Number(e.target.value) }))}
              className="bg-white border border-slate-200 rounded px-1.5 py-0.5 font-mono font-semibold text-slate-800"
            >
              {ANGLE_OPTIONS.map((d) => <option key={d} value={d}>{d}°</option>)}
            </select>
          </div>

          <div className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
            <span className="font-bold text-slate-700">Bob</span>
            <span className="text-slate-400">b</span>
            <select
              aria-label="Bob angle b"
              value={config.b_deg}
              onChange={(e) => setConfig((p) => ({ ...p, b_deg: Number(e.target.value) }))}
              className="bg-white border border-slate-200 rounded px-1.5 py-0.5 font-mono font-semibold text-slate-800"
            >
              {ANGLE_OPTIONS.map((d) => <option key={d} value={d}>{d}°</option>)}
            </select>
            <span className="text-slate-400 ml-1">b′</span>
            <select
              aria-label="Bob angle b prime"
              value={config.b_prime_deg}
              onChange={(e) => setConfig((p) => ({ ...p, b_prime_deg: Number(e.target.value) }))}
              className="bg-white border border-slate-200 rounded px-1.5 py-0.5 font-mono font-semibold text-slate-800"
            >
              {ANGLE_OPTIONS.map((d) => <option key={d} value={d}>{d}°</option>)}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <label className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs">
            <span className="font-semibold text-slate-600">Shots</span>
            <select
              value={config.shots}
              onChange={(e) => setConfig((p) => ({ ...p, shots: Number(e.target.value) }))}
              className="bg-transparent font-mono font-bold text-slate-900 focus:outline-none cursor-pointer"
            >
              {SHOT_OPTIONS.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>

          <button
            type="button"
            onClick={() => runFullSuite()}
            disabled={isLoading}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-xs font-bold bg-sky-600 hover:bg-sky-700 text-white shadow-sm disabled:opacity-50 cursor-pointer whitespace-nowrap"
          >
            {isLoading ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                <span>Simulating...</span>
              </>
            ) : (
              <>
                <Play className="w-3.5 h-3.5 fill-current" />
                <span>Run Simulation</span>
              </>
            )}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-xs text-rose-800 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Initial Loading State */}
      {!bundle && (
        <div className="bg-white rounded-2xl border border-slate-200/90 p-10 text-center space-y-2">
          <RefreshCw className={`w-6 h-6 text-violet-600 mx-auto ${isLoading ? 'animate-spin' : ''}`} />
          <div className="text-sm font-bold text-slate-800">
            {isLoading ? 'Executing Qiskit AerSimulator Entanglement Suite...' : 'Click Run Simulation to start.'}
          </div>
          <p className="text-xs text-slate-500">
            Preparing Bell state, computing reduced density matrix, measuring CHSH correlations, and evaluating satellite distribution.
          </p>
        </div>
      )}

      {/* Submodule Views */}
      {bundle && activeSubmodule === 'bell-state' && (
        <BellStateModule
          data={bundle.bell_state}
          selectedState={config.bell_state}
          onSelectState={handleStateChange}
          isLoading={isLoading}
        />
      )}

      {bundle && activeSubmodule === 'verification' && (
        <EntanglementVerificationModule
          data={bundle.verification}
          depolarizingError={config.depolarizing_error}
          onChangeDepolarizingError={handleNoiseChange}
          onCompareSeparable={() => handleStateChange('separable_pp')}
          isLoading={isLoading}
        />
      )}

      {bundle && activeSubmodule === 'chsh' && (
        <ChshCorrelationModule
          data={bundle.chsh}
          config={config}
          onChangeAngles={(angles) => setConfig((prev) => ({ ...prev, ...angles }))}
          onResetOptimalAngles={() => {
            const opt = DEFAULT_BELL_ANGLES[config.bell_state] ?? DEFAULT_BELL_ANGLES.phi_plus;
            handleRunChshOnly(opt);
          }}
          onRunChsh={() => handleRunChshOnly()}
          isLoading={isLoading}
        />
      )}

      {bundle && activeSubmodule === 'satellite' && (
        <div className="space-y-4">
          {config.bell_state.startsWith('separable') && (
            <div className="rounded-xl bg-amber-50 border border-amber-200 px-4 py-2.5 text-xs text-amber-800 flex items-center gap-2">
              <Info className="w-4 h-4 shrink-0 text-amber-600" />
              <span>
                Satellite entanglement distribution requires an entangled Bell pair; running with <strong>|Φ⁺⟩</strong> instead of the separable control state.
              </span>
            </div>
          )}
          <SatelliteEntanglementModule
            data={bundle.satellite_distribution}
            config={config}
            satellites={info?.satellites ?? []}
            onChangeConfig={(patch) => setConfig((prev) => ({ ...prev, ...patch }))}
            onRunSatellite={handleRunSatelliteOnly}
            isLoading={isLoading}
          />
        </div>
      )}

      {/* COMBINED VIEW — Mirrors uploaded QuantumSim Entanglement & CHSH layout */}
      {bundle && activeSubmodule === 'overview' && (
        <div className="space-y-4">
          {/* Row 1: Quantum Circuit | State Vector | Measurement Histogram */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-bold text-slate-900">
                  Quantum Circuit (Bell State: {bundle.bell_state.symbol})
                </h3>
                <button
                  type="button"
                  onClick={() => onSelectSubmodule('bell-state')}
                  className="text-[10.5px] font-semibold text-violet-700 hover:underline flex items-center gap-0.5 cursor-pointer"
                >
                  Expand <ArrowUpRight className="w-3 h-3" />
                </button>
              </div>
              <BellCircuitDiagram data={bundle.bell_state} compact />
            </div>

            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-bold text-slate-900">State Vector</h3>
                <span className="text-[10px] font-mono text-slate-500">‖ψ‖ = {bundle.bell_state.statevector.norm.toFixed(3)}</span>
              </div>
              <div className="flex-1 flex flex-col items-center justify-center rounded-xl bg-slate-50/70 border border-slate-200/70 p-4 text-center">
                <div className="text-base font-bold font-mono text-slate-900">
                  {bundle.bell_state.statevector.ket_expression}
                </div>
                <div className="text-xs font-mono font-semibold text-violet-700 mt-3 break-all">
                  = {bundle.bell_state.statevector.vector_text}
                </div>
                <div className="flex flex-wrap justify-center gap-1.5 mt-3">
                  {bundle.bell_state.statevector.amplitudes.map((a) => (
                    <span
                      key={a.basis}
                      className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-600"
                    >
                      |{a.basis}⟩: {(a.ideal_probability * 100).toFixed(0)}%
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-bold text-slate-900">
                  Measurement Histogram ({bundle.bell_state.shots} shots)
                </h3>
                <span className="text-[10px] font-mono text-emerald-700 font-semibold">Aer</span>
              </div>
              <div className="h-40 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={bundle.bell_state.histogram} margin={{ top: 18, right: 6, left: -20, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="outcome" tick={{ fontSize: 11, fill: '#334155', fontWeight: 600 }} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 10, fill: '#64748b' }} />
                    <Tooltip
                      formatter={(v: any) => [Number(v).toFixed(4), 'Probability']}
                      contentStyle={{ fontSize: 11, borderRadius: 8, borderColor: '#cbd5e1' }}
                    />
                    <Bar dataKey="probability" radius={[5, 5, 0, 0]} maxBarSize={38}>
                      {bundle.bell_state.histogram.map((entry) => (
                        <Cell key={entry.outcome} fill={entry.probability > 0.05 ? '#7c3aed' : '#cbd5e1'} />
                      ))}
                      <LabelList
                        dataKey="probability"
                        position="top"
                        formatter={(v: any) => Number(v).toFixed(3)}
                        style={{ fontSize: 10, fontWeight: 700, fill: '#1e293b' }}
                      />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Row 2: Entanglement Verification | CHSH Correlation Analysis | CHSH Comparison */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col justify-between gap-3">
              <div>
                <div className="flex items-center justify-between mb-2.5">
                  <h3 className="text-xs font-bold text-slate-900">Entanglement Verification</h3>
                  <button
                    type="button"
                    onClick={() => onSelectSubmodule('verification')}
                    className="text-[10.5px] font-semibold text-violet-700 hover:underline flex items-center gap-0.5 cursor-pointer"
                  >
                    Partial Trace <ArrowUpRight className="w-3 h-3" />
                  </button>
                </div>

                <div className="space-y-2.5 text-xs">
                  <div className="flex items-center justify-between gap-2 pb-2 border-b border-slate-100">
                    <span className="text-slate-600 font-medium">Reduced Density Matrix (ρA)</span>
                    <div className="font-mono text-[11px] font-bold text-slate-900 bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 leading-tight text-right">
                      <div>[{bundle.verification.partial_trace.rho_a_real[0].map((v) => v.toFixed(1)).join('  ')}]</div>
                      <div>[{bundle.verification.partial_trace.rho_a_real[1].map((v) => v.toFixed(1)).join('  ')}]</div>
                    </div>
                  </div>
                  <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                    <span className="text-slate-600 font-medium">Von Neumann Entropy</span>
                    <span className="font-mono font-bold text-slate-900">
                      S(ρA) = {bundle.verification.metrics.von_neumann_entropy_a_bits.toFixed(3)} bit
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-600 font-medium">Bell-State Fidelity (Aer)</span>
                    <span className="font-mono font-bold text-slate-900">
                      F = {bundle.verification.metrics.bell_state_fidelity.toFixed(3)}
                    </span>
                  </div>
                </div>
              </div>

              <div
                className={`rounded-xl px-3 py-2 border text-xs font-bold flex items-center gap-1.5 ${
                  bundle.verification.is_entangled
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                    : 'bg-amber-50 border-amber-200 text-amber-800'
                }`}
              >
                {bundle.verification.is_entangled ? (
                  <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0" />
                ) : (
                  <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
                )}
                <span className="truncate">{bundle.verification.classification_badge}</span>
              </div>
            </div>

            <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col justify-between gap-3">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-bold text-slate-900">CHSH Correlation Analysis</h3>
                <button
                  type="button"
                  onClick={() => onSelectSubmodule('chsh')}
                  className="text-[10.5px] font-semibold text-violet-700 hover:underline flex items-center gap-0.5 cursor-pointer"
                >
                  Angle Sweep <ArrowUpRight className="w-3 h-3" />
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-12 gap-3 items-center">
                <div className="sm:col-span-7 overflow-hidden rounded-xl border border-slate-200">
                  <table className="w-full text-[11px]">
                    <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                      <tr>
                        <th className="py-1.5 px-2.5 text-left font-bold">Measurement Pair</th>
                        <th className="py-1.5 px-2.5 text-right font-bold">E(a, b)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono">
                      {bundle.chsh.pairs.map((p) => (
                        <tr key={p.id}>
                          <td className="py-1.5 px-2.5 font-semibold text-slate-700">{p.label}</td>
                          <td className="py-1.5 px-2.5 text-right font-bold text-slate-900">
                            {p.correlation.toFixed(3)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="sm:col-span-5 text-center space-y-2">
                  <div className="rounded-xl bg-violet-50 border border-violet-200 py-2.5 px-2">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-violet-700">CHSH Result</div>
                    <div className="text-xl font-extrabold font-mono text-violet-700">
                      |S| = {bundle.chsh.s_abs.toFixed(3)}
                    </div>
                    <div className="text-[10px] font-mono text-violet-600 mt-0.5">
                      Signed S = {bundle.chsh.s_signed_exact.toFixed(3)}
                    </div>
                  </div>
                  <div className="text-[10.5px] text-slate-600 leading-tight">
                    <div>Classical Bound: <strong>|S| ≤ 2</strong></div>
                    <div>Quantum Max: <strong>2√2 ≈ 2.828</strong></div>
                  </div>
                  <div
                    className={`rounded-lg px-2 py-1.5 border text-[10.5px] font-bold ${
                      isViolated
                        ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                        : 'bg-amber-50 border-amber-200 text-amber-800'
                    }`}
                  >
                    {isViolated ? '✓ CHSH inequality violated' : 'Within classical bound'}
                  </div>
                </div>
              </div>
            </div>

            <div className="lg:col-span-3 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col">
              <h3 className="text-xs font-bold text-slate-900 mb-2">CHSH Comparison</h3>
              <div className="h-44 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={bundle.chsh.comparison_bars.filter((b) => b.kind !== 'quantum')}
                    margin={{ top: 20, right: 8, left: -20, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="label" tick={{ fontSize: 10, fill: '#334155', fontWeight: 600 }} interval={0} />
                    <YAxis domain={[0, 3.2]} tick={{ fontSize: 10, fill: '#64748b' }} />
                    <Tooltip
                      formatter={(v: any) => [Number(v).toFixed(3), '|S|']}
                      contentStyle={{ fontSize: 11, borderRadius: 8, borderColor: '#cbd5e1' }}
                    />
                    <ReferenceLine y={2} stroke="#ef4444" strokeDasharray="4 4" strokeWidth={1.6} />
                    <ReferenceLine
                      y={2.828}
                      stroke="#4f46e5"
                      strokeDasharray="3 4"
                      strokeWidth={1.4}
                      label={{ value: '2√2', position: 'insideTopRight', fill: '#4338ca', fontSize: 9.5 }}
                    />
                    <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={48}>
                      {bundle.chsh.comparison_bars
                        .filter((b) => b.kind !== 'quantum')
                        .map((entry) => (
                          <Cell
                            key={entry.label}
                            fill={entry.kind === 'classical' ? '#0ea5e9' : isViolated ? '#7c3aed' : '#f59e0b'}
                          />
                        ))}
                      <LabelList
                        dataKey="value"
                        position="top"
                        formatter={(v: any) => Number(v).toFixed(3)}
                        style={{ fontSize: 10.5, fontWeight: 800, fill: '#0f172a' }}
                      />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="text-[10px] text-center text-slate-500 mt-1">
                Dashed line: Classical |S| = 2 · Max 2√2 = 2.828
              </div>
            </div>
          </div>

          {/* Row 3: Satellite Entanglement Distribution + Notes */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-8 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-bold text-slate-900">
                  Satellite Entanglement Distribution (LEO – HAP – Ground)
                </h3>
                <button
                  type="button"
                  onClick={() => onSelectSubmodule('satellite')}
                  className="text-[10.5px] font-semibold text-violet-700 hover:underline flex items-center gap-0.5 cursor-pointer"
                >
                  Full Scenario <ArrowUpRight className="w-3 h-3" />
                </button>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
                <div className="md:col-span-7 rounded-xl bg-sky-50/40 border border-slate-200/70 p-1.5">
                  <SatelliteTopologySvg
                    hasRelay={bundle.satellite_distribution.architecture.has_relay}
                    leoAlt={bundle.satellite_distribution.architecture.leo_altitude_km}
                    hapAlt={bundle.satellite_distribution.architecture.hap_altitude_km}
                  />
                </div>
                <div className="md:col-span-5 rounded-xl bg-emerald-50/40 border border-emerald-200/80 overflow-hidden">
                  <div className="bg-emerald-100/70 px-3 py-1.5 text-[11px] font-bold text-emerald-900 border-b border-emerald-200/70">
                    Simulation Output (Qiskit Aer)
                  </div>
                  <table className="w-full text-[11px]">
                    <tbody className="divide-y divide-emerald-100">
                      <tr>
                        <td className="px-3 py-1.5 text-slate-700 font-medium">Channel Loss (Total)</td>
                        <td className="px-3 py-1.5 text-right font-mono font-bold text-slate-900">
                          {bundle.satellite_distribution.metrics.total_loss_db.toFixed(1)} dB
                        </td>
                      </tr>
                      <tr>
                        <td className="px-3 py-1.5 text-slate-700 font-medium">Coincidence Rate</td>
                        <td className="px-3 py-1.5 text-right font-mono font-bold text-slate-900">
                          {Math.round(bundle.satellite_distribution.metrics.coincidence_rate_cps).toLocaleString()} cps
                        </td>
                      </tr>
                      <tr>
                        <td className="px-3 py-1.5 text-slate-700 font-medium">CHSH Value (S)</td>
                        <td className="px-3 py-1.5 text-right font-mono font-bold text-violet-700">
                          {bundle.satellite_distribution.metrics.chsh_s.toFixed(3)}
                        </td>
                      </tr>
                      <tr>
                        <td className="px-3 py-1.5 text-slate-700 font-medium">Bell-State Fidelity</td>
                        <td className="px-3 py-1.5 text-right font-mono font-bold text-emerald-700">
                          {bundle.satellite_distribution.metrics.bell_state_fidelity.toFixed(3)}
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/90 shadow-xs p-4 flex flex-col justify-between">
              <div>
                <h3 className="text-xs font-bold text-slate-900 flex items-center gap-1.5 mb-2">
                  <Info className="w-3.5 h-3.5 text-sky-600" />
                  Notes
                </h3>
                <ul className="space-y-1.5 text-[11px] text-slate-600 list-disc pl-4 leading-relaxed">
                  {bundle.satellite_distribution.notes.map((n, idx) => (
                    <li key={idx}>{n}</li>
                  ))}
                </ul>
              </div>
              <div className="mt-3 pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] font-mono text-slate-400">
                <span>Qiskit {bundle.qiskit_version}</span>
                <span>Aer {bundle.qiskit_aer_version}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
