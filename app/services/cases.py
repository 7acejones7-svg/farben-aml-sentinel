from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone

from app import db
from app.agents.catalog import AGENT_DEFINITIONS
from app.services.audit import append_audit


def _hydrate_case(row: dict) -> dict:
    row["evidence"] = json.loads(row.pop("evidence_json"))
    return row


def list_cases(page: int = 1, size: int = 20, status: str | None = None, min_risk: int = 0, search: str | None = None) -> dict:
    clauses, params = ["risk_score >= ?"], [min_risk]
    if status:
        clauses.append("status = ?")
        params.append(status)
    if search:
        clauses.append("(id LIKE ? OR customer_id LIKE ? OR scenario LIKE ?)")
        needle = f"%{search}%"
        params.extend([needle, needle, needle])
    where = " AND ".join(clauses)
    total = db.fetch_one(f"SELECT COUNT(*) AS count FROM cases WHERE {where}", tuple(params))["count"]
    rows = db.fetch_all(f"SELECT * FROM cases WHERE {where} ORDER BY risk_score DESC, created_at DESC LIMIT ? OFFSET ?", tuple(params + [size, (page - 1) * size]))
    return {"items": [_hydrate_case(row) for row in rows], "page": page, "size": size, "total": total, "pages": (total + size - 1) // size}


def get_case(case_id: str) -> dict | None:
    row = db.fetch_one("SELECT * FROM cases WHERE id=?", (case_id,))
    if not row:
        return None
    case = _hydrate_case(row)
    traces = db.fetch_all("SELECT * FROM agent_traces WHERE case_id=? ORDER BY sequence", (case_id,))
    for trace in traces:
        trace["input"] = json.loads(trace.pop("input_json"))
        trace["output"] = json.loads(trace.pop("output_json"))
    case["traces"] = traces
    case["sar"] = db.fetch_one("SELECT * FROM sar_reports WHERE case_id=? ORDER BY created_at DESC LIMIT 1", (case_id,))
    case["review_actions"] = db.fetch_all("SELECT * FROM review_actions WHERE case_id=? ORDER BY id DESC", (case_id,))
    case["transactions"] = db.fetch_all("SELECT * FROM transactions WHERE id IN ({})".format(",".join("?" for _ in case["evidence"]["transaction_ids"])), tuple(case["evidence"]["transaction_ids"])) if case["evidence"]["transaction_ids"] else []
    return case


def ingest_transaction(payload: dict) -> dict:
    now = datetime.now(timezone.utc)
    case_id = f"CASE-MANUAL-{uuid.uuid4().hex[:8].upper()}"
    tx_id = f"TX-MANUAL-{uuid.uuid4().hex[:8].upper()}"
    customer_id = payload.get("customer_id") or "CUS-0001"
    amount = float(payload.get("amount", 10000))
    currency = payload.get("currency", "USD")
    scenario = payload.get("scenario", "manual_injection")
    risk = min(99, max(25, int(42 + amount / 5000)))
    evidence = {"transaction_ids": [tx_id], "entities": 2, "devices": 1, "countries": [payload.get("origin_country", "NG"), payload.get("destination_country", "AE")], "graph": {"nodes": 2, "edges": 1}}
    with db.transaction() as conn:
        if not conn.execute("SELECT 1 FROM customers WHERE id=?", (customer_id,)).fetchone():
            raise ValueError("customer_not_found")
        conn.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (tx_id, customer_id, payload.get("counterparty_id"), now.isoformat(), amount, currency, payload.get("channel", "transfer"), payload.get("origin_country", "NG"), payload.get("destination_country", "AE"), scenario, 1, payload.get("message_type", "pacs.008")))
        conn.execute("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?)", (case_id, customer_id, scenario, "HUMAN_REVIEW", risk, "file_sar" if risk >= 70 else "investigate", 0.88, (now + timedelta(hours=4)).isoformat(), json.dumps(evidence), now.isoformat(), now.isoformat()))
        for seq, row in enumerate(AGENT_DEFINITIONS[1:], 1):
            conf = round(0.81 + seq * 0.012, 3)
            output = {"risk_score": min(risk, 30 + seq * 7), "decision": "human_review" if seq == 10 else "continue", "evidence_refs": [tx_id]}
            conn.execute("INSERT INTO agent_traces(case_id,agent_id,sequence,started_at,duration_ms,confidence,model_version,input_json,output_json,reasoning_zh,reasoning_en,escalation) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (case_id, row[0], seq, (now + timedelta(milliseconds=seq * 100)).isoformat(), 120 + seq * 85, conf, row[6], json.dumps({"case_id": case_id, "transaction_id": tx_id}), json.dumps(output), f"{row[1]}完成确定性模拟分析，证据可回溯至 {tx_id}。", f"{row[2]} completed deterministic analysis traceable to {tx_id}.", "none"))
        conn.execute("INSERT INTO sar_reports VALUES(?,?,?,?,?,?,?,?,?,?)", (f"SAR-{case_id}", case_id, "draft", scenario, amount, currency, f"案件 {case_id} 涉及一笔 {amount:.2f} {currency} 的待复核交易。最终申报由银行合规官决定。", f"Case {case_id} concerns a {amount:.2f} {currency} transaction pending human review. Final filing remains with the bank compliance officer.", now.isoformat(), None))
        conn.execute("INSERT INTO alerts VALUES(?,?,?,?,?,?,?,?)", (f"ALT-{case_id}", tx_id, case_id, "HUMAN_REVIEW", risk, scenario, now.isoformat(), now.isoformat()))
        append_audit(conn, "A0", "transaction_ingested", "case", case_id, {"transaction_id": tx_id, "risk_score": risk})
    return get_case(case_id)


def review_queue() -> dict:
    rows = db.fetch_all("SELECT c.*, cu.name_zh, cu.name_en FROM cases c JOIN customers cu ON cu.id=c.customer_id WHERE c.status IN ('HUMAN_REVIEW','QA_PASSED','EDD_ESCALATED','DATA_REQUESTED') ORDER BY c.risk_score DESC, c.sla_due")
    now = datetime.now(timezone.utc)
    items = []
    for row in rows:
        due = datetime.fromisoformat(row["sla_due"])
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        row["sla_seconds_remaining"] = int((due - now).total_seconds())
        row["sla_breached"] = row["sla_seconds_remaining"] < 0
        row["evidence"] = json.loads(row.pop("evidence_json"))
        items.append(row)
    perf = {"reviewers": 7, "per_reviewer_today": 18.4, "ai_recommendation_acceptance": 96.7, "average_review_minutes": 6.2, "human_corrections_month": 23, "challenger_rules_pending": 4}
    return {"items": items, "performance": perf}


VALID_DECISIONS = {"approve", "file", "reject", "escalate", "request_data"}


def decide(case_id: str, decision: str, reason: str, maker: str, checker: str | None = None, target_agent: str | None = None, sar_text: str | None = None) -> dict:
    if decision not in VALID_DECISIONS:
        raise ValueError("invalid_decision")
    if not reason.strip():
        raise ValueError("reason_required")
    if checker and checker == maker:
        raise ValueError("checker_must_differ")
    now = datetime.now(timezone.utc).isoformat()
    with db.transaction() as conn:
        case = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        if not case:
            raise LookupError("case_not_found")
        if not checker:
            cursor = conn.execute("INSERT INTO review_actions(case_id,decision,reason,maker,checker,status,created_at,completed_at) VALUES(?,?,?,?,?,?,?,?)", (case_id, decision, reason, maker, None, "pending_checker", now, None))
            append_audit(conn, maker, "review_decision_pending_checker", "case", case_id, {"decision": decision, "review_action_id": cursor.lastrowid})
            return {"status": "pending_checker", "case_id": case_id, "decision": decision, "review_action_id": cursor.lastrowid}
        status_map = {"approve": "CLOSED", "file": "FILED", "reject": "INVESTIGATED", "escalate": "EDD_ESCALATED", "request_data": "DATA_REQUESTED"}
        new_status = status_map[decision]
        cursor = conn.execute("INSERT INTO review_actions(case_id,decision,reason,maker,checker,status,created_at,completed_at) VALUES(?,?,?,?,?,?,?,?)", (case_id, decision, reason, maker, checker, "completed", now, now))
        conn.execute("UPDATE cases SET status=?, updated_at=? WHERE id=?", (new_status, now, case_id))
        conn.execute("UPDATE alerts SET status=?, updated_at=? WHERE case_id=?", (new_status, now, case_id))
        if sar_text:
            conn.execute("UPDATE sar_reports SET narrative_en=? WHERE case_id=?", (sar_text, case_id))
        if decision == "file":
            conn.execute("UPDATE sar_reports SET status='filed', filed_at=? WHERE case_id=?", (now, case_id))
        append_audit(conn, checker, "review_decision_completed", "case", case_id, {"decision": decision, "maker": maker, "checker": checker, "reason": reason, "target_agent": target_agent, "review_action_id": cursor.lastrowid})
        current = conn.execute("SELECT value FROM app_meta WHERE key='human_corrections_month'").fetchone()
        if decision in ("reject", "escalate", "request_data"):
            conn.execute("UPDATE app_meta SET value=? WHERE key='human_corrections_month'", (str(int(current[0]) + 1),))
    return {"status": "completed", "case": get_case(case_id)}


def sar_report(sar_id: str, lang: str) -> dict | None:
    row = db.fetch_one("SELECT * FROM sar_reports WHERE id=?", (sar_id,))
    if not row:
        row = db.fetch_one("SELECT * FROM sar_reports WHERE case_id=?", (sar_id,))
    if not row:
        return None
    row["language"] = lang
    row["narrative"] = row["narrative_zh"] if lang.startswith("zh") else row["narrative_en"]
    return row


def digital_twin(case_id: str) -> dict | None:
    case = get_case(case_id)
    if not case:
        return None
    events = []
    for idx, tx in enumerate(case["transactions"]):
        events.append({"offset_ms": idx * 850, "transaction_id": tx["id"], "from": tx["customer_id"], "to": tx["counterparty_id"], "amount": tx["amount"], "currency": tx["currency"], "sandbox": True})
    return {"case_id": case_id, "isolated": True, "mutates_production": False, "events": events, "graph": case["evidence"]["graph"]}
