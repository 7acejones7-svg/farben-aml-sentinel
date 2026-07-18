from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from typing import Iterator

from app.config import DB_PATH

_LOCK = threading.RLock()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    with _LOCK:
        conn = connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def fetch_all(sql: str, params: tuple = ()) -> list[dict]:
    with connect() as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def fetch_one(sql: str, params: tuple = ()) -> dict | None:
    with connect() as conn:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None


SCHEMA = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY,
    name_zh TEXT NOT NULL,
    name_en TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    occupation TEXT NOT NULL,
    nationality TEXT NOT NULL,
    opened_at TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    kyc_status TEXT NOT NULL,
    pep INTEGER NOT NULL,
    device_fingerprint TEXT NOT NULL,
    ip_country TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    counterparty_id TEXT,
    occurred_at TEXT NOT NULL,
    amount REAL NOT NULL,
    currency TEXT NOT NULL,
    channel TEXT NOT NULL,
    origin_country TEXT NOT NULL,
    destination_country TEXT NOT NULL,
    scenario TEXT NOT NULL,
    suspicious INTEGER NOT NULL,
    message_type TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tx_customer ON transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_tx_scenario ON transactions(scenario, suspicious);
CREATE TABLE IF NOT EXISTS alerts (
    id TEXT PRIMARY KEY,
    transaction_id TEXT,
    case_id TEXT,
    status TEXT NOT NULL,
    risk_score INTEGER NOT NULL,
    typology TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    scenario TEXT NOT NULL,
    status TEXT NOT NULL,
    risk_score INTEGER NOT NULL,
    ai_recommendation TEXT NOT NULL,
    confidence REAL NOT NULL,
    sla_due TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_traces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES cases(id),
    agent_id TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    started_at TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    confidence REAL NOT NULL,
    model_version TEXT NOT NULL,
    input_json TEXT NOT NULL,
    output_json TEXT NOT NULL,
    reasoning_zh TEXT NOT NULL,
    reasoning_en TEXT NOT NULL,
    escalation TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trace_case ON agent_traces(case_id, sequence);
CREATE TABLE IF NOT EXISTS sar_reports (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES cases(id),
    status TEXT NOT NULL,
    typology TEXT NOT NULL,
    total_amount REAL NOT NULL,
    currency TEXT NOT NULL,
    narrative_zh TEXT NOT NULL,
    narrative_en TEXT NOT NULL,
    created_at TEXT NOT NULL,
    filed_at TEXT
);
CREATE TABLE IF NOT EXISTS audit_logs (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    record_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS review_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL REFERENCES cases(id),
    decision TEXT NOT NULL,
    reason TEXT NOT NULL,
    maker TEXT NOT NULL,
    checker TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT
);
CREATE TABLE IF NOT EXISTS llm_models (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    provider TEXT NOT NULL,
    version TEXT NOT NULL,
    deployment TEXT NOT NULL,
    healthy INTEGER NOT NULL,
    availability REAL NOT NULL,
    role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    calls INTEGER NOT NULL,
    tokens INTEGER NOT NULL,
    p50_ms INTEGER NOT NULL,
    p95_ms INTEGER NOT NULL,
    success_rate REAL NOT NULL,
    estimated_cost REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS failover_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at TEXT NOT NULL,
    from_model TEXT NOT NULL,
    to_model TEXT NOT NULL,
    switch_ms INTEGER NOT NULL,
    cases_lost INTEGER NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS integrations (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    name_zh TEXT NOT NULL,
    name_en TEXT NOT NULL,
    protocol TEXT NOT NULL,
    direction TEXT NOT NULL,
    status TEXT NOT NULL,
    last_sync TEXT NOT NULL,
    throughput INTEGER NOT NULL,
    authorized_write INTEGER NOT NULL,
    fields_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS watchlist (
    id TEXT PRIMARY KEY,
    list_type TEXT NOT NULL,
    name TEXT NOT NULL,
    aliases_json TEXT NOT NULL,
    country TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS typology_candidates (
    id TEXT PRIMARY KEY,
    name_zh TEXT NOT NULL,
    name_en TEXT NOT NULL,
    source_case_id TEXT NOT NULL,
    hit_rate REAL NOT NULL,
    false_positive_rate REAL NOT NULL,
    status TEXT NOT NULL,
    maker TEXT,
    checker TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS governance_actions (
    id TEXT PRIMARY KEY,
    action_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    maker TEXT NOT NULL,
    checker TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT
);
CREATE TABLE IF NOT EXISTS high_risk_geographies (
    country_code TEXT PRIMARY KEY,
    name_zh TEXT NOT NULL,
    name_en TEXT NOT NULL,
    score INTEGER NOT NULL,
    rationale TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS public_inquiries (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    organization TEXT NOT NULL,
    region TEXT NOT NULL,
    message TEXT NOT NULL,
    locale TEXT NOT NULL,
    consent INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
"""


def initialize_schema() -> None:
    with transaction() as conn:
        conn.executescript(SCHEMA)
