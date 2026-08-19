"""
Schema Layer
Defines Pydantic models for data validation, serialization, and deserialization.
"""
from pydantic import BaseModel, ConfigDict

class AttachmentBase(BaseModel):
    AttachmentId: int
    MessageId: int
    Filename: str

class AttachmentCreate(AttachmentBase):
    pass

class AttachmentUpdate(BaseModel):
    AttachmentId: Optional[int] = None
    MessageId: Optional[int] = None
    Filename: Optional[str] = None

class AttachmentResponse(AttachmentBase):
    model_config = ConfigDict(from_attributes=True)

