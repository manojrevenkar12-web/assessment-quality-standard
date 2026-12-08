# assessment-quality-standard

**Autism and ADHD assessments have no lab test. What separates a good report from an adequate one lives in the
judgement of experienced clinicians.** This repo makes that judgement explicit enough to build against and to prove a
pipeline meets it: consultants review cases in structured rounds until they agree, their calls become references
and an evidence-sufficiency rule, every defect gets a harm weight, and every proposed change to an AI report
pipeline has to show it does no harm, overall, per case type and per stage, before it ships.

On {{WHICH}} worlds {{SEEDS}} (each a simulated service of children referred for autism, ADHD or dual assessments,
facing the same 20 proposed pipeline changes), the clinician-defined standard shipped **{{H_STD}} of {{H_TOTAL}}
harmful changes**, against **{{H_JUDGE}}** for a gate that ships when an LLM judge's score goes up and {{H_AVG}} for a
single average against the same references. It still shipped {{GOOD_STD}} of the changes that truly help. Serious
report defects fell from {{SER_BASE}} to **{{SER_STD}} per 100 reports**; a clinician spends about **{{MIN_STD}}
minutes** checking a report against {{MIN_MANUAL}} writing it by hand. Consultant agreement rose from kappa
{{K_FIRST}} to **{{K_LAST}}** over four review rounds, and stage attribution named the right stage for **{{ATTR}}**
of defects. **{{CLAIMS_HELD}}** pre-registered claims held; the one that missed is below.

![Console](docs/screenshots/console.png)

## Results

### Eight gates, the same changes, the same luck

{{DESIGNS}}

Every gate sees the same stream of changes, in the same order, on the same cases, with the same random draws
for every stage (common random numbers), so differences come from the gate. "Harmful" and "helpful" are the
simulation's truth on 300 cases no gate sees: harmful if harm per report rises by more than 0.1 overall **or by more
than 0.25 for any case type**. In a clinical service, a change that helps dual assessments by making autism-only
reports worse is not an improvement.

What the numbers say:

* **The judge is the weak link, not the pipeline.** An LLM judge that reads prose well and settings badly, and likes
  longer reports, waved through "Fluent drafting prompt" and "Broader extraction prompt" again and again. Both read
  better and drop or misattribute evidence.
* **Once references exist, most of the safety comes from them.** A single average against the consultants'
  references already catches most harmful changes. The standard's extra checks (case types, stage evals, a
  regression set, escalation to consultants) catch the rest, and in one dev world they held back a large helpful
  change because the ADHD sample looked worse, even after a second consultant look. Strictness has a price; the
  claims bound it.
* **The checks overlap.** Removing any single extra check rarely changes the outcome in these worlds. Removing the
  references (the judge gate) changes it a lot.

### Making the judgement explicit

Four simulated consultants record, for each criterion, whether the evidence on file shows it met, not met, or is
insufficient to say. Each has a slightly different threshold, and the first-draft wording of some criteria is vague.
After each round, the criteria they disagree on are adjudicated and rewritten.

{{AGREEMENT}}

The sufficiency rule fitted to the consensus (how many independent sources a conclusion needs, and whether early
onset must come from the developmental history) matches the consultants' own rule once enough cases are reviewed.
"Onset must come from developmental history" is exactly the kind of tacit rule a pipeline gets wrong until someone
writes it down; the judge could not see it, the references could.

### When a rough measure beats a perfect one

{{LEARNING}}

Two different jobs, two different answers. **For ship decisions**, 20 reviewed cases already catch most harmful
changes, because noisy references are noisy in the same way for both versions of the pipeline being compared. **For
the number the Leadership Team sees**, they are not enough: one consultant's first-draft labels overstate the defect
rate {{EST_SINGLE}}× ({{EST_REFS}}× with three consultants and a refined rubric). Start gating with a rough standard
now; do the agreement work before reporting absolute quality upward.

### Which stage caused it

Every claim in a report carries its lineage (which statements were extracted, how they were labelled, what the
sufficiency check said, what the drafter changed). A defect is attributed to the first stage whose output departs
from the references.

{{ATTRIBUTION}}

On the starting pipeline the error analysis is clear and right: most harm starts at the evidence mapper, the one
learned component, on wording it never saw in training, and the defects it matches are put on the right stage
{{ATTR_BASE}} of the time. The largest helpful changes were mapper changes in every world (retraining it on the
consultant-reviewed cases, or letting it abstain when unsure); more synthetic data in the same wording did little and
in one held-out world made it worse. **On the final pipeline the shares drift:** once real defects are rare, the
references' own noise adds phantom defects, and the attribution blames most of them on the mapper. Matched defects
are still attributed correctly; the share chart is not. Error analysis needs references that are cleaner than the
pipeline it diagnoses. (The starting-pipeline columns come from `aqs attribution`, an exploratory analysis added
after the held-out run; it is not one of the claims.)

### Evidence sufficiency at intake

Book the observation now, or chase the missing school report first? Booking everyone loses {{INTAKE_ALL}} days per
family on average ({{LATE_ALL}} late re-contacts per 100 families after the observation). The threshold fitted to
the consultants' own intake calls loses {{INTAKE_EL}} days ({{LATE_EL}} late re-contacts per 100).

### The metric framework

```
 Families seen within weeks, not years            (what the business is for)
 ├─ clinician hours per assessment ── report minutes {{MIN_STD}} vs {{MIN_MANUAL}} by hand
 │                                    → about {{PER_WEEK_STD}} assessments per clinician-week vs {{PER_WEEK_MANUAL}}
 ├─ days lost to missing evidence ─── intake threshold, families re-contacted per 100
 └─ quality guardrail ─────────────── serious defects per 100 reports ({{SER_STD}}), per case type
        └─ stage metrics the squad optimises day to day:
           extraction recall and setting accuracy · mapper precision · sufficiency agreement · drafter fidelity
```

Assessment session hours and the hand-written report time are assumptions in `configs/standard.json`, not Paloma
figures; the shape of the tree is the point.

### The standard itself

| Rubric | What the consultants check |
|---|---|
{{RUBRIC}}

| Defect | Meaning | Harm | Edit minutes | Rubric |
|---|---|--:|--:|---|
{{DEFECTS}}

### Change ledger, world {{LEDGER_SEED}}

{{LEDGER}}

### Claims, written before the held-out run

{{CLAIMS}}

**The miss:** I expected gating on one consultant's unrefined labels to leave at least 20% more harm than the
refined standard. On held-out worlds it did not: noisy labels still rank changes correctly, they only inflate the
level. The agreement work earns its keep in reporting, not in the ship gate. The claim stays as written.

{{DEV_VS_HELD}}

## How it works

```
 referral record ─► extract statements ─► map each to a criterion ─► sufficiency check ─► draft report
 (history, school,   recall, setting tag     trained classifier          sources needed,       claims cite
  observation,                               (TF-IDF + logistic           onset from history    statements
  questionnaires)                             regression)
                                                     │
     every claim keeps its lineage ──────────────────┴──► defects vs references ──► harm, stage attribution
                                                                                         │
 proposed change ──► golden set (consultant references) ──► gate ──► ship / hold / escalate to consultants
```

| Path | What it is |
|---|---|
| `src/aqs/world/` | Synthetic cases with a known truth; invented phrase bank, 30% of wording held back from training |
| `src/aqs/standard/` | Consultants, Fleiss kappa, structured review rounds, fitted sufficiency rule, intake threshold |
| `src/aqs/pipeline/` | Extract, map (the trained model), sufficiency, draft; every output keeps its lineage |
| `src/aqs/evals/` | Defects and harm against any labels, stage metrics, the simulated LLM judge and its calibration |
| `src/aqs/lab/` | Change stream, gates, one world per seed, dev and locked held-out study, this README |
| `web/` | Console: React, TypeScript, Framer Motion |
| `configs/` | Every number: world, standard, gates, claims |

## Limits: what is simulated

* **No real patient data, and no real report text.** Cases, phrases and consultants are invented. The criteria are
  simplified from the domains assessments look for; no published instrument is reproduced.
* **The drafter and the judge are simulated.** Only the evidence mapper is a trained model. The drafter is a set of
  error rates (omissions, unsupported citations, overclaiming) and the judge a set of sensitivities. An LLM fits
  behind both interfaces; the gate and the attribution do not change.
* **Calibrating the judge did not help.** Correcting live judge estimates with sensitivity and specificity measured
  against the references made them worse ({{MON_CAL}} points of error against {{MON_RAW}} raw), because the references
  themselves are noisy. Live monitoring needs a small stream of consultant-reviewed reports, not a corrected judge.
* **Consultant disagreement is a noise level.** Real disagreement has reasons; adjudication here only lowers noise.
* **Harm weights and edit minutes are assumptions** in `configs/standard.json`; at Paloma they would come from the
  consultants (docs/adr/0002).
* **The regulatory file is not here.** DCB0129-style hazard logs and clinical safety cases would wrap this; the
  change ledger and the locked claims are the evidence they would cite.

## Run it

```bash
pip install -e ".[dev]"
pytest -q && ruff check src tests && mypy           # 23 tests, typed
cd src && python -m aqs.cli dev                      # every design on the dev worlds (about 2 minutes on 2 cores)
python -m aqs.cli check                              # claims against dev
python -m aqs.cli report                             # this README and the console data
cd ../web && npm ci && npm run dev                   # the console
```

Dev results reproduce byte for byte on one machine (hash `{{DEV_HASH}}`). Held-out worlds ran once, after the claims
were committed; see `docs/HELDOUT_LOG.md`.
