from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class QuotationDetail(Base):
    __tablename__ = 'tQuotationDtl'

    pkQuotationDtlid: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    fkQuotationid: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    fkEnquiryDtlId: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    fkPropasalDtlId: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    Qty: Mapped[Optional[Decimal]] = mapped_column(Numeric, nullable=True)
    Rate: Mapped[Optional[Decimal]] = mapped_column(Numeric, nullable=True)
    bCancel: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    bSalConfig: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Relationships (Logical & Physical)
