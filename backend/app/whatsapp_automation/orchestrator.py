"""
Phase 2/4/7/8/10/11/12/14 — Conversation orchestrator.

Ties the state machine, questionnaire engine, requirement extraction, matching
engine, ERP data provider and WhatsApp sender together, persisting all state in
the application DB (never the ERP). Depends only on the `ports` Protocols, so it
is fully unit-testable with injected fakes (Phase 13).

The orchestrator is transport-agnostic: it consumes a normalised `InboundMessage`
(produced by `inbound.parse_webhook`) and calls the injected `WhatsAppSender`.
"""
from __future__ import annotations
from datetime import datetime, date
from decimal import Decimal
import json
import logging

from .states import ConversationState as CS, transition, InvalidTransition, is_terminal
from .questionnaire import QuestionnaireEngine
from .requirements import (
    normalize_phone, extract_requirements, requirement_summary, to_json as req_to_json,
)
from .matching import match_machines
from . import interactive as I
from .inbound import InboundMessage
from .categorization import Categorizer, default_categorizer
from .ports import WhatsAppSender, ErpDataProvider, SalesNotifier

logger = logging.getLogger(__name__)

INTEREST_STEP = "__interest__"
CONFIRM_STEP = "__confirm__"
_HUMAN_KEYWORDS = ("human", "agent", "representative", "talk to", "call me",
                   "customer care", "customer service", "speak to")


class OrchestratorConfig:
    def __init__(self, *, company_name="our company", lookback_days=90,
                 default_country_code="91", max_offers=10, max_categories=10,
                 max_retries=3, today: date | None = None):
        self.company_name = company_name
        self.lookback_days = lookback_days
        self.default_country_code = default_country_code
        self.max_offers = max_offers
        self.max_categories = max_categories
        self.max_retries = max_retries
        self.today = today  # injectable for deterministic tests


class ConversationOrchestrator:
    def __init__(self, session, sender: WhatsAppSender, erp: ErpDataProvider,
                 notifier: SalesNotifier, questions: list[dict],
                 config: OrchestratorConfig, categorizer: Categorizer | None = None):
        self.session = session
        self.sender = sender
        self.erp = erp
        self.notifier = notifier
        self.engine = QuestionnaireEngine(questions)
        self.cfg = config
        self.categorizer = categorizer or default_categorizer

    # models imported lazily so this module has no import-time DB dependency
    @property
    def _M(self):
        import app.models.wa_automation as m
        return m

    # ---------------------------------------------------------------- entrypoint
    def handle_inbound(self, msg: InboundMessage) -> "object":
        """Process one inbound message. Returns the conversation. Never raises for
        business/logic errors — everything is caught and left in a recoverable state."""
        phone = normalize_phone(msg.wa_number, self.cfg.default_country_code)
        conv = self._get_or_create(phone, msg.display_name)
        self._log_message(conv, "in", msg.msg_type, msg.payload_text,
                          wa_message_id=msg.wa_message_id)
        conv.last_inbound_at = datetime.utcnow()

        # Already handed to a human → just record + bump unread, no automation (Phase 14).
        if conv.is_human_handover:
            conv.unread_count = (conv.unread_count or 0) + 1
            self.session.commit()
            return conv

        try:
            if self._wants_human(msg):
                self._handover(conv, "customer requested a human")
            else:
                self._dispatch(conv, msg)
        except Exception as exc:  # Phase 11/20 — never leave a stuck, unrecoverable state
            logger.exception("Orchestrator error for %s: %s", phone, exc)
            self._safe_recover(conv, exc)
        self.session.commit()
        return conv

    # ---------------------------------------------------------------- dispatch
    def _dispatch(self, conv, msg: InboundMessage):
        state = CS(conv.state)
        if state in (CS.NEW, CS.WELCOME_SENT):
            self._start_flow(conv)
        elif state in (CS.COMPLETED, CS.NOT_INTERESTED):
            self._restart(conv)                      # new enquiry from a finished chat
        elif state == CS.SALES_FOLLOWUP:
            self._handover(conv, "customer replied after sales handoff")
        elif state == CS.WAITING_FOR_ANSWER:
            self._handle_answer(conv, msg)
        elif state == CS.WAITING_FOR_CONFIRMATION:
            self._handle_confirmation(conv, msg)
        elif state == CS.WAITING_FOR_CATEGORY:
            self._handle_category(conv, msg)
        elif state == CS.WAITING_FOR_OFFER_SELECTION:
            if conv.current_question_key == INTEREST_STEP:
                self._handle_interest(conv, msg)
            else:
                self._handle_offer_selection(conv, msg)
        else:
            # transient states (QUESTIONING/MATCHING/…) should not receive input;
            # nudge the customer back to the current question if possible.
            self._reask_or_handover(conv, "unexpected message")

    # ---------------------------------------------------------------- flow steps
    def _start_flow(self, conv):
        # Reachable from NEW (first contact) or WELCOME_SENT (a retry after the
        # welcome/first-question send previously failed). Only transition when
        # actually leaving NEW — re-entering at WELCOME_SENT must not self-loop.
        if CS(conv.state) == CS.NEW:
            self._advance(conv, CS.WELCOME_SENT)
        self._send_text(conv,
            f"Welcome to {self.cfg.company_name}! I can help you find the right machine. "
            "I'll ask a few quick questions.")
        first = self.engine.first_question()
        if not first:
            self._to_sales(conv, "no questionnaire configured")
            return
        self._ask_question(conv, first)

    def _restart(self, conv):
        self._reset_conversation(conv)
        self._start_flow(conv)

    def _ask_question(self, conv, q: dict):
        # advance …→QUESTIONING→WAITING_FOR_ANSWER
        if CS(conv.state) != CS.QUESTIONING:
            self._advance(conv, CS.QUESTIONING)
        idx = [x["key"] for x in self.engine.ordered()].index(q["key"]) + 1
        conv.current_question_key = q["key"]
        conv.retry_count = 0
        conv.pending_options = None       # questionnaire replies resolve via qopt:: ids, not pending
        body = f"Question {idx}: {q['text']}"
        options = q.get("options") or []
        if options:
            # Tappable buttons/list; a typed reply is still accepted (see _handle_answer).
            self._send_interactive(conv, I.question_option_message(body, options))
        else:
            self._send_text(conv, body)
        self._advance(conv, CS.WAITING_FOR_ANSWER)

    def _handle_answer(self, conv, msg: InboundMessage):
        q = self.engine.get(conv.current_question_key)
        if not q:
            self._reask_or_handover(conv, "lost current question")
            return
        # A tapped option arrives as an interactive reply whose id embeds the value;
        # a typed reply is taken verbatim. (No numeric-index fallback here — a typed
        # number must be read as a literal answer, e.g. width/quantity.)
        raw = msg.payload_text
        if msg.selection_id:
            value = I.parse_qopt_value(msg.selection_id)
            if value is not None:
                raw = value
        result = self.engine.validate(q, raw)
        if not result.ok:
            if self._bump_retry(conv):
                return
            self._send_text(conv, f"{result.error}\n\nQuestion: {q['text']}")
            return
        self._store_answer(conv, q["key"], msg.payload_text, result.normalized)
        conv.retry_count = 0
        nxt = self.engine.next_question(q["key"])
        if nxt:
            self._ask_question(conv, nxt)
        else:
            self._finish_questionnaire(conv)

    def _finish_questionnaire(self, conv):
        """All questions answered → extract + persist the requirement and ask the
        customer to confirm (Yes → search, No → restart)."""
        self._advance(conv, CS.QUESTIONNAIRE_COMPLETED)
        answers = self._collect_answers(conv)
        req = extract_requirements(answers)
        self._save_requirement(conv, req)
        self._advance(conv, CS.WAITING_FOR_CONFIRMATION)
        conv.current_question_key = CONFIRM_STEP
        conv.retry_count = 0
        conv.pending_options = None
        self._send_interactive(conv, I.confirm_buttons(self._confirm_summary(req)))

    def _handle_confirmation(self, conv, msg: InboundMessage):
        sel = (msg.selection_id or msg.payload_text or "").strip().lower()
        if sel in (I.BTN_CONFIRM_YES, "yes", "y", "1", "search", "yes, search"):
            conv.retry_count = 0
            self._run_matching(conv)
        elif sel in (I.BTN_CONFIRM_NO, "no", "n", "2", "restart", "no, restart"):
            conv.retry_count = 0
            self._restart_questionnaire(conv)
        else:
            if self._bump_retry(conv):
                return
            self._send_interactive(conv, I.confirm_buttons(
                "Please tap 'Yes, search' to continue or 'No, restart' to start over."))

    def _restart_questionnaire(self, conv):
        """Customer answered No — clear captured details and re-ask from question 1."""
        M = self._M
        self.session.query(M.WAAnswer).filter(M.WAAnswer.conversation_id == conv.id).delete()
        self.session.query(M.WARequirement).filter(M.WARequirement.conversation_id == conv.id).delete()
        conv.current_question_key = None
        conv.retry_count = 0
        conv.pending_options = None
        self._advance(conv, CS.QUESTIONING)     # WAITING_FOR_CONFIRMATION → QUESTIONING
        self._send_text(conv, "No problem — let's start over.")
        first = self.engine.first_question()
        if not first:
            self._to_sales(conv, "no questionnaire configured")
            return
        self._ask_question(conv, first)

    def _run_matching(self, conv):
        """Customer confirmed — match the persisted requirement and send categories."""
        self._advance(conv, CS.MATCHING)
        req = self._load_requirement(conv)

        # Recency-bounded so every category shown has offers behind it (no dead-ends).
        candidates = self.erp.load_candidates(req, self.cfg.lookback_days, self.cfg.today)
        matched = match_machines(req, candidates)
        if not matched:
            self._to_sales(conv, "no recent matching machines found")
            return
        categories = self.categorizer.group(matched)[: self.cfg.max_categories]
        conv.current_question_key = None
        self._advance(conv, CS.CATEGORIES_SENT)
        rows = I.category_rows(categories)
        self._set_pending(conv, rows)
        self._send_interactive(conv, I.single_section_list(
            "Based on your requirements, here are the available machine categories. "
            "Please select one:", "Select Category", rows, "Categories"))
        self._advance(conv, CS.WAITING_FOR_CATEGORY)
        conv.retry_count = 0

    def _handle_category(self, conv, msg: InboundMessage):
        sel = self._resolve_selection(conv, msg)
        category = I.parse_category_id(sel) if sel else None
        if not category:
            if self._bump_retry(conv):
                return
            self._send_text(conv, "Please select a category from the list.")
            return
        conv.selected_category = category
        conv.retry_count = 0
        req = self._load_requirement(conv)
        offers = self.erp.load_offers_for_category(
            category, req, self.cfg.lookback_days, self.cfg.today)
        if not offers:
            self._to_sales(conv, f"no recent offers in category '{category}'")
            return
        offers = offers[: self.cfg.max_offers]
        self._advance(conv, CS.OFFERS_FOUND)
        self._advance(conv, CS.OFFERS_SENT)
        rows = I.offer_rows(offers)
        self._set_pending(conv, rows)
        self._send_interactive(conv, I.single_section_list(
            f"Here are recent offers in '{category}' (last {self.cfg.lookback_days} days). "
            "Select one to receive the full proposal:", "View Offers", rows, "Offers"))
        conv.current_question_key = None
        self._advance(conv, CS.WAITING_FOR_OFFER_SELECTION)
        conv.retry_count = 0

    def _handle_offer_selection(self, conv, msg: InboundMessage):
        sel = self._resolve_selection(conv, msg)
        pid = I.parse_offer_id(sel) if sel else None
        if not pid:
            if self._bump_retry(conv):
                return
            self._send_text(conv, "Please select an offer from the list.")
            return
        proposal = self.erp.get_proposal(pid)
        if proposal is None:
            self._send_text(conv, "Sorry, that offer is no longer available.")
            if self._bump_retry(conv):
                return
            return
        conv.selected_erp_proposal_id = pid
        conv.retry_count = 0
        self._send_document(conv, pid, proposal,
                            caption=f"Proposal #{pid} — {self.cfg.company_name}")
        conv.current_question_key = INTEREST_STEP
        self._send_interactive(conv, I.interest_buttons(
            "Would you like our sales team to contact you about this offer?"))

    def _handle_interest(self, conv, msg: InboundMessage):
        sel = (msg.selection_id or msg.payload_text or "").strip().lower()
        if sel in (I.BTN_CONTACT_SALES, "contact sales", "yes", "1"):
            self._advance(conv, CS.INTERESTED)
            lead = self._create_or_update_lead(conv, status="INTERESTED")
            self._notify_lead_safe(lead)
            self._advance(conv, CS.SALES_FOLLOWUP)
            conv.lead_status = "INTERESTED"
            conv.is_human_handover = True
            conv.current_question_key = None
            self._send_text(conv, "Great! Our sales team will contact you shortly. Thank you!")
        elif sel in (I.BTN_NOT_INTERESTED, "not interested", "no", "3"):
            self._advance(conv, CS.NOT_INTERESTED)
            conv.lead_status = "NOT_INTERESTED"
            conv.current_question_key = None
            self._send_text(conv, "No problem. Thank you for your time — message us anytime!")
        elif sel in (I.BTN_VIEW_DETAILS, "view details", "details", "2"):
            pid = conv.selected_erp_proposal_id
            proposal = self.erp.get_proposal(pid) if pid else None
            if proposal is not None:
                self._send_document(conv, pid, proposal,
                                    caption=f"Proposal #{pid} — {self.cfg.company_name}")
            self._send_interactive(conv, I.interest_buttons(
                "Would you like our sales team to contact you?"))
        else:
            if self._bump_retry(conv):
                return
            self._send_interactive(conv, I.interest_buttons("Please choose an option:"))

    # ---------------------------------------------------------------- escalation
    def _to_sales(self, conv, reason: str):
        """No automated match/offers → hand to sales as a lead (Phase 12)."""
        self._advance(conv, CS.SALES_FOLLOWUP)
        conv.is_human_handover = True
        conv.lead_status = "NEEDS_SALES"
        lead = self._create_or_update_lead(conv, status="NEEDS_SALES", note=reason)
        self._notify_lead_safe(lead)
        self._send_text(conv,
            "Thank you! Our sales team will review your requirement and get back to you shortly.")

    def _handover(self, conv, reason: str):
        """Human takeover (Phase 14). Reachable from any non-terminal state."""
        if is_terminal(CS(conv.state)):
            return
        try:
            self._advance(conv, CS.HUMAN_HANDOVER)
        except InvalidTransition:
            conv.state = CS.HUMAN_HANDOVER.value
        conv.is_human_handover = True
        try:
            self.notifier.notify_handover(conv.id, conv.wa_number, reason)
        except Exception:
            logger.exception("notify_handover failed")
        self._send_text_safe(conv,
            "Thanks for reaching out — connecting you with our team. Someone will reply shortly.")

    def _reask_or_handover(self, conv, reason: str):
        q = self.engine.get(conv.current_question_key) if conv.current_question_key else None
        if q and not self._bump_retry(conv):
            self._send_text(conv, f"Sorry, I didn't get that.\n\nQuestion: {q['text']}")
        elif not q:
            self._handover(conv, reason)

    def _bump_retry(self, conv) -> bool:
        """Increment retry; escalate to human if the cap is reached. Returns True if handed over."""
        conv.retry_count = (conv.retry_count or 0) + 1
        if conv.retry_count >= self.cfg.max_retries:
            self._handover(conv, "repeated unrecognised replies")
            return True
        return False

    def _safe_recover(self, conv, exc: Exception):
        self._log_message(conv, "out", "system", f"[error] {exc}", status="FAILED",
                          error=str(exc))
        self._send_text_safe(conv,
            "Sorry, something went wrong on our side. Please try again in a moment.")
        # keep the current state so the customer can retry; commit happens in caller

    # ---------------------------------------------------------------- persistence
    def _get_or_create(self, phone: str, name: str | None):
        M = self._M
        conv = (self.session.query(M.WAConversation)
                .filter(M.WAConversation.wa_number == phone)
                .order_by(M.WAConversation.id.desc()).first())
        if conv is None:
            conv = M.WAConversation(wa_number=phone, display_name=name, state=CS.NEW.value)
            # Phase 5 — identify existing ERP buyer (never create one)
            try:
                match = self.erp.find_buyer_by_phone(phone)
                if match:
                    conv.erp_buyer_id = match.get("erp_buyer_id")
                    conv.display_name = conv.display_name or match.get("name")
            except Exception:
                logger.exception("find_buyer_by_phone failed for %s", phone)
            self.session.add(conv)
            self.session.commit()
        elif name and not conv.display_name:
            conv.display_name = name
        return conv

    def _reset_conversation(self, conv):
        M = self._M
        self.session.query(M.WAAnswer).filter(M.WAAnswer.conversation_id == conv.id).delete()
        self.session.query(M.WARequirement).filter(M.WARequirement.conversation_id == conv.id).delete()
        conv.state = CS.NEW.value
        conv.current_question_key = None
        conv.pending_options = None
        conv.retry_count = 0
        conv.selected_category = None
        conv.selected_erp_proposal_id = None
        conv.lead_status = None
        self.session.commit()

    def _store_answer(self, conv, key: str, raw: str, normalized: str | None):
        M = self._M
        self.session.query(M.WAAnswer).filter(
            M.WAAnswer.conversation_id == conv.id, M.WAAnswer.question_key == key).delete()
        self.session.add(M.WAAnswer(conversation_id=conv.id, question_key=key,
                                    raw_value=raw, normalized_value=normalized))
        self.session.flush()

    def _collect_answers(self, conv) -> dict:
        M = self._M
        rows = self.session.query(M.WAAnswer).filter(M.WAAnswer.conversation_id == conv.id).all()
        out = {}
        for r in rows:
            out[r.question_key] = r.normalized_value if r.normalized_value not in (None, "") else r.raw_value
        return out

    def _save_requirement(self, conv, req: dict):
        M = self._M
        existing = (self.session.query(M.WARequirement)
                    .filter(M.WARequirement.conversation_id == conv.id).first())
        fields = dict(
            machine_type=req.get("machine_type"), model=req.get("model"),
            width=req.get("width"), year_from=req.get("year_from"), year_to=req.get("year_to"),
            colours=req.get("colours"), quantity=req.get("quantity"),
            budget_min=_dec(req.get("budget_min")), budget_max=_dec(req.get("budget_max")),
            currency=req.get("currency"), location_text=req.get("location_text"),
            raw_json=req_to_json(req),
        )
        if existing:
            for k, v in fields.items():
                setattr(existing, k, v)
        else:
            self.session.add(M.WARequirement(conversation_id=conv.id, **fields))
        self.session.flush()

    def _load_requirement(self, conv) -> dict:
        M = self._M
        r = (self.session.query(M.WARequirement)
             .filter(M.WARequirement.conversation_id == conv.id).first())
        if not r:
            return {}
        return {
            "machine_type": r.machine_type, "model": r.model, "width": r.width,
            "year_from": r.year_from, "year_to": r.year_to, "colours": r.colours,
            "quantity": r.quantity,
            "budget_min": float(r.budget_min) if r.budget_min is not None else None,
            "budget_max": float(r.budget_max) if r.budget_max is not None else None,
            "currency": r.currency, "location_text": r.location_text,
        }

    def _confirm_summary(self, req: dict) -> str:
        """Customer-facing recap shown with the Yes/No confirmation buttons."""
        lines = ["Please confirm your requirement:"]

        def add(label, value, suffix=""):
            if value not in (None, "", 0):
                lines.append(f"• {label}: {value}{suffix}")

        add("Machine", req.get("machine_type"))
        add("Model", req.get("model"))
        add("Width", req.get("width"), " cm")
        yf, yt = req.get("year_from"), req.get("year_to")
        if yf:
            add("Year", f"{yf}-{yt}" if yt and yt != yf else yf)
        add("Quantity", req.get("quantity"))
        bmax = req.get("budget_max")
        if bmax:
            add("Budget", f"{bmax:,.0f}")
        add("Location", req.get("location_text"))
        lines.append("")
        lines.append("Shall I search with these details?")
        return "\n".join(lines)

    def _create_or_update_lead(self, conv, status: str, note: str | None = None) -> dict:
        M = self._M
        lead = (self.session.query(M.WALead)
                .filter(M.WALead.conversation_id == conv.id).first())
        summary = requirement_summary(self._load_requirement(conv))
        if lead is None:
            lead = M.WALead(conversation_id=conv.id, wa_number=conv.wa_number,
                            erp_buyer_id=conv.erp_buyer_id)
            self.session.add(lead)
        lead.status = status
        lead.requirement_summary = summary
        lead.selected_category = conv.selected_category
        lead.selected_erp_proposal_id = conv.selected_erp_proposal_id
        if note:
            lead.notes = note
        self.session.flush()
        return {
            "lead_id": lead.id, "conversation_id": conv.id, "wa_number": conv.wa_number,
            "erp_buyer_id": conv.erp_buyer_id, "status": status,
            "requirement_summary": summary, "selected_category": conv.selected_category,
            "selected_erp_proposal_id": conv.selected_erp_proposal_id,
        }

    def _notify_lead_safe(self, lead: dict):
        try:
            self.notifier.notify_lead(lead)
        except Exception:
            logger.exception("notify_lead failed for lead %s", lead.get("lead_id"))

    # ---------------------------------------------------------------- messaging
    def _log_message(self, conv, direction, msg_type, content,
                     wa_message_id=None, media_id=None, erp_proposal_id=None,
                     status=None, error=None):
        M = self._M
        self.session.add(M.WAMessage(
            conversation_id=conv.id, wa_message_id=wa_message_id, wa_number=conv.wa_number,
            direction=direction, msg_type=msg_type, content=content, media_id=media_id,
            erp_proposal_id=erp_proposal_id, status=status, error=error))
        self.session.flush()

    def _send_text(self, conv, body: str):
        mid = self._with_retry(lambda: self.sender.send_text(conv.wa_number, body))
        conv.last_outbound_at = datetime.utcnow()
        self._log_message(conv, "out", "text", body, wa_message_id=mid, status="SENT")

    def _send_text_safe(self, conv, body: str):
        try:
            self._send_text(conv, body)
        except Exception:
            logger.exception("send_text (best-effort) failed")

    def _send_interactive(self, conv, interactive: dict):
        mid = self._with_retry(lambda: self.sender.send_interactive(conv.wa_number, interactive))
        conv.last_outbound_at = datetime.utcnow()
        self._log_message(conv, "out", "interactive",
                          json.dumps(interactive, ensure_ascii=False),
                          wa_message_id=mid, status="SENT")

    def _send_document(self, conv, pid: int, proposal_obj, caption: str):
        mid = self._with_retry(lambda: self.sender.send_document_proposal(
            conv.wa_number, caption, pid, proposal_obj))
        conv.last_outbound_at = datetime.utcnow()
        self._log_message(conv, "out", "document", caption, wa_message_id=mid,
                          erp_proposal_id=pid, status="SENT")

    def _with_retry(self, fn, attempts: int = 2):
        """Retry a sender call once on failure (Phase 11). Raises after final attempt."""
        last = None
        for i in range(attempts):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001
                last = exc
                logger.warning("WhatsApp send attempt %d/%d failed: %s", i + 1, attempts, exc)
        raise last

    # ---------------------------------------------------------------- helpers
    def _advance(self, conv, target: CS):
        conv.state = transition(CS(conv.state), target).value

    def _set_pending(self, conv, rows: list[dict]):
        conv.pending_options = json.dumps(
            [{"id": r["id"], "label": r.get("title", "")} for r in rows], ensure_ascii=False)

    def _get_pending(self, conv) -> list[dict]:
        if not conv.pending_options:
            return []
        try:
            return json.loads(conv.pending_options)
        except (ValueError, TypeError):
            return []

    def _resolve_selection(self, conv, msg: InboundMessage) -> str | None:
        """Return the canonical option id from an interactive reply, a 1-based
        number, or a label match against the pending options."""
        if msg.selection_id:
            return msg.selection_id
        text = (msg.payload_text or "").strip()
        pending = self._get_pending(conv)
        if not text or not pending:
            return None
        if text.isdigit():
            idx = int(text)
            if 1 <= idx <= len(pending):
                return pending[idx - 1]["id"]
            return None
        low = text.lower()
        for opt in pending:
            if low == str(opt.get("label", "")).lower():
                return opt["id"]
        return None

    def _wants_human(self, msg: InboundMessage) -> bool:
        if msg.kind != "text":
            return False
        low = (msg.text or "").lower()
        return any(k in low for k in _HUMAN_KEYWORDS)


def _dec(value):
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except Exception:  # pragma: no cover - defensive
        return None
