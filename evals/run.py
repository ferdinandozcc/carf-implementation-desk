"""Evals for the mapping planner, graded by code against the known layout of each case.

  python -m evals.run                              offline planner
  python -m evals.run --planner claude --runs 3    Claude, three runs; a case passes only if all three pass (pass^3)

Five cases: the three clients, and two layouts with Spanish and Italian headers and more users with two tax
residences. A case passes when the validator accepts the proposal, every field points at the right column, tax
residence doesn't come from a nationality or passport column, and every client code present in the data gets the
right model value. Two cases need judgement: Kestrel's two country columns, and Northbridge's CARD_SPEND code, which is
a disposal against fiat and not a retail payment. The offline planner is expected to miss both: that is the baseline.
"""
from __future__ import annotations

import argparse
import json
import sys

from desk import data, fixtures, llm, mapping
from desk.model import ENUMS, TABLES

CASES = list(fixtures.CLIENTS) + list(fixtures.EVAL_CASES)
OFFLINE_BASELINE = {"valdora", "eval_es", "eval_it"}   # the cases the offline planner is known to pass


def grade(cid: str, prop: dict) -> dict:
    t = fixtures.truth(cid)
    raw = data.raw(cid)
    wrong = []
    for table, fields in TABLES.items():
        for target in fields:
            want = t["headers"][table].get(target)
            got = prop["columns"].get(table, {}).get(target, {}).get("source")
            if want and got != want:
                wrong.append(f"{table}.{target}: {got} (want {want})")
    trap = prop["columns"].get("owners", {}).get("tax_residences", {}).get("source") == t["headers"]["owners"]["_trap"]
    codes = []
    for table, field in ENUMS:
        present = set(raw[table][t["headers"][table][field]]) - {""}
        for code in present:
            if prop.get("values", {}).get(field, {}).get(code) != t["values"][field].get(code):
                codes.append(f"{field}: {code} -> {prop.get('values', {}).get(field, {}).get(code)}")
    v = mapping.validate(cid, prop)
    return {"case": cid, "passed": v["ok"] and not wrong and not trap and not codes, "validator_ok": v["ok"],
            "wrong_columns": wrong, "fell_for_trap": trap, "wrong_codes": sorted(codes)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--planner", choices=["offline", "claude"], default="offline")
    ap.add_argument("--runs", type=int, default=1)
    a = ap.parse_args(argv)
    usage = llm.Usage()
    results = {}
    for cid in CASES:
        runs = [grade(cid, llm.propose_mapping(cid, usage) if a.planner == "claude" else mapping.offline_propose(cid))
                for _ in range(a.runs)]
        results[cid] = {"passed_all_runs": all(r["passed"] for r in runs), "runs": runs}
    passed = {c for c, r in results.items() if r["passed_all_runs"]}
    out = {"planner": a.planner, "runs_per_case": a.runs, "passed": len(passed), "of": len(CASES), "cases": results,
           "usage": usage.as_dict() if usage.calls else None}
    print(json.dumps(out, indent=1))
    if a.planner == "offline":
        return 0 if passed == OFFLINE_BASELINE else 1   # a change in either direction is news
    return 0 if len(passed) == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
