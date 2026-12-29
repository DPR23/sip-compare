"""Fund prices. They are kept in a small SQLite file and topped up from mfapi.in."""
import sqlite3
from pathlib import Path

import pandas as pd
import requests

DB_FILE = Path(__file__).parent / "funds.db"
API = "https://api.mfapi.in/mf/"


def connect():
    db = sqlite3.connect(DB_FILE)
    db.execute("CREATE TABLE IF NOT EXISTS funds (code INTEGER PRIMARY KEY, name TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS prices (code INTEGER, date TEXT, nav REAL, PRIMARY KEY (code, date))")
    return db


def list_funds(db):
    return dict(db.execute("SELECT name, code FROM funds ORDER BY name"))


def get_prices(db, code):
    """All prices of one fund, oldest first."""
    rows = pd.read_sql("SELECT date, nav FROM prices WHERE code = ? ORDER BY date", db, params=[code], parse_dates=["date"])
    return rows.set_index("date")["nav"]


def download(db, code):
    """Add a fund, or bring its prices up to date."""
    reply = requests.get(f"{API}{code}", timeout=20)
    reply.raise_for_status()
    fund = reply.json()
    if not fund.get("data"):
        raise ValueError(f"No fund found with code {code}")
    save(db, code, fund["meta"]["scheme_name"], fund["data"])


def save(db, code, name, prices):
    """Store prices given as {'date': '31-12-2025', 'nav': '101.5'}. Zero prices are errors, so skip them."""
    rows = [
        (code, "-".join(reversed(p["date"].split("-"))), float(p["nav"]))
        for p in prices
        if float(p["nav"]) > 0
    ]
    with db:
        db.execute("INSERT OR IGNORE INTO funds VALUES (?, ?)", (code, name))
        db.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?, ?)", rows)
