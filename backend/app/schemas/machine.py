"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class MachineBase(BaseModel):
    MachineId: int
    MCode: Optional[str] = None
    MName: Optional[str] = None
    fkMakeId: Optional[int] = None
    Remarks: Optional[str] = None
    CreateDt: Optional[datetime] = None
    Createby: Optional[int] = None
    bActive: Optional[bool] = None
    bSink: Optional[bool] = None

class MachineCreate(MachineBase):
    pass

class MachineUpdate(BaseModel):
    MachineId: Optional[int] = None
    MCode: Optional[Optional[str]] = None
    MName: Optional[Optional[str]] = None
    fkMakeId: Optional[Optional[int]] = None
    Remarks: Optional[Optional[str]] = None
    CreateDt: Optional[Optional[datetime]] = None
    Createby: Optional[Optional[int]] = None
    bActive: Optional[Optional[bool]] = None
    bSink: Optional[Optional[bool]] = None

class MachineResponse(MachineBase):
    model_config = ConfigDict(from_attributes=True)

