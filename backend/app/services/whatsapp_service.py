import httpx
import os
import io
from app.core.config import settings
from app.services.pdf_service import PdfService
from app.db.mysql_database import MySQLSessionLocal
from app.models.history_log import HistoryLog

class WhatsAppService:
    def __init__(self):
        self.access_token = settings.WHATSAPP_ACCESS_TOKEN or os.getenv("WHATSAPP_ACCESS_TOKEN", "")
        self.phone_id = settings.WHATSAPP_PHONE_NUMBER_ID or os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        self.base_url = f"https://graph.facebook.com/v19.0/{self.phone_id}"

    async def upload_media(self, pdf_bytes: io.BytesIO) -> str:
        if not self.access_token or "mock" in self.access_token.lower():
            return "mock_media_id_12345"

        headers = {
            "Authorization": f"Bearer {self.access_token}"
        }
        files = {
            "file": ("proposal.pdf", pdf_bytes.getvalue(), "application/pdf")
        }
        data = {
            "messaging_product": "whatsapp"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{self.base_url}/media", headers=headers, data=data, files=files)
            if response.status_code != 200:
                print("Upload Media Error Response:", response.text)
            response.raise_for_status()
            return response.json().get("id")

    async def send_proposal(self, proposal_id: int, buyer_id: int, buyer_name: str, phone_number: str, caption: str, proposal_obj):
        pdf_bytes = PdfService.generate_proposal_pdf(proposal_obj)
        
        try:
            media_id = await self.upload_media(pdf_bytes)
            
            status = "Sent"
            if not self.access_token or "mock" in self.access_token.lower():
                message_id = f"wamid.{proposal_id}.{buyer_id}.mock"
                status = "Sent (Mock)"
            else:
                headers = {
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "messaging_product": "whatsapp",
                    "recipient_type": "individual",
                    "to": phone_number,
                    "type": "document",
                    "document": {
                        "id": media_id,
                        "caption": caption
                    }
                }
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(f"{self.base_url}/messages", headers=headers, json=payload)
                    response.raise_for_status()
                    result = response.json()
                    message_id = result.get("messages", [{}])[0].get("id", "unknown_id")
            
            # Log to MySQL
            mysql_db = MySQLSessionLocal()
            try:
                log_entry = HistoryLog(
                    proposal_id=proposal_id,
                    action_type='whatsapp_sent',
                    buyer_name=buyer_name,
                    new_value=status
                )
                mysql_db.add(log_entry)
                mysql_db.commit()
            except Exception as ex:
                print("MySQL Logging Error:", ex)
            finally:
                mysql_db.close()
                
            return {"message_id": message_id, "media_id": media_id, "status": status}
        except httpx.HTTPStatusError as e:
            error_details = "WhatsApp API Error"
            try:
                err_json = e.response.json()
                error_details = err_json.get("error", {}).get("message", e.response.text)
            except Exception:
                error_details = e.response.text
            print(f"WhatsApp API HTTP Status Error ({e.response.status_code}): {error_details}")
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail=f"WhatsApp API Error: {error_details}")
        except Exception as e:
            print(f"WhatsApp API Error: {e}")
            raise e
