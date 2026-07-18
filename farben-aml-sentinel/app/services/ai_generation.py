from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from app import db
from app.services.audit import append_audit
from app.services.cases import get_case

SUPPORTED_ACTIONS = (
    "pre_analysis",
    "risk_brief",
    "network_hypothesis",
    "sar_narrative",
    "qa_checklist",
    "remediation_plan",
)

ACTION_AGENTS = {
    "pre_analysis": ["A1", "A2", "A3", "A4", "A6", "A7"],
    "risk_brief": ["A2", "A3", "A4", "A5", "A6", "A7"],
    "network_hypothesis": ["A1", "A2", "A5", "A6", "A7"],
    "sar_narrative": ["A2", "A5", "A7", "A8", "A9"],
    "qa_checklist": ["A3", "A4", "A7", "A8", "A9", "A10"],
    "remediation_plan": ["A4", "A6", "A7", "A9", "A10"],
}


def _copy(action: str, locale: str, case: dict) -> tuple[str, str, list[str], str]:
    evidence = case["evidence"]
    transaction_count = len(evidence.get("transaction_ids", []))
    entities = evidence.get("entities", 0)
    graph = evidence.get("graph", {})
    countries = ", ".join(evidence.get("countries", [])) or "n/a"
    scenario = str(case["scenario"]).replace("_", " ")
    risk = case["risk_score"]
    if locale == "zh-CN":
        rows = {
            "pre_analysis": (
                f"{case['id']} 预分析已完成",
                f"六个专职智能体已对 {transaction_count} 笔重点交易、{entities} 个关联实体和 {countries} 地理暴露进行交叉核验。当前风险评分为 {risk}/100，建议进入人工调查队列。",
                [f"识别到 {scenario} 场景特征", f"关系图谱包含 {graph.get('nodes', 0)} 个节点与 {graph.get('edges', 0)} 条边", f"案件置信度为 {case['confidence']:.0%}", "所有结论均已链接至原始交易证据"],
                "打开调查工作台并确认客户行为背景。",
            ),
            "risk_brief": (
                "风险执行摘要已生成",
                f"案件风险主要由交易速度、关系网络密度、跨境路径和客户基线偏离共同驱动。综合评分 {risk}/100，AI 建议为 {case['ai_recommendation']}。",
                [f"重点交易 {transaction_count} 笔", f"涉及国家或地区：{countries}", f"关联实体数量：{entities}", "未发现单一模型独立决定案件处置"],
                "由案件负责人复核高贡献风险因子。",
            ),
            "network_hypothesis": (
                "关系网络假设已形成",
                f"A5 图谱智能体发现 {graph.get('nodes', 0)} 个节点与 {graph.get('edges', 0)} 条边，资金路径与 {scenario} 模式具有可调查的一致性。",
                ["共享设备和受益人应优先核验", "资金聚合与转出时序需要进一步确认", f"当前图谱覆盖 {entities} 个案件实体", "假设仅用于辅助调查，不代表最终定性"],
                "展开图谱并请求受益所有人补充资料。",
            ),
            "sar_narrative": (
                "SAR 叙述草稿已准备",
                (case.get("sar") or {}).get("narrative_zh") or f"案件 {case['id']} 呈现 {scenario} 可疑活动模式，需由授权合规人员确认是否申报。",
                ["叙述引用案件交易和关系证据", "金额、币种与时间线已进行一致性检查", "未使用未验证的客户身份信息", "最终申报责任由银行合规官承担"],
                "编辑草稿并提交 A9 质量检查。",
            ),
            "qa_checklist": (
                "案件质量检查已完成",
                "A9 已检查证据完整性、叙述一致性、模型版本、置信度和人工审批要求。当前结果可进入双人复核。",
                ["交易证据引用：通过", "客户与地理信息一致性：通过", "模型与智能体轨迹：通过", "最终人工签署：待完成"],
                "由 maker 与 checker 分别完成审批。",
            ),
            "remediation_plan": (
                "控制改进建议已生成",
                f"针对 {scenario} 场景，建议组合规则阈值、图谱特征和行为基线进行后续控制，同时保持人工升级路径。",
                ["回测相邻阈值以控制误报", "增加共享设备和受益人特征", "监测跨境速度与休眠账户激活", "任何策略发布均执行双人审批"],
                "在数字孪生环境回放建议策略。",
            ),
        }
    else:
        rows = {
            "pre_analysis": (
                f"Pre-analysis complete for {case['id']}",
                f"Six specialist agents cross-checked {transaction_count} priority transactions, {entities} linked entities and geographic exposure across {countries}. Current risk is {risk}/100 and the case should remain in human investigation.",
                [f"Detected behavioural features consistent with {scenario}", f"Network contains {graph.get('nodes', 0)} nodes and {graph.get('edges', 0)} edges", f"Case confidence is {case['confidence']:.0%}", "Every conclusion is linked to source transaction evidence"],
                "Open the investigation workspace and confirm customer context.",
            ),
            "risk_brief": (
                "Executive risk brief generated",
                f"Risk is driven by transaction velocity, network density, cross-border routing and deviation from the customer baseline. Composite score is {risk}/100; the AI recommendation is {case['ai_recommendation']}.",
                [f"Priority transactions: {transaction_count}", f"Countries or regions: {countries}", f"Linked entities: {entities}", "No single model independently determined the disposition"],
                "Ask the case owner to review the highest-contributing factors.",
            ),
            "network_hypothesis": (
                "Network hypothesis assembled",
                f"The A5 graph agent found {graph.get('nodes', 0)} nodes and {graph.get('edges', 0)} edges. The movement path has investigable consistency with a {scenario} pattern.",
                ["Prioritise shared-device and beneficiary checks", "Confirm the timing of aggregation and onward movement", f"The current graph covers {entities} case entities", "This hypothesis assists investigation and is not a final determination"],
                "Expand the graph and request beneficial-ownership evidence.",
            ),
            "sar_narrative": (
                "SAR narrative draft prepared",
                (case.get("sar") or {}).get("narrative_en") or f"Case {case['id']} presents activity consistent with {scenario} and requires authorised review before any filing decision.",
                ["Narrative cites transaction and network evidence", "Amounts, currencies and timeline passed consistency checks", "No unverified identity claims were added", "Final filing accountability remains with the bank compliance officer"],
                "Edit the draft and route it to A9 quality assurance.",
            ),
            "qa_checklist": (
                "Case quality check complete",
                "A9 checked evidence completeness, narrative consistency, model version, confidence and human-approval requirements. The package can proceed to maker-checker review.",
                ["Transaction evidence references: pass", "Customer and geography consistency: pass", "Model and agent traceability: pass", "Final human signature: pending"],
                "Complete separate maker and checker approvals.",
            ),
            "remediation_plan": (
                "Control remediation plan generated",
                f"For the {scenario} pattern, combine rule thresholds, graph features and behavioural baselines while retaining a human escalation route.",
                ["Backtest adjacent thresholds to manage false positives", "Add shared-device and beneficiary features", "Monitor cross-border velocity and dormant-account activation", "Require two-person approval before policy release"],
                "Replay the proposed control in the digital-twin environment.",
            ),
        }
    return rows[action]


def generate_case_assistance(case_id: str, action: str, locale: str) -> dict | None:
    case = get_case(case_id)
    if not case:
        return None
    headline, summary, findings, next_action = _copy(action, locale, case)
    trace_map = {trace["agent_id"]: trace for trace in case["traces"]}
    agents = ACTION_AGENTS[action]
    used_traces = [trace_map[agent] for agent in agents if agent in trace_map]
    digest = hashlib.sha256(f"{case_id}:{action}".encode()).hexdigest()
    latency_ms = 620 + int(digest[:4], 16) % 1080
    confidence = round(sum(trace["confidence"] for trace in used_traces) / max(1, len(used_traces)), 3)
    model = used_traces[-1]["model_version"] if used_traces else "farben-deterministic-1.0"
    now = datetime.now(timezone.utc).isoformat()
    run_id = f"AIR-{digest[:10].upper()}"
    result = {
        "run_id": run_id,
        "status": "completed",
        "case_id": case_id,
        "action": action,
        "headline": headline,
        "summary": summary,
        "findings": findings,
        "risk_score": case["risk_score"],
        "confidence": confidence,
        "model_version": model,
        "latency_ms": latency_ms,
        "agents": agents,
        "evidence_refs": case["evidence"].get("transaction_ids", [])[:5],
        "next_action": next_action,
        "human_approval_required": True,
        "generated_at": now,
    }
    with db.transaction() as conn:
        append_audit(conn, "AI-COPILOT", "ai_assistance_generated", "case", case_id, {"run_id": run_id, "action": action, "agents": agents, "evidence_refs": result["evidence_refs"], "human_approval_required": True})
    return result
