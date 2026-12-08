"""One simulated world: the cases, the trained mappers and fixed random numbers for every stage.

Random numbers are drawn once per statement and per criterion and reused by every pipeline version, so two
versions are compared on the same luck (common random numbers): a recall change from 0.93 to 0.95 only changes
the statements whose draw falls between the two.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from aqs.config import world_cfg
from aqs.pipeline.mapper import Mapper
from aqs.world.cases import Case, CaseFactory, Statement


@dataclass(frozen=True)
class Draws:
    rec: dict[int, float]
    attr: dict[int, float]
    attr_pick: dict[int, float]
    omit: dict[str, float]
    over: dict[str, float]
    hall: dict[str, float]
    hall_pick: dict[str, float]
    judge: dict[str, float]


class World:
    def __init__(self, seed: int) -> None:
        self.seed = seed
        cfg = world_cfg()["sizes"]
        rng = np.random.default_rng([seed, 11])
        self.factory = CaseFactory(rng)
        self.train_cases = self.factory.batch(cfg["mapper_train_cases"], full_bank=False)
        self.review = self.factory.batch(cfg["review_round"] * 4)
        self.golden = self.factory.batch(cfg["golden"])
        self.truth = self.factory.batch(cfg["truth"])
        self.test = self.factory.batch(cfg["test"])
        self.live = self.factory.batch(cfg["live"])
        self.by_sid: dict[int, Statement] = {}
        for c in self.all_real():
            for s in c.statements:
                self.by_sid[s.sid] = s
        self._mappers: dict[tuple[int, bool, bool], Mapper] = {}
        self._proba: dict[tuple[int, bool, bool], dict[int, np.ndarray]] = {}
        self._draws: dict[int, Draws] = {}

    def all_real(self) -> list[Case]:
        return self.review + self.golden + self.truth + self.test + self.live

    def mapper(self, key: tuple[int, bool, bool]) -> Mapper:
        if key not in self._mappers:
            n, char, reviewed = key
            stmts = [s for c in self.train_cases[:n] for s in c.statements]
            if reviewed:  # statements the consultants labelled during structured review: real wording
                stmts += [s for c in self.review for s in c.statements]
            self._mappers[key] = Mapper(char, self.seed).fit(stmts)
        return self._mappers[key]

    def proba(self, key: tuple[int, bool, bool]) -> dict[int, np.ndarray]:
        if key not in self._proba:
            m = self.mapper(key)
            sids = list(self.by_sid)
            p = m.predict_proba([self.by_sid[i].text for i in sids])
            self._proba[key] = {sid: p[k] for k, sid in enumerate(sids)}
        return self._proba[key]

    def draws(self, case: Case) -> Draws:
        if case.cid not in self._draws:
            r = np.random.default_rng([self.seed, case.cid, 7])
            sids = [s.sid for s in case.statements]
            crit = case.relevant

            def per(keys: list) -> dict:  # type: ignore[type-arg]
                return {k: float(v) for k, v in zip(keys, r.random(len(keys)), strict=True)}

            self._draws[case.cid] = Draws(
                per(sids), per(sids), per(sids), per(crit), per(crit), per(crit), per(crit), per([f"R{i}" for i in range(1, 7)])
            )
        return self._draws[case.cid]
