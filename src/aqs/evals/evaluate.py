"""Run one pipeline version over a case set and score it: per-case harm against the given labels, stage metrics,
and what the judge would say."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from aqs.evals.defects import Defect, Labels, clinician_minutes, defects, summarise
from aqs.evals.judge import failed, judge, judge_score
from aqs.pipeline.params import Params
from aqs.pipeline.run import Report, run
from aqs.world.cases import Case, status_from
from aqs.world.world import World


@dataclass
class Eval:
    harm: np.ndarray
    serious: np.ndarray
    minutes: np.ndarray
    undercall: np.ndarray
    ctype: np.ndarray
    judge: np.ndarray
    stage: dict[str, float]
    judged: list[dict[str, bool]]
    ref_fails: list[dict[str, bool]]
    defects: list[list[Defect]]
    reports: list[Report]


def stage_metrics(cases: list[Case], reports: list[Report], labels: Labels, p: Params) -> dict[str, float]:
    rel = ext = attr_ok = mapped = map_ok = 0
    suff_ok = suff_n = draft_ok = draft_n = 0
    for case, rep in zip(cases, reports, strict=True):
        items = [(labels.stmt[s.sid][0], labels.stmt[s.sid][1], s.source, labels.stmt[s.sid][2]) for s in case.statements]
        for s in case.statements:
            lab = labels.stmt[s.sid]
            if lab[0] is not None:
                rel += 1
                if s.sid in rep.extracted:
                    ext += 1
                    attr_ok += rep.extracted[s.sid].setting_tag == lab[2]
            if s.sid in rep.extracted and rep.extracted[s.sid].label[0] is not None:
                mapped += 1  # precision: a wrong label does harm, an abstention only loses evidence
                map_ok += rep.extracted[s.sid].label == (lab[0], lab[1] if lab[0] else 0)
        for c in case.relevant:
            suff_n += 1
            suff_ok += status_from(items, c, p.min_sources, p.onset_needs_history, 2) == labels.status[(case.cid, c)]
            cl = rep.claims[c]
            draft_n += 1
            draft_ok += cl.status == rep.pre_draft[c] and cl.hallucinated is None
    return {
        "extract": (ext / max(rel, 1) + attr_ok / max(ext, 1)) / 2,
        "map": map_ok / max(mapped, 1),
        "sufficiency": suff_ok / max(suff_n, 1),
        "draft": draft_ok / max(draft_n, 1),
    }


def evaluate(world: World, cases: list[Case], p: Params, labels: Labels, truth: Labels) -> Eval:
    reports = [run(c, p, world) for c in cases]
    ds = [defects(r, c, labels, p) for r, c in zip(reports, cases, strict=True)]
    ds_truth = ds if labels is truth else [defects(r, c, truth, p) for r, c in zip(reports, cases, strict=True)]
    sums = [summarise(d) for d in ds]
    judged = [judge(r, dt, world.draws(c)) for r, dt, c in zip(reports, ds_truth, cases, strict=True)]
    return Eval(
        harm=np.array([s["harm"] for s in sums]),
        serious=np.array([s["serious"] for s in sums]),
        minutes=np.array([clinician_minutes(r, d) for r, d in zip(reports, ds, strict=True)]),
        undercall=np.array([s["undercall"] > 0 for s in sums], dtype=float),
        ctype=np.array([c.ctype for c in cases]),
        judge=np.array([judge_score(j) for j in judged]),
        stage=stage_metrics(cases, reports, labels, p),
        judged=judged,
        ref_fails=[failed(d) for d in ds],
        defects=ds,
        reports=reports,
    )
