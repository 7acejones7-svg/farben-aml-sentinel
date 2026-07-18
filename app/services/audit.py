from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from app import db


def _canonical(timestamp: str, actor: str, action: str, entity_type: str, entity_id: str, payload_json: str, previous_hash: str) -> str:
    parts = [timestamp, actor, action, entity_type, entity_id, payload_json, previous_hash]
    return "|".join(parts)


def append_audit(
    conn,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, Any],
    timestamp: str | None = None,
) -> dict:
    timestamp = timestamp or datetime.now(timezone.utc).isoformat()
    previous = conn.execute("SELECT record_hash FROM audit_logs ORDER BY sequence DESC LIMIT 1").fetchone()
    previous_hash = previous[0] if previous else "GENESIS"
    payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    record_hash = hashlib.sha256(_canonical(timestamp, actor, action, entity_type, entity_id, payload_json, previous_hash).encode("utf-8")).hexdigest()
    cursor = conn.execute(
        "INSERT INTO audit_logs(timestamp, actor, action, entity_type, entity_id, payload_json, previous_hash, record_hash) VALUES(?,?,?,?,?,?,?,?)",
        (timestamp, actor, action, entity_type, entity_id, payload_json, previous_hash, record_hash),
    )
    return {"sequence": cursor.lastrowid, "record_hash": record_hash, "previous_hash": previous_hash}


def verify_chain() -> dict:
    rows = db.fetch_all("SELECT * FROM audit_logs ORDER BY sequence")
    previous_hash = "GENESIS"
    for row in rows:
        calculated = hashlib.sha256(
            _canonical(row["timestamp"], row["actor"], row["action"], row["entity_type"], row["entity_id"], row["payload_json"], previous_hash).encode("utf-8")
        ).hexdigest()
        if row["previous_hash"] != previous_hash or row["record_hash"] != calculated:
            return {"valid": False, "checked": row["sequence"] - 1, "broken_at": row["sequence"], "expected_hash": calculated, "stored_hash": row["record_hash"]}
        previous_hash = row["record_hash"]
    return {"valid": True, "checked": len(rows), "broken_at": None, "root_hash": previous_hash}


def list_logs(limit: int = 200, offset: int = 0) -> list[dict]:
    rows = db.fetch_all("SELECT * FROM audit_logs ORDER BY sequence DESC LIMIT ? OFFSET ?", (limit, offset))
    for row in rows:
        row["payload"] = json.loads(row.pop("payload_json"))
    return rows

