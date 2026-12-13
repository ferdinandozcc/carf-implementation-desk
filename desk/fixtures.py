"""Three fictional clients, each sending data in its own format, each with the defects real implementations hit.
Plus two small evaluation layouts with Spanish and Italian headers, used only by the mapping evals.

  python -m desk.fixtures      (rewrites clients/*/raw and evals/cases/*/raw from a fixed seed)

The clients, people and numbers are invented. Each client's plan, stakeholders and decisions are in its profile.yaml,
written by hand.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import tin as tins
from .model import SEP

ROOT = Path(__file__).resolve().parent.parent
FIRST = ["Lucia", "Marco", "Anna", "Pieter", "Sofia", "Jan", "Claire", "Tomás", "Elena", "Lukas", "Inés", "Sam", "Noor",
         "Giulia", "Hugo", "Maya", "Joris", "Carmen", "Felix", "Ana"]
LAST = ["Moreno", "Visser", "Rossi", "Schmidt", "Dubois", "Borg", "Silva", "Martín", "Bakker", "Ferri", "Weber", "Camilleri",
        "Costa", "Navarro", "Jansen", "Lefèvre", "Grech", "Bianchi", "Hoffmann", "Ramos"]
CORP = ["Atlas", "Meridian", "Corvo", "Lumen", "Harbor", "Vela", "Quarry", "Solstice", "Pike", "Orchard"]
ASSETS = [("BTC", "Bitcoin", "CRYPTO_ASSET"), ("ETH", "Ether", "CRYPTO_ASSET"), ("SOL", "Solana", "CRYPTO_ASSET"),
          ("USDC", "USD Coin", "STABLECOIN"), ("USDT", "Tether USD", "STABLECOIN"),
          ("EURE", "Euro e-money token", "SPECIFIED_EMONEY"), ("ADA", "Cardano", "CRYPTO_ASSET"),
          ("DOT", "Polkadot", "CRYPTO_ASSET"), ("LINK", "Chainlink", "CRYPTO_ASSET"), ("XRP", "XRP", "CRYPTO_ASSET")]
PRICE_EUR = {"BTC": 52000, "ETH": 2600, "SOL": 120, "USDC": 0.92, "USDT": 0.92, "EURE": 1.0, "ADA": 0.4, "DOT": 5.5,
             "LINK": 12, "XRP": 0.5}
FX = {"EUR": 1.0, "GBP": 0.85}
TX_KEYS = ["ACQUISITION_FIAT", "DISPOSAL_FIAT", "ACQUISITION_CRYPTO", "DISPOSAL_CRYPTO", "TRANSFER_IN", "TRANSFER_OUT",
           "RETAIL_PAYMENT"]


def _codes(*names: str) -> dict:
    return dict(zip(TX_KEYS, names, strict=True))


CLIENTS = {
    "northbridge": {
        "name": "Northbridge Exchange", "home": "GB", "currency": "GBP", "owners": 1500, "txs": 12000,
        "residence_mix": {"GB": .55, "ES": .1, "NL": .1, "DE": .1, "FR": .05, "IT": .05, "PT": .05},
        "headers": {
            "owners": {"owner_id": "UserRef", "owner_type": "AcctKind", "entity_type": "EntityClass", "full_name": "LegalName",
                       "address_country": "AddrCountry", "tax_residences": "TaxResidency", "tins": "TaxIdNumber",
                       "no_tin_reason": "NoTinCode", "birth_date": "DOB", "self_cert_signed_on": "SelfCertDate",
                       "_trap": "Nationality"},
            "controlling_persons": {"entity_id": "UserRef", "cp_name": "UBOName", "cp_residences": "UBOTaxResidency",
                                    "cp_tins": "UBOTaxId", "cp_birth_date": "UBODOB"},
            "transactions": {"tx_id": "TradeId", "owner_id": "UserRef", "tx_date": "ExecutedAt", "tx_type": "Side",
                             "asset_code": "Coin", "units": "Qty", "fiat_value": "Value", "fiat_currency": "Ccy"},
            "assets": {"asset_code": "Coin", "asset_name": "CoinName", "asset_class": "Class"}},
        "values": {"owner_type": {"INDIVIDUAL": "Retail", "ENTITY": "Corporate"},
                   "entity_type": {"ACTIVE": "Active", "PASSIVE": "Passive", "EXCLUDED": "Excluded"},
                   "asset_class": {"CRYPTO_ASSET": "CRYPTO", "STABLECOIN": "STABLE", "SPECIFIED_EMONEY": "EMONEY"},
                   "tx_type": _codes("BUY_WITH_FIAT", "SELL_FOR_FIAT", "SWAP_IN", "SWAP_OUT", "DEPOSIT", "WITHDRAWAL",
                                     "MERCHANT_PAY")},
        "card_spend": True,
        "defects": {"legacy_dates": .07, "class_blank": ["EURE", "LINK"], "no_self_cert": .006, "bad_tin": .004,
                    "no_tin_no_reason": .003, "orphans": 0, "no_value": .001, "dupes": 0, "passive_no_cp": .2,
                    "unreasonable": .012, "no_dob": .002, "small_retail": 0},
    },
    "valdora": {
        "name": "Valdora Wallet", "home": "LU", "currency": "EUR", "owners": 900, "txs": 5000,
        "residence_mix": {"LU": .3, "DE": .25, "FR": .2, "NL": .1, "IT": .1, "ES": .05},
        "headers": {
            "owners": {"owner_id": "customer_id", "owner_type": "customer_type", "entity_type": "entity_status",
                       "full_name": "name", "address_country": "country", "tax_residences": "residence_for_tax",
                       "tins": "tax_number", "no_tin_reason": "tin_missing_reason", "birth_date": "dob",
                       "self_cert_signed_on": "certification_date", "_trap": "citizenship"},
            "controlling_persons": {"entity_id": "customer_id", "cp_name": "person_name", "cp_residences": "person_tax_residence",
                                    "cp_tins": "person_tax_number", "cp_birth_date": "person_dob"},
            "transactions": {"tx_id": "movement_id", "owner_id": "customer_id", "tx_date": "booked_on", "tx_type": "movement",
                             "asset_code": "token", "units": "amount", "fiat_value": "fiat_equivalent", "fiat_currency": "fiat"},
            "assets": {"asset_code": "token", "asset_name": "token_name", "asset_class": "category"}},
        "values": {"owner_type": {"INDIVIDUAL": "P", "ENTITY": "L"},
                   "entity_type": {"ACTIVE": "active_nfe", "PASSIVE": "passive_nfe", "EXCLUDED": "excluded"},
                   "asset_class": {"CRYPTO_ASSET": "crypto", "STABLECOIN": "stablecoin", "SPECIFIED_EMONEY": "emoney"},
                   "tx_type": _codes("onramp", "offramp", "swap_to", "swap_from", "receive", "send", "merchant")},
        "defects": {"legacy_dates": 0, "class_blank": [], "no_self_cert": .09, "bad_tin": .01, "no_tin_no_reason": .05,
                    "orphans": 0, "no_value": .002, "dupes": 0, "passive_no_cp": .6, "unreasonable": .02, "no_dob": .01,
                    "small_retail": 0},
    },
    "kestrel": {
        "name": "Kestrel Brokerage", "home": "MT", "currency": "EUR", "owners": 700, "txs": 4000,
        "residence_mix": {"MT": .35, "IT": .2, "ES": .2, "NL": .15, "DE": .1},
        "headers": {
            "owners": {"owner_id": "client_no", "owner_type": "client_category", "entity_type": "crs_carf_class",
                       "full_name": "client_name", "address_country": "residence_address_country", "tax_residences": "tax_country",
                       "tins": "tin", "no_tin_reason": "tin_exemption", "birth_date": "date_of_birth",
                       "self_cert_signed_on": "crs_carf_cert_date", "_trap": "passport_country"},
            "controlling_persons": {"entity_id": "client_no", "cp_name": "controller_name",
                                    "cp_residences": "controller_tax_country", "cp_tins": "controller_tin",
                                    "cp_birth_date": "controller_dob"},
            "transactions": {"tx_id": "order_ref", "owner_id": "client_no", "tx_date": "settlement_date", "tx_type": "order_kind",
                             "asset_code": "instrument", "units": "quantity", "fiat_value": "gross_amount",
                             "fiat_currency": "currency"},
            "assets": {"asset_code": "instrument", "asset_name": "instrument_name", "asset_class": "instrument_type"}},
        "values": {"owner_type": {"INDIVIDUAL": "NATURAL", "ENTITY": "LEGAL"},
                   "entity_type": {"ACTIVE": "ACTIVE_NFE", "PASSIVE": "PASSIVE_NFE", "EXCLUDED": "EXCLUDED"},
                   "asset_class": {"CRYPTO_ASSET": "COIN", "STABLECOIN": "STABLE", "SPECIFIED_EMONEY": "EMT"},
                   "tx_type": _codes("BUY", "SELL", "CONVERT_IN", "CONVERT_OUT", "TRANSFER_IN", "TRANSFER_OUT", "PAYMENT")},
        "closed_accounts": True,
        "defects": {"legacy_dates": 0, "class_blank": [], "no_self_cert": .01, "bad_tin": .04, "no_tin_no_reason": .004,
                    "orphans": .016, "no_value": .015, "dupes": .004, "passive_no_cp": .1, "unreasonable": .01,
                    "no_dob": .004, "small_retail": 1.0},
    },
}

# Two layouts used only by the evals: the same model, headers in Spanish and Italian, two residences in more cells.
_CLEAN = {"legacy_dates": 0, "class_blank": [], "no_self_cert": .02, "bad_tin": .01, "no_tin_no_reason": .01, "orphans": 0,
          "no_value": 0, "dupes": 0, "passive_no_cp": .1, "unreasonable": .01, "no_dob": 0, "small_retail": 0}
EVAL_CASES = {
    "eval_es": {
        "name": "Caso de evaluación ES", "home": "ES", "currency": "EUR", "owners": 200, "txs": 600, "dual": .15,
        "residence_mix": {"ES": .6, "PT": .15, "FR": .15, "IT": .1}, "defects": _CLEAN,
        "headers": {
            "owners": {"owner_id": "id_cliente", "owner_type": "tipo_titular", "entity_type": "clase_entidad",
                       "full_name": "nombre_razon_social", "address_country": "pais_domicilio",
                       "tax_residences": "residencia_fiscal", "tins": "nif_extranjero", "no_tin_reason": "motivo_sin_nif",
                       "birth_date": "fecha_nacimiento", "self_cert_signed_on": "fecha_autocertificacion",
                       "_trap": "nacionalidad"},
            "controlling_persons": {"entity_id": "id_cliente", "cp_name": "nombre_titular_real",
                                    "cp_residences": "residencia_fiscal_titular_real", "cp_tins": "nif_titular_real",
                                    "cp_birth_date": "fecha_nacimiento_titular_real"},
            "transactions": {"tx_id": "id_operacion", "owner_id": "id_cliente", "tx_date": "fecha_operacion",
                             "tx_type": "tipo_operacion", "asset_code": "criptoactivo", "units": "unidades",
                             "fiat_value": "importe", "fiat_currency": "divisa"},
            "assets": {"asset_code": "criptoactivo", "asset_name": "nombre_criptoactivo", "asset_class": "tipo_activo"}},
        "values": {"owner_type": {"INDIVIDUAL": "PERSONA_FISICA", "ENTITY": "PERSONA_JURIDICA"},
                   "entity_type": {"ACTIVE": "ENF_ACTIVA", "PASSIVE": "ENF_PASIVA", "EXCLUDED": "EXCLUIDA"},
                   "asset_class": {"CRYPTO_ASSET": "CRIPTO", "STABLECOIN": "ESTABLE", "SPECIFIED_EMONEY": "DINERO_ELECTRONICO"},
                   "tx_type": _codes("COMPRA_FIAT", "VENTA_FIAT", "PERMUTA_ENTRADA", "PERMUTA_SALIDA", "DEPOSITO", "RETIRADA",
                                     "PAGO_COMERCIO")}},
    "eval_it": {
        "name": "Caso di valutazione IT", "home": "IT", "currency": "EUR", "owners": 200, "txs": 600, "dual": .15,
        "residence_mix": {"IT": .6, "MT": .15, "DE": .15, "FR": .1}, "defects": _CLEAN,
        "headers": {
            "owners": {"owner_id": "codice_cliente", "owner_type": "tipo_soggetto", "entity_type": "classificazione_ente",
                       "full_name": "denominazione", "address_country": "paese_indirizzo", "tax_residences": "residenza_fiscale",
                       "tins": "codice_fiscale_estero", "no_tin_reason": "motivo_assenza_tin", "birth_date": "data_nascita",
                       "self_cert_signed_on": "data_autocertificazione", "_trap": "cittadinanza"},
            "controlling_persons": {"entity_id": "codice_cliente", "cp_name": "titolare_effettivo",
                                    "cp_residences": "residenza_fiscale_titolare", "cp_tins": "tin_titolare",
                                    "cp_birth_date": "data_nascita_titolare"},
            "transactions": {"tx_id": "id_movimento", "owner_id": "codice_cliente", "tx_date": "data_regolamento",
                             "tx_type": "causale", "asset_code": "cripto_attivita", "units": "quantita",
                             "fiat_value": "controvalore", "fiat_currency": "valuta"},
            "assets": {"asset_code": "cripto_attivita", "asset_name": "descrizione", "asset_class": "tipologia"}},
        "values": {"owner_type": {"INDIVIDUAL": "PERSONA_FISICA", "ENTITY": "PERSONA_GIURIDICA"},
                   "entity_type": {"ACTIVE": "ENF_ATTIVA", "PASSIVE": "ENF_PASSIVA", "EXCLUDED": "ESCLUSA"},
                   "asset_class": {"CRYPTO_ASSET": "CRIPTO", "STABLECOIN": "STABLECOIN", "SPECIFIED_EMONEY": "MONETA_ELETTRONICA"},
                   "tx_type": _codes("ACQUISTO_FIAT", "VENDITA_FIAT", "SCAMBIO_ENTRATA", "SCAMBIO_USCITA",
                                     "TRASFERIMENTO_ENTRATA", "TRASFERIMENTO_USCITA", "PAGAMENTO_ESERCENTE")}},
}


def truth(cid: str) -> dict:
    """The known layout of a client or eval case, for grading the mapping planner only."""
    c = CLIENTS.get(cid) or EVAL_CASES[cid]
    vals = {f: {code: model for model, code in m.items()} for f, m in c["values"].items()}
    if c.get("card_spend"):
        vals["tx_type"]["CARD_SPEND"] = "DISPOSAL_FIAT"
    return {"headers": c["headers"], "values": vals}


def _date(rng, start: str, days: int) -> str:
    return str((pd.Timestamp(start) + pd.Timedelta(days=int(rng.integers(0, days)))).date())


def _owners(c: dict, rng) -> tuple[pd.DataFrame, pd.DataFrame]:
    n, d = c["owners"], c["defects"]
    countries = list(c["residence_mix"])
    res = rng.choice(countries, n, p=list(c["residence_mix"].values()))
    rows, cps = [], []
    for i in range(n):
        ent = bool(rng.random() < 0.08)
        residences = [str(res[i])]
        if rng.random() < c.get("dual", .04):
            residences.append(str(rng.choice([x for x in countries if x != res[i]])))
        tin_list = [tins.make_valid(r, rng, ent) for r in residences]
        reason = ""
        u = rng.random()
        if u < d["bad_tin"]:
            t, r0 = tin_list[0], residences[0]
            if r0 == "ES" and not ent:
                t = t[:-1] + tins._ES_LETTERS[(tins._ES_LETTERS.index(t[-1]) + 1) % 23]
            elif r0 == "NL":
                t = t[:-1] + str((int(t[-1]) + 1) % 10)
            else:
                t = t[:-1]          # a digit lost in an export
            tin_list[0] = t
        elif u < d["bad_tin"] + d["no_tin_no_reason"]:
            tin_list = []
        elif u < d["bad_tin"] + d["no_tin_no_reason"] + 0.01:
            tin_list, reason = [], "NOT_ISSUED"
        signed = "" if rng.random() < d["no_self_cert"] else _date(rng, "2026-01-05", 330)
        if signed and rng.random() < 0.01:
            signed = _date(rng, "2021-03-01", 300)
        oid = f"{c['prefix']}{100000 + i}"
        etype = str(rng.choice(["ACTIVE", "PASSIVE", "EXCLUDED"], p=[.55, .4, .05])) if ent else ""
        others = [x for x in countries if x not in residences]
        addr = residences[0] if rng.random() > d["unreasonable"] or not others else str(rng.choice(others))
        rows.append({
            "owner_id": oid, "owner_type": "ENTITY" if ent else "INDIVIDUAL", "entity_type": etype,
            "full_name": f"{rng.choice(CORP)} {rng.choice(['Capital', 'Trading', 'Labs', 'Holdings'])} {i}" if ent
            else f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "address_country": addr, "tax_residences": SEP.join(residences), "tins": SEP.join(tin_list), "no_tin_reason": reason,
            "birth_date": "" if ent or rng.random() < d["no_dob"] else _date(rng, "1950-01-01", 18000),
            "self_cert_signed_on": signed,
            "_trap": residences[0] if rng.random() > 0.12 else str(rng.choice(countries)),
        })
        if etype == "PASSIVE" and rng.random() > d["passive_no_cp"]:
            for _ in range(int(rng.integers(1, 3))):
                r = str(rng.choice(countries))
                cps.append({"entity_id": oid, "cp_name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "cp_residences": r,
                            "cp_tins": tins.make_valid(r, rng) if rng.random() > .05 else "",
                            "cp_birth_date": _date(rng, "1950-01-01", 18000) if rng.random() > .03 else ""})
    return pd.DataFrame(rows), pd.DataFrame(cps, columns=["entity_id", "cp_name", "cp_residences", "cp_tins", "cp_birth_date"])


def _transactions(c: dict, owners: pd.DataFrame, rng) -> tuple[pd.DataFrame, pd.DataFrame]:
    n, d = c["txs"], c["defects"]
    p = np.array([.24, .27, .1, .1, .12, .12, .05])
    ids = owners.owner_id.to_numpy()
    closed = pd.DataFrame()
    rows = []
    for i in range(n):
        a = str(rng.choice([x[0] for x in ASSETS], p=[.3, .22, .08, .1, .1, .04, .05, .04, .04, .03]))
        kind = str(rng.choice(TX_KEYS, p=p))
        eur = float(rng.gamma(2, 400))
        if kind == "RETAIL_PAYMENT" and rng.random() > d["small_retail"]:
            eur = float(rng.uniform(52_000, 140_000))       # large merchant payments, above the CARF threshold
        units = round(eur / PRICE_EUR[a], 6)
        day = pd.Timestamp("2026-01-01") + pd.Timedelta(days=int(rng.integers(0, 340)), minutes=int(rng.integers(0, 1440)))
        rows.append({"tx_id": f"{c['prefix']}T{500000 + i}", "owner_id": str(rng.choice(ids)),
                     "tx_date": day.strftime("%Y-%m-%dT%H:%M:%SZ"), "tx_type": kind, "asset_code": a, "units": units,
                     "fiat_value": round(eur * FX[c["currency"]] * float(rng.normal(1, .03)), 2), "fiat_currency": c["currency"]})
    tx = pd.DataFrame(rows).astype({"fiat_value": object})
    if c.get("card_spend"):                                 # card spend, which is a disposal against fiat
        m = (tx.tx_type == "DISPOSAL_FIAT") & (rng.random(len(tx)) < .15)
        tx.loc[m, "tx_type"] = "CARD_SPEND"
    k = int(len(tx) * d["legacy_dates"])
    if k:   # a batch migrated from the old ledger keeps day/month/year
        idx = tx.index[-k:]   # trades from before the March 2026 migration, exported late from the old ledger
        old = [pd.Timestamp("2026-01-01") + pd.Timedelta(days=int(rng.integers(0, 58)), minutes=int(rng.integers(0, 1440)))
               for _ in idx]
        tx.loc[idx, "tx_date"] = [d.strftime("%d/%m/%Y %H:%M") for d in old]
    m = rng.random(len(tx)) < d["orphans"]
    if m.any():   # accounts closed during the year and left out of the user export
        gone = [f"{c['prefix']}2{int(x)}" for x in rng.integers(10000, 99999, 40)]
        tx.loc[m, "owner_id"] = rng.choice(gone, int(m.sum()))
        if c.get("closed_accounts"):
            used = sorted(set(tx.loc[m, "owner_id"]))
            last = pd.to_datetime(tx.loc[m].groupby("owner_id").tx_date.max(), utc=True)
            closed = pd.DataFrame({"account_ref": used,
                                   "closed_on": [str((last[u] + pd.Timedelta(days=int(rng.integers(1, 20)))).date()) for u in used],
                                   "reason": rng.choice(["client request", "dormant", "compliance exit"], len(used))})
    m = rng.random(len(tx)) < d["no_value"]
    tx.loc[m, "fiat_value"] = ""
    if d["dupes"]:
        tx = pd.concat([tx, tx.sample(frac=d["dupes"], random_state=1)], ignore_index=True)
    return tx, closed


def _write(cid: str, c: dict, base: Path) -> None:
    rng = np.random.default_rng(sum(map(ord, cid)))
    c = {**c, "prefix": cid[0].upper()}
    out = base / cid / "raw"
    out.mkdir(parents=True, exist_ok=True)
    owners, cps = _owners(c, rng)
    tx, closed = _transactions(c, owners, rng)
    assets = pd.DataFrame([{"asset_code": a, "asset_name": n, "asset_class": k} for a, n, k in ASSETS])
    assets.loc[assets.asset_code.isin(c["defects"]["class_blank"]), "asset_class"] = ""
    for field, table in (("owner_type", owners), ("entity_type", owners), ("asset_class", assets), ("tx_type", tx)):
        for k, v in c["values"][field].items():
            table.loc[table[field] == k, field] = v
    for table, df in (("owners", owners), ("controlling_persons", cps), ("transactions", tx), ("assets", assets)):
        df.rename(columns=c["headers"][table]).to_csv(out / f"{table}.csv", index=False)
    if len(closed):
        closed.to_csv(out / "closed_accounts.csv", index=False)


def build() -> None:
    for cid, c in CLIENTS.items():
        _write(cid, c, ROOT / "clients")
    for cid, c in EVAL_CASES.items():
        _write(cid, c, ROOT / "evals" / "cases")
        (ROOT / "evals" / "cases" / cid / "profile.yaml").write_text(
            yaml.safe_dump({"name": c["name"], "kind": "Evaluation layout", "home": c["home"]}, allow_unicode=True),
            encoding="utf-8")


if __name__ == "__main__":
    build()
