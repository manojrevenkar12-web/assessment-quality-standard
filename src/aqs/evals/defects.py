"""Score a report against a reference: which defects it has, how harmful they are, and which stage caused them.

The same code scores against the simulation's truth (to measure what really happened) and against the
consultants' references on the golden set (what a team can actually measure). Only the labels differ.
"""

from __future__ import annotations

from dataclasses import dataclass

from aqs.config import standard_cfg
from aqs.pipeline.params import Params
from aqs.pipeline.run import Report
from aqs.world.cases import Case, Status, status_from

STAGES = ("extract", "map", "sufficiency", "draft")


@dataclass(frozen=True)
class Labels:
    """Reference statuses per criterion and statement labels (criterion, polarity, setting)."""

    status: dict[tuple[int, str], Status]
    stmt: dict[int, tuple[str | None, int, str]]


def truth_labels(cases: list[Case]) -> Labels:
    status = {(c.cid, k): v for c in cases for k, v in c.truth.items()}
    stmt = {s.sid: (s.criterion, s.polarity, s.setting) for c in cases for s in c.statements}
    return Labels(status, stmt)


@dataclass(frozen=True)
class Defect:
    criterion: str
    kind: str
    cause: str
    harm: float


def _harm(kind: str, criterion: str) -> float:
    cfg = standard_cfg()
    if kind == "misattribution" and criterion not in cfg["setting_sensitive"]:
        return float(cfg["misattribution_low_harm"])
    return float(cfg["defects"][kind]["harm"])


def defects(report: Report, case: Case, labels: Labels, p: Params) -> list[Defect]:
    """Defects of one report against ``labels``; ``cause`` is the first stage whose output departs from them."""
    out: list[Defect] = []
    all_items = [(labels.stmt[s.sid][0], labels.stmt[s.sid][1], s.source, labels.stmt[s.sid][2]) for s in case.statements]
    ext_items = [(labels.stmt[e.sid][0], labels.stmt[e.sid][1], e.source, e.setting_tag) for e in report.extracted.values()]
    for c in case.relevant:
        ref = labels.status[(case.cid, c)]
        claim = report.claims[c]
        st = claim.status
        kind: str | None = None
        if st == "omitted":
            kind = "omission" if ref != "insufficient" else None
        elif st != "insufficient" and ref == "insufficient":
            kind = "overclaim"
        elif st != "insufficient" and st != ref:
            kind = "wrong_conclusion"
        elif st == "insufficient" and ref != "insufficient":
            kind = "undercall"
        if kind is not None:
            if kind == "omission" or (kind == "overclaim" and claim.overclaimed):
                cause = "draft"
            else:
                s1 = status_from(all_items, c, p.min_sources, p.onset_needs_history, 2)
                s2 = status_from(ext_items, c, p.min_sources, p.onset_needs_history, 2)
                cause = "sufficiency" if s1 != ref else ("extract" if s2 != ref else "map")
            out.append(Defect(c, kind, cause, _harm(kind, c)))
        if st == "omitted":
            continue
        bad = [sid for sid in claim.cites if labels.stmt[sid][0] != c]
        if bad:
            cause = "draft" if claim.hallucinated in bad else "map"
            out.append(Defect(c, "unsupported_citation", cause, _harm("unsupported_citation", c)))
        if any(report.extracted[sid].setting_tag != labels.stmt[sid][2] for sid in claim.cites if sid in report.extracted):
            out.append(Defect(c, "misattribution", "extract", _harm("misattribution", c)))
    return out


def summarise(ds: list[Defect]) -> dict[str, float]:
    cfg = standard_cfg()["defects"]
    return {
        "harm": sum(d.harm for d in ds),
        "serious": float(sum(1 for d in ds if cfg[d.kind]["serious"])),
        "edit_min": float(sum(cfg[d.kind]["edit_min"] for d in ds)),
        "undercall": float(sum(1 for d in ds if d.kind == "undercall")),
    }


def clinician_minutes(report: Report, ds: list[Defect]) -> float:
    c = standard_cfg()["clinician"]
    recontact = c["recontact_admin_min"] if any(d.kind == "undercall" for d in ds) else 0.0
    return float(c["review_base_min"] + c["verbosity_min"] * report.verbosity + summarise(ds)["edit_min"] + recontact)
