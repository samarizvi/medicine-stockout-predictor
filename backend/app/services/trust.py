from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import DataQualityLog, Facility, InventoryBatch, Medicine, StockTransaction


def calculate_quality(db: Session, facility_id: int | None = None) -> list[dict]:
    facilities = list(db.scalars(select(Facility).where(Facility.is_active.is_(True))))
    if facility_id:
        facilities = [facility for facility in facilities if facility.id == facility_id]
    medicines = {medicine.id: medicine for medicine in db.scalars(select(Medicine))}
    batches = list(db.scalars(select(InventoryBatch)))
    if facility_id:
        batches = [batch for batch in batches if batch.facility_id == facility_id]
    transactions = list(db.scalars(select(StockTransaction)))
    if facility_id:
        transactions = [transaction for transaction in transactions if transaction.facility_id == facility_id]

    results: list[dict] = []
    today = date.today()
    stale_cutoff = datetime.utcnow() - timedelta(days=30)
    for facility in facilities:
        facility_batches = [batch for batch in batches if batch.facility_id == facility.id]
        facility_transactions = [tx for tx in transactions if tx.facility_id == facility.id]
        if not facility_batches:
            results.append({"facility_id": facility.id, "medicine_id": None, "check_type": "missing_batch", "status": "Unreliable", "message": "No batch records found for this facility."})
        for batch in facility_batches:
            medicine = medicines.get(batch.medicine_id)
            medicine_name = medicine.generic_name if medicine else "Unknown medicine"
            record_findings = 0
            if not batch.batch_number or not batch.medicine_id or not batch.facility_id or not batch.expiry_date or not batch.receipt_date or not batch.last_verified_at:
                results.append({"facility_id": facility.id, "medicine_id": batch.medicine_id, "check_type": "missing_batch", "status": "Unreliable", "message": f"{medicine_name} has incomplete batch information for inventory record {batch.id}."})
                record_findings += 1
            if batch.available_quantity < 0:
                results.append({"facility_id": facility.id, "medicine_id": batch.medicine_id, "check_type": "invalid_quantity", "status": "Unreliable", "message": f"{medicine_name} batch {batch.batch_number} has a negative quantity."})
                record_findings += 1
            if batch.expiry_date and batch.expiry_date < today and batch.available_quantity > 0:
                results.append({"facility_id": facility.id, "medicine_id": batch.medicine_id, "check_type": "expired_stock", "status": "Needs verification", "message": f"{medicine_name} batch {batch.batch_number} is expired and unusable."})
                record_findings += 1
            if batch.last_verified_at and batch.last_verified_at < stale_cutoff:
                results.append({"facility_id": facility.id, "medicine_id": batch.medicine_id, "check_type": "stale_record", "status": "Needs verification", "message": f"{medicine_name} batch {batch.batch_number} has not been verified in 30+ days."})
                record_findings += 1
            if record_findings == 0:
                results.append({"facility_id": facility.id, "medicine_id": batch.medicine_id, "check_type": "baseline", "status": "Verified", "message": f"{medicine_name} batch {batch.batch_number} passed deterministic inventory checks."})
        for transaction in facility_transactions:
            medicine = medicines.get(transaction.medicine_id)
            medicine_name = medicine.generic_name if medicine else "Unknown medicine"
            if transaction.transaction_type in {"received", "issued", "adjustment"} and transaction.batch_id is None:
                results.append({"facility_id": facility.id, "medicine_id": transaction.medicine_id, "check_type": "missing_batch", "status": "Unreliable", "message": f"{medicine_name} transaction {transaction.id} has no batch reference."})
            if transaction.quantity == 0 or (transaction.transaction_type in {"received", "issued"} and transaction.quantity < 0):
                results.append({"facility_id": facility.id, "medicine_id": transaction.medicine_id, "check_type": "inconsistent_transaction", "status": "Unreliable", "message": f"{medicine_name} transaction {transaction.id} has an invalid quantity sign for {transaction.transaction_type}."})
    return results


def persist_quality_logs(db: Session, facility_id: int | None = None) -> list[DataQualityLog]:
    results = calculate_quality(db, facility_id)
    for result in results:
        db.add(DataQualityLog(**result))
    db.commit()
    return list(db.scalars(select(DataQualityLog).order_by(DataQualityLog.checked_at.desc()).limit(200)))
