"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class ProposalBase(BaseModel):
    pkPropasalId: int
    propasalNo: Optional[str] = None
    propasalCode: Optional[int] = None
    propasalDt: Optional[datetime] = None
    fkSupplierId: Optional[int] = None
    through: Optional[int] = None
    Payterm: Optional[int] = None
    remarks: Optional[str] = None
    photo: Optional[str] = None
    bSold: Optional[int] = None
    accessories: Optional[str] = None
    bCancel: Optional[bool] = None
    CancelBy: Optional[int] = None
    CancelDt: Optional[datetime] = None
    cReason: Optional[str] = None
    createDt: Optional[datetime] = None
    createBy: Optional[int] = None
    confidential: Optional[str] = None
    waitinglist: Optional[str] = None
    finalPrice: Optional[str] = None
    PurchasedBy: Optional[int] = None

class ProposalCreate(ProposalBase):
    pass

class ProposalUpdate(BaseModel):
    pkPropasalId: Optional[int] = None
    propasalNo: Optional[Optional[str]] = None
    propasalCode: Optional[Optional[int]] = None
    propasalDt: Optional[Optional[datetime]] = None
    fkSupplierId: Optional[Optional[int]] = None
    through: Optional[Optional[int]] = None
    Payterm: Optional[Optional[int]] = None
    remarks: Optional[Optional[str]] = None
    photo: Optional[Optional[str]] = None
    bSold: Optional[Optional[int]] = None
    accessories: Optional[Optional[str]] = None
    bCancel: Optional[Optional[bool]] = None
    CancelBy: Optional[Optional[int]] = None
    CancelDt: Optional[Optional[datetime]] = None
    cReason: Optional[Optional[str]] = None
    createDt: Optional[Optional[datetime]] = None
    createBy: Optional[Optional[int]] = None
    confidential: Optional[Optional[str]] = None
    waitinglist: Optional[Optional[str]] = None
    finalPrice: Optional[Optional[str]] = None
    PurchasedBy: Optional[Optional[int]] = None

class ProposalResponse(ProposalBase):
    model_config = ConfigDict(from_attributes=True)

