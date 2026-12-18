import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import { DistancePerformancePoint } from '../types/quantum';

interface Props {
  data: DistancePerformancePoint[];
}

export const SkrVsDistanceChart: React.FC<Props> = ({ data }) => {
  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex items-start justify-between mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-2 py-0.5 rounded border border-sky-200">
            Secure-Key Performance
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            SKR versus Distance (300 – 1500 km)
          </h3>
          <p className="text-xs text-slate-500">
            Distillable Secret Key Rate (kbps) for Direct Link vs. Two-Hop HAP Relay
          </p>
        </div>
      </div>

      <div className="w-full h-80 shrink-0">
        <ResponsiveContainer width="100%" height={320}>
          <LineChart data={data} margin={{ top: 14, right: 24, left: 10, bottom: 26 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis
              dataKey="distance_km"
              tickFormatter={(v) => `${v}`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'Satellite Slant Distance (km)', position: 'insideBottom', offset: -16, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <YAxis
              width={62}
              tickFormatter={(v) => `${v}`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'SKR (kbps)', angle: -90, position: 'insideLeft', offset: 4, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(value: any, name: any) => [`${Number(value).toFixed(2)} kbps`, name]}
              labelFormatter={(label) => `Distance: ${label} km`}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '12px', boxShadow: '0 4px 12px rgba(15,23,42,0.08)' }}
            />
            <Legend verticalAlign="top" height={34} wrapperStyle={{ fontSize: '12px', fontWeight: 500 }} />
            <Line
              type="monotone"
              dataKey="direct_skr_kbps"
              name="Direct Link SKR"
              stroke="#ef4444"
              strokeWidth={2.5}
              strokeDasharray="5 4"
              dot={{ r: 2 }}
              activeDot={{ r: 5 }}
            />
            <Line
              type="monotone"
              dataKey="relay_skr_kbps"
              name="Two-Hop HAP Relay SKR"
              stroke="#0284c7"
              strokeWidth={2.75}
              dot={{ r: 2.5 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-600 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100">
        <b>Trend:</b> Secret Key Rate decreases with inverse-square spreading (1/L²), while the two-hop stratospheric relay sustains high-rate key generation across extended orbits.
      </div>
    </div>
  );
};
