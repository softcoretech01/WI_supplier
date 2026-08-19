import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.mysql_database import MySQLBase, get_mysql_db
import app.models.wa_automation as M
from app.whatsapp_automation import inbox_service as svc


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    MySQLBase.metadata.create_all(bind=engine)
    s = sessionmaker(bind=engine)()
    try:
        yield s
    finally:
        s.close()


def seed(session):
    conv = M.WAConversation(
        wa_number="919843315849", display_name="Kumar Textile", state="SALES_FOLLOWUP",
        lead_status="INTERESTED", is_human_handover=True, unread_count=2,
        selected_category="Sulzer Rapier", selected_erp_proposal_id=720649, erp_buyer_id=42)
    session.add(conv)
    session.commit()
    session.add_all([
        M.WAMessage(conversation_id=conv.id, wa_number=conv.wa_number, direction="in",
                    msg_type="text", content="Hi"),
        M.WAMessage(conversation_id=conv.id, wa_number=conv.wa_number, direction="out",
                    msg_type="text", content="Welcome", status="SENT"),
        M.WAMessage(conversation_id=conv.id, wa_number=conv.wa_number, direction="out",
                    msg_type="interactive", status="SENT",
                    content='{"type":"list","body":{"text":"Categories"},'
                            '"action":{"sections":[{"rows":[{"id":"cat::Sulzer Rapier",'
                            '"title":"Sulzer Rapier"}]}]}}'),
    ])
    session.add(M.WARequirement(conversation_id=conv.id, machine_type="Sulzer Rapier",
                                model="Dobby", quantity=12, budget_max=4500000,
                                location_text="Coimbatore"))
    session.add(M.WAAnswer(conversation_id=conv.id, question_key="machine_type",
                           normalized_value="Sulzer Rapier"))
    session.add(M.WALead(conversation_id=conv.id, wa_number=conv.wa_number, status="INTERESTED",
                         selected_erp_proposal_id=720649, requirement_summary="Sulzer Rapier, qty 12"))
    session.commit()
    return conv


# ---------------------------------------------------------------- service
def test_list_and_summary(session):
    seed(session)
    res = svc.list_conversations(session)
    assert res["total"] == 1
    item = res["items"][0]
    assert item["wa_number"] == "919843315849"
    assert item["lead_status"] == "INTERESTED"
    assert item["unread_count"] == 2
    assert item["last_message"]["direction"] == "out"


def test_search_and_filters(session):
    seed(session)
    assert svc.list_conversations(session, search="9843")["total"] == 1
    assert svc.list_conversations(session, search="Kumar")["total"] == 1
    assert svc.list_conversations(session, search="zzz")["total"] == 0
    assert svc.list_conversations(session, handover=True)["total"] == 1
    assert svc.list_conversations(session, handover=False)["total"] == 0
    assert svc.list_conversations(session, state="SALES_FOLLOWUP")["total"] == 1
    assert svc.list_conversations(session, state="NEW")["total"] == 0


def test_detail_includes_requirement_answers_lead(session):
    conv = seed(session)
    d = svc.get_conversation_detail(session, conv.id)
    assert d["requirement"]["machine_type"] == "Sulzer Rapier"
    assert d["requirement"]["budget_max"] == 4500000.0
    assert any(a["question_key"] == "machine_type" for a in d["answers"])
    assert d["lead"]["status"] == "INTERESTED"
    assert svc.get_conversation_detail(session, 99999) is None


def test_messages_summarize_interactive(session):
    conv = seed(session)
    msgs = svc.get_messages(session, conv.id)
    inter = [m for m in msgs if m["msg_type"] == "interactive"][0]
    assert "Sulzer Rapier" in inter["content"] and "list:" in inter["content"]


def test_mark_read_and_handover_and_assign(session):
    conv = seed(session)
    assert svc.mark_read(session, conv.id) is True
    assert svc.get_conversation_detail(session, conv.id)["unread_count"] == 0

    off = svc.set_handover(session, conv.id, on=False)
    assert off["is_human_handover"] is False
    on = svc.set_handover(session, conv.id, on=True, assignee="admin")
    assert on["is_human_handover"] is True and on["state"] == "HUMAN_HANDOVER"
    assert on["assigned_to"] == "admin"

    a = svc.assign(session, conv.id, "viewer")
    assert a["assigned_to"] == "viewer"


def test_record_outbound_reply(session):
    conv = seed(session)
    before = session.query(M.WAMessage).filter_by(conversation_id=conv.id).count()
    r = svc.record_outbound_reply(session, conv.id, "Hello from sales", wa_message_id="wamid.z")
    assert r["status"] == "SENT"
    after = session.query(M.WAMessage).filter_by(conversation_id=conv.id).count()
    assert after == before + 1
    assert svc.get_conversation_detail(session, conv.id)["is_human_handover"] is True


# ---------------------------------------------------------------- HTTP + JWT
def test_endpoints_require_jwt_and_work():
    # TestClient runs sync endpoints in a worker thread, so use a thread-shareable
    # SQLite connection (StaticPool + check_same_thread=False).
    from sqlalchemy.pool import StaticPool
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.security import create_access_token

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    MySQLBase.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    seed(Session())

    def _override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_mysql_db] = _override_db
    try:
        client = TestClient(app)
        # no token -> 401
        assert client.get("/api/wa/conversations").status_code == 401
        # valid token -> 200
        token = create_access_token("admin")
        h = {"Authorization": f"Bearer {token}"}
        r = client.get("/api/wa/conversations", headers=h)
        assert r.status_code == 200
        assert r.json()["data"]["total"] == 1
        # detail 404
        assert client.get("/api/wa/conversations/99999", headers=h).status_code == 404
    finally:
        app.dependency_overrides.pop(get_mysql_db, None)
