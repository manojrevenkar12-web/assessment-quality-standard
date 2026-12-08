# 0002: Harm weights come from the consultants, not from engineers

**Status:** accepted

**Context.** "Quality" as one aggregate number hides what matters clinically: concluding a criterion without enough
evidence is worse than asking a family for a document twice.

**Decision.** Each defect kind has a harm weight and an edit-minutes cost, set with the Consultant Child
Psychiatrists in structured review and recorded in `configs/standard.json`. Serious defects (wrong conclusion,
overclaim) get their own guardrail in the gate.

**Consequences.** Changing a weight is a clinical decision with a named owner, reviewed like a change to the pathway.
