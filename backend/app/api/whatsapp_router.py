from fastapi import APIRouter, Depends, Request, HTTPException
from typing import Optional
from pydantic import BaseModel
import hmac
import hashlib
import os
from app.services.whatsapp_service import WhatsAppService
from app.services.proposal_service import ProposalService
from app.api.deps import get_proposal_service
from app.models.buyer import Buyer
from app.db.mysql_database import MySQLSessionLocal
from app.models.history_log import HistoryLog


router = APIRouter(prefix="/api/whatsapp", tags=["WhatsApp"])

from sqlalchemy import text
from sqlalchemy.orm import Session

class SendWhatsAppRequest(BaseModel):
    proposal_id: int
    buyer_id: int
    caption: str
    phone_number: Optional[str] = None

from app.db.database import get_db

@router.get("/contact-phone")
def get_contact_phone(buyer_id: Optional[int] = None, supplier_id: Optional[int] = None, db: Session = Depends(get_db)):
    mobile = None
    
    if buyer_id:
        mobile = db.execute(
            text("SELECT TOP 1 contPersonMobile01 FROM mBuyerDtl WHERE BuyerId = :id AND contPersonMobile01 IS NOT NULL AND contPersonMobile01 != ''"),
            {"id": buyer_id}
        ).scalar()
        if not mobile:
            mobile = db.execute(
                text("SELECT TOP 1 contPersonMobile02 FROM mBuyerDtl WHERE BuyerId = :id AND contPersonMobile02 IS NOT NULL AND contPersonMobile02 != ''"),
                {"id": buyer_id}
            ).scalar()

    if not mobile and supplier_id:
        mobile = db.execute(
            text("SELECT TOP 1 contPersonMobile01 FROM mSupplierDtl WHERE SupplierId = :id AND contPersonMobile01 IS NOT NULL AND contPersonMobile01 != ''"),
            {"id": supplier_id}
        ).scalar()
        if not mobile:
            mobile = db.execute(
                text("SELECT TOP 1 contPersonMobile02 FROM mSupplierDtl WHERE SupplierId = :id AND contPersonMobile02 IS NOT NULL AND contPersonMobile02 != ''"),
                {"id": supplier_id}
            ).scalar()

    clean_mobile = "".join(filter(str.isdigit, str(mobile))) if mobile else ""
    return {"phone_number": clean_mobile, "raw_phone": mobile or ""}

@router.post("/send")
async def send_whatsapp(req: SendWhatsAppRequest, prop_service: ProposalService = Depends(get_proposal_service)):
    proposal = prop_service.proposal_repo.get_by_id(req.proposal_id)
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    
    wa_service = WhatsAppService()
    db = prop_service.proposal_repo.db
    
    phone_number = req.phone_number
    if not phone_number and req.buyer_id:
        raw_mob = db.execute(
            text("SELECT TOP 1 contPersonMobile01 FROM mBuyerDtl WHERE BuyerId = :id AND contPersonMobile01 IS NOT NULL AND contPersonMobile01 != ''"),
            {"id": req.buyer_id}
        ).scalar()
        if raw_mob:
            phone_number = raw_mob
            
    if not phone_number and proposal.fkSupplierId:
        raw_mob = db.execute(
            text("SELECT TOP 1 contPersonMobile01 FROM mSupplierDtl WHERE SupplierId = :id AND contPersonMobile01 IS NOT NULL AND contPersonMobile01 != ''"),
            {"id": proposal.fkSupplierId}
        ).scalar()
        if raw_mob:
            phone_number = raw_mob
            
    if not phone_number:
        raise HTTPException(status_code=400, detail="Please provide a valid recipient phone number with country code (e.g. 919876543210).")

    # Sanitize phone number (strip spaces, +, -, etc.)
    phone_number = "".join(filter(str.isdigit, str(phone_number)))
    
    buyer = prop_service.proposal_repo.db.query(Buyer).filter(Buyer.BuyerId == req.buyer_id).first()
    buyer_name = buyer.bName if buyer else "Unknown"
    
    result = await wa_service.send_proposal(req.proposal_id, req.buyer_id, buyer_name, phone_number, req.caption, proposal)
    return {"success": True, "message": "WhatsApp sent successfully", "data": result}

@router.get("/webhook")
def verify_webhook(request: Request):
    from fastapi.responses import PlainTextResponse
    from app.core.config import settings

    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    # Read the verify token from settings (pydantic loads .env into settings, NOT
    # os.environ — os.getenv returned None here, which made verification always fail).
    expected = settings.WHATSAPP_VERIFY_TOKEN or os.getenv("WHATSAPP_VERIFY_TOKEN")
    if mode == "subscribe" and token and expected and token == expected:
        # Meta requires the raw hub.challenge echoed back as plain text with 200.
        return PlainTextResponse(challenge or "")
    raise HTTPException(status_code=403, detail="Forbidden")

@router.post("/webhook")
async def receive_webhook(request: Request):
    import json
    from app.core.config import settings

    raw = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    try:
        payload = json.loads(raw) if raw else {}
    except Exception:
        return {"status": "success"}

    # --- Existing delivery/read status logging (behaviour unchanged) ---
    if "entry" in payload:
        mysql_db = MySQLSessionLocal()
        try:
            for entry in payload["entry"]:
                for change in entry.get("changes", []):
                    if "statuses" in change.get("value", {}):
                        for status in change["value"]["statuses"]:
                            msg_id = status["id"]
                            new_status = status["status"]
                            # Since HistoryLog doesn't have message_id, we just log a generic webhook status update.
                            # In a real system, you'd add message_id to HistoryLog to update specific entries.
                            log_entry = HistoryLog(
                                proposal_id=0, # Unknown from just webhook payload without message_id mapping
                                action_type='whatsapp_webhook_update',
                                old_value=msg_id,
                                new_value=new_status
                            )
                            mysql_db.add(log_entry)
            mysql_db.commit()
        except Exception as ex:
            print("Webhook DB Update Error:", ex)
        finally:
            mysql_db.close()

    # --- Inbound sales automation (additive; guarded, isolated, never breaks the above) ---
    if settings.WA_AUTOMATION_ENABLED:
        try:
            from app.whatsapp_automation.factory import (
                verify_meta_signature, process_inbound_payload,
            )
            # Enforce Meta signature only for the new automation path, and only when a secret is configured.
            sig_ok = True
            if settings.META_APP_SECRET:
                sig_ok = verify_meta_signature(settings.META_APP_SECRET, raw, signature)
            if sig_ok:
                from starlette.concurrency import run_in_threadpool
                await run_in_threadpool(process_inbound_payload, payload)
            else:
                print("WhatsApp webhook signature invalid; skipping automation")
        except Exception as ex:
            print("WhatsApp automation error:", ex)

    return {"status": "success"}
