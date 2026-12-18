import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  LabelList,
  Cell,
  ResponsiveContainer
} from 'recharts';
import { RelayComparison } from '../types/quantum';

interface Props {
  comparison: RelayComparison;
}

export const RelayVsDirectChart: React.FC<Props> = ({ comparison }) => {
  const { before_relay, after_relay } = comparison;

  const panels = [
    {
      title: 'Channel Loss (dB)',
      subtitle: 'Lower is better',
      unit: 'dB',
      data: [
        { name: 'Direct', value: Number(before_relay.total_loss_db.toFixed(1)), fill: '#f59e0b' },
        { name: '2-Hop Relay', value: Number(after_relay.total_loss_db.toFixed(1)), fill: '#059669' }
      ]
    },
    {
      title: 'QBER (%)',
      subtitle: 'Must stay < 11%',
      unit: '%',
      data: [
        { name: 'Direct', value: Number(before_relay.qber_percent.toFixed(2)), fill: '#f59e0b' },
        { name: '2-Hop Relay', value: Number(after_relay.qber_percent.toFixed(2)), fill: '#059669' }
      ]
    },
    {
      title: 'Secret Key Rate (kbps)',
      subtitle: 'Higher is better',
      unit: ' kbps',
      data: [
        { name: 'Direct', value: Number((before_relay.secret_key_rate_bps / 1000).toFixed(2)), fill: '#f59e0b' },
        { name: '2-Hop Relay', value: Number((after_relay.secret_key_rate_bps / 1000).toFixed(2)), fill: '#0284c7' }
      ]
    }
  ];

  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200/90 shadow-xs flex flex-col h-full">
      <div className="flex items-start justify-between mb-3 border-b border-slate-100 pb-3">
        <div>
          <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
            Relay Comparison
          </span>
          <h3 className="text-sm font-bold text-slate-900 mt-1">
            Direct Link versus Two-Hop HAP Relay
          </h3>
          <p className="text-xs text-slate-500">
            Dedicated scale per metric for clear side-by-side comparison
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-center">
        {panels.map((panel, pIdx) => (
          <div key={pIdx} className="bg-slate-50/70 rounded-xl border border-slate-200/80 p-3 flex flex-col">
            <div className="text-center mb-1">
              <div className="text-xs font-bold text-slate-800">{panel.title}</div>
              <div className="text-[10px] text-slate-500">{panel.subtitle}</div>
            </div>
            <div className="w-full h-52 shrink-0">
              <ResponsiveContainer width="100%" height={208}>
                <BarChart data={panel.data} margin={{ top: 22, right: 12, left: 4, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#334155', fontWeight: 600 }} />
                  <YAxis width={38} tick={{ fontSize: 10, fill: '#64748b' }} domain={[0, 'dataMax * 1.2']} />
                  <Tooltip
                    formatter={(value: any) => [`${value}${panel.unit}`, panel.title]}
                    contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '11px' }}
                  />
                  <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={48}>
                    {panel.data.map((entry, idx) => (
                      <Cell key={idx} fill={entry.fill} />
                    ))}
                    <LabelList
                      dataKey="value"
                      position="top"
                      formatter={(val: any) => `${val}${panel.unit === '%' ? '%' : ''}`}
                      style={{ fontSize: 11, fontWeight: 700, fill: '#0f172a' }}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-3 text-[11px] text-slate-700 bg-emerald-50/70 px-3 py-2 rounded-lg border border-emerald-200/80">
        <b>Summary:</b> {comparison.improvement_summary}
      </div>
    </div>
  );
};
