"""
End-to-end orchestrator tests with injected fakes (no live Meta/ERP).
Application state uses SQLite in-memory (MySQLBase models build on SQLite).
"""
from datetime import date
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.mysql_database import MySQLBase
import app.models.wa_automation as M  # register tables
from app.whatsapp_automation.orchestrator import ConversationOrchestrator, OrchestratorConfig
from app.whatsapp_automation.questionnaire import DEFAULT_QUESTIONS
from app.whatsapp_automation.states import ConversationState as CS
from app.whatsapp_automation.inbound import InboundMessage
from app.whatsapp_automation import interactive as I

from tests._fakes import FakeSender, FakeErp, FakeNotifier, ExplodingSender

NUM = "919843315849"


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    MySQLBase.metadata.create_all(bind=engine)
    s = sessionmaker(bind=engine)()
    try:
        yield s
    finally:
        s.close()


def make_orch(session, sender=None, erp=None, notifier=None):
    cfg = OrchestratorConfig(company_name="Sharanya Texmach", lookback_days=90,
                             max_retries=3, today=date(2026, 8, 17))
    return ConversationOrchestrator(
        session=session, sender=sender or FakeSender(), erp=erp or FakeErp(),
        notifier=notifier or FakeNotifier(), questions=DEFAULT_QUESTIONS, config=cfg)


def text_msg(body, number=NUM):
    return InboundMessage(wa_number=number, kind="text", text=body, msg_type="text")


def interactive_msg(selection_id, title="", number=NUM):
    return InboundMessage(wa_number=number, kind="interactive", selection_id=selection_id,
                          selection_title=title, text=title, msg_type="interactive")


def conv_of(session, number=NUM):
    return (session.query(M.WAConversation)
            .filter(M.WAConversation.wa_number == number).first())


# --------------------------------------------------------------------------- happy path
def test_full_happy_path(session):
    sender, erp, notifier = FakeSender(), FakeErp(), FakeNotifier()
    orch = make_orch(session, sender, erp, notifier)

    # "Hi" -> welcome + first question
    orch.handle_inbound(text_msg("Hi"))
    conv = conv_of(session)
    assert conv.state == CS.WAITING_FOR_ANSWER.value
    assert conv.current_question_key == "machine_type"
    assert len(sender.by_type("text")) >= 1                 # welcome text
    assert sender.sent[-1][2]["type"] == "list"             # Q1 rendered as tappable list

    # answer all questions in order
    answers = {
        "machine_type": "Sulzer Rapier", "model": "Dobby", "width": "190",
        "year": "1988", "quantity": "12", "budget": "45 lakhs", "location": "Coimbatore",
    }
    for key in [q["key"] for q in DEFAULT_QUESTIONS]:
        assert conv_of(session).current_question_key == key
        orch.handle_inbound(text_msg(answers[key]))

    # last answer -> confirmation step (Yes/No buttons)
    conv = conv_of(session)
    assert conv.state == CS.WAITING_FOR_CONFIRMATION.value
    assert sender.sent[-1][0] == "interactive" and sender.sent[-1][2]["type"] == "button"
    orch.handle_inbound(interactive_msg(I.BTN_CONFIRM_YES, "Yes, search"))

    # confirmed -> matched -> categories sent -> waiting for category
    conv = conv_of(session)
    assert conv.state == CS.WAITING_FOR_CATEGORY.value
    last = sender.sent[-1]
    assert last[0] == "interactive" and last[2]["type"] == "list"

    # requirement persisted correctly
    req = session.query(M.WARequirement).filter_by(conversation_id=conv.id).one()
    assert req.machine_type == "Sulzer Rapier" and req.model == "Dobby"
    assert req.quantity == 12 and float(req.budget_max) == 4500000.0

    # select category by interactive id
    orch.handle_inbound(interactive_msg(f"{I.CATEGORY_ID_PREFIX}Sulzer Rapier"))
    conv = conv_of(session)
    assert conv.selected_category == "Sulzer Rapier"
    assert conv.state == CS.WAITING_FOR_OFFER_SELECTION.value
    assert sender.sent[-1][2]["type"] == "list"    # offers list

    # select an offer by numeric fallback ("1")
    orch.handle_inbound(text_msg("1"))
    conv = conv_of(session)
    assert conv.selected_erp_proposal_id == 101
    assert conv.current_question_key == "__interest__"
    assert sender.by_type("document")                # proposal PDF sent
    assert sender.sent[-1][2]["type"] == "button"    # interest buttons

    # choose "Contact Sales"
    orch.handle_inbound(interactive_msg(I.BTN_CONTACT_SALES, "Contact Sales"))
    conv = conv_of(session)
    assert conv.state == CS.SALES_FOLLOWUP.value
    assert conv.is_human_handover is True
    assert conv.lead_status == "INTERESTED"

    lead = session.query(M.WALead).filter_by(conversation_id=conv.id).one()
    assert lead.status == "INTERESTED" and lead.selected_erp_proposal_id == 101
    assert notifier.leads and notifier.leads[-1]["status"] == "INTERESTED"

    # inbound + outbound messages were logged
    assert session.query(M.WAMessage).filter_by(direction="in").count() >= 10
    assert session.query(M.WAMessage).filter_by(direction="out").count() >= 10


# --------------------------------------------------------------------------- not interested
def test_not_interested_path(session):
    orch = make_orch(session)
    _drive_to_offer_selection(orch, session)
    orch.handle_inbound(text_msg("1"))                       # pick an offer
    orch.handle_inbound(interactive_msg(I.BTN_NOT_INTERESTED, "Not Interested"))
    conv = conv_of(session)
    assert conv.state == CS.NOT_INTERESTED.value
    assert conv.lead_status == "NOT_INTERESTED"


# --------------------------------------------------------------------------- no matches
def test_no_matches_routes_to_sales(session):
    notifier = FakeNotifier()
    orch = make_orch(session, erp=FakeErp(candidates=[]), notifier=notifier)
    _answer_all(orch, session)
    conv = conv_of(session)
    assert conv.state == CS.SALES_FOLLOWUP.value
    assert conv.is_human_handover is True
    lead = session.query(M.WALead).filter_by(conversation_id=conv.id).one()
    assert lead.status == "NEEDS_SALES"
    assert notifier.leads and notifier.leads[-1]["status"] == "NEEDS_SALES"


def test_categories_built_from_recent_candidates(session):
    erp = FakeErp()
    orch = make_orch(session, erp=erp)   # lookback_days=90 in make_orch
    _answer_all(orch, session)
    cand_calls = [c for c in erp.calls if c[0] == "candidates"]
    assert cand_calls and cand_calls[-1][2] == 90   # recency window passed to loader


def test_category_with_no_offers_routes_to_sales(session):
    orch = make_orch(session, erp=FakeErp(offers=[]))
    _answer_all(orch, session)
    conv = conv_of(session)
    assert conv.state == CS.WAITING_FOR_CATEGORY.value
    orch.handle_inbound(interactive_msg(f"{I.CATEGORY_ID_PREFIX}Sulzer Rapier"))
    conv = conv_of(session)
    assert conv.state == CS.SALES_FOLLOWUP.value


# --------------------------------------------------------------------------- retries / handover
def test_invalid_answer_retries_then_handover(session):
    notifier = FakeNotifier()
    orch = make_orch(session, notifier=notifier)
    orch.handle_inbound(text_msg("Hi"))
    orch.handle_inbound(text_msg("Sulzer"))    # machine_type ok
    orch.handle_inbound(text_msg("Dobby"))     # model ok
    orch.handle_inbound(text_msg("any"))       # width (optional) skip
    orch.handle_inbound(text_msg("any"))       # year (optional) skip
    assert conv_of(session).current_question_key == "quantity"

    orch.handle_inbound(text_msg("abc"))       # invalid #1
    orch.handle_inbound(text_msg("xyz"))       # invalid #2
    assert conv_of(session).state == CS.WAITING_FOR_ANSWER.value
    orch.handle_inbound(text_msg("???"))       # invalid #3 -> handover
    conv = conv_of(session)
    assert conv.state == CS.HUMAN_HANDOVER.value
    assert conv.is_human_handover is True
    assert notifier.handovers


def test_human_keyword_triggers_handover(session):
    notifier = FakeNotifier()
    orch = make_orch(session, notifier=notifier)
    orch.handle_inbound(text_msg("I want to talk to a human"))
    conv = conv_of(session)
    assert conv.state == CS.HUMAN_HANDOVER.value
    assert notifier.handovers


def test_handover_suppresses_automation(session):
    orch = make_orch(session)
    orch.handle_inbound(text_msg("please connect me to an agent"))
    conv = conv_of(session)
    before = conv.state
    outbound_before = session.query(M.WAMessage).filter_by(direction="out").count()
    orch.handle_inbound(text_msg("hello again"))
    conv = conv_of(session)
    assert conv.state == before                       # no state change
    assert conv.unread_count >= 1                      # queued for human
    # no new automated outbound after handover
    assert session.query(M.WAMessage).filter_by(direction="out").count() == outbound_before


# --------------------------------------------------------------------------- existing-buyer identification
def test_existing_erp_buyer_is_linked_not_created(session):
    erp = FakeErp(buyer={"erp_buyer_id": 42, "name": "Kumar Textile"})
    orch = make_orch(session, erp=erp)
    orch.handle_inbound(text_msg("Hi"))
    conv = conv_of(session)
    assert conv.erp_buyer_id == 42
    assert ("buyer", NUM) in erp.calls


# --------------------------------------------------------------------------- error recovery
def test_send_failure_is_recoverable(session):
    orch = make_orch(session, sender=ExplodingSender())
    # should not raise; conversation should exist and be left recoverable
    orch.handle_inbound(text_msg("Hi"))
    conv = conv_of(session)
    assert conv is not None
    # a FAILED system message is logged
    assert session.query(M.WAMessage).filter_by(status="FAILED").count() >= 1


# --------------------------------------------------------------------------- tappable answers
def test_option_question_renders_interactive_and_accepts_tap(session):
    sender = FakeSender()
    orch = make_orch(session, sender=sender)
    orch.handle_inbound(text_msg("Hi"))
    c = conv_of(session)
    # Q1 (machine_type) has 8 options -> interactive list, and pending_options stays clear
    assert c.current_question_key == "machine_type"
    assert sender.sent[-1][0] == "interactive" and sender.sent[-1][2]["type"] == "list"
    assert c.pending_options is None

    # tap an option (interactive reply id embeds the value)
    orch.handle_inbound(interactive_msg("qopt::Sulzer", "Sulzer"))
    c = conv_of(session)
    ans = session.query(M.WAAnswer).filter_by(conversation_id=c.id,
                                              question_key="machine_type").first()
    assert ans is not None and ans.normalized_value == "Sulzer"
    assert c.current_question_key == "model"        # advanced to Q2


def test_typed_answer_still_accepted_for_option_question(session):
    sender = FakeSender()
    orch = make_orch(session, sender=sender)
    orch.handle_inbound(text_msg("Hi"))
    # type a brand that is NOT in the option list -> still accepted (TEXT)
    orch.handle_inbound(text_msg("Ruti"))
    c = conv_of(session)
    ans = session.query(M.WAAnswer).filter_by(conversation_id=c.id,
                                              question_key="machine_type").first()
    assert ans.normalized_value == "Ruti"
    assert c.current_question_key == "model"


def test_typed_number_not_confused_with_option_index(session):
    # width question has options ["190","210","220","340","Any"]; typing "2" must be a
    # literal number, not option #2.
    sender = FakeSender()
    orch = make_orch(session, sender=sender)
    orch.handle_inbound(text_msg("Hi"))
    orch.handle_inbound(text_msg("Sulzer"))       # machine_type
    orch.handle_inbound(text_msg("Dobby"))        # model
    assert conv_of(session).current_question_key == "width"
    orch.handle_inbound(text_msg("2"))            # width typed as literal 2
    c = conv_of(session)
    ans = session.query(M.WAAnswer).filter_by(conversation_id=c.id, question_key="width").first()
    assert ans.normalized_value == "2"            # not "210" (option index 2)


# --------------------------------------------------------------------------- confirmation step
def _answer_to_confirmation(orch, session):
    orch.handle_inbound(text_msg("Hi"))
    for key in [q["key"] for q in DEFAULT_QUESTIONS]:
        orch.handle_inbound(text_msg(ANSWERS[key]))


def test_confirmation_shown_after_questionnaire(session):
    sender = FakeSender()
    orch = make_orch(session, sender=sender)
    _answer_to_confirmation(orch, session)
    c = conv_of(session)
    assert c.state == CS.WAITING_FOR_CONFIRMATION.value
    assert sender.sent[-1][2]["type"] == "button"          # Yes/No buttons
    # requirement is persisted at this point (so the inbox can show it)
    assert session.query(M.WARequirement).filter_by(conversation_id=c.id).count() == 1


def test_confirmation_no_restarts_questionnaire(session):
    orch = make_orch(session)
    _answer_to_confirmation(orch, session)
    c = conv_of(session)
    assert session.query(M.WAAnswer).filter_by(conversation_id=c.id).count() == 7

    orch.handle_inbound(interactive_msg(I.BTN_CONFIRM_NO, "No, restart"))
    c = conv_of(session)
    assert c.state == CS.WAITING_FOR_ANSWER.value
    assert c.current_question_key == "machine_type"        # back to question 1
    # captured details cleared
    assert session.query(M.WAAnswer).filter_by(conversation_id=c.id).count() == 0
    assert session.query(M.WARequirement).filter_by(conversation_id=c.id).count() == 0


def test_confirmation_yes_typed_proceeds(session):
    orch = make_orch(session)
    _answer_to_confirmation(orch, session)
    orch.handle_inbound(text_msg("yes"))                   # typed, not tapped
    assert conv_of(session).state == CS.WAITING_FOR_CATEGORY.value


def test_confirmation_invalid_reask_then_handover(session):
    orch = make_orch(session)
    _answer_to_confirmation(orch, session)
    orch.handle_inbound(text_msg("maybe"))                 # invalid #1
    orch.handle_inbound(text_msg("dunno"))                 # invalid #2
    assert conv_of(session).state == CS.WAITING_FOR_CONFIRMATION.value
    orch.handle_inbound(text_msg("???"))                   # invalid #3 -> handover
    assert conv_of(session).state == CS.HUMAN_HANDOVER.value


# --------------------------------------------------------------------------- restart after failed welcome
def test_restart_from_welcome_sent_after_send_failure(session):
    # First "Hi" fails on the welcome send -> conversation stuck at WELCOME_SENT
    orch = make_orch(session, sender=ExplodingSender())
    orch.handle_inbound(text_msg("Hi"))
    assert conv_of(session).state == CS.WELCOME_SENT.value

    # Token/network restored: a new "Hi" must recover (no InvalidTransition) and ask Q1
    orch.sender = FakeSender()
    orch.handle_inbound(text_msg("Hi"))
    c = conv_of(session)
    assert c.state == CS.WAITING_FOR_ANSWER.value
    assert c.current_question_key == "machine_type"


# --------------------------------------------------------------------------- helpers
ANSWERS = {
    "machine_type": "Sulzer Rapier", "model": "Dobby", "width": "190",
    "year": "1988", "quantity": "12", "budget": "45 lakhs", "location": "Coimbatore",
}


def _answer_all(orch, session, confirm=True):
    orch.handle_inbound(text_msg("Hi"))
    for key in [q["key"] for q in DEFAULT_QUESTIONS]:
        orch.handle_inbound(text_msg(ANSWERS[key]))
    if confirm:  # tap "Yes, search" at the confirmation step
        orch.handle_inbound(interactive_msg(I.BTN_CONFIRM_YES, "Yes, search"))


def _drive_to_offer_selection(orch, session):
    _answer_all(orch, session)
    orch.handle_inbound(interactive_msg(f"{I.CATEGORY_ID_PREFIX}Sulzer Rapier"))
