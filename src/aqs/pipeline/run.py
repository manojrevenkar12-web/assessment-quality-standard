"""The report pipeline: extract -> map -> sufficiency -> draft.

Every intermediate output is kept on the ``Report`` (its lineage), so a defect in the final report can be traced
back to the stage that introduced it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from aqs.pipeline.params import Params
from aqs.world.cases import SOURCES, Case, Status, status_from
from aqs.world.world import World

SETTINGS = ("home", "school", "clinic")


@dataclass
class Extracted:
    sid: int
    source: str
    setting_tag: str
    label: tuple[str | None, int]


@dataclass
class Claim:
    status: Status | str  # "omitted" when the drafter left the criterion out
    cites: list[int] = field(default_factory=list)
    overclaimed: bool = False
    hallucinated: int | None = None  # sid of a citation the drafter added without support


@dataclass
class Report:
    cid: int
    ctype: str
    extracted: dict[int, Extracted]
    pre_draft: dict[str, Status]
    claims: dict[str, Claim]
    verbosity: float


def run(case: Case, p: Params, world: World) -> Report:
    d = world.draws(case)
    proba = world.proba(p.mapper_key())
    mapper = world.mapper(p.mapper_key())
    extracted: dict[int, Extracted] = {}
    kept = [s for s in case.statements if d.rec[s.sid] < p.recall_of(s.source)]
    labels = mapper.decide(np.stack([proba[s.sid] for s in kept]), p.abstain) if kept else []
    for s, lab in zip(kept, labels, strict=True):
        tag = s.setting
        if d.attr[s.sid] < p.misattr * (3.0 if s.source == "questionnaire" else 1.0):
            others = [x for x in SETTINGS if x != s.setting]
            tag = others[int(d.attr_pick[s.sid] * len(others))]
        extracted[s.sid] = Extracted(s.sid, s.source, tag, lab)
    items = [(e.label[0], e.label[1], e.source, e.setting_tag) for e in extracted.values()]
    pre: dict[str, Status] = {c: status_from(items, c, p.min_sources, p.onset_needs_history, 2) for c in case.relevant}
    claims: dict[str, Claim] = {}
    for c in case.relevant:
        on = [e for e in extracted.values() if e.label[0] == c]
        st: Status | str = pre[c]
        over = False
        if d.omit[c] < p.omit_of(case.ctype):
            claims[c] = Claim("omitted")
            continue
        if st == "insufficient" and on and d.over[c] < p.p_overclaim:
            pos = sum(1 for e in on if e.label[1] > 0)
            st, over = ("met" if pos * 2 >= len(on) else "not_met"), True
        claim = Claim(st, [e.sid for e in on] if st != "insufficient" else [], over)
        if d.hall[c] < p.p_hallucinate:
            pool = [e.sid for e in extracted.values() if e.label[0] != c]
            if pool:
                claim.hallucinated = pool[int(d.hall_pick[c] * len(pool))]
                claim.cites.append(claim.hallucinated)
        claims[c] = claim
    return Report(case.cid, case.ctype, extracted, pre, claims, p.verbosity)


__all__ = ["SOURCES", "Claim", "Extracted", "Report", "run"]
