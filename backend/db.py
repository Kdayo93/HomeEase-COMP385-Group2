"""Small SQLite persistence layer for fictional service requests."""
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import secrets
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent.parent

def db_path():
    return Path(os.getenv("HOMEEASE_DB_PATH", str(ROOT / "database" / "homeease.sqlite3")))

@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()

def init_db():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS service_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference_number TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                service TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'New',
                created_at TEXT NOT NULL
            )
        """)

def create_request(details):
    init_db()
    created = datetime.now(timezone.utc).isoformat(timespec='seconds')
    with connect() as con:
        for _ in range(3):
            ref = 'HE-' + secrets.token_hex(5).upper()
            try:
                con.execute("""INSERT INTO service_requests
                    (reference_number, name, email, service, description, location, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (ref, details['name'], details['contact'], details['service'],
                     details['description'], details['location'], created))
                return {'reference_number': ref, 'status':'New'}
            except sqlite3.IntegrityError:
                continue
    raise RuntimeError('Could not generate a unique request reference number')

def list_requests():
    init_db()
    with connect() as con:
        rows=con.execute("""SELECT reference_number, name, email, service,
          description, location, status, created_at FROM service_requests
          ORDER BY id DESC""").fetchall()
        return [dict(row) for row in rows]

def get_request(reference_number):
    init_db()
    with connect() as con:
        row=con.execute("""SELECT reference_number, name, email, service,
          description, location, status, created_at FROM service_requests
          WHERE reference_number = ?""",(reference_number,)).fetchone()
        return dict(row) if row else None
