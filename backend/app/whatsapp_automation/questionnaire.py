"""
Phase 3 — Questionnaire engine (configurable, not a hardcoded chatbot).

The engine operates on a plain ordered sequence of question specs (dicts), so it
is fully unit-testable without a database. At runtime the specs are loaded from
the `wa_questions` table; `DEFAULT_QUESTIONS` is a seed based on ACTUAL EtexLive
loom attributes (see PHASE1_ERP_MAPPING.md) — machine type, model, width, year,
quantity and budget. Location is captured for sales follow-up only (ERP has no
machine location).
"""
from __future__ import annotations
from enum import Enum
from typing import Optional
import re


class QuestionType(str, Enum):
    TEXT = "TEXT"
    NUMBER = "NUMBER"
    SINGLE_SELECT = "SINGLE_SELECT"
    MULTI_SELECT = "MULTI_SELECT"
    LOCATION = "LOCATION"
    CURRENCY = "CURRENCY"
    YES_NO = "YES_NO"


# Seed questions. `erp_field` is the requirement key the answer maps to (Phase 6).
# `required=False` questions may be skipped with "skip"/"any"/"-".
# Questions with `options` render as tappable WhatsApp buttons/lists but STILL accept
# a typed answer (so an unlisted brand/model can be entered). Option values are the
# real EtexLive loom brands/models/widths so matching works directly.
def _opts(*vals):
    return [{"value": v, "label": v} for v in vals]


DEFAULT_QUESTIONS: list[dict] = [
    {
        "key": "machine_type", "order": 1, "qtype": QuestionType.TEXT.value,
        "text": "What type of machine are you looking for? (tap one or type another)",
        "required": True, "active": True, "erp_field": "machine_type",
        "options": _opts("Sulzer", "Picanol", "Somet", "Dornier",
                         "Tsudakoma", "Toyota", "Vamatex", "Smit"),
    },
    {
        "key": "model", "order": 2, "qtype": QuestionType.TEXT.value,
        "text": "Which model/type do you prefer? (tap one or type another)",
        "required": False, "active": True, "erp_field": "model",
        "options": _opts("Dobby", "Cam", "Jacquard", "Rapier", "Projectile", "Airjet", "Any"),
    },
    {
        "key": "width", "order": 3, "qtype": QuestionType.NUMBER.value,
        "text": "Preferred weaving width in cm? (tap one, type a number, or 'Any')",
        "required": False, "active": True, "erp_field": "width",
        "options": _opts("190", "210", "220", "340", "Any"),
    },
    {
        "key": "year", "order": 4, "qtype": QuestionType.TEXT.value,
        "text": "Preferred year of manufacture? (tap a range, type a year, or 'Any')",
        "required": False, "active": True, "erp_field": "year",
        "options": _opts("1990-2000", "2000-2010", "2010-2026", "Any"),
    },
    {
        "key": "quantity", "order": 5, "qtype": QuestionType.NUMBER.value,
        "text": "How many machines do you need?",
        "required": True, "active": True, "erp_field": "quantity",
    },
    {
        "key": "budget", "order": 6, "qtype": QuestionType.CURRENCY.value,
        "text": "What is your budget per machine? (e.g. 45 lakhs, 4500000, or 'any')",
        "required": False, "active": True, "erp_field": "budget",
    },
    {
        "key": "location", "order": 7, "qtype": QuestionType.LOCATION.value,
        "text": "Which city/location are you in? (for our sales team to assist you)",
        "required": False, "active": True, "erp_field": "location",
    },
]

_SKIP_TOKENS = {"skip", "any", "-", "na", "n/a", "none", "no preference"}
_YES_TOKENS = {"yes", "y", "yeah", "yep", "ok", "sure", "1"}
_NO_TOKENS = {"no", "n", "nope", "2"}


class ValidationResult:
    __slots__ = ("ok", "normalized", "error")

    def __init__(self, ok: bool, normalized: Optional[str] = None, error: Optional[str] = None):
        self.ok = ok
        self.normalized = normalized
        self.error = error

    def __repr__(self):  # pragma: no cover - debug helper
        return f"ValidationResult(ok={self.ok}, normalized={self.normalized!r}, error={self.error!r})"


class QuestionnaireEngine:
    """Drives an ordered sequence of active questions."""

    def __init__(self, questions: list[dict]):
        # keep only active, sorted by order
        self.questions = sorted(
            [q for q in questions if q.get("active", True)],
            key=lambda q: q.get("order", 0),
        )
        self._by_key = {q["key"]: q for q in self.questions}

    def ordered(self) -> list[dict]:
        return list(self.questions)

    def get(self, key: str) -> Optional[dict]:
        return self._by_key.get(key)

    def first_question(self) -> Optional[dict]:
        return self.questions[0] if self.questions else None

    def next_question(self, current_key: Optional[str]) -> Optional[dict]:
        """The question after `current_key`, or the first if `current_key` is None."""
        if current_key is None:
            return self.first_question()
        keys = [q["key"] for q in self.questions]
        if current_key not in keys:
            return None
        idx = keys.index(current_key)
        return self.questions[idx + 1] if idx + 1 < len(self.questions) else None

    def is_last(self, key: str) -> bool:
        return bool(self.questions) and self.questions[-1]["key"] == key

    def validate(self, question: dict, raw: str) -> ValidationResult:
        """Validate/normalise a raw WhatsApp answer for a question."""
        text = (raw or "").strip()
        qtype = question.get("qtype", QuestionType.TEXT.value)
        required = question.get("required", True)
        low = text.lower()

        if low in _SKIP_TOKENS:
            if required:
                return ValidationResult(False, error="This detail is required. Please provide a value.")
            return ValidationResult(True, normalized="")

        if not text:
            return ValidationResult(False, error="Empty answer. Please reply with a value.")

        if qtype == QuestionType.NUMBER.value:
            digits = re.sub(r"[,\s]", "", text)
            if not re.fullmatch(r"\d+(\.\d+)?", digits):
                return ValidationResult(False, error="Please reply with a number (e.g. 4).")
            return ValidationResult(True, normalized=str(int(float(digits))))

        if qtype == QuestionType.CURRENCY.value:
            from .requirements import parse_money
            amount = parse_money(text)
            if amount is None:
                return ValidationResult(False, error="Please reply with an amount (e.g. 45 lakhs or 4500000).")
            return ValidationResult(True, normalized=str(amount))

        if qtype == QuestionType.YES_NO.value:
            if low in _YES_TOKENS:
                return ValidationResult(True, normalized="YES")
            if low in _NO_TOKENS:
                return ValidationResult(True, normalized="NO")
            return ValidationResult(False, error="Please reply YES or NO.")

        if qtype in (QuestionType.SINGLE_SELECT.value, QuestionType.MULTI_SELECT.value):
            options = question.get("options") or []
            valid_values = {str(o["value"]).lower(): o["value"] for o in options}
            valid_labels = {str(o["label"]).lower(): o["value"] for o in options}
            # allow selection by 1-based index too
            picks = [p.strip() for p in re.split(r"[,\n]", text) if p.strip()]
            if qtype == QuestionType.SINGLE_SELECT.value and len(picks) > 1:
                return ValidationResult(False, error="Please select only one option.")
            resolved = []
            for p in picks:
                pl = p.lower()
                if pl in valid_values:
                    resolved.append(valid_values[pl])
                elif pl in valid_labels:
                    resolved.append(valid_labels[pl])
                elif p.isdigit() and 1 <= int(p) <= len(options):
                    resolved.append(options[int(p) - 1]["value"])
                else:
                    return ValidationResult(False, error="Please choose a valid option from the list.")
            return ValidationResult(True, normalized=",".join(map(str, resolved)))

        # TEXT / LOCATION
        regex = question.get("validation_regex")
        if regex and not re.search(regex, text):
            return ValidationResult(False, error="That doesn't look right. Please try again.")
        return ValidationResult(True, normalized=text)


def seed_default_questions(session) -> int:
    """Insert `DEFAULT_QUESTIONS` into `wa_questions` if the table is empty.

    Returns the number of questions inserted. Idempotent: does nothing if any
    question already exists.
    """
    from app.models.wa_automation import WAQuestion
    existing = session.query(WAQuestion).count()
    if existing:
        return 0
    from app.models.wa_automation import WAQuestionOption
    for q in DEFAULT_QUESTIONS:
        row = WAQuestion(
            key=q["key"], text=q["text"], order=q["order"], qtype=q["qtype"],
            required=q["required"], active=q["active"], erp_field=q.get("erp_field"),
            validation_regex=q.get("validation_regex"),
        )
        session.add(row)
        session.flush()   # get row.id for options
        for i, opt in enumerate(q.get("options") or []):
            session.add(WAQuestionOption(
                question_id=row.id, value=opt["value"], label=opt.get("label", opt["value"]),
                order=i, active=True))
    session.commit()
    return len(DEFAULT_QUESTIONS)


def load_questions(session) -> list[dict]:
    """Load active questions (with options) from the DB as engine-ready dicts."""
    from app.models.wa_automation import WAQuestion
    rows = session.query(WAQuestion).filter(WAQuestion.active == True).order_by(WAQuestion.order).all()  # noqa: E712
    out = []
    for r in rows:
        out.append({
            "key": r.key, "order": r.order, "qtype": r.qtype, "text": r.text,
            "required": r.required, "active": r.active, "erp_field": r.erp_field,
            "validation_regex": r.validation_regex,
            "options": [{"value": o.value, "label": o.label} for o in r.options if o.active],
        })
    return out
