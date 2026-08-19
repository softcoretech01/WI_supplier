"""
Phase 7-10 — Deterministic machine/offer matching engine.

Pure functions over *normalised candidate dicts* so the logic is fully
unit-testable without the ERP. The caller (a service) is responsible for reading
candidates from EtexLive (tSupplierPropasal + tSupplierPropasalDtl + mmachine +
mmachinemodel) and shaping them into the dicts below — no ERP column is invented
here.

Candidate dict shape (all keys optional except erp_proposal_id):
    {
      "erp_proposal_id": int,          # tSupplierPropasal.pkPropasalId
      "erp_proposal_detail_id": int,   # tSupplierPropasalDtl.pkPropasalDtlId
      "machine_type": str,             # mmachine.MName
      "model": str,                    # mmachinemodel.modelName
      "width": int | None,             # from fkWidthId lookup (id if master absent)
      "year_from": int | None, "year_to": int | None,  # parsed from machYear
      "rate": float | None,            # parsed from tSupplierPropasalDtl.Rate (varchar)
      "quantity": int | None,
      "sold": bool, "cancelled": bool, # bSold / bCancel
      "offer_date": datetime | date | None,  # propasalDt
    }
"""
from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import Optional
import re

# Explainable, deterministic weights. Only criteria that the requirement actually
# specifies contribute to the denominator, so a sparse requirement still scores
# sensibly.
WEIGHTS = {
    "machine_type": 40,
    "model": 25,
    "width": 10,
    "year": 10,
    "budget": 15,
}
BUDGET_TOLERANCE = 0.10   # allow 10% over budget for a partial score


def _tokens(text: Optional[str]) -> set[str]:
    if not text:
        return set()
    return {t for t in re.split(r"[^a-z0-9]+", str(text).lower()) if t}


def _text_sim(req_text: Optional[str], cand_text: Optional[str]) -> Optional[float]:
    """0..1 similarity, or None if the requirement doesn't specify this field.

    Full credit for substring containment either way; otherwise the fraction of
    requirement tokens present in the candidate.
    """
    req_t = _tokens(req_text)
    if not req_t:
        return None                       # not specified → criterion not applicable
    cand_t = _tokens(cand_text)
    if not cand_t:
        return 0.0
    r, c = str(req_text).lower().strip(), str(cand_text).lower().strip()
    if r in c or c in r:
        return 1.0
    overlap = len(req_t & cand_t)
    return overlap / len(req_t)


def _year_score(req: dict, cand: dict) -> Optional[float]:
    rf, rt = req.get("year_from"), req.get("year_to")
    if rf is None and rt is None:
        return None
    cf, ct = cand.get("year_from"), cand.get("year_to")
    if cf is None and ct is None:
        return 0.0
    rf = rf or rt
    rt = rt or rf
    cf = cf or ct
    ct = ct or cf
    # overlap of [rf,rt] and [cf,ct]
    if max(rf, cf) <= min(rt, ct):
        return 1.0
    # near miss within 3 years → partial
    gap = min(abs(cf - rt), abs(rf - ct))
    return max(0.0, 1.0 - gap / 3.0)


def _width_score(req: dict, cand: dict) -> Optional[float]:
    rw = req.get("width")
    if rw is None:
        return None
    cw = cand.get("width")
    if cw is None:
        return 0.0
    if rw == cw:
        return 1.0
    diff = abs(rw - cw)
    # within 20 units → linear partial
    return max(0.0, 1.0 - diff / 20.0)


def _budget_score(req: dict, cand: dict) -> Optional[float]:
    bmax = req.get("budget_max")
    if not bmax:
        return None
    rate = cand.get("rate")
    if rate is None:
        return 0.0
    if rate <= bmax:
        return 1.0
    if rate <= bmax * (1 + BUDGET_TOLERANCE):
        # linear from 1.0 at bmax to 0 at bmax*(1+tol)
        over = (rate - bmax) / (bmax * BUDGET_TOLERANCE)
        return max(0.0, 1.0 - over)
    return 0.0


def score_candidate(req: dict, cand: dict) -> dict:
    """Return {'score': 0..100, 'reasons': [...], 'components': {...}} for one candidate."""
    parts: list[tuple[str, Optional[float], int]] = [
        ("machine_type", _text_sim(req.get("machine_type"), cand.get("machine_type")), WEIGHTS["machine_type"]),
        ("model", _text_sim(req.get("model"), cand.get("model")), WEIGHTS["model"]),
        ("width", _width_score(req, cand), WEIGHTS["width"]),
        ("year", _year_score(req, cand), WEIGHTS["year"]),
        ("budget", _budget_score(req, cand), WEIGHTS["budget"]),
    ]
    total_w = 0
    got = 0.0
    reasons: list[str] = []
    components: dict[str, float] = {}
    for name, sim, weight in parts:
        if sim is None:
            continue                      # requirement did not specify this field
        total_w += weight
        got += sim * weight
        components[name] = round(sim, 3)
        if sim >= 0.999:
            reasons.append(f"{name} matched")
        elif sim > 0:
            reasons.append(f"{name} partial ({sim:.0%})")
        else:
            reasons.append(f"{name} no match")
    score = round(100 * got / total_w, 1) if total_w else 0.0
    return {"score": score, "reasons": reasons, "components": components}


def match_machines(req: dict, candidates: list[dict], min_score: float = 1.0) -> list[dict]:
    """Rank candidates against a requirement. Returns candidates augmented with
    'score'/'reasons', sorted by score desc then most recent offer_date. Cancelled
    or sold candidates are excluded (not available)."""
    ranked = []
    for c in candidates:
        if c.get("cancelled") or c.get("sold"):
            continue
        s = score_candidate(req, c)
        if s["score"] < min_score:
            continue
        merged = dict(c)
        merged.update(s)
        ranked.append(merged)
    ranked.sort(key=lambda x: (x["score"], _offer_sort_key(x.get("offer_date"))), reverse=True)
    return ranked


def _offer_sort_key(d) -> float:
    if d is None:
        return 0.0
    if isinstance(d, datetime):
        return d.timestamp()
    if isinstance(d, date):
        return datetime(d.year, d.month, d.day).timestamp()
    return 0.0


def group_categories(candidates: list[dict]) -> list[dict]:
    """Group matched candidates into categories (derived from machine_type, since
    ERP has no category column). Returns [{'category', 'count'}] ordered by count desc.
    """
    counts: dict[str, int] = {}
    for c in candidates:
        cat = (c.get("machine_type") or "Other").strip() or "Other"
        counts[cat] = counts.get(cat, 0) + 1
    items = [{"category": k, "count": v} for k, v in counts.items()]
    items.sort(key=lambda x: (x["count"], x["category"]), reverse=True)
    return items


def filter_recent_offers(candidates: list[dict], lookback_days: int,
                         today: Optional[date] = None,
                         include_sold: bool = False) -> list[dict]:
    """Phase 9 — keep only valid offers within the rolling lookback window.

    A "last 3 months" offer = offer_date within `lookback_days` (default 90 via
    config) AND not cancelled AND (not sold unless include_sold). Candidates with
    no offer_date are excluded (cannot verify recency).
    """
    if today is None:
        today = date.today()
    cutoff = today - timedelta(days=lookback_days)
    out = []
    for c in candidates:
        if c.get("cancelled"):
            continue
        if c.get("sold") and not include_sold:
            continue
        d = c.get("offer_date")
        if d is None:
            continue
        dd = d.date() if isinstance(d, datetime) else d
        if dd >= cutoff:
            out.append(c)
    return out
