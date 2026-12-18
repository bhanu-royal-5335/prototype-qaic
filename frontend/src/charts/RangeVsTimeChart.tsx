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
import { PassTrajectoryPoint } from '../types/quantum';

interface Props {
  data: PassTrajectoryPoint[];
}

export const RangeVsTimeChart: React.FC<Props> = ({ data }) => {
  return (
    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col h-full">
      <div className="flex items-center justify-between mb-3 border-b border-slate-100 pb-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-800">
            CHART 2: Slant Range vs Time
          </h3>
          <p className="text-xs text-slate-500">
            Physical distance from LEO satellite to ground station during overhead pass
          </p>
        </div>
      </div>

      <div className="h-64 w-full shrink-0">
        <ResponsiveContainer width="100%" height={256}>
          <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 15 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis
              dataKey="time_offset_min"
              unit=" min"
              tick={{ fontSize: 11, fill: '#64748b' }}
              label={{ value: 'Time from Peak Pass (minutes)', position: 'insideBottom', offset: -10, fontSize: 11, fill: '#64748b' }}
            />
            <YAxis
              unit=" km"
              tick={{ fontSize: 11, fill: '#64748b' }}
              label={{ value: 'Slant Range (km)', angle: -90, position: 'insideLeft', offset: 10, fontSize: 11, fill: '#64748b' }}
            />
            <Tooltip
              formatter={(value: any) => [`${Number(value).toFixed(1)} km`, 'Slant Range']}
              labelFormatter={(label) => `Time Offset: ${Number(label) >= 0 ? '+' : ''}${label} min`}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '12px' }}
            />
            <Legend verticalAlign="top" height={36} wrapperStyle={{ fontSize: '11px' }} />
            <Line
              type="monotone"
              dataKey="range_km"
              name="Slant Range"
              stroke="#6366f1"
              strokeWidth={2.5}
              dot={{ r: 2 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-2 text-[11px] text-slate-500 bg-slate-50 p-2 rounded border border-slate-100">
        <b>Trend:</b> Slant range decreases to minimum at zenith / highest elevation, minimizing geometric beam spreading.
      </div>
    </div>
  );
};
