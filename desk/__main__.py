"""python -m desk <command>

  report                          every client: readiness, forecast, gates, notes; writes docs/data.json and the page
  check <client>                  readiness findings, with row ids
  map <client> [--planner claude] [--set owners.tax_residences=tax_country] [--value tx_type.CARD_SPEND=DISPOSAL_FIAT]
                                  propose a column mapping; --set and --value are a person's corrections
  trace <client> <check>          follow one finding to its root cause, fix and owner
  confirm <client> "Name, role"   a person confirms the mapping (refused if it has errors)
  gates <client>                  go-live gates and the go/no-go
  note <client> [--planner claude]          draft the weekly note to the client
  approve-note <client> "Name, role"        a person approves the note (refused if a number isn't in the data)
  feedback                        what the implementations ask of the product team
  claude-run                      Claude proposes every mapping and drafts every note; writes runs/claude/
"""
from __future__ import annotations

import argparse
import json
import sys

from . import data, llm, mapping, notes, plan, readiness, report


def _print(x) -> None:
    print(json.dumps(x, indent=1, default=str))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="desk", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("report")
    sub.add_parser("feedback")
    sub.add_parser("claude-run")
    for name in ("check", "gates"):
        sub.add_parser(name).add_argument("client")
    m = sub.add_parser("map")
    m.add_argument("client")
    m.add_argument("--planner", choices=["offline", "claude"], default="offline")
    m.add_argument("--set", action="append", default=[], help="table.field=Column, a person's correction")
    m.add_argument("--value", action="append", default=[], help="field.CODE=MODEL_VALUE, a person's correction")
    tr = sub.add_parser("trace")
    tr.add_argument("client")
    tr.add_argument("check")
    for name in ("confirm", "approve-note"):
        p = sub.add_parser(name)
        p.add_argument("client")
        p.add_argument("who")
    n = sub.add_parser("note")
    n.add_argument("client")
    n.add_argument("--planner", choices=["offline", "claude"], default="offline")
    a = ap.parse_args(argv)

    if a.cmd == "report":
        from . import site
        out = report.run_all()
        site.build(out)
        for c in out["clients"].values():
            fc = c["forecast"]
            when = f"ready by {fc['ready_p85']} (85%), {fc['prob_on_time_pct']}% before the cutoff" if fc else "mapping refused"
            print(f"{c['name']:<22} {c['status']:<9} {c['decision']:<6} {when}, deadline {c['deadline']['date']}")
        print("Page: docs/index.html")
        return 0
    if a.cmd == "check":
        _print(readiness.run(a.client))
        return 0
    if a.cmd == "gates":
        r = report.client(a.client)
        _print({"decision": r["decision"], "gates": r["gates"], "forecast": r["forecast"]})
        return 0 if r["decision"] == "GO" else 1
    if a.cmd == "trace":
        from . import trace
        _print(trace.trace(a.client, a.check))
        return 0
    if a.cmd == "feedback":
        _print(plan.feedback({c: readiness.run(c) for c in data.client_ids()}))
        return 0
    if a.cmd == "map":
        usage = llm.Usage()
        prop = llm.propose_mapping(a.client, usage) if a.planner == "claude" else mapping.offline_propose(a.client)
        if usage.calls:
            prop["usage"] = usage.as_dict()
        for s in a.set:
            key, col = s.split("=", 1)
            table, target = key.split(".", 1)
            prop["columns"].setdefault(table, {})[target] = {"source": col, "confidence": 1.0, "reason": "set by a person"}
        for s in a.value:
            key, val = s.split("=", 1)
            field, code = key.split(".", 1)
            prop.setdefault("values", {}).setdefault(field, {})[code] = val
        saved = mapping.save_proposal(a.client, prop)
        _print({"validation": saved["validation"], "questions_for_client": saved.get("questions_for_client", []),
                "usage": usage.as_dict() if usage.calls else None})
        return 0 if saved["validation"]["ok"] else 1
    if a.cmd == "confirm":
        done = mapping.confirm(a.client, a.who)
        print(f"Mapping for {a.client} confirmed by {done['confirmed_by']} (files {done['fingerprint']}).")
        return 0
    if a.cmd == "note":
        r = report.client(a.client)
        f = notes.facts(a.client, r)
        usage = llm.Usage()
        text = llm.draft_note(f, usage) if a.planner == "claude" else notes.offline_note(f)
        d = notes.save_draft(a.client, text, f, f"claude:{llm.MODEL}" if a.planner == "claude" else "template")
        print(d["text"])
        print("\nGrounding:", "passed" if d["grounding"]["passed"] else f"FAILED {d['grounding']['ungrounded_numbers']}")
        return 0 if d["grounding"]["passed"] else 1
    if a.cmd == "approve-note":
        r = report.client(a.client)
        d = notes.approve(a.client, a.who, notes.facts(a.client, r))
        print(f"Note for {a.client} approved by {d['approved_by']}. It can be sent.")
        return 0
    if a.cmd == "claude-run":
        from . import claude_run
        _print(claude_run.run())
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
