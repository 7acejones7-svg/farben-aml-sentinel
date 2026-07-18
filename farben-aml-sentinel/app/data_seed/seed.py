from __future__ import annotations

import json
import random
from datetime import datetime, timedelta

from app import db
from app.agents.catalog import AGENT_DEFINITIONS
from app.config import REFERENCE_TIME, SEED
from app.services.audit import append_audit

REF = datetime.fromisoformat(REFERENCE_TIME)
SCENARIOS = ["smurfing", "funnel", "circular", "dormant_crossborder", "tbml", "false_positive"]
CURRENCIES = ["NGN", "BRL", "MYR", "USD", "EUR", "CNY", "AED"]
CHANNELS = ["transfer", "cash", "card", "wallet", "cross_border"]
COUNTRIES = ["NG", "BR", "MY", "ET", "CN", "AE", "GB", "US", "ZA", "SG"]
MESSAGE_TYPES = ["pacs.008", "pacs.002", "camt.052", "camt.053", "MT103", "MT202", "ISO8583"]

FIRST_NAMES = {
    "NG": ["Chinedu", "Amina", "Oluwaseun", "Ngozi", "Emeka"],
    "BR": ["Ana", "Mateus", "Beatriz", "João", "Camila"],
    "MY": ["Nur", "Aiman", "Siti", "Wei Ming", "Arjun"],
    "AE": ["Omar", "Layla", "Khalid", "Noor", "Yusuf"],
    "CN": ["Li Wei", "Wang Fang", "Chen Hao", "Zhang Min", "Liu Yang"],
}
LAST_NAMES = ["Okafor", "Silva", "Hassan", "Tan", "Lim", "Abdullah", "Zhang", "Liu", "Mwangi", "Pereira"]
OCCUPATIONS = ["Retail", "Importer", "Exporter", "Engineer", "Consultant", "Logistics", "Agriculture", "Technology", "Construction", "Hospitality"]


def _iso(value: datetime) -> str:
    return value.isoformat()


def _customer_rows(rng: random.Random) -> list[tuple]:
    rows = []
    nations = ["NG", "BR", "MY", "AE", "CN"]
    for idx in range(1, 601):
        nation = nations[(idx - 1) % len(nations)]
        first = rng.choice(FIRST_NAMES[nation])
        last = rng.choice(LAST_NAMES)
        company = idx % 5 == 0
        name_en = f"{first} {last}" if not company else f"{last} {rng.choice(['Trading', 'Holdings', 'Logistics', 'Foods'])} Ltd."
        name_zh = f"客户{idx:04d}·{name_en}"
        rows.append((
            f"CUS-{idx:04d}", name_zh, name_en, "corporate" if company else "individual",
            rng.choice(OCCUPATIONS), nation, _iso(REF - timedelta(days=rng.randint(120, 3000))),
            rng.choices(["low", "medium", "high"], [62, 30, 8])[0], "verified", 1 if idx <= 12 else 0,
            f"DEV-{rng.randint(1, 320):04d}", rng.choice(COUNTRIES),
        ))
    return rows


def _transaction_rows(rng: random.Random) -> list[tuple]:
    rows = []
    for idx in range(1, 8001):
        suspicious = idx > 7600
        scenario = SCENARIOS[(idx - 7601) % len(SCENARIOS)] if suspicious else "normal"
        customer_num = ((idx * 37) % 600) + 1
        counterparty_num = ((idx * 83 + 17) % 600) + 1
        occurred = REF - timedelta(days=rng.randint(0, 89), minutes=rng.randint(0, 1439))
        base = rng.uniform(25, 8500)
        if scenario == "smurfing": base = rng.uniform(8500, 9900)
        elif scenario in ("funnel", "dormant_crossborder"): base = rng.uniform(18000, 85000)
        elif scenario == "circular": base = rng.uniform(40000, 160000)
        elif scenario == "tbml": base = rng.uniform(90000, 400000)
        rows.append((
            f"TX-{idx:06d}", f"CUS-{customer_num:04d}", f"CUS-{counterparty_num:04d}", _iso(occurred),
            round(base, 2), CURRENCIES[idx % len(CURRENCIES)], CHANNELS[idx % len(CHANNELS)],
            COUNTRIES[idx % len(COUNTRIES)], COUNTRIES[(idx * 3 + 1) % len(COUNTRIES)], scenario, int(suspicious),
            MESSAGE_TYPES[idx % len(MESSAGE_TYPES)],
        ))
    return rows


def _case_rows(rng: random.Random) -> tuple[list[tuple], list[tuple], list[tuple]]:
    cases, traces, sars = [], [], []
    states = ["HUMAN_REVIEW", "INVESTIGATED", "QA_PASSED", "FILED", "CLOSED"]
    for idx in range(1, 31):
        case_id = f"CASE-{idx:04d}"
        scenario = SCENARIOS[(idx - 1) % len(SCENARIOS)]
        risk = 28 if scenario == "false_positive" else 72 + (idx * 7) % 27
        status = states[(idx - 1) % len(states)]
        if idx <= 8:
            status = "HUMAN_REVIEW"
        confidence = round(0.82 + ((idx * 3) % 16) / 100, 2)
        created = REF - timedelta(days=idx, hours=idx % 8)
        evidence = {
            "transaction_ids": [f"TX-{7600 + ((idx * 11 + j) % 400) + 1:06d}" for j in range(5)],
            "entities": 15 if scenario == "smurfing" else 4 + idx % 8,
            "devices": 2 + idx % 3,
            "countries": ["NG", "AE", "GB"] if scenario != "false_positive" else ["MY"],
            "graph": {"nodes": 18 + idx % 12, "edges": 31 + idx % 19},
        }
        cases.append((
            case_id, f"CUS-{((idx * 19) % 600) + 1:04d}", scenario, status, risk,
            "archive" if scenario == "false_positive" else "file_sar", confidence,
            _iso(created + timedelta(hours=4)), json.dumps(evidence, ensure_ascii=False), _iso(created), _iso(created + timedelta(minutes=4)),
        ))
        for seq, row in enumerate(AGENT_DEFINITIONS[1:], 1):
            agent_id = row[0]
            duration = 110 + ((idx * 71 + seq * 137) % 1650)
            trace_confidence = round(max(0.68, min(0.99, confidence - 0.05 + seq * 0.008)), 3)
            escalation = "stronger_model" if trace_confidence < row[9] and seq in (5, 7, 8) else "none"
            output = {"risk_score": min(99, max(12, risk - 26 + seq * 3)), "evidence_refs": evidence["transaction_ids"][:2], "decision": "continue" if seq < 10 else "human_review"}
            if agent_id == "A6":
                output["shap"] = [{"feature": "velocity", "contribution": 0.31}, {"feature": "network_density", "contribution": 0.27}, {"feature": "geo_risk", "contribution": 0.18}, {"feature": "baseline_deviation", "contribution": 0.14}]
            traces.append((case_id, agent_id, seq, _iso(created + timedelta(seconds=seq * 3)), duration, trace_confidence, row[6], json.dumps({"case_id": case_id, "evidence_count": seq + 2}), json.dumps(output), f"{row[1]}基于 {len(evidence['transaction_ids'])} 条证据形成可追溯结论，置信度 {trace_confidence:.1%}。", f"{row[2]} formed a traceable conclusion from {len(evidence['transaction_ids'])} evidence items with {trace_confidence:.1%} confidence.", escalation))
        sars.append((
            f"SAR-{idx:04d}", case_id, "filed" if status == "FILED" else "draft", scenario,
            round(sum(8500 + j * 1375 for j in range(8)), 2), CURRENCIES[idx % len(CURRENCIES)],
            f"法本 AML Sentinel 识别到与案件 {case_id} 相关的{scenario}模式。资金在多个关联账户间呈现异常速度、聚合与跨境转移。本文仅为 AI 辅助生成草稿，最终申报由银行合规官批准。",
            f"Farben AML Sentinel identified a {scenario} pattern associated with case {case_id}. Funds showed anomalous velocity, aggregation, and cross-border movement across linked accounts. This AI-assisted draft requires final approval by a bank compliance officer.",
            _iso(created + timedelta(minutes=3)), _iso(created + timedelta(hours=2)) if status == "FILED" else None,
        ))
    return cases, traces, sars


def _alert_rows() -> list[tuple]:
    statuses = (["AI_CLOSED"] * 82) + (["AI_PROCESSING"] * 14) + (["HUMAN_REVIEW"] * 11) + (["FILED"] * 7) + (["FALSE_POSITIVE"] * 6)
    rows = []
    for idx, status in enumerate(statuses, 1):
        created = REF - timedelta(hours=idx * 3)
        rows.append((f"ALT-{idx:04d}", f"TX-{7600 + ((idx * 3) % 400) + 1:06d}", f"CASE-{((idx - 1) % 30) + 1:04d}", status, 30 + (idx * 11) % 69, SCENARIOS[(idx - 1) % 6], _iso(created), _iso(created + timedelta(minutes=4))))
    return rows


def _integration_rows() -> list[tuple]:
    specs = [
        ("cif-rest", "input", "客户主数据 CIF", "Customer master data CIF", "REST / ETL"),
        ("accounts", "input", "账户与余额", "Accounts and balances", "REST"),
        ("transaction-stream", "input", "实时交易流", "Real-time transaction stream", "Kafka / Webhook"),
        ("iso20022", "input", "ISO 20022 支付报文", "ISO 20022 payment messages", "pacs.008 / pacs.002 / camt.052/053"),
        ("swift-legacy", "input", "SWIFT 存量报文", "Legacy SWIFT messages", "MT103 / MT202"),
        ("local-clearing", "input", "国内清算通道", "Domestic clearing rails", "NIBSS / PIX / DuitNow / EthSwitch"),
        ("card-switch", "input", "卡交易 Switch", "Card transaction switch", "ISO 8583"),
        ("mobile-money", "input", "移动钱包", "Mobile money", "Webhook"),
        ("cash-ctr", "input", "柜面现金与 CTR", "Teller cash and CTR", "Batch / REST"),
        ("kyc-cdd", "input", "KYC/CDD 与开户", "KYC/CDD and onboarding", "REST"),
        ("watchlists", "input", "制裁、PEP 与负面新闻", "Sanctions, PEP and adverse media", "Subscription feed"),
        ("case-management", "output", "案件管理系统", "Case management system", "Bidirectional REST"),
        ("fiu-gateway", "output", "监管申报网关", "Regulatory filing gateway", "goAML XML / FinCEN SAR"),
        ("core-writeback", "output", "核心系统回写", "Core-system writeback", "Authorized REST"),
        ("siem", "output", "SIEM 审计外送", "SIEM audit export", "Syslog / CEF"),
        ("notifications", "output", "邮件与短信告警", "Email and SMS alerts", "SMTP / SMS"),
        ("sso-ldap", "infrastructure", "SSO/LDAP 与 RBAC", "SSO/LDAP and RBAC", "OIDC / SAML / LDAP"),
        ("api-gateway", "infrastructure", "API 网关限流", "API gateway rate limiting", "REST gateway"),
    ]
    rows = []
    for idx, (iid, direction, zh, en, protocol) in enumerate(specs):
        status = ["green", "green", "green", "yellow", "green", "green", "yellow", "green", "green", "green", "green", "green", "yellow", "red", "green", "green", "green", "green"][idx]
        fields = [{"name": "correlation_id", "type": "string", "required": True, "description_zh": "全链路关联标识", "description_en": "End-to-end correlation identifier"}, {"name": "event_time", "type": "datetime", "required": True, "description_zh": "事件时间", "description_en": "Event timestamp"}, {"name": "payload", "type": "object", "required": True, "description_zh": "标准化业务负载", "description_en": "Normalized business payload"}]
        rows.append((iid, "banking", zh, en, protocol, direction, status, _iso(REF - timedelta(minutes=idx * 7)), 2500 + idx * 731, int(iid == "core-writeback"), json.dumps(fields, ensure_ascii=False)))
    return rows


def reseed() -> dict:
    rng = random.Random(SEED)
    db.initialize_schema()
    with db.transaction() as conn:
        for table in ["governance_actions", "typology_candidates", "high_risk_geographies", "watchlist", "integrations", "failover_events", "llm_usage", "llm_models", "review_actions", "audit_logs", "sar_reports", "agent_traces", "alerts", "cases", "transactions", "customers", "app_meta"]:
            conn.execute(f"DELETE FROM {table}")
        customers = _customer_rows(rng)
        transactions = _transaction_rows(rng)
        cases, traces, sars = _case_rows(rng)
        conn.executemany("INSERT INTO customers VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", customers)
        conn.executemany("INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", transactions)
        conn.executemany("INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?)", cases)
        conn.executemany("INSERT INTO agent_traces(case_id,agent_id,sequence,started_at,duration_ms,confidence,model_version,input_json,output_json,reasoning_zh,reasoning_en,escalation) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", traces)
        conn.executemany("INSERT INTO sar_reports VALUES(?,?,?,?,?,?,?,?,?,?)", sars)
        conn.executemany("INSERT INTO alerts VALUES(?,?,?,?,?,?,?,?)", _alert_rows())
        conn.executemany("INSERT INTO integrations VALUES(?,?,?,?,?,?,?,?,?,?,?)", _integration_rows())

        models = [
            ("deepseek-v3", "DeepSeek-V3", "DeepSeek", "2026.06-pinned", "bank-private-cloud", 1, 99.96, "primary-reasoning"),
            ("qwen-max", "Qwen-Max", "Alibaba Cloud", "2026.05-pinned", "bank-private-cloud", 1, 99.95, "zh-sar"),
            ("gpt-4o", "GPT-4o", "OpenAI-compatible", "2026.04-pinned", "farben-managed", 1, 99.94, "en-sar"),
            ("local-screening", "Farben Local Screening", "Farben", "3.1.0", "bank-local-gpu", 1, 99.99, "screening"),
            ("local-safe", "Farben Local Safe", "Farben", "1.0.0", "bank-local-cpu", 1, 99.99, "fallback"),
        ]
        conn.executemany("INSERT INTO llm_models VALUES(?,?,?,?,?,?,?,?)", models)
        usage = []
        for idx, row in enumerate(AGENT_DEFINITIONS[1:], 1):
            model_id = ["local-screening", "deepseek-v3", "local-screening", "local-safe", "deepseek-v3", "deepseek-v3", "deepseek-v3", "qwen-max", "deepseek-v3", "local-safe"][idx - 1]
            usage.append((row[0], model_id, 220 + idx * 37, 150000 + idx * 43210, 95 + idx * 21, 330 + idx * 47, round(99.5 + idx * 0.03, 2), round(4.2 + idx * 0.83, 2)))
        conn.executemany("INSERT INTO llm_usage(agent_id,model_id,calls,tokens,p50_ms,p95_ms,success_rate,estimated_cost) VALUES(?,?,?,?,?,?,?,?)", usage)
        conn.execute("INSERT INTO failover_events(occurred_at,from_model,to_model,switch_ms,cases_lost,reason) VALUES(?,?,?,?,?,?)", ("2026-07-12T03:41:00+08:00", "deepseek-v3", "local-safe", 12, 0, "primary model timeout"))

        for idx in range(1, 651):
            list_type = "sanctions" if idx <= 200 else "pep" if idx <= 500 else "adverse_media"
            conn.execute("INSERT INTO watchlist VALUES(?,?,?,?,?,?)", (f"WL-{idx:04d}", list_type, f"Synthetic Entity {idx:04d}", json.dumps([f"S. Entity {idx}", f"Entity-{idx}"]), COUNTRIES[idx % len(COUNTRIES)], REFERENCE_TIME))
        for idx in range(1, 5):
            conn.execute("INSERT INTO typology_candidates VALUES(?,?,?,?,?,?,?,?,?,?)", (f"TYPO-{idx:03d}", f"挑战者规则 {idx}：跨通道速度聚集", f"Challenger rule {idx}: cross-channel velocity clustering", f"CASE-{idx:04d}", round(0.74 + idx * 0.04, 2), round(0.18 - idx * 0.02, 2), "pending", None, None, REFERENCE_TIME))
        geos = [("IR", "伊朗", "Iran", 95, "sanctions exposure"), ("KP", "朝鲜", "North Korea", 99, "sanctions exposure"), ("MM", "缅甸", "Myanmar", 82, "jurisdiction risk"), ("SY", "叙利亚", "Syria", 93, "sanctions exposure"), ("YE", "也门", "Yemen", 80, "conflict risk")]
        conn.executemany("INSERT INTO high_risk_geographies VALUES(?,?,?,?,?)", geos)
        conn.executemany("INSERT INTO app_meta(key,value) VALUES(?,?)", [("seed", str(SEED)), ("reference_time", REFERENCE_TIME), ("seed_version", "2026.07.18"), ("human_corrections_month", "23")])
        append_audit(conn, "system", "database_reseeded", "system", "seed", {"seed": SEED, "customers": 600, "transactions": 8000, "alerts": 120}, REFERENCE_TIME)
        for idx in range(1, 31):
            append_audit(conn, "A0", "case_seeded", "case", f"CASE-{idx:04d}", {"deterministic": True}, _iso(REF + timedelta(seconds=idx)))
    return counts()


def counts() -> dict:
    result = {}
    for table in ["customers", "transactions", "alerts", "cases", "agent_traces", "sar_reports", "watchlist", "audit_logs"]:
        result[table] = db.fetch_one(f"SELECT COUNT(*) AS count FROM {table}")["count"]
    result["seed"] = SEED
    return result


def ensure_seeded() -> dict:
    db.initialize_schema()
    meta = db.fetch_one("SELECT value FROM app_meta WHERE key='seed_version'")
    if not meta or meta["value"] != "2026.07.18":
        return reseed()
    return counts()
