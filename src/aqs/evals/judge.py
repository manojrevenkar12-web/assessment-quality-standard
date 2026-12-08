"""A simulated LLM judge that scores reports against the rubric, and its calibration against the references.

The judge never sees the truth. It flags a rubric failure with a per-criterion sensitivity and specificity from
configs/standard.json, and longer reports make it miss more. Calibration estimates those rates on the golden set
(judge flags against the references) and corrects live estimates with the Rogan-Gladen formula.
"""

from __future__ import annotations

from aqs.config import standard_cfg
from aqs.evals.defects import Defect
from aqs.pipeline.run import Report
from aqs.world.world import Draws

RUBRIC = ("R1", "R2", "R3", "R4", "R5", "R6")


def failed(ds: list[Defect]) -> dict[str, bool]:
    cfg = standard_cfg()["defects"]
    hit = {cfg[d.kind]["rubric"] for d in ds}
    return {r: r in hit for r in RUBRIC}


def judge(report: Report, ds_truth: list[Defect], draws: Draws) -> dict[str, bool]:
    j = standard_cfg()["judge"]
    fails = failed(ds_truth)
    out: dict[str, bool] = {}
    for r in RUBRIC:
        u = draws.judge[r]
        if fails[r]:
            out[r] = u < max(0.0, j["sens"][r] - j["verbosity_sens_drop"] * report.verbosity)
        else:
            out[r] = u < 1 - j["spec"][r]
    return out


def judge_score(flags: dict[str, bool]) -> float:
    """Share of rubric criteria passed, the single number a judge-only gate compares."""
    return 1.0 - sum(flags.values()) / len(flags)


def calibrate(judged: list[dict[str, bool]], ref_fails: list[dict[str, bool]]) -> dict[str, tuple[float, float]]:
    out: dict[str, tuple[float, float]] = {}
    for r in RUBRIC:
        pos = [j[r] for j, f in zip(judged, ref_fails, strict=True) if f[r]]
        neg = [not j[r] for j, f in zip(judged, ref_fails, strict=True) if not f[r]]
        sens = (sum(pos) + 1) / (len(pos) + 2)
        spec = (sum(neg) + 1) / (len(neg) + 2)
        out[r] = (sens, spec)
    return out


def corrected_rate(observed: float, sens: float, spec: float) -> float:
    denom = sens + spec - 1
    if denom <= 0.05:
        return observed
    return float(min(1.0, max(0.0, (observed + spec - 1) / denom)))
