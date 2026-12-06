# MediGuard AI — Phase 1

MediGuard AI is a full-stack healthcare supply-chain inventory foundation for the hackathon problem statement **The Last Mile – Healthcare Crisis: Preventing Essential Medicine Stockouts Before They Happen**.

**Tagline:** Predict. Prevent. Protect.

Phase 1 deliberately focuses on trusted inventory operations rather than predictive claims. It provides role-based Facility Manager and Central Administrator experiences, medicine and batch management, validated stock receipts/issues/adjustments, FEFO issue ordering, transfer proposals, deterministic inventory reliability checks, and network-level dashboard aggregation.

> **Synthetic demonstration data only.** The included facilities, medicines, stock movements, purchase orders, transfers, and demo accounts are generated product scenarios, not real healthcare data or production credentials.

## Stack

The frontend uses React, TypeScript, Vite, Tailwind CSS, Recharts, and Lucide icons. The backend uses Python, FastAPI, SQLAlchemy, Pydantic, Pandas/NumPy-compatible project dependencies, and Alembic migrations. SQLAlchemy is configured for PostgreSQL through `DATABASE_URL`; the local preview falls back to SQLite when the managed preview injects a MySQL-shaped URL that is not compatible with the requested PostgreSQL deployment path.

## Quick start

```bash
npm install
python3 -m pip install -r backend/requirements.txt
cp .env.example .env
alembic upgrade head
python3 backend/seed.py
npm run build
uvicorn backend.app.main:app --host 0.0.0.0 --port 3000
```

Then open `http://localhost:3000`. The root screen provides two clearly labelled demonstration accounts:

- **Facility Manager** — scoped to Sunrise Community Clinic. Can view facility inventory, add medicines and batches, record receipts/issues/adjustments, inspect expiry and verification, and view related transfer requests.
- **Central Administrator** — network-wide view. Can compare facilities, monitor medicine availability, inspect trust findings, review transactions and transfer activity, and propose transfers.

The demo session uses `X-Demo-Role` and `X-Demo-Facility` headers to make role scoping easy to test. This is intentionally a Phase 1 demonstration mechanism, not production authentication.

## Database and synthetic data

Set a PostgreSQL DSN in `.env` for a shared or production-like environment:

```env
DATABASE_URL=postgresql+psycopg://mediguard:change-me@localhost:5432/mediguard
```

The initial Alembic revision is at `backend/alembic/versions/0001_initial.py`. The seed script is idempotent and creates six locations (five healthcare facilities plus the North District Warehouse), 20 medicines, 120 batches, historical demand and stock transactions, suppliers, purchase orders, and transfer requests. Scenarios include sufficient stock, an approaching shortage, surplus inventory, near-expiry and expired batches, stale records, and a delayed shipment.

## API

FastAPI exposes interactive OpenAPI documentation at `/docs` and `/redoc`. Main endpoints include:

- `GET /api/health`
- `GET /api/session?role=facility_manager|central_admin`
- `GET /api/dashboard/facility`
- `GET /api/dashboard/admin`
- `GET|POST /api/medicines`
- `GET|POST /api/batches`
- `GET|POST /api/transactions`
- `GET|POST /api/transfers`
- `GET /api/data-quality`
- `GET /api/facilities`

Inventory changes are validated on the backend. Issuing uses FEFO across unexpired batches and rejects insufficient stock. Expired batches cannot receive stock, adjustments cannot create negative inventory, and transfer proposals do not silently change quantities.

## Checks

The implementation has been verified with:

```bash
npm test
npm run build
pytest -q backend/tests
python3 -m compileall -q backend
```

The backend tests cover FEFO order, negative-inventory prevention, and independent stale/expired trust findings. The frontend test covers quantity formatting and trust status class behavior. The production build completes successfully; Vite reports only a bundle-size advisory because Recharts and the icon library are currently shipped in one application bundle.

## Known Phase 1 limitations

There is no advanced AI prediction, demand forecast, lead-time-aware stockout prediction, supplier-risk model, disruption simulation, intervention optimizer, counterfactual verification, or explainable AI assistant in this phase. Transfer requests are proposals/visibility workflows; dispatch and receipt mutations are represented in the schema for future extension but are not yet a complete approval workflow. The demo role header is not a substitute for production authentication and should be replaced by a real identity/session provider before deployment with real data.
