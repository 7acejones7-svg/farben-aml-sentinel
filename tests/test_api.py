from __future__ import annotations

import json

from app import db
from app.demo_engine.engine import OFFSETS, SCRIPTS
from app.i18n.loader import validate_locale_parity
from app.services.audit import verify_chain


def test_health_and_seed_minimums(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    counts = response.json()["counts"]
    assert counts["customers"] >= 600
    assert counts["transactions"] >= 8000
    assert counts["alerts"] >= 120
    assert counts["sar_reports"] >= 15
    assert counts["watchlist"] == 650


def test_deterministic_reseed(client):
    first = client.get("/api/pipeline/cases/CASE-0001").json()
    result = client.post("/api/admin/reseed")
    second = client.get("/api/pipeline/cases/CASE-0001").json()
    assert result.status_code == 200
    assert first["risk_score"] == second["risk_score"]
    assert first["evidence"] == second["evidence"]
    assert first["traces"][4]["duration_ms"] == second["traces"][4]["duration_ms"]


def test_agent_catalog_and_manuals(client):
    items = client.get("/api/agents").json()["items"]
    assert len(items) == 11
    for agent in items:
        manual = client.get(f"/api/agents/{agent['id']}/manual")
        assert manual.status_code == 200
        body = manual.json()
        assert body["contract"]["input_schema"]["type"] == "object"
        assert "zh-CN" in body["boundary"]["never"]
        assert "en-US" in body["boundary"]["never"]


def test_ai_generate_actions_are_evidence_linked_and_audited(client):
    actions = client.get("/api/ai/actions").json()["items"]
    assert actions == ["pre_analysis", "risk_brief", "network_hypothesis", "sar_narrative", "qa_checklist", "remediation_plan"]
    before = client.get("/api/audit/log?verify=true").json()["verification"]["checked"]
    for action in actions:
        response = client.post("/api/ai/generate", json={"case_id": "CASE-0001", "action": action, "locale": "en-US"})
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "completed"
        assert body["findings"]
        assert body["agents"]
        assert body["evidence_refs"]
        assert body["human_approval_required"] is True
        assert 0.68 <= body["confidence"] <= 0.99
    after = client.get("/api/audit/log?verify=true").json()["verification"]
    assert after["valid"] is True
    assert after["checked"] == before + len(actions)


def test_every_case_exposes_ten_specialist_traces(client):
    cases = client.get("/api/pipeline/cases?size=100").json()["items"]
    assert len(cases) >= 30
    for item in cases:
        detail = client.get(f"/api/pipeline/cases/{item['id']}").json()
        assert [trace["agent_id"] for trace in detail["traces"]] == [f"A{i}" for i in range(1, 11)]


def test_manual_ingestion_creates_full_case(client):
    response = client.post("/api/pipeline/ingest", json={"customer_id": "CUS-0001", "amount": 88000, "currency": "USD", "origin_country": "NG", "destination_country": "AE", "scenario": "manual_test"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "HUMAN_REVIEW"
    assert len(body["traces"]) == 10
    assert body["sar"]["narrative_zh"]
    assert body["sar"]["narrative_en"]


def test_review_decision_synchronizes_case_kpi_and_audit(client):
    before_kpi = client.get("/api/kpi/dashboard").json()
    before_audit = client.get("/api/audit/log?verify=true").json()["verification"]["checked"]
    response = client.post("/api/review-queue/CASE-0001/decide", json={"decision": "file", "reason": "Evidence confirmed by both reviewers", "maker": "maker.li", "checker": "checker.wang"})
    assert response.status_code == 200
    assert response.json()["case"]["status"] == "FILED"
    after_kpi = client.get("/api/kpi/dashboard").json()
    after_audit = client.get("/api/audit/log?verify=true").json()["verification"]
    assert after_kpi["filed_cases"] == before_kpi["filed_cases"] + 1
    assert after_audit["valid"] is True
    assert after_audit["checked"] == before_audit + 1


def test_maker_checker_separation(client):
    response = client.post("/api/review-queue/CASE-0001/decide", json={"decision": "file", "reason": "Evidence confirmed", "maker": "same.person", "checker": "same.person"})
    assert response.status_code == 409
    switch = client.post("/api/llm/switch", json={"model_id": "qwen-max", "maker": "same.person", "checker": "same.person"})
    assert switch.status_code == 409


def test_hash_chain_detects_and_recovers_from_tampering(client):
    assert verify_chain()["valid"] is True
    target = db.fetch_one("SELECT sequence, payload_json FROM audit_logs ORDER BY sequence LIMIT 1 OFFSET 1")
    sequence = target["sequence"]
    original = target["payload_json"]
    with db.transaction() as conn:
        conn.execute("UPDATE audit_logs SET payload_json=? WHERE sequence=?", (json.dumps({"tampered": True}), sequence))
    assert verify_chain()["valid"] is False
    with db.transaction() as conn:
        conn.execute("UPDATE audit_logs SET payload_json=? WHERE sequence=?", (original, sequence))
    assert verify_chain()["valid"] is True


def test_demo_scripts_and_controls(client):
    assert len(SCRIPTS) == 6
    assert OFFSETS[-1] == 35
    assert all(len(events) == 12 and events[-1]["offset_seconds"] == 35 for events in SCRIPTS.values())
    started = client.post("/api/demo/start", json={"scenario": "smurfing", "speed": 10, "loop": False})
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    paused = client.post("/api/demo/pause", json={"session_id": session_id})
    assert paused.json()["state"] == "paused"
    stepped = client.post("/api/demo/step", json={"session_id": session_id})
    assert stepped.json()["index"] >= 0
    stopped = client.post("/api/demo/stop", json={"session_id": session_id})
    assert stopped.json()["state"] == "stopped"


def test_locale_parity_and_endpoint(client):
    parity = validate_locale_parity()
    assert parity["valid"] is True
    assert parity["key_count"] >= 200
    for locale in ("zh-CN", "en-US", "pt-BR"):
        response = client.get(f"/api/i18n/{locale}")
        assert response.status_code == 200
        assert response.json()["app"]["name"] == "Farben AML Sentinel"


def test_integrations_llm_and_innovation(client):
    integrations = client.get("/api/integrations").json()["items"]
    assert len(integrations) >= 15
    assert client.post(f"/api/integrations/{integrations[0]['id']}/test").status_code == 200
    assert client.get(f"/api/integrations/{integrations[0]['id']}/docs").json()["fields"]
    assert len(client.get("/api/llm/registry").json()["models"]) >= 4
    chaos = client.post("/api/llm/chaos-drill").json()
    assert chaos["cases_lost"] == 0 and chaos["switch_ms"] == 12
    redteam = client.post("/api/redteam/inject").json()
    assert redteam["production_mutated"] is False
    privacy = client.post("/api/privacy/sample", json={}).json()
    assert privacy["before"] == privacy["restored_after_llm"]
    assert privacy["masked_for_llm"] != privacy["before"]


def test_frontend_and_openapi_are_served(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Farben AML Sentinel" in page.text
    assert "Your all-in-one" in page.text
    assert "Farben" in page.text and "300925.SZ" in page.text
    assert "/assets/splash-cursor.js" in page.text
    assert 'rel="canonical"' in page.text
    assert 'type="application/ld+json"' in page.text
    console = client.get("/console")
    assert console.status_code == 200
    assert "data-i18n" in console.text
    assert "AI GENERATE STUDIO" in console.text
    assert console.text.count("data-ai-generate") == 6
    assert "/assets/splash-cursor.js" in console.text
    assert console.headers["x-robots-tag"] == "noindex, nofollow"
    schema = client.get("/openapi.json").json()
    required = ["/api/agents", "/api/pipeline/cases", "/api/demo/start", "/api/review-queue/{case_id}/decide", "/api/audit/log", "/api/public/contact"]
    assert all(path in schema["paths"] for path in required)


def test_public_pages_have_unique_bilingual_seo(client):
    paths = ["", "solutions/transaction-monitoring", "platform/multi-agent", "deployment/ai-overlay", "trust/governance", "demo", "contact"]
    titles = set()
    for locale in ("en", "zh"):
        for path in paths:
            route = f"/{path}" if locale == "en" else f"/zh/{path}".rstrip("/")
            if route == "":
                route = "/"
            response = client.get(route)
            assert response.status_code == 200, route
            assert response.text.count("<h1") == 1
            assert 'name="description"' in response.text
            assert 'hreflang="en"' in response.text
            assert 'hreflang="zh-CN"' in response.text
            title = response.text.split("<title>", 1)[1].split("</title>", 1)[0]
            assert title not in titles
            titles.add(title)


def test_sitemap_robots_and_unknown_page(client):
    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert sitemap.text.count("<url>") == 14
    assert "solutions/transaction-monitoring" in sitemap.text
    assert "hreflang=\"zh-CN\"" in sitemap.text
    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Disallow: /console" in robots.text
    assert "Sitemap:" in robots.text
    missing = client.get("/not-a-real-page")
    assert missing.status_code == 404
    assert "Page not found" in missing.text


def test_capability_pages_publish_faq_structured_data(client):
    for route in ("/solutions/transaction-monitoring", "/platform/multi-agent", "/deployment/ai-overlay", "/trust/governance"):
        response = client.get(route)
        assert response.status_code == 200
        assert '"@type": "FAQPage"' in response.text
        assert 'property="og:image"' in response.text


def test_public_contact_validation_and_storage(client):
    invalid = client.post("/api/public/contact", json={"name": "A", "email": "not-an-email", "organization": "X", "region": "N", "message": "short", "locale": "en", "consent": False, "website": ""})
    assert invalid.status_code == 422
    before = db.fetch_one("SELECT COUNT(*) AS count FROM public_inquiries")["count"]
    valid = client.post("/api/public/contact", json={"name": "Amina Bello", "email": "amina@example-bank.test", "organization": "Example Bank", "region": "Nigeria", "message": "We want to improve alert investigation and evidence lineage.", "locale": "en", "consent": True, "website": ""})
    assert valid.status_code == 201
    assert valid.json()["reference_id"].startswith("INQ-")
    after = db.fetch_one("SELECT COUNT(*) AS count FROM public_inquiries")["count"]
    assert after == before + 1
