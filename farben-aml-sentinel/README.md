# Farben AML Sentinel

Farben AML Sentinel combines a bilingual, SEO-ready public website with a complete working AML product demonstration. The public website is the default experience at `/`; the AI AML Operations Copilot is available at `/console`.

Public website routes:

- English: `/`, `/solutions/transaction-monitoring`, `/platform/multi-agent`, `/deployment/ai-overlay`, `/trust/governance`, `/demo`, `/contact`
- Chinese: the same route structure under `/zh`
- Search support: unique metadata, canonical URLs, `hreflang`, JSON-LD, Open Graph, `robots.txt`, and `sitemap.xml`
- Conversion: a validated consultation form stored locally in SQLite with no external transmission

**Farben AML Sentinel — Multi-Agent Financial Crime Platform** is an offline, deterministic AML sales-demonstration system built for Farben Information. It runs a complete synthetic case lifecycle through ten specialist agents, retains a traceable decision trail, prepares bilingual SAR drafts, and ends at a two-person bank compliance review.

> AI supports decision-making and process automation. Final regulatory filing accountability remains with the bank compliance officer.

All data is synthetic for demonstration purposes.

## One-command start

Windows:

```powershell
.\start.bat
```

Then open <http://127.0.0.1:8000> for the public website or <http://127.0.0.1:8000/console> for the AML console.

Alternative:

```powershell
.\.venv\Scripts\python.exe main.py
```

Interactive OpenAPI documentation is available at <http://127.0.0.1:8000/api/docs>.

The included `.venv` is project-local. To rebuild it on another machine, create a Python 3.12 virtual environment and install `requirements.txt`.

## What is included

- Public English and Chinese AML capability website with seven SEO-focused pages per language.
- Three coordinated interface systems: a high-conversion public homepage, an editorial AML Solution experience, and a luxury-minimal AI operations console.
- Responsive navigation, a code-native Farben logo lockup, social preview image, semantic content, FAQs, structured data, and a dependency-free interactive cursor effect.
- Six evidence-linked AI Generate workflows: pre-analysis, risk brief, network hypothesis, SAR narrative, QA checklist, and remediation plan.
- FastAPI REST API and `/api/ws/demo` plus `/api/ws/live` WebSockets.
- SQLite database created and seeded automatically on first startup.
- Fixed seed `300925` and fixed reference time for reproducible sales demos.
- Eleven runtime roles: A0 orchestrator and A1–A10 specialist agents.
- Six 35-second deterministic scenario scripts with 1x, 2x, 3x, 5x, and 10x playback.
- Pause, resume, step, stop, jump-to-stage, and loop controls.
- Chinese and English user interface, manuals, narration, errors, and SAR content; Portuguese key-compatible placeholder.
- Human review queue with mandatory rationale, electronic identities, and maker-checker separation.
- SHA-256 chained audit records with full-chain verification.
- LLM registry, routing, usage, latency, cost, availability, drift, heartbeat, failover, and chaos drill.
- Integration catalog covering bank input, output, and infrastructure interfaces.
- AI Overlay/API/batch compatibility matrix for international, regional, and Huawei-ecosystem cores.
- Privacy Guard, digital twin, typology learning, red-team simulation, regulator view, confidence escalation, federated-learning roadmap, and dual explainability.
- Offline native-JavaScript operator console; no CDN, font, image, analytics, or external API.

## Publish as a public GitHub website

The repository includes a production `Dockerfile`, a Render Blueprint (`render.yaml`), and a GitHub Actions test workflow.

1. Push this folder to a GitHub repository.
2. In Render, choose **New + > Blueprint** and connect that repository.
3. Render detects `render.yaml`, builds the container, checks `/api/health`, and provides the public HTTPS address.

The free Blueprint intentionally uses ephemeral local storage. The synthetic AML database recreates itself automatically after a fresh deployment; no real customer data is expected or transmitted.

## Directory structure

```text
farben-aml-sentinel/
├── main.py                    FastAPI application and one-process launch
├── app/
│   ├── api/                   REST and WebSocket transport
│   ├── agents/                Agent catalog and bilingual manuals
│   ├── data_seed/             Deterministic synthetic data generator
│   ├── demo_engine/           Scenario scripts and playback scheduler
│   ├── i18n/                  Locale loader and zh/en/pt packs
│   ├── services/              Cases, audit, LLM Ops, integration, governance
│   ├── config.py              Local paths and settings loader
│   └── db.py                  SQLite schema and transaction boundary
├── config/settings.json       Seed and future real-LLM connection fields
├── static/                    Functional single-page operator console
├── data/farben_aml.db         Auto-generated SQLite database
├── docs/                      Design and data dictionary
├── tests/                     API and cross-module acceptance tests
├── requirements.txt
├── start.bat
└── start.ps1
```

## Deterministic data

On first startup, and after `POST /api/admin/reseed`, the system creates:

| Entity | Volume | Notes |
|---|---:|---|
| Customers | 600 | Individuals and companies across Nigeria, Brazil, Malaysia, UAE, and China; 12 PEP flags (2%) |
| Transactions | 8,000 | 90 days; 7 currencies; 5 channels; 95% normal and 5% injected suspicious patterns |
| Alerts | 120 | 82 AI-closed, 14 AI-processing, 11 human review, 7 filed, 6 false-positive archive |
| Cases | 30 | All contain A1–A10 reasoning traces |
| Agent traces | 300 | Confidence, duration, model, I/O snapshots, bilingual reasoning, escalation |
| SAR reports | 30 | Bilingual full narratives; at least 15 historical records required by the brief |
| Watchlists | 650 | 200 sanctions, 300 PEP, 150 adverse media |
| Typology candidates | 4 | Backtested challenger rules awaiting governance approval |

Six injected patterns are `smurfing`, `funnel`, `circular`, `dormant_crossborder`, `tbml`, and `false_positive`.

## Agent pipeline

The orchestrator enforces this state machine:

```text
NEW → ENRICHED → SCORED → INVESTIGATED → DRAFTED
    → QA_PASSED → HUMAN_REVIEW → CLOSED | FILED
```

A1–A6 are L1 autonomous triage/enrichment agents. A7–A9 produce L2 evidence, drafts, and QA results for validation. A10 packages the case for the L3 human decision. Any confidence failure records an escalation from the assigned model to a stronger model and then to a human reviewer.

Each manual at `GET /api/agents/{id}/manual` includes responsibility boundaries, JSON-Schema-level contracts, primary/fallback model, temperature, confidence threshold, escalation, SLA, fallback path, and version.

## API reference

### System and language

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health, offline mode, seed counts |
| POST | `/api/admin/reseed` | Rebuild the deterministic database |
| GET | `/api/i18n/{locale}` | `zh-CN`, `en-US`, or `pt-BR` locale pack |
| GET | `/api/i18n/validate` | Validate locale key parity |

### Agents and pipeline

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/agents` | Agent list, health, queue, model, threshold, SLA |
| GET | `/api/agents/{id}/manual` | Bilingual Agent manual and JSON contracts |
| POST | `/api/agents/{id}/restart` | Deterministic restart simulation |
| GET | `/api/pipeline/cases` | Filtered, searchable, paginated cases |
| GET | `/api/pipeline/cases/{id}` | Full case, evidence, transactions, SAR and all traces |
| POST | `/api/pipeline/ingest` | Manually inject and fully process a transaction |
| GET | `/api/sar/{id}?lang=zh\|en` | Bilingual SAR by SAR or case ID |
| GET | `/api/digital-twin/{case_id}` | Isolated historical case replay data |

### AI Generate Studio

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/ai/actions` | List the six supported evidence-linked generation workflows |
| POST | `/api/ai/generate` | Generate a governed bilingual case output with specialist traces and evidence references |

Generation body:

```json
{"case_id":"CASE-0001","action":"pre_analysis","locale":"en-US"}
```

`GET /api/pipeline/cases` query parameters: `page`, `size`, `status`, `min_risk`, and `search`.

### LLM operations

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/llm/registry` | Models, pinned versions, routing, deployment options |
| GET | `/api/llm/usage` | Agent/model usage, P50/P95, cost, 30-day availability, failovers |
| GET | `/api/llm/usage/export` | CSV usage report |
| POST | `/api/llm/switch` | Maker-checker governed primary-model switch |
| POST | `/api/llm/chaos-drill` | Simulate 12 ms failover with zero lost cases |

Model-switch body:

```json
{"model_id":"qwen-max","maker":"ops.maker","checker":"risk.checker"}
```

Omitting `checker` records a pending action. A checker identical to the maker is rejected with HTTP 409.

### Human review

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/review-queue` | Risk-sorted queue, SLA countdown, performance metrics |
| POST | `/api/review-queue/{id}/decide` | Archive, file, reject, EDD escalate, or request data |

Decision body:

```json
{
  "decision": "file",
  "reason": "Evidence reviewed and filing rationale confirmed",
  "maker": "maker.li",
  "checker": "checker.wang",
  "target_agent": null,
  "sar_text": null
}
```

Allowed decisions are `approve`, `file`, `reject`, `escalate`, and `request_data`. With both distinct identities supplied, case state, alert state, SAR state, KPI values, feedback counter, and audit chain update inside one SQLite transaction.

### Integrations and deployment

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/integrations` | Input/output/infrastructure connector catalog |
| POST | `/api/integrations/{id}/test` | Deterministic TLS/schema handshake |
| GET | `/api/integrations/{id}/docs` | Bilingual field contract and examples |
| GET | `/api/deployment-targets` | Core compatibility, modes, hardware, deployment forms |

The catalog includes CIF/ETL, accounts, Kafka/webhook transactions, ISO 20022, legacy SWIFT, NIBSS/PIX/DuitNow/EthSwitch, ISO 8583, mobile money, CTR, KYC/CDD, watchlists, case management, goAML/FinCEN, authorized core writeback, SIEM, notifications, SSO/LDAP/RBAC, and API-gateway controls.

### Demo

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/demo/scenarios` | Six scripts and five playback speeds |
| GET | `/api/demo/state` | Current or requested session snapshot |
| POST | `/api/demo/start` | Start `{scenario,speed,loop}` |
| POST | `/api/demo/pause` | Pause session clock |
| POST | `/api/demo/resume` | Resume session clock |
| POST | `/api/demo/step` | Emit exactly one next event while paused |
| POST | `/api/demo/stop` | Stop session |
| POST | `/api/demo/jump` | Jump to a numbered stage |
| WS | `/api/ws/demo` | Timeline, risk, graph, state, and narration stream |
| WS | `/api/ws/live` | Deterministic live synthetic alerts |

The default script offsets are `0, 2, 5, 8, 11, 15, 19, 23, 27, 30, 33, 35` seconds. Speed changes scheduling only; event content is unchanged.

### KPI, audit, and innovation

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/kpi/dashboard` | Automation, false positives, handling time, SAR QA, SLA, cost, backlog |
| GET | `/api/audit/log?verify=true` | Audit records and full SHA-256 chain verification |
| POST | `/api/privacy/sample` | PII tokenize/restore comparison |
| POST | `/api/redteam/inject` | Isolated novel-pattern capture report |
| GET | `/api/typology/candidates` | Challenger rules and backtest metrics |
| POST | `/api/typology/{id}/approve` | Maker-checker typology approval |
| GET | `/api/governance` | Regulator, privacy, federated, maker-checker, explainability snapshot |
| POST | `/api/geographies/{country_code}` | Maker-checker high-risk geography update |

## Data dictionary

| Table | Primary key | Important fields | Purpose |
|---|---|---|---|
| `customers` | `id` | bilingual names, type, occupation, nationality, risk, KYC, PEP, device, IP | Customer 360° source |
| `transactions` | `id` | customer/counterparty, time, amount, currency, channel, countries, scenario, message type | Payment and behavior history |
| `alerts` | `id` | transaction, case, status, risk, typology | Alert lifecycle |
| `cases` | `id` | customer, scenario, state, risk, recommendation, confidence, SLA, evidence JSON | Orchestrated case state |
| `agent_traces` | integer | case, Agent, sequence, duration, confidence, model, I/O JSON, bilingual reasoning, escalation | Explainability and audit trace |
| `sar_reports` | `id` | case, status, typology, amount, bilingual narratives, filed time | Draft/final SAR archive |
| `audit_logs` | `sequence` | timestamp, actor, action, entity, canonical payload, previous hash, record hash | Tamper-evident audit chain |
| `review_actions` | integer | case, decision, reason, maker, checker, status | Human decision and four-eyes evidence |
| `llm_models` | `id` | provider, version, deployment, health, availability, route role | Model registry/governance |
| `llm_usage` | integer | Agent, model, calls, tokens, P50/P95, success, cost | LLM operations metrics |
| `failover_events` | integer | time, from/to model, switch latency, loss, reason | Resilience evidence |
| `integrations` | `id` | bilingual names, protocol, direction, status, sync, throughput, field contract | Bank integration catalog |
| `watchlist` | `id` | type, name, aliases, country, update time | Synthetic sanctions/PEP/adverse media |
| `typology_candidates` | `id` | bilingual name, source case, hit rate, FP rate, approval identities | Challenger learning governance |
| `governance_actions` | `id` | action type, target, payload, maker, checker, status | Governed administrative actions |
| `high_risk_geographies` | country code | bilingual names, score, rationale | Editable geography-risk configuration |
| `app_meta` | key | value | Seed version and feedback counters |

The standalone dictionary is also available at `docs/DATA_DICTIONARY.md`.

## Audit integrity demonstration

Normal verification:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/audit/log?verify=true'
```

Optional tamper-evidence demo on a disposable/reseedable database:

1. Stop the server and make a copy of `data/farben_aml.db`.
2. Edit one `audit_logs.payload_json` value with any SQLite browser.
3. Restart and call the verification endpoint; `valid` is `false` and `broken_at` identifies the first damaged sequence.
4. Call `POST /api/admin/reseed` to restore the deterministic demo dataset and valid chain.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider
```

The test suite covers seed minimums and repeatability, all manuals, ten traces per case, manual ingestion, human-decision synchronization, maker-checker separation, tamper detection, demo scripts and controls, locale parity, integrations, LLM operations, innovation modules, static UI, and OpenAPI coverage.

## Real LLM phase

`config/settings.json` reserves:

```json
{
  "provider": "offline-simulator",
  "base_url": "",
  "api_key": "",
  "model": "farben-reasoning-sim-v1"
}
```

The current release never transmits data externally. A later implementation can replace the deterministic adapter with DeepSeek-, Qwen-, OpenAI-, or Anthropic-compatible providers while keeping Agent contracts, privacy tokenization, version pinning, prompt/response retention, failover, and audit behavior unchanged.
