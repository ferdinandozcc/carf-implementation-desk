"""Is a client's data ready to file? Every number here is computed from the mapped rows, with row ids as evidence.

Each finding says what is wrong, how many rows, a few ids to look at and whether it blocks go-live. Nothing is fixed
silently: a date like 04/05/2026 could be April or May, so the desk reports it and the client fixes it at the source.
Readiness is not computed on a mapping the validator refused; that waits for a person's correction.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import pandas as pd

from . import data, mapping
from . import tin as tins
from .model import REPORTING_PERIOD, RETAIL_PAYMENT_MIN_USD, SELF_CERT_REVIEW_YEARS, SEP, TX_TYPES, USD_PER


@dataclass
class Finding:
    id: str
    table: str
    check: str
    blocking: bool
    rows: int
    of: int
    what: str
    sample_ids: list[str] = field(default_factory=list)

    @property
    def pct(self) -> float:
        return round(100 * self.rows / self.of, 2) if self.of else 0.0

    def as_dict(self) -> dict:
        return asdict(self) | {"pct": self.pct}


def _iso(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s.where(s.str.match(mapping.ISO_DATE)), errors="coerce", utc=True, format="ISO8601")


def _split(s: str) -> list[str]:
    return [x.strip() for x in str(s).split(SEP) if x.strip()]


def tin_status(tins_cell: str, residences_cell: str, owner_type: str, reason: str) -> str:
    """Worst status across a user's residences: each residence needs its own TIN, or a reason for none."""
    res, ts = _split(residences_cell), _split(tins_cell)
    if not ts:
        return "reason" if reason in ("NOT_ISSUED", "NOT_REQUIRED") else "missing"
    if len(ts) < len(res):
        return "missing_for_a_residence"
    order = ["bad_format", "bad_check_digit", "unchecked", "ok"]
    found = [tins.check(t, r, owner_type) for t, r in zip(ts, res, strict=False)]
    return min(found, key=order.index)


def check(cid: str, tables: dict[str, pd.DataFrame]) -> tuple[list[Finding], dict]:
    o, cp, a, t = tables["owners"], tables["controlling_persons"], tables["assets"], tables["transactions"]
    f: list[Finding] = []
    today = pd.Timestamp(data.TODAY, tz="UTC")

    def add(table, check, blocking, mask, df, idcol, what):
        n = int(mask.sum())
        if n:
            f.append(Finding(f"{cid}:{check}", table, check, blocking, n, len(df), what,
                             [str(x) for x in df.loc[mask, idcol].head(5)]))

    # users and their self-certifications
    ind, ent = o.owner_type == "INDIVIDUAL", o.owner_type == "ENTITY"
    signed = _iso(o.self_cert_signed_on)
    residences_ok = o.tax_residences.str.match(mapping.COUNTRIES)
    st = pd.Series([tin_status(x, r, k, y) for x, r, k, y in zip(o.tins, o.tax_residences, o.owner_type, o.no_tin_reason,
                                                                  strict=True)], index=o.index)
    tin_ok = st.isin(["ok", "reason"])
    dob_ok = ~ind | _iso(o.birth_date).notna()
    reasonable = o.apply(lambda r: r.address_country in _split(r.tax_residences), axis=1)
    valid = signed.notna() & residences_ok & tin_ok & dob_ok & o.full_name.ne("") & o.address_country.ne("")
    add("owners", "self_cert_missing", True, signed.isna(), o, "owner_id", "No signed self-certification on file")
    add("owners", "tin_missing_no_reason", True, st == "missing", o, "owner_id", "No TIN and no reason for having none")
    add("owners", "tin_missing_for_a_residence", True, st == "missing_for_a_residence", o, "owner_id",
        "Two tax residences but a TIN for only one of them")
    add("owners", "tin_bad_format", True, st == "bad_format", o, "owner_id",
        "TIN doesn't match its country's format for this type of holder")
    add("owners", "tin_bad_check_digit", True, st == "bad_check_digit", o, "owner_id",
        "TIN has the right shape but a wrong check digit (likely a typing error)")
    add("owners", "birth_date_missing", True, ~dob_ok, o, "owner_id", "Individual without a date of birth")
    add("owners", "address_not_a_residence", True, signed.notna() & ~reasonable, o, "owner_id",
        "Address on file is in a country the user didn't declare as a tax residence: the self-certification fails the "
        "reasonableness check against KYC and has to be confirmed or collected again")
    add("owners", "tin_unchecked_country", False, st == "unchecked", o, "owner_id",
        "TIN from a country this desk has no format rule for; checked by a person")
    add("owners", "self_cert_review_due", False, signed.notna() & (signed < today - pd.DateOffset(years=SELF_CERT_REVIEW_YEARS)),
        o, "owner_id", f"Self-certification signed more than {SELF_CERT_REVIEW_YEARS} years ago: worth a review, not invalid")
    add("owners", "owner_type_unmapped", True, ~o.owner_type.isin(["INDIVIDUAL", "ENTITY"]), o, "owner_id",
        "User type code with no model value")

    # entities and their controlling persons
    passive = ent & (o.entity_type == "PASSIVE")
    add("owners", "entity_unclassified", True, ent & ~o.entity_type.isin(["ACTIVE", "PASSIVE", "EXCLUDED"]), o, "owner_id",
        "Entity without a classification (active, passive or excluded)")
    with_cp = set(cp.entity_id)
    add("owners", "passive_entity_without_controlling_persons", True, passive & ~o.owner_id.isin(with_cp), o, "owner_id",
        "Passive entity with no controlling persons on file; they are the ones reported")
    cp_st = pd.Series([tin_status(x, r, "INDIVIDUAL", "") for x, r in zip(cp.cp_tins, cp.cp_residences, strict=True)],
                      index=cp.index)
    cp_bad = ~cp.cp_residences.str.match(mapping.COUNTRIES) | ~cp_st.isin(["ok", "unchecked"]) | _iso(cp.cp_birth_date).isna()
    add("controlling_persons", "controlling_person_incomplete", True, cp_bad, cp, "entity_id",
        "Controlling person without a valid residence, TIN or date of birth")

    # assets
    add("assets", "asset_unclassified", True, ~a.asset_class.isin(["CRYPTO_ASSET", "STABLECOIN", "SPECIFIED_EMONEY"]), a,
        "asset_code", "Asset without a classification; it decides whether the asset is reported at all, so it is "
                      "settled before the first load")

    # transactions
    known = t.owner_id.isin(set(o.owner_id))
    add("transactions", "tx_unknown_owner", True, ~known, t, "tx_id", "Transaction whose user isn't in the user file")
    dmy = t.tx_date.str.match(mapping.DMY_DATE)
    add("transactions", "tx_date_day_month_format", True, dmy, t, "tx_id",
        "Date in DD/MM/YYYY (a legacy batch); ambiguous when the day is 12 or less, so it is fixed at the source")
    when = _iso(t.tx_date)
    lo, hi = (pd.Timestamp(x, tz="UTC") for x in REPORTING_PERIOD)
    outside = when.notna() & ((when < lo) | (when > hi + pd.Timedelta(days=1)))
    add("transactions", "tx_outside_period", True, outside, t, "tx_id", "Date outside the 2026 reporting year")
    value = pd.to_numeric(t.fiat_value, errors="coerce")
    add("transactions", "tx_no_fiat_value", True, value.isna(), t, "tx_id", "No fiat value")
    add("transactions", "tx_bad_currency", True, ~t.fiat_currency.str.match(mapping.CURRENCY), t, "tx_id",
        "Fiat currency missing or not an ISO 4217 code")
    dup = t.tx_id.duplicated(keep="first")
    add("transactions", "tx_duplicate_id", True, dup, t, "tx_id", "Same transaction ID sent twice")
    add("transactions", "tx_type_unmapped", True, ~t.tx_type.isin(TX_TYPES), t, "tx_id",
        "Transaction type code with no CARF category")
    usd = value * t.fiat_currency.map(USD_PER).fillna(1.0)
    small = (t.tx_type == "RETAIL_PAYMENT") & (usd <= RETAIL_PAYMENT_MIN_USD)
    add("transactions", "retail_payment_below_threshold", True, small, t, "tx_id",
        f"Coded as a reportable retail payment but worth USD {RETAIL_PAYMENT_MIN_USD:,} or less: it is a transfer out, "
        "and the code needs fixing")
    add("transactions", "tx_unknown_asset", True, ~t.asset_code.isin(set(a.asset_code)), t, "tx_id", "Asset not in the asset file")

    pct = lambda ok, n: round(100 * float(ok) / n, 2) if n else 100.0  # noqa: E731
    metrics = {
        "owners": len(o), "entities": int(ent.sum()), "controlling_persons": len(cp), "assets": len(a), "transactions": len(t),
        "owners_valid_self_cert_pct": pct((valid & reasonable).sum(), len(o)),
        "owners_tin_ok_or_reason_pct": pct(tin_ok.sum(), len(o)),
        "passive_entities_complete_pct": pct((passive & o.owner_id.isin(with_cp)).sum(), int(passive.sum())),
        "tx_with_known_owner_pct": pct(known.sum(), len(t)),
        "assets_classified_pct": pct(a.asset_class.isin(["CRYPTO_ASSET", "STABLECOIN", "SPECIFIED_EMONEY"]).sum(), len(a)),
        "tx_value_and_date_ok_pct": pct((~(value.isna() | dmy | outside | when.isna())).sum(), len(t)),
        "blocking_findings": sum(1 for x in f if x.blocking),
    }
    return f, metrics


def run(cid: str) -> dict:
    """Readiness on the current mapping. If the validator refuses it, nothing is computed until a person corrects it."""
    m, source = mapping.current(cid)
    v = mapping.validate(cid, m)
    if not v["ok"]:
        return {"client": cid, "mapping": source, "blocked_by_mapping": v["errors"], "findings": [], "metrics": None}
    findings, metrics = check(cid, mapping.apply(cid, m))
    return {"client": cid, "mapping": source, "mapping_confirmed_by": m.get("confirmed_by"), "blocked_by_mapping": [],
            "findings": [x.as_dict() for x in findings], "metrics": metrics}
