"""The desk's guarantees: numbers from rows, refusals where a person must decide, and the traps it must catch."""
import pytest

from desk import data, mapping, notes, plan, readiness, report, trace
from desk import tin as tins


def _corrected(cid):
    """What a person would set: Kestrel's two country columns, Northbridge's card spend code."""
    p = mapping.offline_propose(cid)
    if cid == "kestrel":
        p["columns"]["owners"]["tax_residences"] = {"source": "tax_country"}
        p["columns"]["owners"]["address_country"] = {"source": "residence_address_country"}
    if cid == "northbridge":
        p["values"]["tx_type"]["CARD_SPEND"] = "DISPOSAL_FIAT"
    return p


def test_tin_rules_depend_on_country_and_holder_type():
    assert tins.check("12345678Z", "ES") == "ok"
    assert tins.check("12345678A", "ES") == "bad_check_digit"
    assert tins.check("B12345678", "ES", "ENTITY") == "ok"
    assert tins.check("B12345678", "ES", "INDIVIDUAL") == "bad_format"
    assert tins.check("AB123456C", "GB") == "ok"            # National Insurance number
    assert tins.check("12345678901", "IT", "ENTITY") == "ok"
    assert tins.check("123", "BR") == "unchecked"           # no rule here means a person checks it, never 'ok'


def test_every_residence_needs_its_own_tin():
    assert readiness.tin_status("12345678Z", "ES;FR", "INDIVIDUAL", "") == "missing_for_a_residence"
    assert readiness.tin_status("", "ES", "INDIVIDUAL", "NOT_ISSUED") == "reason"


# answers: touch
def test_the_validator_refuses_nationality_as_tax_residence():
    prop = _corrected("northbridge")
    prop["columns"]["owners"]["tax_residences"] = {"source": "Nationality", "confidence": 0.9, "reason": "test"}
    assert any("nationality" in e.lower() for e in mapping.validate("northbridge", prop)["errors"])


def test_two_country_columns_need_a_person_to_choose():
    v = mapping.validate("kestrel", mapping.offline_propose("kestrel"))
    assert not v["ok"] and any("a person must choose" in e for e in v["errors"])
    assert mapping.validate("kestrel", _corrected("kestrel"))["ok"]


def test_readiness_is_not_computed_on_a_refused_mapping():
    r = readiness.run("kestrel") if mapping.current("kestrel")[1] != "confirmed" else None
    if r and not mapping.validate("kestrel", mapping.current("kestrel")[0])["ok"]:
        assert r["metrics"] is None and r["blocked_by_mapping"]


def test_a_legacy_date_batch_at_the_end_of_the_file_is_found():
    f = {x.check: x for x in readiness.check("northbridge", mapping.apply("northbridge", _corrected("northbridge")))[0]}
    assert f["tx_date_day_month_format"].rows == 840 and f["tx_date_day_month_format"].blocking


def test_small_retail_payments_are_caught():
    f = {x.check: x for x in readiness.check("kestrel", mapping.apply("kestrel", _corrected("kestrel")))[0]}
    assert f["retail_payment_below_threshold"].rows > 0


def test_the_self_cert_review_rule_never_blocks():
    f = readiness.check("northbridge", mapping.apply("northbridge", _corrected("northbridge")))[0]
    assert all(not x.blocking for x in f if x.check == "self_cert_review_due")


# answers: touch
def test_findings_carry_row_ids_that_exist_in_the_client_file():
    raw = data.raw("kestrel")
    col = {"owners": "client_no", "transactions": "order_ref", "assets": "instrument", "controlling_persons": "client_no"}
    for f in readiness.check("kestrel", mapping.apply("kestrel", _corrected("kestrel")))[0]:
        assert f.sample_ids and set(f.sample_ids) <= set(raw[f.table][col[f.table]]), f.check


def test_the_orphan_trace_finds_the_closed_accounts():
    t = trace.unknown_owner("kestrel")
    assert "closed_accounts.csv" in t["evidence"]["file"] and "active accounts" in t["root_cause"]


# answers: watch
def test_confirming_needs_a_name_and_a_clean_proposal():
    with pytest.raises(SystemExit):
        mapping.confirm("valdora", "someone")                   # no role


# answers: watch
def test_go_live_is_no_go_until_a_person_confirms_the_mapping():
    c = report.client("valdora")
    if c["mapping"]["status"] != "confirmed":
        assert next(g for g in c["gates"] if g["id"] == "G8")["status"] == "fail" and c["decision"] == "NO-GO"


# answers: watch
def test_a_note_with_an_invented_number_or_date_fails_grounding():
    c = report.client("valdora")
    f = notes.facts("valdora", c)
    assert notes.grounding(notes.offline_note(f), f)["passed"]
    assert not notes.grounding("We fixed 312 records this week.", f)["passed"]
    assert not notes.grounding("Your report is due on 3 March 2027.", f)["passed"]


def test_the_forecast_gives_a_range_and_a_status():
    f = [x.as_dict() for x in readiness.check("valdora", mapping.apply("valdora", mapping.offline_propose("valdora")))[0]]
    fc = plan.forecast("valdora", f, 900)
    assert fc["ready_p50"] <= fc["ready_p85"] and fc["cutoff"] < fc["deadline"]
    assert fc["status"] in ("On track", "At risk", "Late")


def test_product_asks_need_more_than_one_client():
    fb = plan.feedback({c: readiness.run(c) for c in data.client_ids()})
    assert all(r["clients_affected"] >= 2 for r in fb)


def test_every_deadline_has_a_source():
    for cid in data.client_ids():
        assert plan.deadline(cid)["source"]


def test_the_claude_planner_asks_again_when_the_model_skips_the_tool(monkeypatch):
    """Some models refuse a forced tool choice; the planner offers the tool and asks again once if it isn't used."""
    from types import SimpleNamespace as N

    from desk import llm
    base = mapping.offline_propose("valdora")
    cols = [{"table": t, "target": k, "source": v["source"], "confidence": .9, "reason": "test"}
            for t, c in base["columns"].items() for k, v in c.items()]
    replies = [N(content=[N(type="text", text="Here is my view.")], usage=N(input_tokens=1, output_tokens=1)),
               N(content=[N(type="tool_use", id="t1", input={"columns": cols, "values": base["values"],
                                                              "questions_for_client": []})],
                 usage=N(input_tokens=1, output_tokens=1))]

    class Fake:
        class messages:
            @staticmethod
            def create(**kw):
                assert "tool_choice" not in kw
                return replies.pop(0)

    monkeypatch.setattr(llm, "_client", lambda: Fake)
    u = llm.Usage()
    p = llm.propose_mapping("valdora", u)
    assert mapping.validate("valdora", p)["ok"] and p["attempts"] == 2 and u.retries == 1
