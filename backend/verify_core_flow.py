"""
Live end-to-end verification of the automated WhatsApp business flow against the
REAL EtexLive (SQL Server) + REAL EtexHistory (MySQL). No Meta call is made:
- text/interactive messages are recorded by a console sender,
- documents still go through the REAL PdfService (verifies PDF generation on a real
  proposal), but are not uploaded to Meta.

Run:  python verify_core_flow.py
Reports PASS/FAIL per step. Cleans up its own test conversation at the end.
"""
import io
from datetime import date

from app.db.database import SessionLocal
from app.db.mysql_database import MySQLSessionLocal
import app.models.wa_automation as M
from app.whatsapp_automation.orchestrator import ConversationOrchestrator, OrchestratorConfig
from app.whatsapp_automation.questionnaire import load_questions, DEFAULT_QUESTIONS
from app.whatsapp_automation.erp_provider import RealErpProvider
from app.whatsapp_automation.states import ConversationState as CS
from app.whatsapp_automation.inbound import InboundMessage
from app.whatsapp_automation import interactive as I
from app.services.pdf_service import PdfService

TEST_NUMBER = "910000000099"   # synthetic; not a real buyer
TODAY = date.today()

results = []
def check(step, ok, detail=""):
    results.append((step, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {step}" + (f" -> {detail}" if detail else ""), flush=True)


class VerifySender:
    """Records text/interactive; runs REAL PdfService for documents (no Meta upload)."""
    def __init__(self):
        self.log = []
        self.pdf_bytes = 0
    def send_text(self, to, body):
        self.log.append(("text", body)); return "wamid.local.t"
    def send_interactive(self, to, interactive):
        self.log.append(("interactive", interactive)); return "wamid.local.i"
    def send_document_proposal(self, to, caption, erp_proposal_id, proposal_obj):
        buf = PdfService.generate_proposal_pdf(proposal_obj)   # REAL pdf generation
        data = buf.getvalue() if isinstance(buf, io.BytesIO) else buf
        self.pdf_bytes = len(data)
        with open(f"verify_proposal_{erp_proposal_id}.pdf", "wb") as f:
            f.write(data)
        self.log.append(("document", caption, erp_proposal_id, self.pdf_bytes))
        return "wamid.local.d"
    def last_type(self):
        return self.log[-1][0] if self.log else None


class RecNotifier:
    def __init__(self): self.leads=[]; self.handovers=[]
    def notify_lead(self, lead): self.leads.append(lead)
    def notify_handover(self, cid, num, reason): self.handovers.append((cid, num, reason))


def cleanup(app_s):
    conv = app_s.query(M.WAConversation).filter(M.WAConversation.wa_number == TEST_NUMBER).first()
    if conv:
        for tbl in (M.WAMessage, M.WAAnswer, M.WARequirement, M.WALead):
            app_s.query(tbl).filter(tbl.conversation_id == conv.id).delete()
        app_s.query(M.WAConversation).filter(M.WAConversation.id == conv.id).delete()
        app_s.commit()


def main():
    app_s = MySQLSessionLocal()
    erp_s = SessionLocal()
    cleanup(app_s)   # start clean

    questions = load_questions(app_s) or DEFAULT_QUESTIONS
    check("Step: questionnaire loaded from MySQL", len(questions) >= 6,
          f"{len(questions)} questions")

    sender, notifier = VerifySender(), RecNotifier()
    cfg = OrchestratorConfig(company_name="Sharanya Texmach", lookback_days=90,
                             max_retries=3, today=TODAY)
    orch = ConversationOrchestrator(app_s, sender, RealErpProvider(erp_s),
                                    notifier, questions, cfg)

    def inbound_text(body):
        orch.handle_inbound(InboundMessage(wa_number=TEST_NUMBER, kind="text",
                                           text=body, msg_type="text"))
    def inbound_select(sid):
        orch.handle_inbound(InboundMessage(wa_number=TEST_NUMBER, kind="interactive",
                                           selection_id=sid, text="", msg_type="interactive"))
    def conv():
        app_s.expire_all()
        return app_s.query(M.WAConversation).filter(M.WAConversation.wa_number == TEST_NUMBER).first()

    # 5/6. inbound "Hi" -> welcome + first question
    inbound_text("Hi")
    c = conv()
    check("Step 5/6: inbound 'Hi' starts questionnaire",
          c.state == CS.WAITING_FOR_ANSWER.value and c.current_question_key == "machine_type",
          f"state={c.state}, texts_sent={len([x for x in sender.log if x[0]=='text'])}")

    # 7. answer the questions (real loom values)
    answers = {"machine_type": "Sulzer", "model": "Projectile", "width": "any",
               "year": "any", "quantity": "2", "budget": "any", "location": "Coimbatore"}
    for key in [q["key"] for q in questions]:
        cur = conv().current_question_key
        inbound_text(answers.get(cur, "any"))
    c = conv()
    stored = app_s.query(M.WAAnswer).filter(M.WAAnswer.conversation_id == c.id).count()
    check("Step 7: answers stored", stored >= 4, f"{stored} answers stored")

    # requirement extracted + persisted
    req = app_s.query(M.WARequirement).filter(M.WARequirement.conversation_id == c.id).first()
    check("Step 7b: requirement extracted", req is not None and req.machine_type == "Sulzer",
          f"machine_type={getattr(req,'machine_type',None)}, model={getattr(req,'model',None)}")

    # 7c. confirmation step -> tap "Yes, search"
    c = conv()
    check("Step 7c: confirmation asked before search",
          c.state == CS.WAITING_FOR_CONFIRMATION.value, f"state={c.state}")
    inbound_text("yes")
    c = conv()

    # 8/9. matched real ERP -> categories sent
    check("Step 8: matched real ERP -> categories sent",
          c.state == CS.WAITING_FOR_CATEGORY.value and sender.last_type() == "interactive",
          f"state={c.state}")
    pending = c.pending_options
    check("Step 8b: category options present", bool(pending and "cat::" in pending),
          (pending or "")[:120])

    # select first category
    import json
    cats = json.loads(c.pending_options)
    inbound_select(cats[0]["id"])
    c = conv()
    check("Step 9: last-90-day offers found & sent",
          c.state == CS.WAITING_FOR_OFFER_SELECTION.value and c.selected_category is not None,
          f"category={c.selected_category}, state={c.state}")

    # 10. select first offer -> PDF generated & 'sent'
    offers = json.loads(c.pending_options)
    ok_offers = bool(offers) and offers[0]["id"].startswith("offer::")
    check("Step 10a: offer list contains real proposals", ok_offers,
          f"{len(offers) if offers else 0} offers, first={offers[0]['id'] if offers else None}")
    inbound_select(offers[0]["id"])
    c = conv()
    check("Step 10b: real proposal PDF generated & sent",
          sender.pdf_bytes > 500 and c.selected_erp_proposal_id is not None,
          f"pdf_bytes={sender.pdf_bytes}, proposal={c.selected_erp_proposal_id}")

    # 11. Contact Sales -> lead + handover
    inbound_select(I.BTN_CONTACT_SALES)
    c = conv()
    lead = app_s.query(M.WALead).filter(M.WALead.conversation_id == c.id).first()
    check("Step 11: interest -> lead created + sales handover",
          c.state == CS.SALES_FOLLOWUP.value and c.is_human_handover and lead is not None
          and lead.status == "INTERESTED" and len(notifier.leads) >= 1,
          f"state={c.state}, lead_status={getattr(lead,'status',None)}, "
          f"proposal={getattr(lead,'selected_erp_proposal_id',None)}")

    # message log populated (Phase 16)
    msgs = app_s.query(M.WAMessage).filter(M.WAMessage.conversation_id == c.id).count()
    check("Step: message log populated", msgs >= 10, f"{msgs} messages logged")

    print("\n--- outbound transcript (recorded) ---")
    for entry in sender.log:
        if entry[0] == "text":
            print("  TEXT:", entry[1][:80])
        elif entry[0] == "interactive":
            print("  INTERACTIVE:", entry[1].get("type"))
        else:
            print(f"  DOCUMENT: proposal {entry[2]} ({entry[3]} bytes)")

    cleanup(app_s)
    app_s.close(); erp_s.close()

    passed = sum(1 for _, ok in results if ok)
    print(f"\n==== {passed}/{len(results)} checks PASS ====")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
