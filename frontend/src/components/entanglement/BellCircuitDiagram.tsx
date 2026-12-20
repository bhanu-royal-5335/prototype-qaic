import React, { useState } from 'react';
import { Check, Copy, Code2, Cpu } from 'lucide-react';
import type { BellStateResponse } from '../../types/entanglement';

interface Props {
  data: BellStateResponse;
  compact?: boolean;
}

export const BellCircuitDiagram: React.FC<Props> = ({ data, compact = false }) => {
  const [viewMode, setViewMode] = useState<'svg' | 'qasm'>('svg');
  const [copied, setCopied] = useState(false);

  const gates = data.circuit.gates;
  const maxCol = Math.max(0, ...gates.map((g) => g.column));
  const numCols = maxCol + 1;

  const leftPad = compact ? 64 : 84;
  const rightPad = 24;
  const colWidth = compact ? 58 : 74;
  const width = Math.max(compact ? 300 : 380, leftPad + numCols * colWidth + rightPad);
  const y0 = compact ? 42 : 52;
  const y1 = compact ? 98 : 118;
  const height = compact ? 132 : 158;

  const colX = (col: number) => leftPad + col * colWidth + colWidth / 2;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(data.circuit.openqasm);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard may be unavailable in non-HTTPS contexts
    }
  };

  return (
    <div className="flex flex-col gap-2">
      {!compact && (
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-medium text-slate-500">
            Qiskit Little-Endian Convention: <code className="font-mono text-slate-700">|q1 q0⟩</code> (q0 = Alice, q1 = Bob)
          </span>
          <div className="flex items-center gap-1.5">
            <div className="inline-flex items-center p-0.5 bg-slate-100 rounded-lg border border-slate-200 text-[11px]">
              <button
                type="button"
                onClick={() => setViewMode('svg')}
                className={`px-2 py-0.5 rounded-md font-medium flex items-center gap-1 cursor-pointer transition-all ${
                  viewMode === 'svg' ? 'bg-white text-violet-700 shadow-xs font-semibold' : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                <Cpu className="w-3 h-3" />
                Diagram
              </button>
              <button
                type="button"
                onClick={() => setViewMode('qasm')}
                className={`px-2 py-0.5 rounded-md font-medium flex items-center gap-1 cursor-pointer transition-all ${
                  viewMode === 'qasm' ? 'bg-white text-violet-700 shadow-xs font-semibold' : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                <Code2 className="w-3 h-3" />
                OpenQASM
              </button>
            </div>
          </div>
        </div>
      )}

      {viewMode === 'svg' || compact ? (
        <div className="rounded-xl bg-slate-50/70 border border-slate-200/80 px-2 py-2 overflow-x-auto flex items-center justify-center">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="w-full max-w-[480px] h-auto"
            role="img"
            aria-label={`Quantum circuit for ${data.ket}`}
          >
            {/* Horizontal qubit wires */}
            <line x1={leftPad - 10} y1={y0} x2={width - rightPad + 8} y2={y0} stroke="#334155" strokeWidth={2} />
            <line x1={leftPad - 10} y1={y1} x2={width - rightPad + 8} y2={y1} stroke="#334155" strokeWidth={2} />

            {/* Wire labels */}
            <text
              x={leftPad - 16}
              y={y0 + 4}
              textAnchor="end"
              fontSize={compact ? 11.5 : 12.5}
              fontWeight="700"
              fill="#0f172a"
              fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
            >
              {compact ? 'q0 |0⟩' : 'q0 (A) |0⟩'}
            </text>
            <text
              x={leftPad - 16}
              y={y1 + 4}
              textAnchor="end"
              fontSize={compact ? 11.5 : 12.5}
              fontWeight="700"
              fill="#0f172a"
              fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
            >
              {compact ? 'q1 |0⟩' : 'q1 (B) |0⟩'}
            </text>

            {/* Gates */}
            {gates.map((gate, idx) => {
              const cx = colX(gate.column);
              const q = gate.qubits[0];
              const gy = q === 0 ? y0 : y1;

              if (gate.gate === 'CX') {
                return (
                  <g key={`cx-${idx}`}>
                    <line x1={cx} y1={y0} x2={cx} y2={y1 + 14} stroke="#1e293b" strokeWidth={2.2} />
                    <circle cx={cx} cy={y0} r={5.5} fill="#1e293b" />
                    <circle cx={cx} cy={y1} r={13} fill="#ffffff" stroke="#1e293b" strokeWidth={2.2} />
                    <line x1={cx - 8} y1={y1} x2={cx + 8} y2={y1} stroke="#1e293b" strokeWidth={2.2} />
                    <line x1={cx} y1={y1 - 8} x2={cx} y2={y1 + 8} stroke="#1e293b" strokeWidth={2.2} />
                  </g>
                );
              }

              if (gate.gate === 'NOISE') {
                return (
                  <g key={`noise-${idx}`}>
                    <rect
                      x={cx - 26}
                      y={y0 - 20}
                      width={52}
                      height={y1 - y0 + 40}
                      rx={8}
                      fill="#fef3c7"
                      stroke="#d97706"
                      strokeWidth={1.8}
                      strokeDasharray="4 2"
                    />
                    <text
                      x={cx}
                      y={(y0 + y1) / 2 - 4}
                      textAnchor="middle"
                      fontSize={9.5}
                      fontWeight="700"
                      fill="#92400e"
                    >
                      DEPOL
                    </text>
                    <text
                      x={cx}
                      y={(y0 + y1) / 2 + 9}
                      textAnchor="middle"
                      fontSize={9}
                      fontFamily="ui-monospace, SFMono-Regular, monospace"
                      fill="#b45309"
                    >
                      p={data.depolarizing_error.toFixed(2)}
                    </text>
                  </g>
                );
              }

              if (gate.gate === 'MEASURE') {
                return (
                  <g key={`m-${idx}`}>
                    <rect
                      x={cx - 17}
                      y={gy - 16}
                      width={34}
                      height={32}
                      rx={6}
                      fill="#f1f5f9"
                      stroke="#334155"
                      strokeWidth={1.8}
                    />
                    <path
                      d={`M ${cx - 10} ${gy + 6} A 10 10 0 0 1 ${cx + 10} ${gy + 6}`}
                      fill="none"
                      stroke="#334155"
                      strokeWidth={1.8}
                    />
                    <line
                      x1={cx}
                      y1={gy + 6}
                      x2={cx + 7}
                      y2={gy - 7}
                      stroke="#0f172a"
                      strokeWidth={1.8}
                      strokeLinecap="round"
                    />
                  </g>
                );
              }

              // Single-qubit unitary gate box (H, X, Z, I)
              const palette: Record<string, { fill: string; stroke: string; text: string }> = {
                H: { fill: '#dbeafe', stroke: '#0284c7', text: '#0369a1' },
                X: { fill: '#ede9fe', stroke: '#7c3aed', text: '#5b21b6' },
                Z: { fill: '#e0e7ff', stroke: '#4f46e5', text: '#3730a3' },
                I: { fill: '#f1f5f9', stroke: '#64748b', text: '#475569' },
              };
              const style = palette[gate.gate] || palette.I;

              return (
                <g key={`g-${idx}`}>
                  <rect
                    x={cx - 18}
                    y={gy - 17}
                    width={36}
                    height={34}
                    rx={6}
                    fill={style.fill}
                    stroke={style.stroke}
                    strokeWidth={2}
                  />
                  <text
                    x={cx}
                    y={gy + 5}
                    textAnchor="middle"
                    fontSize={14}
                    fontWeight="800"
                    fill={style.text}
                    fontFamily="ui-sans-serif, system-ui, sans-serif"
                  >
                    {gate.label}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      ) : (
        <div className="relative rounded-xl bg-slate-950 border border-slate-800 p-3.5 text-slate-100">
          <button
            type="button"
            onClick={handleCopy}
            className="absolute top-2.5 right-2.5 inline-flex items-center gap-1 px-2 py-1 rounded-md bg-slate-800 hover:bg-slate-700 text-[10px] font-medium text-slate-200 cursor-pointer"
          >
            {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
          <pre className="text-[11px] font-mono leading-relaxed overflow-x-auto pr-16 text-sky-200">
            {data.circuit.openqasm.trim()}
          </pre>
        </div>
      )}

      <div className="text-center text-xs font-semibold text-slate-700 pt-0.5">
        {data.ket} = {data.equation}
      </div>
    </div>
  );
};
