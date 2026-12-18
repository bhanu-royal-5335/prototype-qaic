import React, { useState } from 'react';
import { Microscope, ArrowRight } from 'lucide-react';
import { SimulationResult, RealisticSimulationResult } from '../types/quantum';
import { LossVsDistanceChart } from '../charts/LossVsDistanceChart';
import { QberVsDistanceChart } from '../charts/QberVsDistanceChart';
import { QberVsTurbulenceChart } from '../charts/QberVsTurbulenceChart';
import { QberVsPointingChart } from '../charts/QberVsPointingChart';
import { SkrVsDistanceChart } from '../charts/SkrVsDistanceChart';
import { RelayVsDirectChart } from '../charts/RelayVsDirectChart';
import { KeyRateVsConditionsChart } from '../charts/KeyRateVsConditionsChart';
import { MonteCarloChart } from '../charts/MonteCarloChart';
import { PageId } from '../components/Sidebar';

interface Props {
  result: SimulationResult | null;
  realisticResult?: RealisticSimulationResult | null;
  onNavigate: (page: PageId) => void;
}

type AnalysisTab =
  | 'all'
  | 'qber_dist'
  | 'turbulence'
  | 'pointing'
  | 'loss'
  | 'skr_dist'
  | 'relay'
  | 'monte_carlo';

export const AnalysisPage: React.FC<Props> = ({ result, realisticResult, onNavigate }) => {
  const [activeTab, setActiveTab] = useState<AnalysisTab>('all');

  const effectiveResult = result || realisticResult?.simulation;

  if (!effectiveResult) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200/90 p-12 text-center max-w-lg mx-auto my-12 shadow-xs">
        <div className="w-14 h-14 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto mb-4 border border-indigo-200">
          <Microscope className="w-7 h-7" />
        </div>
        <h2 className="text-base font-bold text-slate-800 mb-1">No Simulation Curves Available</h2>
        <p className="text-xs text-slate-500 mb-6 leading-relaxed">
          Please run a simulation from the Dashboard to generate parametric sweep curves and Monte Carlo distributions.
        </p>
        <button
          onClick={() => onNavigate('dashboard')}
          className="px-6 py-2.5 rounded-xl text-xs font-bold bg-sky-600 hover:bg-sky-700 text-white cursor-pointer transition-colors shadow-sm"
        >
          Go to Dashboard &amp; Run Simulation →
        </button>
      </div>
    );
  }

  const lossCurve = effectiveResult.loss_vs_distance_curve || [];
  const distPerfCurve = effectiveResult.distance_performance_curve || [];
  const turbCurve = effectiveResult.qber_vs_turbulence_curve || [];
  const pointingCurve = effectiveResult.qber_vs_pointing_curve || [];
  const condCurve = effectiveResult.key_rate_vs_conditions_curve || [];
  const relayComp = effectiveResult.relay_comparison;
  const mcStats = effectiveResult.monte_carlo;

  const tabs: { id: AnalysisTab; label: string }[] = [
    { id: 'all', label: 'All Charts' },
    { id: 'qber_dist', label: 'QBER vs Dist' },
    { id: 'turbulence', label: 'Turbulence' },
    { id: 'pointing', label: 'Pointing' },
    { id: 'loss', label: 'Loss vs Dist' },
    { id: 'skr_dist', label: 'SKR vs Dist' },
    { id: 'relay', label: 'Direct vs Relay' },
    { id: 'monte_carlo', label: 'Monte Carlo' }
  ];

  const isSingle = activeTab !== 'all';

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-12">
      {/* Header Banner */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-6 flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-700 bg-indigo-50 px-2.5 py-0.5 rounded-full border border-indigo-200">
              Scientific Analysis Hub
            </span>
            <h1 className="text-xl font-bold text-slate-900 mt-1">
              Parametric Sensitivity &amp; Statistical Variations
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Distance, turbulence, pointing error, channel transmission, secure-key performance, and two-hop relay comparisons
            </p>
          </div>
        </div>

        {/* Tab Filters */}
        <div className="flex flex-wrap items-center gap-1.5 p-1 bg-slate-100 rounded-xl border border-slate-200 text-xs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3 py-1.5 rounded-lg font-medium transition-all cursor-pointer ${
                activeTab === tab.id ? 'bg-white text-slate-900 font-bold shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Grid of Analytical Charts (Single-Card Wrapper for Maximum Clarity) */}
      <div className={`grid grid-cols-1 ${isSingle ? '' : 'lg:grid-cols-2'} gap-6`}>
        {(activeTab === 'all' || activeTab === 'qber_dist') && distPerfCurve.length > 0 && (
          <QberVsDistanceChart data={distPerfCurve} />
        )}

        {(activeTab === 'all' || activeTab === 'turbulence') && (
          <QberVsTurbulenceChart data={turbCurve} />
        )}

        {(activeTab === 'all' || activeTab === 'pointing') && (
          <QberVsPointingChart data={pointingCurve} />
        )}

        {(activeTab === 'all' || activeTab === 'loss') && (
          <LossVsDistanceChart data={lossCurve} />
        )}

        {(activeTab === 'all' || activeTab === 'skr_dist') && distPerfCurve.length > 0 && (
          <SkrVsDistanceChart data={distPerfCurve} />
        )}

        {(activeTab === 'all' || activeTab === 'relay') && relayComp && (
          <div className={activeTab === 'all' ? 'lg:col-span-2' : ''}>
            <RelayVsDirectChart comparison={relayComp} />
          </div>
        )}

        {activeTab === 'all' && (
          <div className="lg:col-span-2">
            <KeyRateVsConditionsChart data={condCurve} />
          </div>
        )}

        {(activeTab === 'all' || activeTab === 'monte_carlo') && mcStats && (
          <div className={activeTab === 'all' ? 'lg:col-span-2' : ''}>
            <MonteCarloChart stats={mcStats} />
          </div>
        )}
      </div>

      {/* Navigation Footer */}
      <div className="flex items-center justify-between pt-4">
        <button
          onClick={() => onNavigate('results')}
          className="px-4 py-2.5 rounded-xl border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold cursor-pointer transition-colors"
        >
          ← Back to Results
        </button>

        <button
          onClick={() => onNavigate('compare')}
          className="px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-bold cursor-pointer transition-all flex items-center gap-2 shadow-sm"
        >
          <span>Compare Scenarios</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
