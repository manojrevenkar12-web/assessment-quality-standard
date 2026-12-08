"""The stream of proposed pipeline changes every design has to decide on.

Each template is a kind of change an AI squad proposes in practice. Most help one thing and cost another: a
broader extraction prompt finds more evidence and mislabels more settings; a fluent drafting prompt reads better
and drops criteria. Magnitudes are drawn per world, and every design sees the same stream in the same order.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from aqs.pipeline.params import Params, clip


@dataclass(frozen=True)
class Change:
    idx: int
    name: str
    stage: str
    apply: Callable[[Params], Params]


def _scale_recall(p: Params, f: Callable[[str, float], float]) -> Params:
    return p.with_(recall=tuple((k, clip(f(k, v))) for k, v in p.recall))


def _scale_omit(p: Params, f: Callable[[str, float], float]) -> Params:
    return p.with_(p_omit=tuple((k, clip(f(k, v))) for k, v in p.p_omit))


def templates(r: np.random.Generator) -> list[tuple[str, str, Callable[[Params], Params]]]:
    a, b, c, d = (float(x) for x in r.uniform(0, 1, 4))
    return [
        (
            "Broader extraction prompt",
            "extract",
            lambda p: _scale_recall(p, lambda k, v: v + 0.02 + 0.03 * a).with_(misattr=clip(p.misattr + 0.02 + 0.02 * b)),
        ),
        ("Setting tagger fix", "extract", lambda p: p.with_(misattr=clip(p.misattr * (0.3 + 0.3 * c)))),
        (
            "Summarise long histories first",
            "extract",
            lambda p: _scale_recall(p, lambda k, v: v - (0.04 + 0.05 * d) if k == "parent_history" else v),
        ),
        ("Retrain mapper on more synthetic cases", "map", lambda p: p.with_(train_cases=min(900, int(p.train_cases * 1.8)))),
        ("Retrain mapper on consultant-reviewed cases", "map", lambda p: p.with_(use_reviewed=True)),
        ("Mapper with character n-grams", "map", lambda p: p.with_(char_ngrams=True)),
        ("Mapper abstains when unsure", "map", lambda p: p.with_(abstain=0.35 + 0.25 * a)),
        ("Onset must come from developmental history", "sufficiency", lambda p: p.with_(onset_needs_history=True)),
        ("One source is enough (faster reports)", "sufficiency", lambda p: p.with_(min_sources=1)),
        (
            "Drafting model upgrade",
            "draft",
            lambda p: p.with_(p_hallucinate=p.p_hallucinate * 0.5, p_overclaim=p.p_overclaim * 0.6, verbosity=p.verbosity + 0.5),
        ),
        ("Fluent drafting prompt", "draft", lambda p: _scale_omit(p, lambda k, v: v * (1.5 + 0.4 * b)).with_(verbosity=p.verbosity + 1.5)),
        (
            "Dual-case section prompt",
            "draft",
            lambda p: _scale_omit(p, lambda k, v: v * 0.4 if k == "dual" else (v * (1.4 + 0.4 * c) if k == "autism" else v)),
        ),
        ("Shorter reports", "draft", lambda p: _scale_omit(p, lambda k, v: v * 1.3).with_(verbosity=max(0.0, p.verbosity - 0.5))),
        ("Cite-only-retrieved-evidence constraint", "draft", lambda p: p.with_(p_hallucinate=p.p_hallucinate * 0.3)),
        ("Overclaim guard in the drafting prompt", "draft", lambda p: p.with_(p_overclaim=p.p_overclaim * 0.3)),
    ]


def stream(seed: int, n: int) -> list[Change]:
    r = np.random.default_rng([seed, 31])
    t = templates(r)
    order = list(r.permutation(len(t)))
    while len(order) < n:
        order += list(r.permutation(len(t)))
    return [Change(i, t[k][0], t[k][1], t[k][2]) for i, k in enumerate(order[:n])]
