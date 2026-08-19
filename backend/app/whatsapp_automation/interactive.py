"""
Phase 15 — WhatsApp Cloud API interactive message builders.

Produces the `interactive` object for buttons and lists per Meta's spec, honouring
Meta's length limits (button title 20, list row title 24, description 72, list
button 20, max 3 buttons, max 10 list rows). Plain text uses `send_text`.
"""
from __future__ import annotations

# Stable reply ids (Phase 12 interest step).
BTN_CONTACT_SALES = "contact_sales"
BTN_VIEW_DETAILS = "view_details"
BTN_NOT_INTERESTED = "not_interested"

# Confirmation step (after the questionnaire): Yes → search, No → restart.
BTN_CONFIRM_YES = "confirm_yes"
BTN_CONFIRM_NO = "confirm_no"

CATEGORY_ID_PREFIX = "cat::"
OFFER_ID_PREFIX = "offer::"
QOPT_ID_PREFIX = "qopt::"      # questionnaire answer option

_MAX_BUTTONS = 3
_MAX_ROWS = 10


def _clip(text: str, n: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def buttons(body: str, options: list[tuple[str, str]]) -> dict:
    """Interactive reply buttons. `options` = [(id, title), ...] (max 3)."""
    opts = options[:_MAX_BUTTONS]
    return {
        "type": "button",
        "body": {"text": _clip(body, 1024)},
        "action": {
            "buttons": [
                {"type": "reply", "reply": {"id": oid, "title": _clip(title, 20)}}
                for oid, title in opts
            ]
        },
    }


def single_section_list(body: str, button_text: str, rows: list[dict],
                        section_title: str = "Options") -> dict:
    """Interactive list with one section. `rows` = [{'id','title','description'?}] (max 10)."""
    clipped_rows = []
    for r in rows[:_MAX_ROWS]:
        row = {"id": r["id"], "title": _clip(r["title"], 24)}
        if r.get("description"):
            row["description"] = _clip(r["description"], 72)
        clipped_rows.append(row)
    return {
        "type": "list",
        "body": {"text": _clip(body, 1024)},
        "action": {
            "button": _clip(button_text, 20),
            "sections": [{"title": _clip(section_title, 24), "rows": clipped_rows}],
        },
    }


def category_rows(categories: list[dict]) -> list[dict]:
    """Map [{'category','count'}] -> list rows with stable ids."""
    rows = []
    for c in categories:
        cat = c["category"]
        rows.append({
            "id": f"{CATEGORY_ID_PREFIX}{cat}",
            "title": cat,
            "description": f"{c.get('count', 0)} machine(s) available",
        })
    return rows


def offer_rows(offers: list[dict]) -> list[dict]:
    """Map offer candidate dicts -> list rows with stable ids (offer::<proposal_id>)."""
    rows = []
    for o in offers:
        pid = o["erp_proposal_id"]
        title_bits = [str(o.get("model") or o.get("machine_type") or f"Proposal {pid}")]
        desc_bits = []
        if o.get("rate"):
            desc_bits.append(_format_rate(o["rate"]))
        if o.get("offer_date"):
            desc_bits.append(_format_date(o["offer_date"]))
        rows.append({
            "id": f"{OFFER_ID_PREFIX}{pid}",
            "title": " ".join(title_bits),
            "description": " | ".join(desc_bits) if desc_bits else f"Proposal #{pid}",
        })
    return rows


def interest_buttons(body: str) -> dict:
    return buttons(body, [
        (BTN_CONTACT_SALES, "Contact Sales"),
        (BTN_VIEW_DETAILS, "View Details"),
        (BTN_NOT_INTERESTED, "Not Interested"),
    ])


def confirm_buttons(body: str) -> dict:
    """Yes / No confirmation after the questionnaire."""
    return buttons(body, [
        (BTN_CONFIRM_YES, "Yes, search"),
        (BTN_CONFIRM_NO, "No, restart"),
    ])


def parse_category_id(selection_id: str) -> str | None:
    if selection_id and selection_id.startswith(CATEGORY_ID_PREFIX):
        return selection_id[len(CATEGORY_ID_PREFIX):]
    return None


def question_option_message(body: str, options: list[dict]) -> dict:
    """Render a questionnaire question's answer options as tappable buttons (<=3)
    or a list (>3). `options` = [{'value','label'}]. Ids embed the value so no
    server-side pending state is needed to resolve the reply."""
    if len(options) <= 3:
        return buttons(body, [(f"{QOPT_ID_PREFIX}{o['value']}", o.get("label", o["value"]))
                              for o in options])
    rows = [{"id": f"{QOPT_ID_PREFIX}{o['value']}", "title": o.get("label", o["value"])}
            for o in options]
    return single_section_list(body, "Choose", rows, "Options")


def parse_qopt_value(selection_id: str) -> str | None:
    if selection_id and selection_id.startswith(QOPT_ID_PREFIX):
        return selection_id[len(QOPT_ID_PREFIX):]
    return None


def parse_offer_id(selection_id: str) -> int | None:
    if selection_id and selection_id.startswith(OFFER_ID_PREFIX):
        try:
            return int(selection_id[len(OFFER_ID_PREFIX):])
        except ValueError:
            return None
    return None


def _format_rate(rate) -> str:
    try:
        return f"Rate: {float(rate):,.0f}"
    except (ValueError, TypeError):
        return f"Rate: {rate}"


def _format_date(d) -> str:
    try:
        return d.strftime("%d-%b-%Y")
    except Exception:  # pragma: no cover - defensive
        return str(d)
