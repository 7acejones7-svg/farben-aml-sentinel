# Farben AML Public Website Design Specification

## Objective

Transform Farben AML Sentinel from a console-first demonstration into a public, search-engine-friendly independent website that communicates Farben's AML capabilities to banks, fintechs, regulators, and compliance leaders. Preserve the existing functional AML demonstration as a high-intent product experience at `/console`.

## Positioning

Farben AML Sentinel is presented as an AI-powered AML operations layer that connects to existing core banking and compliance systems. The core promise is faster, explainable investigation without requiring a rip-and-replace programme.

All performance numbers are labelled as synthetic demonstration benchmarks or design targets. Market references describe suitability for regulated environments in Nigeria, Brazil, Malaysia, and Ethiopia; they do not imply customer relationships, certifications, regulatory approval, or production results.

## Audiences and Search Intent

1. Bank AML and compliance leaders searching for transaction monitoring, investigation, sanctions screening, case management, and SAR automation capabilities.
2. Technology and operations leaders evaluating an AI overlay for existing core banking and AML stacks.
3. Risk, model governance, and audit teams evaluating explainability, human oversight, lineage, and evidence controls.
4. Regional banking teams seeking multilingual and market-adaptable AML operations.

## Information Architecture

English is the default public language. Every core page has a Chinese equivalent under `/zh`.

| English route | Chinese route | Search intent |
| --- | --- | --- |
| `/` | `/zh` | AI-powered AML platform and overview |
| `/solutions/transaction-monitoring` | `/zh/solutions/transaction-monitoring` | AML transaction monitoring and investigations |
| `/platform/multi-agent` | `/zh/platform/multi-agent` | Multi-agent AML orchestration and explainability |
| `/deployment/ai-overlay` | `/zh/deployment/ai-overlay` | AML integration without core replacement |
| `/trust/governance` | `/zh/trust/governance` | AI governance, auditability, human review |
| `/demo` | `/zh/demo` | Interactive AML product demonstration |
| `/contact` | `/zh/contact` | Lead conversion and solution consultation |
| `/console` | `/console` | Existing functional product console |

The global header exposes Platform, Solutions, Deployment, Governance, Demo, language switch, and a consultation CTA. The footer repeats the architecture, contains a synthetic-data notice, and links to the console.

## Homepage Narrative

1. Hero: outcome-led value proposition, two CTAs, and an abstract operations-control visual.
2. Credibility strip: capabilities and synthetic demonstration benchmarks, clearly disclosed.
3. Problem-to-outcome story: reduce investigation friction while preserving human accountability.
4. Multi-agent capability grid: ingestion, KYC, sanctions, rules, graph, behavioural risk, investigation, SAR, QA, and orchestration.
5. Six representative typologies: rapid movement, structuring, sanctions proximity, mule behaviour, trade anomalies, and shared beneficiary networks.
6. AI Overlay deployment: connect, observe, recommend, and scale without replacing the core.
7. Governance: evidence lineage, explainability, maker-checker review, model controls, and immutable audit verification.
8. Regional readiness: multilingual, configurable policy packs, data-residency-aware architecture, and adaptable deployment patterns.
9. Conversion CTA: launch the interactive demonstration or request a consultation.

## Page-Specific Content

Each subpage has a distinct H1, metadata, body copy, FAQ, and CTA. Transaction Monitoring focuses on the alert-to-case workflow. Multi-Agent focuses on role separation, orchestration, and traceability. AI Overlay focuses on connectors, APIs, deployment phases, and fail-safe isolation. Governance focuses on human control, lineage, audit, model operations, and responsible AI. Demo explains that all data and benchmarks are synthetic and leads to `/console`. Contact contains a locally stored consultation form without sending external messages.

## Visual System

- Direction: global enterprise fintech, confident and restrained rather than an administration dashboard.
- Palette: deep navy foundation, cyan/teal signals, warm lime accent for positive states, and off-white content surfaces.
- Typography: system-first sans serif with strong display sizing, compact labels, and readable long-form copy.
- Graphics: CSS-built risk signals, agent network, transaction paths, and control layers. No stock imagery is required.
- Motion: subtle reveal and signal motion, disabled when reduced motion is requested.
- Layout: 12-column desktop grid, fluid tablet layout, and a single-column mobile experience.

## Technical Architecture

The FastAPI application server-renders public pages from a shared Python template and page-content registry. This guarantees unique, crawlable HTML while avoiding new dependencies. Static assets are served from `/assets/public.css` and `/assets/public.js`. The existing console remains unchanged and is served at `/console` using its current assets.

The public page renderer receives the request origin so canonical and alternate-language URLs work in local, staging, and production environments. Routes are explicit to avoid accidental crawlable duplicates.

## Lead Handling

`POST /api/public/contact` validates name, business email, organisation, region, message, consent, and a hidden anti-bot field. Valid submissions are stored locally in SQLite with a generated identifier and timestamp. No email, CRM, analytics, cookies, or external network transmission is added. The user receives an on-page confirmation and a reference ID.

## SEO Requirements

- Unique title and meta description per route and language.
- One meaningful H1 per page and semantic section headings.
- Absolute canonical URL and reciprocal `hreflang` for `en`, `zh-CN`, and `x-default`.
- Open Graph and Twitter metadata.
- JSON-LD for Organization, SoftwareApplication, BreadcrumbList, and FAQPage when applicable.
- `/robots.txt` permits public pages and disallows API, console, and documentation endpoints.
- `/sitemap.xml` lists every indexable English and Chinese page with language alternates.
- Descriptive internal anchors and footer links support crawl depth.
- Console and API responses use `noindex` headers where appropriate.

## Accessibility and Performance

- Keyboard-accessible navigation, mobile menu, form, and controls.
- Visible focus indicators, skip link, sufficient contrast, labelled fields, and polite live regions.
- Responsive pages from 360 px upward.
- No render-blocking external fonts, third-party scripts, or image payloads.
- Minimal JavaScript for the mobile menu, reveal enhancement, live demo data, and contact form.
- Content remains readable and navigable when JavaScript is unavailable.

## Validation

Automated tests cover every public route, unique metadata, canonical and alternate links, structured data, robots, sitemap, console availability, contact validation, and successful lead storage. Existing AML API and workflow tests continue to pass. Browser validation covers desktop and mobile layouts, language switching, navigation, the demo page, contact submission, and entry into the existing AML console.

## Completion Standard

The root URL must feel like a public corporate capability site rather than an internal product screen. A visitor should understand Farben's AML proposition, find evidence about how it works and how it is governed, reach the interactive demonstration, and submit a consultation request without encountering unfinished content or implied customer claims.
