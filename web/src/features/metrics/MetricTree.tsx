import type { Report } from "../../data/types";
import { fixed } from "../../ui/format";

export function MetricTree({ report }: { report: Report }) {
  const s = report.summary;
  const c = report.clinician;
  const tiles = [
    { big: `${fixed(s["standard.minutes"], 0)} min`, small: `clinician time per report, against ${fixed(s.manual_minutes, 0)} by hand`, level: "Clinician hours" },
    { big: fixed(c.per_week_std, 1), small: `assessments per clinician-week, against ${fixed(c.per_week_manual, 1)} (assumed ${c.session_hours} h of sessions each)`, level: "Capacity" },
    { big: `${fixed(s["intake_days_elicited"], 1)} days`, small: `lost per family to missing evidence, against ${fixed(s["intake_days_book_all"], 1)} if every observation is booked straight away`, level: "Families' wait" },
    { big: fixed(s["standard.serious_per_100"], 1), small: `serious defects per 100 reports, from ${fixed(s["base.serious_per_100"], 1)} at the start`, level: "Quality guardrail" },
  ];
  return (
    <div className="tree">
      {tiles.map((t) => (
        <div key={t.level} className="card tile">
          <span className="small muted">{t.level}</span>
          <span className="num big">{t.big}</span>
          <span className="small">{t.small}</span>
        </div>
      ))}
      <p className="small muted tree-foot">
        Underneath, the stage metrics the squad optimises day to day: extraction recall and setting accuracy, mapper precision, sufficiency agreement, drafter fidelity. Session hours and hand-written report time are assumptions, not Paloma figures.
      </p>
    </div>
  );
}
