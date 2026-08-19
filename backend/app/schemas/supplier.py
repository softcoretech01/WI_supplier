"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional

class SupplierBase(BaseModel):
    SupplierId: int
    sCode: Optional[str] = None
    sName: Optional[str] = None
    rateId: Optional[int] = None
    bActive: Optional[bool] = None

class SupplierCreate(SupplierBase):
    pass

class SupplierUpdate(BaseModel):
    SupplierId: Optional[int] = None
    sCode: Optional[Optional[str]] = None
    sName: Optional[Optional[str]] = None
    rateId: Optional[Optional[int]] = None
    bActive: Optional[Optional[bool]] = None

class SupplierResponse(SupplierBase):
    model_config = ConfigDict(from_attributes=True)

