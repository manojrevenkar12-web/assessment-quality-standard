import type { Report } from "../../data/types";
import { fixed, pct } from "../../ui/format";

const W = 520, H = 230, P = 40;

export function Rough({ report }: { report: Report }) {
  const sizes = Array.from(new Set(report.worlds.flatMap((w) => w.learning_curve.map((c) => c.cases)))).sort((a, b) => a - b);
  const series = (["single", "refs"] as const).map((lab) => ({
    lab,
    pts: sizes.map((n) => {
      const rs = report.worlds.flatMap((w) => w.learning_curve.filter((c) => c.labels === lab && c.cases === n));
      return { n, ratio: rs.reduce((s, r) => s + r.harm_estimate / r.harm_true, 0) / rs.length, caught: rs.reduce((s, r) => s + r.harmful_caught, 0) / rs.length };
    }),
  }));
  const x = (i: number) => P + ((W - 2 * P) * i) / Math.max(sizes.length - 1, 1);
  const y = (r: number) => H - P - ((H - 2 * P) * (r - 0.8)) / 1.2;
  return (
    <div className="grid2">
      <figure className="card">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Defect-rate estimate divided by the true rate, by number of reviewed cases">
          <line x1={P} x2={W - P} y1={y(1)} y2={y(1)} className="target" />
          <text x={W - P} y={y(1) - 6} textAnchor="end" className="axis">truth</text>
          {series.map((s) => (
            <g key={s.lab} className={`s-${s.lab}`}>
              <path d={s.pts.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.ratio)}`).join(" ")} />
              {s.pts.map((p, i) => (
                <g key={p.n}>
                  <circle cx={x(i)} cy={y(p.ratio)} r={5} />
                  <text x={x(i)} y={y(p.ratio) - 10} textAnchor="middle" className="label">{fixed(p.ratio, 2)}×</text>
                </g>
              ))}
            </g>
          ))}
          {sizes.map((n, i) => (
            <text key={n} x={x(i)} y={H - 10} textAnchor="middle" className="axis">{n} cases</text>
          ))}
        </svg>
        <figcaption className="small muted">
          <span className="key-single">One consultant, first-draft rubric</span> vs <span className="key-refs">three consultants, refined rubric</span>: estimated defect rate over the true rate.
        </figcaption>
      </figure>
      <div className="card">
        <h3>Two jobs, two answers</h3>
        <p className="small">For ship decisions a rough standard is enough: with 20 reviewed cases the refined standard already catches {pct(series[1].pts[0].caught)} of harmful changes, because noise hits both versions of the pipeline alike.</p>
        <p className="small">For the number the Leadership Team sees it is not: one consultant's first-draft labels overstate the defect rate {fixed(series[0].pts[series[0].pts.length - 1].ratio, 2)}×. Gate now; do the agreement work before reporting upward.</p>
      </div>
    </div>
  );
}
