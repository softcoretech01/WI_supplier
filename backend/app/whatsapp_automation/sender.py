"""
Real WhatsAppSender for the Meta Cloud API (synchronous), plus a default sales
notifier.

Reuses the existing project conventions: the same access-token / phone-number-id
settings and mock-mode behaviour as `services/whatsapp_service.py`, and reuses
`PdfService` for proposal PDFs. A synchronous client is used because the
orchestrator is synchronous (the async webhook offloads it to a threadpool).

NOT verified against live Meta in this environment — do not claim live delivery
until tested with a real token (Phase 13 caveat).
"""
from __future__ import annotations
import logging
import httpx

from app.core.config import settings
from app.services.pdf_service import PdfService

logger = logging.getLogger(__name__)


def _is_mock(token: str) -> bool:
    return (not token) or ("mock" in token.lower())


class CloudApiSender:
    """Implements the `WhatsAppSender` port against Meta Cloud API v19.0."""

    def __init__(self, access_token: str | None = None, phone_number_id: str | None = None,
                 timeout: float = 15.0):
        self.access_token = access_token or settings.WHATSAPP_ACCESS_TOKEN
        self.phone_id = phone_number_id or settings.WHATSAPP_PHONE_NUMBER_ID
        self.base_url = f"https://graph.facebook.com/v19.0/{self.phone_id}"
        self.timeout = timeout

    # -------------------------------------------------------------- public port
    def send_text(self, to: str, body: str) -> str:
        return self._send_message({
            "messaging_product": "whatsapp", "recipient_type": "individual",
            "to": to, "type": "text", "text": {"preview_url": False, "body": body},
        })

    def send_interactive(self, to: str, interactive: dict) -> str:
        return self._send_message({
            "messaging_product": "whatsapp", "recipient_type": "individual",
            "to": to, "type": "interactive", "interactive": interactive,
        })

    def send_document_proposal(self, to: str, caption: str, erp_proposal_id: int,
                               proposal_obj) -> str:
        pdf = PdfService.generate_proposal_pdf(proposal_obj)   # reuse existing PDF service
        media_id = self._upload_media(pdf, filename=f"Proposal_{erp_proposal_id}.pdf")
        return self._send_message({
            "messaging_product": "whatsapp", "recipient_type": "individual",
            "to": to, "type": "document",
            "document": {"id": media_id, "caption": caption,
                         "filename": f"Proposal_{erp_proposal_id}.pdf"},
        })

    # -------------------------------------------------------------- internals
    def _send_message(self, payload: dict) -> str:
        if _is_mock(self.access_token):
            logger.info("[WA mock] send to %s type=%s", payload.get("to"), payload.get("type"))
            return "wamid.mock"
        headers = {"Authorization": f"Bearer {self.access_token}",
                   "Content-Type": "application/json"}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/messages", headers=headers, json=payload)
            if resp.status_code != 200:
                logger.error("WA send error %s: %s", resp.status_code, resp.text)
            resp.raise_for_status()
            return resp.json().get("messages", [{}])[0].get("id", "unknown_id")

    def _upload_media(self, pdf_bytes, filename: str) -> str:
        if _is_mock(self.access_token):
            return "mock_media_id"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        files = {"file": (filename, pdf_bytes.getvalue(), "application/pdf")}
        data = {"messaging_product": "whatsapp"}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/media", headers=headers, data=data, files=files)
            if resp.status_code != 200:
                logger.error("WA media upload error %s: %s", resp.status_code, resp.text)
            resp.raise_for_status()
            return resp.json().get("id")


class LoggingSalesNotifier:
    """Default `SalesNotifier`. The durable record is the `wa_leads` row created by
    the orchestrator; this hook logs and is the extension point for email/Slack/ERP
    follow-up (e.g. writing to tPendingWork) later."""

    def notify_lead(self, lead: dict) -> None:
        logger.info("[SALES LEAD] conv=%s number=%s status=%s req=%s proposal=%s",
                    lead.get("conversation_id"), lead.get("wa_number"),
                    lead.get("status"), lead.get("requirement_summary"),
                    lead.get("selected_erp_proposal_id"))

    def notify_handover(self, conversation_id: int, wa_number: str, reason: str) -> None:
        logger.info("[HANDOVER] conv=%s number=%s reason=%s", conversation_id, wa_number, reason)
