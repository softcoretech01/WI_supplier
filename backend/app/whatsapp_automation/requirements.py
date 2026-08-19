"""
Phase 5 & 6 — Phone normalisation and deterministic requirement extraction.

No AI/ML. All parsing is rule-based and explainable. If natural-language
extraction is ever needed, add it behind `extract_requirements` without changing
callers.
"""
from __future__ import annotations
from typing import Optional
from decimal import Decimal, InvalidOperation
import json
import re


# ----------------------------------------------------------------------------- phones
def normalize_phone(raw: Optional[str], default_country_code: str = "91") -> str:
    """Return digits-only phone, best-effort E.164-without-plus.

    - strips spaces, +, -, (), etc.
    - drops a leading 0 (national trunk prefix)
    - if the result is a 10-digit number, prepends `default_country_code`
    Matches the sanitisation already used by the existing WhatsApp sender.
    """
    if not raw:
        return ""
    digits = re.sub(r"\D", "", str(raw))
    if not digits:
        return ""
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) > 10 and digits.startswith("0"):
        digits = digits.lstrip("0")
    if len(digits) == 10:
        digits = f"{default_country_code}{digits}"
    return digits


def phones_match(a: Optional[str], b: Optional[str]) -> bool:
    """Compare two phone numbers by their last 10 significant digits."""
    na, nb = normalize_phone(a), normalize_phone(b)
    if not na or not nb:
        return False
    return na[-10:] == nb[-10:]


# ----------------------------------------------------------------------------- money
# Unit token -> multiplier. Longer tokens must precede their prefixes in the regex.
_UNIT_MULT = {
    "crores": Decimal("10000000"), "crore": Decimal("10000000"), "cr": Decimal("10000000"),
    "lakhs": Decimal("100000"), "lakh": Decimal("100000"),
    "lacs": Decimal("100000"), "lac": Decimal("100000"), "lkh": Decimal("100000"),
    "millions": Decimal("1000000"), "million": Decimal("1000000"),
    "mn": Decimal("1000000"), "m": Decimal("1000000"),
    "thousand": Decimal("1000"), "k": Decimal("1000"),
}
_MONEY_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*"
    r"(crores|crore|cr|lakhs|lakh|lacs|lac|lkh|millions|million|mn|thousand|k|m)?\b"
)


def parse_money(text: Optional[str]) -> Optional[Decimal]:
    """Parse an amount from free text.

    Understands Indian units (lakh/lac, crore) plus k/thousand/million, whether
    the unit is spaced or attached to the number.
    Examples: "45 lakhs" -> 4500000, "4500000" -> 4500000, "₹48 Lakhs" -> 4800000,
    "1.2 cr" -> 12000000, "500k" -> 500000. Returns None if no number is present.
    """
    if text is None:
        return None
    s = str(text).lower().strip().replace(",", "")
    if not s:
        return None
    m = _MONEY_RE.search(s)
    if not m:
        return None
    try:
        value = Decimal(m.group(1))
    except InvalidOperation:
        return None
    unit = m.group(2)
    if unit:
        value = value * _UNIT_MULT[unit]
    return value.quantize(Decimal("1")) if value == value.to_integral_value() else value


def parse_int(text: Optional[str]) -> Optional[int]:
    if text is None:
        return None
    m = re.search(r"\d+", re.sub(r"[,\s]", "", str(text)))
    return int(m.group(0)) if m else None


def parse_year_range(text: Optional[str]) -> tuple[Optional[int], Optional[int]]:
    """Parse a year or year range. "1986-1989" -> (1986, 1989); "1995" -> (1995, 1995)."""
    if not text:
        return (None, None)
    years = [int(y) for y in re.findall(r"(19\d{2}|20\d{2})", str(text))]
    if not years:
        return (None, None)
    return (min(years), max(years))


# ----------------------------------------------------------------------------- extraction
# Requirement keys the matching engine understands.
def extract_requirements(answers: dict[str, str]) -> dict:
    """Convert stored answers (keyed by question `erp_field`/key) into a structured
    requirement dict. Missing/blank answers become None. Deterministic.
    """
    def g(*keys):
        for k in keys:
            v = answers.get(k)
            if v is not None and str(v).strip() != "":
                return str(v).strip()
        return None

    year_from, year_to = parse_year_range(g("year"))
    budget = parse_money(g("budget"))

    req = {
        "machine_type": g("machine_type"),
        "model": g("model"),
        "width": parse_int(g("width")),
        "year_from": year_from,
        "year_to": year_to,
        "colours": parse_int(g("colours")),
        "quantity": parse_int(g("quantity")),
        "budget_min": None,
        "budget_max": float(budget) if budget is not None else None,
        "currency": None,
        "location_text": g("location"),
    }
    return req


def requirement_summary(req: dict) -> str:
    """Short human-readable one-liner for sales/lead records."""
    parts = []
    if req.get("machine_type"):
        parts.append(str(req["machine_type"]))
    if req.get("model"):
        parts.append(f"model {req['model']}")
    if req.get("quantity"):
        parts.append(f"qty {req['quantity']}")
    if req.get("width"):
        parts.append(f"{req['width']}cm")
    if req.get("year_from"):
        yr = req["year_from"]
        if req.get("year_to") and req["year_to"] != yr:
            yr = f"{req['year_from']}-{req['year_to']}"
        parts.append(f"year {yr}")
    if req.get("budget_max"):
        parts.append(f"budget<={req['budget_max']:.0f}")
    if req.get("location_text"):
        parts.append(f"@ {req['location_text']}")
    return ", ".join(parts) if parts else "No details captured"


def to_json(req: dict) -> str:
    return json.dumps(req, default=str, ensure_ascii=False)
