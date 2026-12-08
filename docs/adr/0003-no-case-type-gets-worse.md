# 0003: No case type may get worse, even if the average improves

**Status:** accepted

**Context.** Autism, ADHD and dual assessments share a pipeline. A prompt that helps dual reports can quietly make
autism-only reports worse while the average improves.

**Decision.** The gate checks harm per case type at the 90% bound of a paired bootstrap. When a case type looks worse,
the changed cases go to consultant review before the change is rejected.

**Consequences.** Some helpful changes are held back on a noisy sample (one dev world). The claims bound that cost.
