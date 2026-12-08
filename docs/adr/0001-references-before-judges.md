# 0001: Score against consultant references, use the judge for monitoring only

**Status:** accepted

**Context.** An LLM judge is cheap and covers every report, but it cannot see what it was never told: a setting
attributed to the wrong informant, onset evidenced from a school report instead of the developmental history. It also
rewards longer reports.

**Decision.** Ship decisions are scored against references the consultants agreed on, on a golden set. The judge is
calibrated against the same references and used for live monitoring and triage of reports for human review.

**Consequences.** Every gate needs a golden set the consultants maintain. In the simulation the judge-only gate shipped
far more harmful changes than any reference-based gate.
