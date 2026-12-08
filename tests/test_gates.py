import numpy as np

from aqs.evals.evaluate import Eval
from aqs.lab.changes import Change, stream
from aqs.lab.gates import DESIGNS, decide


def ev(harm, serious=None, judge=0.5, ctype=None, stage=0.9):
    n = len(harm)
    return Eval(
        harm=np.array(harm, dtype=float),
        serious=np.array(serious if serious is not None else [0] * n, dtype=float),
        minutes=np.zeros(n),
        undercall=np.zeros(n),
        ctype=np.array(ctype or ["autism"] * n),
        judge=np.full(n, judge),
        stage={"extract": stage, "map": stage, "sufficiency": stage, "draft": stage},
        judged=[],
        ref_fails=[],
        defects=[],
        reports=[],
    )


CH = Change(0, "x", "draft", lambda p: p)
STD = next(d for d in DESIGNS if d.name == "standard")
JUDGE = next(d for d in DESIGNS if d.name == "judge_aggregate")


def test_judge_gate_follows_the_judge_only():
    rng = np.random.default_rng(0)
    assert decide(JUDGE, ev([1] * 10, judge=0.5), ev([5] * 10, judge=0.6), CH, rng)[0]


def test_standard_rejects_harm_increase():
    rng = np.random.default_rng(0)
    assert not decide(STD, ev([1] * 40), ev([2] * 40), CH, rng)[0]


def test_standard_rejects_a_case_type_getting_worse():
    rng = np.random.default_rng(0)
    ct = ["autism"] * 30 + ["dual"] * 30
    cur = ev([2] * 60, ctype=ct)
    cand = ev([3] * 30 + [0] * 30, ctype=ct)
    ok, why = decide(STD, cur, cand, CH, rng)
    assert not ok and "autism" in why


def test_escalation_can_clear_a_case_type_flag():
    rng = np.random.default_rng(0)
    ct = ["autism"] * 30 + ["dual"] * 30
    ok, _ = decide(STD, ev([2] * 60, ctype=ct), ev([3] * 30 + [0] * 30, ctype=ct), CH, rng, escalate=lambda m: -0.1)
    assert ok


def test_standard_rejects_stage_regression():
    rng = np.random.default_rng(0)
    ok, why = decide(STD, ev([2] * 40, stage=0.9), ev([1] * 40, stage=0.8), CH, rng)
    assert not ok and "stage" in why


def test_stream_is_reproducible():
    assert [c.name for c in stream(1, 20)] == [c.name for c in stream(1, 20)]
