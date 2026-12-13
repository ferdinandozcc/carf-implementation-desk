"""The target data model: what a reporting platform needs from a crypto-asset service provider for CARF and DAC8.

Field names are this repo's own. What they hold follows the public OECD CARF rules and XML schema user guide: who the
user is (name, address, user ID, every tax residence with its TIN, birth date for individuals), the entity's
classification and, for passive entities, its controlling persons, the crypto-assets and how each is classified, and
each transaction by category, asset and fiat value.

Not modelled here: deciding which residences are reportable for a given filer, and aggregating transactions per user,
asset and category for the report. A reporting platform does both; this desk prepares the data they start from.
"""
from __future__ import annotations

SEP = ";"   # several tax residences, and their TINs, travel in one cell in the same order

OWNER_FIELDS = {
    "owner_id":            {"type": "id",      "required": True,  "doc": "The client's own user ID"},
    "owner_type":          {"type": "enum",    "required": True,  "values": ["INDIVIDUAL", "ENTITY"], "doc": "Individual or entity"},
    "entity_type":         {"type": "enum",    "required": False, "values": ["ACTIVE", "PASSIVE", "EXCLUDED"],
                            "doc": "For entities: active, passive (controlling persons are reported) or excluded"},
    "full_name":           {"type": "text",    "required": True,  "doc": "Name of the individual or entity"},
    "address_country":     {"type": "country", "required": True,  "doc": "Country of the residence address on file (KYC)"},
    "tax_residences":      {"type": "countries", "required": True, "doc": "Every tax residence from the self-certification"},
    "tins":                {"type": "tins",    "required": False, "doc": "One TIN per tax residence, same order"},
    "no_tin_reason":       {"type": "enum",    "required": False, "values": ["NOT_ISSUED", "NOT_REQUIRED"],
                            "doc": "Why there is no TIN, when there isn't one"},
    "birth_date":          {"type": "date",    "required": False, "doc": "Date of birth, required for individuals"},
    "self_cert_signed_on": {"type": "date",    "required": True,  "doc": "Date the self-certification was signed"},
}

CP_FIELDS = {
    "entity_id":      {"type": "id",        "required": True,  "doc": "The entity the person controls"},
    "cp_name":        {"type": "text",      "required": True,  "doc": "Name of the controlling person"},
    "cp_residences":  {"type": "countries", "required": True,  "doc": "Tax residences of the controlling person"},
    "cp_tins":        {"type": "tins",      "required": False, "doc": "One TIN per residence"},
    "cp_birth_date":  {"type": "date",      "required": True,  "doc": "Date of birth"},
}

ASSET_FIELDS = {
    "asset_code":  {"type": "id",   "required": True, "doc": "Ticker or code the client uses"},
    "asset_name":  {"type": "text", "required": True, "doc": "Full name of the crypto-asset"},
    "asset_class": {"type": "enum", "required": True, "values": ["CRYPTO_ASSET", "STABLECOIN", "SPECIFIED_EMONEY"],
                    "doc": "How the asset is treated; specified electronic money products fall outside CARF"},
}

TX_TYPES = ["ACQUISITION_FIAT", "DISPOSAL_FIAT", "ACQUISITION_CRYPTO", "DISPOSAL_CRYPTO", "TRANSFER_IN", "TRANSFER_OUT",
            "RETAIL_PAYMENT"]
TX_FIELDS = {
    "tx_id":         {"type": "id",     "required": True, "doc": "The client's transaction ID"},
    "owner_id":      {"type": "id",     "required": True, "doc": "The user the transaction belongs to"},
    "tx_date":       {"type": "date",   "required": True, "doc": "When it happened (ISO 8601)"},
    "tx_type":       {"type": "enum",   "required": True, "values": TX_TYPES,
                      "doc": "Acquisition or disposal against fiat or another crypto-asset, a transfer in or out, or a "
                             "reportable retail payment (to a merchant, above USD 50,000)"},
    "asset_code":    {"type": "id",     "required": True, "doc": "Crypto-asset of the transaction"},
    "units":         {"type": "number", "required": True, "doc": "Units of the crypto-asset"},
    "fiat_value":    {"type": "number", "required": True, "doc": "Fair market value in fiat"},
    "fiat_currency": {"type": "currency", "required": True, "doc": "ISO 4217 code of the fiat value"},
}

TABLES = {"owners": OWNER_FIELDS, "controlling_persons": CP_FIELDS, "assets": ASSET_FIELDS, "transactions": TX_FIELDS}
ENUMS = [("owners", "owner_type"), ("owners", "entity_type"), ("assets", "asset_class"), ("transactions", "tx_type")]

REPORTING_PERIOD = ("2026-01-01", "2026-12-31")   # the first CARF and DAC8 reporting year
SELF_CERT_REVIEW_YEARS = 3                        # this desk's review prompt, not a CARF expiry
RETAIL_PAYMENT_MIN_USD = 50_000                   # CARF: reportable retail payment transactions exceed USD 50,000
USD_PER = {"EUR": 1.08, "GBP": 1.27, "USD": 1.0}  # planning rates for the threshold check, an assumption
