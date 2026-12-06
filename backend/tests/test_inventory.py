from datetime import date, datetime, timedelta
from pathlib import Path
import sys

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base
from app.models import Facility, InventoryBatch, Medicine, StockTransaction
from app.schemas import TransactionCreate
from app.services.inventory import apply_transaction
from app.services.trust import calculate_quality


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    facility = Facility(name="Test Facility", facility_type="clinic", district="Test")
    medicine = Medicine(generic_name="Test medicine", strength="10 mg", dosage_form="Tablet", unit="packs", reorder_level=10, critical_level=3)
    session.add_all([facility, medicine])
    session.flush()
    session.add_all([
        InventoryBatch(batch_number="EARLY", medicine_id=medicine.id, facility_id=facility.id, available_quantity=5, manufacturing_date=date.today() - timedelta(days=100), expiry_date=date.today() + timedelta(days=10), receipt_date=date.today() - timedelta(days=80), last_verified_at=datetime.utcnow()),
        InventoryBatch(batch_number="LATE", medicine_id=medicine.id, facility_id=facility.id, available_quantity=8, manufacturing_date=date.today() - timedelta(days=100), expiry_date=date.today() + timedelta(days=30), receipt_date=date.today() - timedelta(days=80), last_verified_at=datetime.utcnow()),
    ])
    session.commit()
    yield session, facility, medicine
    session.close()


def test_issue_uses_fefo_order(db):
    session, facility, medicine = db
    transactions = apply_transaction(session, TransactionCreate(transaction_type="issued", medicine_id=medicine.id, facility_id=facility.id, quantity=6, reason="FEFO test"))
    assert transactions[0].quantity == 5
    assert transactions[1].quantity == 1
    early, late = session.query(InventoryBatch).order_by(InventoryBatch.expiry_date).all()
    assert early.available_quantity == 0
    assert late.available_quantity == 7


def test_issue_rejects_negative_inventory(db):
    session, facility, medicine = db
    with pytest.raises(HTTPException) as error:
        apply_transaction(session, TransactionCreate(transaction_type="issued", medicine_id=medicine.id, facility_id=facility.id, quantity=99, reason="Too much"))
    assert error.value.status_code == 422


def test_quality_finds_all_deterministic_conditions_and_clean_records(db):
    session, facility, medicine = db
    early_batch, late_batch = session.query(InventoryBatch).order_by(InventoryBatch.expiry_date).all()
    early_batch.expiry_date = date.today() - timedelta(days=2)
    early_batch.last_verified_at = datetime.utcnow() - timedelta(days=60)
    invalid_batch = InventoryBatch(batch_number="INVALID", medicine_id=medicine.id, facility_id=facility.id, available_quantity=-2, manufacturing_date=date.today() - timedelta(days=100), expiry_date=date.today() + timedelta(days=30), receipt_date=date.today() - timedelta(days=80), last_verified_at=datetime.utcnow())
    session.add(invalid_batch)
    session.flush()
    session.add_all([
        StockTransaction(facility_id=facility.id, medicine_id=medicine.id, batch_id=None, transaction_type="received", quantity=4, reason="Missing batch test", reference_code="TEST-MISSING"),
        StockTransaction(facility_id=facility.id, medicine_id=medicine.id, batch_id=late_batch.id, transaction_type="issued", quantity=-4, reason="Inconsistent transaction test", reference_code="TEST-INCONSISTENT"),
    ])
    session.commit()
    findings = calculate_quality(session, facility.id)
    checks = {finding["check_type"] for finding in findings}
    statuses = {finding["status"] for finding in findings}
    assert {"stale_record", "expired_stock", "invalid_quantity", "missing_batch", "inconsistent_transaction", "baseline"}.issubset(checks)
    assert statuses == {"Verified", "Needs verification", "Unreliable"}
