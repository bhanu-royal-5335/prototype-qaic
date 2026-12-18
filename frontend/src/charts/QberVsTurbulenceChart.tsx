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
import { QberVsTurbulencePoint } from '../types/quantum';

interface Props {
  data: QberVsTurbulencePoint[];
}

function formatCn2(val: number): string {
  if (!val) return '';
  const exp = Math.round(Math.log10(val));
  const sup: Record<string, string> = {
    '-': '⁻', '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
    '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'
  };
  const expStr = String(exp).split('').map((c) => sup[c] || c).join('');
  return `10${expStr}`;
}

export const QberVsTurbulenceChart: React.FC<Props> = ({ data }) => {
  const hasComparison = data.some((d) => d.direct_qber_percent !== undefined);

  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex items-start justify-between mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded border border-indigo-200">
            Turbulence Sweep
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            QBER versus Turbulence Strength (Cn²)
          </h3>
          <p className="text-xs text-slate-500">
            Scintillation &amp; wavefront crosstalk from weak (10⁻¹⁶) to strong (10⁻¹² m⁻²/³) turbulence
          </p>
        </div>
      </div>

      <div className="w-full h-80 shrink-0">
        <ResponsiveContainer width="100%" height={320}>
          <LineChart data={data} margin={{ top: 14, right: 24, left: 10, bottom: 26 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis
              dataKey="cn2"
              tickFormatter={formatCn2}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'Turbulence Structure Parameter Cn² (m⁻²/³)', position: 'insideBottom', offset: -16, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <YAxis
              width={58}
              domain={['auto', 'auto']}
              tickFormatter={(v) => `${Number(v).toFixed(1)}%`}
              tick={{ fontSize: 11, fill: '#475569' }}
              label={{ value: 'QBER (%)', angle: -90, position: 'insideLeft', offset: 2, fontSize: 11, fill: '#475569', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(value: any, name: any) => [`${Number(value).toFixed(3)}%`, name]}
              labelFormatter={(label) => `Cn² = ${Number(label).toExponential(2)} m⁻²/³`}
              contentStyle={{ backgroundColor: '#ffffff', borderRadius: '10px', border: '1px solid #cbd5e1', fontSize: '12px', boxShadow: '0 4px 12px rgba(15,23,42,0.08)' }}
            />
            <Legend verticalAlign="top" height={34} wrapperStyle={{ fontSize: '12px', fontWeight: 500 }} />
            {hasComparison && (
              <Line
                type="monotone"
                dataKey="direct_qber_percent"
                name="Direct Link (Full Column)"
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
              name={hasComparison ? 'Two-Hop HAP Relay' : 'QBER (%)'}
              stroke="#0ea5e9"
              strokeWidth={2.75}
              dot={{ r: 2.5 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-600 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100">
        <b>Insight:</b> Direct space-to-ground links suffer stronger scintillation fading as Cn² rises, while HAP aperture averaging keeps relay QBER flat and well below the 11% limit.
      </div>
    </div>
  );
};
