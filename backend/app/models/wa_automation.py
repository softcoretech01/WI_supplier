"""
Phase 3 — Application-level data model for WhatsApp sales automation.

All tables live in the existing MySQL application database (`EtexHistory`) on
`MySQLBase`, alongside `history_logs`. They store ONLY automation/conversation
state. ERP master data (suppliers, buyers, machines, proposals) is never
duplicated here — we reference ERP rows by id only (e.g. `erp_buyer_id`,
`erp_proposal_id`).

Generic SQLAlchemy column types are used so the schema also builds on SQLite
for automated tests.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, BigInteger, String, Text, Boolean, DateTime, Numeric,
    ForeignKey, Index,
)
from sqlalchemy.orm import relationship
from app.db.mysql_database import MySQLBase


class WAConversation(MySQLBase):
    """One row per WhatsApp customer conversation (keyed by normalised number)."""
    __tablename__ = "wa_conversations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    wa_number = Column(String(32), nullable=False, index=True)   # normalised digits
    display_name = Column(String(255), nullable=True)            # WhatsApp profile name
    erp_buyer_id = Column(Integer, nullable=True, index=True)    # mBuyer.BuyerId if matched (NOT created)

    state = Column(String(40), nullable=False, default="NEW", index=True)
    current_question_key = Column(String(64), nullable=True)     # question awaiting an answer

    selected_category = Column(String(255), nullable=True)
    selected_erp_proposal_id = Column(BigInteger, nullable=True)  # tSupplierPropasal.pkPropasalId

    lead_status = Column(String(40), nullable=True)              # e.g. INTERESTED / NOT_INTERESTED
    assigned_to = Column(String(255), nullable=True)             # sales user
    is_human_handover = Column(Boolean, nullable=False, default=False)

    # Ordered option ids/labels for the current selection step (category/offer/interest),
    # so a customer may reply with a list id OR a 1-based number. JSON-encoded.
    pending_options = Column(Text, nullable=True)
    # Consecutive invalid/unrecognised replies at the current step (retry handling).
    retry_count = Column(Integer, nullable=False, default=0)

    unread_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_inbound_at = Column(DateTime, nullable=True)
    last_outbound_at = Column(DateTime, nullable=True)

    messages = relationship("WAMessage", back_populates="conversation",
                            cascade="all, delete-orphan")
    answers = relationship("WAAnswer", back_populates="conversation",
                           cascade="all, delete-orphan")


class WAMessage(MySQLBase):
    """Phase 16 — inbound/outbound message log (superset of what history_logs stores)."""
    __tablename__ = "wa_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("wa_conversations.id"), nullable=False, index=True)
    wa_message_id = Column(String(128), nullable=True, index=True)  # Meta message id (wamid...)
    wa_number = Column(String(32), nullable=False)
    direction = Column(String(3), nullable=False)                  # 'in' | 'out'
    msg_type = Column(String(24), nullable=False, default="text")  # text|interactive|document|image
    content = Column(Text, nullable=True)
    media_id = Column(String(128), nullable=True)
    erp_proposal_id = Column(BigInteger, nullable=True)            # offer/proposal referenced
    status = Column(String(16), nullable=True)                     # SENT|DELIVERED|READ|FAILED
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    conversation = relationship("WAConversation", back_populates="messages")


class WAQuestion(MySQLBase):
    """Phase 3 — configurable questionnaire question."""
    __tablename__ = "wa_questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(64), nullable=False, unique=True)          # stable machine key
    text = Column(Text, nullable=False)
    order = Column(Integer, nullable=False, default=0, index=True)
    qtype = Column(String(20), nullable=False, default="TEXT")     # QuestionType value
    required = Column(Boolean, nullable=False, default=True)
    active = Column(Boolean, nullable=False, default=True)
    erp_field = Column(String(64), nullable=True)                  # requirement mapping key
    validation_regex = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    options = relationship("WAQuestionOption", back_populates="question",
                           cascade="all, delete-orphan", order_by="WAQuestionOption.order")


class WAQuestionOption(MySQLBase):
    """Options for SINGLE_SELECT / MULTI_SELECT / YES_NO questions."""
    __tablename__ = "wa_question_options"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(Integer, ForeignKey("wa_questions.id"), nullable=False, index=True)
    value = Column(String(128), nullable=False)
    label = Column(String(255), nullable=False)
    order = Column(Integer, nullable=False, default=0)
    active = Column(Boolean, nullable=False, default=True)

    question = relationship("WAQuestion", back_populates="options")


class WAAnswer(MySQLBase):
    """Phase 4 — a stored answer to one question in one conversation."""
    __tablename__ = "wa_answers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("wa_conversations.id"), nullable=False, index=True)
    question_key = Column(String(64), nullable=False)
    raw_value = Column(Text, nullable=True)
    normalized_value = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("WAConversation", back_populates="answers")
    __table_args__ = (Index("ix_wa_answers_conv_q", "conversation_id", "question_key"),)


class WARequirement(MySQLBase):
    """Phase 6 — structured requirement extracted from answers (one per conversation)."""
    __tablename__ = "wa_requirements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("wa_conversations.id"),
                             nullable=False, unique=True, index=True)
    machine_type = Column(String(255), nullable=True)
    model = Column(String(255), nullable=True)
    width = Column(Integer, nullable=True)
    year_from = Column(Integer, nullable=True)
    year_to = Column(Integer, nullable=True)
    colours = Column(Integer, nullable=True)
    quantity = Column(Integer, nullable=True)
    budget_min = Column(Numeric(18, 2), nullable=True)
    budget_max = Column(Numeric(18, 2), nullable=True)
    currency = Column(String(8), nullable=True)
    location_text = Column(String(255), nullable=True)
    raw_json = Column(Text, nullable=True)                          # full extracted payload
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WALead(MySQLBase):
    """Phase 12 — sales lead created from an interested conversation.

    Never creates an ERP customer. `erp_buyer_id` is set only when the inbound
    number matched an existing `mBuyer` record.
    """
    __tablename__ = "wa_leads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("wa_conversations.id"), nullable=False, index=True)
    wa_number = Column(String(32), nullable=False, index=True)
    erp_buyer_id = Column(Integer, nullable=True)
    status = Column(String(40), nullable=False, default="INTERESTED")
    requirement_summary = Column(Text, nullable=True)
    selected_category = Column(String(255), nullable=True)
    selected_erp_proposal_id = Column(BigInteger, nullable=True)
    assigned_to = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
