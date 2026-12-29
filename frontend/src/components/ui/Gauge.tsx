import { animate, useReducedMotion } from "framer-motion";
import { useEffect, useId, useState } from "react";

interface Props { value: number; size?: number; stroke?: number; caption?: string; sublabel?: string }

export default function Gauge({ value, size = 200, stroke = 10, caption, sublabel }: Props) {
  const reduce = useReducedMotion();
  const [n, setN] = useState(reduce ? value : 0);
  const id = useId();
  useEffect(() => {
    if (reduce) { setN(value); return; }
    const ctl = animate(0, value, { duration: 1.4, ease: [0.22, 1, 0.36, 1], onUpdate: (v) => setN(Math.round(v)) });
    return () => ctl.stop();
  }, [value, reduce]);

  const r = (size - stroke) / 2, c = 2 * Math.PI * r;
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }} role="img" aria-label={`${caption ?? "Score"}: ${value} out of 100`}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ffffff" /><stop offset="1" stopColor="#8a8a8a" /></linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#1B1B1B" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={`url(#${id})`} strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - n / 100)} style={{ filter: "drop-shadow(0 0 10px rgba(255,255,255,0.35))" }} />
      </svg>
      <div className="absolute text-center">
        <div className="font-semibold tabular-nums tracking-tight" style={{ fontSize: size * 0.28 }}>{n}</div>
        {sublabel && <div className="-mt-1 text-sm text-zinc-400">{sublabel}</div>}
      </div>
    </div>
  );
}
