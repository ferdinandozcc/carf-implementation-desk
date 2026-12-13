"""Map a client's own columns and codes to the data model. A planner proposes, code validates, a person confirms.

The slow part of an implementation is rarely the API call. It is agreeing what each of the client's columns means.
The proposal comes from the offline planner (header words and what the values look like) or from Claude; either way
the same validator checks it, and the mapping is used for go-live only once a named person has confirmed it.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime

import pandas as pd

from . import data
from .model import ENUMS, TABLES

COUNTRY = re.compile(r"^[A-Z]{2}$")
COUNTRIES = re.compile(r"^[A-Z]{2}(;[A-Z]{2})*$")
CURRENCY = re.compile(r"^[A-Z]{3}$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
DMY_DATE = re.compile(r"^\d{2}/\d{2}/\d{4}")
NUMBER = re.compile(r"^-?\d+(\.\d+)?$")

# Words that point at a field in a header, in English, Spanish and Italian. Values decide as much as names do.
HINTS = {
    "owner_id": ["user", "customer", "client", "cliente", "ref", "no", "id"],
    "owner_type": ["kind", "type", "category", "tipo_titular", "tipo_soggetto"],
    "entity_type": ["entity", "class", "status", "clase_entidad", "classificazione"],
    "full_name": ["name", "legal", "nombre", "denominazione"],
    "address_country": ["addr", "address", "domicilio", "indirizzo", "country", "pais", "paese"],
    "tax_residences": ["tax", "residency", "residence", "resid", "residencia_fiscal", "residenza_fiscale"],
    "tins": ["tin", "tax_id", "tax_number", "nif", "codice_fiscale"],
    "no_tin_reason": ["no_tin", "notin", "reason", "exemption", "missing", "motivo"],
    "birth_date": ["dob", "birth", "nacimiento", "nascita"],
    "self_cert_signed_on": ["cert", "selfcert", "certification", "autocertific"],
    "entity_id": ["user", "customer", "client", "cliente", "ref", "no", "id"],
    "cp_name": ["name", "nombre", "titolare", "ubo", "controller", "person"],
    "cp_residences": ["residen", "tax_country", "tax_residency"],
    "cp_tins": ["tin", "tax_id", "tax_number", "nif"],
    "cp_birth_date": ["dob", "birth", "nacimiento", "nascita"],
    "asset_code": ["coin", "token", "instrument", "asset", "cripto"],
    "asset_name": ["coinname", "token_name", "instrument_name", "name", "nombre", "descrizione"],
    "asset_class": ["class", "category", "type", "tipo", "tipologia"],
    "tx_id": ["trade", "movement", "order", "operacion", "movimento", "tx", "ref", "id"],
    "tx_date": ["executed", "booked", "settlement", "fecha", "data", "date", "at", "on"],
    "tx_type": ["side", "movement", "kind", "type", "tipo_operacion", "causale"],
    "units": ["qty", "quantity", "amount", "units", "unidades", "quantita"],
    "fiat_value": ["value", "eur", "gross", "equivalent", "importe", "controvalore"],
    "fiat_currency": ["ccy", "currency", "fiat", "divisa", "valuta"],
}
# Columns that hold a country but are not tax residence. The classic mapping mistake in CARF due diligence.
NOT_RESIDENCE = re.compile(r"national|citizen|passport|nacionalidad|cittadinanza", re.I)
RESIDENCE_FIELDS = ("tax_residences", "cp_residences")

VALUE_HINTS = {
    "owner_type": {"INDIVIDUAL": ["retail", "p", "natural", "individual", "person", "fisica"],
                   "ENTITY": ["corporate", "l", "legal", "entity", "company", "juridica", "giuridica"]},
    "entity_type": {"ACTIVE": ["active", "activa", "attiva"], "PASSIVE": ["passive", "pasiva", "passiva"],
                    "EXCLUDED": ["excluded", "excluida", "esclusa"]},
    "asset_class": {"CRYPTO_ASSET": ["crypto", "coin", "cripto"], "STABLECOIN": ["stable", "estable"],
                    "SPECIFIED_EMONEY": ["emoney", "emt", "electronic", "electronico", "elettronica"]},
    "tx_type": {"ACQUISITION_FIAT": ["buy", "onramp", "with_fiat", "compra", "acquisto"],
                "DISPOSAL_FIAT": ["sell", "offramp", "for_fiat", "venta", "vendita"],
                "ACQUISITION_CRYPTO": ["swap_in", "swap_to", "convert_in", "permuta_entrada", "scambio_entrata"],
                "DISPOSAL_CRYPTO": ["swap_out", "swap_from", "convert_out", "permuta_salida", "scambio_uscita"],
                "TRANSFER_IN": ["deposit", "receive", "transfer_in", "deposito", "trasferimento_entrata"],
                "TRANSFER_OUT": ["withdrawal", "send", "transfer_out", "retirada", "trasferimento_uscita"],
                "RETAIL_PAYMENT": ["merchant", "payment", "pago", "pagamento"]},
}


def profile_column(s: pd.Series) -> dict:
    """What a column's values look like, over the whole column: a legacy batch can sit at the end of a file."""
    v = s[s != ""]
    n = max(len(v), 1)
    share = lambda rx: round(float(v.str.match(rx).sum()) / n, 3)  # noqa: E731
    return {"filled": round(len(v) / max(len(s), 1), 3), "country": share(COUNTRY), "countries": share(COUNTRIES),
            "currency": share(CURRENCY), "iso_date": share(ISO_DATE), "dmy_date": share(DMY_DATE), "number": share(NUMBER),
            "distinct": int(v.nunique()), "n": len(v), "samples": [str(x) for x in v.drop_duplicates().head(5)]}


def _fits(field: dict, p: dict) -> float:
    t = field["type"]
    if t == "country":
        return p["country"]
    if t == "countries":
        return p["countries"]
    if t == "currency":
        return p["currency"] if p["distinct"] <= 5 else 0.0
    if t == "date":
        return p["iso_date"] + p["dmy_date"]
    if t in ("number", "int"):
        return p["number"]
    if t == "enum":
        return 1.0 if 0 < p["distinct"] <= 12 and p["countries"] < 0.5 else 0.2
    if t == "tins":
        return 0.9 if p["distinct"] >= max(5, 0.8 * p["n"]) and p["filled"] > 0.5 else 0.1
    if t == "id":
        return 1.0 if p["distinct"] >= 5 else 0.3
    return 0.6 if p["number"] < 0.2 and p["countries"] < 0.5 else 0.1


def _tokens(h: str) -> str:
    return re.sub(r"[^a-z_]", "", re.sub(r"(?<=[a-z])(?=[A-Z])", "_", h).lower())


def offline_propose(cid: str) -> dict:
    """Header words plus value shapes. No model. Good on clear headers, weak on traps, which is why it is validated."""
    raw = data.raw(cid)
    out = {"client": cid, "planner": "offline", "columns": {}, "values": {}}
    for table, fields in TABLES.items():
        df = raw[table]
        profiles = {c: profile_column(df[c]) for c in df.columns}
        used: set[str] = set()
        cols = {}
        for target, f in fields.items():
            best, score, why = None, 0.0, ""
            for c, p in profiles.items():
                if c in used:
                    continue
                words = _tokens(c)
                name = max((len(h) / max(len(words), 1) for h in HINTS.get(target, []) if h in words), default=0)
                s = 0.6 * min(name * 2, 1) + 0.4 * _fits(f, p)
                if s > score:
                    best, score, why = c, s, f"header '{c}' and values like {p['samples'][:2]}"
            if best and score >= 0.45:
                cols[target] = {"source": best, "confidence": round(score, 2), "reason": why}
                used.add(best)
        out["columns"][table] = cols
    out["values"] = _offline_values(cid, out["columns"])
    return out


def _offline_values(cid: str, cols: dict) -> dict:
    raw = data.raw(cid)
    res = {}
    for table, field in ENUMS:
        src = cols.get(table, {}).get(field, {}).get("source")
        if not src:
            continue
        m = {}
        for code in sorted(set(raw[table][src]) - {""}):
            low = code.lower()
            # the longest matching word wins: "persona_juridica" says entity more than "person" says individual
            score = {t: max((len(w) for w in words if low == w or (len(w) > 2 and w in low)), default=0)
                     for t, words in VALUE_HINTS[field].items()}
            best = max(score.values())
            top = [t for t, v in score.items() if v == best]
            if best and len(top) == 1:
                m[code] = top[0]
        res[field] = m
    return res


def validate(cid: str, proposal: dict) -> dict:
    """What would make this mapping wrong. Errors block confirmation; warnings need a person to look."""
    raw = data.raw(cid)
    errors, warnings = [], []
    for table, fields in TABLES.items():
        cols = proposal.get("columns", {}).get(table, {})
        df = raw[table]
        seen: dict[str, str] = {}
        for target, m in cols.items():
            src = m.get("source")
            if target not in fields:
                errors.append(f"{table}.{target} is not a field of the model")
                continue
            if src not in df.columns:
                errors.append(f"{table}.{target} points at '{src}', which isn't a column in the client's file")
                continue
            if src in seen:
                errors.append(f"'{src}' is mapped twice ({seen[src]} and {target})")
            seen[src] = target
            p = profile_column(df[src])
            if len(df) and _fits(fields[target], p) < 0.5:
                errors.append(f"{table}.{target} <- '{src}': values {p['samples'][:3]} don't look like {fields[target]['type']}")
            if (target in RESIDENCE_FIELDS or target == "address_country") and NOT_RESIDENCE.search(src):
                errors.append(f"{table}.{target} <- '{src}': nationality or passport is not tax residence; a person must choose")
            if target in RESIDENCE_FIELDS and "tax" not in src.lower() and "fiscal" not in src.lower():
                rival = [c for c in df.columns if c != src and ("tax" in c.lower() or "fiscal" in c.lower())
                         and profile_column(df[c])["countries"] > .9]
                if rival:
                    errors.append(f"{table}.{target} <- '{src}', but '{rival[0]}' also holds countries and says tax; "
                                  "a person must choose")
            if fields[target]["type"] == "date" and p["dmy_date"] > 0:
                warnings.append(f"{table}.{target} <- '{src}': {p['dmy_date']:.0%} of dates are DD/MM/YYYY")
        for target, f in fields.items():
            if f["required"] and target not in cols:
                errors.append(f"{table}.{target} is required and not mapped")
    for table, field in ENUMS:
        src = proposal.get("columns", {}).get(table, {}).get(field, {}).get("source")
        if src in raw[table].columns:
            codes = set(raw[table][src]) - {""}
            vm = proposal.get("values", {}).get(field, {})
            missing = sorted(codes - set(vm))
            if missing:
                errors.append(f"{field}: client codes {missing} have no model value")
            bad = sorted({v for v in vm.values() if v not in TABLES[table][field]["values"]})
            if bad:
                errors.append(f"{field}: {bad} are not model values")
    return {"errors": errors, "warnings": warnings, "ok": not errors}


def fingerprint(cid: str) -> str:
    """Headers of the client's files. If the client sends a new layout, the confirmation lapses."""
    raw = data.raw(cid)
    sig = {t: list(raw[t].columns) for t in TABLES}
    return hashlib.sha256(json.dumps(sig, sort_keys=True).encode()).hexdigest()[:12]


def save_proposal(cid: str, proposal: dict) -> dict:
    proposal = {**proposal, "fingerprint": fingerprint(cid), "validation": validate(cid, proposal),
                "proposed_at": datetime.now(UTC).isoformat(timespec="seconds")}
    (data.home(cid) / "mapping.proposed.json").write_text(json.dumps(proposal, indent=1), encoding="utf-8")
    return proposal


def load(cid: str, which: str = "confirmed") -> dict | None:
    p = data.home(cid) / f"mapping.{which}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def confirm(cid: str, who: str) -> dict:
    """A named person accepts the proposal. Refused if it has errors or the client's files changed since."""
    prop = load(cid, "proposed")
    if not prop:
        raise SystemExit(f"No proposal for {cid}. Run: python -m desk map {cid}")
    if not who or "," not in who:
        raise SystemExit('Say who confirms, as "Name, role".')
    if prop["fingerprint"] != fingerprint(cid):
        raise SystemExit("The client's files changed since this proposal. Propose again before confirming.")
    v = validate(cid, prop)
    if not v["ok"]:
        raise SystemExit("Refused, the proposal has errors:\n- " + "\n- ".join(v["errors"]))
    done = {**prop, "confirmed_by": who, "confirmed_at": datetime.now(UTC).isoformat(timespec="seconds")}
    (data.home(cid) / "mapping.confirmed.json").write_text(json.dumps(done, indent=1), encoding="utf-8")
    return done


def current(cid: str) -> tuple[dict, str]:
    """The mapping the desk works from: confirmed (if the layout hasn't changed), else the saved proposal, else offline."""
    m = load(cid, "confirmed")
    if m and m.get("fingerprint") == fingerprint(cid):
        return m, "confirmed"
    p = load(cid, "proposed")
    return (p, "proposed") if p else (offline_propose(cid), "proposed")


def apply(cid: str, mapping: dict) -> dict[str, pd.DataFrame]:
    """The client's files in the model's columns and codes."""
    raw = data.raw(cid)
    out = {}
    for table, fields in TABLES.items():
        cols = mapping["columns"].get(table, {})
        df = pd.DataFrame({t: raw[table][m["source"]] for t, m in cols.items() if m["source"] in raw[table].columns})
        for t in fields:
            if t not in df.columns:
                df[t] = ""
        out[table] = df[list(fields)]
    for table, field in ENUMS:
        vm = mapping.get("values", {}).get(field, {})
        out[table][field] = out[table][field].map(lambda x, vm=vm: vm.get(x, x))
    return out
