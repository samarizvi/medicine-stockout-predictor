from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Facility(Base):
    __tablename__ = "facilities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(140), unique=True, index=True)
    facility_type: Mapped[str] = mapped_column(String(40), default="clinic")
    district: Mapped[str] = mapped_column(String(80))
    contact_name: Mapped[str] = mapped_column(String(120), default="Operations desk")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    users: Mapped[list["User"]] = relationship(back_populates="facility")
    batches: Mapped[list["InventoryBatch"]] = relationship(back_populates="facility")
    transactions: Mapped[list["StockTransaction"]] = relationship(back_populates="facility")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    role: Mapped[str] = mapped_column(String(40))
    facility_id: Mapped[Optional[int]] = mapped_column(ForeignKey("facilities.id"), nullable=True)
    is_demo_account: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    facility: Mapped[Optional[Facility]] = relationship(back_populates="users")


class Medicine(Base):
    __tablename__ = "medicines"

    id: Mapped[int] = mapped_column(primary_key=True)
    generic_name: Mapped[str] = mapped_column(String(160), index=True)
    strength: Mapped[str] = mapped_column(String(80))
    dosage_form: Mapped[str] = mapped_column(String(80))
    unit: Mapped[str] = mapped_column(String(30), default="packs")
    reorder_level: Mapped[int] = mapped_column(Integer, default=100)
    critical_level: Mapped[int] = mapped_column(Integer, default=40)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    batches: Mapped[list["InventoryBatch"]] = relationship(back_populates="medicine", cascade="all, delete-orphan")
    demand_history: Mapped[list["DemandHistory"]] = relationship(back_populates="medicine", cascade="all, delete-orphan")
    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(back_populates="medicine")


class InventoryBatch(Base):
    __tablename__ = "inventory_batches"
    __table_args__ = (UniqueConstraint("batch_number", "medicine_id", "facility_id", name="uq_batch_medicine_facility"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_number: Mapped[str] = mapped_column(String(80), index=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"), index=True)
    facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"), index=True)
    available_quantity: Mapped[int] = mapped_column(Integer, default=0)
    manufacturing_date: Mapped[date] = mapped_column(Date)
    expiry_date: Mapped[date] = mapped_column(Date, index=True)
    receipt_date: Mapped[date] = mapped_column(Date)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    medicine: Mapped[Medicine] = relationship(back_populates="batches")
    facility: Mapped[Facility] = relationship(back_populates="batches")
    transactions: Mapped[list["StockTransaction"]] = relationship(back_populates="batch")


class StockTransaction(Base):
    __tablename__ = "stock_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"), index=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"), index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inventory_batches.id"), nullable=True)
    transaction_type: Mapped[str] = mapped_column(String(40), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(240), default="Operational update")
    reference_code: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    recorded_by: Mapped[str] = mapped_column(String(120), default="Demo operator")
    occurred_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    facility: Mapped[Facility] = relationship(back_populates="transactions")
    batch: Mapped[Optional[InventoryBatch]] = relationship(back_populates="transactions")


class DemandHistory(Base):
    __tablename__ = "demand_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"), index=True)
    facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"), index=True)
    period_start: Mapped[date] = mapped_column(Date)
    quantity_issued: Mapped[int] = mapped_column(Integer)

    medicine: Mapped[Medicine] = relationship(back_populates="demand_history")


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    contact_email: Mapped[str] = mapped_column(String(160))
    lead_time_days: Mapped[int] = mapped_column(Integer, default=14)
    reliability_note: Mapped[str] = mapped_column(String(240), default="Synthetic demo profile")

    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(back_populates="supplier")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_number: Mapped[str] = mapped_column(String(80), unique=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"))
    facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    expected_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(40), default="in_transit")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped[Supplier] = relationship(back_populates="purchase_orders")
    medicine: Mapped[Medicine] = relationship(back_populates="purchase_orders")


class TransferRequest(Base):
    __tablename__ = "transfer_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_number: Mapped[str] = mapped_column(String(80), unique=True)
    source_facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"))
    destination_facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"))
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(40), default="proposed")
    rationale: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[str] = mapped_column(String(120), default="Demo operator")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class TransferRecord(Base):
    __tablename__ = "transfer_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    transfer_request_id: Mapped[int] = mapped_column(ForeignKey("transfer_requests.id"))
    dispatched_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    received_quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class DataQualityLog(Base):
    __tablename__ = "data_quality_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"), index=True)
    medicine_id: Mapped[Optional[int]] = mapped_column(ForeignKey("medicines.id"), nullable=True)
    check_type: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(Text)
    checked_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
