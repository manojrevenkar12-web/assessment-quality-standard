"""Evidence sufficiency at the intake stage: book the observation now, or chase the missing school report first?

Chasing early costs a short delay for every family chased. Not chasing when the report turns out to be needed
costs a late re-contact after the observation, which is longer. The threshold (how many criteria may still be
short of evidence before we chase) is fitted to the consultants' own intake decisions.
"""

from __future__ import annotations

import numpy as np

from aqs.config import standard_cfg
from aqs.world.cases import Case


def short_criteria(case: Case) -> int:
    n = 0
    for c in case.relevant:
        sources = {s.source for s in case.statements if s.criterion == c and s.source != "observation"}
        n += len(sources) < 2
    return n


def needed(case: Case) -> bool:
    return case.school_missing and any(v == "insufficient" for v in case.truth.values())


def policy(case: Case, threshold: float) -> bool:
    return case.school_missing and short_criteria(case) > threshold


def fit_threshold(cases: list[Case], rng: np.random.Generator, noise: float = 0.15) -> int:
    grid = standard_cfg()["intake"]["criteria_short_threshold_grid"]
    votes = [needed(c) != (rng.random() < noise) for c in cases]
    scores = [(sum(policy(c, t) == v for c, v in zip(cases, votes, strict=True)), t) for t in grid]
    return int(max(scores)[1])


def outcomes(cases: list[Case], threshold: float) -> dict[str, float]:
    cfg = standard_cfg()["intake"]
    late = early = wasted = 0
    days = 0.0
    for c in cases:
        chase = policy(c, threshold)
        need = needed(c)
        if chase:
            early += 1
            days += cfg["early_chase_days"]
            wasted += not need
        elif need:
            late += 1
            days += cfg["late_recontact_days"]
    n = max(len(cases), 1)
    return {
        "late_per_100": 100 * late / n,
        "chased_per_100": 100 * early / n,
        "unneeded_per_100": 100 * wasted / n,
        "days_per_case": days / n,
    }
