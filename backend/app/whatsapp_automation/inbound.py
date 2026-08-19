"""
Phase 4 — Normalised inbound message + Meta webhook parser.

`InboundMessage` is the neutral shape the orchestrator consumes, so it never needs
to know Meta's payload structure (keeps it unit-testable). `parse_webhook` converts
a raw Meta Cloud API webhook body into a list of `InboundMessage` (message events
only; delivery-status events are handled separately by the existing webhook).
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass
class InboundMessage:
    wa_number: str                      # sender phone (digits)
    kind: str                           # 'text' | 'interactive' | 'other'
    text: str = ""                      # text body (for text messages)
    selection_id: Optional[str] = None  # button/list reply id (interactive)
    selection_title: Optional[str] = None
    display_name: Optional[str] = None
    wa_message_id: Optional[str] = None
    msg_type: str = "text"              # original WA type

    @property
    def payload_text(self) -> str:
        """Best-effort text for logging / free-text matching."""
        return self.selection_title or self.text or ""


def parse_webhook(payload: dict) -> list[InboundMessage]:
    """Extract inbound customer messages from a Meta webhook body. Returns [] for
    status-only or malformed payloads (never raises)."""
    out: list[InboundMessage] = []
    if not isinstance(payload, dict):
        return out
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) or {}
            messages = value.get("messages") or []
            if not messages:
                continue
            # profile name (best-effort)
            contacts = value.get("contacts") or []
            name = None
            if contacts:
                name = (contacts[0].get("profile") or {}).get("name")
            for msg in messages:
                out.append(_parse_message(msg, name))
    return out


def _parse_message(msg: dict, display_name: Optional[str]) -> InboundMessage:
    wa_number = str(msg.get("from") or "")
    wa_message_id = msg.get("id")
    mtype = msg.get("type") or "text"

    if mtype == "text":
        return InboundMessage(
            wa_number=wa_number, kind="text", msg_type=mtype,
            text=(msg.get("text") or {}).get("body", ""),
            display_name=display_name, wa_message_id=wa_message_id,
        )

    if mtype == "interactive":
        inter = msg.get("interactive") or {}
        itype = inter.get("type")
        reply = inter.get(itype) or inter.get("button_reply") or inter.get("list_reply") or {}
        return InboundMessage(
            wa_number=wa_number, kind="interactive", msg_type=mtype,
            selection_id=reply.get("id"), selection_title=reply.get("title"),
            text=reply.get("title", ""), display_name=display_name,
            wa_message_id=wa_message_id,
        )

    # buttons (template quick-reply), or unsupported types → treat as 'other'
    if mtype == "button":
        btn = msg.get("button") or {}
        return InboundMessage(
            wa_number=wa_number, kind="interactive", msg_type=mtype,
            selection_id=btn.get("payload"), selection_title=btn.get("text"),
            text=btn.get("text", ""), display_name=display_name, wa_message_id=wa_message_id,
        )

    return InboundMessage(
        wa_number=wa_number, kind="other", msg_type=mtype,
        display_name=display_name, wa_message_id=wa_message_id,
    )
