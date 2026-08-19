from datetime import date, datetime
from app.whatsapp_automation.matching import (
    score_candidate, match_machines, group_categories, filter_recent_offers,
)


def cand(pid, mtype, model, **kw):
    base = dict(erp_proposal_id=pid, machine_type=mtype, model=model,
                width=None, year_from=None, year_to=None, rate=None,
                quantity=None, sold=False, cancelled=False, offer_date=None)
    base.update(kw)
    return base


def test_score_exact_vs_partial():
    req = {"machine_type": "Sulzer Rapier", "model": "Dobby",
           "width": 190, "year_from": 1988, "year_to": 1988, "budget_max": 5000000}
    exact = cand(1, "Sulzer Rapier", "Dobby", width=190, year_from=1988, year_to=1988, rate=4500000)
    s = score_candidate(req, exact)
    assert s["score"] == 100.0

    partial = cand(2, "Sulzer Projectile", "Dobby", width=200, year_from=1980, year_to=1982, rate=6000000)
    s2 = score_candidate(req, partial)
    assert 0 < s2["score"] < 100


def test_sparse_requirement_scores_on_specified_fields_only():
    req = {"machine_type": "Picanol"}     # only type specified
    c = cand(1, "Picanol Jacquard", "Jacquard")
    s = score_candidate(req, c)
    # machine_type contained -> full score despite other fields unknown
    assert s["score"] == 100.0
    assert "model" not in s["components"]


def test_match_excludes_sold_and_cancelled():
    req = {"machine_type": "Sulzer"}
    cands = [
        cand(1, "Sulzer Rapier", "Dobby"),
        cand(2, "Sulzer Projectile", "Cam", sold=True),
        cand(3, "Sulzer Rapier", "Dobby", cancelled=True),
    ]
    ranked = match_machines(req, cands)
    ids = [c["erp_proposal_id"] for c in ranked]
    assert ids == [1]


def test_ranking_orders_by_score_then_recency():
    req = {"machine_type": "Sulzer Rapier", "model": "Dobby"}
    a = cand(1, "Sulzer Rapier", "Dobby", offer_date=date(2026, 6, 1))
    b = cand(2, "Sulzer Rapier", "Dobby", offer_date=date(2026, 8, 1))  # same score, newer
    c = cand(3, "Sulzer Projectile", "Cam")                              # lower score
    ranked = match_machines(req, [a, c, b])
    assert [r["erp_proposal_id"] for r in ranked][:2] == [2, 1]
    assert ranked[-1]["erp_proposal_id"] == 3


def test_group_categories():
    cands = [
        cand(1, "Sulzer Rapier", "Dobby"),
        cand(2, "Sulzer Rapier", "Cam"),
        cand(3, "Picanol Jacquard", "Jacquard"),
    ]
    groups = group_categories(cands)
    assert groups[0] == {"category": "Sulzer Rapier", "count": 2}
    assert {"category": "Picanol Jacquard", "count": 1} in groups


def test_filter_recent_offers_window():
    today = date(2026, 8, 17)
    cands = [
        cand(1, "Sulzer", "Dobby", offer_date=date(2026, 8, 1)),   # in window
        cand(2, "Sulzer", "Dobby", offer_date=date(2026, 4, 1)),   # >90 days -> out
        cand(3, "Sulzer", "Dobby", offer_date=datetime(2026, 7, 1, 10, 0)),  # in window (datetime)
        cand(4, "Sulzer", "Dobby", offer_date=None),               # unknown date -> out
        cand(5, "Sulzer", "Dobby", offer_date=date(2026, 8, 10), cancelled=True),  # cancelled -> out
        cand(6, "Sulzer", "Dobby", offer_date=date(2026, 8, 12), sold=True),       # sold -> out
    ]
    kept = filter_recent_offers(cands, lookback_days=90, today=today)
    assert sorted(c["erp_proposal_id"] for c in kept) == [1, 3]


def test_filter_include_sold_flag():
    today = date(2026, 8, 17)
    cands = [cand(6, "Sulzer", "Dobby", offer_date=date(2026, 8, 12), sold=True)]
    assert filter_recent_offers(cands, 90, today) == []
    assert len(filter_recent_offers(cands, 90, today, include_sold=True)) == 1


def test_budget_tolerance_partial():
    req = {"machine_type": "Sulzer", "budget_max": 1000000}
    within = cand(1, "Sulzer", "X", rate=1000000)
    over10 = cand(2, "Sulzer", "X", rate=1100000)   # exactly +10% -> ~0
    over5 = cand(3, "Sulzer", "X", rate=1050000)    # +5% -> partial
    assert score_candidate(req, within)["components"]["budget"] == 1.0
    assert score_candidate(req, over5)["components"]["budget"] > 0
    assert score_candidate(req, over10)["components"]["budget"] == 0.0
