import { motion, useReducedMotion } from "framer-motion";
import { useState } from "react";
import type { LogEntry, Report, Verdict } from "../../data/types";
import { fixed } from "../../ui/format";
import { Segmented } from "../../ui/Segmented";

const GATES = [
  { key: "judge_aggregate", name: "LLM judge score goes up" },
  { key: "reference_aggregate", name: "Average harm vs references goes down" },
  { key: "standard", name: "Clinician-defined standard" },
] as const;

const VERDICT_TEXT: Record<Verdict, string> = { harmful: "Harmful", beneficial: "Helps", neutral: "No real effect" };

export function Ledger({ report }: { report: Report }) {
  const [seed, setSeed] = useState(report.worlds[0].seed);
  const [focus, setFocus] = useState(0);
  const reduce = useReducedMotion();
  const world = report.worlds.find((w) => w.seed === seed) ?? report.worlds[0];
  const rows = world.ledger;
  const n = rows.standard.length;
  const picked = (k: (typeof GATES)[number]["key"]): LogEntry => rows[k][focus];
  const truth = rows.standard[focus];

  return (
    <div className="ledger card">
      <div className="ledger-head">
        <p className="small muted">The same {n} proposed changes, in the order they arrived, world {seed}. Filled: shipped. Outlined: held back.</p>
        <Segmented label="World" options={report.worlds.map((w) => ({ value: w.seed, label: String(w.seed) }))} value={seed} onChange={setSeed} />
      </div>
      <div className="ledger-grid" style={{ gridTemplateColumns: `14rem repeat(${n}, minmax(0, 1fr))` }}>
        <div className="ledger-label small muted">True effect</div>
        {rows.standard.map((x, i) => (
          <button
            key={`t${i}`}
            className={`truth-dot v-${x.verdict} ${i === focus ? "is-focus" : ""}`}
            aria-label={`Change ${i + 1}: ${x.change}, ${VERDICT_TEXT[x.verdict]}`}
            aria-pressed={i === focus}
            onClick={() => setFocus(i)}
            onMouseEnter={() => setFocus(i)}
          />
        ))}
        {GATES.map((g, gi) => (
          <div key={g.key} className="ledger-row" style={{ display: "contents" }}>
            <div className={`ledger-label ${g.key === "standard" ? "is-standard" : ""}`}>{g.name}</div>
            {rows[g.key].map((x, i) => (
              <motion.div
                key={`${seed}-${g.key}-${i}`}
                className={`cell v-${x.verdict} ${x.shipped ? "shipped" : "held"} ${i === focus ? "is-focus" : ""}`}
                initial={reduce ? false : { opacity: 0, scale: 0.6 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: reduce ? 0 : 0.012 * i + 0.05 * gi, duration: 0.24, ease: [0.2, 0, 0, 1] }}
                onMouseEnter={() => setFocus(i)}
              />
            ))}
          </div>
        ))}
      </div>
      <div className="ledger-detail" aria-live="polite">
        <div>
          <span className="small muted">Change {focus + 1} · {truth.stage}</span>
          <h3>{truth.change}</h3>
          <p className="small">
            {VERDICT_TEXT[truth.verdict]}: true harm per report {truth.true_delta > 0 ? "+" : ""}
            {fixed(truth.true_delta, 2)}.
          </p>
        </div>
        <ul className="decisions">
          {GATES.map((g) => {
            const x = picked(g.key);
            const bad = x.shipped && x.verdict === "harmful";
            return (
              <li key={g.key} className={bad ? "is-bad" : ""}>
                <span className="small muted">{g.name}</span>
                <strong>{x.shipped ? "Shipped" : "Held back"}</strong>
                {g.key === "standard" && <span className="small muted">{x.why}</span>}
              </li>
            );
          })}
        </ul>
      </div>
      <div className="legend small muted">
        <span><i className="sw v-harmful" /> harmful</span>
        <span><i className="sw v-beneficial" /> helps</span>
        <span><i className="sw v-neutral" /> no real effect</span>
      </div>
    </div>
  );
}
