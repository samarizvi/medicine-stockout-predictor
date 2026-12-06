from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Annotated, TypeAlias

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import (
    Facility,
    InventoryBatch,
    Medicine,
    PurchaseOrder,
    StockTransaction,
    TransferRequest,
    User,
)
from .schemas import BatchCreate, FacilityOut, MedicineCreate, MedicineUpdate, SessionOut, TransactionCreate, TransferCreate
from .services.inventory import apply_transaction, total_quantity
from .services.trust import calculate_quality

app = FastAPI(title="MediGuard AI API", version="0.1.0", description="Phase 1 inventory foundation with deterministic data trust checks.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB: TypeAlias = Annotated[Session, Depends(get_db)]


def current_role(x_demo_role: str | None) -> str:
    return x_demo_role or "facility_manager"


def guard(role: str, allowed: set[str]):
    if role not in allowed:
        raise HTTPException(status_code=403, detail=f"The {role.replace('_', ' ')} demo role cannot access this workflow.")


def scoped_facility(role: str, x_demo_facility: int | None, requested: int | None) -> int | None:
    if role == "facility_manager":
        return x_demo_facility or requested or 1
    return requested


def medicine_payload(db: Session, medicine: Medicine, facility_id: int | None = None) -> dict:
    batches = list(db.scalars(select(InventoryBatch).where(InventoryBatch.medicine_id == medicine.id)))
    if facility_id:
        batches = [batch for batch in batches if batch.facility_id == facility_id]
    today = date.today()
    return {
        "id": medicine.id,
        "generic_name": medicine.generic_name,
        "strength": medicine.strength,
        "dosage_form": medicine.dosage_form,
        "unit": medicine.unit,
        "reorder_level": medicine.reorder_level,
        "critical_level": medicine.critical_level,
        "total_quantity": sum(batch.available_quantity for batch in batches),
        "usable_quantity": sum(batch.available_quantity for batch in batches if batch.expiry_date >= today and batch.available_quantity > 0),
        "trust_status": "Needs verification" if any(batch.expiry_date < today and batch.available_quantity > 0 for batch in batches) else "Verified",
    }


def batch_payload(db: Session, batch: InventoryBatch) -> dict:
    today = date.today()
    return {
        "id": batch.id,
        "batch_number": batch.batch_number,
        "medicine_id": batch.medicine_id,
        "facility_id": batch.facility_id,
        "available_quantity": batch.available_quantity,
        "manufacturing_date": batch.manufacturing_date,
        "expiry_date": batch.expiry_date,
        "receipt_date": batch.receipt_date,
        "last_verified_at": batch.last_verified_at,
        "medicine_name": batch.medicine.generic_name if batch.medicine else None,
        "facility_name": batch.facility.name if batch.facility else None,
        "is_expired": batch.expiry_date < today,
        "days_to_expiry": (batch.expiry_date - today).days,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "mediguard-api", "phase": "foundation"}


@app.get("/api/session", response_model=SessionOut)
def session(db: DB, role: str = Query("facility_manager"), x_demo_facility: int | None = Header(default=None)):
    normalized = role if role in {"facility_manager", "central_admin"} else "facility_manager"
    user = db.scalar(select(User).where(User.role == normalized).order_by(User.id.asc()))
    if not user:
        raise HTTPException(status_code=503, detail="Demo accounts are not seeded yet")
    facility = db.get(Facility, x_demo_facility or user.facility_id) if normalized == "facility_manager" else None
    return SessionOut(role=normalized, user_name=user.full_name, facility_id=facility.id if facility else None, facility_name=facility.name if facility else None, is_demo_account=True)


@app.get("/api/facilities", response_model=list[FacilityOut])
def facilities(db: DB, x_demo_role: str | None = Header(default=None)):
    guard(current_role(x_demo_role), {"central_admin", "facility_manager"})
    return list(db.scalars(select(Facility).where(Facility.is_active.is_(True)).order_by(Facility.facility_type.desc(), Facility.name.asc())))


@app.get("/api/medicines")
def medicines(db: DB, facility_id: int | None = Query(default=None), search: str | None = Query(default=None), x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    role = current_role(x_demo_role)
    facility_id = scoped_facility(role, x_demo_facility, facility_id)
    query = select(Medicine).where(Medicine.is_active.is_(True)).order_by(Medicine.generic_name.asc())
    if search:
        query = query.where(Medicine.generic_name.ilike(f"%{search}%"))
    return [medicine_payload(db, medicine, facility_id) for medicine in db.scalars(query)]


@app.post("/api/medicines")
def create_medicine(payload: MedicineCreate, db: DB, x_demo_role: str | None = Header(default=None)):
    guard(current_role(x_demo_role), {"central_admin", "facility_manager"})
    medicine = Medicine(**payload.model_dump())
    db.add(medicine)
    db.commit()
    db.refresh(medicine)
    return medicine_payload(db, medicine)


@app.put("/api/medicines/{medicine_id}")
def update_medicine(medicine_id: int, payload: MedicineUpdate, db: DB, x_demo_role: str | None = Header(default=None)):
    guard(current_role(x_demo_role), {"central_admin", "facility_manager"})
    medicine = db.get(Medicine, medicine_id)
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found")
    for key, value in payload.model_dump().items():
        setattr(medicine, key, value)
    db.commit()
    db.refresh(medicine)
    return medicine_payload(db, medicine)


@app.get("/api/batches")
def batches(db: DB, facility_id: int | None = Query(default=None), medicine_id: int | None = Query(default=None), x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    facility_id = scoped_facility(current_role(x_demo_role), x_demo_facility, facility_id)
    query = select(InventoryBatch).order_by(InventoryBatch.expiry_date.asc())
    if facility_id:
        query = query.where(InventoryBatch.facility_id == facility_id)
    if medicine_id:
        query = query.where(InventoryBatch.medicine_id == medicine_id)
    return [batch_payload(db, batch) for batch in db.scalars(query)]


@app.post("/api/batches")
def create_batch(payload: BatchCreate, db: DB, x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    role = current_role(x_demo_role)
    guard(role, {"central_admin", "facility_manager"})
    if role == "facility_manager" and x_demo_facility and payload.facility_id != x_demo_facility:
        raise HTTPException(status_code=403, detail="Facility Managers can only create batches for their own facility")
    if not db.get(Medicine, payload.medicine_id) or not db.get(Facility, payload.facility_id):
        raise HTTPException(status_code=404, detail="Medicine or facility not found")
    batch = InventoryBatch(**payload.model_dump())
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return batch_payload(db, batch)


@app.get("/api/transactions")
def transactions(db: DB, facility_id: int | None = Query(default=None), limit: int = Query(default=25, le=100), x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    facility_id = scoped_facility(current_role(x_demo_role), x_demo_facility, facility_id)
    query = select(StockTransaction).order_by(StockTransaction.occurred_at.desc()).limit(limit)
    if facility_id:
        query = query.where(StockTransaction.facility_id == facility_id)
    result = []
    for transaction in db.scalars(query):
        medicine = db.get(Medicine, transaction.medicine_id)
        facility = db.get(Facility, transaction.facility_id)
        result.append({
            "id": transaction.id,
            "facility_id": transaction.facility_id,
            "medicine_id": transaction.medicine_id,
            "batch_id": transaction.batch_id,
            "transaction_type": transaction.transaction_type,
            "quantity": transaction.quantity,
            "reason": transaction.reason,
            "reference_code": transaction.reference_code,
            "recorded_by": transaction.recorded_by,
            "occurred_at": transaction.occurred_at,
            "medicine_name": medicine.generic_name if medicine else "Unknown medicine",
            "facility_name": facility.name if facility else "Unknown facility",
        })
    return result


@app.post("/api/transactions")
def record_transaction(payload: TransactionCreate, db: DB, x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    role = current_role(x_demo_role)
    guard(role, {"central_admin", "facility_manager"})
    if role == "facility_manager" and x_demo_facility and payload.facility_id != x_demo_facility:
        raise HTTPException(status_code=403, detail="Facility Managers can only update their own facility")
    created = apply_transaction(db, payload, recorded_by="Facility demo account" if role == "facility_manager" else "Central demo account")
    return {"message": "Stock transaction recorded", "transactions": [{"id": item.id, "transaction_type": item.transaction_type, "quantity": item.quantity} for item in created]}


@app.get("/api/transfers")
def transfers(db: DB, x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    role = current_role(x_demo_role)
    query = select(TransferRequest).order_by(TransferRequest.created_at.desc())
    requests = list(db.scalars(query))
    if role == "facility_manager" and x_demo_facility:
        requests = [item for item in requests if item.source_facility_id == x_demo_facility or item.destination_facility_id == x_demo_facility]
    result = []
    for item in requests:
        source = db.get(Facility, item.source_facility_id)
        destination = db.get(Facility, item.destination_facility_id)
        medicine = db.get(Medicine, item.medicine_id)
        result.append({
            "id": item.id,
            "request_number": item.request_number,
            "source_facility_id": item.source_facility_id,
            "destination_facility_id": item.destination_facility_id,
            "source_name": source.name if source else "Unknown",
            "destination_name": destination.name if destination else "Unknown",
            "medicine_name": medicine.generic_name if medicine else "Unknown medicine",
            "quantity": item.quantity,
            "status": item.status,
            "rationale": item.rationale,
            "created_at": item.created_at,
        })
    return result


@app.post("/api/transfers")
def create_transfer(payload: TransferCreate, db: DB, x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    role = current_role(x_demo_role)
    guard(role, {"central_admin", "facility_manager"})
    if role == "facility_manager" and x_demo_facility and payload.destination_facility_id != x_demo_facility and payload.source_facility_id != x_demo_facility:
        raise HTTPException(status_code=403, detail="A Facility Manager must be part of the proposed transfer")
    available = total_quantity(db, payload.medicine_id, payload.source_facility_id, usable_only=True)
    if available < payload.quantity:
        raise HTTPException(status_code=422, detail=f"Proposal exceeds usable source stock ({available} units available). No inventory was changed.")
    request = TransferRequest(
        request_number=f"TR-{datetime.utcnow().strftime('%y%m%d%H%M%S')}-{payload.medicine_id}",
        requested_by="Facility demo account" if role == "facility_manager" else "Central demo account",
        **payload.model_dump(),
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return {"message": "Transfer proposal created; inventory was not changed.", "id": request.id, "status": request.status}


@app.get("/api/data-quality")
def data_quality(db: DB, facility_id: int | None = Query(default=None), x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    facility_id = scoped_facility(current_role(x_demo_role), x_demo_facility, facility_id)
    findings = calculate_quality(db, facility_id)
    result = []
    for index, finding in enumerate(findings, start=1):
        facility = db.get(Facility, finding["facility_id"])
        medicine = db.get(Medicine, finding["medicine_id"]) if finding.get("medicine_id") else None
        result.append({**finding, "id": index, "checked_at": datetime.utcnow(), "facility_name": facility.name if facility else "Unknown facility", "medicine_name": medicine.generic_name if medicine else None})
    return result


@app.get("/api/dashboard/facility")
def facility_dashboard(db: DB, facility_id: int | None = Query(default=None), x_demo_role: str | None = Header(default=None), x_demo_facility: int | None = Header(default=None)):
    role = current_role(x_demo_role)
    guard(role, {"facility_manager", "central_admin"})
    facility_id = scoped_facility(role, x_demo_facility, facility_id) or 1
    facility = db.get(Facility, facility_id)
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    all_medicines = list(db.scalars(select(Medicine).where(Medicine.is_active.is_(True))))
    medicine_data = [medicine_payload(db, medicine, facility_id) for medicine in all_medicines]
    all_batches = list(db.scalars(select(InventoryBatch).where(InventoryBatch.facility_id == facility_id).order_by(InventoryBatch.expiry_date.asc())))
    expiring = [batch_payload(db, batch) for batch in all_batches if 0 <= (batch.expiry_date - date.today()).days <= 45 and batch.available_quantity > 0]
    low_stock = [item for item in medicine_data if item["usable_quantity"] <= item["critical_level"]]
    quality = calculate_quality(db, facility_id)
    recent = transactions(db, facility_id, 6, x_demo_role, x_demo_facility)
    return {
        "facility": {"id": facility.id, "name": facility.name, "district": facility.district, "type": facility.facility_type},
        "metrics": [
            {"label": "Medicines tracked", "value": len(medicine_data), "detail": "Active catalogue items", "tone": "neutral"},
            {"label": "Usable inventory", "value": sum(item["usable_quantity"] for item in medicine_data), "detail": "Across unexpired batches", "tone": "positive"},
            {"label": "Low-stock items", "value": len(low_stock), "detail": "At or below critical level", "tone": "coral"},
            {"label": "Expiring batches", "value": len(expiring), "detail": "Within the next 45 days", "tone": "coral"},
        ],
        "inventory": medicine_data,
        "expiring": expiring[:8],
        "low_stock": low_stock[:8],
        "recent_transactions": recent,
        "quality_summary": {"verified": sum(1 for item in quality if item["status"] == "Verified"), "needs_verification": sum(1 for item in quality if item["status"] == "Needs verification"), "unreliable": sum(1 for item in quality if item["status"] == "Unreliable")},
    }


@app.get("/api/dashboard/admin")
def admin_dashboard(db: DB, x_demo_role: str | None = Header(default=None)):
    guard(current_role(x_demo_role), {"central_admin"})
    facilities_data = list(db.scalars(select(Facility).where(Facility.is_active.is_(True))))
    medicines_data = list(db.scalars(select(Medicine).where(Medicine.is_active.is_(True))))
    all_inventory = []
    for facility in facilities_data:
        for medicine in medicines_data:
            payload = medicine_payload(db, medicine, facility.id)
            all_inventory.append({**payload, "facility_id": facility.id, "facility_name": facility.name})
    quality = calculate_quality(db)
    attention = []
    for facility in facilities_data:
        facility_items = [item for item in all_inventory if item["facility_id"] == facility.id]
        if any(item["usable_quantity"] <= item["critical_level"] for item in facility_items) or any(item["facility_id"] == facility.id and item["status"] != "Verified" for item in quality):
            attention.append({"id": facility.id, "name": facility.name, "district": facility.district, "reason": "Stock or verification follow-up"})
    availability = []
    for medicine in medicines_data[:10]:
        facility_values = [{"facility": facility.name.replace(" Community Clinic", ""), "quantity": medicine_payload(db, medicine, facility.id)["usable_quantity"]} for facility in facilities_data[:5]]
        availability.append({"medicine": medicine.generic_name, "values": facility_values})
    transfer_items = transfers(db, x_demo_role="central_admin", x_demo_facility=None)
    orders = list(db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.expected_date.asc()).limit(8)))
    return {
        "metrics": [
            {"label": "Facilities", "value": len(facilities_data), "detail": "Active network locations", "tone": "neutral"},
            {"label": "Medicines monitored", "value": len(medicines_data), "detail": "Shared catalogue", "tone": "positive"},
            {"label": "Facilities needing attention", "value": len(attention), "detail": "Stock or verification signal", "tone": "coral"},
            {"label": "Trust findings", "value": sum(1 for item in quality if item["status"] != "Verified"), "detail": "Deterministic checks only", "tone": "coral"},
        ],
        "facilities": [{"id": item.id, "name": item.name, "district": item.district, "facility_type": item.facility_type} for item in facilities_data],
        "attention": attention,
        "availability": availability,
        "transfers": transfer_items[:8],
        "purchase_orders": [{"order_number": order.order_number, "status": order.status, "expected_date": order.expected_date, "quantity": order.quantity, "medicine_name": order.medicine.generic_name if order.medicine else "Unknown"} for order in orders],
        "quality_summary": {"verified": sum(1 for item in quality if item["status"] == "Verified"), "needs_verification": sum(1 for item in quality if item["status"] == "Needs verification"), "unreliable": sum(1 for item in quality if item["status"] == "Unreliable")},
    }


@app.exception_handler(Exception)
async def unhandled_exception(_: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Unexpected server error", "error": str(exc)})


frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
