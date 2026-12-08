import numpy as np

from aqs.world.cases import CaseFactory, relevant_criteria, status_from


def test_relevant_criteria_by_case_type():
    assert all(c.startswith(("SC", "RR")) for c in relevant_criteria("autism"))
    assert all(c.startswith("AD") for c in relevant_criteria("adhd"))
    assert len(relevant_criteria("dual")) == 12


def test_status_needs_two_sources():
    items = [("AD1", 1, "parent_history", "home")]
    assert status_from(items, "AD1", 2, False, 2) == "insufficient"
    items.append(("AD1", 1, "school_report", "school"))
    assert status_from(items, "AD1", 2, False, 2) == "met"


def test_onset_needs_history_and_ad4_needs_two_settings():
    onset = [("AD3", 1, "school_report", "school"), ("AD3", 1, "questionnaire", "home")]
    assert status_from(onset, "AD3", 2, False, 2) == "met"
    assert status_from(onset, "AD3", 2, True, 2) == "insufficient"
    one_setting = [("AD4", 1, "parent_history", "home"), ("AD4", 1, "questionnaire", "home")]
    assert status_from(one_setting, "AD4", 2, False, 2) == "insufficient"


def test_cases_are_reproducible_and_labelled():
    a = CaseFactory(np.random.default_rng(3)).batch(20)
    b = CaseFactory(np.random.default_rng(3)).batch(20)
    assert [s.text for c in a for s in c.statements] == [s.text for c in b for s in c.statements]
    for c in a:
        assert set(c.truth) == set(c.relevant)
        if c.school_missing:
            assert all(s.source != "school_report" for s in c.statements)


def test_unseen_phrases_never_in_training_bank():
    f = CaseFactory(np.random.default_rng(5))
    for cid, sides in f.unseen_bank.items():
        for side, items in sides.items():
            assert not set(items) & set(f.train_bank[cid][side])
