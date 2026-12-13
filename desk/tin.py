"""TIN format checks by issuing country and by whether the holder is a person or an entity.

Format only, like most foreign TIN checks: a TIN can pass here and still not exist. Spain and the Netherlands also get
their published check digit, which catches most typing errors. Patterns are simplified for the demo; a country without
a rule here is reported as unchecked, never as valid.
"""
from __future__ import annotations

import re

_ES_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"

INDIVIDUAL = {
    "ES": re.compile(r"^[0-9XYZ]\d{7}[A-Z]$"),                       # DNI / NIE
    "NL": re.compile(r"^\d{9}$"),                                    # BSN
    "DE": re.compile(r"^\d{11}$"),                                   # Steuer-IdNr
    "IT": re.compile(r"^[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]$"),   # codice fiscale
    "FR": re.compile(r"^[0-3]\d{12}$"),                              # numéro fiscal
    "GB": re.compile(r"^([A-CEGHJ-PR-TW-Z]{2}\d{6}[A-D]|\d{10})$"),  # National Insurance number, or UTR
    "LU": re.compile(r"^\d{13}$"),                                   # matricule
    "MT": re.compile(r"^\d{1,7}[MGAPLHBZ]$"),                         # ID card number
    "PT": re.compile(r"^\d{9}$"),                                    # NIF
}
ENTITY = {
    "ES": re.compile(r"^[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]$"),          # company NIF
    "NL": re.compile(r"^\d{9}$"),                                    # RSIN
    "DE": re.compile(r"^\d{10,13}$"),                                # Steuernummer
    "IT": re.compile(r"^\d{11}$"),                                   # partita IVA / codice fiscale numerico
    "FR": re.compile(r"^\d{9}$"),                                    # SIREN
    "GB": re.compile(r"^\d{10}$"),                                   # UTR
    "LU": re.compile(r"^\d{11,13}$"),                                # matricule
    "MT": re.compile(r"^\d{9}$"),                                    # tax registration number
    "PT": re.compile(r"^[5-9]\d{8}$"),                               # NIPC
}


def _es_ok(t: str) -> bool:
    if t[0] in "ABCDEFGHJNPQRSUVW":     # company NIF: shape only here
        return True
    n = t.replace("X", "0").replace("Y", "1").replace("Z", "2")
    return _ES_LETTERS[int(n[:8]) % 23] == t[-1]


def _nl_ok(t: str) -> bool:
    s = sum(int(d) * w for d, w in zip(t[:8], range(9, 1, -1), strict=True)) - int(t[8])
    return s % 11 == 0


CHECK_DIGIT = {"ES": _es_ok, "NL": _nl_ok}


def check(tin: str | None, country: str | None, owner_type: str = "INDIVIDUAL") -> str:
    """'ok', 'missing', 'unchecked' (no rule for that country), 'bad_format' or 'bad_check_digit'."""
    if not tin:
        return "missing"
    t = str(tin).strip().upper().replace(" ", "").replace("-", "")
    c = str(country or "").upper()
    rule = (ENTITY if owner_type == "ENTITY" else INDIVIDUAL).get(c)
    if rule is None:
        return "unchecked"
    if not rule.match(t):
        return "bad_format"
    fn = CHECK_DIGIT.get(c)
    return "ok" if fn is None or fn(t) else "bad_check_digit"


def make_valid(country: str, rng, entity: bool = False) -> str:
    """A TIN that passes this module's rules, for fictional data."""
    digits = lambda k: "".join(str(x) for x in rng.integers(0, 10, k))  # noqa: E731
    if entity:
        return {"ES": lambda: "B" + digits(7) + str(rng.integers(0, 10)), "IT": lambda: digits(11),
                "FR": lambda: digits(9), "PT": lambda: "5" + digits(8), "MT": lambda: digits(9),
                "LU": lambda: digits(11), "DE": lambda: digits(11), "GB": lambda: digits(10),
                "NL": lambda: digits(9)}.get(country, lambda: digits(10))()
    if country == "ES":
        n = int(rng.integers(10_000_000, 99_999_999))
        return f"{n:08d}{_ES_LETTERS[n % 23]}"
    if country == "NL":
        while True:
            d = [int(x) for x in rng.integers(0, 10, 8)]
            s = sum(x * w for x, w in zip(d, range(9, 1, -1), strict=True)) % 11
            if s < 10:
                return "".join(map(str, d)) + str(s)
    if country == "IT":
        letters = list("ABCDEFGHILMNPRSTVZ")
        pick = lambda k: "".join(rng.choice(letters, k))  # noqa: E731
        return f"{pick(6)}{rng.integers(40, 99)}{pick(1)}{rng.integers(10, 70)}{pick(1)}{rng.integers(100, 999)}{pick(1)}"
    if country == "GB":
        return "".join(rng.choice(list("ABCEGHJKLMNPRSTWXYZ"), 2)) + digits(6) + str(rng.choice(list("ABCD")))
    if country == "MT":
        return f"{rng.integers(1000, 9999999)}M"
    length = {"DE": 11, "LU": 13, "PT": 9}.get(country, 13)
    first = "1" if country == "FR" else str(rng.integers(1, 10))
    return first + digits(length - 1)
