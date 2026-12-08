import type { Report } from "../../data/types";

export function Claims({ report }: { report: Report }) {
  if (!report.claims.length) return <p className="muted">The held-out worlds have not run yet, so no claim has been checked.</p>;
  const held = report.claims.filter((c) => c.held).length;
  return (
    <div className="card">
      <p className="small muted">{held} of {report.claims.length} held. Written from the dev worlds and committed before the held-out run; never edited after it.</p>
      <ul className="claims">
        {report.claims.map((c) => (
          <li key={c.id} className={c.held ? "" : "missed"}>
            <span className="tag">{c.held ? "held" : "missed"}</span>
            <span>{c.text}</span>
            <span className="num small">{c.value.toFixed(c.value > 10 ? 0 : 2)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
