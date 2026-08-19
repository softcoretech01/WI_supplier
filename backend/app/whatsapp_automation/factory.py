"""
Wiring for the real (production) orchestrator + Meta webhook signature check.

Kept separate from the orchestrator so the orchestrator itself has no hard
dependency on Meta/ERP/config and stays unit-testable with fakes.
"""
from __future__ import annotations
import hmac
import hashlib
import logging

from app.core.config import settings
from .orchestrator import ConversationOrchestrator, OrchestratorConfig
from .questionnaire import load_questions, DEFAULT_QUESTIONS
from .erp_provider import RealErpProvider
from .sender import CloudApiSender, LoggingSalesNotifier
from .categorization import default_categorizer

logger = logging.getLogger(__name__)


def build_orchestrator(app_session, erp_session, today=None) -> ConversationOrchestrator:
    """Construct a production orchestrator.

    `app_session` -> MySQL EtexHistory (application data).
    `erp_session` -> SQL Server EtexLive (read-only master data).
    Falls back to the built-in default questionnaire if the DB has none seeded.
    """
    try:
        questions = load_questions(app_session) or DEFAULT_QUESTIONS
    except Exception:
        logger.exception("load_questions failed; using DEFAULT_QUESTIONS")
        questions = DEFAULT_QUESTIONS

    cfg = OrchestratorConfig(
        company_name=settings.COMPANY_DISPLAY_NAME,
        lookback_days=settings.OFFER_LOOKBACK_DAYS,
        default_country_code=settings.DEFAULT_COUNTRY_CODE,
        max_offers=settings.MAX_OFFERS_PER_MESSAGE,
        max_categories=settings.MAX_CATEGORIES_PER_MESSAGE,
        max_retries=settings.WA_MAX_RETRIES,
        today=today,
    )
    return ConversationOrchestrator(
        session=app_session,
        sender=CloudApiSender(),
        erp=RealErpProvider(erp_session),
        notifier=LoggingSalesNotifier(),
        questions=questions,
        config=cfg,
        categorizer=default_categorizer,
    )


def verify_meta_signature(app_secret: str, raw_body: bytes, signature_header: str | None) -> bool:
    """Validate Meta's `X-Hub-Signature-256: sha256=<hex>` header (Phase 17)."""
    if not app_secret or not signature_header:
        return False
    if not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    provided = signature_header.split("=", 1)[1]
    return hmac.compare_digest(expected, provided)


def process_inbound_payload(payload: dict, today=None) -> int:
    """Parse a Meta webhook body and run each inbound message through a freshly
    wired orchestrator. Returns the number of messages processed. Opens and closes
    its own DB sessions. Safe to call from a threadpool.
    """
    from .inbound import parse_webhook
    messages = parse_webhook(payload)
    if not messages:
        return 0
    from app.db.mysql_database import MySQLSessionLocal
    from app.db.database import SessionLocal
    app_session = MySQLSessionLocal()
    erp_session = SessionLocal()
    processed = 0
    try:
        orch = build_orchestrator(app_session, erp_session, today=today)
        for msg in messages:
            orch.handle_inbound(msg)
            processed += 1
    finally:
        app_session.close()
        erp_session.close()
    return processed
