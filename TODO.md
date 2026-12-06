# MediGuard AI — Phase 1 TODO

## Foundation and project setup

- [x] Keep frontend, backend, and database layers separated with React + TypeScript, Tailwind CSS, Python + FastAPI, SQLAlchemy, Pydantic, Pandas/NumPy, Recharts, PostgreSQL-compatible configuration, migrations, environment variables, README, and API documentation.
- [x] Add a responsive premium healthcare interface using only White `#FFFFFF`, Forest Green `#174B3B`, and Electric Coral `#FF765E` as brand colors, with restrained neutral/function colors, readable typography, whitespace, rounded cards, and subtle shadows.
- [x] Add `manus-routes.json`, runtime configuration, loading/empty/error states, and no decorative controls without working actions.

## Roles and access

- [x] Provide distinct Facility Manager and Central Administrator experiences with role-based permissions and clearly labelled demonstration accounts that are not production credentials.
- [x] Facility Manager can view their facility inventory, add/edit medicines, manage batches, record receipts/issues/adjustments, monitor expiry, view verification status, and view incoming/outgoing transfer requests.
- [x] Central Administrator can view the healthcare network, all facilities, cross-facility medicine availability, inventory reliability, transactions, transfer requests, and network analytics.

## Data model and synthetic scenarios

- [x] Model facilities, users/roles, medicines, inventory batches, stock transactions, demand history, suppliers, purchase orders, transfer requests, transfer records, and data-quality logs with relationships, foreign keys, timestamps, and validation constraints.
- [x] Store batch number, medicine, facility, available quantity, manufacturing date, expiry date, and receipt date for every batch.
- [x] Distinguish received, issued, adjusted, transfer dispatched, and transfer received transactions and preserve auditable history.
- [x] Seed clearly labelled synthetic data for five healthcare facilities, one district warehouse, approximately twenty medicines, multiple batches, varied expiry dates, consumption history, suppliers, purchase orders, varied inventory conditions, and delayed incoming shipment.
- [x] Include sufficient-stock, approaching-shortage, surplus, near-expiry, stale-record, and delayed-shipment scenarios without presenting synthetic data as real healthcare data.

## Inventory workflows

- [x] Add, view, edit, and search medicines; view batches and quantities; and expose inventory update timestamps.
- [x] Record validated receipts, issues, and adjustments through backend services; prevent negative inventory and invalid batch quantities.
- [x] Flag expired batches as unusable, display near-expiry batches, maintain stock transaction history, and recommend FEFO (First Expiry, First Out) for issues.
- [x] Do not silently change quantities when a user views a recommendation or creates a proposed transfer.
- [x] Show clear error and success messages for all mutations.

## Dashboards and trust layer

- [x] Facility Manager dashboard shows total medicines tracked, current usable inventory, configurable-threshold low-stock items, expiring batches, recent transactions, and verification reminders.
- [x] Central Administrator dashboard shows total facilities, total medicines monitored, facilities requiring attention, network-wide inventory overview, medicine availability comparisons, recent transfer activity, and inventory data-quality overview.
- [x] Ensure all displayed figures and charts come from database/API aggregation, not hardcoded decorative statistics.
- [x] Implement deterministic checks for stale inventory records, missing batch information, invalid quantities, expired stock, and inconsistent transactions.
- [x] Display Verified, Needs verification, and Unreliable statuses without claiming advanced anomaly detection.

## Future-ready boundaries

- [x] Keep clear extension points for demand forecasting, lead-time-aware stockout prediction, shortage ripple analysis, supplier reliability, disruption simulation, intervention optimization, redistribution, counterfactual verification, and an explainable AI assistant.
- [x] Do not generate fake prediction results or present future-phase modules as functional in Phase 1.

## Verification and delivery

- [x] Add backend and frontend tests covering core rendering, role navigation, input validation, FEFO issue behavior, negative-inventory prevention, and deterministic trust checks.
- [x] Run tests, type checks, Python compilation, production build, and HTTP/API smoke checks; record results and known limitations in README.
- [x] Commit the application to `samarizvi/medicine-stockout-predictor` without deleting or overwriting unrelated repository content.
