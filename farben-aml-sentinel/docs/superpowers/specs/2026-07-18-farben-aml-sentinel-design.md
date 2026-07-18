# Farben AML Sentinel — Backend-First Design

Date: 2026-07-18
Status: Approved for implementation

## 1. Objective

Build a deterministic, offline-capable, bilingual AML demonstration platform for Farben Information. The first release prioritizes complete backend behavior and a functional single-page operator console. It demonstrates ten specialist agents coordinated by an orchestrator, a human-decision endpoint, auditability, model operations, bank integration compatibility, and six reproducible financial-crime scenarios.

The product must not claim autonomous regulatory filing. AI supplies decision support and process automation; a bank compliance officer remains accountable for final action.

## 2. Chosen approach

Use a layered FastAPI monolith with SQLite and a native JavaScript single-page frontend.

Alternatives considered:

- A single-file prototype would be quicker initially but would not meet the required module boundaries or support later real-LLM integration cleanly.
- Microservices would isolate domains well but introduce unnecessary deployment and orchestration complexity for an offline sales demo.

The layered monolith keeps one-command startup and transactional consistency while preserving explicit domain boundaries.

## 3. Architecture

- `main.py`: application factory, startup seeding, static UI hosting, WebSocket registration.
- `api/`: HTTP and WebSocket transport. Routes validate input and delegate to services.
- `agents/`: bilingual agent catalog, manuals, deterministic reasoning adapters, and LLM provider interface.
- `orchestrator/`: case state machine, pipeline execution, confidence escalation, human handoff.
- `demo_engine/`: six fixed event scripts, playback sessions, speed/pause/resume/step/stop/jump/loop controls, WebSocket broadcasts.
- `data_seed/`: fixed-seed generation of customers, transactions, alerts, SARs, watchlists, cases, metrics, and governance records.
- `i18n/`: locale file loading and key validation for `zh-CN`, `en-US`, and `pt-BR`.
- `services/`: audit chain, LLM operations, integrations, review decisions, privacy, typology, red-team, digital-twin, KPI, and export logic.
- `static/`: functional SPA with no CDN or external assets.
- `tests/`: API, state synchronization, audit integrity, seed volume, i18n parity, and demo timing tests.

SQLite is the single source of truth. Service-layer transactions keep case state, review results, KPI counters, and audit records synchronized.

## 4. Data model

Core tables cover customers, transactions, alerts, cases, agent traces, SAR reports, audit logs, review actions, agents, models, model usage, integrations, typology candidates, maker-checker actions, demo sessions, and application metadata.

Seed generation uses a fixed seed and fixed reference timestamp. Minimum volumes are 600 customers, 8,000 transactions, 120 alerts, 15 bilingual SARs, 200 sanctioned entities, 300 PEP entities, and 150 adverse-news records. Suspicious transactions are distributed across all six demo typologies.

Large seed tables are generated algorithmically on first startup and reseed rather than stored as source fixtures.

## 5. Agent pipeline

The orchestrator enforces:

`NEW → ENRICHED → SCORED → INVESTIGATED → DRAFTED → QA_PASSED → HUMAN_REVIEW → CLOSED | FILED`

A1 through A10 each produce a structured trace with localized summaries, confidence, duration, model version, input/output snapshots, explanation data, and audit-chain entry. A6 supplies SHAP-style contributions; A7 supplies evidence and timeline; A8 generates bilingual SAR drafts; A9 validates facts and may retry up to twice; A10 creates the review package.

Confidence below an agent threshold produces a visible escalation event from the normal model to a stronger model and, if still unresolved, to human review.

## 6. Demo engine

Each scenario is a fixed event timeline containing offset, agent, action, localized narration, risk score, graph-node changes, case status, and structured input/output summaries. The default Smurfing Ring timeline lasts 35 seconds at 1x. Playback speed modifies only scheduling delays.

Each active session has independent state. REST controls mutate the session; `/ws/demo` streams snapshots and events. `/ws/live` streams deterministic alert events. Disconnects do not corrupt case data, and reconnecting clients receive the current snapshot.

## 7. Human review and maker-checker

The review queue is risk-sorted and includes SLA status. Decisions include archive, file, reject-to-agent, EDD escalation, and request-data. Final filing requires a reason, electronic signer identity, and a distinct checker identity. Administrative model switches and typology approvals create maker-checker records; a second distinct actor must approve before activation.

Successful review decisions update case state, KPI values, feedback counters, and audit chain within one database transaction.

## 8. Audit and governance

Every auditable record stores the previous hash and a SHA-256 digest of canonical record fields. Verification recomputes the complete chain and reports the first broken record. Prompt and response snapshots, model version, temperature, and latency are retained for simulated LLM calls.

Privacy Guard tokenizes PII before the LLM adapter and restores it afterward. Regulator mode is a read-only frontend state exposing audit, governance, HITL, and export sections while disabling mutations.

## 9. API and errors

All prompt-required endpoints are implemented. Additional endpoints support manuals, integration documentation, deployment modes, privacy samples, digital-twin replay, regulator exports, maker-checker approval, usage export, demo jump, and system health.

Errors use a stable envelope containing a machine code, localized message key, details, and request ID. Invalid identifiers return 404; validation problems return 422; maker-checker conflicts return 409; unauthorized regulator-mode mutations return 403. Unexpected failures are audited and return no stack trace to the browser.

## 10. Frontend

The SPA contains panels for dashboard, demo control, cases, review, agents, LLM operations, integrations, deployment, innovation/governance, and audit. Every backend capability has a visible control or data view. Locale switching reloads all labels and server content immediately and uses locale-aware number, currency, and date formatting.

The page includes Farben branding, the bilingual compliance disclaimer, and the synthetic-data notice. No external network asset is required.

## 11. Verification

Automated tests verify:

- Seed minimums, deterministic reseeding, and suspicious/normal distribution.
- Agent catalog/manual completeness and ten-trace case visibility.
- Required REST endpoint behavior and WebSocket event structure.
- Default demo duration and playback-state controls.
- Review decision synchronization across case, KPI, feedback, and audit.
- Maker-checker separation.
- Audit-chain success and deliberate-tamper failure.
- Locale key parity and absence of visible untranslated keys.
- One-command startup and static SPA availability.

Browser smoke testing exercises language switching, demo playback, case expansion, review, connection tests, LLM chaos drill, audit verification, and innovation controls.

## 12. Delivery

The deliverable is `outputs/farben-aml-sentinel/`, including source, tests, seed logic, locale files, configuration, README with complete API documentation and data dictionary, plus one-command launch scripts. The implementation remains offline by default and exposes provider/base URL/API key/model configuration fields for a later real-LLM phase.
