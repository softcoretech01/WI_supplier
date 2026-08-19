from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Machine(Base):
    __tablename__ = 'mmachine'

    MachineId: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    MCode: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    MName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    fkMakeId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    Remarks: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    CreateDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    Createby: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bActive: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    bSink: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Relationships (Logical & Physical)
