"""Run the desk for every client and write docs/data.json and docs/clients/<id>.md, which the live page uses."""
from __future__ import annotations

import json
from datetime import UTC, datetime

from . import data, mapping, notes, plan, readiness, requirements, trace


def client(cid: str) -> dict:
    r = readiness.run(cid)
    m = r["metrics"]
    fc = plan.forecast(cid, r["findings"], m["owners"]) if m else None
    gs = plan.gates(cid, m, fc)
    p = data.profile(cid)
    cur, source = mapping.current(cid)
    v = mapping.validate(cid, cur)
    out = {"id": cid, "name": p["name"], "kind": p["kind"], "home": p["home"], "plan": p["plan"],
           "deadline": {k: str(x) if x else x for k, x in plan.deadline(cid).items()},
           "readiness": r, "forecast": fc, "gates": gs, "decision": plan.go_no_go(gs),
           "status": fc["status"] if fc else "Blocked", "next_milestone": plan.next_milestone(cid),
           "events": [{**e, "date": str(e["date"])} for e in p.get("events", [])],
           "raid": plan.raid(cid, r, fc), "uat": plan.uat(cid, r)}
    out["mapping"] = {"status": source, "planner": cur.get("planner"), "confirmed_by": cur.get("confirmed_by"),
                      "validation": v, "columns": cur.get("columns"), "values": cur.get("values"),
                      "questions_for_client": cur.get("questions_for_client", [])}
    s = requirements.sheet(cid, r)
    out["requirements"] = s
    (data.ROOT / "docs" / "clients").mkdir(parents=True, exist_ok=True)
    (data.ROOT / "docs" / "clients" / f"{cid}.md").write_text(requirements.markdown(s), encoding="utf-8")
    cl = data.ROOT / "runs" / "claude" / f"{cid}.json"
    out["claude"] = json.loads(cl.read_text(encoding="utf-8")) if cl.exists() else None
    f = notes.facts(cid, out)
    draft = data.home(cid) / "notes" / "draft.json"
    d = json.loads(draft.read_text(encoding="utf-8")) if draft.exists() else None
    if not d or d["fingerprint"] != notes.fingerprint(f):
        text = notes.offline_note(f)
        d = {"text": text, "drafted_by": "template", "grounding": notes.grounding(text, f)}
    out["note"] = {k: d.get(k) for k in ("text", "drafted_by", "grounding")}
    approved = data.home(cid) / "notes" / "approved.json"
    out["note"]["approved_by"] = json.loads(approved.read_text(encoding="utf-8")).get("approved_by") if approved.exists() else None
    return out


def run_all() -> dict:
    clients = {cid: client(cid) for cid in data.client_ids()}
    results = {cid: c["readiness"] for cid, c in clients.items()}
    run = data.ROOT / "runs" / "claude" / "summary.json"
    out = {"today": data.TODAY.isoformat(), "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
           "clients": clients, "feedback": plan.feedback(results), "traces": trace.all_cases(results),
           "claude_run": json.loads(run.read_text(encoding="utf-8")) if run.exists() else None}
    (data.ROOT / "docs" / "data.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return out
