import { useReport } from "./data/useReport";
import { Agreement } from "./features/agreement/Agreement";
import { Attribution } from "./features/attribution/Attribution";
import { Claims } from "./features/claims/Claims";
import { Ledger } from "./features/ledger/Ledger";
import { MetricTree } from "./features/metrics/MetricTree";
import { Rough } from "./features/rough/Rough";
import "./features/features.css";
import "./ui/ui.css";

export default function App() {
  const { state, reload } = useReport();
  if (state.status === "loading")
    return (
      <main className="page" role="status" aria-label="Loading results">
        <div className="skeleton" style={{ height: 64, width: "60%", marginBottom: 24 }} />
        <div className="skeleton" style={{ height: 320 }} />
      </main>
    );
  if (state.status === "error")
    return (
      <main className="page state" role="alert">
        <h2>The results did not load</h2>
        <p>{state.message}</p>
        <button className="retry" onClick={reload}>Try again</button>
      </main>
    );
  const r = state.report;
  if (!r.worlds.length)
    return (
      <main className="page state">
        <h2>No worlds have run yet</h2>
        <p>Run `python -m aqs.cli dev` in src/, then `python -m aqs.cli report`.</p>
      </main>
    );
  const s = r.summary;
  const std = s["standard.harmful_shipped"];
  return (
    <main className="page">
      <header className="hero">
        <span className="small eyebrow">Autism and ADHD assessment reports · {r.which} worlds {r.seeds.join(", ")}</span>
        <h1>
          {std} harmful {std === 1 ? "change" : "changes"} shipped. The LLM-judge gate shipped <em>{s["judge_aggregate.harmful_shipped"]}</em>.
        </h1>
        <p className="lede">
          Consultants' judgement, made explicit: references they agree on, a harm weight for every defect, and a gate every pipeline change has to pass, overall, per case type and per stage.
        </p>
      </header>
      <Ledger report={r} />
      <section className="section">
        <h2>Making the judgement explicit</h2>
        <p className="muted">Four consultants, four structured review rounds. After each round, the criteria they disagree on are adjudicated and rewritten.</p>
        <Agreement report={r} />
      </section>
      <section className="section">
        <h2>When a rough measure beats a perfect one</h2>
        <Rough report={r} />
      </section>
      <section className="section">
        <h2>Which stage caused it</h2>
        <Attribution report={r} />
      </section>
      <section className="section">
        <h2>What the Leadership Team sees</h2>
        <MetricTree report={r} />
      </section>
      <section className="section">
        <h2>Claims, written before the held-out run</h2>
        <Claims report={r} />
      </section>
    </main>
  );
}
