from datetime import date, datetime, timedelta
from pathlib import Path
import sys

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))

from app.database import Base, SessionLocal, engine
from app.models import DemandHistory, Facility, InventoryBatch, Medicine, PurchaseOrder, StockTransaction, Supplier, TransferRequest, User


FACILITIES = [
    ("Sunrise Community Clinic", "clinic", "North District"),
    ("Riverside Primary Health Centre", "clinic", "East District"),
    ("Greenfield Community Clinic", "clinic", "South District"),
    ("Hillview Community Clinic", "clinic", "West District"),
    ("Lakeside Community Clinic", "clinic", "Central District"),
    ("North District Warehouse", "warehouse", "North District"),
]
MEDICINES = [
    ("Amoxicillin", "500 mg", "Capsule", "packs", 120, 45),
    ("Artemether + Lumefantrine", "20/120 mg", "Tablet", "packs", 180, 60),
    ("Paracetamol", "500 mg", "Tablet", "packs", 240, 80),
    ("Oral Rehydration Salts", "20.5 g", "Sachet", "boxes", 160, 50),
    ("Insulin human", "100 IU/ml", "Vial", "vials", 80, 25),
    ("Azithromycin", "250 mg", "Tablet", "packs", 90, 30),
    ("Ceftriaxone", "1 g", "Vial", "vials", 75, 24),
    ("Metformin", "500 mg", "Tablet", "packs", 150, 50),
    ("Amlodipine", "5 mg", "Tablet", "packs", 130, 40),
    ("Salbutamol", "100 mcg", "Inhaler", "units", 70, 24),
    ("Ferrous sulfate", "200 mg", "Tablet", "packs", 120, 40),
    ("Folic acid", "5 mg", "Tablet", "packs", 100, 30),
    ("Omeprazole", "20 mg", "Capsule", "packs", 100, 35),
    ("Losartan", "50 mg", "Tablet", "packs", 100, 35),
    ("Hydrochlorothiazide", "25 mg", "Tablet", "packs", 90, 30),
    ("Gentamicin", "80 mg/2 ml", "Injection", "ampoules", 45, 15),
    ("Diazepam", "5 mg", "Tablet", "packs", 40, 12),
    ("Lidocaine", "2%", "Injection", "vials", 55, 18),
    ("Zinc sulfate", "20 mg", "Tablet", "packs", 100, 35),
    ("Vitamin A", "200,000 IU", "Capsule", "capsules", 80, 25),
]
SUPPLIERS = [
    ("Meridian Essential Medicines", "orders@meridian.example", 14),
    ("Koru Health Logistics", "dispatch@koru.example", 21),
    ("Cedarline Medical Supply", "supply@cedarline.example", 10),
    ("Public Health Buffer Pool", "warehouse@phbp.example", 7),
]


def ensure_quality_scenarios(db):
    """Keep the demo database populated with visible, deterministic trust-layer scenarios."""
    today = date.today()
    facilities = {facility.name: facility for facility in db.scalars(select(Facility))}
    medicines = {medicine.generic_name: medicine for medicine in db.scalars(select(Medicine))}

    def first_batch(facility_name, medicine_name):
        facility = facilities[facility_name]
        medicine = medicines[medicine_name]
        return db.scalar(select(InventoryBatch).where(InventoryBatch.facility_id == facility.id, InventoryBatch.medicine_id == medicine.id).order_by(InventoryBatch.id.asc()))

    # Sunrise intentionally contains both clean records and records requiring follow-up.
    stale_batch = first_batch("Sunrise Community Clinic", "Amoxicillin")
    stale_batch.last_verified_at = datetime.utcnow() - timedelta(days=60)
    expired_batch = first_batch("Sunrise Community Clinic", "Oral Rehydration Salts")
    expired_batch.expiry_date = today - timedelta(days=7)
    expired_batch.available_quantity = max(expired_batch.available_quantity, 25)
    sunrise = facilities["Sunrise Community Clinic"]
    if not db.scalar(select(StockTransaction).where(StockTransaction.reference_code == "SYN-SUNRISE-INCONSISTENT")):
        db.add(StockTransaction(facility_id=sunrise.id, medicine_id=stale_batch.medicine_id, batch_id=stale_batch.id, transaction_type="issued", quantity=-2, reason="Synthetic inconsistent issue quantity", reference_code="SYN-SUNRISE-INCONSISTENT", recorded_by="Quality scenario"))

    # Riverside demonstrates a stock movement whose batch reference is missing.
    riverside = facilities["Riverside Primary Health Centre"]
    amoxicillin = medicines["Amoxicillin"]
    if not db.scalar(select(StockTransaction).where(StockTransaction.reference_code == "SYN-MISSING-BATCH")):
        db.add(StockTransaction(facility_id=riverside.id, medicine_id=amoxicillin.id, batch_id=None, transaction_type="received", quantity=25, reason="Synthetic record missing batch reference", reference_code="SYN-MISSING-BATCH", recorded_by="Quality scenario"))

    # Greenfield demonstrates an inconsistent negative issue transaction.
    greenfield_batch = first_batch("Greenfield Community Clinic", "Paracetamol")
    if not db.scalar(select(StockTransaction).where(StockTransaction.reference_code == "SYN-INCONSISTENT-ISSUE")):
        greenfield = facilities["Greenfield Community Clinic"]
        paracetamol = medicines["Paracetamol"]
        db.add(StockTransaction(facility_id=greenfield.id, medicine_id=paracetamol.id, batch_id=greenfield_batch.id, transaction_type="issued", quantity=-5, reason="Synthetic inconsistent issue quantity", reference_code="SYN-INCONSISTENT-ISSUE", recorded_by="Quality scenario"))

    # Lakeside demonstrates an invalid negative batch quantity. This is intentionally
    # seeded as bad source data so the trust layer can surface it; mutation APIs reject it.
    lakeside = facilities["Lakeside Community Clinic"]
    azithromycin = medicines["Azithromycin"]
    if not db.scalar(select(InventoryBatch).where(InventoryBatch.batch_number == "SYN-INVALID-QTY")):
        db.add(InventoryBatch(batch_number="SYN-INVALID-QTY", medicine_id=azithromycin.id, facility_id=lakeside.id, available_quantity=-7, manufacturing_date=today - timedelta(days=120), expiry_date=today + timedelta(days=120), receipt_date=today - timedelta(days=45), last_verified_at=datetime.utcnow() - timedelta(days=3)))

    db.commit()
    print("Ensured synthetic trust scenarios: stale, missing batch, invalid quantity, inconsistent transaction, expired, and clean verified records.")


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalar(select(Facility).limit(1)):
            ensure_quality_scenarios(db)
            return
        today = date.today()
        facilities = [Facility(name=name, facility_type=facility_type, district=district, contact_name="Demo operations desk") for name, facility_type, district in FACILITIES]
        db.add_all(facilities)
        db.flush()

        medicines = [Medicine(generic_name=name, strength=strength, dosage_form=form, unit=unit, reorder_level=reorder, critical_level=critical) for name, strength, form, unit, reorder, critical in MEDICINES]
        db.add_all(medicines)
        db.flush()

        users = [
            User(full_name="Amina Yusuf", email="facility.demo@mediguard.example", role="facility_manager", facility_id=facilities[0].id, is_demo_account=True),
            User(full_name="Central Operations Desk", email="admin.demo@mediguard.example", role="central_admin", facility_id=None, is_demo_account=True),
        ]
        db.add_all(users)

        batches = []
        for facility_index, facility in enumerate(facilities):
            for medicine_index, medicine in enumerate(medicines):
                base_quantity = 110 + ((facility_index * 37 + medicine_index * 19) % 180)
                expiry = today + timedelta(days=120 + ((medicine_index * 17 + facility_index * 11) % 420))
                last_verified = datetime.utcnow() - timedelta(days=4)
                if facility_index == 1 and medicine_index == 1:
                    base_quantity = 18
                if facility_index == 2 and medicine_index == 2:
                    base_quantity = 980
                if facility_index == 3 and medicine_index == 0:
                    expiry = today + timedelta(days=12)
                if facility_index == 3 and medicine_index == 3:
                    base_quantity = 42
                    expiry = today - timedelta(days=10)
                if facility_index == 3:
                    last_verified = datetime.utcnow() - timedelta(days=48)
                batch = InventoryBatch(
                    batch_number=f"{facility_index + 1:02d}-{medicine_index + 1:02d}-{today.year}",
                    medicine_id=medicine.id,
                    facility_id=facility.id,
                    available_quantity=base_quantity,
                    manufacturing_date=today - timedelta(days=220),
                    expiry_date=expiry,
                    receipt_date=today - timedelta(days=60),
                    last_verified_at=last_verified,
                )
                batches.append(batch)
        db.add_all(batches)
        db.flush()

        for facility in facilities:
            for medicine in medicines[:8]:
                for month in range(1, 7):
                    db.add(DemandHistory(medicine_id=medicine.id, facility_id=facility.id, period_start=today - timedelta(days=30 * month), quantity_issued=20 + ((medicine.id * month + facility.id) % 60)))

        suppliers = [Supplier(name=name, contact_email=email, lead_time_days=lead, reliability_note="Synthetic demonstration supplier profile") for name, email, lead in SUPPLIERS]
        db.add_all(suppliers)
        db.flush()
        db.add_all([
            PurchaseOrder(order_number="PO-2026-041", supplier_id=suppliers[0].id, medicine_id=medicines[1].id, facility_id=facilities[1].id, quantity=240, expected_date=today + timedelta(days=9), status="in_transit"),
            PurchaseOrder(order_number="PO-2026-038", supplier_id=suppliers[1].id, medicine_id=medicines[4].id, facility_id=facilities[1].id, quantity=120, expected_date=today - timedelta(days=3), status="delayed"),
            PurchaseOrder(order_number="PO-2026-045", supplier_id=suppliers[2].id, medicine_id=medicines[2].id, facility_id=facilities[2].id, quantity=500, expected_date=today + timedelta(days=18), status="confirmed"),
        ])

        db.add_all([
            TransferRequest(request_number="TR-2601-001", source_facility_id=facilities[2].id, destination_facility_id=facilities[1].id, medicine_id=medicines[2].id, quantity=180, status="proposed", rationale="Surplus at Greenfield could protect Riverside continuity.", requested_by="Central demo account"),
            TransferRequest(request_number="TR-2601-002", source_facility_id=facilities[5].id, destination_facility_id=facilities[0].id, medicine_id=medicines[0].id, quantity=90, status="approved", rationale="Buffer replenishment for Sunrise clinic.", requested_by="Central demo account"),
            TransferRequest(request_number="TR-2601-003", source_facility_id=facilities[0].id, destination_facility_id=facilities[3].id, medicine_id=medicines[5].id, quantity=40, status="dispatched", rationale="Short-term cover while Hillview reconciles data.", requested_by="Facility demo account"),
            TransferRequest(request_number="TR-2601-004", source_facility_id=facilities[4].id, destination_facility_id=facilities[1].id, medicine_id=medicines[6].id, quantity=25, status="received", rationale="Routine balancing request.", requested_by="Central demo account"),
        ])

        for facility in facilities[:5]:
            for medicine in medicines[:5]:
                batch = next(item for item in batches if item.facility_id == facility.id and item.medicine_id == medicine.id)
                db.add(StockTransaction(facility_id=facility.id, medicine_id=medicine.id, batch_id=batch.id, transaction_type="received", quantity=250, reason="Opening synthetic stock balance", recorded_by="Seed script", occurred_at=datetime.utcnow() - timedelta(days=45)))
                db.add(StockTransaction(facility_id=facility.id, medicine_id=medicine.id, batch_id=batch.id, transaction_type="issued", quantity=35 + medicine.id, reason="Synthetic historical consumption", recorded_by="Seed script", occurred_at=datetime.utcnow() - timedelta(days=12)))
        db.commit()
        ensure_quality_scenarios(db)
        print(f"Seeded {len(facilities)} facilities, {len(medicines)} medicines, {len(batches)} batches and synthetic operational history.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
