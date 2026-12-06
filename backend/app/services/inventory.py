from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import InventoryBatch, Medicine, StockTransaction
from ..schemas import TransactionCreate


def usable_batches(db: Session, medicine_id: int, facility_id: int):
    today = date.today()
    return list(
        db.scalars(
            select(InventoryBatch)
            .where(
                InventoryBatch.medicine_id == medicine_id,
                InventoryBatch.facility_id == facility_id,
                InventoryBatch.expiry_date >= today,
                InventoryBatch.available_quantity > 0,
            )
            .order_by(InventoryBatch.expiry_date.asc(), InventoryBatch.receipt_date.asc())
        )
    )


def total_quantity(db: Session, medicine_id: int, facility_id: int, usable_only: bool = False) -> int:
    batches = db.scalars(
        select(InventoryBatch).where(
            InventoryBatch.medicine_id == medicine_id,
            InventoryBatch.facility_id == facility_id,
        )
    )
    today = date.today()
    return sum(
        batch.available_quantity
        for batch in batches
        if not usable_only or (batch.expiry_date >= today and batch.available_quantity > 0)
    )


def apply_transaction(db: Session, payload: TransactionCreate, recorded_by: str = "Demo operator") -> list[StockTransaction]:
    medicine = db.get(Medicine, payload.medicine_id)
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found")

    if payload.transaction_type == "received":
        if not payload.batch_id:
            raise HTTPException(status_code=422, detail="A batch is required for received stock")
        batch = db.get(InventoryBatch, payload.batch_id)
        if not batch or batch.medicine_id != payload.medicine_id or batch.facility_id != payload.facility_id:
            raise HTTPException(status_code=422, detail="Selected batch does not belong to this medicine and facility")
        if batch.expiry_date < date.today():
            raise HTTPException(status_code=422, detail="Expired batches cannot receive stock")
        batch.available_quantity += payload.quantity
        batch.updated_at = datetime.utcnow()
        transaction = StockTransaction(
            facility_id=payload.facility_id,
            medicine_id=payload.medicine_id,
            batch_id=batch.id,
            transaction_type="received",
            quantity=payload.quantity,
            reason=payload.reason,
            reference_code=payload.reference_code,
            recorded_by=recorded_by,
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return [transaction]

    if payload.transaction_type == "issued":
        batches = usable_batches(db, payload.medicine_id, payload.facility_id)
        available = sum(batch.available_quantity for batch in batches)
        if available < payload.quantity:
            raise HTTPException(status_code=422, detail=f"Insufficient usable stock. FEFO can issue {available} units.")
        remaining = payload.quantity
        transactions: list[StockTransaction] = []
        for batch in batches:
            if remaining <= 0:
                break
            issued = min(batch.available_quantity, remaining)
            batch.available_quantity -= issued
            batch.updated_at = datetime.utcnow()
            transaction = StockTransaction(
                facility_id=payload.facility_id,
                medicine_id=payload.medicine_id,
                batch_id=batch.id,
                transaction_type="issued",
                quantity=issued,
                reason=payload.reason,
                reference_code=payload.reference_code,
                recorded_by=recorded_by,
            )
            db.add(transaction)
            transactions.append(transaction)
            remaining -= issued
        db.commit()
        for transaction in transactions:
            db.refresh(transaction)
        return transactions

    if payload.transaction_type == "adjustment":
        if not payload.batch_id:
            raise HTTPException(status_code=422, detail="A batch is required for an adjustment")
        batch = db.get(InventoryBatch, payload.batch_id)
        if not batch or batch.medicine_id != payload.medicine_id or batch.facility_id != payload.facility_id:
            raise HTTPException(status_code=422, detail="Selected batch does not belong to this medicine and facility")
        new_quantity = batch.available_quantity + payload.quantity
        if new_quantity < 0:
            raise HTTPException(status_code=422, detail="Adjustment would create negative inventory")
        batch.available_quantity = new_quantity
        batch.updated_at = datetime.utcnow()
        transaction = StockTransaction(
            facility_id=payload.facility_id,
            medicine_id=payload.medicine_id,
            batch_id=batch.id,
            transaction_type="adjustment",
            quantity=payload.quantity,
            reason=payload.reason,
            reference_code=payload.reference_code,
            recorded_by=recorded_by,
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return [transaction]

    raise HTTPException(status_code=422, detail="Unsupported stock transaction type")
