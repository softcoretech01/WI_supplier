"""
Phase 13/18 — Live inbox read/query service.

Pure session-based functions over the application tables (MySQL in production,
SQLite in tests). No ERP writes. Returns JSON-serialisable dicts. The HTTP router
wires sessions, auth and the WhatsApp sender around these.
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional
import json

import app.models.wa_automation as M
from .states import ConversationState as CS


def _iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.isoformat() if dt else None


def _preview(text: Optional[str], n: int = 80) -> str:
    t = (text or "").replace("\n", " ").strip()
    return t if len(t) <= n else t[: n - 1] + "…"


def _last_message(session, conv_id: int):
    return (session.query(M.WAMessage)
            .filter(M.WAMessage.conversation_id == conv_id)
            .order_by(M.WAMessage.id.desc()).first())


def conversation_summary(session, conv) -> dict:
    last = _last_message(session, conv.id)
    return {
        "id": conv.id,
        "wa_number": conv.wa_number,
        "display_name": conv.display_name,
        "state": conv.state,
        "lead_status": conv.lead_status,
        "is_human_handover": bool(conv.is_human_handover),
        "assigned_to": conv.assigned_to,
        "unread_count": conv.unread_count or 0,
        "selected_category": conv.selected_category,
        "selected_erp_proposal_id": conv.selected_erp_proposal_id,
        "erp_buyer_id": conv.erp_buyer_id,
        "last_inbound_at": _iso(conv.last_inbound_at),
        "last_outbound_at": _iso(conv.last_outbound_at),
        "updated_at": _iso(conv.updated_at),
        "last_message": None if not last else {
            "direction": last.direction,
            "msg_type": last.msg_type,
            "preview": _preview(last.content),
            "created_at": _iso(last.created_at),
        },
    }


def list_conversations(session, *, state: Optional[str] = None,
                       handover: Optional[bool] = None, search: Optional[str] = None,
                       limit: int = 25, offset: int = 0) -> dict:
    q = session.query(M.WAConversation)
    if state:
        q = q.filter(M.WAConversation.state == state)
    if handover is not None:
        q = q.filter(M.WAConversation.is_human_handover == handover)
    if search:
        s = search.strip()
        digits = "".join(c for c in s if c.isdigit())
        like = f"%{s}%"
        conds = [M.WAConversation.display_name.like(like)]
        if digits:
            conds.append(M.WAConversation.wa_number.like(f"%{digits}%"))
        from sqlalchemy import or_
        q = q.filter(or_(*conds))
    total = q.count()
    rows = (q.order_by(M.WAConversation.updated_at.desc(), M.WAConversation.id.desc())
            .offset(offset).limit(limit).all())
    return {"items": [conversation_summary(session, c) for c in rows],
            "total": total, "limit": limit, "offset": offset}


def get_requirement(session, conv_id: int) -> Optional[dict]:
    r = session.query(M.WARequirement).filter_by(conversation_id=conv_id).first()
    if not r:
        return None
    return {
        "machine_type": r.machine_type, "model": r.model, "width": r.width,
        "year_from": r.year_from, "year_to": r.year_to, "quantity": r.quantity,
        "budget_max": float(r.budget_max) if r.budget_max is not None else None,
        "location_text": r.location_text,
    }


def get_answers(session, conv_id: int) -> list[dict]:
    rows = (session.query(M.WAAnswer).filter_by(conversation_id=conv_id)
            .order_by(M.WAAnswer.id).all())
    return [{"question_key": a.question_key,
             "value": a.normalized_value if a.normalized_value not in (None, "") else a.raw_value}
            for a in rows]


def get_lead(session, conv_id: int) -> Optional[dict]:
    lead = session.query(M.WALead).filter_by(conversation_id=conv_id).first()
    if not lead:
        return None
    return {
        "id": lead.id, "status": lead.status,
        "requirement_summary": lead.requirement_summary,
        "selected_category": lead.selected_category,
        "selected_erp_proposal_id": lead.selected_erp_proposal_id,
        "assigned_to": lead.assigned_to, "notes": lead.notes,
        "created_at": _iso(lead.created_at),
    }


def get_conversation_detail(session, conv_id: int) -> Optional[dict]:
    conv = session.query(M.WAConversation).filter_by(id=conv_id).first()
    if not conv:
        return None
    data = conversation_summary(session, conv)
    data["requirement"] = get_requirement(session, conv_id)
    data["answers"] = get_answers(session, conv_id)
    data["lead"] = get_lead(session, conv_id)
    return data


def get_messages(session, conv_id: int, limit: int = 200, offset: int = 0) -> list[dict]:
    rows = (session.query(M.WAMessage).filter_by(conversation_id=conv_id)
            .order_by(M.WAMessage.id).offset(offset).limit(limit).all())
    out = []
    for m in rows:
        content = m.content
        # interactive payloads are stored as JSON; show a friendly summary
        if m.msg_type == "interactive" and content:
            content = _summarize_interactive(content)
        out.append({
            "id": m.id, "direction": m.direction, "msg_type": m.msg_type,
            "content": content, "status": m.status, "media_id": m.media_id,
            "erp_proposal_id": m.erp_proposal_id, "error": m.error,
            "created_at": _iso(m.created_at),
        })
    return out


def _summarize_interactive(raw: str) -> str:
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return raw
    body = (obj.get("body") or {}).get("text", "")
    action = obj.get("action") or {}
    if obj.get("type") == "button":
        labels = [b["reply"]["title"] for b in action.get("buttons", [])]
        return f"{body}  [buttons: {', '.join(labels)}]"
    if obj.get("type") == "list":
        rows = []
        for sec in action.get("sections", []):
            rows += [r["title"] for r in sec.get("rows", [])]
        return f"{body}  [list: {', '.join(rows)}]"
    return body or raw


# ---------------------------------------------------------------- mutations
def mark_read(session, conv_id: int) -> bool:
    conv = session.query(M.WAConversation).filter_by(id=conv_id).first()
    if not conv:
        return False
    conv.unread_count = 0
    session.commit()
    return True


def set_handover(session, conv_id: int, on: bool, assignee: Optional[str] = None) -> Optional[dict]:
    conv = session.query(M.WAConversation).filter_by(id=conv_id).first()
    if not conv:
        return None
    conv.is_human_handover = on
    if on:
        conv.state = CS.HUMAN_HANDOVER.value      # explicit human takeover stops automation
    if assignee is not None:
        conv.assigned_to = assignee
    session.commit()
    return conversation_summary(session, conv)


def assign(session, conv_id: int, assignee: Optional[str]) -> Optional[dict]:
    conv = session.query(M.WAConversation).filter_by(id=conv_id).first()
    if not conv:
        return None
    conv.assigned_to = assignee
    session.commit()
    return conversation_summary(session, conv)


def record_outbound_reply(session, conv_id: int, body: str,
                          wa_message_id: Optional[str], status: str = "SENT",
                          error: Optional[str] = None) -> Optional[dict]:
    """Log a manual sales reply as an outbound message and put the conversation
    into human-handover (a human is now driving it)."""
    conv = session.query(M.WAConversation).filter_by(id=conv_id).first()
    if not conv:
        return None
    session.add(M.WAMessage(
        conversation_id=conv.id, wa_number=conv.wa_number, direction="out",
        msg_type="text", content=body, status=status, error=error,
        wa_message_id=wa_message_id))
    conv.is_human_handover = True
    conv.last_outbound_at = datetime.utcnow()
    session.commit()
    return {"id": conv.id, "status": status, "error": error}
