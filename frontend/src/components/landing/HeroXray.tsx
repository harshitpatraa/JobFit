import Gauge from "../ui/Gauge";
import { Bar } from "../ui/bits";

type Seg = string | { hl: string };
// Sample resume lines. Highlights light up in sequence as the scan beam passes each line.
const LINES: { bold?: boolean; dim?: boolean; segs: Seg[] }[] = [
  { bold: true, segs: ["Aarav Mehta"] },
  { dim: true, segs: [{ hl: "aarav@mail.com" }, "  |  ", { hl: "github.com/aarav" }] },
  { dim: true, segs: ["Skills"] },
  { segs: [{ hl: "Python" }, ", ", { hl: "FastAPI" }, ", ", { hl: "PostgreSQL" }, ", Docker"] },
  { dim: true, segs: ["Experience"] },
  { segs: ["Built REST APIs serving ", { hl: "5,000+ daily requests" }] },
  { segs: ["Cut query latency ", { hl: "40%" }, " with indexing"] },
  { segs: ["Wrote ", { hl: "40+ JUnit tests" }, " at 85% coverage"] },
];
const PERIOD = 6;

export default function HeroXray() {
  return (
    <div className="relative mx-auto w-full max-w-xl" aria-label="Animated example of a resume being scanned">
      <div className="g-border glass relative overflow-hidden p-6 pb-7 shadow-soft">
        <div className="mb-4 flex items-center justify-between text-xs text-zinc-500"><span>sample-resume.pdf</span><span>Scanning</span></div>
        <div className="relative space-y-3 font-medium">
          {LINES.map((l, i) => (
            <p key={i} className={`text-[15px] leading-6 ${l.bold ? "text-lg font-semibold text-white" : l.dim ? "pt-2 text-xs text-zinc-500" : "text-zinc-300"}`}>
              {l.segs.map((s, j) => typeof s === "string" ? <span key={j}>{s}</span> : (
                <span key={j} className="hl text-white" style={{ animationDelay: `${(PERIOD * (i + 0.6)) / LINES.length}s` }}>{s.hl}</span>
              ))}
            </p>
          ))}
          <div aria-hidden className="beam pointer-events-none absolute -left-6 -right-6 h-px bg-white" style={{ boxShadow: "0 0 24px 4px rgba(255,255,255,0.45)" }} />
        </div>
      </div>

      <div className="floaty glass absolute -bottom-10 -right-2 w-64 p-4 shadow-soft sm:-right-10">
        <div className="flex items-center gap-4">
          <Gauge value={82} size={84} stroke={6} caption="Sample ATS score" />
          <div className="flex-1 space-y-2.5 text-xs text-zinc-400">
            <div><div className="mb-1 flex justify-between"><span>Skills</span><span>90</span></div><Bar value={90} /></div>
            <div><div className="mb-1 flex justify-between"><span>Impact</span><span>76</span></div><Bar value={76} /></div>
            <div><div className="mb-1 flex justify-between"><span>Format</span><span>85</span></div><Bar value={85} /></div>
          </div>
        </div>
      </div>
    </div>
  );
}
