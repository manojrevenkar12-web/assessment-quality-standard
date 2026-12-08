"""Inter-rater agreement."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence


def fleiss_kappa(items: Sequence[Sequence[str]]) -> float:
    """Fleiss' kappa for items each rated by the same number of raters into categories."""
    items = [list(i) for i in items if len(i) > 1]
    if not items:
        return float("nan")
    n = len(items[0])
    cats = sorted({c for i in items for c in i})
    counts = [Counter(i) for i in items]
    p_i = [(sum(v * v for v in c.values()) - n) / (n * (n - 1)) for c in counts]
    p_bar = sum(p_i) / len(p_i)
    p_j = [sum(c[k] for c in counts) / (len(items) * n) for k in cats]
    p_e = sum(x * x for x in p_j)
    if p_e >= 1.0:
        return 1.0
    return (p_bar - p_e) / (1 - p_e)


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    if not a:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b, strict=True)) / len(a)
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (len(a) ** 2)
    return 1.0 if pe >= 1.0 else (po - pe) / (1 - pe)
