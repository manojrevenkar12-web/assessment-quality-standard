# 0004: Keep lineage on every report so failures can be attributed to a stage

**Status:** accepted

**Context.** "The report was wrong" does not tell an engineer what to fix. Extraction, mapping, the sufficiency rule
and the drafter each fail differently.

**Decision.** Every stage writes its output onto the report. A defect is attributed to the first stage whose output
departs from the references (extracted statements and settings, statement labels, sufficiency status, drafter edits).

**Consequences.** Attribution is only as good as the references: when real defects are rare, reference noise adds
phantom defects. Use attribution to choose what to fix first, not as a precise share chart.
