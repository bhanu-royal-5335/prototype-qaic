import React, { useState } from 'react';
import {
  Database,
  CheckCircle2,
  AlertTriangle,
  ShieldCheck,
  Wrench,
  Clock,
  Sliders,
  BarChart3,
  Satellite,
  CloudSun,
  ChevronDown,
  ChevronUp,
  ArrowRight,
  Layers,
} from 'lucide-react';
import type { DataCleaningReport } from '../types/quantum';

interface Props {
  report: DataCleaningReport;
  compact?: boolean;
  onOpenDatasetPortal?: () => void;
}

const STAGE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  ingestion: Database,
  validation: ShieldCheck,
  missing: Wrench,
  outliers: BarChart3,
  time_alignment: Clock,
  feature_engineering: Sliders,
};

export const DataCleaningSection: React.FC<Props> = ({
  report,
  compact = false,
  onOpenDatasetPortal,
}) => {
  const [showFlaggedSamples, setShowFlaggedSamples] = useState(!compact);
  const { datasets, stages, before_after, unit_conversions, flagged_samples, time_alignment_sample } = report;

  return (
    <div className="space-y-4">
      {/* Header Banner */}
      <div className="bg-white rounded-2xl border border-slate-200/90 shadow-xs p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-2.5 py-0.5 rounded-full border border-sky-200">
                Stages 1 &amp; 2 · Data Sources, Cleaning &amp; Preprocessing
              </span>
              <span className="inline-flex items-center gap-1 text-[10px] font-bold text-emerald-800 bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 rounded-full">
                <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                {report.summary_status}
              </span>
            </div>
            <h2 className="text-base font-bold text-slate-900 mt-1.5">
              Data Cleaning &amp; Preprocessing Pipeline (CelesTrak + NASA/POWER)
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Audits both raw CSV datasets across ingestion, validation, missing-value handling (-999 → NaN), physical-bound correction, LST↔UTC alignment, and feature engineering.
            </p>
          </div>

          {onOpenDatasetPortal && (
            <button
              type="button"
              onClick={onOpenDatasetPortal}
              className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-800 flex items-center gap-1.5 cursor-pointer self-start sm:self-auto whitespace-nowrap"
            >
              <span>Inspect Raw Datasets</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* 1. Data Source Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
          <div className="rounded-xl bg-indigo-50/50 border border-indigo-200/80 p-3.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-bold text-indigo-950">
                <Satellite className="w-4 h-4 text-indigo-600" />
                <span>CelesTrak Satellite Dataset</span>
              </div>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-white text-indigo-700 border border-indigo-200">
                {datasets.celestrak.raw_rows.toLocaleString()} raw → {datasets.celestrak.cleaned_leo_rows.toLocaleString()} LEO
              </span>
            </div>
            <div className="text-[11px] text-slate-600 mt-2 space-y-0.5">
              <div>Orbital elements: epoch, i, Ω, e, ω, M, mean motion, altitude, orbit type</div>
              <div className="font-mono text-[10.5px] text-indigo-800">
                Filtered: {datasets.celestrak.non_leo_filtered_counts?.MEO ?? 0} MEO + {datasets.celestrak.non_leo_filtered_counts?.GEO ?? 0} GEO ({datasets.celestrak.non_leo_filtered_total} non-LEO removed)
              </div>
            </div>
          </div>

          <div className="rounded-xl bg-sky-50/60 border border-sky-200/80 p-3.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-bold text-sky-950">
                <CloudSun className="w-4 h-4 text-sky-600" />
                <span>NASA/POWER Hourly Data</span>
              </div>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-white text-sky-700 border border-sky-200">
                {datasets.nasa_power.cleaned_rows.toLocaleString()} hourly rows
              </span>
            </div>
            <div className="text-[11px] text-slate-600 mt-2 space-y-0.5">
              <div>T2M, T2MDEW, RH2M, PS, WS10M, WD10M, PRECTOTCORR · {datasets.nasa_power.location}</div>
              <div className="font-mono text-[10.5px] text-sky-800">
                {datasets.nasa_power.date_range} · {datasets.nasa_power.completeness_percent}% complete
              </div>
            </div>
          </div>
        </div>

        {/* 2. 6-Stage Cleaning & Preprocessing Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {stages.map((st) => {
            const Icon = STAGE_ICONS[st.id] ?? Layers;
            const isCorrected = st.status === 'corrected';
            return (
              <div
                key={st.id}
                className={`rounded-xl border p-3.5 flex flex-col justify-between gap-2.5 ${
                  isCorrected
                    ? 'bg-amber-50/40 border-amber-200/90'
                    : 'bg-slate-50/70 border-slate-200/80'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <span className={`w-6 h-6 rounded-lg flex items-center justify-center shrink-0 ${
                        isCorrected ? 'bg-amber-100 text-amber-800' : 'bg-sky-100 text-sky-700'
                      }`}>
                        <Icon className="w-3.5 h-3.5" />
                      </span>
                      <div className="min-w-0">
                        <div className="text-xs font-bold text-slate-900 truncate">
                          {st.stage}. {st.title}
                        </div>
                        <div className="text-[10px] text-slate-500 truncate">{st.subtitle}</div>
                      </div>
                    </div>
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0 flex items-center gap-0.5 ${
                      isCorrected
                        ? 'bg-amber-100 text-amber-800 border border-amber-200'
                        : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                    }`}>
                      {isCorrected ? <AlertTriangle className="w-2.5 h-2.5" /> : <CheckCircle2 className="w-2.5 h-2.5" />}
                      {isCorrected ? 'Fixed' : 'OK'}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600 mt-2 leading-relaxed">{st.detail}</p>
                </div>

                <div className="grid grid-cols-3 gap-1.5 pt-2 border-t border-slate-200/60">
                  {st.metrics.map((m) => (
                    <div key={m.label} className="bg-white rounded-lg border border-slate-200/70 px-1.5 py-1 text-center">
                      <div className="text-[9px] text-slate-400 truncate">{m.label}</div>
                      <div className="text-[10.5px] font-mono font-bold text-slate-900 truncate">{m.value}</div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        {/* Time Alignment Active Scenario Strip */}
        {time_alignment_sample && (
          <div className="rounded-xl bg-emerald-50/60 border border-emerald-200 px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <div className="flex items-center gap-2 text-emerald-950 font-semibold">
              <Clock className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
              <span>
                Active Time-Aligned Record #{time_alignment_sample.record_id}:{' '}
                <code className="font-mono">{time_alignment_sample.lst_iso}</code> → UTC{' '}
                <code className="font-mono">{time_alignment_sample.utc_iso}</code>
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[10.5px] text-emerald-800">
              <span>{time_alignment_sample.weather_condition}</span>
              <span>· Vis {time_alignment_sample.derived_visibility_km} km</span>
              <span>· RH {time_alignment_sample.relative_humidity_percent}%</span>
              <span>· Rain {time_alignment_sample.precipitation_mmh} mm/h</span>
            </div>
          </div>
        )}

        {/* Before vs After Cleaning Summary Table */}
        <div className="overflow-x-auto rounded-xl border border-slate-200">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="py-2 px-3 font-bold">Dataset</th>
                <th className="py-2 px-3 font-bold text-right">Raw Rows</th>
                <th className="py-2 px-3 font-bold text-right">Cleaned Rows</th>
                <th className="py-2 px-3 font-bold text-right">Filtered / Dropped</th>
                <th className="py-2 px-3 font-bold">Cleaning Actions Applied</th>
                <th className="py-2 px-3 font-bold text-right">Complete</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {before_after.map((row) => (
                <tr key={row.dataset} className="hover:bg-slate-50/70">
                  <td className="py-2 px-3 font-semibold text-slate-900 whitespace-nowrap">{row.dataset}</td>
                  <td className="py-2 px-3 text-right font-mono text-slate-600">{row.raw_rows.toLocaleString()}</td>
                  <td className="py-2 px-3 text-right font-mono font-bold text-emerald-700">{row.cleaned_rows.toLocaleString()}</td>
                  <td className="py-2 px-3 text-right font-mono text-amber-700">{row.filtered_or_dropped.toLocaleString()}</td>
                  <td className="py-2 px-3 text-[11px] text-slate-600">{row.issues_handled}</td>
                  <td className="py-2 px-3 text-right font-mono font-bold text-emerald-700">{row.completeness_percent}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Toggleable Flagged Records & Unit Conversions */}
        <div className="pt-1">
          <button
            type="button"
            onClick={() => setShowFlaggedSamples((v) => !v)}
            className="text-xs font-semibold text-sky-700 hover:text-sky-800 flex items-center gap-1 cursor-pointer"
          >
            {showFlaggedSamples ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            <span>
              {showFlaggedSamples ? 'Hide' : 'Show'} Sample Corrected / Flagged Rows &amp; Unit Conversions
            </span>
          </button>

          {showFlaggedSamples && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-3">
              {/* Dew point clamped samples */}
              <div className="rounded-xl border border-slate-200 overflow-hidden">
                <div className="bg-amber-50/70 border-b border-amber-200/70 px-3 py-2 text-[11px] font-bold text-amber-900">
                  Real Physical-Bound Correction Samples (T2MDEW &gt; T2M Clamped)
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-[11px] font-mono">
                    <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="py-1.5 px-2.5 text-left">ID</th>
                        <th className="py-1.5 px-2.5 text-left">Timestamp (LST)</th>
                        <th className="py-1.5 px-2.5 text-right">T2M</th>
                        <th className="py-1.5 px-2.5 text-right">T2MDEW</th>
                        <th className="py-1.5 px-2.5 text-right">Raw → Fixed</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {flagged_samples.dew_point_clamped.map((s) => (
                        <tr key={s.record_id}>
                          <td className="py-1.5 px-2.5 text-slate-500">#{s.record_id}</td>
                          <td className="py-1.5 px-2.5 text-slate-700">{s.timestamp.slice(0, 16).replace('T', ' ')}</td>
                          <td className="py-1.5 px-2.5 text-right">{s.t2m_c}°C</td>
                          <td className="py-1.5 px-2.5 text-right">{s.t2mdew_c}°C</td>
                          <td className="py-1.5 px-2.5 text-right font-bold text-amber-700">
                            {s.raw_diff_c} → {s.corrected_diff_c}°C
                          </td>
                        </tr>
                      ))}
                      {flagged_samples.dew_point_clamped.length === 0 && (
                        <tr>
                          <td colSpan={5} className="py-2 px-3 text-center text-slate-400">No clamped rows detected.</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Unit Conversions + Heavy Rain / Shared Sat Names */}
              <div className="space-y-3">
                <div className="rounded-xl border border-slate-200 overflow-hidden">
                  <div className="bg-slate-50 border-b border-slate-200 px-3 py-2 text-[11px] font-bold text-slate-800">
                    Unit Standardization &amp; Time Conversions
                  </div>
                  <table className="w-full text-[11px]">
                    <tbody className="divide-y divide-slate-100">
                      {unit_conversions.map((u, idx) => (
                        <tr key={idx}>
                          <td className="py-1.5 px-2.5 font-semibold text-slate-800">{u.parameter}</td>
                          <td className="py-1.5 px-2.5 font-mono text-slate-500">{u.raw_unit} → {u.target_unit}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {flagged_samples.heavy_rain.length > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50/60 px-3 py-2 text-[11px] text-slate-600">
                    <strong className="text-slate-800">Heavy-Rain Flagged Hours (&gt;5 mm/h):</strong>{' '}
                    {flagged_samples.heavy_rain.map((r) => `#${r.record_id} (${r.precipitation_mmh} mm/h)`).join(', ')}
                  </div>
                )}

                {flagged_samples.duplicate_sat_names.length > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50/60 px-3 py-2 text-[11px] text-slate-600">
                    <strong className="text-slate-800">CelesTrak Shared Object Names (retained distinct epochs):</strong>{' '}
                    {datasets.celestrak.duplicate_name_groups} groups / {datasets.celestrak.duplicate_name_extra_rows} extra rows (e.g.,{' '}
                    {flagged_samples.duplicate_sat_names[0].name})
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
