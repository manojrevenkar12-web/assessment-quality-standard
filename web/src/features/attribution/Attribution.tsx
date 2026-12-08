import type { Report } from "../../data/types";
import { pct } from "../../ui/format";

const STAGES = ["extract", "map", "sufficiency", "draft"] as const;
const NAMES: Record<string, string> = { extract: "Extraction", map: "Evidence mapper", sufficiency: "Sufficiency check", draft: "Drafter" };

function avg(list: Record<string, number>[], k: string) {
  return list.length ? list.reduce((s, x) => s + (x[k] ?? 0), 0) / list.length : 0;
}

function Bar({ label, shares }: { label: string; shares: Record<string, number> }) {
  return (
    <div className="bar-row">
      <span className="small">{label}</span>
      <div className="bar" role="img" aria-label={`${label}: ${STAGES.map((s) => `${NAMES[s]} ${pct(shares[s])}`).join(", ")}`}>
        {STAGES.map((s) => (
          <span key={s} className={`seg-${s}`} style={{ width: pct(shares[s], 1) }} title={`${NAMES[s]} ${pct(shares[s])}`} />
        ))}
      </div>
    </div>
  );
}

export function Attribution({ report }: { report: Report }) {
  const base = report.base_attribution;
  const fin = report.worlds.map((w) => w.attribution);
  const share = (l: { share_est: Record<string, number>; share_true: Record<string, number> }[], k: "share_est" | "share_true") =>
    Object.fromEntries(STAGES.map((s) => [s, avg(l.map((x) => x[k]), s)]));
  if (!base.length && !fin.length) return <p className="muted">No attribution results yet. Run `python -m aqs.cli attribution`.</p>;
  return (
    <div className="card">
      {base.length > 0 && (
        <>
          <h3>Starting pipeline</h3>
          <Bar label="From references" shares={share(base, "share_est")} />
          <Bar label="Truth" shares={share(base, "share_true")} />
        </>
      )}
      <h3 style={{ marginTop: "var(--s5)" }}>Final pipeline</h3>
      <Bar label="From references" shares={share(fin, "share_est")} />
      <Bar label="Truth" shares={share(fin, "share_true")} />
      <div className="legend small muted">
        {STAGES.map((s) => (
          <span key={s}><i className={`sw seg-${s}`} /> {NAMES[s]}</span>
        ))}
      </div>
      <p className="small">Once real defects are rare, the references' own noise adds phantom defects and the mapper gets the blame. Error analysis needs references cleaner than the pipeline it diagnoses.</p>
    </div>
  );
}
