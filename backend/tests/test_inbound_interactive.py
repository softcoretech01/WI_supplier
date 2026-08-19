from app.whatsapp_automation.inbound import parse_webhook, InboundMessage
from app.whatsapp_automation import interactive as I
from app.whatsapp_automation.categorization import (
    MNameCategorizer, MappingCategorizer, default_categorizer,
)
from app.whatsapp_automation.factory import verify_meta_signature
import hmac, hashlib, json


# ------------------------------------------------------------------ webhook parsing
def _wrap(msg, contacts=None):
    value = {"messages": [msg]}
    if contacts:
        value["contacts"] = contacts
    return {"entry": [{"changes": [{"value": value}]}]}


def test_parse_text_message():
    payload = _wrap({"from": "919843315849", "id": "wamid.1", "type": "text",
                     "text": {"body": "Hi"}},
                    contacts=[{"profile": {"name": "Ravi"}}])
    msgs = parse_webhook(payload)
    assert len(msgs) == 1
    m = msgs[0]
    assert m.kind == "text" and m.text == "Hi" and m.wa_number == "919843315849"
    assert m.display_name == "Ravi" and m.wa_message_id == "wamid.1"


def test_parse_interactive_list_reply():
    payload = _wrap({"from": "91984", "id": "wamid.2", "type": "interactive",
                     "interactive": {"type": "list_reply",
                                     "list_reply": {"id": "offer::101", "title": "CAT 320"}}})
    m = parse_webhook(payload)[0]
    assert m.kind == "interactive" and m.selection_id == "offer::101"
    assert m.selection_title == "CAT 320"


def test_parse_interactive_button_reply():
    payload = _wrap({"from": "91984", "id": "wamid.3", "type": "interactive",
                     "interactive": {"type": "button_reply",
                                     "button_reply": {"id": "contact_sales", "title": "Contact Sales"}}})
    m = parse_webhook(payload)[0]
    assert m.selection_id == "contact_sales"


def test_parse_status_only_payload_returns_empty():
    payload = {"entry": [{"changes": [{"value": {"statuses": [{"id": "x", "status": "read"}]}}]}]}
    assert parse_webhook(payload) == []


def test_parse_malformed_never_raises():
    assert parse_webhook({}) == []
    assert parse_webhook({"entry": None}) == []
    assert parse_webhook("garbage") == []


# ------------------------------------------------------------------ interactive builders
def test_buttons_limit_and_clip():
    payload = I.buttons("hello", [("a", "A very very very long button title over twenty"),
                                  ("b", "B"), ("c", "C"), ("d", "D")])
    assert payload["type"] == "button"
    assert len(payload["action"]["buttons"]) == 3           # max 3
    assert len(payload["action"]["buttons"][0]["reply"]["title"]) <= 20


def test_list_builder_ids_and_rowcap():
    rows = [{"id": f"offer::{i}", "title": f"Offer {i}"} for i in range(15)]
    payload = I.single_section_list("pick", "View", rows)
    assert payload["type"] == "list"
    assert len(payload["action"]["sections"][0]["rows"]) == 10   # max 10


def test_category_and_offer_rows_and_parsers():
    cats = [{"category": "Sulzer Rapier", "count": 3}]
    rows = I.category_rows(cats)
    assert rows[0]["id"] == "cat::Sulzer Rapier"
    assert I.parse_category_id(rows[0]["id"]) == "Sulzer Rapier"

    offers = [{"erp_proposal_id": 101, "model": "Dobby", "rate": 4500000}]
    orows = I.offer_rows(offers)
    assert orows[0]["id"] == "offer::101"
    assert I.parse_offer_id(orows[0]["id"]) == 101
    assert I.parse_offer_id("cat::x") is None


# ------------------------------------------------------------------ categorization (configurable)
def test_mname_categorizer_group():
    cands = [{"machine_type": "Sulzer Rapier"}, {"machine_type": "Sulzer Rapier"},
             {"machine_type": "Picanol"}]
    groups = MNameCategorizer().group(cands)
    assert groups[0] == {"category": "Sulzer Rapier", "count": 2}


def test_mapping_categorizer_is_swappable():
    cands = [{"model": "Dobby"}, {"model": "dobby"}, {"model": "Jacquard"}]
    cat = MappingCategorizer(source_key="model", mapping={"dobby": "Dobby Looms"})
    groups = cat.group(cands)
    assert {"category": "Dobby Looms", "count": 2} in groups
    assert cat.category_of({"model": "Jacquard"}) == "Jacquard"   # unmapped falls through


def test_default_categorizer_is_mname():
    assert default_categorizer.category_of({"machine_type": "Somet"}) == "Somet"


# ------------------------------------------------------------------ signature (Phase 17)
def test_verify_meta_signature():
    secret, body = "s3cr3t", json.dumps({"a": 1}).encode()
    good = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_meta_signature(secret, body, good) is True
    assert verify_meta_signature(secret, body, "sha256=deadbeef") is False
    assert verify_meta_signature(secret, body, None) is False
    assert verify_meta_signature("", body, good) is False
