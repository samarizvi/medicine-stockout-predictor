# MediGuard AI — Phase 1 Implementation Plan

## Scope

Build a functional Phase 1 foundation for MediGuard AI, a healthcare supply-chain intelligence platform addressing medicine stockouts before they happen. This phase delivers inventory, batches, transactions, deterministic inventory trust checks, transfer request visibility, seeded synthetic data, and role-based Facility Manager and Central Administrator experiences. It must not generate or present predictive AI results.

## Implementation approach

- **Frontend:** React + TypeScript + Vite, Tailwind CSS, Recharts, and a small client-side API layer. The single-page experience will expose role-aware routes for `/facility`, `/admin`, `/medicines`, `/batches`, `/transactions`, `/transfers`, and `/data-quality`, plus `/` as the role chooser/demo entry.
- **Backend:** Python + FastAPI in `backend/`, with SQLAlchemy models, Pydantic schemas, service functions, deterministic validation, and REST endpoints under `/api`. The backend serves the built frontend from `frontend/dist` for the preview/runtime process.
- **Database:** SQLAlchemy is configured for PostgreSQL through `DATABASE_URL` and supports SQLite as a local/demo fallback so the preview can run without an external database. Alembic migrations and an idempotent seed script are included. All inventory mutations go through validated transaction services; reads and proposed transfers never change quantities.
- **Validation and trust:** Batch quantities, date ordering, expiry, stock availability, and transaction inputs are validated on the server. Deterministic checks classify data as Verified, Needs verification, or Unreliable based on stale records, missing batch data, invalid quantities, expired stock, and transaction inconsistencies. The UI will explicitly label all data as synthetic demonstration data.
- **Demo access:** The root experience allows switching between clearly labelled demonstration Facility Manager and Central Administrator sessions. The API also enforces role checks through a demo session header/query convention so endpoint permissions are visible and testable without production authentication infrastructure.
- **Testing:** Backend tests cover validation, FEFO issue ordering, negative inventory prevention, and trust checks. Frontend tests cover core rendering and role navigation. Build, type checking, Python compilation, and API smoke checks will be run before delivery.

## Project structure

```text
frontend/
  src/
    components/       reusable UI: shell, cards, tables, charts, badges, dialogs
    pages/            role dashboards and workflow screens
    lib/              API client, types, formatters, demo session state
    styles/           Tailwind layers and brand tokens
  public/manus-routes.json
backend/
  app/
    main.py           FastAPI app, static frontend serving, exception handling
    database.py       engine/session configuration
    models.py         facilities, users, medicines, batches, transactions, demand, suppliers, orders, transfers, quality logs
    schemas.py        Pydantic request/response contracts
    services/         inventory, trust checks, dashboard aggregation, transfer logic
    api/              route modules and role guards
  migrations/         Alembic configuration and revisions
  seed.py             clearly labelled synthetic scenario data
  tests/              API/service tests
alembic.ini
README.md
.env.example
package.json
vite.config.ts
tailwind.config.ts
```

## Design system

### Candidate styles

1. **Clinical Operations Atelier** — 0.06 probability: a calm, editorial operations console with generous white space, forest-green navigation, and coral urgency markers.
2. **Signal Ledger** — 0.04 probability: a data-dense but airy ledger where inventory trust and movement are expressed through paper-like rows and restrained instrumentation.
3. **Care Circuit** — 0.08 probability: a softer rounded healthcare control room with visible facility relationships and coral intervention cues.

### Chosen direction: Clinical Operations Atelier

- **Design Movement:** Editorial healthcare operations, blending Swiss information design with premium clinical software restraint.
- **Core Principles:** Make stock status legible at a glance; use coral only for urgency and action; keep records auditable and human-readable; pair operational density with generous breathing room.
- **Color Philosophy:** White is the working surface, Forest Green `#174B3B` is trust and institutional continuity, and Electric Coral `#FF765E` is a precise signal for shortage risk, expiry, and required action. Neutral stone greys support hierarchy; functional success/warning tones remain sparing and never become alternate brand colors.
- **Layout Paradigm:** A persistent forest-green rail frames a wide, asymmetric workspace: compact summary cards lead into a large inventory ledger, while a right-side “watchlist” column surfaces expiring, stale, or delayed items. Mobile collapses the rail into a top bar and stacks the watchlist below primary content.
- **Signature Elements:** A small “MG” shield-and-cross mark; coral vertical signal bars for stock urgency; pill-shaped trust labels with a tiny verification tick and timestamp.
- **Interaction Philosophy:** Every control explains the operational outcome before mutation. Receipts, issues, adjustments, and transfer actions use explicit confirmation and success/error feedback. Recommendations remain proposals until a user records a transaction.
- **Animation:** Use quick 150–220ms fades and small vertical rise transitions for cards and table updates. Avoid decorative motion; coral signal bars may pulse once when a new shortage/expiry warning appears.
- **Typography System:** Use a readable sans-serif system stack with strong numeric tabular figures; oversized forest-green page titles, compact uppercase metadata labels, and sentence-case actions. Use weight and spacing rather than color to create hierarchy.
- **Brand Essence:** “A trusted inventory control layer for the last mile of care.” Personality: precise, protective, pragmatic.
- **Brand Voice:** Headlines are calm and operational; CTAs state the record being created. Example lines: “Protect the next dose.” and “Record stock movement.”
- **Wordmark & Logo:** A compact MG monogram inside a rounded shield, with a coral notch representing a monitored threshold.
- **Signature Brand Color:** Electric Coral `#FF765E`, reserved for actionable risk and selected states.

## Required behavior preserved from the brief

The application must maintain proper frontend/backend/database separation; use appropriate timestamps, relationships, foreign keys, and validation constraints for facilities, users/roles, medicines, inventory batches, stock transactions, demand history, suppliers, purchase orders, transfer requests/records, and data-quality logs. Inventory batches include batch number, medicine, facility, available quantity, manufacturing date, expiry date, and receipt date. Transactions distinguish received, issued, adjusted, transfer dispatched, and transfer received, maintain an audit history, prevent negative stock and invalid quantities, mark expired batches unusable, expose near-expiry batches, track inventory update timestamps, and recommend FEFO issuing.

Seed data must be synthetic and labelled as such, covering five healthcare facilities, one district warehouse, approximately twenty medicines, multiple batches, varied expiry dates, consumption history, suppliers, purchase orders, inventory conditions, a sufficient-stock facility, an approaching-shortage facility, a surplus, near-expiry stock, stale records, and delayed incoming shipment.

Facility Manager dashboards show total medicines, usable inventory, low stock, expiring batches, recent transactions, and verification reminders. Central Administrator dashboards show facilities, medicines monitored, facilities needing attention, network overview, availability comparisons, transfer activity, and data-quality overview. All dashboard figures come from API/database aggregation rather than decorative constants. No fake AI predictions or advanced anomaly-detection claims are included.

## Serving and delivery

The preview runtime will run one foreground FastAPI process on port 3000, serving `/api` and the compiled Vite frontend. Development uses the same command after installing dependencies and building the frontend. The project includes `.env.example`, migration and seed instructions, API documentation through FastAPI OpenAPI, setup instructions, test commands, and known Phase 1 limitations. The canonical repository target is `https://github.com/samarizvi/medicine-stockout-predictor`; because it is currently empty, the completed implementation can be committed without overwriting unrelated files.
