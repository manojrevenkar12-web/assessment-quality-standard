# AGENTS.md

How to work in this repository. Read before changing anything.

## Invariants

1. **The consultants decide what good is; code measures against it.** Harm weights, defect kinds and rubric text
   live in `configs/standard.json`. Never change a weight to make a result look better.
2. **Every number is in a config.** World, standard, gates, claims: `configs/*.json`. No magic numbers in `src/`.
3. **Same luck for every design.** Pipeline randomness comes from `World.draws` (one draw per statement and
   criterion). Do not call a global RNG inside a stage.
4. **Lineage is kept.** Every stage writes its output onto the `Report`. Attribution depends on it.
5. **Claims before held-out.** `configs/claims.json` is committed before `aqs heldout` runs and never edited after.
   A second held-out run needs `--force REASON` and is logged in `docs/HELDOUT_LOG.md`.
6. **Results are generated.** `results/*.json`, `README.md` and `web/public/data/report.json` come from the CLI.
   Edit `docs/README.template.md`, never `README.md`.
7. **Say what is simulated.** Any new mechanic gets a line in the README's limits section.
8. **Typed and tested.** `ruff check`, `ruff format --check`, `mypy` and `pytest` pass before a commit.

## Commands

```bash
pip install -e ".[dev]"
pytest -q && ruff check src tests && ruff format --check src tests && mypy
cd src && python -m aqs.cli dev && python -m aqs.cli check && python -m aqs.cli report
cd web && npm ci && npm test && npm run build
```

## Layout

`src/aqs/world` cases and truth · `standard` consultants and agreement · `pipeline` the stages · `evals` defects,
judge, stage metrics · `lab` changes, gates, study, report · `web` console (feature folders, theme tokens).
