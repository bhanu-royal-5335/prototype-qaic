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
import { LossVsDistancePoint } from '../types/quantum';

interface Props {
  data: LossVsDistancePoint[];
}

export const LossVsDistanceChart: React.FC<Props> = ({ data }) => {
  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex items-start justify-between mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 bg-sky-50 px-2 py-0.5 rounded border border-sky-200">
            Channel Transmission
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            Optical Channel Loss vs. Distance (300 – 1500 km)
          </h3>
          <p className="text-xs text-slate-500">
            Total loss decomposed into geometric beam spreading and atmospheric extinction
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
              width={56}
              tickFormatter={(v) => `${v} dB`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'Channel Loss (dB)', angle: -90, position: 'insideLeft', offset: 2, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(value: any, name: any) => [`${Number(value).toFixed(2)} dB`, name]}
              labelFormatter={(label) => `Distance: ${label} km`}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '12px', boxShadow: '0 4px 12px rgba(15,23,42,0.08)' }}
            />
            <Legend verticalAlign="top" height={34} wrapperStyle={{ fontSize: '12px', fontWeight: 500 }} />
            <Line
              type="monotone"
              dataKey="channel_loss_db"
              name="Total Channel Loss"
              stroke="#0284c7"
              strokeWidth={2.75}
              dot={{ r: 2.5 }}
              activeDot={{ r: 5 }}
            />
            <Line
              type="monotone"
              dataKey="geometric_loss_db"
              name="Geometric Spreading Loss"
              stroke="#6366f1"
              strokeWidth={2}
              strokeDasharray="5 4"
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="atmospheric_loss_db"
              name="Atmospheric Extinction"
              stroke="#0d9488"
              strokeWidth={2}
              strokeDasharray="2 3"
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-600 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100">
        <b>Trend:</b> Channel loss rises logarithmically with distance, dominated by diffraction spot spreading (w(L) ≈ θ · L).
      </div>
    </div>
  );
};
