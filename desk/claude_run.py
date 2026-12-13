"""One recorded run with Claude as the planner: a mapping proposal and a note draft for every client.

Writes runs/claude/: each proposal with the validator's verdict, each draft with its grounding result, the questions
Claude would ask the client, and what it cost. Nothing here is confirmed or approved; that stays with a person.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime

from . import data, llm, mapping, notes, report


def run() -> dict:
    if not llm.available():
        raise SystemExit("ANTHROPIC_API_KEY is not set. This run needs it; everything else works without it.")
    out_dir = data.ROOT / "runs" / "claude"
    out_dir.mkdir(parents=True, exist_ok=True)
    usage = llm.Usage()
    clients = {}
    for cid in data.client_ids():
        saved = mapping.load(cid, "proposed")
        prop = saved if saved and str(saved.get("planner", "")).startswith("claude") else llm.propose_mapping(cid, usage)
        prop["validation"] = mapping.validate(cid, prop)
        r = report.client(cid)
        f = notes.facts(cid, r)
        text = llm.draft_note(f, usage)
        g = notes.grounding(text, f)
        clients[cid] = {"mapping": prop, "note": {"text": text, "grounding": g}}
        (out_dir / f"{cid}.json").write_text(json.dumps(clients[cid], indent=1, default=str), encoding="utf-8")
    u = usage.as_dict()
    for v in clients.values():                      # proposals made earlier in the same run carry their own usage
        pu = v["mapping"].get("usage") or {}
        for k in ("calls", "retries", "tokens_in", "tokens_out"):
            u[k] += pu.get(k, 0)
        u["cost_usd"] = round(u["cost_usd"] + pu.get("cost_usd", 0), 4)
    summary = {"ran_at": datetime.now(UTC).isoformat(timespec="seconds"), "usage": u,
               "clients": {c: {"mapping_ok": v["mapping"]["validation"]["ok"], "attempts": v["mapping"].get("attempts"),
                               "mapping_errors": v["mapping"]["validation"]["errors"],
                               "questions_for_client": v["mapping"].get("questions_for_client", []),
                               "note_grounded": v["note"]["grounding"]["passed"]} for c, v in clients.items()}}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary
