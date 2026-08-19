from typing import Optional
from datetime import datetime
from sqlalchemy import BigInteger, Boolean, Integer, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class PendingWork(Base):
    __tablename__ = 'tPendingWork'

    pkPendWorkid: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    fkuserid: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    pendingWork: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    CreateDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    CreateBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bComplete: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    bactive: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    fkbuyerid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fksupplierid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    AssignTo: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    WorkDate: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    DueDateCompletion: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    AssignBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    Status: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    DateOfCompletion: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    ModifyDate: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    ModifyBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
