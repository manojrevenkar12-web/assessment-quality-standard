import json

from aqs.config import CONFIGS, RESULTS
from aqs.lab.study import check


def test_claims_reference_known_metrics():
    dev = json.loads((RESULTS / "dev.json").read_text())["summary"]
    claims = json.loads((CONFIGS / "claims.json").read_text())["claims"]
    for c in claims:
        assert c["metric"] in dev
        for k in ("ratio_to", "minus"):
            if k in c:
                assert c[k] in dev
        check(dev, c)


def test_check_ratio_and_bounds():
    s = {"a": 2.0, "b": 4.0}
    assert check(s, {"metric": "a", "ratio_to": "b", "max": 0.5}) == (True, 0.5)
    assert check(s, {"metric": "a", "minus": "b", "min": 0}) == (False, -2.0)
