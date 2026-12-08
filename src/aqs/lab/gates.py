"""What a change has to demonstrate before it ships, for each design.

* ``ship_all``: no gate.
* ``judge_aggregate``: the LLM judge's average rubric score goes up. What most teams start with.
* ``reference_aggregate``: average harm against the consultants' references goes down (one pooled number).
* ``standard``: the clinician-defined standard. Harm must fall on average; serious defects must not rise beyond a
  margin at the 90% bound of a paired bootstrap; no case type may look worse, beyond a margin; the eval of the stage
  the change touches must not regress; and golden cases that earlier changes fixed must stay fixed (the regression set).
  When a case-type or regression check fails, the changed cases go to consultant review (a fresh look at just
  those cases) before the change is rejected; every reviewed case costs consultant minutes.
* ablations of ``standard`` drop one part each.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from aqs.config import lab_cfg
from aqs.evals.evaluate import Eval
from aqs.lab.changes import Change


@dataclass(frozen=True)
class Design:
    name: str
    label: str
    gate: str
    single_reviewer: bool = False
    strata: bool = True
    stage: bool = True
    escalate: bool = True


DESIGNS = [
    Design("ship_all", "Ship every change", "none"),
    Design("judge_aggregate", "LLM judge score goes up", "judge"),
    Design("reference_aggregate", "Average harm vs references goes down", "aggregate"),
    Design("standard", "Clinician-defined standard", "standard"),
    Design("no_strata", "Standard, no case-type checks", "standard", strata=False),
    Design("no_stage_evals", "Standard, no stage evals", "standard", stage=False),
    Design("no_escalation", "Standard, borderline results rejected instead of reviewed", "standard", escalate=False),
    Design("single_reviewer", "Standard, one consultant's unrefined labels", "standard", single_reviewer=True),
]


def upper(diff: np.ndarray, rng: np.random.Generator, b: int, q: float) -> float:
    if len(diff) == 0:
        return 0.0
    idx = rng.integers(0, len(diff), size=(b, len(diff)))
    return float(np.quantile(diff[idx].mean(axis=1), q))


Escalate = Callable[[np.ndarray], float]


def decide(
    d: Design,
    cur: Eval,
    cand: Eval,
    change: Change,
    rng: np.random.Generator,
    regression: np.ndarray | None = None,
    escalate: Escalate | None = None,
) -> tuple[bool, str]:
    g = lab_cfg()["gate"]
    b = lab_cfg()["bootstrap"]
    if d.gate == "none":
        return True, "shipped without a gate"
    if d.gate == "judge":
        ok = bool(cand.judge.mean() > cur.judge.mean())
        return ok, "judge score up" if ok else "judge score not up"
    diff = cand.harm - cur.harm
    if d.gate == "aggregate":
        ok = bool(diff.mean() < 0)
        return ok, "average harm down" if ok else "average harm not down"
    if diff.mean() >= 0:
        return False, "harm did not fall"
    if upper(cand.serious - cur.serious, rng, b, g["ci"]) > g["serious_margin"]:
        return False, "serious defects may rise"
    if d.strata:
        for t in ("autism", "adhd", "dual"):
            m = cur.ctype == t
            if m.any() and diff[m].mean() > 0 and upper(diff[m], rng, b, g["ci"]) > g["stratum_margin"]:
                flagged = m & (diff != 0)
                if d.escalate and escalate is not None and escalate(flagged) <= 0:
                    continue  # consultants re-reviewed the changed cases and found no harm
                return False, f"{t} reports may get worse"
    if d.stage and cand.stage[change.stage] < cur.stage[change.stage] - g["stage_margin"]:
        return False, f"{change.stage} stage eval regressed"
    allowed = max(g["regression_new_failures"], int(g["regression_share"] * int(regression.sum()))) if regression is not None else 0
    if regression is not None and int((cand.serious[regression] > 0).sum()) > allowed:
        flagged = regression & (cand.serious > 0)
        if not (d.escalate and escalate is not None and escalate(flagged) <= 0):
            return False, "re-broke cases an earlier change fixed"
    return True, "passed every check"
