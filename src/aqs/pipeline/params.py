"""Pipeline settings. A change to the pipeline is a new ``Params``; nothing else about the code changes."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, replace
from typing import Any


@dataclass(frozen=True)
class Params:
    recall: tuple[tuple[str, float], ...]
    misattr: float
    train_cases: int
    char_ngrams: bool
    use_reviewed: bool
    abstain: float
    min_sources: int
    onset_needs_history: bool
    p_omit: tuple[tuple[str, float], ...]
    p_hallucinate: float
    p_overclaim: float
    verbosity: float

    @staticmethod
    def from_config(cfg: dict[str, Any]) -> Params:
        return Params(
            recall=tuple(sorted(cfg["recall"].items())),
            misattr=cfg["misattr"],
            train_cases=cfg["mapper"]["train_cases"],
            char_ngrams=cfg["mapper"]["char_ngrams"],
            use_reviewed=cfg["mapper"].get("use_reviewed", False),
            abstain=cfg["mapper"]["abstain"],
            min_sources=cfg["suff"]["min_sources"],
            onset_needs_history=cfg["suff"]["onset_needs_history"],
            p_omit=tuple(sorted(cfg["draft"]["p_omit"].items())),
            p_hallucinate=cfg["draft"]["p_hallucinate"],
            p_overclaim=cfg["draft"]["p_overclaim"],
            verbosity=cfg["draft"]["verbosity"],
        )

    def recall_of(self, source: str) -> float:
        return dict(self.recall)[source]

    def omit_of(self, ctype: str) -> float:
        return dict(self.p_omit)[ctype]

    def with_(self, **kw: Any) -> Params:
        return replace(self, **kw)

    def key(self) -> str:
        return hashlib.sha1(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:10]

    def mapper_key(self) -> tuple[int, bool, bool]:
        return (self.train_cases, self.char_ngrams, self.use_reviewed)


def clip(p: float, lo: float = 0.0, hi: float = 0.99) -> float:
    return float(min(hi, max(lo, p)))
