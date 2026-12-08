"""Make the consultants' judgement explicit.

Four simulated consultants read the same cases and record, per criterion, whether the evidence on file shows it
met, not met, or is insufficient to say. Each has a slightly different threshold (``bias``) and every criterion
starts with wording vague enough to cause disagreement (``status_noise_v0``). After each review round the criteria
the consultants disagree on are adjudicated and rewritten, which in the simulation lowers their noise. The output:
the agreement trajectory, the evidence-sufficiency rule that best matches the consensus, and the references that
the golden set is scored against.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

import numpy as np

from aqs.config import standard_cfg, world_cfg
from aqs.evals.defects import Labels
from aqs.standard.agreement import fleiss_kappa
from aqs.world.cases import Case, Status, status_from

STATUSES: tuple[Status, ...] = ("met", "not_met", "insufficient")


@dataclass
class Panel:
    noise: dict[str, float]
    bias: list[float]
    trajectory: list[dict[str, float]] = field(default_factory=list)
    rule_by_round: list[dict] = field(default_factory=list)  # type: ignore[type-arg]


def initial_noise() -> dict[str, float]:
    cfg = standard_cfg()["status_noise_v0"]
    return {c["id"]: float(cfg.get(c["id"], cfg["default"])) for c in world_cfg()["criteria"]}


def rate(truth: Status, noise: float, bias: float, u: float, pick: float) -> Status:
    """One consultant's status. A strict consultant (bias > 0) errs towards 'insufficient'."""
    if u >= min(0.9, max(0.0, noise + abs(bias))):
        return truth
    others = [s for s in STATUSES if s != truth]
    if bias > 0 and "insufficient" in others and pick < 0.6:
        return "insufficient"
    return others[int(pick * len(others))]


def panel_ratings(
    cases: list[Case], noise: dict[str, float], bias: list[float], rng: np.random.Generator
) -> dict[tuple[int, str], list[Status]]:
    out: dict[tuple[int, str], list[Status]] = {}
    for case in cases:
        for c in case.relevant:
            out[(case.cid, c)] = [rate(case.truth[c], noise[c], b, float(rng.random()), float(rng.random())) for b in bias]
    return out


def consensus(votes: list[Status]) -> Status:
    counts = {s: votes.count(s) for s in STATUSES}
    best = max(counts.values())
    winners = [s for s in STATUSES if counts[s] == best]
    return votes[0] if len(winners) > 1 and votes[0] in winners else winners[0]


def fit_rule(cases: list[Case], refs: dict[tuple[int, str], Status]) -> dict:  # type: ignore[type-arg]
    """The sufficiency rule (sources needed, onset needs history) that best matches the consensus."""
    best: dict = {}  # type: ignore[type-arg]
    for k, hist in product((1, 2, 3), (False, True)):
        hits = total = 0
        for case in cases:
            items = [(s.criterion, s.polarity, s.source, s.setting) for s in case.statements]
            for c in case.relevant:
                total += 1
                hits += status_from(items, c, k, hist, 2) == refs[(case.cid, c)]
        acc = hits / max(total, 1)
        if not best or acc > best["agreement"]:
            best = {"min_sources": k, "onset_needs_history": hist, "agreement": acc}
    return best


def structured_review(review: list[Case], rng: np.random.Generator) -> Panel:
    cfg = standard_cfg()
    rcfg = cfg["refinement"]
    bias = [float(x) for x in rng.normal(0, cfg["consultant_bias_sd"], cfg["consultants"])]
    panel = Panel(initial_noise(), bias)
    size = len(review) // rcfg["rounds"]
    seen: list[Case] = []
    for r in range(rcfg["rounds"]):
        batch = review[r * size : (r + 1) * size]
        seen += batch
        votes = panel_ratings(batch, panel.noise, bias, rng)
        per: dict[str, float] = {}
        for c in panel.noise:
            items = [v for (cid, cc), v in votes.items() if cc == c]
            if items:
                per[c] = fleiss_kappa(items)
        overall = fleiss_kappa(list(votes.values()))
        panel.trajectory.append({"round": r + 1, "kappa": overall, **{f"k_{c}": v for c, v in per.items()}})
        all_votes = panel_ratings(seen, panel.noise, bias, rng)
        refs = {k: consensus(v) for k, v in all_votes.items()}
        panel.rule_by_round.append({"round": r + 1, "cases": len(seen), **fit_rule(seen, refs)})
        for c, k in per.items():
            if k < rcfg["kappa_target"]:
                panel.noise[c] = max(rcfg["noise_floor"], panel.noise[c] * rcfg["noise_factor"])
    return panel


def references(cases: list[Case], noise: dict[str, float], bias: list[float], raters: int, rng: np.random.Generator) -> Labels:
    """References for scoring: consensus statuses and annotated statement labels."""
    annot = standard_cfg()["annotation_noise"] * (1.0 if raters > 1 else 2.0)
    votes = panel_ratings(cases, noise, bias[:raters], rng)
    status = {k: consensus(v) for k, v in votes.items()}
    stmt: dict[int, tuple[str | None, int, str]] = {}
    settings = ("home", "school", "clinic")
    for case in cases:
        for s in case.statements:
            lab: tuple[str | None, int, str] = (s.criterion, s.polarity, s.setting)
            u = rng.random()
            if u < annot:  # a clinician annotating evidence files it under a neighbouring criterion
                other = [c for c in case.relevant if c != s.criterion]
                lab = (other[int(rng.integers(len(other)))] if other and s.criterion else s.criterion, s.polarity, s.setting)
            elif u < 2 * annot:
                lab = (s.criterion, s.polarity, settings[(settings.index(s.setting) + 1) % 3])
            stmt[s.sid] = lab
    return Labels(status, stmt)
