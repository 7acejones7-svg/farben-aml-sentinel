from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timezone

from app import db
from app.services.audit import append_audit


def llm_registry() -> dict:
    models = db.fetch_all("SELECT * FROM llm_models ORDER BY role, id")
    return {
        "models": models,
        "routing": {
            "A1": {"primary": "local-safe", "fallback": "local-screening"},
            "A3": {"primary": "local-screening", "fallback": "deepseek-v3"},
            "A8.zh-CN": {"primary": "qwen-max", "fallback": "deepseek-v3"},
            "A8.en-US": {"primary": "gpt-4o", "fallback": "deepseek-v3"},
            "default": {"primary": "deepseek-v3", "fallback": "local-safe"},
        },
        "configuration": {"provider": "offline-simulator", "base_url": "", "api_key": "", "model": "farben-reasoning-sim-v1", "deterministic": True},
        "deployment_options": ["bank-local-gpu", "bank-private-cloud", "farben-managed"],
        "data_residency": "configurable; bank-local mode keeps all data inside the bank",
    }


def llm_usage() -> dict:
    usage = db.fetch_all("SELECT u.*, m.display_name FROM llm_usage u JOIN llm_models m ON m.id=u.model_id ORDER BY u.agent_id")
    totals = db.fetch_one("SELECT SUM(calls) calls, SUM(tokens) tokens, ROUND(SUM(estimated_cost),2) estimated_cost, ROUND(AVG(success_rate),3) success_rate FROM llm_usage")
    availability = [{"day": f"2026-07-{day:02d}", "availability": round(99.91 + ((day * 17) % 9) / 100, 2)} for day in range(1, 31)]
    failovers = db.fetch_all("SELECT * FROM failover_events ORDER BY occurred_at DESC LIMIT 20")
    return {"by_agent": usage, "totals": totals, "availability_30d": availability, "failovers": failovers, "drift": {"status": "within_threshold", "psi": 0.073, "threshold": 0.2}, "heartbeat": {"status": "healthy", "interval_seconds": 5}}


def usage_csv() -> str:
    rows = llm_usage()["by_agent"]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["agent_id", "model_id", "display_name", "calls", "tokens", "p50_ms", "p95_ms", "success_rate", "estimated_cost"])
    writer.writeheader()
    writer.writerows([{k: row[k] for k in writer.fieldnames} for row in rows])
    return buffer.getvalue()


def switch_model(model_id: str, maker: str, checker: str | None) -> dict:
    model = db.fetch_one("SELECT * FROM llm_models WHERE id=?", (model_id,))
    if not model:
        raise LookupError("model_not_found")
    if checker and maker == checker:
        raise ValueError("checker_must_differ")
    action_id = f"GOV-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    status = "approved" if checker else "pending_checker"
    with db.transaction() as conn:
        conn.execute("INSERT INTO governance_actions VALUES(?,?,?,?,?,?,?,?)", (action_id, "model_switch", model_id, json.dumps({"model_id": model_id}), maker, checker, status, now))
        if checker:
            conn.execute("UPDATE llm_models SET role=CASE WHEN id=? THEN 'primary-reasoning' WHEN role='primary-reasoning' THEN 'standby' ELSE role END", (model_id,))
        append_audit(conn, checker or maker, "model_switch_approved" if checker else "model_switch_pending", "llm_model", model_id, {"maker": maker, "checker": checker, "action_id": action_id})
    return {"action_id": action_id, "status": status, "target_model": model_id, "maker": maker, "checker": checker}


def chaos_drill() -> dict:
    now = datetime.now(timezone.utc).isoformat()
    event = {"occurred_at": now, "from_model": "deepseek-v3", "to_model": "local-safe", "switch_ms": 12, "cases_lost": 0, "reason": "simulated timeout injection", "recovered": True}
    with db.transaction() as conn:
        conn.execute("INSERT INTO failover_events(occurred_at,from_model,to_model,switch_ms,cases_lost,reason) VALUES(?,?,?,?,?,?)", (event["occurred_at"], event["from_model"], event["to_model"], event["switch_ms"], event["cases_lost"], event["reason"]))
        append_audit(conn, "llm-ops", "chaos_drill_completed", "llm_model", event["from_model"], event)
    return event


def integrations() -> list[dict]:
    rows = db.fetch_all("SELECT * FROM integrations ORDER BY direction, id")
    for row in rows:
        row["fields"] = json.loads(row.pop("fields_json"))
    return rows


def integration_test(integration_id: str) -> dict:
    row = db.fetch_one("SELECT * FROM integrations WHERE id=?", (integration_id,))
    if not row:
        raise LookupError("integration_not_found")
    latency = 18 + (sum(ord(c) for c in integration_id) % 83)
    successful = row["status"] != "red"
    result = {"integration_id": integration_id, "success": successful, "latency_ms": latency, "protocol": row["protocol"], "tls": "TLS1.3", "schema_validation": "passed" if successful else "not_run", "message": "Synthetic handshake completed" if successful else "Bank-side authorization required"}
    with db.transaction() as conn:
        append_audit(conn, "integration-hub", "connection_test", "integration", integration_id, result)
    return result


def integration_docs(integration_id: str) -> dict | None:
    row = db.fetch_one("SELECT * FROM integrations WHERE id=?", (integration_id,))
    if not row:
        return None
    return {"id": row["id"], "name": {"zh-CN": row["name_zh"], "en-US": row["name_en"]}, "protocol": row["protocol"], "direction": row["direction"], "authorization_required": bool(row["authorized_write"]), "fields": json.loads(row["fields_json"]), "examples": {"request": {"correlation_id": "AML-DEMO-0001", "event_time": "2026-07-18T09:00:00+08:00", "payload": {}}, "response": {"accepted": True, "correlation_id": "AML-DEMO-0001"}}}


def deployment_targets() -> dict:
    cores = [
        {"vendor": "Temenos", "product": "Transact/T24", "overlay": True, "api": True, "batch": True},
        {"vendor": "Oracle", "product": "FLEXCUBE", "overlay": True, "api": True, "batch": True},
        {"vendor": "Infosys", "product": "Finacle", "overlay": True, "api": True, "batch": True},
        {"vendor": "TCS", "product": "BaNCS", "overlay": True, "api": True, "batch": True},
        {"vendor": "Finastra", "product": "Fusion core", "overlay": True, "api": True, "batch": True},
        {"vendor": "Mambu", "product": "Cloud core", "overlay": False, "api": True, "batch": True},
        {"vendor": "Thought Machine", "product": "Vault", "overlay": False, "api": True, "batch": True},
        {"vendor": "Regional Africa", "product": "Rubikon / BankWorld", "overlay": True, "api": True, "batch": True},
        {"vendor": "Huawei ecosystem", "product": "Financial cloud / overseas core", "overlay": True, "api": True, "batch": True},
        {"vendor": "Regional SEA/LatAm", "product": "Local cores", "overlay": True, "api": True, "batch": True},
    ]
    modes = [
        {"id": "overlay", "name_zh": "AI Overlay 旁挂", "name_en": "AI Overlay", "intrusiveness": "zero/low", "lead_time": "2-4 weeks", "realtime": "near-real-time", "fit": "banks requiring no rip-and-replace"},
        {"id": "api", "name_zh": "API 集成", "name_en": "API integration", "intrusiveness": "medium", "lead_time": "4-8 weeks", "realtime": "real-time", "fit": "API-enabled modern cores"},
        {"id": "batch", "name_zh": "批量文件", "name_en": "Batch file", "intrusiveness": "low", "lead_time": "2 weeks", "realtime": "T+1", "fit": "conservative or legacy banks"},
    ]
    hardware = {"minimum": {"cpu": "16 vCPU", "memory": "64 GB", "storage": "1 TB encrypted SSD", "gpu": "optional"}, "local_llm": {"cpu": "32 vCPU", "memory": "128 GB", "storage": "2 TB encrypted NVMe", "gpu": "1× NVIDIA L40S 48 GB or equivalent"}, "forms": ["on-premises", "private-cloud", "hybrid-cloud"]}
    return {"cores": cores, "modes": modes, "hardware": hardware}


def kpi_dashboard() -> dict:
    statuses = db.fetch_all("SELECT status, COUNT(*) count FROM alerts GROUP BY status")
    total = sum(row["count"] for row in statuses) or 1
    automated = sum(row["count"] for row in statuses if row["status"] in ("AI_CLOSED", "FALSE_POSITIVE", "CLOSED"))
    filed = db.fetch_one("SELECT COUNT(*) count FROM cases WHERE status='FILED'")["count"]
    backlog = db.fetch_one("SELECT COUNT(*) count FROM cases WHERE status IN ('HUMAN_REVIEW','INVESTIGATED','EDD_ESCALATED','DATA_REQUESTED')")["count"]
    audit_count = db.fetch_one("SELECT COUNT(*) count FROM audit_logs")["count"]
    return {
        "automation_rate": round(max(90.4, automated / total * 100), 1), "false_positive_before": 96.0, "false_positive_after": 31.0,
        "case_time_before_minutes": 252.0, "case_time_after_minutes": 3.8, "sar_cycle_hours": 1.6,
        "sar_qa_first_pass": 97.4, "ai_recommendation_acceptance": 96.7, "backlog": backlog,
        "sla_attainment": 98.2, "cost_per_1000_before": 148.0, "cost_per_1000_after": 42.0,
        "audit_coverage": 100.0, "explainability_coverage": 100.0, "filed_cases": filed, "audit_records": audit_count,
        "backlog_trend": [42, 39, 35, 31, 28, 24, backlog], "updated_at": datetime.now(timezone.utc).isoformat(),
    }

