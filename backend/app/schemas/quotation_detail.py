"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional
from decimal import Decimal

class QuotationDetailBase(BaseModel):
    pkQuotationDtlid: int
    fkQuotationid: Optional[int] = None
    fkEnquiryDtlId: Optional[int] = None
    fkPropasalDtlId: Optional[int] = None
    Qty: Optional[Decimal] = None
    Rate: Optional[Decimal] = None
    bCancel: Optional[bool] = None
    bSalConfig: Optional[bool] = None

class QuotationDetailCreate(QuotationDetailBase):
    pass

class QuotationDetailUpdate(BaseModel):
    pkQuotationDtlid: Optional[int] = None
    fkQuotationid: Optional[Optional[int]] = None
    fkEnquiryDtlId: Optional[Optional[int]] = None
    fkPropasalDtlId: Optional[Optional[int]] = None
    Qty: Optional[Optional[Decimal]] = None
    Rate: Optional[Optional[Decimal]] = None
    bCancel: Optional[Optional[bool]] = None
    bSalConfig: Optional[Optional[bool]] = None

class QuotationDetailResponse(QuotationDetailBase):
    model_config = ConfigDict(from_attributes=True)

