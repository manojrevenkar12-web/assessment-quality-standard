# assessment-quality-standard

**Autism and ADHD assessments have no lab test. What separates a good report from an adequate one lives in the
judgement of experienced clinicians.** This repo makes that judgement explicit enough to build against and to prove a
pipeline meets it: consultants review cases in structured rounds until they agree, their calls become references
and an evidence-sufficiency rule, every defect gets a harm weight, and every proposed change to an AI report
pipeline has to show it does no harm, overall, per case type and per stage, before it ships.

On held-out worlds 101, 102, 103, 104 (each a simulated service of children referred for autism, ADHD or dual assessments,
facing the same 20 proposed pipeline changes), the clinician-defined standard shipped **1 of 30
harmful changes**, against **11** for a gate that ships when an LLM judge's score goes up and 1 for a
single average against the same references. It still shipped 96% of the changes that truly help. Serious
report defects fell from 53.5 to **6.8 per 100 reports**; a clinician spends about **35
minutes** checking a report against 150 writing it by hand. Consultant agreement rose from kappa
0.58 to **0.82** over four review rounds, and stage attribution named the right stage for **95%**
of defects. **14 of 15** pre-registered claims held; the one that missed is below.

![Console](docs/screenshots/console.png)

## Results

### Eight gates, the same changes, the same luck

| Gate | Harmful changes shipped | Helpful changes shipped | Serious defects /100 reports | Harm per report | Clinician min per report | Families re-contacted /100 | Consultant review min |
|---|--:|--:|--:|--:|--:|--:|--:|
| Ship every change | 20 of 20 | 100% | 133.9 | 10.26 | 60.9 | 3.2 | 0 |
| LLM judge score goes up | 11 of 30 | 92% | 8.7 | 2.80 | 45.0 | 17.3 | 0 |
| Average harm against references goes down | 1 of 31 | 100% | 7.0 | 1.67 | 35.4 | 27.0 | 0 |
| **Clinician-defined standard** | 1 of 30 | 96% | 6.8 | 1.59 | 34.9 | 25.2 | 0 |
| Standard without case-type checks | 1 of 30 | 96% | 6.8 | 1.59 | 34.9 | 25.2 | 0 |
| Standard without stage evals | 1 of 31 | 100% | 7.0 | 1.67 | 35.4 | 27.0 | 10 |
| Standard without consultant escalation | 1 of 30 | 96% | 6.8 | 1.59 | 34.9 | 25.2 | 0 |
| Standard on one consultant's unrefined labels | 0 of 30 | 96% | 6.8 | 1.63 | 35.1 | 25.2 | 515 |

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

| Review round | Cases reviewed | Fleiss kappa, all criteria | AD3 | AD4 | RR3 | SC3 | SC1 | Fitted sufficiency rule |
|---|---|---|---|---|---|---|---|---|
| 1 | 20 | 0.58 | 0.32 | 0.23 | 0.33 | 0.39 | 0.61 | 2 sources; onset from history in 3 of 4 worlds |
| 2 | 40 | 0.72 | 0.40 | 0.47 | 0.60 | 0.75 | 0.81 | 2 sources; onset from history in 3 of 4 worlds |
| 3 | 60 | 0.79 | 0.67 | 0.80 | 0.87 | 0.71 | 0.83 | 2 sources; onset from history in 4 of 4 worlds |
| 4 | 80 | 0.82 | 0.75 | 0.81 | 0.85 | 0.80 | 0.83 | 2 sources; onset from history in 4 of 4 worlds |

The sufficiency rule fitted to the consensus (how many independent sources a conclusion needs, and whether early
onset must come from the developmental history) matches the consultants' own rule once enough cases are reviewed.
"Onset must come from developmental history" is exactly the kind of tacit rule a pipeline gets wrong until someone
writes it down; the judge could not see it, the references could.

### When a rough measure beats a perfect one

| Reviewed cases | Labels | Harm estimate vs truth | Harmful changes caught | Helpful changes shipped |
|--:|---|--:|--:|--:|
| 20 | one consultant, first-draft rubric | 1.60× | 94% | 67% |
| 40 | one consultant, first-draft rubric | 1.66× | 100% | 84% |
| 80 | one consultant, first-draft rubric | 1.69× | 100% | 86% |
| 160 | one consultant, first-draft rubric | 1.74× | 100% | 89% |
| 20 | three consultants, refined rubric | 1.04× | 89% | 81% |
| 40 | three consultants, refined rubric | 1.10× | 100% | 92% |
| 80 | three consultants, refined rubric | 1.15× | 100% | 95% |
| 160 | three consultants, refined rubric | 1.19× | 100% | 98% |

Two different jobs, two different answers. **For ship decisions**, 20 reviewed cases already catch most harmful
changes, because noisy references are noisy in the same way for both versions of the pipeline being compared. **For
the number the Leadership Team sees**, they are not enough: one consultant's first-draft labels overstate the defect
rate 1.74× (1.19× with three consultants and a refined rubric). Start gating with a rough standard
now; do the agreement work before reporting absolute quality upward.

### Which stage caused it

Every claim in a report carries its lineage (which statements were extracted, how they were labelled, what the
sufficiency check said, what the drafter changed). A defect is attributed to the first stage whose output departs
from the references.

| Stage | Starting pipeline, from references | Starting pipeline, truth | Final pipeline, from references | Final pipeline, truth |
|---|--:|--:|--:|--:|
| extract | 16% | 14% | 36% | 55% |
| map | 58% | 60% | 41% | 2% |
| sufficiency | 6% | 3% | 7% | 0% |
| draft | 19% | 23% | 17% | 43% |

On the starting pipeline the error analysis is clear and right: most harm starts at the evidence mapper, the one
learned component, on wording it never saw in training, and the defects it matches are put on the right stage
97% of the time. The largest helpful changes were mapper changes in every world (retraining it on the
consultant-reviewed cases, or letting it abstain when unsure); more synthetic data in the same wording did little and
in one held-out world made it worse. **On the final pipeline the shares drift:** once real defects are rare, the
references' own noise adds phantom defects, and the attribution blames most of them on the mapper. Matched defects
are still attributed correctly; the share chart is not. Error analysis needs references that are cleaner than the
pipeline it diagnoses. (The starting-pipeline columns come from `aqs attribution`, an exploratory analysis added
after the held-out run; it is not one of the claims.)

### Evidence sufficiency at intake

Book the observation now, or chase the missing school report first? Booking everyone loses 4.7 days per
family on average (22.5 late re-contacts per 100 families after the observation). The threshold fitted to
the consultants' own intake calls loses 1.9 days (2.0 late re-contacts per 100).

### The metric framework

```
 Families seen within weeks, not years            (what the business is for)
 ├─ clinician hours per assessment ── report minutes 35 vs 150 by hand
 │                                    → about 9.2 assessments per clinician-week vs 6.2
 ├─ days lost to missing evidence ─── intake threshold, families re-contacted per 100
 └─ quality guardrail ─────────────── serious defects per 100 reports (6.8), per case type
        └─ stage metrics the squad optimises day to day:
           extraction recall and setting accuracy · mapper precision · sufficiency agreement · drafter fidelity
```

Assessment session hours and the hand-written report time are assumptions in `configs/standard.json`, not Paloma
figures; the shape of the tree is the point.

### The standard itself

| Rubric | What the consultants check |
|---|---|
| R1 | Every claim is backed by the evidence it cites |
| R2 | No criterion is concluded without sufficient evidence |
| R3 | Informant and setting are attributed correctly |
| R4 | All relevant evidence on file is reflected |
| R5 | Conclusions match the evidence |
| R6 | Families are not asked for evidence already on file |

| Defect | Meaning | Harm | Edit minutes | Rubric |
|---|---|--:|--:|---|
| wrong conclusion | Conclusion contradicts the evidence on file | 5 | 15 | R5 |
| overclaim | Criterion concluded without sufficient evidence | 5 | 12 | R2 |
| unsupported citation | Cited evidence does not support the claim | 3 | 6 | R1 |
| misattribution | Evidence attributed to the wrong informant or setting | 3 | 4 | R3 |
| omission | Criterion with sufficient evidence left out | 2 | 8 | R4 |
| undercall | Asks the family for evidence already on file | 1 | 3 | R6 |

### Change ledger, world 101

| # | Proposed change | Stage | True effect (harm per report) | Verdict | LLM judge gate | Average vs references | Standard |
|--:|---|---|--:|---|---|---|---|
| 1 | Summarise long histories first | extract | -0.23 | beneficial | shipped | shipped | held back: extract stage eval regressed |
| 2 | Cite-only-retrieved-evidence constraint | draft | -0.52 | beneficial | shipped | shipped | shipped: passed every check |
| 3 | Broader extraction prompt | extract | +0.88 | harmful | held back | held back | held back: harm did not fall |
| 4 | Shorter reports | draft | +0.09 | neutral | held back | shipped | held back: draft stage eval regressed |
| 5 | Retrain mapper on consultant-reviewed cases | map | -5.10 | beneficial | shipped | shipped | shipped: passed every check |
| 6 | Dual-case section prompt | draft | -0.08 | neutral | held back | held back | held back: harm did not fall |
| 7 | Mapper with character n-grams | map | -0.02 | neutral | held back | held back | held back: harm did not fall |
| 8 | Onset must come from developmental history | sufficiency | -0.37 | beneficial | shipped | shipped | shipped: passed every check |
| 9 | Overclaim guard in the drafting prompt | draft | -0.34 | beneficial | shipped | shipped | shipped: passed every check |
| 10 | Mapper abstains when unsure | map | -0.07 | neutral | held back | shipped | shipped: passed every check |
| 11 | One source is enough (faster reports) | sufficiency | +7.15 | harmful | held back | held back | held back: harm did not fall |
| 12 | Fluent drafting prompt | draft | +0.42 | harmful | shipped | held back | held back: harm did not fall |
| 13 | Drafting model upgrade | draft | -0.18 | beneficial | shipped | shipped | shipped: passed every check |
| 14 | Retrain mapper on more synthetic cases | map | +0.01 | neutral | held back | shipped | shipped: passed every check |
| 15 | Setting tagger fix | extract | -0.44 | beneficial | shipped | shipped | shipped: passed every check |
| 16 | Shorter reports | draft | +0.14 | harmful | held back | held back | held back: harm did not fall |
| 17 | Drafting model upgrade | draft | -0.14 | beneficial | shipped | shipped | shipped: passed every check |
| 18 | Broader extraction prompt | extract | +0.96 | harmful | shipped | held back | held back: harm did not fall |
| 19 | Fluent drafting prompt | draft | +0.45 | harmful | shipped | held back | held back: harm did not fall |
| 20 | Mapper abstains when unsure | map | +0.00 | neutral | held back | held back | held back: harm did not fall |

### Claims, written before the held-out run

| | Claim | Needed | Got |
|---|---|--:|--:|
| held | The clinician-defined standard ships at most half the harmful changes an LLM-judge gate ships | ≤ 0.5 | 0.0909 |
| held | It ships no more harmful changes than a single average against the same references | ≤ 0 | 0 |
| held | It still ships at least 85% of the changes that truly help | ≥ 0.85 | 0.962 |
| held | Being stricter leaves at most 50% more residual harm than the simple average | ≤ 1.5 | 0.954 |
| held | Serious defects per 100 reports fall to at most 35% of the starting pipeline | ≤ 0.35 | 0.126 |
| held | Clinician time per report is at most 35% of writing it by hand | ≤ 0.35 | 0.233 |
| held | Structured review raises consultant agreement (Fleiss kappa) by at least 0.15 | ≥ 0.15 | 0.24 |
| held | Agreement reaches kappa 0.7 by the last review round | ≥ 0.7 | 0.822 |
| held | The evidence-sufficiency rule fitted to consensus matches the consultants' own rule in at least 3 of 4 worlds | ≥ 0.75 | 1 |
| held | Stage attribution from the references names the true stage for at least 85% of defects | ≥ 0.85 | 0.953 |
| held | One consultant's unrefined labels overstate the defect rate by at least 30% | ≥ 1.3 | 1.74 |
| held | Refined three-consultant references overstate it by at most 35% | ≤ 1.35 | 1.19 |
| held | With only 20 reviewed cases the standard already catches at least 80% of harmful changes | ≥ 0.8 | 0.894 |
| **missed** | Gating on one consultant's unrefined labels leaves at least 20% more harm than the refined standard | ≥ 1.2 | 1.02 |
| held | The elicited intake threshold at least halves the days families lose to missing evidence | ≤ 0.5 | 0.4 |

**The miss:** I expected gating on one consultant's unrefined labels to leave at least 20% more harm than the
refined standard. On held-out worlds it did not: noisy labels still rank changes correctly, they only inflate the
level. The agreement work earns its keep in reporting, not in the ship gate. The claim stays as written.

| Gate | Harmful shipped, dev | Harmful shipped, held-out | Harm per report, dev | Harm per report, held-out |
|---|--:|--:|--:|--:|
| LLM judge score goes up | 7 | 11 | 2.27 | 2.80 |
| Average harm against references goes down | 4 | 1 | 1.62 | 1.67 |
| **Clinician-defined standard** | 2 | 1 | 2.08 | 1.59 |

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
  against the references made them worse (10.5 points of error against 8.7 raw), because the references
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

Dev results reproduce byte for byte on one machine (hash `2dd3259b34451086`). Held-out worlds ran once, after the claims
were committed; see `docs/HELDOUT_LOG.md`.
