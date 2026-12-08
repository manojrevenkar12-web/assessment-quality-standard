from functools import cache

from aqs.config import lab_cfg
from aqs.evals.defects import defects, summarise, truth_labels
from aqs.pipeline.params import Params
from aqs.pipeline.run import run
from aqs.world.world import World


@cache
def world() -> World:
    return World(7)


def base() -> Params:
    return Params.from_config(lab_cfg()["base_pipeline"])


def perfect() -> Params:
    p = base()
    return p.with_(
        recall=tuple((k, 1.0) for k, _ in p.recall),
        misattr=0.0,
        p_omit=tuple((k, 0.0) for k, _ in p.p_omit),
        p_hallucinate=0.0,
        p_overclaim=0.0,
        onset_needs_history=True,
    )


def test_same_params_same_report():
    w = world()
    c = w.truth[0]
    a, b = run(c, base(), w), run(c, base(), w)
    assert {k: v.status for k, v in a.claims.items()} == {k: v.status for k, v in b.claims.items()}


def test_defects_only_from_mapper_when_other_stages_are_perfect():
    w = world()
    labels = truth_labels(w.truth[:60])
    causes = {d.cause for c in w.truth[:60] for d in defects(run(c, perfect(), w), c, labels, perfect())}
    assert causes <= {"map"}


def test_omission_is_attributed_to_the_drafter():
    w = world()
    p = perfect().with_(p_omit=(("adhd", 1.0), ("autism", 1.0), ("dual", 1.0)))
    labels = truth_labels(w.truth[:30])
    ds = [d for c in w.truth[:30] for d in defects(run(c, p, w), c, labels, p)]
    om = [d for d in ds if d.kind == "omission"]
    assert om and all(d.cause == "draft" for d in om)


def test_hallucination_raises_unsupported_citations():
    w = world()
    labels = truth_labels(w.truth[:80])
    cases = w.truth[:80]

    def unsupported(p: Params) -> int:
        return sum(1 for c in cases for d in defects(run(c, p, w), c, labels, p) if d.kind == "unsupported_citation" and d.cause == "draft")

    assert unsupported(perfect().with_(p_hallucinate=0.6)) > unsupported(perfect()) == 0


def test_higher_recall_never_loses_extracted_evidence():
    w = world()
    lo, hi = base(), base().with_(recall=tuple((k, 0.99) for k, _ in base().recall))
    for c in w.truth[:40]:
        assert set(run(c, lo, w).extracted) <= set(run(c, hi, w).extracted)


def test_summary_counts_harm():
    w = world()
    c = w.truth[1]
    ds = defects(run(c, base(), w), c, truth_labels([c]), base())
    assert summarise(ds)["harm"] == sum(d.harm for d in ds)
