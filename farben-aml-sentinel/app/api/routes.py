from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Body, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app import db
from app.agents.catalog import get_manual, list_agents
from app.data_seed.seed import counts, reseed
from app.demo_engine.engine import engine
from app.i18n.loader import load_locale, validate_locale_parity
from app.services.ai_generation import SUPPORTED_ACTIONS, generate_case_assistance
from app.services.audit import append_audit, list_logs, verify_chain
from app.services.cases import decide, digital_twin, get_case, ingest_transaction, list_cases, review_queue, sar_report
from app.services.innovation import approve_typology, governance_snapshot, privacy_sample, redteam_inject, typology_candidates, update_geography
from app.services.operations import chaos_drill, deployment_targets, integration_docs, integration_test, integrations, kpi_dashboard, llm_registry, llm_usage, switch_model, usage_csv

router = APIRouter()


class IngestRequest(BaseModel):
    customer_id: str = "CUS-0001"
    counterparty_id: str | None = "CUS-0002"
    amount: float = Field(25000, gt=0)
    currency: str = "USD"
    channel: str = "transfer"
    origin_country: str = "NG"
    destination_country: str = "AE"
    message_type: str = "pacs.008"
    scenario: str = "manual_injection"


class ReviewRequest(BaseModel):
    decision: Literal["approve", "file", "reject", "escalate", "request_data"]
    reason: str = Field(min_length=3)
    maker: str = Field(min_length=2)
    checker: str | None = None
    target_agent: str | None = None
    sar_text: str | None = None


class SwitchRequest(BaseModel):
    model_id: str
    maker: str
    checker: str | None = None


class DemoStartRequest(BaseModel):
    scenario: str = "smurfing"
    speed: Literal[1, 2, 3, 5, 10] = 1
    loop: bool = False


class DemoControlRequest(BaseModel):
    session_id: str | None = None
    stage: int | None = None


class ApprovalRequest(BaseModel):
    maker: str
    checker: str | None = None


class GeographyRequest(BaseModel):
    score: int = Field(ge=0, le=100)
    rationale: str
    maker: str
    checker: str | None = None


class AIGenerateRequest(BaseModel):
    case_id: str = "CASE-0001"
    action: Literal["pre_analysis", "risk_brief", "network_hypothesis", "sar_narrative", "qa_checklist", "remediation_plan"] = "pre_analysis"
    locale: Literal["zh-CN", "en-US"] = "zh-CN"


def not_found(code: str) -> HTTPException:
    return HTTPException(404, detail={"code": code, "message_key": f"errors.{code}"})


def conflict(code: str) -> HTTPException:
    return HTTPException(409, detail={"code": code, "message_key": f"errors.{code}"})


@router.get("/health")
def health():
    return {"status": "healthy", "app": "Farben AML Sentinel", "mode": "offline-deterministic", "database": "sqlite", "counts": counts(), "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/agents")
def agents_list():
    return {"items": list_agents()}


@router.get("/ai/actions")
def ai_actions():
    return {"items": list(SUPPORTED_ACTIONS), "mode": "deterministic-evidence-linked", "human_approval_required": True}


@router.post("/ai/generate")
def ai_generate(payload: AIGenerateRequest):
    result = generate_case_assistance(payload.case_id, payload.action, payload.locale)
    if not result:
        raise not_found("case_not_found")
    return result


@router.get("/agents/{agent_id}/manual")
def agent_manual(agent_id: str):
    manual = get_manual(agent_id)
    if not manual:
        raise not_found("agent_not_found")
    return manual


@router.post("/agents/{agent_id}/restart")
def restart_agent(agent_id: str):
    manual = get_manual(agent_id)
    if not manual:
        raise not_found("agent_not_found")
    result = {"agent_id": agent_id.upper(), "status": "healthy", "restart_ms": 240 + int(agent_id[1:] or 0) * 17, "queue_recovered": True, "cases_lost": 0}
    with db.transaction() as conn:
        append_audit(conn, "system-admin", "agent_restarted", "agent", agent_id.upper(), result)
    return result


@router.get("/pipeline/cases")
def cases_list(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), status: str | None = None, min_risk: int = Query(0, ge=0, le=100), search: str | None = None):
    return list_cases(page, size, status, min_risk, search)


@router.get("/pipeline/cases/{case_id}")
def case_detail(case_id: str):
    result = get_case(case_id)
    if not result:
        raise not_found("case_not_found")
    return result


@router.post("/pipeline/ingest")
def pipeline_ingest(body: IngestRequest):
    try:
        return ingest_transaction(body.model_dump())
    except ValueError as exc:
        raise not_found(str(exc)) from exc


@router.get("/llm/registry")
def model_registry():
    return llm_registry()


@router.get("/llm/usage")
def model_usage():
    return llm_usage()


@router.get("/llm/usage/export", response_class=PlainTextResponse)
def model_usage_export():
    return PlainTextResponse(usage_csv(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=farben-llm-usage.csv"})


@router.post("/llm/switch")
def model_switch(body: SwitchRequest):
    try:
        return switch_model(body.model_id, body.maker, body.checker)
    except LookupError as exc:
        raise not_found(str(exc)) from exc
    except ValueError as exc:
        raise conflict(str(exc)) from exc


@router.post("/llm/chaos-drill")
def model_chaos_drill():
    return chaos_drill()


@router.get("/review-queue")
def reviews():
    return review_queue()


@router.post("/review-queue/{case_id}/decide")
def review_decide(case_id: str, body: ReviewRequest):
    try:
        return decide(case_id, body.decision, body.reason, body.maker, body.checker, body.target_agent, body.sar_text)
    except LookupError as exc:
        raise not_found(str(exc)) from exc
    except ValueError as exc:
        raise conflict(str(exc)) from exc


@router.get("/integrations")
def integration_list():
    return {"items": integrations()}


@router.post("/integrations/{integration_id}/test")
def test_integration(integration_id: str):
    try:
        return integration_test(integration_id)
    except LookupError as exc:
        raise not_found(str(exc)) from exc


@router.get("/integrations/{integration_id}/docs")
def docs_integration(integration_id: str):
    docs = integration_docs(integration_id)
    if not docs:
        raise not_found("integration_not_found")
    return docs


@router.get("/deployment-targets")
def targets():
    return deployment_targets()


@router.get("/demo/scenarios")
def demo_scenarios():
    return {"items": engine.scenarios(), "speeds": [1, 2, 3, 5, 10]}


@router.get("/demo/state")
def demo_state(session_id: str | None = None):
    return engine.snapshot(session_id)


@router.post("/demo/start")
async def demo_start(body: DemoStartRequest):
    try:
        return await engine.start(body.scenario, body.speed, body.loop)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": str(exc), "message_key": f"errors.{exc}"}) from exc


@router.post("/demo/{action}")
async def demo_control(action: Literal["pause", "resume", "step", "stop", "jump"], body: DemoControlRequest = Body(default=DemoControlRequest())):
    try:
        return await engine.control(action, body.session_id, body.stage)
    except LookupError as exc:
        raise not_found(str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, detail={"code": str(exc), "message_key": f"errors.{exc}"}) from exc


@router.get("/kpi/dashboard")
def kpis():
    return kpi_dashboard()


@router.get("/audit/log")
def audit_log(verify: bool = False, limit: int = Query(200, ge=1, le=1000), offset: int = Query(0, ge=0)):
    return {"items": list_logs(limit, offset), "verification": verify_chain() if verify else None}


@router.get("/sar/{sar_id}")
def sar(sar_id: str, lang: str = Query("en", pattern="^(zh|en|zh-CN|en-US)$")):
    result = sar_report(sar_id, lang)
    if not result:
        raise not_found("sar_not_found")
    return result


@router.post("/redteam/inject")
def redteam():
    return redteam_inject()


@router.get("/typology/candidates")
def candidates():
    return {"items": typology_candidates()}


@router.post("/typology/{candidate_id}/approve")
def candidate_approve(candidate_id: str, body: ApprovalRequest):
    try:
        return approve_typology(candidate_id, body.maker, body.checker)
    except LookupError as exc:
        raise not_found(str(exc)) from exc
    except ValueError as exc:
        raise conflict(str(exc)) from exc


@router.post("/admin/reseed")
def admin_reseed():
    return {"status": "reseeded", "counts": reseed()}


@router.get("/i18n/validate")
def validate_i18n():
    return validate_locale_parity()


@router.get("/i18n/{locale}")
def i18n(locale: str):
    pack = load_locale(locale)
    if pack is None:
        raise not_found("locale_not_found")
    return pack


@router.post("/privacy/sample")
def privacy(body: dict = Body(default={})):
    return privacy_sample(body.get("text") or "Amina Okafor transferred USD 25,000 from account 8842")


@router.get("/digital-twin/{case_id}")
def replay(case_id: str):
    result = digital_twin(case_id)
    if not result:
        raise not_found("case_not_found")
    return result


@router.get("/governance")
def governance():
    snapshot = governance_snapshot()
    snapshot["high_risk_geographies"] = db.fetch_all("SELECT * FROM high_risk_geographies ORDER BY score DESC")
    snapshot["actions"] = db.fetch_all("SELECT * FROM governance_actions ORDER BY created_at DESC LIMIT 50")
    return snapshot


@router.post("/geographies/{country_code}")
def geography_update(country_code: str, body: GeographyRequest):
    try:
        return update_geography(country_code.upper(), body.score, body.rationale, body.maker, body.checker)
    except ValueError as exc:
        raise conflict(str(exc)) from exc


@router.websocket("/ws/demo")
async def demo_ws(websocket: WebSocket):
    await websocket.accept()
    engine.subscribers.add(websocket)
    await websocket.send_json({"type": "snapshot", "session": engine.snapshot()})
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        engine.subscribers.discard(websocket)


@router.websocket("/ws/live")
async def live_ws(websocket: WebSocket):
    await websocket.accept()
    index = 0
    try:
        while True:
            alert = db.fetch_one("SELECT * FROM alerts ORDER BY id LIMIT 1 OFFSET ?", (index % 120,))
            await websocket.send_json({"type": "live_alert", "alert": alert, "synthetic": True})
            index += 1
            await asyncio.sleep(3)
    except WebSocketDisconnect:
        return
