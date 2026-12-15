"""Citizen reports, stored in SQLite. They expire unless confirmed."""
import sqlite3
import time
from pathlib import Path

from .config import REPORT_TTL_MIN

DB = Path(__file__).parents[1] / "data" / "reports.db"


def _db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, lat REAL, lon REAL, confirmations INTEGER, expires REAL)")
    return con


def add(lat, lon):
    con = _db()
    with con:
        cur = con.execute("INSERT INTO reports(lat, lon, confirmations, expires) VALUES (?,?,1,?)",
                          (lat, lon, time.time() + REPORT_TTL_MIN * 60))
    con.close()
    return cur.lastrowid


def confirm(report_id):
    con = _db()
    with con:
        cur = con.execute("UPDATE reports SET confirmations = confirmations + 1, expires = ? WHERE id = ? AND expires > ?",
                          (time.time() + REPORT_TTL_MIN * 60, report_id, time.time()))
    con.close()
    return cur.rowcount == 1


def active():
    con = _db()
    rows = [dict(r) for r in con.execute("SELECT * FROM reports WHERE expires > ?", (time.time(),))]
    con.close()
    return rows
