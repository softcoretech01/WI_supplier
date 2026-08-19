"""
Phase 13/18 — Live WhatsApp Inbox REST API.

Read/act on WhatsApp automation conversations, requirements, leads and messages.
All endpoints are protected by the existing JWT auth (`get_current_user`, Phase 17)
and read the application DB (EtexHistory). Manual replies reuse the existing
WhatsApp Cloud API sender. No ERP writes.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.db.mysql_database import get_mysql_db
from app.api.deps import get_current_user
from app.api.responses import StandardResponse, success_response
from app.whatsapp_automation import inbox_service as svc
from app.whatsapp_automation.sender import CloudApiSender

router = APIRouter(prefix="/api/wa", tags=["WhatsApp Inbox"])


@router.get("/conversations", response_model=StandardResponse[dict])
def list_conversations(
    state: Optional[str] = Query(None),
    handover: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_mysql_db),
    user: dict = Depends(get_current_user),
):
    return success_response(data=svc.list_conversations(
        db, state=state, handover=handover, search=search, limit=limit, offset=offset))


@router.get("/conversations/{conv_id}", response_model=StandardResponse[dict])
def get_conversation(conv_id: int, db: Session = Depends(get_mysql_db),
                     user: dict = Depends(get_current_user)):
    data = svc.get_conversation_detail(db, conv_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return success_response(data=data)


@router.get("/conversations/{conv_id}/messages", response_model=StandardResponse[list])
def get_messages(conv_id: int, limit: int = Query(200, ge=1, le=500),
                 offset: int = Query(0, ge=0), db: Session = Depends(get_mysql_db),
                 user: dict = Depends(get_current_user)):
    return success_response(data=svc.get_messages(db, conv_id, limit=limit, offset=offset))


@router.post("/conversations/{conv_id}/read", response_model=StandardResponse[dict])
def mark_read(conv_id: int, db: Session = Depends(get_mysql_db),
              user: dict = Depends(get_current_user)):
    if not svc.mark_read(db, conv_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return success_response(data={"id": conv_id, "unread_count": 0})


class HandoverRequest(BaseModel):
    on: bool = True


@router.post("/conversations/{conv_id}/handover", response_model=StandardResponse[dict])
def set_handover(conv_id: int, req: HandoverRequest = Body(...),
                 db: Session = Depends(get_mysql_db), user: dict = Depends(get_current_user)):
    data = svc.set_handover(db, conv_id, req.on, assignee=user.get("username") if req.on else None)
    if data is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return success_response(data=data)


class AssignRequest(BaseModel):
    assignee: Optional[str] = None


@router.post("/conversations/{conv_id}/assign", response_model=StandardResponse[dict])
def assign(conv_id: int, req: AssignRequest = Body(...), db: Session = Depends(get_mysql_db),
           user: dict = Depends(get_current_user)):
    data = svc.assign(db, conv_id, req.assignee or user.get("username"))
    if data is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return success_response(data=data)


class ReplyRequest(BaseModel):
    body: str


@router.post("/conversations/{conv_id}/reply", response_model=StandardResponse[dict])
def reply(conv_id: int, req: ReplyRequest = Body(...), db: Session = Depends(get_mysql_db),
          user: dict = Depends(get_current_user)):
    """Send a manual sales reply over WhatsApp and log it. Puts the conversation
    into human-handover so automation stops."""
    conv = svc.get_conversation_detail(db, conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    body = (req.body or "").strip()
    if not body:
        raise HTTPException(status_code=400, detail="Message body is required")

    sender = CloudApiSender()
    try:
        mid = sender.send_text(conv["wa_number"], body)
        result = svc.record_outbound_reply(db, conv_id, body, wa_message_id=mid, status="SENT")
        return success_response(data=result, message="Reply sent")
    except Exception as exc:  # noqa: BLE001
        # log the failed attempt so it is visible in the thread
        svc.record_outbound_reply(db, conv_id, body, wa_message_id=None,
                                  status="FAILED", error=str(exc)[:500])
        raise HTTPException(status_code=502, detail=f"WhatsApp send failed: {exc}")
