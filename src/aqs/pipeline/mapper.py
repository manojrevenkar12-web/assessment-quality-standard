"""Evidence mapper: a trained text classifier from a statement to (criterion, polarity) or 'none'.

This is the one learned component: TF-IDF features and multinomial logistic regression, trained on statements
written with the training phrase bank, then applied to real cases that also use wording it has never seen.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from aqs.world.cases import Statement

NONE = "none"


def label_of(s: Statement) -> str:
    if s.criterion is None:
        return NONE
    return f"{s.criterion}:{'+' if s.polarity > 0 else '-'}"


def parse(label: str) -> tuple[str | None, int]:
    if label == NONE:
        return None, 0
    crit, sign = label.split(":")
    return crit, (1 if sign == "+" else -1)


class Mapper:
    def __init__(self, char_ngrams: bool, seed: int) -> None:
        self.char_ngrams = char_ngrams
        self.word = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True) if char_ngrams else None
        self.model = LogisticRegression(max_iter=600, C=4.0, random_state=seed)
        self.classes: list[str] = []

    def _x(self, texts: Sequence[str], fit: bool = False):  # type: ignore[no-untyped-def]
        w = self.word.fit_transform(texts) if fit else self.word.transform(texts)
        if self.char is None:
            return w
        c = self.char.fit_transform(texts) if fit else self.char.transform(texts)
        return hstack([w, c]).tocsr()

    def fit(self, statements: Sequence[Statement]) -> Mapper:
        texts = [s.text for s in statements]
        y = [label_of(s) for s in statements]
        self.model.fit(self._x(texts, fit=True), y)
        self.classes = list(self.model.classes_)
        return self

    def predict_proba(self, texts: Sequence[str]) -> np.ndarray:
        return np.asarray(self.model.predict_proba(self._x(texts)))

    def decide(self, proba: np.ndarray, abstain: float) -> list[tuple[str | None, int]]:
        """Top label, or 'none' when the top probability is below ``abstain``."""
        out: list[tuple[str | None, int]] = []
        for row in proba:
            j = int(np.argmax(row))
            out.append((None, 0) if row[j] < abstain else parse(self.classes[j]))
        return out
