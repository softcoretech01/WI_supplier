"""
Ports (interfaces) the orchestrator depends on. Depending on these Protocols —
rather than concrete Meta/ERP classes — keeps the orchestrator fully unit-testable
with injected fakes, and isolates the live integrations (Phase 13, 15).

Data shapes are plain dicts (documented in `matching.py` and `erp_provider.py`)
so no ERP master data is duplicated as ORM here.
"""
from __future__ import annotations
from typing import Protocol, Optional, runtime_checkable


@runtime_checkable
class WhatsAppSender(Protocol):
    """Outbound WhatsApp Cloud API surface used by the orchestrator.

    Implementations return the Meta message id (wamid...) on success and raise on
    failure. Interactive payloads are produced by `interactive.py`.
    """
    def send_text(self, to: str, body: str) -> str: ...
    def send_interactive(self, to: str, interactive: dict) -> str: ...
    def send_document_proposal(self, to: str, caption: str, erp_proposal_id: int,
                               proposal_obj) -> str: ...


@runtime_checkable
class ErpDataProvider(Protocol):
    """Read-only access to EtexLive. Never writes to the ERP."""

    def find_buyer_by_phone(self, phone: str) -> Optional[dict]:
        """Return {'erp_buyer_id', 'name'} for a matching mBuyer contact, or None."""
        ...

    def load_candidates(self, requirement: dict, lookback_days: int | None = None,
                        today=None) -> list[dict]:
        """Return candidate machine/proposal dicts (see matching.py) for a requirement.
        When `lookback_days` is given, restrict to machines with a recent proposal."""
        ...

    def load_offers_for_category(self, category: str, requirement: dict,
                                 lookback_days: int, today=None) -> list[dict]:
        """Return recent, valid offer candidates for a chosen category."""
        ...

    def get_proposal(self, erp_proposal_id: int):
        """Return the ERP Proposal ORM object (for PDF generation), or None."""
        ...


@runtime_checkable
class SalesNotifier(Protocol):
    """Notify the sales team about a new/updated lead or a human-handover."""
    def notify_lead(self, lead: dict) -> None: ...
    def notify_handover(self, conversation_id: int, wa_number: str, reason: str) -> None: ...
