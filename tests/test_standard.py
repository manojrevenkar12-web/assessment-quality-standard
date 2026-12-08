import numpy as np

from aqs.standard.agreement import cohen_kappa, fleiss_kappa
from aqs.standard.elicit import consensus, rate


def test_fleiss_perfect_and_chance():
    assert fleiss_kappa([["a", "a", "a"], ["b", "b", "b"]]) == 1.0
    assert fleiss_kappa([["a", "b"], ["b", "a"]]) < 0


def test_cohen_matches_hand_calculation():
    a = ["met", "met", "not_met", "insufficient"]
    b = ["met", "not_met", "not_met", "insufficient"]
    # po = 0.75, pe = (2*1 + 1*2 + 1*1)/16 = 5/16
    assert abs(cohen_kappa(a, b) - (0.75 - 5 / 16) / (1 - 5 / 16)) < 1e-9


def test_consensus_majority():
    assert consensus(["met", "met", "insufficient"]) == "met"


def test_strict_consultant_errs_towards_insufficient():
    rng = np.random.default_rng(0)
    out = [rate("met", 0.5, 0.1, float(rng.random()), float(rng.random())) for _ in range(2000)]
    wrong = [o for o in out if o != "met"]
    assert wrong.count("insufficient") > wrong.count("not_met")
