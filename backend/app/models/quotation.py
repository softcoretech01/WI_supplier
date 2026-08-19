from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Quotation(Base):
    __tablename__ = 'tQuotation'

    pkQuotationid: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    Quotno: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    QuotCode: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    fkEnquiryId: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    QuotDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    Remarks: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    bCancel: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    CancelBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cancelDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    Creason: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    CreateBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    CreateDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    bGenerate: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    bulkQuotation: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    RptFile: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relationships (Logical & Physical)
