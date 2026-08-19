"""
Phase 2 — Conversation state machine.

Pure, dependency-free logic so it can be unit-tested without any database or
WhatsApp connection. The persisted `WAConversation.state` column stores the
string value of `ConversationState`.
"""
from __future__ import annotations
from enum import Enum
from typing import Iterable


class ConversationState(str, Enum):
    NEW = "NEW"
    WELCOME_SENT = "WELCOME_SENT"
    QUESTIONING = "QUESTIONING"
    WAITING_FOR_ANSWER = "WAITING_FOR_ANSWER"
    QUESTIONNAIRE_COMPLETED = "QUESTIONNAIRE_COMPLETED"
    WAITING_FOR_CONFIRMATION = "WAITING_FOR_CONFIRMATION"
    MATCHING = "MATCHING"
    CATEGORIES_SENT = "CATEGORIES_SENT"
    WAITING_FOR_CATEGORY = "WAITING_FOR_CATEGORY"
    OFFERS_FOUND = "OFFERS_FOUND"
    OFFERS_SENT = "OFFERS_SENT"
    WAITING_FOR_OFFER_SELECTION = "WAITING_FOR_OFFER_SELECTION"
    INTERESTED = "INTERESTED"
    NOT_INTERESTED = "NOT_INTERESTED"
    SALES_FOLLOWUP = "SALES_FOLLOWUP"
    COMPLETED = "COMPLETED"
    HUMAN_HANDOVER = "HUMAN_HANDOVER"


# Terminal states — no automated transition leaves these except an explicit
# human action (resume from handover / reopen).
TERMINAL_STATES = frozenset({
    ConversationState.COMPLETED,
    ConversationState.NOT_INTERESTED,
})

# Allowed forward transitions for the automated flow. HUMAN_HANDOVER is reachable
# from every non-terminal state (see `can_transition`) and is therefore not
# repeated in every row.
_ALLOWED: dict[ConversationState, set[ConversationState]] = {
    ConversationState.NEW: {ConversationState.WELCOME_SENT},
    ConversationState.WELCOME_SENT: {ConversationState.QUESTIONING},
    ConversationState.QUESTIONING: {ConversationState.WAITING_FOR_ANSWER},
    ConversationState.WAITING_FOR_ANSWER: {
        ConversationState.QUESTIONING,               # ask the next question
        ConversationState.WAITING_FOR_ANSWER,        # re-ask on invalid answer (self-loop)
        ConversationState.QUESTIONNAIRE_COMPLETED,   # last answer accepted
    },
    ConversationState.QUESTIONNAIRE_COMPLETED: {
        ConversationState.WAITING_FOR_CONFIRMATION,
        ConversationState.MATCHING,                  # (kept: allows skipping confirmation)
    },
    ConversationState.WAITING_FOR_CONFIRMATION: {
        ConversationState.WAITING_FOR_CONFIRMATION,  # re-ask on unclear reply
        ConversationState.MATCHING,                  # "Yes" → proceed
        ConversationState.QUESTIONING,               # "No" → restart questionnaire
    },
    ConversationState.MATCHING: {
        ConversationState.CATEGORIES_SENT,
        ConversationState.SALES_FOLLOWUP,            # no matches → hand to sales
    },
    ConversationState.CATEGORIES_SENT: {ConversationState.WAITING_FOR_CATEGORY},
    ConversationState.WAITING_FOR_CATEGORY: {
        ConversationState.WAITING_FOR_CATEGORY,      # re-ask on invalid selection
        ConversationState.OFFERS_FOUND,
        ConversationState.SALES_FOLLOWUP,            # category has no recent offers
    },
    ConversationState.OFFERS_FOUND: {ConversationState.OFFERS_SENT},
    ConversationState.OFFERS_SENT: {ConversationState.WAITING_FOR_OFFER_SELECTION},
    ConversationState.WAITING_FOR_OFFER_SELECTION: {
        ConversationState.WAITING_FOR_OFFER_SELECTION,  # re-ask on invalid selection
        ConversationState.INTERESTED,
        ConversationState.NOT_INTERESTED,
    },
    ConversationState.INTERESTED: {ConversationState.SALES_FOLLOWUP},
    ConversationState.SALES_FOLLOWUP: {ConversationState.COMPLETED},
    ConversationState.NOT_INTERESTED: set(),
    ConversationState.COMPLETED: set(),
    # From handover a human may resume the automation or close it.
    ConversationState.HUMAN_HANDOVER: {
        ConversationState.QUESTIONING,
        ConversationState.WAITING_FOR_ANSWER,
        ConversationState.WAITING_FOR_CATEGORY,
        ConversationState.WAITING_FOR_OFFER_SELECTION,
        ConversationState.SALES_FOLLOWUP,
        ConversationState.COMPLETED,
    },
}


class InvalidTransition(Exception):
    """Raised when a state transition is not permitted."""


def can_transition(src: ConversationState, dst: ConversationState) -> bool:
    """True if moving from `src` to `dst` is allowed.

    HUMAN_HANDOVER is always reachable from any non-terminal state (Phase 14),
    so automation can escalate at any point.
    """
    src = ConversationState(src)
    dst = ConversationState(dst)
    if dst == ConversationState.HUMAN_HANDOVER and src not in TERMINAL_STATES:
        return True
    return dst in _ALLOWED.get(src, set())


def transition(src: ConversationState, dst: ConversationState) -> ConversationState:
    """Return `dst` if the transition is valid, else raise `InvalidTransition`."""
    if not can_transition(src, dst):
        raise InvalidTransition(f"{ConversationState(src).value} -> {ConversationState(dst).value}")
    return ConversationState(dst)


def allowed_targets(src: ConversationState) -> set[ConversationState]:
    """All states reachable from `src` in one step (including handover)."""
    src = ConversationState(src)
    targets = set(_ALLOWED.get(src, set()))
    if src not in TERMINAL_STATES:
        targets.add(ConversationState.HUMAN_HANDOVER)
    return targets


def is_waiting_state(state: ConversationState) -> bool:
    """States where the system is blocked on customer input."""
    return ConversationState(state) in {
        ConversationState.WAITING_FOR_ANSWER,
        ConversationState.WAITING_FOR_CONFIRMATION,
        ConversationState.WAITING_FOR_CATEGORY,
        ConversationState.WAITING_FOR_OFFER_SELECTION,
    }


def is_terminal(state: ConversationState) -> bool:
    return ConversationState(state) in TERMINAL_STATES
