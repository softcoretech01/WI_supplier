from app.whatsapp_automation.questionnaire import (
    QuestionnaireEngine, QuestionType, DEFAULT_QUESTIONS,
)


def engine():
    return QuestionnaireEngine(DEFAULT_QUESTIONS)


def test_ordering_and_navigation():
    e = engine()
    assert e.first_question()["key"] == "machine_type"
    assert e.next_question(None)["key"] == "machine_type"
    assert e.next_question("machine_type")["key"] == "model"
    assert e.next_question("quantity")["key"] == "budget"
    assert e.next_question("location") is None
    assert e.is_last("location")
    assert not e.is_last("machine_type")


def test_inactive_questions_skipped():
    qs = [
        {"key": "a", "order": 1, "qtype": "TEXT", "text": "A", "required": True, "active": True},
        {"key": "b", "order": 2, "qtype": "TEXT", "text": "B", "required": True, "active": False},
        {"key": "c", "order": 3, "qtype": "TEXT", "text": "C", "required": True, "active": True},
    ]
    e = QuestionnaireEngine(qs)
    assert [q["key"] for q in e.ordered()] == ["a", "c"]
    assert e.next_question("a")["key"] == "c"


def test_validate_number():
    e = engine()
    q = e.get("quantity")
    assert e.validate(q, "12").ok
    assert e.validate(q, "12").normalized == "12"
    assert e.validate(q, "  3 ").normalized == "3"
    bad = e.validate(q, "a few")
    assert not bad.ok and bad.error


def test_validate_required_vs_optional_skip():
    e = engine()
    # optional width can be skipped
    r = e.validate(e.get("width"), "any")
    assert r.ok and r.normalized == ""
    # required quantity cannot be skipped
    r2 = e.validate(e.get("quantity"), "skip")
    assert not r2.ok


def test_validate_currency():
    e = engine()
    q = e.get("budget")
    r = e.validate(q, "45 lakhs")
    assert r.ok and r.normalized == "4500000"
    assert not e.validate(q, "expensive").ok


def test_validate_single_select_by_value_label_index():
    q = {
        "key": "cat", "order": 1, "qtype": QuestionType.SINGLE_SELECT.value,
        "text": "Pick", "required": True, "active": True,
        "options": [
            {"value": "rapier", "label": "Rapier"},
            {"value": "projectile", "label": "Projectile"},
        ],
    }
    e = QuestionnaireEngine([q])
    assert e.validate(q, "rapier").normalized == "rapier"
    assert e.validate(q, "Projectile").normalized == "projectile"
    assert e.validate(q, "1").normalized == "rapier"       # 1-based index
    assert not e.validate(q, "5").ok
    assert not e.validate(q, "rapier, projectile").ok       # single only


def test_validate_yes_no():
    q = {"key": "y", "order": 1, "qtype": QuestionType.YES_NO.value,
         "text": "?", "required": True, "active": True}
    e = QuestionnaireEngine([q])
    assert e.validate(q, "yes").normalized == "YES"
    assert e.validate(q, "N").normalized == "NO"
    assert not e.validate(q, "maybe").ok


def test_default_questions_are_erp_grounded():
    keys = {q["key"] for q in DEFAULT_QUESTIONS}
    # only real loom attributes — no capacity/location-based machine matching
    assert {"machine_type", "model", "width", "year", "quantity", "budget"} <= keys
    assert "capacity" not in keys
