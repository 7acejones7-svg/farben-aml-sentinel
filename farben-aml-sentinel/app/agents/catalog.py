from __future__ import annotations

from copy import deepcopy

AGENT_DEFINITIONS = [
    ("A0", "总调度器", "Orchestrator", "事件驱动编排并维护案件状态机", "Coordinates event-driven processing and maintains the case state machine", "—", "farben-orchestrator-v1", 0.0, 1000, 1.0),
    ("A1", "报文接入 Agent", "Ingestion Agent", "解析并标准化 ISO 20022 与 SWIFT 报文", "Parses and normalizes ISO 20022 and SWIFT messages", "L1", "local-parser-v2.4", 0.0, 350, 0.92),
    ("A2", "客户画像 Agent", "KYC-pKYC Agent", "构建客户 360° 画像并执行永续 KYC", "Builds 360° customer profiles and performs perpetual KYC", "L1", "farben-kyc-sim-v1.8", 0.1, 600, 0.88),
    ("A3", "名单筛查 Agent", "Screening Agent", "执行制裁、PEP 与负面新闻模糊筛查", "Performs fuzzy sanctions, PEP and adverse-media screening", "L1", "local-screening-v3.1", 0.0, 450, 0.91),
    ("A4", "规则监测 Agent", "Rules Agent", "执行 500+ AML 场景规则并生成原始警报", "Executes 500+ AML scenario rules and generates raw alerts", "L1", "farben-rules-2026.07", 0.0, 500, 0.90),
    ("A5", "图网络 Agent", "Graph Agent", "检测拆分、漏斗、环形、快进快出与集散网络", "Detects smurfing, funnel, circular, pass-through and mule networks", "L1", "farben-graph-sim-v2.2", 0.1, 900, 0.86),
    ("A6", "行为评分 Agent", "Behavior-ML Agent", "输出异常风险分与 SHAP 风格解释", "Produces anomaly risk scores and SHAP-style explanations", "L1", "farben-behavior-ml-v4.0", 0.0, 750, 0.84),
    ("A7", "案件调查 Agent", "Investigation Agent", "汇集证据、消歧实体并生成调查时间线", "Assembles evidence, resolves entities and builds an investigation timeline", "L2", "DeepSeek-V3-pinned", 0.1, 1500, 0.82),
    ("A8", "报告撰写 Agent", "SAR Drafting Agent", "生成中英双语 SAR/STR 监管叙述草稿", "Generates bilingual regulatory SAR/STR narrative drafts", "L2", "Qwen-Max/GPT-4o-pinned", 0.2, 1800, 0.85),
    ("A9", "质检校验 Agent", "QA-Judge Agent", "核验事实可追溯性与监管格式，最多重做两轮", "Validates fact traceability and regulatory format with up to two retries", "L2", "farben-qa-judge-v2.0", 0.0, 1200, 0.90),
    ("A10", "人工交接 Agent", "HITL Handoff Agent", "将证据包与建议推入人工复核队列", "Packages evidence and recommendations for human review", "L3", "farben-handoff-v1.3", 0.0, 500, 0.93),
]


def _manual(row: tuple) -> dict:
    agent_id, name_zh, name_en, duty_zh, duty_en, autonomy, model, temp, sla, threshold = row
    never_zh = "不执行最终监管申报，不擅自冻结账户，不绕过人工授权"
    never_en = "Never files with regulators, freezes accounts, or bypasses human authorization"
    return {
        "id": agent_id,
        "name": {"zh-CN": name_zh, "en-US": name_en},
        "duty": {"zh-CN": duty_zh, "en-US": duty_en},
        "boundary": {
            "does": {"zh-CN": duty_zh, "en-US": duty_en},
            "never": {"zh-CN": never_zh, "en-US": never_en},
        },
        "contract": {
            "input_schema": {"type": "object", "required": ["case_id", "correlation_id"], "properties": {"case_id": {"type": "string"}, "correlation_id": {"type": "string"}, "evidence": {"type": "object"}}},
            "output_schema": {"type": "object", "required": ["confidence", "conclusion", "evidence_refs"], "properties": {"confidence": {"type": "number", "minimum": 0, "maximum": 1}, "conclusion": {"type": "string"}, "evidence_refs": {"type": "array", "items": {"type": "string"}}}},
        },
        "model": {"primary": model, "fallback": "farben-local-safe-v1", "temperature": temp},
        "confidence_threshold": threshold,
        "escalation": {"zh-CN": f"低于 {threshold:.0%} 时切换强化模型；仍不足则转人工", "en-US": f"Below {threshold:.0%}, switch to the stronger model; otherwise escalate to human review"},
        "sla_ms": sla,
        "fallback": {"zh-CN": "超时 → 重试一次 → 切换备用模型 → 转人工", "en-US": "Timeout → retry once → switch fallback model → human review"},
        "autonomy": autonomy,
        "version": "2026.07.18",
        "updated_at": "2026-07-18",
    }


MANUALS = {row[0]: _manual(row) for row in AGENT_DEFINITIONS}


def list_agents() -> list[dict]:
    agents = []
    for index, row in enumerate(AGENT_DEFINITIONS):
        manual = MANUALS[row[0]]
        agents.append({
            "id": row[0], "name": manual["name"], "duty": manual["duty"],
            "autonomy": row[5], "status": "healthy", "queue_depth": (index * 3) % 8,
            "model": row[6], "confidence_threshold": row[9], "sla_ms": row[8],
            "last_heartbeat": "2026-07-18T09:00:00+08:00",
        })
    return agents


def get_manual(agent_id: str) -> dict | None:
    manual = MANUALS.get(agent_id.upper())
    return deepcopy(manual) if manual else None
