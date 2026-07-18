# Farben AML Sentinel Data Dictionary

All tables live in `data/farben_aml.db`. Times are ISO 8601 strings. Boolean values use SQLite integers `0` and `1`. JSON columns use canonical UTF-8 JSON.

## Core entities

### `customers`

`id` is the synthetic CIF identifier. `name_zh` and `name_en` hold bilingual display names. `customer_type` is `individual` or `corporate`. `risk_level` is `low`, `medium`, or `high`. `kyc_status`, `pep`, `device_fingerprint`, and `ip_country` support pKYC and entity-resolution examples.

### `transactions`

Contains normalized payments with customer and counterparty, occurrence time, amount/currency, channel, origin/destination countries, scenario label, suspicious flag, and original message family. Supported currencies are NGN, BRL, MYR, USD, EUR, CNY, and AED. Supported demo channels are transfer, cash, card, wallet, and cross-border.

### `alerts`

Links a transaction and case to an alert state, risk score, typology, and lifecycle timestamps.

### `cases`

Stores the orchestrator state, risk, recommendation, aggregate confidence, SLA deadline, evidence package, and timestamps. `evidence_json` contains transaction references, entities, devices, countries, and graph counts.

### `agent_traces`

One row per specialist agent and case. It retains execution order, duration, confidence, pinned model version, JSON inputs/outputs, bilingual reasoning summary, and confidence-escalation result.

### `sar_reports`

Stores draft or filed report state, case/typology, summarized amount and currency, complete Chinese and English narratives, creation time, and filing time.

## Governance and operations

### `audit_logs`

Append-only logical sequence containing timestamp, actor, action, entity, canonical payload, previous digest, and current SHA-256 digest. Verification starts from the literal `GENESIS` value.

### `review_actions`

Human decision evidence with required rationale, maker identity, checker identity, pending/completed state, and timestamps.

### `llm_models`, `llm_usage`, `failover_events`

Model registry and operating evidence: provider, pinned version, deployment/residency, health, availability, route role, calls, tokens, latency percentiles, success, cost, and failover recovery.

### `integrations`

Bank connector catalog with localized names, protocol, direction, traffic status, latest sync, throughput, write-authorization flag, and field-level documentation JSON.

### `watchlist`

Synthetic sanctions, PEP, and adverse-media entities with aliases, country, and update timestamp.

### `typology_candidates`

Challenger patterns mined from confirmed cases. Includes backtest hit/false-positive rates and maker-checker approval identities.

### `governance_actions`

Generic administrative maker-checker evidence for model switches and future rule/watchlist changes.

### `high_risk_geographies`

Editable country score and rationale, protected by maker-checker workflow.

### `app_meta`

Seed number/reference time/version and human-feedback counters.
