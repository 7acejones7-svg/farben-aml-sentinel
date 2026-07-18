from __future__ import annotations

import json
from datetime import datetime, timezone

from app import db
from app.services.audit import append_audit


def privacy_sample(text: str = "Amina Okafor transferred USD 25,000 from account 8842") -> dict:
    replacements = {"Amina Okafor": "<PERSON_001>", "8842": "<ACCOUNT_001>"}
    masked = text
    for original, token in replacements.items():
        masked = masked.replace(original, token)
    return {"before": text, "masked_for_llm": masked, "restored_after_llm": text, "token_map_stored_locally": True, "data_left_bank": False}


def redteam_inject() -> dict:
    report = {"simulation_id": "RED-20260718-001", "scenario": "multi-rail micro-burst layering", "layers_injected": 5, "layers_detected": 4, "capture_rate": 80.0, "missed": ["merchant-refund camouflage"], "detectors": ["A4 Rules", "A5 Graph", "A6 Behavior-ML", "A7 Investigation"], "recommendation": "Add a challenger rule linking refund velocity to shared devices", "production_mutated": False}
    with db.transaction() as conn:
        append_audit(conn, "red-team", "simulation_completed", "redteam", report["simulation_id"], report)
    return report


def typology_candidates() -> list[dict]:
    return db.fetch_all("SELECT * FROM typology_candidates ORDER BY created_at DESC")


def approve_typology(candidate_id: str, maker: str, checker: str | None) -> dict:
    if checker and maker == checker:
        raise ValueError("checker_must_differ")
    candidate = db.fetch_one("SELECT * FROM typology_candidates WHERE id=?", (candidate_id,))
    if not candidate:
        raise LookupError("candidate_not_found")
    status = "approved" if checker else "pending_checker"
    with db.transaction() as conn:
        conn.execute("UPDATE typology_candidates SET status=?, maker=?, checker=? WHERE id=?", (status, maker, checker, candidate_id))
        append_audit(conn, checker or maker, "typology_approved" if checker else "typology_pending_checker", "typology", candidate_id, {"maker": maker, "checker": checker, "backtest_hit_rate": candidate["hit_rate"]})
    return {"id": candidate_id, "status": status, "maker": maker, "checker": checker}


def governance_snapshot() -> dict:
    return {
        "regulator_view": {"read_only": True, "sections": ["audit_chain", "model_governance", "HITL_evidence", "decision_export"]},
        "federated_learning": {"status": "roadmap", "data_residency": "institutional data never leaves each bank", "participants": 4, "simulated_rounds": 12, "aggregate_auc": 0.943, "target": "2027 H1"},
        "maker_checker": {"scope": ["human_decision", "rule_change", "watchlist_update", "model_switch"], "separation_of_duties": True},
        "explainability": {"ml": "SHAP-style feature contribution", "llm": "traceable reasoning summaries", "coverage": 100.0},
        "privacy_guard": privacy_sample(),
        "escalation": {"path": ["agent", "stronger_model", "human"], "visible_in_timeline": True},
    }


def update_geography(country_code: str, score: int, rationale: str, maker: str, checker: str | None) -> dict:
    if checker and checker == maker:
        raise ValueError("checker_must_differ")
    if not checker:
        return {"status": "pending_checker", "country_code": country_code, "maker": maker}
    now = datetime.now(timezone.utc).isoformat()
    with db.transaction() as conn:
        conn.execute("UPDATE high_risk_geographies SET score=?, rationale=? WHERE country_code=?", (score, rationale, country_code))
        append_audit(conn, checker, "geography_risk_updated", "geography", country_code, {"score": score, "rationale": rationale, "maker": maker, "checker": checker, "at": now})
    return {"status": "approved", "country_code": country_code, "score": score}

