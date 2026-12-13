"""Where things are, and loading a client's raw files and profile."""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CLIENTS = ROOT / "clients"
CONFIG = ROOT / "config"
TODAY = date.fromisoformat(os.environ.get("DESK_TODAY", "2026-12-13"))


EVAL_CASES = ROOT / "evals" / "cases"


def client_ids() -> list[str]:
    return sorted(p.name for p in CLIENTS.iterdir() if (p / "profile.yaml").exists())


def home(cid: str) -> Path:
    """A client's folder; evaluation layouts live under evals/cases and are never shown as clients."""
    return CLIENTS / cid if (CLIENTS / cid).exists() else EVAL_CASES / cid


def profile(cid: str) -> dict:
    return yaml.safe_load((home(cid) / "profile.yaml").read_text(encoding="utf-8"))


def raw(cid: str) -> dict[str, pd.DataFrame]:
    """Every file the client sent, by name: the four the model needs and anything else (e.g. closed_accounts)."""
    return {p.stem: pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted((home(cid) / "raw").glob("*.csv"))}


def config(name: str) -> dict:
    return yaml.safe_load((CONFIG / f"{name}.yaml").read_text(encoding="utf-8"))
