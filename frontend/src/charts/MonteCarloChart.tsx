import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import { MonteCarloStats } from '../types/quantum';

interface Props {
  stats: MonteCarloStats;
}

export const MonteCarloChart: React.FC<Props> = ({ stats }) => {
  const meanPercent = stats.mean_qber * 100.0;
  const ciLower = stats.ci_95_lower * 100.0;
  const ciUpper = stats.ci_95_upper * 100.0;

  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-purple-700 bg-purple-50 px-2 py-0.5 rounded border border-purple-200">
            Statistical Analysis
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            Monte-Carlo QBER Statistical Distribution
          </h3>
          <p className="text-xs text-slate-500">
            {stats.iterations.toLocaleString()} iterations with simultaneous turbulence fading and pointing jitter
          </p>
        </div>

        <div className="flex items-center gap-3 text-xs bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200 shrink-0">
          <span className="text-slate-600">Mean: <strong className="text-slate-900">{meanPercent.toFixed(2)}%</strong></span>
          <span className="text-slate-300">|</span>
          <span className="text-sky-700 font-medium">95% CI: <strong>[{ciLower.toFixed(2)}% – {ciUpper.toFixed(2)}%]</strong></span>
        </div>
      </div>

      <div className="w-full h-80 shrink-0">
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={stats.histogram_qber} margin={{ top: 14, right: 24, left: 10, bottom: 26 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis
              dataKey="bin_center_percent"
              tickFormatter={(v) => `${Number(v).toFixed(2)}%`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'Instantaneous QBER (%)', position: 'insideBottom', offset: -16, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <YAxis
              width={56}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'Frequency Count', angle: -90, position: 'insideLeft', offset: 2, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(value: any, _name: any, item: any) => [
                `${value} runs (${(item.payload.relative_frequency * 100).toFixed(1)}%)`,
                'Frequency'
              ]}
              labelFormatter={(label) => `QBER Bin: ~${Number(label).toFixed(2)}%`}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '12px', boxShadow: '0 4px 12px rgba(15,23,42,0.08)' }}
            />
            <Legend verticalAlign="top" height={34} wrapperStyle={{ fontSize: '12px', fontWeight: 500 }} />
            <Bar
              dataKey="count"
              name="Monte Carlo QBER Frequency"
              fill="#0ea5e9"
              radius={[4, 4, 0, 0]}
              maxBarSize={32}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-600 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100 flex flex-wrap items-center justify-between gap-2">
        <span><b>Uncertainty Bounds:</b> Std Dev σ = {(stats.std_qber * 100).toFixed(3)}% | Min–Max: [{(stats.min_qber * 100).toFixed(2)}% – {(stats.max_qber * 100).toFixed(2)}%]</span>
        <span className="text-emerald-700 font-semibold">Confidence Interval: 95.0%</span>
      </div>
    </div>
  );
};
