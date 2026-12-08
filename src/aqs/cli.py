"""aqs dev | heldout [--force REASON] | check | report | attribution | reproduce [--seed N]"""

from __future__ import annotations

import argparse
import json


def main() -> None:
    ap = argparse.ArgumentParser(prog="aqs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dev", help="run every design on the dev worlds")
    h = sub.add_parser("heldout", help="run the held-out worlds once, against configs/claims.json")
    h.add_argument("--force", default=None, help="reason for a second run; it is logged")
    sub.add_parser("check", help="check configs/claims.json against the dev results")
    sub.add_parser("report", help="regenerate README.md and the console data from results/")
    sub.add_parser("attribution", help="exploratory: stage attribution on the starting pipeline, held-out seeds")
    rp = sub.add_parser("reproduce", help="rerun one dev world and compare with results/dev.json")
    rp.add_argument("--seed", type=int, default=1)
    rp.add_argument("--strict", action="store_true", help="fail on any drift (same machine as dev.json)")
    a = ap.parse_args()
    if a.cmd == "dev":
        from aqs.lab.study import run_dev

        print(f"dev hash {run_dev()['hash']}")
    elif a.cmd == "heldout":
        from aqs.lab.study import run_heldout

        out = run_heldout(a.force)
        print(f"{sum(c['held'] for c in out['claims'])}/{len(out['claims'])} claims held")
    elif a.cmd == "check":
        from aqs.config import RESULTS, load
        from aqs.lab.study import check

        s = json.loads((RESULTS / "dev.json").read_text())["summary"]
        for c in load("claims")["claims"]:
            ok, v = check(s, c)
            print(f"{'held ' if ok else 'MISS '} {c['id']:28s} {v:.3f}")
    elif a.cmd == "report":
        from aqs.lab.report import render

        render()
    elif a.cmd == "attribution":
        from aqs.config import lab_cfg
        from aqs.lab.study import attribution_base

        for r in attribution_base(lab_cfg()["heldout_seeds"]):
            print(r["seed"], round(r["accuracy"], 3), {k: round(v, 2) for k, v in r["share_true"].items()})
    elif a.cmd == "reproduce":
        from aqs.lab.study import reproduce

        bad = reproduce(a.seed)
        print("\n".join(bad) if bad else f"world {a.seed} reproduces exactly")
        if bad and a.strict:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
