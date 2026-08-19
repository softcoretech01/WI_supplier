from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Supplier(Base):
    __tablename__ = 'mSupplier'

    SupplierId: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    sCode: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    sName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    rateId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bActive: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Relationships (Logical & Physical)
