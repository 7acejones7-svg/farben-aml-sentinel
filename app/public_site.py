from __future__ import annotations

import html
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Literal
from urllib.parse import urljoin

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field, field_validator

from app import db

router = APIRouter()

PUBLIC_PATHS = (
    "",
    "solutions/transaction-monitoring",
    "platform/multi-agent",
    "deployment/ai-overlay",
    "trust/governance",
    "demo",
    "contact",
)

PAGE_META = {
    "home": {
        "en": ("AI-Powered AML Operations for Banks | Farben", "Connect explainable AI agents to your existing AML stack. Accelerate transaction monitoring, investigations, SAR drafting, governance and human review."),
        "zh": ("Farben AI AML：面向银行的智能反洗钱运营平台", "Farben AML Sentinel 以可解释多智能体连接现有银行系统，覆盖交易监测、调查、SAR 草拟、治理与人工复核。"),
    },
    "monitoring": {
        "en": ("AML Transaction Monitoring & Investigation | Farben", "Turn fragmented alerts into evidence-linked cases with AI-assisted transaction monitoring, graph analysis, behavioural risk and human approval."),
        "zh": ("AML 交易监测与智能调查解决方案 | Farben", "通过 AI 辅助交易监测、图谱分析、行为风险与人工审批，将分散告警转化为证据完整的案件。"),
    },
    "agents": {
        "en": ("Multi-Agent AI for Explainable AML Decisions | Farben", "See how specialist AML agents collaborate across KYC, sanctions, rules, graph risk, investigation, SAR, QA and orchestration."),
        "zh": ("可解释 AML 多智能体平台 | Farben", "了解专职 AML 智能体如何协同完成 KYC、制裁、规则、图谱风险、调查、SAR、质检与编排。"),
    },
    "overlay": {
        "en": ("AI Overlay for Existing Core Banking & AML Systems | Farben", "Add governed AI capabilities to your current banking stack through APIs, events and controlled deployment—without replacing the core."),
        "zh": ("面向现有核心银行与 AML 系统的 AI Overlay | Farben", "通过 API、事件流和受控部署为现有银行技术栈增加治理完备的 AI 能力，无需替换核心系统。"),
    },
    "governance": {
        "en": ("AML AI Governance, Explainability & Audit | Farben", "Keep humans accountable with evidence lineage, maker-checker review, model controls, immutable audit verification and responsible AI guardrails."),
        "zh": ("AML AI 治理、可解释性与审计 | Farben", "通过证据血缘、双人复核、模型控制、不可篡改审计校验与负责任 AI 护栏，确保人工最终负责。"),
    },
    "demo": {
        "en": ("Interactive AI AML Product Demonstration | Farben", "Explore six synthetic AML scenarios and a working multi-agent console spanning detection, investigation, SAR and human review."),
        "zh": ("Farben AI AML 交互式产品演示", "探索六类合成 AML 场景与可运行的多智能体控制台，完整覆盖检测、调查、SAR 与人工复核。"),
    },
    "contact": {
        "en": ("Talk to Farben About AI-Powered AML", "Discuss your AML operating model, integration environment and governance requirements with the Farben financial crime technology team."),
        "zh": ("联系 Farben：咨询 AI AML 解决方案", "与 Farben 金融犯罪技术团队交流您的 AML 运营模式、系统集成环境与治理要求。"),
    },
}

SEO_FAQS = {
    "monitoring": {
        "en": [("Does Farben replace an existing transaction monitoring system?", "Farben can operate as an AI overlay above existing systems or progressively take on selected workflows."), ("Does the system automatically file SARs?", "The demonstration produces drafts and recommendations. An authorised bank compliance officer retains final filing approval.")],
        "zh": [("Farben 是否替换现有交易监测系统？", "Farben 可作为 AI Overlay 接入现有系统，也可逐步承接特定流程。"), ("系统会自动提交 SAR 吗？", "演示系统仅生成草稿与建议，最终申报由获授权的银行合规人员批准。")],
    },
    "agents": {
        "en": [("Why use multiple AML agents?", "Separation of roles makes inputs, outputs, thresholds and escalation paths clearer, more testable and easier to audit."), ("Can an agent make a high-impact decision alone?", "No. Agents produce recommendations and evidence; authorised people own final disposition.")],
        "zh": [("为什么使用多个 AML 智能体？", "职责分离让每一步输入、输出、阈值和升级路径更清晰，也更便于测试和审计。"), ("智能体可以独立作出高风险决定吗？", "不能。智能体输出建议与证据，授权人工负责最终处置。")],
    },
    "overlay": {
        "en": [("Is a core banking replacement required?", "No. The AI Overlay is designed to enhance AML decisions while preserving the existing core."), ("Can deployment begin in read-only mode?", "Yes. A shadow-mode and controlled pilot can precede expansion based on validated results.")],
        "zh": [("是否需要更换核心银行系统？", "不需要。AI Overlay 的目标是在保留现有核心的前提下增强 AML 决策。"), ("可以先采用只读模式吗？", "可以。推荐从影子模式与受控试点开始，再依据验证结果扩大范围。")],
    },
    "governance": {
        "en": [("Who makes the final AML decision?", "Authorised financial-institution personnel own final disposition and filing; AI provides assistance."), ("Is the audit log verifiable?", "The demonstration uses hash-chain verification to check record order and integrity and exposes the verification result.")],
        "zh": [("最终 AML 决定由谁作出？", "获授权的金融机构人员负责最终处置与申报，AI 仅提供辅助。"), ("审计日志是否可验证？", "演示使用哈希链验证记录顺序与完整性，并显示校验结果。")],
    },
}

ROUTE_TO_PAGE = {
    "": "home",
    "solutions/transaction-monitoring": "monitoring",
    "platform/multi-agent": "agents",
    "deployment/ai-overlay": "overlay",
    "trust/governance": "governance",
    "demo": "demo",
    "contact": "contact",
}

AGENTS = [
    ("A1", "Data intake", "数据接入", "Normalises payments, customer and event data.", "规范化支付、客户与事件数据。"),
    ("A2", "KYC context", "KYC 画像", "Builds a customer risk context from verified records.", "基于已验证记录构建客户风险语境。"),
    ("A3", "Sanctions", "制裁筛查", "Evaluates sanctions and PEP proximity with evidence.", "以证据评估制裁与 PEP 关联风险。"),
    ("A4", "Rules", "规则引擎", "Runs policy-aligned deterministic scenarios.", "运行与政策一致的确定性监测场景。"),
    ("A5", "Network graph", "关系图谱", "Finds linked entities, devices and circular movement.", "识别关联实体、设备与循环资金路径。"),
    ("A6", "Behaviour", "行为风险", "Compares activity with customer and peer baselines.", "对比客户自身及同类群体行为基线。"),
    ("A7", "Investigation", "智能调查", "Assembles an evidence-led case hypothesis.", "形成以证据为核心的案件调查假设。"),
    ("A8", "SAR drafting", "SAR 草拟", "Produces bilingual narratives for expert review.", "为专家复核生成双语可疑活动报告草稿。"),
    ("A9", "Quality assurance", "质量检查", "Checks completeness, consistency and policy fit.", "检查完整性、一致性与政策适配。"),
    ("A10", "Human decision", "人工决策", "Routes recommendations to authorised reviewers.", "将建议送至具备权限的人工复核人员。"),
]

SCENARIOS = [
    ("01", "Structuring", "拆分交易", "Many sub-threshold payments converge into a linked network.", "多笔低于阈值的交易汇聚至关联网络。"),
    ("02", "Funnel activity", "漏斗账户", "Distributed deposits are rapidly consolidated and moved.", "分散入金快速归集并转移。"),
    ("03", "Circular movement", "循环交易", "Funds return through related entities with limited economic purpose.", "资金经关联实体循环回流，经济目的有限。"),
    ("04", "Dormant cross-border", "休眠跨境", "A quiet account suddenly initiates high-value cross-border activity.", "长期低活跃账户突然发起高额跨境活动。"),
    ("05", "Trade anomalies", "贸易异常", "Invoices, routes and payment behaviour diverge from expected trade.", "发票、路线与付款行为偏离正常贸易模式。"),
    ("06", "Explainable closure", "可解释排除", "Evidence supports a documented, reviewable false-positive closure.", "证据支持形成可记录、可复核的误报排除结论。"),
]


class InquiryRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=160)
    organization: str = Field(min_length=2, max_length=120)
    region: str = Field(min_length=2, max_length=80)
    message: str = Field(min_length=10, max_length=1500)
    locale: Literal["en", "zh"] = "en"
    consent: bool
    website: str = Field(default="", max_length=0)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid business email address")
        return value

    @field_validator("name", "organization", "region", "message")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


def _base_url(request: Request) -> str:
    forwarded_host = request.headers.get("x-forwarded-host")
    forwarded_proto = request.headers.get("x-forwarded-proto")
    if forwarded_host:
        return f"{forwarded_proto or request.url.scheme}://{forwarded_host}/"
    return str(request.base_url)


def _localized_path(path: str, locale: str) -> str:
    suffix = f"/{path}" if path else ""
    return f"/zh{suffix}" if locale == "zh" else (suffix or "/")


def _nav(locale: str, current: str) -> str:
    is_zh = locale == "zh"
    items = [
        ("agents", "Platform" if not is_zh else "平台", "platform/multi-agent"),
        ("monitoring", "Solutions" if not is_zh else "解决方案", "solutions/transaction-monitoring"),
        ("overlay", "Deployment" if not is_zh else "部署", "deployment/ai-overlay"),
        ("governance", "Governance" if not is_zh else "治理", "trust/governance"),
        ("demo", "Demo" if not is_zh else "演示", "demo"),
    ]
    links = "".join(
        f'<a href="{_localized_path(path, locale)}" class="nav-link{" is-active" if key == current else ""}">{label}</a>'
        for key, label, path in items
    )
    language_path = _localized_path(next(path for path, page in ROUTE_TO_PAGE.items() if page == current), "en" if is_zh else "zh")
    language = "EN" if is_zh else "中文"
    contact = _localized_path("contact", locale)
    return f"""
    <header class="site-header" data-header>
      <div class="shell header-inner">
        <a class="farben-lockup" href="{_localized_path('', locale)}" aria-label="Farben AML home">
          <span class="farben-wordmark">Farben</span><span class="farben-ticker">300925.SZ</span>
        </a>
        <button class="menu-button" type="button" aria-expanded="false" aria-controls="site-nav" data-menu-button><span></span><span></span></button>
        <nav id="site-nav" class="site-nav" aria-label="Primary navigation">
          {links}
          <a class="language-link" href="{language_path}" lang="{'en' if is_zh else 'zh-CN'}">{language}</a>
          <a class="button button-small magnetic" href="{contact}">{'咨询方案' if is_zh else 'Talk to Farben'} <span>↗</span></a>
        </nav>
      </div>
    </header>"""


def _footer(locale: str) -> str:
    is_zh = locale == "zh"
    return f"""
    <footer class="site-footer">
      <div class="shell footer-grid">
        <div>
          <a class="farben-lockup brand-footer" href="{_localized_path('', locale)}"><span class="farben-wordmark">Farben</span><span class="farben-ticker">300925.SZ</span></a>
          <p>{'以可解释、可治理的 AI，增强金融机构的反洗钱运营。' if is_zh else 'Explainable, governed AI for stronger financial crime operations.'}</p>
        </div>
        <div><h2>{'能力' if is_zh else 'Capabilities'}</h2><a href="{_localized_path('solutions/transaction-monitoring', locale)}">{'交易监测' if is_zh else 'Transaction monitoring'}</a><a href="{_localized_path('platform/multi-agent', locale)}">{'多智能体平台' if is_zh else 'Multi-agent platform'}</a><a href="{_localized_path('trust/governance', locale)}">{'AI 治理' if is_zh else 'AI governance'}</a></div>
        <div><h2>{'开始了解' if is_zh else 'Explore'}</h2><a href="{_localized_path('demo', locale)}">{'产品演示' if is_zh else 'Product demo'}</a><a href="/console">{'进入 AML 控制台' if is_zh else 'Open AML console'}</a><a href="{_localized_path('contact', locale)}">{'联系 Farben' if is_zh else 'Contact Farben'}</a></div>
        <div class="footer-note"><span class="eyebrow">{'演示声明' if is_zh else 'Demonstration notice'}</span><p>{'本网站的案例、名称、交易和指标均为合成演示数据，不代表客户结果、监管认可或生产承诺。' if is_zh else 'Cases, names, transactions and metrics on this site are synthetic demonstrations. They do not represent customer results, regulatory approval or production commitments.'}</p></div>
      </div>
      <div class="shell footer-bottom"><span>© 2026 Farben Information Technology.</span><span>{'Human accountable. AI assisted.' if not is_zh else '人工负责 · AI 辅助'}</span></div>
    </footer>"""


def _hero(locale: str, eyebrow: str, title: str, copy: str, visual: str = "signal") -> str:
    is_zh = locale == "zh"
    pre = "案件预分析" if is_zh else "Pre-analyse case"
    graph = "追踪实体网络" if is_zh else "Trace entity network"
    sar = "生成 SAR 草稿" if is_zh else "Draft SAR narrative"
    return f"""
    <section class="page-hero shell">
      <div class="hero-copy reveal">
        <span class="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{copy}</p>
        <div class="hero-actions"><a class="button magnetic" href="{_localized_path('contact', locale)}">{'咨询解决方案' if is_zh else 'Discuss your programme'} <span class="button-orb">↗</span></a><a class="watch-link" href="{_localized_path('demo', locale)}"><span class="play-orb">▶</span>{'查看产品演示' if is_zh else 'Watch the AML flow'}</a></div>
        <div class="hero-proof"><span class="proof-avatars" aria-hidden="true"><i>A1</i><i>A5</i><i>A8</i><i>A10</i></span><span>{'十个专职智能体协同，人工最终负责' if is_zh else 'Ten specialist agents. Human accountability retained.'}</span></div>
      </div>
      <div class="hero-visual {visual}" aria-label="{'Farben AI AML 智能体协同可视化' if is_zh else 'Farben AI AML agent collaboration visual'}">
        <div class="hero-aura"></div><div class="visual-grid"></div><div class="orbit orbit-one"></div><div class="orbit orbit-two"></div>
        <div class="ai-companion"><span class="companion-eye"></span><span class="companion-eye"></span><i></i><div><small>FARBEN</small><strong>AI AML</strong></div></div>
        <div class="agent-dot dot-a">A1</div><div class="agent-dot dot-b">A5</div><div class="agent-dot dot-c">A8</div><div class="agent-dot dot-d">A10</div>
        <button class="task-glass task-one" type="button" data-hero-task="pre_analysis"><span>AI</span><b>{pre}</b><small>{'加载证据上下文' if is_zh else 'Load evidence context'}</small></button>
        <button class="task-glass task-two" type="button" data-hero-task="network_hypothesis"><span>↗</span><b>{graph}</b><small>{'发现隐藏关联' if is_zh else 'Find hidden relationships'}</small></button>
        <button class="task-glass task-three" type="button" data-hero-task="sar_narrative"><span>✓</span><b>{sar}</b><small>{'保留人工审批' if is_zh else 'Keep human approval'}</small></button>
      </div>
    </section>"""


def _cta(locale: str, title: str, copy: str) -> str:
    return f"""<section class="shell cta-panel reveal"><div><span class="eyebrow">{'下一步' if locale == 'zh' else 'Next step'}</span><h2>{title}</h2><p>{copy}</p></div><div class="cta-actions"><a class="button button-light" href="{_localized_path('contact', locale)}">{'联系 Farben' if locale == 'zh' else 'Talk to Farben'} <span>↗</span></a><a class="text-link text-link-light" href="/console">{'进入交互控制台' if locale == 'zh' else 'Open the interactive console'} <span>→</span></a></div></section>"""


def _home(locale: str) -> str:
    z = locale == "zh"
    agent_cards = "".join(f'<article class="agent-card reveal"><span>{aid}</span><h3>{zh if z else en}</h3><p>{zhcopy if z else encopy}</p></article>' for aid, en, zh, encopy, zhcopy in AGENTS)
    scenario_cards = "".join(f'<article class="scenario-card reveal"><span>{num}</span><div><h3>{zh if z else en}</h3><p>{zhcopy if z else encopy}</p></div><i>↗</i></article>' for num, en, zh, encopy, zhcopy in SCENARIOS)
    if z:
        hero = _hero(locale, "面向受监管金融机构", "你的全流程<br><em>AI AML 智能副驾。</em>", "提出问题、预分析案件、追踪实体关系并生成可复核的 SAR 草稿。Farben 让十个专职智能体在同一条证据链上协同工作。")
        outcome_title = "不是替换核心，<br>而是增强每一个 AML 决策。"
        outcome_copy = "将分散的数据、规则和调查流程转化为一条证据连续、责任清晰的运营链路。每个智能体职责独立，每项建议均可回溯，最终决策始终由授权人员作出。"
    else:
        hero = _hero(locale, "Built for regulated finance", "Your all-in-one<br><em>AI AML copilot.</em>", "Ask, pre-analyse, trace entity networks and prepare review-ready SAR narratives. Farben brings ten specialist agents together on one defensible evidence chain.")
        outcome_title = "Enhance every AML decision.<br>Keep the core you trust."
        outcome_copy = "Turn fragmented data, rules and investigations into one evidence-continuous operating flow. Each agent has a bounded role, every recommendation is traceable, and authorised people retain the final decision."
    return f"""
    {hero}
    <section class="benchmark-band"><div class="shell benchmark-grid"><div><span class="eyebrow">{'合成演示基准' if z else 'Synthetic demonstration benchmarks'}</span><p>{'用于说明产品能力，不代表客户生产结果' if z else 'Illustrative product behaviour—not customer production results'}</p></div><div><strong>90%+</strong><span>{'自动化处理目标' if z else 'automation design target'}</span></div><div><strong>3.8 min</strong><span>{'演示调查用时' if z else 'demonstrated investigation'}</span></div><div><strong>100%</strong><span>{'决策链路可追溯' if z else 'decision traceability'}</span></div><div><strong>12 ms</strong><span>{'模拟模型切换' if z else 'simulated model failover'}</span></div></div></section>
    <section class="shell split-section"><div class="section-heading reveal"><span class="eyebrow">{'从告警到可辩护决策' if z else 'From alert to defensible decision'}</span><h2>{outcome_title}</h2></div><div class="outcome-copy reveal"><p>{outcome_copy}</p><div class="outcome-list"><div><span>01</span><b>{'整合上下文' if z else 'Unify context'}</b><small>{'客户、交易、制裁、设备与关系数据' if z else 'Customer, transaction, sanctions, device and network data'}</small></div><div><span>02</span><b>{'形成证据' if z else 'Build evidence'}</b><small>{'规则、模型和调查结论相互印证' if z else 'Rules, models and investigation conclusions reinforce one another'}</small></div><div><span>03</span><b>{'保留控制' if z else 'Retain control'}</b><small>{'人工审批、双人复核与完整审计' if z else 'Human approval, maker-checker controls and complete audit'}</small></div></div></div></section>
    <section class="dark-section"><div class="shell"><div class="section-heading section-heading-wide reveal"><span class="eyebrow">{'专职智能体 · 统一编排' if z else 'Specialists by design · orchestrated as one'}</span><h2>{'十个 AML 智能体，<br>一条完整决策链。' if z else 'Ten AML agents.<br>One accountable decision chain.'}</h2><p>{'从数据接入到人工决策，每个角色拥有明确边界、输入输出与升级规则。' if z else 'From data intake to human decision, every role has defined boundaries, inputs, outputs and escalation rules.'}</p></div><div class="agent-grid">{agent_cards}</div><a class="text-link text-link-light section-link" href="{_localized_path('platform/multi-agent', locale)}">{'了解多智能体平台' if z else 'Explore the multi-agent platform'} <span>→</span></a></div></section>
    <section class="shell scenarios-section"><div class="section-heading reveal"><span class="eyebrow">{'场景覆盖' if z else 'Typology coverage'}</span><h2>{'把复杂风险，转化为<br>可调查的线索。' if z else 'Turn complex behaviour<br>into investigable signals.'}</h2><p>{'六类合成场景展示不同风险路径、证据组合与人工处置结果。' if z else 'Six synthetic scenarios demonstrate distinct risk paths, evidence combinations and human outcomes.'}</p></div><div class="scenario-grid">{scenario_cards}</div></section>
    <section class="shell overlay-section"><div class="overlay-visual reveal"><div class="stack-label top">FARBEN AI AML</div><div class="stack-flow"><i></i><i></i><i></i><i></i></div><div class="stack-label middle">{'治理与决策层' if z else 'GOVERNED DECISION LAYER'}</div><div class="stack-connectors"><span>API</span><span>EVENTS</span><span>FILES</span><span>MQ</span></div><div class="stack-label bottom">CORE BANKING · KYC · CASES · DATA</div></div><div class="overlay-copy reveal"><span class="eyebrow">AI Overlay</span><h2>{'连接现有系统，<br>无需推倒重来。' if z else 'Connect what exists.<br>Transform what happens next.'}</h2><p>{'通过 API、事件流和受控连接器，把 Farben 的智能能力叠加到既有核心银行、KYC、交易监测和案件系统之上。' if z else 'Use APIs, events and governed connectors to add Farben intelligence above existing core banking, KYC, transaction monitoring and case systems.'}</p><a class="text-link" href="{_localized_path('deployment/ai-overlay', locale)}">{'查看部署方式' if z else 'See the deployment approach'} <span>→</span></a></div></section>
    <section class="trust-section"><div class="shell trust-grid"><div class="section-heading reveal"><span class="eyebrow">{'治理内建，而非后补' if z else 'Governance is part of the architecture'}</span><h2>{'让 AI 产生建议，<br>让人承担责任。' if z else 'AI recommends.<br>People remain accountable.'}</h2><p>{'证据血缘、解释理由、模型版本、置信度、审批动作与审计哈希共同形成可核验记录。' if z else 'Evidence lineage, rationale, model version, confidence, approvals and audit hashes form a verifiable record.'}</p><a class="button button-outline" href="{_localized_path('trust/governance', locale)}">{'了解信任与治理' if z else 'Explore trust and governance'} <span>↗</span></a></div><div class="control-grid"><article><span>01</span><h3>{'证据血缘' if z else 'Evidence lineage'}</h3><p>{'每项结论回链到交易、实体和检测信号。' if z else 'Every conclusion links back to transactions, entities and detection signals.'}</p></article><article><span>02</span><h3>{'双人复核' if z else 'Maker-checker'}</h3><p>{'高风险动作要求职责分离与授权审批。' if z else 'High-impact actions require separation of duties and authorised approval.'}</p></article><article><span>03</span><h3>{'模型控制' if z else 'Model control'}</h3><p>{'版本、阈值、调用和切换保持可见、可管理。' if z else 'Versions, thresholds, usage and failover remain visible and manageable.'}</p></article><article><span>04</span><h3>{'审计校验' if z else 'Audit verification'}</h3><p>{'哈希链帮助识别任何记录篡改或断点。' if z else 'Hash-chain verification helps expose tampering or broken records.'}</p></article></div></div></section>
    <section class="shell region-section"><div class="section-heading reveal"><span class="eyebrow">{'适应不同市场' if z else 'Designed for market adaptability'}</span><h2>{'全球方法，<br>本地化运营。' if z else 'A global operating model.<br>Adapted to local reality.'}</h2></div><div class="region-copy reveal"><p>{'面向尼日利亚、巴西、马来西亚、埃塞俄比亚等不同监管与运营环境进行架构设计，支持多语言、政策包配置、数据驻留和灵活部署。上述市场描述仅代表产品适配方向，不代表客户关系或监管背书。' if z else 'Architected for varied regulatory and operating environments, including Nigeria, Brazil, Malaysia and Ethiopia, with multilingual experiences, configurable policy packs, data-residency-aware patterns and flexible deployment. Market references indicate design suitability only; they do not imply customers or regulatory endorsement.'}</p><div class="region-list"><span>NIGERIA <i>NG</i></span><span>BRAZIL <i>BR</i></span><span>MALAYSIA <i>MY</i></span><span>ETHIOPIA <i>ET</i></span></div></div></section>
    {_cta(locale, '准备好查看完整决策链了吗？' if z else 'Ready to see the full decision chain?', '进入可运行的 AML 控制台，体验六类合成场景、十个智能体与人工复核。' if z else 'Enter the working AML console to explore six synthetic scenarios, ten specialist agents and human review.')}
    """


def _feature_page(locale: str, page: str) -> str:
    z = locale == "zh"
    data = {
        "monitoring": {
            "eyebrow": "交易监测与调查" if z else "Transaction monitoring & investigation",
            "title": "从分散告警到<em>完整证据链。</em>" if z else "From fragmented alerts to an <em>evidence-complete case.</em>",
            "copy": "把规则、客户画像、网络关系和行为风险统一到一个可复核的调查流程中。" if z else "Bring rules, customer context, network relationships and behavioural risk into one reviewable investigation flow.",
            "section": "围绕调查人员设计的端到端流程" if z else "An end-to-end flow designed around the investigator",
            "features": [("01", "统一信号" if z else "Unified signals", "关联交易、KYC、制裁、设备和地理风险。" if z else "Correlate transactions, KYC, sanctions, device and geographic risk."), ("02", "动态评分" if z else "Dynamic scoring", "结合规则命中、行为偏离与关系网络调整风险。" if z else "Adjust risk using rule hits, behavioural deviation and network context."), ("03", "调查工作台" if z else "Investigation workspace", "集中查看时间线、证据、智能体推理与建议。" if z else "Review timelines, evidence, agent reasoning and recommendations together."), ("04", "SAR 草拟" if z else "SAR drafting", "以案件证据生成可编辑的双语草稿。" if z else "Generate editable bilingual drafts grounded in case evidence."), ("05", "人工处置" if z else "Human disposition", "支持提交、排除、升级和补充资料等决定。" if z else "Support filing, closure, escalation and requests for more information."), ("06", "闭环学习" if z else "Controlled learning", "将经审批的处置结果反馈给策略与模型治理。" if z else "Return approved outcomes to strategy and model governance.")],
            "faq": [("Farben 是否替换现有交易监测系统？" if z else "Does Farben replace an existing transaction monitoring system?", "不需要。Farben 可作为 AI Overlay 接入现有系统，也可逐步承接特定流程。" if z else "It does not have to. Farben can operate as an AI overlay above existing systems or progressively take on selected workflows."), ("系统会自动提交 SAR 吗？" if z else "Does the system automatically file SARs?", "演示系统仅生成草稿与建议，最终申报由获授权的银行合规人员批准。" if z else "The demonstration produces drafts and recommendations. An authorised bank compliance officer retains final filing approval."), ("如何处理误报？" if z else "How are false positives handled?", "智能体组合客户背景、行为基线与关系证据，形成可解释的排除建议并保留人工复核。" if z else "Agents combine customer context, behavioural baselines and network evidence to support an explainable closure recommendation with human review.")],
        },
        "agents": {
            "eyebrow": "多智能体 AML 平台" if z else "Multi-agent AML platform",
            "title": "专职协作，<em>全程可解释。</em>" if z else "Specialist collaboration, <em>explainable end to end.</em>",
            "copy": "将复杂 AML 工作拆分给职责受控的智能体，再由统一编排层形成可审计建议。" if z else "Divide complex AML work among bounded specialist agents, then assemble an auditable recommendation through one orchestration layer.",
            "section": "分工明确，协同完整" if z else "Bounded roles. Complete collaboration.",
            "features": [(aid, zh if z else en, zhcopy if z else encopy) for aid, en, zh, encopy, zhcopy in AGENTS],
            "faq": [("为什么使用多个智能体？" if z else "Why use multiple agents?", "职责分离让每一步输入、输出、阈值和升级路径更清晰，也更便于测试和审计。" if z else "Separation of roles makes inputs, outputs, thresholds and escalation paths clearer, more testable and easier to audit."), ("智能体可以独立作出高风险决定吗？" if z else "Can an agent make a high-impact decision alone?", "不能。智能体输出建议与证据，授权人工负责最终处置。" if z else "No. Agents produce recommendations and evidence; authorised people own final disposition."), ("如何理解 AI 的推理？" if z else "How can teams understand the AI reasoning?", "案件记录展示证据引用、规则命中、特征贡献、置信度、模型版本和升级动作。" if z else "Case records expose evidence references, rule hits, feature contributions, confidence, model version and escalation actions.")],
        },
        "overlay": {
            "eyebrow": "AI Overlay 部署" if z else "AI Overlay deployment",
            "title": "保留核心系统，<em>升级 AML 运营。</em>" if z else "Keep the core. <em>Upgrade the AML operating layer.</em>",
            "copy": "通过标准接口和受控连接器接入现有技术栈，从只读观察开始，逐步扩展自动化。" if z else "Connect through standard interfaces and governed connectors, starting in read-only observation before expanding automation.",
            "section": "从连接到规模化的四个阶段" if z else "Four controlled phases from connection to scale",
            "features": [("01", "连接" if z else "Connect", "接入支付、KYC、名单、案件和数据平台。" if z else "Integrate payments, KYC, screening, case and data platforms."), ("02", "观察" if z else "Observe", "以影子模式运行，对比现有规则和调查结果。" if z else "Run in shadow mode and compare with existing rules and outcomes."), ("03", "建议" if z else "Recommend", "向分析人员提供证据、评分和下一步建议。" if z else "Give analysts evidence, scores and recommended next actions."), ("04", "扩展" if z else "Scale", "在审批、阈值与回退机制下逐步扩大自动化。" if z else "Expand automation under approvals, thresholds and fallback controls."), ("API", "开放接口" if z else "Open interfaces", "REST、事件、消息队列和受控文件交换。" if z else "REST, events, message queues and governed file exchange."), ("ISO", "金融消息" if z else "Financial messaging", "支持 ISO 20022、SWIFT 与卡交易数据模式。" if z else "Designed for ISO 20022, SWIFT and card-transaction data patterns.")],
            "faq": [("是否需要更换核心银行系统？" if z else "Is a core banking replacement required?", "不需要。AI Overlay 的目标就是在保留现有核心的前提下增强 AML 决策。" if z else "No. The AI Overlay is designed to enhance AML decisions while preserving the existing core."), ("可以先采用只读模式吗？" if z else "Can deployment begin in read-only mode?", "可以。推荐从影子模式与受控试点开始，再依据验证结果扩大范围。" if z else "Yes. A shadow-mode and controlled pilot can precede any expansion based on validated results."), ("如何处理模型故障？" if z else "What happens if a model fails?", "编排层支持健康检查、备用模型、超时控制和人工队列回退。" if z else "The orchestration layer supports health checks, alternate models, timeouts and fallback to human queues.")],
        },
        "governance": {
            "eyebrow": "信任、治理与审计" if z else "Trust, governance & audit",
            "title": "让每项 AI 建议，<em>都经得起追问。</em>" if z else "Make every AI recommendation <em>ready for scrutiny.</em>",
            "copy": "把责任、证据、模型行为和审批动作写入系统设计，而不是依赖事后说明。" if z else "Build accountability, evidence, model behaviour and approvals into the system design—not into an after-the-fact explanation.",
            "section": "从模型输出到人工责任的控制框架" if z else "A control framework from model output to human accountability",
            "features": [("01", "证据血缘" if z else "Evidence lineage", "结论链接到来源交易、客户、图谱和名单记录。" if z else "Conclusions link to source transactions, customers, graphs and screening records."), ("02", "可解释输出" if z else "Explainable output", "记录推理摘要、关键特征、置信度与限制。" if z else "Record reasoning summaries, key features, confidence and limitations."), ("03", "双人复核" if z else "Maker-checker", "关键配置与处置动作执行职责分离。" if z else "Separate duties for material configuration and disposition actions."), ("04", "模型运营" if z else "Model operations", "管理版本、健康度、使用量、切换与成本。" if z else "Manage versions, health, usage, failover and cost."), ("05", "审计哈希链" if z else "Audit hash chain", "通过连续校验帮助发现日志篡改。" if z else "Use continuous verification to help expose log tampering."), ("06", "隐私边界" if z else "Privacy boundaries", "在模型调用前执行字段最小化与脱敏。" if z else "Minimise and mask fields before model invocation.")],
            "faq": [("最终决定由谁作出？" if z else "Who makes the final decision?", "获授权的金融机构人员负责最终处置与申报，AI 仅提供辅助。" if z else "Authorised financial-institution personnel own final disposition and filing; AI provides assistance."), ("能否查看使用了哪个模型？" if z else "Can reviewers see which model was used?", "可以。轨迹记录模型与版本、调用阶段、置信度和升级结果。" if z else "Yes. Traces record the model and version, invocation stage, confidence and escalation outcome."), ("审计日志是否可验证？" if z else "Is the audit log verifiable?", "演示使用哈希链验证记录顺序与完整性，并显示校验结果。" if z else "The demonstration uses hash-chain verification to check record order and integrity and exposes the verification result.")],
        },
    }[page]
    if page == "monitoring":
        feature_rows = "".join(
            f'<button class="solution-row{" is-active" if index == 0 else ""}" type="button" data-solution-feature data-index="{index}" data-title="{html.escape(title)}" data-copy="{html.escape(copy)}" data-metric="{["8,000", "100%", "94%", "3.8m", "A1–A10", "4-eyes"][index]}"><span>{num}</span><b>{title}</b><i>↗</i></button>'
            for index, (num, title, copy) in enumerate(data["features"])
        )
        faq_items = "".join(f'<details><summary>{q}<span>+</span></summary><p>{a}</p></details>' for q, a in data["faq"])
        typed = "案件预分析|网络风险追踪|可解释调查" if z else "Alert intelligence|Network investigation|Defensible decisions"
        return f"""
        <section class="solution-hero">
          <div class="solution-grain"></div>
          <div class="shell solution-hero-inner reveal"><span class="eyebrow">{'FARBEN AML SOLUTION 01' if not z else 'FARBEN AML 解决方案 01'}</span><h1>{'让每一条告警，<br>成为<em>可辩护的决策。</em>' if z else 'Turn every alert into a<br><em>defensible decision.</em>'}</h1><p>{'从' if z else 'From'} <strong data-typewriter data-phrases="{typed}">{typed.split('|')[0]}</strong><span class="typing-cursor">|</span></p><div class="solution-intro"><span>{'交易监测 · 智能调查 · 人工责任' if z else 'Transaction monitoring · AI investigation · human accountability'}</span><a class="button magnetic" href="{_localized_path('demo', locale)}">{'查看产品流程' if z else 'Explore the product flow'} <span>↗</span></a></div></div>
          <div class="scroll-cue">{'向下探索' if z else 'SCROLL TO EXPLORE'} <i>↓</i></div>
        </section>
        <section class="solution-marquee" aria-label="Farben AML capabilities"><div><span>TRANSACTION INTELLIGENCE</span><i>✦</i><span>GRAPH INVESTIGATION</span><i>✦</i><span>HUMAN GOVERNANCE</span><i>✦</i><span>TRANSACTION INTELLIGENCE</span><i>✦</i><span>GRAPH INVESTIGATION</span><i>✦</i></div></section>
        <section class="shell solution-expertise"><div class="solution-list"><span class="eyebrow">{'能力系统' if z else 'Capability system'}</span><h2>{'六步完成<br>风险解释。' if z else 'Six moves from<br>signal to rationale.'}</h2>{feature_rows}</div><div class="solution-media" data-solution-media><div class="halftone"></div><div class="solution-orbit"><i></i><i></i><i></i><strong data-solution-metric>8,000</strong><small>{'证据对象' if z else 'EVIDENCE OBJECTS'}</small></div><div class="solution-media-copy"><span>ACTIVE CAPABILITY / <b data-solution-index>01</b></span><h3 data-solution-title>{data['features'][0][1]}</h3><p data-solution-copy>{data['features'][0][2]}</p></div></div></section>
        <section class="solution-stack"><div class="shell"><div class="section-heading reveal"><span class="eyebrow">{'完整案件链路' if z else 'The case journey'}</span><h2>{'一层一层，<br>把证据带到决策者面前。' if z else 'Layer by layer,<br>bring evidence to the decision.'}</h2></div><div class="stacking-cards"><article style="--stack:0"><span>01 / DETECT</span><h3>{'将行为转化为信号' if z else 'Turn behaviour into a signal'}</h3><p>{'规则、制裁、行为与关系网络共同形成风险语境。' if z else 'Rules, sanctions, behaviour and networks form a shared risk context.'}</p><b>120 ALERTS</b></article><article style="--stack:1"><span>02 / INVESTIGATE</span><h3>{'让智能体分工调查' if z else 'Let specialists investigate'}</h3><p>{'每个智能体输出证据、置信度、限制与升级动作。' if z else 'Each agent exposes evidence, confidence, limits and escalation.'}</p><b>10 AGENTS</b></article><article style="--stack:2"><span>03 / DECIDE</span><h3>{'让人工作出最终处置' if z else 'Keep final disposition human'}</h3><p>{'双人复核、SAR 草稿与审计链形成可核验结果。' if z else 'Maker-checker review, SAR drafting and audit form a verifiable outcome.'}</p><b>100% TRACEABLE</b></article></div></div></section>
        <section class="shell faq-section"><div class="section-heading reveal"><span class="eyebrow">FAQ</span><h2>{'合规团队关心的问题' if z else 'Questions compliance teams ask'}</h2></div><div class="faq-list reveal">{faq_items}</div></section>
        {_cta(locale, '从一条真实流程开始验证' if z else 'Validate Farben on one real operating flow', '选择高价值场景，在影子模式中验证数据、控制与运营结果。' if z else 'Choose a high-value use case and validate data, controls and operating outcomes in shadow mode.')}
        """
    feature_cards = "".join(f'<article class="feature-card reveal"><span>{num}</span><h3>{title}</h3><p>{copy}</p></article>' for num, title, copy in data["features"])
    faq_items = "".join(f'<details><summary>{q}<span>+</span></summary><p>{a}</p></details>' for q, a in data["faq"])
    return f"""
    {_hero(locale, data['eyebrow'], data['title'], data['copy'], page)}
    <section class="shell feature-section"><div class="section-heading section-heading-wide reveal"><span class="eyebrow">{'核心能力' if z else 'Core capabilities'}</span><h2>{data['section']}</h2></div><div class="feature-grid">{feature_cards}</div></section>
    <section class="process-band"><div class="shell process-grid"><div class="section-heading reveal"><span class="eyebrow">{'设计原则' if z else 'Operating principle'}</span><h2>{'速度不能以控制为代价。' if z else 'Speed should never come at the cost of control.'}</h2></div><div class="process-steps"><div><span>01</span><b>{'收集事实' if z else 'Collect facts'}</b><p>{'优先使用可验证的结构化证据。' if z else 'Prioritise verifiable, structured evidence.'}</p></div><div><span>02</span><b>{'形成建议' if z else 'Form a recommendation'}</b><p>{'明确展示置信度、依据与限制。' if z else 'Expose confidence, basis and limitations.'}</p></div><div><span>03</span><b>{'人工负责' if z else 'Keep people accountable'}</b><p>{'将关键动作交由授权角色审批。' if z else 'Route material actions to authorised roles.'}</p></div></div></div></section>
    <section class="shell faq-section"><div class="section-heading reveal"><span class="eyebrow">FAQ</span><h2>{'常见问题' if z else 'Questions compliance teams ask'}</h2></div><div class="faq-list reveal">{faq_items}</div></section>
    {_cta(locale, '讨论您的 AML 运营蓝图' if z else 'Map Farben to your AML operating model', '从现有系统、主要瓶颈和治理要求出发，确定适合的试点路径。' if z else 'Start with your current stack, operational bottlenecks and governance requirements to define a practical pilot.')}
    """


def _demo(locale: str) -> str:
    z = locale == "zh"
    cards = "".join(f'<article class="scenario-card"><span>{num}</span><div><h3>{zh if z else en}</h3><p>{zhcopy if z else encopy}</p></div><i>↗</i></article>' for num, en, zh, encopy, zhcopy in SCENARIOS)
    return f"""
    {_hero(locale, '可运行的合成演示' if z else 'A working synthetic demonstration', '在 35 秒内，走完一条<em>可解释 AML 决策链。</em>' if z else 'See an <em>explainable AML decision chain</em> unfold in 35 seconds.', '选择场景并进入 AML 控制台，查看十个智能体如何生成证据、风险评分、调查结论、SAR 草稿和人工复核建议。' if z else 'Choose a scenario and enter the AML console to see ten agents produce evidence, risk scoring, investigation findings, SAR drafts and human-review recommendations.', 'demo')}
    <section class="shell live-proof" data-live-proof><div class="section-heading reveal"><span class="eyebrow">{'当前演示数据' if z else 'Live demonstration dataset'}</span><h2>{'不是静态效果图，<br>而是可操作的产品流程。' if z else 'Not a static mock-up.<br>A product flow you can operate.'}</h2><p>{'页面将从本地演示后端读取最新合成数据规模。' if z else 'This page reads the current synthetic dataset directly from the local demonstration backend.'}</p></div><div class="proof-metrics"><div><strong data-proof="customers">600</strong><span>{'合成客户' if z else 'synthetic customers'}</span></div><div><strong data-proof="transactions">8,000</strong><span>{'合成交易' if z else 'synthetic transactions'}</span></div><div><strong data-proof="alerts">120</strong><span>{'风险告警' if z else 'risk alerts'}</span></div><div><strong data-proof="agents">10</strong><span>{'专职智能体' if z else 'specialist agents'}</span></div></div></section>
    <section class="dark-section demo-scenarios"><div class="shell"><div class="section-heading section-heading-wide reveal"><span class="eyebrow">{'选择调查场景' if z else 'Choose an investigation scenario'}</span><h2>{'六种路径，同一套治理标准。' if z else 'Six paths. One governance standard.'}</h2></div><div class="scenario-grid">{cards}</div><div class="demo-launch"><div><span class="status-dot"></span><b>{'本地演示后端已就绪' if z else 'Local demonstration backend ready'}</b><small>{'全部名称、交易和结果均为合成数据' if z else 'All names, transactions and outcomes are synthetic'}</small></div><a class="button button-light" href="/console">{'启动交互控制台' if z else 'Launch interactive console'} <span>↗</span></a></div></div></section>
    <section class="shell demo-notice"><span>!</span><div><h2>{'请在演示前了解' if z else 'Before you enter the demonstration'}</h2><p>{'该环境用于展示产品能力，不连接生产系统，不执行真实制裁筛查或监管申报。显示的处理时间和准确率为确定性合成演示结果，不构成生产承诺。' if z else 'This environment demonstrates product capabilities. It is not connected to production systems and performs no real sanctions screening or regulatory filing. Timing and accuracy figures are deterministic synthetic demonstration results, not production commitments.'}</p></div></section>
    """


def _contact(locale: str) -> str:
    z = locale == "zh"
    return f"""
    <section class="contact-hero shell"><div class="contact-copy reveal"><span class="eyebrow">{'联系 Farben' if z else 'Talk to Farben'}</span><h1>{'从您的 AML 现实出发，<em>设计下一步。</em>' if z else 'Start with your AML reality.<br><em>Design what comes next.</em>'}</h1><p>{'告诉我们现有系统、主要运营瓶颈和目标市场。我们将从集成、治理和试点范围三个方面展开交流。' if z else 'Tell us about your current stack, operating bottlenecks and target markets. We will frame the conversation around integration, governance and a practical pilot scope.'}</p><div class="contact-points"><div><span>01</span><p><b>{'现状梳理' if z else 'Current-state review'}</b>{'识别数据、流程与系统约束。' if z else 'Identify data, workflow and system constraints.'}</p></div><div><span>02</span><p><b>{'能力映射' if z else 'Capability mapping'}</b>{'将 Farben 能力对应到高价值场景。' if z else 'Map Farben capabilities to high-value use cases.'}</p></div><div><span>03</span><p><b>{'试点蓝图' if z else 'Pilot blueprint'}</b>{'明确范围、控制、成功指标与验证方式。' if z else 'Define scope, controls, success measures and validation.'}</p></div></div></div>
    <form class="contact-form reveal" data-contact-form novalidate><div class="form-intro"><span class="eyebrow">{'方案咨询' if z else 'Solution consultation'}</span><h2>{'请介绍您的需求' if z else 'Tell us what you are solving'}</h2><p>{'此本地演示仅保存提交内容，不会向外部系统发送。' if z else 'This local demonstration stores the submission only; it sends nothing to external systems.'}</p></div><div class="form-row"><label>{'姓名' if z else 'Name'}<input name="name" autocomplete="name" required minlength="2"></label><label>{'工作邮箱' if z else 'Business email'}<input name="email" type="email" autocomplete="email" required></label></div><label>{'机构' if z else 'Organisation'}<input name="organization" autocomplete="organization" required minlength="2"></label><label>{'所在地区' if z else 'Region / market'}<input name="region" autocomplete="country-name" placeholder="{'例如：马来西亚' if z else 'e.g. Malaysia'}" required></label><label>{'希望解决的问题' if z else 'What would you like to improve?'}<textarea name="message" rows="5" required minlength="10" placeholder="{'现有系统、主要瓶颈、目标场景……' if z else 'Current stack, main bottleneck, priority use case…'}"></textarea></label><input class="honeypot" name="website" tabindex="-1" autocomplete="off" aria-hidden="true"><label class="checkbox"><input type="checkbox" name="consent" required><span>{'我同意 Farben 为回复本次咨询而处理以上信息。' if z else 'I agree that Farben may process this information to respond to my enquiry.'}</span></label><input type="hidden" name="locale" value="{locale}"><button class="button" type="submit">{'提交咨询' if z else 'Submit enquiry'} <span>↗</span></button><p class="form-status" data-form-status role="status" aria-live="polite"></p></form></section>
    """


def _structured_data(request: Request, page: str, locale: str, title: str, description: str, faqs: list[tuple[str, str]] | None = None) -> str:
    base = _base_url(request)
    route = next(path for path, value in ROUTE_TO_PAGE.items() if value == page)
    page_url = urljoin(base, _localized_path(route, locale).lstrip("/"))
    organization = {"@type": "Organization", "@id": urljoin(base, "#organization"), "name": "Farben Information Technology", "url": base, "description": "Technology and digital transformation services for regulated industries."}
    software = {"@type": "SoftwareApplication", "name": "Farben AML Sentinel", "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "description": description, "provider": {"@id": urljoin(base, "#organization")}, "offers": {"@type": "Offer", "availability": "https://schema.org/OnlineOnly", "price": "0", "priceCurrency": "USD", "description": "Contact Farben for a scoped enterprise engagement."}}
    breadcrumb = {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Farben AML", "item": urljoin(base, _localized_path("", locale).lstrip("/"))}, {"@type": "ListItem", "position": 2, "name": title, "item": page_url}]}
    graph: list[dict] = [organization, software, breadcrumb]
    if faqs:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def render_page(request: Request, page: str, locale: str) -> HTMLResponse:
    title, description = PAGE_META[page][locale]
    route = next(path for path, value in ROUTE_TO_PAGE.items() if value == page)
    base = _base_url(request)
    canonical = urljoin(base, _localized_path(route, locale).lstrip("/"))
    en_url = urljoin(base, _localized_path(route, "en").lstrip("/"))
    zh_url = urljoin(base, _localized_path(route, "zh").lstrip("/"))
    social_image = urljoin(base, "assets/farben-aml-social.png")
    if page == "home":
        body = _home(locale)
    elif page in {"monitoring", "agents", "overlay", "governance"}:
        body = _feature_page(locale, page)
    elif page == "demo":
        body = _demo(locale)
    else:
        body = _contact(locale)
    structured = _structured_data(request, page, locale, title, description, SEO_FAQS.get(page, {}).get(locale))
    document = f"""<!doctype html>
<html lang="{'zh-CN' if locale == 'zh' else 'en'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="robots" content="index,follow,max-image-preview:large">
  <link rel="canonical" href="{html.escape(canonical)}">
  <link rel="alternate" hreflang="en" href="{html.escape(en_url)}">
  <link rel="alternate" hreflang="zh-CN" href="{html.escape(zh_url)}">
  <link rel="alternate" hreflang="x-default" href="{html.escape(en_url)}">
  <meta property="og:type" content="website"><meta property="og:site_name" content="Farben AML Sentinel"><meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(description)}"><meta property="og:url" content="{html.escape(canonical)}"><meta property="og:locale" content="{'zh_CN' if locale == 'zh' else 'en_US'}"><meta property="og:image" content="{html.escape(social_image)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Farben AML Sentinel public website">
  <meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{html.escape(title)}"><meta name="twitter:description" content="{html.escape(description)}"><meta name="twitter:image" content="{html.escape(social_image)}">
  <meta name="theme-color" content="#f7f8fb">
  <link rel="icon" type="image/png" href="/assets/farben-logo-reference.png">
  <link rel="stylesheet" href="/assets/public.css">
  <script type="application/ld+json">{structured}</script>
</head>
<body class="page-{page}">
  <a class="skip-link" href="#main">{'跳至主要内容' if locale == 'zh' else 'Skip to main content'}</a>
  {_nav(locale, page)}
  <main id="main">{body}</main>
  {_footer(locale)}
  <script src="/assets/public.js" defer></script>
  <script src="/assets/splash-cursor.js" defer></script>
</body>
</html>"""
    return HTMLResponse(document, headers={"Cache-Control": "public, max-age=300"})


@router.post("/api/public/contact", status_code=201)
def create_inquiry(payload: InquiryRequest):
    if not payload.consent:
        raise HTTPException(status_code=422, detail={"code": "consent_required"})
    inquiry_id = f"INQ-{uuid.uuid4().hex[:10].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO public_inquiries (id, name, email, organization, region, message, locale, consent, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (inquiry_id, payload.name, payload.email, payload.organization, payload.region, payload.message, payload.locale, int(payload.consent), created_at),
        )
    return {"status": "received", "reference_id": inquiry_id, "created_at": created_at}


@router.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots(request: Request):
    sitemap = urljoin(_base_url(request), "sitemap.xml")
    return f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /console\nDisallow: /docs/\nSitemap: {sitemap}\n"


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap(request: Request):
    base = _base_url(request)
    entries = []
    for path in PUBLIC_PATHS:
        en = urljoin(base, _localized_path(path, "en").lstrip("/"))
        zh = urljoin(base, _localized_path(path, "zh").lstrip("/"))
        for loc in (en, zh):
            entries.append(f"<url><loc>{html.escape(loc)}</loc><xhtml:link rel=\"alternate\" hreflang=\"en\" href=\"{html.escape(en)}\"/><xhtml:link rel=\"alternate\" hreflang=\"zh-CN\" href=\"{html.escape(zh)}\"/><xhtml:link rel=\"alternate\" hreflang=\"x-default\" href=\"{html.escape(en)}\"/></url>")
    xml = '<?xml version="1.0" encoding="UTF-8"?>' + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + "".join(entries) + "</urlset>"
    return Response(xml, media_type="application/xml")
