"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional
from decimal import Decimal

class ProposalDetailBase(BaseModel):
    pkPropasalDtlId: int
    fkPropasalId: Optional[int] = None
    fkMachineId: Optional[int] = None
    fkmModelid: Optional[int] = None
    fkWidthId: Optional[int] = None
    machColor: Optional[str] = None
    machYear: Optional[str] = None
    Quantity: Optional[Decimal] = None
    Rate: Optional[str] = None
    PriceTerm: Optional[int] = None
    fkCurrencyId: Optional[int] = None
    fkPriorityId: Optional[int] = None
    Ratetype: Optional[int] = None
    Macmodel: Optional[int] = None
    bCancel: Optional[bool] = None
    bQuotation: Optional[bool] = None

class ProposalDetailCreate(ProposalDetailBase):
    pass

class ProposalDetailUpdate(BaseModel):
    pkPropasalDtlId: Optional[int] = None
    fkPropasalId: Optional[Optional[int]] = None
    fkMachineId: Optional[Optional[int]] = None
    fkmModelid: Optional[Optional[int]] = None
    fkWidthId: Optional[Optional[int]] = None
    machColor: Optional[Optional[str]] = None
    machYear: Optional[Optional[str]] = None
    Quantity: Optional[Optional[Decimal]] = None
    Rate: Optional[Optional[str]] = None
    PriceTerm: Optional[Optional[int]] = None
    fkCurrencyId: Optional[Optional[int]] = None
    fkPriorityId: Optional[Optional[int]] = None
    Ratetype: Optional[Optional[int]] = None
    Macmodel: Optional[Optional[int]] = None
    bCancel: Optional[Optional[bool]] = None
    bQuotation: Optional[Optional[bool]] = None

class ProposalDetailResponse(ProposalDetailBase):
    model_config = ConfigDict(from_attributes=True)

