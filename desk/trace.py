"""Debug one finding to its root cause, the way an implementation manager would before escalating.

  python -m desk trace kestrel tx_unknown_owner

Each case file is computed from the client's files: the symptom, what was looked at, what was found, the likely root
cause, the fix and who owns it, and whether it needs escalating. Three findings have a dedicated trace; any other gets
the symptom and a breakdown.
"""
from __future__ import annotations

import pandas as pd

from . import data, mapping, readiness


def _mapped(cid: str) -> dict[str, pd.DataFrame]:
    m, _ = mapping.current(cid)
    return mapping.apply(cid, m)


def unknown_owner(cid: str) -> dict:
    t = _mapped(cid)
    tx, o = t["transactions"], t["owners"]
    orphan = tx[~tx.owner_id.isin(set(o.owner_id))]
    ids = sorted(set(orphan.owner_id))
    steps = [f"{len(orphan)} transactions point at {len(ids)} user ids that aren't in the user file."]
    found_in = None
    for name, df in data.raw(cid).items():
        if name in ("owners", "transactions", "assets", "controlling_persons"):
            continue
        for col in df.columns:
            hit = set(df[col]) & set(ids)
            if hit:
                found_in = (name, col, df[df[col].isin(hit)])
                steps.append(f"Searched every other file the client sent: {len(hit)} of the {len(ids)} ids are in "
                             f"{name}.csv, column {col}.")
    if found_in:
        name, col, rows = found_in
        when = pd.to_datetime(orphan.tx_date, errors="coerce", utc=True)
        closed = pd.to_datetime(rows.set_index(col)["closed_on"], utc=True)
        before = int((when.values <= orphan.owner_id.map(closed).values).sum())
        steps.append(f"{before} of the {len(orphan)} transactions happened before the account's closing date.")
        return {"symptom": f"{len(orphan)} transactions with no user", "steps": steps,
                "root_cause": "The user export only includes active accounts, so users who closed their account during "
                              "2026 are missing, though their earlier transactions are reportable.",
                "fix": "Add accounts closed in the reporting year to the user export, with their self-certification and "
                       "address. No change on the platform side.",
                "owner": "Client IT (export) and back office (documents for closed accounts)",
                "escalate": "No. A client-side export filter, fixed at the source.",
                "evidence": {"user_ids": ids[:5], "file": f"{name}.csv"}}
    return {"symptom": f"{len(orphan)} transactions with no user", "steps": steps + ["No other file holds these ids."],
            "root_cause": "Unknown from the files alone.", "fix": "Ask the client for the users behind these ids.",
            "owner": "Client IT", "escalate": "Only if the client can't find them.", "evidence": {"user_ids": ids[:5]}}


def legacy_dates(cid: str) -> dict:
    tx = _mapped(cid)["transactions"]
    dmy = tx[tx.tx_date.str.match(mapping.DMY_DATE)]
    pos = tx.index.get_indexer(dmy.index)
    contiguous = bool(len(pos) and pos.max() - pos.min() + 1 == len(pos))
    parsed = pd.to_datetime(dmy.tx_date, format="%d/%m/%Y %H:%M", errors="coerce")
    ambiguous = int((pd.to_numeric(dmy.tx_date.str[:2], errors="coerce") <= 12).sum())
    steps = [f"{len(dmy)} of {len(tx)} transactions have DD/MM/YYYY dates.",
             f"They are {'one contiguous block' if contiguous else 'spread through the file'}: rows {pos.min() + 2} to "
             f"{pos.max() + 2}, ids {dmy.tx_id.iloc[0]} to {dmy.tx_id.iloc[-1]}.",
             f"Read as day/month they fall between {parsed.min():%d %b %Y} and {parsed.max():%d %b %Y}.",
             f"{ambiguous} of them have a day of 12 or less, so they can't be told apart from month/day by the value alone."]
    return {"symptom": f"{len(dmy)} dates in DD/MM/YYYY", "steps": steps,
            "root_cause": "One batch came from a different system with its own date format; it was appended to the export "
                          "without conversion.",
            "fix": "Re-export that batch in ISO 8601 from its source system. Don't convert on our side: the ambiguous "
                   "dates can't be converted safely.",
            "owner": "Client IT", "escalate": "No.", "evidence": {"tx_ids": list(dmy.tx_id.head(3))}}


def small_retail(cid: str) -> dict:
    t = _mapped(cid)["transactions"]
    rp = t[t.tx_type == "RETAIL_PAYMENT"]
    v = pd.to_numeric(rp.fiat_value, errors="coerce")
    steps = [f"{len(rp)} transactions use the client's code for retail payments.",
             f"Their values run from {v.min():,.0f} to {v.max():,.0f} {rp.fiat_currency.iloc[0]}, median {v.median():,.0f}.",
             "CARF reports a retail payment only above USD 50,000; below that it is a transfer of the crypto-asset."]
    return {"symptom": f"{len(rp)} retail payments below the threshold", "steps": steps,
            "root_cause": "The client uses one code for every merchant payment, whatever the amount.",
            "fix": "Code payments of USD 50,000 or less as transfers out at the source, or send the amount band so the "
                   "mapping can split them. Confirm the treatment with the client's tax adviser.",
            "owner": "Client finance, with its tax adviser", "escalate": "To the platform's tax specialists if the client "
                                                                        "disagrees with the treatment.",
            "evidence": {"tx_ids": list(rp.tx_id.head(3))}}


TRACES = {"tx_unknown_owner": unknown_owner, "tx_date_day_month_format": legacy_dates,
          "retail_payment_below_threshold": small_retail}


def trace(cid: str, check: str) -> dict:
    if check in TRACES:
        return {"client": cid, "check": check, **TRACES[check](cid)}
    f = next((x for x in readiness.run(cid)["findings"] if x["check"] == check), None)
    return {"client": cid, "check": check, "symptom": f["what"] if f else "Not found for this client",
            "steps": [f"{f['rows']} of {f['of']} rows; examples {', '.join(f['sample_ids'])}."] if f else [],
            "root_cause": "Not traced automatically.", "fix": "", "owner": "", "escalate": ""}


def all_cases(results: dict[str, dict]) -> list[dict]:
    """Every dedicated trace that applies to a client, for the page."""
    out = []
    for cid, r in results.items():
        for f in r.get("findings", []):
            if f["check"] in TRACES:
                out.append(trace(cid, f["check"]))
    return out
