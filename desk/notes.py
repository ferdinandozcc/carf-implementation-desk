"""The weekly note to each client: drafted from computed facts, checked for invented numbers, sent only once approved.

The draft can come from a template or from Claude. Either way it passes the same grounding check: any number in the
text that isn't in the facts blocks the draft. A named person approves it, and approval refuses if the facts changed
since the draft was written.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime

from . import data

NUM = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?")
IDS = re.compile(r"\b[A-Z]{1,3}\d{5,}\b")


def _norm(n: str) -> str:
    n = n.replace(",", "")
    return n.rstrip("0").rstrip(".") if "." in n else n


def numbers_in(obj) -> set[str]:
    s = json.dumps(obj, default=str)
    out = {_norm(x) for x in NUM.findall(s)}
    for x in list(out):
        if "." in x:
            f = float(x)
            out |= {str(round(f)), _norm(f"{f:.1f}")}
    return out


MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
WRITTEN_DATE = re.compile(rf"\b(\d{{1,2}}) ({MONTHS}) (\d{{4}})\b")
ISO = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def grounding(text: str, facts: dict) -> dict:
    """Pass only if every number and every date in the text is in the facts. Record ids are not counted as numbers."""
    allowed_dates = set(ISO.findall(json.dumps(facts, default=str)))
    dates = set(ISO.findall(text)) | {datetime.strptime(" ".join(m), "%d %B %Y").date().isoformat()
                                      for m in WRITTEN_DATE.findall(text)}
    rest = WRITTEN_DATE.sub(" ", ISO.sub(" ", IDS.sub(" ", text)))
    rest = re.sub(r"\b(?:G\d+|UAT-\d+|UAT cycle \d)\b", " ", rest)
    found = {_norm(x) for x in NUM.findall(rest)}
    bad = sorted(n for n in found if n not in numbers_in(facts) | {"1", "2"})
    bad_dates = sorted(dates - allowed_dates)
    return {"passed": not bad and not bad_dates, "ungrounded_numbers": bad, "ungrounded_dates": bad_dates}


def facts(cid: str, r: dict) -> dict:
    """Only what the note may say. Numbers outside this dict can't reach the client."""
    p = data.profile(cid)
    fc = r.get("forecast") or {}
    top = sorted((f for f in r["readiness"]["findings"] if f["blocking"]), key=lambda f: -f["rows"])[:3]
    nm = r.get("next_milestone") or {}
    return {"client": p["name"], "stage": p["plan"]["stage"], "client_owner": p["plan"]["owner"], "status": r["status"],
            "regime": r["deadline"]["regime"], "deadline": r["deadline"]["date"], "cutoff": fc.get("cutoff"),
            "ready_p85": fc.get("ready_p85"), "confidence_pct": 85, "prob_on_time_pct": fc.get("prob_on_time_pct"), "shown_cap_pct": 95,
            "next_milestone": nm.get("name"), "next_milestone_date": nm.get("date"),
            "mapping_blocked": r["readiness"].get("blocked_by_mapping", []),
            "top_blockers": [{"what": f["what"], "rows": f["rows"], "sample_ids": f["sample_ids"][:3]} for f in top]}


def _when(iso: str | None) -> str:
    return datetime.fromisoformat(iso).strftime("%-d %B %Y") if iso else ""


def _chance(f: dict) -> str:
    p = f["prob_on_time_pct"]
    return f"more than a {f['shown_cap_pct']}% chance" if p > f["shown_cap_pct"] else f"a {p}% chance"


def offline_note(f: dict) -> str:
    lines = [f"Subject: {f['client']}, weekly status for your {f['regime']} filing", ""]
    if f["mapping_blocked"]:
        lines += [f"Hello. Your new export layout arrived, and before we can measure anything we need to agree again on "
                  f"what two of its columns mean. I'll send you the question today; once you answer, we confirm the "
                  f"mapping and the weekly numbers come back. Your first report is still due on {_when(f['deadline'])}."]
    else:
        lines += [f"Hello. You're in {f['stage']}, and the next milestone is {f['next_milestone']} on "
                  f"{_when(f['next_milestone_date'])}. Your first report is due on {_when(f['deadline'])}. We aim to be ready "
                  f"by {_when(f['cutoff'])}, which leaves six weeks for your review and sign-off.",
                  "",
                  f"At the current pace we expect to be ready by {_when(f['ready_p85'])} ({f['confidence_pct']}% likely). "
                  f"That gives {_chance(f)} of making the {_when(f['cutoff'])} date, so we'd call this {f['status'].lower()}."]
    if f["top_blockers"]:
        lines += ["", "What needs your team this week:"]
        for b in f["top_blockers"]:
            lines.append(f"- {b['what']}: {b['rows']} records, for example {', '.join(b['sample_ids'])}.")
    lines += ["", "If you think a record is flagged by mistake, reply with its id and I'll check it the same day."]
    return "\n".join(lines)


def fingerprint(f: dict) -> str:
    return hashlib.sha256(json.dumps(f, sort_keys=True, default=str).encode()).hexdigest()[:12]


def save_draft(cid: str, text: str, f: dict, drafted_by: str) -> dict:
    d = {"client": cid, "drafted_by": drafted_by, "text": text, "facts": f, "fingerprint": fingerprint(f),
         "grounding": grounding(text, f), "drafted_at": datetime.now(UTC).isoformat(timespec="seconds")}
    path = data.CLIENTS / cid / "notes"
    path.mkdir(exist_ok=True)
    (path / "draft.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    return d


def approve(cid: str, who: str, current_facts: dict) -> dict:
    """A named person approves the draft to be sent. Refused if it failed grounding or the facts moved on."""
    p = data.CLIENTS / cid / "notes" / "draft.json"
    if not p.exists():
        raise SystemExit(f"No draft for {cid}. Run: python -m desk note {cid}")
    d = json.loads(p.read_text(encoding="utf-8"))
    if not who or "," not in who:
        raise SystemExit('Say who approves, as "Name, role".')
    if not d["grounding"]["passed"]:
        raise SystemExit(f"Refused: the draft has numbers that aren't in the data: {d['grounding']['ungrounded_numbers']}")
    if d["fingerprint"] != fingerprint(current_facts):
        raise SystemExit("Refused: the client's data changed since this draft. Draft it again.")
    d |= {"approved_by": who, "approved_at": datetime.now(UTC).isoformat(timespec="seconds")}
    (p.parent / "approved.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    return d
