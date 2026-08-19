from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class ProposalDetail(Base):
    __tablename__ = 'tSupplierPropasalDtl'

    pkPropasalDtlId: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    fkPropasalId: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    fkMachineId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fkmModelid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fkWidthId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    machColor: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    machYear: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    Quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric, nullable=True)
    Rate: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    PriceTerm: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fkCurrencyId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fkPriorityId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    Ratetype: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    Macmodel: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bCancel: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    bQuotation: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Relationships (Logical & Physical)
    machine = relationship('Machine', primaryjoin='ProposalDetail.fkMachineId == Machine.MachineId', foreign_keys='ProposalDetail.fkMachineId')
    # proposal: Mapped['Proposal'] = relationship('Proposal', back_populates='details')
    machine_model = relationship('MachineModel', primaryjoin='ProposalDetail.fkmModelid == MachineModel.mModelId', foreign_keys='ProposalDetail.fkmModelid')
