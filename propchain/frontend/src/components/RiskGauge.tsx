import React, { useEffect, useMemo, useState } from "react";

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180.0;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function describeArc(cx: number, cy: number, r: number, startAngle: number, endAngle: number) {
  const start = polarToCartesian(cx, cy, r, endAngle);
  const end = polarToCartesian(cx, cy, r, startAngle);
  const largeArcFlag = endAngle - startAngle <= 180 ? "0" : "1";
  return `M ${start.x} ${start.y} A ${r} ${r} 0 ${largeArcFlag} 0 ${end.x} ${end.y}`;
}

export default function RiskGauge(props: { score: number; level: string; riskScoreLabel?: string; levelDisplay?: string }) {
  const score = Math.max(0, Math.min(100, props.score ?? 0));
  const color = score < 40 ? "#4ade80" : score < 70 ? "#fbbf24" : "#f87171";
  const levelText = props.levelDisplay ?? props.level;
  const [p, setP] = useState(0);
  useEffect(() => {
    const t = setTimeout(() => setP(score), 50);
    return () => clearTimeout(t);
  }, [score]);

  const pathBg = useMemo(() => describeArc(100, 100, 80, -135, 135), []);
  const endAngle = -135 + (270 * p) / 100;
  const pathVal = useMemo(() => describeArc(100, 100, 80, -135, endAngle), [endAngle]);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between">
        <div className="text-sm font-semibold text-slate-800">{props.riskScoreLabel ?? "Risk score"}</div>
        <div className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold">{levelText}</div>
      </div>
      <div className="mt-4 flex justify-center">
        <svg viewBox="0 0 200 130" className="h-44 w-full max-w-md">
          <path d={pathBg} fill="none" stroke="#e2e8f0" strokeWidth="18" strokeLinecap="round" />
          <path
            d={pathVal}
            fill="none"
            stroke={color}
            strokeWidth="18"
            strokeLinecap="round"
            style={{ transition: "all 900ms ease" }}
          />
          <text x="100" y="95" textAnchor="middle" className="fill-slate-900" fontSize="30" fontWeight="700">
            {score}
            <tspan fontSize="16" fontWeight="600" className="fill-slate-600">
              %
            </tspan>
          </text>
        </svg>
      </div>
    </div>
  );
}

