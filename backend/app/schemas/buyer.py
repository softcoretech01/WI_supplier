"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional

class BuyerBase(BaseModel):
    BuyerId: int
    bCode: Optional[str] = None
    bName: Optional[str] = None
    rateId: Optional[int] = None
    bActive: Optional[bool] = None
    bSink: Optional[bool] = None

class BuyerCreate(BuyerBase):
    pass

class BuyerUpdate(BaseModel):
    BuyerId: Optional[int] = None
    bCode: Optional[Optional[str]] = None
    bName: Optional[Optional[str]] = None
    rateId: Optional[Optional[int]] = None
    bActive: Optional[Optional[bool]] = None
    bSink: Optional[Optional[bool]] = None

class BuyerResponse(BuyerBase):
    model_config = ConfigDict(from_attributes=True)

