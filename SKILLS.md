# SKILLS.md

Repeatable tasks.

## Add a proposed change
1. Add a template to `src/aqs/lab/changes.py` with the stage it touches.
2. Run `aqs dev` and read the ledger in the README: does each gate decide as you expect, and why?
3. If it changes a conclusion, add a test in `tests/`.

## Add a rubric criterion or defect kind
1. Add it to `configs/standard.json` with harm, edit minutes and the rubric item it maps to.
2. Detect it in `src/aqs/evals/defects.py` and name the stage that causes it.
3. Give the judge a sensitivity and specificity for it, or say in the README why it is reference-only.

## Run a review round with real consultants (outside the simulation)
1. Sample 20 completed assessments per case type; strip identifiers.
2. Each consultant records met / not met / insufficient per criterion, alone.
3. Compute Fleiss kappa per criterion (`aqs.standard.agreement`); adjudicate and rewrite any criterion below 0.7.
4. Fit the sufficiency rule to the consensus (`aqs.standard.elicit.fit_rule`) and review it with them.

## Regenerate everything
`cd src && python -m aqs.cli dev && python -m aqs.cli report`, then screenshots with `docs/screenshots/shoot.py`.
