"""Shared in-test fakes implementing the orchestrator ports. Never imported by
production code."""
from datetime import date


class FakeSender:
    def __init__(self):
        self.sent = []

    def send_text(self, to, body):
        self.sent.append(("text", to, body))
        return f"wamid.t{len(self.sent)}"

    def send_interactive(self, to, interactive):
        self.sent.append(("interactive", to, interactive))
        return f"wamid.i{len(self.sent)}"

    def send_document_proposal(self, to, caption, erp_proposal_id, proposal_obj):
        self.sent.append(("document", to, caption, erp_proposal_id))
        return f"wamid.d{len(self.sent)}"

    def by_type(self, t):
        return [s for s in self.sent if s[0] == t]


class ExplodingSender(FakeSender):
    """Always fails — used to test retry + recovery."""
    def send_text(self, to, body):
        raise RuntimeError("network down")

    def send_interactive(self, to, interactive):
        raise RuntimeError("network down")


DEFAULT_CANDIDATES = [
    {"erp_proposal_id": 101, "machine_type": "Sulzer Rapier", "model": "Dobby",
     "width": 190, "year_from": 1988, "year_to": 1988, "rate": 4500000, "quantity": 12,
     "sold": False, "cancelled": False, "offer_date": date(2026, 8, 1)},
    {"erp_proposal_id": 102, "machine_type": "Sulzer Rapier", "model": "Cam",
     "width": 190, "year_from": 1990, "year_to": 1992, "rate": 5000000, "quantity": 6,
     "sold": False, "cancelled": False, "offer_date": date(2026, 7, 15)},
    {"erp_proposal_id": 103, "machine_type": "Picanol", "model": "Jacquard",
     "width": 220, "year_from": 1995, "year_to": 1995, "rate": 6000000, "quantity": 2,
     "sold": False, "cancelled": False, "offer_date": date(2026, 6, 1)},
]


class FakeErp:
    def __init__(self, candidates=None, offers=None, buyer=None, proposal=object()):
        self._candidates = DEFAULT_CANDIDATES if candidates is None else candidates
        self._offers = offers
        self._buyer = buyer
        self._proposal = proposal
        self.calls = []

    def find_buyer_by_phone(self, phone):
        self.calls.append(("buyer", phone))
        return self._buyer

    def load_candidates(self, requirement, lookback_days=None, today=None):
        self.calls.append(("candidates", requirement, lookback_days))
        return list(self._candidates)

    def load_offers_for_category(self, category, requirement, lookback_days, today=None):
        self.calls.append(("offers", category))
        if self._offers is not None:
            return list(self._offers)
        return [c for c in self._candidates
                if (c.get("machine_type") or "").lower() == category.lower()]

    def get_proposal(self, erp_proposal_id):
        self.calls.append(("get_proposal", erp_proposal_id))
        return None if self._proposal is None else self._proposal


class FakeNotifier:
    def __init__(self):
        self.leads = []
        self.handovers = []

    def notify_lead(self, lead):
        self.leads.append(lead)

    def notify_handover(self, conversation_id, wa_number, reason):
        self.handovers.append((conversation_id, wa_number, reason))
