import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
  LabelList
} from 'recharts';
import { KeyRateVsConditionsPoint } from '../types/quantum';

interface Props {
  data: KeyRateVsConditionsPoint[];
}

export const KeyRateVsConditionsChart: React.FC<Props> = ({ data }) => {
  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex items-start justify-between mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
            Weather &amp; Visibility Regimes
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            Secret Key Rate vs. Weather &amp; Channel Quality
          </h3>
          <p className="text-xs text-slate-500">
            Distillable throughput across Clear, Moderate, Hazy, and Adverse Fog conditions
          </p>
        </div>
      </div>

      <div className="w-full h-80 shrink-0">
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={data} margin={{ top: 24, right: 24, left: 10, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis
              dataKey="condition"
              tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
              interval={0}
              height={42}
            />
            <YAxis
              width={62}
              tickFormatter={(v) => `${v}`}
              domain={[0, 'dataMax * 1.15']}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'SKR (kbps)', angle: -90, position: 'insideLeft', offset: 4, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(value: any, _name: any, item: any) => [
                `${Number(value).toFixed(2)} kbps (QBER: ${item.payload.qber_percent}%, Loss: ${item.payload.channel_loss_db} dB)`,
                'Secret-Key Rate'
              ]}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '12px', boxShadow: '0 4px 12px rgba(15,23,42,0.08)' }}
            />
            <Legend verticalAlign="top" height={34} wrapperStyle={{ fontSize: '12px', fontWeight: 500 }} />
            <Bar dataKey="secret_key_rate_kbps" name="Secure Key Rate (kbps)" radius={[6, 6, 0, 0]} maxBarSize={64}>
              {data.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={entry.is_secure ? (index === 0 ? '#0284c7' : '#0ea5e9') : '#f43f5e'}
                />
              ))}
              <LabelList
                dataKey="secret_key_rate_kbps"
                position="top"
                formatter={(v: any) => `${Number(v).toFixed(1)} kbps`}
                style={{ fontSize: 11, fontWeight: 700, fill: '#0f172a' }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-600 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100">
        <b>Information Reconciliation:</b> Under adverse fog (red), error-correction leakage exceeds raw key capacity and distillable SKR drops to 0.
      </div>
    </div>
  );
};
