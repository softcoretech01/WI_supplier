from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class MachineModel(Base):
    __tablename__ = 'mmachinemodel'

    mModelId: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    mMCode: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    modelName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    Macmodel: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    Remarks: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    CreateDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    Createby: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bActive: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Relationships (Logical & Physical)
