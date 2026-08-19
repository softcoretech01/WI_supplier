from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Proposal(Base):
    __tablename__ = 'tSupplierPropasal'

    pkPropasalId: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    propasalNo: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    propasalCode: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    propasalDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    fkSupplierId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    through: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    Payterm: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    remarks: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    photo: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    bSold: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    accessories: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    bCancel: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    CancelBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    CancelDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    cReason: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    createDt: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    createBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    confidential: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    waitinglist: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    finalPrice: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    PurchasedBy: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships (Logical & Physical)
    # No physical FK for Supplier in DB, but logical relationship exists
    # supplier: Mapped['Supplier'] = relationship('Supplier', primaryjoin='Proposal.fkSupplierId == Supplier.SupplierId')
    details = relationship('ProposalDetail', primaryjoin='Proposal.pkPropasalId == ProposalDetail.fkPropasalId', foreign_keys='ProposalDetail.fkPropasalId')
