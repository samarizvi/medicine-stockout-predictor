from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MedicineCreate(BaseModel):
    generic_name: str = Field(min_length=2, max_length=160)
    strength: str = Field(min_length=1, max_length=80)
    dosage_form: str = Field(min_length=1, max_length=80)
    unit: str = Field(default="packs", min_length=1, max_length=30)
    reorder_level: int = Field(default=100, ge=0)
    critical_level: int = Field(default=40, ge=0)

    @field_validator("critical_level")
    @classmethod
    def critical_below_reorder(cls, value: int, info):
        reorder = info.data.get("reorder_level", 100)
        if value > reorder:
            raise ValueError("Critical level cannot be above reorder level")
        return value


class MedicineUpdate(MedicineCreate):
    pass


class BatchCreate(BaseModel):
    batch_number: str = Field(min_length=2, max_length=80)
    medicine_id: int = Field(gt=0)
    facility_id: int = Field(gt=0)
    available_quantity: int = Field(ge=0)
    manufacturing_date: date
    expiry_date: date
    receipt_date: date

    @field_validator("expiry_date")
    @classmethod
    def expiry_after_manufacture(cls, value: date, info):
        manufacturing = info.data.get("manufacturing_date")
        if manufacturing and value <= manufacturing:
            raise ValueError("Expiry date must be after manufacturing date")
        return value

    @field_validator("receipt_date")
    @classmethod
    def receipt_not_after_expiry(cls, value: date, info):
        expiry = info.data.get("expiry_date")
        if expiry and value > expiry:
            raise ValueError("Receipt date cannot be after expiry date")
        return value


class TransactionCreate(BaseModel):
    transaction_type: str = Field(pattern="^(received|issued|adjustment)$")
    medicine_id: int = Field(gt=0)
    facility_id: int = Field(gt=0)
    batch_id: Optional[int] = Field(default=None, gt=0)
    quantity: int
    reason: str = Field(default="Operational update", min_length=3, max_length=240)
    reference_code: Optional[str] = Field(default=None, max_length=80)

    @field_validator("quantity")
    @classmethod
    def validate_quantity_for_transaction(cls, value: int, info):
        if info.data.get("transaction_type") != "adjustment" and value < 1:
            raise ValueError("Receipts and issues must use a positive quantity")
        return value


class TransferCreate(BaseModel):
    source_facility_id: int = Field(gt=0)
    destination_facility_id: int = Field(gt=0)
    medicine_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    rationale: str = Field(min_length=8, max_length=500)

    @field_validator("destination_facility_id")
    @classmethod
    def different_facility(cls, value: int, info):
        if value == info.data.get("source_facility_id"):
            raise ValueError("Source and destination facilities must differ")
        return value


class MedicineOut(APIModel):
    id: int
    generic_name: str
    strength: str
    dosage_form: str
    unit: str
    reorder_level: int
    critical_level: int
    total_quantity: int = 0
    usable_quantity: int = 0
    facility_name: Optional[str] = None
    trust_status: str = "Verified"


class BatchOut(APIModel):
    id: int
    batch_number: str
    medicine_id: int
    facility_id: int
    available_quantity: int
    manufacturing_date: date
    expiry_date: date
    receipt_date: date
    last_verified_at: datetime
    medicine_name: Optional[str] = None
    facility_name: Optional[str] = None
    is_expired: bool = False
    days_to_expiry: int = 0


class TransactionOut(APIModel):
    id: int
    facility_id: int
    medicine_id: int
    batch_id: Optional[int]
    transaction_type: str
    quantity: int
    reason: str
    reference_code: Optional[str]
    recorded_by: str
    occurred_at: datetime
    medicine_name: Optional[str] = None
    facility_name: Optional[str] = None


class FacilityOut(APIModel):
    id: int
    name: str
    facility_type: str
    district: str
    contact_name: str
    is_active: bool


class QualityOut(APIModel):
    id: int
    facility_id: int
    medicine_id: Optional[int]
    check_type: str
    status: str
    message: str
    checked_at: datetime
    facility_name: Optional[str] = None
    medicine_name: Optional[str] = None


class DashboardMetric(BaseModel):
    label: str
    value: int | float | str
    detail: str
    tone: str = "neutral"


class SessionOut(BaseModel):
    role: str
    user_name: str
    facility_id: Optional[int]
    facility_name: Optional[str]
    is_demo_account: bool = True
