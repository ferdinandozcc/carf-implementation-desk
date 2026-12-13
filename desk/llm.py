"""Claude as the planner for the two jobs where language helps: proposing a column mapping and drafting the note.

Claude never decides. The mapping goes through mapping.validate and a person confirms it; the note goes through the
grounding check and a person approves it. When the model's output fails a check, the reason goes back once so it can
correct itself; if it still fails, the desk falls back to the offline planner and says so.
"""
from __future__ import annotations

import json
import os

from . import data, mapping, notes
from .model import ENUMS, TABLES

MODEL = os.getenv("DESK_MODEL", "claude-sonnet-5-5")
PRICE_IN, PRICE_OUT = float(os.getenv("DESK_PRICE_IN", "3")), float(os.getenv("DESK_PRICE_OUT", "15"))  # USD per M tokens


def available() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


class Usage:
    def __init__(self):
        self.calls, self.tokens_in, self.tokens_out, self.retries = 0, 0, 0, 0

    def add(self, r) -> None:
        self.calls += 1
        self.tokens_in += r.usage.input_tokens
        self.tokens_out += r.usage.output_tokens

    def as_dict(self) -> dict:
        return {"model": MODEL, "calls": self.calls, "retries": self.retries, "tokens_in": self.tokens_in,
                "tokens_out": self.tokens_out,
                "cost_usd": round((self.tokens_in * PRICE_IN + self.tokens_out * PRICE_OUT) / 1e6, 4)}


MAP_TOOL = {
    "name": "propose_mapping",
    "description": "Propose how the client's columns and codes map to the reporting data model.",
    "input_schema": {
        "type": "object",
        "properties": {
            "columns": {"type": "array", "items": {"type": "object", "properties": {
                "table": {"type": "string", "enum": list(TABLES)}, "target": {"type": "string"},
                "source": {"type": "string"}, "confidence": {"type": "number"}, "reason": {"type": "string"}},
                "required": ["table", "target", "source", "confidence", "reason"]}},
            "values": {"type": "object", "description": "For each coded field (owner_type, entity_type, asset_class, "
                       "tx_type): client code -> model value",
                       "additionalProperties": {"type": "object", "additionalProperties": {"type": "string"}}},
            "questions_for_client": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["columns", "values", "questions_for_client"]},
}

MAP_SYSTEM = """You map a crypto-asset service provider's export files to a tax-reporting data model for CARF and DAC8.
Map each model field to at most one client column, using both the header and the sample values. Map the client's
codes (user type, entity classification, asset class, transaction type) to the model's values. Be careful with columns
that look alike: nationality, citizenship and passport country are not tax residence, and an address country is not tax
residence either. Read the transaction categories as CARF does: a card spend paid in crypto is a disposal against fiat,
and a retail payment is a payment to a merchant above USD 50,000. When two columns or two values could both be the
answer, pick the most likely, lower your confidence, and write the question you would ask the client. Don't invent
columns. Optional fields with no matching column stay unmapped. Always answer by calling the propose_mapping tool."""


def _client():
    import anthropic
    return anthropic.Anthropic()


def propose_mapping(cid: str, usage: Usage) -> dict:
    raw = data.raw(cid)
    model = {t: {k: {kk: vv for kk, vv in v.items() if kk in ("type", "required", "values", "doc")} for k, v in f.items()}
             for t, f in TABLES.items()}
    files = {t: {c: mapping.profile_column(df[c])["samples"] for c in df.columns} for t, df in raw.items() if t in TABLES}
    codes = {t: {c: sorted(set(raw[t][c]) - {""}) for c in raw[t].columns if 0 < raw[t][c].nunique() <= 12}
             for t in {t for t, _ in ENUMS}}
    msgs = [{"role": "user", "content": "Data model:\n" + json.dumps(model) + "\n\nClient files, column -> sample values:\n"
             + json.dumps(files) + "\n\nCode lists:\n" + json.dumps(codes)}]
    c = _client()
    for attempt in range(3):
        # Some models refuse a forced tool_choice, so the tool is offered and the prompt asks for it; a reply
        # without the tool call is sent back once with that reminder.
        r = c.messages.create(model=MODEL, max_tokens=6000, system=MAP_SYSTEM, tools=[MAP_TOOL], messages=msgs)
        usage.add(r)
        call = next((b for b in r.content if b.type == "tool_use"), None)
        if call is None:
            if attempt == 2:
                raise RuntimeError(f"{MODEL} didn't call propose_mapping")
            usage.retries += 1
            msgs += [{"role": "assistant", "content": r.content},
                     {"role": "user", "content": "Answer by calling the propose_mapping tool, with every field you can map."}]
            continue
        x = call.input
        prop = {"client": cid, "planner": f"claude:{MODEL}", "columns": {t: {} for t in TABLES},
                "values": {f: x.get("values", {}).get(f, {}) for _, f in ENUMS},
                "questions_for_client": x.get("questions_for_client", [])}
        for m in x.get("columns", []):
            if m["source"]:
                prop["columns"].setdefault(m["table"], {})[m["target"]] = {
                    "source": m["source"], "confidence": m["confidence"], "reason": m["reason"]}
        v = mapping.validate(cid, prop)
        if v["ok"] or attempt == 2:
            prop["attempts"] = attempt + 1
            return prop
        usage.retries += 1
        msgs += [{"role": "assistant", "content": r.content},
                 {"role": "user", "content": [{"type": "tool_result", "tool_use_id": call.id, "is_error": True,
                                               "content": "The validator refused this mapping:\n- " + "\n- ".join(v["errors"])
                                               + "\nPropose again."}]}]
    raise RuntimeError("unreachable")


NOTE_SYSTEM = """You write the weekly status note from an implementation manager to a client preparing its first
crypto-asset tax filing. Plain, warm and short, in the client's terms, no jargon. Use only the facts given: don't add
any number, percentage or date that isn't in them. Say what the client's team needs to do this week, with the example
record ids. Start with a subject line."""


def draft_note(f: dict, usage: Usage) -> str:
    c = _client()
    msgs = [{"role": "user", "content": "Facts:\n" + json.dumps(f, default=str)}]
    for attempt in range(2):
        r = c.messages.create(model=MODEL, max_tokens=900, system=NOTE_SYSTEM, messages=msgs)
        usage.add(r)
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        g = notes.grounding(text, f)
        if g["passed"] or attempt == 1:
            return text
        usage.retries += 1
        msgs += [{"role": "assistant", "content": text},
                 {"role": "user", "content": f"These numbers aren't in the facts: {g['ungrounded_numbers']}. Rewrite without them."}]
    return text
