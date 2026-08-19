"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class MachineModelBase(BaseModel):
    mModelId: int
    mMCode: Optional[str] = None
    modelName: Optional[str] = None
    Macmodel: Optional[str] = None
    Remarks: Optional[str] = None
    CreateDt: Optional[datetime] = None
    Createby: Optional[int] = None
    bActive: Optional[bool] = None

class MachineModelCreate(MachineModelBase):
    pass

class MachineModelUpdate(BaseModel):
    mModelId: Optional[int] = None
    mMCode: Optional[Optional[str]] = None
    modelName: Optional[Optional[str]] = None
    Macmodel: Optional[Optional[str]] = None
    Remarks: Optional[Optional[str]] = None
    CreateDt: Optional[Optional[datetime]] = None
    Createby: Optional[Optional[int]] = None
    bActive: Optional[Optional[bool]] = None

class MachineModelResponse(MachineModelBase):
    model_config = ConfigDict(from_attributes=True)

