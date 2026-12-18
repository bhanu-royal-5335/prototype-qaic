import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ResponsiveContainer
} from 'recharts';
import { QberVsPointingPoint } from '../types/quantum';

interface Props {
  data: QberVsPointingPoint[];
}

export const QberVsPointingChart: React.FC<Props> = ({ data }) => {
  const hasComparison = data.some((d) => d.direct_qber_percent !== undefined);

  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex items-start justify-between mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
            Pointing Error Sweep
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            QBER versus Pointing Error (0.5 – 20 μrad)
          </h3>
          <p className="text-xs text-slate-500">
            Farid-Hranilovic angular jitter coupling impact on Direct Link vs. Two-Hop Relay
          </p>
        </div>
      </div>

      <div className="w-full h-80 shrink-0">
        <ResponsiveContainer width="100%" height={320}>
          <LineChart data={data} margin={{ top: 14, right: 24, left: 10, bottom: 26 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis
              dataKey="pointing_jitter_urad"
              tickFormatter={(v) => `${v}`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'Pointing Jitter Error (μrad)', position: 'insideBottom', offset: -16, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <YAxis
              width={56}
              tickFormatter={(v) => `${v}%`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'QBER (%)', angle: -90, position: 'insideLeft', offset: 2, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(value: any, name: any) => [`${Number(value).toFixed(2)}%`, name]}
              labelFormatter={(label) => `Pointing Jitter: ${label} μrad`}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '12px', boxShadow: '0 4px 12px rgba(15,23,42,0.08)' }}
            />
            <Legend verticalAlign="top" height={34} wrapperStyle={{ fontSize: '12px', fontWeight: 500 }} />
            <ReferenceLine
              y={11.0}
              stroke="#e11d48"
              strokeWidth={1.5}
              strokeDasharray="5 4"
              label={{ value: '11% Security Limit', fill: '#e11d48', fontSize: 11, fontWeight: 600, position: 'insideTopLeft' }}
            />
            {hasComparison && (
              <Line
                type="monotone"
                dataKey="direct_qber_percent"
                name="Direct Link (500 km)"
                stroke="#f59e0b"
                strokeWidth={2.5}
                strokeDasharray="5 4"
                dot={{ r: 2 }}
                activeDot={{ r: 5 }}
              />
            )}
            <Line
              type="monotone"
              dataKey={hasComparison ? 'relay_qber_percent' : 'qber_percent'}
              name={hasComparison ? 'Two-Hop HAP Relay (20 km)' : 'QBER (%)'}
              stroke="#059669"
              strokeWidth={2.75}
              dot={{ r: 2.5 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-600 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100">
        <b>Farid-Hranilovic Coupling:</b> Across 500 km direct links, pointing jitter rapidly breaks security (&gt;11% QBER), whereas the 20 km HAP final hop tolerates wide angular jitter.
      </div>
    </div>
  );
};
