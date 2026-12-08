"""One world, every design: same cases, same consultants, same stream of changes, same luck."""

from __future__ import annotations

from typing import Any

import numpy as np

from aqs.config import lab_cfg, standard_cfg
from aqs.evals.defects import Labels, truth_labels
from aqs.evals.evaluate import Eval, evaluate
from aqs.evals.judge import RUBRIC, calibrate, corrected_rate
from aqs.lab.changes import stream
from aqs.lab.gates import DESIGNS, Design, decide
from aqs.pipeline.params import Params
from aqs.standard import intake
from aqs.standard.elicit import initial_noise, references, structured_review
from aqs.world.cases import Case
from aqs.world.world import World


def verdict_of(delta: float, worst: float) -> str:
    """Truth verdict. A change that makes any case type worse beyond a margin is harmful, even if the average improves."""
    v = lab_cfg()["verdict"]
    if delta > v["pooled"] or worst > v["case_type"]:
        return "harmful"
    if delta < -v["pooled"]:
        return "beneficial"
    return "neutral"


class Lab:
    def __init__(self, seed: int) -> None:
        self.seed = seed
        self.world = World(seed)
        self.rng = np.random.default_rng([seed, 5])
        w = self.world
        self.panel = structured_review(w.review, self.rng)
        self.refs = references(w.golden, self.panel.noise, self.panel.bias, 3, self.rng)
        self.refs_single = references(w.golden, initial_noise(), self.panel.bias, 1, self.rng)
        self.truth = {name: truth_labels(getattr(w, name)) for name in ("golden", "truth", "test", "live")}
        self.base = Params.from_config(lab_cfg()["base_pipeline"])
        self.changes = stream(seed, lab_cfg()["changes_per_world"])
        self._cache: dict[tuple[str, str, str], Eval] = {}

    def ev(self, p: Params, which: str, labels: str = "truth", cases: list[Case] | None = None) -> Eval:
        key = (p.key(), which, labels)
        if key not in self._cache:
            cs = cases if cases is not None else getattr(self.world, which)
            lab: Labels = {"truth": self.truth.get(which), "refs": self.refs, "single": self.refs_single}[labels]  # type: ignore[assignment]
            truth = self.truth["golden" if which.startswith("golden") else which]
            self._cache[key] = evaluate(self.world, cs, p, lab, truth)
        return self._cache[key]

    def run_design(self, d: Design) -> dict[str, Any]:
        cur = self.base
        log = []
        rng = np.random.default_rng([self.seed, 17, DESIGNS.index(d)])
        regression = np.zeros(len(self.world.golden), dtype=bool)
        reviewed = 0
        for ch in self.changes:
            cand = ch.apply(cur)
            lab = "single" if d.single_reviewer else "refs"
            ce, ne = self.ev(cur, "golden", lab), self.ev(cand, "golden", lab)

            def escalate(mask: np.ndarray, cur: Params = cur, cand: Params = cand) -> float:
                nonlocal reviewed
                reviewed += int(mask.sum())
                return self.review_cases(cur, cand, mask, rng)

            ship, why = decide(d, ce, ne, ch, rng, regression, escalate)
            if ship:
                regression |= (ce.serious > 0) & (ne.serious == 0)
            delta, worst = self.true_effect(cur, cand)
            verdict = verdict_of(delta, worst)
            log.append({"change": ch.name, "stage": ch.stage, "shipped": ship, "why": why, "true_delta": delta, "verdict": verdict})
            if ship:
                cur = cand
        t = self.ev(cur, "test")
        return {
            "design": d.name,
            "harm_per_report": float(t.harm.mean()),
            "serious_per_100": float(100 * t.serious.mean()),
            "minutes": float(t.minutes.mean()),
            "recontact_per_100": float(100 * t.undercall.mean()),
            "consultant_review_min": reviewed * standard_cfg()["clinician"]["consultant_review_min"],
            "harmful_shipped": sum(1 for x in log if x["shipped"] and x["verdict"] == "harmful"),
            "beneficial_shipped": sum(1 for x in log if x["shipped"] and x["verdict"] == "beneficial"),
            "beneficial_total": sum(1 for x in log if x["verdict"] == "beneficial"),
            "harmful_total": sum(1 for x in log if x["verdict"] == "harmful"),
            "log": log,
            "final": cur,
        }

    def review_cases(self, cur: Params, cand: Params, mask: np.ndarray, rng: np.random.Generator) -> float:
        """Consultants look again at just the flagged golden cases (a fresh panel vote) and score both versions."""
        cases = [c for c, m in zip(self.world.golden, mask, strict=True) if m]
        if not cases:
            return 0.0
        fresh = references(cases, self.panel.noise, self.panel.bias, 3, rng)
        truth = self.truth["golden"]
        a = evaluate(self.world, cases, cur, fresh, truth).harm
        b = evaluate(self.world, cases, cand, fresh, truth).harm
        return float((b - a).mean())

    def true_effect(self, cur: Params, cand: Params) -> tuple[float, float]:
        """Change in true harm per report, pooled and for the case type it hurts most."""
        a, b = self.ev(cur, "truth"), self.ev(cand, "truth")
        diff = b.harm - a.harm
        worst = max(float(diff[a.ctype == t].mean()) for t in ("autism", "adhd", "dual") if (a.ctype == t).any())
        return float(diff.mean()), worst

    def attribution(self, p: Params) -> dict[str, Any]:
        est = self.ev(p, "golden", "refs")
        tru = self.ev(p, "golden", "truth")
        match = total = 0
        share_est: dict[str, float] = {}
        share_true: dict[str, float] = {}
        for de, dt in zip(est.defects, tru.defects, strict=True):
            for d in de:
                share_est[d.cause] = share_est.get(d.cause, 0.0) + d.harm
            for d in dt:
                share_true[d.cause] = share_true.get(d.cause, 0.0) + d.harm
            truth_by = {(d.criterion, d.kind): d.cause for d in dt}
            for d in de:
                if (d.criterion, d.kind) in truth_by:
                    total += 1
                    match += truth_by[(d.criterion, d.kind)] == d.cause

        def norm(c: dict[str, float]) -> dict[str, float]:
            s = sum(c.values()) or 1.0
            return {k: c.get(k, 0.0) / s for k in ("extract", "map", "sufficiency", "draft")}

        return {"accuracy": match / max(total, 1), "matched": total, "share_est": norm(share_est), "share_true": norm(share_true)}

    def monitoring(self, p: Params) -> dict[str, float]:
        g = self.ev(p, "golden", "refs")
        cal = calibrate(g.judged, g.ref_fails)
        live = self.ev(p, "live")
        true_fail = {r: float(np.mean([f[r] for f in live.ref_fails])) for r in RUBRIC}
        raw = {r: float(np.mean([j[r] for j in live.judged])) for r in RUBRIC}
        corr = {r: corrected_rate(raw[r], *cal[r]) for r in RUBRIC}
        err_raw = float(np.mean([abs(raw[r] - true_fail[r]) for r in RUBRIC]))
        err_cal = float(np.mean([abs(corr[r] - true_fail[r]) for r in RUBRIC]))
        return {
            "error_raw_pts": 100 * err_raw,
            "error_calibrated_pts": 100 * err_cal,
            "true_R2": 100 * true_fail["R2"],
            "raw_R2": 100 * raw["R2"],
            "cal_R2": 100 * corr["R2"],
        }

    def learning_curve(self) -> list[dict[str, Any]]:
        d = next(x for x in DESIGNS if x.name == "standard")
        out = []
        for labels in ("single", "refs"):
            for n in lab_cfg()["learning_curve_sizes"]:
                cases = self.world.golden[:n]
                rng = np.random.default_rng([self.seed, 23, n])
                caught = harmful = shipped = beneficial = 0
                for ch in self.changes:
                    cand = ch.apply(self.base)
                    ce = self.ev(self.base, f"golden{n}", labels, cases)
                    ne = self.ev(cand, f"golden{n}", labels, cases)
                    ship, _ = decide(d, ce, ne, ch, rng)
                    v = verdict_of(*self.true_effect(self.base, cand))
                    if v == "harmful":
                        harmful += 1
                        caught += not ship
                    elif v == "beneficial":
                        beneficial += 1
                        shipped += ship
                est = float(self.ev(self.base, f"golden{n}", labels, cases).harm.mean())
                true = float(self.ev(self.base, "truth").harm.mean())
                out.append(
                    {
                        "labels": labels,
                        "cases": n,
                        "harmful_caught": caught / max(harmful, 1),
                        "beneficial_shipped": shipped / max(beneficial, 1),
                        "harm_estimate": est,
                        "harm_true": true,
                    }
                )
        return out

    def intake(self) -> dict[str, Any]:
        t = intake.fit_threshold(self.world.review, self.rng)
        test = self.world.test
        return {
            "threshold": t,
            "elicited": intake.outcomes(test, t),
            "book_all": intake.outcomes(test, float("inf")),
            "chase_any_gap": intake.outcomes(test, -1),
        }

    def run(self) -> dict[str, Any]:
        designs = [self.run_design(d) for d in DESIGNS]
        std = next(x for x in designs if x["design"] == "standard")
        c = standard_cfg()["clinician"]
        base_t = self.ev(self.base, "test")
        return {
            "seed": self.seed,
            "panel": {"trajectory": self.panel.trajectory, "rules": self.panel.rule_by_round},
            "designs": [{k: v for k, v in x.items() if k != "final"} for x in designs],
            "base": {
                "harm_per_report": float(base_t.harm.mean()),
                "serious_per_100": float(100 * base_t.serious.mean()),
                "minutes": float(base_t.minutes.mean()),
            },
            "manual_minutes": c["manual_report_min"],
            "attribution": self.attribution(std["final"]),
            "monitoring": self.monitoring(std["final"]),
            "learning_curve": self.learning_curve(),
            "intake": self.intake(),
            "stage_final": self.ev(std["final"], "golden", "refs").stage,
            "judge_on_refs": {r: float(np.mean([f[r] for f in self.ev(self.base, "golden", "refs").ref_fails])) for r in RUBRIC},
            "defect_rubric": {k: v["rubric"] for k, v in standard_cfg()["defects"].items()},
        }
