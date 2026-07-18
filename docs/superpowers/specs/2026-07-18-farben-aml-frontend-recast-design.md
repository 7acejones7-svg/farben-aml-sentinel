# Farben AML Front-End Recast Design

## Outcome

Recast Farben AML Sentinel into a premium, brand-led public website and a substantially more capable AML operations console. The implementation translates the supplied Assist, PIXZEN, Aura and SplashCursor references into one Farben-specific system without copying their product names, healthcare claims, third-party videos, or generic content.

The existing FastAPI, SQLite, deterministic datasets, AML APIs, multi-agent workflow, review controls and audit chain remain the source of truth.

## Delivery Approach

Three implementation approaches were considered:

1. A full Next.js/React rewrite would match the reference stacks literally but duplicate routing, introduce a build toolchain, and separate the public experience from the working FastAPI demonstration.
2. A parallel React console mounted inside FastAPI would reduce backend disruption but create two front-end systems and add deployment complexity.
3. A dependency-free progressive enhancement recast keeps server-rendered SEO pages, upgrades the existing console, and ports the requested motion patterns to native CSS, JavaScript, Canvas and WebGL-compatible behaviour.

The third approach is selected. It is the most portable GitHub-ready option, introduces no installation step, preserves crawlable HTML, and keeps every demonstration action connected to working backend data.

## Brand Reconstruction

The supplied logo reference contains three non-negotiable identifiers:

- a saturated Farben blue field;
- a bold white `Farben` wordmark with compact, friendly proportions;
- the widely tracked securities identifier `300925.SZ` beneath it.

The public navigation uses a code-rendered brand tile so it stays sharp at any size. The source screenshot is retained in the repository as a reference asset, not enlarged as the production wordmark. The new lock-up uses consistent proportions, a subtle blue gradient, a compact white wordmark, and the exact ticker text. A text-only inverse variant is used where space is constrained.

## Experience Architecture

### Public homepage

The root page follows the supplied Assist direction: a light, spacious dual-column hero; electric blue ambient glows; a floating liquid-glass navigation bar; strong headline and supporting copy; tactile CTAs; a branded AI operations companion; and three floating AML task cards.

The task cards are Farben-specific: `Pre-analyse case`, `Trace entity network`, and `Draft SAR narrative`. The companion visual is built from CSS and Canvas rather than an unrelated robot video. Existing outcome, multi-agent, AI Overlay, governance, market adaptability and conversion sections remain, but are restyled into the blue and white system.

### AML Solution page

`/solutions/transaction-monitoring` follows the supplied PIXZEN editorial direction: warm white canvas, large monochrome type, subtle grain and halftone texture, typing headline, border-led section rhythm, sticky capability media, interactive service rows, and stacked case-flow cards. The content remains focused on Farben transaction monitoring, investigation and human accountability.

The sticky capability module reacts to hover, focus and tap. It changes the data visual, headline, evidence description and role label without depending on external images.

### AML product console

`/console` follows the supplied Aura direction: Apple-like light gray canvas, near-black typography, restrained indigo and Farben-blue accents, editorial headings, generous spacing, translucent panels, and a calm fixed application shell.

The dashboard becomes an AI Operations Copilot rather than a row of plain metrics. It contains:

- a command hero with system health and synthetic-data disclosure;
- metric cards with explanatory labels and visual trends;
- a case selector connected to live case data;
- six AI Generate actions: pre-analysis, risk brief, network hypothesis, SAR narrative, QA checklist and remediation plan;
- a staged progress indicator showing context loading, specialist routing, evidence synthesis and policy validation;
- a structured generated output with headline, summary, findings, confidence, model, latency, evidence sources and recommended next action;
- a live multi-agent rail showing A1-A10 participation;
- all original panels and controls, reskinned without removing functionality.

## AI Generate Data Flow

The console calls `POST /api/ai/generate` with `case_id`, `action` and `locale`. The server validates the action, loads the actual deterministic case, evidence, SAR and agent traces, derives a reproducible response, records an audit event, and returns:

- run identifier and completion status;
- action-specific headline and summary;
- structured findings;
- confidence and risk;
- model version and simulated latency;
- trace/evidence references;
- an authorised next-step recommendation.

The endpoint does not call external AI services and does not mutate the case decision. It demonstrates governed AI assistance using the platform's real synthetic data.

## Global Cursor Rendering

A reusable fixed transparent Canvas layer is loaded on both public pages and the console. Pointer movement emits soft Farben-blue and indigo dye particles with velocity, additive blending, fading trails and click splats. It never receives pointer events and stays below dialogs and navigation.

The renderer lowers resolution on high-density displays, pauses in hidden tabs, limits the particle pool, disables itself for reduced-motion users, and uses a lightweight fallback when advanced rendering is unavailable. On touch devices it remains disabled by default to protect scrolling performance.

## Interaction Details

- Floating public navigation gains blur and a border after scrolling.
- Mobile navigation uses a full-height drawer with accessible expanded state and focusable links.
- Hero task cards use asynchronous float cycles and tactile hover feedback.
- CTA buttons use magnetic pointer movement on fine-pointer devices.
- The solution hero cycles through AML phrases and includes a blinking cursor.
- Solution service rows work with pointer hover, keyboard focus and touch click.
- Console generation buttons expose loading, success and error states and remain keyboard accessible.
- All motion respects `prefers-reduced-motion`.

## Accessibility and Performance

- Semantic headings, navigation landmarks, skip links and labelled form controls remain mandatory.
- Focus indicators have sufficient contrast on both light and dark surfaces.
- Canvas is decorative and hidden from assistive technology.
- All core content and navigation remain usable when JavaScript is unavailable.
- No external fonts, analytics, videos, icon packages or runtime dependencies are required.
- Tables retain responsive horizontal scrolling and dialogs retain keyboard dismissal.

## GitHub and Public Deployment

The repository receives a production `Dockerfile`, `.dockerignore`, Render blueprint and health check. The single container serves public pages, APIs, WebSockets, SQLite demonstration data and the console. The image exposes a configurable `PORT` and binds to `0.0.0.0` in container environments while preserving the local one-command start.

GitHub Actions runs the test suite on pushes and pull requests. The result is deploy-ready from a public GitHub repository to a public container host, but no external repository or hosting account is created without credentials and repository context.

## Validation

Automated tests cover the new AI Generate endpoint, supported actions, deterministic output, evidence references, audit logging, existing AML flows, public SEO pages and console availability. Real-browser validation covers:

- desktop and mobile homepage rendering;
- reconstructed Farben logo at multiple sizes;
- solution typing and interactive capability changes;
- cursor layer presence without click interception;
- console dashboard, AI Generate runs and output rendering;
- original demo, case, review and audit navigation;
- bilingual switching and reduced-motion behaviour;
- browser console errors and responsive overflow.

## Completion Standard

The root page must read as a polished public Farben AI AML website, the solution page must feel editorial and cinematic, and the product console must convincingly demonstrate professional AI-assisted AML operations rather than a simple administration dashboard. Every prominent generate control must produce a real, evidence-linked response from the working backend.
