"""
Validates the app-data ORM models build and the questionnaire seed/load round-trips.
Uses SQLite in-memory (models use generic column types), so no MySQL is required.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.mysql_database import MySQLBase
import app.models.wa_automation as wa   # registers tables on MySQLBase.metadata
from app.whatsapp_automation.questionnaire import (
    seed_default_questions, load_questions, QuestionnaireEngine, DEFAULT_QUESTIONS,
)


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    MySQLBase.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    try:
        yield s
    finally:
        s.close()


def test_tables_created(session):
    names = set(MySQLBase.metadata.tables.keys())
    assert {
        "wa_conversations", "wa_messages", "wa_questions", "wa_question_options",
        "wa_answers", "wa_requirements", "wa_leads",
    } <= names


def test_seed_is_idempotent_and_loadable(session):
    n1 = seed_default_questions(session)
    assert n1 == len(DEFAULT_QUESTIONS)
    n2 = seed_default_questions(session)     # second run seeds nothing
    assert n2 == 0

    loaded = load_questions(session)
    assert [q["key"] for q in loaded] == [q["key"] for q in DEFAULT_QUESTIONS]

    # engine built from DB-loaded questions behaves like the in-memory one
    e = QuestionnaireEngine(loaded)
    assert e.first_question()["key"] == "machine_type"
    assert e.next_question("machine_type")["key"] == "model"


def test_conversation_and_message_roundtrip(session):
    conv = wa.WAConversation(wa_number="919843315849", state="NEW", display_name="Test")
    session.add(conv)
    session.commit()
    session.add(wa.WAMessage(conversation_id=conv.id, wa_number="919843315849",
                             direction="in", msg_type="text", content="Hi"))
    session.commit()
    assert len(conv.messages) == 1
    assert conv.messages[0].content == "Hi"


def test_answer_and_requirement_persist(session):
    conv = wa.WAConversation(wa_number="919843315849", state="QUESTIONING")
    session.add(conv)
    session.commit()
    session.add(wa.WAAnswer(conversation_id=conv.id, question_key="machine_type",
                            raw_value="Sulzer Rapier", normalized_value="Sulzer Rapier"))
    session.add(wa.WARequirement(conversation_id=conv.id, machine_type="Sulzer Rapier",
                                 model="Dobby", quantity=12, budget_max=4500000))
    session.commit()
    assert len(conv.answers) == 1
    req = session.query(wa.WARequirement).filter_by(conversation_id=conv.id).one()
    assert req.model == "Dobby" and req.quantity == 12
