"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class QuotationBase(BaseModel):
    pkQuotationid: int
    Quotno: Optional[str] = None
    QuotCode: Optional[str] = None
    fkEnquiryId: Optional[int] = None
    QuotDt: Optional[datetime] = None
    Remarks: Optional[str] = None
    bCancel: Optional[bool] = None
    CancelBy: Optional[int] = None
    cancelDt: Optional[datetime] = None
    Creason: Optional[str] = None
    CreateBy: Optional[int] = None
    CreateDt: Optional[datetime] = None
    bGenerate: Optional[bool] = None
    bulkQuotation: Optional[bool] = None
    RptFile: Optional[str] = None

class QuotationCreate(QuotationBase):
    pass

class QuotationUpdate(BaseModel):
    pkQuotationid: Optional[int] = None
    Quotno: Optional[Optional[str]] = None
    QuotCode: Optional[Optional[str]] = None
    fkEnquiryId: Optional[Optional[int]] = None
    QuotDt: Optional[Optional[datetime]] = None
    Remarks: Optional[Optional[str]] = None
    bCancel: Optional[Optional[bool]] = None
    CancelBy: Optional[Optional[int]] = None
    cancelDt: Optional[Optional[datetime]] = None
    Creason: Optional[Optional[str]] = None
    CreateBy: Optional[Optional[int]] = None
    CreateDt: Optional[Optional[datetime]] = None
    bGenerate: Optional[Optional[bool]] = None
    bulkQuotation: Optional[Optional[bool]] = None
    RptFile: Optional[Optional[str]] = None

class QuotationResponse(QuotationBase):
    model_config = ConfigDict(from_attributes=True)

