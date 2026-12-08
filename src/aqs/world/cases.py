"""Synthetic assessment cases with a known truth.

A case is a child referred for an autism, ADHD or dual assessment. Its record holds evidence statements from up
to four sources (parent developmental history, school report, clinic observation, questionnaires). Each statement
has a true criterion, polarity, source and setting. The truth for each criterion follows the consultants' latent
standard in ``true_status``: concluded only when evidence comes from enough independent sources.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from aqs.config import criteria_ids, standard_cfg, world_cfg
from aqs.world import text

Status = Literal["met", "not_met", "insufficient"]
CTYPES = ("autism", "adhd", "dual")
SOURCES = ("parent_history", "school_report", "observation", "questionnaire")


@dataclass(frozen=True)
class Statement:
    sid: int
    criterion: str | None  # None for distractors
    polarity: int  # +1 supports the criterion, -1 counts against it, 0 distractor
    source: str
    setting: str
    text: str


@dataclass
class Case:
    cid: int
    ctype: str
    condition: bool
    relevant: list[str]
    statements: list[Statement]
    school_missing: bool
    truth: dict[str, Status] = field(default_factory=dict)


def relevant_criteria(ctype: str) -> list[str]:
    fam = {c["id"]: c["family"] for c in world_cfg()["criteria"]}
    if ctype == "dual":
        return criteria_ids()
    return [c for c in criteria_ids() if fam[c] == ctype]


def status_from(
    items: list[tuple[str | None, int, str, str]],
    criterion: str,
    min_sources: int,
    onset_needs_history: bool,
    settings_for_ad4: int,
) -> Status:
    """Status of one criterion from (criterion, polarity, source, setting) tuples."""
    on = [s for s in items if s[0] == criterion]
    sources = {s[2] for s in on}
    if len(sources) < min_sources:
        return "insufficient"
    if criterion == "AD3" and onset_needs_history and "parent_history" not in sources:
        return "insufficient"
    if criterion == "AD4" and len({s[3] for s in on}) < settings_for_ad4:
        return "insufficient"
    pos = sum(1 for s in on if s[1] > 0)
    neg = sum(1 for s in on if s[1] < 0)
    return "met" if pos > neg else "not_met"


def true_status(case: Case) -> dict[str, Status]:
    rule = standard_cfg()["true_sufficiency"]
    items = [(s.criterion, s.polarity, s.source, s.setting) for s in case.statements]
    return {c: status_from(items, c, rule["min_sources"], rule["onset_needs_history"], rule["settings_for_AD4"]) for c in case.relevant}


class CaseFactory:
    """Generates cases for one world. ``train_bank`` phrases only, or the full bank."""

    def __init__(self, rng: np.random.Generator) -> None:
        self.rng = rng
        self.cfg = world_cfg()
        self.train_bank, self.unseen_bank = text.split_phrases(rng, self.cfg["unseen_phrase_share"])
        self.next_cid = 0
        self.next_sid = 0

    def _phrase(self, criterion: str, side: str, full: bool) -> str:
        pool = list(self.train_bank[criterion][side])
        if full:
            pool += self.unseen_bank[criterion][side]
        return pool[int(self.rng.integers(len(pool)))]

    def _source(self, school_missing: bool) -> str:
        w = dict(self.cfg["source_weights"])
        if school_missing:
            w.pop("school_report")
        names = list(w)
        p = np.array([w[n] for n in names], dtype=float)
        return names[int(self.rng.choice(len(names), p=p / p.sum()))]

    def make(self, full_bank: bool, ctype: str | None = None) -> Case:
        r, cfg = self.rng, self.cfg
        if ctype is None:
            mix = cfg["case_mix"]
            ctype = CTYPES[int(r.choice(3, p=[mix[t] for t in CTYPES]))]
        condition = bool(r.random() < cfg["p_condition"])
        school_missing = bool(r.random() < cfg["p_school_missing"])
        rel = relevant_criteria(ctype)
        stmts: list[Statement] = []
        for c in rel:
            met = bool(r.random() < (cfg["p_met_if_condition"] if condition else cfg["p_met_if_not"]))
            n = int(min(r.poisson(cfg["statements_per_criterion"]["mean"]), cfg["statements_per_criterion"]["max"]))
            for _ in range(n):
                pol = 1 if met else -1
                if r.random() < cfg["p_contradicting"]:
                    pol = -pol
                source = self._source(school_missing)
                if pol > 0:
                    phrase, negated = self._phrase(c, "pos", full_bank), False
                elif r.random() < cfg["p_negated_template"]:
                    phrase, negated = self._phrase(c, "pos", full_bank), True
                else:
                    phrase, negated = self._phrase(c, "neg", full_bank), False
                sentence, setting = text.render(r, source, phrase, negated)
                stmts.append(Statement(self.next_sid, c, pol, source, setting, sentence))
                self.next_sid += 1
        lo, hi = cfg["distractors_per_case"]
        for _ in range(int(r.integers(lo, hi + 1))):
            source = self._source(school_missing)
            phrase = text.DISTRACTORS[int(r.integers(len(text.DISTRACTORS)))]
            sentence, setting = text.render(r, source, phrase, False)
            stmts.append(Statement(self.next_sid, None, 0, source, setting, sentence))
            self.next_sid += 1
        order = r.permutation(len(stmts))
        case = Case(self.next_cid, ctype, condition, rel, [stmts[i] for i in order], school_missing)
        self.next_cid += 1
        case.truth = true_status(case)
        return case

    def batch(self, n: int, full_bank: bool = True) -> list[Case]:
        return [self.make(full_bank) for _ in range(n)]
