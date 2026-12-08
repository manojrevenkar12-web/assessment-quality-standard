"""Generate README.md and the console data from results/. Never edit README.md by hand."""

from __future__ import annotations

import json
from typing import Any

from aqs.config import RESULTS, ROOT, load, standard_cfg

LABELS = {
    "ship_all": "Ship every change",
    "judge_aggregate": "LLM judge score goes up",
    "reference_aggregate": "Average harm against references goes down",
    "standard": "**Clinician-defined standard**",
    "no_strata": "Standard without case-type checks",
    "no_stage_evals": "Standard without stage evals",
    "no_escalation": "Standard without consultant escalation",
    "single_reviewer": "Standard on one consultant's unrefined labels",
}
ORDER = list(LABELS)


def _f(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}"


def _pct(x: float, d: int = 0) -> str:
    return f"{100 * x:.{d}f}%"


def designs_table(s: dict[str, float]) -> str:
    rows = [
        "| Gate | Harmful changes shipped | Helpful changes shipped | Serious defects /100 reports | Harm per report | Clinician min per report | Families re-contacted /100 | Consultant review min |",
        "|---|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for n in ORDER:
        rows.append(
            f"| {LABELS[n]} | {s[n + '.harmful_shipped']:.0f} of {s[n + '.harmful_total']:.0f} | {_pct(s[n + '.beneficial_rate'])} | "
            f"{_f(s[n + '.serious_per_100'])} | {_f(s[n + '.harm_per_report'], 2)} | {_f(s[n + '.minutes'])} | {_f(s[n + '.recontact_per_100'])} | "
            f"{s[n + '.consultant_review_min']:.0f} |"
        )
    return "\n".join(rows)


def agreement_table(worlds: list[dict[str, Any]]) -> str:
    rounds = len(worlds[0]["panel"]["trajectory"])
    crit = ["AD3", "AD4", "RR3", "SC3", "SC1"]
    head = (
        "| Review round | Cases reviewed | Fleiss kappa, all criteria | "
        + " | ".join(f"{c}" for c in crit)
        + " | Fitted sufficiency rule |"
    )
    rows = [head, "|" + "---|" * (4 + len(crit))]
    for r in range(rounds):
        k = sum(w["panel"]["trajectory"][r]["kappa"] for w in worlds) / len(worlds)
        per = []
        for c in crit:
            vals = [w["panel"]["trajectory"][r].get(f"k_{c}") for w in worlds]
            vals = [v for v in vals if v is not None]
            per.append(_f(sum(vals) / len(vals), 2) if vals else "–")
        rule = worlds[0]["panel"]["rules"][r]
        hist = sum(w["panel"]["rules"][r]["onset_needs_history"] for w in worlds)
        rows.append(
            f"| {r + 1} | {rule['cases']} | {_f(k, 2)} | "
            + " | ".join(per)
            + f" | {rule['min_sources']} sources; onset from history in {hist} of {len(worlds)} worlds |"
        )
    return "\n".join(rows)


def ledger(world: dict[str, Any]) -> str:
    by = {d["design"]: d["log"] for d in world["designs"]}
    rows = [
        "| # | Proposed change | Stage | True effect (harm per report) | Verdict | LLM judge gate | Average vs references | Standard |",
        "|--:|---|---|--:|---|---|---|---|",
    ]
    for i, x in enumerate(by["standard"]):

        def mark(name: str, i: int = i) -> str:
            y = by[name][i]
            return ("shipped" if y["shipped"] else "held back") + ("" if name != "standard" else f": {y['why']}")

        rows.append(
            f"| {i + 1} | {x['change']} | {x['stage']} | {x['true_delta']:+.2f} | {x['verdict']} | {mark('judge_aggregate')} | {mark('reference_aggregate')} | {mark('standard')} |"
        )
    return "\n".join(rows)


def learning(worlds: list[dict[str, Any]]) -> str:
    rows = [
        "| Reviewed cases | Labels | Harm estimate vs truth | Harmful changes caught | Helpful changes shipped |",
        "|--:|---|--:|--:|--:|",
    ]
    keys = sorted({(r["labels"], r["cases"]) for w in worlds for r in w["learning_curve"]}, key=lambda k: (k[0] != "single", k[1]))
    for lab, n in keys:
        rs = [r for w in worlds for r in w["learning_curve"] if r["labels"] == lab and r["cases"] == n]
        ratio = sum(r["harm_estimate"] / r["harm_true"] for r in rs) / len(rs)
        caught = sum(r["harmful_caught"] for r in rs) / len(rs)
        shipped = sum(r["beneficial_shipped"] for r in rs) / len(rs)
        name = "one consultant, first-draft rubric" if lab == "single" else "three consultants, refined rubric"
        rows.append(f"| {n} | {name} | {ratio:.2f}× | {_pct(caught)} | {_pct(shipped)} |")
    return "\n".join(rows)


def attribution(worlds: list[dict[str, Any]], base: list[dict[str, Any]] | None) -> str:
    stages = ("extract", "map", "sufficiency", "draft")
    head = "| Stage | Starting pipeline, from references | Starting pipeline, truth | Final pipeline, from references | Final pipeline, truth |"
    rows = [head, "|---|--:|--:|--:|--:|"]
    for st in stages:
        fe = sum(w["attribution"]["share_est"][st] for w in worlds) / len(worlds)
        ft = sum(w["attribution"]["share_true"][st] for w in worlds) / len(worlds)
        be = _pct(sum(b["share_est"][st] for b in base) / len(base)) if base else "–"
        bt = _pct(sum(b["share_true"][st] for b in base) / len(base)) if base else "–"
        rows.append(f"| {st} | {be} | {bt} | {_pct(fe)} | {_pct(ft)} |")
    return "\n".join(rows)


def claims_table(claims: list[dict[str, Any]]) -> str:
    rows = ["| | Claim | Needed | Got |", "|---|---|--:|--:|"]
    for c in claims:
        need = (
            (f"≥ {c['min']}" if "min" in c else "")
            + (" and " if "min" in c and "max" in c else "")
            + (f"≤ {c['max']}" if "max" in c else "")
        )
        rows.append(f"| {'held' if c['held'] else '**missed**'} | {c['text']} | {need} | {c['value']:.3g} |")
    return "\n".join(rows)


def dev_vs_held(dev: dict[str, float], held: dict[str, float]) -> str:
    rows = [
        "| Gate | Harmful shipped, dev | Harmful shipped, held-out | Harm per report, dev | Harm per report, held-out |",
        "|---|--:|--:|--:|--:|",
    ]
    for n in ("judge_aggregate", "reference_aggregate", "standard"):
        rows.append(
            f"| {LABELS[n]} | {dev[n + '.harmful_shipped']:.0f} | {held[n + '.harmful_shipped']:.0f} | {dev[n + '.harm_per_report']:.2f} | {held[n + '.harm_per_report']:.2f} |"
        )
    return "\n".join(rows)


def render() -> None:
    dev = json.loads((RESULTS / "dev.json").read_text())
    hp = RESULTS / "heldout.json"
    held = json.loads(hp.read_text()) if hp.exists() else None
    src = held or dev
    s = src["summary"]
    std = standard_cfg()
    bp = RESULTS / "attribution_base.json"
    base_attr = json.loads(bp.read_text()) if bp.exists() else None
    c = std["clinician"]
    n_held = sum(x["held"] for x in held["claims"]) if held else 0
    report_hours = s["standard.minutes"] / 60
    session = c["session_hours"]
    per_week_manual = c["week_hours"] / (session + s["manual_minutes"] / 60)
    per_week_std = c["week_hours"] / (session + report_hours)
    sub = {
        "SEEDS": ", ".join(str(x) for x in src["seeds"]),
        "WHICH": "held-out" if held else "dev",
        "H_STD": f"{s['standard.harmful_shipped']:.0f}",
        "H_JUDGE": f"{s['judge_aggregate.harmful_shipped']:.0f}",
        "H_AVG": f"{s['reference_aggregate.harmful_shipped']:.0f}",
        "H_TOTAL": f"{s['standard.harmful_total']:.0f}",
        "GOOD_STD": _pct(s["standard.beneficial_rate"]),
        "SER_BASE": _f(s["base.serious_per_100"]),
        "SER_STD": _f(s["standard.serious_per_100"]),
        "MIN_STD": _f(s["standard.minutes"], 0),
        "MIN_MANUAL": _f(s["manual_minutes"], 0),
        "PER_WEEK_MANUAL": _f(per_week_manual),
        "PER_WEEK_STD": _f(per_week_std),
        "K_FIRST": _f(s["kappa_first"], 2),
        "K_LAST": _f(s["kappa_last"], 2),
        "ATTR": _pct(s["attribution_accuracy"]),
        "EST_SINGLE": _f(s["estimate_ratio_single"], 2),
        "EST_REFS": _f(s["estimate_ratio_refs"], 2),
        "INTAKE_EL": _f(s["intake_days_elicited"]),
        "INTAKE_ALL": _f(s["intake_days_book_all"]),
        "LATE_ALL": _f(s["intake_late_book_all"]),
        "LATE_EL": _f(s["intake_late_elicited"]),
        "MON_RAW": _f(s["monitoring_raw_pts"]),
        "MON_CAL": _f(s["monitoring_cal_pts"]),
        "CLAIMS_HELD": f"{n_held} of {len(held['claims'])}" if held else "not yet run",
        "DESIGNS": designs_table(s),
        "AGREEMENT": agreement_table(src["worlds"]),
        "LEDGER": ledger(src["worlds"][0]),
        "LEDGER_SEED": str(src["worlds"][0]["seed"]),
        "LEARNING": learning(src["worlds"]),
        "ATTRIBUTION": attribution(src["worlds"], base_attr),
        "ATTR_BASE": _pct(sum(b["accuracy"] for b in base_attr) / len(base_attr)) if base_attr else "–",
        "CLAIMS": claims_table(held["claims"]) if held else "_Held-out not run yet._",
        "DEV_VS_HELD": dev_vs_held(dev["summary"], s) if held else "",
        "DEV_HASH": dev["hash"],
        "RUBRIC": "\n".join(f"| {k} | {v['text']} |" for k, v in std["rubric"].items() if k.startswith("R")),
        "DEFECTS": "\n".join(
            f"| {k.replace('_', ' ')} | {v['text']} | {v['harm']} | {v['edit_min']} | {v['rubric']} |" for k, v in std["defects"].items()
        ),
    }
    text = (ROOT / "docs" / "README.template.md").read_text()
    for k, v in sub.items():
        text = text.replace("{{" + k + "}}", v)
    assert "{{" not in text, "unfilled placeholder in README template"
    (ROOT / "README.md").write_text(text)
    web = {
        "which": sub["WHICH"],
        "seeds": src["seeds"],
        "summary": s,
        "labels": LABELS,
        "order": ORDER,
        "worlds": [
            {
                "seed": w["seed"],
                "trajectory": w["panel"]["trajectory"],
                "rules": w["panel"]["rules"],
                "ledger": {
                    d["design"]: d["log"] for d in w["designs"] if d["design"] in ("judge_aggregate", "reference_aggregate", "standard")
                },
                "attribution": w["attribution"],
                "learning_curve": w["learning_curve"],
                "intake": w["intake"],
            }
            for w in src["worlds"]
        ],
        "claims": held["claims"] if held else [],
        "rubric": {k: v["text"] for k, v in std["rubric"].items() if k.startswith("R")},
        "clinician": {**c, "per_week_manual": per_week_manual, "per_week_std": per_week_std},
        "claims_config": load("claims")["claims"],
        "base_attribution": base_attr or [],
    }
    out = ROOT / "web" / "public" / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(web, indent=1))
