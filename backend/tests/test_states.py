from app.whatsapp_automation.states import (
    ConversationState as CS, can_transition, transition, allowed_targets,
    is_waiting_state, is_terminal, InvalidTransition, TERMINAL_STATES,
)
import pytest


def test_happy_path_transitions():
    path = [
        CS.NEW, CS.WELCOME_SENT, CS.QUESTIONING, CS.WAITING_FOR_ANSWER,
        CS.QUESTIONNAIRE_COMPLETED, CS.MATCHING, CS.CATEGORIES_SENT,
        CS.WAITING_FOR_CATEGORY, CS.OFFERS_FOUND, CS.OFFERS_SENT,
        CS.WAITING_FOR_OFFER_SELECTION, CS.INTERESTED, CS.SALES_FOLLOWUP, CS.COMPLETED,
    ]
    for a, b in zip(path, path[1:]):
        assert can_transition(a, b), f"expected {a}->{b} allowed"
        assert transition(a, b) == b


def test_reask_self_loops_allowed():
    assert can_transition(CS.WAITING_FOR_ANSWER, CS.WAITING_FOR_ANSWER)
    assert can_transition(CS.WAITING_FOR_CATEGORY, CS.WAITING_FOR_CATEGORY)
    assert can_transition(CS.WAITING_FOR_OFFER_SELECTION, CS.WAITING_FOR_OFFER_SELECTION)


def test_invalid_transition_raises():
    with pytest.raises(InvalidTransition):
        transition(CS.NEW, CS.OFFERS_SENT)
    assert not can_transition(CS.NEW, CS.COMPLETED)


def test_handover_reachable_from_any_non_terminal():
    for s in CS:
        if s in TERMINAL_STATES or s == CS.HUMAN_HANDOVER:
            continue
        assert can_transition(s, CS.HUMAN_HANDOVER), f"{s} should allow handover"
    # terminal states do NOT escalate to handover
    assert not can_transition(CS.COMPLETED, CS.HUMAN_HANDOVER)
    assert not can_transition(CS.NOT_INTERESTED, CS.HUMAN_HANDOVER)


def test_handover_can_resume():
    assert can_transition(CS.HUMAN_HANDOVER, CS.QUESTIONING)
    assert can_transition(CS.HUMAN_HANDOVER, CS.COMPLETED)


def test_no_match_routes_to_sales():
    assert can_transition(CS.MATCHING, CS.SALES_FOLLOWUP)
    assert can_transition(CS.WAITING_FOR_CATEGORY, CS.SALES_FOLLOWUP)


def test_waiting_and_terminal_helpers():
    assert is_waiting_state(CS.WAITING_FOR_ANSWER)
    assert not is_waiting_state(CS.MATCHING)
    assert is_terminal(CS.COMPLETED)
    assert is_terminal(CS.NOT_INTERESTED)
    assert not is_terminal(CS.INTERESTED)


def test_allowed_targets_includes_handover():
    tgt = allowed_targets(CS.QUESTIONING)
    assert CS.WAITING_FOR_ANSWER in tgt
    assert CS.HUMAN_HANDOVER in tgt
    assert allowed_targets(CS.COMPLETED) == set()


def test_string_inputs_accepted():
    assert can_transition("NEW", "WELCOME_SENT")
