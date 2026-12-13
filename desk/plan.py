"""Go-live gates, the ready-date forecast, the plan and RAID, UAT cases, and what the implementations tell product.

Gates are computed from the readiness metrics and the plan, never typed in. The forecast keeps two kinds of work apart:
fixes at the source run at the client team's own past pace, and document collection runs at the speed the client's
users answer. Whichever finishes last, plus the UAT cycles still to run, gives the ready date.
"""
from __future__ import annotations

import math
import operator
from datetime import date, timedelta

import numpy as np

from . import data, mapping

OPS = {">=": operator.ge, ">": operator.gt, "<=": operator.le}


def deadline(cid: str) -> dict:
    j = data.config("jurisdictions")[data.profile(cid)["home"]]
    return {"date": date.fromisoformat(str(j["first_report_by"])), "regime": j["regime"], "source": j["source"],
            "registration_by": str(j.get("registration_by", "")) or None}


def split_work(findings: list[dict]) -> tuple[float, int]:
    """Points of source fixes for the client team, and users to reach for documents."""
    e = data.config("effort")
    pts, users = 0.0, 0
    for f in findings:
        if not f["blocking"]:
            continue
        if f["check"] in e["outreach_checks"]:
            users += f["rows"]
        else:
            pts += e["source_fix"]["base"] + e["source_fix"]["per_doubling"] * math.log2(1 + f["rows"])
    return round(pts, 1), users


def forecast(cid: str, findings: list[dict], owners: int, runs: int = 5000, seed: int = 7) -> dict:
    p = data.profile(cid)["plan"]
    e = data.config("effort")
    pace = np.array(p["throughput"], dtype=float)
    holidays = {date.fromisoformat(str(x)) for x in e["holiday_weeks"]}
    monday = data.TODAY - timedelta(days=data.TODAY.weekday())
    working = lambda w: monday + timedelta(weeks=w) not in holidays  # noqa: E731
    rng = np.random.default_rng(seed)
    uat = max(0, 2 - int(p["uat_cycles_passed"])) * int(p["uat_weeks"])
    pts, users = split_work(findings)
    allowed = e["outreach_done_when_left"] * owners
    resp = p.get("weekly_response", e["weekly_response"])      # a client's own users may answer slower or faster
    a, b = resp["alpha"], resp["beta"]
    weeks = np.zeros(runs)
    for i in range(runs):
        done, w_src = 0.0, 0
        while done < pts and w_src < 104:
            w_src += 1
            done += rng.choice(pace) if working(w_src) else 0
        left, w_out = float(users), 0
        while left > allowed and w_out < 104:
            w_out += 1
            left *= 1 - (rng.beta(a, b) if working(w_out) else 0)
        weeks[i] = max(w_src, w_out) + uat
    d = deadline(cid)["date"]
    cutoff = d - timedelta(weeks=6)          # six weeks kept for the client's review, sign-off and filing
    p50, p85 = (data.TODAY + timedelta(weeks=float(np.percentile(weeks, q))) for q in (50, 85))
    on_time = float(np.mean([data.TODAY + timedelta(weeks=float(x)) <= cutoff for x in weeks]))
    prob = round(100 * on_time)
    return {"source_fix_points": pts, "pace_points_per_week": round(float(pace.mean()), 1), "users_to_reach": users,
            "uat_weeks_left": uat, "ready_p50": p50.isoformat(), "ready_p85": p85.isoformat(), "cutoff": cutoff.isoformat(),
            "deadline": d.isoformat(), "prob_on_time_pct": prob, "weeks_before_cutoff_p85": round((cutoff - p85).days / 7, 1),
            "status": "On track" if prob >= 85 else ("At risk" if prob >= 50 else "Late")}


def gates(cid: str, metrics: dict | None, fc: dict | None) -> list[dict]:
    p = data.profile(cid)["plan"]
    m, source = mapping.current(cid)
    vals = {**(metrics or {}), "uat_cycles_passed": p["uat_cycles_passed"], "mapping_confirmed": 1 if source == "confirmed" else 0,
            "weeks_before_cutoff_p85": (fc or {}).get("weeks_before_cutoff_p85")}
    out = []
    for g in data.config("gates")["gates"]:
        op, thr = g["pass_if"].split()
        v = vals.get(g["metric"])
        ok = v is not None and OPS[op](v, float(thr))
        status = "pass" if ok else ("fail" if g["blocking"] else "warn")
        if v is None:
            status = "blocked"
        out.append({"id": g["id"], "name": g["name"], "value": v, "pass_if": g["pass_if"], "blocking": g["blocking"],
                    "status": status})
    return out


def go_no_go(gs: list[dict]) -> str:
    return "GO" if all(g["status"] in ("pass", "warn") for g in gs) else "NO-GO"


def next_milestone(cid: str) -> dict | None:
    ms = [m for m in data.profile(cid)["plan"]["milestones"] if not m.get("done")]
    return {**ms[0], "date": str(ms[0]["date"])} if ms else None


def raid(cid: str, r: dict, fc: dict | None) -> dict:
    """Risks, assumptions, issues and decisions. Risks and issues are computed; assumptions and decisions are the
    client's and the desk's, written down in the profile."""
    prof = data.profile(cid)
    risks = []
    if r.get("blocked_by_mapping"):
        risks.append({"risk": "The column mapping is refused; nothing downstream can be measured until it is corrected",
                      "owner": "Implementation Manager"})
    if fc:
        if fc["status"] != "On track":
            risks.append({"risk": f"Ready date is close to the cutoff: {fc['prob_on_time_pct']}% likely to make it",
                          "owner": "Implementation Manager"})
        if fc["users_to_reach"] > 25:
            risks.append({"risk": f"{fc['users_to_reach']} users must send or correct documents; the pace depends on them",
                          "owner": prof["plan"]["owner"]})
    for m in prof["plan"]["milestones"]:
        days = (date.fromisoformat(str(m["date"])) - data.TODAY).days
        if m.get("regulatory") and not m.get("done") and 0 <= days <= 60:
            risks.append({"risk": f"{m['name']} is due in {days} days", "owner": prof["plan"]["owner"]})
    issues = [{"issue": f["what"], "rows": f["rows"]} for f in r.get("findings", []) if f["blocking"]]
    return {"risks": risks, "assumptions": prof.get("assumptions", []), "issues": issues,
            "decisions": [{**d, "date": str(d["date"])} for d in prof.get("decisions", [])]}


UAT_CASES = [
    ("UAT-01", "Load the user file", "Every user has a signed self-certification that passes the reasonableness check",
     ["self_cert_missing", "address_not_a_residence"]),
    ("UAT-02", "TINs by residence", "Each tax residence has a TIN in its country's format, or a reason for none",
     ["tin_missing_no_reason", "tin_missing_for_a_residence", "tin_bad_format", "tin_bad_check_digit"]),
    ("UAT-03", "Individuals", "Every individual has a date of birth", ["birth_date_missing"]),
    ("UAT-04", "Entities", "Every entity is classified; passive entities have complete controlling persons",
     ["entity_unclassified", "passive_entity_without_controlling_persons", "controlling_person_incomplete"]),
    ("UAT-05", "Assets", "Every asset is classified before the first load", ["asset_unclassified"]),
    ("UAT-06", "Transactions link to users", "No transaction refers to a user missing from the user file", ["tx_unknown_owner"]),
    ("UAT-07", "Dates and values", "ISO dates inside 2026, a fiat value and an ISO currency on every transaction",
     ["tx_date_day_month_format", "tx_outside_period", "tx_no_fiat_value", "tx_bad_currency"]),
    ("UAT-08", "Categories", "Every code maps to a CARF category; retail payments are above the threshold",
     ["tx_type_unmapped", "retail_payment_below_threshold"]),
    ("UAT-09", "Duplicates", "A transaction ID appears once", ["tx_duplicate_id"]),
]


def uat(cid: str, r: dict) -> list[dict]:
    """The UAT cases this desk runs on every load, with today's result. The client signs off each cycle."""
    if r.get("blocked_by_mapping"):
        return [{"id": i, "case": c, "expected": e, "result": "blocked", "rows": None} for i, c, e, _ in UAT_CASES]
    found = {f["check"]: f["rows"] for f in r["findings"] if f["blocking"]}
    out = []
    for i, case, exp, checks in UAT_CASES:
        rows = sum(found.get(c, 0) for c in checks)
        out.append({"id": i, "case": case, "expected": exp, "result": "pass" if not rows else "fail", "rows": rows})
    return out


def feedback(results: dict[str, dict]) -> list[dict]:
    """The same finding at more than one client is a product question, not a client problem."""
    asks = data.config("feedback")["requests"]
    rows = []
    for check, ask in asks.items():
        hit = {cid: next((f for f in r["findings"] if f["check"] == check), None) for cid, r in results.items()}
        hit = {k: v for k, v in hit.items() if v}
        if len(hit) < 2:
            continue
        rows.append({"check": check, "ask": ask["ask"], "team": ask["team"], "clients": sorted(hit),
                     "clients_affected": len(hit), "rows_affected": sum(v["rows"] for v in hit.values()),
                     "soonest_deadline": min(deadline(c)["date"] for c in hit).isoformat()})
    return sorted(rows, key=lambda r: (-r["clients_affected"], r["soonest_deadline"], -r["rows_affected"]))
