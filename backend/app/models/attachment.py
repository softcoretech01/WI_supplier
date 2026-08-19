from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Attachment(Base):
    __tablename__ = 'tblAttachements'

    AttachmentId: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    MessageId: Mapped[int] = mapped_column(Integer)
    Filename: Mapped[str] = mapped_column(String)

    # Relationships (Logical & Physical)
