import type { Report } from "../../data/types";
import { fixed } from "../../ui/format";

const W = 520, H = 220, P = 36;

export function Agreement({ report }: { report: Report }) {
  const rounds = report.worlds[0].trajectory.length;
  const x = (r: number) => P + ((W - 2 * P) * (r - 1)) / Math.max(rounds - 1, 1);
  const y = (k: number) => H - P - (H - 2 * P) * Math.max(0, Math.min(1, (k - 0.3) / 0.7));
  const mean = Array.from({ length: rounds }, (_, r) => report.worlds.reduce((s, w) => s + w.trajectory[r].kappa, 0) / report.worlds.length);
  const path = (ks: number[]) => ks.map((k, i) => `${i ? "L" : "M"}${x(i + 1)},${y(k)}`).join(" ");
  const w0 = report.worlds[0];
  return (
    <div className="grid2">
      <figure className="card">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Fleiss kappa rises from ${fixed(mean[0], 2)} to ${fixed(mean[rounds - 1], 2)} over ${rounds} review rounds`}>
          <line x1={P} x2={W - P} y1={y(0.7)} y2={y(0.7)} className="target" />
          <text x={W - P} y={y(0.7) - 6} textAnchor="end" className="axis">target 0.7</text>
          {report.worlds.map((w) => (
            <path key={w.seed} d={path(w.trajectory.map((t) => t.kappa))} className="faint" />
          ))}
          <path d={path(mean)} className="main" />
          {mean.map((k, i) => (
            <g key={i}>
              <circle cx={x(i + 1)} cy={y(k)} r={5} className="dot" />
              <text x={x(i + 1)} y={y(k) - 12} textAnchor="middle" className="label">{fixed(k, 2)}</text>
              <text x={x(i + 1)} y={H - 10} textAnchor="middle" className="axis">round {i + 1}</text>
            </g>
          ))}
        </svg>
        <figcaption className="small muted">Fleiss kappa across four consultants, every criterion; thin lines are single worlds.</figcaption>
      </figure>
      <div className="card">
        <h3>The rule the consensus implies</h3>
        <p className="small muted">Fitted to the consultants' consensus after each round, world {w0.seed}.</p>
        <table className="tbl">
          <thead><tr><th>Round</th><th>Cases</th><th>Sources needed</th><th>Onset from history</th></tr></thead>
          <tbody>
            {w0.rules.map((r) => (
              <tr key={r.round}><td>{r.round}</td><td>{r.cases}</td><td>{r.min_sources}</td><td>{r.onset_needs_history ? "Yes" : "No"}</td></tr>
            ))}
          </tbody>
        </table>
        <p className="small">"Onset must come from the developmental history" only appears once enough cases are reviewed. The judge never sees it; the references do.</p>
      </div>
    </div>
  );
}
