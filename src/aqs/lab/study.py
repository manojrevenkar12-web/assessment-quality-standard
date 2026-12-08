"""Dev and held-out studies, pre-registered claims and the held-out lock."""

from __future__ import annotations

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from typing import Any

import numpy as np

from aqs.config import RESULTS, ROOT, lab_cfg, load, standard_cfg
from aqs.lab.simulate import Lab

LOCK = RESULTS / "heldout.lock"
LOG = ROOT / "docs" / "HELDOUT_LOG.md"


def _world(seed: int) -> dict[str, Any]:
    return Lab(seed).run()


def run_seeds(seeds: list[int]) -> list[dict[str, Any]]:
    with ProcessPoolExecutor(lab_cfg()["workers"]) as ex:
        return list(ex.map(_world, seeds))


def summarise(worlds: list[dict[str, Any]]) -> dict[str, float]:
    s: dict[str, float] = {}
    names = [d["design"] for d in worlds[0]["designs"]]
    for n in names:
        rows = [next(d for d in w["designs"] if d["design"] == n) for w in worlds]
        for k in ("harm_per_report", "serious_per_100", "minutes", "recontact_per_100", "consultant_review_min"):
            s[f"{n}.{k}"] = float(np.mean([r[k] for r in rows]))
        s[f"{n}.harmful_shipped"] = float(sum(r["harmful_shipped"] for r in rows))
        s[f"{n}.harmful_total"] = float(sum(r["harmful_total"] for r in rows))
        s[f"{n}.beneficial_rate"] = sum(r["beneficial_shipped"] for r in rows) / max(1, sum(r["beneficial_total"] for r in rows))
    true_rule = standard_cfg()["true_sufficiency"]
    s["kappa_first"] = float(np.mean([w["panel"]["trajectory"][0]["kappa"] for w in worlds]))
    s["kappa_last"] = float(np.mean([w["panel"]["trajectory"][-1]["kappa"] for w in worlds]))
    s["rule_match_share"] = float(
        np.mean(
            [
                w["panel"]["rules"][-1]["min_sources"] == true_rule["min_sources"]
                and w["panel"]["rules"][-1]["onset_needs_history"] == true_rule["onset_needs_history"]
                for w in worlds
            ]
        )
    )
    s["rule_match_first_share"] = float(
        np.mean([w["panel"]["rules"][0]["onset_needs_history"] == true_rule["onset_needs_history"] for w in worlds])
    )
    s["attribution_accuracy"] = float(np.mean([w["attribution"]["accuracy"] for w in worlds]))
    s["manual_minutes"] = float(worlds[0]["manual_minutes"])
    s["base.harm_per_report"] = float(np.mean([w["base"]["harm_per_report"] for w in worlds]))
    s["base.serious_per_100"] = float(np.mean([w["base"]["serious_per_100"] for w in worlds]))
    s["base.minutes"] = float(np.mean([w["base"]["minutes"] for w in worlds]))
    big = max(lab_cfg()["learning_curve_sizes"])
    for labels in ("single", "refs"):
        rows = [r for w in worlds for r in w["learning_curve"] if r["labels"] == labels and r["cases"] == big]
        s[f"estimate_ratio_{labels}"] = float(np.mean([r["harm_estimate"] / r["harm_true"] for r in rows]))
        small = [
            r for w in worlds for r in w["learning_curve"] if r["labels"] == labels and r["cases"] == min(lab_cfg()["learning_curve_sizes"])
        ]
        s[f"small_harmful_caught_{labels}"] = float(np.mean([r["harmful_caught"] for r in small]))
    s["intake_days_elicited"] = float(np.mean([w["intake"]["elicited"]["days_per_case"] for w in worlds]))
    s["intake_days_book_all"] = float(np.mean([w["intake"]["book_all"]["days_per_case"] for w in worlds]))
    s["intake_late_elicited"] = float(np.mean([w["intake"]["elicited"]["late_per_100"] for w in worlds]))
    s["intake_late_book_all"] = float(np.mean([w["intake"]["book_all"]["late_per_100"] for w in worlds]))
    s["monitoring_raw_pts"] = float(np.mean([w["monitoring"]["error_raw_pts"] for w in worlds]))
    s["monitoring_cal_pts"] = float(np.mean([w["monitoring"]["error_calibrated_pts"] for w in worlds]))
    return s


def _hash(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _tidy(x: Any) -> Any:
    if isinstance(x, dict):
        return {k: _tidy(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_tidy(v) for v in x]
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        return _tidy(x.item())
    return x


def check(summary: dict[str, float], claim: dict[str, Any]) -> tuple[bool, float]:
    a = summary[claim["metric"]]
    if "ratio_to" in claim:
        b = summary[claim["ratio_to"]]
        value = a / b if b else float("inf")
    elif "minus" in claim:
        value = a - summary[claim["minus"]]
    else:
        value = a
    ok = True
    if "max" in claim:
        ok &= value <= claim["max"]
    if "min" in claim:
        ok &= value >= claim["min"]
    return bool(ok), float(value)


def run_dev() -> dict[str, Any]:
    seeds = lab_cfg()["dev_seeds"]
    worlds = run_seeds(seeds)
    summary = summarise(worlds)
    out = _tidy({"seeds": seeds, "summary": summary, "worlds": worlds})
    out["hash"] = _hash(out["summary"])
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "dev.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    return out


def run_heldout(force: str | None = None) -> dict[str, Any]:
    if LOCK.exists() and not force:
        raise SystemExit(f"held-out already ran ({LOCK.read_text().strip()}); pass --force REASON to rerun, and it is logged")
    claims = load("claims")
    seeds = lab_cfg()["heldout_seeds"]
    worlds = run_seeds(seeds)
    summary = summarise(worlds)
    checked = []
    for c in claims["claims"]:
        held, value = check(summary, c)
        checked.append({**c, "held": held, "value": value})
    out = _tidy({"seeds": seeds, "summary": summary, "claims": checked, "worlds": worlds, "claims_hash": _hash(claims)})
    (RESULTS / "heldout.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    LOCK.write_text(f"{date.today().isoformat()} claims {out['claims_hash']}\n")
    n_held = sum(1 for c in checked if c["held"])
    note = f"\n- {date.today().isoformat()}: held-out run, claims {out['claims_hash']}, {n_held}/{len(checked)} held" + (
        f" (forced: {force})" if force else ""
    )
    LOG.write_text((LOG.read_text() if LOG.exists() else "# Held-out log\n") + note)
    return out


def reproduce(seed: int) -> list[str]:
    """Rerun one dev world and list the design metrics that differ from results/dev.json."""
    dev = json.loads((RESULTS / "dev.json").read_text())
    ref = next(w for w in dev["worlds"] if w["seed"] == seed)
    got = _tidy(_world(seed))
    bad = []
    for a, b in zip(ref["designs"], got["designs"], strict=True):
        for k in ("harm_per_report", "serious_per_100", "harmful_shipped", "beneficial_shipped"):
            if abs(float(a[k]) - float(b[k])) > 1e-6:
                bad.append(f"{a['design']}.{k}: {a[k]} vs {b[k]}")
    return bad


def _attr_base(seed: int) -> dict[str, Any]:
    lab = Lab(seed)
    return {"seed": seed, **lab.attribution(lab.base)}


def attribution_base(seeds: list[int]) -> list[dict[str, Any]]:
    """Exploratory, added after the held-out run: stage attribution on the starting pipeline. Not a claim."""
    with ProcessPoolExecutor(lab_cfg()["workers"]) as ex:
        out = _tidy(list(ex.map(_attr_base, seeds)))
    (RESULTS / "attribution_base.json").write_text(json.dumps(out, indent=1) + "\n")
    return out
